"""
03_muestra_visual_40.py
Selecciona al azar (semilla fija 20261224) 40 taxones distintos de
vol7_orchidaceae_p334_445/flora_guayana_vol7_2003.csv y lista sus filas completas
junto con las imágenes JPG reales en work_ocr/vol7_p334_445/pages/ para auditoría visual.
"""
import collections, csv, pathlib, random, re

BASE = pathlib.Path(r"C:\proyectos\portal_web_flora_venezuela")
LOTE = BASE / "data-curacion" / "propuestas_antigravity" / "fvg_volumenes" / "vol7_orchidaceae_p334_445"
PREP = BASE / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana" / "preparado_claude"

md = (PREP / "FVG_vol7_p334_445_texto_limpio.md").read_text(encoding="utf-8")
p2img = {int(a): b for a, b in re.findall(r"^## \[p\. (\d+) \| img (\d{4})", md, re.M)}

rows = list(csv.DictReader(open(LOTE / "flora_guayana_vol7_2003.csv", encoding="utf-8-sig")))
by_sp = collections.defaultdict(list)
for r in rows:
    by_sp[r["taxon_impreso"]].append(r)

all_sp = sorted(by_sp.keys())
rng = random.Random(20261224)
sample = sorted(rng.sample(all_sp, 40), key=lambda s: (int(by_sp[s][0]["pagina_pdf"]), s))

pages_needed = set()
print(f"Muestra aleatoria Lote 2 (seed=20261224): {len(sample)} especies de {len(all_sp)}")
for idx, sp in enumerate(sample, 1):
    rs = by_sp[sp]
    p = int(rs[0]["pagina_pdf"])
    img = p2img.get(p, "????")
    pages_needed.add((p, img))
    alt = f"{rs[0]['alt_min']}-{rs[0]['alt_max']}" if rs[0]["alt_min"] else "(sin alt)"
    locs = ", ".join(f"{r['estados']}:{r['lugar'] or '(estado)'}" for r in rs)
    print(f"{idx:2d}. [p.{p} -> {img}.jpg] {sp} | alt={alt} | {locs}")

print(f"\nPaginas JPG unicas a abrir ({len(pages_needed)}):")
for p, img in sorted(pages_needed):
    print(f"  p.{p} -> {img}.jpg")
