import json
import sys
import time
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2")
d = json.loads((OUT / "tipos_17_local_gbif.json").read_text(encoding="utf-8"))
tipos17 = d["tipos17"]

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/2.0 (botanical curation; mailto:botanica@example.org)"})

results = {}
for i, r in enumerate(tipos17):
    gid = r["gbif_id"].strip()
    sp = r["especie"].strip()
    if gid.startswith("PP"):
        # Fetch RBGE herbarium page
        try:
            res = sess.get("https://data.rbge.org.uk/herb/E00429087", timeout=20)
            if res.status_code == 403 and i == 0:
                print("HTTP 403 - sandbox blocked", flush=True)
                sys.exit(43)
            results[gid] = {"especie": sp, "status": res.status_code, "url": res.url, "text_head": res.text[:2500]}
            print(f"RBGE {gid}: HTTP {res.status_code}", flush=True)
        except Exception as e:
            results[gid] = {"especie": sp, "error": str(e)}
        continue

    time.sleep(0.9)
    try:
        res = sess.get(f"https://api.gbif.org/v1/occurrence/{gid}/verbatim", timeout=20)
        if res.status_code == 403:
            print(f"HTTP 403 on {gid} - sandbox blocked", flush=True)
            sys.exit(43)
        if res.status_code == 200:
            v = res.json()
            # Keep non-empty interesting fields
            interesting = {}
            for k, val in v.items():
                if k in ("key", "extensions"):
                    if k == "extensions" and val:
                        interesting["extensions"] = val
                    continue
                short_k = k.split("/")[-1]
                if any(w in short_k.lower() for w in [
                    "type", "name", "ident", "local", "state", "country", "record", "catalog",
                    "remark", "note", "elev", "alt", "verbat", "event", "date", "ref", "hab", "biblio", "other"
                ]):
                    if val not in (None, ""):
                        interesting[short_k] = val
            results[gid] = {"especie": sp, "verbatim": interesting}
            # Print compact summary
            ts = interesting.get("typeStatus")
            sn = interesting.get("scientificName")
            loc = interesting.get("locality") or interesting.get("verbatimLocality")
            rem = interesting.get("identificationRemarks") or interesting.get("occurrenceRemarks") or interesting.get("taxonRemarks")
            ext_keys = list((interesting.get("extensions") or {}).keys())
            print(f"  {sp:28s} | {gid} | type={ts} | vSci={sn} | loc={str(loc)[:70]} | rem={str(rem)[:60]} | ext={len(ext_keys)}", flush=True)
        else:
            print(f"  HTTP {res.status_code} for {gid}", flush=True)
    except Exception as e:
        print(f"  ERR {gid}: {e}", flush=True)

(OUT / "tipos_17_verbatim.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print("Saved tipos_17_verbatim.json", flush=True)
