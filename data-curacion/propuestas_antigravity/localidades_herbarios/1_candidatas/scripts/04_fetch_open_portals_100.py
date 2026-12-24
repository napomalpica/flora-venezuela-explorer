"""
04_fetch_open_portals_100.py
Consulta fichas abiertas de los portales de herbarios (P, Naturalis, Harvard HUH, JACQ/B/WU,
Symbiota, speciesLink, M) para los 286 ejemplares de las 100 candidatas, respetando >= 1.15 s
por dominio. NO toca portales bloqueados (K, NY, RB, G) ni descarga imagenes.
Guarda en 1_candidatas/cache/open_portals_100.json.
"""
import collections
import json
import os
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request

socket.setdefaulttimeout(12)
BASE = r"C:\proyectos\portal_web_flora_venezuela"
CACHE = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "1_candidatas", "cache")

with open(os.path.join(CACHE, "top100_selected.json"), encoding="utf-8") as f:
    sel = json.load(f)

CACHE_FILE = os.path.join(CACHE, "open_portals_100.json")
if os.path.exists(CACHE_FILE):
    with open(CACHE_FILE, encoding="utf-8") as f:
        pcache = json.load(f)
else:
    pcache = {}

HEADERS = {
    "User-Agent": "FloraVascularVenezuelaAudit/1.0 (botanical curation; <=1 req/s)",
    "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
}
last_hit = {}

def get_open_url(r):
    ref = (r.get("references") or "").strip()
    oid = (r.get("occurrenceID") or "").strip()
    for s in (ref, oid):
        sl = s.lower()
        # Skip blocked portals
        if any(b in sl for b in ("specimens.kew.org", "sweetgum.nybg.org", "reflora.jbrj.gov.br", "geneve.ch", "gbif.ch", "n2t.net/ark:/65665", "tropicos.org", "botanicalcollections.be")):
            return None, None
        if "coldb.mnhn.fr/catalognumber/mnhn/p/" in sl:
            bc = s.rstrip("/").split("/")[-1].lower()
            return f"https://science.mnhn.fr/institution/mnhn/collection/p/item/{bc}", "MNHN (P)"
        if "data.biodiversitydata.nl/naturalis/specimen/" in sl:
            return s, "Naturalis"
        if "data.huh.harvard.edu/" in sl:
            return s.replace("/image", ""), "Harvard"
        if "jacq.org/" in sl or "herbarium.bgbm.org/" in sl:
            return s, "JACQ/B"
        if any(d in sl for d in ("midatlanticherbaria.org", "midwestherbaria.org", "cch2.org", "bellatlas.umn.edu", "specieslink.net", "biocase.snsb.info", "swbiodiversity.org", "sernecportal.org", "pteridoportal.org")):
            return s, "Symbiota/Other"
    return None, None

def fetch(url):
    host = urllib.parse.urlparse(url).netloc.lower()
    wait = 1.15 - (time.time() - last_hit.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    last_hit[host] = time.time()
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            raw = resp.read(200000).decode("utf-8", "replace")
            if raw.lstrip().startswith(("{", "[")):
                return {"status": resp.status, "final_url": resp.geturl(), "json": raw[:6000]}
            body = re.sub(r"<script[^>]*>.*?</script>", " ", raw, flags=re.I | re.S)
            body = re.sub(r"<style[^>]*>.*?</style>", " ", body, flags=re.I | re.S)
            body = re.sub(r"<[^>]+>", " ", body)
            body = re.sub(r"\s+", " ", body).strip()
            return {"status": resp.status, "final_url": resp.geturl(), "text": body[:3000]}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "error": str(e)}
    except Exception as e:
        return {"status": -1, "error": str(e)}

# Collect open URLs
queue = []
for powo, recs in sel["selected_specs"].items():
    for r in recs:
        url, grp = get_open_url(r)
        if url:
            queue.append((r["gbifID"], url, grp))

print(f"Open museum portal URLs to fetch: {len(queue)}", flush=True)
done = 0
counts = collections.Counter()
for gid, url, grp in queue:
    if gid in pcache:
        counts[(grp, pcache[gid]["result"].get("status"))] += 1
        continue
    res = fetch(url)
    pcache[gid] = {"url": url, "grupo": grp, "result": res}
    counts[(grp, res.get("status"))] += 1
    done += 1
    if done % 10 == 0 or done == len(queue):
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(pcache, f, ensure_ascii=False, indent=1)
        print(f"  progress: {done}/{len(queue)} fetched", flush=True)

with open(CACHE_FILE, "w", encoding="utf-8") as f:
    json.dump(pcache, f, ensure_ascii=False, indent=1)
print("Summary:", dict(counts), flush=True)
