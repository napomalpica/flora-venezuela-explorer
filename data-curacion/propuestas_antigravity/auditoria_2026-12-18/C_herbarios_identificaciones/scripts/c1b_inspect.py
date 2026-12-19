import json
from pathlib import Path

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\auditoria_2026-12-18\C_herbarios_identificaciones")
tr = json.load(open(OUT / "c1_triage.json", encoding="utf-8"))["triage"]

print("=== 24 TYPE LEVEL-3 SPECIES ===")
for x in tr:
    if "TYPE" in x["flags"]:
        ts = [s for s in x["specimens"] if s.get("typeStatus")]
        s0 = ts[0] if ts else x["specimens"][0]
        print(f"  {x['especie']:34s} bio={x['bio']} n={x['n_spec']:2d} | {s0.get('institutionCode',''):5s} {s0.get('typeStatus',''):12s} | {s0.get('recordedBy','')[:22]:22s} | {(s0.get('locality') or '')[:55]}")

print("\n=== 11 CULTIVATED LEVEL-3 SPECIES ===")
for x in tr:
    if "CULTIVATED" in x["flags"]:
        s0 = x["specimens"][0]
        txt = (s0.get("locality", "") + " | " + s0.get("occurrenceRemarks", "") + " | " + s0.get("habitat", "")).strip()
        print(f"  {x['especie']:34s} bio={x['bio']} n={x['n_spec']:2d} | {s0.get('institutionCode',''):5s} | {txt[:90]}")

print("\n=== 4 FOREIGN LEVEL-3 SPECIES ===")
for x in tr:
    if "FOREIGN" in x["flags"]:
        s0 = x["specimens"][0]
        print(f"  {x['especie']:34s} bio={x['bio']} n={x['n_spec']:2d} | {s0.get('institutionCode',''):5s} | {(s0.get('locality') or '')[:90]}")

# Check how many REDET_DUP have ALL specimens of the species contradicted (n_spec == 1 or every specimen redetermined!)
all_redet_single = [x for x in tr if "REDET_DUP" in x["flags"] and x["n_spec"] == 1]
all_redet_multi = [x for x in tr if "REDET_DUP" in x["flags"] and x["n_spec"] > 1]
print(f"\nREDET_DUP total: {len(all_redet_single)+len(all_redet_multi)} | n_spec==1: {len(all_redet_single)} | n_spec>1: {len(all_redet_multi)}")

# Check how many REDET_DUP have an explicit specialist determiner on the OTHER duplicate vs blank
with_other_det = [x for x in tr if "REDET_DUP" in x["flags"] and any(rd.get("other_det") for rd in x["redets"])]
print(f"REDET_DUP where the redetermined duplicate has an explicit determiner (identifiedBy): {len(with_other_det)}")
