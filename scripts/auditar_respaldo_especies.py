# -*- coding: utf-8 -*-
"""
auditar_respaldo_especies.py
============================
Auditoría de solo lectura del respaldo florístico de cada especie aceptada de
`docs/data/flora.json` frente a la WCVP local (`docs/explorador/data/wcvp.json`),
la evidencia subnacional (`docs/explorador/data/evidencia.json`), el Libro Rojo
de los Ecosistemas (`docs/data/ecosistemas_flora.json`), los conteos de
ejemplares de GBIF/PteridoPortal (`data-fuentes/adicionales/` +
`data-curacion/auditoria_taxonomia.csv`) y las claves `gbifID` originales de
`data-fuentes/gbif_venezuela.zip`.

Clasifica las 19.459 especies en una escala realista de 5 niveles (de mayor a
menor respaldo florístico, definida en `NIVELES_RESPALDO`), sin eliminar especies
ni alterar parámetros del pipeline.

Genera:
  - `data-curacion/auditoria_respaldo_especies.csv`
  - `docs/explorador/data/respaldo.json` (sellado con `flora_hash`, solo niveles 4 y 5)
  - Informe reproducible en la salida estándar.

Uso:
  python scripts/auditar_respaldo_especies.py
"""
from __future__ import annotations

import csv
import io
import json
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flora_hash as fh_mod  # noqa: E402
from territorio import AREAS_VENEZUELA, FLAG_DUDOSA  # noqa: E402

try:
    csv.field_size_limit(min(sys.maxsize, 2**31 - 1))
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
FLORA_JSON = ROOT / "docs" / "data" / "flora.json"
WCVP_JSON = ROOT / "docs" / "explorador" / "data" / "wcvp.json"
EVIDENCIA_JSON = ROOT / "docs" / "explorador" / "data" / "evidencia.json"
ECO_FLORA_JSON = ROOT / "docs" / "data" / "ecosistemas_flora.json"
AUDITORIA_TAX_CSV = ROOT / "data-curacion" / "auditoria_taxonomia.csv"
EXCLUIDAS_BIOGEO_CSV = ROOT / "data-curacion" / "gbif_excluidas_filtro_biogeo.csv"
GBIF_HERB_CSV = ROOT / "data-fuentes" / "adicionales" / "gbif_herbario.csv"
PTERIDO_CSV = ROOT / "data-fuentes" / "adicionales" / "pteridoportal_venezuela.csv"
GBIF_ZIP = ROOT / "data-fuentes" / "gbif_venezuela.zip"

OUT_CSV = ROOT / "data-curacion" / "auditoria_respaldo_especies.csv"
OUT_WEB_JSON = ROOT / "docs" / "explorador" / "data" / "respaldo.json"

# Países y territorios vecinos a Venezuela en el esquema TDWG nivel 3
PAISES_VECINOS_TDWG = frozenset({"CLM", "GUY", "BZN", "TRT", "SUR", "FRG"})

# América Latina y el Caribe en el esquema TDWG nivel 3 (para distinguir errores de otro continente)
NEOTROP_TDWG = frozenset({
    "CLM", "GUY", "BZN", "TRT", "SUR", "FRG", "VEN", "VNA",
    "ECU", "PER", "BOL", "BZC", "BZE", "BZL", "BZS", "PAR", "URU",
    "AGE", "AGW", "AGS", "CLC", "CLN", "CLS",
    "PAN", "COS", "NIC", "HON", "ELS", "GUA", "BLZ",
    "MXT", "MXS", "MXG", "MXC", "MXE", "MXN",
    "CUB", "JAM", "HAI", "DOM", "PUE", "LEE", "WIN", "BAH", "NLA", "ARU", "CAY", "SWC", "TCI",
})

CLAVES_ALTITUD = frozenset({"catAlt", "altRef"})
CLAVES_NO_PRESENCIA_ESTADO = frozenset({"catQ", "proQ", "res"})
FLAG_EXTINTO = 1
MAX_GBIF_IDS_POR_FILA = 200

