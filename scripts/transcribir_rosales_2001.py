# -*- coding: utf-8 -*-
"""
transcribir_rosales_2001.py
===========================
Transcripción de la Tabla 2 de Rosales et al. (2001, Pl. Ecol. 152: 101-118), densidades de las
especies de los bosques ribereños del bajo Caura (pp. 109-111, PDF 9-11), desde la capa de texto del
PDF → data-curacion/transcripciones/bajo_caura_rosales_2001.csv (lee lista_desde_transcripcion.py).
La tabla recoge las 90 especies con al menos 10 individuos en las 51 parcelas (p. 106); se toma la
columna de especies (nombre en una línea, autor a veces en la siguiente) y no las densidades ni los
signos de la regresión; las filas que son solo una familia («Burseraceae») no se toman. Las marcas
«∗» (várzea) y «∗∗» (igapó) de la obra van en la nota.

Uso:  python scripts/transcribir_rosales_2001.py
"""
import csv
import re
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data-fuentes/biblioteca_referencia/protologos/rosales2001.pdf"
OUT = ROOT / "data-curacion/transcripciones/bajo_caura_rosales_2001.csv"


def main():
    d = fitz.open(PDF)
    filas = []
    for pn in range(8, 11):
        for l in (l.strip() for l in d[pn].get_text().split("\n")):
            l = l.replace("ﬂ", "fl").replace("ﬁ", "fi")
            m = re.match(r"^(∗{0,2})\s*([A-Z][a-z]+ (?:cf\. |aff\. )?[a-z][a-z\-]+.*)$", l)
            if not m or re.match(r"^(Table|Species|Above|Below|Signi|Densities|Endl\.|ssp\.)", l):
                continue
            marca = {"∗": "especie de várzea según la obra (Tabla 2, «∗»)",
                     "∗∗": "especie de igapó según la obra (Tabla 2, «∗∗»)"}.get(m.group(1), "")
            filas.append((pn + 1, m.group(2), marca))
    with OUT.open("w", encoding="utf-8", newline="") as f:
        f.write("# Rosales, Petts & Knab-Vispo 2001, Tabla 2 (PDF pp. 9-11, impresas 109-111): 90 especies con al menos "
                "10 individuos en las 51 parcelas de 0,1 ha del bajo Caura (p. 106). Generado por "
                "scripts/transcribir_rosales_2001.py.\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["pagina_pdf", "taxon_impreso", "nota"])
        w.writerows(filas)
    print(len(filas))


if __name__ == "__main__":
    main()
