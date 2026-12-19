import csv
import json
import math
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "D_localidades"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))
import leer_gbif
import generar_ocurrencias_gps as ocu

from shapely.geometry import shape, Point
from shapely.strtree import STRtree

flora = json.load(open(ROOT / "docs" / "data" / "flora.json", encoding="utf-8"))
resp = json.load(open(ROOT / "docs" / "explorador" / "data" / "respaldo.json", encoding="utf-8"))["species"]
sp_by_id = {s[0]: s for s in flora["species"]}
exact, bino = ocu.load_flora_lookup()

est_geo = json.load(open(ROOT / "docs" / "explorador" / "data" / "estados.geojson", encoding="utf-8"))
est_ids = [f["properties"]["id"] for f in est_geo["features"]]
est_geoms = [shape(f["geometry"]) for f in est_geo["features"]]
est_tree = STRtree(est_geoms)

def state_of(lat, lon):
    try:
        hits = est_tree.query(Point(float(lon), float(lat)), predicate="intersects")
        return est_ids[int(hits[0])] if len(hits) else None
    except Exception:
        return None

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2 * R * math.asin(min(1.0, math.sqrt(a)))

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).lower().strip()

STATE_NORM_MAP = {
    "amazonas": "AM", "t.f. amazonas": "AM", "territorio federal amazonas": "AM",
    "anzoategui": "AN", "apure": "AP", "aragua": "AR", "barinas": "BA",
    "bolivar": "BO", "carabobo": "CA", "cojedes": "CO",
    "delta amacuro": "DA", "t.f. delta amacuro": "DA", "territorio federal delta amacuro": "DA",
    "distrito federal": "DF", "distrito capital": "DF",
    "dependencias federales": "DE", "falcon": "FA", "guarico": "GU",
    "lara": "LA", "merida": "ME", "miranda": "MI", "monagas": "MO",
    "nueva esparta": "NE", "portuguesa": "PO", "sucre": "SU", "tachira": "TA",
    "trujillo": "TR", "vargas": "VA", "la guaira": "VA", "yaracuy": "YA", "zulia": "ZU",
}

def parse_state(s):
    ns = norm(s)
    ns = re.sub(r"^(?:estado|edo\.?|depto\.?|departamento|province|provincia)\s+(?:de\s+)?", "", ns).strip()
    if ns in STATE_NORM_MAP:
        return STATE_NORM_MAP[ns]
    for k, v in STATE_NORM_MAP.items():
        if k in ns and len(k) >= 5:
            return v
    return ""

def norm_collector_strict(s):
    s = norm(s)
    s = re.split(r"[;|&]", s)[0].strip()
    if "," in s:
        parts = [p.strip() for p in s.split(",", 1)]
        surname = re.sub(r"[^a-z\s]", "", parts[0]).strip().split()
        init = re.sub(r"[^a-z]", "", parts[1])[:1]
        sn = surname[0] if surname else ""
        return f"{sn}_{init}" if (sn and len(sn) >= 4) else ""
    tokens = [re.sub(r"[^a-z]", "", t) for t in s.split()]
    tokens = [t for t in tokens if t and t not in ("de", "del", "la", "las", "los", "van", "von", "y", "e", "dr", "prof", "jr", "et", "al")]
    if not tokens:
        return ""
    if len(tokens) == 1:
        return tokens[0] if len(tokens[0]) >= 5 else ""
    sn = tokens[-1]
    if len(sn) < 4 and len(tokens) >= 2:
        sn = tokens[-2]
    init = tokens[0][0]
    return f"{sn}_{init}" if len(sn) >= 4 else ""

def clean_num(s):
    s = (s or "").strip()
    if "|" in s or not s or re.search(r"\bs\.?\s*n\.?\b", s, re.I):
        return ""
    s = re.sub(r"^(?:collector\s+number|no\.?|n[úu]m\.?|#)\s*:?\s*", "", s, flags=re.I).strip()
    m = re.search(r"\b(\d{3,7}[A-Za-z]?)\b", s)
    return m.group(1).upper() if m else ""