# Escala realista de 5 niveles (única fuente de verdad, evaluada en orden de prioridad)
NIVELES_RESPALDO = [
    {
        "num": 1,
        "codigo": "1_Confirmada_POWO",
        "nombre": "Confirmada por POWO",
        "descripcion": "WCVP/POWO la registra como nativa (VEN/VNA sin duda) o introducida en Venezuela.",
        "regla": lambda c: c["powo_nativa_ven"] or c["powo_introducida_ven"],
    },
    {
        "num": 2,
        "codigo": "2_Respaldada_biblio_VE",
        "nombre": "Respaldada por bibliografía venezolana",
        "descripcion": "Sin POWO en Venezuela, pero citada en alguna obra venezolana (Catálogo 2008, obras regionales, protólogos o Libros Rojos).",
        "regla": lambda c: c["en_biblio_venezolana"],
    },
    {
        "num": 3,
        "codigo": "3_Solo_herbario_plausible",
        "nombre": "Solo herbario, plausible",
        "descripcion": "Sin POWO ni obra venezolana; silvestre con >= 2 ejemplares, >= 1 punto GPS válido y nativa en país vecino.",
        "regla": lambda c: (
            c["bio_idx"] != 3
            and c["n_ejemplares_total"] >= 2
            and c["puntos_gps_validos"] >= 1
            and c["nativa_pais_vecino"]
        ),
    },
    {
        "num": 4,
        "codigo": "4_Por_confirmar",
        "nombre": "Presencia por confirmar",
        "descripcion": "Sin POWO ni obra venezolana; solo herbario en América/sin área (1 ejemplar, sin GPS válido, sin país vecino o cultivada GBIF).",
        "regla": lambda c: not (c["bio_idx"] != 3 and c["fuera_de_america"]),
    },
    {
        "num": 5,
        "codigo": "5_Probable_error_fuera_America",
        "nombre": "Probable error (fuera de América)",
        "descripcion": "Sin POWO ni obra venezolana; silvestre cuya distribución nativa WCVP queda fuera de América Latina y el Caribe.",
        "regla": lambda c: c["bio_idx"] != 3 and c["fuera_de_america"],
    },
]


def clasificar_nivel(ctx: dict) -> dict:
    """Devuelve el descriptor del nivel de respaldo según NIVELES_RESPALDO."""
    for nivel in NIVELES_RESPALDO:
        if nivel["regla"](ctx):
            return nivel
    raise RuntimeError(f"Ningún nivel aplicó para {ctx.get('nombre')}")


def verificar_hashes(flora: dict, wcvp: dict, evidencia: dict, eco_flora: dict) -> str:
    """Comprueba meta.flora_hash en los JSON de entrada y recalcula contra flora.json."""
    calc = fh_mod.flora_hash(flora)
    hashes = {
        "flora.json": (flora.get("meta") or {}).get("flora_hash"),
        "wcvp.json": (wcvp.get("meta") or {}).get("flora_hash"),
        "evidencia.json": (evidencia.get("meta") or {}).get("flora_hash"),
        "ecosistemas_flora.json": (eco_flora.get("meta") or {}).get("flora_hash"),
    }
    desfases = [k for k, v in hashes.items() if not v or v != calc]
    if desfases:
        print(f"[ERROR] Desfase o ausencia de meta.flora_hash (calculado={calc}):", file=sys.stderr)
        for k, v in hashes.items():
            print(f"  - {k}: {v}", file=sys.stderr)
        sys.exit(1)
    return calc


def cargar_ejemplares() -> tuple[dict[str, int], dict[str, int], dict[str, str]]:
    """Lee conteos de GBIF y PteridoPortal y los cruza a powo_id vía auditoria_taxonomia.csv."""
    gbif_n = {}
    with GBIF_HERB_CSV.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            gbif_n[r["nombre"].strip()] = int(float(r["registros_gbif"]))

    pt_n = {}
    with PTERIDO_CSV.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            pt_n[r["nombre"].strip()] = int(float(r["n_registros"]))

    gbif_por_powo: dict[str, int] = defaultdict(int)
    pt_por_powo: dict[str, int] = defaultdict(int)
    gbif_nombre_a_powo: dict[str, str] = {}

    with AUDITORIA_TAX_CSV.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            pid = (r.get("powo_id") or "").strip()
            if not pid or r.get("requiere_revision") == "EXCLUIDA_BIOGEO":
                continue
            nom = r["nombre_excel"].strip()
            fuentes = r.get("fuentes", "")
            if "GBIF" in fuentes and nom in gbif_n:
                gbif_por_powo[pid] += gbif_n[nom]
                gbif_nombre_a_powo[nom] = pid
            if "PteridoPortal" in fuentes and nom in pt_n:
                pt_por_powo[pid] += pt_n[nom]

    return gbif_por_powo, pt_por_powo, gbif_nombre_a_powo


