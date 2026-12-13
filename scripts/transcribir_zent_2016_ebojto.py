# -*- coding: utf-8 -*-
"""
transcribir_zent_2016_ebojto.py
===============================
Transcripción de la columna «Nombre Latín» de la Tabla 1 de Zent & Zent (2016, Etnobiología 14(3): 5-38),
trepadoras (ebojto) inventariadas entre los jotï de la sierra de Maigualida (Amazonas y Bolívar), pp. 13-38
(PDF 9-34), desde la capa de texto → data-curacion/transcripciones/trepadoras_joti_zent_2016.csv.

Fila de la tabla = Familia | Localidad | Número | Nombre jotï | Nombre latín (la capa de texto da la familia
de cada fila antes de su localidad). El nombre latino, que puede ocupar varias líneas, es lo que sigue al
nombre jotï (en minúscula) hasta la familia o la localidad de la fila siguiente. La obra no explica los
códigos de localidad («zhka-», «zhci-», «zhma-», «zhmo-»): no se asigna estado por fila. Los nombres jotï
no se toman (los autores protegen los conocimientos asociados; p. 13). La familia no se guarda: en la capa
de texto queda a veces desplazada a la fila vecina (*Citrullus lanatus* junto a «Fabaceae»).
Restos de otras columnas o del pie que la capa de texto pega al nombre se cortan (RESTOS).

Uso:  python scripts/transcribir_zent_2016_ebojto.py
"""
import csv
import re
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data-fuentes/biblioteca_referencia/literatura_cientifica_ve/Zent_2016_Ebojto_Plantas_trepadoras_Joti_Guayana_venezolana.pdf"
OUT = ROOT / "data-curacion/transcripciones/trepadoras_joti_zent_2016.csv"
FAMILIA = re.compile(r"^[A-Z][a-z]+aceae$|^(Compositae|Leguminosae|Gramineae|Palmae|Guttiferae)$")
LOCALIDAD = re.compile(r"^zh[a-z\-]*")
RESTOS = re.compile(r"\s+(Tabla 2\b.*|Orchideadeae.*|Dioscoreacea.*|o ibuju.*)$|: Por su extensión.*$")
CABECERA = re.compile(r"^(Zent y Zent|Tabla 1|Localidad|Numero|Nombre|Etnobiología|\d+$)")


def limpiar(nombre):
    nombre = re.sub(r"\s+", " ", nombre.replace("- ", "-")).strip()
    nombre = RESTOS.sub("", nombre)
    if re.search(r" (sp\.|spp\.)( |$)", nombre):  # tras «sp.» la capa de texto pega el nombre jotï de la fila
        nombre = re.sub(r" (spp?\.).*$", r" \1", nombre)
    return nombre


def main():
    d = fitz.open(PDF)
    filas = []
    for pn in range(8, len(d)):
        t = d[pn].get_text()
        if "Tabla 1" not in t:
            continue
        if "Tabla 1. Nombres" in t:
            t = t[t.find("Nombre Latín"):]
        lineas = [l.strip() for l in t.split("\n") if l.strip()]
        actual = None
        for l in lineas:
            if CABECERA.match(l):
                continue
            if FAMILIA.match(l) or LOCALIDAD.match(l):
                if actual:
                    filas.append((pn + 1, limpiar(actual)))
                    actual = None
                continue
            if actual is not None:
                actual += (l if actual.endswith("-") else " " + l)
            elif re.match(r"^[A-Z][a-z]+ (sp\.?|spp\.|cf\.|aff\.|[a-z])", l):
                actual = l
        if actual:
            filas.append((pn + 1, limpiar(actual)))
    with OUT.open("w", encoding="utf-8", newline="") as f:
        f.write("# Zent & Zent 2016, Tabla 1 (PDF pp. 9-34): nombre latino de las trepadoras inventariadas entre los jotï "
                "(sierra de Maigualida, Amazonas y Bolívar). Generado por scripts/transcribir_zent_2016_ebojto.py.\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["pagina_pdf", "taxon_impreso"])
        w.writerows(filas)
    print(len(filas))


if __name__ == "__main__":
    main()