# Read known conflict coords (read-only!)
conf_coords = set()
conf_lines = [ln for ln in open(ROOT / "data-curacion" / "conflictos_estado_gbif.csv", encoding="utf-8-sig") if not ln.lstrip().startswith("#") and ln.strip()]
for r in csv.DictReader(conf_lines):
    if r.get("decision_aplicada") in ("estado_declarado", "pendiente", "excluir"):
        try:
            conf_coords.add((round(float(r["lat"]), 3), round(float(r["lon"]), 3)))
        except Exception:
            pass

RE_CULT = re.compile(r"\b(cultivad[oa]|cultivated|jardin\s+botanico|arboretum|vivero|nursery|greenhouse|invernadero|ornamental)\b", re.I)

gbif_srcs, pter_srcs = ocu.discover_dwc_sources()
gbif_zip = ROOT / "data-fuentes" / "gbif_venezuela.zip"

# Pass 1: Detect filler/centroid coords
coord_vague_cnt = Counter()
for row in leer_gbif.filas_zip(gbif_zip):
    la, lo = row.get("decimalLatitude"), row.get("decimalLongitude")
    if not (la and lo):
        continue
    loc = norm(row.get("locality") or "")
    if not loc or loc in ("venezuela",) or loc in STATE_NORM_MAP:
        try:
            coord_vague_cnt[(round(float(la), 2), round(float(lo), 2))] += 1
        except Exception:
            pass
filler_coords = {k for k, v in coord_vague_cnt.items() if v >= 15}
print(f"Detected {len(filler_coords)} filler/centroid clusters; {len(conf_coords)} conflict coords.", flush=True)

# Pass 2: Scan GBIF + PteridoPortal
by_col_num = defaultdict(list)
by_col_date = defaultdict(list)
sp_valid_gps_count = Counter()
uncoord_records = []
good_loc_clusters = defaultdict(list)

n_gbif = n_pter = n_pter_blank = n_invalid_gps = 0

for fuentes, src_tag in ((gbif_srcs, "GBIF"), (pter_srcs, "PteridoPortal")):
    for fp, interno in fuentes:
        filas = leer_gbif.filas_pteridoportal(fp, interno) if src_tag == "PteridoPortal" else leer_gbif.filas_gbif_zip(fp, interno)
        for row in filas:
            if src_tag == "GBIF": n_gbif += 1
            else: n_pter += 1
            loc = (row.get("locality") or row.get("verbatimLocality") or "").strip()
            rem = (row.get("occurrenceRemarks") or "") + " " + (row.get("habitat") or "")
            if RE_CULT.search(norm(loc + " " + rem)):
                continue
            sp_id = ocu.match_species_id(row, exact, bino)
            gid = (row.get("gbifID") or row.get("id") or "").strip()
            inst = (row.get("institutionCode") or "").strip()
            rec_by = (row.get("recordedBy") or "").strip()
            rec_num = (row.get("recordNumber") or "").strip()
            ev_date = (row.get("eventDate") or "").strip()[:10]
            yr = (row.get("year") or ev_date[:4] or "").strip()
            st_decl = parse_state(row.get("stateProvince") or "")
            try:
                lat = float(row.get("decimalLatitude") or "")
                lon = float(row.get("decimalLongitude") or "")
            except ValueError:
                lat = lon = None
                if src_tag == "PteridoPortal": n_pter_blank += 1
            try:
                unc_m = float(row.get("coordinateUncertaintyInMeters") or "")
            except ValueError:
                unc_m = None

            is_valid_gps = False
            invalid_reason = ""
            st_coord = None
            if lat is None or lon is None:
                invalid_reason = "sin_coordenadas"
            else:
                if unc_m is not None and unc_m > 20000:
                    invalid_reason = f"incertidumbre>{int(unc_m)}m"
                elif (round(lat, 2), round(lon, 2)) in filler_coords:
                    invalid_reason = "coordenada_relleno"
                elif (round(lat, 3), round(lon, 3)) in conf_coords:
                    invalid_reason = "conflicto_estado"
                else:
                    st_coord = state_of(lat, lon)
                    if not st_coord:
                        invalid_reason = "fuera_de_tierra"
                    elif st_decl and st_decl != st_coord:
                        invalid_reason = f"conflicto_{st_decl}_vs_{st_coord}"
                    else:
                        is_valid_gps = True

            if not is_valid_gps:
                n_invalid_gps += 1

            if sp_id is not None and is_valid_gps:
                sp_valid_gps_count[sp_id] += 1

            if is_valid_gps and loc and len(loc) >= 10 and st_coord:
                nl = norm(loc)[:90]
                if len(good_loc_clusters[(st_coord, nl)]) < 15:
                    good_loc_clusters[(st_coord, nl)].append((lat, lon))

            ck = norm_collector_strict(rec_by)
            cn = clean_num(rec_num)

            if ck and cn and sp_id is not None:
                by_col_num[(ck, cn)].append({
                    "src": src_tag, "gid": gid, "inst": inst, "sp_id": sp_id, "sp": sp_by_id[sp_id][3],
                    "fam": sp_by_id[sp_id][2], "col": rec_by, "num": rec_num, "yr": yr,
                    "st_decl": st_decl, "st_coord": st_coord, "lat": lat, "lon": lon,
                    "valid": is_valid_gps, "inv_reason": invalid_reason, "loc": loc[:140],
                })

            if src_tag == "GBIF" and ck and len(ev_date) == 10 and re.match(r"^\d{4}-\d{2}-\d{2}$", ev_date) and is_valid_gps and not ev_date.endswith("-01-01"):
                by_col_date[(ck, ev_date)].append({
                    "gid": gid, "inst": inst, "sp": sp_by_id[sp_id][3] if sp_id is not None else (row.get("species") or ""),
                    "col": rec_by, "num": rec_num, "st_decl": st_decl, "st_coord": st_coord,
                    "lat": lat, "lon": lon, "loc": loc[:140],
                })

            if sp_id is not None and not is_valid_gps and loc and len(loc) >= 12 and st_decl:
                s = sp_by_id[sp_id]
                is_end = (s[23] == 0)
                is_lr = (s[7] in ("CR", "EN", "VU", "EX", "ER"))
                r_v = resp.get(str(sp_id), {})
                is_lvl3 = ((r_v.get("n") if isinstance(r_v, dict) else r_v) == 3)
                if is_end or is_lr or is_lvl3:
                    uncoord_records.append({
                        "src": src_tag, "gid": gid, "inst": inst, "sp_id": sp_id, "sp": s[3], "powo_id": s[19],
                        "end": is_end, "lr": s[7] or "", "lvl3": is_lvl3,
                        "inv_reason": invalid_reason, "col": rec_by, "num": rec_num, "yr": yr, "st_decl": st_decl, "loc": loc[:180],
                    })

