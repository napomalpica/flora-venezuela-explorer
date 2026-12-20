import csv
import json
import math
import random
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "duplicados_v2"
sys.path.insert(0, str(ROOT / "scripts"))

def norm_str(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"\s+", " ", s).strip()

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(min(1.0, a)))

# 1. Load data
data = json.loads((OUT / "candidates_1195_and_raw_gbif.json").read_text(encoding="utf-8"))
candidates = data["candidates"]
raw = data["raw_gbif"]

# Load flora.json synonym/species lookup -> map any binomial to accepted species name
flora = json.loads((ROOT / "docs/data/flora.json").read_text(encoding="utf-8"))
sp_by_id = {s[0]: s[3] for s in flora["species"]}
bino_to_acc = {}
for s in flora["species"]:
    bino_to_acc[s[3].lower()] = s[3]
for syn in flora.get("synonyms", []):
    # syn: [name, acc_id, ...]
    if syn and len(syn) >= 2 and syn[1] in sp_by_id:
        bino_to_acc.setdefault(syn[0].lower(), sp_by_id[syn[1]])

def resolve_species(rec: dict) -> tuple[str, str]:
    """Return (raw_binomial, resolved_accepted_or_raw)."""
    sp = (rec.get("species") or "").strip()
    if not sp:
        sci = (rec.get("scientificName") or "").strip().split()
        if len(sci) >= 2:
            sp = f"{sci[0]} {sci[1]}"
    acc = bino_to_acc.get(sp.lower(), sp)
    return sp, acc

# Load quality tables & caches
cal_g = json.loads((ROOT / "data-fuentes/adicionales/calidad_gbif.json").read_text(encoding="utf-8"))["datos"]
cal_p = json.loads((ROOT / "data-fuentes/adicionales/calidad_pteridoportal.json").read_text(encoding="utf-8"))["datos"]

def load_csv_nocomment(p):
    with open(p, encoding="utf-8-sig") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))

err_rows = load_csv_nocomment(ROOT / "data-curacion/coordenadas_erroneas_gbif.csv")
err_ids = {r["gbif_id"].strip() for r in err_rows if (r.get("decision") or "").strip().lower() != "mantener"}

rell_rows = load_csv_nocomment(ROOT / "data-curacion/coordenadas_relleno.csv")
rell_coords = {(round(float(r["lat"]), 4), round(float(r["lon"]), 4)) for r in rell_rows}
rell_p = json.loads((ROOT / "data-fuentes/adicionales/coordenadas_relleno_pterido.json").read_text(encoding="utf-8"))
if isinstance(rell_p, dict):
    for k in rell_p.get("coordenadas", rell_p.keys()):
        if isinstance(k, str) and "|" in k:
            a, b = k.split("|")[:2]
            try:
                rell_coords.add((round(float(a), 4), round(float(b), 4)))
            except Exception:
                pass
        elif isinstance(k, list) and len(k) >= 2:
            rell_coords.add((round(float(k[0]), 4), round(float(k[1]), 4)))

# Conflict groups with final decision (pending, estado_declarado, excluir, estado:XX -> coordinate NOT good!)
bad_conflict_groups = {}
for fn in ["conflictos_estado_gbif.csv", "conflictos_estado_pteridoportal.csv"]:
    for r in load_csv_nocomment(ROOT / "data-curacion" / fn):
        dec = (r.get("decision") or "").strip() or (r.get("decision_aplicada") or "").strip() or "pendiente"
        if dec != "coordenada":
            gkey = f"{round(float(r['lat']), 4)}|{round(float(r['lon']), 4)}|{r['institucion']}|{r['estado_declarado']}"
            bad_conflict_groups[gkey] = dec

