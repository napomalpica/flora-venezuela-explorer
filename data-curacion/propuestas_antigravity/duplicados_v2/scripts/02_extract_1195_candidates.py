import csv
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "duplicados_v2"
sys.path.insert(0, str(ROOT / "scripts"))
import leer_gbif

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(min(1.0, a)))

# 1. Load flora.json and ocurrencias_gps.json
flora = json.load(open(ROOT / "docs/data/flora.json", encoding="utf-8"))
sp_info = {s[3]: (s[0], s[19]) for s in flora["species"]}

gps = json.load(open(ROOT / "docs/data/ocurrencias_gps.json", encoding="utf-8"))
pts_by_spid = defaultdict(list)
for pt in gps["points"]:
    pts_by_spid[pt[0]].append((pt[1], pt[2]))

# 2. Filter duplicados.csv (tipo == heredar_coordenada) to those NOT within 1 km of existing species point
DUP_IN = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "D_localidades" / "duplicados.csv"
all_dups = list(csv.DictReader(open(DUP_IN, encoding="utf-8-sig")))
hered = [r for r in all_dups if r["tipo"] == "heredar_coordenada"]
print(f"Total heredar_coordenada rows: {len(hered)}")

candidates = []
already_mapped = 0
for r in hered:
    sp = r["especie"]
    info = sp_info.get(sp)
    if not info:
        continue
    spid, powo_id = info
    lat = float(r["lat_propuesta"])
    lon = float(r["lon_propuesta"])
    existing = pts_by_spid.get(spid, [])
    near = any(haversine_km(lat, lon, elat, elon) <= 1.0 for elat, elon in existing)
    if near:
        already_mapped += 1
        continue
    r["portal_id"] = spid
    r["powo_id"] = powo_id
    r["primer_punto"] = "si" if len(existing) == 0 else "no"
    candidates.append(r)

uniq_pts = {(r["especie"], round(float(r["lat_propuesta"]), 3), round(float(r["lon_propuesta"]), 3)) for r in candidates}
uniq_spp = {r["especie"] for r in candidates}
first_spp = {r["especie"] for r in candidates if r["primer_punto"] == "si"}
print(f"Already within 1 km: {already_mapped}")
print(f"Remaining candidates: {len(candidates)} rows | {len(uniq_pts)} new points | {len(uniq_spp)} species | {len(first_spp)} first-point species")

# 3. Load raw GBIF rows for ALL gbif_id_destino & gbif_id_fuente in candidates
need_ids = set()
for r in candidates:
    need_ids.add(str(r["gbif_id_destino"]).strip())
    need_ids.add(str(r["gbif_id_fuente"]).strip())

print(f"Scanning gbif_venezuela.zip for {len(need_ids)} unique gbifIDs...", flush=True)
raw_gbif = {}
KEEP_FIELDS = [
    "gbifID", "species", "scientificName", "institutionCode", "collectionCode", "catalogNumber",
    "recordedBy", "recordNumber", "eventDate", "year", "month", "day",
    "stateProvince", "locality", "decimalLatitude", "decimalLongitude",
    "coordinateUncertaintyInMeters", "elevation", "basisOfRecord",
    "identifiedBy", "dateIdentified", "establishmentMeans",
]
for row in leer_gbif.filas_zip(ROOT / "data-fuentes" / "gbif_venezuela.zip"):
    gid = row.get("gbifID", "")
    if gid in need_ids:
        raw_gbif[gid] = {k: row.get(k, "") for k in KEEP_FIELDS}

print(f"Found {len(raw_gbif)}/{len(need_ids)} gbifIDs in local gbif_venezuela.zip", flush=True)
(OUT / "candidates_1195_and_raw_gbif.json").write_text(
    json.dumps({"candidates": candidates, "raw_gbif": raw_gbif}, ensure_ascii=False),
    encoding="utf-8"
)
print("Saved candidates_1195_and_raw_gbif.json")