print(f"Scanned GBIF={n_gbif:,} + PteridoPortal={n_pter:,} (pter_blank={n_pter_blank:,}) | total invalid/uncoord={n_invalid_gps:,} | priority pool={len(uncoord_records):,}", flush=True)

# ==================== D1: DUPLICADOS ENTRE HERBARIOS ====================
d1_inherit = []
d1_conflict = []
seen_d1_gid = set()

for (ck, cn), grp in by_col_num.items():
    if len(grp) < 2 or len({r["inst"] for r in grp if r["inst"]}) < 2:
        continue
    by_fam = defaultdict(list)
    for r in grp:
        by_fam[r["fam"]].append(r)
    for fam, fgrp in by_fam.items():
        if len(fgrp) < 2 or len({r["inst"] for r in fgrp if r["inst"]}) < 2:
            continue
        yrs = [int(r["yr"]) for r in fgrp if r["yr"].isdigit()]
        if yrs and (max(yrs) - min(yrs) > 2):
            continue
        valids = [r for r in fgrp if r["valid"]]
        invalids = [r for r in fgrp if not r["valid"]]

        # Type 1: Coordinate inheritance (specimen without valid GPS <- valid GPS sibling in another herbarium!)
        if valids and invalids:
            v0 = valids[0]
            if all(haversine_km(v0["lat"], v0["lon"], v["lat"], v["lon"]) <= 15.0 for v in valids[1:]):
                for inv in invalids:
                    if inv["gid"] in seen_d1_gid or inv["inst"] == v0["inst"]:
                        continue
                    if inv["st_decl"] and v0["st_coord"] and inv["st_decl"] != v0["st_coord"]:
                        continue
                    seen_d1_gid.add(inv["gid"])
                    u_f = f"https://www.pteridoportal.org/portal/collections/individual/index.php?occid={v0['gid']}" if v0["src"] == "PteridoPortal" else f"https://www.gbif.org/occurrence/{v0['gid']}"
                    u_d = f"https://www.pteridoportal.org/portal/collections/individual/index.php?occid={inv['gid']}" if inv["src"] == "PteridoPortal" else f"https://www.gbif.org/occurrence/{inv['gid']}"
                    d1_inherit.append({
                        "tipo": "heredar_coordenada",
                        "especie": inv["sp"],
                        "colector_numero": f"{inv['col']} #{inv['num']} ({inv['yr']})",
                        "gbif_id_destino": inv["gid"],
                        "inst_destino": inv["inst"],
                        "estado_destino": inv["st_decl"],
                        "localidad_destino": inv["loc"],
                        "gbif_id_fuente": v0["gid"],
                        "inst_fuente": v0["inst"],
                        "estado_fuente": v0["st_coord"],
                        "lat_propuesta": round(v0["lat"], 5),
                        "lon_propuesta": round(v0["lon"], 5),
                        "distancia_km": 0.0,
                        "url_fuente": u_f,
                        "url_destino": u_d,
                        "motivo": f"Ejemplar sin coordenada válida ({inv['inv_reason']}) en {inv['inst']} puede heredar coordenada válida ({round(v0['lat'],4)}, {round(v0['lon'],4)}, {v0['st_coord']}) de duplicado en {v0['inst']} ({v0['gid']}).",
                    })

        # Type 2: Valid sibling coordinate conflict (> 25 km apart!)
        if len(valids) >= 2:
            max_d = 0.0
            pair = None
            for a_i in range(len(valids)):
                for b_i in range(a_i + 1, len(valids)):
                    if valids[a_i]["inst"] == valids[b_i]["inst"]:
                        continue
                    d_km = haversine_km(valids[a_i]["lat"], valids[a_i]["lon"], valids[b_i]["lat"], valids[b_i]["lon"])
                    if d_km > max_d:
                        max_d = d_km
                        pair = (valids[a_i], valids[b_i])
            if pair and max_d > 25.0:
                a, b = pair
                u_a = f"https://www.pteridoportal.org/portal/collections/individual/index.php?occid={a['gid']}" if a["src"] == "PteridoPortal" else f"https://www.gbif.org/occurrence/{a['gid']}"
                u_b = f"https://www.pteridoportal.org/portal/collections/individual/index.php?occid={b['gid']}" if b["src"] == "PteridoPortal" else f"https://www.gbif.org/occurrence/{b['gid']}"
                d1_conflict.append({
                    "tipo": "conflicto_duplicados",
                    "especie": a["sp"],
                    "colector_numero": f"{a['col']} #{a['num']} ({a['yr']})",
                    "gbif_id_destino": a["gid"],
                    "inst_destino": a["inst"],
                    "estado_destino": a["st_coord"],
                    "localidad_destino": a["loc"],
                    "gbif_id_fuente": b["gid"],
                    "inst_fuente": b["inst"],
                    "estado_fuente": b["st_coord"],
                    "lat_propuesta": f"{round(a['lat'],4)} vs {round(b['lat'],4)}",
                    "lon_propuesta": f"{round(a['lon'],4)} vs {round(b['lon'],4)}",
                    "distancia_km": round(max_d, 1),
                    "url_fuente": u_b,
                    "url_destino": u_a,
                    "motivo": f"Duplicados del mismo colector/número en {a['inst']} ({a['st_coord']}) y {b['inst']} ({b['st_coord']}) discrepan {round(max_d,1)} km.",
                })

