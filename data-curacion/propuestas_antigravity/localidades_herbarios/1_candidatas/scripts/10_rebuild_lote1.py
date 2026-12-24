"""
10_rebuild_lote1.py
Reconstruye el lote 1 corregido (1_candidatas/) tras la revisión de Claude Code (2026-12-24):
  - 28 candidatas en data-curacion/gbif_excluidas_filtro_biogeo.csv -> excluidas_a_revisar.csv
  - 72 candidatas activas -> candidatas.csv (ordenadas por fuerza de la prueba:
      1. publicación + ejemplar determinado por especialista
      2. solo ejemplar (con estado silvestre)
      3. dudosa (Catálogo 2008 cuestionada o solo nivel pais))
  - publicacion_que_la_cita rellena desde regionales/compilado/, infraespecificos_obras_regionales.csv,
    protologos_ubicacion.csv y CLAUDE.md (incluyendo sinónimos y variedades WCVP).
  - Incorpora los ejemplares con ficha_museo HTTP 200 recién consultados (09_fetch_lote1_72_open.py)
    para maximizar las candidatas leídas fuera de GBIF; si ninguna ficha/foto pudo abrirse, lo declara
    explícitamente en nota.
"""
import collections
import csv
import json
import os
import re
import sys
import unicodedata

BASE = r"C:\proyectos\portal_web_flora_venezuela"
OUT = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "1_candidatas")
CACHE = os.path.join(OUT, "cache")
sys.path.insert(0, os.path.join(BASE, "scripts"))
sys.path.insert(0, os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "scripts"))
import coordenadas_relleno
from geo_utils import GeoValidator

def norm(s):
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())

with open(os.path.join(CACHE, "lote1_corr_prep.json"), encoding="utf-8") as f:
    prep = json.load(f)
with open(os.path.join(CACHE, "top100_selected.json"), encoding="utf-8") as f:
    sel = json.load(f)
with open(os.path.join(CACHE, "candidatas_occ_all.json"), encoding="utf-8") as f:
    occ_data = json.load(f)
with open(os.path.join(CACHE, "open_portals_100.json"), encoding="utf-8") as f:
    pcache = json.load(f)

active_cands = prep["active_cands"]
excl_cands = prep["excl_cands"]
pubs_by_powo = dict(prep["pubs_by_powo"])
# Excluir falsos positivos de publicaciones por homónimo de distinto autor:
# - Ocotea cymbarum Kunth = Mespilodaphne cymbarum (77198011-1), NO Cryptocarya moschata (Ocotea cymbarum Spreng. ex Nees)
# - Cordia globosa (Jacq.) Kunth = Varronia globosa, NO Varronia oaxacana
pubs_by_powo["464021-1"] = [p for p in pubs_by_powo.get("464021-1", []) if "ocotea cymbarum" not in p.lower()]
for k_ex, plist in list(pubs_by_powo.items()):
    if any("cordia globosa" in p.lower() for p in plist):
        pubs_by_powo[k_ex] = [p for p in plist if "cordia globosa" not in p.lower()]
selected_specs = sel["selected_specs"]
occ_by_pid = occ_data["occ"]
media_map = occ_data["media"]

# Index all occurrences by gbifID for quick lookup when adding newly verified open-ficha specimens
occ_by_gid = {}
for pid, recs in occ_by_pid.items():
    for r in recs:
        occ_by_gid[r["gbifID"]] = r

def is_open_ficha_confirmed(gid):
    ent = pcache.get(gid)
    if not ent:
        return False
    res = ent.get("result") or {}
    if res.get("status") != 200:
        return False
    txt = res.get("text") or res.get("json") or ""
    if len(txt) < 150:
        return False
    low = txt.lower()
    if "page not found" in low or "404 not found" in low or "no records found" in low:
        return False
    return True

