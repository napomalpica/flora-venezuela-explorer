"""
04_compilar_borrador_completo.py
Revisa las 50 familias/géneros de FVG Vol. 7 pp. 230-333 cruzando:
  - FVG_vol7_p200_333_fichas.jsonl (con reparaciones RapidOCR ya aplicadas)
  - FVG_vol7_p200_333_texto_limpio.md (para todas las especies que preparar_fvg.py omitió)
Imprime la lista COMPLETA de todas las especies del Lote 1 agrupadas por género (1..50),
mostrando página, imagen JPG, altitud detectada, estados/lugares y cualquier hueco que debamos
leer directamente en la imagen JPG.
"""
import collections
import json
import pathlib
import re

BASE = pathlib.Path(r"C:\proyectos\portal_web_flora_venezuela")
FVG = BASE / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana"
PREP = FVG / "preparado_claude"
WORK = FVG / "work_ocr" / "vol7_p200_333"

fichas = [json.loads(l) for l in (PREP / "FVG_vol7_p200_333_fichas.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
md = (PREP / "FVG_vol7_p200_333_texto_limpio.md").read_text(encoding="utf-8")

# Map printed page -> img index (e.g. 234 -> "0034")
page_to_img = {}
for m in re.finditer(r"^##\s+\[p\.\s+(\d+)\s*\|\s*img\s+(\d{4})\b", md, flags=re.M):
    page_to_img[int(m.group(1))] = m.group(2)

# Index fichas by (genus, epithet) from p. 230..333
f_by_sp = {}
for fi, f in enumerate(fichas):
    p = f.get("page") or 0
    if p < 229:
        continue
    key = (f["genus"].lower(), f["epithet"].lower().replace("×", ""), (f.get("infra") or "").lower())
    f_by_sp[key] = f

print(f"Fichas en jsonl (>= p.229): {len(f_by_sp)} | Páginas mapeadas a JPG: {len(page_to_img)}")

# Also check which fichas in jsonl have missing altitude or missing dist or unresolved places
missing_alt_pages = collections.defaultdict(list)
for f in fichas:
    p = f.get("page") or 0
    if p < 229:
        continue
    sp = f"{f['genus']} {f['epithet']} {f.get('infra','')}".strip()
    if not f.get("alt_min") or not f.get("states_places") or f.get("flags"):
        missing_alt_pages[p].append((sp, f.get("alt_raw", ""), f.get("flags", []), f.get("unresolved_places", [])))

print("\nPáginas con alguna bandera/altitud faltante en jsonl:")
for p in sorted(missing_alt_pages):
    img = page_to_img.get(p, "????")
    print(f"  p.{p} (img {img}.jpg): {len(missing_alt_pages[p])} fichas -> {[x[0] for x in missing_alt_pages[p]]}")

# Print exact list of ALL pages with missing altitude in texto_limpio (pattern ", m;" or "– m;" or "to m;")
blocks = re.split(r"^##\s+\[p\.\s+(\d+)\s*\|\s*img\s+(\d{4})[^\]]*\]\s*$", md, flags=re.M)
alt_gap_pages = []
for i in range(1, len(blocks), 3):
    p, img, txt = int(blocks[i]), blocks[i + 1], blocks[i + 2]
    if p < 230:
        continue
    hits = re.findall(r"[^\n]{0,35}(?:,\s*m;|–\s*m;|\bto\s+m;|\d+-\s*m;|\bforests,\s*m\b|\bsavannas\s+m\b|\b00–\d+\s*m)", txt)
    if hits:
        alt_gap_pages.append((p, img, len(hits), [h.strip()[:50] for h in hits[:3]]))

print(f"\nPáginas donde WinRT recortó un número de altitud ({len(alt_gap_pages)}):")
for p, img, cnt, ex in alt_gap_pages:
    print(f"  p.{p} (img {img}.jpg): {cnt} casos -> {ex}")
