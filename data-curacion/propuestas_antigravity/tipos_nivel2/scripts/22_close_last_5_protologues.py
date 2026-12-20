import json
import re
import sys
import time
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2")
CACHE = OUT / "ia_txt_cache"
IMGS = OUT / "imagenes_verificacion"
IMGS.mkdir(exist_ok=True)

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/2.0 (botanical curation; mailto:botanica@example.org)"})

res = {}

# 1. Passiflora pamplonensis: Ann. Sci. Nat., Bot. ser. 5, t. 17 (1873) -> check annalesdesscienc5171unse or IA search
print("=== 1. Passiflora pamplonensis (Ann. Sci. Nat. Bot. ser.5 t.17, 1873) ===", flush=True)
r = sess.get(
    "https://archive.org/advancedsearch.php",
    params={
        "q": 'title:("Annales des sciences naturelles") AND ("Botanique" OR "botanique") AND ("17" OR "1873") AND mediatype:texts',
        "fl[]": ["identifier", "title", "volume", "date"], "rows": 12, "output": "json"
    },
    timeout=25
)
if r.status_code == 403:
    print("HTTP 403 - sandbox blocked", flush=True)
    sys.exit(43)
docs = r.json().get("response", {}).get("docs", [])
print("  AnnSciNat Bot candidates:", [(d.get("identifier"), d.get("volume")) for d in docs], flush=True)
res["ann_sci_nat_bot"] = docs

# Try downloading djvu.txt for annalesdesscienc5171unse and any matching Botanique vol 17
cands = ["annalesdesscienc5171unse"] + [d["identifier"] for d in docs if "17" in str(d.get("volume", "")) or "17" in d["identifier"]]
for cid in dict.fromkeys(cands):
    time.sleep(0.5)
    u = f"https://archive.org/download/{cid}/{cid}_djvu.txt"
    rr = sess.get(u, timeout=35)
    if rr.status_code == 200 and len(rr.text) > 1000:
        if re.search(r"pamplonensis", rr.text, re.IGNORECASE):
            (CACHE / f"{cid}_djvu.txt").write_text(rr.text, encoding="utf-8", errors="replace")
            m = re.search(r"pamplonensis", rr.text, re.IGNORECASE)
            snip = re.sub(r"\s+", " ", rr.text[max(0, m.start()-300):min(len(rr.text), m.end()+1200)])
            print(f"  HIT Passiflora pamplonensis in {cid}!\n    {snip}", flush=True)
            res["Passiflora_pamplonensis_hit"] = {"ia_id": cid, "excerpt": snip}
            break
        else:
            print(f"  {cid}: no 'pamplonensis' (len={len(rr.text)})", flush=True)

# 2. Plazi / Zenodo for Philodendron meraense (Croat 2019 Webbia 74: 221)
print("\n=== 2. Zenodo / Plazi for Philodendron meraense ===", flush=True)
rz = sess.get("https://zenodo.org/api/records", params={"q": '"Philodendron meraense"', "size": 5}, timeout=25)
if rz.status_code == 200:
    hits = rz.json().get("hits", {}).get("hits", [])
    print(f"  Zenodo hits: {len(hits)}", flush=True)
    for h in hits[:3]:
        meta = h.get("metadata", {})
        desc = re.sub(r"<[^>]+>", " ", meta.get("description", ""))
        desc = re.sub(r"\s+", " ", desc)
        print(f"    ID={h.get('id')} | title={meta.get('title')} | doi={meta.get('doi')}\n    desc={desc[:900]}", flush=True)
        res["Philodendron_meraense_zenodo"] = {"id": h.get("id"), "title": meta.get("title"), "doi": meta.get("doi"), "description": desc[:4000]}

# 3. Mendoncia orbicularis (Kew Bull. 1919: 423) - check IA metadata for mobot31753002257217 or search IA for Kew Bull 1919
print("\n=== 3. Mendoncia orbicularis (Kew Bull 1919: 423) ===", flush=True)
rm = sess.get("https://archive.org/metadata/mobot31753002257217/files", timeout=25)
if rm.status_code == 200:
    fnames = [f.get("name") for f in rm.json().get("result", [])]
    print("  mobot31753002257217 files:", [x for x in fnames if any(ext in x for ext in [".txt", ".xml", ".pdf", "hocr"])][:10], flush=True)