def inst_norm(r):
    ic = (r.get("institutionCode") or "").strip()
    cc = (r.get("collectionCode") or "").strip()
    cn = (r.get("catalogNumber") or "").strip()
    if ic.upper() == "MNHN" or cc.upper() == "P":
        return "P"
    if ic.upper() == "MEISEBG" or cc.upper() == "BR":
        return "BR"
    if ic.upper() == "BOTANY" and cn.startswith(("L.", "U.", "WAG.", "L ")):
        return cn.split(".")[0].split()[0]
    if ic.upper() == "JBRJ" or cc.upper() == "RB":
        return "RB"
    if ic.upper() == "CJBG":
        return "G"
    return ic or cc or "OTHER"

CULT_RE = re.compile(r"\b(?:jard[ií]n\s+bot[aá]nico|botanical\s+garden|cultivad[ao]s?|cultivated|vivero|invernadero|greenhouse|arboretum|huerto)\b", re.I)
SP_CF_RE = re.compile(r"\b(?:sp\.|spp\.|cf\.|aff\.|indet\.)\b", re.I)

def collector_surname(s):
    t = norm(s)
    if not t: return ""
    if "," in (s or ""):
        pre = norm((s or "").split(",", 1)[0])
        toks = [w for w in pre.split() if len(w) >= 3]
        if toks: return toks[0]
    toks = [w for w in t.split() if len(w) >= 3 and w not in ("del", "las", "los", "van", "von", "leg", "coll")]
    return toks[-1] if toks else t.split()[0]

# Deduplicate active_specs strictly by collector_surname + recordNumber, prioritizing confirmed ficha_museo
active_specs = {}
for c in active_cands:
    powo = c["powo_id"]
    pid = c["plant_name_id"]
    cand_pool = list(selected_specs.get(powo, []))
    if not any(is_open_ficha_confirmed(r["gbifID"]) for r in cand_pool):
        for r in occ_by_pid.get(pid, []):
            gid = r["gbifID"]
            if not is_open_ficha_confirmed(gid):
                continue
            if SP_CF_RE.search(r.get("scientificName", "")) or SP_CF_RE.search(r.get("verbatimIdentification", "")) or SP_CF_RE.search(r.get("identificationQualifier", "")):
                continue
            nr = dict(r)
            nr["inst_norm"] = inst_norm(nr)
            nr["img_url"] = media_map.get(gid, "")
            nr["dup_gids"] = []
            nr["is_cult"] = (
                nr.get("basisOfRecord", "").upper() == "LIVING_SPECIMEN"
                or nr.get("establishmentMeans", "").upper() in ("MANAGED", "CULTIVATED")
                or bool(CULT_RE.search(nr.get("locality", "") + " " + nr.get("verbatimLocality", "") + " " + nr.get("habitat", "") + " " + nr.get("occurrenceRemarks", "")))
            )
            cand_pool.append(nr)
            break
    # Group by (collector_surname, number) and keep the single best specimen per collection event
    by_ev = collections.defaultdict(list)
    for r in cand_pool:
        cs = collector_surname(r.get("recordedBy", ""))
        n0 = (r.get("recordNumber") or "").strip().lower()
        gk = (cs, n0) if (n0 and n0 not in ("s.n.", "sn", "[ilegible]")) else ("gid", r["gbifID"])
        by_ev[gk].append(r)
    deduped = []
    for gk, grp in by_ev.items():
        grp.sort(key=lambda x: (0 if is_open_ficha_confirmed(x["gbifID"]) else 1, 0 if x.get("identifiedBy") else 1, x["gbifID"]))
        best = dict(grp[0])
        extra_dups = set(best.get("dup_gids", []))
        for other in grp[1:]:
            extra_dups.add(other["gbifID"])
            extra_dups.update(other.get("dup_gids", []))
        extra_dups.discard(best["gbifID"])
        best["dup_gids"] = sorted(extra_dups)
        deduped.append(best)
    active_specs[powo] = deduped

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