print(f"\n=== D1 DUPLICADOS ===", flush=True)
print(f"  Coordinate inheritance (invalid/uncoord <- valid sibling): {len(d1_inherit)}")
print(f"  Coordinate conflicts between valid siblings (>25 km):      {len(d1_conflict)}")

# ==================== D2: ITINERARIOS IMPOSIBLES (> 150 km mismo día) ====================
d2_cases = []
for (ck, dt), recs in by_col_date.items():
    if len(recs) < 2:
        continue
    clusters = defaultdict(list)
    for r in recs:
        clusters[(round(r["lat"], 2), round(r["lon"], 2))].append(r)
    if len(clusters) < 2:
        continue
    c_items = sorted(clusters.items(), key=lambda kv: len(kv[1]), reverse=True)
    (lat0, lon0), maj_list = c_items[0]
    for (lat1, lon1), min_list in c_items[1:]:
        d_km = haversine_km(lat0, lon0, lat1, lon1)
        if d_km > 150.0:
            n_maj, n_min = len(maj_list), len(min_list)
            r_maj, r_min = maj_list[0], min_list[0]
            if n_maj >= 3 and n_min == 1:
                prop = "revisar_outlier"
                motivo = f"Outlier probable: 1 registro en {r_min['st_coord']} ({r_min['inst']} {r_min['gid']}) a {round(d_km,1)} km de {n_maj} colectas ese mismo día en {r_maj['st_coord']}."
            elif n_maj >= 5 and n_maj >= 3 * n_min:
                prop = "revisar_outlier"
                motivo = f"Grupo minoritario ({n_min} reg. en {r_min['st_coord']}) a {round(d_km,1)} km de {n_maj} colectas ese día en {r_maj['st_coord']}."
            else:
                prop = "revisar_ambos_puntos"
                motivo = f"Dos grupos distantes {round(d_km,1)} km el mismo día ({n_maj} reg. en {r_maj['st_coord']} vs {n_min} reg. en {r_min['st_coord']})."
            d2_cases.append({
                "colector": r_maj["col"],
                "fecha": dt,
                "distancia_km": round(d_km, 1),
                "n_grupo_mayor": n_maj,
                "estado_mayor": r_maj["st_coord"],
                "coord_mayor": f"{round(lat0,4)}, {round(lon0,4)}",
                "localidad_mayor": r_maj["loc"],
                "gbif_id_mayor": r_maj["gid"],
                "n_grupo_menor": n_min,
                "estado_menor": r_min["st_coord"],
                "coord_menor": f"{round(lat1,4)}, {round(lon1,4)}",
                "localidad_menor": r_min["loc"],
                "gbif_id_menor": r_min["gid"],
                "inst_menor": r_min["inst"],
                "especie_menor": r_min["sp"],
                "url_outlier": f"https://www.gbif.org/occurrence/{r_min['gid']}",
                "propuesta": prop,
                "motivo": motivo,
            })

