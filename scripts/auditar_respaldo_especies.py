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

Clasifica cada especie en una escala de 4 niveles de respaldo de su presencia en
Venezuela (definida en `NIVELES_RESPALDO`), sin eliminar especies ni alterar
parámetros del pipeline:
  1. Reconocida por POWO (nativa o introducida en VEN/VNA).
  2. Documentada en Venezuela, fuera de POWO: por una obra venezolana y/o por
     ejemplares de herbario suficientes (columna `documentacion`: obra, herbario
     u obra y herbario). Un ejemplar es evidencia primaria y las obras se basan
     en ejemplares: por eso van en el mismo nivel.
  3. Registro de herbario sin corroborar.
  4. Fuera de su área conocida (la WCVP no la da nativa en la región neotropical).
  5. Cuestionada por la bibliografía (decisión del autor, 2026-12-12): el Nuevo Catálogo excluye el
     nombre, o una revisión dice que está mal aplicado en Venezuela o excluye la especie (`scripts/nombres_cuestionados.py`), y ninguna obra POSTERIOR a esa afirmación
     documenta la especie en Venezuela. La afirmación anula como respaldo al herbario y a las obras
     anteriores o del mismo año; se evalúa justo después del nivel 1 (POWO manda). Un «registro
     dudoso» del Catálogo no lleva al nivel 5: solo impide que el herbario baste para el nivel 2.
Las fuentes siguen por separado en sus columnas: el nivel es un resumen.

Además asigna el estatus «Por confirmar» (decisión del autor, 2026-12-08): especie «Nativa» solo por
defecto (sin estatus WCVP en Venezuela), con respaldo de nivel 3 y que POWO da nativa solo fuera de
`territorio.ZONA_CERCANA`, o con respaldo de nivel 5 (presencia cuestionada por la bibliografía), o de nivel 3 con un registro que el Catálogo da como dudoso. Es lo único que escribe en `flora.json` (campo 23 y `meta.por_confirmar`)
y en `mega_flora_venezuela_valida.csv`; ids y sello `flora_hash` no cambian. Lista de revisión de las
nativas de área lejana, con la decisión del autor: `data-curacion/revision_nativas_area_lejana.csv`.

Genera:
  - `data-curacion/auditoria_respaldo_especies.csv` (conserva `decision` y
    `nota_revision` del autor al regenerarse, por `powo_id`)
  - `docs/explorador/data/respaldo.json` (sellado con `flora_hash`): nivel de cada especie;
    lista las de nivel distinto de `NIVEL_POR_DEFECTO` (1), que la web toma para las demás
  - Informe reproducible en la salida estándar.

Se ejecuta en los flujos de `actualizar_portal.py`, tras `build_explorador_data.py`.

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
import nombres_cuestionados as nq  # noqa: E402
import leer_gbif  # noqa: E402  (lectura única de GBIF)
from territorio import AREAS_VENEZUELA, FLAG_DUDOSA, PAISES_VECINOS, ZONA_CERCANA, areas_neotropicales, nombre_area  # noqa: E402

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

PROTOLOGOS_CSV = ROOT / "data-curacion" / "protologos_ubicacion.csv"
OBRAS_JSON = ROOT / "docs" / "explorador" / "data" / "obras.json"
# Año de las fuentes venezolanas que no llevan cita propia (para la regla cronológica del nivel 5)
ANIO_FUENTE = {"Catálogo 2008": 2008, "LR2020": 2020, "LR2020(ficha)": 2020, "ÁrbolesEndémicos": 2022, "LRE2010": 2010}
OUT_CSV = ROOT / "data-curacion" / "auditoria_respaldo_especies.csv"
OUT_WEB_JSON = ROOT / "docs" / "explorador" / "data" / "respaldo.json"
MEGA_CSV = ROOT / "data-curacion" / "mega_flora_venezuela_valida.csv"
# Nativas (sin estatus WCVP en Venezuela) que POWO da nativas solo fuera de territorio.ZONA_CERCANA,
# con su decisión (decisión del autor, 2026-12-08). La columna `decision` del autor manda:
# «nativa» la deja Nativa; «por_confirmar» la marca Por confirmar aunque tenga otro nivel.
REVISION_LEJANAS_CSV = ROOT / "data-curacion" / "revision_nativas_area_lejana.csv"
BIO_NATIVA = 1
BIO_POR_CONFIRMAR = 4      # flora.json → meta.bio_statuses[4] = «Por confirmar» (build_web_data.py)

