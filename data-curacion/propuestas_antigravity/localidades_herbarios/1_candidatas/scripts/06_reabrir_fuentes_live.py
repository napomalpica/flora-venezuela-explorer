"""
06_reabrir_fuentes_live.py
Reabre en vivo la ficha del museo (NO el zip de GBIF) de:
  - 20 filas al azar de 1_candidatas/ejemplares.csv (semilla fija 20261224)
  - TODAS las filas con nivel='punto' de 1_candidatas/ejemplares.csv
Respeta >= 1.15 s por dominio, no rodea bloqueos (K, NY, RB, G) y no descarga fotos.
Si la fuente no devuelve ficha legible en vivo, anota 'no reabierta' con el motivo exacto.
Guarda el resultado en 1_candidatas/cache/reapertura_live.json.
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
OUT = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "1_candidatas")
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

print(f"Total filas en ejemplares.csv: {len(rows)}")
print(f"  20 al azar: {len(rand_idx)} | puntos: {len(punto_idx)} | union a verificar: {len(target_idx)}", flush=True)

HEADERS = {
    "User-Agent": "FloraVascularVenezuelaAudit/1.0 (botanical curation; <=1 req/s)",
    "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
}
last_hit = {}

BLOCKED_DOMAINS = (
    "specimens.kew.org", "sweetgum.nybg.org", "reflora.jbrj.gov.br",
    "collections.geneve.ch", "geneve.ch", "gbif.ch",
)

def classify_and_fetch(r):
    url = (r["url_museo"] or "").strip()
    ul = url.lower()
    if any(b in ul for b in BLOCKED_DOMAINS):
        return "no reabierta", "Portal bloqueado (Cloudflare/NYBG/Anubis/SSL; no rodeado)", ""
    if "gbif.org/occurrence/" in ul:
        return "no reabierta", "Sin URL directa de ficha abierta del museo (solo enlace GBIF)", ""
    if "tropicos.org" in ul:
        return "no reabierta", "Tropicos requiere JS/API key en servidor", ""
    if "n2t.net/ark:/65665" in ul or "collections.nmnh.si.edu" in ul:
        return "no reabierta", "Smithsonian US requiere JS/API key", ""
    if "botanicalcollections.be" in ul:
        return "no reabierta", "Meise BR (SPA JS; no legible por HTTP plano)", ""

    # Harvard barcode lookup via open kiki.huh.harvard.edu if data.huh.harvard.edu
    fetch_url = url
    if "data.huh.harvard.edu/" in ul and r["codigo_barras"].strip():
        bc = urllib.parse.quote(r["codigo_barras"].strip())
        fetch_url = f"https://kiki.huh.harvard.edu/databases/specimen_search.php?mode=details&barcode={bc}"
    elif "data.biodiversitydata.nl/naturalis/specimen/" in ul:
        bc = url.rstrip("/").split("/")[-1]
        fetch_url = f"https://api.biodiversitydata.nl/v2/specimen/findByUnitID/{urllib.parse.quote(bc)}"

    host = urllib.parse.urlparse(fetch_url).netloc.lower()
    wait = 1.15 - (time.time() - last_hit.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    last_hit[host] = time.time()

    req = urllib.request.Request(fetch_url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            raw = resp.read(200000).decode("utf-8", "replace")
            if resp.status != 200 or len(raw) < 120:
                return "no reabierta", f"HTTP {resp.status} o respuesta vacía", ""
            body = re.sub(r"<script[^>]*>.*?</script>", " ", raw, flags=re.I | re.S)
            body = re.sub(r"<style[^>]*>.*?</style>", " ", body, flags=re.I | re.S)
            body = re.sub(r"<[^>]+>", " ", body)
            body = re.sub(r"\s+", " ", body).strip()
            bn = norm(body)
            # Verify species genus or collector surname or catalogNumber appears in live text
            genus = norm(r["nombre_en_ejemplar"]).split()[0] if norm(r["nombre_en_ejemplar"]) else ""
            col_toks = [w for w in norm(r["colector"]).split() if len(w) >= 4]
            bc_n = norm(r["codigo_barras"])
            num_digits = re.findall(r"\d+", r["numero"])

            hits = []
            if genus and genus in bn:
                hits.append(f"género={genus}")
            if bc_n and bc_n in bn:
                hits.append(f"bc={r['codigo_barras']}")
            if any(c in bn for c in col_toks[:2]):
                hits.append("colector")
            if num_digits and any(d in body for d in num_digits):
                hits.append(f"núm={num_digits[0]}")

            if len(hits) >= 2:
                return "Sí (coincide)", f"Reabierta HTTP 200 ({', '.join(hits)})", body[:260]
            elif len(hits) == 1:
                return "Sí (parcial)", f"Reabierta HTTP 200 ({hits[0]})", body[:260]
            else:
                return "no reabierta", "HTTP 200 sin texto de ejemplar identificable (SPA o 404 suave)", body[:160]
    except urllib.error.HTTPError as e:
        return "no reabierta", f"HTTP {e.code}", ""
    except Exception as e:
        return "no reabierta", f"Error de conexión: {str(e)[:80]}", ""

results = []
summary = collections.Counter()
for i in target_idx:
    r = rows[i]
    estado_ver, detalle, snippet = classify_and_fetch(r)
    cat = "ambos" if (i in rand_idx and i in punto_idx) else ("punto" if i in punto_idx else "azar")
    results.append({
        "fila_csv": i + 2,
        "categoria": cat,
        "gbif_id": r["gbif_id"],
        "institucion": r["institucion"],
        "especie": r["nombre_en_ejemplar"],
        "colector": r["colector"],
        "numero": r["numero"],
        "nivel": r["nivel"],
        "estado": r["estado"],
        "url_museo": r["url_museo"],
        "resultado_reapertura": estado_ver,
        "detalle": detalle,
        "snippet": snippet,
    })
    summary[(cat, estado_ver)] += 1

out_path = os.path.join(CACHE, "reapertura_live.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump({"summary": {f"{k[0]}|{k[1]}": v for k, v in summary.items()}, "results": results}, f, ensure_ascii=False, indent=1)

print("Resumen reapertura en vivo:", dict(summary), flush=True)
print("Guardado en:", out_path, flush=True)
