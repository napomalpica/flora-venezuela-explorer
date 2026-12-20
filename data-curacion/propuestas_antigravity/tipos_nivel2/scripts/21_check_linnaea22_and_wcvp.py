import csv, io, re, zipfile
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
CACHE = ROOT / "data-curacion" / "propuestas_antigravity" / "tipos_nivel2" / "ia_txt_cache"

# 1. Linnaea 22 p. 537-545 (Miconia inconspicua Miq.)
t22 = (CACHE / "mobot31753002548839_djvu.txt").read_text(encoding="utf-8", errors="replace")
# Locate Plantae Regnellianae Leguminosae (511) -> Myrtaceae (532) -> Melastomaceae (537) -> Oxalideae (543)
m1 = re.search(r"53[678].{0,80}Melastom|Melastomaceae\s*,?\s*auct", t22, re.IGNORECASE)
# Or search for "Regnell" + "III" or "Caldas" in the 511-575 region
hits = [m.start() for m in re.finditer(r"Plantae\s+Regnell|Regnell\s+n\.|Caldas", t22, re.IGNORECASE)]
print(f"Linnaea 22 Regnell/Caldas hits: {len(hits)}")
# Find the chunk around p. 542 (approx 60% of 1471 KB)
for m in re.finditer(r"Miconia|Cremanium|Clidemia|Melastom", t22[700000:1050000], re.IGNORECASE):
    pos = 700000 + m.start()
    snip = re.sub(r"\s+", " ", t22[max(0, pos-120):min(len(t22), pos+500)])
    if any(k in snip.lower() for k in ["inconsp", "542", "541", "543", "regnell", "miq", "caldas"]):
        print("  [L22]", snip)

# 2. Check Melastoma conferta Vell. and Acalypha schiedeana var. latifolia in WCVP
targets = {"Melastoma conferta", "Melastoma confertum", "Acalypha schiedeana var. latifolia"}
with zipfile.ZipFile(ROOT / "data-wcvp" / "wcvp (3).zip") as zf:
    with zf.open("wcvp_names.csv") as f:
        by_id = {}
        rows = []
        for r in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"), delimiter="|"):
            by_id[r["plant_name_id"]] = (r["taxon_name"], r["ipni_id"], r["geographic_area"])
            if r["taxon_name"] in targets or ("confert" in r["taxon_name"] and r["genus"] in ("Melastoma", "Miconia", "Acanthella")):
                rows.append(r)
        for r in rows:
            acc = by_id.get(r["accepted_plant_name_id"], ("", "", ""))
            print(f"WCVP: {r['taxon_name']:35s} [{r['taxon_status']:10s}] {r['taxon_authors']:20s} | {r['place_of_publication']} {r['volume_and_page']} {r['first_published']} -> ACC={acc[0]} ({acc[1]}) geog={acc[2]}")
