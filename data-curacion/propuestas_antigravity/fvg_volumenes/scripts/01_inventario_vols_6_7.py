"""
01_inventario_vols_6_7.py
Construye el inventario completo de los 6 escaneos de FVG vols. 6 y 7:
  - FVG_t6_parte01_p219.pdf, FVG_t6_parte02_p432.pdf, FVG_t6_parte03_p628.pdf, FVG_t6_parte04_p776.pdf
  - FVG_t7_parte01_p333.pdf, FVG_t7_parte02_p454.pdf
Extrae solo las bandas superior (14%) e inferior (12%) en work_ocr/inventario_6_7/ (fuera de data-curacion/)
y ejecuta herramientas_fvg/ocr_batch.ps1 para obtener:
  - Relacion exacta pagina del PDF (1-based) <-> pagina impresa
  - Cabeceras (familias, generos, portada/apendice)
  - Saltos de pagina y deteccion de saltos que pueden llevar texto (incl. Vol. 6 pp. 433-467 y 629-640)
Guarda metadatos en data-curacion/propuestas_antigravity/fvg_volumenes/inventario_vols_6_7.csv
y cache en work_ocr/inventario_6_7/inventario_raw.json.
"""
import collections
import csv
import io
import json
import os
import pathlib
import re
import subprocess
import sys

import pymupdf
from PIL import Image, ImageOps

BASE = pathlib.Path(r"C:\proyectos\portal_web_flora_venezuela")
FVG_DIR = BASE / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana"
WORK_INV = FVG_DIR / "work_ocr" / "inventario_6_7"
STRIPS_DIR = WORK_INV / "strips"
STRIPS_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR = BASE / "data-curacion" / "propuestas_antigravity" / "fvg_volumenes"
OUT_DIR.mkdir(parents=True, exist_ok=True)

PDFS = [
    (6, "FVG_t6_parte01_p219.pdf", 1, 219),
    (6, "FVG_t6_parte02_p432.pdf", 220, 432),
    (6, "FVG_t6_parte03_p628.pdf", 468, 628),
    (6, "FVG_t6_parte04_p776.pdf", 641, 776),
    (7, "FVG_t7_parte01_p333.pdf", 200, 333),
    (7, "FVG_t7_parte02_p454.pdf", 334, 445),
]

# 1. Extract lightweight header+footer composite strip per PDF page
page_manifest = []
for vol, fn, exp_lo, exp_hi in PDFS:
    pdf_p = FVG_DIR / fn
    with pymupdf.open(pdf_p) as doc:
        n_pages = len(doc)
        print(f"{fn}: {n_pages} imagenes (esperado pp. {exp_lo}-{exp_hi})", flush=True)
        for idx in range(n_pages):
            key = f"v{vol}_{fn.split('_')[2]}_{idx+1:04d}"
            out_jpg = STRIPS_DIR / f"{key}.jpg"
            page_manifest.append((vol, fn, idx + 1, exp_lo, exp_hi, key, out_jpg))
            if out_jpg.exists():
                continue
            p = doc[idx]
            imgs = p.get_images(full=True)
            if imgs:
                base = doc.extract_image(imgs[0][0])
                im = Image.open(io.BytesIO(base["image"])).convert("L")
                if p.rotation:
                    im = im.rotate(-p.rotation, expand=True, fillcolor=255)
            else:
                pix = p.get_pixmap(dpi=150)
                im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples).convert("L")
            W, H = im.size
            top = im.crop((0, 0, W, int(H * 0.16)))
            bot = im.crop((0, int(H * 0.86), W, H))
            comp = Image.new("L", (W, top.height + bot.height + 20), 255)
            comp.paste(top, (0, 0))
            comp.paste(bot, (0, top.height + 20))
            comp = ImageOps.autocontrast(comp, cutoff=(0.5, 1.5))
            # Scale down moderately if huge so WinRT OCR is super fast
            if W > 1400:
                scale = 1400.0 / W
                comp = comp.resize((1400, int(comp.height * scale)), Image.BICUBIC)
            comp.save(out_jpg, quality=85)

