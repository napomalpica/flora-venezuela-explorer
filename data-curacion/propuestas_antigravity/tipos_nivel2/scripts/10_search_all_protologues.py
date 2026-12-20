import json
import sys
import time
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2")
sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/2.0 (botanical curation; mailto:botanica@example.org)"})

results = {"ia": {}, "crossref": {}, "plazi": {}, "extra_gbif": {}}

# 1. Search Internet Archive for the historical BHL volumes we need
ia_queries = [
    ("Linnaea_21_1848_Nectandra", 'title:("Linnaea") AND ("21" OR "1848") AND mediatype:texts'),
    ("Linnaea_22_1849_Miconia", 'title:("Linnaea") AND ("22" OR "1849") AND mediatype:texts'),
    ("Linnaea_32_1863_Phyllanthus", 'title:("Linnaea") AND ("32" OR "1863") AND mediatype:texts'),
    ("BotMisc_2_1831_Lycopodium", 'title:("Botanical Miscellany") AND mediatype:texts'),
    ("ChlorisAndina_2_1861", 'title:("Chloris andina") AND mediatype:texts'),
    ("TransLinnSoc_28_1871_Triana", 'title:("Transactions of the Linnean Society") AND ("28" OR "1871" OR "1872" OR "1873") AND mediatype:texts'),
    ("AnnSciNatBot_s5_17_1873", 'title:("Annales des sciences naturelles") AND ("17" OR "1873") AND mediatype:texts'),
    ("Flora_49_1866_Eichler", 'title:("Flora") AND ("49" OR "1866") AND (creator:("Regensburg") OR subject:("Botany")) AND mediatype:texts'),
    ("JBot_55_1917_Wernham", 'title:("Journal of botany") AND ("55" OR "1917") AND mediatype:texts'),
    ("KewBull_1919_Turrill", 'title:("Bulletin of miscellaneous information") AND ("1919") AND mediatype:texts'),
    ("BullHerbBoiss_5_1897_Lindau", 'title:("Bulletin de l\'Herbier Boissier") AND ("1897" OR "5") AND mediatype:texts'),
    ("FlBras_14_4_1886_Cogniaux", 'title:("Flora Brasiliensis") AND ("14" OR "Melastomaceae" OR "Melastomataceae") AND mediatype:texts'),
    ("FilLechl_1859_Mett", 'title:("Filices Lechlerianae") AND mediatype:texts'),
    ("BotJahrb_45_1911_Bitter", 'title:("Botanische Jahrbücher" OR "Botanische Jahrbucher") AND ("45" OR "1911") AND mediatype:texts'),
    ("HistFisCuba_11_1850_Rich", 'title:("Historia fisica, politica y natural de la isla de Cuba") AND mediatype:texts'),
    ("RepertSpecNov_21_1925_Knuth", 'title:("Repertorium specierum novarum") AND ("21" OR "1925") AND mediatype:texts'),
    ("BullTorrey_68_1941_Gleason", 'title:("Bulletin of the Torrey Botanical Club") AND ("68" OR "1941") AND mediatype:texts'),
    ("ArchJardBotRio_4_1925_Ducke", 'title:("Archivos do Jardim Botanico do Rio de Janeiro") AND ("4" OR "1925") AND mediatype:texts'),
    ("Prodr_15_2_1866_Acalypha", 'title:("Prodromus systematis naturalis regni vegetabilis") AND ("15" OR "XV") AND mediatype:texts'),
]

print("=== 1. INTERNET ARCHIVE SEARCHES ===", flush=True)
for i, (key, q) in enumerate(ia_queries):
    time.sleep(0.5)
    try:
        r = sess.get(
            "https://archive.org/advancedsearch.php",
            params={"q": q, "fl[]": ["identifier", "title", "date", "volume", "collection"], "rows": 8, "output": "json"},
            timeout=25,
        )
        if r.status_code == 403 and i == 0:
            print("HTTP 403 - sandbox blocked", flush=True)
            sys.exit(43)
        if r.status_code == 200:
            docs = r.json().get("response", {}).get("docs", [])
            results["ia"][key] = docs
            ids = [f"{d.get('identifier')} ({str(d.get('title',''))[:45]} | {d.get('date','')})" for d in docs[:4]]
            print(f"  {key:30s}: {len(docs)} -> {'; '.join(ids)}", flush=True)
        else:
            print(f"  {key}: HTTP {r.status_code}", flush=True)
    except Exception as e:
        print(f"  {key}: ERR {e}", flush=True)

