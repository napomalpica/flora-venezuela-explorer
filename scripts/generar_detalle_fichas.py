# -*- coding: utf-8 -*-
"""
Genera docs/data/fichas_detalle.json para enriquecer las fichas del Dossier Taxonómico
de forma 100 % verificable (sin inventar datos) y vectorizada con Shapely 2:
  1. Cruza las ~192.000 localidades GPS reales (docs/data/ocurrencias_gps.json) con:
     - data-fuentes/gis/Altura_UP_estados.geojson -> Unidades de Paisaje y Estados confirmados por GPS.
     - docs/data/ecosistemas_lre2010.geojson o Altura_ecosistemas_estados_web.geojson
       -> Ecosistemas del Libro Rojo de los Ecosistemas Terrestres (Rodríguez et al. 2010)
          confirmados por GPS (ecos_gps).
  2. Construye un modelo de compatibilidad (estado + franja altitudinal de 200 m -> ecosistemas)
     para estimar los ecosistemas potenciales (ecos_est) de las especies que aún no cuentan
     con coordenadas GPS georreferenciadas sobre la capa de Rodríguez et al. (2010).
  3. Extrae distribución y cotas altitudinales por fuente (GBIF tabulado, PteridoPortal
     y Nuevo Catálogo de Hokche et al. 2008).
  4. Vincula todas las citas de los Catálogos Regionales (data-fuentes/regionales/compilado/
     regionales_index.json y <id_obra>.json) con referencia bibliográfica completa.
"""

import csv
import io
import json
import re
import sys
import time
import unicodedata
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flora_hash import sellar  # noqa: E402  (sello de coherencia de ids)
import coordenadas_relleno  # noqa: E402  (centro del país o de un estado: no da altitud)
import leer_gbif  # noqa: E402  (lectura única de GBIF: TSV sin comillas, sin ausencias ni fósiles)
from territorio import TECHO_ALTITUD_M  # noqa: E402
import citas  # noqa: E402  (notas publicadas sin repetir la cita de la obra)
import calidad_gbif  # noqa: E402  (regla única de calidad de GBIF: cultivo, altitud, conflicto de estado)

try:
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    HAS_SHAPELY = True
except ImportError:
    HAS_SHAPELY = False

csv.field_size_limit(min(sys.maxsize, 2147483647))

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "docs" / "data"
FLORA_JSON = DATA_DIR / "flora.json"
GPS_JSON = DATA_DIR / "ocurrencias_gps.json"
# Listas compiladas de las obras regionales: paso intermedio del pipeline, fuera de docs/ (la web
# no las usa y no se publican; decisión del autor, 2026-12-12).
REGIONALES_DIR = ROOT / "data-fuentes" / "regionales" / "compilado"
OUT_JSON = DATA_DIR / "fichas_detalle.json"

RE_INVALID_TAXON = re.compile(r"\b(sp\.|spp\.|cf\.|aff\.|indet\.|x\s)\b", re.IGNORECASE)
SKIP_DIRS = {".git", ".venv", "venv", "env", "__pycache__", "node_modules", "docs"}

ESTADO_LOOKUP = {
    "AM": "AM", "AMAZONAS": "AM",
    "AN": "AN", "ANZOATEGUI": "AN",
    "AP": "AP", "APURE": "AP",
    "AR": "AR", "ARAGUA": "AR",
    "BA": "BA", "BARINAS": "BA",
    "BO": "BO", "BOLIVAR": "BO",
    "CA": "CA", "CARABOBO": "CA",
    "CO": "CO", "COJEDES": "CO",
    "DA": "DA", "DELTA AMACURO": "DA",
    "DE": "DE", "DEPENDENCIAS FEDERALES": "DE", "FEDERAL DEPENDENCIES": "DE",
    "DF": "DF", "DC": "DF", "VA": "DF", "LG": "DF",
    "DISTRITO CAPITAL": "DF", "DISTRITO FEDERAL": "DF",
    "DISTRITO CAPITAL Y LA GUAIRA": "DF", "VARGAS": "DF", "LA GUAIRA": "DF",
    "FA": "FA", "FALCON": "FA",
    "GU": "GU", "GUARICO": "GU",
    "LA": "LA", "LARA": "LA",
    "ME": "ME", "MERIDA": "ME",
    "MI": "MI", "MIRANDA": "MI",
    "MO": "MO", "MONAGAS": "MO",
    "NE": "NE", "NUEVA ESPARTA": "NE",
    "PO": "PO", "PORTUGUESA": "PO",
    "SU": "SU", "SUCRE": "SU",
    "TA": "TA", "TACHIRA": "TA",
    "TR": "TR", "TRUJILLO": "TR",
    "YA": "YA", "YARACUY": "YA",
    "ZU": "ZU", "ZULIA": "ZU",
}
VALID_SIGLAS = set(ESTADO_LOOKUP.values())


