# -*- coding: utf-8 -*-
"""
Auditoría Fase A (A3: conteos reproducibles, A5: citas contra citas.py y cabeceras PDF, A6: qué se publica en docs/).
Solo lectura sobre el repositorio; escribe su reporte JSON en A_portal/.
"""
import csv, json, os, re, sys
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "scripts"))
import citas

# ==============================================================================
# A3: CONTEOS REPRODUCIBLES DESDE docs/
# ==============================================================================
flora = json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))
evid = json.loads((ROOT / "docs" / "explorador" / "data" / "evidencia.json").read_text(encoding="utf-8"))
resp = json.loads((ROOT / "docs" / "explorador" / "data" / "respaldo.json").read_text(encoding="utf-8"))
obras = json.loads((ROOT / "docs" / "explorador" / "data" / "obras.json").read_text(encoding="utf-8"))
proto = json.loads((ROOT / "docs" / "explorador" / "data" / "protologos.json").read_text(encoding="utf-8"))
cons = json.loads((ROOT / "docs" / "explorador" / "data" / "conservacion.json").read_text(encoding="utf-8"))
nomc = json.loads((ROOT / "docs" / "explorador" / "data" / "nombres_comunes.json").read_text(encoding="utf-8"))
muni_sp = json.loads((ROOT / "docs" / "explorador" / "data" / "municipios_especies.json").read_text(encoding="utf-8"))
muni_geo = json.loads((ROOT / "docs" / "explorador" / "data" / "municipios.geojson").read_text(encoding="utf-8"))
occ_gps = json.loads((ROOT / "docs" / "data" / "ocurrencias_gps.json").read_text(encoding="utf-8"))
occ_cult = json.loads((ROOT / "docs" / "explorador" / "data" / "ocurrencias_cultivadas.json").read_text(encoding="utf-8"))
corr_gbif = json.loads((ROOT / "docs" / "explorador" / "data" / "correcciones_gbif.json").read_text(encoding="utf-8"))
desc_idx = json.loads((ROOT / "docs" / "explorador" / "data" / "descripciones" / "indice.json").read_text(encoding="utf-8"))

spp = flora["species"]
meta = flora["meta"]
bio_names = meta["bio_statuses"]

a3 = {}
a3["total_especies"] = len(spp)
a3["meta_total"] = meta["total"]
a3["total_sinonimos"] = len(flora["synonyms"])
a3["meta_total_synonyms"] = meta["total_synonyms"]
a3["bio_counts"] = dict(Counter(bio_names[s[23]] for s in spp))
a3["lr_counts"] = dict(Counter((s[7] or "NE") for s in spp))
a3["lr_amenazadas"] = sum(1 for s in spp if (s[7] or "NE") in ("CR", "EN", "VU"))
a3["iu_counts"] = dict(Counter((s[9] or "NE") for s in spp))
a3["iu_amenazadas"] = sum(1 for s in spp if (s[9] or "NE") in ("CR", "EN", "VU"))
a3["fuentes_nacionales"] = {meta["fuentes"][i]: sum(1 for s in spp if i in (s[20] or [])) for i in range(len(meta["fuentes"]))}
a3["con_altitud"] = sum(1 for s in spp if s[13] is not None or s[14] is not None)

# Respaldo
resp_sp = resp["species"]
resp_def = resp["meta"]["nivel_por_defecto"]
resp_counts = Counter()
resp_doc = Counter()
powo_cuest = 0
for s in spp:
    ent = resp_sp.get(str(s[0]))
    lvl = ent["n"] if isinstance(ent, dict) else resp_def
    resp_counts[lvl] += 1
    if isinstance(ent, dict) and lvl == 2 and ent.get("d"):
        resp_doc[ent["d"]] += 1
    if isinstance(ent, dict) and lvl == 1 and ent.get("q"):
        powo_cuest += 1
a3["respaldo_counts"] = dict(sorted(resp_counts.items()))
a3["respaldo_meta_conteos"] = resp["meta"]["conteos"]
a3["respaldo_nivel2_doc"] = dict(resp_doc)
a3["powo_cuestionadas"] = powo_cuest

