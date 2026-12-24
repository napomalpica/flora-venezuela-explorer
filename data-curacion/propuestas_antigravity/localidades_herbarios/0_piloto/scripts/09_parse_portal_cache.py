"""
09_parse_portal_cache.py
Extrae y muestra los campos relevantes de museum_portals_cache.json (MNHN, Meise, Berlin,
Tropicos, Harvard, JACQ/WU, Naturalis, SD, DEK, MIN, M, ANSP, CM, speciesLink, JBRJ)
para cotejarlos contra GBIF.
"""
import json
import os
import re

BASE = r"C:\proyectos\portal_web_flora_venezuela"
CACHE = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "cache")

with open(os.path.join(CACHE, "museum_portals_cache.json"), encoding="utf-8") as f:
    pc = json.load(f)
with open(os.path.join(CACHE, "pilot_gbif_full.json"), encoding="utf-8") as f:
    gb = json.load(f)

occ = gb["occurrence"]
lines = []

for gid, item in sorted(pc["records"].items(), key=lambda kv: (kv[1]["herbario"], kv[0])):
    h = item["herbario"]
    res = item["result"]
    st = res.get("status")
    o = occ.get(gid, {})
    sp = o.get("species") or o.get("scientificName", "")
    cat = o.get("catalogNumber", "")
    if h.startswith("GBIF_only") or h.startswith("Smithsonian"):
        continue
    lines.append(f"\n=== {h} | gid={gid} | cat={cat} | {sp} | status={st} ===")
    lines.append(f"  url: {item['url']}")
    if res.get("final_url") and res.get("final_url") != item["url"]:
        lines.append(f"  final: {res['final_url']}")
    if res.get("json"):
        try:
            jd = json.loads(res["json"])
            # Naturalis JSON or similar
            lines.append("  JSON keys: " + str(list(jd.keys())[:15]))
            for k in ("gatheringEvent", "identifications", "recordURI", "sourceSystemId", "unitID"):
                if k in jd:
                    lines.append(f"    {k}: {json.dumps(jd[k], ensure_ascii=False)[:500]}")
        except Exception:
            lines.append("  JSON_RAW: " + res["json"][:500])
    elif res.get("snippet"):
        snip = res["snippet"]
        lines.append(f"  title: {res.get('title','')}")
        lines.append(f"  text: {snip[:900]}")
    else:
        lines.append(f"  error: {res.get('error','')}")

out_p = os.path.join(CACHE, "parsed_museum_portals.txt")
with open(out_p, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print(f"Wrote {len(lines)} lines to {out_p}")
