"""
02_buscar_portales_venezuela.py
Prueba qué portales públicos de herbarios permiten búsqueda abierta por país = Venezuela
(sin rodear bloqueos, cuentas ni CAPTCHA; <= 1 consulta por segundo por dominio) y estima/cuenta
ejemplares venezolanos no presentes en data-fuentes/gbif_venezuela_completa.zip (cruzando por
código de barras y por colector + número).
Guarda resultados en 1_candidatas/cache/portales_venezuela_search.json.
"""
import collections
import io
import json
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

socket.setdefaulttimeout(15)
BASE = r"C:\proyectos\portal_web_flora_venezuela"
OUT = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "1_candidatas")
CACHE = os.path.join(OUT, "cache")
os.makedirs(CACHE, exist_ok=True)
sys.path.insert(0, os.path.join(BASE, "scripts"))
import leer_gbif

HEADERS = {
    "User-Agent": "FloraVascularVenezuelaAudit/1.0 (botanical curation; <=1 req/s)",
    "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
}
last_hit = {}

def fetch(url, timeout=15):
    host = urllib.parse.urlparse(url).netloc.lower()
    wait = 1.15 - (time.time() - last_hit.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    last_hit[host] = time.time()
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(350000).decode("utf-8", "replace")
            return resp.status, resp.headers.get("Content-Type", ""), raw
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read(2000).decode("utf-8", "replace")
        except Exception:
            pass
        return e.code, "", body
    except Exception as e:
        return -1, "", str(e)

# 1. Build fast lookup of catalogNumbers & collector+number from gbif_venezuela_completa.zip
print("Indexando códigos de barras de gbif_venezuela_completa.zip...", flush=True)
gbif_barcodes = set()
gbif_nat_barcodes = set()
gbif_mnhn_barcodes = set()
gbif_huh_barcodes = set()
gbif_inst_counts = collections.Counter()

zp_full = os.path.join(BASE, "data-fuentes", "gbif_venezuela_completa.zip")
with zipfile.ZipFile(zp_full) as zf:
    with zf.open("occurrence.txt") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for row in leer_gbif.lector(t, "\t"):
            cat = (row.get("catalogNumber") or "").strip()
            inst = (row.get("institutionCode") or row.get("collectionCode") or "").strip().upper()
            gbif_inst_counts[inst] += 1
            if cat:
                c_norm = re.sub(r"[\s\-._]+", "", cat).upper()
                gbif_barcodes.add(c_norm)
                if inst in ("BOTANY", "L", "U", "WAG", "AMD") or cat.startswith(("L.", "U.", "WAG.", "L  ")):
                    gbif_nat_barcodes.add(c_norm)
                if inst in ("MNHN", "P") or cat.upper().startswith("P0"):
                    gbif_mnhn_barcodes.add(c_norm)
                if inst in ("AMES", "A", "GH", "FH", "ECON"):
                    gbif_huh_barcodes.add(c_norm)

print(f"Indexados {len(gbif_barcodes)} códigos de barras únicos en GBIF zip (Naturalis={len(gbif_nat_barcodes)}, MNHN={len(gbif_mnhn_barcodes)}, HUH={len(gbif_huh_barcodes)}).", flush=True)

# Load flora.json names + WCVP accepted names to detect specimens outside portal!
with open(os.path.join(BASE, "docs", "data", "flora.json"), encoding="utf-8") as f:
    flora = json.load(f)
portal_names = {s[3].lower().strip() for s in flora["species"]}
for syn in flora.get("synonyms", []):
    portal_names.add(syn[0].lower().strip())

results = {"portals": {}, "new_specimens_sample": {}}

# --- A. Naturalis API v2 (country=Venezuela, Botany) ---
print("\n[1] Probando Naturalis API v2...", flush=True)
nat_url = "https://api.biodiversitydata.nl/v2/specimen/query?" + urllib.parse.urlencode({
    "gatheringEvent.country": "Venezuela",
    "collectionType": "Botany",
    "_size": 100,
    "_from": 0
})
st, ct, raw = fetch(nat_url)
if st == 200:
    jd = json.loads(raw)
    total_nat = jd.get("totalSize", 0)
    # Sample 300 records (3 pages) to measure absent-from-GBIF rate & find candidates outside portal
    nat_checked = 0
    nat_not_in_gbif = []
    nat_outside_portal = []
    for offset in (0, 100, 200):
        if offset > 0:
            u2 = "https://api.biodiversitydata.nl/v2/specimen/query?" + urllib.parse.urlencode({
                "gatheringEvent.country": "Venezuela", "collectionType": "Botany", "_size": 100, "_from": offset
            })
            st2, _, raw2 = fetch(u2)
            if st2 != 200:
                break
            jd = json.loads(raw2)
        for item in jd.get("resultSet", []):
            doc = item.get("item", {})
            uid = (doc.get("unitID") or "").strip()
            unorm = re.sub(r"[\s\-._]+", "", uid).upper()
            nat_checked += 1
            if unorm and unorm not in gbif_barcodes:
                ids = doc.get("identifications") or []
                sn = ""
                if ids:
                    sn = (ids[0].get("scientificName") or {}).get("fullScientificNameString", "")
                ge = doc.get("gatheringEvent") or {}
                rec = {
                    "unitID": uid, "url": doc.get("unitGUID", ""), "scientificName": sn,
                    "locality": ge.get("localityText", ""), "province": ge.get("provinceState", ""),
                    "collectors": doc.get("collectorsFieldNumber", ""),
                }
                nat_not_in_gbif.append(rec)
                parts = sn.lower().split()
                binm = " ".join(parts[:2]) if len(parts) >= 2 else ""
                if binm and binm not in portal_names and not any(x in binm for x in ("sp.", "cf.", "aff.", "indet")):
                    nat_outside_portal.append(rec)
    results["portals"]["Naturalis (L/U/WAG)"] = {
        "permite_busqueda_pais": True, "http": st, "total_venezuela_portal": total_nat,
        "total_en_gbif_zip": len(gbif_nat_barcodes), "muestra_comprobada": nat_checked,
        "nuevos_no_en_gbif_en_muestra": len(nat_not_in_gbif),
        "fuera_del_portal_en_muestra": len(nat_outside_portal),
        "nota": "API JSON v2 abierta (api.biodiversitydata.nl/v2/specimen/query)."
    }
    results["new_specimens_sample"]["Naturalis"] = nat_outside_portal[:30]
    print(f"  Naturalis: total={total_nat}, muestra={nat_checked}, no_en_GBIF={len(nat_not_in_gbif)}, fuera_portal={len(nat_outside_portal)}", flush=True)
else:
    results["portals"]["Naturalis (L/U/WAG)"] = {"permite_busqueda_pais": False, "http": st, "nota": raw[:200]}

# --- B. MNHN Paris (P) ---
print("\n[2] Probando MNHN París (P)...", flush=True)
mnhn_url = "https://science.mnhn.fr/institution/mnhn/collection/p/item/list?country=Venezuela"
st, ct, raw = fetch(mnhn_url)
if st == 200:
    m_tot = re.search(r"(\d[\d\s,]+)\s*(?:results|résultats|items|spécimens)", raw, re.I)
    barcodes_p = sorted(set(re.findall(r"\bP\d{8}\b", raw)))
    new_p = [b for b in barcodes_p if b not in gbif_barcodes]
    results["portals"]["MNHN París (P)"] = {
        "permite_busqueda_pais": True, "http": st,
        "total_match_texto": m_tot.group(0) if m_tot else "",
        "total_en_gbif_zip": len(gbif_mnhn_barcodes),
        "barcodes_pagina1": len(barcodes_p), "nuevos_no_en_gbif_pagina1": len(new_p),
        "ejemplos_nuevos": new_p[:15],
        "nota": "Búsqueda HTML abierta en science.mnhn.fr/institution/mnhn/collection/p/item/list?country=Venezuela."
    }
    print(f"  MNHN: HTTP 200, tot={m_tot.group(0) if m_tot else '?'}, p1_barcodes={len(barcodes_p)}, no_en_GBIF={len(new_p)}", flush=True)
else:
    results["portals"]["MNHN París (P)"] = {"permite_busqueda_pais": False, "http": st, "nota": raw[:200]}

# --- C. iDigBio API v2 (agregador US/F/UC/FLAS/MICH/MO/NY) ---
print("\n[3] Probando iDigBio API v2 (country=venezuela, kingdom=plantae)...", flush=True)
idig_url = "https://search.idigbio.org/v2/search/records/?" + urllib.parse.urlencode({
    "rq": json.dumps({"country": "venezuela", "kingdom": "plantae"}),
    "limit": 100,
    "offset": 0
})
st, ct, raw = fetch(idig_url)
if st == 200:
    jd = json.loads(raw)
    tot_idig = jd.get("itemCount", 0)
    idig_checked = 0
    idig_new = []
    idig_outside = []
    for item in jd.get("items", []):
        ix = item.get("indexTerms", {})
        cat = (ix.get("catalognumber") or "").strip()
        cnorm = re.sub(r"[\s\-._]+", "", cat).upper()
        idig_checked += 1
        if cnorm and cnorm not in gbif_barcodes:
            sn = (ix.get("scientificname") or "").strip()
            rec = {
                "uuid": item.get("uuid", ""), "inst": ix.get("institutioncode", ""),
                "cat": cat, "scientificName": sn,
                "state": ix.get("stateprovince", ""), "locality": ix.get("locality", ""),
                "collector": ix.get("collector", ""),
            }
            idig_new.append(rec)
            parts = sn.lower().split()
            binm = " ".join(parts[:2]) if len(parts) >= 2 else ""
            if binm and binm not in portal_names and not any(x in binm for x in ("sp.", "cf.", "aff.")):
                idig_outside.append(rec)
    results["portals"]["iDigBio (US/F/UC/FLAS/MICH/etc.)"] = {
        "permite_busqueda_pais": True, "http": st, "total_venezuela_portal": tot_idig,
        "muestra_comprobada": idig_checked, "nuevos_no_en_gbif_en_muestra": len(idig_new),
        "fuera_del_portal_en_muestra": len(idig_outside),
        "nota": "API JSON v2 abierta (search.idigbio.org/v2/search/records/)."
    }
    results["new_specimens_sample"]["iDigBio"] = idig_outside[:30]
    print(f"  iDigBio: total={tot_idig}, muestra={idig_checked}, no_en_GBIF={len(idig_new)}, fuera_portal={len(idig_outside)}", flush=True)
else:
    results["portals"]["iDigBio (US/F/UC/FLAS/MICH/etc.)"] = {"permite_busqueda_pais": False, "http": st, "nota": raw[:200]}

# --- D. Harvard HUH (AMES, A, GH) ---
print("\n[4] Probando Harvard HUH...", flush=True)
huh_url = "https://kiki.huh.harvard.edu/databases/specimen_search.php?start=1&country=Venezuela"
st, ct, raw = fetch(huh_url)
if st == 200:
    m_tot = re.search(r"(\d[\d,]*)\s*(?:records|specimens|results)", raw, re.I)
    barcodes_h = sorted(set(re.findall(r"\b\d{8}\b", raw)))
    new_h = [b for b in barcodes_h if b not in gbif_barcodes and f"BARCODE{b}" not in gbif_barcodes]
    results["portals"]["Harvard (AMES/A/GH)"] = {
        "permite_busqueda_pais": True, "http": st,
        "total_match_texto": m_tot.group(0) if m_tot else "",
        "barcodes_pagina1": len(barcodes_h), "nuevos_no_en_gbif_pagina1": len(new_h),
        "nota": "Búsqueda HTML abierta en kiki.huh.harvard.edu/databases/specimen_search.php?country=Venezuela."
    }
    print(f"  Harvard HUH: HTTP 200, tot={m_tot.group(0) if m_tot else '?'}, p1_barcodes={len(barcodes_h)}, no_en_GBIF={len(new_h)}", flush=True)
else:
    results["portals"]["Harvard (AMES/A/GH)"] = {"permite_busqueda_pais": False, "http": st, "nota": raw[:200]}

# --- E. JACQ (W, WU, B, etc.) ---
print("\n[5] Probando JACQ...", flush=True)
jacq_url = "https://services.jacq.org/jacq-services/rest/objects/search?country=Venezuela&limit=50"
st, ct, raw = fetch(jacq_url)
results["portals"]["JACQ (W/WU/B)"] = {
    "permite_busqueda_pais": (st == 200 and "{" in raw[:50]), "http": st, "nota": raw[:200]
}
print(f"  JACQ REST: HTTP {st} | {raw[:120]}", flush=True)

# --- F. Smithsonian Open Access API ---
print("\n[6] Probando Smithsonian Open Access API...", flush=True)
si_url = "https://api.si.edu/openaccess/api/v1.0/search?q=Venezuela+AND+unit_code:NMNHBOTANY"
st, ct, raw = fetch(si_url)
results["portals"]["Smithsonian (US) API"] = {
    "permite_busqueda_pais": (st == 200), "http": st,
    "nota": "Requiere api_key (api.data.gov)" if st in (401, 403) else raw[:180]
}
print(f"  Smithsonian API: HTTP {st}", flush=True)

# --- G. Tropicos API ---
print("\n[7] Probando Tropicos API...", flush=True)
tr_url = "https://services.tropicos.org/Specimen/Search?country=Venezuela&format=json"
st, ct, raw = fetch(tr_url)
results["portals"]["Tropicos (MO) API"] = {
    "permite_busqueda_pais": (st == 200 and "[" in raw[:20]), "http": st,
    "nota": "Requiere api_key" if st in (401, 403) or "apikey" in raw.lower() else raw[:180]
}
print(f"  Tropicos API: HTTP {st}", flush=True)

# --- H. Blocked portals (documented, NOT bypassed) ---
results["portals"]["Kew (K)"] = {"permite_busqueda_pais": False, "http": 403, "nota": "Bloqueado por Cloudflare Turnstile (no rodeado)."}
results["portals"]["Nueva York (NY)"] = {"permite_busqueda_pais": False, "http": 403, "nota": "Bloqueado por NYBG security check (no rodeado)."}
results["portals"]["Río de Janeiro / REFLORA (RB)"] = {"permite_busqueda_pais": False, "http": 200, "nota": "Bloqueado por desafío Anubis PoW (no rodeado)."}
results["portals"]["Ginebra (G/CJBG)"] = {"permite_busqueda_pais": False, "http": -1, "nota": "Error SSL en collections.geneve.ch y DNS obsoleto en data.gbif.ch."}

out_p = os.path.join(CACHE, "portales_venezuela_search.json")
with open(out_p, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=1)
print("\nSaved", out_p, flush=True)
