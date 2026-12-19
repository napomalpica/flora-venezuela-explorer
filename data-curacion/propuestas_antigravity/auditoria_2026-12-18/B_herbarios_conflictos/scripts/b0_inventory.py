import csv
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "B_herbarios_conflictos"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))
import leer_gbif

def read_cur_csv(p):
    lines = [ln for ln in open(p, encoding="utf-8-sig") if not ln.lstrip().startswith("#") and ln.strip()]
    return list(csv.DictReader(lines))

conf_rows = read_cur_csv(ROOT / "data-curacion" / "conflictos_estado_gbif.csv")
nicho_rows = read_cur_csv(ROOT / "data-curacion" / "altitud_fuera_de_nicho_gbif.csv")

print("decision_aplicada counts:", dict(Counter(r["decision_aplicada"] for r in conf_rows)))
print("propuesta counts:", dict(Counter(r["propuesta"] for r in conf_rows)))

rng = random.Random(20261218)
pendientes = [r for r in conf_rows if r["decision_aplicada"].strip() == "pendiente"]
auto_ed = [r for r in conf_rows if r["decision_aplicada"].strip() == "estado_declarado"]
auto_co = [r for r in conf_rows if r["decision_aplicada"].strip() == "coordenada"]
auto_ex = [r for r in conf_rows if r["decision_aplicada"].strip() == "excluir"]

sample_60 = (
    rng.sample(auto_ed, min(30, len(auto_ed)))
    + rng.sample(auto_co, min(20, len(auto_co)))
    + rng.sample(auto_ex, min(10, len(auto_ex)))
)
print(f"Targets: pendientes={len(pendientes)}, auto60={len(sample_60)} ({min(30,len(auto_ed))}/{min(20,len(auto_co))}/{min(10,len(auto_ex))}), nicho={len(nicho_rows)}")

# Map exact gbifID -> targets
gid_to_conf = defaultdict(list)
for grp_type, lst in [("pendiente", pendientes), ("auto60", sample_60)]:
    for idx, r in enumerate(lst):
        for gid in (r.get("gbif_ids") or "").split():
            gid_to_conf[gid.strip()].append((grp_type, idx))

gid_to_nicho = defaultdict(list)
for idx, r in enumerate(nicho_rows):
    for gid in (r.get("gbif_ids") or "").split():
        gid_to_nicho[gid.strip()].append(idx)

all_target_gids = set(gid_to_conf.keys()) | set(gid_to_nicho.keys())
print(f"Total unique gbifIDs listed in targets: {len(all_target_gids)}")

KEEP_FIELDS = [
    "gbifID", "occurrenceID", "catalogNumber", "institutionCode", "collectionCode",
    "basisOfRecord", "species", "scientificName", "identifiedBy", "dateIdentified",
    "recordedBy", "recordNumber", "eventDate", "year",
    "countryCode", "stateProvince", "county", "municipality", "locality",
    "verbatimLocality", "elevation", "verbatimElevation",
    "decimalLatitude", "decimalLongitude", "coordinateUncertaintyInMeters",
    "references", "occurrenceRemarks", "habitat", "issue"
]

conf_specimens = defaultdict(list)
nicho_specimens = defaultdict(list)
found_gids = set()

for row in leer_gbif.filas_zip(ROOT / "data-fuentes" / "gbif_venezuela.zip"):
    gid = (row.get("gbifID") or "").strip()
    if gid not in all_target_gids:
        continue
    found_gids.add(gid)
    rec = {f: row.get(f, "") for f in KEEP_FIELDS}
    for key in gid_to_conf.get(gid, []):
        conf_specimens[key].append(rec)
    for idx in gid_to_nicho.get(gid, []):
        nicho_specimens[idx].append(rec)

print(f"Matched in gbif_venezuela.zip: {len(found_gids)}/{len(all_target_gids)} gbifIDs")
print(f"  pendientes matched: {sum(1 for i in range(len(pendientes)) if ('pendiente', i) in conf_specimens)}/{len(pendientes)}")
print(f"  auto60 matched:     {sum(1 for i in range(len(sample_60)) if ('auto60', i) in conf_specimens)}/{len(sample_60)}")
print(f"  nicho matched:      {sum(1 for i in range(len(nicho_rows)) if i in nicho_specimens)}/{len(nicho_rows)}")

# Breakdown by institution for pendientes and nicho
inst_pend = Counter(r["institucion"] for r in pendientes)
print("\nPendientes top 15 institutions:", inst_pend.most_common(15))
pistas_pend = Counter(r["pistas"] for r in pendientes)
print("Pendientes top 10 pistas:", pistas_pend.most_common(10))

# Count how many already have references URL in local GBIF
has_ref_p = sum(1 for i in range(len(pendientes)) if any(s.get("references") for s in conf_specimens.get(("pendiente", i), [])))
has_ref_n = sum(1 for i in range(len(nicho_rows)) if any(s.get("references") for s in nicho_specimens.get(i, [])))
print(f"Already have local `references` URL: pendientes={has_ref_p}/{len(pendientes)}, nicho={has_ref_n}/{len(nicho_rows)}")

payload = {
    "pendientes": [{"group": r, "specimens": conf_specimens.get(("pendiente", i), [])} for i, r in enumerate(pendientes)],
    "auto60": [{"group": r, "specimens": conf_specimens.get(("auto60", i), [])} for i, r in enumerate(sample_60)],
    "nicho": [{"point": r, "specimens": nicho_specimens.get(i, [])} for i, r in enumerate(nicho_rows)],
}
with open(OUT / "b0_local_matched.json", "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, indent=2)
print("Saved b0_local_matched.json")
