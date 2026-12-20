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

# 1. Download Manual de plantas invasoras de Sudamerica (Herrera et al. 2016, IEB/UdeC)
manual_path = PDF_DIR / "Herrera_et_al_2016_Manual_Plantas_Invasoras_Sudamerica.pdf"
manual_url = "https://lib2.udec.cl/wp-content/uploads/2017/11/manual-invasoras-sudamerica.pdf"
if not manual_path.exists():
    print("Downloading Manual de plantas invasoras de Sudamerica (2016)...", flush=True)
    try:
        r = sess.get(manual_url, timeout=60, stream=True)
        if r.status_code == 200:
            data = r.content
            if data[:4] == b"%PDF":
                manual_path.write_bytes(data)
                print(f"  OK Manual PDF ({len(data):,} bytes)", flush=True)
            else:
                print(f"  NOT PDF: HTTP {r.status_code}, head={data[:40]}", flush=True)
        else:
            print(f"  HTTP {r.status_code} for Manual URL", flush=True)
    except Exception as e:
        print(f"  ERR Manual: {e}", flush=True)
else:
    print(f"CACHED Manual PDF ({manual_path.stat().st_size:,} bytes)", flush=True)

# 2. Fetch Bello-Pulido et al. (2024) from Saber UCV handle
bp24_path = PDF_DIR / "BelloPulido_2024_Halophila_stipulacea_LosRoques.pdf"
if not bp24_path.exists():
    time.sleep(1.1)
    print("Fetching Saber UCV handle for Bello-Pulido et al. (2024)...", flush=True)
    try:
        r = sess.get("https://saber.ucv.ve/handle/10872/24534", timeout=30)
        print(f"  Handle HTTP {r.status_code}", flush=True)
        pdfs = re.findall(r'href="([^"]*bitstream[^"]*\.pdf[^"]*)"', r.text, flags=re.I)
        if not pdfs:
            pdfs = re.findall(r'href="([^"]*\.pdf[^"]*)"', r.text, flags=re.I)
        print("  Found PDF links:", pdfs[:5], flush=True)
        for href in pdfs:
            url = href if href.startswith("http") else ("https://saber.ucv.ve" + (href if href.startswith("/") else "/" + href))
            time.sleep(1.1)
            rp = sess.get(url, timeout=30)
            if rp.status_code == 200 and rp.content[:4] == b"%PDF":
                bp24_path.write_bytes(rp.content)
                print(f"  OK BelloPulido_2024 PDF ({len(rp.content):,} bytes) from {url}", flush=True)
                break
    except Exception as e:
        print(f"  ERR BelloPulido_2024: {e}", flush=True)
else:
    print(f"CACHED BelloPulido_2024 PDF ({bp24_path.stat().st_size:,} bytes)", flush=True)

# 3. Verify Llambi et al. DOIs + Safont 2014 via Crossref
dois_to_check = [
    ("llambi_2018", "10.1016/j.ppees.2017.05.003"),
    ("llambi_2003", "10.1657/1523-0430(2003)035[0456:EODPSD]2.0.CO;2"),
    ("llambi_2021_gloria", "10.3389/fpls.2021.714570"),
    ("sarmiento_2003_rumex", "10.1111/j.1654-1103.2003.tb02145.x"),
]
cr_out = {}
print("Verifying additional DOIs via Crossref...", flush=True)
for key, doi in dois_to_check:
    time.sleep(1.1)
    try:
        r = sess.get(f"https://api.crossref.org/works/{doi}", timeout=20)
        if r.status_code == 200:
            m = r.json()["message"]
            authors = [f"{a.get('family','')}, {a.get('given','')}" for a in m.get("author", [])[:6]]
            yr = m.get("published", {}).get("date-parts", [[None]])[0][0]
            title = (m.get("title") or [""])[0]
            journal = (m.get("container-title") or [""])[0]
            vol = m.get("volume", "")
            iss = m.get("issue", "")
            pg = m.get("page", "")
            cr_out[key] = {"status": 200, "doi": doi, "year": yr, "authors": authors, "title": title, "journal": journal, "vol": vol, "issue": iss, "page": pg}
            print(f"  OK  {key}: ({yr}) {journal} {vol}({iss}): {pg} | {title[:75]}", flush=True)
        else:
            cr_out[key] = {"status": r.status_code, "doi": doi}
            print(f"  HTTP {r.status_code} {key}: {doi}", flush=True)
    except Exception as e:
        cr_out[key] = {"status": "err", "error": str(e)}
        print(f"  ERR {key}: {e}", flush=True)

# 4. Query OpenAlex for open-access Venezuelan invasive plant articles (specific genera / ecosystems)
oa_queries = [
    "Rumex acetosella Venezuela paramo",
    "Acacia mangium Venezuela",
    "Azadirachta indica Venezuela",
    "Hedychium coronarium Venezuela",
    "Leucaena leucocephala Venezuela",
    "Pinus caribaea invasora Venezuela",
    "planta invasora Venezuela",
    "especie invasora flora Venezuela",
]
oa_hits = {}
print("Querying OpenAlex for OA Venezuelan invasive plant papers...", flush=True)
for q in oa_queries:
    time.sleep(1.1)
    try:
        r = sess.get("https://api.openalex.org/works", params={
            "search": q,
            "per-page": 10,
            "select": "id,doi,title,publication_year,primary_location,open_access,authorships"
        }, timeout=20)
        if r.status_code == 200:
            results = r.json().get("results", [])
            for w in results:
                wid = w["id"]
                t = (w.get("title") or "").lower()
                if any(k in t for k in ["venezuela", "orinoco", "roraima", "paramo", "páramo", "ávila", "avila", "saroche", "sucre", "aragua", "mérida", "merida", "carabobo", "roques", "llanos", "guayana", "rumex", "kalanchoe", "melinis", "hyparrhenia", "halophila", "crotalaria", "asystasia", "morus", "acacia", "pinus", "azadirachta", "leucaena", "hedychium", "urochloa"]):
                    if wid not in oa_hits:
                        oa_hits[wid] = {
                            "title": w.get("title"),
                            "year": w.get("publication_year"),
                            "doi": w.get("doi"),
                            "source": (w.get("primary_location") or {}).get("source", {}).get("display_name") if (w.get("primary_location") or {}).get("source") else "",
                            "is_oa": (w.get("open_access") or {}).get("is_oa"),
                            "oa_url": (w.get("open_access") or {}).get("oa_url"),
                            "pdf_url": (w.get("primary_location") or {}).get("pdf_url"),
                            "query": q,
                        }
    except Exception as e:
        print(f"  ERR OA {q}: {e}", flush=True)

print(f"Found {len(oa_hits)} relevant OpenAlex works.", flush=True)
(OUT / "extra_crossref_and_oa.json").write_text(
    json.dumps({"crossref": cr_out, "openalex": list(oa_hits.values())}, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
print("Saved extra_crossref_and_oa.json", flush=True)
