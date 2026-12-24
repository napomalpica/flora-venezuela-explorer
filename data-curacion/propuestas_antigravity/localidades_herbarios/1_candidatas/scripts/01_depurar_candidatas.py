"""
01_depurar_candidatas.py
Depura los 2.932 nombres de nombres_fuera_del_portal.csv:
1. Cruce EXACTO con data-wcvp/wcvp (3).zip (nunca une nombres solo parecidos).
2. Descarta los que ya estan en docs/data/flora.json (por powo_id o nombre aceptado).
3. Cruza contra data-curacion/catalogo_2008_nombres_cuestionados.csv y
   data-curacion/especies_nuevas_bibliografia.csv.
4. Extrae TODOS los ejemplares venezolanos de gbif_venezuela_completa.zip (occurrence.txt,
   multimedia.txt, verbatim/identification.txt) para las candidatas sobrevivientes y las
   ordena por respaldo (ejemplares, colectas distintas, instituciones, determinador, area nativa).
"""
import collections
import csv
import io
import json
import os
import re
import sys
import zipfile

BASE = r"C:\proyectos\portal_web_flora_venezuela"
OUT = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "1_candidatas")
CACHE = os.path.join(OUT, "cache")
os.makedirs(CACHE, exist_ok=True)
sys.path.insert(0, os.path.join(BASE, "scripts"))
import leer_gbif

PAISES_VECINOS = {"VEN", "VNA", "CLM", "BZN", "GUY", "TRT", "SUR", "FRG", "ARU", "NLA"}
NEOTROPICO_CONT = {"8", "79"}  # South America, Central America, Caribbean + Mexico

def norm_name(s):
    return " ".join(str(s or "").replace("×", "x ").lower().split())

