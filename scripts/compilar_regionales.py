import csv
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_web_data as bwd
import altitud_obras

ALTITUD_CURADA = altitud_obras.cargar()   # data-curacion/altitud_obras.csv
import auditar_obras_regionales
import grafias_obras_regionales
REVISION_OBRAS = auditar_obras_regionales.cargar_decisiones()   # data-curacion/revision_obras_regionales.csv

ROOT = Path(__file__).resolve().parent.parent
REG_DIR = ROOT / "data-fuentes" / "regionales"
CSV_DIR = REG_DIR / "csv"
CATALOGO_CSV = REG_DIR / "catalogo_obras.csv"
FLORA_JSON = ROOT / "docs" / "data" / "flora.json"
ZONAS_GEOJSON = ROOT / "docs" / "data" / "zonas_regionales.geojson"
OUT_INDEX = ROOT / "docs" / "data" / "regionales_index.json"
OUT_DIR = ROOT / "docs" / "data" / "regionales"


def norm_states(raw_val):
    if not raw_val:
        return []
    txt = str(raw_val).upper()
    txt = re.sub(r"\b(DC|VA|LG)\b", "DF", txt)
    return bwd.clean_states_list(txt)


def parse_int_or_none(v):
    if v is None or str(v).strip() == "":
        return None
    try:
        return int(float(str(v).strip()))
    except ValueError:
        return None


