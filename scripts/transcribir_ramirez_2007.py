# -*- coding: utf-8 -*-
"""
transcribir_ramirez_2007.py
===========================
Transcripción de la Tabla A1 (Appendix 1) de Ramírez, Dezzeo & Chacón (2007, Flora 202(4): 316-327):
familia, especie, forma de vida y abundancia en cinco sabanas abiertas del norte de la Gran Sabana,
alrededor de la Estación Científica de Parupa (pp. 323-326, PDF 8-11), desde la capa de texto del PDF →
data-curacion/transcripciones/sabanas_parupa_ramirez_2007.csv (lee lista_desde_transcripcion.py).

Fila de especie = línea que empieza por «Género epíteto»; el autor que sigue en otra línea no se toma.
La familia es la del encabezado en mayúsculas de la tabla (sin «(Fern)»). Control: 106 especies
(p. 319: «The number of species recorded in all studied savannas was 106»); el script se detiene si
no cuadra.

Uso:  python scripts/transcribir_ramirez_2007.py
"""
import csv
import re
import sys
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data-fuentes/biblioteca_referencia/protologos/10.1016@j.flora.2006.07.005.pdf"
OUT = ROOT / "data-curacion/transcripciones/sabanas_parupa_ramirez_2007.csv"
TOTAL = 106


def main():
    d = fitz.open(PDF)
    filas, familia = [], ""
    for pn in range(7, 11):
        t = d[pn].get_text().replace("ﬂ", "fl").replace("ﬁ", "fi")
        if pn == 7:
            t = t[t.find("Species\n"):]
        if pn == 10:  # p. 326: la bibliografía va antes de la tabla y la tabla acaba en la leyenda de las formas de vida
            t = t[t.find("Table A1. (continued )"):t.find("AH: annual herb")]
        for l in (l.strip() for l in t.split("\n")):
            mf = re.match(r"^([A-Z]{4,}(?:ACEAE|AE))(?: \(Fern\))?$", l)
            if mf:
                familia = mf.group(1).capitalize()
                continue
            if re.match(r"^[A-Z][a-z]+ ((cf\. |aff\. )?[a-z][a-z\-]+(\s|$)|sp\.$)", l) and not l.startswith(("Table", "Species")):
                filas.append((pn + 1, l, familia))
    if len(filas) != TOTAL:
        sys.exit(f"{len(filas)} filas; la obra declara {TOTAL}")
    with OUT.open("w", encoding="utf-8", newline="") as f:
        f.write("# Ramírez, Dezzeo & Chacón 2007, Tabla A1 (PDF pp. 8-11, impresas 323-326): 106 especies de cinco sabanas "
                "abiertas alrededor de la Estación Científica de Parupa, Gran Sabana (Bolívar). Generado por "
                "scripts/transcribir_ramirez_2007.py.\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["pagina_pdf", "taxon_impreso", "familia"])
        w.writerows(filas)
    print(len(filas))


if __name__ == "__main__":
    main()
