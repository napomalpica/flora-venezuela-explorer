import json
import re
from pathlib import Path
import pymupdf

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"
SCRATCH = Path(r"C:\Users\napom\.gemini\antigravity\brain\a7e6010d-6dba-4361-8265-eb6cc4540ae4\scratch\a2_fvg_imgs")
SCRATCH.mkdir(parents=True, exist_ok=True)

# 1. Check evidencia.json for Avicennia germinans (22) & Egletes florida (2398)
ev = json.load(open(ROOT / "docs" / "explorador" / "data" / "evidencia.json", encoding="utf-8"))["species"]
muni_sp = json.load(open(ROOT / "docs" / "explorador" / "data" / "municipios_especies.json", encoding="utf-8"))
print("ev[22] (Avicennia germinans):", ev.get("22"))
print("ev[2398] (Egletes florida):", ev.get("2398"))
print("muni[2398] (Egletes florida):", muni_sp["species"].get("2398"))
# Recount true mismatches checking reg/pro/etc properly
muni_to_est = {str(k): (v.get("e") if isinstance(v, dict) else v[1]) for k, v in muni_sp["municipios"].items()}
true_mismatches = []
for sp_id, mdict in muni_sp["species"].items():
    e = ev.get(str(sp_id), {})
    ev_states = set()
    # Recursively grab all 2-letter uppercase state codes in e
    def walk(obj):
        if isinstance(obj, str) and len(obj) == 2 and obj.isupper():
            ev_states.add(obj)
        elif isinstance(obj, list):
            for x in obj: walk(x)
        elif isinstance(obj, dict):
            for k, v in obj.items():
                if isinstance(k, str) and len(k) == 2 and k.isupper():
                    ev_states.add(k)
                walk(v)
    walk(e)
    for mcod, mval in mdict.items():
        est = muni_to_est.get(str(mcod))
        if est and est not in ev_states:
            true_mismatches.append((sp_id, mcod, est, mval, sorted(ev_states)))
print(f"TRUE muni-without-state mismatches (recursive walk): {len(true_mismatches)}")
for x in true_mismatches[:20]:
    print("  TRUE_MISMATCH:", x)

# 2. Check Rangel 2021 & 2024 full page 1 text (including headers/footers) and render p1
for pdf_name in ("Rangel_2021_El_Caimital_Barinas.pdf", "Rangel_2024_San_Eusebio.pdf"):
    h = next((ROOT / "data-fuentes").rglob(pdf_name))
    doc = pymupdf.open(h)
    pg = doc[0]
    print(f"\n=== {pdf_name} page 1 ALL text ===")
    print(pg.get_text("text"))
    pg.get_pixmap(dpi=130).save(str(SCRATCH / f"{pdf_name[:-4]}_p1.png"))
    doc.close()

# 3. Check FVG vol 5 the 3 CHECK rows: render exact pages from work_ocr / PDF
fvg_ocr = json.load(open(OUT / "a2_fvg_ocr_results.json", encoding="utf-8"))
print("\n=== FVG VOL 5 CHECK ROWS ===")
for item in fvg_ocr["flora_guayana_vol5_1999"]:
    if item["status"] != "OK":
        print(" ", item["row"]["taxon_impreso"], "p.", item["row"]["pagina_pdf"], item["row"]["estados"], item["row"]["alt_min"], item["row"]["alt_max"], item["row"]["lugar"], "->", item.get("jpg"))

# 4. Find PDF page offset for FVG_vol2_completo.pdf and FVG_vol3_completo.pdf by checking PDF page counts
fvg_base = ROOT / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana" / "tomos_unidos"
for name in ("FVG_vol2_completo.pdf", "FVG_vol3_completo.pdf", "FVG_vol5_completo.pdf"):
    doc = pymupdf.open(fvg_base / name)
    print(f"{name}: {len(doc)} pages")
    # Save first content pages to check page numbering (e.g. pdf pages 1, 10, 20, 50)
    doc.close()
