import json
import re
import time
from pathlib import Path
import pymupdf
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\invasoras")
PDF_DIR = OUT / "pdfs_abiertos"
PDF_DIR.mkdir(parents=True, exist_ok=True)

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/1.0 (open-access botanical research; mailto:research@example.org)"})

# 1. Download 4 high-value open-access PDFs
PDFS = [
    ("Herrera_et_al_2016_Manual_Plantas_Invasoras_Sudamerica.pdf",
     "https://bibliotecadigital.ciren.cl/server/api/core/bitstreams/cd686471-0138-472f-8037-9f991f2396a9/content"),
    ("Poa_annua_Polypogon_elongatus_Guayana_2010.pdf",
     "https://saber.ucv.ve/ojs/index.php/rev_abv/article/download/2762/2648"),
    ("Azadirachta_indica_dosel_LUZ_2020.pdf",
     "https://produccioncientificaluz.org/index.php/boletin/article/download/32964/34568"),
    ("Koutika_Richardson_2019_Acacia_mangium.pdf",
     "https://forestecosyst.springeropen.com/track/pdf/10.1186/s40663-019-0159-1"),
]

print("=== 1. DOWNLOADING OPEN-ACCESS PDFs ===", flush=True)
dl_summary = {}
for fname, url in PDFS:
    dest = PDF_DIR / fname
    if not dest.exists():
        time.sleep(1.1)
        try:
            r = sess.get(url, timeout=90)
            if r.status_code == 200 and r.content[:4] == b"%PDF":
                dest.write_bytes(r.content)
                print(f"  OK  {fname} ({len(r.content):,} bytes)", flush=True)
            else:
                print(f"  FAIL {fname}: HTTP {r.status_code}, head={r.content[:30]}", flush=True)
                dl_summary[fname] = {"ok": False, "status": r.status_code}
                continue
        except Exception as e:
            print(f"  ERR  {fname}: {str(e)[:120]}", flush=True)
            dl_summary[fname] = {"ok": False, "error": str(e)[:120]}
            continue
    else:
        print(f"  CACHED {fname} ({dest.stat().st_size:,} bytes)", flush=True)
    try:
        doc = pymupdf.open(dest)
        npg = len(doc)
        p1 = re.sub(r"\s+", " ", doc[0].get_text()).strip()[:250]
        doc.close()
        dl_summary[fname] = {"ok": True, "pages": npg, "p1": p1}
        print(f"    -> {npg} pp. | {p1[:150]}", flush=True)
    except Exception as e:
        dl_summary[fname] = {"ok": True, "err": str(e)}

# 2. Find exact verified DOIs for Llambi et al. (Rumex acetosella in Venezuelan paramos) via OpenAlex
print("\n=== 2. VERIFYING LLAMBI ET AL. (RUMEX ACETOSELLA) VIA OPENALEX ===", flush=True)
llambi_queries = [
    "Reciprocal interactions between a facilitator natives and exotics in tropical alpine plant communities",
    "Ecophysiology of Dominant Plant Species during Old-Field Succession in a High Tropical Andean Ecosystem",
    "Bello-Pulido Halophila stipulacea Los Roques",
]
verified_extra = []
for q in llambi_queries:
    time.sleep(1.1)
    try:
        r = sess.get("https://api.openalex.org/works", params={
            "search": q, "per-page": 3,
            "select": "doi,title,publication_year,biblio,primary_location,open_access,authorships"
        }, timeout=20)
        if r.status_code == 200:
            for w in r.json().get("results", [])[:2]:
                authors = [a["author"]["display_name"] for a in w.get("authorships", [])[:6]]
                src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name", "")
                bib = w.get("biblio") or {}
                item = {
                    "query": q, "year": w.get("publication_year"), "title": w.get("title"),
                    "authors": authors, "journal": src,
                    "vol": bib.get("volume"), "issue": bib.get("issue"),
                    "first_page": bib.get("first_page"), "last_page": bib.get("last_page"),
                    "doi": w.get("doi"),
                    "is_oa": (w.get("open_access") or {}).get("is_oa"),
                    "oa_url": (w.get("open_access") or {}).get("oa_url"),
                }
                verified_extra.append(item)
                print(f"  [{item['year']}] {item['journal']} {item['vol']}({item['issue']}):{item['first_page']}-{item['last_page']} | {item['doi']} | {item['title']}", flush=True)
    except Exception as e:
        print(f"  ERR {q}: {e}", flush=True)

# 3. Fetch detailed GBIF Venezuela herbarium vouchers for the 8 absent invasive/GRIIS candidates
print("\n=== 3. DETAILED GBIF VE SPECIMENS FOR 8 ABSENT CANDIDATES ===", flush=True)
CANDIDATES = [
    "Kalanchoe × houghtonii",
    "Acacia mangium",
    "Albizia procera",
    "Solanum nigrum",
    "Typha latifolia",
    "Psidium cattleianum",
    "Vachellia nilotica",
    "Typha angustifolia",
]
gbif_details = {}
for name in CANDIDATES:
    time.sleep(1.1)
    try:
        m = sess.get("https://api.gbif.org/v1/species/match", params={"name": name, "kingdom": "Plantae"}, timeout=20).json()
        ukey = m.get("usageKey")
        acc_name = m.get("scientificName")
        time.sleep(1.1)
        occ = sess.get("https://api.gbif.org/v1/occurrence/search", params={
            "taxonKey": ukey, "country": "VE", "basisOfRecord": "PRESERVED_SPECIMEN", "limit": 10
        }, timeout=20).json()
        time.sleep(1.1)
        occ_all = sess.get("https://api.gbif.org/v1/occurrence/search", params={
            "taxonKey": ukey, "country": "VE", "limit": 5
        }, timeout=20).json()
        specs = []
        for r in occ.get("results", []):
            specs.append({
                "gbif_id": r.get("key"),
                "url": f"https://www.gbif.org/occurrence/{r.get('key')}",
                "institution": r.get("institutionCode") or r.get("collectionCode") or "",
                "catalogNumber": r.get("catalogNumber") or "",
                "recordedBy": r.get("recordedBy") or "",
                "recordNumber": r.get("recordNumber") or "",
                "year": r.get("year") or "",
                "stateProvince": r.get("stateProvince") or "",
                "locality": (r.get("locality") or r.get("verbatimLocality") or "")[:140],
                "scientificName": r.get("scientificName") or "",
                "identifiedBy": r.get("identifiedBy") or "",
                "has_image": any(med.get("type") == "StillImage" for med in (r.get("media") or [])),
            })
        gbif_details[name] = {
            "gbif_usageKey": ukey,
            "gbif_matched": acc_name,
            "ve_preserved_count": occ.get("count", 0),
            "ve_total_count": occ_all.get("count", 0),
            "specimens": specs,
        }
        print(f"  {name}: matched={acc_name} | VE preserved={occ.get('count',0)}, total={occ_all.get('count',0)}", flush=True)
        for sp in specs[:3]:
            print(f"     -> [{sp['institution']} {sp['catalogNumber']}] {sp['recordedBy']} {sp['recordNumber']} ({sp['year']}) | {sp['stateProvince']} | {sp['locality']} | img={sp['has_image']} | {sp['url']}", flush=True)
    except Exception as e:
        print(f"  ERR {name}: {e}", flush=True)

(OUT / "step13_results.json").write_text(
    json.dumps({"downloads": dl_summary, "verified_extra_bib": verified_extra, "gbif_absent_candidates": gbif_details}, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
print("\nSaved step13_results.json", flush=True)