print(f"Total tiras generadas/listas: {len(page_manifest)}. Ejecutando WinRT OCR...", flush=True)
ps1 = FVG_DIR / "herramientas_fvg" / "ocr_batch.ps1"
subprocess.run(
    ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1), "-Dir", str(STRIPS_DIR), "-Lang", "en-US", "-Ext", "wrd"],
    check=True,
)

# 2. Parse header & footer OCR words for every page
def read_wrd(wrd_path):
    if not wrd_path.exists():
        return [], []
    lines = collections.defaultdict(list)
    for row in wrd_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = row.split("\t")
        if len(parts) < 6:
            continue
        lno, x0, y0, x1, y1, txt = int(parts[0]), float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4]), parts[5]
        lines[lno].append((x0, y0, x1, y1, txt))
    # Separate top half vs bottom half by y coordinate
    all_y = [w[1] for ws in lines.values() for w in ws]
    if not all_y:
        return [], []
    mid_y = (min(all_y) + max(all_y)) / 2.0
    # Better: use image height if needed, or detect jump > 100px
    top_lines, bot_lines = [], []
    for lno, ws in sorted(lines.items()):
        ws.sort(key=lambda w: w[0])
        ym = sum(w[1] for w in ws) / len(ws)
        s = " ".join(w[4] for w in ws)
        if ym < 260:
            top_lines.append((ym, s))
        else:
            bot_lines.append((ym, s))
    return [s for _, s in sorted(top_lines)], [s for _, s in sorted(bot_lines)]

def extract_pnum(top_lines, bot_lines, exp_lo, exp_hi):
    # Look for integer in [exp_lo-5, exp_hi+5] in first top line or last bottom line
    cands = []
    for src, lst in (("top", top_lines[:2]), ("bot", bot_lines[-2:])):
        for line in lst:
            for m in re.finditer(r"\b(\d{1,3})\b", line):
                val = int(m.group(1))
                if exp_lo - 2 <= val <= exp_hi + 2:
                    cands.append((0 if src == "top" else 1, val, line))
    if not cands:
        return None
    cands.sort(key=lambda x: x[0])
    return cands[0][1]

def extract_header_label(top_lines):
    for line in top_lines[:3]:
        s = re.sub(r"^\d+\s+", "", line).strip()
        s = re.sub(r"\s+\d+$", "", s).strip()
        if len(s) >= 4 and not s.isdigit():
            return s[:80]
    return ""

inv_by_file = collections.defaultdict(list)
for vol, fn, pdf_idx, exp_lo, exp_hi, key, out_jpg in page_manifest:
    wrd = out_jpg.with_suffix(".wrd")
    tl, bl = read_wrd(wrd)
    pnum = extract_pnum(tl, bl, exp_lo, exp_hi)
    hdr = extract_header_label(tl)
    has_fig = bool(re.search(r"\bFig\.?\s*\d+", " ".join(tl + bl), re.I))
    is_portada = bool(re.search(r"(flora of the venezuelan guayana|missouri botanical garden|volume\s+[67]|isbn|copyright)", " ".join(tl + bl), re.I))
    inv_by_file[(vol, fn)].append({
        "vol": vol,
        "archivo": fn,
        "pdf_pag": pdf_idx,
        "pag_impresa_raw": pnum,
        "cabecera": hdr,
        "top": " | ".join(tl[:2])[:120],
        "bot": " | ".join(bl[-2:])[:120],
        "has_fig": has_fig,
        "is_portada": is_portada,
    })

