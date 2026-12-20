import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "invasoras"
sys.path.insert(0, str(ROOT / "scripts"))
import generar_ocurrencias_gps as ocu

flora = json.load(open(ROOT / "docs" / "data" / "flora.json", encoding="utf-8"))
wcvp = json.load(open(ROOT / "docs" / "explorador" / "data" / "wcvp.json", encoding="utf-8"))
resp = json.load(open(ROOT / "docs" / "explorador" / "data" / "respaldo.json", encoding="utf-8"))["species"]
griis = json.load(open(OUT / "griis_venezuela_plantae_parsed.json", encoding="utf-8"))

sp_by_id = {s[0]: s for s in flora["species"]}
exact, bino = ocu.load_flora_lookup()
wcvp_taxa = wcvp["taxa"]

BIO_LABELS = {0: "Endémica", 1: "Nativa", 2: "Introducida", 3: "Cultivada", 4: "Por confirmar"}

def extract_binomial(sci_name):
    # Remove authors: take first two tokens (or genus x epithet)
    toks = (sci_name or "").strip().split()
    if len(toks) >= 3 and toks[1] in ("×", "x"):
        return f"{toks[0]} × {toks[2]}"
    if len(toks) >= 2:
        return f"{toks[0]} {toks[1]}"
    return sci_name.strip()

# Filter vascular plants (Tracheophyta)
vasc = [g for g in griis if (g.get("phylum") or "").strip() == "Tracheophyta"]
print(f"GRIIS Venezuela Tracheophyta: {len(vasc)} (excluding {len(griis)-len(vasc)} non-vascular algae)")

matched_rows = []
unmatched_rows = []
bio_cnt = Counter()
wcvp_ven_cnt = Counter()
inv_summary = []

for g in vasc:
    raw_sci = g["scientificName"]
    acc_sci = g["acceptedNameUsage"] or raw_sci
    b1 = extract_binomial(acc_sci)
    b2 = extract_binomial(raw_sci)
    # Match using official flora lookup (handles exact + synonyms!)
    sp_id = None
    for cand in (acc_sci, raw_sci, b1, b2):
        if not cand:
            continue
        sp_id = ocu.match_species_id({"scientificName": cand, "species": extract_binomial(cand)}, exact, bino)
        if sp_id is not None:
            break

    is_inv = (g.get("isInvasive") or "").strip().lower() == "invasive"

    if sp_id is not None:
        s = sp_by_id[sp_id]
        bio = s[23]
        bio_lbl = BIO_LABELS.get(bio, str(bio))
        bio_cnt[bio_lbl] += 1
        w = wcvp_taxa.get(str(sp_id), {})
        ven_map = w.get("ven", {}) if isinstance(w, dict) else {}
        wcvp_ven = ven_map.get("VEN", "ausente")
        wcvp_ven_cnt[wcvp_ven] += 1
        r_lvl = resp.get(str(sp_id), {}).get("n", "")
        # Flag conflict if WCVP says native in VEN!
        conflicto = ""
        if wcvp_ven == "n" or bio in (0, 1):
            conflicto = f"CONFLICTO_NATIVA (portal={bio_lbl}, WCVP_VEN={wcvp_ven})"
        row = {
            "griis_id": g["griis_id"],
            "griis_nombre_cientifico": raw_sci,
            "griis_nombre_aceptado": acc_sci,
            "griis_familia": g["family"],
            "griis_rango": g["taxonRank"],
            "griis_estatus_establecimiento": g["establishmentMeans"],
            "griis_invasora": "si" if is_inv else "no",
            "griis_habitat": g["habitat"],
            "en_portal": "si",
            "portal_id": sp_id,
            "portal_especie": s[3],
            "powo_id": s[19],
            "portal_bio": bio_lbl,
            "portal_respaldo": r_lvl,
            "wcvp_ven": wcvp_ven,
            "wcvp_geo": (w.get("geo", "") if isinstance(w, dict) else "")[:140],
            "observacion_cruce": conflicto or "coherente",
        }
        matched_rows.append(row)
        if is_inv:
            inv_summary.append(row)
    else:
        row = {
            "griis_id": g["griis_id"],
            "griis_nombre_cientifico": raw_sci,
            "griis_nombre_aceptado": acc_sci,
            "griis_familia": g["family"],
            "griis_rango": g["taxonRank"],
            "griis_estatus_establecimiento": g["establishmentMeans"],
            "griis_invasora": "si" if is_inv else "no",
            "griis_habitat": g["habitat"],
            "en_portal": "no",
            "portal_id": "",
            "portal_especie": "",
            "powo_id": "",
            "portal_bio": "",
            "portal_respaldo": "",
            "wcvp_ven": "",
            "wcvp_geo": "",
            "observacion_cruce": "NO_EN_PORTAL (revisar en WCVP/POWO)",
        }
        unmatched_rows.append(row)
        if is_inv:
            inv_summary.append(row)

