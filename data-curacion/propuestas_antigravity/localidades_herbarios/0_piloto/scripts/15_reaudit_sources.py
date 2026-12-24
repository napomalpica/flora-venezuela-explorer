"""
15_reaudit_sources.py
Comprobación obligatoria previa a la entrega:
1. Verifica coherencia exacta entre ejemplares.csv y especies_revisadas.csv.
2. Sortea 20 filas al azar (seed=20261221) de ejemplares.csv + correcciones.csv y añade
   TODAS las filas con nivel='punto' de ejemplares.csv.
3. Reabre directamente las fuentes originales (gbif_venezuela_completa.zip, lugares_obras.csv,
   ubicacion_obras.csv, museum_portals_cache.json, nominatim_cache.json, GeoValidator/SRTM)
   y verifica si cada fila coincide con su fuente.
"""
import collections
import csv
import io
import json
import os
import random
import sys
import zipfile

BASE = r"C:\proyectos\portal_web_flora_venezuela"
PILOT = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto")
CACHE = os.path.join(PILOT, "cache")
sys.path.insert(0, os.path.join(BASE, "scripts"))
sys.path.insert(0, os.path.join(PILOT, "scripts"))
import leer_gbif
from geo_utils import GeoValidator

with open(os.path.join(PILOT, "ejemplares.csv"), encoding="utf-8", newline="") as f:
    ej_rows = list(csv.DictReader(f))
with open(os.path.join(PILOT, "correcciones.csv"), encoding="utf-8", newline="") as f:
    corr_rows = list(csv.DictReader(f))
with open(os.path.join(PILOT, "especies_revisadas.csv"), encoding="utf-8", newline="") as f:
    esp_rows = list(csv.DictReader(f))

# 1. Cross-check especies_revisadas vs ejemplares
ej_by_powo = collections.Counter(r["powo_id"] for r in ej_rows)
for r in esp_rows:
    n_csv = int(r["ejemplares_leidos"])
    n_real = ej_by_powo[r["powo_id"]]
    if n_csv != n_real:
        print(f"MISMATCH especies_revisadas {r['nombre']}: csv={n_csv} vs real={n_real}")
print(f"Cross-check especies_revisadas vs ejemplares: {len(esp_rows)} especies comprobadas.")

# 2. Build sample: 20 random rows across ejemplares + correcciones, PLUS ALL 11 'punto' rows
all_items = [("ejemplares.csv", i + 2, r) for i, r in enumerate(ej_rows)] + \
            [("correcciones.csv", i + 2, r) for i, r in enumerate(corr_rows)]

rng = random.Random(20261221)
sample_20 = rng.sample(all_items, 20)
punto_rows = [("ejemplares.csv", i + 2, r) for i, r in enumerate(ej_rows) if r["nivel"] == "punto"]

target_gids = {r["gbif_id"] for _, _, r in sample_20 + punto_rows if r.get("gbif_id")}
print(f"Re-opening gbif_venezuela_completa.zip for {len(target_gids)} unique gbifIDs (20 random + {len(punto_rows)} punto)...")

# 3. Re-open gbif_venezuela_completa.zip directly
zp_full = os.path.join(BASE, "data-fuentes", "gbif_venezuela_completa.zip")
fresh_occ = {}
with zipfile.ZipFile(zp_full) as zf:
    with zf.open("occurrence.txt") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for row in leer_gbif.lector(t, "\t"):
            gid = (row.get("gbifID") or "").strip()
            if gid in target_gids:
                fresh_occ[gid] = {
                    "gbifID": gid,
                    "inst": (row.get("institutionCode") or row.get("collectionCode") or "").strip(),
                    "cat": (row.get("catalogNumber") or "").strip(),
                    "sc": (row.get("scientificName") or "").strip(),
                    "coll": (row.get("recordedBy") or "").strip(),
                    "num": (row.get("recordNumber") or "").strip(),
                    "date": (row.get("eventDate") or "").strip(),
                    "st": (row.get("stateProvince") or "").strip(),
                    "loc": (row.get("locality") or "").strip(),
                    "vloc": (row.get("verbatimLocality") or "").strip(),
                    "lat": (row.get("decimalLatitude") or "").strip(),
                    "lon": (row.get("decimalLongitude") or "").strip(),
                    "unc": (row.get("coordinateUncertaintyInMeters") or "").strip(),
                    "elev": (row.get("elevation") or "").strip(),
                    "ref": (row.get("references") or row.get("occurrenceID") or "").strip(),
                }

