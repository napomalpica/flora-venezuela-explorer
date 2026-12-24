"""
07_local_dups_and_toponyms.py
Solo lectura sobre el repositorio; escribe en 0_piloto/cache/local_dups_and_wcvp.json.
1. Busca duplicados exactos por numero de colecta en gbif_venezuela_completa.zip para los
   ejemplares piloto y los 20 puntos del portal (por ejemplo Pursell 8603/8066, Steyermark 127899,
   Boom 9511, Ramirez 2069, Foldats 7081, Wessels Boer 2106, Milliken 139, Castillo 5740, etc.).
2. Verifica en wcvp (3).zip la sinonimia exacta de nombres llamativos (p. ej. Croton guildingii
   subsp. tiarensis vs Croton lagunillae, Croton marcuzzianus, etc.) y revisa protologos_ubicacion.csv
   para las 30 especies piloto.
3. Revisa lugares_obras.csv y lugares_mapa.csv para los toponimos de las etiquetas del piloto.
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
CACHE = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "cache")
sys.path.insert(0, os.path.join(BASE, "scripts"))
import leer_gbif

with open(os.path.join(CACHE, "pilot_gbif_full.json"), encoding="utf-8") as f:
    pdata = json.load(f)

occ = pdata["occurrence"]

# Target collector numbers to search for duplicates in gbif_venezuela_completa.zip
TARGET_NUMS = {
    # Portal 20
    "8603": "pursell",
    "8066": "pursell",
    "127899": "steyermark",
    "2106": "wessels",
    "139": "milliken",
    "9511": "boom",
    "2069": "ramirez",
    "7081": "foldats",
    "5740": "castillo",
    "2737": "aymard",
    "27604": "fernandez",
    "34943": "fernandez",
    "1834": "milano",
    "17": "miller",
    "40": "williams",
    # Pilot 30
    "116": "funck",
    "1493": "funck",
    "1590": "funck",
    "2825": "davidse",
    "4433": "davidse",
    "88355": "steyermark",
    "88335": "steyermark",
    "223": "schulz",
    "633": "ruiz",
    "103550": "steyermark",
    "97217": "steyermark",
    "5955": "pittier",
    "5455": "pittier",
    "2139": "fendler",
    "6591": "wingfield",
    "97257": "steyermark",
    "12223": "pittier",
    "99-03415": "grant",
    "99-03411": "grant",
    "2542": "aristeguieta",
    "352": "huber",
    "106762": "steyermark",
    "9911": "pittier",
    "6218": "pittier",
    "100": "allart",
    "1792": "cardozo",
    "855": "tate",
    "820": "dunsterville",
    "13854": "morillo",
    "1274": "riina",
    "328": "rico",
    "365": "rico",
}

def norm(s):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return t

dups = collections.defaultdict(list)
zp_full = os.path.join(BASE, "data-fuentes", "gbif_venezuela_completa.zip")

with zipfile.ZipFile(zp_full) as zf:
    with zf.open("occurrence.txt") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for row in leer_gbif.lector(t, "\t"):
            rn = (row.get("recordNumber") or "").strip()
            # extract numeric/core part
            rn_clean = rn.replace("HNV ", "").strip()
            hit_key = None
            if rn in TARGET_NUMS:
                hit_key = rn
            elif rn_clean in TARGET_NUMS:
                hit_key = rn_clean
            else:
                # check last token (e.g. "Steyermark, JA 88335")
                parts = rn.split()
                if parts and parts[-1] in TARGET_NUMS:
                    hit_key = parts[-1]
            if not hit_key:
                continue
            rb = norm(row.get("recordedBy")) + " " + norm(rn)
            want_coll = TARGET_NUMS[hit_key]
            if want_coll in rb or (want_coll == "foldats" and "foldot" in rb):
                dups[f"{want_coll}#{hit_key}"].append({
                    "gbifID": row.get("gbifID", ""),
                    "inst": row.get("institutionCode") or row.get("collectionCode") or "",
                    "cat": row.get("catalogNumber", ""),
                    "species": row.get("species", ""),
                    "scientificName": row.get("scientificName", ""),
                    "recordedBy": row.get("recordedBy", ""),
                    "recordNumber": rn,
                    "eventDate": row.get("eventDate", ""),
                    "stateProvince": row.get("stateProvince", ""),
                    "county": row.get("county", ""),
                    "municipality": row.get("municipality", ""),
                    "locality": row.get("locality", ""),
                    "verbatimLocality": row.get("verbatimLocality", ""),
                    "lat": row.get("decimalLatitude", ""),
                    "lon": row.get("decimalLongitude", ""),
                    "unc": row.get("coordinateUncertaintyInMeters", ""),
                    "elev": row.get("elevation", ""),
                    "identifiedBy": row.get("identifiedBy", ""),
                    "dateIdentified": row.get("dateIdentified", ""),
                    "ref": row.get("references") or row.get("occurrenceID", ""),
                })

# Check protologos_ubicacion.csv for our 30 species
pilot_powos = {sp["powo_id"] for sp in pdata["pilot_30"]}
prot_hits = []
prot_path = os.path.join(BASE, "data-curacion", "protologos_ubicacion.csv")
if os.path.exists(prot_path):
    with open(prot_path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(l for l in f if not l.startswith("#")):
            if r.get("powo_id", "").strip() in pilot_powos:
                prot_hits.append(r)

# Check WCVP for Croton lagunillae & other interesting taxa
wcvp_check = {}
wcvp_zip = os.path.join(BASE, "data-wcvp", "wcvp (3).zip")
if os.path.exists(wcvp_zip):
    targets_wcvp = {
        "croton lagunillae", "croton guildingii subsp. tiarensis", "croton marcuzzianus",
        "cassia cultrifolia", "chamaecrista cultrifolia", "alsophila leucolepis",
        "physurus pittieri", "physurus hyphaematicus", "aspidogyne hyphaematica",
        "neokoehleria minuta", "elleanthus aurantiacus", "elleanthus galipanensis",
        "cnidoscolus kunthianus", "cnidoscolus fimbriatus", "pothos angustatus",
        "anthurium angustatum", "besleria ardens", "brassavola retusa",
    }
    with zipfile.ZipFile(wcvp_zip) as zf:
        nm_file = next(n for n in zf.namelist() if "wcvp_names" in n.lower())
        with zf.open(nm_file) as raw:
            t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
            for r in csv.DictReader(t, delimiter="|"):
                tn = (r.get("taxon_name") or "").lower().strip()
                if tn in targets_wcvp or r.get("plant_name_id") in ("77221317-1",):
                    wcvp_check.setdefault(tn, []).append({
                        "plant_name_id": r.get("plant_name_id"),
                        "taxon_status": r.get("taxon_status"),
                        "accepted_plant_name_id": r.get("accepted_plant_name_id"),
                        "taxon_authors": r.get("taxon_authors"),
                        "geographic_area": r.get("geographic_area"),
                    })

# Also resolve accepted_plant_name_id names for those
acc_ids = {x["accepted_plant_name_id"] for v in wcvp_check.values() for x in v if x["accepted_plant_name_id"]}
acc_names = {}
if os.path.exists(wcvp_zip) and acc_ids:
    with zipfile.ZipFile(wcvp_zip) as zf:
        nm_file = next(n for n in zf.namelist() if "wcvp_names" in n.lower())
        with zf.open(nm_file) as raw:
            t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
            for r in csv.DictReader(t, delimiter="|"):
                pid = r.get("plant_name_id")
                if pid in acc_ids:
                    acc_names[pid] = f"{r.get('taxon_name')} {r.get('taxon_authors')} ({r.get('taxon_status')})"

out = {
    "duplicates": dict(dups),
    "protologos_hits": prot_hits,
    "wcvp_check": wcvp_check,
    "wcvp_accepted": acc_names,
}
with open(os.path.join(CACHE, "local_dups_and_wcvp.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)

print(f"Found duplicate groups: {len(dups)}")
for k, v in sorted(dups.items()):
    if len(v) > 1 or k.startswith(("pursell", "steyermark#127899", "boom", "ramirez", "foldats", "wessels", "milliken", "castillo")):
        print(f"  {k:22s}: n={len(v)} | insts={collections.Counter(x['inst'] for x in v).most_common(5)}")
        for x in v[:4]:
            print(f"      gid={x['gbifID']} {x['inst']:6s} {x['species']:28s} st={x['stateProvince']!r} coord=({x['lat']},{x['lon']}) loc={x['locality'][:65]!r}")

print(f"\nProtologos hits for 30 pilot species: {len(prot_hits)}")
for p in prot_hits:
    print(" ", p.get("nombre_aceptado"), p.get("estados"), p.get("localidad")[:80], "|", p.get("cita"))

print("\nWCVP check:")
for tn, rows in sorted(wcvp_check.items()):
    for x in rows:
        print(f"  {tn:38s} -> {x['taxon_status']:10s} acc={acc_names.get(x['accepted_plant_name_id'], x['accepted_plant_name_id'])}")
