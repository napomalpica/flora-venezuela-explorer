"""
07_rebuild_fase1b.py
Reconstruye 1b_nombre_antiguo/ tras la revisión de Claude Code (2026-12-24):
  1. Usa auditoria_estricta_1b.json (última determinación manda; fuera tipos de otra especie aceptada;
     comparación estricta de autor; excluye además NY 1928497479 Acinodendron glandulosum Kuntze —
     holotipo de Kuntze 1580 en Galipán, distinto de A. glandulosum (Sw.) Kuntze de Jamaica).
  2. Quita las 3 especies ya integradas (Baccharis wurdackeana, Monnina duidae, Duckeella linearilabia)
     de nombre_antiguo.csv, ejemplares.csv, especies_revisadas.csv y endemismo_a_revisar.csv.
  3. Lee la localidad completa (recupera estados inequívocos escritos en la localidad como
     Casiquiare/Vasiva/Pasimoni -> AM, Colonia Tovar -> AR, Merida -> ME; si stateProvince
     contradice la localidad o es relleno de Ginebra CJBG, baja a nivel='pais', estado='',
     y añade nota + entrada en para_abrir_a_mano.csv si es portal bloqueado).
  4. Ordena nombre_antiguo.csv por categoría de prueba:
     segura (localidad clara + determinador especialista o tipo) -> probable -> dudosa.
"""
import collections
import csv
import json
import os
import re
import sys
import unicodedata

BASE = r"C:\proyectos\portal_web_flora_venezuela"
LH = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios")
OUT = os.path.join(LH, "1b_nombre_antiguo")
CACHE = os.path.join(OUT, "cache")
sys.path.insert(0, os.path.join(BASE, "scripts"))
sys.path.insert(0, os.path.join(LH, "0_piloto", "scripts"))
import coordenadas_relleno
from geo_utils import GeoValidator

ALREADY_INTEGRATED = {"183882-1", "691755-1", "77216830-1"}
ALREADY_INTEGRATED_NAMES = {"baccharis wurdackeana", "monnina duidae", "duckeella linearilabia"}
# Manual exclusions discovered during deep type & duplicate redetermination audit:
# - NY 1928497479: Holotype of Acinodendron glandulosum Kuntze (Kuntze 1580, Galipán), NOT (Sw.) Kuntze (Jamaica)
# - 2515455701 (Naturalis) & 1252680291 (K): Steyermark 88283 (Hato de Nuria, BO), redetermined as Solanum nuricum M.Nee by M. H. Nee (1989) in NY 1928530418 and US 1321052667
EXTRA_EXCLUDED_GIDS = {"1928497479", "2515455701", "1252680291"}

def norm(s):
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())

with open(os.path.join(CACHE, "auditoria_estricta_1b.json"), encoding="utf-8") as f:
    aud = json.load(f)
pcache_p = os.path.join(CACHE, "open_portals_1b.json")
pcache = json.load(open(pcache_p, encoding="utf-8")) if os.path.exists(pcache_p) else {}

