import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "C_herbarios_identificaciones"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))
import leer_gbif

flora = json.load(open(ROOT / "docs" / "data" / "flora.json", encoding="utf-8"))
resp = json.load(open(ROOT / "docs" / "explorador" / "data" / "respaldo.json", encoding="utf-8"))
wcvp = json.load(open(ROOT / "docs" / "explorador" / "data" / "wcvp.json", encoding="utf-8"))
ev = json.load(open(ROOT / "docs" / "explorador" / "data" / "evidencia.json", encoding="utf-8"))["species"]

print("respaldo.json keys:", list(resp.keys()))
# Inspect respaldo structure
sp_resp = resp.get("species") or resp.get("niveles") or resp
sample_k = next(iter(sp_resp.keys()))
print("Sample respaldo entry:", sample_k, sp_resp[sample_k])

# Extract all Level 3 species
sp_by_id = {str(s[0]): s for s in flora["species"]}
lvl3 = []
for sp_id, val in sp_resp.items():
    lvl = val[0] if isinstance(val, list) else (val.get("n") if isinstance(val, dict) else val)
    if lvl == 3:
        s = sp_by_id.get(str(sp_id))
        if s:
            lvl3.append((str(sp_id), s, val))

print(f"Total Level 3 species: {len(lvl3)}")
bio_counts = Counter(s[23] for _, s, _ in lvl3)
print("Level 3 by bio (0=end,1=nat,2=int,3=cult,4=por_confirmar):", dict(bio_counts))

# Load wcvp geography lookup (tdwg area codes)
print("wcvp.json keys:", list(wcvp.keys()))
wcvp_areas = wcvp.get("areas") or wcvp.get("regiones") or []
print("wcvp areas sample:", wcvp_areas[:15] if isinstance(wcvp_areas, list) else list(wcvp_areas.items())[:10])
wcvp_sp = wcvp.get("taxa") or wcvp.get("species") or {}

# Neighboring / South American / Neotropical area check via wcvp.json
# Inspect sample wcvp entry
sample_wk = next(iter(wcvp_sp.keys()))
print("Sample wcvp entry:", sample_wk, wcvp_sp[sample_wk])

# Build species name & synonym -> sp_id lookup for Level 3
# Use flora.json synonyms too!
name_to_lvl3 = {}
for sp_id, s, _ in lvl3:
    name_to_lvl3[s[3].lower()] = sp_id
for syn in flora.get("synonyms", []):
    # syn format check
    pass
print("Sample flora synonym:", flora.get("synonyms", [])[:2])
for syn in flora.get("synonyms", []):
    # usually [syn_name, accepted_id, ...]
    if isinstance(syn, list) and len(syn) >= 2:
        acc_id = str(syn[1])
        if acc_id in {x[0] for x in lvl3}:
            name_to_lvl3[str(syn[0]).lower()] = acc_id

# Single pass through gbif_venezuela.zip to gather ALL specimens of the 1,030 Level-3 species
# AND ALSO track collector+number duplicates across ALL species in Venezuela!
def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).lower().strip()

def norm_col(s):
    s = norm(s)
    s = re.sub(r"[^a-z\s]", " ", s)
    parts = [w for w in s.split() if len(w) > 2 and w not in ("del", "los", "las", "van", "von", "with", "and", "al")]
    return parts[0] if parts else ""

def norm_num(s):
    m = re.search(r"\d+", s or "")
    return m.group(0) if m else ""

lvl3_specs = defaultdict(list)
lvl3_cn_keys = set()

KEEP = [
    "gbifID", "occurrenceID", "catalogNumber", "institutionCode", "collectionCode",
    "basisOfRecord", "species", "scientificName", "identifiedBy", "dateIdentified",
    "recordedBy", "recordNumber", "eventDate", "year", "typeStatus",
    "stateProvince", "locality", "verbatimLocality", "elevation", "verbatimElevation",
    "decimalLatitude", "decimalLongitude", "occurrenceRemarks", "issue"
]

# Pass 1: match all Level-3 specimens
for row in leer_gbif.filas_zip(ROOT / "data-fuentes" / "gbif_venezuela.zip"):
    sp_name = (row.get("species") or "").strip().lower()
    sp_id = name_to_lvl3.get(sp_name)
    if not sp_id:
        # try binomial from scientificName
        sn = (row.get("scientificName") or "").strip().split()
        if len(sn) >= 2:
            sp_id = name_to_lvl3.get(f"{sn[0]} {sn[1]}".lower())
    if not sp_id:
        continue
    rec = {f: row.get(f, "") for f in KEEP}
    lvl3_specs[sp_id].append(rec)
    c = norm_col(rec["recordedBy"])
    n = norm_num(rec["recordNumber"])
    if c and n:
        lvl3_cn_keys.add((c, n))

print(f"\nPass 1: matched specimens for {len(lvl3_specs)}/{len(lvl3)} Level-3 species (total {sum(len(v) for v in lvl3_specs.values())} specimens)")