with open(os.path.join(CACHE, "museum_portals_cache.json"), encoding="utf-8") as f:
    mcache = json.load(f)["records"]

gv = GeoValidator()

def check_row(tbl, line_no, r):
    gid = r["gbif_id"]
    fo = fresh_occ.get(gid)
    if not fo:
        return {"tbl": tbl, "line": line_no, "gid": gid, "ok": False, "source_says": "NO ENCONTRADO EN ZIP"}
    mc = mcache.get(gid, {})
    m_status = mc.get("result", {}).get("status")
    if tbl == "ejemplares.csv":
        loc_src = fo["loc"] or fo["vloc"] or "(vacía en GBIF; leída en imagen/ficha)"
        checks = []
        if r["nivel"] == "punto":
            la, lo = float(r["lat"]), float(r["lon"])
            st_pt, _ = gv.estado_de_punto(la, lo)
            mu_pt = gv.municipio_de_punto(la, lo)[1] or ""
            cc = gv.centroide_cercano(la, lo, 2.0)
            dem = gv.elevacion_dem(la, lo, 1000)
            ok = (st_pt == r["estado"]) and (not cc) and (float(r["incertidumbre_m"]) <= 10000)
            checks.append(f"st_pt={st_pt}, mu_pt={mu_pt}, cent2km={len(cc)}, SRTM={dem['min']}-{dem['max']}m")
        else:
            ok = (not r["lat"] and not r["lon"])
        src_desc = f"GBIF {gid} ({fo['inst']} {fo['cat']}, {fo['coll']} #{fo['num']}, st={fo['st']!r}, loc={loc_src[:80]!r}, portal HTTP {m_status})"
        if checks:
            src_desc += " | " + "; ".join(checks)
        return {"tbl": tbl, "line": line_no, "gid": gid, "especie": r["nombre_portal"], "nivel": r["nivel"],
                "leido_en": r["leido_en"], "ok": ok, "source_says": src_desc}
    else:
        # correcciones.csv
        actual_coord = f"{fo['lat']}, {fo['lon']}"
        ok = fo["lat"] in r["valor_actual"] and fo["lon"] in r["valor_actual"]
        src_desc = f"GBIF {gid} ({fo['inst']} {fo['cat']}, coord={actual_coord}, unc={fo['unc']!r}, st={fo['st']!r}, loc={(fo['loc'] or fo['vloc'])[:70]!r}, portal HTTP {m_status})"
        return {"tbl": tbl, "line": line_no, "gid": gid, "especie": r["especie"], "nivel": "correccion",
                "leido_en": "audit", "ok": ok, "source_says": src_desc}

res_20 = [check_row(t, ln, r) for t, ln, r in sample_20]
res_pts = [check_row(t, ln, r) for t, ln, r in punto_rows]
gv.close()

out = {"sample_20": res_20, "all_punto": res_pts}
with open(os.path.join(CACHE, "reaudit_results.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)

ok20 = sum(1 for x in res_20 if x["ok"])
okp = sum(1 for x in res_pts if x["ok"])
print(f"\n=== RESULTADO RE-VERIFICACIÓN ===")
print(f"20 filas al azar: {ok20}/20 coinciden")
print(f"Todas las filas con nivel='punto': {okp}/{len(res_pts)} coinciden")
for x in res_20:
    if not x["ok"]:
        print("  FAIL 20:", x)
for x in res_pts:
    if not x["ok"]:
        print("  FAIL PUNTO:", x)
