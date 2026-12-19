import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "C_herbarios_identificaciones"
sys.path.insert(0, str(ROOT / "scripts"))
import leer_gbif
import generar_ocurrencias_gps as ocu

flora = json.load(open(ROOT / "docs" / "data" / "flora.json", encoding="utf-8"))
resp = json.load(open(ROOT / "docs" / "explorador" / "data" / "respaldo.json", encoding="utf-8"))["species"]
wcvp = json.load(open(ROOT / "docs" / "explorador" / "data" / "wcvp.json", encoding="utf-8"))
wcvp_areas = wcvp["areas"]
wcvp_taxa = wcvp["taxa"]

sp_by_id = {s[0]: s for s in flora["species"]}
lvl3_ids = {int(k) for k, v in resp.items() if (v.get("n") if isinstance(v, dict) else v) == 3}
print(f"Level-3 species IDs: {len(lvl3_ids)}")

# Use official flora lookup (exact + binomial) from ocurrencias.py!
exact, bino = ocu.load_flora_lookup()
gbif_srcs, pter_srcs = ocu.discover_dwc_sources()

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).lower().strip()

def norm_col(s):
    s = norm(s)
    s = re.sub(r"[^a-z\s]", " ", s)
    parts = [w for w in s.split() if len(w) > 2 and w not in ("del", "los", "las", "van", "von", "with", "and", "al", "et", "collector", "number")]
    return parts[0] if parts else ""

def clean_record_num(s):
    s = (s or "").strip()
    # Reject pipe-separated collector IDs (INBIO artifact like "11 | 1 | 12 | 6") and blank/s.n.
    if "|" in s or not s or re.search(r"\bs\.?\s*n\.?\b", s, re.I):
        return ""
    # Extract normalized exact alphanumeric number (keep trailing letter like 127542A so 127542A != 127542!)
    s_clean = re.sub(r"^(?:collector\s+number|no\.?|n[úu]m\.?|#)\s*:?\s*", "", s, flags=re.I).strip()
    m = re.search(r"\b(\d{2,7}[A-Za-z]?)\b", s_clean)
    return m.group(1).upper() if m else ""

KEEP = [
    "gbifID", "id", "occurrenceID", "catalogNumber", "institutionCode", "collectionCode",
    "basisOfRecord", "species", "scientificName", "family", "identifiedBy", "dateIdentified",
    "recordedBy", "recordNumber", "eventDate", "year", "typeStatus",
    "stateProvince", "locality", "verbatimLocality", "elevation", "verbatimElevation",
    "decimalLatitude", "decimalLongitude", "occurrenceRemarks", "habitat", "issue"
]

lvl3_specs = defaultdict(list)
lvl3_cn_keys = set()

for fuentes, src_tag in ((gbif_srcs, "GBIF"), (pter_srcs, "PteridoPortal")):
    for fp, interno in fuentes:
        filas = leer_gbif.filas_pteridoportal(fp, interno) if src_tag == "PteridoPortal" else leer_gbif.filas_gbif_zip(fp, interno)
        for row in filas:
            sp_id = ocu.match_species_id(row, exact, bino)
            if sp_id not in lvl3_ids:
                continue
            rec = {f: row.get(f, "") for f in KEEP if row.get(f, "")}
            rec["_src"] = src_tag
            lvl3_specs[sp_id].append(rec)
            c = norm_col(rec.get("recordedBy", ""))
            n = clean_record_num(rec.get("recordNumber", ""))
            if c and n:
                lvl3_cn_keys.add((c, n))

print(f"Matched specimens (GBIF + PteridoPortal): {len(lvl3_specs)}/{len(lvl3_ids)} species, {sum(len(v) for v in lvl3_specs.values())} total specimens")

# Pass 2: Find ALL duplicates across GBIF + PteridoPortal matching exact (collector, clean_record_num)
cn_all = defaultdict(list)
for fuentes, src_tag in ((gbif_srcs, "GBIF"), (pter_srcs, "PteridoPortal")):
    for fp, interno in fuentes:
        filas = leer_gbif.filas_pteridoportal(fp, interno) if src_tag == "PteridoPortal" else leer_gbif.filas_gbif_zip(fp, interno)
        for row in filas:
            c = norm_col(row.get("recordedBy", ""))
            if not c:
                continue
            n = clean_record_num(row.get("recordNumber", ""))
            if not n or (c, n) not in lvl3_cn_keys:
                continue
            other_sp_id = ocu.match_species_id(row, exact, bino)
            other_sp_name = sp_by_id[other_sp_id][3] if other_sp_id in sp_by_id else (row.get("species") or row.get("scientificName") or "")
            other_fam = sp_by_id[other_sp_id][2] if other_sp_id in sp_by_id else (row.get("family") or "")
            cn_all[(c, n)].append({
                "src": src_tag,
                "gbifID": row.get("gbifID") or row.get("id") or "",
                "inst": row.get("institutionCode", ""),
                "cat": row.get("catalogNumber", ""),
                "sp_id": other_sp_id,
                "sp": other_sp_name,
                "fam": other_fam,
                "det": row.get("identifiedBy", ""),
                "det_date": (row.get("dateIdentified") or "")[:10],
                "year": (row.get("year") or row.get("eventDate") or "")[:4],
                "st": row.get("stateProvince", ""),
                "loc": (row.get("locality") or "")[:90],
                "recBy": row.get("recordedBy", ""),
            })

