"""
06_fetch_museum_portals.py
Consulta las fichas publicas de los portales de herbarios (solo HTML/JSON, SIN descargar imagenes)
para los ejemplares del piloto (30 especies + 20 puntos del portal), respetando >= 1.1 s entre
consultas al mismo dominio. Registra codigos HTTP, bloqueos, Cloudflare/CAPTCHA o fallos por herbario.
Guarda todo en 0_piloto/cache/museum_portals_cache.json para poder retomar sin repetir consultas.
"""
import collections
import json
import os
import re
import socket
import time
import urllib.parse
import urllib.request
import urllib.error

socket.setdefaulttimeout(12)

BASE = r"C:\proyectos\portal_web_flora_venezuela"
CACHE = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "cache")

with open(os.path.join(CACHE, "pilot_gbif_full.json"), encoding="utf-8") as f:
    data = json.load(f)

CACHE_FILE = os.path.join(CACHE, "museum_portals_cache.json")
if os.path.exists(CACHE_FILE):
    with open(CACHE_FILE, encoding="utf-8") as f:
        portal_cache = json.load(f)
else:
    portal_cache = {"records": {}, "host_stats": {}}

last_hit = {}
HEADERS = {
    "User-Agent": "FloraVenezuelaAudit/1.0 (botanical curation research; <=1 req/s)",
    "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
}

def build_museum_url(o):
    inst = (o.get("institutionCode") or "").strip()
    cc = (o.get("collectionCode") or "").strip()
    cat = (o.get("catalogNumber") or "").strip()
    ref = (o.get("references") or "").strip()
    oid = (o.get("occurrenceID") or "").strip()

    # Tropicos URN -> web page
    for s in (ref, oid):
        m = re.match(r"urn:catalog:MO:Tropicos:(\d+)", s)
        if m:
            return f"https://www.tropicos.org/specimen/{m.group(1)}", "MO/Tropicos"
    # JBRJ RB
    for s in (ref, oid):
        m = re.match(r"urn:catalog:JBRJ:RB:(\d+)", s)
        if m:
            return f"https://reflora.jbrj.gov.br/reflora/herbarioVirtual/ConsultaPublicoHVUC/BemVindoConsultaPublicaHVConsultar.do?modoConsulta=LISTAGEM&cantidadResultado=20&codigoBarra={cat}", "JBRJ"
    # Direct http(s) URL in references or occurrenceID
    for s in (ref, oid):
        if s.startswith("http://") or s.startswith("https://"):
            # Normalize MNHN http -> https
            if "coldb.mnhn.fr/catalognumber/mnhn/p/" in s.lower():
                bc = s.rstrip("/").split("/")[-1].upper()
                return f"https://science.mnhn.fr/institution/mnhn/collection/p/item/{bc.lower()}", "MNHN (P)"
            if "botanicalcollections.be/specimen/" in s.lower():
                return s.replace("http://", "https://"), "Meise (BR)"
            if "n2t.net/ark:/65665/" in s.lower():
                # NMNH ARK redirects to JS-only collections.nmnh.si.edu/search/botany/?ark=... (verified HTTP 200 on 3 samples)
                # Use GBIF live occurrence API for structured record; read specimen images directly in browser
                gid = o.get("gbifID", "")
                return f"https://api.gbif.org/v1/occurrence/{gid}", "Smithsonian (US via GBIF+media)"
            if "specimens.kew.org/" in s.lower():
                return s.replace("http://", "https://"), "Kew (K)"
            if "sweetgum.nybg.org/" in s.lower():
                return s.replace("http://", "https://"), "NYBG (NY)"
            if "data.biodiversitydata.nl/naturalis/specimen/" in s.lower():
                return s, "Naturalis (L/U/WAG)"
            if "herbarium.bgbm.org/" in s.lower():
                return s, "Berlin (B)"
            if "wu.jacq.org/" in s.lower():
                return s, "JACQ (WU)"
            if "collections.geneve.ch/" in s.lower():
                return s, "Geneva (G/CJBG)"
            if "data.huh.harvard.edu/" in s.lower():
                return s.replace("/image", ""), "Harvard (AMES/A/GH)"
            if "specieslink.net/" in s.lower():
                return s, "speciesLink"
            return s, inst or cc or "OTHER"
    # Fallback: GBIF occurrence API
    gid = o.get("gbifID", "")
    return f"https://api.gbif.org/v1/occurrence/{gid}", f"GBIF_only ({inst or cc})"

