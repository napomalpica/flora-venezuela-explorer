# -*- coding: utf-8 -*-
"""
verificar_lista_roja_pdf.py
===========================
Segunda lectura, INDEPENDIENTE, de la «Lista roja por categoría de riesgo» del Libro Rojo
de la Flora Venezolana, 2.ª ed. (Huérfano et al., 2020, pp. 81-127) directamente del PDF,
y comparación entrada a entrada con data-curacion/libro_rojo_2020_lista_roja.csv, que es
la transcripción que usa la web.

Lee la maquetación del libro: dos columnas por página, cada una con dos subcolumnas de
nombres; negrita 8 pt = grupo, negrita 7 pt = familia, cursiva 7 pt = nombre («*» =
endémica); la categoría la abre su encabezado («CR», «EN»…).

Además comprueba el total que el propio libro da en el texto (p. 74): 472 especies
vasculares en EX/ER, CR, EN y VU.

Uso:
  python scripts/verificar_lista_roja_pdf.py <libro_rojo_2020.pdf>
Sale con código 1 si hay diferencias.
"""
from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LISTA = ROOT / "data-curacion" / "libro_rojo_2020_lista_roja.csv"
CATEGORIAS = {"EX", "EW", "ER", "CR", "EN", "VU", "NT", "LC", "DD"}
GRUPOS = {"PTERIDÓFITOS", "GIMNOSPERMAS", "DICOTILEDÓNEAS", "MONOCOTILEDÓNEAS", "BRIÓFITOS-MUSGOS",
          "BRIÓFITOS-HEPÁTICAS", "HONGOS LIQUENIZADOS", "MACROALGAS MARINAS", "HONGOS"}
VASCULARES = {"PTERIDÓFITOS", "GIMNOSPERMAS", "DICOTILEDÓNEAS", "MONOCOTILEDÓNEAS"}
PAG_INI, PAG_FIN = 81, 127      # páginas impresas de la lista; página PDF = impresa - 1


def leer_pdf(path):
    """Entradas de la lista en orden de lectura. Un encabezado de categoría («CR  EN PELIGRO
    CRÍTICO») en la columna izquierda abre una franja a lo ancho de la página; uno en la
    columna derecha solo abre esa columna. Dentro de cada franja se lee la columna izquierda
    y luego la derecha. Los nombres partidos en dos líneas se unen dentro de su subcolumna."""
    import pymupdf
    doc = pymupdf.open(path)
    out, cat, grupo, fam = [], None, None, None
    for pag in range(PAG_INI, PAG_FIN + 1):
        page = doc[pag - 1]
        mitad = page.rect.width / 2
        lineas = []
        for b in page.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                spans = [s for s in l["spans"] if s["text"].strip()]
                if not spans:
                    continue
                t = " ".join("".join(s["text"] for s in l["spans"]).split())
                x0, y0 = l["bbox"][0], l["bbox"][1]
                if y0 < 60 or y0 > 790:           # cabecera y número de página
                    continue
                es_cat = t in CATEGORIAS and spans[0]["size"] >= 11
                lineas.append({"der": x0 >= mitad, "y": round(y0), "x": x0, "t": t, "font": spans[0]["font"],
                               "size": spans[0]["size"], "cat": es_cat})
        cortes = sorted(l["y"] for l in lineas if l["cat"] and not l["der"])
        franja = lambda y: sum(1 for c in cortes if y >= c - 2)
        lineas.sort(key=lambda l: (franja(l["y"]), l["der"], l["y"], l["x"]))
        ultimo = {}                                   # subcolumna -> última entrada (para nombres partidos)
        for l in lineas:
            t, font = l["t"], l["font"]
            if l["cat"]:
                cat = t
            elif "Bold" in font and t.upper() in GRUPOS and l["size"] >= 7.5:
                grupo = t.upper()
            elif "Bold" in font and l["size"] < 11 and re.fullmatch(r"[A-ZÁÉÍÓÚË\-]+", t):
                fam = t
            elif "Bold" not in font:
                # la segunda línea de un nombre partido puede ir en redonda («var. megaphylla*»)
                sub = (l["der"], round(l["x"] / 40))
                prev = ultimo.get(sub)
                if prev and prev["pagina"] == str(pag) and (re.match(r"^[a-zë×(]", t) or
                        re.search(r"(subsp\.|var\.?|f\.|-)$", prev["nombre_publicado"])):
                    sep = "" if prev["nombre_publicado"].endswith("-") else " "
                    prev["nombre_publicado"] += sep + t
                    prev["endemica"] = "1" if prev["nombre_publicado"].endswith("*") else "0"
                    continue
                if not ("BookI" in font or "Italic" in font):
                    continue
                e = {"grupo": grupo, "familia": fam, "nombre_publicado": t, "categoria": cat,
                     "endemica": "1" if t.endswith("*") else "0", "pagina": str(pag)}
                out.append(e)
                ultimo[sub] = e
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    pdf = leer_pdf(sys.argv[1])
    with LISTA.open(encoding="utf-8-sig", newline="") as f:
        csvl = list(csv.DictReader(f))
    # comparación sin espacios sobrantes; «oblique- rostratum» del CSV = «oblique-rostratum»
    nom = lambda n: re.sub(r"-\s+", "-", " ".join(n.split()))
    clave = lambda r: (r["grupo"], r["familia"], nom(r["nombre_publicado"]), r["categoria"], r["endemica"])
    a, b = Counter(map(clave, pdf)), Counter(map(clave, csvl))
    solo_pdf, solo_csv = a - b, b - a
    print(f"Entradas leídas del PDF: {len(pdf):,} | en el CSV: {len(csvl):,}")
    print(f"Solo en el PDF: {sum(solo_pdf.values())} | solo en el CSV: {sum(solo_csv.values())}")
    for k in sorted(solo_pdf)[:40]:
        print("  PDF ", k)
    for k in sorted(solo_csv)[:40]:
        print("  CSV ", k)
    amen = sum(1 for r in csvl if r["grupo"] in VASCULARES and r["categoria"] in {"EX", "ER", "CR", "EN", "VU"})
    print(f"Vasculares EX/ER/CR/EN/VU en el CSV: {amen} (el libro, p. 74: 472)")
    pag_dif = sum(1 for r in csvl if (clave(r) in a) and not any(
        clave(p) == clave(r) and p["pagina"] == r["pagina"] for p in pdf))
    print(f"Entradas con página distinta: {pag_dif}")
    ok = not solo_pdf and not solo_csv and amen == 472 and pag_dif == 0
    print("Coinciden exactamente." if ok else "HAY DIFERENCIAS.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
