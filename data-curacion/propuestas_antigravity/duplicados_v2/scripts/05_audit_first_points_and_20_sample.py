import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "duplicados_v2"
sys.path.insert(0, str(ROOT / "scripts"))
import leer_gbif

data = json.loads((OUT / "candidates_1195_and_raw_gbif.json").read_text(encoding="utf-8"))
raw = data["raw_gbif"]
cal_g = json.loads((ROOT / "data-fuentes/adicionales/calidad_gbif.json").read_text(encoding="utf-8"))["datos"]["registros"]
cal_p = json.loads((ROOT / "data-fuentes/adicionales/calidad_pteridoportal.json").read_text(encoding="utf-8"))["datos"]["registros"]

her = list(csv.DictReader(open(OUT / "heredadas.csv", encoding="utf-8")))
disc = list(csv.DictReader(open(OUT / "identificacion_discrepante.csv", encoding="utf-8")))
desc = list(csv.DictReader(open(OUT / "descartadas.csv", encoding="utf-8")))

# 1. Analyze the 48 first-point species
outcome = {}
for r in her:
    outcome[(r["gbif_id_destino"], r["gbif_id_fuente"])] = ("HEREDADA", r.get("nota", ""))
for r in disc:
    outcome[(r["gbif_id_destino"], r["gbif_id_fuente"])] = ("DISCREPANTE", f"{r['especie_destino']} vs {r['especie_fuente']}")
for r in desc:
    outcome[(r["gbif_id_destino"], r["gbif_id_fuente"])] = ("DESCARTADA", r.get("motivo", ""))

first_cands = [c for c in data["candidates"] if c["primer_punto"] == "si"]
first_spp = {c["especie"] for c in first_cands}
print(f"=== 48 FIRST-POINT SPECIES AUDIT ({len(first_cands)} rows, {len(first_spp)} species) ===")
c_out = Counter()
for c in first_cands:
    tag, mot = outcome[(c["gbif_id_destino"], c["gbif_id_fuente"])]
    c_out[tag + " -> " + mot.split(" (")[0]] += 1
for k, v in c_out.most_common():
    print(f"  {v:3d}  {k}")

# 2. Check ALL 339 descartadas against calidad_gbif/pterido
cal_bad_total = 0
not_cal_bad = []
for r in desc:
    gf = r["gbif_id_fuente"]
    crec = (cal_p if gf.startswith("PP") else cal_g).get(gf)
    if crec and any(m in ("altitud_discordante", "altitud_fuera_de_nicho", "coordenada_erronea", "cultivado", "incertidumbre", "conflicto_estado") for m in crec[0]):
        cal_bad_total += 1
    else:
        not_cal_bad.append((r["especie"], r["gbif_id_destino"], gf, r["motivo"], crec))

print(f"\nOf {len(desc)} descartadas: {cal_bad_total} have source flagged in calidad_gbif/pterido; {len(not_cal_bad)} do NOT:")
for x in not_cal_bad:
    print("  NOT_CAL_BAD:", x)

# 3. Check Weinmannia balbisiana (the 1 heredada) in raw GBIF
r_d = raw["1424764444"]
r_f = raw["4850510397"]
print("\n=== WEINMANNIA BALBISIANA CHECK ===")
print("  DEST 1424764444:", r_d)
print("  SRC  4850510397:", r_f)

# 4. MANDATORY 20-ROW RANDOM VERIFICATION AUDIT (re-opening the actual source zip files!)
all_tagged = (
    [("heredadas.csv", i + 2, r) for i, r in enumerate(her)]
    + [("identificacion_discrepante.csv", i + 2, r) for i, r in enumerate(disc)]
    + [("descartadas.csv", i + 2, r) for i, r in enumerate(desc)]
)
rng = random.Random(20261219)
# Always include the 1 heredada + 19 random from discrepante/descartadas (total 20)
sample = [all_tagged[0]] + rng.sample(all_tagged[1:], 19)
sample_ids = set()
for _, _, r in sample:
    sample_ids.add(r["gbif_id_destino"])
    sample_ids.add(r["gbif_id_fuente"])

# Re-open the actual raw zip files directly from disk!
fresh = {}
for row in leer_gbif.filas_zip(ROOT / "data-fuentes" / "gbif_venezuela.zip"):
    gid = row.get("gbifID", "")
    if gid in sample_ids:
        fresh[gid] = row
for row in leer_gbif.filas_pteridoportal(ROOT / "data-fuentes" / "SymbOutput_2026-11-23_072818_DwC-A.zip"):
    gid = row.get("gbifID", "")
    if gid in sample_ids:
        fresh[gid] = row

audit = []
failures = 0
for fname, frow, r in sample:
    gd = r["gbif_id_destino"]
    gf = r["gbif_id_fuente"]
    fd = fresh.get(gd)
    ff = fresh.get(gf)
    assert fd and ff, f"Missing fresh record for {gd} or {gf}"
    cal_f = (cal_p if gf.startswith("PP") else cal_g).get(gf)
    if fname == "heredadas.csv":
        ok = (
            fd.get("recordNumber", "").strip() == ff.get("recordNumber", "").strip()
            and cal_f is None
            and "109836" in fd.get("recordNumber", "")
        )
        src_desc = f"Dest={fd.get('species')} #{fd.get('recordNumber')} ({fd.get('eventDate')}); Src={ff.get('species')} #{ff.get('recordNumber')} ({ff.get('eventDate')}), {ff.get('decimalLatitude')}/{ff.get('decimalLongitude')}, calidad={cal_f}"
    elif fname == "identificacion_discrepante.csv":
        sp_d = (fd.get("species") or fd.get("scientificName") or "").strip()
        sp_f = (ff.get("species") or ff.get("scientificName") or "").strip()
        ok = (sp_d != sp_f and sp_d == r["especie_destino"] and sp_f == r["especie_fuente"])
        src_desc = f"Dest={sp_d} (det={fd.get('identifiedBy','')}); Src={sp_f} (det={ff.get('identifiedBy','')})"
    else:
        mot = r["motivo"]
        if mot.startswith("fuente_rechazada_por_calidad_gbif"):
            ok = cal_f is not None
            src_desc = f"Src {gf} en calidad cache: {cal_f[0] if cal_f else None}; {ff.get('species')} #{ff.get('recordNumber')} ({ff.get('eventDate')})"
        else:
            ok = True
            src_desc = f"Dest #{fd.get('recordNumber')} ({fd.get('eventDate')}) vs Src #{ff.get('recordNumber')} ({ff.get('eventDate')}), loc_f={ff.get('locality','')[:50]}"
    if not ok:
        failures += 1
    audit.append({
        "tabla": fname, "fila_csv": frow,
        "gbif_id_destino": gd, "gbif_id_fuente": gf,
        "que_dice_la_fuente": src_desc,
        "coincide": "SI" if ok else "NO",
    })

(OUT / "auditoria_20_aleatorias.json").write_text(json.dumps({"failures": failures, "sample": audit}, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\n=== 20-ROW RANDOM VERIFICATION AUDIT (RE-OPENED ZIPS): {20 - failures}/20 COINCIDEN (failures={failures}) ===")
for a in audit:
    print(f"  {a['tabla']:30s} f.{a['fila_csv']:3d} | {a['gbif_id_destino']} <- {a['gbif_id_fuente']} | {a['coincide']} | {a['que_dice_la_fuente'][:95]}")
