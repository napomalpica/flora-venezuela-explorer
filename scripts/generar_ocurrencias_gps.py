# -*- coding: utf-8 -*-
"""
Genera docs/data/ocurrencias_gps.json a partir de los archivos Darwin Core locales
de GBIF (Simple CSV tabulado o occurrence.txt) y PteridoPortal (occurrences.csv),
vinculando cada coordenada real al ID de especie aceptada en docs/data/flora.json.
No inventa registros: solo exporta colectas georreferenciadas dentro de Venezuela.
"""

import csv
import io
import json
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flora_hash import sellar  # noqa: E402  (sello de coherencia de ids)
import territorio
import coordenadas_relleno  # noqa: E402  (centro del país o de un estado: no es un punto GPS)
import leer_gbif  # noqa: E402  (lectura única de GBIF)
import calidad_gbif  # noqa: E402  (regla única de calidad de GBIF: conflicto de estado, cultivo, incertidumbre, altitud)

csv.field_size_limit(min(sys.maxsize, 2147483647))

ROOT = Path(__file__).resolve().parent.parent
FLORA_JSON = ROOT / "docs" / "data" / "flora.json"
OUT_JSON = ROOT / "docs" / "data" / "ocurrencias_gps.json"
OUT_CORRECCIONES = ROOT / "docs" / "explorador" / "data" / "correcciones_gbif.json"
# Ejemplares cultivados de GBIF con coordenada (jardín botánico, vivero, arboreto…; calidad_gbif.es_cultivado):
# no son punto GPS ni dan altitud, pero se publican aparte como «Cultivada (herbario)» (decisión del autor,
# 2026-12-08). Solo los que no tienen otro motivo de la regla de calidad.
OUT_CULTIVADAS = ROOT / "docs" / "explorador" / "data" / "ocurrencias_cultivadas.json"

VE_LAT_MIN, VE_LAT_MAX = 0.5, 12.8
VE_LON_MIN, VE_LON_MAX = -73.5, -59.5

RE_INVALID_TAXON = re.compile(r"\b(sp\.|spp\.|cf\.|aff\.|indet\.|x\s)\b", re.IGNORECASE)
SKIP_DIRS = {".git", ".venv", "venv", "env", "__pycache__", "node_modules", "docs"}


def normalize_name(raw: str) -> str:
    txt = re.sub(r"\s+", " ", str(raw or "").strip())
    return txt.lower()


def extract_binomial(raw: str) -> str:
    parts = normalize_name(raw).split(" ")
    if len(parts) >= 2:
        return f"{parts[0]} {parts[1]}"
    return ""


def detect_delimiter(header_line: str, fallback: str = ",") -> str:
    """Detecta el delimitador real (los .csv de GBIF suelen ser tabulados '\\t')."""
    tabs = header_line.count("\t")
    commas = header_line.count(",")
    semis = header_line.count(";")
    if tabs >= 3 and tabs >= commas:
        return "\t"
    if commas >= 3:
        return ","
    if semis >= 3:
        return ";"
    return fallback


def load_flora_lookup():
    with FLORA_JSON.open("r", encoding="utf-8") as f:
        data = json.load(f)

    exact_to_id = {}
    binomial_to_id = {}

    for arr in data.get("species", []):
        sp_id = arr[0]
        acc_name = arr[3]
        norm = normalize_name(acc_name)
        exact_to_id[norm] = sp_id
        bino = extract_binomial(acc_name)
        if bino and bino not in binomial_to_id:
            binomial_to_id[bino] = sp_id

    for arr in data.get("synonyms", []):
        syn_name = arr[0]
        acc_id = arr[1]
        norm = normalize_name(syn_name)
        if norm not in exact_to_id:
            exact_to_id[norm] = acc_id
        bino = extract_binomial(syn_name)
        if bino and bino not in binomial_to_id:
            binomial_to_id[bino] = acc_id

    return exact_to_id, binomial_to_id


