import csv
import json
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "tipos_nivel2"

tipos17 = json.loads((OUT / "tipos_17_local_gbif.json").read_text(encoding="utf-8"))["tipos17"]
powo_ids = {r["powo_id"]: r["especie"] for r in tipos17}
names = {r["especie"] for r in tipos17}

# Check protologos_ubicacion.csv
with open(ROOT / "data-curacion" / "protologos_ubicacion.csv", encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        if r.get("powo_id") in powo_ids or r.get("nombre_aceptado") in names:
            print("IN protologos_ubicacion.csv:", r)

# Check respaldo.json wherever it lives
for p in [ROOT / "docs" / "data" / "respaldo.json", ROOT / "data-fuentes" / "adicionales" / "respaldo.json", ROOT / "data-curacion" / "respaldo.json"]:
    if p.exists():
        resp = json.loads(p.read_text(encoding="utf-8"))
        print("Found respaldo at:", p)
        if isinstance(resp, dict):
            sub = resp.get("especies", resp)
            for pid, sp in powo_ids.items():
                if pid in sub:
                    print(f"  respaldo[{pid}] ({sp}):", sub[pid])
        break

# Check flora.json
flora = json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))
items = flora if isinstance(flora, list) else flora.get("especies", flora.get("flora", []))
if isinstance(items, dict):
    for pid, sp in powo_ids.items():
        if pid in items:
            print(f"  flora[{pid}] ({sp}):", {k: items[pid].get(k) for k in ("nombre", "estados", "respaldo", "fuentes", "n_gbif") if k in items[pid]})
elif isinstance(items, list):
    for it in items:
        pid = it.get("powo_id") or it.get("id")
        if pid in powo_ids:
            print(f"  flora[{pid}] ({powo_ids[pid]}):", {k: it.get(k) for k in ("nombre", "nombre_aceptado", "estados", "respaldo", "nivel", "fuentes") if k in it})
