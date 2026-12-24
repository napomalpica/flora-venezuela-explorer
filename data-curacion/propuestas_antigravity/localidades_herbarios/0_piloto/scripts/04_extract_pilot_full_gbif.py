"""
04_extract_pilot_full_gbif.py
Extrae de gbif_venezuela_completa.zip (occurrence.txt, verbatim.txt, multimedia.txt,
verbatim/identification.txt) todos los datos completos para:
- Las 30 especies de prioridad 1 del piloto (10 P/BR, 10 US, 10 otros herbarios)
- Los 20 puntos actuales del portal sospechosos de ser centroides (verificando antes
  que no esten ya resueltos en conflictos_estado_gbif.csv, coordenadas_erroneas_gbif.csv
  ni redeterminaciones_gbif.csv).
"""
import collections
import csv
import io
import json
import os
import sys
import zipfile

BASE = r"C:\proyectos\portal_web_flora_venezuela"
CACHE = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "cache")
sys.path.insert(0, os.path.join(BASE, "scripts"))
import leer_gbif

PILOT_30 = [
    # 10 Paris (P) o Meise (BR)
    ("P_BR", "84554-1", "Anthurium angustatum"),
    ("P_BR", "378080-1", "Besleria ardens"),
    ("P_BR", "630954-1", "Encyclia hermentiana"),
    ("P_BR", "679589-1", "Peperomia pyrifolia"),
    ("P_BR", "616518-1", "Anguloa × ruckeri"),
    ("P_BR", "54434-2", "Chamaecrista cultrifolia"),
    ("P_BR", "17535880-1", "Cyathea axillaris"),
    ("P_BR", "75468-2", "Cyrtochilum examinans"),
    ("P_BR", "17086510-1", "Diplazium cultrifolium"),
    ("P_BR", "17105370-1", "Elaphoglossum scolopendrifolium"),
    # 10 Smithsonian (US)
    ("US", "60452312-2", "Amalophyllon roezlii"),
    ("US", "77219264-1", "Callitriche hegelmaieriana"),
    ("US", "77089697-1", "Cnidoscolus fimbriatus"),
    ("US", "77235015-1", "Microchilus hyphaematicus"),
    ("US", "1002967-1", "Piper canovillosum"),
    ("US", "514462-1", "Piptadenia voronoffii"),
    ("US", "60445574-2", "Pitcairnia olivaestevae"),
    ("US", "243700-2", "Steiractinia tachirensis"),
    ("US", "77175399-1", "Zanthoxylum magnifasciculatum"),
    ("US", "630742-1", "Elleanthus galipanensis"),
    # 10 Otros herbarios
    ("OTHER", "77295732-1", "Anthurium alfcardozoi"),
    ("OTHER", "77295736-1", "Anthurium georgetatei"),
    ("OTHER", "105999-1", "Begonia wageneriana"),
    ("OTHER", "618054-1", "Brassavola retusa"),
    ("OTHER", "77165382-1", "Cipuropsis asmussii"),
    ("OTHER", "77102041-1", "Comparettia minuta"),
    ("OTHER", "77221317-1", "Croton lagunillae"),
    ("OTHER", "899668-1", "Cypholoron convexum"),
    ("OTHER", "77115094-1", "Epidendrum morilloi"),
    ("OTHER", "112440-2", "Gonolobus scaber"),
]

# Load previously matched P1 records
with open(os.path.join(CACHE, "p1_matched_occurrences.json"), encoding="utf-8") as f:
    p1_data = json.load(f)

pilot_gids = set()
pilot_by_powo = {}
for grp, powo, name in PILOT_30:
    recs = p1_data["records"].get(powo, [])
    pilot_by_powo[powo] = {"grupo": grp, "powo_id": powo, "nombre": name, "gbif_ids": [r["gbifID"] for r in recs]}
    for r in recs:
        pilot_gids.add(r["gbifID"])

print(f"Pilot 30 species total GBIF IDs: {len(pilot_gids)}")

# Load existing curation files to avoid already-resolved GBIF IDs for the 20 portal points
resolved_gids = set()
for fn, col in [("coordenadas_erroneas_gbif.csv", "gbif_id"), ("redeterminaciones_gbif.csv", "gbif_id")]:
    p = os.path.join(BASE, "data-curacion", fn)
    if os.path.exists(p):
        with open(p, encoding="utf-8-sig") as f:
            for r in csv.DictReader(l for l in f if not l.startswith("#")):
                if r.get(col):
                    resolved_gids.add(r[col].strip())

