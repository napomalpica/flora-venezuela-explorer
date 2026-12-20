import csv
import io
import json
import zipfile
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "invasoras"
zpath = next(p for p in [ROOT / "data-wcvp/wcvp.zip", ROOT / "data-wcvp/wcvp (3).zip", ROOT / "wcvp.zip"] if p.exists())

# Load all 26 absent GRIIS names + our 2 literature-absent invasives
aus_rows = list(csv.DictReader(open(OUT / "griis_26_ausentes_evaluacion.csv", encoding="utf-8")))
targets = {"Kalanchoe × houghtonii", "Kalanchoe houghtonii", "Acacia mangium", "Kali turgida"}
for r in aus_rows:
    n = r["griis_nombre_cientifico"].replace(" × ", " ×").strip()
    parts = n.split()
    if len(parts) >= 2:
        targets.add(f"{parts[0]} {parts[1]}")

print(f"Checking {len(targets)} taxon names against {zpath.name}...", flush=True)

found = {}
acc_ids = set()
with zipfile.ZipFile(zpath) as zf:
    with zf.open("wcvp_names.csv") as f:
        for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"), delimiter="|"):
            tn = row["taxon_name"]
            if tn in targets and row["taxon_rank"] in ("Species", "Variety", "Subspecies"):
                found.setdefault(tn, []).append(row)
                if row["accepted_plant_name_id"]:
                    acc_ids.add(row["accepted_plant_name_id"])
                acc_ids.add(row["plant_name_id"])
    by_id = {}
    with zf.open("wcvp_names.csv") as f:
        for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"), delimiter="|"):
            if row["plant_name_id"] in acc_ids:
                by_id[row["plant_name_id"]] = row
    ven_dist = {}
    with zf.open("wcvp_distribution.csv") as f:
        for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"), delimiter="|"):
            if row["plant_name_id"] in acc_ids and row["area_code_l3"] == "VEN":
                ven_dist[row["plant_name_id"]] = {
                    "introduced": row["introduced"],
                    "extinct": row["extinct"],
                    "location_doubtful": row["location_doubtful"],
                }

# Cross-check with flora.json by powo_id too!
flora = json.load(open(ROOT / "docs/data/flora.json", encoding="utf-8"))
flora_by_powo = {s[19]: (s[0], s[3], s[23]) for s in flora["species"]}

results = {}
for tn in sorted(targets):
    rows = found.get(tn, [])
    # Prefer Accepted, then Synonym
    picked = [r for r in rows if r["taxon_status"] == "Accepted"]
    if not picked:
        picked = [r for r in rows if r["taxon_status"] == "Synonym"]
    if not picked:
        print(f"  NO_WCVP: {tn}")
        results[tn] = None
        continue
    r = picked[0]
    acc = by_id.get(r["accepted_plant_name_id"], r)
    vd = ven_dist.get(acc["plant_name_id"])
    in_flora = flora_by_powo.get(acc["powo_id"])
    results[tn] = {
        "input_status": r["taxon_status"],
        "accepted_name": acc["taxon_name"],
        "authors": acc["taxon_authors"],
        "family": acc["family"],
        "powo_id": acc["powo_id"],
        "lifeform": acc["lifeform_description"],
        "wcvp_ven": vd,
        "in_flora_by_powo": in_flora,
    }
    print(f"  {tn:26s} -> {acc['taxon_name']} {acc['taxon_authors']} | {acc['family']} | powo={acc['powo_id']} | VEN={vd} | flora={in_flora}")

(OUT / "wcvp_absent_check.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print("Saved wcvp_absent_check.json")