d2_cases.sort(key=lambda x: (-x["n_grupo_mayor"], -x["distancia_km"]))
print(f"\n=== D2 ITINERARIOS IMPOSIBLES ===", flush=True)
print(f"  Total impossible-itinerary events: {len(d2_cases)} (strong single-outliers: {sum(1 for x in d2_cases if x['n_grupo_mayor']>=3 and x['n_grupo_menor']==1)})")

# ==================== D3: GEORREFERENCIACIÓN PUNTO-RADIO ====================
gazetteer = {}
curated_by_st = defaultdict(list)

# 1) Parse lugares_mapa.csv (column 'coordenadas': 'lat lon; lat lon')
lm_path = ROOT / "data-curacion" / "lugares_mapa.csv"
if lm_path.exists():
    lines = [ln for ln in open(lm_path, encoding="utf-8-sig") if not ln.lstrip().startswith("#") and ln.strip()]
    for r in csv.DictReader(lines):
        name = (r.get("nombre") or "").strip()
        est = (r.get("estados") or "").strip()
        coords_s = (r.get("coordenadas") or "").strip()
        if not (name and est and coords_s):
            continue
        pts = []
        for pair in coords_s.split(";"):
            nums = re.findall(r"-?\d+(?:\.\d+)?", pair)
            if len(nums) >= 2:
                pts.append((float(nums[0]), float(nums[1])))
        if not pts:
            continue
        la = sum(p[0] for p in pts) / len(pts)
        lo = sum(p[1] for p in pts) / len(pts)
        rad = max(5000, int(max(haversine_km(la, lo, p[0], p[1]) for p in pts) * 1000) + 3000) if len(pts) > 1 else 5000
        if rad > 18000:
            continue
        np = norm(name)
        if len(np) >= 7:
            for e in re.findall(r"\b[A-Z]{2}\b", est):
                if (e, np) not in gazetteer:
                    gazetteer[(e, np)] = (la, lo, rad, f"lugares_mapa.csv:{name}")
                    curated_by_st[e].append((np, re.compile(r"\b" + re.escape(np) + r"\b"), gazetteer[(e, np)]))