# Known Venezuelan major city / state / country centroids (lat, lon, label)
CENTROIDS = [
    (10.4806, -66.9036, "centroide Caracas"),
    (10.5000, -66.9167, "centroide Caracas"),
    (10.4880, -66.8792, "centroide Caracas"),
    (10.4910, -66.9020, "centroide Caracas"),
    (10.6544, -71.6300, "centroide Maracaibo"),
    (10.1620, -68.0077, "centroide Valencia"),
    (10.0678, -69.3474, "centroide Barquisimeto"),
    (8.5897, -71.1561, "centroide Mérida"),
    (8.6000, -71.1500, "centroide Mérida"),
    (7.7669, -72.2250, "centroide San Cristóbal"),
    (9.3667, -70.4333, "centroide Trujillo"),
    (11.4045, -69.6734, "centroide Coro"),
    (10.2469, -67.5958, "centroide Maracay"),
    (10.1333, -64.6833, "centroide Barcelona"),
    (10.4539, -64.1826, "centroide Cumaná"),
    (9.7457, -63.1832, "centroide Maturín"),
    (8.1292, -63.5409, "centroide Ciudad Bolívar"),
    (5.6639, -67.6236, "centroide Puerto Ayacucho"),
    (9.0575, -62.0500, "centroide Tucupita"),
    (7.8878, -67.4724, "centroide San Fernando de Apure"),
    (8.6226, -70.2075, "centroide Barinas"),
    (9.0418, -69.7421, "centroide Guanare"),
    (9.6612, -68.5827, "centroide San Carlos"),
    (9.9115, -67.3538, "centroide San Juan de los Morros"),
    (10.3399, -68.7425, "centroide San Felipe"),
    (11.0333, -63.8628, "centroide La Asunción"),
    (10.5990, -66.9332, "centroide La Guaira"),
    (10.3445, -67.0433, "centroide Los Teques"),
    (8.0000, -66.0000, "centroide Venezuela"),
    (6.4238, -66.5897, "centroide Venezuela"),
    (7.0758, -65.9119, "centroide Venezuela"),
    (7.1224, -66.1696, "centroide Venezuela"),
    # State centroids (common georef defaults)
    (3.4168, -65.8561, "centroide estado Amazonas"),
    (6.3000, -63.5000, "centroide estado Bolívar"),
    (8.5000, -71.1667, "centroide estado Mérida"),
]

# State normalizer
STATE_MAP = {
    "amazonas": "AM", "territorio federal amazonas": "AM", "t.f. amazonas": "AM", "t. f. amazonas": "AM", "am": "AM",
    "anzoategui": "AN", "an": "AN",
    "apure": "AP", "ap": "AP",
    "aragua": "AR", "ar": "AR",
    "barinas": "BA", "ba": "BA",
    "bolivar": "BO", "bo": "BO",
    "carabobo": "CA", "ca": "CA",
    "cojedes": "CO", "co": "CO",
    "delta amacuro": "DA", "territorio federal delta amacuro": "DA", "t.f. delta amacuro": "DA", "da": "DA",
    "dependencias federales": "DE", "de": "DE", "los roques": "DE", "nueva esparta": "NE",
    "distrito federal": "DF", "distrito capital": "DF", "vargas": "DF", "la guaira": "DF", "df": "DF", "dc": "DF", "va": "DF",
    "falcon": "FA", "fa": "FA",
    "guarico": "GU", "gu": "GU",
    "lara": "LA", "la": "LA",
    "merida": "ME", "me": "ME",
    "miranda": "MI", "mi": "MI",
    "monagas": "MO", "mo": "MO",
    "ne": "NE",
    "portuguesa": "PO", "po": "PO",
    "sucre": "SU", "su": "SU",
    "tachira": "TA", "ta": "TA",
    "trujillo": "TR", "tr": "TR",
    "yaracuy": "YA", "ya": "YA",
    "zulia": "ZU", "zu": "ZU",
}

def norm_state(s: str) -> str:
    k = norm_str(s).replace("estado ", "").replace("edo. ", "").replace("edo ", "").strip(" .,;")
    return STATE_MAP.get(k, "")

def norm_number(n: str) -> str:
    """Normalize collector number preserving EVERY suffix (118449 != 118449-A)!"""
    s = norm_str(n)
    s = re.sub(r"^(?:#|no\.?|n\.?|num\.?|col\.?)\s*", "", s)
    s = re.sub(r"[\s\-_/]+", "", s)
    # Remove leading zeros on purely numeric prefix? Keep exact alphanumeric string without spaces/hyphens
    return s

def is_sn(n: str) -> bool:
    s = norm_str(n)
    return not s or s in ("sn", "s.n.", "s.n", "s/n", "sin numero", "none", "0", "unknown") or not re.search(r"\d", s)