def cargar_gbif_occurrence_keys(gbif_nombre_a_powo: dict[str, str]) -> tuple[dict[str, list[str]], bool]:
    """Extrae gbifID de data-fuentes/gbif_venezuela.zip agrupados por powo_id."""
    if not GBIF_ZIP.exists():
        return {}, False

    keys_por_powo: dict[str, set[str]] = defaultdict(set)
    with zipfile.ZipFile(GBIF_ZIP, "r") as zf:
        csv_names = [n for n in zf.namelist() if n.lower().endswith((".csv", ".txt", ".tsv"))]
        if not csv_names:
            return {}, False
        with zf.open(csv_names[0]) as raw:
            stream = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
            first = stream.readline()
            delim = "\t" if first.count("\t") >= first.count(",") else ","
            stream.seek(0)
            rdr = csv.DictReader(stream, delimiter=delim, quoting=csv.QUOTE_NONE)
            for row in rdr:
                if (row.get("occurrenceStatus") or "PRESENT").strip().upper() == "ABSENT":
                    continue
                if (row.get("basisOfRecord") or "").strip().upper() == "FOSSIL_SPECIMEN":
                    continue
                sp_name = (row.get("species") or "").strip().strip('"')
                pid = gbif_nombre_a_powo.get(sp_name)
                if not pid:
                    continue
                gid = (row.get("gbifID") or "").strip()
                if gid:
                    keys_por_powo[pid].add(gid)

    ordenados = {
        pid: sorted(gids, key=lambda x: (len(x), x))
        for pid, gids in keys_por_powo.items()
    }
    return ordenados, True


def formatear_evidencia_estado(val) -> str:
    """Formatea el valor de una clave estatal de evidencia.json sin fusionar fuentes."""
    if not val:
        return ""
    if isinstance(val, dict):
        return " ".join(f"{st}:{val[st]}" for st in sorted(val))
    if isinstance(val, list):
        if val and isinstance(val[0], list):
            sts = {st for _, st_list in val for st in (st_list or [])}
            return " ".join(sorted(sts))
        return " ".join(sorted(str(x) for x in val))
    return str(val)


def decodificar_areas_wcvp(nat_list, areas: list) -> tuple[str, set[str], bool]:
    """Devuelve texto legible de áreas nativas, conjunto confirmado (sin duda) y bandera VEN dudosa."""
    if not nat_list:
        return "", set(), False
    etiquetas = []
    confirmadas = set()
    ven_dudosa = False
    for item in nat_list:
        idx, flag = (item, 0) if isinstance(item, int) else (item[0], item[1])
        code = areas[idx][0]
        suf = ""
        if flag & FLAG_EXTINTO:
            suf += "(ext)"
        if flag & FLAG_DUDOSA:
            suf += "?"
            if code in AREAS_VENEZUELA:
                ven_dudosa = True
        else:
            confirmadas.add(code)
        etiquetas.append(f"{code}{suf}")
    return " ".join(sorted(set(etiquetas))), confirmadas, ven_dudosa


def formatear_gbif_ids(gids: list[str]) -> tuple[str, bool]:
    """Formatea la lista de gbifIDs respetando el límite por celda."""
    if not gids:
        return "", False
    if len(gids) <= MAX_GBIF_IDS_POR_FILA:
        return "; ".join(gids), False
    extra = len(gids) - MAX_GBIF_IDS_POR_FILA
    return "; ".join(gids[:MAX_GBIF_IDS_POR_FILA]) + f"; ... (+{extra})", True


