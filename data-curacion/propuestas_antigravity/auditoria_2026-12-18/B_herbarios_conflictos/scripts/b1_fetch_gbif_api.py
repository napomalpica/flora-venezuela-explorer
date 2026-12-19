import json
import socket
import time
from pathlib import Path
import requests

socket.setdefaulttimeout(15)

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "B_herbarios_conflictos"
CACHE_PATH = OUT / "b1_gbif_api_cache.json"

data = json.load(open(OUT / "b0_local_matched.json", encoding="utf-8"))
cache = json.load(open(CACHE_PATH, encoding="utf-8")) if CACHE_PATH.exists() else {}

def pick_gids(entry_specimens, fallback_ids_str, max_n=1):
    ids = []
    ranked = sorted(
        entry_specimens,
        key=lambda s: (bool(s.get("locality") or s.get("verbatimLocality")), bool(s.get("catalogNumber")), bool(s.get("recordedBy"))),
        reverse=True,
    )
    for s in ranked:
        gid = (s.get("gbifID") or "").strip()
        if gid and gid not in ids:
            ids.append(gid)
        if len(ids) >= max_n:
            break
    if not ids:
        for gid in (fallback_ids_str or "").split():
            if gid.strip() and gid.strip() not in ids:
                ids.append(gid.strip())
            if len(ids) >= max_n:
                break
    return ids

target_gids = []
for item in data["pendientes"]:
    for gid in pick_gids(item["specimens"], item["group"].get("gbif_ids", ""), 1):
        if gid not in target_gids:
            target_gids.append(gid)
for item in data["auto60"]:
    for gid in pick_gids(item["specimens"], item["group"].get("gbif_ids", ""), 1):
        if gid not in target_gids:
            target_gids.append(gid)
for item in data["nicho"]:
    for gid in pick_gids(item["specimens"], item["point"].get("gbif_ids", ""), 1):
        if gid not in target_gids:
            target_gids.append(gid)

todo = [g for g in target_gids if g not in cache]
print(f"Total representative gbifIDs: {len(target_gids)} | Cached: {len(target_gids)-len(todo)} | To fetch: {len(todo)}", flush=True)

KEEP_API = [
    "key", "gbifID", "occurrenceID", "catalogNumber", "institutionCode", "collectionCode",
    "datasetKey", "publishingOrgKey", "basisOfRecord", "scientificName", "species",
    "identifiedBy", "dateIdentified", "typeStatus",
    "recordedBy", "recordNumber", "eventDate", "year",
    "country", "countryCode", "stateProvince", "county", "municipality",
    "locality", "verbatimLocality", "elevation", "verbatimElevation",
    "decimalLatitude", "decimalLongitude", "coordinateUncertaintyInMeters",
    "references", "occurrenceRemarks", "habitat", "fieldNotes", "issues",
]

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/1.0 (read-only herbarium audit)"})

ok = 0
err = 0
for idx, gid in enumerate(todo, 1):
    t0 = time.monotonic()
    url = f"https://api.gbif.org/v1/occurrence/{gid}"
    try:
        r = sess.get(url, timeout=(8, 12))
        if r.status_code == 200:
            obj = r.json()
            rec = {k: obj.get(k) for k in KEEP_API if obj.get(k) is not None}
            imgs = []
            for m in obj.get("media") or []:
                if isinstance(m, dict):
                    ident = m.get("identifier") or m.get("references")
                    if ident:
                        imgs.append(ident)
            if imgs:
                rec["media_urls"] = imgs[:3]
            cache[gid] = rec
            ok += 1
        else:
            cache[gid] = {"error": f"HTTP {r.status_code}"}
            err += 1
    except Exception as e:
        cache[gid] = {"error": str(e)[:120]}
        err += 1

    if idx % 20 == 0 or idx == len(todo):
        with open(CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False)
        print(f"  Progress: {idx}/{len(todo)} (ok={ok}, err={err})", flush=True)

    elapsed = time.monotonic() - t0
    if elapsed < 1.02:
        time.sleep(1.02 - elapsed)

print(f"DONE: fetched {ok} ok, {err} err. Total cached: {len(cache)}", flush=True)
