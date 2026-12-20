import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
sys.path.insert(0, str(ROOT / "scripts"))
import leer_gbif

OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "conflictos_2"

# 1. Load 120 pending groups
pending = []
with open(ROOT / "data-curacion" / "conflictos_estado_gbif.csv", encoding="utf-8-sig") as f:
    lines = [ln for ln in f if not ln.startswith("#")]
for r in csv.DictReader(lines):
    if (r.get("decision_aplicada") or "").strip() == "pendiente":
        pending.append(r)

# Load previously extracted sample records by_id
raw_prev = json.loads((OUT / "pending_120_raw_gbif.json").read_text(encoding="utf-8"))
by_id = raw_prev["by_id"]

# Build lookup sets for duplicate / same-day search in gbif_venezuela.zip
wanted_nums = set()
wanted_dates = set()
group_sample_recs = []

def norm_num(s):
    s = (s or "").strip()
    # extract primary numeric token if >= 2 digits
    m = re.findall(r"\d{2,}", s)
    return m[-1] if m else ""

for idx, g in enumerate(pending):
    ids = [x.strip() for x in g["gbif_ids"].split() if x.strip()]
    recs = [by_id[gid] for gid in ids if gid in by_id]
    group_sample_recs.append(recs)
    for rec in recs:
        rn = norm_num(rec.get("recordNumber", ""))
        if rn:
            wanted_nums.add(rn)
        ed = (rec.get("eventDate") or "").strip()[:10]
        if len(ed) == 10 and ed[4] == "-":
            wanted_dates.add(ed)

print(f"Loaded {len(pending)} pending groups; {len(wanted_nums)} collector numbers, {len(wanted_dates)} exact dates to cross-check.")

# Scan gbif_venezuela.zip once for exact duplicates (same recordNumber + overlapping surname) & same-day itineraries
dups_by_num = defaultdict(list)
same_day_by_date = defaultdict(list)

for row in leer_gbif.filas_zip(ROOT / "data-fuentes" / "gbif_venezuela.zip"):
    rn = norm_num(row.get("recordNumber", ""))
    if rn in wanted_nums:
        dups_by_num[rn].append({
            "gbifID": row.get("gbifID", ""),
            "inst": row.get("institutionCode", ""),
            "cat": row.get("catalogNumber", ""),
            "col": row.get("recordedBy", ""),
            "num": row.get("recordNumber", ""),
            "date": row.get("eventDate", ""),
            "state": row.get("stateProvince", ""),
            "loc": row.get("locality", ""),
            "lat": row.get("decimalLatitude", ""),
            "lon": row.get("decimalLongitude", ""),
            "elev": row.get("elevation", ""),
            "sp": row.get("species", ""),
        })
    ed = (row.get("eventDate") or "").strip()[:10]
    if ed in wanted_dates:
        same_day_by_date[ed].append({
            "gbifID": row.get("gbifID", ""),
            "inst": row.get("institutionCode", ""),
            "col": row.get("recordedBy", ""),
            "num": row.get("recordNumber", ""),
            "state": row.get("stateProvince", ""),
            "loc": row.get("locality", ""),
            "lat": row.get("decimalLatitude", ""),
            "lon": row.get("decimalLongitude", ""),
        })

def surnames(s):
    s = re.sub(r"[^A-Za-zÀ-ÿ\s]", " ", s or "").lower()
    return {w for w in s.split() if len(w) >= 4}

# Assemble clean enriched dossier for each of the 120 groups
dossier = []
for idx, (g, recs) in enumerate(zip(pending, group_sample_recs), 1):
    g_ids = {r["gbifID"] for r in recs}
    # Find true duplicates across other herbaria
    dup_hits = []
    seen_dup_ids = set()
    for r in recs:
        rn = norm_num(r.get("recordNumber", ""))
        r_surs = surnames(r.get("recordedBy", ""))
        if not rn or not r_surs:
            continue
        for cand in dups_by_num.get(rn, []):
            if cand["gbifID"] in g_ids or cand["gbifID"] in seen_dup_ids:
                continue
            if r_surs & surnames(cand["col"]):
                seen_dup_ids.add(cand["gbifID"])
                dup_hits.append(cand)
    # Find same-day collector collections
    sday_states = Counter()
    sday_locs = []
    for r in recs[:2]:
        ed = (r.get("eventDate") or "").strip()[:10]
        r_surs = surnames(r.get("recordedBy", ""))
        if len(ed) == 10 and r_surs:
            for cand in same_day_by_date.get(ed, []):
                if cand["gbifID"] in g_ids:
                    continue
                if r_surs & surnames(cand["col"]):
                    st = (cand["state"] or "").strip()
                    if st:
                        sday_states[st] += 1
                    if cand["loc"] and len(sday_locs) < 4:
                        sday_locs.append(f"[{cand['inst']} {st} ({cand['lat']},{cand['lon']})]: {cand['loc'][:100]}")

    dossier.append({
        "idx": idx,
        "group": g,
        "sample_recs": recs,
        "dup_hits": dup_hits[:8],
        "same_day_states": dict(sday_states.most_common(6)),
        "same_day_locs": sday_locs,
    })

(OUT / "dossier_120_clean.json").write_text(json.dumps(dossier, ensure_ascii=False, indent=2), encoding="utf-8")

# Print readable report for human/agent inspection
out_lines = []
for item in dossier:
    g = item["group"]
    out_lines.append(
        f"=== G{item['idx']:03d} | ({g['lat']},{g['lon']}) | inst={g['institucion'] or '(vacía)'} | "
        f"decl={g['estado_declarado']} vs coord={g['estado_coordenada']} ({g['distancia_km']} km) | n={g['registros']} | pistas={g['pistas']} ==="
    )
    out_lines.append(f"  CSV_locs: {g['localidades']}")
    for r in item["sample_recs"]:
        out_lines.append(
            f"  REC {r['gbifID']} [{r['institutionCode']} {r['catalogNumber']}] st='{r['stateProvince']}' "
            f"col='{r['recordedBy']}' #{r['recordNumber']} dt='{r['eventDate']}' elev='{r['elevation']}' | loc='{r['locality']}'"
        )
    if item["dup_hits"]:
        for dh in item["dup_hits"][:4]:
            out_lines.append(
                f"  DUP {dh['gbifID']} [{dh['inst']} {dh['cat']}] st='{dh['state']}' ({dh['lat']},{dh['lon']}) "
                f"col='{dh['col']}' #{dh['num']} dt='{dh['date']}' | loc='{dh['loc'][:120]}'"
            )
    if item["same_day_states"]:
        out_lines.append(f"  SAMEDAY states={item['same_day_states']} | ex={item['same_day_locs'][:2]}")

(OUT / "dossier_120_readable.txt").write_text("\n".join(out_lines), encoding="utf-8")
print(f"Wrote dossier_120_clean.json and dossier_120_readable.txt ({len(out_lines)} lines)")
