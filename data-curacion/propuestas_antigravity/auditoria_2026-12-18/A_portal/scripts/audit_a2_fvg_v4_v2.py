import csv
import json
from pathlib import Path
import pymupdf

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"
SCRATCH = Path(r"C:\Users\napom\.gemini\antigravity\brain\a7e6010d-6dba-4361-8265-eb6cc4540ae4\scratch\a2_fvg_imgs")
fvg_base = ROOT / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana"
samples = json.load(open(OUT / "a2_samples.json", encoding="utf-8"))

# 1. Verify Vol 4 Clusiaceae (15 rows) and Vol 3 Bignoniaceae (2 online rows) against source extracts
def check_ent(ent_path, sample_rows, label):
    ent_rows = list(csv.reader(open(ent_path, encoding="utf-8")))
    print(f"\n=== {label} vs {ent_path.name} ({len(ent_rows)} taxa) ===")
    ok = 0
    for i, r in enumerate(sample_rows, 1):
        tax = r["taxon_impreso"]
        parts = tax.split()
        gen, ep = parts[0], parts[1]
        matches = [er for er in ent_rows if len(er) >= 6 and er[1].strip().lower() == gen.lower() and er[2].strip().lower() == ep.lower()]
        if matches:
            er = matches[0]
            alt_src = er[4]
            dist_src = er[5]
            a_min, a_max = r["alt_min"], r["alt_max"]
            alt_ok = (not a_min or a_min in alt_src) and (not a_max or a_max in alt_src)
            if alt_ok:
                ok += 1
            print(f"  #{i:2d} {'OK' if alt_ok else 'DIFF':4s} | {tax:34s} | CSV:{r['estados']} {a_min}-{a_max} ({r['lugar']}) | SRC:{alt_src} | {dist_src[:85]}")
        else:
            print(f"  #{i:2d} MISS | {tax}")
    print(f"  Verified: {ok}/{len(sample_rows)}")

check_ent(fvg_base / "herramientas_vol2" / "clusiaceae_ent.csv", samples["flora_guayana_vol4_1998"], "FVG Vol 4 Clusiaceae")
v3_online = [r for r in samples["flora_guayana_vol3_1997"] if "en línea" in str(r["pagina_pdf"]).lower()]
check_ent(fvg_base / "herramientas_vol2" / "bignoniaceae_ent.csv", v3_online, "FVG Vol 3 Bignoniaceae")

# 2. Render exact Vol 2 pages near Blechnum serrulatum (p.27 -> idx ~29), Cyathea schlimii (p.41 -> idx ~43), Adiantum pulverulentum (p.260 -> idx ~202), Pteris altissima (p.277 -> idx ~216), Cnemidaria roraimensis (p.32 -> idx ~34)
d2 = pymupdf.open(fvg_base / "tomos_unidos" / "FVG_vol2_completo.pdf")
for label, idx in [("v2_p27", 29), ("v2_p32", 34), ("v2_p41", 43), ("v2_p260", 202), ("v2_p277", 216)]:
    d2[idx].get_pixmap(dpi=115).save(str(SCRATCH / f"{label}.png"))
d2.close()
print("\nRendered 5 FVG Vol 2 verification pages.")
