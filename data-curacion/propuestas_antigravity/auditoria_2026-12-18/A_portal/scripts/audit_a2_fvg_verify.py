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

# 1. Re-verify all 15 protologos_lotes_1_2 with spaces-aware filename extraction + state check
print("=== 1. PROTOLOGOS LOTES 1-2 (FULL CHECK) ===")
all_pdfs = list((ROOT / "data-fuentes" / "biblioteca_referencia").rglob("*.pdf"))
all_pdf_by_name = {p.name.lower(): p for p in all_pdfs}
EST_NAMES = {
    "AM": "amazonas", "AN": "anzoategui", "AP": "apure", "AR": "aragua", "BA": "barinas",
    "BO": "bolivar", "CA": "carabobo", "CO": "cojedes", "DA": "delta amacuro", "DF": "distrito",
    "FA": "falcon", "GU": "guarico", "LA": "lara", "ME": "merida", "MI": "miranda",
    "MO": "monagas", "NE": "nueva esparta", "PO": "portuguesa", "SU": "sucre",
    "TA": "tachira", "TR": "trujillo", "VA": "vargas", "YA": "yaracuy", "ZU": "zulia",
}
prot_ok = 0
for i, r in enumerate(samples["protologos_lotes_1_2"], 1):
    leido = r.get("leido_en", "")
    m_pdf = re.search(r"\(([^()]+\.pdf)\)", leido, re.I) or re.search(r"([^\s\(\)]+\.pdf)", leido, re.I)
    pdf_path = all_pdf_by_name.get(m_pdf.group(1).lower()) if m_pdf else None
    sp = r.get("nombre_aceptado", "")
    est = r.get("estados", "")
    if not pdf_path:
        print(f"  #{i:2d} L{r['line']} NO_PDF: {leido}")
        continue
    doc = pymupdf.open(pdf_path)
    full = "\n".join(pg.get_text() for pg in doc)
    doc.close()
    nfull = norm(full)
    ep = norm(sp.split()[-1])
    est_name = EST_NAMES.get(est, est.lower())
    ep_ok = ep in nfull
    est_ok = est_name in nfull or (est == "DF" and ("caracas" in nfull or "distrito" in nfull))
    alt_ok = True
    for a in (r.get("alt_min"), r.get("alt_max")):
        if a and str(a).strip():
            if str(a).strip() not in full.replace(",", "").replace(".", ""):
                alt_ok = False
    ok = ep_ok and est_ok and alt_ok
    if ok:
        prot_ok += 1
    print(f"  #{i:2d} L{r['line']:4d} {'OK' if ok else 'FLAG':4s} | {sp:28s} | est={est}({est_ok}) | alt={r.get('alt_min','')}-{r.get('alt_max','')}({alt_ok}) | p.{r.get('pagina',''):7s} | {pdf_path.name[:40]}")
print(f"Protologos Lotes 1-2 verified: {prot_ok}/15")

# 2. Check FVG work_ocr structure
fvg_base = ROOT / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana"
work_ocr = fvg_base / "work_ocr"
print("\n=== 2. FVG WORK_OCR FILES ===")
for p in sorted(work_ocr.rglob("*")):
    if p.is_file():
        print(" ", p.relative_to(work_ocr), p.stat().st_size)