def extract_date(rec: dict) -> tuple:
    """Return (year_int_or_None, month_int_or_None, day_int_or_None, raw_str)."""
    ed = (rec.get("eventDate") or "").strip()
    y = (rec.get("year") or "").strip()
    m = (rec.get("month") or "").strip()
    d = (rec.get("day") or "").strip()
    yi = int(y) if y.isdigit() else None
    mi = int(m) if m.isdigit() else None
    di = int(d) if d.isdigit() else None
    if ed:
        # Handle ISO YYYY-MM-DD or YYYY-MM or YYYY
        mt = re.match(r"^(\d{4})(?:-(\d{1,2})(?:-(\d{1,2}))?)?", ed)
        if mt:
            yi = yi or int(mt.group(1))
            if mt.group(2):
                mi = mi or int(mt.group(2))
            if mt.group(3):
                di = di or int(mt.group(3))
    raw_d = f"{yi:04d}" + (f"-{mi:02d}" if mi else "") + (f"-{di:02d}" if di else "") if yi else ed
    return yi, mi, di, raw_d

PRE1900_COLLECTORS = {"linden", "funck", "schlim", "moritz", "fendler", "spruce", "karsten", "humboldt", "bonpland", "birschel", "otto", "ernst", "wagener", "gollmer", "preuss", "eggers", "rusby", "squires", "crueger"}

def collector_tokens(s: str) -> set[str]:
    """Extract normalized surname/name tokens of length >= 3 (excluding connectors & titles)."""
    s = norm_str(s)
    s = re.sub(r"\b(?:et al|and|y|e|de|del|la|las|los|da|do|dos|van|von|der|jr|sr|dr|prof|mr|mrs|ms|hno|bro|fr|rev|coll|col|leg|with|con|hermanos)\b", " ", s)
    toks = set(re.findall(r"[a-z]{3,}", s))
    return toks

def collectors_compatible(c_dest: str, c_src: str) -> tuple[bool, str]:
    nd, ns = norm_str(c_dest), norm_str(c_src)
    if not nd or not ns:
        return False, "colector_vacio"
    if nd == ns:
        return True, ""
    td, ts = collector_tokens(c_dest), collector_tokens(c_src)
    if not td or not ts:
        return False, "colector_sin_tokens"
    # Check primary collector overlap: first long token (surname) of at least one must appear in the other
    inter = td & ts
    if not inter:
        return False, f"colector_distinto ({c_dest} vs {c_src})"
    # If both have >= 2 distinct people (separated by ; & , and) check if there are totally incompatible surnames
    # Specifically detect cases where one is "Steyermark & Liesner" and the other is "Steyermark & Maguire" (different co-collectors!)
    # Count distinct people roughly by splitting on ; or & or ' | '
    # Check non-shared tokens of length >= 4 that look like surnames (not given names of the same collector)
    # Better: split into person-chunks by ; | &
    def split_people(raw_s):
        # First normalize ", &" -> "&"
        parts = re.split(r"\s*(?:;|\||&|\band\b|\bwith\b|\by\b)\s*", norm_str(raw_s))
        out = []
        for p in parts:
            tks = [t for t in re.findall(r"[a-z]{3,}", p) if t not in ("et", "al", "del", "las", "los", "van", "von", "der", "de", "la", "da", "do", "col", "leg", "jr", "sr", "hno", "bro", "rev", "dr")]
            if tks:
                out.append(set(tks))
        return out
    pd, ps = split_people(c_dest), split_people(c_src)
    # If one list has a single person and the other has multiple people -> allow ONLY if one says "et al" or the single person matches the FIRST person of the other?
    # Wait: README rule 1 says: "mismo colector completo, mismo número con su sufijo y misma fecha"
    # If both list >=2 people and the co-collectors have ZERO overlap between their non-first people -> reject!
    if len(pd) >= 2 and len(ps) >= 2:
        co_d = set().union(*pd[1:])
        co_s = set().union(*ps[1:])
        if not (co_d & co_s):
            return False, f"co_colectores_distintos ({c_dest} vs {c_src})"
    # Also check first person matches first person (or any person if order swapped in rare cases, but first token should overlap)
    if pd and ps and not (pd[0] & ps[0]):
        # Maybe order swapped like "Liesner & Steyermark" vs "Steyermark & Liesner"? Check if ALL people match!
        all_d = set().union(*pd)
        all_s = set().union(*ps)
        if len(all_d & all_s) < min(len(pd), len(ps)):
            return False, f"colector_principal_distinto ({c_dest} vs {c_src})"
    return True, ""

