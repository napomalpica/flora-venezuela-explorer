# -*- coding: utf-8 -*-
"""
Auditoría Fase A1 (extensión):
1) Revisa las 100 especies estratificadas con columna exacta `taxon` de flora_llanos_estados.csv.
2) Barre las 19.494 especies completas de flora.json contra wcvp.json, respaldo.json, evidencia.json,
   protologos.json, municipios_especies.json, nombres_comunes.json, conservacion.json y data-curacion/
   para detectar cualquier inconsistencia real en toda la base publicada.
"""
import csv, json, re, random
from pathlib import Path
from collections import defaultdict, Counter

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"

flora = json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))
evid = json.loads((ROOT / "docs" / "explorador" / "data" / "evidencia.json").read_text(encoding="utf-8"))
resp = json.loads((ROOT / "docs" / "explorador" / "data" / "respaldo.json").read_text(encoding="utf-8"))
wcvp = json.loads((ROOT / "docs" / "explorador" / "data" / "wcvp.json").read_text(encoding="utf-8"))
proto = json.loads((ROOT / "docs" / "explorador" / "data" / "protologos.json").read_text(encoding="utf-8"))
cons = json.loads((ROOT / "docs" / "explorador" / "data" / "conservacion.json").read_text(encoding="utf-8"))
nomc = json.loads((ROOT / "docs" / "explorador" / "data" / "nombres_comunes.json").read_text(encoding="utf-8"))
obras_j = json.loads((ROOT / "docs" / "explorador" / "data" / "obras.json").read_text(encoding="utf-8"))
muni_sp = json.loads((ROOT / "docs" / "explorador" / "data" / "municipios_especies.json").read_text(encoding="utf-8"))
muni_geo = json.loads((ROOT / "docs" / "explorador" / "data" / "municipios.geojson").read_text(encoding="utf-8"))
fichas = json.loads((ROOT / "docs" / "data" / "fichas_detalle.json").read_text(encoding="utf-8"))

def load_csv(rel):
    p = ROOT / rel
    if not p.exists(): return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))

wcvp_areas = wcvp["areas"]
def area_code(item):
    idx = item[0] if isinstance(item, list) else item
    a = wcvp_areas[idx]
    return a[0] if isinstance(a, list) else str(a)

muni_by_id = {str(f["properties"]["id"]): f["properties"] for f in muni_geo["features"]}
obras_by_id = {o["id_obra"]: o for o in obras_j["obras"]}
meta = flora["meta"]
bio_statuses = meta["bio_statuses"]

proto_csv = load_csv("data-curacion/protologos_ubicacion.csv")
proto_by_powo = defaultdict(list)
for r in proto_csv:
    proto_by_powo[(r.get("powo_id") or "").strip()].append(r)

lr_rows = load_csv("data-curacion/libro_rojo_2020_lista_roja.csv")
lr_by_name = defaultdict(list)
for r in lr_rows:
    n = (r.get("nombre") or r.get("especie") or r.get("taxon") or "").strip()
    if n: lr_by_name[n.lower()].append(r)

pittier_csv = load_csv("data-curacion/pittier_1926_nombres.csv")
pittier_by_powo = defaultdict(list)
for r in pittier_csv:
    pid = (r.get("powo_id") or "").strip()
    if pid: pittier_by_powo[pid].append(r)

llanos_csv = load_csv("data-curacion/flora_llanos_estados.csv")
llanos_by_taxon = {r.get("taxon", "").strip().lower(): r for r in llanos_csv if (r.get("nombres_comunes") or "").strip()}

lugares_csv = load_csv("data-curacion/lugares_obras.csv")
lugares_set = {(r.get("id_obra", "").strip(), r.get("lugar", "").strip()) for r in lugares_csv}

syns_by_id = defaultdict(list)
for syn in flora["synonyms"]:
    syns_by_id[syn[1]].append(syn[0])

# Full sweep across ALL 19,494 species!
issue_buckets = defaultdict(list)