def classify_zip(zip_path: Path):
    """Inspecciona el interior del ZIP para saber si es GBIF ('G') o PteridoPortal ('P')."""
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = zf.namelist()
            low_names = [n.lower() for n in names]

            for orig, low in zip(names, low_names):
                if low.endswith("occurrence.txt"):
                    return "G", orig

            for orig, low in zip(names, low_names):
                if low.endswith("occurrences.csv"):
                    return "P", orig

            for orig, low in zip(names, low_names):
                if not (low.endswith(".txt") or low.endswith(".csv")):
                    continue
                if any(bad in low for bad in ("meta", "eml", "identif", "image", "multimedia", "rights", "citations")):
                    continue
                with zf.open(orig, "r") as raw_f:
                    head = raw_f.read(4096).decode("utf-8", errors="replace")
                if "decimalLatitude" in head and ("scientificName" in head or "species" in head):
                    zip_low = zip_path.name.lower()
                    src = "P" if ("symb" in zip_low or "pterido" in zip_low) else "G"
                    return src, orig
    except Exception:
        pass
    return None, None


def discover_dwc_sources():
    candidates = []
    seen = set()

    for p in ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts):
            continue
        if p.is_file():
            rp = p.resolve()
            if rp not in seen:
                seen.add(rp)
                candidates.append(p)

    # Solo dentro del repositorio: la carpeta superior puede tener archivos ajenos en otro ordenador
    # (auditoría G1, 2026-12-12).

    gbif_sources = []
    pterido_sources = []

    for p in sorted(candidates):
        low = p.name.lower()
        if low.endswith(".zip"):
            src, inner = classify_zip(p)
            if src == "G" and low == leer_gbif.ZIP_PORTAL:
                gbif_sources.append((p, inner))
            elif src == "P":
                pterido_sources.append((p, inner))
        elif low == "occurrences.csv":
            pterido_sources.append((p, None))

    return gbif_sources, pterido_sources


def match_species_id(row, exact_map, bino_map):
    candidates = [
        row.get("species"),
        row.get("acceptedScientificName"),
        row.get("scientificName"),
    ]
    for raw in candidates:
        if not raw or RE_INVALID_TAXON.search(raw):
            continue
        norm = normalize_name(raw)
        if norm in exact_map:
            return exact_map[norm]
        bino = extract_binomial(raw)
        if bino in exact_map:
            return exact_map[bino]
        if bino in bino_map:
            return bino_map[bino]
    return None


def parse_dwc_stream(text_stream, delimiter: str, src_code: str, exact_map, bino_map, grid_counts, relleno=None, excluidas=None,
                     calidad=None, correcciones=None, cultivadas=None, filas=None):
    total_rows = 0
    matched_rows = 0
    # TSV de GBIF sin comillas, o las filas ya normalizadas de PteridoPortal; sin ausencias ni fósiles
    reader = filas if filas is not None else leer_gbif.filas(text_stream, delimiter)

    for row in reader:
        total_rows += 1
        lat_s = row.get("decimalLatitude") or row.get("latitude")
        lon_s = row.get("decimalLongitude") or row.get("longitude")
        if not lat_s or not lon_s:
            continue
        try:
            lat = float(lat_s)
            lon = float(lon_s)
        except ValueError:
            continue

        if lat == 0.0 and lon == 0.0:
            continue

        # Correcciones de la regla de calidad (conflicto de estado, altitud fuera del nicho) que la ficha
        # de la especie explica: se anotan antes de cualquier otro filtro, para que ninguna quede sin nota.
        if calidad is not None and correcciones is not None:
            corr = calidad.correcciones(row)
            if corr:
                sp_corr = match_species_id(row, exact_map, bino_map)
                if sp_corr is not None:
                    for c in corr:
                        correcciones[sp_corr][c] += 1

        if not (VE_LAT_MIN <= lat <= VE_LAT_MAX and VE_LON_MIN <= lon <= VE_LON_MAX):
            continue

        # Coordenadas de relleno de GBIF (scripts/coordenadas_relleno.py): no son lugares de colecta
        if relleno is not None:
            m = coordenadas_relleno.motivo(row, lat, lon, relleno)
            if m:
                excluidas[m] += 1
                continue

        # Regla única de calidad de GBIF (scripts/calidad_gbif.py): conflicto de estado sin resolver,
        # cultivado, incertidumbre alta o altitud de etiqueta incompatible con el DEM -> no es punto GPS
        if calidad is not None and calidad.motivo_no_gps(row):
            # Cultivado y sin ningún otro motivo: punto «Cultivada (herbario)», en su propio archivo
            if cultivadas is not None and [m for m in calidad.motivos(row) if m not in calidad_gbif.MOTIVOS_SOLO_ALTITUD] == ["cultivado"]:
                sp_c = match_species_id(row, exact_map, bino_map)
                if sp_c is not None:
                    cultivadas[(sp_c, round(lat, 3), round(lon, 3), src_code)] += 1
            continue

        sp_id = match_species_id(row, exact_map, bino_map)
        if sp_id is None:
            continue

        # Agrupación a 3 decimales (~110 m) para mantener precisión local y archivo ligero
        key = (sp_id, round(lat, 3), round(lon, 3), src_code)
        grid_counts[key] += 1
        matched_rows += 1

    return total_rows, matched_rows


