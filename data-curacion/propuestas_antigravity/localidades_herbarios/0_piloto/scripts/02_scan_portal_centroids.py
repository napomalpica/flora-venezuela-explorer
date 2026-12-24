"""
02_scan_portal_centroids.py
Identifica puntos actuales en docs/data/ocurrencias_gps.json sospechosos de ser centroides:
- A < 2 km del centroide geometrico del pais, de un estado (estados.geojson) o de un municipio (municipios.geojson).
- Coordenadas repetidas en >= 5 localidades distintas de la misma institucion.
- Coordenadas redondeadas al grado o medio grado (.0 / .5).
- Incertidumbre > 10 km (hoy el portal usa 20 km).
- Localidad vacia o solo administrativa / region amplia.
Excluye los ya descartados por calidad_gbif / coordenadas_erroneas_gbif.csv.
"""
import collections
import csv
import io
import json
import math
import os
import re
import sys
import zipfile
from shapely.geometry import shape, Point
from shapely.ops import unary_union

BASE = r"C:\proyectos\portal_web_flora_venezuela"
OUT_DIR = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "cache")
os.makedirs(OUT_DIR, exist_ok=True)

sys.path.insert(0, os.path.join(BASE, "scripts"))
import leer_gbif

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2 * R * math.asin(min(1.0, math.sqrt(a)))

# 1. Load geometries & compute centroids
with open(os.path.join(BASE, "docs", "explorador", "data", "estados.geojson"), encoding="utf-8") as f:
    est_gj = json.load(f)
with open(os.path.join(BASE, "docs", "explorador", "data", "municipios.geojson"), encoding="utf-8") as f:
    mun_gj = json.load(f)

centroids = [] # (type, code, name, lat, lon)
all_geoms = []
for feat in est_gj["features"]:
    g = shape(feat["geometry"])
    all_geoms.append(g)
    c = g.centroid
    props = feat["properties"]
    centroids.append(("estado", props.get("id", ""), props.get("nombre", props.get("name", "")), c.y, c.x))

pais_c = unary_union(all_geoms).centroid
centroids.append(("pais", "VE", "Venezuela", pais_c.y, pais_c.x))

for feat in mun_gj["features"]:
    g = shape(feat["geometry"])
    c = g.centroid
    props = feat["properties"]
    centroids.append(("municipio", props.get("id", props.get("codigo", "")),
                      f"{props.get('nombre', props.get('municipio', ''))} ({props.get('estado', '')})", c.y, c.x))

print(f"Computed {len(centroids)} geometric centroids (1 pais, {len(est_gj['features'])} estados, {len(mun_gj['features'])} municipios).")

# Save centroids for reuse in Fase 0
with open(os.path.join(OUT_DIR, "centroides_ve.json"), "w", encoding="utf-8") as f:
    json.dump([{"tipo": t, "codigo": cod, "nombre": nom, "lat": round(la, 6), "lon": round(lo, 6)}
               for t, cod, nom, la, lo in centroids], f, ensure_ascii=False, indent=1)

# 2. Load flora.json & ocurrencias_gps.json
with open(os.path.join(BASE, "docs", "data", "flora.json"), encoding="utf-8") as f:
    flora = json.load(f)
powo_idx = next(i for i, v in enumerate(flora["species"][0]) if isinstance(v, str) and re.match(r"^\d+-\d+$", v))
id_to_sp = {s[0]: (s[3], s[powo_idx]) for s in flora["species"]}

# Also map name -> sid
exact_to_id = {}
for s in flora["species"]:
    exact_to_id[s[3].lower().strip()] = s[0]
for syn in flora.get("synonyms", []):
    nm = syn[0].lower().strip()
    if nm not in exact_to_id:
        exact_to_id[nm] = syn[1]

with open(os.path.join(BASE, "docs", "data", "ocurrencias_gps.json"), encoding="utf-8") as f:
    gps = json.load(f)

# Active portal points: (sid, lat3, lon3) for source 'G'
active_g = {}
for pt in gps["points"]:
    sid, lat3, lon3, src, cnt = pt
    if src == "G":
        active_g[(sid, round(lat3, 3), round(lon3, 3))] = cnt
print(f"Active GBIF points in ocurrencias_gps.json: {len(active_g)}")

# Check which (lat3, lon3) are within 2 km of any centroid
unique_coords = {(lat3, lon3) for (_, lat3, lon3) in active_g}
near_centroid = {}
for lat3, lon3 in unique_coords:
    best = None
    for t, cod, nom, cla, clo in centroids:
        if abs(lat3 - cla) > 0.03 or abs(lon3 - clo) > 0.03:
            continue
        d = haversine_km(lat3, lon3, cla, clo)
        if d <= 2.0 and (best is None or d < best[0]):
            best = (round(d, 3), t, cod, nom, round(cla, 5), round(clo, 5))
    if best:
        near_centroid[(lat3, lon3)] = best

print(f"Unique (lat3,lon3) in portal within 2 km of a centroid: {len(near_centroid)}")

