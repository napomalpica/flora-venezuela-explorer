import csv
import json
import sys
import time
from pathlib import Path
import requests

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "tipos_nivel2"
sys.path.insert(0, str(ROOT / "scripts"))
import leer_gbif

fc_path = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "C_herbarios_identificaciones" / "propuestas.csv"
tipos17 = [r for r in csv.DictReader(open(fc_path, encoding="utf-8-sig")) if r.get("hallazgo") == "ejemplar_tipo_venezuela"]
print(f"Exact Fase C ejemplar_tipo_venezuela rows: {len(tipos17)}")

need_ids = {r["gbif_id"].strip() for r in tipos17}
local_rec = {}
for row in leer_gbif.filas_zip(ROOT / "data-fuentes" / "gbif_venezuela.zip"):
    gid = row.get("gbifID", "")
    if gid in need_ids:
        local_rec[gid] = row

# Also check PteridoPortal if any PP
need_pp = {gid for gid in need_ids if gid.startswith("PP") and gid not in local_rec}
if need_pp:
    for row in leer_gbif.filas_pteridoportal(ROOT / "data-fuentes" / "SymbOutput_2026-11-23_072818_DwC-A.zip"):
        gid = row.get("gbifID", "")
        if gid in need_pp:
            local_rec[gid] = row

print(f"Loaded {len(local_rec)}/{len(need_ids)} from local zips.")
for i, r in enumerate(tipos17, 1):
    gid = r["gbif_id"].strip()
    lr = local_rec.get(gid, {})
    print(f"\n{i:2d}. {r['especie']} (powo={r['powo_id']}) | gbif={gid} | {lr.get('institutionCode')} {lr.get('catalogNumber')}")
    print(f"    typeStatus={lr.get('typeStatus')} | sciName={lr.get('scientificName')} | species={lr.get('species')}")
    print(f"    col={lr.get('recordedBy')} #{lr.get('recordNumber')} ({lr.get('eventDate')})")
    print(f"    state={lr.get('stateProvince')} | loc={lr.get('locality')} | elev={lr.get('elevation')} | coord={lr.get('decimalLatitude')}/{lr.get('decimalLongitude')}")
    print(f"    det={lr.get('identifiedBy')} ({lr.get('dateIdentified')})")

(OUT / "tipos_17_local_gbif.json").write_text(json.dumps({"tipos17": tipos17, "local_rec": local_rec}, ensure_ascii=False, indent=2), encoding="utf-8")
