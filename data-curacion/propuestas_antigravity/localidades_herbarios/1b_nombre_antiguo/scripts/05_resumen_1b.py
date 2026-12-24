import collections, csv, json, os
p = r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\localidades_herbarios\1b_nombre_antiguo"
ej = list(csv.DictReader(open(os.path.join(p, "ejemplares.csv"), encoding="utf-8")))
na = list(csv.DictReader(open(os.path.join(p, "nombre_antiguo.csv"), encoding="utf-8")))
es = list(csv.DictReader(open(os.path.join(p, "especies_revisadas.csv"), encoding="utf-8")))
er = list(csv.DictReader(open(os.path.join(p, "endemismo_a_revisar.csv"), encoding="utf-8")))
ma = list(csv.DictReader(open(os.path.join(p, "para_abrir_a_mano.csv"), encoding="utf-8")))
reap = json.load(open(os.path.join(p, "cache", "reapertura_live_1b.json"), encoding="utf-8"))
raw = json.load(open(os.path.join(p, "cache", "fase1b_raw.json"), encoding="utf-8"))

print("EJ:", len(ej), "nivel:", dict(collections.Counter(r["nivel"] for r in ej)))
print("leido_en:", dict(collections.Counter(r["leido_en"] for r in ej)),
      "cultivada:", dict(collections.Counter(r["cultivada"] for r in ej)),
      "confianza:", dict(collections.Counter(r["confianza"] for r in ej)))
print("inst top10:", collections.Counter(r["institucion"] for r in ej).most_common(10))
print("ES:", len(es), dict(collections.Counter(r["resultado"] for r in es)))
print("NA:", len(na), "con tipos:", sum(1 for r in na if int(r["tipos"]) > 0), "ganan estado:", sum(1 for r in na if r["estados_nuevos"]))
print("ENDEMICAS RECUPERADAS:")
for r in na:
    if r["nota"].startswith("ENDÉMICA"):
        print(" ", r["nombre_portal"], "| en ej:", r["nombre_en_ejemplar"], "| gbif:", r["especie_segun_gbif"], "| ej:", r["ejemplares"], "| tipos:", r["tipos"], "| est:", r["estados_nuevos"])
print("Homonym doubts:", len(raw["homonym_doubts"]))
print("REAP:", reap["summary"])
for rr in reap["results"]:
    if rr["resultado_reapertura"] != "no reabierta":
        print("  REAP OK:", rr["fila_csv"], rr["categoria"], rr["gbif_id"], rr["institucion"], rr["especie"], "->", rr["detalle"])
weak = sorted(ej, key=lambda r: (
    0 if ("homónimo" in r["nota"] or "extranjera" in r["nota"]) else 1,
    0 if r["cultivada"] == "si" else 1,
    0 if r["nivel"] == "pais" else 1,
    0 if not r["determinador"] else 1,
    0 if r["leido_en"] == "registro_gbif" else 1,
))[:10]
print("TOP 10 WEAKEST 1b:")
for w in weak:
    print(" ", w["gbif_id"], "|", w["institucion"], "|", w["nombre_portal"], "|", w["nivel"], "| det:", w["determinador"] or "-", "| cult:", w["cultivada"], "|", w["nota"][:80])