def log(msg: str):
    print(msg, flush=True)


def norm_upper(text: str) -> str:
    txt = str(text or "").replace("\u00ad", "")
    txt = unicodedata.normalize("NFD", txt)
    txt = "".join(ch for ch in txt if unicodedata.category(ch) != "Mn")
    txt = re.sub(r"[^a-zA-Z0-9\s]", " ", txt)
    return re.sub(r"\s+", " ", txt).strip().upper()


def resolve_state(val_or_props) -> str:
    if isinstance(val_or_props, str):
        clean = re.sub(r"^(?:VE|ESTADO)\s+", "", norm_upper(val_or_props))
        return ESTADO_LOOKUP.get(clean, "")
    p = val_or_props or {}
    for k in ("name", "nombre", "ESTADO", "estado", "Estado", "ENTIDAD"):
        v = p.get(k)
        if v:
            sig = resolve_state(str(v))
            if sig:
                return sig
    for k in ("sigla", "SIGLA", "id", "ID", "code"):
        v = p.get(k)
        if v:
            sig = resolve_state(str(v))
            if sig:
                return sig
    return ""


def clean_up_name(raw_sub: str) -> str:
    txt = str(raw_sub or "").replace("\u00ad", "").strip()   # guiones blandos de la capa
    if not txt:
        return ""
    cleaned = re.sub(r"^Subregi[oó]n\s+[A-Z](\.\d+)*\.?\s*", "", txt).strip()
    return cleaned or txt


def extract_eco_info(props: dict):
    name = ""
    for k in ("FV_VE", "ecosistema", "ECOSISTEMA", "FORMACION", "Formacion", "unidad", "UNIDAD", "NOMBRE", "nombre"):
        v = props.get(k)
        if v and str(v).strip():
            name = str(v).strip()
            break
    cat = ""
    for k in ("CATEGORIA", "categoria", "CAT_LRE", "cat_lre", "RIESGO", "riesgo", "UICN", "CAT"):
        v = props.get(k)
        if v and str(v).strip():
            cat = str(v).strip()
            break
    return name, cat


def extract_feature_alt_band(props: dict):
    """Extrae el rango altitudinal [alt_min, alt_max] de una entidad de la capa GIS."""
    for k in ("DN", "DM", "dn", "dm", "alt_max"):
        if k in props and props[k] is not None:
            try:
                dn = float(props[k])
                if dn >= 4600:
                    return 4600, 5000
                if dn == 0:
                    return 0, 200
                a_min = max(0, int(dn) - 200)
                a_max = max(200, int(dn))
                return a_min, a_max
            except (ValueError, TypeError):
                pass
    a_min = props.get("alt_min")
    a_max = props.get("alt_max")
    if a_min is not None or a_max is not None:
        return int(a_min or 0), int(a_max or 5000)
    return 0, 5000


def norm_taxon(raw: str) -> str:
    return re.sub(r"\s+", " ", str(raw or "").strip()).lower()


def extract_binomial(raw: str) -> str:
    parts = norm_taxon(raw).split(" ")
    return f"{parts[0]} {parts[1]}" if len(parts) >= 2 else ""


def detect_delimiter(header_line: str, fallback: str = ",") -> str:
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


def parse_elev_number(val):
    if val is None:
        return None
    txt = str(val).strip().replace(",", ".")
    if not txt:
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", txt)
    if not m:
        return None
    try:
        n = float(m.group(0))
        if 0 <= n <= TECHO_ALTITUD_M:
            return int(round(n))
    except ValueError:
        pass
    return None


def build_strtree(features):
    geoms = []
    metas = []
    geom_id_to_idx = {}
    for ft in features:
        g_raw = ft.get("geometry")
        if not g_raw:
            continue
        try:
            g = shape(g_raw)
            if g.is_empty:
                continue
            if not g.is_valid:
                g = g.buffer(0)
            idx = len(geoms)
            geoms.append(g)
            metas.append(ft.get("properties") or {})
            geom_id_to_idx[id(g)] = idx
        except Exception:
            continue
    if not geoms:
        return None, [], [], {}
    return STRtree(geoms), geoms, metas, geom_id_to_idx


def batch_intersect_points(tree, geoms, geom_id_to_idx, pts_geoms):
    try:
        pt_idxs, geom_idxs = tree.query(pts_geoms, predicate="intersects")
        return zip(pt_idxs.tolist(), geom_idxs.tolist())
    except TypeError:
        from shapely.prepared import prep
        prepped = [prep(g) for g in geoms]
        pairs = []
        for pi, pt in enumerate(pts_geoms):
            for h in tree.query(pt):
                gi = int(h) if isinstance(h, int) or hasattr(h, "__index__") else geom_id_to_idx.get(id(h), -1)
                if gi >= 0 and prepped[gi].intersects(pt):
                    pairs.append((pi, gi))
        return pairs


