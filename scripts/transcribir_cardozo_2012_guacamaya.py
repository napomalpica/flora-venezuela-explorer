# -*- coding: utf-8 -*-
"""
Cardozo López (2012), Ernstia 22(2): 79-99. Tabla I (PDF pp. 10-20): familia, especie y hábito de las
espermatofitas de la cumbre y laderas superiores del Pico Guacamaya (PN Henri Pittier, Aragua).
Lee la tabla por la maqueta del PDF: el nombre va en negrita cursiva en la columna central y el autor en
redonda, en la misma celda. Una celda empieza en la línea que abre con un género (negrita cursiva con
mayúscula); la familia es la de la columna izquierda a la misma altura (o la última impresa: dos filas de
Sapindaceae comparten celda). Salida: data-curacion/transcripciones/pico_guacamaya_cardozo_2012.csv
"""
import csv
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data-fuentes/biblioteca_referencia/literatura_cientifica_ve/Cardozo_2012_Pico_Guacamaya_PN_Henri_Pittier.pdf"
OUT = ROOT / "data-curacion/transcripciones/pico_guacamaya_cardozo_2012.csv"


def main():
    filas, fam = [], ""
    for np_, pag in enumerate(pymupdf.open(PDF), 1):
        if not 10 <= np_ <= 20:
            continue
        spans = [s for b in pag.get_text("dict")["blocks"] for l in b.get("lines", []) for s in l["spans"] if s["text"].strip()]
        xs = [s["bbox"][0] for s in spans if "BoldItal" in s["font"]]
        x0 = min(xs)
        fams = [(s["bbox"][1], s["text"].strip()) for s in spans
                if s["bbox"][0] < x0 - 40 and re.match(r"^([A-Z][a-z]+aceae|Leg\.)", s["text"].strip())]
        # columna de la especie: líneas que empiezan en x0 (± 3 pt), más el resto de cada línea
        lineas = {}
        for s in spans:
            lineas.setdefault(round(s["bbox"][3]), []).append(s)
        prev = None
        celdas = []
        for b in pag.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                if abs(l["bbox"][0] - x0) > 4:
                    continue
                txt = "".join(s["text"] for s in l["spans"]).strip()
                celdas.append((l["bbox"][1], txt, "BoldItal" in l["spans"][0]["font"]))
        celdas.sort()
        for y, txt, negr in celdas:
            if txt in ("Especie",) or not txt:
                continue
            if negr and re.match(r"^[A-Z][a-z]+", txt):
                cerca = [f for yf, f in fams if yf <= y + 6]
                fam = cerca[-1] if cerca else fam
                prev = [np_, txt, "Fabaceae" if fam.startswith("Leg") else fam]
                filas.append(prev)
            elif prev:
                prev[1] += " " + txt
    for f in filas:
        f[1] = re.sub(r"\s+", " ", f[1]).strip()
    with OUT.open("w", encoding="utf-8", newline="") as fh:
        fh.write("# Cardozo López 2012, Tabla I (PDF pp. 10-20). Generado por scripts/transcribir_cardozo_2012_guacamaya.py\n")
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["pagina_pdf", "taxon_impreso", "familia"])
        w.writerows(filas)
    print(len(filas), "filas;", sum(1 for f in filas if not re.search(r"\bsp\.", f[1])), "con epíteto")


if __name__ == "__main__":
    main()