# Evidencia (pares especie-estado por clave, citas especie-lugar, especies sin ubicacion)
ev_sp = evid["species"]
NO_PRES = {"catQ", "hgc", "hpc", "proC", "proQ", "regc", "res"}
ev_pairs = Counter()
ev_spp = Counter()
state_pres_spp = Counter()
citas_sp_lugar = 0
spp_con_lugar = 0
spp_con_presencia = 0
res_by_state = Counter()

for sid, rec in ev_sp.items():
    has_lugar = False
    pres_states = set()
    for k, v in rec.items():
        if k in ("catAlt", "altRef", "regcO"):
            continue
        if k == "reg":
            st_set = set()
            for item in v:
                if len(item) >= 2 and isinstance(item[1], list):
                    st_set.update(item[1])
                if len(item) >= 3 and item[2]:
                    has_lugar = True
                    citas_sp_lugar += len(item[2])
            ev_pairs["reg"] += len(st_set)
            if st_set:
                ev_spp["reg"] += 1
                pres_states.update(st_set)
        elif isinstance(v, list):
            ev_pairs[k] += len(v)
            if v:
                ev_spp[k] += 1
                if k not in NO_PRES:
                    pres_states.update(v)
                if k == "res":
                    for st in v: res_by_state[st] += 1
        elif isinstance(v, dict):
            ev_pairs[k] += len(v)
            if v:
                ev_spp[k] += 1
                if k not in NO_PRES:
                    pres_states.update(v.keys())
    if has_lugar:
        spp_con_lugar += 1
    if pres_states:
        spp_con_presencia += 1
        for st in pres_states:
            state_pres_spp[st] += 1

a3["evidencia_pares"] = dict(ev_pairs)
a3["evidencia_especies"] = dict(ev_spp)
a3["citas_especie_lugar"] = citas_sp_lugar
a3["especies_con_lugar"] = spp_con_lugar
a3["especies_con_presencia"] = spp_con_presencia
a3["especies_sin_ubicacion"] = len(spp) - spp_con_presencia
a3["pares_residuo_calculado"] = sum(res_by_state.values())
a3["pares_residuo_meta"] = evid["meta"].get("pares_residuo")
a3["residuo_por_estado"] = dict(res_by_state.most_common())
a3["especies_por_estado_presencia"] = dict(state_pres_spp.most_common())

a3["obras_total"] = len(obras["obras"])
a3["protologos_especies"] = len(proto["species"])
a3["protologos_obras_unicas"] = len({r["cita"] for lst in proto["species"].values() for r in lst})
a3["protologos_meta"] = proto["meta"]
a3["nombres_comunes_especies"] = len(nomc["species"])
a3["municipios_geojson"] = len(muni_geo["features"])
a3["municipios_especies_n"] = len(muni_sp["species"])
a3["municipios_pares_calculado"] = sum(len(d) for d in muni_sp["species"].values())
a3["municipios_pares_meta"] = muni_sp["meta"]["pares"]
a3["occ_gps_points"] = len(occ_gps["points"])
a3["occ_gps_meta_total"] = occ_gps["meta"]["total_points"]
a3["occ_cult_points"] = len(occ_cult["points"])
a3["occ_cult_meta_puntos"] = occ_cult["meta"]["puntos"]
a3["corr_gbif_especies"] = len(corr_gbif["species"])
a3["corr_gbif_meta_especies"] = corr_gbif["meta"]["especies"]
a3["descripciones_con_desc"] = desc_idx["meta"].get("con_descripcion")

print("=== A3: REPRODUCIBLE COUNTS ===")
for k, v in a3.items():
    if k not in ("especies_por_estado_presencia", "residuo_por_estado"):
        print(f"  {k}: {v}")
print("  especies_por_estado_presencia:", a3["especies_por_estado_presencia"])

# Check internal discrepancies in A3!
a3_diffs = []
if a3["total_especies"] != a3["meta_total"]: a3_diffs.append("total_especies != meta.total")
if a3["total_sinonimos"] != a3["meta_total_synonyms"]: a3_diffs.append("total_sinonimos != meta.total_synonyms")
if {str(k): v for k, v in a3["respaldo_counts"].items()} != {str(k): v for k, v in a3["respaldo_meta_conteos"].items()}:
    a3_diffs.append(f"respaldo_counts {a3['respaldo_counts']} != meta {a3['respaldo_meta_conteos']}")