LOC_STOP = {
    "venezuela", "estado", "edo", "municipio", "mpio", "distrito", "dtto", "dpto", "departamento",
    "parroquia", "territorio", "federal", "near", "cerca", "from", "along", "road", "carretera",
    "camino", "trail", "forest", "bosque", "selva", "monte", "cerro", "sierra", "serrania",
    "rio", "river", "quebrada", "cano", "lago", "laguna", "valle", "slope", "slopes", "ridge",
    "summit", "cumbre", "base", "camp", "campamento", "entre", "between", "hacia", "sobre",
    "sector", "parte", "zona", "area", "region", "alrededores", "vicinity", "above", "below",
    "north", "south", "east", "west", "norte", "sur", "este", "oeste", "upper", "lower",
    "alto", "alta", "bajo", "baja", "gran", "grande", "nuevo", "nueva", "viejo", "vieja",
    "san", "santa", "santo", "los", "las", "del", "con", "por", "para", "sin", "the", "and",
    "parque", "nacional", "national", "park", "reserva", "forestal", "montana", "montane",
    "cloud", "evergreen", "tropical", "wet", "dry", "humid", "humedo", "seco", "sabana",
    "savanna", "paramo", "swamp", "marsh", "bank", "banks", "margin", "border", "side",
    "approx", "aprox", "ca", "km", "miles", "meters", "metros", "msnm", "elev", "alt",
    "amazonas", "anzoategui", "apure", "aragua", "barinas", "bolivar", "carabobo", "cojedes",
    "delta", "amacuro", "falcon", "guarico", "lara", "merida", "miranda", "monagas",
    "nueva", "esparta", "portuguesa", "sucre", "tachira", "trujillo", "vargas", "yaracuy", "zulia",
    "distrito", "capital", "dependencias", "federales",
}

def loc_tokens(loc: str) -> set[str]:
    tks = set(re.findall(r"[a-z]{4,}", norm_str(loc)))
    return tks - LOC_STOP

def is_empty_loc(loc: str) -> bool:
    s = norm_str(loc).strip(" .,;:-")
    if not s or s in ("venezuela", "s.l.", "sl", "unknown", "sin localidad"):
        return True
    if norm_state(s):
        return True
    return len(s) <= 3

def check_centroid(lat: float, lon: float, loc_src: str, year: int | None, col_src: str) -> str:
    """Return reason string if coordinate looks like a city/state/country centroid, else ''."""
    low_loc = norm_str(loc_src)
    # Check exact round-degree coordinates (e.g. 8.0, -66.0)
    if abs(lat - round(lat)) < 1e-4 and abs(lon - round(lon)) < 1e-4:
        return f"coordenada_grado_entero ({lat}, {lon})"
    for clat, clon, label in CENTROIDS:
        dist = haversine_km(lat, lon, clat, clon)
        if dist <= 2.5:
            # Allow ONLY if locality explicitly describes a specific site IN that city (e.g., Jardim Botanico? No, that's cultivated!)
            # Actually for Venezuela, Caracas centroid (10.4806, -66.9036) on historical or generic labels is a textbook bad centroid!
            city = label.replace("centroide estado ", "").replace("centroide ", "").lower()
            if "estado" in label or "venezuela" in label:
                return f"{label} ({lat:.4f}, {lon:.4f})"
            # City centroid: reject if pre-1900, or if locality is vague/short or mentions a mountain/road/different place
            is_hist = (year is not None and year < 1900) or bool(collector_tokens(col_src) & PRE1900_COLLECTORS)
            if is_hist:
                return f"{label}_historico ({lat:.4f}, {lon:.4f})"
            if is_empty_loc(loc_src) or len(low_loc) < 25 or norm_str(city) == low_loc.strip(" ."):
                return f"{label}_localidad_generica ({lat:.4f}, {lon:.4f})"
            # Even with longer locality, if it's within 0.5 km of exact city-hall centroid (like 10.4806, -66.9036), it's a geocoder centroid!
            if dist <= 0.6:
                return f"{label}_exacto ({lat:.4f}, {lon:.4f})"
    return ""

