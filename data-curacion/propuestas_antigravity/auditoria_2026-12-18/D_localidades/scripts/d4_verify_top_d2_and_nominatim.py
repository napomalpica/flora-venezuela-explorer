import csv
import json
import re
import socket
import time
from pathlib import Path
import requests
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

socket.setdefaulttimeout(15)

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "D_localidades"

est_geo = json.load(open(ROOT / "docs" / "explorador" / "data" / "estados.geojson", encoding="utf-8"))
est_ids = [f["properties"]["id"] for f in est_geo["features"]]
est_geoms = [shape(f["geometry"]) for f in est_geo["features"]]
est_tree = STRtree(est_geoms)

def state_of(lat, lon):
    hits = est_tree.query(Point(float(lon), float(lat)), predicate="intersects")
    return est_ids[int(hits[0])] if len(hits) else None

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/1.0 (read-only herbarium audit)"})

# 1. Verify top 20 strongest D2 single-outlier records via live GBIF API (<= 1 req/s)
d2_rows = list(csv.DictReader(open(OUT / "itinerarios.csv", encoding="utf-8")))
top20_d2 = [r for r in d2_rows if int(r["n_grupo_mayor"]) >= 10 and int(r["n_grupo_menor"]) == 1][:20]
d2_verified = []

print(f"=== Verifying top {len(top20_d2)} D2 impossible-itinerary outliers via GBIF API ===", flush=True)
for r in top20_d2:
    t0 = time.monotonic()
    gid = r["gbif_id_menor"]
    try:
        resp = sess.get(f"https://api.gbif.org/v1/occurrence/{gid}", timeout=(8, 12))
        if resp.status_code == 200:
            obj = resp.json()
            url_m = (obj.get("references") or "").strip() or f"https://www.gbif.org/occurrence/{gid}"
            imgs = [m.get("identifier") for m in (obj.get("media") or []) if isinstance(m, dict) and m.get("identifier")]
            d2_verified.append({
                "fecha": r["fecha"],
                "colector": r["colector"],
                "distancia_km": r["distancia_km"],
                "gbif_id_outlier": gid,
                "inst": obj.get("institutionCode") or r["inst_menor"],
                "cat": obj.get("catalogNumber") or "",
                "especie": obj.get("species") or r["especie_menor"],
                "estado_mayor": r["estado_mayor"],
                "n_mayor": r["n_grupo_mayor"],
                "estado_menor": r["estado_menor"],
                "loc_live": (obj.get("verbatimLocality") or obj.get("locality") or r["localidad_menor"])[:160],
                "url_museo": url_m,
                "url_imagen": imgs[0] if imgs else "",
            })
            print(f"  OK {gid} ({r['fecha']} {r['distancia_km']}km): {url_m[:60]} | loc={(obj.get('locality') or '')[:60]}", flush=True)
    except Exception as e:
        print(f"  ERR {gid}: {e}", flush=True)
    dt = time.monotonic() - t0
    if dt < 1.05:
        time.sleep(1.05 - dt)

# 2. Enrich top 10 curated Nominatim checks for iconic 0-GPS endemic/threatened Venezuelan localities
# Check a small curated set of 10 famous unambiguous Venezuelan localities via Nominatim (<= 1 req/s)
# First inspect d_summary.json
with open(OUT / "d4_d2_top20_verified.json", "w", encoding="utf-8") as f:
    json.dump(d2_verified, f, ensure_ascii=False, indent=2)

# Update url_outlier in itinerarios.csv with museum URL where verified!
url_map = {x["gbif_id_outlier"]: x["url_museo"] for x in d2_verified}
for r in d2_rows:
    if r["gbif_id_menor"] in url_map:
        r["url_outlier"] = url_map[r["gbif_id_menor"]]

with open(OUT / "itinerarios.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(d2_rows[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(d2_rows)

print(f"\nDONE: verified {len(d2_verified)}/20 top D2 outliers and updated museum URLs in itinerarios.csv.", flush=True)