print("\n=== 2. CROSSREF SEARCHES FOR MODERN PAPERS ===", flush=True)
cr_queries = [
    ("Pirie_2005_Blumea_Cremastosperma", "Pirie Cremastosperma Blumea 2005"),
    ("Prance_1971_Brittonia_Anthodiscus_klugii", "Prance Anthodiscus klugii Brittonia 1971"),
    ("Croat_2019_Webbia_Philodendron_meraense", "Croat Philodendron meraense Webbia 2019"),
    ("Michelangeli_2018_Brittonia_Miconia_ellsworthii", "Michelangeli Miconia Brittonia 2018"),
    ("Steyermark_Luteyn_1984_Phyllanthus_jablonskianus", "Steyermark Luteyn Phyllanthus jablonskianus"),
    ("Gere_Boatwright_2017_Terminalia_corrugata", "Gere Boatwright Terminalia corrugata 2017"),
    ("Webster_1992_Astrocasia_jacobinensis", "Webster Astrocasia jacobinensis Systematic Botany 1992"),
]
for key, q in cr_queries:
    time.sleep(2.1)
    try:
        r = sess.get("https://api.crossref.org/works", params={"query": q, "rows": 3}, timeout=25)
        if r.status_code == 200:
            items = r.json().get("message", {}).get("items", [])
            slim = []
            for it in items:
                slim.append({
                    "DOI": it.get("DOI"),
                    "title": (it.get("title") or [""])[0],
                    "author": [f"{a.get('family','')}, {a.get('given','')}" for a in (it.get("author") or [])],
                    "journal": (it.get("container-title") or [""])[0],
                    "volume": it.get("volume"),
                    "issue": it.get("issue"),
                    "page": it.get("page"),
                    "year": (it.get("published-print") or it.get("published-online") or it.get("issued") or {}).get("date-parts", [[None]])[0][0],
                    "URL": it.get("URL"),
                })
            results["crossref"][key] = slim
            if slim:
                s0 = slim[0]
                print(f"  {key:48s}: {s0['DOI']} | {s0['journal']} {s0['volume']}:{s0['page']} ({s0['year']}) | {s0['title'][:60]}", flush=True)
        else:
            print(f"  {key}: HTTP {r.status_code}", flush=True)
    except Exception as e:
        print(f"  {key}: ERR {e}", flush=True)

print("\n=== 3. EXTRA GBIF CHECKS (Nichare 397, Fendler Acalypha) ===", flush=True)
for label, params in [
    ("Nichare_397", {"q": "Nichare", "recordNumber": "397", "country": "VE", "limit": 10}),
    ("Anthodiscus_VE", {"genusKey": "3189677", "country": "VE", "limit": 15}),
    ("Fendler_Acalypha_Tovar", {"q": "Fendler", "scientificName": "Acalypha", "country": "VE", "limit": 15}),
]:
    time.sleep(0.9)
    try:
        r = sess.get("https://api.gbif.org/v1/occurrence/search", params=params, timeout=20)
        if r.status_code == 200:
            rows = [{
                "gbifID": x.get("gbifID"), "inst": x.get("institutionCode"), "cat": x.get("catalogNumber"),
                "sci": x.get("scientificName"), "type": x.get("typeStatus"), "col": x.get("recordedBy"),
                "num": x.get("recordNumber"), "loc": x.get("locality"), "date": x.get("eventDate")
            } for x in r.json().get("results", [])]
            results["extra_gbif"][label] = rows
            print(f"  {label}: {len(rows)} hits", flush=True)
    except Exception as e:
        print(f"  {label}: ERR {e}", flush=True)

(OUT / "protologue_search_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print("Saved protologue_search_results.json", flush=True)
