import csv
import io
import json
import zipfile
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "tipos_nivel2"

d = json.loads((OUT / "tipos_17_local_gbif.json").read_text(encoding="utf-8"))
tipos17 = d["tipos17"]
local_rec = d["local_rec"]

# Collect ALL taxon names (portal species + GBIF scientificName binomial + typified names)
names = set()
for r in tipos17:
    names.add(r["especie"].strip())
    lr = local_rec[r["gbif_id"].strip()]
    sc = (lr.get("scientificName") or "").strip().split()
    if len(sc) >= 2:
        names.add(f"{sc[0]} {sc[1]}")
    ts = (lr.get("typeStatus") or "")
    if "Lycopodium affine" in ts:
        names.add("Lycopodium affine")
names |= {
    "Diolena spicata", "Buchenavia tomentosa", "Buchenavia corrugata", "Acanthella conferta",
    "Clidemia killipii", "Dioscorea friesii", "Phyllanthus jacobinensis",
    "Philodendron maraense", "Philodendron meraense", "Acaena ochreata", "Polylepis sericea",
    "Lycopodium affine", "Cremastosperma stenophyllum",
}

by_id = {}
hits = {}
acc_ids = set()
with zipfile.ZipFile(ROOT / "data-wcvp/wcvp (3).zip") as zf:
    with zf.open("wcvp_names.csv") as f:
        for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"), delimiter="|"):
            tn = row["taxon_name"]
            if tn in names:
                hits.setdefault(tn, []).append(row)
                acc_ids.add(row["plant_name_id"])
                if row["accepted_plant_name_id"]:
                    acc_ids.add(row["accepted_plant_name_id"])
                if row["basionym_plant_name_id"]:
                    acc_ids.add(row["basionym_plant_name_id"])
    with zf.open("wcvp_names.csv") as f:
        for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"), delimiter="|"):
            if row["plant_name_id"] in acc_ids:
                by_id[row["plant_name_id"]] = row

for tn in sorted(names):
    rows = hits.get(tn, [])
    if not rows:
        print(f"NO_WCVP: {tn}")
        continue
    for row in rows:
        acc = by_id.get(row["accepted_plant_name_id"], row)
        bas = by_id.get(row["basionym_plant_name_id"])
        bas_str = f" | BAS={bas['taxon_name']} {bas['taxon_authors']} ({bas['place_of_publication']} {bas['volume_and_page']} {bas['first_published']})" if bas and bas["plant_name_id"] != row["plant_name_id"] else ""
        print(
            f"{tn:30s} [{row['taxon_status']:10s}] {row['taxon_authors']} | "
            f"{row['place_of_publication']} {row['volume_and_page']} {row['first_published']} | "
            f"ACC={acc['taxon_name']} ({acc['powo_id']}) | geog={acc['geographic_area']}{bas_str}"
        )

(OUT / "wcvp_17_full.json").write_text(json.dumps({"hits": hits, "by_id": by_id}, ensure_ascii=False), encoding="utf-8")
