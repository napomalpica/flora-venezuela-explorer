import json
import re
import sys
import time
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2")
PDFS = OUT / "pdfs_abiertos"
PDFS.mkdir(exist_ok=True)

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/2.0 (botanical curation; mailto:botanica@example.org)"})

res = {}

# 1. Plazi treatment of Philodendron meraense
print("=== 1. PLAZI Philodendron meraense ===", flush=True)
r = sess.get(
    "https://tb.plazi.org/GgServer/srsStats/stats",
    params={"outputFields": "doc.uuid+bib.year+bib.author+bib.title+tax.name", "FP-tax.name": "Philodendron meraense", "format": "JSON"},
    timeout=25,
)
if r.status_code == 403:
    print("HTTP 403 - sandbox blocked", flush=True)
    sys.exit(43)
print("  Plazi stats:", r.text[:600], flush=True)
# Also query via Plazi search API / zenodo
r2 = sess.get("https://tb.plazi.org/GgServer/search", params={"searchMode": "simple", "FP-tax.name": "Philodendron meraense"}, timeout=25)
uuids = list(set(re.findall(r"[0-9A-F]{32}", r2.text)))
print("  Plazi UUIDs found:", uuids[:5], flush=True)
res["plazi_meraense_uuids"] = uuids[:5]
for u in uuids[:2]:
    tr = sess.get(f"https://tb.plazi.org/GgServer/xml/{u}", timeout=25)
    if tr.status_code == 200:
        clean = re.sub(r"<[^>]+>", " ", tr.text)
        clean = re.sub(r"\s+", " ", clean)
        res[f"plazi_{u}"] = clean[:6000]
        print(f"  Plazi {u} ({len(clean)} chars): {clean[:450]}", flush=True)

# 2. PhytoKeys 112 (2018) Pirie et al. - open access XML & PDF!
print("\n=== 2. PHYTOKEYS 112 (2018) Pirie et al. Cremastosperma ===", flush=True)
r_pk = sess.get("https://phytokeys.pensoft.net/article/24897/download/xml/", timeout=40)
print(f"  PhytoKeys XML: HTTP {r_pk.status_code}, len={len(r_pk.text)}", flush=True)
if r_pk.status_code == 200 and len(r_pk.text) > 5000:
    (OUT / "ia_txt_cache" / "phytokeys_112_24897.xml").write_text(r_pk.text, encoding="utf-8")
    # Also download PDF to pdfs_abiertos
    r_pdf = sess.get("https://phytokeys.pensoft.net/article/24897/download/pdf/", timeout=60)
    if r_pdf.status_code == 200 and r_pdf.content[:4] == b"%PDF":
        (PDFS / "Pirie_et_al_2018_PhytoKeys_112_Cremastosperma.pdf").write_bytes(r_pdf.content)
        print(f"  Saved Pirie_et_al_2018_PhytoKeys_112_Cremastosperma.pdf ({len(r_pdf.content)//1024} KB)", flush=True)

# 3. Naturalis repository search for Blumea 2005 Pirie PDFs
print("\n=== 3. NATURALIS REPOSITORY BLUMEA 2005 ===", flush=True)
for label, doi in [
    ("Pirie_2005_Blumea_50_33_40_venezuelanum", "10.3767/000651905X623265"),
    ("Pirie_2005_Blumea_50_41_60_stenophyllum", "10.3767/000651905X623274"),
]:
    time.sleep(1.0)
    # Try OpenAlex to get exact OA PDF URL!
    oa = sess.get(f"https://api.openalex.org/works/https://doi.org/{doi}", timeout=20)
    if oa.status_code == 200:
        oj = oa.json()
        pdf_urls = []
        for loc in (oj.get("locations") or []):
            if loc.get("pdf_url"):
                pdf_urls.append(loc["pdf_url"])
        best = (oj.get("best_oa_location") or {}).get("pdf_url")
        print(f"  OpenAlex {label}: best_pdf={best} | all={pdf_urls}", flush=True)
        res[label] = {"best_pdf": best, "all_pdfs": pdf_urls}
        for pu in ([best] if best else []) + pdf_urls:
            if not pu:
                continue
            try:
                rp = sess.get(pu, timeout=30)
                if rp.status_code == 200 and rp.content[:4] == b"%PDF":
                    fp = PDFS / f"{label}.pdf"
                    fp.write_bytes(rp.content)
                    print(f"    -> Downloaded {fp.name} ({len(rp.content)//1024} KB)", flush=True)
                    break
            except Exception as e:
                print(f"    -> PDF ERR {pu}: {e}", flush=True)

# 4. Also check OpenAlex for Croat 2019 Webbia, Prance 1971 Brittonia, Gleason 1941 Bull Torrey
print("\n=== 4. OPENALEX CHECK FOR OTHER MODERN PAPERS ===", flush=True)
for label, doi in [
    ("Croat_2019_Webbia", "10.1080/00837792.2019.1660559"),
    ("Prance_1971_Brittonia", "10.2307/2805712"),
]:
    time.sleep(0.8)
    oa = sess.get(f"https://api.openalex.org/works/https://doi.org/{doi}", timeout=20)
    if oa.status_code == 200:
        oj = oa.json()
        print(f"  OpenAlex {label}: title={oj.get('title')} | oa={oj.get('open_access')}", flush=True)
        res[label] = {"title": oj.get("title"), "open_access": oj.get("open_access")}

# 5. Search IA for Mettenius Filices Lechlerianae (broader query) & Prance Flora Neotropica 12
print("\n=== 5. IA BROADER SEARCH FOR Mettenius Filices Lechlerianae ===", flush=True)
for qlabel, q in [
    ("Mettenius_Lechler", 'creator:Mettenius AND mediatype:texts'),
    ("Flora_Neotropica_12", 'title:("Caryocaraceae") AND creator:Prance AND mediatype:texts'),
]:
    r = sess.get("https://archive.org/advancedsearch.php", params={"q": q, "fl[]": ["identifier", "title", "date"], "rows": 10, "output": "json"}, timeout=25)
    docs = r.json().get("response", {}).get("docs", []) if r.status_code == 200 else []
    res[qlabel] = docs
    print(f"  {qlabel}: {[(d.get('identifier'), str(d.get('title',''))[:50]) for d in docs[:6]]}", flush=True)

(OUT / "modern_oa_plazi.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
print("Saved modern_oa_plazi.json", flush=True)
