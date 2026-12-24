"""
10_search_non_gbif_portals.py
Busca ejemplares adicionales de las 30 especies piloto que puedan no estar en gbif_venezuela_completa.zip:
1) Naturalis API v2 (https://api.biodiversitydata.nl/v2/specimen/query)
2) GBIF API con q=Venezuela (para atrapar ejemplares venezolanos sin countryCode=VE)
3) JACQ API / busqueda publica (si responde JSON)
Respeta >= 1.1 s entre consultas al mismo dominio. Solo lectura.
"""
import json
import os
import socket
import time
import urllib.parse
import urllib.request

socket.setdefaulttimeout(12)

BASE = r"C:\proyectos\portal_web_flora_venezuela"
CACHE = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "cache")

with open(os.path.join(CACHE, "pilot_gbif_full.json"), encoding="utf-8") as f:
    pdata = json.load(f)

known_gids = set(pdata["occurrence"].keys())
known_barcodes = {(o.get("catalogNumber") or "").strip().lower() for o in pdata["occurrence"].values() if o.get("catalogNumber")}

last_hit = {}
HEADERS = {"User-Agent": "FloraVenezuelaAudit/1.0 (botanical curation; <=1 req/s)", "Accept": "application/json"}

def get_json(url):
    host = urllib.parse.urlparse(url).netloc.lower()
    wait = 1.15 - (time.time() - last_hit.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    last_hit[host] = time.time()
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            return resp.status, json.loads(resp.read(300000).decode("utf-8", "replace"))
    except Exception as e:
        return -1, str(e)

extra_gbif = {}
extra_naturalis = {}

for sp in pdata["pilot_30"]:
    nm = sp["nombre"].replace("× ", "").replace("×", "")
    powo = sp["powo_id"]
    # 1. GBIF search with q=Venezuela (catches missing countryCode=VE or newly added records)
    q = urllib.parse.urlencode({"scientificName": nm, "q": "Venezuela", "limit": 20})
    st, res = get_json(f"https://api.gbif.org/v1/occurrence/search?{q}")
    if st == 200 and isinstance(res, dict):
        new_hits = []
        for r in res.get("results", []):
            gid = str(r.get("gbifID", ""))
            if gid not in known_gids:
                new_hits.append({
                    "gbifID": gid,
                    "inst": r.get("institutionCode") or r.get("collectionCode") or "",
                    "cat": r.get("catalogNumber", ""),
                    "country": r.get("countryCode", ""),
                    "stateProvince": r.get("stateProvince", ""),
                    "locality": r.get("locality", ""),
                    "recordedBy": r.get("recordedBy", ""),
                    "recordNumber": r.get("recordNumber", ""),
                    "eventDate": r.get("eventDate", ""),
                    "lat": r.get("decimalLatitude"),
                    "lon": r.get("decimalLongitude"),
                    "basisOfRecord": r.get("basisOfRecord", ""),
                    "scientificName": r.get("scientificName", ""),
                    "references": r.get("references") or r.get("occurrenceID", ""),
                })
        if new_hits:
            extra_gbif[nm] = new_hits
            print(f"  [GBIF extra] {nm}: {len(new_hits)} new hits", flush=True)

    # 2. Naturalis API v2 search (country=Venezuela)
    parts = nm.split()
    if len(parts) >= 2:
        nq = urllib.parse.urlencode({
            "identifications.defaultClassification.genus": parts[0],
            "identifications.defaultClassification.specificEpithet": parts[1],
            "gatheringEvent.country": "Venezuela",
            "_size": 10
        })
        st2, res2 = get_json(f"https://api.biodiversitydata.nl/v2/specimen/query?{nq}")
        if st2 == 200 and isinstance(res2, dict) and res2.get("resultSet"):
            nhits = []
            for item in res2["resultSet"]:
                doc = item.get("item", {})
                uid = (doc.get("unitID") or "").strip()
                if uid.lower() not in known_barcodes:
                    nhits.append({
                        "unitID": uid,
                        "unitGUID": doc.get("unitGUID", ""),
                        "collectorsFieldNumber": doc.get("collectorsFieldNumber", ""),
                        "gatheringEvent": doc.get("gatheringEvent", {}),
                        "identifications": [x.get("scientificName", {}).get("fullScientificNameString") for x in doc.get("identifications", [])],
                    })
            if nhits:
                extra_naturalis[nm] = nhits
                print(f"  [Naturalis extra] {nm}: {len(nhits)} new hits", flush=True)

out = {"extra_gbif": extra_gbif, "extra_naturalis": extra_naturalis}
with open(os.path.join(CACHE, "extra_portal_search.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(f"Done. extra_gbif species={len(extra_gbif)}, extra_naturalis species={len(extra_naturalis)}")
