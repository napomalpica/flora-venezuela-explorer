# -*- coding: utf-8 -*-
"""
Auditoría Fase A2 (FVG vols. 2, 3, 4 y 5 + protólogos lotes 1 y 2):
Localiza cada una de las 15 filas muestreadas de FVG vol. 2, vol. 3 y vol. 5 en sus PDFs
completos (FVG_vol2/3/5_completo.pdf), coteja texto/altitud/estado/lugar y renderiza
imágenes PNG de páginas escaneadas para verificación visual.
"""
import json, re, pymupdf
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"
FVG = ROOT / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana" / "tomos_unidos"
SCRATCH_IMG = Path(r"C:\Users\napom\.gemini\antigravity\brain\a7e6010d-6dba-4361-8265-eb6cc4540ae4\scratch\a2_fvg_imgs")
SCRATCH_IMG.mkdir(parents=True, exist_ok=True)

samples = json.loads((OUT / "a2_samples.json").read_text(encoding="utf-8"))

VOL_PDFS = [
    ("flora_guayana_vol2_1995", FVG / "FVG_vol2_completo.pdf"),
    ("flora_guayana_vol3_1997", FVG / "FVG_vol3_completo.pdf"),
    ("flora_guayana_vol5_1999", FVG / "FVG_vol5_completo.pdf"),
]

# Helper: find PDF page corresponding to printed page number in a scanned FVG PDF
# Notice FVG PDFs might be 2-up spreads OR 1-up pages! Let's inspect first 5 pages and page count!
report = {}

for oid, pdfp in VOL_PDFS:
    doc = pymupdf.open(pdfp)
    w0, h0 = doc[min(10, len(doc)-1)].rect.width, doc[min(10, len(doc)-1)].rect.height
    has_text_sample = sum(1 for i in range(0, min(50, len(doc)), 5) if len(doc[i].get_text("text").strip()) > 50)
    print(f"\n=== {oid} ({pdfp.name}, {len(doc)} pp., {w0:.0f}x{h0:.0f}, text_sample={has_text_sample}/10) ===")

    # Build printed-page -> pdf_page index if text layer exists
    # Actually let's check if FVG_volX_completo.pdf has text layer or is scan-only!
    rows = samples[oid]
    vol_res = []
    for idx, r in enumerate(rows, 1):
        pg_raw = str(r.get("pagina_pdf") or "").strip()
        tax = r["taxon_impreso"].strip()
        st = r.get("estados", "")
        lug = r.get("lugar", "")
        alt = f"{r.get('alt_min','')}-{r.get('alt_max','')}"
        nota = r.get("nota", "")
        print(f"  [{idx:2d}] L{r['line']} p.{pg_raw:5s} | {tax:38s} | {st:5s} | lug={lug:25s} | alt={alt:10s} | {nota[:55]}")
        vol_res.append({"idx": idx, "line": r["line"], "pagina": pg_raw, "taxon": tax, "estados": st, "lugar": lug, "alt": alt, "nota": nota})
    doc.close()
    report[oid] = {"pdf_pages": len(pymupdf.open(pdfp)), "has_text_sample": has_text_sample, "rows": vol_res}

print("\n=== flora_guayana_vol4_1998 (online Clusiaceae, 15 sampled) ===")
for idx, r in enumerate(samples["flora_guayana_vol4_1998"], 1):
    print(f"  [{idx:2d}] L{r['line']} p.{r.get('pagina_pdf',''):5s} | {r['taxon_impreso']:38s} | {r.get('estados',''):5s} | lug={r.get('lugar',''):25s} | alt={r.get('alt_min','')}-{r.get('alt_max','')}")

print("\n=== protologos_lotes_1_2 (15 sampled) ===")
for idx, r in enumerate(samples["protologos_lotes_1_2"], 1):
    print(f"  [{idx:2d}] L{r['line']} | {r['nombre_aceptado']:30s} | {r['estados']:4s} | p.{r['pagina']:7s} | alt={r['alt_min']}-{r['alt_max']} | {r['cita'][:50]}")