p1_rows = []
with open(os.path.join(LH, "especies_objetivo.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        if r["prioridad"].strip() != "1":
            continue
        if r["powo_id"].strip() in ALREADY_INTEGRATED or r["nombre"].strip().lower() in ALREADY_INTEGRATED_NAMES:
            continue
        p1_rows.append(r)
p1_rows.sort(key=lambda r: (0 if r["estatus"].strip() == "Endémica de Venezuela" else 1, r["nombre"]))

def is_open_ficha_confirmed(gid):
    ent = pcache.get(gid)
    if not ent: return False
    res = ent.get("result") or {}
    if res.get("status") != 200: return False
    txt = res.get("text") or res.get("json") or ""
    low = txt.lower()
    return len(txt) >= 150 and "page not found" not in low and "404 not found" not in low and "no records found" not in low

def inst_norm(o):
    ic = (o.get("institutionCode") or "").strip()
    cc = (o.get("collectionCode") or "").strip()
    cn = (o.get("catalogNumber") or "").strip()
    if ic.upper() == "MNHN" or cc.upper() == "P": return "P"
    if ic.upper() == "MEISEBG" or cc.upper() == "BR": return "BR"
    if ic.upper() == "BOTANY" and cn.startswith(("L.", "U.", "WAG.", "L ")): return cn.split(".")[0].split()[0]
    if ic.upper() == "JBRJ" or cc.upper() == "RB": return "RB"
    if ic.upper() == "CJBG": return "G"
    return ic or cc or "OTHER"

gv = GeoValidator()
muni_lookup = {(st, norm(nm)): nm for mid, nm, st, g, pg in gv.municipios}
dist_map = {}
dp = os.path.join(BASE, "data-curacion", "distritos_municipios.csv")
if os.path.exists(dp):
    with open(dp, encoding="utf-8-sig") as f:
        for r in csv.DictReader(l for l in f if not l.startswith("#")):
            st = (r.get("estado") or "").strip().upper()
            old = norm(r.get("distrito_antiguo") or r.get("nombre_antiguo") or "")
            new = (r.get("municipio_actual") or r.get("municipio") or "").strip()
            if st and old and new and "," not in new and ";" not in new and "/" not in new:
                if (st, norm(new)) in muni_lookup:
                    dist_map[(st, old)] = muni_lookup[(st, norm(new))]

EXTRA_STATES = {
    "vargas": "DF", "la guaira": "DF", "distrito federal": "DF", "distrito capital": "DF",
    "amazonas": "AM", "territorio federal amazonas": "AM", "t f amazonas": "AM", "tfa": "AM",
    "anzoategui": "AN", "apure": "AP", "aragua": "AR", "barinas": "BA",
    "bolivar": "BO", "carabobo": "CA", "cojedes": "CO",
    "delta amacuro": "DA", "territorio federal delta amacuro": "DA",
    "dependencias federales": "DE", "falcon": "FA", "guarico": "GU",
    "lara": "LA", "merida": "ME", "miranda": "MI", "monagas": "MO",
    "nueva esparta": "NE", "portuguesa": "PO", "sucre": "SU",
    "tachira": "TA", "trujillo": "TR", "yaracuy": "YA", "zulia": "ZU",
}

# Unambiguous toponyms/state strings inside full locality text when stateProvince is empty
LOC_UNAMBIGUOUS_STATE = [
    ("AM", re.compile(r"\b(?:territorio\s+(?:federal\s+)?(?:de\s+)?amazonas|casiquiari|casiquiare|pasimoni|pacimoni|vasiva)\b", re.I)),
    ("AR", re.compile(r"\b(?:coloniam\s+tovar|colonia\s+tovar)\b", re.I)),
    ("ME", re.compile(r"\b(?:m[eé]rida\s*\[m[eé]rida\]|^m[eé]rida$)\b", re.I)),
    ("BO", re.compile(r"\b(?:ptari[\-\s]?tepui|roraima|gran\s+sabana|edo\.?\s*bol[ií]var|estado\s+bol[ií]var)\b", re.I)),
    ("DA", re.compile(r"\b(?:delta\s+amacuro)\b", re.I)),
    ("DF", re.compile(r"\b(?:distrito\s+federal|distrito\s+capital|upper\s+cotiza)\b", re.I)),
]

def resolve_state_from_full(sp_raw, loc_raw, contradiccion):
    if contradiccion:
        return ""  # Contradiction between stateProvince and locality -> goes to pais & doubts!
    s = norm(sp_raw)
    if s in EXTRA_STATES: return EXTRA_STATES[s]
    for k, v in EXTRA_STATES.items():
        if re.search(rf"\b{re.escape(k)}\b", s): return v
    for k, v in coordenadas_relleno.ESTADOS.items():
        if norm(k) == s: return "DF" if v == "VA" else v
    # Read full locality text when stateProvince is empty!
    l = norm(loc_raw)
    for k, v in EXTRA_STATES.items():
        if re.search(rf"\b(?:edo|estado|territorio federal|territorio de|terr fed|t f)\s+{re.escape(k)}\b", l):
            return v
    for st_code, rx in LOC_UNAMBIGUOUS_STATE:
        if rx.search(loc_raw or ""):
            return st_code
    return ""

def resolve_municipality(st, county_raw, muni_raw, loc_raw):
    if not st: return ""
    for cand_s in (muni_raw, county_raw):
        c = re.sub(r"^(?:municipio|mun|mpio|distrito|dtto|dto|departamento|depto)\s+", "", norm(cand_s)).strip()
        if not c: continue
        if (st, c) in muni_lookup: return muni_lookup[(st, c)]
        if (st, c) in dist_map: return dist_map[(st, c)]
    m = re.search(r"\b(?:municipio|mpio\.?|mun\.?)\s+([A-ZÁÉÍÓÚÑ][A-Za-záéíóúñ\s\-]{2,35})", loc_raw or "")
    if m:
        parts = norm(m.group(1)).split()
        for k in range(min(4, len(parts)), 0, -1):
            sub = " ".join(parts[:k])
            if (st, sub) in muni_lookup: return muni_lookup[(st, sub)]
            if (st, sub) in dist_map: return dist_map[(st, sub)]
    return ""

BROAD_REGION_ONLY = {
    "venezuela", "gran sabana", "la gran sabana", "llanos", "los llanos",
    "alto orinoco", "bajo orinoco", "orinoco", "amazonas", "guayana",
    "guayana venezolana", "andes", "los andes", "cordillera de la costa",
    "sierra de perija", "peninsula de paria", "isla de margarita", "margarita",
    "delta del orinoco", "rio orinoco", "rio negro", "rio casiquiare",
}
OLD_PORTS = {"caracas", "maracaibo", "la guaira", "angostura", "ciudad bolivar", "puerto cabello", "cumana"}
FOREIGN_RE = re.compile(r"\b(?:colombia|brasil|brazil|peru|ecuador|guyana|suriname|trinidad|antioquia|cundinamarca|caqueta|vaupes|loreto|roraima\s+state|meta\s+dept)\b", re.I)
CULT_RE = re.compile(r"\b(?:jard[ií]n\s+bot[aá]nico|botanical\s+garden|cultivad[ao]s?|cultivated|vivero|invernadero|greenhouse|arboretum|huerto)\b", re.I)

def is_old_port_only(loc_raw, state_raw, year_str):
    ln, sn = norm(loc_raw), norm(state_raw)
    yr = int(year_str) if (year_str and year_str.isdigit()) else None
    if ln in OLD_PORTS or (not ln and sn in OLD_PORTS):
        if yr is None or yr < 1940: return True
    return ln in ("caracas", "maracaibo", "la guaira", "angostura", "venezuela caracas")

def is_broad_or_empty_loc(loc_raw, st_name_norm, muni_name_norm):
    ln = norm(loc_raw)
    if not ln or len(ln) < 5 or ln in BROAD_REGION_ONLY or ln in EXTRA_STATES: return True
    if st_name_norm and ln in (st_name_norm, f"estado {st_name_norm}", f"edo {st_name_norm}"): return True
    if muni_name_norm and ln in (muni_name_norm, f"municipio {muni_name_norm}", f"distrito {muni_name_norm}"): return True
    tokens = [w for w in ln.split() if w not in ("venezuela", "estado", "edo", "territorio", "federal", "municipio", "distrito", "de", "del", "la", "el", "los", "las")]
    return len(tokens) <= 1

def has_ambiguous_range(loc_raw):
    s = loc_raw or ""
    if re.search(r"\b(?:between|entre)\b", s, re.I) and not re.search(r"\b\d+\s*(?:km|m\b|mi)", s, re.I): return True
    m = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:to|a|-|–)\s*(\d+(?:\.\d+)?)\s*k?ms?\b", s, re.I)
    if m and "km" in m.group(0).lower():
        try:
            if abs(float(m.group(2)) - float(m.group(1))) > 10: return True
        except ValueError: pass
    if re.search(r"\balong\s+road\s+[A-ZÁÉÍÓÚÑ][^,;]*-[A-ZÁÉÍÓÚÑ]", s, re.I) and not re.search(r"\b\d+\s*km\b", s, re.I): return True
    return False

def parse_alt(o):
    lo, hi, ve = (o.get("minimumElevationInMeters") or "").strip(), (o.get("maximumElevationInMeters") or "").strip(), (o.get("verbatimElevation") or "").strip()
    if lo and hi and lo != hi: return f"{lo}-{hi}"
    if lo: return lo
    if hi: return hi
    if ve:
        nums = re.findall(r"\d+(?:\.\d+)?", ve)
        if nums:
            if re.search(r"\b(?:ft|feet|pies)\b", ve, re.I) and not re.search(r"\bm\b", ve, re.I):
                vals = [str(int(round(float(x) * 0.3048))) for x in nums[:2]]
                return "-".join(vals) if len(vals) == 2 and vals[0] != vals[1] else vals[0]
            return f"{nums[0]}-{nums[1]}" if len(nums) >= 2 and nums[0] != nums[1] else nums[0]
    return ""

def parse_alt_nums(s):
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", str(s or ""))]
    return (min(nums), max(nums)) if nums else (None, None)

def best_museum_url(gid, o):
    if is_open_ficha_confirmed(gid): return pcache[gid]["url"]
    for k in ("references", "occurrenceID"):
        v = (o.get(k) or "").strip()
        if v.startswith("http"): return v
    return f"https://www.gbif.org/occurrence/{gid}"

def collector_surname(s):
    """Extract normalized main surname (ignoring initials like 'J. W. K.')."""
    t = norm(s)
    if not t:
        return ""
    # If comma present in original, first part before comma is surname (e.g. 'Moritz, J. W. K.')
    if "," in (s or ""):
        pre = norm((s or "").split(",", 1)[0])
        toks = [w for w in pre.split() if len(w) >= 3]
        if toks:
            return toks[0]
    toks = [w for w in t.split() if len(w) >= 3 and w not in ("del", "las", "los", "van", "von", "leg", "coll")]
    return toks[-1] if toks else t.split()[0]

# Build set of (powo_id, collector_surname, number) rejected due to redetermination/type of another species
# so un-updated duplicates (like Naturalis 2515455701 = Steyermark 88283, isotype of Solanum nuricum) are also excluded!
with open(os.path.join(CACHE, "fase1b_raw.json"), encoding="utf-8") as f:
    raw_1b = json.load(f)
raw_by_gid = {h["gbif_id"]: h["occ"] for h in raw_1b["valid_hits"]}
rej_coll_nums = set()
for rej in aud["rejected"]:
    mots = " ".join(rej.get("motivos", [])) if isinstance(rej.get("motivos"), list) else str(rej.get("motivo", ""))
    if any(k in mots for k in ("determinacion_posterior", "det_posterior", "tipo_de_otra_especie")):
        o_r = raw_by_gid.get(rej["gbif_id"], {})
        cs = collector_surname(o_r.get("recordedBy", ""))
        rn = (o_r.get("recordNumber") or "").strip().lower()
        if cs and rn and rn not in ("s.n.", "sn"):
            rej_coll_nums.add((rej.get("powo_id", ""), cs, rn))

# Filter out EXTRA_EXCLUDED_GIDS and duplicates of rejected redetermined/type collections
passed_hits = []
excluded_dup_redet = 0
for h in aud["passed"]:
    if h["gbif_id"] in EXTRA_EXCLUDED_GIDS:
        continue
    o = h["occ"]
    cs = collector_surname(o.get("recordedBy", ""))
    rn = (o.get("recordNumber") or "").strip().lower()
    if cs and rn and (h["entry"]["powo_id"], cs, rn) in rej_coll_nums:
        excluded_dup_redet += 1
        continue
    passed_hits.append(h)
print(f"Duplicados de colectas redeterminadas/tipo de otra especie excluidos: {excluded_dup_redet}")
by_powo = collections.defaultdict(list)
for h in passed_hits:
    by_powo[h["entry"]["powo_id"]].append(h)

coord_locs = collections.defaultdict(set)
for h in passed_hits:
    o = h["occ"]
    la_s, lo_s = (o.get("decimalLatitude") or "").strip(), (o.get("decimalLongitude") or "").strip()
    if la_s and lo_s:
        try:
            key = (round(float(la_s), 3), round(float(lo_s), 3))
            ln = norm(o.get("locality") or o.get("verbatimLocality") or "")[:60]
            if ln: coord_locs[key].add(ln)
        except ValueError: pass
repeated_coords = {k for k, v in coord_locs.items() if len(v) >= 2}

ej_rows = []
na_entries = []  # (sort_key, row_dict)
esp_rows = []
mano_rows = []
stats = collections.Counter()
discard_reasons = collections.Counter()
LEVEL_RANK = {"punto": 3, "municipio": 2, "estado": 1, "pais": 0}
BLOCKED_INSTS = {"K", "NY", "RB", "JBRJ", "G", "CJBG"}

for p1 in p1_rows:
    pw = p1["powo_id"].strip()
    nm_portal = p1["nombre"].strip()
    is_end = (p1["estatus"].strip() == "Endémica de Venezuela")
    hits = by_powo.get(pw, [])
    if not hits:
        esp_rows.append({
            "powo_id": pw,
            "nombre": nm_portal,
            "herbarios_consultados": "GBIF(zip)",
            "ejemplares_leidos": "0",
            "resultado": "sin_ejemplares",
            "nota": "Sin ejemplares válidos escondidos bajo otro nombre tras auditoría de determinaciones y autores.",
        })
        continue

    groups = collections.defaultdict(list)
    for h in hits:
        o = h["occ"]
        c0 = collector_surname(o.get("recordedBy", ""))
        n0 = (o.get("recordNumber") or "").strip().lower()
        gk = (c0, n0) if (n0 and n0 not in ("s.n.", "sn")) else ("gid", h["gbif_id"])
        groups[gk].append(h)

    reps = []
    for gk, grp in groups.items():
        def rscore(h):
            o = h["occ"]
            s = 0
            if is_open_ficha_confirmed(h["gbif_id"]): s += 15
            if o.get("typeStatus"): s += 12
            if not h.get("contradiccion_estado"): s += 10
            if o.get("locality") or o.get("verbatimLocality"): s += 8
            if o.get("stateProvince"): s += 5
            if o.get("identifiedBy"): s += 5
            return s
        grp.sort(key=rscore, reverse=True)
        best = dict(grp[0])
        best["dup_gids"] = [x["gbif_id"] for x in grp[1:]]
        reps.append(best)

    reps.sort(key=lambda h: (0 if h["occ"].get("typeStatus") else 1, 0 if not h.get("contradiccion_estado") else 1, 0 if is_open_ficha_confirmed(h["gbif_id"]) else 1, h["gbif_id"]))
    chosen = reps if is_end else reps[:10]

    sp_ej = []
    herbs = []
    wild_states = set()
    gbif_spp = set()
    raw_names = set()
    n_tipos = 0
    has_det = False
    has_contrad = False

    for h in chosen:
        gid = h["gbif_id"]
        o = h["occ"]
        inst = inst_norm(o)
        if inst not in herbs: herbs.append(inst)
        bc = (o.get("catalogNumber") or "").strip()
        nom_ej = h["raw_name"].strip()
        raw_names.add(h["entry"]["taxon_name"])
        if h["gbif_species"]: gbif_spp.add(h["gbif_species"])
        colector = (o.get("recordedBy") or "").strip()
        numero = (o.get("recordNumber") or "").strip()
        fecha = (o.get("eventDate") or o.get("year") or "").strip()[:10]
        yr = (o.get("year") or (fecha[:4] if len(fecha) >= 4 and fecha[:4].isdigit() else "")).strip()

        loc_raw = (o.get("locality") or o.get("verbatimLocality") or "").strip()
        sp_raw = (o.get("stateProvince") or "").strip()
        cty_raw = (o.get("county") or "").strip()
        muni_raw = (o.get("municipality") or "").strip()
        hab_raw = (o.get("habitat") or "").strip()
        ve_raw = (o.get("verbatimElevation") or "").strip()

        parts = []
        if sp_raw: parts.append(sp_raw)
        if cty_raw and norm(cty_raw) != norm(sp_raw): parts.append(cty_raw)
        if muni_raw and norm(muni_raw) not in (norm(sp_raw), norm(cty_raw)): parts.append(muni_raw)
        if loc_raw: parts.append(loc_raw)
        if ve_raw and ve_raw not in loc_raw: parts.append(f"alt. {ve_raw}")
        if hab_raw and hab_raw not in loc_raw: parts.append(hab_raw[:120])
        etiqueta = "; ".join(p for p in parts if p) or "Venezuela [sin localidad detallada]"

        leido_en = "ficha_museo" if is_open_ficha_confirmed(gid) else "registro_gbif"
        stats[f"leido_en:{leido_en}"] += 1

        is_cult = (
            o.get("basisOfRecord", "").upper() == "LIVING_SPECIMEN"
            or o.get("establishmentMeans", "").upper() in ("MANAGED", "CULTIVATED")
            or bool(CULT_RE.search(loc_raw + " " + hab_raw + " " + (o.get("occurrenceRemarks") or "")))
        )
        cult = "si" if is_cult else "no"
        alt_m = parse_alt(o)
        tipo = (o.get("typeStatus") or "").strip()
        if tipo: n_tipos += 1
        det = (o.get("identifiedBy") or "").strip()
        if det: has_det = True
        anio_det = (o.get("dateIdentified") or "").strip()[:4]
        if anio_det and not anio_det.isdigit():
            m_yr = re.search(r"\b(1[89]\d\d|20[0-2]\d)\b", o.get("dateIdentified") or "")
            anio_det = m_yr.group(1) if m_yr else ""

        url_museo = best_museum_url(gid, o)
        url_img = (h.get("img_url") or "").strip()

        notas = [f"En GBIF bajo '{h['gbif_species'] or 'sin species'}' (campo {h['source_field']})."]
        if h.get("dup_gids"):
            notas.append("Duplicados GBIF: " + ", ".join(h["dup_gids"][:5]))
        if leido_en == "ficha_museo":
            notas.append(f"Ficha abierta ({pcache[gid]['grupo']}) verificada HTTP 200.")

        contrad = h.get("contradiccion_estado") or ""
        if contrad:
            has_contrad = True
            notas.append(contrad + "; pasa a nivel=pais y dudas.")

        is_foreign = bool(FOREIGN_RE.search(loc_raw + " " + sp_raw))
        if is_foreign:
            notas.append("Posible homónimo/localidad fronteriza o extranjera; no se asigna estado.")

        st = "" if is_foreign else resolve_state_from_full(sp_raw, loc_raw, contrad)
        if st and is_old_port_only(loc_raw, sp_raw, yr):
            notas.append(f"Etiqueta antigua solo nombra puerto/ciudad ({loc_raw or sp_raw}); no se asigna estado.")
            st = ""
        muni = resolve_municipality(st, cty_raw, muni_raw, loc_raw) if st else ""

        la_s, lo_s, unc_s = (o.get("decimalLatitude") or "").strip(), (o.get("decimalLongitude") or "").strip(), (o.get("coordinateUncertaintyInMeters") or "").strip()
        nivel = "pais"
        out_lat = out_lon = out_unc = out_orig = out_fuente = ""
        confianza = "alta" if (leido_en == "ficha_museo" and (det or tipo) and not contrad) else "media"

        if la_s and lo_s and st and not contrad:
            try:
                la, lo = float(la_s), float(lo_s)
                discard_motivo = []
                if is_broad_or_empty_loc(loc_raw, norm(sp_raw), norm(muni)):
                    discard_motivo.append("cond. a (localidad vacía o amplia)")
                    discard_reasons["a_localidad_vacia_o_amplia"] += 1
                if has_ambiguous_range(loc_raw):
                    discard_motivo.append("cond. a (tramo/rango sin punto concreto)")
                    discard_reasons["a_rango_ambiguo"] += 1
                if (round(la, 3), round(lo, 3)) in repeated_coords:
                    discard_motivo.append("cond. b (coordenada repetida en localidades distintas)")
                    discard_reasons["b_repetida"] += 1
                unc_val = None
                if unc_s:
                    try:
                        unc_val = float(unc_s)
                        if unc_val > 10000:
                            discard_motivo.append(f"cond. c (incertidumbre {int(unc_val)} m > 10 km)")
                            discard_reasons["c_incertidumbre_gt_10km"] += 1
                    except ValueError: pass
                if gv.es_redondeada_medio_grado(la, lo):
                    discard_motivo.append("cond. d (redondeada a grado o medio grado)")
                    discard_reasons["d_redondeada"] += 1
                st_pt, _ = gv.estado_de_punto(la, lo)
                if st_pt != st:
                    discard_motivo.append(f"cond. e (cae en {st_pt or 'mar/exterior'} != {st})")
                    discard_reasons["e_fuera_estado_o_mar"] += 1
                _, mu_pt, _ = gv.municipio_de_punto(la, lo)
                if muni and mu_pt and norm(mu_pt) != norm(muni):
                    discard_motivo.append(f"cond. e (cae en municipio {mu_pt} != {muni})")
                    discard_reasons["e_fuera_municipio"] += 1
                cc = gv.centroide_cercano(la, lo, 2.0)
                if cc:
                    discard_motivo.append(f"centroide <2 km ({cc})")
                    discard_reasons["centroide_lt_2km"] += 1
                srtm_warn = ""
                amin, amax = parse_alt_nums(alt_m)
                if amin is not None and not discard_motivo:
                    dem = gv.elevacion_dem(la, lo, radio_m=1000)
                    if dem:
                        if amax < dem["min"] - 800 or amin > dem["max"] + 800:
                            discard_motivo.append(f"cond. e (altitud {alt_m} m incompatible con SRTM {dem['min']}-{dem['max']} m)")
                            discard_reasons["e_altitud_srtm"] += 1
                        elif (amax < dem["min"] - 200 or amin > dem["max"] + 200) or (abs(0.5 * (amin + amax) - dem["median"]) > 250 and not (dem["min"] <= amin <= dem["max"])):
                            srtm_warn = f"Desfase altitudinal SRTM: etiqueta {alt_m} m vs SRTM {dem['min']}-{dem['max']} m (mediana {dem['median']} m)."
                            confianza = "media"
                dec_la = len(la_s.split(".")[1]) if "." in la_s else 0
                dec_lo = len(lo_s.split(".")[1]) if "." in lo_s else 0
                if unc_val is None and max(dec_la, dec_lo) < 3:
                    discard_motivo.append("cond. c/d (precisión <3 decimales sin incertidumbre)")
                    discard_reasons["c_baja_precision"] += 1

                if discard_motivo:
                    notas.append(f"Coord. descartada ({la_s}, {lo_s}): " + "; ".join(discard_motivo) + ".")
                    stats["coords_descartadas"] += 1
                else:
                    nivel = "punto"
                    out_lat, out_lon = f"{la:.5f}", f"{lo:.5f}"
                    out_unc = str(int(round(unc_val))) if unc_val is not None else ("2000" if min(dec_la, dec_lo) >= 4 else "5000")
                    out_orig = "museo"
                    if not muni and mu_pt: muni = mu_pt
                    if srtm_warn: notas.append(srtm_warn)
                    stats["coords_aceptadas"] += 1
            except ValueError: pass
        elif la_s and lo_s:
            notas.append(f"Coord. descartada ({la_s}, {lo_s}): {'contradicción estado/localidad' if contrad else 'sin estado válido en etiqueta'}.")
            discard_reasons["e_sin_estado_o_contrad"] += 1
            stats["coords_descartadas"] += 1

        if nivel != "punto":
            if st and muni: nivel = "municipio"
            elif st: nivel = "estado"
            else: nivel = "pais"; muni = ""
        if nivel == "estado": muni = ""
        if nivel == "pais": st = muni = ""
        if st and cult == "no": wild_states.add(st)
        if nivel == "punto" and leido_en == "registro_gbif": confianza = "media"

        row_ej = {
            "gbif_id": gid,
            "institucion": inst,
            "codigo_barras": bc,
            "nombre_en_ejemplar": nom_ej,
            "nombre_portal": nm_portal,
            "powo_id": pw,
            "colector": colector,
            "numero": numero,
            "fecha": fecha,
            "etiqueta_transcrita": etiqueta,
            "leido_en": leido_en,
            "estado": st,
            "municipio": muni,
            "nivel": nivel,
            "lat": out_lat,
            "lon": out_lon,
            "incertidumbre_m": out_unc,
            "origen_coordenada": out_orig,
            "fuente_toponimo": out_fuente,
            "altitud_m": alt_m,
            "cultivada": cult,
            "tipo": tipo,
            "determinador": det,
            "anio_det": anio_det,
            "url_museo": url_museo,
            "url_imagen": url_img,
            "confianza": confianza,
            "nota": " ".join(notas).strip(),
        }
        ej_rows.append(row_ej)
        sp_ej.append(row_ej)
        stats[f"nivel:{nivel}"] += 1

        # Add Piper funckii (Ginebra CJBG) and any other blocked-portal contradiction or endemic/type sin_localidad to para_abrir_a_mano.csv
        if inst in BLOCKED_INSTS and (contrad or ((is_end or tipo) and nivel == "pais")) and (url_img or url_museo):
            q_mirar = (
                "Etiqueta de Ginebra (CJBG) dice 'prov. de Caracas-Galisian Hauteur 4000 pds' con stateProvince='Bolivar State' (relleno); mirar foto para confirmar si es Galipán (DF)."
                if gid == "1144651285" else
                f"Portal bloqueado ({inst}): verificar en foto localidad/estado real de '{nom_ej}'."
            )
            mano_rows.append({
                "gbif_id": gid,
                "especie": nm_portal,
                "enlace": url_img or url_museo,
                "que_hay_que_mirar": q_mirar,
            })

    best_n = max(sp_ej, key=lambda x: LEVEL_RANK[x["nivel"]])["nivel"]
    best_res = "sin_localidad" if best_n == "pais" else best_n

    # Classify species in nombre_antiguo.csv: segura / probable / dudosa
    # Segura: localidad clara (estado/municipio/punto silvestre) Y (determinación de especialista O ejemplar tipo confirmado)
    has_clear_loc_det_or_type = any(
        x["estado"] and x["cultivada"] == "no" and (x["determinador"] or x["tipo"])
        for x in sp_ej
    )
    has_clear_loc = bool(wild_states)
    if has_clear_loc_det_or_type:
        cat_ord, cat_lbl = 1, "segura"
    elif has_clear_loc:
        cat_ord, cat_lbl = 2, "probable"
    else:
        cat_ord, cat_lbl = 3, "dudosa"
    stats[f"cat:{cat_lbl}"] += 1

    na_row = {
        "powo_id": pw,
        "nombre_portal": nm_portal,
        "nombre_en_ejemplar": "; ".join(sorted(raw_names)[:3]),
        "especie_segun_gbif": "; ".join(sorted(gbif_spp)[:3]) or "[sin especie]",
        "ejemplares": str(len(sp_ej)),
        "tipos": str(n_tipos),
        "estados_nuevos": ";".join(sorted(wild_states)),
        "nota": f"[{cat_lbl}] {'ENDÉMICA. ' if is_end else ''}{len(sp_ej)} ej. deduplicados; mejor nivel={best_res}" + ("; incluye registro con contradicción estado-localidad bajado a pais." if has_contrad else "."),
    }
    sort_key = (cat_ord, 0 if is_end else 1, -n_tipos, -len(wild_states), -len(sp_ej), nm_portal)
    na_entries.append((sort_key, na_row))

    esp_rows.append({
        "powo_id": pw,
        "nombre": nm_portal,
        "herbarios_consultados": ";".join(herbs),
        "ejemplares_leidos": str(len(sp_ej)),
        "resultado": best_res,
        "nota": f"[{cat_lbl}] Recuperada bajo {'; '.join(sorted(raw_names)[:2])}; {len(wild_states)} est. nuevo(s).",
    })

gv.close()

na_entries.sort(key=lambda x: x[0])
na_rows = [x[1] for x in na_entries]

# Deduplicate para_abrir_a_mano by gbif_id (keep max 1 per species)
seen_mp = set()
mano_dedup = []
for m in mano_rows:
    if m["especie"] not in seen_mp:
        seen_mp.add(m["especie"])
        mano_dedup.append(m)

# endemismo_a_revisar.csv WITHOUT Duckeella linearilabia (already integrated!) -> 5 species
end_rev_rows = [
    {
        "powo_id": "60450126-2",
        "nombre": "Bomarea lopezii",
        "basonimo": "Bomarea lopezii Hofreiter & E.Rodr.",
        "tratado_como": "No figura en Nuevo Catálogo (2008); tipo en Perú",
        "obra": "Hofreiter & Rodríguez, Revista Peru. Biol. 13(1): 37 (2006)",
        "pagina": "37",
        "fuera_de_venezuela_prueba": "IPNI cita holotipo en Perú: Trujillo, Lomas de Virú, 550 m, A. López et al. 8423 (probable confusión Trujillo Perú/Venezuela).",
        "url": "https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:60450126-2",
        "nota": "Único respaldo en portal: WCVP; 0 ejemplares venezolanos en GBIF.",
    },
    {
        "powo_id": "49864-2",
        "nombre": "Catasetum charlesworthii",
        "basonimo": "Catasetum naso var. charlesworthii Mansf.",
        "tratado_como": "Catasetum naso (no endémica)",
        "obra": "Hokche et al. (2008), Nuevo Catálogo de la Flora Vascular de Venezuela; Mansfeld, Repert. Spec. Nov. Regni Veg. 31: 120 (1932)",
        "pagina": "756",
        "fuera_de_venezuela_prueba": "IPNI indica tipo del basónimo en Perú (Western South America); Catálogo 2008 p. 756 trata Catasetum naso como no endémica.",
        "url": "https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:49864-2",
        "nota": "Único respaldo en portal: WCVP; 0 ejemplares venezolanos en GBIF.",
    },
    {
        "powo_id": "1215464-2",
        "nombre": "Stelis simplicilabia",
        "basonimo": "Pleurothallis simplicilabia C.Schweinf.",
        "tratado_como": "No figura en Nuevo Catálogo (2008); tipo en Perú",
        "obra": "Schweinfurth, Revista Acad. Colomb. Ci. Exact. 5: 350 (1943)",
        "pagina": "350",
        "fuera_de_venezuela_prueba": "IPNI cita tipo del basónimo en Cuzco, Perú (Western South America).",
        "url": "https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:1215464-2",
        "nota": "Único respaldo en portal: WCVP; 0 ejemplares venezolanos en GBIF.",
    },
    {
        "powo_id": "77374035-1",
        "nombre": "Cattleya braemii",
        "basonimo": "Cattleya gaskelliana Braem (nom. illeg.)",
        "tratado_como": "Cattleya gaskelliana (no endémica)",
        "obra": "Hokche et al. (2008), Nuevo Catálogo de la Flora Vascular de Venezuela",
        "pagina": "756",
        "fuera_de_venezuela_prueba": "Nuevo Catálogo (2008, p. 756) trata Cattleya gaskelliana como no endémica.",
        "url": "https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:77374035-1",
        "nota": "Único respaldo en portal: WCVP; revisar delimitación taxonómica.",
    },
    {
        "powo_id": "1038505-2",
        "nombre": "Pleurothallopsis mulderae",
        "basonimo": "Restrepiopsis mulderae Luer",
        "tratado_como": "Restrepiopsis mulderae (sin marca de endemismo en Catálogo 2008)",
        "obra": "Hokche et al. (2008), Nuevo Catálogo de la Flora Vascular de Venezuela",
        "pagina": "780",
        "fuera_de_venezuela_prueba": "Nuevo Catálogo (2008, p. 780) lista Restrepiopsis mulderae sin marca de endemismo.",
        "url": "https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:1038505-2",
        "nota": "Único respaldo en portal: WCVP; comprobar distribución fuera de Venezuela.",
    },
]

def write_csv(fn, cols, rows):
    p = os.path.join(OUT, fn)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {fn}: {len(rows)} rows")

EJ_COLS = [
    "gbif_id", "institucion", "codigo_barras", "nombre_en_ejemplar", "nombre_portal", "powo_id",
    "colector", "numero", "fecha", "etiqueta_transcrita", "leido_en", "estado", "municipio",
    "nivel", "lat", "lon", "incertidumbre_m", "origen_coordenada", "fuente_toponimo",
    "altitud_m", "cultivada", "tipo", "determinador", "anio_det", "url_museo", "url_imagen",
    "confianza", "nota"
]
ESP_COLS = ["powo_id", "nombre", "herbarios_consultados", "ejemplares_leidos", "resultado", "nota"]
NA_COLS = ["powo_id", "nombre_portal", "nombre_en_ejemplar", "especie_segun_gbif", "ejemplares", "tipos", "estados_nuevos", "nota"]
END_COLS = ["powo_id", "nombre", "basonimo", "tratado_como", "obra", "pagina", "fuera_de_venezuela_prueba", "url", "nota"]
MANO_COLS = ["gbif_id", "especie", "enlace", "que_hay_que_mirar"]

write_csv("ejemplares.csv", EJ_COLS, ej_rows)
write_csv("nombre_antiguo.csv", NA_COLS, na_rows)
write_csv("especies_revisadas.csv", ESP_COLS, esp_rows)
write_csv("endemismo_a_revisar.csv", END_COLS, end_rev_rows)
write_csv("para_abrir_a_mano.csv", MANO_COLS, mano_dedup)

print("\nStats Phase 1b (corregida):", dict(stats))
print("Discard reasons:", dict(discard_reasons))
print("Categorías nombre_antiguo:", {k: stats[k] for k in ("cat:segura", "cat:probable", "cat:dudosa")})
for r in na_rows:
    if r["nota"].startswith("[segura]") or "ENDÉMICA" in r["nota"]:
        print(" ", r["nombre_portal"], "|", r["estados_nuevos"], "| tipos:", r["tipos"], "|", r["nota"])