def detalle_biblio_venezolana(srcs: list[int], e: dict, lr_code: str, en_lre: bool) -> list[str]:
    """Lista los respaldos bibliográficos venezolanos que citan la especie."""
    hits = []
    if 0 in srcs:
        hits.append("Catálogo 2008")
    if e.get("reg"):
        hits.append(f"reg({len(e['reg'])})")
    if e.get("pro"):
        hits.append("protólogo/revisión")
    if lr_code and lr_code != "NE":
        hits.append(f"LR2020({lr_code})")
    elif e.get("lrf"):
        hits.append("LR2020(ficha)")
    if e.get("arb"):
        hits.append("ÁrbolesEndémicos")
    if en_lre:
        hits.append("LRE2010")
    return hits


def construir_motivo(ctx: dict, nivel_num: int, detalle_biblio: list[str]) -> str:
    """Genera una explicación corta y legible del respaldo de la especie."""
    if nivel_num == 1:
        return "POWO nativa en Venezuela" if ctx["powo_nativa_ven"] else "POWO introducida en Venezuela"
    if nivel_num == 2:
        return "; ".join(detalle_biblio)
    if nivel_num == 3:
        return f"{ctx['n_ejemplares_total']} ej., {ctx['puntos_gps_validos']} GPS, nativa en país vecino"
    if nivel_num == 5:
        return f"fuera de América en WCVP; {ctx['n_ejemplares_total']} ej., {ctx['puntos_gps_validos']} GPS"
    if ctx["bio_idx"] == 3:
        return "cultivada solo por GBIF (sin cita en obras venezolanas)"
    razones = []
    if ctx["n_ejemplares_total"] < 2:
        razones.append(f"solo {ctx['n_ejemplares_total']} ejemplar")
    if ctx["puntos_gps_validos"] == 0:
        razones.append("sin GPS válido")
    if not ctx["nativa_pais_vecino"]:
        razones.append("no nativa en país vecino" if ctx["n_areas_wcvp"] else "sin distribución nativa WCVP")
    if not ctx["tiene_evidencia_estado"]:
        razones.append("sin evidencia estatal")
    return ", ".join(razones)


def clave_dudosa(reg: dict) -> tuple:
    """Orden determinista de mayor a menor duda para listar casos prioritarios."""
    return (
        0 if reg["bio_idx"] == 1 else 1,
        reg["puntos_gps_validos"],
        0 if not reg["tiene_evidencia_estado"] else 1,
        0 if not reg["nativa_pais_vecino"] else 1,
        reg["n_ejemplares_total"],
        reg["n_areas_wcvp"],
        reg["nombre"],
    )


def imprimir_top_dudosas(titulo: str, lista: list[dict]) -> None:
    print(f"\n  -- {titulo} (total={len(lista):,}; 20 más dudosas) --")
    for i, r in enumerate(sorted(lista, key=clave_dudosa)[:20], 1):
        areas_txt = r["areas_nativas_wcvp"] or "sin_datos_WCVP"
        if len(areas_txt) > 36:
            areas_txt = areas_txt[:33] + "..."
        print(
            f"  {i:2d}. {r['nombre']} (powo={r['powo_id']}) | {r['fuentes']} | "
            f"gbif={r['n_ejemplares_gbif']}, pt={r['n_ejemplares_pterido']}, gps={r['puntos_gps_validos']} | "
            f"WCVP=[{areas_txt}] | {r['motivo_respaldo']}"
        )