def resolve_state(sp_raw, loc_raw):
    s = norm(sp_raw)
    if s in EXTRA_STATES:
        return EXTRA_STATES[s]
    for k, v in EXTRA_STATES.items():
        if re.search(rf"\b{re.escape(k)}\b", s):
            return v
    for k, v in coordenadas_relleno.ESTADOS.items():
        if norm(k) == s:
            return "DF" if v == "VA" else v
    l = norm(loc_raw)
    for k, v in EXTRA_STATES.items():
        if re.search(rf"\b(?:edo|estado|territorio federal|terr fed|t f)\s+{re.escape(k)}\b", l):
            return v
    return ""

def resolve_municipality(st, county_raw, muni_raw, loc_raw):
    if not st:
        return ""
    for cand_s in (muni_raw, county_raw):
        c = norm(cand_s)
        c = re.sub(r"^(?:municipio|mun|mpio|distrito|dtto|dto|departamento|depto)\s+", "", c).strip()
        if not c:
            continue
        if (st, c) in muni_lookup:
            return muni_lookup[(st, c)]
        if (st, c) in dist_map:
            return dist_map[(st, c)]
    m = re.search(r"\b(?:municipio|mpio\.?|mun\.?)\s+([A-ZÁÉÍÓÚÑ][A-Za-záéíóúñ\s\-]{2,35})", loc_raw or "")
    if m:
        c = norm(m.group(1))
        parts = c.split()
        for k in range(min(4, len(parts)), 0, -1):
            sub = " ".join(parts[:k])
            if (st, sub) in muni_lookup:
                return muni_lookup[(st, sub)]
            if (st, sub) in dist_map:
                return dist_map[(st, sub)]
    return ""

BROAD_REGION_ONLY = {
    "venezuela", "gran sabana", "la gran sabana", "llanos", "los llanos",
    "alto orinoco", "bajo orinoco", "orinoco", "amazonas", "guayana",
    "guayana venezolana", "andes", "los andes", "cordillera de la costa",
    "sierra de perija", "peninsula de paria", "isla de margarita", "margarita",
    "delta del orinoco", "rio orinoco", "rio negro", "rio casiquiare",
}
OLD_PORTS = {"caracas", "maracaibo", "la guaira", "angostura", "ciudad bolivar", "puerto cabello", "cumana"}
FOREIGN_RE = re.compile(r"\b(?:colombia|brasil|brazil|peru|ecuador|guyana|suriname|trinidad|antioquia|cundinamarca|caqueta|vaupes|loreto|roraima|meta\s+dept)\b", re.I)

def is_old_port_only(loc_raw, state_raw, year_str):
    ln = norm(loc_raw)
    sn = norm(state_raw)
    yr = int(year_str) if (year_str and year_str.isdigit()) else None
    if ln in OLD_PORTS or (not ln and sn in OLD_PORTS):
        if yr is None or yr < 1940:
            return True
    if ln in ("caracas", "maracaibo", "la guaira", "angostura"):
        return True
    return False

def is_broad_or_empty_loc(loc_raw, st_name_norm, muni_name_norm):
    ln = norm(loc_raw)
    if not ln or len(ln) < 5:
        return True
    if ln in BROAD_REGION_ONLY or ln in EXTRA_STATES:
        return True
    if st_name_norm and ln in (st_name_norm, f"estado {st_name_norm}", f"edo {st_name_norm}"):
        return True
    if muni_name_norm and ln in (muni_name_norm, f"municipio {muni_name_norm}", f"distrito {muni_name_norm}"):
        return True
    tokens = [w for w in ln.split() if w not in ("venezuela", "estado", "edo", "territorio", "federal", "municipio", "distrito", "de", "del", "la", "el", "los", "las")]
    if len(tokens) <= 1:
        return True
    return False

