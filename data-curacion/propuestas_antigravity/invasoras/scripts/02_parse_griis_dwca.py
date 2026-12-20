import csv
import io
import json
import zipfile
from collections import Counter
from pathlib import Path
import requests

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "invasoras"
OUT.mkdir(parents=True, exist_ok=True)

url = "https://cloud.gbif.org/griis/archive.do?r=griis-venezuela"
r = requests.get(url, headers={"User-Agent": "FloraVenezuelaAudit/1.0 (GRIIS Venezuela checklist)"}, timeout=30)
r.raise_for_status()
print(f"Downloaded GRIIS Venezuela DwC-A: {len(r.content):,} bytes")

zf = zipfile.ZipFile(io.BytesIO(r.content))
print("Files in archive:", zf.namelist())

def read_tsv(name):
    with zf.open(name) as f:
        text = io.TextIOWrapper(f, encoding="utf-8-sig")
        return list(csv.DictReader(text, delimiter="\t"))

taxa = read_tsv("taxon.txt")
dist = read_tsv("distribution.txt") if "distribution.txt" in zf.namelist() else []
prof = read_tsv("speciesprofile.txt") if "speciesprofile.txt" in zf.namelist() else []

print(f"taxon.txt: {len(taxa)} rows | cols: {list(taxa[0].keys()) if taxa else []}")
print(f"distribution.txt: {len(dist)} rows | cols: {list(dist[0].keys()) if dist else []}")
print(f"speciesprofile.txt: {len(prof)} rows | cols: {list(prof[0].keys()) if prof else []}")

dist_by_id = {d["id"]: d for d in dist}
prof_by_id = {p["id"]: p for p in prof}

# Merge all Plantae vascular plants!
plants = []
for t in taxa:
    if (t.get("kingdom") or "").strip().lower() != "plantae":
        continue
    tid = t["id"]
    d = dist_by_id.get(tid, {})
    p = prof_by_id.get(tid, {})
    merged = {
        "griis_id": tid,
        "scientificName": t.get("scientificName", ""),
        "acceptedNameUsage": t.get("acceptedNameUsage", ""),
        "taxonRank": t.get("taxonRank", ""),
        "taxonomicStatus": t.get("taxonomicStatus", ""),
        "phylum": t.get("phylum", ""),
        "class": t.get("class", ""),
        "order": t.get("order", ""),
        "family": t.get("family", ""),
        "establishmentMeans": d.get("establishmentMeans", ""),
        "occurrenceStatus": d.get("occurrenceStatus", ""),
        "locality": d.get("locality", ""),
        "isInvasive": p.get("isInvasive", ""),
        "habitat": p.get("habitat", ""),
    }
    plants.append(merged)

print(f"\nTotal Plantae in DwC-A: {len(plants)}")
print("By phylum:", dict(Counter(x["phylum"] for x in plants)))
print("By taxonRank:", dict(Counter(x["taxonRank"] for x in plants)))
print("By establishmentMeans:", dict(Counter(x["establishmentMeans"] for x in plants)))
print("By occurrenceStatus:", dict(Counter(x["occurrenceStatus"] for x in plants)))
print("By isInvasive:", dict(Counter(x["isInvasive"] for x in plants)))
print("By habitat:", dict(Counter(x["habitat"] for x in plants)))

# Print ALL plants marked invasive!
inv_plants = [x for x in plants if (x["isInvasive"] or "").strip().lower() not in ("", "false", "no", "null")]
print(f"\n=== GRIIS VENEZUELA PLANTS MARKED INVASIVE ({len(inv_plants)}) ===")
for x in inv_plants:
    print(f"  {x['scientificName']:42s} | {x['family']:16s} | inv={x['isInvasive']} | est={x['establishmentMeans']} | hab={x['habitat']}")

with open(OUT / "griis_venezuela_plantae_parsed.json", "w", encoding="utf-8") as f:
    json.dump(plants, f, ensure_ascii=False, indent=2)
print("\nSaved griis_venezuela_plantae_parsed.json")
