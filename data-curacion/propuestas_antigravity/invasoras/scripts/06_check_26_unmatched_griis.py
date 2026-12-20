import csv
import json
import sys
import time
from pathlib import Path
import requests

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "invasoras"
sys.path.insert(0, str(ROOT / "scripts"))
import generar_ocurrencias_gps as ocu

flora = json.load(open(ROOT / "docs" / "data" / "flora.json", encoding="utf-8"))
sp_by_id = {s[0]: s for s in flora["species"]}
sp_by_powo = {s[19]: s for s in flora["species"]}

# Locate local WCVP files if present
wcvp_files = list((ROOT / "data-fuentes").rglob("*wcvp*"))
print("Local WCVP files:", [str(p.relative_to(ROOT)) for p in wcvp_files[:10]], flush=True)

# Read the 26 unmatched rows from griis_venezuela_plantas.csv
griis_rows = list(csv.DictReader(open(OUT / "griis_venezuela_plantas.csv", encoding="utf-8")))
unmatched = [r for r in griis_rows if r["en_portal"] == "no"]
print(f"Unmatched GRIIS Tracheophyta to audit: {len(unmatched)}", flush=True)

# Load local WCVP names table if available (fast dict lookup for our 26 names!)
def bino_of(s):
    toks = (s or "").strip().split()
    if len(toks) >= 3 and toks[1] in ("×", "x"):
        return f"{toks[0]} × {toks[2]}"
    return " ".join(toks[:2]) if len(toks) >= 2 else s.strip()

target_names = set()
for r in unmatched:
    target_names.add(bino_of(r["griis_nombre_cientifico"]).lower())
    target_names.add(bino_of(r["griis_nombre_aceptado"]).lower())
    target_names.add((r["griis_nombre_aceptado"] or "").lower())

wcvp_matches = {}
wcvp_names_csv = next((p for p in wcvp_files if p.name.lower() == "wcvp_names.csv"), None)
wcvp_dist_csv = next((p for p in wcvp_files if p.name.lower() == "wcvp_distribution.csv"), None)

if wcvp_names_csv:
    print(f"Scanning {wcvp_names_csv.name} for 26 GRIIS names...", flush=True)
    id_to_row = {}
    acc_ids_needed = set()
    sep = "|" if "|" in open(wcvp_names_csv, encoding="utf-8").readline() else ","
    with open(wcvp_names_csv, encoding="utf-8") as f:
        rdr = csv.DictReader(f, delimiter=sep)
        for row in rdr:
            tn = (row.get("taxon_name") or "").strip().lower()
            if tn in target_names:
                wcvp_matches.setdefault(tn, []).append(row)
                if row.get("accepted_plant_name_id"):
                    acc_ids_needed.add(row["accepted_plant_name_id"])
                if row.get("plant_name_id"):
                    acc_ids_needed.add(row["plant_name_id"])
    # Second fast pass to fetch accepted names & check powo_id in flora.json!
    acc_rows = {}
    with open(wcvp_names_csv, encoding="utf-8") as f:
        rdr = csv.DictReader(f, delimiter=sep)
        for row in rdr:
            pid = row.get("plant_name_id")
            if pid in acc_ids_needed:
                acc_rows[pid] = row
    # Check WCVP distribution in VEN for those accepted IDs!
    ven_dist = {}
    if wcvp_dist_csv:
        sep_d = "|" if "|" in open(wcvp_dist_csv, encoding="utf-8").readline() else ","
        with open(wcvp_dist_csv, encoding="utf-8") as f:
            rdr = csv.DictReader(f, delimiter=sep_d)
            for row in rdr:
                if row.get("plant_name_id") in acc_ids_needed and row.get("area_code_l3") == "VEN":
                    ven_dist[row["plant_name_id"]] = {
                        "introduced": row.get("introduced"),
                        "extinct": row.get("extinct"),
                        "location_doubtful": row.get("location_doubtful"),
                    }
else:
    acc_rows = {}
    ven_dist = {}

# Query live GBIF API (<= 1 req/s) for each of the 26: backbone match + count of PRESERVED_SPECIMEN & total occurrences in Venezuela!
sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/1.0 (read-only GRIIS validation)"})

