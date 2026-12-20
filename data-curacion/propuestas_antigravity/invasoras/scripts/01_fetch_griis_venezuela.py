import json
import socket
import time
from pathlib import Path
import requests

socket.setdefaulttimeout(20)

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "invasoras"
OUT.mkdir(parents=True, exist_ok=True)

DATASET_KEY = "1203ae3c-5ab1-4232-a083-43d6f89179a2"
sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/1.0 (read-only GRIIS checklist analysis)"})

# 1. Fetch dataset metadata
r_meta = sess.get(f"https://api.gbif.org/v1/dataset/{DATASET_KEY}", timeout=(10, 15))
r_meta.raise_for_status()
meta = r_meta.json()
print("Dataset title:", meta.get("title"))
print("DOI:", meta.get("doi"))
print("Modified:", meta.get("modified"))
print("Citation:", (meta.get("citation") or {}).get("text"))
print("Endpoints:", [(e.get("type"), e.get("url")) for e in (meta.get("endpoints") or [])])

# 2. Fetch ALL taxa in this checklist (paginated, limit=300 -> only ~5-8 pages total!)
all_taxa = []
offset = 0
limit = 300
while True:
    t0 = time.monotonic()
    r = sess.get(
        "https://api.gbif.org/v1/species",
        params={"datasetKey": DATASET_KEY, "limit": limit, "offset": offset},
        timeout=(10, 20),
    )
    r.raise_for_status()
    data = r.json()
    batch = data.get("results") or []
    all_taxa.extend(batch)
    print(f"  Fetched offset={offset}, batch={len(batch)}, endOfRecords={data.get('endOfRecords')}", flush=True)
    if data.get("endOfRecords") or not batch:
        break
    offset += limit
    dt = time.monotonic() - t0
    if dt < 1.05:
        time.sleep(1.05 - dt)

from collections import Counter
print(f"\nTotal taxa in GRIIS Venezuela: {len(all_taxa)}")
print("By kingdom:", dict(Counter(t.get("kingdom") for t in all_taxa)))
plants = [t for t in all_taxa if t.get("kingdom") == "Plantae"]
print("Plantae by phylum:", dict(Counter(t.get("phylum") for t in plants)))
print("Plantae by rank:", dict(Counter(t.get("rank") for t in plants)))
print("Plantae by taxonomicStatus:", dict(Counter(t.get("taxonomicStatus") for t in plants)))

# Peek at distribution / speciesProfile of first 3 plants to see exact fields!
print("\nSample 3 Plantae records + distributions/speciesProfiles:")
for t in plants[:3]:
    k = t["key"]
    time.sleep(1.05)
    rd = sess.get(f"https://api.gbif.org/v1/species/{k}/distributions", timeout=(10, 15)).json()
    time.sleep(1.05)
    rp = sess.get(f"https://api.gbif.org/v1/species/{k}/speciesProfiles", timeout=(10, 15)).json()
    print(f"  key={k} | {t.get('scientificName')} | rank={t.get('rank')}")
    print(f"    dist: {rd.get('results')}")
    print(f"    prof: {rp.get('results')}")

with open(OUT / "griis_raw_meta_and_taxa.json", "w", encoding="utf-8") as f:
    json.dump({"meta": meta, "all_count": len(all_taxa), "plantae": plants}, f, ensure_ascii=False, indent=2)
print(f"\nSaved {len(plants)} Plantae taxa to griis_raw_meta_and_taxa.json")
