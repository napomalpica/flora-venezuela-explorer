"""
04_reabrir_fuentes_1b.py
Reabre en vivo la ficha del museo (NO el zip de GBIF) de:
  - 20 filas al azar de 1b_nombre_antiguo/ejemplares.csv (semilla 20261224)
  - TODAS las filas con nivel='punto' de 1b_nombre_antiguo/ejemplares.csv
Respeta >= 1.15 s por dominio, no rodea bloqueos y anota 'no reabierta' si no puede abrirla.
"""
import collections
import csv
import json
import os
import random
import re
import socket
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

socket.setdefaulttimeout(12)
BASE = r"C:\proyectos\portal_web_flora_venezuela"
OUT = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "1b_nombre_antiguo")
CACHE = os.path.join(OUT, "cache")

def norm(s):
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())

with open(os.path.join(OUT, "ejemplares.csv"), encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

rng = random.Random(20261224)
rand_idx = set(rng.sample(range(len(rows)), min(20, len(rows))))
punto_idx = {i for i, r in enumerate(rows) if r["nivel"] == "punto"}
target_idx = sorted(rand_idx | punto_idx)
print(f"Phase 1b ejemplares: {len(rows)} | 20 azar + {len(punto_idx)} puntos = {len(target_idx)} a verificar", flush=True)

HEADERS = {
    "User-Agent": "FloraVascularVenezuelaAudit/1.0 (botanical curation; <=1 req/s)",
    "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
}
last_hit = {}
BLOCKED = ("specimens.kew.org", "sweetgum.nybg.org", "reflora.jbrj.gov.br", "geneve.ch", "gbif.ch")

def fetch_check(r):
    url = (r["url_museo"] or "").strip()
    ul = url.lower()
    if any(b in ul for b in BLOCKED):
        return "no reabierta", "Portal bloqueado (no rodeado)"
    if "gbif.org/occurrence/" in ul:
        return "no reabierta", "Solo enlace GBIF sin ficha web del museo"
    if any(x in ul for x in ("tropicos.org", "n2t.net/ark:/65665", "collections.nmnh.si.edu", "botanicalcollections.be")):
        return "no reabierta", "Portal SPA/requiere JS o API key"

    fetch_url = url
    if "data.huh.harvard.edu/" in ul and r["codigo_barras"].strip():
        bc = r["codigo_barras"].replace("barcode-", "").strip()
        fetch_url = f"https://kiki.huh.harvard.edu/databases/specimen_search.php?mode=details&barcode={urllib.parse.quote(bc)}"
    elif "data.biodiversitydata.nl/naturalis/specimen/" in ul:
        bc = url.rstrip("/").split("/")[-1]
        fetch_url = f"https://api.biodiversitydata.nl/v2/specimen/findByUnitID/{urllib.parse.quote(bc)}"

    host = urllib.parse.urlparse(fetch_url).netloc.lower()
    wait = 1.15 - (time.time() - last_hit.get(host, 0))
    if wait > 0: time.sleep(wait)
    last_hit[host] = time.time()

    try:
        with urllib.request.urlopen(urllib.request.Request(fetch_url, headers=HEADERS), timeout=12) as resp:
            raw = resp.read(200000).decode("utf-8", "replace")
            if resp.status != 200 or len(raw) < 120:
                return "no reabierta", f"HTTP {resp.status}"
            body = re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.I | re.S))
            bn = norm(body)
            genus = norm(r["nombre_en_ejemplar"]).split()[0] if norm(r["nombre_en_ejemplar"]) else ""
            col_toks = [w for w in norm(r["colector"]).split() if len(w) >= 4]
            bc_n = norm(r["codigo_barras"])
            num_digits = re.findall(r"\d+", r["numero"])
            hits = []
            if genus and genus in bn: hits.append(f"género={genus}")
            if bc_n and bc_n in bn: hits.append(f"bc={r['codigo_barras']}")
            if any(c in bn for c in col_toks[:2]): hits.append("colector")
            if num_digits and any(d in body for d in num_digits): hits.append(f"núm={num_digits[0]}")
            if len(hits) >= 2:
                return "Sí (coincide)", f"HTTP 200 ({', '.join(hits)})"
            elif len(hits) == 1:
                return "Sí (parcial)", f"HTTP 200 ({hits[0]})"
            return "no reabierta", "HTTP 200 sin texto de ejemplar"
    except Exception as e:
        return "no reabierta", str(e)[:70]

results = []
summary = collections.Counter()
for i in target_idx:
    r = rows[i]
    st, det = fetch_check(r)
    cat = "ambos" if (i in rand_idx and i in punto_idx) else ("punto" if i in punto_idx else "azar")
    results.append({
        "fila_csv": i + 2, "categoria": cat, "gbif_id": r["gbif_id"],
        "institucion": r["institucion"], "especie": r["nombre_portal"],
        "nivel": r["nivel"], "resultado_reapertura": st, "detalle": det,
    })
    summary[(cat, st)] += 1

with open(os.path.join(CACHE, "reapertura_live_1b.json"), "w", encoding="utf-8") as f:
    json.dump({"summary": {f"{k[0]}|{k[1]}": v for k, v in summary.items()}, "results": results}, f, ensure_ascii=False, indent=1)
print("Resumen reapertura 1b:", dict(summary), flush=True)