conf_coords = set()
with open(os.path.join(BASE, "data-curacion", "conflictos_estado_gbif.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(l for l in f if not l.startswith("#")):
        conf_coords.add((round(float(r["lat"]), 3), round(float(r["lon"]), 3), r["institucion"].strip()))

# Pick 20 diverse suspicious portal points from portal_centroid_candidates.json
with open(os.path.join(CACHE, "portal_centroid_candidates.json"), encoding="utf-8") as f:
    pc = json.load(f)

portal_20 = []
used_gids = set()

def add_portal_pt(rec, reason, extra=None):
    gid = rec["gbifID"]
    if gid in used_gids or gid in resolved_gids:
        return False
    used_gids.add(gid)
    entry = dict(rec)
    entry["sospecha_motivo"] = reason
    if extra:
        entry["sospecha_detalle"] = extra
    portal_20.append(entry)
    return True

# Target specific groups from near_centroid_top100
target_near = [
    ("CJBG", 7.122, -66.169, 2, "centroide_pais (<1 km)"),
    ("FSU", 7.121, -66.178, 2, "centroide_pais (<2 km)"),
    ("MA", 10.239, -66.375, 1, "centroide_estado (<0.5 km, verificar localidad)"),
    ("IVIC", 10.524, -66.93, 1, "centroide_estado (<1 km, verificar localidad)"),
    ("US", 10.25, -68.75, 1, "centroide_estado (<2 km) + redondeada 0.25"),
    ("US", 10.295, -67.718, 1, "centroide_municipio (<2 km, Mariara)"),
    ("US", 10.683, -71.69, 1, "centroide_municipio (<1 km, Maracaibo)"),
    ("MPEG", 10.417, -67.333, 1, "centroide_municipio (<2 km, loc generica)"),
    ("", 9.833, -68.417, 1, "centroide_municipio (<2 km, loc vacia)"),
    ("USF", 10.476, -66.983, 1, "centroide_municipio (<2 km, Caracas.)"),
    ("IVIC", 11.108, -63.867, 1, "centroide_municipio (<0.3 km, verificar localidad)"),
    ("MO", 10.635, -62.235, 1, "centroide_municipio (<1.3 km, verificar coords etiqueta)"),
]

for inst, la3, lo3, want, reason in target_near:
    for g in pc["near_centroid_top100"]:
        if g["inst"] == inst and g["lat3"] == la3 and g["lon3"] == lo3:
            added = 0
            # For CJBG and FSU, try to get diverse localities if want == 2
            seen_loc = set()
            for r in g["sample_recs"]:
                lkey = (r["locality"] or "")[:20]
                if want == 2 and added == 1 and lkey in seen_loc:
                    continue
                if add_portal_pt(r, reason, g["centroid"]):
                    seen_loc.add(lkey)
                    added += 1
                    if added >= want:
                        break
            if added < want:
                for r in g["sample_recs"]:
                    if add_portal_pt(r, reason, g["centroid"]):
                        added += 1
                        if added >= want:
                            break
            break

# Add 3 rounded to 0.5 / 1.0 degree
for r in pc["rounded_half_sample"]:
    if r["gbifID"] in ("4035439604", "1087632085", "2452767909"):
        add_portal_pt(r, "redondeada_grado (.0/.5)")

# Add 2 uncertainty > 10 km with vague/broad locality
for r in pc["unc_over_10k_sample"]:
    if r["gbifID"] in ("2651335096", "4533909948"):
        add_portal_pt(r, "incertidumbre_>10km + loc_amplia")

# Add 1 multi-locality repeated coordinate (MO 4.9, -67.567 - 670 distinct locs!)
for g in pc["multi_loc_top100"]:
    if g["inst"] == "MO" and g["lat3"] == 4.9 and g["lon3"] == -67.567:
        for r in g["sample_recs"]:
            if add_portal_pt(r, "misma_coord_localidades_distintas (670 locs)", {"n_recs": g["n_recs"], "n_distinct_locs": g["n_distinct_locs"]}):
                break
        break

print(f"Selected {len(portal_20)} portal points:")
for i, p in enumerate(portal_20, 1):
    in_conf = (p["lat3"], p["lon3"], p["inst"]) in conf_coords
    print(f"  {i:2d}. gid={p['gbifID']} {p['inst']:6s} ({p['lat']},{p['lon']}) {p['especie']:28s} | {p['sospecha_motivo']} | in_conf={in_conf} | loc={p['locality'][:55]}")

all_target_gids = pilot_gids | {p["gbifID"] for p in portal_20}
print(f"\nExtracting full DwC-A records (occurrence, verbatim, multimedia, identification) for {len(all_target_gids)} gbifIDs...")

zp_full = os.path.join(BASE, "data-fuentes", "gbif_venezuela_completa.zip")
occ_full = {}
verb_full = {}
media_full = collections.defaultdict(list)
ident_full = collections.defaultdict(list)

with zipfile.ZipFile(zp_full) as zf:
    # occurrence.txt
    with zf.open("occurrence.txt") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for row in leer_gbif.lector(t, "\t"):
            gid = (row.get("gbifID") or "").strip()
            if gid in all_target_gids:
                occ_full[gid] = {k: v for k, v in row.items() if v and v.strip()}
    # verbatim.txt
    with zf.open("verbatim.txt") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for row in leer_gbif.lector(t, "\t"):
            gid = (row.get("gbifID") or "").strip()
            if gid in all_target_gids:
                verb_full[gid] = {k: v for k, v in row.items() if v and v.strip()}
    # multimedia.txt
    with zf.open("multimedia.txt") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for row in leer_gbif.lector(t, "\t"):
            gid = (row.get("gbifID") or "").strip()
            if gid in all_target_gids:
                media_full[gid].append({k: v for k, v in row.items() if v and v.strip()})
    # verbatim/identification.txt
    with zf.open("verbatim/identification.txt") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for row in leer_gbif.lector(t, "\t"):
            gid = (row.get("gbifid") or row.get("gbifID") or "").strip()
            if gid in all_target_gids:
                ident_full[gid].append({k: v for k, v in row.items() if v and v.strip()})

print(f"Found in full zip: occ={len(occ_full)}, verb={len(verb_full)}, with_media={len(media_full)}, with_ident={len(ident_full)}")
missing = all_target_gids - set(occ_full.keys())
if missing:
    print("Missing from gbif_venezuela_completa.zip:", missing)

out = {
    "pilot_30": [{"grupo": g, "powo_id": p, "nombre": n, "gbif_ids": pilot_by_powo[p]["gbif_ids"]} for g, p, n in PILOT_30],
    "portal_20": portal_20,
    "occurrence": occ_full,
    "verbatim": verb_full,
    "multimedia": dict(media_full),
    "identification": dict(ident_full),
}
out_path = os.path.join(CACHE, "pilot_gbif_full.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("Saved", out_path)