print(f"\n=== GRIIS VENEZUELA (225 Tracheophyta) vs flora.json ===")
print(f"  Matched in flora.json: {len(matched_rows)}/225")
print(f"  NOT in flora.json:     {len(unmatched_rows)}/225")
print("  Matched by portal bio:", dict(bio_cnt))
print("  Matched by WCVP VEN status:", dict(wcvp_ven_cnt))

print("\n=== ALL 14 GRIIS VASCULAR INVASIVES CROSS-CHECK ===")
for r in inv_summary:
    print(f"  {r['griis_nombre_aceptado'][:36]:36s} -> portal={r['portal_especie'] or 'NO_EN_PORTAL':28s} | bio={r['portal_bio']:13s} | wcvp_ven={r['wcvp_ven']:7s} | {r['observacion_cruce']}")

print(f"\n=== ALL {len(unmatched_rows)} GRIIS TRACHEOPHYTA NOT IN flora.json ===")
for r in unmatched_rows:
    print(f"  {r['griis_nombre_cientifico']:45s} | fam={r['griis_familia']:16s} | inv={r['griis_invasora']}")

print("\n=== GRIIS ALIEN PLANTS MARKED NATIVA/ENDEMICA IN PORTAL (first 25) ===")
confs = [r for r in matched_rows if "CONFLICTO_NATIVA" in r["observacion_cruce"]]
print(f"Total conflicts (GRIIS Alien vs Portal Nativa/WCVP native): {len(confs)}")
for r in confs[:25]:
    print(f"  {r['portal_especie']:32s} | bio={r['portal_bio']:9s} | wcvp_ven={r['wcvp_ven']:7s} | inv={r['griis_invasora']} | geo={r['wcvp_geo'][:65]}")

# Sort and save griis_venezuela_plantas.csv
all_rows = sorted(matched_rows + unmatched_rows, key=lambda r: (r["griis_invasora"] != "si", r["en_portal"] != "si", r["portal_especie"] or r["griis_nombre_cientifico"]))
COLS = list(all_rows[0].keys())
with open(OUT / "griis_venezuela_plantas.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
    w.writeheader()
    w.writerows(all_rows)

with open(OUT / "griis_cruce_summary.json", "w", encoding="utf-8") as f:
    json.dump({
        "total_tracheophyta": len(vasc),
        "matched": len(matched_rows),
        "unmatched": len(unmatched_rows),
        "by_bio": dict(bio_cnt),
        "by_wcvp_ven": dict(wcvp_ven_cnt),
        "invasives_count": len(inv_summary),
        "conflicts_nativa_count": len(confs),
        "unmatched_list": [r["griis_nombre_cientifico"] for r in unmatched_rows],
    }, f, ensure_ascii=False, indent=2)

print(f"\nSaved griis_venezuela_plantas.csv ({len(all_rows)} rows)")
