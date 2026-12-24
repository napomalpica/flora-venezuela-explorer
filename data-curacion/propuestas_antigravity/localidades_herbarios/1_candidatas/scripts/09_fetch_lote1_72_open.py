"""
09_fetch_lote1_72_open.py
Consulta las 28 fichas abiertas adicionales (MNHN, Naturalis API v2, Harvard kiki, JACQ/B,
Symbiota) + manifiestos IIIF abiertos (Meise BR, RBGE) para cubrir la mayor cantidad posible
de las 72 candidatas activas del lote 1 con leido_en='ficha_museo' verificado HTTP 200.
Respeta >= 1.15 s por dominio y actualiza 1_candidatas/cache/open_portals_100.json.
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

with open(os.path.join(CACHE, "lote1_corr_prep.json"), encoding="utf-8") as f:
    prep = json.load(f)
with open(os.path.join(CACHE, "open_portals_100.json"), encoding="utf-8") as f:
    pcache = json.load(f)

HEADERS = {
    "User-Agent": "FloraVascularVenezuelaAudit/1.0 (botanical curation; <=1 req/s)",
    "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
}
last_hit = {}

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

queue = list(prep["fetch_queue"])
# Also add IIIF JSON manifests from only_img_or_closed_sp (BR, RBGE)
for x in prep["only_img_or_closed_sp"]:
    img = x.get("sample_img") or ""
    if "iiif" in img.lower() and "manifest" in img.lower():
        queue.append({
            "powo_id": x["powo_id"],
            "especie": x["especie"],
            "gbif_id": x["sample_gid"],
            "url": img,
            "grupo": "IIIF_Manifest",
        })

print(f"Consultando {len(queue)} URLs abiertas para cubrir las 72 candidatas activas...", flush=True)
counts = collections.Counter()
for idx, item in enumerate(queue, 1):
    gid = item["gbif_id"]
    url = item["url"]
    grp = item["grupo"]
    if gid in pcache and pcache[gid].get("url") == url and pcache[gid]["result"].get("status") == 200:
        counts[(grp, 200)] += 1
        continue
    res = fetch(url)
    pcache[gid] = {"url": url, "grupo": grp, "result": res}
    counts[(grp, res.get("status"))] += 1
    if idx % 10 == 0 or idx == len(queue):
        with open(os.path.join(CACHE, "open_portals_100.json"), "w", encoding="utf-8") as f:
            json.dump(pcache, f, ensure_ascii=False, indent=1)
        print(f"  progreso: {idx}/{len(queue)}", flush=True)

with open(os.path.join(CACHE, "open_portals_100.json"), "w", encoding="utf-8") as f:
    json.dump(pcache, f, ensure_ascii=False, indent=1)
print("Resumen consultas adicionales:", dict(counts), flush=True)
