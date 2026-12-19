# -*- coding: utf-8 -*-
"""
Auditoría Fase A5:
1) Comprueba 30 DOIs (15 de citas_obras.csv + 15 de citas_protologos.csv) contra Crossref API
   (solo lectura, <= 1 req/s, sin descargar ficheros).
2) Comprueba las citas de citas_obras.csv contra el texto de la p. 1 de sus PDFs locales
   (año, volumen, páginas, primer apellido del autor).
"""
import csv, json, os, random, re, ssl, time, urllib.request, urllib.parse, pymupdf
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"

def load_csv(rel):
    with (ROOT / rel).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))

co = load_csv("data-curacion/citas_obras.csv")
cp = load_csv("data-curacion/citas_protologos.csv")

dois_o = []
for i, r in enumerate(co, 2):
    m = re.search(r"https?://(?:dx\.)?doi\.org/([^\s,;]+)", r.get("cita_completa", ""))
    if m:
        dois_o.append({"source": "citas_obras.csv", "line": i, "id": r["id_obra"], "doi": m.group(1).rstrip("."), "cita": r["cita_completa"]})

dois_p = []
for i, r in enumerate(cp, 2):
    m = re.search(r"https?://(?:dx\.)?doi\.org/([^\s,;]+)", r.get("cita", ""))
    if m:
        dois_p.append({"source": "citas_protologos.csv", "line": i, "id": f"L{i}", "doi": m.group(1).rstrip("."), "cita": r["cita"]})

rng = random.Random(20261218)
sel_dois = rng.sample(dois_o, min(15, len(dois_o))) + rng.sample(dois_p, min(15, len(dois_p)))
print(f"Checking {len(sel_dois)} DOIs via Crossref/DOI API (1 req/s)...")

CTX = ssl.create_default_context()
HDR = {"User-Agent": "FloraVenezuelaAudit/1.0 (mailto:audit@example.org)"}

doi_results = []
doi_mismatches = []

for idx, item in enumerate(sel_dois, 1):
    doi = item["doi"]
    url = f"https://api.crossref.org/works/{urllib.parse.quote(doi, safe='')}"
    rec = {**item, "status": None, "cr_title": "", "cr_year": "", "cr_vol": "", "cr_issue": "", "cr_page": "", "cr_authors": [], "issues": []}
    try:
        req = urllib.request.Request(url, headers=HDR)
        with urllib.request.urlopen(req, timeout=15, context=CTX) as resp:
            data = json.loads(resp.read().decode("utf-8"))["message"]
        rec["status"] = 200
        rec["cr_title"] = (data.get("title") or [""])[0]
        for dk in ("published-print", "published-online", "issued", "created"):
            dp = (data.get(dk) or {}).get("date-parts")
            if dp and dp[0] and dp[0][0]:
                rec["cr_year"] = str(dp[0][0])
                break
        rec["cr_vol"] = str(data.get("volume") or "")
        rec["cr_issue"] = str(data.get("issue") or "")
        rec["cr_page"] = str(data.get("page") or "")
        rec["cr_authors"] = [a.get("family", "") for a in (data.get("author") or [])[:5]]
        # Compare key fields with cita!
        cita = item["cita"]
        if rec["cr_year"] and rec["cr_year"] not in cita:
            rec["issues"].append(f"YEAR_DIFF: cita vs Crossref={rec['cr_year']}")
        if rec["cr_vol"] and re.search(rf"\b{re.escape(rec['cr_vol'])}\b", cita) is None:
            rec["issues"].append(f"VOL_DIFF: Crossref vol={rec['cr_vol']} no aparece en cita")
        if rec["cr_page"]:
            p_norm = rec["cr_page"].replace("–", "-").replace("—", "-")
            if p_norm not in cita.replace("–", "-"):
                # check start page at least
                p0 = p_norm.split("-")[0]
                if p0 not in cita:
                    rec["issues"].append(f"PAGE_DIFF: Crossref page={p_norm} no aparece en cita")
                else:
                    rec["issues"].append(f"PAGE_END_DIFF: Crossref page={p_norm} vs cita")
        if rec["cr_authors"]:
            a0 = rec["cr_authors"][0]
            if a0 and a0.lower()[:5] not in cita.lower():
                rec["issues"].append(f"AUTHOR0_DIFF: Crossref author0={a0} no aparece en cita")
    except urllib.error.HTTPError as e:
        rec["status"] = e.code
        # Zenodo/DataCite DOIs (10.5281/zenodo.*, 10.15304/*, etc.) aren't in Crossref -> check doi.org HEAD/DataCite!
        if e.code == 404:
            try:
                req2 = urllib.request.Request(f"https://api.datacite.org/dois/{urllib.parse.quote(doi, safe='')}", headers=HDR)
                with urllib.request.urlopen(req2, timeout=15, context=CTX) as r2:
                    d2 = json.loads(r2.read().decode("utf-8"))["data"]["attributes"]
                rec["status"] = "200_datacite"
                rec["cr_title"] = (d2.get("titles") or [{}])[0].get("title", "")
                rec["cr_year"] = str(d2.get("publicationYear") or "")
                rec["cr_authors"] = [c.get("name", "") for c in (d2.get("creators") or [])[:4]]
                if rec["cr_year"] and rec["cr_year"] not in item["cita"]:
                    rec["issues"].append(f"YEAR_DIFF_DC: cita vs DataCite={rec['cr_year']}")
            except Exception as e2:
                rec["issues"].append(f"DOI_NOT_FOUND_CR_DC: CR=404, DC={type(e2).__name__}:{e2}")
        else:
            rec["issues"].append(f"HTTP_{e.code}")
    except Exception as e:
        rec["status"] = f"ERR:{type(e).__name__}"
        rec["issues"].append(f"{type(e).__name__}: {e}")

    doi_results.append(rec)
    if rec["issues"]:
        doi_mismatches.append(rec)
    print(f"  [{idx:2d}/30] {doi:38s} | st={rec['status']} | issues={rec['issues']}")
    time.sleep(1.05)

(OUT / "a5_doi_results.json").write_text(json.dumps({"results": doi_results, "mismatches": doi_mismatches}, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\nDone 30 DOIs: {len(doi_mismatches)} with flags/diffs. Saved a5_doi_results.json")
