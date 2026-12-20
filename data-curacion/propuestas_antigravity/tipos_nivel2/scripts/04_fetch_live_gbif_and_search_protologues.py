import json
import time
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2")
d = json.loads((OUT / "tipos_17_local_gbif.json").read_text(encoding="utf-8"))
tipos17 = d["tipos17"]

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/2.0 (botanical curation; mailto:botanica@example.org)"})

print("=== 1. LIVE GBIF API DETAILS (INCLUDING typifiedName & MEDIA) FOR THE 17 TYPES ===", flush=True)
live_gbif = {}
for r in tipos17:
    gid = r["gbif_id"].strip()
    sp = r["especie"].strip()
    if gid.startswith("PP"):
        live_gbif[gid] = {"especie": sp, "note": "PteridoPortal record (not numeric GBIF ID)"}
        continue
    time.sleep(1.1)
    try:
        res = sess.get(f"https://api.gbif.org/v1/occurrence/{gid}", timeout=20)
        if res.status_code == 200:
            j = res.json()
            live_gbif[gid] = {
                "especie": sp,
                "gbifID": gid,
                "scientificName": j.get("scientificName"),
                "acceptedScientificName": j.get("acceptedScientificName"),
                "species": j.get("species"),
                "typeStatus": j.get("typeStatus"),
                "typifiedName": j.get("typifiedName"),
                "country": j.get("country"),
                "countryCode": j.get("countryCode"),
                "stateProvince": j.get("stateProvince"),
                "locality": j.get("locality"),
                "verbatimLocality": j.get("verbatimLocality"),
                "recordedBy": j.get("recordedBy"),
                "recordNumber": j.get("recordNumber"),
                "eventDate": j.get("eventDate"),
                "year": j.get("year"),
                "institutionCode": j.get("institutionCode"),
                "catalogNumber": j.get("catalogNumber"),
                "identifiedBy": j.get("identifiedBy"),
                "occurrenceRemarks": j.get("occurrenceRemarks"),
                "fieldNotes": j.get("fieldNotes"),
                "references": j.get("references"),
                "media": [m.get("identifier") for m in (j.get("media") or [])[:2]],
            }
            print(
                f"  {sp:28s} | {gid} | type={j.get('typeStatus')} | typified={j.get('typifiedName')} | "
                f"sci={j.get('scientificName')} | col={j.get('recordedBy')} #{j.get('recordNumber')} | "
                f"loc={j.get('locality') or j.get('verbatimLocality')} | ref={j.get('references')}",
                flush=True
            )
        else:
            print(f"  HTTP {res.status_code} for {gid}", flush=True)
    except Exception as e:
        print(f"  ERR {gid}: {e}", flush=True)

(OUT / "tipos_17_live_gbif.json").write_text(json.dumps(live_gbif, ensure_ascii=False, indent=2), encoding="utf-8")
print("Saved tipos_17_live_gbif.json", flush=True)