def process_source(file_path: Path, inner_name, src_code: str, exact_map, bino_map, grid_counts, relleno=None, excluidas=None,
                   calidad=None, correcciones=None, cultivadas=None):
    if inner_name:
        with zipfile.ZipFile(file_path, "r") as zf:
            with zf.open(inner_name, "r") as raw_head:
                header_line = raw_head.readline().decode("utf-8", errors="replace")
            delim = detect_delimiter(header_line, "\t" if inner_name.lower().endswith(".txt") else ",")
            delim_lbl = "TAB" if delim == "\t" else repr(delim)
            print(f"      -> Delimitador detectado: {delim_lbl}")
            with zf.open(inner_name, "r") as raw_f:
                stream = io.TextIOWrapper(raw_f, encoding="utf-8", errors="replace", newline="")
                return parse_dwc_stream(stream, delim, src_code, exact_map, bino_map, grid_counts, relleno, excluidas, calidad,
                                        correcciones, cultivadas)
    else:
        with file_path.open("r", encoding="utf-8", errors="replace", newline="") as f_head:
            header_line = f_head.readline()
        delim = detect_delimiter(header_line, "\t" if file_path.suffix.lower() == ".txt" else ",")
        delim_lbl = "TAB" if delim == "\t" else repr(delim)
        print(f"      -> Delimitador detectado: {delim_lbl}")
        with file_path.open("r", encoding="utf-8", errors="replace", newline="") as stream:
            return parse_dwc_stream(stream, delim, src_code, exact_map, bino_map, grid_counts, relleno, excluidas, calidad,
                                        correcciones, cultivadas)


def entradas_correcciones(cuenta, calidad, fuente="G"):
    """Correcciones de una especie para la ficha: una entrada por grupo en conflicto o punto fuera del nicho.

    Tipos: estado_declarado | coordenada | excluir | pendiente (conflicto de estado, con la decisión
    aplicada y si es automática o del autor), nicho (altitud fuera del nicho de la especie) y
    coord_erronea (coordenada errónea comprobada con la etiqueta), estado_localidad (decisión «estado:XX») y
    ident_dudosa (identificación no creíble para el lugar de la etiqueta) y
    coord_aprox (coordenada aproximada: no cabe la altitud de la etiqueta en su círculo de incertidumbre;
    una entrada por especie y fuente con el número de ejemplares) y coord_fuera (sin estado en la etiqueta y
    con la coordenada a más de 10 km de todo estado)."""
    out = []
    for (tipo, k), n in sorted(cuenta.items(), key=lambda kv: (-kv[1], kv[0])):
        if tipo in ("coord_aprox", "coord_fuera"):
            out.append({"f": fuente, "t": tipo, "n": n})
            continue
        if tipo == "dudosa":
            x = calidad.dudosas[k]
            out.append({"f": fuente, "t": "ident_dudosa", "n": n, "lat": float(x["lat"]), "lon": float(x["lon"]),
                        "inst": x["institucion"], "nota": x["motivo"]})
            continue
        if tipo == "erronea":
            x = calidad.erroneas[k]
            out.append({"f": fuente, "t": "coord_erronea", "n": n, "lat": float(x["lat"]), "lon": float(x["lon"]),
                        "estado": x["estado"], "inst": x["institucion"],
                        **({"km": round(float(x["distancia_km"]))} if x["distancia_km"] else {"nota": x["motivo"]})})
            continue
        if tipo == "conflicto":
            g = calidad.grupos.get(k)
            if g is None:
                continue
            lat, lon, inst, decl = k.split("|")
            e = {"f": fuente, "t": calidad.decision_grupo(k) or "pendiente", "n": n, "decl": decl, "coord": g["estado_coordenada"],
                 "inst": inst, "lat": float(lat), "lon": float(lon), "pistas": g["pistas"],
                 "origen": calidad.origen_decision(k)}
            if calidad_gbif.estado_localidad(e["t"]):
                e["estado"], e["t"] = calidad_gbif.estado_localidad(e["t"]), "estado_localidad"
            if g.get("lugar_extranjero"):
                e["lugar"] = g["lugar_extranjero"]
        else:
            x = calidad.nicho.get(k)
            if x is None:
                continue
            _, lat, lon = k.rsplit("|", 2)
            e = {"f": fuente, "t": "nicho", "n": n, "lat": float(lat), "lon": float(lon), "alt": x["altitud"],
                 "min": x["otros_min"], "max": x["otros_max"], "puntos": x["puntos"]}
            if x.get("catalogo"):
                e["cat"] = x["catalogo"]
        out.append(e)
    return out


