import json
import time
import urllib.parse
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\invasoras")
sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/1.0 (mailto:audit@example.org)"})

DOIS = [
    ("griis_venezuela_2022", "10.15468/8h3ryi"),
    ("herrera_nassar_2009", "10.1016/j.jaridenv.2009.05.004"),
    ("herrera_et_al_2012", "10.1007/s10144-011-0282-5"),
    ("herrera_et_al_2016", "10.1016/j.jaridenv.2016.04.007"),
    ("herrera_et_al_2018", "10.1016/S1002-0160(18)60029-3"),
    ("chacon_et_al_2009", "10.1007/s00374-008-0322-y"),
    ("herrando_moraira_2020", "10.1038/s41598-020-60079-2"),
    ("vera_et_al_2014", "10.18475/cjos.v48i1.a11"),
    ("baruch_et_al_1985", "10.1007/BF00384945"),
    ("barger_et_al_2003", "10.1023/A:1023903901286"),
    ("baruch_jackson_2005", "10.1007/s00442-005-0153-x"),
    ("rojas_sandoval_2022", "10.3389/fenvs.2022.687723"),
    ("lopes_et_al_2023", "10.1016/j.pecon.2023.02.005"),
    ("koutika_richardson_2019", "10.1186/s40663-019-0159-1"),
    ("torres_herrera_2021", "10.1186/s12862-021-01899-2"),
    ("pagad_griis_2018", "10.1038/sdata.2017.202"),
]

# Also search Crossref for 5 key papers whose exact DOI we want verified
SEARCHES = [
    ("safont_et_al_2014", "Establishing a baseline of plant diversity and endemism on a neotropical mountain summit Safont"),
    ("rull_et_al_2016", "The Lost World pristinity at risk Rull Safont"),
    ("baruch_1996", "Ecophysiological aspects of the invasion by African grasses Baruch"),
    ("llambi_rumex_venezuela", "Rumex acetosella paramo Venezuela Llambi"),
    ("bilbao_medina_1990", "Nitrogen-use efficiency African grasses savanna Bilbao Medina"),
]

verified = {}
print("=== 1. VERIFYING DIRECT DOIs VIA CROSSREF / DATACITE ===", flush=True)
for key, doi in DOIS:
    t0 = time.monotonic()
    r = sess.get(f"https://api.crossref.org/works/{urllib.parse.quote(doi, safe='')}", timeout=15)
    if r.status_code == 200:
        m = r.json()["message"]
        authors = [f"{a.get('family','')}, {a.get('given','')}" for a in m.get("author", [])]
        yr = (m.get("published-print") or m.get("published-online") or m.get("issued") or {}).get("date-parts", [[None]])[0][0]
        rec = {
            "source": "Crossref", "doi": m.get("DOI"), "year": yr,
            "authors": authors, "title": (m.get("title") or [""])[0],
            "journal": (m.get("container-title") or [""])[0],
            "volume": m.get("volume", ""), "issue": m.get("issue", ""), "page": m.get("page", ""),
            "url": f"https://doi.org/{m.get('DOI')}",
        }
        verified[key] = rec
        print(f"  OK  {key:24s} ({yr}) | {rec['journal'][:30]:30s} {rec['volume']}({rec['issue']}): {rec['page']} | {rec['title'][:55]}", flush=True)
    else:
        # Try DataCite (e.g. GBIF DOIs!)
        rd = sess.get(f"https://api.datacite.org/dois/{urllib.parse.quote(doi, safe='')}", timeout=15)
        if rd.status_code == 200:
            attr = rd.json()["data"]["attributes"]
            authors = [c.get("name", "") for c in attr.get("creators", [])]
            rec = {
                "source": "DataCite", "doi": attr.get("doi"), "year": attr.get("publicationYear"),
                "authors": authors, "title": (attr.get("titles") or [{}])[0].get("title", ""),
                "journal": attr.get("publisher", ""), "volume": "", "issue": "", "page": "",
                "url": f"https://doi.org/{attr.get('doi')}",
            }
            verified[key] = rec
            print(f"  OK* {key:24s} ({rec['year']}) [DataCite] | {rec['journal'][:30]:30s} | {rec['title'][:55]}", flush=True)
        else:
            print(f"  ERR {key:24s} DOI={doi} CR={r.status_code} DC={rd.status_code}", flush=True)
    dt = time.monotonic() - t0
    if dt < 1.02:
        time.sleep(1.02 - dt)

print("\n=== 2. SEARCHING EXACT DOIs VIA CROSSREF ===", flush=True)
for key, q in SEARCHES:
    t0 = time.monotonic()
    r = sess.get("https://api.crossref.org/works", params={"query.bibliographic": q, "rows": 2}, timeout=15)
    if r.status_code == 200:
        items = r.json()["message"].get("items") or []
        if items:
            m = items[0]
            authors = [f"{a.get('family','')}, {a.get('given','')}" for a in m.get("author", [])]
            yr = (m.get("published-print") or m.get("published-online") or m.get("issued") or {}).get("date-parts", [[None]])[0][0]
            rec = {
                "source": "Crossref_search", "doi": m.get("DOI"), "year": yr,
                "authors": authors, "title": (m.get("title") or [""])[0],
                "journal": (m.get("container-title") or [""])[0],
                "volume": m.get("volume", ""), "issue": m.get("issue", ""), "page": m.get("page", ""),
                "url": f"https://doi.org/{m.get('DOI')}",
            }
            verified[key] = rec
            print(f"  HIT {key:24s} ({yr}) | {rec['doi']} | {rec['journal'][:28]:28s} | {rec['title'][:60]}", flush=True)
    dt = time.monotonic() - t0
    if dt < 1.02:
        time.sleep(1.02 - dt)

with open(OUT / "crossref_verified_bib.json", "w", encoding="utf-8") as f:
    json.dump(verified, f, ensure_ascii=False, indent=2)
print(f"\nSaved {len(verified)} verified references to crossref_verified_bib.json")
