import csv
import json
import math
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "duplicados_v2"
sys.path.insert(0, str(ROOT / "scripts"))
import leer_gbif

data = json.loads((OUT / "candidates_1195_and_raw_gbif.json").read_text(encoding="utf-8"))
candidates = data["candidates"]
raw_gbif = data["raw_gbif"]

# 1. Load missing PP records from PteridoPortal zip
need_pp = {
    gid for r in candidates
    for gid in (str(r["gbif_id_destino"]).strip(), str(r["gbif_id_fuente"]).strip())
    if gid not in raw_gbif and gid.startswith("PP")
}
print(f"Loading {len(need_pp)} PteridoPortal records...", flush=True)
KEEP_FIELDS = [
    "gbifID", "species", "scientificName", "institutionCode", "collectionCode", "catalogNumber",
    "recordedBy", "recordNumber", "eventDate", "year", "month", "day",
    "stateProvince", "locality", "decimalLatitude", "decimalLongitude",
    "coordinateUncertaintyInMeters", "elevation", "basisOfRecord",
    "identifiedBy", "dateIdentified", "establishmentMeans", "cultivationStatus",
]
pt_zip = ROOT / "data-fuentes" / "SymbOutput_2026-11-23_072818_DwC-A.zip"
for row in leer_gbif.filas_pteridoportal(pt_zip):
    gid = row.get("gbifID", "")
    if gid in need_pp:
        raw_gbif[gid] = {k: row.get(k, "") for k in KEEP_FIELDS}

still_missing = {
    gid for r in candidates
    for gid in (str(r["gbif_id_destino"]).strip(), str(r["gbif_id_fuente"]).strip())
    if gid not in raw_gbif
}
print(f"Total raw records loaded: {len(raw_gbif)} | still missing: {len(still_missing)} {list(still_missing)[:10]}")

data["raw_gbif"] = raw_gbif
(OUT / "candidates_1195_and_raw_gbif.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

# 2. Inspect calidad_gbif.json & calidad_pteridoportal.json structure and check how many source/dest records have quality flags!
for fn in ["calidad_gbif.json", "calidad_pteridoportal.json"]:
    c = json.load(open(ROOT / "data-fuentes/adicionales" / fn, encoding="utf-8"))
    print(f"\n=== {fn} ===")
    datos = c["datos"]
    for dk, dv in datos.items():
        print(f"  datos[{dk}]: type={type(dv).__name__}, len={len(dv) if hasattr(dv, '__len__') else dv}")
        if isinstance(dv, dict):
            sample_k = list(dv.keys())[:3]
            print(f"    sample keys: {[(k, dv[k]) for k in sample_k]}")
        elif isinstance(dv, list):
            print(f"    sample items: {dv[:3]}")