# 2) Parse docs/data/zonas_regionales.geojson (exact centroids & bounding radii of curated study areas <= 15 km radius!)
zr_path = ROOT / "docs" / "data" / "zonas_regionales.geojson"
if zr_path.exists():
    zr = json.load(open(zr_path, encoding="utf-8"))
    for feat in zr.get("features", []):
        pr = feat.get("properties") or {}
        geom = feat.get("geometry")
        if not geom or pr.get("precision") == "aproximado":
            continue
        sh = shape(geom)
        c = sh.centroid
        # Approximate bounding radius in meters
        minx, miny, maxx, maxy = sh.bounds
        rad_m = max(2000, int(haversine_km(miny, minx, maxy, maxx) * 500) + 1000)
        if rad_m > 16000:
            continue
        st = state_of(c.y, c.x)
        if not st:
            continue
        label = (pr.get("nombre") or pr.get("lugar") or "").strip()
        np = norm(label).replace("_", " ")
        if len(np) >= 8 and (st, np) not in gazetteer:
            gazetteer[(st, np)] = (c.y, c.x, rad_m, f"zonas_regionales:{label}")
            curated_by_st[st].append((np, re.compile(r"\b" + re.escape(np) + r"\b"), gazetteer[(st, np)]))

for st in curated_by_st:
    curated_by_st[st].sort(key=lambda x: -len(x[0]))

# 3) Add tight reliable GBIF clusters (n >= 3, spread <= 5 km)
n_gbif_gaz = 0
for (st, nl), pts in good_loc_clusters.items():
    if len(pts) < 3:
        continue
    lat_m = sum(p[0] for p in pts) / len(pts)
    lon_m = sum(p[1] for p in pts) / len(pts)
    max_r = max(haversine_km(lat_m, lon_m, p[0], p[1]) for p in pts)
    if max_r <= 5.0 and (st, nl) not in gazetteer:
        rad_m = max(1000, int(round(max_r * 1000)) + 1000)
        gazetteer[(st, nl)] = (lat_m, lon_m, rad_m, f"GBIF_cluster_n{len(pts)}")
        n_gbif_gaz += 1

print(f"Gazetteer loaded: {sum(len(v) for v in curated_by_st.values())} curated toponyms + {n_gbif_gaz} tight GBIF clusters", flush=True)

uncoord_records.sort(key=lambda r: (sp_valid_gps_count[r["sp_id"]], not r["end"], not bool(r["lr"]), not r["lvl3"]))
d3_georefs = []
seen_d3_sp_loc = set()
for r in uncoord_records:
    gps_n = sp_valid_gps_count[r["sp_id"]]
    if gps_n > 5:
        continue
    st = r["st_decl"]
    nl = norm(r["loc"])
    hit = None
    if (st, nl[:90]) in gazetteer:
        hit = (nl[:90], gazetteer[(st, nl[:90])])
    else:
        for gname, gpat, gval in curated_by_st.get(st, []):
            if gname in nl and gpat.search(nl):
                hit = (gname, gval)
                break
    if hit:
        gname, (la, lo, rad_m, src_lbl) = hit
        key = (r["sp_id"], st, gname)
        if key in seen_d3_sp_loc:
            continue
        seen_d3_sp_loc.add(key)
        m_off = re.search(r"\b(\d+(?:\.\d+)?)\s*km\b", nl)
        extra_m = int(float(m_off.group(1)) * 1000) if m_off and float(m_off.group(1)) <= 15 else 0
        unc_m = rad_m + extra_m
        if unc_m > 20000:
            continue
        prio_tags = []
        if r["end"]: prio_tags.append("Endémica")
        if r["lr"]: prio_tags.append(f"LR:{r['lr']}")
        if r["lvl3"]: prio_tags.append("Nivel3")
        u_ej = f"https://www.pteridoportal.org/portal/collections/individual/index.php?occid={r['gid']}" if r["src"] == "PteridoPortal" else f"https://www.gbif.org/occurrence/{r['gid']}"
        d3_georefs.append({
            "especie": r["sp"],
            "powo_id": r["powo_id"],
            "prioridad": ";".join(prio_tags),
            "puntos_gps_actuales": gps_n,
            "motivo_sin_gps": r["inv_reason"],
            "gbif_id": r["gid"],
            "institucion": r["inst"],
            "estado": st,
            "localidad_etiqueta": r["loc"],
            "toponimo_emparejado": gname,
            "lat_propuesta": round(la, 5),
            "lon_propuesta": round(lo, 5),
            "incertidumbre_m": unc_m,
            "fuente_georref": src_lbl,
            "metodo": "punto-radio (Chapman & Wieczorek 2020)",
            "url_ejemplar": u_ej,
        })

