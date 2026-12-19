import json
import re
from pathlib import Path
import pymupdf

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
SCRATCH = Path(r"C:\Users\napom\.gemini\antigravity\brain\a7e6010d-6dba-4361-8265-eb6cc4540ae4\scratch\a2_fvg_imgs")
fvg_base = ROOT / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana"

# 1. Check which script builds municipios_especies.json
for py in sorted((ROOT / "scripts").glob("*.py")):
    txt = py.read_text(encoding="utf-8", errors="ignore")
    if "municipios_especies" in txt:
        print(f"=== Script referencing municipios_especies: {py.name} ===")
        for ln_no, ln in enumerate(txt.splitlines(), 1):
            if any(k in ln for k in ("Ge", "conflictos", "excluir", "fuera", "stateProvince", "estado", "muni")):
                if ln_no <= 300:
                    pass
        # print lines around 'Ge'
        lines = txt.splitlines()
        for i, ln in enumerate(lines):
            if "'Ge'" in ln or '"Ge"' in ln or "Ge" in re.findall(r"['\"]([A-Za-z]+)['\"]", ln):
                lo, hi = max(0, i-8), min(len(lines), i+10)
                print(f"  -- around L{i+1} --")
                for j in range(lo, hi):
                    print(f"  L{j+1:3d}: {lines[j]}")

# 2. Check FVG vol3 p.532 in work_ocr (Cordia collococca / Cordia dentata)
for wrd in sorted((fvg_base / "work_ocr" / "vol3_p273_750").rglob("pages/*.wrd")):
    txt = " ".join(ln.strip().split()[-1] for ln in wrd.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip())
    if "collococca" in txt.lower() or "cordia dentata" in txt.lower():
        print("\nVol3 Cordia hit:", wrd.name, "->", txt[:500])

# 3. Check FVG vol3 sea level regex (without "near")
re_sl = re.compile(r"(?:near\s+)?sea\s+level\s+to\s+(\d+)\s*(?:\([–—-]\s*(\d+)\))?\s*m", re.I)
v3_sl = 0
v3_ex = []
for wrd in sorted((fvg_base / "work_ocr" / "vol3_p273_750").rglob("pages/*.wrd")):
    txt = " ".join(ln.strip().split()[-1] for ln in wrd.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip())
    for m in re_sl.finditer(txt):
        v3_sl += 1
        if len(v3_ex) < 8:
            v3_ex.append((wrd.name, m.group(0), txt[max(0, m.start()-40):m.end()+60]))
print(f"\nVol3 OCR '(near) sea level to X m' hits: {v3_sl}")
for x in v3_ex:
    print(" ", x)

# 4. Also check herramientas_vol2/clusiaceae_ent.csv and bignoniaceae_ent.csv (the source extracts for vol4 & vol3 online)
hv2 = fvg_base / "herramientas_vol2"
for fn in ("clusiaceae_ent.csv", "bignoniaceae_ent.csv"):
    p = hv2 / fn
    if p.exists():
        lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
        print(f"\n{fn}: {len(lines)} lines | header: {lines[0][:120]}")
        for ln in lines[1:4]:
            print("  ", ln[:140])

# 5. Render 4 pages from FVG_vol2_completo.pdf (pdf indices 10, 100, 200, 300) to inspect printed page numbers
d2 = pymupdf.open(fvg_base / "tomos_unidos" / "FVG_vol2_completo.pdf")
for idx in (15, 25, 100, 200):
    d2[idx].get_pixmap(dpi=100).save(str(SCRATCH / f"fvg2_idx{idx}.png"))
d2.close()
d3 = pymupdf.open(fvg_base / "tomos_unidos" / "FVG_vol3_completo.pdf")
for idx in (100, 130, 160):
    d3[idx].get_pixmap(dpi=100).save(str(SCRATCH / f"fvg3_idx{idx}.png"))
d3.close()
print("\nRendered vol2/vol3 probe pages.")