def load_flora():
    with FLORA_JSON.open("r", encoding="utf-8") as f:
        data = json.load(f)

    fuentes = data.get("meta", {}).get("fuentes", [])
    exact_to_id = {}
    bino_to_id = {}
    powo_to_id = {}
    species_base = {}

    for arr in data.get("species", []):
        sp_id = arr[0]
        name = arr[3]
        alt_min = arr[13]
        alt_max = arr[14]
        states = arr[15] if isinstance(arr[15], list) else []
        powo_id = str(arr[19] or "").strip()
        src_idxs = arr[20] if isinstance(arr[20], list) else []

        species_base[sp_id] = {
            "name": name,
            "alt_min": alt_min,
            "alt_max": alt_max,
            "states": states,
            "src_names": [fuentes[i] for i in src_idxs if 0 <= i < len(fuentes)],
        }

        norm = norm_taxon(name)
        exact_to_id[norm] = sp_id
        bino = extract_binomial(name)
        if bino and bino not in bino_to_id:
            bino_to_id[bino] = sp_id
        if powo_id:
            powo_to_id[powo_id] = sp_id

    for arr in data.get("synonyms", []):
        syn_name = arr[0]
        acc_id = arr[1]
        norm = norm_taxon(syn_name)
        if norm not in exact_to_id:
            exact_to_id[norm] = acc_id
        bino = extract_binomial(syn_name)
        if bino and bino not in bino_to_id:
            bino_to_id[bino] = acc_id

    return species_base, exact_to_id, bino_to_id, powo_to_id


def classify_zip(zip_path: Path):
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


def match_species_from_row(row, exact_map, bino_map):
    for col in ("species", "acceptedScientificName", "scientificName"):
        raw = row.get(col)
        if not raw or RE_INVALID_TAXON.search(raw):
            continue
        norm = norm_taxon(raw)
        if norm in exact_map:
            return exact_map[norm]
        bino = extract_binomial(raw)
        if bino in exact_map:
            return exact_map[bino]
        if bino in bino_map:
            return bino_map[bino]
    return None


def scan_dwc_stream(text_stream, delimiter: str, exact_map, bino_map, target_dict, calidad=None, relleno=None,
                    filas=None, por_etiqueta=False):
    """por_etiqueta (PteridoPortal): el estado es el de la etiqueta salvo que la regla de calidad lo cambie
    (Calidad.estado_etiqueta), como en procesar_pteridoportal.py → «hp»."""
    # TSV de GBIF sin comillas, o las filas ya normalizadas de PteridoPortal; sin ausencias ni fósiles
    reader = filas if filas is not None else leer_gbif.filas(text_stream, delimiter)
    for row in reader:
        sp_id = match_species_from_row(row, exact_map, bino_map)
        if sp_id is None:
            continue
        # Regla única de calidad (calidad_gbif.py): la altitud de la etiqueta vale salvo cultivado, conflicto
        # sin resolver o altitud atípica (altitud_etiqueta_valida); el estado declarado no cuenta si es
        # cultivado o si la coordenada está en conflicto sin decidir a favor del estado declarado (una
        # coordenada aproximada no quita el estado de la etiqueta: B+D, 2026-12-12).
        alt_ok, est_ok = True, True
        if calidad is not None:
            motivos = calidad.motivos(row)
            alt_ok = calidad.altitud_etiqueta_valida(row)
            est_ok = not {"cultivado", "identificacion_dudosa"} & set(motivos) and (
                "conflicto_estado" not in motivos or calidad.cuenta_por_etiqueta(row))

        entry = target_dict[sp_id]
        st_raw = row.get("stateProvince") or row.get("state") or ""
        sig = (calidad.estado_corregido(row) if calidad is not None else None) or resolve_state(st_raw)
        if por_etiqueta and calidad is not None:
            sig = None if calidad_gbif.es_cultivado(row) else calidad.estado_etiqueta(row, sig)
            est_ok = True
        if sig and est_ok:
            entry["states"].add(sig)

        if not alt_ok:
            continue
        # Coordenada de relleno (centro del país o de un estado; coordenadas_relleno.py): no da altitud,
        # como en procesar_gbif.py (auditoría E2, 2026-12-12)
        if relleno is not None:
            try:
                lat, lon = float(row.get("decimalLatitude") or ""), float(row.get("decimalLongitude") or "")
            except ValueError:
                lat = lon = None
            if lat is not None and coordenadas_relleno.motivo(row, lat, lon, relleno):
                continue
        e_min = parse_elev_number(row.get("minimumElevationInMeters") or row.get("elevation"))
        e_max = parse_elev_number(row.get("maximumElevationInMeters") or row.get("elevation"))
        if e_min is not None:
            entry["alt_min"] = e_min if entry["alt_min"] is None else min(entry["alt_min"], e_min)
        if e_max is not None:
            entry["alt_max"] = e_max if entry["alt_max"] is None else max(entry["alt_max"], e_max)


