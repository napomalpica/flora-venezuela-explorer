import json
import socket
import time
from pathlib import Path
import requests

socket.setdefaulttimeout(15)

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "C_herbarios_identificaciones"
CACHE_PATH = OUT / "c2_gbif_api_cache.json"

triage = json.load(open(OUT / "c1_triage.json", encoding="utf-8"))["triage"]
cache = json.load(open(CACHE_PATH, encoding="utf-8")) if CACHE_PATH.exists() else {}

# Select priority species (ALL REDET_DUP, CULTIVATED, FOREIGN, TYPE, OLD_WORLD_ONLY, POR_CONFIRMAR with a GBIF specimen)
priority = [
    x for x in triage
    if x["n_gbif"] > 0 and (
        "REDET_DUP" in x["flags"]
        or "OLD_WORLD_ONLY" in x["flags"]
        or "CULTIVATED" in x["flags"]
        or "FOREIGN" in x["flags"]
        or "TYPE" in x["flags"]
        or "POR_CONFIRMAR" in x["flags"]
    )
]

# Pick 1 primary GBIF ID per priority species (for REDET_DUP, pick the exact redetermined lvl3 GBIF ID!)
target_gids = []
for x in priority:
    chosen = ""
    if x["redets"]:
        for rd in x["redets"]:
            g = str(rd.get("lvl3_gbif") or "").strip()
            if g.isdigit() and len(g) >= 7:
                chosen = g
                break
    if not chosen:
        # Prefer TYPE specimen, then specimen with catalogNumber + recordedBy
        gbif_specs = [s for s in x["specimens"] if s.get("_src") == "GBIF" and s.get("gbifID")]
        gbif_specs.sort(key=lambda s: (bool(s.get("typeStatus")), bool(s.get("identifiedBy")), bool(s.get("catalogNumber"))), reverse=True)
        if gbif_specs:
            chosen = str(gbif_specs[0]["gbifID"]).strip()
    if chosen and chosen not in target_gids:
        target_gids.append(chosen)

todo = [g for g in target_gids if g not in cache]
print(f"Priority Level-3 species: {len(priority)} | Unique GBIF IDs: {len(target_gids)} | Cached: {len(target_gids)-len(todo)} | To fetch: {len(todo)}", flush=True)

KEEP_API = [
    "key", "gbifID", "occurrenceID", "catalogNumber", "institutionCode", "collectionCode",
    "basisOfRecord", "scientificName", "species", "acceptedScientificName",
    "identifiedBy", "dateIdentified", "identificationRemarks", "identificationQualifier",
    "typeStatus", "recordedBy", "recordNumber", "eventDate", "year",
    "country", "countryCode", "stateProvince", "locality", "verbatimLocality",
    "elevation", "verbatimElevation", "decimalLatitude", "decimalLongitude",
    "references", "occurrenceRemarks", "habitat", "issues",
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

    if idx % 25 == 0 or idx == len(todo):
        with open(CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False)
        print(f"  Progress: {idx}/{len(todo)} (ok={ok}, err={err})", flush=True)

    elapsed = time.monotonic() - t0
    if elapsed < 1.02:
        time.sleep(1.02 - elapsed)

print(f"DONE: fetched {ok} ok, {err} err. Total cached: {len(cache)}", flush=True)