def strip_html(html_text):
    # Extract title and visible text snippets (compact)
    title_m = re.search(r"<title[^>]*>(.*?)</title>", html_text, re.I | re.S)
    title = re.sub(r"\s+", " ", title_m.group(1)).strip() if title_m else ""
    body = re.sub(r"<script[^>]*>.*?</script>", " ", html_text, flags=re.I | re.S)
    body = re.sub(r"<style[^>]*>.*?</style>", " ", body, flags=re.I | re.S)
    body = re.sub(r"<[^>]+>", " ", body)
    body = re.sub(r"\s+", " ", body).strip()
    return title, body[:4000]

def fetch_url(url):
    host = urllib.parse.urlparse(url).netloc.lower()
    now = time.time()
    wait = 1.15 - (now - last_hit.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    last_hit[host] = time.time()
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            ctype = resp.headers.get("Content-Type", "")
            final_url = resp.geturl()
            raw = resp.read(250000)
            text = raw.decode("utf-8", errors="replace")
            if "json" in ctype.lower() or text.lstrip().startswith("{"):
                return {"status": resp.status, "final_url": final_url, "ctype": ctype, "json": text[:12000]}
            else:
                title, snippet = strip_html(text)
                blocked = any(k in (title + " " + snippet[:500]).lower() for k in ("just a moment", "captcha", "access denied", "attention required", "cloudflare"))
                return {"status": resp.status, "final_url": final_url, "ctype": ctype, "title": title, "blocked": blocked, "snippet": snippet}
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read(2000).decode("utf-8", errors="replace")
        except Exception:
            pass
        return {"status": e.code, "error": str(e), "snippet": body[:500]}
    except Exception as e:
        return {"status": -1, "error": str(e)}

occ = data["occurrence"]
# Build queue of unique URLs to fetch across all 113 records
queue = []
for gid, o in occ.items():
    url, label = build_museum_url(o)
    queue.append((gid, url, label))

print(f"Total records to check: {len(queue)}")
done = 0
for gid, url, label in queue:
    if gid in portal_cache["records"]:
        continue
    print(f"  -> fetching {gid} | {label:20s} | {url[:75]}", flush=True)
    res = fetch_url(url)
    portal_cache["records"][gid] = {"url": url, "herbario": label, "result": res}
    done += 1
    st = res.get("status")
    err = res.get("error", "")
    blk = res.get("blocked", False)
    print(f"  [{done:3d}] {gid} | {label:20s} | status={st} blk={blk} {err[:60]}", flush=True)
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(portal_cache, f, ensure_ascii=False, indent=1)

# Summarize by herbario
stats = collections.defaultdict(lambda: collections.Counter())
for gid, item in portal_cache["records"].items():
    h = item["herbario"]
    st = item["result"].get("status")
    blk = item["result"].get("blocked", False)
    key = f"HTTP_{st}" + ("_BLOCKED" if blk else "")
    stats[h][key] += 1

portal_cache["host_stats"] = {h: dict(c) for h, c in sorted(stats.items())}
with open(CACHE_FILE, "w", encoding="utf-8") as f:
    json.dump(portal_cache, f, ensure_ascii=False, indent=1)

print("\n=== SUMMARY BY HERBARIUM ===")
for h, c in sorted(stats.items()):
    print(f"  {h:25s}: {dict(c)}")
