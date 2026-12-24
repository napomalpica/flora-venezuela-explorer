"""
02_fetch_open_1b.py
Consulta las fichas abiertas de museos (MNHN, Naturalis API v2, Harvard kiki, JACQ/B, Symbiota)
para los ejemplares recuperados en Fase 1b (cache/fase1b_raw.json), priorizando las 9 endémicas
y los ejemplares tipo, respetando >= 1.15 s por dominio y sin rodear bloqueos (K/NY/RB/G).
Guarda en 1b_nombre_antiguo/cache/open_portals_1b.json.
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
CACHE = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "1b_nombre_antiguo", "cache")

with open(os.path.join(CACHE, "fase1b_raw.json"), encoding="utf-8") as f:
    raw = json.load(f)

CACHE_FILE = os.path.join(CACHE, "open_portals_1b.json")
pcache = json.load(open(CACHE_FILE, encoding="utf-8")) if os.path.exists(CACHE_FILE) else {}

HEADERS = {
    "User-Agent": "FloraVascularVenezuelaAudit/1.0 (botanical curation; <=1 req/s)",
    "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
}
last_hit = {}

def get_open_url(o):
    ref = (o.get("references") or "").strip()
    oid = (o.get("occurrenceID") or "").strip()
    bc = (o.get("catalogNumber") or "").strip()
    ic = (o.get("institutionCode") or "").strip().upper()
    cc = (o.get("collectionCode") or "").strip().upper()
    for s in (ref, oid):
        sl = s.lower()
        if any(b in sl for b in ("specimens.kew.org", "sweetgum.nybg.org", "reflora.jbrj.gov.br", "geneve.ch", "gbif.ch", "tropicos.org", "n2t.net/ark:/65665", "botanicalcollections.be")):
            return None, None
        if "coldb.mnhn.fr/catalognumber/mnhn/p/" in sl:
            b = s.rstrip("/").split("/")[-1].lower()
            return f"https://science.mnhn.fr/institution/mnhn/collection/p/item/{b}", "MNHN (P)"
        if "data.biodiversitydata.nl/naturalis/specimen/" in sl:
            b = s.rstrip("/").split("/")[-1]
            return f"https://api.biodiversitydata.nl/v2/specimen/findByUnitID/{b}", "Naturalis"
        if "data.huh.harvard.edu/" in sl and bc:
            bc_num = bc.replace("barcode-", "").strip()
            return f"https://kiki.huh.harvard.edu/databases/specimen_search.php?mode=details&barcode={bc_num}", "Harvard"
        if "jacq.org/" in sl or "herbarium.bgbm.org/" in sl:
            return s, "JACQ/B"
        if any(d in sl for d in ("midatlanticherbaria.org", "midwestherbaria.org", "cch2.org", "bellatlas.umn.edu", "specieslink.net", "biocase.snsb.info", "swbiodiversity.org", "sernecportal.org", "pteridoportal.org", "torcherbaria.org")):
            return s, "Symbiota/Other"
    if (ic == "MNHN" or cc == "P") and bc.upper().startswith("P0"):
        return f"https://science.mnhn.fr/institution/mnhn/collection/p/item/{bc.lower()}", "MNHN (P)"
    if ic == "BOTANY" and bc.startswith(("L.", "U.", "WAG.")):
        return f"https://api.biodiversitydata.nl/v2/specimen/findByUnitID/{bc}", "Naturalis"
    if ic in ("AMES", "GH", "A") and bc.replace("barcode-", "").strip().isdigit():
        return f"https://kiki.huh.harvard.edu/databases/specimen_search.php?mode=details&barcode={bc.replace('barcode-', '').strip()}", "Harvard"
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
            raw_b = resp.read(200000).decode("utf-8", "replace")
            if raw_b.lstrip().startswith(("{", "[")):
                return {"status": resp.status, "final_url": resp.geturl(), "json": raw_b[:6000]}
            body = re.sub(r"<script[^>]*>.*?</script>", " ", raw_b, flags=re.I | re.S)
            body = re.sub(r"<style[^>]*>.*?</style>", " ", body, flags=re.I | re.S)
            body = re.sub(r"<[^>]+>", " ", body)
            body = re.sub(r"\s+", " ", body).strip()
            return {"status": resp.status, "final_url": resp.geturl(), "text": body[:3000]}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "error": str(e)}
    except Exception as e:
        return {"status": -1, "error": str(e)}

# Prioritize endemics & types first, cap at 55 open URLs (up to 3 per species) to keep runtime fast
hits = raw["valid_hits"]
hits_sorted = sorted(hits, key=lambda h: (0 if h["entry"]["endemica"] else 1, 0 if h["occ"].get("typeStatus") else 1, h["gbif_id"]))
queue = []
seen_g = set()
sp_open_cnt = collections.Counter()
for h in hits_sorted:
    gid = h["gbif_id"]
    if gid in seen_g:
        continue
    pw = h["entry"]["powo_id"]
    if sp_open_cnt[pw] >= 3:
        continue
    u, grp = get_open_url(h["occ"])
    if u:
        seen_g.add(gid)
        sp_open_cnt[pw] += 1
        queue.append((gid, u, grp))
    if len(queue) >= 55:
        break

print(f"Open museum URLs to fetch for Phase 1b: {len(queue)}", flush=True)
counts = collections.Counter()
for idx, (gid, u, grp) in enumerate(queue, 1):
    if gid in pcache and pcache[gid]["result"].get("status") == 200:
        counts[(grp, 200)] += 1
        continue
    res = fetch(u)
    pcache[gid] = {"url": u, "grupo": grp, "result": res}
    counts[(grp, res.get("status"))] += 1
    if idx % 10 == 0 or idx == len(queue):
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(pcache, f, ensure_ascii=False, indent=1)
        print(f"  progreso: {idx}/{len(queue)}", flush=True)

with open(CACHE_FILE, "w", encoding="utf-8") as f:
    json.dump(pcache, f, ensure_ascii=False, indent=1)
print("Summary Phase 1b open portals:", dict(counts), flush=True)
