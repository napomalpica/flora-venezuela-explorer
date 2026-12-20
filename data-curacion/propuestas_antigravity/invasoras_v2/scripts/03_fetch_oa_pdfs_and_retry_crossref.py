import json
import shutil
import sys
import time
from pathlib import Path
import pymupdf
import requests

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "invasoras_v2"
PDF_DIR = OUT / "pdfs_abiertos"
PDF_DIR.mkdir(parents=True, exist_ok=True)
OLD_PDF = ROOT / "data-curacion" / "propuestas_antigravity" / "invasoras" / "pdfs_abiertos"

sys.path.insert(0, str(ROOT / "scripts"))
import citas

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/2.0 (mailto:botanica@example.org)"})
tabla_abrev = citas.abreviaturas()

# 1. Copy already-downloaded open PDFs from invasoras/pdfs_abiertos/ (only the verified VE ones) + download new ones
COPY_MAP = {
    "BelloPulido_2022_Crotalaria_lanceolata_Sucre.pdf": "BelloPulido_2022_Crotalaria_lanceolata_Sucre.pdf",
    "TorresLujan_2011_Asystasia_gangetica_Venezuela.pdf": "Lujan_2011_Asystasia_gangetica_Venezuela.pdf",
    "RodriguezGuia_2018_Halophila_stipulacea_Yapascua.pdf": "RodriguezGuia_2018_Halophila_stipulacea_Yapascua.pdf",
    "Barrios_2026_Halophila_stipulacea_Cata.pdf": "BarriosMontilla_2026_Halophila_stipulacea_Cata.pdf",
    "Azadirachta_indica_dosel_LUZ_2020.pdf": "Finol_2019_Azadirachta_indica_LUZ.pdf",
    "Poa_annua_Polypogon_elongatus_Guayana_2010.pdf": "DelascioChitty_2010_Poa_annua_Polypogon_elongatus.pdf",
}
for src_name, dst_name in COPY_MAP.items():
    src = OLD_PDF / src_name
    dst = PDF_DIR / dst_name
    if src.exists() and not dst.exists():
        shutil.copy2(src, dst)
        print(f"  COPIED {dst_name}", flush=True)

NEW_PDFS = [
    ("HerrandoMoraira_2020_Kalanchoe_houghtonii.pdf", "https://www.nature.com/articles/s41598-020-60079-2.pdf"),
    ("Meier_2006_Persicaria_Avila.pdf", "https://saber.ucv.ve/ojs/index.php/rev_abv/article/download/776/720"),
    ("Gayana_2020_bioinvasiones_marinas_Venezuela.pdf", "https://www.scielo.cl/pdf/gayana/v84n1/0717-6538-gayana-84-01-1.pdf"),
    ("Macrofauna_Yapascua_Halophila_2026.pdf", "https://iov-udo.com/revista/index.php/boletin57-1/article/download/711/652"),
]

print("=== 1. DOWNLOADING NEW OPEN-ACCESS PDFs ===", flush=True)
for fname, url in NEW_PDFS:
    dest = PDF_DIR / fname
    if dest.exists():
        print(f"  CACHED {fname}", flush=True)
        continue
    time.sleep(1.2)
    try:
        r = sess.get(url, timeout=45)
        if r.status_code == 200 and r.content[:4] == b"%PDF":
            dest.write_bytes(r.content)
            doc = pymupdf.open(dest)
            n = len(doc)
            doc.close()
            print(f"  OK  {fname} ({len(r.content):,} bytes, {n} pp.)", flush=True)
        else:
            print(f"  FAIL {fname}: HTTP {r.status_code} head={r.content[:25]}", flush=True)
    except Exception as e:
        print(f"  ERR {fname}: {e}", flush=True)

# 2. Retry Crossref for 429 DOIs + Gayana 2020 (polite 2.5s spacing)
prev = json.loads((OUT / "verified_citas_and_oa_search.json").read_text(encoding="utf-8"))
vc = prev["verified_citas"]
RETRY_DOIS = [
    ("herrando_moraira_2020", "10.1038/s41598-020-60079-2"),
    ("koutika_richardson_2019", "10.1186/s40663-019-0159-1"),
    ("herrera_et_al_2012", "10.1007/s10144-011-0282-5"),
    ("herrera_et_al_2016a", "10.1016/j.jaridenv.2016.04.007"),
    ("herrera_et_al_2018", "10.1016/S1002-0160(18)60029-3"),
    ("vera_et_al_2014", "10.18475/cjos.v48i1.a11"),
    ("safont_et_al_2014", "10.1080/14772000.2014.918061"),
    ("baruch_et_al_1985", "10.1007/BF00384945"),
    ("baruch_1996", "10.1007/978-3-642-78969-4_5"),
    ("baruch_jackson_2005", "10.1007/s00442-005-0153-x"),
    ("llambi_et_al_2018", "10.1016/j.ppees.2017.05.002"),
    ("lopes_et_al_2023", "10.1016/j.pecon.2023.02.005"),
    ("gayana_2020", "10.4067/s0717-65382020000100001"),
]
print("\n=== 2. CROSSREF RETRIES (POLITE) ===", flush=True)
for oid, doi in RETRY_DOIS:
    if oid in vc and vc[oid].get("cita"):
        continue
    time.sleep(2.5)
    try:
        r = sess.get(f"https://api.crossref.org/works/{doi}", timeout=25)
        if r.status_code == 200:
            m = r.json()["message"]
            cita, avisos = citas.desde_crossref(m, tabla_abrev)
            vc[oid] = {
                "api": "Crossref", "doi": doi, "cita": cita,
                "avisos": avisos, "revisar": citas.revisar(cita, tabla_abrev),
                "authors_raw": [(a.get("family", ""), a.get("given", "")) for a in m.get("author", [])],
                "journal": (m.get("container-title") or [""])[0],
            }
            print(f"  OK  {oid}: {cita[:115]}", flush=True)
        else:
            print(f"  HTTP {r.status_code} {oid}", flush=True)
    except Exception as e:
        print(f"  ERR {oid}: {e}", flush=True)

