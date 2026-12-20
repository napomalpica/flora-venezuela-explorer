import csv, io, zipfile
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
targets = {"Polylepis hypargyrea", "Pteris obscura", "Phyllanthus jablonskianus", "Phyllanthus neblinae"}

by_id = {}
hits = {}
with zipfile.ZipFile(ROOT / "data-wcvp" / "wcvp (3).zip") as zf:
    with zf.open("wcvp_names.csv") as f:
        for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"), delimiter="|"):
            tn = row["taxon_name"]
            if tn in targets or tn.startswith("Acalypha ") and row.get("primary_author") in ("Müll.Arg.", "Klotzsch", "A.Rich.") and "Venezuela" in row.get("geographic_area", ""):
                hits.setdefault(tn, []).append(row)
            by_id[row["plant_name_id"]] = (tn, row["taxon_status"], row["ipni_id"], row["geographic_area"])

for tn in sorted(hits):
    for r in hits[tn]:
        acc = by_id.get(r["accepted_plant_name_id"], ("", "", "", ""))
        print(f"{tn:32s} [{r['taxon_status']:10s}] {r['taxon_authors']:22s} | {r['place_of_publication']} {r['volume_and_page']} {r['first_published']} -> ACC={acc[0]} ({acc[2]}) | geog={acc[3]}")