rk = sess.get(
    "https://archive.org/advancedsearch.php",
    params={"q": 'title:("Bulletin of miscellaneous information") AND ("1919") AND mediatype:texts', "fl[]": ["identifier", "title", "volume"], "rows": 10, "output": "json"},
    timeout=25
)
if rk.status_code == 200:
    kdocs = rk.json().get("response", {}).get("docs", [])
    print("  Kew Bull 1919 IA:", [(d.get("identifier"), d.get("volume")) for d in kdocs], flush=True)
    for kd in kdocs:
        kid = kd["identifier"]
        rr = sess.get(f"https://archive.org/download/{kid}/{kid}_djvu.txt", timeout=35)
        if rr.status_code == 200 and re.search(r"orbicularis", rr.text, re.IGNORECASE):
            m = re.search(r"orbicularis", rr.text, re.IGNORECASE)
            snip = re.sub(r"\s+", " ", rr.text[max(0, m.start()-300):min(len(rr.text), m.end()+1200)])
            print(f"  HIT Mendoncia orbicularis in {kid}!\n    {snip}", flush=True)
            res["Mendoncia_orbicularis_hit"] = {"ia_id": kid, "excerpt": snip}
            break

# 4. Download critical NHMUK specimen images (resized JPG via NHMUK media /preview) so we can visually read the original labels!
print("\n=== 4. DOWNLOAD CRITICAL NHMUK HERBARIUM SHEET IMAGES FOR LABEL INSPECTION ===", flush=True)
nhm_imgs = [
    ("BM000938038_Dioscorea_Spruce3083.jpg", "https://data.nhm.ac.uk/media/b0615042-d8c6-4320-aabb-5c4172e42e08/preview"),
    ("BM013736914_Pteris_FunckSchlim599.jpg", "https://data.nhm.ac.uk/media/7dc25e8b-fa64-41fa-a270-25c5c4c66ec1/preview"),
    ("BM000058157_Palicourea_FunckSchlim1296.jpg", "https://data.nhm.ac.uk/media/2a109c67-ebc3-4498-bb02-dd93ce445b22/preview"),
    ("BM000993973_Nectandra_Moritz908.jpg", "https://data.nhm.ac.uk/media/24ced616-57f5-467b-aed8-2bbc26dd33bb/preview"),
    ("BM000601937_Passiflora_FunckSchlim1385.jpg", "https://data.nhm.ac.uk/media/c028d494-593d-4b5e-96aa-fdb8742c63a4/preview"),
    ("BM000953990_Triolena_Triana3869.jpg", "https://data.nhm.ac.uk/media/201d6d7d-e04f-4668-a149-bb96123824c4/preview"),
]
for fn, url in nhm_imgs:
    time.sleep(0.7)
    try:
        ri = sess.get(url, timeout=30)
        if ri.status_code == 200 and len(ri.content) > 5000:
            (IMGS / fn).write_bytes(ri.content)
            print(f"  Saved {fn} ({len(ri.content)//1024} KB)", flush=True)
        else:
            print(f"  {fn}: HTTP {ri.status_code} len={len(ri.content)}", flush=True)
    except Exception as e:
        print(f"  {fn}: ERR {e}", flush=True)

# 5. Also download the exact IA scan page of Linnaea 36 p. 90 (Pteris obscura) from mobot31753002428644
print("\n=== 5. FETCH IA SCAN PAGE FOR Linnaea 36 p. 90 (Pteris obscura) ===", flush=True)
# Check scandata / page numbers in mobot31753002428644
r_sd = sess.get("https://archive.org/download/mobot31753002428644/mobot31753002428644_scandata.xml", timeout=30)
if r_sd.status_code == 200:
    # Find leafNum for pageNumber 90
    m = re.search(r'<page\s+leafNum="(\d+)"[^>]*>.*?<pageNumber>90</pageNumber>', r_sd.text, re.DOTALL)
    if m:
        leaf = m.group(1)
        print(f"  Linnaea 36 p. 90 is leafNum={leaf}", flush=True)
        rp = sess.get(f"https://archive.org/download/mobot31753002428644/page/n{leaf}.jpg", timeout=30)
        if rp.status_code == 200:
            (IMGS / "Linnaea_36_p90_Pteris_obscura.jpg").write_bytes(rp.content)
            print(f"  Saved Linnaea_36_p90_Pteris_obscura.jpg ({len(rp.content)//1024} KB)", flush=True)

# And check scandata for mobot31753002257217 (Kew Bull 1919 p. 423 Mendoncia orbicularis)!
r_sd2 = sess.get("https://archive.org/download/mobot31753002257217/mobot31753002257217_scandata.xml", timeout=30)
if r_sd2.status_code == 200:
    m = re.search(r'<page\s+leafNum="(\d+)"[^>]*>.*?<pageNumber>423</pageNumber>', r_sd2.text, re.DOTALL)
    if m:
        leaf = m.group(1)
        print(f"  Kew Bull 1919 p. 423 is leafNum={leaf}", flush=True)
        rp = sess.get(f"https://archive.org/download/mobot31753002257217/page/n{leaf}.jpg", timeout=30)
        if rp.status_code == 200:
            (IMGS / "KewBull_1919_p423_Mendoncia_orbicularis.jpg").write_bytes(rp.content)
            print(f"  Saved KewBull_1919_p423_Mendoncia_orbicularis.jpg ({len(rp.content)//1024} KB)", flush=True)

(OUT / "last5_verification.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
print("Saved last5_verification.json", flush=True)