# Evaluate ALL 1,195 candidates!
heredadas = []
descartadas = []
discrepantes = []
reasons = Counter()

for c in candidates:
    gd_id = str(c["gbif_id_destino"]).strip()
    gf_id = str(c["gbif_id_fuente"]).strip()
    rd = raw[gd_id]
    rf = raw[gf_id]

    sp_portal = c["especie"]
    powo_id = c["powo_id"]
    lat = float(c["lat_propuesta"])
    lon = float(c["lon_propuesta"])

    sp_d_raw, sp_d_acc = resolve_species(rd)
    sp_f_raw, sp_f_acc = resolve_species(rf)

    col_d = (rd.get("recordedBy") or "").strip()
    col_f = (rf.get("recordedBy") or "").strip()
    num_d = (rd.get("recordNumber") or "").strip()
    num_f = (rf.get("recordNumber") or "").strip()
    yd, md, dd, date_d = extract_date(rd)
    yf, mf, df, date_f = extract_date(rf)
    loc_d = (rd.get("locality") or "").strip()
    loc_f = (rf.get("locality") or "").strip()
    st_d = norm_state(rd.get("stateProvince") or "") or norm_state(c.get("estado_destino") or "")
    st_f = norm_state(rf.get("stateProvince") or "") or norm_state(c.get("estado_fuente") or "")
    inst_d = (rd.get("institutionCode") or c.get("inst_destino") or "").strip()
    inst_f = (rf.get("institutionCode") or c.get("inst_fuente") or "").strip()
    unc_raw = (rf.get("coordinateUncertaintyInMeters") or "").strip()
    try:
        unc_m = float(unc_raw) if unc_raw else None
    except ValueError:
        unc_m = None

    def reject(motivo: str):
        reasons[motivo.split(" (")[0].split(":")[0]] += 1
        descartadas.append({
            "gbif_id_destino": gd_id, "institucion_destino": inst_d,
            "especie": sp_portal, "powo_id": powo_id,
            "gbif_id_fuente": gf_id, "institucion_fuente": inst_f,
            "colector_destino": col_d, "colector_fuente": col_f,
            "numero_destino": num_d, "numero_fuente": num_f,
            "fecha_destino": date_d, "fecha_fuente": date_f,
            "estado_destino": st_d, "estado_fuente": st_f,
            "lat": lat, "lon": lon, "incertidumbre_m": unc_raw,
            "localidad_destino": loc_d, "localidad_fuente": loc_f,
            "motivo": motivo,
        })

    # RULE 4: Discrepant species determination
    if sp_d_acc.lower() != sp_f_acc.lower():
        reasons["identificacion_discrepante"] += 1
        discrepantes.append({
            "gbif_id_destino": gd_id, "institucion_destino": inst_d,
            "especie_destino": sp_d_raw, "especie_destino_wcvp": sp_d_acc,
            "determinador_destino": (rd.get("identifiedBy") or "").strip(),
            "fecha_det_destino": (rd.get("dateIdentified") or "").strip(),
            "gbif_id_fuente": gf_id, "institucion_fuente": inst_f,
            "especie_fuente": sp_f_raw, "especie_fuente_wcvp": sp_f_acc,
            "determinador_fuente": (rf.get("identifiedBy") or "").strip(),
            "fecha_det_fuente": (rf.get("dateIdentified") or "").strip(),
            "colector_destino": col_d, "colector_fuente": col_f,
            "numero_destino": num_d, "numero_fuente": num_f,
            "fecha_destino": date_d, "fecha_fuente": date_f,
            "localidad_destino": loc_d, "localidad_fuente": loc_f,
        })
        continue

    # RULE 1a: Exact number with suffix (no s.n.)
    if is_sn(num_d) or is_sn(num_f):
        reject(f"numero_sn_o_vacio ({num_d} vs {num_f})")
        continue
    if norm_number(num_d) != norm_number(num_f):
        reject(f"numero_o_sufijo_distinto ({num_d} vs {num_f})")
        continue

    # RULE 1b: Full collector match
    ok_col, why_col = collectors_compatible(col_d, col_f)
    if not ok_col:
        reject(why_col)
        continue

    # RULE 1c: Date match
    if yd and yf and yd != yf:
        reject(f"anio_distinto ({date_d} vs {date_f})")
        continue
    if md and mf and md != mf:
        reject(f"mes_distinto ({date_d} vs {date_f})")
        continue
    if dd and df and dd != df:
        reject(f"dia_distinto ({date_d} vs {date_f})")
        continue
    year_eff = yd or yf
    is_pre1900 = (year_eff is not None and year_eff < 1900) or bool((collector_tokens(col_d) | collector_tokens(col_f)) & PRE1900_COLLECTORS)

    # RULE 3: Source coordinate quality!
    # 3a. Uncertainty <= 20 km
    if unc_m is not None and unc_m > 20000:
        reject(f"incertidumbre_mayor_20km ({unc_m} m)")
        continue
    # 3b. coordenadas_erroneas_gbif.csv
    if gf_id in err_ids:
        reject("fuente_en_coordenadas_erroneas_gbif")
        continue
    # 3c. coordenadas_relleno
    if (round(lat, 4), round(lon, 4)) in rell_coords:
        reject(f"fuente_en_coordenadas_relleno ({lat}, {lon})")
        continue
    # 3d. calidad_gbif / calidad_pteridoportal flags on SOURCE record!
    cal_dict = cal_p if gf_id.startswith("PP") else cal_g
    crec = cal_dict["registros"].get(gf_id)
    if crec:
        motivos_cal = crec[0]
        gkey = crec[1] if len(crec) > 1 else ""
        bad_mots = []
        for m in motivos_cal:
            if m == "conflicto_estado":
                dec_g = bad_conflict_groups.get(gkey)
                if dec_g:
                    bad_mots.append(f"conflicto_estado:{dec_g}")
            elif m in ("coordenada_erronea", "cultivado", "incertidumbre", "altitud_discordante", "altitud_fuera_de_nicho"):
                bad_mots.append(m)
        if bad_mots:
            reject("fuente_rechazada_por_calidad_gbif:" + "+".join(bad_mots))
            continue
    # Also check destination is not cultivated
    cal_d_dict = cal_p if gd_id.startswith("PP") else cal_g
    drec = cal_d_dict["registros"].get(gd_id)
    if drec and "cultivado" in drec[0]:
        reject("destino_cultivado")
        continue
    # 3e. Centroid check
    cent_why = check_centroid(lat, lon, loc_f, year_eff, col_f)
    if cent_why:
        reject(f"fuente_centroide:{cent_why}")
        continue

    # RULE 2 & Pre-1900 locality compatibility!
    if st_d and st_f and st_d != st_f:
        reject(f"estado_distinto ({st_d} vs {st_f})")
        continue

    dest_empty = is_empty_loc(loc_d)
    src_empty = is_empty_loc(loc_f)
    if src_empty:
        reject("fuente_sin_localidad_escrita")
        continue

    nota_parts = []
    if is_pre1900:
        if dest_empty:
            reject("colecta_pre1900_sin_localidad_en_destino")
            continue
        td_loc, tf_loc = loc_tokens(loc_d), loc_tokens(loc_f)
        if not (td_loc & tf_loc):
            reject(f"colecta_pre1900_localidad_no_coincide ({loc_d[:50]} vs {loc_f[:50]})")
            continue
        nota_parts.append("pre-1900 con localidad coincidente")
    else:
        if dest_empty:
            # Require at least matching year (and ideally full date) if destination has no locality
            if not (yd and yf and yd == yf):
                reject("sin_localidad_en_destino_y_sin_fecha_comun")
                continue
            nota_parts.append("sin localidad en destino")
        else:
            td_loc, tf_loc = loc_tokens(loc_d), loc_tokens(loc_f)
            if td_loc and tf_loc and not (td_loc & tf_loc):
                # Check substring match for short/inflected toponyms (prefix 5 chars)
                pref_d = {t[:5] for t in td_loc if len(t) >= 5}
                pref_f = {t[:5] for t in tf_loc if len(t) >= 5}
                if not (pref_d & pref_f):
                    reject(f"localidades_sin_toponimo_comun ({loc_d[:55]} vs {loc_f[:55]})")
                    continue

    # If date missing on one side, require matching locality toponym
    if not (yd and yf):
        if dest_empty:
            reject("sin_fecha_comun_y_sin_localidad_destino")
            continue
        nota_parts.append("fecha incompleta en uno de los ejemplares; localidad compatible")

    heredadas.append({
        "gbif_id_destino": gd_id,
        "institucion_destino": inst_d,
        "especie": sp_portal,
        "powo_id": powo_id,
        "gbif_id_fuente": gf_id,
        "institucion_fuente": inst_f,
        "colector": col_f or col_d,
        "numero": num_f,
        "fecha": date_f or date_d,
        "estado": st_f or st_d,
        "lat": lat,
        "lon": lon,
        "incertidumbre_m": unc_raw,
        "localidad_destino": loc_d,
        "localidad_fuente": loc_f,
        "primer_punto": c["primer_punto"],
        "nota": "; ".join(nota_parts),
    })

