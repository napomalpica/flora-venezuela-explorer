import json
import re
import sys
import time
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2")
IMGS = OUT / "imagenes_verificacion"
IMGS.mkdir(exist_ok=True)

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/2.0 (botanical curation; mailto:botanica@example.org)"})

res = {}

# 1. Plazi UUID for Philodendron meraense (with groupingFields=doc.uuid!)
print("=== 1. PLAZI UUID Philodendron meraense ===", flush=True)
r = sess.get(
    "https://tb.plazi.org/GgServer/srsStats/stats",
    params={"outputFields": "doc.uuid+bib.year+bib.author+bib.title", "groupingFields": "doc.uuid", "FP-tax.name": "Philodendron meraense", "format": "JSON"},
    timeout=15,
)
if r.status_code == 403:
    print("HTTP 403 - sandbox blocked", flush=True)
    sys.exit(43)
print("  Plazi:", r.text[:800], flush=True)
res["plazi_meraense"] = r.text[:2000]
uuids = re.findall(r"[0-9A-F]{32}", r.text)
for u in dict.fromkeys(uuids):
    tx = sess.get(f"https://tb.plazi.org/GgServer/xml/{u}", timeout=15)
    if tx.status_code == 200:
        clean = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", tx.text))
        res[f"plazi_xml_{u}"] = clean[:5000]
        print(f"  Plazi XML {u}: {clean[:600]}", flush=True)

# 2. Download 6 critical NHMUK specimen images (preview JPG)
print("\n=== 2. NHMUK SPECIMEN IMAGES ===", flush=True)
nhm_imgs = [
    ("BM000938038_Dioscorea_Spruce3083.jpg", "https://data.nhm.ac.uk/media/b0615042-d8c6-4320-aabb-5c4172e42e08/preview"),
    ("BM013736914_Pteris_FunckSchlim599.jpg", "https://data.nhm.ac.uk/media/7dc25e8b-fa64-41fa-a270-25c5c4c66ec1/preview"),
    ("BM000058157_Palicourea_FunckSchlim1296.jpg", "https://data.nhm.ac.uk/media/2a109c67-ebc3-4498-bb02-dd93ce445b22/preview"),
    ("BM000993973_Nectandra_Moritz908.jpg", "https://data.nhm.ac.uk/media/24ced616-57f5-467b-aed8-2bbc26dd33bb/preview"),
    ("BM000601937_Passiflora_FunckSchlim1385.jpg", "https://data.nhm.ac.uk/media/c028d494-593d-4b5e-96aa-fdb8742c63a4/preview"),
    ("BM000953990_Triolena_Triana3869.jpg", "https://data.nhm.ac.uk/media/201d6d7d-e04f-4668-a149-bb96123824c4/preview"),
]
for fn, url in nhm_imgs:
    time.sleep(0.5)
    try:
        ri = sess.get(url, timeout=20)
        if ri.status_code == 200 and len(ri.content) > 5000:
            (IMGS / fn).write_bytes(ri.content)
            print(f"  Saved {fn} ({len(ri.content)//1024} KB)", flush=True)
        else:
            print(f"  {fn}: HTTP {ri.status_code}", flush=True)
    except Exception as e:
        print(f"  {fn}: ERR {e}", flush=True)

# 3. Exact IA scan pages: Linnaea 36 p. 90 (Pteris obscura) & Kew Bull 1919 p. 423 (Mendoncia orbicularis) & TransLinnSoc 28 p. 140 (Calophysa testiculata)
print("\n=== 3. IA SCAN PAGES VIA SCANDATA ===", flush=True)
ia_pages = [
    ("Linnaea_36_p90_Pteris_obscura.jpg", "mobot31753002428644", "90"),
    ("KewBull_1919_p423_Mendoncia_orbicularis.jpg", "mobot31753002257217", "423"),
    ("TransLinnSoc_28_p140_Calophysa_testiculata.jpg", "mobot31753002271572", "140"),
]
for fn, ia_id, pnum in ia_pages:
    time.sleep(0.5)
    try:
        sd = sess.get(f"https://archive.org/download/{ia_id}/{ia_id}_scandata.xml", timeout=20)
        if sd.status_code == 200:
            m = re.search(rf'<page\s+leafNum="(\d+)"[^>]*>.*?<pageNumber>{pnum}</pageNumber>', sd.text, re.DOTALL)
            if m:
                leaf = m.group(1)
                rp = sess.get(f"https://archive.org/download/{ia_id}/page/n{leaf}.jpg", timeout=25)
                if rp.status_code == 200 and len(rp.content) > 5000:
                    (IMGS / fn).write_bytes(rp.content)
                    print(f"  Saved {fn} (leaf {leaf}, {len(rp.content)//1024} KB)", flush=True)
                    res[fn] = {"ia_id": ia_id, "page": pnum, "leaf": leaf}
                else:
                    print(f"  {fn}: page HTTP {rp.status_code}", flush=True)
            else:
                print(f"  {fn}: page {pnum} not in scandata", flush=True)
        else:
            print(f"  {fn}: scandata HTTP {sd.status_code}", flush=True)
    except Exception as e:
        print(f"  {fn}: ERR {e}", flush=True)

# 4. Gallica SRU search for Annales des sciences naturelles Botanique ser 5 t 17 (1873) Passiflora pamplonensis
print("\n=== 4. GALLICA / IA SEARCH FOR Passiflora pamplonensis ===", flush=True)
try:
    rg = sess.get(
        "https://gallica.bnf.fr/SRU",
        params={"operation": "searchRetrieve", "version": "1.2", "query": '(gallica all "pamplonensis") and (gallica all "Passiflora")', "maximumRecords": 5},
        timeout=15,
    )
    print(f"  Gallica SRU: HTTP {rg.status_code}, len={len(rg.text)}", flush=True)
    arks = re.findall(r"https?://gallica\.bnf\.fr/ark:/12148/[a-z0-9]+", rg.text)
    print("  Gallica arks:", list(dict.fromkeys(arks))[:5], flush=True)
    res["gallica_arks"] = list(dict.fromkeys(arks))[:5]
except Exception as e:
    print("  Gallica ERR:", e, flush=True)

(OUT / "final_imgs_and_plazi.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
print("Saved final_imgs_and_plazi.json", flush=True)
