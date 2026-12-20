import json
from pathlib import Path
import pymupdf
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\invasoras")
PDF_DIR = OUT / "pdfs_abiertos"
dest = PDF_DIR / "Herrera_et_al_2016_Manual_Plantas_Invasoras_Sudamerica.pdf"

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/1.0"})

r = sess.get("https://bibliotecadigital.ciren.cl/server/api/pid/find", params={"id": "20.500.11836/7521"}, timeout=30)
print("PID HTTP:", r.status_code, flush=True)
if r.status_code == 200:
    item = r.json()
    uuid = item.get("uuid")
    print("UUID:", uuid, "title:", item.get("name"), flush=True)
    rb = sess.get(f"https://bibliotecadigital.ciren.cl/server/api/core/items/{uuid}/bundles", timeout=30)
    print("Bundles HTTP:", rb.status_code, flush=True)
    for b in rb.json().get("_embedded", {}).get("bundles", []):
        if b.get("name") == "ORIGINAL":
            bu = b["_links"]["bitstreams"]["href"]
            rbs = sess.get(bu, timeout=30)
            for bs in rbs.json().get("_embedded", {}).get("bitstreams", []):
                print("  Bitstream:", bs.get("name"), bs.get("sizeBytes"), bs["_links"]["content"]["href"], flush=True)
                if bs.get("name", "").lower().endswith(".pdf"):
                    rp = sess.get(bs["_links"]["content"]["href"], timeout=120)
                    if rp.status_code == 200 and rp.content[:4] == b"%PDF":
                        dest.write_bytes(rp.content)
                        doc = pymupdf.open(dest)
                        print(f"  OK SAVED {dest.name} ({len(rp.content):,} bytes, {len(doc)} pages)", flush=True)
                        doc.close()
