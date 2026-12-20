import html
import json
import re
import time
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\invasoras")
PDF_DIR = OUT / "pdfs_abiertos"

# ==================== 1. PARSE DOWNLOADED OPEN-ACCESS PAPERS ====================
def clean_html(raw):
    # strip script & style
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t)
    return re.sub(r"\s+", " ", t).strip()

print("=== 1A. MEIER (2006) SCIELO FULL TEXT EXTRACTION ===", flush=True)
m_txt = clean_html((PDF_DIR / "meier_2006_scielo.html").read_text(encoding="utf-8", errors="ignore"))
# Extract key excerpts: localities, elevations, specimens, species
print("Length:", len(m_txt))
for kw in ("Persicaria nepalensis", "Persicaria capitata", "MATERIAL EXAMINADO", "Distribución", "El Ávila", "Galipán", "Mérida", "altitud", "m snm", "1999"):
    hits = [m.start() for m in re.finditer(re.escape(kw), m_txt, re.I)]
    if hits:
        p = hits[0]
        print(f"  [{kw} x{len(hits)}]: {m_txt[max(0,p-40):p+240]}")

print("\n=== 1B. HERRANDO-MORAIRA ET AL. (2020) VENEZUELA EXCERPTS ===", flush=True)
h_txt = clean_html((PDF_DIR / "herrando_moraira_2020.html").read_text(encoding="utf-8", errors="ignore"))
for m in list(re.finditer(r"venezuela", h_txt, re.I))[:6]:
    p = m.start()
    print(f"  [VE]: {h_txt[max(0,p-100):p+220]}")

print("\n=== 1C. ROJAS-SANDOVAL ET AL. (2022) SPECIES TABLE EXTRACTION ===", flush=True)
r_raw = (PDF_DIR / "rojas_sandoval_2022.html").read_text(encoding="utf-8", errors="ignore")
r_txt = clean_html(r_raw)
# Extract italicized binomials or table rows from Rojas-Sandoval 2022
italics = re.findall(r"<(?:em|i)[^>]*>([A-Z][a-z]+(?:\s+[×x])?\s+[a-z]{3,})</(?:em|i)>", r_raw)
from collections import Counter
it_cnt = Counter(italics)
print("Top 40 italicized binomials in Rojas-Sandoval 2022:", it_cnt.most_common(40))
for m in list(re.finditer(r"venezuela", r_txt, re.I))[:3]:
    p = m.start()
    print(f"  [VE]: {r_txt[max(0,p-100):p+200]}")

# ==================== 2. CLEAN OPENALEX QUERIES (NO BOOLEAN QUOTES) ====================
sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/1.0 (mailto:audit@example.org)"})

oa_queries = [
    "venezuela invasive plants",
    "venezuela plantas invasoras",
    "venezuela exotic plants flora",
    "venezuela especies exoticas plantas",
    "venezuela invasive grass savanna",
    "venezuela invasive succulent kalanchoe",
    "venezuela halophila stipulacea",
    "venezuela plantas exoticas paramo OR tepui OR avila",
]

seen = {}
print("\n=== 2. OPENALEX CLEAN QUERIES ===", flush=True)
for q in oa_queries:
    time.sleep(1.05)
    r = sess.get(
        "https://api.openalex.org/works",
        params={"search": q, "per-page": 25, "sort": "relevance_score:desc"},
        timeout=20,
    )
    if r.status_code != 200:
        print(f"  ERR {r.status_code} for {q}")
        continue
    res = r.json().get("results") or []
    print(f"  Query '{q}': {len(res)} raw hits", flush=True)
    for w in res:
        wid = w.get("id")
        if wid in seen:
            continue
        title = (w.get("title") or "").strip()
        tl = title.lower()
        # Exclude animal/fish/coral/invertebrate/medical
        if any(k in tl for k in ("fish", "lionfish", "pterois", "coral", "unomia", "snail", "achatina", "lissachatina", "mussel", "perna", "bivalve", "frog", "toad", "mosquito", "aedes", "ant ", "ants ", "bee ", "bees ", "bird", "mammal", "bat ", "shrimp", "crab", "crustace", "marine alga", "kappaphycus", "caulerpa", "patient", "cancer", "clinical", "carcinoma")):
            continue
        inv_abs = w.get("abstract_inverted_index") or {}
        pos = sorted((p, word) for word, ps in inv_abs.items() for p in ps)
        abst = " ".join(x[1] for x in pos)
        comb = (title + " " + abst).lower()
        if not any(k in comb for k in ("venezuela", "venezuelan", "roraima", "saroche", "ávila", "avila", "orinoco", "pantepui", "margarita")):
            continue
        if not any(k in comb for k in ("invas", "exotic", "exótic", "alien", "introduc", "naturaliz", "weed", "maleza")):
            continue
        oa = w.get("open_access") or {}
        loc = w.get("primary_location") or {}
        src = (loc.get("source") or {}).get("display_name") or ""
        authors = [a["author"]["display_name"] for a in (w.get("authorships") or [])[:6] if a.get("author")]
        seen[wid] = {
            "doi": (w.get("doi") or "").replace("https://doi.org/", ""),
            "year": w.get("publication_year"),
            "cited_by": w.get("cited_by_count", 0),
            "title": title,
            "authors": authors,
            "journal": src,
            "is_oa": oa.get("is_oa", False),
            "oa_url": oa.get("oa_url") or loc.get("pdf_url") or "",
            "abstract": abst[:500],
        }

ranked = sorted(seen.values(), key=lambda x: (-x["cited_by"], -(x["year"] or 0)))
print(f"\nFiltered relevant Venezuelan plant-invasion papers: {len(ranked)}", flush=True)
for p in ranked[:40]:
    print(f"  [{p['year']}] ({p['cited_by']:3d} cit, OA={str(p['is_oa']):5s}) {p['doi'] or 'no-doi':34s} | {p['journal'][:26]:26s} | {p['title'][:65]}")

with open(OUT / "openalex_venezuela_invasoras.json", "w", encoding="utf-8") as f:
    json.dump(ranked, f, ensure_ascii=False, indent=2)
