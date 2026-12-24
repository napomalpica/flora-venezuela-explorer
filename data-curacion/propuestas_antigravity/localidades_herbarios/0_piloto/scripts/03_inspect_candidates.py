"""
03_inspect_candidates.py
Inspecciona los candidatos para:
- 30 especies de prioridad 1 (10 P/BR, 10 US, 10 otros herbarios)
- 20 puntos actuales del portal sospechosos de ser centroides
"""
import collections
import json
import os

BASE = r"C:\proyectos\portal_web_flora_venezuela"
CACHE = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "cache")

with open(os.path.join(CACHE, "p1_matched_occurrences.json"), encoding="utf-8") as f:
    d = json.load(f)

bot = collections.Counter()
for powo, recs in d["records"].items():
    for r in recs:
        if r["institutionCode"] == "Botany" or r["collectionCode"] == "Botany":
            bot[(r["institutionCode"], r["collectionCode"], r["publisher"], r["occurrenceID"][:40])] += 1
print("Botany breakdown:", bot.most_common(10))

summary = d["summary"]
# Remember: especies_objetivo.csv is ordered with Endemica de Venezuela first!
p_br = [s for s in summary if s["has_P_BR"]]
us_only_or_us = [s for s in summary if s["has_US"] and not s["has_P_BR"]]
other_only = [s for s in summary if s["has_other"] and not s["has_P_BR"] and not s["has_US"]]

print(f"\n=== P/BR ({len(p_br)}) ===")
for i, s in enumerate(p_br[:25]):
    print(f"{i+1:2d}. {s['nombre']:35s} {s['powo_id']:12s} | {s['estatus'][:12]:12s} | n={s['n_total']:2d} (no_c={s['n_no_coord']:2d}) | {s['buckets']}")

print(f"\n=== US (not in P/BR) ({len(us_only_or_us)}) ===")
for i, s in enumerate(us_only_or_us[:25]):
    print(f"{i+1:2d}. {s['nombre']:35s} {s['powo_id']:12s} | {s['estatus'][:12]:12s} | n={s['n_total']:2d} (no_c={s['n_no_coord']:2d}) | {s['buckets']}")

print(f"\n=== OTHER (not in P/BR/US) ({len(other_only)}) ===")
for i, s in enumerate(other_only[:25]):
    print(f"{i+1:2d}. {s['nombre']:35s} {s['powo_id']:12s} | {s['estatus'][:12]:12s} | n={s['n_total']:2d} (no_c={s['n_no_coord']:2d}) | {s['buckets']}")

# Check portal centroid candidates
with open(os.path.join(CACHE, "portal_centroid_candidates.json"), encoding="utf-8") as f:
    pc = json.load(f)

print("\n=== PORTAL NEAR-CENTROID (pais & estado & small/suspicious municipio) ===")
for g in pc["near_centroid_top100"]:
    c = g["centroid"]
    if c[1] in ("pais", "estado") or any(t[0] == "" or len(t[0]) < 25 for t in g["top_locs"]):
        print(f"  {g['inst']:8s} ({g['lat3']},{g['lon3']}) n={g['n_recs']:3d} locs={g['n_locs']:2d} | {c[0]}km to {c[1]} {c[3]} | top={g['top_locs'][:2]}")

print("\n=== PORTAL ROUNDED 0.5 DEG SAMPLE (distinct coord+inst) ===")
seen = set()
for r in pc["rounded_half_sample"]:
    k = (r["lat3"], r["lon3"], r["inst"])
    if k not in seen:
        seen.add(k)
        print(f"  {r['inst']:8s} ({r['lat']},{r['lon']}) gid={r['gbifID']} {r['especie']} | st={r['stateProvince']} | loc={r['locality'][:70]}")
    if len(seen) >= 15:
        break

print("\n=== PORTAL UNC > 10 KM SAMPLE (distinct coord+inst) ===")
seen = set()
for r in pc["unc_over_10k_sample"]:
    k = (r["lat3"], r["lon3"], r["inst"])
    if k not in seen:
        seen.add(k)
        print(f"  {r['inst']:8s} ({r['lat']},{r['lon']}) unc={r['unc']} gid={r['gbifID']} {r['especie']} | st={r['stateProvince']} | loc={r['locality'][:70]}")
    if len(seen) >= 15:
        break
