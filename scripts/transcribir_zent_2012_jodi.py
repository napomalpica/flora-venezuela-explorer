# -*- coding: utf-8 -*-
"""
transcribir_zent_2012_jodi.py
=============================
Transcripción de la columna «Latin name» de la Tabla 4 de Zent & Zent (2012, Bol. Mus. Para. Emílio Goeldi,
Cienc. Hum. 7(2): 293-338), inventario de las plantas que cultivan los jodï (pp. 313-315, PDF 21-23), desde
la capa de texto → data-curacion/transcripciones/cultivos_jodi_zent_2012.csv (lee lista_desde_transcripcion.py).

Fila = Familia | Latin name | Jo name | Common name | Use category | Native. El nombre latino (una o dos
líneas) es lo que sigue a la familia hasta el nombre jodï (en minúscula). «?» = sin nombre latino. Toda
fila es una planta cultivada según la obra; la columna «Native» («+» la consideran nativa o ancestral los
propios jodï, «-» introducida en tiempos históricos) va en la nota.

Uso:  python scripts/transcribir_zent_2012_jodi.py
"""
import csv
import re
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data-fuentes/biblioteca_referencia/literatura_cientifica_ve/Zent_2012_Jodi_horticultural_belief_knowledge_practice_Amazonas_Bolivar.pdf"
OUT = ROOT / "data-curacion/transcripciones/cultivos_jodi_zent_2012.csv"
FAMILIA = re.compile(r"^[A-Z][a-z]+(aceae|ae)$")


def main():
    d = fitz.open(PDF)
    filas = []
    for pn in range(19, 23):
        t = d[pn].get_text()
        t = t[t.find("Native\n") + 7:]
        L = [l.strip() for l in t.split("\n") if l.strip()]
        i = 0
        while i < len(L):
            if FAMILIA.match(L[i]) and i + 1 < len(L):
                nombre, j = [], i + 1
                while j < len(L) and not FAMILIA.match(L[j]) and (
                        re.match(r"^[A-Z(&]|^ex |^var\.|^subsp\.", L[j])
                        or (len(nombre) == 1 and " " not in nombre[0])):  # género solo en la 1.ª línea, epíteto en la 2.ª
                    nombre.append(L[j]); j += 1
                    if len(nombre) == 2:
                        break
                nombre = " ".join(nombre)
                nativa = next((x for x in L[j:j + 6] if x in ("+", "-")), "")
                if re.match(r"^[A-Z][a-z]+ ", nombre):
                    nota = "cultivada según la obra (Tabla 4)" + {
                        "+": "; los jodï la consideran nativa o ancestral («+»)",
                        "-": "; los jodï la consideran introducida en tiempos históricos («-»)"}.get(nativa, "")
                    filas.append((pn + 1, nombre, L[i], nota))
                i = j
            else:
                i += 1
    with OUT.open("w", encoding="utf-8", newline="") as f:
        f.write("# Zent & Zent 2012, Tabla 4 (PDF pp. 21-23, impresas 313-315): plantas cultivadas por los jodï (Amazonas y "
                "Bolívar). Generado por scripts/transcribir_zent_2012_jodi.py.\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["pagina_pdf", "taxon_impreso", "familia", "nota"])
        w.writerows(filas)
    print(len(filas))


if __name__ == "__main__":
    main()
