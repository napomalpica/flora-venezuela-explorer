import json
import re
import unicodedata
from pathlib import Path
import pymupdf

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"
SCRATCH = Path(r"C:\Users\napom\.gemini\antigravity\brain\a7e6010d-6dba-4361-8265-eb6cc4540ae4\scratch\a2_fvg_imgs")
fvg_base = ROOT / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana"

def wrd_txt(p):
    return " ".join(ln.strip().split()[-1] for ln in Path(p).read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip())

# 1. Verify the 3 FVG vol 5 continuation pages
print("=== FVG VOL 5 CONTINUATION PAGES ===")
for label, rel in [
    ("Gustavia augusta p.772", "work_ocr/vol5_p616_804/pages/0114.wrd"),
    ("Canavalia rosea p.269", "work_ocr/vol5_p001_448/pages/0203.wrd"),
    ("Croton hirtus p.119", "work_ocr/vol5_p001_448/pages/0096.wrd"),
]:
    p = fvg_base / rel
    if not p.exists():
        # try cols_L / cols_R
        for sub in ("cols_L", "cols_R"):
            alt = fvg_base / rel.replace("pages", sub)
            if alt.exists():
                print(label, sub, "->", wrd_txt(alt)[:400])
    else:
        print(label, "->", wrd_txt(p)[:500])

# 2. Check Egletes florida records in gbif_venezuela.zip and municipios_especies.py
import sys
sys.path.insert(0, str(ROOT / "scripts"))
import leer_gbif
print("\n=== EGLETES FLORIDA GBIF RECORDS IN SUCRE / ARISMENDI ===")
for row in leer_gbif.filas_zip(ROOT / "data-fuentes" / "gbif_venezuela.zip"):
    if "Egletes" in (row.get("species") or "") and "florida" in (row.get("species") or ""):
        st = row.get("stateProvince") or ""
        loc = row.get("locality") or ""
        lat = row.get("decimalLatitude") or ""
        lon = row.get("decimalLongitude") or ""
        if "sucre" in st.lower() or "galdonas" in loc.lower() or (lat and float(lat) > 10.5 and lon and float(lon) > -63.5):
            print("  GBIF:", row.get("gbifID"), "|", row.get("institutionCode"), "|", st, "|", lat, lon, "|", loc[:90])

# 3. Render sample pages from FVG_vol2_completo.pdf and FVG_vol3_completo.pdf to find page map
# First check if there are metadata/mapping scripts in herramientas_fvg / herramientas_vol2
for sub in ("herramientas_fvg", "herramientas_vol2"):
    d = fvg_base / sub
    if d.exists():
        print(f"\n{sub}:", [p.name for p in sorted(d.iterdir())[:20]])