# 3. Read gbif_venezuela.zip to map active portal points back to actual GBIF records!
zp_portal = os.path.join(BASE, "data-fuentes", "gbif_venezuela.zip")
# Also load existing errata/conflicts to avoid repeating already resolved items
err_ids = set()
with open(os.path.join(BASE, "data-curacion", "coordenadas_erroneas_gbif.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(l for l in f if not l.startswith("#")):
        err_ids.add(r["gbif_id"].strip())

# Group active records by (lat3, lon3, inst) to find multi-locality clusters AND near-centroid records
coord_inst_locs = collections.defaultdict(lambda: collections.defaultdict(list))
records_by_key = collections.defaultdict(list)
unc_over_10k = []
rounded_half = []

with zipfile.ZipFile(zp_portal) as zf:
    interno = next(n for n in zf.namelist() if n.lower().endswith((".csv", ".txt", ".tsv")))
    with zf.open(interno) as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for row in leer_gbif.filas(t, "\t"):
            gid = (row.get("gbifID") or "").strip()
            if gid in err_ids:
                continue
            try:
                lat = float(row.get("decimalLatitude") or "")
                lon = float(row.get("decimalLongitude") or "")
            except ValueError:
                continue
            lat3, lon3 = round(lat, 3), round(lon, 3)
            sp_raw = (row.get("species") or "").strip().lower()
            sid = exact_to_id.get(sp_raw)
            if not sid:
                sc = (row.get("scientificName") or "").strip().lower().split()
                if len(sc) >= 2:
                    sid = exact_to_id.get(f"{sc[0]} {sc[1]}")
            if not sid or (sid, lat3, lon3) not in active_g:
                continue

            inst = (row.get("institutionCode") or "").strip()
            loc = (row.get("locality") or "").strip()
            st = (row.get("stateProvince") or "").strip()
            unc_s = (row.get("coordinateUncertaintyInMeters") or "").strip()
            try:
                unc = float(unc_s) if unc_s else None
            except ValueError:
                unc = None
            rec = {
                "gbifID": gid, "sid": sid, "especie": id_to_sp[sid][0], "powo_id": id_to_sp[sid][1],
                "inst": inst, "catalogNumber": (row.get("catalogNumber") or "").strip(),
                "recordedBy": (row.get("recordedBy") or "").strip(),
                "recordNumber": (row.get("recordNumber") or "").strip(),
                "eventDate": (row.get("eventDate") or "").strip(),
                "stateProvince": st, "locality": loc,
                "lat": lat, "lon": lon, "lat3": lat3, "lon3": lon3, "unc": unc,
                "elevation": (row.get("elevation") or "").strip(),
            }
            coord_inst_locs[(lat3, lon3, inst)][loc.lower()[:80]].append(rec)
            if (lat3, lon3) in near_centroid:
                records_by_key[("near_centroid", lat3, lon3, inst)].append(rec)
            if unc is not None and unc > 10000:
                unc_over_10k.append(rec)
            # Check rounded to degree or half-degree (exact .0 or .5)
            if abs(lat * 2 - round(lat * 2)) < 1e-4 and abs(lon * 2 - round(lon * 2)) < 1e-4:
                rounded_half.append(rec)

# Summarize suspicious groups
near_summary = []
for (tag, lat3, lon3, inst), recs in records_by_key.items():
    nc = near_centroid[(lat3, lon3)]
    locs = collections.Counter(r["locality"] for r in recs)
    near_summary.append({
        "lat3": lat3, "lon3": lon3, "inst": inst, "n_recs": len(recs),
        "n_locs": len(locs), "centroid": nc,
        "top_locs": locs.most_common(5),
        "sample_recs": recs[:5]
    })
near_summary.sort(key=lambda x: (-x["n_recs"], x["centroid"][0]))

multi_loc = []
for (lat3, lon3, inst), loc_map in coord_inst_locs.items():
    non_empty_locs = [k for k in loc_map if k]
    if len(non_empty_locs) >= 5:
        all_r = [r for v in loc_map.values() for r in v]
        multi_loc.append({
            "lat3": lat3, "lon3": lon3, "inst": inst, "n_recs": len(all_r),
            "n_distinct_locs": len(non_empty_locs),
            "near_centroid": near_centroid.get((lat3, lon3)),
            "sample_locs": sorted(non_empty_locs)[:6],
            "sample_recs": all_r[:5]
        })
multi_loc.sort(key=lambda x: (-x["n_distinct_locs"], -x["n_recs"]))

print(f"\nNear-centroid (<=2 km) groups (lat3,lon3,inst): {len(near_summary)}")
for g in near_summary[:25]:
    print(f"  {g['inst']} ({g['lat3']},{g['lon3']}) n={g['n_recs']} locs={g['n_locs']} dist={g['centroid'][0]}km to {g['centroid'][1]} {g['centroid'][3]} | top={g['top_locs'][:2]}")

print(f"\nMulti-locality (>=5 locs same coord & inst): {len(multi_loc)}")
for g in multi_loc[:20]:
    print(f"  {g['inst']} ({g['lat3']},{g['lon3']}) n={g['n_recs']} dist_locs={g['n_distinct_locs']} near_c={g['near_centroid']} | locs={g['sample_locs'][:2]}")

print(f"\nActive portal records with uncertainty > 10 km: {len(unc_over_10k)}")
print(f"Active portal records rounded to 0.5 deg (both lat & lon): {len(rounded_half)}")

with open(os.path.join(OUT_DIR, "portal_centroid_candidates.json"), "w", encoding="utf-8") as f:
    json.dump({
        "near_centroid_top100": near_summary[:100],
        "multi_loc_top100": multi_loc[:100],
        "unc_over_10k_sample": unc_over_10k[:100],
        "rounded_half_sample": rounded_half[:100],
        "counts": {
            "near_centroid_groups": len(near_summary),
            "multi_loc_groups": len(multi_loc),
            "unc_over_10k": len(unc_over_10k),
            "rounded_half": len(rounded_half),
        }
    }, f, ensure_ascii=False, indent=1)
print("Saved portal_centroid_candidates.json")
