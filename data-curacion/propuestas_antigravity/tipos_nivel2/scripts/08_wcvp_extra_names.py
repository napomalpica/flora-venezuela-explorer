import csv, io, zipfile, json
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "tipos_nivel2"

targets = {
    "Calophysa testiculata",
    "Maieta testiculata",
    "Clidemia testiculata",
    "Clidemia killipii var. testiculata",
    "Clidemia ciliata",
    "Clidemia ciliata var. elata",
    "Miconia ciliata",
    "Mendoncia obovata",
    "Buchenavia reticulata",
    "Terminalia reticulata",
    "Cremastosperma venezuelanum",
    "Acalypha fendleri",
    "Acalypha schiedeana",
    "Acalypha cuspidata",
    "Acalypha villosa",
    "Acalypha diversifolia",
    "Pteris funckii",
    "Pteris schizophylla",
    "Pteris podophylla",
    "Acanthella sprucei",
    "Acanthella pulchra",
    "Miconia sprucei",
}

by_id = {}
hits = {}
with zipfile.ZipFile(ROOT / "data-wcvp" / "wcvp (3).zip") as zf:
    with zf.open("wcvp_names.csv") as f:
        for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"), delimiter="|"):
            tn = row["taxon_name"]
            if tn in targets:
                hits.setdefault(tn, []).append(row)
            by_id[row["plant_name_id"]] = (tn, row["taxon_status"], row["ipni_id"], row["geographic_area"], row["place_of_publication"], row["volume_and_page"], row["first_published"])

for tn in sorted(hits):
    for r in hits[tn]:
        acc = by_id.get(r["accepted_plant_name_id"], ("", "", "", "", "", "", ""))
        print(f"{tn:36s} [{r['taxon_status']:10s}] {r['taxon_authors']:22s} | {r['place_of_publication']} {r['volume_and_page']} {r['first_published']} -> ACC={acc[0]} ({acc[2]}) | geog={acc[3]}")