MIN_EJEMPLARES_HERBARIO = 2   # mismo umbral que MIN_EJEMPLARES_GBIF (altitud de respaldo)
MIN_GPS_HERBARIO = 1

CLAVES_ALTITUD = frozenset({"catAlt", "altRef"})
# catQ/proQ: dudosos («?»); res: auditoría; hgc/proC: plantas cultivadas (ejemplar de GBIF o material de una
# revisión), que documentan el cultivo en ese estado, no la presencia silvestre (decisión del autor, 2026-12-08)
CLAVES_NO_PRESENCIA_ESTADO = frozenset({"catQ", "proQ", "res", "hgc", "hpc", "proC", "regc"})
FLAG_EXTINTO = 1
MAX_GBIF_IDS_POR_FILA = 200

# Escala de 4 niveles (única fuente de verdad, evaluada en orden de prioridad)
NIVELES_RESPALDO = [
    {
        "num": 1,
        "nombre": "Reconocida por POWO",
        "descripcion": "WCVP/POWO la registra como nativa (VEN/VNA, sin marca de duda) o introducida en Venezuela.",
        "regla": lambda c: c["powo_nativa_ven"] or c["powo_introducida_ven"],
    },
    {
        "num": 5,
        "nombre": "Cuestionada por la bibliografía",
        "descripcion": (
            "El Nuevo Catálogo excluye el nombre, o una revisión dice que está mal aplicado en Venezuela o "
            "excluye la especie, y ninguna obra posterior la documenta en Venezuela."
        ),
        "regla": lambda c: c["cuestionada"],
    },
    {
        "num": 2,
        "nombre": "Documentada en Venezuela, fuera de POWO",
        "descripcion": (
            "POWO no la registra en Venezuela, pero la documenta una obra venezolana (Catálogo 2008, "
            "obras regionales, protólogos, Libros Rojos) o el herbario (silvestre con "
            f">= {MIN_EJEMPLARES_HERBARIO} ejemplares, >= {MIN_GPS_HERBARIO} punto GPS válido y nativa en un país vecino según la WCVP, "
            "sin que la bibliografía cuestione el nombre en Venezuela: nivel 5)."
        ),
        "regla": lambda c: bool(c["documentacion"]),
    },
    {
        "num": 3,
        "nombre": "Registro de herbario sin corroborar",
        "descripcion": (
            "La documentan solo ejemplares de herbario que ninguna otra fuente corrobora y que no alcanzan el umbral "
            "del nivel 2 (1 ejemplar, sin GPS válido, no nativa en un país vecino, registro que el Catálogo da como "
            "dudoso o cultivada solo según GBIF)."
        ),
        "regla": lambda c: not (c["bio_idx"] != 3 and c["fuera_region"]),
    },
    {
        "num": 4,
        "nombre": "Fuera de su área conocida",
        "descripcion": "Solo herbario, y la WCVP no la registra como nativa en la región neotropical (Sudamérica, Centroamérica, Caribe y México).",
        "regla": lambda c: c["bio_idx"] != 3 and c["fuera_region"],
    },
]
NIVEL_POR_DEFECTO = 1   # respaldo.json solo lista las especies de otro nivel
NIVELES_AVISO = (3, 4, 5)   # los que la web marca con aviso (config.js → RESPALDO_NIVELES[n].aviso)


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
            rdr = leer_gbif.lector(stream, delim)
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
            sts = {st for _, st_list, *_ in val for st in (st_list or [])}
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
    elif e.get("proC"):
        hits.append("revisión (material cultivado)")
    if not e.get("reg") and e.get("regcO"):
        hits.append(f"reg cultivada({len(e['regcO'])})")
    if lr_code and lr_code != "NE":
        hits.append(f"LR2020({lr_code})")
    elif e.get("lrf"):
        hits.append("LR2020(ficha)")
    if e.get("arb"):
        hits.append("ÁrbolesEndémicos")
    if en_lre:
        hits.append("LRE2010")
    return hits


def anio_texto(t: str) -> int | None:
    """Año de una obra de obras.json («2014», «2023 [2025]» → 2025)."""
    import re
    m = re.search(r"(\d{4})(?:\s*\[(\d{4})\])?", str(t or ""))
    return int(m.group(2) or m.group(1)) if m else None


