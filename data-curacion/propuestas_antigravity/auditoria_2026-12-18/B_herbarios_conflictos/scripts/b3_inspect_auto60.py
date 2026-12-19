import json
from pathlib import Path

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\auditoria_2026-12-18\B_herbarios_conflictos")
d = json.load(open(OUT / "b2_local_analysis.json", encoding="utf-8"))

print("=== ALL 59 AUTO-DECIDED GROUPS ===")
for i, x in enumerate(d["auto60"]):
    print(f"{i:2d} [{x['decision_aplicada']:16s}] {x['inst']:6s} decl={x['decl']} coord={x['est_c']} ({x['dist_km']:5.1f}km, n={x['n_reg']:3d}) | pistas={x['pistas']}")
    print(f"     col={x['sample_col']} | txt={x['txt_states']} | dup={x['dup_coord']} | day={x['day_coord']}")
    print(f"     loc={x['sample_loc']}")