print(f"=== DIAGNOSTIC SUMMARY (1,195 CANDIDATES) ===")
print(f"  heredadas:                 {len(heredadas)}")
print(f"  identificacion_discrepante:{len(discrepantes)}")
print(f"  descartadas:               {len(descartadas)}")
print(f"  TOTAL CHECKED:             {len(heredadas) + len(discrepantes) + len(descartadas)}")
print("\nRejection / discrepancy breakdown:")
for k, v in reasons.most_common():
    print(f"  {v:4d}  {k}")

uniq_h_pts = {(r["especie"], round(r["lat"], 3), round(r["lon"], 3)) for r in heredadas}
uniq_h_spp = {r["especie"] for r in heredadas}
first_h_spp = {r["especie"] for r in heredadas if r["primer_punto"] == "si"}
print(f"\nHeredadas impact: {len(heredadas)} rows | {len(uniq_h_pts)} unique new points | {len(uniq_h_spp)} species | {len(first_h_spp)} first-point species")

# Write outputs
def write_csv(path, rows, cols):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

HER_COLS = ["gbif_id_destino", "institucion_destino", "especie", "powo_id", "gbif_id_fuente", "institucion_fuente", "colector", "numero", "fecha", "estado", "lat", "lon", "incertidumbre_m", "localidad_destino", "localidad_fuente", "primer_punto", "nota"]
write_csv(OUT / "heredadas.csv", heredadas, HER_COLS)