def respaldos_fechados(srcs, e, lr_code, en_lre, pro_por_pid, pid, anio_obra) -> list[tuple[str, int, list]]:
    """Fuentes venezolanas que documentan la especie, con su año y su referencia para la web
    ([tipo, valor]: «ref» = clave de config.js → REFS, «obra» = id de obras.json, «cita» = cita completa)."""
    out = []
    for etiqueta in detalle_biblio_venezolana(srcs, e, lr_code, en_lre):
        if etiqueta in ANIO_FUENTE:
            ref = {"Catálogo 2008": "catalogo", "LR2020": "libroRojo", "LR2020(ficha)": "libroRojo",
                   "ÁrbolesEndémicos": "arbolesEndemicos", "LRE2010": "libroRojoEco"}[etiqueta]
            out.append((etiqueta, ANIO_FUENTE[etiqueta], ["ref", ref]))
        elif etiqueta.startswith("LR2020("):
            out.append((etiqueta, 2020, ["ref", "libroRojo"]))
    for oid, _est, *_ in (e.get("reg") or []) + (e.get("regcO") or []):
        a = anio_obra.get(oid)
        if a is None:
            sys.exit(f"[ERROR] obras.json: sin año para la obra {oid}")
        out.append((f"obra:{oid}", a, ["obra", oid]))
    for cita, a in pro_por_pid.get(pid, []):
        out.append((cita, a, ["cita", cita]))
    return out


def construir_motivo(ctx: dict, nivel_num: int, detalle_biblio: list[str]) -> str:
    """Genera una explicación corta y legible del respaldo de la especie."""
    if nivel_num == 5:
        return "; ".join(f"{'Nuevo Catálogo (Hokche et al. 2008)' if a['obra'] == 'catalogo' else a['obra']}"
                         f"{', p. ' + str(a['pagina']) if a['pagina'] else ''}: {a['clase'].replace('_', ' ')}"
                         for a in ctx["afirmaciones"])
    if nivel_num == 1:
        return "POWO nativa en Venezuela" if ctx["powo_nativa_ven"] else "POWO introducida en Venezuela"
    if nivel_num == 2:
        partes = list(detalle_biblio)
        if ctx["herbario_suficiente"]:
            partes.append(f"herbario: {ctx['n_ejemplares_total']} ej., {ctx['puntos_gps_validos']} GPS, nativa en país vecino")
        return "; ".join(partes)
    if nivel_num == 4:
        return f"no nativa en la región neotropical según la WCVP; {ctx['n_ejemplares_total']} ej., {ctx['puntos_gps_validos']} GPS"
    if ctx["bio_idx"] == 3:
        return "cultivada solo por GBIF (sin cita en obras venezolanas)"
    razones = []
    if ctx.get("mal_aplicado"):
        firmes = [a for a in ctx["afirmaciones"] if a["clase"] in nq.CLASES_FIRMES]
        razones.append("una obra posterior la documenta, pero la bibliografía cuestionó el nombre" if firmes
                       else "el Nuevo Catálogo da el registro de Venezuela como dudoso")
    if ctx["n_ejemplares_total"] < MIN_EJEMPLARES_HERBARIO:
        razones.append(f"solo {ctx['n_ejemplares_total']} ejemplar")
    if ctx["puntos_gps_validos"] < MIN_GPS_HERBARIO:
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


def leer_decisiones_previas() -> dict[str, dict]:
    """decision y nota_revision del autor en el CSV anterior, por powo_id (se conservan al regenerar)."""
    if not OUT_CSV.exists():
        return {}
    previas = {}
    with OUT_CSV.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            dec, nota = (r.get("decision") or "").strip(), (r.get("nota_revision") or "").strip()
            if dec or nota:
                previas[r["powo_id"]] = {"decision": dec, "nota_revision": nota, "nombre": r.get("nombre", "")}
    return previas


