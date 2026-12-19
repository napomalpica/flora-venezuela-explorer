import csv
import json
import re
from pathlib import Path
import pymupdf

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"

print("=== 1. ALL DOIs SYNTAX AUDIT IN citas_obras.csv & citas_protologos.csv ===")
re_doi = re.compile(r"10\.\d{4,9}/[^\s,;>\"\']+", re.I)
for fname in ("citas_obras.csv", "citas_protologos.csv"):
    rdr = csv.DictReader(open(ROOT / "data-curacion" / fname, encoding="utf-8"))
    print(f"{fname} cols:", rdr.fieldnames)
    rows = list(rdr)
    bioone_trunc = []
    for i, r in enumerate(rows, 2):
        row_txt = " ".join(str(v) for v in r.values())
        if any(t in row_txt for t in ("10.15304/rr.id10128", "10.15304/rr.id7491", "10.1590/1981.81222016000300007", "1043-4534(2008)13")):
            print(f"  TARGET {fname} L{i}: {dict(r)}")
        # Check for BioOne DOIs in url or cita
        for col in rdr.fieldnames:
            val = (r.get(col) or "").strip()
            if "2.0.co" in val.lower():
                if not re.search(r"2\.0\.co;2\b", val, re.I):
                    bioone_trunc.append((i, col, val[:140]))
    print(f"  {fname}: {len(rows)} rows | BioOne truncated: {len(bioone_trunc)}")
    for x in bioone_trunc:
        print("   BIOONE_TRUNC:", x)

print("\n=== 2. CHECK PDF PAGE 1 OF Rangel_2021_El_Caimital_Barinas.pdf & Rangel_2024_San_Eusebio.pdf ===")
for pdf_name in ("Rangel_2021_El_Caimital_Barinas.pdf", "Rangel_2024_San_Eusebio.pdf", "Rangel_2023_El_Dorado_Tumeremo.pdf"):
    hits = list((ROOT / "data-fuentes").rglob(pdf_name))
    for h in hits[:1]:
        doc = pymupdf.open(h)
        p1 = doc[0].get_text()
        p_last = doc[-1].get_text()
        print(f"\n  {pdf_name} ({len(doc)} pp.) P1 full:\n{p1[:1200]}")
        print(f"  LAST PAGE snippet: {p_last[:300].replace(chr(10), ' ')}")
        doc.close()

print("\n=== 3. FULL DB CHECK: MUNICIPALITY WITHOUT STATE IN evidencia.json ===")
ev = json.load(open(ROOT / "docs" / "explorador" / "data" / "evidencia.json", encoding="utf-8"))
muni_sp = json.load(open(ROOT / "docs" / "explorador" / "data" / "municipios_especies.json", encoding="utf-8"))
flora = json.load(open(ROOT / "docs" / "data" / "flora.json", encoding="utf-8"))
id2sp = {str(s[0]): s[3] for s in flora["species"]}

# Inspect structure of evidencia.json
print("evidencia.json top keys:", list(ev.keys())[:10])
ev_sp = ev.get("species") or ev.get("especies") or ev
sample_ev_key = next(iter(ev_sp.keys()))
print("Sample ev_sp entry:", sample_ev_key, ev_sp[sample_ev_key])

muni_to_est = {}
for k, v in (muni_sp.get("municipios") or {}).items():
    if isinstance(v, dict):
        muni_to_est[str(k)] = v.get("e") or v.get("estado") or v.get("est")
    elif isinstance(v, list):
        muni_to_est[str(k)] = v[1] if len(v) > 1 else None

# Also check flora.json states (s[15] or wherever states live)
sp_muni = muni_sp.get("species") or {}
print("Sample sp_muni entry:", next(iter(sp_muni.items())))

def extract_ev_states(e_entry):
    # evidencia.json species value is typically {state_code: {...}} or {cat: [...], ...}
    states = set()
    if isinstance(e_entry, dict):
        for k, v in e_entry.items():
            if len(k) == 2 and k.isupper():
                states.add(k)
            elif isinstance(v, dict):
                for kk in v.keys():
                    if len(kk) == 2 and kk.isupper():
                        states.add(kk)
            elif isinstance(v, list):
                for item in v:
                    if isinstance(item, str) and len(item) == 2 and item.isupper():
                        states.add(item)
                    elif isinstance(item, list) and item and isinstance(item[0], str) and len(item[0]) == 2 and item[0].isupper():
                        states.add(item[0])
    return states

mismatches = []
for sp_id, mdict in sp_muni.items():
    e_entry = ev_sp.get(str(sp_id), {})
    ev_states = extract_ev_states(e_entry)
    for mcod, mval in mdict.items():
        est = muni_to_est.get(str(mcod))
        if est and est not in ev_states:
            mismatches.append((sp_id, id2sp.get(str(sp_id), "?"), mcod, est, mval, sorted(ev_states)))

print(f"\nTOTAL species-municipality pairs whose state is ABSENT from evidencia.json: {len(mismatches)} (across {len(set(x[0] for x in mismatches))} species)")
# Group by source flag in mval
by_src = {}
for x in mismatches:
    src_k = tuple(sorted(x[4].keys())) if isinstance(x[4], dict) else str(x[4])
    by_src[src_k] = by_src.get(src_k, 0) + 1
print("Mismatches by municipio source:", by_src)
for x in mismatches[:20]:
    print("  MISMATCH:", x)

# Check conflicts file for Egletes florida coords (10.711, -62.847)
conf_rows = list(csv.DictReader(open(ROOT / "data-curacion" / "conflictos_estado_gbif.csv", encoding="utf-8")))
for r in conf_rows:
    try:
        la, lo = float(r["lat"]), float(r["lon"])
        if abs(la - 10.711) < 0.02 and abs(lo - (-62.847)) < 0.02:
            print("  CONFLICT MATCH for Egletes florida:", dict(r))
    except Exception:
        pass

with open(OUT / "a1_muni_without_state.json", "w", encoding="utf-8") as f:
    json.dump({"count_pairs": len(mismatches), "count_species": len(set(x[0] for x in mismatches)), "by_src": {str(k): v for k, v in by_src.items()}, "sample": mismatches[:100]}, f, ensure_ascii=False, indent=2)