def scan_dwc_source(file_path: Path, inner_name, exact_map, bino_map, target_dict, calidad=None, relleno=None):
    if inner_name:
        with zipfile.ZipFile(file_path, "r") as zf:
            with zf.open(inner_name, "r") as raw_head:
                header_line = raw_head.readline().decode("utf-8", errors="replace")
            delim = detect_delimiter(header_line, "\t" if inner_name.lower().endswith(".txt") else ",")
            with zf.open(inner_name, "r") as raw_f:
                stream = io.TextIOWrapper(raw_f, encoding="utf-8", errors="replace", newline="")
                scan_dwc_stream(stream, delim, exact_map, bino_map, target_dict, calidad, relleno)
    else:
        with file_path.open("r", encoding="utf-8", errors="replace", newline="") as f_head:
            header_line = f_head.readline()
        delim = detect_delimiter(header_line, "\t" if file_path.suffix.lower() == ".txt" else ",")
        with file_path.open("r", encoding="utf-8", errors="replace", newline="") as stream:
            scan_dwc_stream(stream, delim, exact_map, bino_map, target_dict, calidad, relleno)


def load_first_geojson(candidates):
    for p in candidates:
        if p.exists():
            with p.open("r", encoding="utf-8") as f:
                gj = json.load(f)
            if gj and isinstance(gj.get("features"), list) and len(gj["features"]) > 0:
                return p, gj
    return None, None


def extract_regional_row_fields(r, species_base, exact_map, bino_map, powo_map):
    if not isinstance(r, dict):
        return None

    # El «baseId» de las obras compiladas es el id de flora.json CUANDO se compilaron: si después
    # flora.json gana especies, los ids se corren. Por eso se cruza primero por powoId (estable),
    # luego por nombre, y el baseId solo se acepta si la especie con ese id tiene el mismo nombre.
    sp_id = None
    powo_id = str(r.get("powoId") or r.get("powo_id") or "").strip()
    if powo_id:
        sp_id = powo_map.get(powo_id)

    name_val = r.get("name") or r.get("nombre_aceptado") or r.get("especie") or r.get("scientific_name") or ""
    if sp_id is None and name_val:
        sp_id = exact_map.get(norm_taxon(name_val)) or bino_map.get(extract_binomial(name_val))

    bid = r.get("baseId") if "baseId" in r else r.get("base_id")
    if sp_id is None and bid is not None and bid in species_base and name_val and \
            norm_taxon(species_base[bid]["name"]) == norm_taxon(name_val):
        sp_id = bid

    raw_orig = r.get("origNames") or r.get("origName") or r.get("nombre_obra") or r.get("nombre_original") or ""
    if isinstance(raw_orig, list):
        orig_items = [str(x).strip() for x in raw_orig if str(x).strip()]
        orig_name = "; ".join(orig_items[:3])
    else:
        orig_name = str(raw_orig).strip()
        orig_items = [orig_name] if orig_name else []

    if sp_id is None:
        for cand_orig in orig_items:
            sp_id = exact_map.get(norm_taxon(cand_orig)) or bino_map.get(extract_binomial(cand_orig))
            if sp_id is not None:
                break

    if sp_id is None:
        return None

    raw_states = r.get("states") if "states" in r else r.get("estados")
    if isinstance(raw_states, str):
        raw_states = re.split(r"[\s,;]+", raw_states.strip())
    st_clean = sorted({
        resolve_state(s) or str(s).strip().upper()
        for s in (raw_states or [])
        if (resolve_state(s) or str(s).strip().upper()) in VALID_SIGLAS
    })

    alt_min = r.get("altMin") if "altMin" in r else r.get("alt_min")
    alt_max = r.get("altMax") if "altMax" in r else r.get("alt_max")
    raw_notas = r.get("notas") or r.get("nota") or r.get("notes") or ""
    if isinstance(raw_notas, list):
        notas = "; ".join(str(x).strip() for x in raw_notas if str(x).strip())
    else:
        notas = str(raw_notas).strip()

    # Planta que la obra da como cultivada (compilar_regionales.py → es_fila_cultivada): sus estados van
    # aparte (states_cult) y no son presencia silvestre (decisión del autor, 2026-12-13)
    st_cult = sorted({
        resolve_state(s) or str(s).strip().upper()
        for s in (r.get("statesCult") or [])
        if (resolve_state(s) or str(s).strip().upper()) in VALID_SIGLAS
    })

    return {
        "sp_id": sp_id,
        "states": st_clean,
        "states_cult": st_cult,
        "cultivada": bool(r.get("cultivada")),
        "lugares": r.get("lugares") or [],
        "alt_min": alt_min,
        "alt_max": alt_max,
        "notas": notas,
        "nombre_obra": orig_name,
    }