def aplicar_por_confirmar(flora: dict, cambios_bio: dict, lejanas: list) -> None:
    """Escribe el estatus «Por confirmar» en flora.json (campo 23 y meta.por_confirmar) y en
    mega_flora_venezuela_valida.csv, y la lista de revisión de las nativas de área lejana. No cambia
    ids ni powo_id: el sello flora_hash no se altera."""
    meta = flora["meta"]
    if len(meta["bio_statuses"]) <= BIO_POR_CONFIRMAR:
        sys.exit("[ERROR] flora.json no tiene el estatus «Por confirmar»: ejecute build_web_data.py.")
    for s in flora["species"]:
        if s[0] in cambios_bio:
            s[23] = cambios_bio[s[0]]
    n_pc = sum(1 for s in flora["species"] if s[23] == BIO_POR_CONFIRMAR)
    meta["por_confirmar"] = {
        "especies": n_pc,
        "zona_cercana": sorted(ZONA_CERCANA),
        "zona_cercana_nombres": sorted(nombre_area(c, c) for c in ZONA_CERCANA),
        "fuente": "scripts/auditar_respaldo_especies.py",
    }
    FLORA_JSON.write_text(json.dumps(flora, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    etiquetas = {s[0]: meta["bio_statuses"][s[23]] for s in flora["species"]}
    if MEGA_CSV.exists():
        with MEGA_CSV.open(encoding="utf-8-sig", newline="") as fh:
            rd = csv.DictReader(fh)
            campos, filas = rd.fieldnames, list(rd)
        for r in filas:
            r["estatus_biogeografico"] = etiquetas.get(int(r["id"]), r["estatus_biogeografico"])
        with MEGA_CSV.open("w", encoding="utf-8-sig", newline="") as fh:
            wtr = csv.DictWriter(fh, fieldnames=campos)
            wtr.writeheader()
            wtr.writerows(filas)

    campos_rev = ["nombre", "powo_id", "familia", "areas_nativas_wcvp", "nivel_respaldo", "documentacion",
                  "biblio_venezolana_detalle", "n_ejemplares", "puntos_gps_validos", "estatus_asignado",
                  "decision", "nota_revision"]
    with REVISION_LEJANAS_CSV.open("w", encoding="utf-8-sig", newline="") as fh:
        wtr = csv.DictWriter(fh, fieldnames=campos_rev, extrasaction="ignore")
        wtr.writeheader()
        wtr.writerows(sorted(lejanas, key=lambda r: (r["nivel_respaldo"], r["nombre"])))
    por_niv = Counter((r["nivel_respaldo"], r["estatus_asignado"]) for r in lejanas)
    print(f"Estatus «Por confirmar»: {n_pc:,} especies en flora.json ({len(cambios_bio):,} cambios en esta ejecución). "
          f"Nativas de área lejana (fuera de ZONA_CERCANA): {len(lejanas):,} -> {dict(por_niv)} "
          f"[{REVISION_LEJANAS_CSV.relative_to(ROOT)}]")


def main() -> None:
    for req in (GBIF_HERB_CSV, PTERIDO_CSV, AUDITORIA_TAX_CSV):
        if not req.exists():
            sys.exit(f"[ERROR] Falta {req.relative_to(ROOT)} (se genera en el flujo «base»).")
    decisiones_previas = leer_decisiones_previas()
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
    region_neotropical = areas_neotropicales(areas_wcvp)
    lre_ids = {sid for ids in (eco_flora.get("libroRojo") or {}).values() for sid in ids}

    ev_meta = evidencia.get("meta") or {}
    claves_estado = [
        k for k in (ev_meta.get("fuentes_archivo") or {})
        if k not in CLAVES_ALTITUD
    ]
    claves_presencia_estado = [k for k in claves_estado if k not in CLAVES_NO_PRESENCIA_ESTADO]

    gbif_por_powo, pt_por_powo, gbif_nombre_a_powo = cargar_ejemplares()
    gbif_ids_por_powo, zip_ok = cargar_gbif_occurrence_keys(gbif_nombre_a_powo)

    # Especies que el filtro de herbario de build_web_data.py dejó fuera (una fila por nombre de la
    # colección; se cuentan especies POWO distintas, y por colección)
    excluidas_biogeo = 0
    excluidas_especies: set[str] = set()
    excluidas_por_fuente: dict[str, set[str]] = defaultdict(set)
    if EXCLUIDAS_BIOGEO_CSV.exists():
        with EXCLUIDAS_BIOGEO_CSV.open(encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                excluidas_biogeo += 1
                if r.get("powo_id"):
                    excluidas_especies.add(r["powo_id"])
                    excluidas_por_fuente[(r.get("fuente") or "").split(" (")[0]].add(r["powo_id"])

    # Afirmaciones que cuestionan la presencia (Catálogo: excluida o dudosa; revisiones: mal aplicado o
    # excluida), con su año: nombres_cuestionados.py. El ejemplar de herbario es justamente lo que está en
    # duda: con una afirmación, el herbario nunca basta para el nivel 2.
    afirm_por_pid = nq.afirmaciones()
    # Revisiones y protólogos que documentan la especie en un estado (silvestre), con su año
    pro_por_pid: dict[str, list] = defaultdict(list)
    with PROTOLOGOS_CSV.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["estados"].strip() and r.get("cultivada", "") != "si" and r["evidencia"] not in nq.EVIDENCIA_REVISION:
                a = nq.anio_de_cita(r["cita"])
                if a is None:
                    sys.exit(f"[ERROR] protologos_ubicacion.csv: sin año en la cita de {r['nombre_aceptado']}")
                if (r["cita"], a) not in pro_por_pid[r["powo_id"]]:
                    pro_por_pid[r["powo_id"]].append((r["cita"], a))
    anio_obra = {o["id_obra"]: anio_texto(o.get("anio")) for o in json.loads(OBRAS_JSON.read_text(encoding="utf-8"))["obras"]}
    cuestionadas_con_posterior = []

    registros = []
    lejanas = []
    cambios_bio = {}
    decisiones_lejanas = {}
    if REVISION_LEJANAS_CSV.exists():
        with REVISION_LEJANAS_CSV.open(encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                d = (r.get("decision") or "").strip()
                if d not in ("", "nativa", "por_confirmar"):
                    sys.exit(f"[ERROR] {REVISION_LEJANAS_CSV.name}: decisión inválida «{d}» en {r['nombre']}")
                if d or (r.get("nota_revision") or "").strip():
                    decisiones_lejanas[r["powo_id"]] = {"decision": d, "nota_revision": r.get("nota_revision", "")}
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
        # país vecino según la WCVP; las listas nacionales de Colombia y Brasil no se usan aquí: no
        # documentan la presencia en Venezuela (decisión del autor, 2026-12-08; solo notas de endemismo)
        nativa_vecino = bool(areas_conf & PAISES_VECINOS)
        estado_wcvp_ven = "n" if powo_nativa_ven else ("i" if powo_introducida_ven else "")
        en_neotropico = bool(areas_conf & region_neotropical) if areas_conf else None
        fuera_region = (en_neotropico is False)

        if ven_dud:
            ven_dudosas_wcvp.append((nombre, pid, fuentes_txt, estatus, areas_txt))

        det_biblio = detalle_biblio_venezolana(srcs, e, lr_code, sp_id in lre_ids)
        en_biblio_ve = bool(det_biblio)
        # Regla cronológica (nivel 5): la exclusión del propio Catálogo no cuenta si el Catálogo también
        # acepta la especie (otro nombre suyo lleva a ella); una obra posterior a la última afirmación la
        # vuelve a documentar
        afirm = [a for a in afirm_por_pid.get(pid, []) if not (a["obra"] == "catalogo" and 0 in srcs)]
        # Solo las afirmaciones firmes (excluida, mal aplicado) anulan a las obras y llevan al nivel 5; un
        # «registro dudoso» solo impide que el herbario baste para el nivel 2 (decisión del autor, 2026-12-12)
        firmes = [a for a in afirm if a["clase"] in nq.CLASES_FIRMES]
        posteriores = []
        if firmes:
            tope = max(a["anio"] for a in firmes)
            posteriores = [f for f in respaldos_fechados(srcs, e, lr_code, sp_id in lre_ids, pro_por_pid, pid, anio_obra)
                           if f[1] > tope]
        cuestionada = bool(firmes) and not posteriores
        herbario_suficiente = (
            bio_idx != 3
            and not afirm
            and n_gbif + n_pt >= MIN_EJEMPLARES_HERBARIO
            and gps_validos >= MIN_GPS_HERBARIO
            and nativa_vecino
        )
        documentacion = " y ".join(t for t, ok in (("obra", en_biblio_ve), ("herbario", herbario_suficiente)) if ok)

        ctx = {
            "nombre": nombre,
            "bio_idx": bio_idx,
            "powo_nativa_ven": powo_nativa_ven,
            "powo_introducida_ven": powo_introducida_ven,
            "documentacion": documentacion,
            "herbario_suficiente": herbario_suficiente,
            "tiene_evidencia_estado": tiene_ev_pres,
            "n_ejemplares_total": n_gbif + n_pt,
            "puntos_gps_validos": gps_validos,
            "nativa_pais_vecino": nativa_vecino,
            "mal_aplicado": bool(afirm),
            "cuestionada": cuestionada,
            "afirmaciones": afirm,
            "n_areas_wcvp": len(areas_conf),
            "fuera_region": fuera_region,
        }
        niv = clasificar_nivel(ctx)
        motivo = construir_motivo(ctx, niv["num"], det_biblio)
        if afirm and posteriores:
            cuestionadas_con_posterior.append((nombre, niv["num"], afirm, posteriores))

        # Estatus «Por confirmar» (decisión del autor, 2026-12-08): «Nativa» solo por defecto (sin estatus
        # WCVP en Venezuela), POWO la da nativa solo fuera de la zona cercana y su respaldo es de nivel 3
        # (ejemplares de herbario sin corroborar). Se parte del estatus de build_web_data (1), nunca de otro.
        nativa_cercana = bool(areas_conf & ZONA_CERCANA)
        lejana = (bio_idx in (BIO_NATIVA, BIO_POR_CONFIRMAR) and not powo_nativa_ven and not powo_introducida_ven
                  and bool(areas_conf) and not nativa_cercana)
        dec_lejana = decisiones_lejanas.get(pid, {}).get("decision", "")
        # Nivel 5: una especie «Nativa» solo por defecto cuya presencia cuestiona la bibliografía
        # y nivel 3 con un registro que el Catálogo da como dudoso (decisión del autor, 2026-12-12)
        dudosa_sin_corroborar = niv["num"] == 3 and any(a["clase"] == "dudosa" for a in afirm)
        cuestionada_nativa = ((niv["num"] == 5 or dudosa_sin_corroborar) and bio_idx in (BIO_NATIVA, BIO_POR_CONFIRMAR)
                              and not powo_nativa_ven and not powo_introducida_ven)
        if cuestionada_nativa:
            bio_nuevo = BIO_NATIVA if dec_lejana == "nativa" else BIO_POR_CONFIRMAR
        if lejana and not cuestionada_nativa:
            pc = dec_lejana == "por_confirmar" or (niv["num"] == 3 and dec_lejana != "nativa")
            bio_nuevo = BIO_POR_CONFIRMAR if pc else BIO_NATIVA
            lejanas.append({"nombre": nombre, "powo_id": pid, "familia": fam,
                            "nivel_respaldo": niv["num"], "documentacion": documentacion,
                            "biblio_venezolana_detalle": "; ".join(det_biblio),
                            "areas_nativas_wcvp": areas_txt, "n_ejemplares": n_gbif + n_pt,
                            "puntos_gps_validos": gps_validos,
                            "estatus_asignado": bio_statuses[bio_nuevo],
                            **decisiones_lejanas.get(pid, {"decision": "", "nota_revision": ""})})
        elif not cuestionada_nativa:
            bio_nuevo = BIO_NATIVA if bio_idx == BIO_POR_CONFIRMAR else bio_idx
        if bio_nuevo != bio_idx:
            cambios_bio[sp_id] = bio_nuevo
            estatus = bio_statuses[bio_nuevo]

        gids_txt, trunc = formatear_gbif_ids(gbif_ids_por_powo.get(pid, []))
        if trunc:
            truncadas_excel[niv["num"]] += 1

        if niv["num"] != NIVEL_POR_DEFECTO or afirm:
            web_avisos[sid] = {
                "n": niv["num"],
                "g": n_gbif,
                "p": n_pt,
                "gps": gps_validos,
                "vec": 1 if nativa_vecino else 0,
                "neo": 0 if fuera_region else (1 if en_neotropico else None),
                "m": motivo,
                **({"d": documentacion} if documentacion else {}),
                # afirmaciones que cuestionan la presencia: [clase, obra («catalogo» o cita), año, página,
                # texto, nombre]; y las obras posteriores que la documentan ([tipo, valor], ver respaldos_fechados)
                **({"q": [[a["clase"], a["obra"], a["anio"], a["pagina"], a["texto"], a["nombre"]] for a in afirm]}
                   if afirm else {}),
                **({"qp": [f[2] for f in posteriores]} if posteriores else {}),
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
            "documentacion": documentacion,
            "biblio_venezolana_detalle": "; ".join(det_biblio),
            "areas_nativas_wcvp": areas_txt,
            "n_areas_wcvp": len(areas_conf),
            "nativa_pais_vecino": nativa_vecino,
            "nativa_en_pais_vecino": "sí" if nativa_vecino else "no",
            "nombre_mal_aplicado_en_venezuela": "; ".join(
                f"{'Catálogo 2008' if a['obra'] == 'catalogo' else a['obra'][:60]} ({a['anio']}): {a['clase']}" for a in afirm),
            "obras_posteriores": "; ".join(f[0] for f in posteriores),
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
        "tiene_evidencia_estado", "documentacion", "biblio_venezolana_detalle",
        "areas_nativas_wcvp", "nativa_en_pais_vecino",
        "nombre_mal_aplicado_en_venezuela", "obras_posteriores", "en_neotropico_wcvp", "estado_wcvp_en_venezuela",
        "nivel_num", "nivel_respaldo", "motivo_respaldo",
        "gbif_occurrence_keys", "decision", "nota_revision",
    ]
    pids_actuales = {r["powo_id"] for r in registros}
    decisiones_huerfanas = {p: d for p, d in decisiones_previas.items() if p not in pids_actuales}
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as fh:
        wtr = csv.DictWriter(fh, fieldnames=fieldnames)
        wtr.writeheader()
        for r in registros:
            previa = decisiones_previas.get(r["powo_id"], {})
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
                "documentacion": r["documentacion"],
                "biblio_venezolana_detalle": r["biblio_venezolana_detalle"],
                "areas_nativas_wcvp": r["areas_nativas_wcvp"],
                "nativa_en_pais_vecino": r["nativa_en_pais_vecino"],
                "nombre_mal_aplicado_en_venezuela": r["nombre_mal_aplicado_en_venezuela"],
                "obras_posteriores": r["obras_posteriores"],
                "en_neotropico_wcvp": r["en_neotropico_wcvp"],
                "estado_wcvp_en_venezuela": r["estado_wcvp_en_venezuela"],
                "nivel_num": r["nivel_num"],
                "nivel_respaldo": r["nivel_respaldo"],
                "motivo_respaldo": r["motivo_respaldo"],
                "gbif_occurrence_keys": r["gbif_occurrence_keys"],
                "decision": previa.get("decision", ""),
                "nota_revision": previa.get("nota_revision", ""),
            })

    # Escribir derivado web sellado (nivel de cada especie; las de NIVEL_POR_DEFECTO no se listan)
    por_nivel = Counter(r["nivel_num"] for r in registros)
    payload_web = fh_mod.sellar({
        "meta": {
            "fuente": "scripts/auditar_respaldo_especies.py",
            "niveles": {str(n["num"]): n["nombre"] for n in NIVELES_RESPALDO},
            "conteos": {str(n["num"]): por_nivel[n["num"]] for n in NIVELES_RESPALDO},
            "nivel_por_defecto": NIVEL_POR_DEFECTO,
            "niveles_aviso": list(NIVELES_AVISO),
            # Criterio del nivel 2 por herbario (lo cita «Fuentes y método»)
            "umbral_herbario": {"ejemplares": MIN_EJEMPLARES_HERBARIO, "gps": MIN_GPS_HERBARIO},
            "paises_vecinos": sorted(nombre_area(c, c) for c in PAISES_VECINOS),
            "excluidas_filtro_herbario": {
                "especies": len(excluidas_especies),
                "por_coleccion": {k: len(v) for k, v in sorted(excluidas_por_fuente.items())},
                "archivo": "data-curacion/gbif_excluidas_filtro_biogeo.csv",
            },
        },
        "species": web_avisos,
    }, h=hash_ok)
    OUT_WEB_JSON.write_text(json.dumps(payload_web, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    aplicar_por_confirmar(flora, cambios_bio, lejanas)

    # Informe reproducible
    print("=" * 78)
    print(f"AUDITORÍA DE RESPALDO FLORÍSTICO ({len(NIVELES_RESPALDO)} NIVELES)")
    print("=" * 78)
    print(f"meta.flora_hash verificado: {hash_ok}")
    print(f"CSV escrito : {OUT_CSV.relative_to(ROOT)} ({len(registros):,} filas; "
          f"{sum(1 for p in decisiones_previas if p in pids_actuales):,} decisiones del autor conservadas)")
    if decisiones_huerfanas:
        print(f"[AVISO] {len(decisiones_huerfanas)} decisiones del autor sin especie en flora.json (no se escriben):")
        for p, d in sorted(decisiones_huerfanas.items()):
            print(f"    * {d['nombre']} (powo={p}): {d['decision']} | {d['nota_revision']}")
    print(f"JSON escrito: {OUT_WEB_JSON.relative_to(ROOT)} ({len(web_avisos):,} especies de nivel distinto de {NIVEL_POR_DEFECTO})")
    print(f"gbif_occurrence_keys: {'cargadas de ' + GBIF_ZIP.name if zip_ok else 'NO disponible'}"
          f" | tope por celda={MAX_GBIF_IDS_POR_FILA} (truncadas: {dict(truncadas_excel) or 'ninguna'})")
    print(f"Excluidas por el filtro de herbario (gbif_excluidas_filtro_biogeo.csv): {excluidas_biogeo:,} filas, "
          f"{len(excluidas_especies):,} especies ({ {k: len(v) for k, v in sorted(excluidas_por_fuente.items())} })")
    if sin_conteo_gbif or sin_conteo_pt:
        print(f"[AVISO] Sin conteo de ejemplares -> GBIF={len(sin_conteo_gbif)}, Pterido={len(sin_conteo_pt)}")

    print("\n--- ESCALA (NIVELES_RESPALDO) ---")
    for n in NIVELES_RESPALDO:
        print(f"  {n['num']}. {n['nombre']:<42s} : {por_nivel[n['num']]:>6,}  ({n['descripcion']})")
    por_doc = Counter(r["documentacion"] for r in registros if r["nivel_num"] == 2)
    for doc, cnt in sorted(por_doc.items()):
        print(f"       nivel 2, documentada por {doc:<16s}: {cnt:>6,}")
    con_afirm = [r for r in registros if r["nombre_mal_aplicado_en_venezuela"]]
    print(f"  Especies con una afirmación que cuestiona su presencia: {len(con_afirm):,} "
          f"(por nivel: {dict(sorted(Counter(r['nivel_num'] for r in con_afirm).items()))}); "
          f"documentadas por una obra posterior: {len(cuestionadas_con_posterior):,}")
    for nom, n, af, po in sorted(cuestionadas_con_posterior):
        print(f"    * {nom} (nivel {n}): {'; '.join(str(a['anio']) + ' ' + a['clase'] for a in af)} | posterior: "
              f"{'; '.join(f[0][:50] + ' (' + str(f[1]) + ')' for f in po)}")

    # Control independiente: el nivel 1 «nativa» debe coincidir con la fuente WCVP de flora.json (campo 20)
    n_src_wcvp = sum(1 for s in spp if 1 in s[20])
    n_powo_nat = sum(1 for r in registros if r["nivel_num"] == 1 and r["estado_wcvp_en_venezuela"] == "n")
    n_powo_int = sum(1 for r in registros if r["nivel_num"] == 1 and r["estado_wcvp_en_venezuela"] == "i")
    suma = sum(por_nivel.values())
    print("\n--- COMPROBACIÓN DE TOTALES ---")
    print(f"  Total especies flora.json : {len(spp):,}")
    print(f"  Suma de los niveles       : {suma:,} ({'OK' if suma == len(spp) else 'DIFIERE'})")
    print(f"  Nivel 1 POWO              : {por_nivel[1]:,} (nativas VEN/VNA = {n_powo_nat:,}; "
          f"fuente WCVP en flora.json = {n_src_wcvp:,} [{'OK' if n_powo_nat == n_src_wcvp else 'DIFIERE'}]; introducidas = {n_powo_int:,})")
    print(f"  Nota VEN/VNA dudosa (flag=2 en wcvp.json): {len(ven_dudosas_wcvp)}")
    for nom, pid, fnt, est, ar in ven_dudosas_wcvp:
        print(f"    * {nom} (powo={pid}) | {est} | {fnt} | areas=[{ar}]")

    print("\n--- RECUENTO POR NIVEL x ESTATUS x ¿TIENE ESTADO? ---")
    por_ne = Counter((r["nivel_num"], r["nivel_respaldo"], r["estatus"], "con estado" if r["tiene_evidencia_estado"] else "sin estado") for r in registros)
    for (num, nom, est, ev_txt), cnt in sorted(por_ne.items()):
        print(f"  {num}. {nom:<40s} | {est:<35s} | {ev_txt:<10s} : {cnt:>6,}")

    print("\n--- RECUENTO POR NIVEL x COMBINACIÓN DE FUENTES ---")
    por_nf = Counter((r["nivel_num"], r["fuentes_cortas"]) for r in registros)
    for (num, fnt), cnt in sorted(por_nf.items(), key=lambda x: (x[0][0], -x[1], x[0][1])):
        print(f"  Nivel {num} | {fnt:<30s} : {cnt:>6,}")

    for n in sorted(NIVELES_AVISO, reverse=True):
        nombre = next(x["nombre"] for x in NIVELES_RESPALDO if x["num"] == n)
        imprimir_top_dudosas(f"Nivel {n}: {nombre}", [r for r in registros if r["nivel_num"] == n])

if __name__ == "__main__":
    main()