# Interpolate / validate monotonic printed page numbers per file
all_rows = []
summary_files = []
for (vol, fn), pages in inv_by_file.items():
    # Clean obvious outliers where pnum jumps backwards or way ahead
    vals = [p["pag_impresa_raw"] for p in pages]
    # Keep strictly increasing anchor points using longest increasing subsequence or local consistency
    clean = list(vals)
    for i in range(len(clean)):
        v = clean[i]
        if v is None:
            continue
        prev_v = next((clean[j] for j in range(i - 1, -1, -1) if clean[j] is not None), None)
        next_v = next((clean[j] for j in range(i + 1, len(clean)) if clean[j] is not None), None)
        if prev_v is not None and v <= prev_v:
            # Check if next agrees with prev or with v
            if next_v is not None and next_v > prev_v and next_v <= v:
                clean[i] = None
            elif next_v is not None and v < prev_v and next_v > prev_v:
                clean[i] = None
        if prev_v is not None and next_v is not None and v > next_v and next_v > prev_v:
            clean[i] = None
    # Fill single-page gaps when prev and next differ by exact PDF distance
    for i in range(len(clean)):
        if clean[i] is None:
            j0 = next((j for j in range(i - 1, -1, -1) if clean[j] is not None), None)
            j1 = next((j for j in range(i + 1, len(clean)) if clean[j] is not None), None)
            if j0 is not None and j1 is not None and (clean[j1] - clean[j0]) == (j1 - j0):
                clean[i] = clean[j0] + (i - j0)
    for p, cv in zip(pages, clean):
        p["pag_impresa"] = cv
        all_rows.append(p)

    valid_p = [(p["pdf_pag"], p["pag_impresa"], p["cabecera"], p["has_fig"]) for p in pages if p["pag_impresa"] is not None]
    gaps = []
    for (pi1, pr1, h1, f1), (pi2, pr2, h2, f2) in zip(valid_p, valid_p[1:]):
        if pr2 - pr1 > 1:
            gaps.append({
                "pdf_antes": pi1, "pag_antes": pr1, "cab_antes": h1, "fig_antes": f1,
                "pdf_despues": pi2, "pag_despues": pr2, "cab_despues": h2, "fig_despues": f2,
                "faltan": f"{pr1+1}" if pr2 - pr1 == 2 else f"{pr1+1}-{pr2-1}",
                "n_faltan": pr2 - pr1 - 1,
            })
    fams = []
    for p in pages:
        c = p["cabecera"]
        for m in re.finditer(r"\b([A-Z][a-z]+aceae|Orchidaceae|Appendix|Index)\b", c):
            fm = m.group(1)
            if not fams or fams[-1] != fm:
                if fm not in fams:
                    fams.append(fm)
    summary_files.append({
        "vol": vol,
        "archivo": fn,
        "n_imagenes": len(pages),
        "primera_pag": valid_p[0][1] if valid_p else None,
        "ultima_pag": valid_p[-1][1] if valid_p else None,
        "sin_num": sum(1 for p in pages if p["pag_impresa"] is None),
        "portada_detectada": any(p["is_portada"] for p in pages[:3]),
        "familias": fams,
        "n_saltos": len(gaps),
        "saltos": gaps,
    })

with open(WORK_INV / "inventario_raw.json", "w", encoding="utf-8") as f:
    json.dump({"summary": summary_files, "pages": all_rows}, f, ensure_ascii=False, indent=1)

# Write clean page-level mapping CSV to fvg_volumenes/inventario_vols_6_7.csv
with open(OUT_DIR / "inventario_vols_6_7.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["vol", "archivo", "pagina_pdf", "pagina_impresa", "cabecera", "tiene_fig", "es_portada"])
    for r in all_rows:
        w.writerow([r["vol"], r["archivo"], r["pdf_pag"], r["pag_impresa"] or "", r["cabecera"], "si" if r["has_fig"] else "no", "si" if r["is_portada"] else "no"])

print("\n=== RESUMEN INVENTARIO VOLS. 6 Y 7 ===")
for s in summary_files:
    print(f"Vol {s['vol']} | {s['archivo']} | imgs={s['n_imagenes']} | pp. {s['primera_pag']}-{s['ultima_pag']} | sin_num={s['sin_num']} | portada={s['portada_detectada']} | fams={s['familias']}")
    big_gaps = [g for g in s["saltos"] if g["n_faltan"] >= 3]
    print(f"  saltos totales: {s['n_saltos']} | saltos >=3 pags: {[(g['faltan'], g['cab_antes'][:25], '->', g['cab_despues'][:25]) for g in big_gaps]}")
