import csv, io, zipfile
z = zipfile.ZipFile(r"C:\proyectos\portal_web_flora_venezuela\data-wcvp\wcvp (3).zip")
rd = list(csv.DictReader(io.TextIOWrapper(z.open("wcvp_names.csv"), encoding="utf-8"), delimiter="|"))
by_id = {r["plant_name_id"]: r for r in rd}
targets = {
    "ocotea cymbarum", "rhamnus sphaerosperma var. pubescens", "rhamnus sphaerosperma var. polymorpha",
    "gomphrena pilosa", "euphorbia ophthalmica", "altensteinia nigrescens",
    "vismia latifolia", "schefflera eximia", "crepinella eximia", "cryptocarya moschata",
    "ternstroemia meridionalis", "jasminum humile",
}
for r in rd:
    if r["taxon_name"].lower() in targets:
        acc = by_id.get(r["accepted_plant_name_id"], {})
        print(f"{r['taxon_name']} | auth={r['taxon_authors']} | {r['taxon_status']} -> ACC: {acc.get('taxon_name')} {acc.get('taxon_authors')} ({acc.get('powo_id')})")
