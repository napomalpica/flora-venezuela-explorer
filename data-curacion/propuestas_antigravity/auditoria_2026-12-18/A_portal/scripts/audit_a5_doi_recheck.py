import json
import time
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"

UA = {"User-Agent": "FloraVenezuelaAudit/1.0 (mailto:audit@example.org)"}

def fetch_json(url):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode("utf-8", errors="ignore"))
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception as e:
        return str(e), None

def check_head(url):
    req = urllib.request.Request(url, headers=UA, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, str(e)
    except Exception as e:
        return str(e), ""

print("=== 1. DOI RECHECKS ===")
for doi in [
    "10.1590/1981.81222016000300007",
    "10.15304/rr.id10128",
    "10.3100/1043-4534(2008)13[55:songo]2.0.co;2",
]:
    st_cr, data_cr = fetch_json(f"https://api.crossref.org/works/{urllib.parse.quote(doi, safe='')}")
    time.sleep(1.1)
    st_res, final_url = check_head(f"https://doi.org/{doi}")
    title = (data_cr["message"].get("title", [""])[0][:70] if data_cr and "message" in data_cr else "")
    pages = (data_cr["message"].get("page", "") if data_cr and "message" in data_cr else "")
    print(f"  DOI {doi}: Crossref={st_cr} (pages={pages}, title={title}) | doi.org={st_res} -> {final_url[:90]}")
    time.sleep(1.1)

print("\n=== 2. FVG VOL 4 (Clusiaceae) & VOL 3 (Bignoniaceae) ONLINE CHECK ===")
# Check mobot.org FVG Clusiaceae & Bignoniaceae pages
for label, url in [
    ("Clusiaceae index", "https://www.mobot.org/MOBOT/Research/ven-guayana/clusiaceae/clusiaceae.html"),
    ("Bignoniaceae index", "https://www.mobot.org/MOBOT/Research/ven-guayana/bignoniaceae/bignoniaceae.html"),
]:
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            html = r.read().decode("utf-8", errors="ignore")
            print(f"  {label}: HTTP {r.status}, len={len(html)}")
    except Exception as e:
        print(f"  {label}: ERR {e}")
    time.sleep(1.1)
