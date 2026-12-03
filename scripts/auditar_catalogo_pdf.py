# -*- coding: utf-8 -*-
"""
Auditoría de la distribución estatal del Nuevo Catálogo (Hokche, Berry & Huber, 2008)
=====================================================================================
Compara los estados que la base del proyecto atribuye a cada nombre del Catálogo
(data-curacion/auditoria_taxonomia.csv, filas "Nuevo Catálogo (2008)", que provienen del
Excel base) con los estados impresos en el PDF del Catálogo.

NO corrige nada: escribe data-curacion/auditoria_catalogo_pdf.csv para revisión humana.

Uso:
  python scripts/auditar_catalogo_pdf.py <catalogo.pdf | catalogo.txt>
  (con .pdf hace falta pymupdf: pip install pymupdf)

Tipos de hallazgo (columna `tipo`):
  desfase_fila            La base tiene EXACTAMENTE los estados de la entrada siguiente del
                          PDF (otra especie) y añade estados que el Catálogo no da a esta.
                          Confianza alta.
  dudoso_sin_marca        El Catálogo marca uno o más estados con "?" (registro dudoso) y la
                          base los trata como presencia firme. Confianza alta.
  sustitucion_1x1         La base difiere del PDF en un único estado cambiado por otro
                          (p. ej. DE↔DA). Confianza media: revisar en el PDF.
  catalogo_DE_altitud     El PROPIO Catálogo cita DE (Dependencias Federales) para una especie
                          cuya altitud mínima en el Catálogo supera la cota máxima del DEM del
                          proyecto en las islas. Posible error de la fuente; no es de la base.

Limitaciones: el texto del PDF a dos columnas puede desordenar entradas en los saltos de
página; por eso solo se listan patrones con criterio estricto. Las diferencias por
agregación de variedades/subespecies a nivel de especie NO se reportan (son legítimas).
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from _parse_catalogo_pdf import parse  # noqa: E402

CUR = ROOT / "data-curacion"
OUT = CUR / "auditoria_catalogo_pdf.csv"


def texto_catalogo(ruta: Path) -> Path:
    if ruta.suffix.lower() != ".pdf":
        return ruta
    import fitz  # pymupdf
    tmp = ruta.with_suffix(".txt")
    with fitz.open(ruta) as doc, tmp.open("w", encoding="utf-8") as f:
        for page in doc:
            f.write(page.get_text())
    return tmp


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    pdf = parse(str(texto_catalogo(Path(sys.argv[1]))))
    by_ord = {v["orden"]: (k, v) for k, v in pdf.items()}
    union = defaultdict(set)  # especie + infraespecíficos del PDF
    for k, v in pdf.items():
        union[" ".join(k.split()[:2])] |= set(v["estados"]) | set(v["dudosos"])

    filas = []
    vistos = set()
    with (CUR / "auditoria_taxonomia.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if not r["fuentes"].startswith("Nuevo Cat") or r["nombre_excel"] in vistos:
                continue
            vistos.add(r["nombre_excel"])
            n, p = r["nombre_excel"], pdf.get(r["nombre_excel"])
            a = set(r["estados"].split())
            if not p or not a:
                continue
            b, d = set(p["estados"]), set(p["dudosos"])
            base = dict(nombre_catalogo=n, nombre_aceptado_powo=r["nombre_aceptado_powo"],
                        powo_id=r["powo_id"], estados_base=" ".join(sorted(a)),
                        estados_catalogo_pdf=" ".join(sorted(b)), dudosos_pdf=" ".join(sorted(d)),
                        pagina_pdf=p["pagina"], texto_catalogo=p["texto"])
            if a == b:
                continue
            if d and a == b | d:
                filas.append({**base, "tipo": "dudoso_sin_marca", "confianza": "alta",
                              "detalle": f"El Catálogo marca con '?': {' '.join(sorted(d))}"})
                continue
            if len(n.split()) == 2 and a == union[n]:
                continue  # agregación legítima de infraespecíficos
            nxt = by_ord.get(p["orden"] + 1)
            misma_especie = nxt and (nxt[0].split()[:2] == n.split()[:2]
                                     or nxt[0].split()[1:2] == n.split()[1:2])  # p. ej. errata "Notopluera"
            if (nxt and not misma_especie and a == set(nxt[1]["estados"])
                    and not a <= (b | d)):
                filas.append({**base, "tipo": "desfase_fila", "confianza": "alta",
                              "detalle": f"La base reproduce los estados de la entrada siguiente: {nxt[0]}"})
                continue
            sobra, falta = a - b - d, b - a
            if len(sobra) == 1 and len(falta) == 1:
                filas.append({**base, "tipo": "sustitucion_1x1", "confianza": "media",
                              "detalle": f"PDF {next(iter(falta))} -> base {next(iter(sobra))}"})

    # Inconsistencia interna del Catálogo: DE a altitudes imposibles para las islas
    gj = json.loads((ROOT / "data-fuentes" / "gis" / "Altura_UP_estados.geojson").read_text(encoding="utf-8"))
    has_zero = any(ft["properties"].get("DN") == 0 for ft in gj["features"])
    dn_de = [ft["properties"]["DN"] for ft in gj["features"]
             if "Dependencias" in (ft["properties"].get("name") or "")]
    techo = (max(dn_de) + 200) if has_zero else max(dn_de)
    ev = json.loads((ROOT / "docs" / "explorador" / "data" / "evidencia.json").read_text(encoding="utf-8"))["species"]
    flora = {s[0]: s for s in json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))["species"]}
    for sid, e in ev.items():
        alt = e.get("catAlt")
        if "DE" in e.get("cat", []) and alt and alt[0] > techo:
            s = flora[int(sid)]
            p = pdf.get(s[3]) or {}
            filas.append(dict(tipo="catalogo_DE_altitud", confianza="revisar fuente",
                              nombre_catalogo=s[3] if p else "", nombre_aceptado_powo=s[3], powo_id=s[19],
                              estados_base=" ".join(e["cat"]),
                              estados_catalogo_pdf=" ".join(p.get("estados", [])),
                              dudosos_pdf=" ".join(p.get("dudosos", [])),
                              pagina_pdf=p.get("pagina", ""), texto_catalogo=p.get("texto", ""),
                              detalle=f"Catálogo: {alt[0]}–{alt[1]} m; techo DEM de DE en el proyecto: {techo} m"))

    cols = ["tipo", "confianza", "nombre_catalogo", "nombre_aceptado_powo", "powo_id",
            "estados_base", "estados_catalogo_pdf", "dudosos_pdf", "pagina_pdf", "detalle",
            "texto_catalogo"]
    orden = {"desfase_fila": 0, "dudoso_sin_marca": 1, "sustitucion_1x1": 2, "catalogo_DE_altitud": 3}
    filas.sort(key=lambda x: (orden[x["tipo"]], x["nombre_catalogo"] or x["nombre_aceptado_powo"]))
    with OUT.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(filas)
    resumen = defaultdict(int)
    for x in filas:
        resumen[x["tipo"]] += 1
    print(f"Entradas del PDF con estados: {len(pdf):,}")
    print("Hallazgos:", dict(resumen))
    print(f"-> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