prev["verified_citas"] = vc
(OUT / "verified_citas_and_oa_search.json").write_text(json.dumps(prev, ensure_ascii=False, indent=2), encoding="utf-8")

# 3. Full GBIF Occurrence API fetch for all absent candidate species (PRESERVED_SPECIMEN + HUMAN_OBSERVATION counts)
print("\n=== 3. FULL GBIF API AUDIT FOR ABSENT CANDIDATES ===", flush=True)
ALTAS_TAXA = [
    ("Kalanchoe × houghtonii", "60441904-2"),
    ("Salsola tragus", "303404-2"),
    ("Salsola kali", "303401-2"),
    ("Acacia mangium", "470839-1"),
    ("Vachellia nilotica", "77089275-1"),
    ("Albizia procera", "473360-1"),
    ("Psidium cattleianum", "600825-1"),
    ("Solanum nigrum", "30048260-2"),
    ("Typha latifolia", "836870-1"),
    ("Typha angustifolia", "259280-2"),
    ("Amaranthus retroflexus", "10698-2"),
    ("Pinus patula", "314961-2"),
]
gbif_altas = {}
for name, pid in ALTAS_TAXA:
    time.sleep(1.1)
    try:
        m = sess.get("https://api.gbif.org/v1/species/match", params={"name": name, "kingdom": "Plantae"}, timeout=20).json()
        ukey = m.get("usageKey")
        time.sleep(1.1)
        occ_spec = sess.get("https://api.gbif.org/v1/occurrence/search", params={
            "taxonKey": ukey, "country": "VE", "basisOfRecord": "PRESERVED_SPECIMEN", "limit": 30
        }, timeout=20).json()
        time.sleep(1.1)
        occ_obs = sess.get("https://api.gbif.org/v1/occurrence/search", params={
            "taxonKey": ukey, "country": "VE", "basisOfRecord": "HUMAN_OBSERVATION", "limit": 5
        }, timeout=20).json()
        specs = []
        for r in occ_spec.get("results", []):
            specs.append({
                "gbifID": r.get("key"),
                "url": f"https://www.gbif.org/occurrence/{r.get('key')}",
                "institutionCode": r.get("institutionCode") or r.get("collectionCode") or "",
                "catalogNumber": r.get("catalogNumber") or "",
                "scientificName": r.get("scientificName") or "",
                "recordedBy": r.get("recordedBy") or "",
                "recordNumber": r.get("recordNumber") or "",
                "eventDate": r.get("eventDate") or str(r.get("year") or ""),
                "stateProvince": r.get("stateProvince") or "",
                "locality": r.get("locality") or "",
                "verbatimLocality": r.get("verbatimLocality") or "",
                "habitat": r.get("habitat") or "",
                "occurrenceRemarks": r.get("occurrenceRemarks") or "",
                "establishmentMeans": r.get("establishmentMeans") or "",
                "identifiedBy": r.get("identifiedBy") or "",
                "dateIdentified": r.get("dateIdentified") or "",
                "decimalLatitude": r.get("decimalLatitude"),
                "decimalLongitude": r.get("decimalLongitude"),
            })
        gbif_altas[name] = {
            "powo_id": pid,
            "gbif_usageKey": ukey,
            "gbif_matched": m.get("scientificName"),
            "preserved_count": occ_spec.get("count", 0),
            "human_obs_count": occ_obs.get("count", 0),
            "specimens": specs,
        }
        print(f"  {name:24s} -> preserved={occ_spec.get('count',0):2d} | human_obs={occ_obs.get('count',0):3d}", flush=True)
    except Exception as e:
        print(f"  ERR {name}: {e}", flush=True)

(OUT / "gbif_altas_full.json").write_text(json.dumps(gbif_altas, ensure_ascii=False, indent=2), encoding="utf-8")
print("Saved gbif_altas_full.json", flush=True)
