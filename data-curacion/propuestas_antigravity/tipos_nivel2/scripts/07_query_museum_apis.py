import json
import sys
import time
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2")
sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/2.0 (botanical curation; mailto:botanica@example.org)"})

nhmuk_barcodes = [
    ("Dioscorea monadelpha", "BM000938038"),
    ("Mendoncia orbicularis", "BM000992426"),
    ("Miconia ellsworthii", "BM001008306"),
    ("Nectandra moritziana", "BM000993973"),
    ("Palicourea vagans", "BM000058157"),
    ("Passiflora pamplonensis", "BM000601937"),
    ("Polylepis ochreata", "BM000602017"),
    ("Pteris lechleri", "BM013736914"),
]

res_all = {"nhmuk": {}, "cjbg": {}, "rbge": {}, "gbif_dups": {}}

print("=== 1. NHMUK DATA PORTAL API ===", flush=True)
NHM_RES = "05ff2255-c38a-40c9-b657-4ccb55ab2feb"
for i, (sp, bc) in enumerate(nhmuk_barcodes):
    time.sleep(0.8)
    try:
        r = sess.get(
            "https://data.nhm.ac.uk/api/3/action/datastore_search",
            params={"resource_id": NHM_RES, "filters": json.dumps({"catalogNumber": bc})},
            timeout=25,
        )
        if r.status_code == 403 and i == 0:
            print("HTTP 403 - sandbox blocked", flush=True)
            sys.exit(43)
        if r.status_code == 200:
            recs = r.json().get("result", {}).get("records", [])
            if recs:
                rec = recs[0]
                slim = {k: v for k, v in rec.items() if v not in (None, "", []) and k != "associatedMedia"}
                res_all["nhmuk"][bc] = slim
                print(
                    f"  {bc} ({sp}): sci={rec.get('scientificName')} | type={rec.get('typeStatus')} | "
                    f"det={rec.get('determinationNames')} | loc={rec.get('locality')} | country={rec.get('country')} | "
                    f"col={rec.get('recordedBy')} #{rec.get('recordNumber')} | other={rec.get('identificationRemarks')}",
                    flush=True,
                )
            else:
                print(f"  {bc}: 0 records", flush=True)
        else:
            print(f"  {bc}: HTTP {r.status_code}", flush=True)
    except Exception as e:
        print(f"  {bc}: ERR {e}", flush=True)

print("\n=== 2. RBGE FULL RDF FOR E00429087 ===", flush=True)
try:
    r = sess.get("https://data.rbge.org.uk/service/rdf/herb.php?barcode=E00429087", timeout=20)
    res_all["rbge"]["E00429087"] = r.text
    print(f"  E00429087 RDF length: {len(r.text)}", flush=True)
except Exception as e:
    print(f"  E00429087 ERR: {e}", flush=True)

print("\n=== 3. CJBG PAGES FOR G00324464, G00319557, G00177915 ===", flush=True)
for bc, url in [
    ("G00324464", "https://collections.geneve.ch/cjbg/chg/result.php?lang=en&catnum=G00324464"),
    ("G00319557", "https://collections.geneve.ch/cjbg/chg/result.php?lang=en&catnum=G00319557"),
    ("G00177915", "https://collections.geneve.ch/cjbg/chg/adetail.php?id=182230"),
]:
    time.sleep(0.8)
    try:
        r = sess.get(url, timeout=20)
        res_all["cjbg"][bc] = {"status": r.status_code, "url": r.url, "html": r.text[:15000]}
        print(f"  {bc}: HTTP {r.status_code} len={len(r.text)} url={r.url}", flush=True)
    except Exception as e:
        print(f"  {bc}: ERR {e}", flush=True)

print("\n=== 4. GBIF GLOBAL SEARCH FOR COLLECTOR+NUMBER OF SUSPECT/UNCLEAR TYPES ===", flush=True)
# Check duplicates of these exact collections worldwide (not just VE!) to see what other herbaria say about country/typifiedName!
queries = [
    ("Acalypha_Fendler_G00324464", {"catalogNumber": "G00324464"}),
    ("Anthodiscus_Hopkins_397", {"recordedBy": "Hopkins", "recordNumber": "397", "familyKey": "4680"}),
    ("Astrocasia_129816", {"recordNumber": "129816", "country": "VE"}),
    ("Cremastosperma_Diaz_30", {"recordNumber": "30", "genusKey": "3154032"}),
    ("Spruce_3083_Dioscorea", {"recordNumber": "3083", "genusKey": "2754368"}),
    ("Spruce_3285_Mendoncia", {"recordNumber": "3285", "genusKey": "3231922"}),
    ("Moritz_945_Melastomataceae", {"recordNumber": "945", "familyKey": "6683"}),
    ("Moritz_908_Nectandra", {"recordNumber": "908", "familyKey": "6688"}),
    ("Funck_Schlim_1296_Rubiaceae", {"recordNumber": "1296", "familyKey": "8798"}),
    ("Funck_Schlim_1385_Passiflora", {"recordNumber": "1385", "genusKey": "2874182"}),
    ("Steyermark_122927_Philodendron", {"recordNumber": "122927", "genusKey": "2870616"}),
    ("Moritz_1120_Polylepis", {"recordNumber": "1120", "genusKey": "3028634"}),
    ("Funck_Schlim_599_Pteris", {"recordNumber": "599", "genusKey": "2650830"}),
    ("Spruce_3453_Combretaceae", {"recordNumber": "3453", "familyKey": "2433"}),
    ("Triana_3869_Melastomataceae", {"recordNumber": "3869", "familyKey": "6683"}),
]
for label, params in queries:
    time.sleep(0.8)
    try:
        p = dict(params)
        p["limit"] = 10
        r = sess.get("https://api.gbif.org/v1/occurrence/search", params=p, timeout=20)
        if r.status_code == 200:
            rows = []
            for rec in r.json().get("results", []):
                rows.append({
                    "gbifID": rec.get("gbifID"),
                    "inst": rec.get("institutionCode"),
                    "cat": rec.get("catalogNumber"),
                    "sci": rec.get("scientificName"),
                    "type": rec.get("typeStatus"),
                    "typified": rec.get("typifiedName"),
                    "col": rec.get("recordedBy"),
                    "num": rec.get("recordNumber"),
                    "country": rec.get("countryCode"),
                    "state": rec.get("stateProvince"),
                    "loc": rec.get("locality"),
                })
            res_all["gbif_dups"][label] = rows
            print(f"  {label}: {len(rows)} hits", flush=True)
    except Exception as e:
        print(f"  {label}: ERR {e}", flush=True)

(OUT / "tipos_17_museum_apis.json").write_text(json.dumps(res_all, ensure_ascii=False, indent=2), encoding="utf-8")
print("Saved tipos_17_museum_apis.json", flush=True)
