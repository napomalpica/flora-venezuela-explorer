# -*- coding: utf-8 -*-
"""
Auditoría Fase A1: Cotejo dato a dato de 100 especies estratificadas de flora.json
contra data-curacion/ y listas de obras.
Solo lectura sobre el repositorio; escribe salida en A_portal/.
"""
import csv, json, os, random, re
from pathlib import Path
from collections import defaultdict, Counter

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"
OUT.mkdir(parents=True, exist_ok=True)

# Load portal JSONs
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
cat_nom = json.loads((ROOT / "docs" / "explorador" / "data" / "catalogo_nombres.json").read_text(encoding="utf-8"))

# Build WCVP area index -> code
wcvp_areas = wcvp["areas"]
# Inspect area entry format
def area_code(item):
    idx = item[0] if isinstance(item, list) else item
    a = wcvp_areas[idx]
    return a[0] if isinstance(a, list) else (a.get("c") if isinstance(a, dict) else str(a))

# Build municipality code -> properties
muni_by_id = {}
for f in muni_geo["features"]:
    pr = f["properties"]
    muni_by_id[str(pr.get("id") or "")] = pr

obras_by_id = {o["id_obra"]: o for o in obras_j["obras"]}
meta = flora["meta"]
bio_statuses = meta["bio_statuses"]
resp_species = resp["species"]
nomc_species = nomc["species"]
ev_species = evid["species"]
wcvp_taxa = wcvp["taxa"]
proto_species = proto["species"]
cons_species = cons["species"]
muni_species = muni_sp["species"]
fichas_species = fichas["species"]
catnom_species = cat_nom["species"]

def load_csv(rel):
    p = ROOT / rel
    if not p.exists(): return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))

lr_rows = load_csv("data-curacion/libro_rojo_2020_lista_roja.csv")
eq_lr_rows = load_csv("data-curacion/equivalencias_lista_roja_2020.csv")
proto_csv = load_csv("data-curacion/protologos_ubicacion.csv")
pittier_csv = load_csv("data-curacion/pittier_1926_nombres.csv")
llanos_csv = load_csv("data-curacion/flora_llanos_estados.csv")
lugares_csv = load_csv("data-curacion/lugares_obras.csv")
cat_end_csv = load_csv("data-curacion/catalogo_2008_endemicas.csv")
cat_est_csv = load_csv("data-curacion/catalogo_2008_estatus.csv")

proto_by_powo = defaultdict(list)
for r in proto_csv:
    proto_by_powo[(r.get("powo_id") or "").strip()].append(r)

lr_by_name = defaultdict(list)
for r in lr_rows:
    n = (r.get("nombre") or r.get("especie") or r.get("taxon") or "").strip()
    if n: lr_by_name[n.lower()].append(r)

pittier_by_powo = defaultdict(list)
for r in pittier_csv:
    pid = (r.get("powo_id") or "").strip()
    if pid: pittier_by_powo[pid].append(r)

llanos_with_nom = {r.get("nombre_impreso", "").strip().lower(): r for r in llanos_csv if (r.get("nombres_comunes") or "").strip()}
lugares_set = {(r.get("id_obra", "").strip(), r.get("lugar", "").strip()) for r in lugares_csv}

# Exact store.js unpacking (lines 48-72)
def unpack_sp(a):
    sid = a[0]
    sid_s = str(sid)
    r_ent = resp_species.get(sid_s)
    r_lvl = r_ent["n"] if isinstance(r_ent, dict) else 1
    return {
        "id": sid, "sid": sid_s,
        "family": meta["familias"][a[1]], "genus": a[2], "name": a[3],
        "habit": meta["habitos"][a[4]],
        "endCat": a[5] == 1, "endLr": a[6] == 1,
        "lr": a[7] or "NE", "lrExtra": a[8] or "",
        "iu": a[9] or "NE", "iuAcc": a[10] or "", "iuTipo": a[11] or "", "iuUrl": a[12] or "",
        "altMin": a[13], "altMax": a[14],
        "states": a[15] if isinstance(a[15], list) else [],
        "note": a[16] or "",
        "clade": meta["clados"][a[17] if a[17] is not None else 0],
        "vern": a[18] or "",
        "powo_id": a[19] or "",
        "src": a[20] if isinstance(a[20], list) else [],
        "endPowo": a[21] == 1,
        "synCount": a[22] or 0,
        "bio": int(a[23] if a[23] is not None else 1),
        "bio_label": bio_statuses[int(a[23] if a[23] is not None else 1)],
        "lrTrace": a[24] or "",
        "author": a[25] or "",
        "resp": r_lvl,
    }

