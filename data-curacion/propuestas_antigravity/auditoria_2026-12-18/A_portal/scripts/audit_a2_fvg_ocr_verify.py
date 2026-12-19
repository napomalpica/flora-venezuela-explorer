import json
import os
import re
import unicodedata
from pathlib import Path
import pymupdf

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"
fvg_base = ROOT / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana"
work_ocr = fvg_base / "work_ocr"

samples = json.load(open(OUT / "a2_samples.json", encoding="utf-8"))

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).lower().strip()

# Check Loasaceae 2012 PDF
loas = [p for p in (ROOT / "data-fuentes").rglob("*Loas*") if p.suffix.lower() == ".pdf"]
print("Loasaceae PDFs found:", [p.name for p in loas])
for p in loas:
    if "2012" in p.name or "caldasia" in p.name.lower() or "revision" in norm(p.name):
        doc = pymupdf.open(p)
        txt = norm("\n".join(pg.get_text() for pg in doc))
        doc.close()
        print("  Check", p.name, "fasciculata:", "fasciculata" in txt, "zulia:", "zulia" in txt, "triphylla:", "triphylla" in txt, "tachira:", "tachira" in txt)

# List subdirectories in work_ocr
subdirs = sorted([d for d in work_ocr.iterdir() if d.is_dir()])
print("\nwork_ocr subdirs:", [d.name for d in subdirs])

# Read all .wrd files grouped by volume
def load_wrd_text(wrd_path):
    txt = wrd_path.read_text(encoding="utf-8", errors="ignore")
    # check format
    words = []
    for line in txt.splitlines():
        parts = line.split("\t")
        if len(parts) >= 5:
            words.append(parts[-1])
        else:
            words.append(line.split()[-1] if line.split() else "")
    return " ".join(words)

# Peek at one .wrd file
sample_wrd = next(work_ocr.rglob("*.wrd"))
print("\nSample .wrd first 5 lines:", sample_wrd, sample_wrd.read_text(encoding="utf-8", errors="ignore").splitlines()[:5])

# Map volume -> list of (wrd_path, jpg_path, norm_text)
vol_pages = {"vol2": [], "vol3": [], "vol5": []}
for d in subdirs:
    dn = d.name.lower()
    vkey = None
    if "vol2" in dn or "v2" in dn or "t2" in dn:
        vkey = "vol2"
    elif "vol3" in dn or "v3" in dn or "t3" in dn:
        vkey = "vol3"
    elif "vol5" in dn or "v5" in dn or "t5" in dn:
        vkey = "vol5"
    if not vkey:
        continue
    for wrd in sorted(d.rglob("*.wrd")):
        jpg = wrd.with_suffix(".jpg")
        raw = wrd.read_text(encoding="utf-8", errors="ignore")
        # extract tokens (last whitespace/tab field or all alpha/num)
        toks = []
        for ln in raw.splitlines():
            sp = ln.strip().split()
            if sp:
                toks.append(sp[-1])
        vol_pages[vkey].append((str(wrd.relative_to(work_ocr)), str(jpg) if jpg.exists() else "", norm(" ".join(toks))))

for vk, lst in vol_pages.items():
    print(f"{vk}: {len(lst)} .wrd pages loaded")

# Verify all 15 sampled rows per volume
results = {}
for vol_key, vk in [
    ("flora_guayana_vol2_1995", "vol2"),
    ("flora_guayana_vol3_1997", "vol3"),
    ("flora_guayana_vol5_1999", "vol5"),
]:
    print(f"\n=== VERIFYING {vol_key} ({vk}) ===")
    pages = vol_pages[vk]
    res_list = []
    ok_cnt = 0
    for i, r in enumerate(samples[vol_key], 1):
        tax = r.get("taxon_impreso", "")
        pag = str(r.get("pagina_pdf", ""))
        est = r.get("estados", "")
        alt_min, alt_max = str(r.get("alt_min", "")), str(r.get("alt_max", ""))
        lug = r.get("lugar", "")
        if "en línea" in pag.lower():
            print(f"  #{i:2d} L{r['line']:4d} ONLINE | {tax:36s} | {pag}")
            res_list.append({"row": r, "status": "ONLINE"})
            continue
        parts = [norm(w) for w in tax.split() if len(w) > 2 and w.lower() not in ("subsp.", "var.", "f.")]
        ep = parts[1] if len(parts) > 1 else parts[0]
        gen = parts[0]
        hits = []
        for rel, jpg, ntxt in pages:
            if ep in ntxt and (gen in ntxt or pag in ntxt):
                hits.append((rel, jpg, ntxt))
        if not hits:
            # try epithet only
            for rel, jpg, ntxt in pages:
                if ep in ntxt:
                    hits.append((rel, jpg, ntxt))
        best = None
        for rel, jpg, ntxt in hits:
            score = (2 if pag in ntxt else 0) + (2 if gen in ntxt else 0) + (1 if alt_max and alt_max in ntxt else 0) + (1 if alt_min and alt_min in ntxt else 0)
            if best is None or score > best[0]:
                best = (score, rel, jpg, ntxt)
        if best:
            score, rel, jpg, ntxt = best
            idx = ntxt.find(ep)
            snip = ntxt[max(0, idx-40):idx+180]
            alt_ok = (not alt_min or alt_min in ntxt) and (not alt_max or alt_max in ntxt)
            # check state keyword
            est_map = {"AM": "amazonas", "BO": "bolivar", "DA": "delta"}
            est_ok = all(est_map.get(e.strip(), "") in ntxt for e in est.split(";") if e.strip()) if est else True
            status = "OK" if (alt_ok and est_ok) else f"CHECK(alt={alt_ok},est={est_ok})"
            if status == "OK":
                ok_cnt += 1
            print(f"  #{i:2d} L{r['line']:4d} {status:22s} | {tax:34s} | p.{pag:4s} | {est} {alt_min}-{alt_max} | {rel}")
            if status != "OK":
                print(f"       SNIP: {snip}")
            res_list.append({"row": r, "status": status, "rel": rel, "jpg": jpg, "snip": snip})
        else:
            print(f"  #{i:2d} L{r['line']:4d} NOT_FOUND_OCR          | {tax:34s} | p.{pag:4s} | {est} {alt_min}-{alt_max}")
            res_list.append({"row": r, "status": "NOT_FOUND_OCR"})
    print(f"  Summary {vol_key}: {ok_cnt} clean OCR hits")
    results[vol_key] = res_list

with open(OUT / "a2_fvg_ocr_results.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
