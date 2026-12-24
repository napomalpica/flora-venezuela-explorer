import collections, csv, json, os
p = r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\localidades_herbarios\1_candidatas"
ej = list(csv.DictReader(open(os.path.join(p, "ejemplares.csv"), encoding="utf-8")))
ca = list(csv.DictReader(open(os.path.join(p, "candidatas.csv"), encoding="utf-8")))
es = list(csv.DictReader(open(os.path.join(p, "especies_revisadas.csv"), encoding="utf-8")))
ma = list(csv.DictReader(open(os.path.join(p, "para_abrir_a_mano.csv"), encoding="utf-8")))
reap = json.load(open(os.path.join(p, "cache", "reapertura_live.json"), encoding="utf-8"))

print("EJ:", len(ej), "nivel:", dict(collections.Counter(r["nivel"] for r in ej)))
print("leido_en:", dict(collections.Counter(r["leido_en"] for r in ej)),
      "cultivada:", dict(collections.Counter(r["cultivada"] for r in ej)),
      "confianza:", dict(collections.Counter(r["confianza"] for r in ej)))
print("inst top12:", collections.Counter(r["institucion"] for r in ej).most_common(12))
print("ES:", len(es), dict(collections.Counter(r["resultado"] for r in es)))
print("CA excl/cuest:", sum(1 for r in ca if r["excluida_por_el_catalogo"]),
      "con pub:", sum(1 for r in ca if r["publicacion_que_la_cita"]),
      "vecinas:", sum(1 for r in ca if "VE o país limítrofe" in r["nota"]))
print("MA:", len(ma))
for m in ma:
    print("  MANO:", m["gbif_id"], "|", m["especie"], "|", m["que_hay_que_mirar"])
print("REAP:", reap["summary"])
for rr in reap["results"]:
    if rr["resultado_reapertura"] != "no reabierta":
        print("  REAP OK:", rr["fila_csv"], rr["gbif_id"], rr["institucion"], rr["especie"], "->", rr["resultado_reapertura"], rr["detalle"])
weak = sorted(ej, key=lambda r: (
    0 if ("homónimo" in r["nota"] or "contradice" in r["nota"]) else 1,
    0 if r["cultivada"] == "si" else 1,
    0 if r["nivel"] == "pais" else 1,
    0 if not r["determinador"] else 1,
    0 if r["leido_en"] == "registro_gbif" else 1,
))[:10]
print("TOP 10 WEAKEST:")
for w in weak:
    print(" ", w["gbif_id"], "|", w["institucion"], "|", w["nombre_en_ejemplar"], "|", w["nivel"], "| det:", w["determinador"] or "-", "| cult:", w["cultivada"], "|", w["nota"][:85])
