import csv
import io
import json
import zipfile
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "tipos_nivel2"
(OUT / "scripts").mkdir(parents=True, exist_ok=True)
(OUT / "pdfs_abiertos").mkdir(parents=True, exist_ok=True)

# 1. Inspect Fase C propuestas.csv for the 17 type specimens
fc_path = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "C_herbarios_identificaciones" / "propuestas.csv"
fc_rows = list(csv.DictReader(open(fc_path, encoding="utf-8-sig")))
print(f"Loaded {len(fc_rows)} rows from Fase C propuestas.csv")
print("Cols:", list(fc_rows[0].keys()))

# Find all rows mentioning tipo / TYPE / HOLOTYPE / ISOTYPE / SYNTYPE / PARATYPE / LECTOTYPE
tipos = []
for r in fc_rows:
    txt = " ".join(str(v or "") for v in r.values()).lower()
    if any(k in txt for k in ["holotype", "isotype", "syntype", "paratype", "lectotype", "neotype", "ejemplar tipo", "tipo ", "type"]):
        # Exclude false positives like "phenotype"
        if "tipo" in txt or "type" in txt:
            tipos.append(r)

print(f"Found {len(tipos)} rows mentioning type/tipo in Fase C:")
for i, r in enumerate(tipos, 1):
    print(f"  {i:2d}. {r['especie']:32s} | powo={r['powo_id']:12s} | gbif={r['gbif_id']:12s} | {r['institucion']:6s} | hallazgo={r['hallazgo']} | prueba={r['prueba'][:110]}")

# Also check Fase C INFORME.md to make sure we got the exact 17!
fc_inf = (ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "C_herbarios_identificaciones" / "INFORME.md").read_text(encoding="utf-8")
print("\n=== FASE C INFORME MENTIONS OF TIPO/17 ===")
for line in fc_inf.splitlines():
    if "tipo" in line.lower() or "17" in line:
        print(" ", line)

# 2. Look up all these species & their powo_ids in data-wcvp/wcvp (3).zip
need_powo = {r["powo_id"].strip() for r in tipos if r.get("powo_id")}
need_names = {r["especie"].strip() for r in tipos if r.get("especie")}
wcvp_info = {}
with zipfile.ZipFile(ROOT / "data-wcvp/wcvp (3).zip") as zf:
    by_id = {}
    with zf.open("wcvp_names.csv") as f:
        for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"), delimiter="|"):
            if row["powo_id"] in need_powo or row["taxon_name"] in need_names:
                wcvp_info.setdefault(row["taxon_name"], []).append(row)
            if row["powo_id"] in need_powo:
                by_id[row["plant_name_id"]] = row

# Also check if any are already in protologos_ubicacion.csv or respaldo.json
respaldo = json.loads((ROOT / "docs/explorador/data/respaldo.json").read_text(encoding="utf-8"))
flora = json.loads((ROOT / "docs/data/flora.json").read_text(encoding="utf-8"))
id_by_powo = {s[19]: (s[0], s[3], s[25]) for s in flora["species"]}
resp_sp = respaldo.get("species", {})

out_list = []
print("\n=== WCVP PROTOLOGUE DETAILS FOR FASE C TYPES ===")
for r in tipos:
    sp = r["especie"].strip()
    pid = r["powo_id"].strip()
    fl = id_by_powo.get(pid)
    fl_id = str(fl[0]) if fl else ""
    lvl = resp_sp.get(fl_id, {}).get("n", 1) if isinstance(resp_sp.get(fl_id), dict) else resp_sp.get(fl_id, 1)
    # Find matching WCVP row by powo_id
    wrows = [x for x in wcvp_info.get(sp, []) if x["powo_id"] == pid]
    wr = wrows[0] if wrows else (wcvp_info.get(sp, [{}])[0])
    pub = f"{wr.get('place_of_publication','')} {wr.get('volume_and_page','')} {wr.get('first_published','')}".strip()
    item = {
        "especie": sp, "powo_id": pid, "portal_id": fl_id, "nivel_respaldo": lvl,
        "gbif_id": r["gbif_id"], "institucion": r["institucion"], "catalogo": r["catalogo"],
        "url_museo": r["url_museo"], "prueba_faseC": r["prueba"],
        "wcvp_status": wr.get("taxon_status", ""),
        "wcvp_authors": wr.get("taxon_authors", ""),
        "wcvp_family": wr.get("family", ""),
        "wcvp_publication": wr.get("place_of_publication", ""),
        "wcvp_vol_page": wr.get("volume_and_page", ""),
        "wcvp_year": wr.get("first_published", ""),
        "wcvp_geog": wr.get("geographic_area", ""),
    }
    out_list.append(item)
    print(f"  {sp:30s} | lvl={lvl} | {wr.get('taxon_status')} | {wr.get('taxon_authors')} | {pub}")

(OUT / "tipos_17_wcvp.json").write_text(json.dumps(out_list, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\nSaved tipos_17_wcvp.json ({len(out_list)} entries)")