# WCVP geographic classification (Neotropical vs Extra-Neotropical, Neighbor countries)
NEIGHBORS = {"CLM", "GUY", "BZN", "TRT", "NLA", "WIN", "SUR", "FRG"}
NEOTROP_CONTINENT = "Sudamérica, Centroamérica y Caribe"

RE_CULT = re.compile(r"\b(cultivad[oa]|cultivated|jardin\s+botanico|botanical\s+garden|botanic\s+garden|arboretum|vivero|nursery|greenhouse|invernadero|ornamental|en\s+maceta|planted)\b", re.I)
RE_FOREIGN = re.compile(r"\b(colombia|brazil|brasil|humaita|manicore|serra\s+do\s+araca|parque\s+nacional\s+do\s+pico\s+da\s+neblina|british\s+guiana|essequibo|suriname|french\s+guiana|ecuador|peru\b|bolivia(?!\s*,?\s*barinas)|trinidad|tobago|panama|costa\s+rica|mexico)\b", re.I)

triage = []
stats = Counter()

for sp_id in sorted(lvl3_ids):
    s = sp_by_id[sp_id]
    sp_name, fam, powo_id, bio = s[3], s[2], s[19], s[23]
    r_info = resp[str(sp_id)]
    w_ent = wcvp_taxa.get(str(sp_id), {})
    geo_txt = w_ent.get("geo", "") if isinstance(w_ent, dict) else ""
    nat_codes = []
    nat_continents = set()
    for item in (w_ent.get("nat", []) if isinstance(w_ent, dict) else []):
        idx = item[0] if isinstance(item, list) else item
        if 0 <= idx < len(wcvp_areas):
            nat_codes.append(wcvp_areas[idx][0])
            nat_continents.add(wcvp_areas[idx][3])
    in_neighbors = bool(set(nat_codes) & NEIGHBORS)
    in_neotrop = NEOTROP_CONTINENT in nat_continents
    old_world_only = bool(nat_codes) and not in_neotrop and "Norteamérica" not in nat_continents

    specs = lvl3_specs.get(sp_id, [])
    n_spec = len(specs)
    n_gbif = sum(1 for x in specs if x["_src"] == "GBIF")
    n_pter = sum(1 for x in specs if x["_src"] == "PteridoPortal")

    # Clean duplicate redeterminations (SAME FAMILY + exact collector + exact clean number + compatible year)
    clean_redets = []
    same_sp_dups = 0
    for x in specs:
        c = norm_col(x.get("recordedBy", ""))
        n = clean_record_num(x.get("recordNumber", ""))
        x_yr = (x.get("year") or x.get("eventDate") or "")[:4]
        if not (c and n):
            continue
        for o in cn_all.get((c, n), []):
            if o["gbifID"] == (x.get("gbifID") or x.get("id")):
                continue
            o_yr = o["year"]
            if x_yr and o_yr and x_yr.isdigit() and o_yr.isdigit() and abs(int(x_yr) - int(o_yr)) > 1:
                continue
            # Also ensure collector surnames match (avoid matching two different collectors)
            if o["sp_id"] == sp_id:
                same_sp_dups += 1
                continue
            # Require SAME FAMILY (100% eliminates accidental homonym number collision between unrelated plants!)
            same_fam = (o["fam"] and fam and o["fam"].lower() == fam.lower()) or (o["sp"] and o["sp"].split()[0].lower() == sp_name.split()[0].lower())
            if same_fam and o["sp"] and o["sp"].lower() != sp_name.lower():
                clean_redets.append({
                    "lvl3_gbif": x.get("gbifID") or x.get("id") or "",
                    "lvl3_inst": x.get("institutionCode", ""),
                    "lvl3_det": x.get("identifiedBy", ""),
                    "lvl3_det_date": (x.get("dateIdentified") or "")[:10],
                    "col": f"{x.get('recordedBy','')} #{x.get('recordNumber','')} ({x_yr})",
                    "other_gbif": o["gbifID"],
                    "other_inst": o["inst"],
                    "other_cat": o["cat"],
                    "other_sp": o["sp"],
                    "other_det": o["det"],
                    "other_det_date": o["det_date"],
                })

    # Check cultivated / foreign across specimens
    all_loc = " | ".join(filter(None, [x.get("locality", "") + " " + x.get("occurrenceRemarks", "") + " " + x.get("habitat", "") for x in specs]))
    nloc = norm(all_loc)
    is_cult = bool(RE_CULT.search(nloc)) and not ("proyecto conicit" in nloc and "selvas pluviales" in nloc)
    m_for = RE_FOREIGN.search(nloc)
    is_for = bool(m_for) and not ("venezuela" in nloc and ("boundary" in nloc or "frontera" in nloc or "roraima" in nloc or "neblina" in nloc))
    if "parque nacional do pico da neblina" in nloc or "serra do araca" in nloc:
        is_for = True

    has_type = any(x.get("typeStatus") for x in specs)
    has_det = any(x.get("identifiedBy") for x in specs)

    flags = []
    if clean_redets: flags.append("REDET_DUP")
    if old_world_only: flags.append("OLD_WORLD_ONLY")
    if not in_neotrop and not old_world_only and nat_codes: flags.append("NORTH_AMERICA_ONLY")
    if is_cult: flags.append("CULTIVATED")
    if is_for: flags.append("FOREIGN")
    if has_type: flags.append("TYPE")
    if bio == 4: flags.append("POR_CONFIRMAR")
    if n_spec <= 2: flags.append("N_LE_2")

    for fl in flags:
        stats[fl] += 1

    triage.append({
        "sp_id": sp_id,
        "especie": sp_name,
        "familia": fam,
        "powo_id": powo_id,
        "bio": bio,
        "n_spec": n_spec,
        "n_gbif": n_gbif,
        "n_pter": n_pter,
        "in_neighbors": in_neighbors,
        "in_neotrop": in_neotrop,
        "old_world_only": old_world_only,
        "geo": geo_txt,
        "has_type": has_type,
        "has_det": has_det,
        "flags": flags,
        "redets": clean_redets[:6],
        "specimens": specs[:5],
    })