# Pass 2: find ALL other records in gbif_venezuela.zip sharing (collector, recordNumber) with a Level-3 specimen -> REDETERMINATION DETECTOR!!
cn_all_dets = defaultdict(list)
for row in leer_gbif.filas_zip(ROOT / "data-fuentes" / "gbif_venezuela.zip"):
    c = norm_col(row.get("recordedBy", ""))
    if not c:
        continue
    n = norm_num(row.get("recordNumber", ""))
    if (c, n) not in lvl3_cn_keys:
        continue
    cn_all_dets[(c, n)].append({
        "gbifID": row.get("gbifID", ""),
        "inst": row.get("institutionCode", ""),
        "cat": row.get("catalogNumber", ""),
        "sp": row.get("species", ""),
        "sn": row.get("scientificName", ""),
        "det": row.get("identifiedBy", ""),
        "det_date": (row.get("dateIdentified") or "")[:10],
        "year": row.get("year", ""),
        "loc": (row.get("locality") or "")[:80],
    })

# Analyze EVERY Level-3 species!
summary_list = []
n_redet = 0
n_obs_only = 0
n_no_det = 0
n_1_2 = 0

for sp_id, s, rval in lvl3:
    sp_name = s[3]
    powo_id = s[19]
    bio = s[23]
    specs = lvl3_specs.get(sp_id, [])
    n_spec = len(specs)
    if n_spec <= 2:
        n_1_2 += 1
    pres = [x for x in specs if x.get("basisOfRecord") == "PRESERVED_SPECIMEN"]
    obs = [x for x in specs if x.get("basisOfRecord") != "PRESERVED_SPECIMEN"]
    if n_spec > 0 and len(pres) == 0:
        n_obs_only += 1
    has_det = any((x.get("identifiedBy") or "").strip() for x in specs)
    if n_spec > 0 and not has_det:
        n_no_det += 1

    # Check redeterminations across duplicates!
    redets = []
    for x in specs:
        c = norm_col(x["recordedBy"])
        n = norm_num(x["recordNumber"])
        if not (c and n):
            continue
        x_yr = (x.get("year") or "")[:4]
        for other in cn_all_dets.get((c, n), []):
            if other["gbifID"] == x["gbifID"]:
                continue
            # Check year compatible (within 1 year or blank) to avoid homonym collector number reuse
            o_yr = (other.get("year") or "")[:4]
            if x_yr and o_yr and x_yr.isdigit() and o_yr.isdigit() and abs(int(x_yr) - int(o_yr)) > 1:
                continue
            o_sp = (other.get("sp") or "").strip()
            if o_sp and o_sp.lower() != sp_name.lower():
                # Check if o_sp is NOT just a synonym of sp_id
                if name_to_lvl3.get(o_sp.lower()) != sp_id:
                    redets.append({
                        "lvl3_gbif": x["gbifID"],
                        "lvl3_inst": x["institutionCode"],
                        "col": f"{x['recordedBy']} #{x['recordNumber']} ({x_yr})",
                        "other_gbif": other["gbifID"],
                        "other_inst": other["inst"],
                        "other_sp": o_sp,
                        "other_det": other["det"],
                        "other_det_date": other["det_date"],
                    })
    if redets:
        n_redet += 1

    w_ent = wcvp_sp.get(sp_id, {})
    summary_list.append({
        "sp_id": sp_id,
        "especie": sp_name,
        "powo_id": powo_id,
        "familia": s[2] if len(s) > 2 else "",
        "bio": bio,
        "n_spec": n_spec,
        "n_pres": len(pres),
        "n_obs": len(obs),
        "has_det": has_det,
        "wcvp_summary": w_ent.get("r", "") if isinstance(w_ent, dict) else "",
        "wcvp_nat": w_ent.get("nat", []) if isinstance(w_ent, dict) else [],
        "redets": redets[:8],
        "specimens": specs[:10],
    })

print(f"\n=== FASE C LOCAL DIAGNOSTICS (1,030 Level-3 species) ===")
print(f"  Por confirmar (bio==4):     {bio_counts.get(4, 0)}")
print(f"  1-2 specimens (or 0 GBIF):  {n_1_2}")
print(f"  Observations only (no pres):{n_obs_only}")
print(f"  No identifiedBy on any spec:{n_no_det}")
print(f"  DUPLICATE REDETERMINATIONS: {n_redet} species!!")

# Show top redetermination hits!
redet_spp = [x for x in summary_list if x["redets"]]
print(f"\n--- SAMPLE 25 REDETERMINED LEVEL-3 SPECIES (same collector+number = DIFFERENT species in another herbarium!) ---")
for x in sorted(redet_spp, key=lambda z: (z["bio"] != 4, z["n_spec"]))[:25]:
    rd = x["redets"][0]
    print(f"  {x['especie']:32s} (bio={x['bio']}, n={x['n_spec']:2d}) | {rd['col']:30s} | {rd['lvl3_inst']} vs {rd['other_inst']} -> {rd['other_sp']} (det={rd['other_det']} {rd['other_det_date']})")

with open(OUT / "c0_level3_inventory.json", "w", encoding="utf-8") as f:
    json.dump(summary_list, f, ensure_ascii=False, indent=2)
print("\nSaved c0_level3_inventory.json")