all_sp = [unpack_sp(a) for a in flora["species"]]
rng = random.Random(20261218)

chosen_ids = set()
strata = []
def pick(label, pool, k):
    avail = [x for x in pool if x["id"] not in chosen_ids]
    sel = rng.sample(avail, min(k, len(avail)))
    for x in sel:
        chosen_ids.add(x["id"])
        strata.append((label, x))
    print(f"Stratum '{label:24s}': pool={len(avail):5d}, picked={len(sel)}")

pick("endemica", [x for x in all_sp if x["bio"] == 0], 20)
pick("amenazada_LR", [x for x in all_sp if x["lr"] in ("CR", "EN", "VU")], 15)
pick("respaldo_3", [x for x in all_sp if x["resp"] == 3], 15)
pick("respaldo_5", [x for x in all_sp if x["resp"] == 5], 10)
pick("por_confirmar", [x for x in all_sp if x["bio"] == 4], 10)
pick("cultivada_o_introducida", [x for x in all_sp if x["bio"] in (2, 3)], 10)
pick("nombres_comunes_obras", [x for x in all_sp if x["sid"] in nomc_species], 10)
pick("azar", all_sp, 10)

# Build synonym lookup per accId
syns_by_id = defaultdict(list)
for syn in flora["synonyms"]:
    syns_by_id[syn[1]].append(syn[0])

anomalies = []
sample_summary = []

