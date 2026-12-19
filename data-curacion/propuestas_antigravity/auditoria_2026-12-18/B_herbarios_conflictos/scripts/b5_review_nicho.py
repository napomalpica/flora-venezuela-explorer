import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\auditoria_2026-12-18\B_herbarios_conflictos")
data = json.load(open(OUT / "b0_local_matched.json", encoding="utf-8"))
loc_an = json.load(open(OUT / "b2_local_analysis.json", encoding="utf-8"))

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).lower().strip()

# Print ALL 178 nicho points compactly grouped by bucket so we can review edge cases!
RE_FOREIGN = re.compile(r"\b(parque nacional do pico da neblina|serra do araca|colombia|brazil|brasil|guyana|trinidad|ecuador|peru)\b", re.I)
RE_CULT = re.compile(r"\b(cultivad[oa]|cultivated|jardin botanico|botanical garden|arboretum|vivero|ornamental|planted|parque del este)\b", re.I)
RE_VAGUE_CENTROID = re.compile(r"^(no locality information available|sierra nevada|merida|maracaibo|caracas|caracas,\s*s\.?\s*america\.?|venezuela|barinitas\.?|near barinitas\.?|near colonia tovar\.?|tovar\.?|\s*)$", re.I)

print("=== REVIEW OF ALL 61 NICHO POINTS WHERE |lbl_elev - franja| < 500m ===")
for i, (it, an) in enumerate(zip(data["nicho"], loc_an["nicho"])):
    franja, lbl = an["franja"], an["lbl_elev"]
    if lbl is not None and franja is not None and abs(lbl - franja) < 500:
        pt = it["point"]
        print(f"#{i:3d} | {an['especie']:32s} | fr={franja:4d} lbl={lbl:4d} | otros={an['otros']:9s} | cat={an['cat_alt']:9s} | {an['inst']:5s} {an['st_coord']} | {an['loc'][:85]}")

print("\n=== REVIEW OF ALL 5 FOREIGN + 1 CULTIVATED NICHO POINTS ===")
for i, (it, an) in enumerate(zip(data["nicho"], loc_an["nicho"])):
    nloc = norm(an["loc"])
    if RE_FOREIGN.search(nloc) or RE_CULT.search(nloc):
        print(f"#{i:3d} | {an['especie']:32s} | fr={an['franja']} lbl={an['lbl_elev']} | {an['inst']:5s} {an['st_coord']} | {an['loc'][:100]}")
