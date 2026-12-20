import csv
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")

all_rows = []
with open(ROOT / "data-curacion" / "conflictos_estado_gbif.csv", encoding="utf-8-sig") as f:
    lines = [ln for ln in f if not ln.startswith("#")]
    all_rows = list(csv.DictReader(lines))

decided = [r for r in all_rows if r.get("decision_aplicada") != "pendiente"]
print(f"Total rows: {len(all_rows)}, decided: {len(decided)}")

kws = [
    "Caracas del Oeste", "Mochima", "San Borja", "Sillón", "Sillon", "Erebato", "María Lionza",
    "Maigualida", "Rancho Grande", "Palmito", "Mosquito", "Moitaco", "Batatal", "Guaramacal",
    "Orchila", "Casigua", "La Tabla", "Ocamo", "Yapacana", "Guayapo", "Moriche", "Yaví",
    "Nichare", "Ualipano", "Kayama", "San Carlos del Meta", "Caparo", "Bailadores", "Granzonera",
    "Toro", "Portachuelo", "Platanal", "Quirora", "Quirorá", "Bauxiven", "Castillos de Guayana",
    "Boca del Pao", "Iguana", "Cabrial", "Yabo", "Coloradito", "Guirigay", "Jabón", "Dinira",
    "Cocuina", "Canagua", "Canaguá", "Aguaro", "Quebrada del Toro", "El Palmar", "Caricuao",
    "Caricua", "Los Caracas", "Cavacas", "Mariche", "Chuspita", "Santa Fe", "Santa Fé", "Bodega",
    "Caurimare", "Cariaco", "El Junquito", "Bucaral", "Guarico", "Guárico"
]

for kw in kws:
    hits = [r for r in decided if kw.lower() in (r.get("localidades") or "").lower() or kw.lower() in (r.get("nota_revision") or "").lower()]
    if hits:
        ex = [f"({r['lat']},{r['lon']}) {r['institucion']} decl={r['estado_declarado']} coord={r['estado_coordenada']} -> {r['decision_aplicada']} [{r['nota_revision'][:60]}]" for r in hits[:3]]
        print(f"  [{kw:18s}] ({len(hits):2d}): " + " ;; ".join(ex))
