import json
import sys
import time
from pathlib import Path
import requests

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "invasoras_v2"
sys.path.insert(0, str(ROOT / "scripts"))
import citas

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/2.0 (botanical curation; mailto:research@example.org)"})
tabla_abrev = citas.abreviaturas()

# 1. Verify ALL candidate DOIs directly from Crossref/DataCite and build exact citations via scripts/citas.py
DOIS = [
    ("herrando_moraira_2020", "10.1038/s41598-020-60079-2", "crossref"),
    ("bello_pulido_2022", "10.5281/zenodo.6387518", "datacite"),
    ("barrios_2026", "10.5281/zenodo.21895920", "datacite"),
    ("los_roques_macroalgas_2026", "10.5281/zenodo.21853719", "datacite"),
    ("koutika_richardson_2019", "10.1186/s40663-019-0159-1", "crossref"),
    ("herrera_nassar_2009", "10.1016/j.jaridenv.2009.05.004", "crossref"),
    ("herrera_et_al_2012", "10.1007/s10144-011-0282-5", "crossref"),
    ("herrera_et_al_2016a", "10.1016/j.jaridenv.2016.04.007", "crossref"),
    ("herrera_et_al_2018", "10.1016/S1002-0160(18)60029-3", "crossref"),
    ("vera_et_al_2014", "10.18475/cjos.v48i1.a11", "crossref"),
    ("safont_et_al_2014", "10.1080/14772000.2014.918061", "crossref"),
    ("rull_et_al_2016", "10.1111/ddi.12469", "crossref"),
    ("baruch_et_al_1985", "10.1007/BF00384945", "crossref"),
    ("baruch_1996", "10.1007/978-3-642-78969-4_5", "crossref"),
    ("barger_et_al_2003", "10.1023/A:1023903901286", "crossref"),
    ("baruch_jackson_2005", "10.1007/s00442-005-0153-x", "crossref"),
    ("llambi_et_al_2003", "10.1657/1523-0430(2003)035[0447:eodpsd]2.0.co;2", "crossref"),
    ("llambi_et_al_2018", "10.1016/j.ppees.2017.05.002", "crossref"),
    ("grande_allende_2021", "10.1002/9781119607045.ch44", "crossref"),
    ("lopes_et_al_2023", "10.1016/j.pecon.2023.02.005", "crossref"),
]

print("=== 1. CROSSREF / DATACITE EXACT CITATION VERIFICATION ===", flush=True)
verified_citas = {}
for oid, doi, api in DOIS:
    time.sleep(1.1)
    try:
        if api == "crossref":
            r = sess.get(f"https://api.crossref.org/works/{doi}", timeout=20)
            if r.status_code == 200:
                m = r.json()["message"]
                cita, avisos = citas.desde_crossref(m, tabla_abrev)
                rev_probs = citas.revisar(cita, tabla_abrev)
                verified_citas[oid] = {
                    "api": "Crossref", "doi": doi, "cita": cita,
                    "avisos": avisos, "revisar": rev_probs,
                    "authors_raw": [(a.get("family", ""), a.get("given", "")) for a in m.get("author", [])],
                    "journal": (m.get("container-title") or [""])[0],
                }
                print(f"  OK  {oid}: {cita[:110]} | avisos={avisos}", flush=True)
            else:
                verified_citas[oid] = {"api": "Crossref", "doi": doi, "status": r.status_code}
                print(f"  HTTP {r.status_code} {oid}", flush=True)
        else:
            r = sess.get(f"https://api.datacite.org/dois/{doi}", timeout=20)
            if r.status_code == 200:
                attr = r.json()["data"]["attributes"]
                creators = [(c.get("familyName", ""), c.get("givenName", "")) if c.get("familyName") else (c.get("name", ""), "") for c in attr.get("creators", [])]
                verified_citas[oid] = {
                    "api": "DataCite", "doi": doi,
                    "title": (attr.get("titles") or [{}])[0].get("title", ""),
                    "year": attr.get("publicationYear"),
                    "creators_raw": creators,
                    "publisher": attr.get("publisher"),
                    "url": attr.get("url"),
                }
                print(f"  OK  {oid} (DataCite): ({attr.get('publicationYear')}) {creators[:3]} | {verified_citas[oid]['title'][:75]}", flush=True)
            else:
                verified_citas[oid] = {"api": "DataCite", "doi": doi, "status": r.status_code}
                print(f"  HTTP {r.status_code} {oid}", flush=True)
    except Exception as e:
        verified_citas[oid] = {"api": api, "doi": doi, "error": str(e)}
        print(f"  ERR {oid}: {e}", flush=True)

