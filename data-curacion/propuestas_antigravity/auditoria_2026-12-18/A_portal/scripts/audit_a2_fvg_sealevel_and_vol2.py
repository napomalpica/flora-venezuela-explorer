import csv
import json
import re
from pathlib import Path
import pymupdf

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"
SCRATCH = Path(r"C:\Users\napom\.gemini\antigravity\brain\a7e6010d-6dba-4361-8265-eb6cc4540ae4\scratch\a2_fvg_imgs")

def read_cur_csv(p):
    lines = [ln for ln in open(p, encoding="utf-8") if not ln.lstrip().startswith("#") and ln.strip()]
    return list(csv.DictReader(lines))

# 1. Check all 4 FVG CSVs for DA alt_min >= 100 and alt_min == alt_max patterns
trans_dir = ROOT / "data-curacion" / "transcripciones"
fvg_stats = {}
for fn in ["flora_guayana_vol2_1995.csv", "flora_guayana_vol3_1997.csv", "flora_guayana_vol4_1998.csv", "flora_guayana_vol5_1999.csv"]:
    p = trans_dir / fn
    rows = read_cur_csv(p)
    eq_rows = [(i+2, r["taxon_impreso"], r["pagina_pdf"], r["estados"], r["alt_min"], r["alt_max"], r["lugar"])
               for i, r in enumerate(rows) if r.get("alt_min") and r["alt_min"] == r.get("alt_max")]
    da_high = [(i+2, r["taxon_impreso"], r["pagina_pdf"], r["estados"], r["alt_min"], r["alt_max"], r["lugar"])
               for i, r in enumerate(rows) if "DA" in (r.get("estados") or "") and r.get("alt_min") and r["alt_min"].isdigit() and int(r["alt_min"]) >= 100]
    da_eq = [x for x in da_high if x[4] == x[5]]
    da_gt200 = [x for x in da_high if int(x[4]) >= 200]
    zero_min = sum(1 for r in rows if r.get("alt_min") == "0")
    print(f"\n=== {fn} ({len(rows)} rows) ===")
    print(f"  alt_min=='0': {zero_min} | alt_min==alt_max: {len(eq_rows)} | DA with alt_min>=100: {len(da_high)} (of which alt_min>=200: {len(da_gt200)}, eq: {len(da_eq)})")
    for x in da_gt200[:10]:
        print("   DA>=200:", x)
    # Check Gustavia poeppigiana too in vol5
    if "vol5" in fn:
        for i, r in enumerate(rows, 2):
            if "Gustavia" in r["taxon_impreso"]:
                print(f"   vol5 Gustavia L{i}: {r['taxon_impreso']} | {r['estados']} | {r['alt_min']}-{r['alt_max']} | p.{r['pagina_pdf']} | {r['lugar']}")
    fvg_stats[fn] = {"total": len(rows), "zero_min": zero_min, "eq_alt": len(eq_rows), "da_ge100": len(da_high), "da_ge200": len(da_gt200), "da_ge200_sample": da_gt200[:25]}

# 2. Check work_ocr in vol5 & vol3 for ALL "near sea level to X(-Y)" mentions vs CSV!
fvg_base = ROOT / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana"
re_nsl = re.compile(r"near\s+sea\s+level\s+to\s+(\d+)\s*(?:\([–—-]\s*(\d+)\))?\s*m", re.I)

for fn, vprefix in [("flora_guayana_vol5_1999.csv", "vol5"), ("flora_guayana_vol3_1997.csv", "vol3")]:
    rows = read_cur_csv(trans_dir / fn)
    # index by taxon_impreso -> set of (alt_min, alt_max, pagina_pdf)
    by_pag = {}
    for i, r in enumerate(rows, 2):
        by_pag.setdefault(str(r["pagina_pdf"]), []).append((i, r["taxon_impreso"], r["estados"], r["alt_min"], r["alt_max"]))
    # scan .wrd files (pages/ only to avoid double-counting cols)
    nsl_hits = []
    for wrd in sorted((fvg_base / "work_ocr").rglob("pages/*.wrd")):
        if vprefix not in str(wrd):
            continue
        txt = " ".join(ln.strip().split()[-1] for ln in wrd.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip())
        for m in re_nsl.finditer(txt):
            v1, v2 = m.group(1), m.group(2)
            # grab page number from first few tokens
            first = txt[:30]
            nsl_hits.append((str(wrd.relative_to(fvg_base / "work_ocr")), first, m.group(0), v1, v2))
    print(f"\n=== {vprefix} OCR 'near sea level to X(-Y) m' occurrences: {len(nsl_hits)} ===")
    # Count how many rows in CSV have alt_min==v1 & alt_max==v2 (or v1==v1) on matching pages!
    for h in nsl_hits[:12]:
        print("  NSL:", h)
    # Count across CSV how many species have alt_min == 0 vs alt_min > 0 when OCR says "near sea level"
    fvg_stats[fn]["ocr_nsl_count"] = len(nsl_hits)

# 3. Also inspect scripts/municipios_especies.py (or search where Ge is written)
for py in sorted((ROOT / "scripts").glob("*.py")):
    txt = py.read_text(encoding="utf-8", errors="ignore")
    if '"Ge"' in txt or "'Ge'" in txt:
        print(f"\nFound 'Ge' in {py.name}:")
        for ln_no, ln in enumerate(txt.splitlines(), 1):
            if '"Ge"' in ln or "'Ge'" in ln or "conflictos" in ln or "excluir" in ln:
                print(f"  L{ln_no}: {ln}")

with open(OUT / "a2_fvg_sealevel_audit.json", "w", encoding="utf-8") as f:
    json.dump(fvg_stats, f, ensure_ascii=False, indent=2)