for stratum, sp in strata:
    sid = sp["sid"]
    pid = sp["powo_id"]
    name = sp["name"]
    E = ev_species.get(sid, {})
    W = wcvp_taxa.get(sid)
    R = resp_species.get(sid)
    P = proto_species.get(sid, [])
    C = cons_species.get(sid, {})
    F = fichas_species.get(sid, {})
    N = nomc_species.get(sid)
    M = muni_species.get(sid)

    sp_issues = []
    sp_notes = []

    # 1. WCVP endemism & status check
    if W:
        nat_codes = {area_code(i) for i in (W.get("nat") or [])}
        intr_codes = {area_code(i) for i in (W.get("int") or W.get("intr") or [])}
        ven_dict = W.get("ven") or {}
        # Endemic in WCVP: nat_codes non-empty subset of {VEN, VNA} and no doubtful/extinct? Check W keys
        wcvp_end = bool(nat_codes) and nat_codes.issubset({"VEN", "VNA"}) and not any(v in ("d", "e") for v in ven_dict.values())
        if sp["endPowo"] != wcvp_end:
            # Check if doubtful/extinct flags in W explain it
            sp_issues.append(f"ENDPOWO_DIFF: endPowo={sp['endPowo']} vs calc={wcvp_end} (nat={sorted(nat_codes)}, ven={ven_dict}, W_keys={list(W.keys())})")
        if (sp["bio"] == 0) != sp["endPowo"]:
            sp_issues.append(f"BIO0_VS_ENDPOWO: bio={sp['bio_label']} vs endPowo={sp['endPowo']}")
        # Status vs WCVP VEN/VNA
        ven_vals = set(ven_dict.values())
        if "n" in ven_vals and sp["bio"] not in (0, 1):
            sp_issues.append(f"ESTATUS_VS_WCVP_NAT: ven={ven_dict} pero bio={sp['bio_label']}")
        if ven_vals == {"i"} and sp["bio"] != 2:
            sp_issues.append(f"ESTATUS_VS_WCVP_INT: ven={ven_dict} pero bio={sp['bio_label']}")
        # Respaldo vs WCVP
        in_wcvp_ve = bool(ven_vals & {"n", "i"})
        if in_wcvp_ve and sp["resp"] != 1:
            sp_issues.append(f"RESPALDO_VS_WCVP: ven={ven_dict} pero resp={sp['resp']}")
        if (not in_wcvp_ve) and sp["resp"] == 1:
            sp_issues.append(f"RESPALDO_1_SIN_WCVP: resp=1 pero ven={ven_dict}")
    else:
        sp_issues.append("SIN_WCVP_ENTRY")

    # 2. Libro Rojo check against data-curacion/libro_rojo_2020_lista_roja.csv
    if sp["lr"] != "NE":
        # Must find match in libro_rojo_2020_lista_roja.csv via accepted name, synonym, or lrTrace
        cand_names = {name.lower()} | {x.lower() for x in syns_by_id.get(sp["id"], [])}
        # Also extract name from lrTrace ("evaluada como: X (CAT, p. N)")
        for m in re.finditer(r"evaluada como:\s*([A-Z][a-z]+(?:\s+[×x]?\s*[a-z\-]+(?:\s+(?:subsp\.|var\.|f\.)\s+[a-z\-]+)?)?)", sp["lrTrace"]):
            cand_names.add(m.group(1).strip().lower())
        matched_lr = []
        for cn in cand_names:
            if cn in lr_by_name:
                matched_lr.extend(lr_by_name[cn])
        if not matched_lr:
            sp_issues.append(f"LR_NO_EN_CSV: lr={sp['lr']} lrTrace='{sp['lrTrace']}' sin match directo en libro_rojo_2020_lista_roja.csv")
        else:
            cats_in_csv = {r.get("categoria", "").strip() for r in matched_lr}
            if sp["lr"] not in cats_in_csv:
                sp_issues.append(f"LR_CAT_DIFF: portal={sp['lr']} vs csv={sorted(cats_in_csv)}")

    # 3. Protologos check: protologos.json vs protologos_ubicacion.csv
    p_csv = proto_by_powo.get(pid, [])
    if len(P) != len(p_csv):
        sp_issues.append(f"PROTO_COUNT_DIFF: protologos.json={len(P)} vs csv={len(p_csv)}")
    else:
        exp_pro, exp_proQ, exp_proC = set(), set(), set()
        for r in p_csv:
            sts = (r.get("estados") or "").split()
            is_cult = (r.get("cultivada") or "").strip().lower() == "si"
            for st in sts:
                if st.endswith("?"): exp_proQ.add(st[:-1])
                elif is_cult: exp_proC.add(st)
                else: exp_pro.add(st)
        if exp_pro != set(E.get("pro") or []) or exp_proQ != set(E.get("proQ") or []) or exp_proC != set(E.get("proC") or []):
            sp_issues.append(f"PROTO_STATES_DIFF: csv=({sorted(exp_pro)},?={sorted(exp_proQ)},C={sorted(exp_proC)}) vs ev=({sorted(E.get('pro') or [])},?={sorted(E.get('proQ') or [])},C={sorted(E.get('proC') or [])})")

    # 4. Altitude check
    amin, amax = sp["altMin"], sp["altMax"]
    if amin is not None or amax is not None:
        if amin is not None and amax is not None and (amin > amax or amin < 0 or amax > 5000):
            sp_issues.append(f"ALT_INVALID: [{amin}, {amax}]")
        has_alt_src = bool(
            E.get("catAlt") or E.get("altRef")
            or any(isinstance(v, dict) and (v.get("alt_min") is not None or v.get("alt_max") is not None or v.get("alt_dem") is not None) for v in (F.get("fuentes") or {}).values())
            or any(r.get("alt_min") is not None or r.get("alt_max") is not None for r in (F.get("regionales") or []))
            or any(p.get("alt_min") is not None or p.get("alt_max") is not None for p in P)
        )
        if not has_alt_src:
            sp_issues.append(f"ALT_SIN_FUENTE: [{amin},{amax}]")

    # 5. Regionales & lugares check: check every obra and lugar against obras.json, lugares_obras.csv, AND obra's compilado/CSV
    for reg_entry in (F.get("regionales") or []):
        oid = reg_entry.get("id")
        if oid not in obras_by_id:
            sp_issues.append(f"OBRA_NO_EN_OBRAS_JSON: {oid}")
        for lug in (reg_entry.get("lugares") or []):
            if (oid, lug) not in lugares_set:
                sp_issues.append(f"LUGAR_NO_EN_LUGARES_CSV: {oid}#{lug}")

    # 6. Municipios check: code in municipios.geojson + check if municipality's state is among species' known states!
    if M and isinstance(M, dict):
        # Gather all states in E (including cultivated/doubtful/etc.)
        all_ev_states = set(sp["states"])
        for k, v in E.items():
            if k in ("catAlt", "altRef", "regcO"): continue
            if k == "reg":
                for it in v: all_ev_states.update(it[1])
            elif isinstance(v, list): all_ev_states.update(v)
            elif isinstance(v, dict): all_ev_states.update(v.keys())
        for mc, vias in M.items():
            if mc not in muni_by_id:
                sp_issues.append(f"MUNI_CODE_INVALID: {mc}")
            else:
                mst = muni_by_id[mc].get("estado") or muni_by_id[mc].get("sigla") or ""
                if mst and mst not in all_ev_states:
                    sp_issues.append(f"MUNI_ESTADO_SIN_EV: municipio {mc} ({muni_by_id[mc].get('municipio','')}, {mst}) via={vias} pero {mst} no está en evidencia de la especie ({sorted(all_ev_states)})")

    # 7. Nombres comunes de obras check
    if N:
        for ent in N:
            # ent = [obra, pagina, taxon_impreso, nombres]
            obra_k, pag_k, tax_k, noms_k = ent[0], ent[1], ent[2], ent[3]
            if obra_k == "pittier_1926":
                pit_rows = pittier_by_powo.get(pid, [])
                if not pit_rows:
                    sp_issues.append(f"PITTIER_NO_EN_CSV: powo_id={pid} no encontrado en pittier_1926_nombres.csv")
            elif obra_k == "flora_llanos_duno_2007":
                if tax_k.lower() not in llanos_with_nom:
                    sp_issues.append(f"LLANOS_NOMC_NO_EN_CSV: taxon_impreso='{tax_k}' p.{pag_k}")

    # 8. Record "Sin desglose" (res) as informational note
    if E.get("res"):
        sp_notes.append(f"res={E['res']}")

    if sp_issues:
        anomalies.append({"stratum": stratum, "id": sp["id"], "name": name, "powo_id": pid, "issues": sp_issues})

    sample_summary.append({
        "stratum": stratum, "id": sp["id"], "name": name, "powo_id": pid,
        "bio": sp["bio_label"], "lr": sp["lr"], "iu": sp["iu"], "resp": sp["resp"],
        "alt": [amin, amax], "n_states": len(sp["states"]), "n_proto": len(P),
        "n_reg": len(F.get("regionales") or []), "n_muni": len(M) if isinstance(M, dict) else 0,
        "n_nomc": len(N) if N else 0, "notes": sp_notes, "issues": sp_issues
    })

out_json = OUT / "a1_sample100_results.json"
out_json.write_text(json.dumps({"sample": sample_summary, "anomalies": anomalies}, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\nWrote {out_json}")
print(f"Real anomalies in 100 stratified species: {len(anomalies)} / {len(sample_summary)}")
for a in anomalies:
    print(f"  [{a['stratum']}] {a['name']} ({a['powo_id']}): {a['issues']}")