def has_ambiguous_range(loc_raw):
    s = loc_raw or ""
    if re.search(r"\b(?:between|entre)\b", s, re.I):
        if not re.search(r"\b\d+\s*(?:km|m\b|mi)", s, re.I):
            return True
    m = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:to|a|-|–)\s*(\d+(?:\.\d+)?)\s*k?ms?\b", s, re.I)
    if m and "km" in m.group(0).lower():
        try:
            if abs(float(m.group(2)) - float(m.group(1))) > 10:
                return True
        except ValueError:
            pass
    if re.search(r"\balong\s+road\s+[A-ZÁÉÍÓÚÑ][^,;]*-[A-ZÁÉÍÓÚÑ]", s, re.I) and not re.search(r"\b\d+\s*km\b", s, re.I):
        return True
    return False

MANUAL_COORD_DISCARD = {
    "2515252016": ("pais", "Coord. descartada (7.76694, -72.22500 = ciudad de San Cristóbal, Táchira): contradice '30 km SW of Mérida' (~130 km de desfase) y el estado Táchira vs Mérida; nivel=pais."),
    "1260188514": ("pais", "Contradicción estado vs localidad (stateProvince=Bolívar vs localidad menciona Mérida); baja a nivel=pais y dudas."),
}

def parse_alt(r):
    lo = (r.get("minimumElevationInMeters") or "").strip()
    hi = (r.get("maximumElevationInMeters") or "").strip()
    ve = (r.get("verbatimElevation") or "").strip()
    if lo and hi and lo != hi:
        return f"{lo}-{hi}"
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

def best_museum_url(r):
    gid = r["gbifID"]
    if is_open_ficha_confirmed(gid):
        return pcache[gid]["url"]
    for k in ("references", "occurrenceID"):
        v = (r.get(k) or "").strip()
        if v.startswith("http"):
            return v
    return f"https://www.gbif.org/occurrence/{gid}"

coord_locs = collections.defaultdict(set)
for pid, recs in active_specs.items():
    for r in recs:
        la_s, lo_s = (r.get("decimalLatitude") or "").strip(), (r.get("decimalLongitude") or "").strip()
        if la_s and lo_s:
            try:
                key = (round(float(la_s), 3), round(float(lo_s), 3))
                ln = norm(r.get("locality") or r.get("verbatimLocality") or "")[:60]
                if ln:
                    coord_locs[key].add(ln)
            except ValueError:
                pass
repeated_coords = {k for k, v in coord_locs.items() if len(v) >= 2}

ej_rows = []
esp_rows = []
cand_entries = []  # (sort_key, row_dict)
mano_rows = []

stats = collections.Counter()
discard_reasons = collections.Counter()
LEVEL_RANK = {"punto": 3, "municipio": 2, "estado": 1, "pais": 0}
BLOCKED_INSTS = {"K", "NY", "RB", "JBRJ", "G", "CJBG"}

