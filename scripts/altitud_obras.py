# -*- coding: utf-8 -*-
"""
altitud_obras.py
================
Rango de altitud CURADO de obras regionales cuyo artículo no da altitud (o la da mal).
Sustituye a alt_min/alt_max de data-fuentes/regionales/catalogo_obras.csv, que no se toca.

data-curacion/altitud_obras.csv
  id_obra, alt_min, alt_max, fuente, cita, pagina, filas_con_rango, nota
  filas_con_rango: «propias» = las filas de la lista con exactamente el rango de la obra son datos
  de la especie verificados en la obra (p. ej. una obra de una sola especie); vacío = son la copia
  que hacía extraer_pdf_regional.py y compilar_regionales.py las descarta.
  cita, pagina: obligatorias con fuente «articulo» o «bibliografia» (se muestran en el informe
  del analizador).
  alt_max vacío = sin techo: la fuente solo da el límite inferior (como los parameros en
  altitud_formaciones.csv); solo con «articulo» o «bibliografia».
  fuente: «articulo» (página citada en nota) | «bibliografia» (la obra no da el rango de su área:
  se toma de otra obra seria, con cita y página; p. ej. el de la formación en el Libro Rojo de
  los Ecosistemas, decisión del autor 2026-12-04) | «dem_poligono» (calculado del modelo de elevación
  sobre el polígono de la obra en zonas_regionales.geojson, sin las franjas de borde con menos
  del 2 % de su superficie: misma regla que las formaciones vegetales, BORDE_FORMACION_PCT)
  | «sin_altitud» (alt_min y alt_max vacíos: la obra no da altitud y el valor de
  catalogo_obras.csv no tiene fuente; la obra queda sin rango).
El rango de la obra es el de su área de estudio: nunca se copia a sus especies
(compilar_regionales.py; decisión del autor, 2026-12-03).

Uso:
  python scripts/altitud_obras.py --calcular <id_obra>   # imprime el rango dem_poligono
Lo leen scripts/compilar_regionales.py (rango por defecto de la obra) y, a través de él,
las fichas, el índice de obras y el analizador del explorador.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVO = ROOT / "data-curacion" / "altitud_obras.csv"
CELDAS = ROOT / "docs" / "explorador" / "data" / "celdas.json"
BORDE_PCT = 2   # = BORDE_FORMACION_PCT de docs/explorador/js/analisis.js


def cargar() -> dict:
    if not ARCHIVO.exists():
        return {}
    out = {}
    with ARCHIVO.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["fuente"] == "sin_altitud":
                if (r["alt_min"] or "").strip() or (r["alt_max"] or "").strip():
                    raise ValueError(f"altitud_obras.csv: {r['id_obra']} «sin_altitud» con alt_min/alt_max")
                out[r["id_obra"]] = {"alt_min": None, "alt_max": None, "fuente": "sin_altitud", "nota": r.get("nota", "")}
                continue
            if r["fuente"] not in ("articulo", "bibliografia", "dem_poligono"):
                raise ValueError(f"altitud_obras.csv: fuente no válida «{r['fuente']}» en {r['id_obra']}")
            a0 = int(r["alt_min"])
            a1 = int(r["alt_max"]) if (r["alt_max"] or "").strip() else None   # None = sin techo
            if a1 is None and r["fuente"] == "dem_poligono":
                raise ValueError(f"altitud_obras.csv: {r['id_obra']} «dem_poligono» sin alt_max")
            if a1 is not None and a0 > a1:
                raise ValueError(f"altitud_obras.csv: {r['id_obra']} con alt_min > alt_max")
            cita, pagina = (r.get("cita") or "").strip(), (r.get("pagina") or "").strip()
            if r["fuente"] in ("articulo", "bibliografia") and not (cita and pagina):
                raise ValueError(f"altitud_obras.csv: {r['id_obra']} con fuente «{r['fuente']}» sin cita y página")
            filas = (r.get("filas_con_rango") or "").strip()
            if filas not in ("", "propias"):
                raise ValueError(f"altitud_obras.csv: filas_con_rango no válido «{filas}» en {r['id_obra']}")
            out[r["id_obra"]] = {"alt_min": a0, "alt_max": a1, "fuente": r["fuente"],
                                 "cita": cita, "pagina": pagina, "filas_propias": filas == "propias",
                                 "nota": r.get("nota", "")}
    return out


def calcular(id_obra: str):
    """Rango del polígono de la obra según las celdas (franjas de 200 m), sin bordes < 2 %."""
    C = json.loads(CELDAS.read_text(encoding="utf-8"))
    zi = C["zonas_ids"].index(id_obra)
    Z = C["zonas"][str(zi)]
    if "celdas" not in Z:
        raise ValueError(f"{id_obra}: su zona es una localidad puntual, sin superficie")
    bandas = Counter()
    for ci, a in Z["celdas"]:
        c = C["celdas"][ci]
        bandas[(c[2], c[3])] += a
    bs = sorted(bandas.items())
    tot = sum(a for _, a in bs)
    i, j = 0, len(bs) - 1
    while i < j and bs[i][1] / tot * 100 < BORDE_PCT:
        i += 1
    while j > i and bs[j][1] / tot * 100 < BORDE_PCT:
        j -= 1
    omit = sum(a for k, (_, a) in enumerate(bs) if k < i or k > j)
    return bs[i][0][0], bs[j][0][1], tot, omit


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--calcular":
        lo, hi, tot, omit = calcular(sys.argv[2])
        print(f"{sys.argv[2]}: {lo}–{hi} m (polígono {tot / 1e6:,.0f} km²; bordes omitidos {omit / 1e6:,.0f} km², {100 * omit / tot:.1f} %)")
    else:
        sys.exit(__doc__)