def entradas_atipicas(calidad, exact_map, bino_map, fuente="G"):
    """{id de especie: [entradas «alt_atipica» y «alt_cumbre»]}: altitudes de etiqueta atípicas para la especie
    (calidad_gbif.py → atipicas), con las demás altitudes de la especie en la misma fuente."""
    out = defaultdict(list)
    for x in calidad.atipicas.values():
        sp = match_species_id({"species": x["especie"]}, exact_map, bino_map)
        if sp is None:
            continue
        e = {"f": fuente, "t": "alt_atipica", "n": x["registros"], "alt": x["altitud"],
             "min": x["otros_min"], "max": x["otros_max"], "otros": x["n_otros"]}
        if x.get("catalogo"):
            e["cat"] = x["catalogo"]
        out[sp].append(e)
    for x in calidad.sobre_cumbre.values():   # más alta que toda cumbre del estado (altitud_sobre_cumbre)
        sp = match_species_id({"species": x["especie"]}, exact_map, bino_map)
        if sp is not None:
            out[sp].append({"f": fuente, "t": "alt_cumbre", "n": x["registros"], "alt": x["altitud"],
                            "estado": x["estado"], "max": x["cumbre"]})
    return out


def main():
    if not FLORA_JSON.exists():
        print(f"ERROR: No se encontró {FLORA_JSON}")
        sys.exit(1)

    print("1) Cargando índice taxonómico de docs/data/flora.json...")
    exact_map, bino_map = load_flora_lookup()
    print(f"   Nombres indexados (aceptados + sinónimos): {len(exact_map):,}")

    gbif_sources, pterido_sources = discover_dwc_sources()
    print(f"2) Fuentes detectadas -> GBIF: {[p.name for p, _ in gbif_sources]} | PteridoPortal: {[p.name for p, _ in pterido_sources]}")

    grid_counts = defaultdict(int)
    stats = {"gbif_rows": 0, "gbif_matched": 0, "pterido_rows": 0, "pterido_matched": 0}

    excluidas = defaultdict(int)
    excluidas_calidad = defaultdict(int)
    correcciones_spp = defaultdict(list)
    cumbres = {}   # cumbre más alta de cada estado y su entorno (calidad_gbif.cumbres_estado)
    cultivadas = defaultdict(int)
    excluidas_calidad_p = defaultdict(int)
    excluidas_relleno_p = defaultdict(int)
    for fp, inner in gbif_sources:
        print(f"   Procesando GBIF: {fp.name} ({inner or 'archivo directo'})...")
        relleno = coordenadas_relleno.detectar_coordenadas(fp, inner) if inner else {}
        calidad = calidad_gbif.cargar(fp, inner) if inner else None
        correcciones = defaultdict(lambda: defaultdict(int))
        tot, mat = process_source(fp, inner, "G", exact_map, bino_map, grid_counts, relleno, excluidas, calidad,
                                  correcciones, cultivadas)
        if calidad is not None:
            for k, v in calidad.cuenta.items():
                excluidas_calidad[k] += v
            for sp_id, cuenta in correcciones.items():
                correcciones_spp[sp_id].extend(entradas_correcciones(cuenta, calidad))
            cumbres = calidad.cumbres
            for sp_id, lista in entradas_atipicas(calidad, exact_map, bino_map, "G").items():
                correcciones_spp[sp_id].extend(lista)
        stats["gbif_rows"] += tot
        stats["gbif_matched"] += mat
        print(f"      Filas leídas: {tot:,} | Colectas GPS emparejadas: {mat:,}")

    for fp, inner in pterido_sources:
        print(f"   Procesando PteridoPortal: {fp.name} ({inner or 'archivo directo'})...")
        # Misma regla de calidad y de relleno que GBIF, evaluada con los registros de PteridoPortal (decisión
        # del autor, 2026-12-12); las filas llegan normalizadas (leer_gbif.filas_pteridoportal)
        relleno_p = coordenadas_relleno.detectar_coordenadas(fp, inner, fuente="pterido")
        calidad_p = calidad_gbif.cargar(fp, inner, fuente="pterido")
        correcciones = defaultdict(lambda: defaultdict(int))
        excluidas_p = defaultdict(int)
        tot, mat = parse_dwc_stream(None, ",", "P", exact_map, bino_map, grid_counts, relleno_p, excluidas_p, calidad_p,
                                    correcciones, cultivadas, filas=leer_gbif.filas_pteridoportal(fp, inner))
        for k, v in calidad_p.cuenta.items():
            excluidas_calidad_p[k] += v
        for k, v in excluidas_p.items():
            excluidas_relleno_p[k] += v
        for sp_id, cuenta in correcciones.items():
            correcciones_spp[sp_id].extend(entradas_correcciones(cuenta, calidad_p, "P"))
        for sp_id, lista in entradas_atipicas(calidad_p, exact_map, bino_map, "P").items():
            correcciones_spp[sp_id].extend(lista)
        stats["pterido_rows"] += tot
        stats["pterido_matched"] += mat
        print(f"      Filas leídas: {tot:,} | Colectas GPS emparejadas: {mat:,}")

    # Ejemplares con un duplicado determinado como otra especie: solo una nota (calidad_gbif.py)
    for r in calidad_gbif.leer_redeterminaciones():
        sp_id = match_species_id({"species": r["especie"]}, exact_map, bino_map)
        if sp_id is None:
            continue
        e = {"f": "P" if r["gbif_id"].startswith("PP") else "G", "t": "redeterminado", "n": 1, "inst": r["institucion"],
             "col": " ".join(x for x in (r["colector"].split(";")[0].strip(), r["numero"]) if x), "como": r["nombre_determinado"]}
        if r["tipo"] == "duplicado":
            e["dup"] = r["institucion_dup"] or "otro herbario"
            e["det"] = ", ".join(x for x in (r["determinador"], r["anio"]) if x)
        correcciones_spp[sp_id].append(e)

    # Ejemplares de otro país que GBIF o PteridoPortal dan en Venezuela: leer_gbif.py no los lee; aquí solo su nota
    fuera_ve = defaultdict(int)
    for r in leer_gbif.fuera_de_venezuela().values():
        sp_id = match_species_id({"species": r["especie"]}, exact_map, bino_map)
        if sp_id is not None:
            fuera_ve[(sp_id, "P" if r["gbif_id"].startswith("PP") else "G", r["institucion"], r["lugar_real"], r["pais"])] += 1
    for (sp_id, f, inst, lugar, pais), n in sorted(fuera_ve.items()):
        correcciones_spp[sp_id].append({"f": f, "t": "otro_pais", "n": n, "inst": inst, "lugar": lugar, "pais": pais})

    points = [[sp_id, lat, lon, src, cnt] for (sp_id, lat, lon, src), cnt in grid_counts.items()]
    fuera = territorio.en_esequiba((p[1], p[2]) for p in points)   # el estudio no incluye la Guayana Esequiba
    points = [p for p, f in zip(points, fuera) if not f]
    unique_species = len({p[0] for p in points})
    gbif_spp = len({p[0] for p in points if p[3] == "G"})
    pter_spp = len({p[0] for p in points if p[3] == "P"})

    payload = {
        "meta": {
            "total_points": len(points),
            "unique_species": unique_species,
            "gbif_species": gbif_spp,
            "pterido_species": pter_spp,
            "precision_dec": 3,
            "esequiba_excluidos": sum(fuera),
            "gbif_coordenadas_relleno_excluidas": dict(excluidas),
            "gbif_calidad_excluidas": dict(sorted(excluidas_calidad.items())),
            "pterido_coordenadas_relleno_excluidas": dict(excluidas_relleno_p),
            "pterido_calidad_excluidas": dict(sorted(excluidas_calidad_p.items())),
            **stats
        },
        "points": points
    }

    sellar(payload)   # flora_hash del flora.json usado (scripts/flora_hash.py)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with OUT_JSON.open("w", encoding="utf-8") as out:
        json.dump(payload, out, separators=(",", ":"), ensure_ascii=False)

    # Correcciones de la regla de calidad de GBIF por especie (nota de la ficha; calidad_gbif.py)
    por_tipo = defaultdict(lambda: [0, 0])
    for lista in correcciones_spp.values():
        for e in lista:
            por_tipo[e["t"]][0] += 1
            por_tipo[e["t"]][1] += e["n"]
    corr_payload = {
        "meta": {
            "descripcion": "Correcciones automáticas de registros de herbario de GBIF y de PteridoPortal por especie "
                           "(scripts/calidad_gbif.py, cada fuente por separado; «f» = G o P): conflicto entre el estado "
                           "declarado y la coordenada, altitud fuera del nicho de la especie, coordenada aproximada "
                           "(la altitud de la etiqueta no cabe en su círculo de incertidumbre) y altitud de etiqueta "
                           "atípica para la especie o más alta que toda cumbre del estado.",
            "especies": len(correcciones_spp),
            "por_tipo": {t: {"entradas": v[0], "registros": v[1]} for t, v in sorted(por_tipo.items())},
            "parametros": {"distancia_conflicto_km": calidad_gbif.DISTANCIA_CONFLICTO_KM,
                           "nicho_salto_m": calidad_gbif.NICHO_SALTO_M,
                           "nicho_min_puntos": calidad_gbif.NICHO_MIN_PUNTOS,
                           "nicho_margen_catalogo_m": calidad_gbif.NICHO_MARGEN_CATALOGO_M,
                           "margen_cumbre_m": calidad_gbif.MARGEN_CUMBRE_M,
                           "cumbres_estado_m": cumbres,
                           "max_dif_altitud_dem_m": calidad_gbif.MAX_DIF_ALTITUD_DEM_M},
        },
        "species": {str(k): v for k, v in sorted(correcciones_spp.items())},
    }
    sellar(corr_payload)
    with OUT_CORRECCIONES.open("w", encoding="utf-8") as out:
        json.dump(corr_payload, out, separators=(",", ":"), ensure_ascii=False)
    print(f"   Correcciones de GBIF por especie -> {OUT_CORRECCIONES.name}: {len(correcciones_spp):,} especies; "
          + "; ".join(f"{t} = {v[1]:,} registros" for t, v in sorted(por_tipo.items())))

    # Ejemplares cultivados con coordenada (no son punto GPS): [id, lat, lon, nº de registros, fuente G/P]
    pts_c = [[sp_id, lat, lon, n, src] for (sp_id, lat, lon, src), n in sorted(cultivadas.items())]
    cult_payload = {
        "meta": {
            "descripcion": "Ejemplares cultivados de GBIF (G) y de PteridoPortal (P) con coordenada (jardín botánico, "
                           "vivero, arboreto, ejemplar vivo…; scripts/calidad_gbif.py → es_cultivado) que no tienen "
                           "ningún otro motivo de la regla de calidad. No son puntos GPS de presencia silvestre ni dan "
                           "altitud: evidencias «Cultivada · herbario GBIF» y «Cultivada · herbario PteridoPortal».",
            "campos": ["id", "lat", "lon", "registros", "fuente"],
            "puntos": len(pts_c),
            "registros": sum(cultivadas.values()),
            "especies": len({p[0] for p in pts_c}),
            "precision_dec": 3,
        },
        "points": pts_c,
    }
    sellar(cult_payload)
    with OUT_CULTIVADAS.open("w", encoding="utf-8") as out:
        json.dump(cult_payload, out, separators=(",", ":"), ensure_ascii=False)
    print(f"   Ejemplares cultivados con coordenada -> {OUT_CULTIVADAS.name}: {len(pts_c):,} puntos, "
          f"{sum(cultivadas.values()):,} registros, {cult_payload['meta']['especies']:,} especies")

    size_mb = OUT_JSON.stat().st_size / (1024 * 1024)
    print(f"\nListo -> {OUT_JSON}")
    print(f"   Localidades GPS deduplicadas: {len(points):,} ({unique_species:,} especies válidas)")
    print(f"   Desglose: GBIF = {gbif_spp:,} spp. | PteridoPortal = {pter_spp:,} spp.")
    print(f"   Registros GBIF con coordenada de relleno (no son punto GPS): {dict(excluidas)}")
    print(f"   Registros GBIF que no son punto GPS por la regla de calidad (calidad_gbif.py): {dict(excluidas_calidad)}")
    print(f"   PteridoPortal, misma regla: relleno {dict(excluidas_relleno_p)}; calidad {dict(excluidas_calidad_p)}")
    print(f"   Peso del archivo: {size_mb:.2f} MB")


if __name__ == "__main__":
    main()