eval_rows = []
for i, r in enumerate(unmatched, 1):
    t0 = time.monotonic()
    raw = r["griis_nombre_cientifico"]
    acc = r["griis_nombre_aceptado"] or raw
    b_raw = bino_of(raw)
    b_acc = bino_of(acc)

    # Check WCVP local resolution
    w_hits = wcvp_matches.get(b_acc.lower()) or wcvp_matches.get(b_raw.lower()) or []
    # Prefer Accepted or Synonym over Unplaced
    w_hits.sort(key=lambda x: (x.get("taxon_status") != "Accepted", x.get("taxon_status") != "Synonym"))
    w_acc_name = ""
    w_powo_id = ""
    w_status = ""
    w_ven = "ausente"
    in_flora_via_wcvp = ""
    if w_hits:
        wh = w_hits[0]
        w_status = wh.get("taxon_status", "")
        acc_id = wh.get("accepted_plant_name_id") or wh.get("plant_name_id")
        ar = acc_rows.get(acc_id, wh)
        w_acc_name = ar.get("taxon_name", "")
        w_powo_id = ar.get("powo_id") or ar.get("ipni_id") or ""
        if acc_id in ven_dist:
            vd = ven_dist[acc_id]
            w_ven = "introducida" if vd.get("introduced") == "1" else "nativa"
            if vd.get("location_doubtful") == "1":
                w_ven += " (dudosa)"
        # Check if accepted powo_id or accepted name IS in flora.json!
        if w_powo_id in sp_by_powo:
            fs = sp_by_powo[w_powo_id]
            in_flora_via_wcvp = f"SI_POR_SINONIMO: {fs[3]} (id={fs[0]}, bio={fs[23]})"
        else:
            for fs in flora["species"]:
                if fs[3].lower() == w_acc_name.lower():
                    in_flora_via_wcvp = f"SI_POR_SINONIMO: {fs[3]} (id={fs[0]}, bio={fs[23]})"
                    break

    # Query GBIF Backbone + Occurrences in Venezuela (preserved specimens + all)
    gbif_key = None
    n_ve_pres = 0
    n_ve_all = 0
    sample_ve_gid = ""
    sample_ve_info = ""
    try:
        rm = sess.get("https://api.gbif.org/v1/species/match", params={"name": w_acc_name or b_acc, "kingdom": "Plantae"}, timeout=15)
        if rm.status_code == 200:
            gbif_key = rm.json().get("usageKey")
        if gbif_key:
            time.sleep(0.55)
            ro = sess.get("https://api.gbif.org/v1/occurrence/search", params={"country": "VE", "taxonKey": gbif_key, "basisOfRecord": "PRESERVED_SPECIMEN", "limit": 3}, timeout=15)
            if ro.status_code == 200:
                od = ro.json()
                n_ve_pres = od.get("count", 0)
                if od.get("results"):
                    res0 = od["results"][0]
                    sample_ve_gid = str(res0.get("gbifID", ""))
                    sample_ve_info = f"{res0.get('institutionCode','')} | {res0.get('stateProvince','')} | {(res0.get('locality') or '')[:60]} ({res0.get('year','')})"
            time.sleep(0.55)
            ro2 = sess.get("https://api.gbif.org/v1/occurrence/search", params={"country": "VE", "taxonKey": gbif_key, "limit": 0}, timeout=15)
            if ro2.status_code == 200:
                n_ve_all = ro2.json().get("count", 0)
    except Exception as e:
        sample_ve_info = f"ERR: {str(e)[:60]}"

    if in_flora_via_wcvp:
        dictamen = "ya_en_portal_bajo_sinonimo_wcvp"
    elif n_ve_pres >= 1 or w_ven != "ausente":
        dictamen = "respaldo_en_venezuela_revisar_inclusion"
    elif n_ve_all >= 1:
        dictamen = "solo_observaciones_gbif_sin_herbario"
    else:
        dictamen = "sin_respaldo_wcvp_ni_gbif_venezuela"

    rec = {
        "griis_nombre_cientifico": raw,
        "griis_invasora": r["griis_invasora"],
        "wcvp_nombre_aceptado": w_acc_name,
        "wcvp_powo_id": w_powo_id,
        "wcvp_estatus": w_status,
        "wcvp_ven": w_ven,
        "en_portal_via_wcvp": in_flora_via_wcvp,
        "gbif_ve_herbario": n_ve_pres,
        "gbif_ve_total": n_ve_all,
        "ejemplo_gbif_ve": sample_ve_info,
        "url_ejemplo_gbif": f"https://www.gbif.org/occurrence/{sample_ve_gid}" if sample_ve_gid else "",
        "dictamen": dictamen,
    }
    eval_rows.append(rec)
    print(f"  [{i:2d}/26] {b_raw:30s} -> WCVP={w_acc_name:28s} (VEN={w_ven:11s}) | GBIF_VE={n_ve_pres:3d}p/{n_ve_all:3d}t | {dictamen}", flush=True)
    dt = time.monotonic() - t0
    if dt < 1.1:
        time.sleep(1.1 - dt)

with open(OUT / "griis_26_ausentes_evaluacion.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(eval_rows[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(eval_rows)

from collections import Counter
print("\n=== RESUMEN 26 AUSENTES DE GRIIS ===", dict(Counter(r["dictamen"] for r in eval_rows)))