print(f"\n=== D3 GEORREFERENCIACIONES PUNTO-RADIO ===", flush=True)
print(f"  Total unambiguous point-radius proposals (<=20 km): {len(d3_georefs)} ({len({x['especie'] for x in d3_georefs})} species; {sum(1 for x in d3_georefs if x['puntos_gps_actuales']==0)} records for {len({x['especie'] for x in d3_georefs if x['puntos_gps_actuales']==0})} species with 0 GPS points!)")
for x in d3_georefs[:12]:
    print(f"  GEO: {x['especie']:30s} [{x['prioridad']:15s} gps={x['puntos_gps_actuales']} {x['motivo_sin_gps'][:16]:16s}] {x['estado']} -> ({x['lat_propuesta']}, {x['lon_propuesta']}) ±{x['incertidumbre_m']}m [{x['fuente_georref'][:26]}]")

sp_name_to_id = {s[3]: s[0] for s in flora["species"]}
d1_inherit.sort(key=lambda r: (sp_valid_gps_count[sp_name_to_id.get(r["especie"], -1)], r["especie"]))
d1_conflict.sort(key=lambda r: (-r["distancia_km"], r["especie"]))
d1_all = d1_conflict + d1_inherit

COLS_D1 = ["tipo", "especie", "colector_numero", "gbif_id_destino", "inst_destino", "estado_destino", "localidad_destino", "gbif_id_fuente", "inst_fuente", "estado_fuente", "lat_propuesta", "lon_propuesta", "distancia_km", "url_fuente", "url_destino", "motivo"]
with open(OUT / "duplicados.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS_D1, lineterminator="\n")
    w.writeheader()
    w.writerows(d1_all)

COLS_D2 = ["colector", "fecha", "distancia_km", "n_grupo_mayor", "estado_mayor", "coord_mayor", "localidad_mayor", "gbif_id_mayor", "n_grupo_menor", "estado_menor", "coord_menor", "localidad_menor", "gbif_id_menor", "inst_menor", "especie_menor", "url_outlier", "propuesta", "motivo"]
with open(OUT / "itinerarios.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS_D2, lineterminator="\n")
    w.writeheader()
    w.writerows(d2_cases)

COLS_D3 = ["especie", "powo_id", "prioridad", "puntos_gps_actuales", "motivo_sin_gps", "gbif_id", "institucion", "estado", "localidad_etiqueta", "toponimo_emparejado", "lat_propuesta", "lon_propuesta", "incertidumbre_m", "fuente_georref", "metodo", "url_ejemplar"]
with open(OUT / "georreferencias.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS_D3, lineterminator="\n")
    w.writeheader()
    w.writerows(d3_georefs)

with open(OUT / "d_summary.json", "w", encoding="utf-8") as f:
    json.dump({
        "gbif_scanned": n_gbif,
        "pter_scanned": n_pter,
        "pter_blank_lat": n_pter_blank,
        "d1_conflicts": len(d1_conflict),
        "d1_inherit": len(d1_inherit),
        "d1_inherit_zero_gps_sp": len({r["especie"] for r in d1_inherit if sp_valid_gps_count[sp_name_to_id.get(r["especie"], -1)] == 0}),
        "d2_total": len(d2_cases),
        "d2_strong_outliers": sum(1 for x in d2_cases if x["n_grupo_mayor"] >= 3 and x["n_grupo_menor"] == 1),
        "d3_total": len(d3_georefs),
        "d3_unique_species": len({x["especie"] for x in d3_georefs}),
        "d3_zero_gps_records": sum(1 for x in d3_georefs if x["puntos_gps_actuales"] == 0),
        "d3_zero_gps_species": len({x["especie"] for x in d3_georefs if x["puntos_gps_actuales"] == 0}),
        "d3_by_source": dict(Counter(x["fuente_georref"].split(":")[0].split("_")[0] for x in d3_georefs)),
    }, f, ensure_ascii=False, indent=2)

print("\nDONE! Saved duplicados.csv, itinerarios.csv, georreferencias.csv, and d_summary.json", flush=True)