def main():
    if not FLORA_JSON.exists():
        raise FileNotFoundError(f"No se encontró {FLORA_JSON}")
    if not CATALOGO_CSV.exists():
        raise FileNotFoundError(f"No se encontró {CATALOGO_CSV}")

    # 1. Leer catálogo base (solo lectura) para detectar especies nuevas y estados nuevos
    with open(FLORA_JSON, "r", encoding="utf-8") as f:
        flora = json.load(f)
    meta = flora["meta"]
    base_by_powo = {}
    base_by_name = {}
    for arr in flora["species"]:
        sp_info = {
            "id": arr[0],
            "name": arr[3],
            "powo_id": arr[19] or "",
            "states": set(arr[15] or []),
            "alt_min": arr[13],
            "alt_max": arr[14],
        }
        if sp_info["powo_id"]:
            base_by_powo[sp_info["powo_id"]] = sp_info
        base_by_name[sp_info["name"].lower()] = sp_info

    # 2. Polígonos existentes en zonas_regionales.geojson
    zonas_ids = set()
    if ZONAS_GEOJSON.exists():
        with open(ZONAS_GEOJSON, "r", encoding="utf-8") as f:
            gj = json.load(f)
        for ft in gj.get("features", []):
            oid = (ft.get("properties") or {}).get("id_obra")
            if oid:
                zonas_ids.add(oid)

    # 3. Leer catálogo maestro y recolectar nombres de todas las obras activas con CSV
    with open(CATALOGO_CSV, "r", encoding="utf-8") as f:
        obras = list(csv.DictReader(f))

    activas = []
    nombres_obj = set()
    generos_obj = set()

    for o in obras:
        if (o.get("activo") or "SI").strip().upper() != "SI":
            continue
        csv_path = CSV_DIR / o["archivo_csv"]
        if not csv_path.exists():
            print(f"  [OMITIDA - sin CSV] {o['id_obra']}")
            continue
        with open(csv_path, "r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        if not rows:
            print(f"  [OMITIDA - CSV vacío] {o['id_obra']}")
            continue
        for r in rows:
            bn = bwd.extraer_binomio_limpio(r.get("nombre_original", ""))
            if bn:
                nombres_obj.add(bn.lower())
                if " " in bn:
                    generos_obj.add(bn.split()[0].lower())
        activas.append((o, rows))

    if not activas:
        raise SystemExit("No hay CSVs regionales activos con datos para compilar.")

    overrides = bwd.cargar_overrides_manuales()
    nombres_obj.update(v.lower() for v in overrides.values())

    ruta_wcvp = next((p for p in bwd.CANDIDATOS_WCVP if os.path.exists(p)), None)
    if not ruta_wcvp:
        raise FileNotFoundError("No se encontró wcvp.zip / wcvp (3).zip")

    GRAFIAS = grafias_obras_regionales.cargar_usables()
    nombres_obj.update(g["nombre_powo"].lower() for g in GRAFIAS.values())
    generos_obj.update(g["nombre_powo"].split()[0].lower() for g in GRAFIAS.values())
    backbone = bwd.WCVPBackbone(ruta_wcvp)
    backbone.cargar(nombres_obj, generos_obj, set())

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    index_items = []

    for o, rows in activas:
        id_obra = o["id_obra"]
        default_states = norm_states(o.get("estados", ""))
        default_amin = parse_int_or_none(o.get("alt_min"))
        default_amax = parse_int_or_none(o.get("alt_max"))
        # Rango que extraer_pdf_regional.py copiaba a toda fila sin altitud propia: una fila con
        # exactamente este rango es esa copia, no un dato de la especie (decisión del autor, 2026-12-03)
        rango_copiado = (o.get("alt_min", "").strip(), o.get("alt_max", "").strip())
        if ALTITUD_CURADA.get(id_obra, {}).get("filas_propias"):   # verificadas en la obra
            rango_copiado = ("", "")
        n_alt_copiada = 0
        # Lista del extractor genérico sin revisar contra el PDF: sus altitudes por fila no se usan
        # (data-curacion/revision_obras_regionales.csv, altitud_filas)
        sin_altitud_filas = REVISION_OBRAS.get(id_obra, {}).get("altitud_filas_efectiva") == "descartar"
        alt_fuente = "catalogo_obras"
        alt_cita = alt_pagina = ""
        # Rango curado (data-curacion/altitud_obras.csv) para obras cuyo artículo no da altitud
        if id_obra in ALTITUD_CURADA:
            default_amin, default_amax = ALTITUD_CURADA[id_obra]["alt_min"], ALTITUD_CURADA[id_obra]["alt_max"]
            alt_fuente = ALTITUD_CURADA[id_obra]["fuente"]
            alt_cita, alt_pagina = ALTITUD_CURADA[id_obra].get("cita", ""), ALTITUD_CURADA[id_obra].get("pagina", "")

        agrupadas = {}
        unmatched = []
        n_grafias = 0

        for r in rows:
            raw_name = (r.get("nombre_original") or "").strip()
            binom = bwd.extraer_binomio_limpio(raw_name)
            if not binom:
                continue

            ests = norm_states(r.get("estados", "")) or default_states
            # Altitud por especie: solo la que trae la fila de la obra. El rango de la obra
            # (área de estudio) NO se copia a sus especies (decisión del autor, 2026-12-03):
            # un checklist sin altitudes (p. ej. Funk et al. 2007) no da altitud a ninguna especie.
            amin = parse_int_or_none(r.get("alt_min"))
            amax = parse_int_or_none(r.get("alt_max"))
            fila_rango = ((r.get("alt_min") or "").strip(), (r.get("alt_max") or "").strip())
            if (amin is not None or amax is not None) and (
                    sin_altitud_filas or (any(rango_copiado) and fila_rango == rango_copiado)):
                amin = amax = None
                n_alt_copiada += 1
            if amin is not None and amax is not None and amin > amax:
                amin, amax = amax, amin
            nota = (r.get("notas") or "").strip()

            # Grafía de la obra que no está en la WCVP y que se une a un nombre POWO a <= 2 letras de
            # la misma familia impresa (data-curacion/grafias_obras_regionales.csv; regla de CLAUDE.md)
            graf = GRAFIAS.get((id_obra, " ".join(grafias_obras_regionales.binomio_impreso(binom))))
            if graf:
                resto = [x for x in binom.split() if x not in ("cf.", "aff.", "x", "×")][2:]
                res = backbone.resolver(" ".join([graf["nombre_powo"]] + resto), "", overrides=overrides,
                                        allow_fuzzy=False)
                if graf["estado"] == "asumida" and (graf.get("decision") or "").strip() != "aceptar":
                    nota_graf = (f"Grafía de la obra: «{raw_name}» ({graf['familia_obra']}); se une a "
                                 f"«{graf['nombre_powo']}» de la WCVP, a {graf['letras']} letra(s) de diferencia "
                                 f"y de la misma familia")
                else:   # decisión del autor: su nota dice qué se comprobó (la familia leída sola no vale)
                    nota_graf = (f"Grafía de la obra: «{raw_name}»; se une a «{graf['nombre_powo']}» de la WCVP "
                                 f"por decisión del autor. {(graf.get('nota') or '').strip()}").strip()
                nota = f"{nota}. {nota_graf}" if nota else nota_graf
                n_grafias += 1
            else:
                res = backbone.resolver(binom, "", overrides=overrides, allow_fuzzy=True)
            if not res["matched"] or not res["acc"]:
                unmatched.append({
                    "nombre_original": raw_name,
                    "estados": ests,
                    "alt_min": amin,
                    "alt_max": amax,
                    "notas": nota,
                    "motivo": res["wcvp_status"],
                })
                continue

            acc_id = res["acc_id"]
            acc = res["acc"]
            if acc_id not in agrupadas:
                agrupadas[acc_id] = {
                    "acc_id": acc_id,
                    "name": acc["name"],
                    "family": acc["family"],
                    "genus": acc["genus"],
                    "powo_id": acc["powo_id"],
                    "habit": bwd.classify_functional_habit(acc.get("lifeform", ""), acc["family"]),
                    "clado_id": bwd.inferir_clado_id(acc["family"], 0),
                    "end_powo": 1 if acc_id in backbone.ven_endemic_ids else 0,
                    "bio_status": (
                        0 if acc_id in backbone.ven_endemic_ids
                        else (1 if acc_id in backbone.ven_native_ids
                              else (2 if acc_id in backbone.ven_introduced_ids else 1))
                    ),
                    "orig_names": [],
                    "states": set(),
                    "alts": [],
                    "notas": [],
                }
            e = agrupadas[acc_id]
            if raw_name and raw_name not in e["orig_names"]:
                e["orig_names"].append(raw_name)
            e["states"].update(ests)
            if amin is not None or amax is not None:
                e["alts"].append((amin, amax))
            if nota and nota not in e["notas"]:
                e["notas"].append(nota)

        species_list = []
        n_en_base = 0
        n_nuevas = 0
        n_aportan_est = 0
        all_obra_states = set(default_states)

        for e in sorted(agrupadas.values(), key=lambda x: (x["family"], x["name"])):
            ests_sorted = sorted(e["states"])
            all_obra_states.update(ests_sorted)
            amn, amx = bwd.conjugar_rango_altitud(e["alts"])

            base_sp = base_by_powo.get(e["powo_id"]) or base_by_name.get(e["name"].lower())
            if base_sp:
                n_en_base += 1
                nuevos_est = [s for s in ests_sorted if s not in base_sp["states"]]
                if nuevos_est:
                    n_aportan_est += 1
                base_id = base_sp["id"]
            else:
                n_nuevas += 1
                nuevos_est = ests_sorted
                base_id = None

            species_list.append({
                "name": e["name"],
                "family": e["family"],
                "genus": e["genus"],
                "powoId": e["powo_id"],
                "habit": e["habit"],
                "cladoId": e["clado_id"],
                "endPowo": e["end_powo"],
                "bioStatus": e["bio_status"],
                "origNames": e["orig_names"],
                "states": ests_sorted,
                "altMin": amn,
                "altMax": amx,
                "notas": " · ".join(e["notas"]),
                "baseId": base_id,
                "nuevosEstados": nuevos_est,
            })

        obra_meta = {
            "id_obra": id_obra,
            "titulo": o["titulo"],
            "autores": o["autores"],
            "anio": o["anio"],
            "categoria": o["categoria"],
            "estados": sorted(all_obra_states),
            "area_geografica": o["area_geografica"],
            "alt_min": default_amin,
            "alt_max": default_amax,
            "alt_fuente": alt_fuente,
            **({"alt_cita": alt_cita, "alt_pagina": alt_pagina} if alt_cita else {}),
            "especies_reportadas": parse_int_or_none(o.get("especies_reportadas")),
            "cita_completa": o["cita_completa"],
            "url": o.get("url", ""),
            "tiene_poligono": id_obra in zonas_ids,
            "n_especies_powo": len(species_list),
            "n_en_base": n_en_base,
            "n_nuevas_para_portal": n_nuevas,
            "n_aportan_estados": n_aportan_est,
            "n_sin_match": len(unmatched),
            "n_grafias_unidas": n_grafias,
        }

        with open(OUT_DIR / f"{id_obra}.json", "w", encoding="utf-8") as f:
            json.dump(
                {"meta": obra_meta, "species": species_list, "unmatched": unmatched},
                f,
                ensure_ascii=False,
                separators=(",", ":"),
            )

        index_items.append(obra_meta)
        print(
            f"  [OK] {id_obra:36s}: {len(species_list):4d} spp. POWO "
            f"(+{n_nuevas:2d} nuevas | {n_aportan_est:3d} aportan estado | {len(unmatched):2d} sin match"
            + (f" | {n_grafias} grafías unidas" if n_grafias else "")
            + ((f" | {n_alt_copiada} altitudes por fila descartadas: "
                + ("extractor genérico sin revisar" if sin_altitud_filas else "= rango de la obra")) if n_alt_copiada else "") + ")"
        )

    index_items.sort(key=lambda x: (x["categoria"], -int(x["anio"] or 0), x["titulo"]))
    with open(OUT_INDEX, "w", encoding="utf-8") as f:
        json.dump(
            {"total_obras": len(index_items), "obras": index_items},
            f,
            ensure_ascii=False,
            indent=2,
        )
    print(f"\nÍndice regional generado: {OUT_INDEX} ({len(index_items)} obras compiladas)")


if __name__ == "__main__":
    main()