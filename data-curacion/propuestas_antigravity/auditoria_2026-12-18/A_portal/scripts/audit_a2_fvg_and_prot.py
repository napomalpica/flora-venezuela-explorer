import json
import os
import re
import unicodedata
from pathlib import Path
import pymupdf

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"
SCRATCH = Path(r"C:\Users\napom\.gemini\antigravity\brain\a7e6010d-6dba-4361-8265-eb6cc4540ae4\scratch\a2_fvg_imgs")
SCRATCH.mkdir(parents=True, exist_ok=True)

samples = json.load(open(OUT / "a2_samples.json", encoding="utf-8"))

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).lower().strip()

print("=== 1. PROTOLOGOS LOTES 1-2 (15 sampled rows) ===")
lit_dir = ROOT / "data-fuentes" / "biblioteca_referencia" / "literatura_cientifica_ve"
pdfs = list(lit_dir.rglob("*.pdf"))
pdf_by_name = {p.name.lower(): p for p in pdfs}
# Also index all PDFs under biblioteca_referencia
all_pdfs = list((ROOT / "data-fuentes" / "biblioteca_referencia").rglob("*.pdf"))
all_pdf_by_name = {p.name.lower(): p for p in all_pdfs}

for i, r in enumerate(samples["protologos_lotes_1_2"], 1):
    sp = r.get("nombre_aceptado", "")
    leido = r.get("leido_en", "")
    m_pdf = re.search(r"([^\s\(\)]+\.pdf)", leido, re.I)
    pdf_path = None
    if m_pdf:
        pdf_path = pdf_by_name.get(m_pdf.group(1).lower()) or all_pdf_by_name.get(m_pdf.group(1).lower())
    status = "NO_PDF"
    snip = ""
    if pdf_path:
        doc = pymupdf.open(pdf_path)
        full = "\n".join(pg.get_text() for pg in doc)
        doc.close()
        nfull = norm(full)
        ep = norm(sp.split()[-1]) if sp else ""
        gen = norm(sp.split()[0]) if sp else ""
        ep_ok = ep in nfull
        gen_ok = gen in nfull
        alt_ok = True
        for a in (r.get("alt_min"), r.get("alt_max")):
            if a and str(a).strip():
                if str(a).strip() not in full.replace(",", "").replace(".", ""):
                    alt_ok = False
        status = f"PDF={pdf_path.name} gen={gen_ok} ep={ep_ok} alt={alt_ok}"
        if ep_ok:
            idx = nfull.find(ep)
            snip = nfull[max(0, idx-40):idx+110]
    print(f"  #{i:2d} L{r['line']:4d} | {sp:38s} | est={r.get('estados',''):8s} | alt={r.get('alt_min','')}-{r.get('alt_max',''):5s} | p.{r.get('pagina',''):6s} | {status}")
    if snip:
        print(f"       SNIP: {snip}")
    else:
        print(f"       LEIDO: {leido} | CITA: {r.get('cita','')[:80]}")

print("\n=== 2. FVG VOL 4 (mobot.org Clusiaceae, 15 sampled rows) ===")
for i, r in enumerate(samples["flora_guayana_vol4_1998"], 1):
    print(f"  #{i:2d} L{r['line']:4d} | {r.get('taxon_impreso',''):38s} | est={r.get('estados',''):8s} | alt={r.get('alt_min','')}-{r.get('alt_max',''):5s} | p.{r.get('pagina_pdf',''):4s} | lug={r.get('lugar','')[:50]}")

print("\n=== 3. FVG WORK_OCR & PDF PAGES ===")
fvg_base = ROOT / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana"
work_ocr = fvg_base / "work_ocr"
if work_ocr.exists():
    print("work_ocr contents:", sorted(os.listdir(work_ocr))[:30])

for vol_key, pdf_name in [
    ("flora_guayana_vol2_1995", "FVG_vol2_completo.pdf"),
    ("flora_guayana_vol3_1997", "FVG_vol3_completo.pdf"),
    ("flora_guayana_vol5_1999", "FVG_vol5_completo.pdf"),
]:
    pdf_path = fvg_base / "tomos_unidos" / pdf_name
    doc = pymupdf.open(pdf_path)
    print(f"\n--- {vol_key} ({pdf_name}: {len(doc)} PDF pages) ---")
    for i, r in enumerate(samples[vol_key], 1):
        print(f"  #{i:2d} L{r['line']:4d} | {r.get('taxon_impreso',''):38s} | est={r.get('estados',''):8s} | alt={r.get('alt_min','')}-{r.get('alt_max',''):5s} | p.{r.get('pagina_pdf',''):4s} | lug={r.get('lugar','')[:55]}")
    doc.close()
