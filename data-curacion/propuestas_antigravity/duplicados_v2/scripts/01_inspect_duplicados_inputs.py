import csv
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "duplicados_v2"
(OUT / "scripts").mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))
import leer_gbif

DUP_IN = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "D_localidades" / "duplicados.csv"
dups = list(csv.DictReader(open(DUP_IN, encoding="utf-8-sig")))
print(f"Loaded {len(dups)} rows from D_localidades/duplicados.csv")
print("Columns:", list(dups[0].keys()))
print("Sample row:", dups[0])

# Inspect ocurrencias_gps.json structure
gps = json.load(open(ROOT / "docs/data/ocurrencias_gps.json", encoding="utf-8"))
print("ocurrencias_gps.json type/keys:", type(gps), list(gps.keys()) if isinstance(gps, dict) else len(gps))
if isinstance(gps, dict):
    for k in list(gps.keys())[:5]:
        v = gps[k]
        print("  key:", k, "type:", type(v), "len/sample:", len(v) if hasattr(v, "__len__") else v, v[:2] if isinstance(v, list) else (list(v.items())[:2] if isinstance(v, dict) else ""))

# Inspect quality CSVs headers
for fn in ["coordenadas_erroneas_gbif.csv", "coordenadas_relleno.csv", "conflictos_estado_gbif.csv"]:
    p = ROOT / "data-curacion" / fn
    with open(p, encoding="utf-8-sig") as f:
        lines = [l for l in f if not l.startswith("#")]
    r = list(csv.DictReader(lines))
    print(f"{fn}: {len(r)} rows, cols={list(r[0].keys()) if r else []}")
    if r:
        print("  sample:", r[0])