def main() -> None:
    flora = json.loads(FLORA_JSON.read_text(encoding="utf-8"))
    wcvp = json.loads(WCVP_JSON.read_text(encoding="utf-8"))
    evidencia = json.loads(EVIDENCIA_JSON.read_text(encoding="utf-8"))
    eco_flora = json.loads(ECO_FLORA_JSON.read_text(encoding="utf-8"))

    hash_ok = verificar_hashes(flora, wcvp, evidencia, eco_flora)

    meta = flora["meta"]
    spp = flora["species"]
    familias = meta["familias"]
    bio_statuses = meta["bio_statuses"]
    fuentes_nombres = meta["fuentes"]
    areas_wcvp = wcvp["areas"]
    lre_ids = {sid for ids in (eco_flora.get("libroRojo") or {}).values() for sid in ids}

    ev_meta = evidencia.get("meta") or {}
    claves_estado = [
        k for k in (ev_meta.get("fuentes_archivo") or {})
        if k not in CLAVES_ALTITUD
    ]
    claves_presencia_estado = [k for k in claves_estado if k not in CLAVES_NO_PRESENCIA_ESTADO]

    gbif_por_powo, pt_por_powo, gbif_nombre_a_powo = cargar_ejemplares()
    gbif_ids_por_powo, zip_ok = cargar_gbif_occurrence_keys(gbif_nombre_a_powo)

    excluidas_biogeo = 0
    if EXCLUIDAS_BIOGEO_CSV.exists():
        with EXCLUIDAS_BIOGEO_CSV.open(encoding="utf-8-sig", newline="") as fh:
            excluidas_biogeo = sum(1 for _ in csv.DictReader(fh))

    registros = []
    ven_dudosas_wcvp = []
    truncadas_excel = Counter()
    sin_conteo_gbif = []
    sin_conteo_pt = []
    web_avisos = {}

    for s in spp:
        sp_id = s[0]
        sid = str(sp_id)
        fam = familias[s[1]]
        nombre = s[3]
        lr_code = s[7] or "NE"
        pid = str(s[19])
        srcs = sorted(s[20])
        bio_idx = s[23]
        estatus = bio_statuses[bio_idx]
        fuentes_txt = " | ".join(fuentes_nombres[i] for i in srcs)
        fuentes_cortas = "+".join(fuentes_nombres[i].split()[0] for i in srcs)

        e = evidencia["species"].get(sid) or {}
        w = wcvp["taxa"].get(sid) or {}

        n_gbif = gbif_por_powo.get(pid, 0)
        n_pt = pt_por_powo.get(pid, 0)
        if 2 in srcs and n_gbif == 0:
            sin_conteo_gbif.append(nombre)
        if 3 in srcs and n_pt == 0:
            sin_conteo_pt.append(nombre)

        gg = e.get("gg") or {}
        gp = e.get("gp") or {}
        gps_gbif = sum(gg.values())
        gps_pt = sum(gp.values())
        gps_validos = gps_gbif + gps_pt

        cols_estado = {f"est_{k}": formatear_evidencia_estado(e.get(k)) for k in claves_estado}
        tiene_ev_pres = any(bool(e.get(k)) for k in claves_presencia_estado)

        areas_txt, areas_conf, ven_dud = decodificar_areas_wcvp(w.get("nat"), areas_wcvp)
        ven_dict = w.get("ven") or {}
        powo_nativa_ven = bool(areas_conf & AREAS_VENEZUELA)
        powo_introducida_ven = (not powo_nativa_ven) and ("i" in ven_dict.values())
        nativa_vecino = bool(areas_conf & PAISES_VECINOS_TDWG)
        estado_wcvp_ven = "n" if powo_nativa_ven else ("i" if powo_introducida_ven else "")
        en_neotropico = bool(areas_conf & NEOTROP_TDWG) if areas_conf else None
        fuera_america = (en_neotropico is False)

        if ven_dud:
            ven_dudosas_wcvp.append((nombre, pid, fuentes_txt, estatus, areas_txt))

        det_biblio = detalle_biblio_venezolana(srcs, e, lr_code, sp_id in lre_ids)
        en_biblio_ve = bool(det_biblio)

        ctx = {
            "nombre": nombre,
            "bio_idx": bio_idx,
            "powo_nativa_ven": powo_nativa_ven,
            "powo_introducida_ven": powo_introducida_ven,
            "en_biblio_venezolana": en_biblio_ve,
            "tiene_evidencia_estado": tiene_ev_pres,
            "n_ejemplares_total": n_gbif + n_pt,
            "puntos_gps_validos": gps_validos,
            "nativa_pais_vecino": nativa_vecino,
            "n_areas_wcvp": len(areas_conf),
            "fuera_de_america": fuera_america,
        }
        niv = clasificar_nivel(ctx)
        motivo = construir_motivo(ctx, niv["num"], det_biblio)

        gids_txt, trunc = formatear_gbif_ids(gbif_ids_por_powo.get(pid, []))
        if trunc:
            truncadas_excel[niv["num"]] += 1

        if niv["num"] in (4, 5):
            web_avisos[sid] = {
                "n": niv["num"],
                "g": n_gbif,
                "p": n_pt,
                "gps": gps_validos,
                "vec": 1 if nativa_vecino else 0,
                "neo": 0 if fuera_america else (1 if en_neotropico else None),
                "m": motivo,
            }

        registros.append({
            "nombre": nombre,
            "powo_id": pid,
            "familia": fam,
            "estatus": estatus,
            "bio_idx": bio_idx,
            "srcs": set(srcs),
            "fuentes": fuentes_txt,
            "fuentes_cortas": fuentes_cortas,
            "n_ejemplares_gbif": n_gbif,
            "n_ejemplares_pterido": n_pt,
            "n_ejemplares_total": n_gbif + n_pt,
            "puntos_gps_validos": gps_validos,
            "puntos_gps_gbif": gps_gbif,
            "puntos_gps_pterido": gps_pt,
            "cols_estado": cols_estado,
            "tiene_evidencia_estado": tiene_ev_pres,
            "en_biblio_venezolana": en_biblio_ve,
            "biblio_venezolana_detalle": "; ".join(det_biblio),
            "areas_nativas_wcvp": areas_txt,
            "n_areas_wcvp": len(areas_conf),
            "nativa_pais_vecino": nativa_vecino,
            "nativa_en_pais_vecino": "sí" if nativa_vecino else "no",
            "en_neotropico_wcvp": "" if en_neotropico is None else ("sí" if en_neotropico else "no"),
            "estado_wcvp_en_venezuela": estado_wcvp_ven,
            "nivel_num": niv["num"],
            "nivel_respaldo": niv["nombre"],
            "motivo_respaldo": motivo,
            "gbif_occurrence_keys": gids_txt,
        })

    # Escribir CSV
    fieldnames = [
        "nombre", "powo_id", "familia", "estatus", "fuentes",
        "n_ejemplares_gbif", "n_ejemplares_pterido",
        "puntos_gps_validos", "puntos_gps_gbif", "puntos_gps_pterido",
        *[f"est_{k}" for k in claves_estado],
        "tiene_evidencia_estado", "en_biblio_venezolana", "biblio_venezolana_detalle",
        "areas_nativas_wcvp", "nativa_en_pais_vecino", "en_neotropico_wcvp", "estado_wcvp_en_venezuela",
        "nivel_num", "nivel_respaldo", "motivo_respaldo",
        "gbif_occurrence_keys", "decision", "nota_revision",
    ]
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as fh:
        wtr = csv.DictWriter(fh, fieldnames=fieldnames)
        wtr.writeheader()
        for r in registros:
            wtr.writerow({
                "nombre": r["nombre"],
                "powo_id": r["powo_id"],
                "familia": r["familia"],
                "estatus": r["estatus"],
                "fuentes": r["fuentes"],
                "n_ejemplares_gbif": r["n_ejemplares_gbif"],
                "n_ejemplares_pterido": r["n_ejemplares_pterido"],
                "puntos_gps_validos": r["puntos_gps_validos"],
                "puntos_gps_gbif": r["puntos_gps_gbif"],
                "puntos_gps_pterido": r["puntos_gps_pterido"],
                **r["cols_estado"],
                "tiene_evidencia_estado": "sí" if r["tiene_evidencia_estado"] else "no",
                "en_biblio_venezolana": "sí" if r["en_biblio_venezolana"] else "no",
                "biblio_venezolana_detalle": r["biblio_venezolana_detalle"],
                "areas_nativas_wcvp": r["areas_nativas_wcvp"],
                "nativa_en_pais_vecino": r["nativa_en_pais_vecino"],
                "en_neotropico_wcvp": r["en_neotropico_wcvp"],
                "estado_wcvp_en_venezuela": r["estado_wcvp_en_venezuela"],
                "nivel_num": r["nivel_num"],
                "nivel_respaldo": r["nivel_respaldo"],
                "motivo_respaldo": r["motivo_respaldo"],
                "gbif_occurrence_keys": r["gbif_occurrence_keys"],
                "decision": "",
                "nota_revision": "",
            })

    # Escribir derivado web sellado (solo niveles 4 y 5)
    por_nivel = Counter(r["nivel_num"] for r in registros)
    payload_web = fh_mod.sellar({
        "meta": {
            "fuente": "scripts/auditar_respaldo_especies.py",
            "niveles": {str(n["num"]): n["nombre"] for n in NIVELES_RESPALDO},
            "conteos": {str(n["num"]): por_nivel[n["num"]] for n in NIVELES_RESPALDO},
            "total_avisos": len(web_avisos),
        },
        "species": web_avisos,
    }, h=hash_ok)
    OUT_WEB_JSON.write_text(json.dumps(payload_web, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # Informe reproducible
    print("=" * 78)
    print("AUDITORÍA DE RESPALDO FLORÍSTICO (5 NIVELES REALISTAS)")
    print("=" * 78)
    print(f"meta.flora_hash verificado: {hash_ok}")
    print(f"CSV escrito : {OUT_CSV.relative_to(ROOT)} ({len(registros):,} filas)")
    print(f"JSON escrito: {OUT_WEB_JSON.relative_to(ROOT)} ({len(web_avisos):,} especies con aviso)")
    print(f"gbif_occurrence_keys: {'cargadas de ' + GBIF_ZIP.name if zip_ok else 'NO disponible'}"
          f" | tope por celda={MAX_GBIF_IDS_POR_FILA} (truncadas: {dict(truncadas_excel) or 'ninguna'})")
    print(f"Ya excluidas por filtro neotropical vigente (gbif_excluidas_filtro_biogeo.csv): {excluidas_biogeo:,}")
    if sin_conteo_gbif or sin_conteo_pt:
        print(f"[AVISO] Sin conteo de ejemplares -> GBIF={len(sin_conteo_gbif)}, Pterido={len(sin_conteo_pt)}")

    print("\n--- ESCALA DE 5 NIVELES (NIVELES_RESPALDO) ---")
    for n in NIVELES_RESPALDO:
        print(f"  {n['num']}. {n['nombre']:<40s} : {por_nivel[n['num']]:>6,}  ({n['descripcion']})")

    n_powo_nat = sum(1 for r in registros if r["nivel_num"] == 1 and r["estado_wcvp_en_venezuela"] == "n")
    n_powo_int = sum(1 for r in registros if r["nivel_num"] == 1 and r["estado_wcvp_en_venezuela"] == "i")
    print("\n--- COMPROBACIÓN DE TOTALES ---")
    print(f"  Total especies flora.json : {len(spp):,}")
    print(f"  Suma de los 5 niveles     : {sum(por_nivel.values()):,} ({'OK' if sum(por_nivel.values()) == len(spp) == 19459 else 'DIFIERE'})")
    print(f"  Nivel 1 POWO              : {por_nivel[1]:,} (nativas VEN/VNA = {n_powo_nat:,} [{'OK = 16.397' if n_powo_nat == 16397 else 'DIFIERE'}], introducidas = {n_powo_int:,})")
    print(f"  Nota VEN/VNA dudosa (flag=2 en wcvp.json): {len(ven_dudosas_wcvp)}")
    for nom, pid, fnt, est, ar in ven_dudosas_wcvp:
        print(f"    * {nom} (powo={pid}) | {est} | {fnt} | areas=[{ar}]")

    print("\n--- RECUENTO POR NIVEL x ESTATUS x ¿TIENE ESTADO? ---")
    por_ne = Counter((r["nivel_num"], r["nivel_respaldo"], r["estatus"], "con estado" if r["tiene_evidencia_estado"] else "sin estado") for r in registros)
    for (num, nom, est, ev_txt), cnt in sorted(por_ne.items()):
        print(f"  {num}. {nom:<38s} | {est:<35s} | {ev_txt:<10s} : {cnt:>6,}")

    print("\n--- RECUENTO POR NIVEL x COMBINACIÓN DE FUENTES ---")
    por_nf = Counter((r["nivel_num"], r["fuentes_cortas"]) for r in registros)
    for (num, fnt), cnt in sorted(por_nf.items(), key=lambda x: (x[0][0], -x[1], x[0][1])):
        print(f"  Nivel {num} | {fnt:<30s} : {cnt:>6,}")

    n4 = [r for r in registros if r["nivel_num"] == 4]
    n5 = [r for r in registros if r["nivel_num"] == 5]
    imprimir_top_dudosas("Nivel 5: Probable error (fuera de América en WCVP)", n5)
    imprimir_top_dudosas("Nivel 4: Presencia en Venezuela por confirmar", n4)


if __name__ == "__main__":
    main()
