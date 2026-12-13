# -*- coding: utf-8 -*-
"""
transcribir_coomes_1996.py
==========================
Transcripción de las Tablas 6 (árboles y arbustos de la caatinga alta y de la baja) y 7 (hierbas,
trepadoras y epífitas) de Coomes & Grubb (1996, Vegetatio 122(2): 167-191), caatinga amazónica de La
Esmeralda (pp. 179-182, PDF 13-16), desde la capa de texto del escaneo → data-curacion/transcripciones/
caatinga_la_esmeralda_coomes_1996.csv (lee lista_desde_transcripcion.py).

Fila de la tabla = «Nombre Autor (Familia)»; se toma el nombre sin la familia. La capa de texto del
escaneo lee mal algunos caracteres («amazon±ca», «tr!fbliolata», «ScheJflerajapurensis»): cada lectura
corregida está en OCR, vista en la imagen de la página, y queda anotada. La sección (caatinga alta,
caatinga baja; y en la Tabla 7, «*» = también en la baja) va en la nota.

Uso:  python scripts/transcribir_coomes_1996.py
"""
import csv
import re
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data-fuentes/biblioteca_referencia/protologos/coomes1996.pdf"
OUT = ROOT / "data-curacion/transcripciones/caatinga_la_esmeralda_coomes_1996.csv"
OCR = {"amazon±ca": "amazonica", "tr!fbliolata": "trifoliolata", "angust!folium": "angustifolium",
       "cusp±data": "cuspidata", "ScheJflerajapurensis": "Schefflera japurensis", "aracouehini": "aracouchini",
       "Muelt.": "Muell.", "Psyehotria": "Psychotria", "PleurothaIlis": "Pleurothallis", "Rnbiaceae": "Rubiaceae",
       "Legnminosae": "Leguminosae", "sp,": "sp."}
SECCION = {"(a) TALL CAATINGA": "caatinga alta (Tabla 6a)", "(b) SHORT CAATINGA SPECIALISTS": "solo en la caatinga baja (Tabla 6b)"}


def main():
    d = fitz.open(PDF)
    filas, sec = [], ""
    for pn in (12, 13, 15):
        L = [l.strip() for l in d[pn].get_text().split("\n") if l.strip()]
        if pn == 15:
            sec = "Tabla 7"
        for l in L:
            if l in SECCION:
                sec = SECCION[l]
                continue
            if l.startswith("Short caatinga only") and pn == 15:
                continue
            notas = []
            for a, b in OCR.items():
                if a in l:
                    l = l.replace(a, b)
                    if a not in ("Rnbiaceae", "Legnminosae", "sp,"):
                        notas.append(f"capa de texto del escaneo «{a}», leído «{b}» en la imagen")
            if not re.match(r"^([A-Z][a-zA-Z]+|[A-Z]\.) (sp[.,]|spp\.|cf\.|aff\.|[a-zA-Z\-]{3,})", l) or re.match(
                    r"^(Table|Basal|Height|Fruit|Leaf|Emergent|Trees|Shrubs|Column|Period|Absent|Herbs|Climbers|Epiphytes|"
                    r"Treelets|Unknown|Undetermined|Unidentified|Tall caatinga|Short caatinga|Cumulative|Fern sp)", l):
                continue
            tambien = l.endswith("*")
            nombre = re.sub(r"\s*\([A-Z][a-z]+(aceae|ae)\??(-[A-Za-z]*)?\)?\*?$|\s*\(Leguminosae-\s*$|\s*\(Legumninosae-\s*$", "", l.rstrip("*")).strip()
            nombre = re.sub(r"^(\S+) sp\. aff\. ", r"\1 aff. ", nombre)
            if sec == "Tabla 7":
                notas.insert(0, "hierba, trepadora o epífita de la caatinga alta" + (" y de la baja" if tambien else "") + " (Tabla 7)")
            else:
                notas.insert(0, sec)
            filas.append((pn + 1, nombre, "; ".join(notas)))
    with OUT.open("w", encoding="utf-8", newline="") as f:
        f.write("# Coomes & Grubb 1996, Tablas 6 y 7 (PDF pp. 13-16, impresas 179-182): árboles, arbustos, hierbas, trepadoras y "
                "epífitas de la caatinga alta y baja de La Esmeralda (Amazonas). Generado por scripts/transcribir_coomes_1996.py.\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["pagina_pdf", "taxon_impreso", "nota"])
        w.writerows(filas)
    print(len(filas))


if __name__ == "__main__":
    main()