if a3["pares_residuo_calculado"] != a3["pares_residuo_meta"]:
    a3_diffs.append(f"pares_residuo {a3['pares_residuo_calculado']} != meta {a3['pares_residuo_meta']}")
if a3["municipios_pares_calculado"] != a3["municipios_pares_meta"]:
    a3_diffs.append(f"municipios_pares {a3['municipios_pares_calculado']} != meta {a3['municipios_pares_meta']}")
if a3["occ_gps_points"] != a3["occ_gps_meta_total"]:
    a3_diffs.append(f"occ_gps_points {a3['occ_gps_points']} != meta {a3['occ_gps_meta_total']}")
if a3["occ_cult_points"] != a3["occ_cult_meta_puntos"]:
    a3_diffs.append(f"occ_cult_points {a3['occ_cult_points']} != meta {a3['occ_cult_meta_puntos']}")
if a3["corr_gbif_especies"] != a3["corr_gbif_meta_especies"]:
    a3_diffs.append(f"corr_gbif_especies {a3['corr_gbif_especies']} != meta {a3['corr_gbif_meta_especies']}")
# Check libro_rojo_lista meta vs actual flora.json lr_amenazadas!
lrl = meta.get("libro_rojo_lista", {})
if lrl.get("amenazadas_especies") != a3["lr_amenazadas"]:
    a3_diffs.append(f"meta.libro_rojo_lista.amenazadas_especies={lrl.get('amenazadas_especies')} != lr_amenazadas en flora.json={a3['lr_amenazadas']}")
print("A3 internal diffs:", a3_diffs)

# ==============================================================================
# A5: TODAS LAS CITAS DE citas_obras.csv y citas_protologos.csv
# ==============================================================================
print("\n=== A5: CITAS CHECK (CORRECT COLUMNS) ===")
a5_issues = []
all_dois = []
for fn, col in [("citas_obras.csv", "cita_completa"), ("citas_protologos.csv", "cita")]:
    p = ROOT / "data-curacion" / fn
    with p.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(l for l in f if not l.startswith("#")))
    cnt_iss = 0
    cnt_incomp = 0
    cnt_doi = 0
    for i, r in enumerate(rows, 1):
        c = (r.get(col) or "").strip()
        if not c:
            a5_issues.append((fn, i, "EMPTY_CITA", r))
            continue
        res = citas.revisar(c)
        if res:
            cnt_iss += 1
            a5_issues.append((fn, i, r.get("id_obra", ""), c, res))
        if "incompleta" in (r.get("estado", "") + " " + r.get("verificacion", "")).lower():
            cnt_incomp += 1
        md = re.search(r"https?://(?:dx\.)?doi\.org/([^\s,;]+)", c)
        if md:
            cnt_doi += 1
            all_dois.append({"source": fn, "row": i, "id_obra": r.get("id_obra", ""), "doi": md.group(1).rstrip("."), "cita": c})
    print(f"  {fn}: {len(rows)} rows | citas.py issues={cnt_iss} | incompletas={cnt_incomp} | DOIs={cnt_doi}")

# Check consistency between citas_obras.csv and catalogo_obras.csv / obras.json
obras_by_id = {o["id_obra"]: o for o in obras["obras"]}
with (ROOT / "data-curacion" / "citas_obras.csv").open(encoding="utf-8-sig") as f:
    co_rows = list(csv.DictReader(l for l in f if not l.startswith("#")))
co_ids = {r["id_obra"] for r in co_rows}
print(f"  citas_obras ids={len(co_ids)} vs obras.json ids={len(obras_by_id)} | only_citas={sorted(co_ids - set(obras_by_id))} | only_obras={sorted(set(obras_by_id) - co_ids)}")

# ==============================================================================
# A6: QUE SE PUBLICA EN docs/ (FAST SCAN)
# ==============================================================================
print("\n=== A6: SCAN docs/ ===")
js_html_text = ""
for p in (ROOT / "docs").rglob("*"):
    if p.is_file() and p.suffix.lower() in (".js", ".mjs", ".html", ".css") and "_backup_" not in str(p):
        js_html_text += "\n" + p.read_text(encoding="utf-8", errors="ignore")