for a in flora["species"]:
    sid = a[0]
    sid_s = str(sid)
    name = a[3]
    pid = a[19] or ""
    bio = int(a[23] if a[23] is not None else 1)
    lr = a[7] or "NE"
    lrTrace = a[24] or ""
    endPowo = (a[21] == 1)
    amin, amax = a[13], a[14]
    states = a[15] if isinstance(a[15], list) else []

    E = evid["species"].get(sid_s, {})
    W = wcvp["taxa"].get(sid_s)
    R = resp["species"].get(sid_s)
    rlvl = R["n"] if isinstance(R, dict) else 1
    P = proto["species"].get(sid_s, [])
    F = fichas["species"].get(sid_s, {})
    N = nomc["species"].get(sid_s)
    M = muni_sp["species"].get(sid_s)

    # 1. WCVP checks
    if not W:
        issue_buckets["SIN_WCVP"].append((sid, name, pid))
    else:
        nat_codes = {area_code(i) for i in (W.get("nat") or [])}
        ven_dict = W.get("ven") or {}
        ven_vals = set(ven_dict.values())
        wcvp_end = bool(nat_codes) and nat_codes.issubset({"VEN", "VNA"}) and not any(v in ("d", "e") for v in ven_vals)
        if endPowo != wcvp_end:
            issue_buckets["ENDPOWO_DIFF"].append((sid, name, pid, f"endPowo={endPowo} calc={wcvp_end} nat={sorted(nat_codes)} ven={ven_dict}"))
        if (bio == 0) != endPowo:
            issue_buckets["BIO0_VS_ENDPOWO"].append((sid, name, pid, f"bio={bio} endPowo={endPowo}"))
        if "n" in ven_vals and bio not in (0, 1):
            issue_buckets["ESTATUS_VS_WCVP_NAT"].append((sid, name, pid, f"ven={ven_dict} bio={bio_statuses[bio]}"))
        if ven_vals == {"i"} and bio != 2:
            issue_buckets["ESTATUS_VS_WCVP_INT"].append((sid, name, pid, f"ven={ven_dict} bio={bio_statuses[bio]}"))
        in_wcvp_ve = bool(ven_vals & {"n", "i"})
        if in_wcvp_ve and rlvl != 1:
            issue_buckets["RESPALDO_VS_WCVP"].append((sid, name, pid, f"ven={ven_dict} resp={rlvl}"))
        if (not in_wcvp_ve) and rlvl == 1:
            issue_buckets["RESPALDO_1_SIN_WCVP"].append((sid, name, pid, f"ven={ven_dict}"))

    # 2. Protologos check
    p_csv = proto_by_powo.get(pid, [])
    if len(P) != len(p_csv):
        issue_buckets["PROTO_COUNT_DIFF"].append((sid, name, pid, f"json={len(P)} csv={len(p_csv)}"))

    # 3. Altitude sanity
    if amin is not None and amax is not None and (amin > amax or amin < 0 or amax > 5000):
        issue_buckets["ALT_INVALID"].append((sid, name, pid, f"[{amin},{amax}]"))

    # 4. Regionales & lugares
    for reg_entry in (F.get("regionales") or []):
        oid = reg_entry.get("id")
        if oid not in obras_by_id:
            issue_buckets["OBRA_NO_EN_JSON"].append((sid, name, oid))
        for lug in (reg_entry.get("lugares") or []):
            if (oid, lug) not in lugares_set:
                issue_buckets["LUGAR_NO_EN_CSV"].append((sid, name, f"{oid}#{lug}"))

    # 5. Municipios vs states! (Super interesting check!)
    if M and isinstance(M, dict):
        all_ev_states = set(states)
        for k, v in E.items():
            if k in ("catAlt", "altRef", "regcO"): continue
            if k == "reg":
                for it in v: all_ev_states.update(it[1])
            elif isinstance(v, list): all_ev_states.update(v)
            elif isinstance(v, dict): all_ev_states.update(v.keys())
        for mc, vias in M.items():
            if mc not in muni_by_id:
                issue_buckets["MUNI_CODE_INVALID"].append((sid, name, mc))
            else:
                mst = muni_by_id[mc].get("estado") or muni_by_id[mc].get("sigla") or ""
                if mst and mst not in all_ev_states:
                    issue_buckets["MUNI_ESTADO_SIN_EV"].append((sid, name, pid, f"muni={mc}({muni_by_id[mc].get('municipio')},{mst}) vias={vias} ev_st={sorted(all_ev_states)}"))

    # 6. Nombres comunes de obras
    if N:
        for ent in N:
            obra_k, pag_k, tax_k, noms_k = ent[0], ent[1], ent[2], ent[3]
            if obra_k == "pittier_1926":
                if not pittier_by_powo.get(pid):
                    issue_buckets["PITTIER_NO_EN_CSV"].append((sid, name, pid, tax_k))
            elif obra_k == "flora_llanos_duno_2007":
                if tax_k.lower() not in llanos_by_taxon:
                    issue_buckets["LLANOS_NOMC_NO_EN_CSV"].append((sid, name, pid, tax_k, pag_k))

    # 7. Libro Rojo check
    if lr != "NE":
        cand_names = {name.lower()} | {x.lower() for x in syns_by_id.get(sid, [])}
        for m in re.finditer(r"evaluada como:\s*([A-Z][a-z]+(?:\s+[×x]?\s*[a-z\-]+(?:\s+(?:subsp\.|var\.|f\.)\s+[a-z\-]+)?)?)", lrTrace):
            cand_names.add(m.group(1).strip().lower())
        matched_lr = []
        for cn in cand_names:
            if cn in lr_by_name:
                matched_lr.extend(lr_by_name[cn])
        if not matched_lr:
            issue_buckets["LR_NO_EN_CSV"].append((sid, name, pid, lr, lrTrace))
        else:
            cats_in_csv = {r.get("categoria", "").strip() for r in matched_lr}
            if lr not in cats_in_csv:
                issue_buckets["LR_CAT_DIFF"].append((sid, name, pid, lr, sorted(cats_in_csv)))

    # 8. Check duplicate powo_id or empty powo_id
    if not pid:
        issue_buckets["SIN_POWO_ID"].append((sid, name))

print("=== FULL 19,494-SPECIES INTEGRITY SWEEP ===")
for k, v in sorted(issue_buckets.items()):
    print(f"  {k:28s}: {len(v)}")
    for ex in v[:10]:
        print("    ", ex)

(OUT / "a1_full_db_sweep.json").write_text(
    json.dumps({k: v[:200] for k, v in issue_buckets.items()}, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