# 2. Search OpenAlex specifically for OPEN ACCESS Venezuelan invasive/naturalized plant papers
print("\n=== 2. SEARCHING OPENALEX FOR MORE OA VENEZUELAN INVASIVE PLANT PAPERS ===", flush=True)
OA_QUERIES = [
    "especies invasoras plantas Venezuela",
    "plantas invasoras Venezuela",
    "planta exotica invasora Venezuela",
    "invasive plant Venezuela",
    "naturalizada Venezuela Acta Botanica Venezuelica",
    "naturalizada Venezuela Ernstia",
    "Kalanchoe Venezuela",
    "Melinis minutiflora Venezuela",
    "Hyparrhenia rufa Venezuela",
    "Eichhornia crassipes Venezuela",
    "Calotropis procera Venezuela",
    "Cenchrus clandestinus Venezuela",
    "Pennisetum clandestinum Venezuela",
    "Hedychium coronarium Venezuela",
    "Syzygium jambos Venezuela",
    "Spathodea campanulata Venezuela",
    "Leucaena leucocephala invasora Venezuela",
    "Urochloa Venezuela sabana",
    "Ileana Herrera Venezuela invasive",
    "Halophila stipulacea Venezuela",
]
found_oa = {}
for q in OA_QUERIES:
    time.sleep(1.1)
    try:
        r = sess.get("https://api.openalex.org/works", params={
            "search": q,
            "filter": "is_oa:true",
            "per-page": 10,
            "select": "id,doi,title,publication_year,biblio,primary_location,open_access,authorships"
        }, timeout=20)
        if r.status_code == 200:
            for w in r.json().get("results", []):
                wid = w["id"]
                if wid in found_oa:
                    continue
                t = (w.get("title") or "").lower()
                # Filter to likely botany/Venezuela invasion
                if any(k in t for k in ["venezuela", "venezol", "ávila", "avila", "saroche", "roraima", "guayana", "orinoco", "llanos", "sucre", "aragua", "carabobo", "mérida", "merida", "zulia", "falcón", "falcon", "lara", "roques", "margarita", "páramo", "paramo", "maracaibo", "caracas", "táchira", "tachira"]):
                    if not any(bad in t for bad in ["pez", "fish", "leon", "pterois", "caracol", "achatina", "lissachatina", "coral", "unomia", "alga", "ulva", "insect", "harmonia", "bemisia", "virus", "bacteri", "hongo", "fungi", "aves", "bird", "mamifer", "raton", "cerdo", "rana", "anfib", "covid", "dengue", "malaria", "leishman", "chagas", "petroleo", "econom", "polit"]):
                        src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name", "")
                        pdf = (w.get("primary_location") or {}).get("pdf_url") or (w.get("open_access") or {}).get("oa_url")
                        found_oa[wid] = {
                            "year": w.get("publication_year"),
                            "title": w.get("title"),
                            "journal": src,
                            "doi": w.get("doi"),
                            "pdf_url": pdf,
                            "authors": [a["author"]["display_name"] for a in w.get("authorships", [])[:5]],
                            "query": q,
                        }
    except Exception as e:
        print(f"  ERR {q}: {e}", flush=True)

print(f"Found {len(found_oa)} candidate OA Venezuelan botanical works.", flush=True)
for i, w in enumerate(sorted(found_oa.values(), key=lambda x: -(x["year"] or 0)), 1):
    print(f"  {i:2d}. [{w['year']}] ({w['journal']}) {w['title']} | {w['doi']} | {w['pdf_url']}", flush=True)

(OUT / "verified_citas_and_oa_search.json").write_text(
    json.dumps({"verified_citas": verified_citas, "oa_candidates": list(found_oa.values())}, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
print("Saved verified_citas_and_oa_search.json", flush=True)
