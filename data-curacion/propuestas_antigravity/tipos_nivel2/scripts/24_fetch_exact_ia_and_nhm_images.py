import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2")
IMGS = OUT / "imagenes_verificacion"
IMGS.mkdir(exist_ok=True)

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/2.0 (botanical curation; mailto:botanica@example.org)"})

res = {}

# 1. Exact IA scan pages using proper ElementTree XML parsing on scandata.xml!
print("=== 1. EXACT IA SCAN PAGES (XML PARSED) ===", flush=True)
ia_pages = [
    ("Linnaea_36_p90_Pteris_obscura.jpg", "mobot31753002428644", "90"),
    ("Linnaea_21_p503_Nectandra_moritziana.jpg", "mobot31753002428503", "503"),
    ("Linnaea_21_p504_Nectandra_moritziana.jpg", "mobot31753002428503", "504"),
    ("KewBull_1919_p423_Mendoncia_orbicularis.jpg", "mobot31753002257217", "423"),
    ("TransLinnSoc_28_p140_Calophysa_testiculata.jpg", "mobot31753002271572", "140"),
]
sd_cache = {}
for i, (fn, ia_id, pnum) in enumerate(ia_pages):
    if ia_id not in sd_cache:
        time.sleep(0.4)
        r = sess.get(f"https://archive.org/download/{ia_id}/{ia_id}_scandata.xml", timeout=20)
        if r.status_code == 403 and i == 0:
            print("HTTP 403 - sandbox blocked", flush=True)
            sys.exit(43)
        sd_cache[ia_id] = r.text if r.status_code == 200 else ""
    xml_txt = sd_cache[ia_id]
    if not xml_txt:
        print(f"  {fn}: no scandata", flush=True)
        continue
    root = ET.fromstring(xml_txt)
    leaf = None
    for pg in root.iter("page"):
        pn = pg.findtext("pageNumber")
        if pn and pn.strip() == pnum:
            leaf = pg.attrib.get("leafNum")
            break
    if leaf:
        time.sleep(0.4)
        rp = sess.get(f"https://archive.org/download/{ia_id}/page/n{leaf}.jpg", timeout=25)
        if rp.status_code == 200 and len(rp.content) > 5000:
            (IMGS / fn).write_bytes(rp.content)
            print(f"  Saved {fn} (leafNum={leaf}, {len(rp.content)//1024} KB)", flush=True)
            res[fn] = {"ia_id": ia_id, "page": pnum, "leaf": leaf}
        else:
            print(f"  {fn}: leaf {leaf} HTTP {rp.status_code}", flush=True)
    else:
        print(f"  {fn}: page {pnum} not found in scandata", flush=True)

# 2. NHMUK specimen images via bare media URL (or IIIF)
print("\n=== 2. NHMUK SPECIMEN IMAGES (BARE URL / THUMBNAIL) ===", flush=True)
nhm_imgs = [
    ("BM000938038_Dioscorea_Spruce3083.jpg", "https://data.nhm.ac.uk/media/b0615042-d8c6-4320-aabb-5c4172e42e08"),
    ("BM013736914_Pteris_FunckSchlim599.jpg", "https://data.nhm.ac.uk/media/7dc25e8b-fa64-41fa-a270-25c5c4c66ec1"),
    ("BM000058157_Palicourea_FunckSchlim1296.jpg", "https://data.nhm.ac.uk/media/2a109c67-ebc3-4498-bb02-dd93ce445b22"),
    ("BM000993973_Nectandra_Moritz908.jpg", "https://data.nhm.ac.uk/media/24ced616-57f5-467b-aed8-2bbc26dd33bb"),
    ("BM000601937_Passiflora_FunckSchlim1385.jpg", "https://data.nhm.ac.uk/media/c028d494-593d-4b5e-96aa-fdb8742c63a4"),
]
for fn, url in nhm_imgs:
    time.sleep(0.5)
    try:
        # Try IIIF or bare URL
        ri = sess.get(url, timeout=20, allow_redirects=True)
        print(f"  {fn}: HTTP {ri.status_code} ct={ri.headers.get('content-type')} len={len(ri.content)}", flush=True)
        if ri.status_code == 200 and len(ri.content) > 5000 and "image" in ri.headers.get("content-type", ""):
            (IMGS / fn).write_bytes(ri.content)
            print(f"    -> Saved {fn}", flush=True)
    except Exception as e:
        print(f"  {fn}: ERR {e}", flush=True)

# 3. Search IA for Annales des sciences naturelles Botanique 1873 (Prodromus Florae Novo-Granatensis Passiflora)
print("\n=== 3. IA SEARCH FOR Passiflora pamplonensis (Prodromus Florae Novo-Granatensis) ===", flush=True)
for q in [
    'title:("Prodromus florae novo-granatensis") AND mediatype:texts',
    'title:("Annales des sciences naturelles") AND creator:("Brongniart" OR "Decaisne") AND volume:17 AND mediatype:texts',
]:
    r = sess.get("https://archive.org/advancedsearch.php", params={"q": q, "fl[]": ["identifier", "title", "volume", "date"], "rows": 8, "output": "json"}, timeout=15)
    docs = r.json().get("response", {}).get("docs", []) if r.status_code == 200 else []
    print(f"  Query -> {[(d.get('identifier'), d.get('volume'), str(d.get('title',''))[:40]) for d in docs]}", flush=True)
    res[q[:30]] = docs

# 4. Check Plazi TreatmentBank search HTML for Philodendron meraense (exact URL) & Webbia OAJ
print("\n=== 4. WEBBIA / PLAZI CHECK FOR Philodendron meraense ===", flush=True)
try:
    r = sess.get("https://tb.plazi.org/GgServer/search?tax.name=Philodendron+meraense", timeout=15)
    uuids = list(dict.fromkeys(re.findall(r"[0-9A-F]{32}", r.text)))
    print(f"  Plazi HTML search: HTTP {r.status_code}, uuids={uuids[:5]}", flush=True)
    res["plazi_html_uuids"] = uuids[:5]
except Exception as e:
    print("  Plazi HTML ERR:", e, flush=True)

(OUT / "exact_pages_check.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
print("Done!", flush=True)
