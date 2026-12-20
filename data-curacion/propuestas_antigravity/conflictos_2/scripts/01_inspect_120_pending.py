import csv
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
rows = []
with open(ROOT / "data-curacion" / "conflictos_estado_gbif.csv", encoding="utf-8-sig") as f:
    lines = [ln for ln in f if not ln.startswith("#")]
for r in csv.DictReader(lines):
    if (r.get("decision_aplicada") or "").strip() == "pendiente":
        rows.append(r)

print(f"Total pending groups: {len(rows)}")
print("Total records in pending groups:", sum(int(r["registros"]) for r in rows))
print("By institution:", Counter(r["institucion"] for r in rows).most_common(15))
print("By estado_declarado:", Counter(r["estado_declarado"] for r in rows).most_common(15))
print("By pistas:", Counter(r["pistas"] for r in rows).most_common(10))
print("\nFirst 10 pending:")
for i, r in enumerate(rows[:10], 1):
    print(f"  {i:3d}. ({r['lat']},{r['lon']}) {r['institucion']} decl={r['estado_declarado']} coord={r['estado_coordenada']} dist={r['distancia_km']} n={r['registros']} | {r['localidades'][:100]}")
