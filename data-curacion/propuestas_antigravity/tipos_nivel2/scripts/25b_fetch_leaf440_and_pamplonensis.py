import re
import sys
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2")
IMGS = OUT / "imagenes_verificacion"
CACHE = OUT / "ia_txt_cache"

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/2.0 (botanical curation; mailto:botanica@example.org)"})

# 1. Kew Bull 1919 p. 423 (leaf 440) & p. 407 (leaf 424, start of Turrill's Mendoncia revision)
for fn, leaf in [("KewBull_1919_p423_EXACT.jpg", 440), ("KewBull_1919_p407_title.jpg", 424)]:
    r = sess.get(f"https://archive.org/download/mobot31753002257217/page/n{leaf}.jpg", timeout=20)
    if r.status_code == 403:
        print("HTTP 403 - sandbox blocked", flush=True)
        sys.exit(43)
    if r.status_code == 200 and len(r.content) > 5000:
        (IMGS / fn).write_bytes(r.content)
        print(f"Saved {fn} ({len(r.content)//1024} KB)", flush=True)

# 2. Check b28092788 and prodromusfloraen00tria for Passiflora pamplonensis
for ia_id in ["b28092788", "prodromusfloraen00tria"]:
    r = sess.get(f"https://archive.org/download/{ia_id}/{ia_id}_djvu.txt", timeout=25)
    if r.status_code == 200 and len(r.text) > 1000:
        if re.search(r"pamplonensis", r.text, re.IGNORECASE):
            (CACHE / f"{ia_id}_djvu.txt").write_text(r.text, encoding="utf-8", errors="replace")
            for m in re.finditer(r"pamplonensis", r.text, re.IGNORECASE):
                print(f"HIT in {ia_id}:", re.sub(r"\s+", " ", r.text[max(0, m.start()-250):min(len(r.text), m.end()+700)]), flush=True)
        else:
            print(f"{ia_id}: len={len(r.text)}, no 'pamplonensis'", flush=True)
    else:
        print(f"{ia_id}: HTTP {r.status_code}", flush=True)

# 3. Also check Crossref for Turrill 1919 Kew Bull & Gleason 1941 Bull Torrey & Prance 1971 Brittonia
for q in [
    "Turrill Revision of the genus Mendoncia Kew 1919",
    "Gleason Clidemia Bulletin Torrey Botanical Club 1941",
    "Prance New species of Phanerogams Caryocaraceae Brittonia 1971",
    "Croat Philodendron Webbia 2019 193",
]:
    r = sess.get("https://api.crossref.org/works", params={"query": q, "rows": 2}, timeout=15)
    if r.status_code == 200:
        for it in r.json().get("message", {}).get("items", [])[:1]:
            auths = [f"{a.get('family','')}, {a.get('given','')}" for a in (it.get("author") or [])]
            print(f"CR [{q[:30]}]: {it.get('DOI')} | {auths} | {(it.get('container-title') or [''])[0]} {it.get('volume')}:{it.get('page')} | {(it.get('title') or [''])[0]}", flush=True)