# 1. Load nombres_fuera_del_portal.csv
fuera_path = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "nombres_fuera_del_portal.csv")
fuera_rows = []
with open(fuera_path, encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        fuera_rows.append(r)
print(f"Cargados {len(fuera_rows)} nombres de nombres_fuera_del_portal.csv")

# 2. Load flora.json (portal species)
with open(os.path.join(BASE, "docs", "data", "flora.json"), encoding="utf-8") as f:
    flora = json.load(f)
powo_idx = next(i for i, v in enumerate(flora["species"][0]) if isinstance(v, str) and re.match(r"^\d+-\d+$", v))
portal_powos = {s[powo_idx] for s in flora["species"]}
portal_names = {norm_name(s[3]) for s in flora["species"]}
print(f"Portal flora.json: {len(portal_powos)} especies")

# 3. Load WCVP exact names & distributions
wcvp_zip = os.path.join(BASE, "data-wcvp", "wcvp (3).zip")
wcvp_by_id = {}
wcvp_by_name = collections.defaultdict(list)
target_norms = {norm_name(r["nombre_gbif"]) for r in fuera_rows}

with zipfile.ZipFile(wcvp_zip) as zf:
    nm_fn = next(n for n in zf.namelist() if "wcvp_names" in n.lower())
    dist_fn = next(n for n in zf.namelist() if "wcvp_distribution" in n.lower())
    with zf.open(nm_fn) as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for r in csv.DictReader(t, delimiter="|"):
            pid = r["plant_name_id"]
            st = r["taxon_status"]
            tn = r["taxon_name"]
            nn = norm_name(tn)
            if st == "Accepted":
                wcvp_by_id[pid] = {
                    "plant_name_id": pid,
                    "powo_id": (r.get("powo_id") or r.get("ipni_id") or pid).strip(),
                    "nombre": tn,
                    "autor": r.get("taxon_authors", ""),
                    "familia": r.get("family", ""),
                    "rank": r.get("taxon_rank", ""),
                    "geographic_area": r.get("geographic_area", ""),
                }
            if nn in target_norms:
                wcvp_by_name[nn].append({
                    "plant_name_id": pid,
                    "taxon_name": tn,
                    "taxon_status": st,
                    "accepted_plant_name_id": r.get("accepted_plant_name_id", ""),
                    "taxon_rank": r.get("taxon_rank", ""),
                    "taxon_authors": r.get("taxon_authors", ""),
                })

# Resolve each of the 2,932 names strictly (EXACT match only!)
stats = collections.Counter()
depuracion = []
surviving_by_powo = {}  # powo_id -> info
key_to_powo = {}
name_to_powo = {}

for r in fuera_rows:
    ng = r["nombre_gbif"].strip()
    gkey = r["gbif_species_key"].strip()
    ncnt = int(r["ejemplares_sin_coordenada"] or 0)
    nn = norm_name(ng)
    matches = wcvp_by_name.get(nn, [])
    if not matches:
        stats["sin_match_exacto_wcvp"] += 1
        depuracion.append({"nombre_gbif": ng, "gkey": gkey, "n_sin_coord": ncnt, "clase": "sin_match_exacto_wcvp", "powo_id": "", "nombre_wcvp": ""})
        continue

    # Filter out Misapplied (never used for automatic matching per CLAUDE.md)
    valid_m = [m for m in matches if m["taxon_status"] not in ("Misapplied",)]
    # Prefer Accepted if present, else Synonym/Illegitimate/etc. that have accepted_plant_name_id
    acc_ids = set()
    for m in valid_m:
        if m["taxon_status"] == "Accepted":
            acc_ids.add(m["plant_name_id"])
        elif m["accepted_plant_name_id"] and m["accepted_plant_name_id"] in wcvp_by_id:
            acc_ids.add(m["accepted_plant_name_id"])

    if not acc_ids:
        st_set = sorted({m["taxon_status"] for m in matches})
        stats["wcvp_unplaced_o_invalido"] += 1
        depuracion.append({"nombre_gbif": ng, "gkey": gkey, "n_sin_coord": ncnt, "clase": f"wcvp_unplaced:{','.join(st_set)}", "powo_id": "", "nombre_wcvp": ""})
        continue

    if len(acc_ids) > 1:
        # Check if exact Accepted match exists uniquely
        acc_exact = [m["plant_name_id"] for m in valid_m if m["taxon_status"] == "Accepted"]
        if len(acc_exact) == 1:
            acc_ids = {acc_exact[0]}
        else:
            stats["homonimo_ambiguo_wcvp"] += 1
            depuracion.append({"nombre_gbif": ng, "gkey": gkey, "n_sin_coord": ncnt, "clase": "homonimo_ambiguo_wcvp", "powo_id": ";".join(sorted(acc_ids)), "nombre_wcvp": ""})
            continue

    acc_id = next(iter(acc_ids))
    acc_info = wcvp_by_id[acc_id]
    powo_real = acc_info["powo_id"]
    if acc_info["rank"] != "Species":
        stats["no_rango_especie"] += 1
        depuracion.append({"nombre_gbif": ng, "gkey": gkey, "n_sin_coord": ncnt, "clase": f"rango_{acc_info['rank']}", "powo_id": powo_real, "nombre_wcvp": acc_info["nombre"]})
        continue

    if powo_real in portal_powos or norm_name(acc_info["nombre"]) in portal_names:
        stats["ya_en_portal"] += 1
        depuracion.append({"nombre_gbif": ng, "gkey": gkey, "n_sin_coord": ncnt, "clase": "ya_en_portal", "powo_id": powo_real, "nombre_wcvp": acc_info["nombre"]})
        continue

    stats["candidata_valida"] += 1
    depuracion.append({"nombre_gbif": ng, "gkey": gkey, "n_sin_coord": ncnt, "clase": "candidata_valida", "powo_id": powo_real, "nombre_wcvp": acc_info["nombre"]})
    entry = surviving_by_powo.setdefault(acc_id, {
        "plant_name_id": acc_id,
        "powo_id": powo_real,
        "nombre_wcvp": acc_info["nombre"],
        "autor": acc_info["autor"],
        "familia": acc_info["familia"],
        "geographic_area": acc_info["geographic_area"],
        "nombres_gbif": [],
        "gbif_keys": [],
        "n_sin_coord_csv": 0,
        "areas_nativas": [],
        "areas_introducidas": [],
        "continentes_nativos": set(),
        "regiones_nativas": set(),
    })
    entry["nombres_gbif"].append(ng)
    if gkey:
        entry["gbif_keys"].append(gkey)
        key_to_powo[gkey] = acc_id
    name_to_powo[nn] = acc_id
    name_to_powo[norm_name(acc_info["nombre"])] = acc_id
    entry["n_sin_coord_csv"] += ncnt

print("Resumen depuración de 2.932 nombres:", dict(stats))
print(f"Especies candidatas únicas (WCVP Accepted, fuera del portal): {len(surviving_by_powo)}")

# 4. Load WCVP distributions for surviving candidates
with zipfile.ZipFile(wcvp_zip) as zf:
    dist_fn = next(n for n in zf.namelist() if "wcvp_distribution" in n.lower())
    with zf.open(dist_fn) as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for r in csv.DictReader(t, delimiter="|"):
            pid = r["plant_name_id"]
            if pid not in surviving_by_powo:
                continue
            code = r.get("area_code_l3", "").strip()
            intro = r.get("introduced", "0").strip() == "1"
            ext = r.get("extinct", "0").strip() == "1"
            doubt = r.get("location_doubtful", "0").strip() == "1"
            if ext:
                continue
            e = surviving_by_powo[pid]
            tag = code + ("?" if doubt else "")
            if intro:
                e["areas_introducidas"].append(tag)
            else:
                e["areas_nativas"].append(tag)
                e["continentes_nativos"].add(r.get("continent_code_l1", "").strip())
                e["regiones_nativas"].add(r.get("region_code_l2", "").strip())

# 5. Load catalogo_2008_nombres_cuestionados.csv & especies_nuevas_bibliografia.csv (keyed by powo_id!)
powo_to_pid = {info["powo_id"]: pid for pid, info in surviving_by_powo.items()}
cat_cuest = collections.defaultdict(list)
with open(os.path.join(BASE, "data-curacion", "catalogo_2008_nombres_cuestionados.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(l for l in f if not l.startswith("#")):
        pw = (r.get("powo_id") or "").strip()
        if pw in powo_to_pid:
            cat_cuest[powo_to_pid[pw]].append(f"{r['clase']} (p. {r['pagina']}: {r['texto'][:120]})")

bib_desc = {}
with open(os.path.join(BASE, "data-curacion", "especies_nuevas_bibliografia.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(l for l in f if not l.startswith("#")):
        pw = (r.get("powo_id") or "").strip()
        if pw in powo_to_pid:
            bib_desc[powo_to_pid[pw]] = f"{r['decision']} ({r['obra']} p. {r['pagina']}: {r['nota_revision']})"

# 6. Scan gbif_venezuela_completa.zip -> occurrence.txt for ALL specimens of surviving candidates
CULT_RE = re.compile(r"\b(?:jard[ií]n\s+bot[aá]nico|botanical\s+garden|cultivad[ao]s?|cultivated|vivero|invernadero|greenhouse|arboretum|huerto)\b", re.I)
SP_CF_RE = re.compile(r"\b(?:sp\.|spp\.|cf\.|aff\.|indet\.)\b", re.I)

occ_by_powo = collections.defaultdict(list)
target_gids = set()
zp_full = os.path.join(BASE, "data-fuentes", "gbif_venezuela_completa.zip")

KEEP = [
    "gbifID", "institutionCode", "collectionCode", "catalogNumber", "occurrenceID", "references",
    "basisOfRecord", "establishmentMeans", "scientificName", "species", "verbatimIdentification",
    "identificationQualifier", "recordedBy", "recordNumber", "eventDate", "year",
    "stateProvince", "county", "municipality", "locality", "verbatimLocality", "habitat",
    "occurrenceRemarks", "decimalLatitude", "decimalLongitude", "coordinateUncertaintyInMeters",
    "elevation", "verbatimElevation", "typeStatus", "identifiedBy", "dateIdentified", "mediaType"
]

with zipfile.ZipFile(zp_full) as zf:
    with zf.open("occurrence.txt") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for row in leer_gbif.lector(t, "\t"):
            if not leer_gbif.es_registro_valido(row):
                continue
            sk = (row.get("speciesKey") or "").strip()
            ak = (row.get("acceptedTaxonKey") or "").strip()
            sp = norm_name(row.get("species"))
            pid = key_to_powo.get(sk) or key_to_powo.get(ak) or name_to_powo.get(sp)
            if not pid:
                continue
            slim = {c: (row.get(c) or "").strip() for c in KEEP}
            occ_by_powo[pid].append(slim)
            target_gids.add(slim["gbifID"])

print(f"Extraídos {len(target_gids)} registros GBIF de {len(occ_by_powo)} especies candidatas.")

# Also fetch multimedia & identification for target_gids (one pass each)
media_map = {}
ident_map = collections.defaultdict(list)
with zipfile.ZipFile(zp_full) as zf:
    with zf.open("multimedia.txt") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for row in leer_gbif.lector(t, "\t"):
            gid = (row.get("gbifID") or "").strip()
            if gid in target_gids and gid not in media_map:
                ident_u = (row.get("identifier") or "").strip()
                if ident_u:
                    media_map[gid] = ident_u
    with zf.open("verbatim/identification.txt") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for row in leer_gbif.lector(t, "\t"):
            gid = (row.get("gbifid") or row.get("gbifID") or "").strip()
            if gid in target_gids:
                ident_map[gid].append({
                    "sc": (row.get("scientificname") or "").strip(),
                    "by": (row.get("identifiedby") or "").strip(),
                    "dt": (row.get("dateidentified") or "").strip(),
                    "typ": (row.get("typestatus") or "").strip(),
                })

# 7. Score & rank surviving candidates
ranked = []
for pid, info in surviving_by_powo.items():
    recs = occ_by_powo.get(pid, [])
    # Filter out sp./cf./aff. and LIVING_SPECIMEN/cultivated for wild evidence count
    wild_recs = []
    cult_recs = []
    for r in recs:
        if r["identificationQualifier"] and SP_CF_RE.search(r["identificationQualifier"]):
            continue
        if SP_CF_RE.search(r["scientificName"]) or SP_CF_RE.search(r["verbatimIdentification"]):
            continue
        is_cult = (r["basisOfRecord"].upper() == "LIVING_SPECIMEN" or
                   r["establishmentMeans"].upper() in ("MANAGED", "CULTIVATED") or
                   bool(CULT_RE.search(r["locality"] + " " + r["verbatimLocality"] + " " + r["habitat"] + " " + r["occurrenceRemarks"])))
        if is_cult:
            cult_recs.append(r)
        else:
            wild_recs.append(r)

    insts = sorted({r["institutionCode"] or r["collectionCode"] for r in wild_recs if r["institutionCode"] or r["collectionCode"]})
    dets = sorted({r["identifiedBy"] for r in wild_recs if r["identifiedBy"]})
    states = sorted({r["stateProvince"] for r in wild_recs if r["stateProvince"]})
    has_loc = sum(1 for r in wild_recs if r["locality"] or r["verbatimLocality"])
    has_img = sum(1 for r in wild_recs if r["gbifID"] in media_map)
    # Distinct collector+number events
    events = set()
    for r in wild_recs:
        c = (r["recordedBy"] or "").split(",")[0].split(";")[0].strip().lower()[:15]
        n = (r["recordNumber"] or "").strip().lower()
        events.add((c, n) if n else (r["gbifID"],))

    areas_nat = sorted(set(info["areas_nativas"]))
    in_ve = any(a.rstrip("?") in ("VEN", "VNA") for a in areas_nat)
    in_vecino = any(a.rstrip("?") in PAISES_VECINOS for a in areas_nat)
    in_neot = bool(info["continentes_nativos"] & NEOTROPICO_CONT) or bool(info["regiones_nativas"] & NEOTROPICO_CONT)
    excl_cat = "; ".join(cat_cuest.get(pid, []))
    desc_bib = bib_desc.get(pid, "")

    # Evidence score for selecting top 100 best-supported candidates
    score = 0
    if len(wild_recs) > 0:
        score += min(len(events), 12) * 4
        score += min(len(insts), 8) * 3
        score += (15 if dets else 0) + min(len(dets), 5) * 3
        score += (25 if in_ve else (18 if in_vecino else (8 if in_neot else -40)))
        score += (5 if has_loc > 0 else 0)
        score += (3 if has_img > 0 else 0)
        if excl_cat and "excluida" in excl_cat:
            score -= 30
        if desc_bib and "excluir" in desc_bib:
            score -= 35

    ranked.append({
        "plant_name_id": pid,
        "powo_id": info["powo_id"],
        "nombre_wcvp": info["nombre_wcvp"],
        "autor": info["autor"],
        "familia": info["familia"],
        "nombres_gbif": info["nombres_gbif"],
        "areas_nativas": areas_nat,
        "areas_introducidas": sorted(set(info["areas_introducidas"])),
        "in_ve": in_ve, "in_vecino": in_vecino, "in_neot": in_neot,
        "n_total": len(recs), "n_wild": len(wild_recs), "n_cult": len(cult_recs),
        "n_events": len(events), "n_insts": len(insts), "insts": insts[:8],
        "n_dets": len(dets), "dets": dets[:5], "states": states[:8],
        "has_loc": has_loc, "has_img": has_img,
        "excluida_catalogo": excl_cat, "descartada_biblio": desc_bib,
        "score": score,
    })

ranked.sort(key=lambda x: (-x["score"], -x["n_events"], -x["n_dets"], x["nombre_wcvp"]))

with open(os.path.join(CACHE, "depuracion_resumen.json"), "w", encoding="utf-8") as f:
    json.dump({"stats": dict(stats), "n_candidatas_unicas": len(ranked), "top150": ranked[:150], "all_ranked": ranked}, f, ensure_ascii=False, indent=1)
with open(os.path.join(CACHE, "depuracion_2932.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["nombre_gbif", "gkey", "n_sin_coord", "clase", "powo_id", "nombre_wcvp"])
    w.writeheader()
    w.writerows(depuracion)
with open(os.path.join(CACHE, "candidatas_occ_all.json"), "w", encoding="utf-8") as f:
    json.dump({"occ": dict(occ_by_powo), "media": media_map, "ident": dict(ident_map)}, f, ensure_ascii=False)

print("\n=== TOP 30 CANDIDATAS CON MEJOR RESPALDO ===")
for i, c in enumerate(ranked[:30], 1):
    print(f"{i:2d}. {c['nombre_wcvp']:34s} ({c['powo_id']:10s}) sc={c['score']:3d} | wild={c['n_wild']:2d} ev={c['n_events']:2d} inst={c['n_insts']} dets={c['n_dets']} | vec={c['in_vecino']} neot={c['in_neot']} | cat={bool(c['excluida_catalogo'])} | det={c['dets'][:2]}")
print(f"\nCandidatas con >=1 wild, in_neot=True, no excluidas: {sum(1 for c in ranked if c['n_wild']>0 and c['in_neot'] and 'excluida' not in c['excluida_catalogo'] and 'excluir' not in c['descartada_biblio'])}")
print(f"Candidatas con >=2 eventos, dets>=1, in_neot=True: {sum(1 for c in ranked if c['n_events']>=2 and c['n_dets']>=1 and c['in_neot'])}")
