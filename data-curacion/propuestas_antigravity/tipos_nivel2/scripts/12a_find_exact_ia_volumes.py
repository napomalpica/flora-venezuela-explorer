import json
import sys
import time
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2")
sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/2.0 (botanical curation; mailto:botanica@example.org)"})

found = {"ia": {}, "naturalis": {}, "plazi": {}}

def ia_search(label, q, rows=12):
    time.sleep(0.4)
    r = sess.get(
        "https://archive.org/advancedsearch.php",
        params={"q": q, "fl[]": ["identifier", "title", "volume", "date"], "rows": rows, "output": "json"},
        timeout=25,
    )
    if r.status_code == 403:
        print("HTTP 403 - sandbox blocked", flush=True)
        sys.exit(43)
    docs = r.json().get("response", {}).get("docs", []) if r.status_code == 200 else []
    found["ia"][label] = docs
    hits = [f"{d.get('identifier')}[vol={d.get('volume','')}]" for d in docs[:6]]
    print(f"  {label:28s}: {len(docs)} -> {', '.join(hits)}", flush=True)

print("=== 1. EXACT IA VOLUMES (collection:biodiversity + fulltext) ===", flush=True)
ia_search("Linnaea_21", 'collection:biodiversity AND title:Linnaea AND volume:(21 OR "v.21" OR "Bd.21")')
ia_search("Linnaea_36", 'collection:biodiversity AND title:Linnaea AND volume:(36 OR "v.36" OR "Bd.36")')
ia_search("BotMisc_2", 'title:("Botanical miscellany") AND (volume:2 OR volume:"v.2" OR volume:"v. 2")')
ia_search("TransLinnSoc_28", 'collection:biodiversity AND title:("Transactions of the Linnean Society") AND volume:(28 OR "v.28")')
ia_search("AnnSciNat_s5_17", 'collection:biodiversity AND title:("Annales des sciences naturelles") AND (volume:"ser.5:t.17" OR (volume:17 AND volume:5))')
ia_search("Flora_49", 'collection:biodiversity AND title:("Flora oder") AND volume:(49 OR "49" OR "v.49" OR "Jahrg.49")')
ia_search("JBot_55", 'collection:biodiversity AND title:("Journal of botany, British and foreign") AND volume:(55 OR "v.55")')
ia_search("KewBull_1919", 'collection:biodiversity AND title:("Bulletin of miscellaneous information") AND volume:1919')
ia_search("BotJahrb_45", 'collection:biodiversity AND title:("Botanische") AND volume:(45 OR "v.45" OR "Bd.45")')
ia_search("FlBras_14_4", 'collection:biodiversity AND title:("Flora Brasiliensis") AND volume:(14 OR "v.14")')
ia_search("HistFisCuba_11", 'collection:biodiversity AND title:("Historia fisica") AND volume:(11 OR "t.11" OR "v.11")')
ia_search("AnnMO_71", 'collection:biodiversity AND title:("Annals of the Missouri Botanical Garden") AND volume:(71 OR "v.71")')
ia_search("Repert_21", 'title:("Repertorium specierum novarum") AND volume:(21 OR "v.21" OR "Bd.21")')
ia_search("FilLechl", 'title:("Filices Lechlerianae" OR "Lechlerianae")')
ia_search("Prodr_15_2", 'collection:biodiversity AND title:("Prodromus systematis naturalis") AND volume:(15 OR "v.15" OR "pt.15")')

# Also try IA fulltext search for tricky ones!
print("\n=== 2. IA FULLTEXT SEARCH FOR EXACT TAXON STRINGS ===", flush=True)
for label, term in [
    ("ft_Nectandra_moritziana", '"Nectandra moritziana" AND "Moritz"'),
    ("ft_Pteris_obscura", '"Pteris obscura" AND "Funck"'),
    ("ft_Pteris_lechleri", '"Pteris Lechleri" AND "Lechler"'),
    ("ft_Palicourea_vagans", '"Palicourea vagans" AND "Wernham"'),
    ("ft_Passiflora_pamplonensis", '"Passiflora pamplonensis" AND "Funck"'),
    ("ft_Mendoncia_orbicularis", '"Mendoncia orbicularis" AND "Turrill"'),
    ("ft_Buchenavia_reticulata", '"Buchenavia reticulata" AND "3453"'),
    ("ft_Dioscorea_friesii", '"Dioscorea Friesii" OR "Dioscorea friesii"'),
    ("ft_Clidemia_killipii", '"Clidemia killipii" AND "Gleason"'),
    ("ft_Acalypha_membranacea", '"Acalypha membranacea" AND "Cuba"'),
]:
    ia_search(label, f'{term} AND mediatype:texts', rows=5)

print("\n=== 3. NATURALIS REPOSITORY & PHYTOKEYS FOR CREMASTOSPERMA (PIRIE 2005 & 2018) ===", flush=True)
try:
    r = sess.get("https://repository.naturalis.nl/api/publications?q=Cremastosperma+Pirie", timeout=20)
    print("  Naturalis API:", r.status_code, r.text[:400], flush=True)
    found["naturalis"]["api"] = r.text[:4000]
except Exception as e:
    print("  Naturalis ERR:", e, flush=True)

# Search Crossref for Pirie 2005 venezuelanum & Pirie 2018 PhytoKeys
for key, q in [
    ("Pirie_2005_venezuelanum", "Three New Rarely Collected or Endangered Species of Annonaceae from Venezuela Blumea 2005"),
    ("Pirie_2018_PhytoKeys", "Pirie Cremastosperma PhytoKeys 2018"),
]:
    time.sleep(2.1)
    r = sess.get("https://api.crossref.org/works", params={"query": q, "rows": 2}, timeout=25)
    if r.status_code == 200:
        items = r.json().get("message", {}).get("items", [])
        found["naturalis"][key] = items[:2]
        if items:
            it = items[0]
            print(f"  CR {key}: {it.get('DOI')} | {(it.get('container-title') or [''])[0]} {it.get('volume')}:{it.get('page')} | {(it.get('title') or [''])[0][:70]}", flush=True)

print("\n=== 4. PLAZI TREATMENTBANK SEARCH ===", flush=True)
for sp in ["Cremastosperma stenophyllum", "Cremastosperma venezuelanum", "Philodendron meraense", "Anthodiscus klugii"]:
    time.sleep(0.8)
    try:
        r = sess.get("https://tb.plazi.org/GgServer/srsStats/stats", params={"outputFields": "doc.uuid+tax.name+bib.year+bib.author", "FP-tax.name": sp, "format": "JSON"}, timeout=20)
        print(f"  Plazi {sp}: HTTP {r.status_code} {r.text[:250]}", flush=True)
        found["plazi"][sp] = r.text[:2000]
    except Exception as e:
        print(f"  Plazi {sp}: ERR {e}", flush=True)

(OUT / "ia_exact_volumes.json").write_text(json.dumps(found, ensure_ascii=False, indent=2), encoding="utf-8")
print("Saved ia_exact_volumes.json", flush=True)
