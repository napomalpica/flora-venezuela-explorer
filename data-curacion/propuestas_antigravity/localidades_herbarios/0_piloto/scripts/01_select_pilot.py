"""
01_select_pilot.py
Solo lectura sobre el repositorio; escribe en 0_piloto/cache/.
1. Escanea gbif_venezuela_completa.zip (occurrence.txt) para todas las especies de prioridad 1
   de especies_objetivo.csv (por gbif_species_keys y por nombre/sinonimos de flora.json).
2. Identifica que especies de prioridad 1 tienen ejemplares en Paris (P/MNHN), Meise (BR/MeiseBG),
   Smithsonian (US/NMNH) y otros herbarios, respetando el orden de prioridad (endemicas primero).
3. Analiza docs/data/ocurrencias_gps.json contra estados.geojson, municipios.geojson y
   gbif_venezuela.zip para identificar puntos actuales sospechosos de ser centroides.
"""
import collections
import csv
import io
import json
import math
import os
import re
import sys
import zipfile

BASE = r"C:\proyectos\portal_web_flora_venezuela"
OUT_DIR = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "cache")
os.makedirs(OUT_DIR, exist_ok=True)

sys.path.insert(0, os.path.join(BASE, "scripts"))
import leer_gbif

def norm_name(s):
    return " ".join(str(s or "").replace("×", "x ").lower().split())

# 1. Load especies_objetivo.csv (prioridad 1)
p1_species = []
p1_by_powo = {}
p1_by_key = collections.defaultdict(list)
p1_by_name = collections.defaultdict(list)

