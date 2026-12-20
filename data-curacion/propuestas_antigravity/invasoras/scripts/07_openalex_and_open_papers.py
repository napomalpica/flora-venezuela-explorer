import json
import re
import time
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\invasoras")
PDF_DIR = OUT / "pdfs_abiertos"
PDF_DIR.mkdir(parents=True, exist_ok=True)

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/1.0 (mailto:audit@example.org)"})

# 1. Systematic OpenAlex literature search for peer-reviewed papers on invasive/exotic plants in Venezuela
queries = [
    'Venezuela "invasive plant" OR "invasive plants" OR "invasive species" flora',
    'Venezuela "plantas invasoras" OR "plantas exóticas" OR "especies invasoras" flora',
    'Venezuela "invasive grass" OR "invasive tree" OR "invasive succulent" OR "Halophila stipulacea"',
    'Venezuela "Kalanchoe daigremontiana" OR "Melinis minutiflora" OR "Hyparrhenia rufa" OR "Persicaria" OR "Azadirachta indica" OR "Acacia mangium"',
    'Venezuela "Roraima" OR "Pantepui" OR "páramo" OR "El Ávila" OR "Saroche" exotic OR invasive plants',
]

seen_oa = {}
print("=== 1. OPENALEX SYSTEMATIC SEARCH ===", flush=True)
for q in queries:
    time.sleep(1.05)
    r = sess.get(
        "https://api.openalex.org/works",
        params={"search": q, "per-page": 25, "sort": "cited_by_count:desc"},
        timeout=20,
    )
    if r.status_code != 200:
        print(f"  Query err {r.status_code}: {q[:50]}", flush=True)
        continue
    for w in r.json().get("results") or []:
        wid = w.get("id")
        if wid in seen_oa:
            continue
        title = w.get("title") or ""
        # Filter to papers actually mentioning Venezuela or Neotropical/Andean/Guayana plant invasion
        inv_abs = w.get("abstract_inverted_index") or {}
        abs_words = set(k.lower() for k in inv_abs.keys())
        t_low = title.lower()
        has_ve = ("venezuela" in t_low or "venezuelan" in t_low or "orinoco" in t_low or "roraima" in t_low or "pantepui" in t_low or "ávila" in t_low or "avila" in t_low or "saroche" in t_low
                  or any(k in abs_words for k in ("venezuela", "venezuelan", "venezuela.", "venezuela,", "orinoco", "roraima", "saroche", "ávila", "avila")))
        has_plant = any(k in t_low for k in ("plant", "flora", "grass", "succulent", "kalanchoe", "melinis", "hyparrhenia", "persicaria", "halophila", "acacia", "pinus", "rumex", "poa", "weed", "maleza", "vegeta", "botan", "tree", "shrub", "seed", "seagrass", "invas", "exot"))
        if not (has_ve and has_plant):
            continue
        # Exclude purely animal/marine-coral/fish/mollusk papers
        if any(k in t_low for k in ("fish", "lionfish", "pterois", "mollusk", "bivalve", "mussel", "perna", "coral", "unomia", "snail", "achatina", "lissachatina", "bee", "ant", "frog", "bullfrog", "bird", "mammal", "mosquito", "aedes", "crustacean", "shrimp", "crab", "bat", "boar")):
            continue
        oa = w.get("open_access") or {}
        loc = w.get("primary_location") or {}
        src = (loc.get("source") or {}).get("display_name") or ""
        authors = [a["author"]["display_name"] for a in (w.get("authorships") or [])[:6] if a.get("author")]
        # reconstruct abstract snippet
        pos_words = []
        for word, positions in inv_abs.items():
            for p in positions:
                pos_words.append((p, word))
        pos_words.sort()
        abstract_txt = " ".join(x[1] for x in pos_words)[:600]
        seen_oa[wid] = {
            "openalex_id": wid,
            "doi": (w.get("doi") or "").replace("https://doi.org/", ""),
            "year": w.get("publication_year"),
            "cited_by": w.get("cited_by_count", 0),
            "title": title,
            "authors": authors,
            "journal": src,
            "is_oa": oa.get("is_oa", False),
            "oa_url": oa.get("oa_url") or loc.get("pdf_url") or "",
            "abstract": abstract_txt,
        }

ranked_oa = sorted(seen_oa.values(), key=lambda x: (-x["cited_by"], -(x["year"] or 0)))
print(f"Found {len(ranked_oa)} relevant Venezuelan plant-invasion papers in OpenAlex:", flush=True)
for p in ranked_oa[:35]:
    print(f"  [{p['year']}] ({p['cited_by']:3d} cit, OA={str(p['is_oa']):5s}) {p['doi'] or 'no-doi':32s} | {p['journal'][:26]:26s} | {p['title'][:65]}", flush=True)

with open(OUT / "openalex_venezuela_invasoras.json", "w", encoding="utf-8") as f:
    json.dump(ranked_oa, f, ensure_ascii=False, indent=2)

# 2. Fetch open-access full texts of key Venezuelan invasive plant articles (Meier 2006 SciELO, Rojas-Sandoval 2022 Frontiers, Herrando-Moraira 2020 Nature, Koutika 2019 SpringerOpen)
OPEN_TARGETS = [
    ("meier_2006_scielo.html", "http://ve.scielo.org/scielo.php?script=sci_arttext&pid=S0084-59062006000100001"),
    ("rojas_sandoval_2022.html", "https://www.frontiersin.org/articles/10.3389/fenvs.2022.687723/full"),
    ("herrando_moraira_2020.html", "https://www.nature.com/articles/s41598-020-60079-2"),
]

print("\n=== 2. FETCHING OPEN-ACCESS TEXTS ===", flush=True)
for fname, url in OPEN_TARGETS:
    time.sleep(1.1)
    try:
        r = sess.get(url, timeout=25)
        if r.status_code == 200 and len(r.text) > 2000:
            (PDF_DIR / fname).write_text(r.text, encoding="utf-8")
            # Strip HTML tags for quick diagnostic check
            plain = re.sub(r"<[^>]+>", " ", r.text)
            plain = re.sub(r"\s+", " ", plain)
            ve_hits = [m.start() for m in re.finditer(r"venezuela", plain, re.I)]
            print(f"  OK  {fname:30s}: {len(r.text):,} chars | mentions 'Venezuela': {len(ve_hits)}", flush=True)
        else:
            print(f"  FAIL {fname:30s}: HTTP {r.status_code} (len={len(r.text)})", flush=True)
    except Exception as e:
        print(f"  ERR  {fname:30s}: {str(e)[:80]}", flush=True)
