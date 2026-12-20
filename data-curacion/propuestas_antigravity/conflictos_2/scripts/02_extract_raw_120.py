import csv
import json
import sys
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
sys.path.insert(0, str(ROOT / "scripts"))
import leer_gbif

OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "conflictos_2"

pending = []
with open(ROOT / "data-curacion" / "conflictos_estado_gbif.csv", encoding="utf-8-sig") as f:
    lines = [ln for ln in f if not ln.startswith("#")]
for r in csv.DictReader(lines):
    if (r.get("decision_aplicada") or "").strip() == "pendiente":
        pending.append(r)

# Collect all gbif_ids listed in pending groups, AND also match by (lat, lon, inst, estado_declarado)
target_ids = set()
group_keys = {}
for idx, r in enumerate(pending):
    ids = [x.strip() for x in (r.get("gbif_ids") or "").split() if x.strip()]
    target_ids.update(ids)
    # key for matching all records in group (since gbif_ids column only shows up to 5 sample IDs!)
    key = (round(float(r["lat"]), 4), round(float(r["lon"]), 4), (r["institucion"] or "").strip())
    group_keys.setdefault(key, []).append(idx)

print(f"Pending groups: {len(pending)}, sample gbif_ids: {len(target_ids)}")

# Scan gbif_venezuela.zip once and grab all matching records
by_id = {}
by_group_idx = {i: [] for i in range(len(pending))}
keep_cols = [
    "gbifID", "institutionCode", "collectionCode", "catalogNumber", "species",
    "scientificName", "stateProvince", "locality", "decimalLatitude", "decimalLongitude",
    "coordinateUncertaintyInMeters", "elevation", "recordedBy", "recordNumber",
    "eventDate", "year", "month", "day", "occurrenceID", "issue"
]

n_total = 0
for row in leer_gbif.filas_zip(ROOT / "data-fuentes" / "gbif_venezuela.zip"):
    n_total += 1
    gid = (row.get("gbifID") or "").strip()
    matched = False
    if gid in target_ids:
        matched = True
        by_id[gid] = {k: row.get(k, "") for k in keep_cols}
    lat_s = (row.get("decimalLatitude") or "").strip()
    lon_s = (row.get("decimalLongitude") or "").strip()
    if lat_s and lon_s:
        try:
            k = (round(float(lat_s), 4), round(float(lon_s), 4), (row.get("institutionCode") or "").strip())
            if k in group_keys:
                rec = {c: row.get(c, "") for c in keep_cols}
                for idx in group_keys[k]:
                    by_group_idx[idx].append(rec)
        except ValueError:
            pass

print(f"Scanned {n_total} GBIF rows. Found {len(by_id)}/{len(target_ids)} sample IDs.")
missing_groups = [i for i, recs in by_group_idx.items() if not recs]
print(f"Groups with 0 coord-matched records: {len(missing_groups)}")
for i in missing_groups[:10]:
    print("  missing:", pending[i]["lat"], pending[i]["lon"], pending[i]["institucion"], pending[i]["gbif_ids"])

out_data = {"pending": pending, "by_id": by_id, "by_group_idx": {str(k): v for k, v in by_group_idx.items()}}
(OUT / "pending_120_raw_gbif.json").write_text(json.dumps(out_data, ensure_ascii=False), encoding="utf-8")
print("Saved pending_120_raw_gbif.json")