backup_files = []
unused_files = []
for p in sorted((ROOT / "docs").rglob("*")):
    if not p.is_file(): continue
    rel = p.relative_to(ROOT / "docs").as_posix()
    if rel.startswith("_backup_"):
        backup_files.append((rel, p.stat().st_size))
        continue
    if rel.startswith(("explorador/data/dem/", "explorador/data/sombreado/", "explorador/data/descripciones/", "explorador/vendor/")):
        continue
    if p.suffix.lower() in (".json", ".geojson", ".bak", ".csv", ".txt", ".pdf", ".zip"):
        if p.name not in js_html_text:
            unused_files.append((rel, p.stat().st_size))

print(f"Backup files in docs/: {len(backup_files)} ({sum(s for _,s in backup_files):,} bytes)")
for b in backup_files: print(" ", b)
print(f"Unreferenced files in docs/: {len(unused_files)} ({sum(s for _,s in unused_files):,} bytes)")
for u in unused_files: print(" ", u)

PATTERNS = {
    "pdf_ref": re.compile(r"[A-Za-z0-9_./\\\-]{1,120}\.pdf\b", re.I),
    "local_path": re.compile(r"(?:[A-Za-z]:\\|C:/Users/|/Users/|/home/|OneDrive)", re.I),
    "email": re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9.\-]{1,64}\.[A-Za-z]{2,12}"),
    "secret_hint": re.compile(r"(?:api[_-]?key|secret[_-]?key|password|passwd|Bearer\s+[A-Za-z0-9\-_.]{12,}|AIza[0-9A-Za-z\-_]{20,}|ghp_[0-9A-Za-z]{20,})", re.I),
}
hits = {k: [] for k in PATTERNS}
long_strings = []

for p in sorted((ROOT / "docs").rglob("*")):
    if not p.is_file(): continue
    rel = p.relative_to(ROOT / "docs").as_posix()
    if rel.startswith(("explorador/data/dem/", "explorador/data/sombreado/", "explorador/vendor/")):
        continue
    if p.suffix.lower() not in (".json", ".geojson", ".js", ".html", ".css", ".txt", ".md"):
        continue
    # Skip 19MB .bak from regex scan (already flagged as unused backup!) and giant coordinate-only files (celdas_geo.json, geojson > 1MB)
    if rel.endswith(".bak") or rel in ("explorador/data/celdas_geo.json", "data/ocurrencias_gps.json"):
        continue
    txt = p.read_text(encoding="utf-8", errors="ignore")
    for k, pat in PATTERNS.items():
        if k in ("pdf_ref", "email") and p.suffix.lower() == ".geojson":
            continue
        ms = list(pat.finditer(txt))
        if ms:
            samples = list(dict.fromkeys(m.group(0) for m in ms))[:10]
            hits[k].append((rel, len(ms), samples))
    if p.suffix.lower() == ".json" and not rel.startswith("explorador/data/descripciones/") and p.stat().st_size < 16_000_000:
        try:
            obj = json.loads(txt)
            stack = [(obj, "")]
            while stack and len(long_strings) < 60:
                cur, path = stack.pop()
                if isinstance(cur, str):
                    if len(cur) > 500:
                        long_strings.append((rel, path, len(cur), cur[:160]))
                elif isinstance(cur, dict):
                    for kk, vv in cur.items():
                        stack.append((vv, f"{path}.{kk}" if path else kk))
                elif isinstance(cur, list):
                    for idx, vv in enumerate(cur):
                        stack.append((vv, f"{path}[{idx}]"))
        except Exception:
            pass

for k, items in hits.items():
    print(f"\nPattern '{k}' matches across docs/ ({len(items)} files):")
    for it in items:
        print(f"  {it[0]} ({it[1]}x): {it[2]}")

print(f"\nLong strings (>500 chars) in non-descripciones JSONs: {len(long_strings)}")
for ls in long_strings[:20]:
    print(" ", ls)

(OUT / "a3_a5_a6_summary.json").write_text(
    json.dumps({"a3": a3, "a3_diffs": a3_diffs, "a5_issues": a5_issues, "all_dois": all_dois,
                "a6_backups": backup_files, "a6_unused": unused_files, "a6_hits": hits,
                "a6_long_strings": long_strings}, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
print("\nSaved a3_a5_a6_summary.json")
