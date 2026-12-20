import csv
import json
import sys
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "invasoras_v2"
(OUT / "scripts").mkdir(parents=True, exist_ok=True)
(OUT / "pdfs_abiertos").mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(ROOT / "scripts"))
import leer_gbif

# 1. Check protologos_ubicacion.csv for Meier 2006, Delascio 2010, and any invasive-related works
print("=== 1. EXISTING ENTRIES IN protologos_ubicacion.csv ===", flush=True)
proto_path = ROOT / "data-curacion" / "protologos_ubicacion.csv"
with open(proto_path, encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        c = (r.get("cita") or "").lower()
        sp = (r.get("nombre_aceptado") or "").lower()
        if any(k in c for k in ["meier", "delascio", "herrera", "luján", "lujan", "bello", "rodríguez-guia", "rodriguez-guia", "barrios", "finol", "llambí", "llambi"]) or any(k in sp for k in ["persicaria", "poa annua", "polypogon", "halophila", "crotalaria lanceolata", "asystasia", "kalanchoe", "stapelia", "azadirachta", "acacia mangium", "salsola"]):
            print(f"  {r.get('nombre_aceptado')} | est={r.get('estados')} | alt={r.get('alt_min')}-{r.get('alt_max')} | cita={r.get('cita')[:90]} | pag={r.get('pagina')}", flush=True)

# 2. Scan LOCAL GBIF zip for ALL records of our candidate absent species
TARGETS = {
    "kalanchoe × houghtonii", "kalanchoe x houghtonii", "kalanchoe houghtonii", "kalanchoe daigremontiana",
    "acacia mangium",
    "salsola kali", "salsola tragus", "kali turgida", "kali tragus",
    "vachellia nilotica", "acacia nilotica",
    "albizia procera",
    "psidium cattleianum", "psidium cattleyanum",
    "solanum nigrum",
    "typha latifolia", "typha angustifolia",
    "amaranthus retroflexus",
    "pinus patula",
}
print("\n=== 2. LOCAL GBIF ZIP RECORDS FOR ABSENT CANDIDATES ===", flush=True)
hits = {}
for row in leer_gbif.filas_zip(ROOT / "data-fuentes" / "gbif_venezuela.zip"):
    sp = (row.get("species") or "").strip().lower()
    sci = (row.get("scientificName") or "").strip().lower()
    bino = " ".join(sci.split()[:2])
    matched = None
    for t in TARGETS:
        if sp == t or bino == t or sci.startswith(t + " "):
            matched = t
            break
    if matched:
        hits.setdefault(matched, []).append({
            "gbifID": row.get("gbifID"),
            "basisOfRecord": row.get("basisOfRecord"),
            "scientificName": row.get("scientificName"),
            "species": row.get("species"),
            "institutionCode": row.get("institutionCode"),
            "collectionCode": row.get("collectionCode"),
            "catalogNumber": row.get("catalogNumber"),
            "recordedBy": row.get("recordedBy"),
            "recordNumber": row.get("recordNumber"),
            "eventDate": row.get("eventDate"),
            "year": row.get("year"),
            "stateProvince": row.get("stateProvince"),
            "locality": row.get("locality"),
            "verbatimLocality": row.get("verbatimLocality"),
            "habitat": row.get("habitat"),
            "occurrenceRemarks": row.get("occurrenceRemarks"),
            "establishmentMeans": row.get("establishmentMeans"),
            "identifiedBy": row.get("identifiedBy"),
            "dateIdentified": row.get("dateIdentified"),
            "decimalLatitude": row.get("decimalLatitude"),
            "decimalLongitude": row.get("decimalLongitude"),
        })

for k in sorted(hits):
    recs = hits[k]
    print(f"\n[{k}] -> {len(recs)} local GBIF records:", flush=True)
    for r in recs[:15]:
        print(
            f"  id={r['gbifID']} | {r['basisOfRecord']} | {r['institutionCode']} {r['catalogNumber']} | "
            f"{r['scientificName']} | {r['recordedBy']} {r['recordNumber']} ({r['eventDate'] or r['year']}) | "
            f"st={r['stateProvince']} | loc={r['locality']} | hab={r['habitat']} | rem={r['occurrenceRemarks']}",
            flush=True
        )
    if len(recs) > 15:
        print(f"  ... ({len(recs)-15} more)", flush=True)

(OUT / "local_gbif_absent_candidates.json").write_text(json.dumps(hits, ensure_ascii=False, indent=2), encoding="utf-8")
print("\nSaved local_gbif_absent_candidates.json", flush=True)