obj_path = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "especies_objetivo.csv")
with open(obj_path, encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        if row["prioridad"].strip() != "1":
            continue
        p1_species.append(row)
        powo = row["powo_id"].strip()
        p1_by_powo[powo] = row
        p1_by_name[norm_name(row["nombre"])].append(powo)
        for k in re.split(r"[;,|\s]+", row.get("gbif_species_keys", "")):
            k = k.strip()
            if k:
                p1_by_key[k].append(powo)

print(f"Prioridad 1 especies: {len(p1_species)}")
print(f"  Endemicas: {sum(1 for r in p1_species if 'End' in r['estatus'])}")
print(f"  Con ejemplares_gbif_sin_coordenada > 0: {sum(1 for r in p1_species if int(r['ejemplares_gbif_sin_coordenada'] or 0) > 0)}")

# Load flora.json to map synonyms -> powo_id
with open(os.path.join(BASE, "docs", "data", "flora.json"), encoding="utf-8") as f:
    flora = json.load(f)

id_to_powo = {}
id_to_name = {}
for s in flora["species"]:
    # find powo_id field
    # let's check structure once
    pass

sample_sp = flora["species"][0]
print("flora.json sample species fields:", len(sample_sp), sample_sp[:10], "powo_idx check:", [(i, v) for i, v in enumerate(sample_sp) if isinstance(v, str) and "-" in v])

# Find exact powo_id index in flora["species"]
powo_idx = None
for i, v in enumerate(sample_sp):
    if isinstance(v, str) and re.match(r"^\d+-\d+$", v):
        powo_idx = i
        break
print("Detected powo_idx:", powo_idx)

for s in flora["species"]:
    sid = s[0]
    id_to_powo[sid] = s[powo_idx]
    id_to_name[sid] = s[3]

syn_count = 0
for syn in flora.get("synonyms", []):
    sid = syn[1]
    powo = id_to_powo.get(sid)
    if powo in p1_by_powo:
        nm = norm_name(syn[0])
        if powo not in p1_by_name[nm]:
            p1_by_name[nm].append(powo)
            syn_count += 1
print(f"Mapped {syn_count} synonyms for P1 species.")

# 2. Stream gbif_venezuela_completa.zip -> occurrence.txt
zp_full = os.path.join(BASE, "data-fuentes", "gbif_venezuela_completa.zip")
matched_rows = collections.defaultdict(list)
inst_counts_all = collections.Counter()
total_rows = 0

KEEP_COLS = [
    "gbifID", "institutionCode", "collectionCode", "ownerInstitutionCode", "publisher", "datasetKey",
    "catalogNumber", "otherCatalogNumbers", "occurrenceID", "references",
    "basisOfRecord", "establishmentMeans", "occurrenceStatus",
    "scientificName", "species", "verbatimIdentification", "identificationQualifier", "taxonRank",
    "speciesKey", "acceptedTaxonKey", "taxonKey",
    "recordedBy", "recordNumber", "eventDate", "year", "verbatimEventDate",
    "countryCode", "stateProvince", "county", "municipality", "locality", "verbatimLocality",
    "habitat", "occurrenceRemarks", "locationRemarks", "informationWithheld", "dataGeneralizations",
    "decimalLatitude", "decimalLongitude", "coordinateUncertaintyInMeters",
    "georeferencedBy", "georeferenceProtocol", "georeferenceSources", "georeferenceRemarks",
    "elevation", "verbatimElevation", "typeStatus", "identifiedBy", "dateIdentified",
    "identificationRemarks", "previousIdentifications", "mediaType"
]

with zipfile.ZipFile(zp_full) as zf:
    with zf.open("occurrence.txt") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for row in leer_gbif.lector(t, "\t"):
            total_rows += 1
            if not leer_gbif.es_registro_valido(row):
                continue
            sk = (row.get("speciesKey") or "").strip()
            ak = (row.get("acceptedTaxonKey") or "").strip()
            sp = norm_name(row.get("species"))
            # also check binomial of scientificName
            sc_raw = (row.get("scientificName") or "").strip()
            sc_parts = sc_raw.split()
            sc_bin = norm_name(" ".join(sc_parts[:2])) if len(sc_parts) >= 2 else ""

            powos = set()
            if sk in p1_by_key:
                powos.update(p1_by_key[sk])
            if ak in p1_by_key:
                powos.update(p1_by_key[ak])
            if sp in p1_by_name:
                powos.update(p1_by_name[sp])
            if sc_bin in p1_by_name:
                powos.update(p1_by_name[sc_bin])

            if powos:
                slim = {c: (row.get(c) or "").strip() for c in KEEP_COLS}
                inst = slim["institutionCode"] or slim["collectionCode"] or slim["publisher"]
                inst_counts_all[inst] += 1
                for p in powos:
                    matched_rows[p].append(slim)

print(f"Scanned {total_rows} rows in occurrence.txt.")
print(f"Matched {len(matched_rows)} P1 species, {sum(len(v) for v in matched_rows.values())} total specimen links.")
print("Top institutions in P1 matches:", inst_counts_all.most_common(30))

# Classify herbaria buckets for each P1 species
def classify_inst(r):
    ic = (r["institutionCode"] or "").upper()
    cc = (r["collectionCode"] or "").upper()
    pub = (r["publisher"] or "").upper()
    oid = (r["occurrenceID"] or "").lower()
    ref = (r["references"] or "").lower()
    if ic in ("MNHN", "P") or cc == "P" or "mnhn.fr" in oid or "mnhn.fr" in ref or "MUSÉUM NATIONAL" in pub or "MUSEUM NATIONAL" in pub:
        return "P"
    if ic in ("BR", "MEISEBG") or cc == "BR" or "botanicalcollections.be" in oid or "botanicalcollections.be" in ref or "MEISE" in pub:
        return "BR"
    if ic in ("US", "NMNH") or "nmnh.si.edu" in oid or "nmnh.si.edu" in ref or "SMITHSONIAN" in pub:
        return "US"
    return ic or cc or "OTHER"

summary = []
for row in p1_species:
    powo = row["powo_id"].strip()
    recs = matched_rows.get(powo, [])
    buckets = collections.Counter(classify_inst(r) for r in recs)
    no_coord = [r for r in recs if not r["decimalLatitude"] or not r["decimalLongitude"]]
    summary.append({
        "powo_id": powo,
        "nombre": row["nombre"],
        "familia": row["familia"],
        "estatus": row["estatus"],
        "nivel_respaldo": row["nivel_respaldo"],
        "gbif_sin_coord_csv": int(row["ejemplares_gbif_sin_coordenada"] or 0),
        "n_total": len(recs),
        "n_no_coord": len(no_coord),
        "buckets": dict(buckets),
        "has_P_BR": ("P" in buckets) or ("BR" in buckets),
        "has_US": "US" in buckets,
        "has_other": any(k not in ("P", "BR", "US") for k in buckets),
    })

with open(os.path.join(OUT_DIR, "p1_matched_occurrences.json"), "w", encoding="utf-8") as f:
    json.dump({"summary": summary, "records": matched_rows}, f, ensure_ascii=False, indent=1)

p_br_list = [s for s in summary if s["has_P_BR"]]
us_list = [s for s in summary if s["has_US"]]
other_list = [s for s in summary if s["has_other"] and not s["has_P_BR"] and not s["has_US"]]
print(f"\nP1 species with P/BR: {len(p_br_list)} (endemics: {sum(1 for s in p_br_list if 'End' in s['estatus'])})")
print(f"P1 species with US: {len(us_list)} (endemics: {sum(1 for s in us_list if 'End' in s['estatus'])})")
print(f"P1 species with OTHER only: {len(other_list)} (endemics: {sum(1 for s in other_list if 'End' in s['estatus'])})")

print("\nFirst 20 P/BR species:")
for s in p_br_list[:20]:
    print(f"  {s['nombre']} ({s['powo_id']}) [{s['estatus']}] n={s['n_total']} buckets={s['buckets']}")

print("\nFirst 20 US species:")
for s in us_list[:20]:
    print(f"  {s['nombre']} ({s['powo_id']}) [{s['estatus']}] n={s['n_total']} buckets={s['buckets']}")

print("\nFirst 20 OTHER-only species:")
for s in other_list[:20]:
    print(f"  {s['nombre']} ({s['powo_id']}) [{s['estatus']}] n={s['n_total']} buckets={s['buckets']}")