print("\n=== FASE C CLEAN TRIAGE STATS (1,030 Level-3 species) ===")
for k, v in sorted(stats.items()):
    print(f"  {k:22s}: {v}")

# Priority set for live GBIF API verification:
# ALL clean REDET_DUP + ALL OLD_WORLD_ONLY + ALL NORTH_AMERICA_ONLY + ALL CULTIVATED + ALL FOREIGN + ALL TYPE + ALL POR_CONFIRMAR (with GBIF specimen)
priority = [
    x for x in triage
    if x["n_gbif"] > 0 and (
        "REDET_DUP" in x["flags"]
        or "OLD_WORLD_ONLY" in x["flags"]
        or "NORTH_AMERICA_ONLY" in x["flags"]
        or "CULTIVATED" in x["flags"]
        or "FOREIGN" in x["flags"]
        or "TYPE" in x["flags"]
        or "POR_CONFIRMAR" in x["flags"]
    )
]
print(f"\nPriority species for live GBIF API verification: {len(priority)}")
print("  of which REDET_DUP:", sum(1 for x in priority if "REDET_DUP" in x["flags"]))
print("  of which OLD_WORLD_ONLY:", sum(1 for x in priority if "OLD_WORLD_ONLY" in x["flags"]))
print("  of which NORTH_AMERICA_ONLY:", sum(1 for x in priority if "NORTH_AMERICA_ONLY" in x["flags"]))
print("  of which CULTIVATED/FOREIGN:", sum(1 for x in priority if "CULTIVATED" in x["flags"] or "FOREIGN" in x["flags"]))
print("  of which TYPE:", sum(1 for x in priority if "TYPE" in x["flags"]))
print("  of which POR_CONFIRMAR:", sum(1 for x in priority if "POR_CONFIRMAR" in x["flags"]))

print("\n--- SAMPLE 20 CLEAN SAME-FAMILY REDETERMINATIONS ---")
for x in [z for z in triage if "REDET_DUP" in z["flags"]][:20]:
    rd = x["redets"][0]
    print(f"  {x['especie']:32s} ({x['familia'][:12]:12s} bio={x['bio']} n={x['n_spec']}) | {rd['col'][:26]:26s} | {rd['lvl3_inst']:4s} vs {rd['other_inst']:4s} -> {rd['other_sp']} (det={rd['other_det']} {rd['other_det_date']})")

print("\n--- SAMPLE 15 OLD-WORLD-ONLY LEVEL-3 SPECIES ---")
for x in [z for z in triage if "OLD_WORLD_ONLY" in z["flags"]][:15]:
    sp0 = x["specimens"][0] if x["specimens"] else {}
    print(f"  {x['especie']:32s} (bio={x['bio']} n={x['n_spec']}) | geo={x['geo'][:45]:45s} | {sp0.get('institutionCode',''):5s} det={sp0.get('identifiedBy','')[:25]}")

with open(OUT / "c1_triage.json", "w", encoding="utf-8") as f:
    json.dump({"stats": dict(stats), "triage": triage}, f, ensure_ascii=False, indent=2)
print("\nSaved c1_triage.json")