DESC_COLS = ["gbif_id_destino", "institucion_destino", "especie", "powo_id", "gbif_id_fuente", "institucion_fuente", "colector_destino", "colector_fuente", "numero_destino", "numero_fuente", "fecha_destino", "fecha_fuente", "estado_destino", "estado_fuente", "lat", "lon", "incertidumbre_m", "localidad_destino", "localidad_fuente", "motivo"]
write_csv(OUT / "descartadas.csv", descartadas, DESC_COLS)

DISC_COLS = ["gbif_id_destino", "institucion_destino", "especie_destino", "especie_destino_wcvp", "determinador_destino", "fecha_det_destino", "gbif_id_fuente", "institucion_fuente", "especie_fuente", "especie_fuente_wcvp", "determinador_fuente", "fecha_det_fuente", "colector_destino", "colector_fuente", "numero_destino", "numero_fuente", "fecha_destino", "fecha_fuente", "localidad_destino", "localidad_fuente"]
write_csv(OUT / "identificacion_discrepante.csv", discrepantes, DISC_COLS)

# Print 15 sample heredadas for eyeball inspection
print("\n=== SAMPLE 12 HEREDADAS ===")
for r in heredadas[:12]:
    print(f"  {r['especie']} ({r['primer_punto']}) | {r['colector']} #{r['numero']} ({r['fecha']}) | {r['estado']} ({r['lat']},{r['lon']}) | dest={r['localidad_destino'][:45]} | src={r['localidad_fuente'][:45]} | nota={r['nota']}")