def build_state_band_eco_index(eco_gj):
    """Construye índice (sigla, franja_200m) -> Counter((eco_name, eco_cat)) para estimar ecosistemas."""
    state_band_ecos = defaultdict(Counter)
    state_only_ecos = defaultdict(Counter)
    eco_cat_lookup = {}

    if not eco_gj:
        return state_band_ecos, state_only_ecos, eco_cat_lookup

    for ft in eco_gj.get("features", []):
        props = ft.get("properties") or {}
        ename, ecat = extract_eco_info(props)
        if not ename:
            continue
        if ecat and ename not in eco_cat_lookup:
            eco_cat_lookup[ename] = ecat

        sig = resolve_state(props)
        if not sig:
            continue
        a_min, a_max = extract_feature_alt_band(props)
        b_start = 4600 if a_min >= 4600 else (a_min // 200) * 200
        b_end = 4600 if a_max >= 4600 else (a_max // 200) * 200

        state_only_ecos[sig][ename] += 1
        for b in range(b_start, b_end + 1, 200):
            state_band_ecos[(sig, b)][ename] += 1

    return state_band_ecos, state_only_ecos, eco_cat_lookup


def main():
    t0 = time.time()
    if not FLORA_JSON.exists():
        log(f"ERROR: No se encontró {FLORA_JSON}")
        sys.exit(1)

    log("1) Cargando índice taxonómico de docs/data/flora.json...")
    species_base, exact_map, bino_map, powo_map = load_flora()
    log(f"   Especies válidas: {len(species_base):,}")

    ups_by_sp = defaultdict(set)
    ecos_by_sp = defaultdict(dict)
    gbif_meta = defaultdict(lambda: {"states": set(), "alt_min": None, "alt_max": None, "gps_count": 0})
    pter_meta = defaultdict(lambda: {"states": set(), "alt_min": None, "alt_max": None, "gps_count": 0})

    eco_path, eco_gj = load_first_geojson([
        DATA_DIR / "ecosistemas_lre2010.geojson",
        DATA_DIR / "Altura_ecosistemas_estados_web.geojson",
    ])
    state_band_ecos, state_only_ecos, eco_cat_lookup = build_state_band_eco_index(eco_gj)

    # 2) Cruce espacial vectorizado GPS -> Unidades de Paisaje, Estados y Ecosistemas (Rodríguez et al. 2010)
    if GPS_JSON.exists():
        with GPS_JSON.open("r", encoding="utf-8") as f:
            gps_payload = json.load(f)
        gps_points = gps_payload.get("points", [])
        log(f"2) Localidades GPS cargadas: {len(gps_points):,}")

        coords_list = sorted({(pt[1], pt[2]) for pt in gps_points})
        log(f"   Coordenadas únicas a intersectar (vectorizado): {len(coords_list):,}")

        coord_to_up = defaultdict(set)
        coord_to_state = {}
        coord_to_eco = defaultdict(dict)

        if HAS_SHAPELY and coords_list:
            pts_geoms = [Point(lon, lat) for lat, lon in coords_list]

            up_path, up_gj = load_first_geojson([
                ROOT / "data-fuentes" / "gis" / "Altura_UP_estados.geojson",
            ])
            if up_gj:
                t_up = time.time()
                log(f"   Intersectando contra {up_path.name}...")
                tree, geoms, metas, gmap = build_strtree(up_gj["features"])
                if tree:
                    for pi, gi in batch_intersect_points(tree, geoms, gmap, pts_geoms):
                        coord = coords_list[pi]
                        props = metas[gi]
                        sub_raw = props.get("Subregión") or props.get("Subregion") or props.get("up_subregion") or ""
                        up_short = clean_up_name(sub_raw)
                        if up_short:
                            coord_to_up[coord].add(up_short)
                        if coord not in coord_to_state:
                            sig = resolve_state(props)
                            if sig:
                                coord_to_state[coord] = sig
                log(f"      -> Unidades de Paisaje listas en {time.time() - t_up:.1f}s ({len(coord_to_up):,} coord. asignadas)")

            if eco_gj:
                t_ec = time.time()
                log(f"   Intersectando contra {eco_path.name}...")
                tree, geoms, metas, gmap = build_strtree(eco_gj["features"])
                if tree:
                    for pi, gi in batch_intersect_points(tree, geoms, gmap, pts_geoms):
                        coord = coords_list[pi]
                        ename, ecat = extract_eco_info(metas[gi])
                        if ename:
                            if ename not in coord_to_eco[coord] or (ecat and not coord_to_eco[coord][ename]):
                                coord_to_eco[coord][ename] = ecat
                log(f"      -> Ecosistemas (Rodríguez et al. 2010) listos en {time.time() - t_ec:.1f}s ({len(coord_to_eco):,} coord. asignadas)")
        elif not HAS_SHAPELY:
            log("   [AVISO] Instala shapely (`pip install shapely`) para cruzar GPS con Unidades de Paisaje y Ecosistemas.")

        for pt in gps_points:
            sp_id, lat, lon = pt[0], pt[1], pt[2]
            src_code = pt[3] if len(pt) > 3 else "G"
            cnt = pt[4] if len(pt) > 4 else 1

            target = pter_meta[sp_id] if src_code == "P" else gbif_meta[sp_id]
            target["gps_count"] += cnt
            coord = (lat, lon)
            sig = coord_to_state.get(coord)
            if sig:
                target["states"].add(sig)

            for up_name in coord_to_up.get(coord, ()):
                ups_by_sp[sp_id].add(up_name)
            for ename, ecat in coord_to_eco.get(coord, {}).items():
                if ename not in ecos_by_sp[sp_id] or (ecat and not ecos_by_sp[sp_id][ename]):
                    ecos_by_sp[sp_id][ename] = ecat
    else:
        log("2) [AVISO] No existe docs/data/ocurrencias_gps.json.")

    # 3) Complementar altitudes y estados declarados desde fuentes Darwin Core locales
    gbif_sources, pterido_sources = discover_dwc_sources()
    if gbif_sources or pterido_sources:
        t_dwc = time.time()
        log(f"3) Extrayendo altitudes y estados declarados -> GBIF: {[p.name for p, _ in gbif_sources]} | Pterido: {[p.name for p, _ in pterido_sources]}")
        for fp, inner in gbif_sources:
            calidad = calidad_gbif.cargar(fp, inner) if inner else None
            relleno = coordenadas_relleno.detectar_coordenadas(fp, inner) if inner else None
            scan_dwc_source(fp, inner, exact_map, bino_map, gbif_meta, calidad, relleno)
        for fp, inner in pterido_sources:
            # Misma regla de calidad y de relleno que GBIF, con los registros de PteridoPortal (2026-12-12)
            calidad_p = calidad_gbif.cargar(fp, inner, fuente="pterido") if inner else None
            relleno_p = coordenadas_relleno.detectar_coordenadas(fp, inner, fuente="pterido") if inner else None
            scan_dwc_stream(None, ",", exact_map, bino_map, pter_meta, calidad_p, relleno_p,
                            filas=leer_gbif.filas_pteridoportal(fp, inner), por_etiqueta=True)
        # Altitud de GBIF estimada con el modelo de elevación (procesar_gbif.py → gbif_herbario.csv,
        # alt_min_dem / alt_max_dem): se muestra aparte de la declarada en la etiqueta (auditoría D1).
        ruta_gh = ROOT / "data-fuentes" / "adicionales" / "gbif_herbario.csv"
        if ruta_gh.exists():
            with ruta_gh.open(encoding="utf-8-sig", newline="") as fh:
                for r in csv.DictReader(fh):
                    if not (r.get("alt_min_dem") or "").strip():
                        continue
                    sp_dem = match_species_from_row({"species": r.get("nombre") or ""}, exact_map, bino_map)
                    if sp_dem is None:
                        continue
                    a0, a1 = int(float(r["alt_min_dem"])), int(float(r["alt_max_dem"]))
                    gm = gbif_meta[sp_dem]
                    old = gm.get("alt_dem")
                    gm["alt_dem"] = [min(a0, old[0]), max(a1, old[1]), (old[2] if old else 0) + int(r.get("registros_alt_dem") or 0)] if old else [a0, a1, int(r.get("registros_alt_dem") or 0)]
        log(f"      -> Metadatos Darwin Core listos en {time.time() - t_dwc:.1f}s")

    # 4) Indexar todas las citas de Catálogos Regionales (data-fuentes/regionales/compilado/regionales_index.json)
    obras_dict = {}
    regionales_by_sp = defaultdict(list)
    indice_path = None
    for cand in (REGIONALES_DIR / "regionales_index.json", REGIONALES_DIR / "indice.json"):
        if cand.exists():
            indice_path = cand
            break

    if indice_path:
        log(f"4) Cruzando Catálogos Regionales desde {indice_path.name}...")
        with indice_path.open("r", encoding="utf-8") as f:
            raw_idx = json.load(f)
        obras_list = raw_idx if isinstance(raw_idx, list) else (raw_idx.get("obras") or raw_idx.get("catalogos") or [])

        total_reg_links = 0
        with (ROOT / "data-curacion" / "citas_obras.csv").open("r", encoding="utf-8-sig", newline="") as f:
            citas_completas = {r["id_obra"]: r["cita_completa"] for r in csv.DictReader(f)}
        desfasados = 0          # filas cuyo baseId guardado ya no apunta a la especie de ese nombre
        for meta in obras_list:
            oid = meta.get("id_obra")
            if not oid:
                continue
            obras_dict[oid] = {
                "titulo": meta.get("titulo") or oid,
                "autores": meta.get("autores") or "",
                "anio": meta.get("anio") or "",
                "cita": meta.get("cita_completa") or f"{meta.get('autores', '')} ({meta.get('anio', 's/f')}). {meta.get('titulo', oid)}",
                "area": meta.get("area_geografica") or "",
            }

            work_file = None
            cand_paths = [
                REGIONALES_DIR / f"{oid}.json",
                REGIONALES_DIR / "obras" / f"{oid}.json",
            ]
            if meta.get("archivo"):
                cand_paths.insert(0, REGIONALES_DIR / meta["archivo"])
            for cp in cand_paths:
                if cp.exists():
                    work_file = cp
                    break
            if not work_file:
                continue

            with work_file.open("r", encoding="utf-8") as wf:
                wdata = json.load(wf)
            sp_rows = wdata if isinstance(wdata, list) else (wdata.get("species") or wdata.get("especies") or wdata.get("registros") or [])

            seen_in_obra = set()
            for r in sp_rows:
                bid = r.get("baseId") if isinstance(r, dict) else None
                if bid is not None and (bid not in species_base or
                                        norm_taxon(species_base[bid]["name"]) != norm_taxon(r.get("name") or "")):
                    desfasados += 1
                parsed = extract_regional_row_fields(r, species_base, exact_map, bino_map, powo_map)
                if not parsed:
                    continue
                sp_id = parsed["sp_id"]
                if sp_id in seen_in_obra:
                    continue
                seen_in_obra.add(sp_id)

                fila = {
                    "id": oid,
                    "states": parsed["states"],
                    "alt_min": parsed["alt_min"],
                    "alt_max": parsed["alt_max"],
                    "notas": citas.nota_publica(parsed["notas"], citas_completas.get(oid, "")),
                    "nombre_obra": parsed["nombre_obra"],
                }
                if parsed["lugares"]:
                    fila["lugares"] = parsed["lugares"]
                if parsed["cultivada"]:
                    fila["cultivada"] = True
                if parsed["states_cult"]:
                    fila["states_cult"] = parsed["states_cult"]
                regionales_by_sp[sp_id].append(fila)
                total_reg_links += 1

        log(f"   Obras regionales indexadas: {len(obras_dict)} | Especies con citas regionales: {len(regionales_by_sp):,} ({total_reg_links:,} menciones)")
        if desfasados:
            log(f"   [aviso] {desfasados:,} filas de las obras traen un baseId desfasado (flora.json cambió desde que se "
                "compilaron); se cruzan por powoId/nombre, pero conviene ejecutar `python actualizar_portal.py regionales`.")
    else:
        log("4) No se encontró data-fuentes/regionales/compilado/regionales_index.json (python scripts/compilar_regionales.py).")

    # 5) Ensamblar payload compacto (incluyendo estimación de ecosistemas para especies sin GPS en capa)
    species_out = {}
    est_count = 0

    for sp_id, base in species_base.items():
        src_upper = [s.upper() for s in base["src_names"]]
        has_cat = any("CATÁLOGO" in s or "CATALOGO" in s or "HOKCHE" in s for s in src_upper)
        has_gbif = any("GBIF" in s for s in src_upper)
        has_pter = any("PTERIDO" in s for s in src_upper)

        fuentes_sp = {}
        if has_cat:
            if not has_gbif and not has_pter:
                fuentes_sp["cat2008"] = {
                    "states": sorted(base["states"]),
                    "alt_min": base["alt_min"],
                    "alt_max": base["alt_max"],
                }
            else:
                gbif_st = gbif_meta[sp_id]["states"] if sp_id in gbif_meta else set()
                pter_st = pter_meta[sp_id]["states"] if sp_id in pter_meta else set()
                only_cat_st = sorted(set(base["states"]) - (gbif_st | pter_st))
                if only_cat_st:
                    fuentes_sp["cat2008"] = {
                        "states": only_cat_st,
                        "alt_min": base["alt_min"],
                        "alt_max": base["alt_max"],
                    }
                elif base["states"]:
                    fuentes_sp["cat2008"] = {
                        "states": sorted(base["states"]),
                        "alt_min": base["alt_min"],
                        "alt_max": base["alt_max"],
                    }

        if sp_id in gbif_meta and (gbif_meta[sp_id]["states"] or gbif_meta[sp_id]["gps_count"] > 0 or gbif_meta[sp_id]["alt_min"] is not None
                                   or gbif_meta[sp_id].get("alt_dem")):
            gm = gbif_meta[sp_id]
            fuentes_sp["gbif"] = {
                "states": sorted(gm["states"]),
                "alt_min": gm["alt_min"],
                "alt_max": gm["alt_max"],
                "gps_count": gm["gps_count"],
            }
            if gm.get("alt_dem"):
                # [mín, máx, nº de ejemplares]: altitud estimada con el modelo de elevación
                fuentes_sp["gbif"]["alt_dem"] = gm["alt_dem"]

        if sp_id in pter_meta and (pter_meta[sp_id]["states"] or pter_meta[sp_id]["gps_count"] > 0 or pter_meta[sp_id]["alt_min"] is not None):
            pm = pter_meta[sp_id]
            fuentes_sp["pterido"] = {
                "states": sorted(pm["states"]),
                "alt_min": pm["alt_min"],
                "alt_max": pm["alt_max"],
                "gps_count": pm["gps_count"],
            }

        ups_list = sorted(ups_by_sp.get(sp_id, ()))
        ecos_list = [
            {"name": ename, "cat": ecat} if ecat else ename
            for ename, ecat in sorted(ecos_by_sp.get(sp_id, {}).items())
        ]
        reg_list = regionales_by_sp.get(sp_id, [])

        # Si no tiene ecosistemas confirmados por GPS, estimar por estados + altitud
        ecos_est_list = []
        if not ecos_list and base["states"] and state_band_ecos:
            est_counter = Counter()
            has_alt = base["alt_min"] is not None or base["alt_max"] is not None
            if has_alt:
                a_min = int(base["alt_min"] if base["alt_min"] is not None else 0)
                a_max = int(base["alt_max"] if base["alt_max"] is not None else 5000)
                b_start = 4600 if a_min >= 4600 else (a_min // 200) * 200
                b_end = 4600 if a_max >= 4600 else (a_max // 200) * 200
                for sig in base["states"]:
                    for b in range(b_start, b_end + 1, 200):
                        est_counter.update(state_band_ecos.get((sig, b), {}))
            else:
                for sig in base["states"]:
                    est_counter.update(state_only_ecos.get(sig, {}))

            if est_counter:
                for ename, _ in est_counter.most_common(5):
                    ecat = eco_cat_lookup.get(ename, "")
                    ecos_est_list.append({"name": ename, "cat": ecat} if ecat else ename)
                est_count += 1

        if ups_list or ecos_list or ecos_est_list or fuentes_sp or reg_list:
            rec = {}
            if ups_list:
                rec["ups_gps"] = ups_list
            if ecos_list:
                rec["ecos_gps"] = ecos_list
            if ecos_est_list:
                rec["ecos_est"] = ecos_est_list
            if fuentes_sp:
                rec["fuentes"] = fuentes_sp
            if reg_list:
                rec["regionales"] = reg_list
            species_out[str(sp_id)] = rec

    payload = {
        "meta": {
            "total_species_enriched": len(species_out),
            "total_obras_regionales": len(obras_dict),
            "with_ups_gps": sum(1 for v in species_out.values() if "ups_gps" in v),
            "with_ecos_gps": sum(1 for v in species_out.values() if "ecos_gps" in v),
            "with_ecos_est": est_count,
            "with_regionales": sum(1 for v in species_out.values() if "regionales" in v),
        },
        "obras": obras_dict,
        "species": species_out,
    }

    sellar(payload)   # flora_hash del flora.json usado (scripts/flora_hash.py)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with OUT_JSON.open("w", encoding="utf-8") as out:
        json.dump(payload, out, separators=(",", ":"), ensure_ascii=False)

    size_mb = OUT_JSON.stat().st_size / (1024 * 1024)
    log(f"\nListo -> {OUT_JSON} ({size_mb:.2f} MB) en {time.time() - t0:.1f}s")
    log(f"   Especies enriquecidas: {payload['meta']['total_species_enriched']:,}")
    log(f"   Con Unidades de Paisaje GPS: {payload['meta']['with_ups_gps']:,}")
    log(f"   Con Ecosistemas GPS (Rodríguez et al. 2010): {payload['meta']['with_ecos_gps']:,}")
    log(f"   Con Ecosistemas estimados (estado/altitud): {payload['meta']['with_ecos_est']:,}")
    log(f"   Con citas en Catálogos Regionales: {payload['meta']['with_regionales']:,}")


if __name__ == "__main__":
    main()