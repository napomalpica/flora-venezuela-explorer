import html
import json
import re
import time
import urllib.parse
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\invasoras")
PDF_DIR = OUT / "pdfs_abiertos"

def clean_html(raw):
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t)
    return re.sub(r"\s+", " ", t).strip()

# 1. Inspect the 5 newly discovered OpenAlex entries in full!
oa = json.load(open(OUT / "openalex_venezuela_invasoras.json", encoding="utf-8"))
print("=== NEW OPENALEX ENTRIES DETAILS ===")
for p in oa:
    if any(k in (p["title"] + " " + p["doi"]).lower() for k in ("invasive alien biota", "asystasia", "yapascua", "6387518", "21895920", "bamboos", "páramos de venezuela")):
        print(f"  [{p['year']}] DOI={p['doi']} | J={p['journal']} | OA={p['is_oa']} {p['oa_url']}")
        print(f"    Authors: {', '.join(p['authors'])}")
        print(f"    Title:   {p['title']}")
        print(f"    Abs:     {p['abstract'][:280]}")

# 2. Extract full 'Muestras examinadas' from Meier (2006)
print("\n=== MEIER (2006) MUESTRAS EXAMINADAS ===")
m_txt = clean_html((PDF_DIR / "meier_2006_scielo.html").read_text(encoding="utf-8", errors="ignore"))
for m in re.finditer(r"Muestras examinadas:", m_txt, re.I):
    p = m.start()
    print(f"  --- Block at {p} ---")
    print(" ", m_txt[max(0, p-120):p+1200])

# 3. Extract ALL tables / species list from Rojas-Sandoval et al. (2022)
print("\n=== ROJAS-SANDOVAL (2022) TABLES & SPECIES ===")
r_raw = (PDF_DIR / "rojas_sandoval_2022.html").read_text(encoding="utf-8", errors="ignore")
tables = re.findall(r"<table[^>]*>.*?</table>", r_raw, flags=re.S | re.I)
print(f"Found {len(tables)} HTML tables in Rojas-Sandoval 2022")
for ti, tb in enumerate(tables, 1):
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", tb, flags=re.S | re.I)
    print(f"  Table {ti}: {len(rows)} rows")
    for rr in rows[:8]:
        cells = [clean_html(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", rr, flags=re.S | re.I)]
        print("    ", cells[:6])

# Check full unique italicized binomials in Rojas-Sandoval 2022
all_it = sorted(set(re.findall(r"<(?:em|i)[^>]*>([A-Z][a-z]+(?:\s+[×x])?\s+[a-z]{3,})</(?:em|i)>", r_raw)))
print(f"\nUnique italicized binomials in Rojas-Sandoval 2022 ({len(all_it)}):")
print(" ", all_it)

# 4. Verify Crossref metadata for Wiley 2021 chapter (10.1002/9781119607045.ch44)
sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/1.0 (mailto:audit@example.org)"})
for doi in ("10.1002/9781119607045.ch44", "10.5281/zenodo.6387518"):
    time.sleep(1.05)
    r = sess.get(f"https://api.crossref.org/works/{urllib.parse.quote(doi, safe='')}", timeout=15)
    if r.status_code == 200:
        m = r.json()["message"]
        print(f"\nCrossref {doi}:", [f"{a.get('family')}, {a.get('given')}" for a in m.get("author", [])], "|", m.get("title"), "|", m.get("container-title"), "| pp.", m.get("page"))
    else:
        rd = sess.get(f"https://api.datacite.org/dois/{urllib.parse.quote(doi, safe='')}", timeout=15)
        if rd.status_code == 200:
            a = rd.json()["data"]["attributes"]
            print(f"\nDataCite {doi}:", [c.get("name") for c in a.get("creators", [])], "|", a.get("titles"), "|", a.get("publicationYear"))
