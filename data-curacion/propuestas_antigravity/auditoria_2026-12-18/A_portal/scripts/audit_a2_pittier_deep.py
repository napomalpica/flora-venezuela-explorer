import csv
import json
import re
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"

pittier_rows = list(csv.DictReader(open(ROOT / "data-curacion" / "pittier_1926_nombres.csv", encoding="utf-8")))
nc_json = json.load(open(ROOT / "docs" / "explorador" / "data" / "nombres_comunes.json", encoding="utf-8"))
flora = json.load(open(ROOT / "docs" / "data" / "flora.json", encoding="utf-8"))
id2sp = {str(s[0]): s[3] for s in flora["species"]}

# Inspect structure of nombres_comunes.json
print("nombres_comunes.json keys:", list(nc_json.keys()))
by_sp = nc_json["species"]
print("Total species in nombres_comunes.json:", len(by_sp))

# Analyze all Pittier entries published in nombres_comunes.json
pittier_pub_entries = []
long_strings = []
hyph_strings = []
ocr_garbage = []
re_ocr = re.compile(r"([a-z]ii[a-z]|[\{\}\[\]\|]|1[a-z]{2,}|[a-z]1[a-z]|ü[m\.]|\bII\.\s*&\s*B\.|flde\b|lista especie|v\.:)", re.I)

for sp_id, entries in by_sp.items():
    for ent in entries:
        obra, pag, nom_imp, nombres = ent[0], ent[1], ent[2], ent[3]
        if obra != "pittier_1926":
            continue
        pittier_pub_entries.append((sp_id, id2sp.get(sp_id, "?"), pag, nom_imp, nombres))
        for n in nombres:
            if len(n) > 80 or ". " in n:
                long_strings.append((sp_id, id2sp.get(sp_id, "?"), pag, n))
            if "- " in n:
                hyph_strings.append((sp_id, id2sp.get(sp_id, "?"), pag, n))
            if re_ocr.search(n):
                ocr_garbage.append((sp_id, id2sp.get(sp_id, "?"), pag, n))

print(f"\n=== PITTIER EN nombres_comunes.json (PUBLICADO EN LA WEB) ===")
print(f"Total filas pittier_1926 publicadas: {len(pittier_pub_entries)}")
print(f"Cadenas >80 chars o con '. ' (descripciones/párrafos filtrados): {len(long_strings)}")
for x in long_strings[:20]:
    print("  LONG:", x)
print(f"\nCadenas con guion de salto de línea '- ' publicadas: {len(hyph_strings)}")
for x in hyph_strings[:20]:
    print("  HYPH:", x)
print(f"\nCadenas con artefactos OCR evidentes publicadas: {len(ocr_garbage)}")
for x in ocr_garbage[:25]:
    print("  OCR:", x)

# Also check pittier_1926_nombres.csv directly
csv_long = [(i+2, r["pagina"], r["nombre_comun"], r["sinonimos"][:120], r["decision"], r["nombre_wcvp"])
            for i, r in enumerate(pittier_rows)
            if len(r["sinonimos"]) > 160 or re.search(r"\.\s+(Las|Los|El|La|Esta|Este|Arbol|Árbol|Arbusto|Planta|Bejuco|lista|Ob-)", r["sinonimos"])]
csv_hyph = [(i+2, r["pagina"], r["nombre_comun"], r["sinonimos"]) for i, r in enumerate(pittier_rows) if "- " in (r["nombre_comun"] + " " + r["sinonimos"])]
csv_sin_cruce = [(i+2, r["pagina"], r["nombre_comun"], r["taxon_impreso"], r["binomio"], r["decision"]) for i, r in enumerate(pittier_rows) if r["metodo"] == "sin_cruce"]
csv_empty_dec = sum(1 for r in pittier_rows if r["decision"] == "")
csv_by_dec = {}
for r in pittier_rows:
    k = (r["metodo"], r["decision"])
    csv_by_dec[k] = csv_by_dec.get(k, 0) + 1

print(f"\n=== PITTIER CSV (792 filas) ===")
print("Resumen metodo/decision:", csv_by_dec)
print(f"Filas CSV con texto descriptivo en sinonimos: {len(csv_long)}")
for x in csv_long[:20]:
    print("  CSV_LONG:", x)
print(f"Filas CSV con '- ' (salto de línea sin unir): {len(csv_hyph)}")
print(f"Filas CSV sin_cruce: {len(csv_sin_cruce)}")
for x in csv_sin_cruce[:25]:
    print("  SIN_CRUCE:", x)

# Also check NON-Pittier entries in nombres_comunes.json for long/hyph/ocr issues
other_issues = []
for sp_id, entries in by_sp.items():
    for ent in entries:
        obra, pag, nom_imp, nombres = ent[0], ent[1], ent[2], ent[3]
        if obra == "pittier_1926":
            continue
        for n in nombres:
            if len(n) > 70 or "- " in n or re_ocr.search(n):
                other_issues.append((obra, sp_id, id2sp.get(sp_id, "?"), pag, n))
print(f"\n=== OTRAS OBRAS en nombres_comunes.json con posibles artefactos: {len(other_issues)} ===")
for x in other_issues[:20]:
    print("  OTHER:", x)

summary = {
    "pittier_csv_rows": len(pittier_rows),
    "pittier_pub_rows": len(pittier_pub_entries),
    "pub_long_desc_count": len(long_strings),
    "pub_long_desc": long_strings,
    "pub_hyph_count": len(hyph_strings),
    "pub_hyph": hyph_strings,
    "pub_ocr_count": len(ocr_garbage),
    "pub_ocr": ocr_garbage,
    "csv_long_count": len(csv_long),
    "csv_long": csv_long,
    "csv_hyph_count": len(csv_hyph),
    "csv_sin_cruce_count": len(csv_sin_cruce),
    "csv_sin_cruce": csv_sin_cruce,
    "other_obras_issues": other_issues,
}
with open(OUT / "a2_pittier_deep.json", "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)
print("\nSaved a2_pittier_deep.json")