for c in active_cands:
    powo_id = c["powo_id"]
    wcvp_name = c["nombre_wcvp"]
    recs = active_specs.get(powo_id, [])
    sp_ej = []
    herbs = []
    wild_states = set()
    all_dets = []
    best_url = ""
    has_open_read = False

    for r in recs:
        gid = r["gbifID"]
        inst = r["inst_norm"]
        if inst not in herbs:
            herbs.append(inst)
        bc = (r.get("catalogNumber") or "").strip()
        nom_ej = (r.get("verbatimIdentification") or r.get("scientificName") or wcvp_name).strip()
        colector = (r.get("recordedBy") or "").strip()
        numero = (r.get("recordNumber") or "").strip()
        fecha = (r.get("eventDate") or r.get("year") or "").strip()[:10]
        yr = (r.get("year") or (fecha[:4] if len(fecha) >= 4 and fecha[:4].isdigit() else "")).strip()

        loc_raw = (r.get("locality") or r.get("verbatimLocality") or "").strip()
        sp_raw = (r.get("stateProvince") or "").strip()
        cty_raw = (r.get("county") or "").strip()
        muni_raw = (r.get("municipality") or "").strip()
        hab_raw = (r.get("habitat") or "").strip()
        ve_raw = (r.get("verbatimElevation") or "").strip()

        parts = []
        if sp_raw: parts.append(sp_raw)
        if cty_raw and norm(cty_raw) != norm(sp_raw): parts.append(cty_raw)
        if muni_raw and norm(muni_raw) not in (norm(sp_raw), norm(cty_raw)): parts.append(muni_raw)
        if loc_raw: parts.append(loc_raw)
        if ve_raw and ve_raw not in loc_raw: parts.append(f"alt. {ve_raw}")
        if hab_raw and hab_raw not in loc_raw: parts.append(hab_raw[:120])
        etiqueta = "; ".join(p for p in parts if p) or "Venezuela [sin localidad detallada]"

        leido_en = "ficha_museo" if is_open_ficha_confirmed(gid) else "registro_gbif"
        if leido_en == "ficha_museo":
            has_open_read = True
        stats[f"leido_en:{leido_en}"] += 1

        cult = "si" if r.get("is_cult") else "no"
        alt_m = parse_alt(r)
        tipo = (r.get("typeStatus") or "").strip()
        det = (r.get("identifiedBy") or "").strip()
        anio_det = (r.get("dateIdentified") or "").strip()[:4]
        if anio_det and not anio_det.isdigit():
            m_yr = re.search(r"\b(1[89]\d\d|20[0-2]\d)\b", r.get("dateIdentified") or "")
            anio_det = m_yr.group(1) if m_yr else ""
        if det and det not in all_dets:
            all_dets.append(det)

        url_museo = best_museum_url(r)
        if not best_url or leido_en == "ficha_museo":
            best_url = url_museo
        url_img = (r.get("img_url") or "").strip()

        notas = []
        if r.get("dup_gids"):
            notas.append("Duplicados GBIF: " + ", ".join(r["dup_gids"][:5]))
        if leido_en == "ficha_museo":
            notas.append(f"Ficha abierta ({pcache[gid]['grupo']}) verificada HTTP 200.")

        is_foreign = bool(FOREIGN_RE.search(loc_raw + " " + sp_raw))
        if is_foreign:
            notas.append("Posible homónimo/localidad fronteriza o extranjera en etiqueta; no se asigna estado.")

        st = "" if is_foreign else resolve_state(sp_raw, loc_raw)
        if st and is_old_port_only(loc_raw, sp_raw, yr):
            notas.append(f"Etiqueta antigua solo nombra puerto/ciudad ({loc_raw or sp_raw}); no se asigna estado.")
            st = ""

        muni = resolve_municipality(st, cty_raw, muni_raw, loc_raw) if st else ""

        la_s = (r.get("decimalLatitude") or "").strip()
        lo_s = (r.get("decimalLongitude") or "").strip()
        unc_s = (r.get("coordinateUncertaintyInMeters") or "").strip()

        nivel = "pais"
        out_lat = out_lon = out_unc = out_orig = out_fuente = ""
        confianza = "alta" if (det and leido_en == "ficha_museo") else "media"

        if gid in MANUAL_COORD_DISCARD:
            forced_lvl, forced_note = MANUAL_COORD_DISCARD[gid]
            notas.append(forced_note)
            if forced_lvl == "pais":
                st, muni = "", ""
            nivel = forced_lvl
            stats["coords_descartadas"] += 1
            discard_reasons["e_contradiccion_localidad_coord"] += 1
        elif la_s and lo_s and st:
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
                    except ValueError:
                        pass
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
                    discard_motivo.append("cond. c/d (precisión <3 decimales sin incertidumbre declarada)")
                    discard_reasons["c_baja_precision"] += 1

                if discard_motivo:
                    notas.append(f"Coord. descartada ({la_s}, {lo_s}): " + "; ".join(discard_motivo) + ".")
                    stats["coords_descartadas"] += 1
                else:
                    nivel = "punto"
                    out_lat = f"{la:.5f}"
                    out_lon = f"{lo:.5f}"
                    out_unc = str(int(round(unc_val))) if unc_val is not None else ("2000" if min(dec_la, dec_lo) >= 4 else "5000")
                    out_orig = "museo"
                    if not muni and mu_pt:
                        muni = mu_pt
                    if srtm_warn:
                        notas.append(srtm_warn)
                    stats["coords_aceptadas"] += 1
            except ValueError:
                pass
        elif la_s and lo_s and not st:
            notas.append(f"Coord. descartada ({la_s}, {lo_s}): sin estado válido en etiqueta.")
            discard_reasons["e_sin_estado"] += 1
            stats["coords_descartadas"] += 1

        if nivel != "punto":
            if st and muni:
                nivel = "municipio"
            elif st:
                nivel = "estado"
            else:
                nivel = "pais"
                muni = ""
        if nivel == "estado": muni = ""
        if nivel == "pais": st = muni = ""
        if st and cult == "no":
            wild_states.add(st)
        if nivel == "punto" and leido_en == "registro_gbif":
            confianza = "media"
        if not det:
            confianza = "media"

        row_ej = {
            "gbif_id": gid,
            "institucion": inst,
            "codigo_barras": bc,
            "nombre_en_ejemplar": nom_ej,
            "nombre_portal": "",
            "powo_id": powo_id,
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

    best_n = max(sp_ej, key=lambda x: LEVEL_RANK[x["nivel"]])["nivel"] if sp_ej else "pais"
    best_res = "sin_localidad" if best_n == "pais" else best_n
    excl_cat = c.get("excluida_catalogo") or ""
    pubs = pubs_by_powo.get(powo_id, [])
    pub_str = " | ".join(pubs[:3])

    # Blocked portal manual check only if it changes result
    blocked_sp = [x for x in sp_ej if x["institucion"] in BLOCKED_INSTS and (x["url_imagen"] or x["url_museo"])]
    if blocked_sp:
        b0 = blocked_sp[0]
        motivo_mano = ""
        if best_res == "sin_localidad":
            motivo_mano = "Solo nivel pais; verificar en etiqueta si indica estado/localidad concreta en Venezuela (portal bloqueado)."
        elif excl_cat:
            motivo_mano = f"Cuestionada en Catálogo 2008 ({excl_cat[:90]}); verificar determinación y localidad en foto."
        elif not all_dets and b0["url_imagen"]:
            motivo_mano = "Sin determinador en GBIF; verificar etiqueta de determinación en foto."
        if motivo_mano:
            mano_rows.append({
                "gbif_id": b0["gbif_id"],
                "especie": wcvp_name,
                "enlace": b0["url_imagen"] or b0["url_museo"],
                "que_hay_que_mirar": motivo_mano,
            })

    # Strength tier for ordering:
    # 1 = publicación + ejemplar determinado por especialista (con estado silvestre y no cuestionada en Catálogo)
    # 2 = solo ejemplar (con estado silvestre y no cuestionada en Catálogo)
    # 3 = dudosa (cuestionada en Catálogo 2008, o sin estado silvestre / solo nivel pais)
    if excl_cat or not wild_states:
        tier = 3
        tier_label = "dudosa"
    elif pub_str and all_dets:
        tier = 1
        tier_label = "publicación + especialista"
    elif pub_str:
        tier = 1
        tier_label = "publicación + ejemplar"
    else:
        tier = 2
        tier_label = "solo ejemplar"
    stats[f"tier:{tier}"] += 1
    if has_open_read:
        stats["cands_con_ficha_abierta"] += 1
    else:
        stats["cands_sin_ficha_abierta"] += 1

    c_notas = [f"[Prueba: {tier_label}]"]
    if has_open_read:
        c_notas.append("Al menos 1 ficha abierta del museo verificada HTTP 200.")
    else:
        c_notas.append(f"No se pudo abrir ficha HTTP del museo (herbarios: {','.join(herbs)}; requieren JS/API key o están bloqueados).")
    if not wild_states:
        c_notas.append("Sin estado silvestre confirmado (solo nivel pais; no sostiene candidata por sí sola).")
    if c.get("in_vecino"):
        c_notas.append("Nativa en VE o país limítrofe (WCVP).")

    cand_row = {
        "nombre_gbif": "; ".join(c["nombres_gbif"][:3]),
        "nombre_aceptado_wcvp": wcvp_name,
        "powo_id": powo_id,
        "area_nativa_wcvp": ";".join(c["areas_nativas"]),
        "ejemplares": str(c["n_total"]),
        "estados": ";".join(sorted(wild_states)),
        "determinador": "; ".join(all_dets[:3]),
        "excluida_por_el_catalogo": excl_cat,
        "publicacion_que_la_cita": pub_str,
        "url_museo": best_url,
        "nota": " ".join(c_notas),
    }
    sort_key = (tier, 0 if has_open_read else 1, 0 if all_dets else 1, -len(wild_states), -c["n_events"], wcvp_name)
    cand_entries.append((sort_key, cand_row))

    esp_rows.append({
        "powo_id": powo_id,
        "nombre": wcvp_name,
        "herbarios_consultados": ";".join(herbs),
        "ejemplares_leidos": str(len(sp_ej)),
        "resultado": best_res,
        "nota": f"[{tier_label}] {c['n_events']} colectas GBIF; {len(wild_states)} est. silvestres; ficha_abierta={'si' if has_open_read else 'no'}.",
    })

gv.close()

# Sort candidatas.csv by strength of evidence!
cand_entries.sort(key=lambda x: x[0])
cand_rows = [x[1] for x in cand_entries]

# Build excluidas_a_revisar.csv (the 28 species excluded by gbif_excluidas_filtro_biogeo.csv)
excl_rows = []
for c in excl_cands:
    powo_id = c["powo_id"]
    recs = selected_specs.get(powo_id, [])
    dets = []
    best_u = ""
    for r in recs:
        if r.get("identifiedBy") and r["identifiedBy"] not in dets:
            dets.append(r["identifiedBy"])
        if not best_u:
            best_u = best_museum_url(r)
    pubs = pubs_by_powo.get(powo_id, [])
    excl_rows.append({
        "nombre_gbif": "; ".join(c["nombres_gbif"][:3]),
        "nombre_aceptado_wcvp": c["nombre_wcvp"],
        "powo_id": powo_id,
        "area_nativa_wcvp": ";".join(c["areas_nativas"]),
        "ejemplares": str(c["n_total"]),
        "estados": "",
        "determinador": "; ".join(dets[:3]),
        "excluida_por_el_catalogo": c.get("excluida_catalogo") or "",
        "publicacion_que_la_cita": " | ".join(pubs[:3]),
        "url_museo": best_u,
        "motivo_filtro_biogeo": c.get("motivo_filtro_biogeo", ""),
        "nota": "Separada del lote 1 por estar en data-curacion/gbif_excluidas_filtro_biogeo.csv; solo cuenta si una publicación o especialista del grupo la confirma en Venezuela.",
    })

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
CAND_COLS = [
    "nombre_gbif", "nombre_aceptado_wcvp", "powo_id", "area_nativa_wcvp", "ejemplares",
    "estados", "determinador", "excluida_por_el_catalogo", "publicacion_que_la_cita", "url_museo", "nota"
]
EXCL_COLS = CAND_COLS[:-1] + ["motivo_filtro_biogeo", "nota"]
MANO_COLS = ["gbif_id", "especie", "enlace", "que_hay_que_mirar"]

write_csv("ejemplares.csv", EJ_COLS, ej_rows)
write_csv("especies_revisadas.csv", ESP_COLS, esp_rows)
write_csv("candidatas.csv", CAND_COLS, cand_rows)
write_csv("excluidas_a_revisar.csv", EXCL_COLS, excl_rows)
write_csv("para_abrir_a_mano.csv", MANO_COLS, mano_rows)

print("\nStats:", dict(stats))
print("Discard reasons:", dict(discard_reasons))
print("Species results:", dict(collections.Counter(r["resultado"] for r in esp_rows)))
