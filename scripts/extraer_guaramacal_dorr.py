# -*- coding: utf-8 -*-
"""
extraer_guaramacal_dorr.py
==========================
Lista de taxones, CON ALTITUD EN EL PARQUE, de
  Dorr, L. J. 2014. Flora of Guaramacal (Venezuela): Monocotyledons. Smithsonian
  Contributions to Botany 100: 1-289.

El libro trata 315 especies (316 taxones; resumen, p. iii). Cada taxón empieza con su nombre
en negrita cursiva (9 pt). Delante puede llevar «♦» (taxón descrito de material colectado en el
parque) o «•» (elemento introducido en la flora del parque); p. 2. «•» se anota en `notas`. Tras la descripción, el
párrafo de distribución remite a su mapa («Map N») y cierra con la altitud en el parque, p. ej.
«In the park, found on both slopes of Guaramacal; 1,900–2,900 m.».

Aquí:
  - se toma como taxón cada encabezado en negrita cursiva; si una especie solo se trata por su
    subespecie o variedad (el encabezado siguiente empieza con el mismo binomio), queda la
    subespecie/variedad (el pipeline la lleva a la especie);
  - la altitud es la primera cifra en metros tras «Map N» (o en el texto, si no hay mapa).
    Los valores entre paréntesis del libro, p. ej. «(1,600–)1,900–3,100 m», también son
    registros del parque: alt_min / alt_max son los extremos de todas las cifras.
    Son altitudes del parque, no el rango total de la especie (p. 2: «Elevations cited are for
    park records and are not to be interpreted as the total elevational range»);
  - un taxón sin altitud en el libro (registro por fotografía o avistamiento, o colecta sin
    altitud) queda con altitud vacía.
  - Sinónimos, nombres mal aplicados («auct., non») y especies solo mencionadas en el texto
    NO entran en la lista: solo los taxones que el libro trata.

Salida: data-fuentes/regionales/csv/guaramacal_monocot_dorr_2014.csv
(nombre_original, estados, alt_min, alt_max, notas), el formato que lee
scripts/compilar_regionales.py; `estados` vacío = los de la obra (TR PO); `notas` lleva la
página y la cifra tal como la imprime el libro.

Uso:
  python scripts/extraer_guaramacal_dorr.py [pdf] [--salida ruta.csv]
"""
from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data-fuentes" / "regionales" / "pdfs" / "Dorr_2014_Flora_Guaramacal_Monocotyledons.pdf"
SALIDA = ROOT / "data-fuentes" / "regionales" / "csv" / "guaramacal_monocot_dorr_2014.csv"
COLS_OUT = ["nombre_original", "estados", "alt_min", "alt_max", "notas"]

PRIMERA_PAG_PDF = 17          # p. 1 impresa (Introducción) = página 17 del PDF
DESFASE_PAG = 16              # página impresa = página del PDF − 16
TAXONES_DEL_LIBRO = 316       # resumen, p. iii

GUION = r"–−\-"   # raya, signo menos y guion (escapado: dentro de [ ] no es rango)
# cifra en metros que cierra la frase de distribución: «; 1,900–2,900 m.», «at 2,600 m.»
RANGO = re.compile(r"(?:;|\bat|\bof|\bbetween)\s*((?:ca\.\s*|~\s*)?[(\d][\d,()" + GUION + r" ]*\d\)?)\s*m\.")
INFRA = re.compile(r"^\s*(subsp|var|f)\.\s*([^\s.,;(]+)")
LIGADURAS = str.maketrans({"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl"})


def leer_encabezados(pdf: Path):
    """[(nombre, página impresa, texto hasta el siguiente encabezado)] en orden de lectura."""
    doc = pymupdf.open(pdf)
    taxones, cur = [], None
    for pn in range(PRIMERA_PAG_PDF - 1, len(doc)):
        for b in doc[pn].get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                sp = [s for s in ln["spans"] if s["text"].strip()]
                marcas = ""
                while sp and sp[0]["text"].strip() in ("♦", "•"):
                    marcas += sp[0]["text"].strip()
                    sp = sp[1:]
                if not sp:
                    continue
                f = sp[0]
                if "Bold" in f["font"] and "Italic" in f["font"] and abs(f["size"] - 9) < 0.3:
                    # el nombre son los fragmentos en negrita, con los espacios que haya entre ellos
                    # aunque vayan en otro estilo («Chusquea» + « » cursiva + «spencei»)
                    todos = ln["spans"][ln["spans"].index(f):]
                    n = 0
                    while n < len(todos) and ("Bold" in todos[n]["font"] or not todos[n]["text"].strip()):
                        n += 1
                    nombre = re.sub(r"\s+", " ", "".join(s["text"] for s in todos[:n])).strip()
                    resto = "".join(s["text"] for s in todos[n:])
                    m = INFRA.match(resto)
                    if m:   # «Anthurium eminens» + «subsp. eminens» en letra normal
                        nombre = f"{nombre} {m.group(1)}. {m.group(2)}"
                    nombre = re.sub(r"\b(subsp|var|f)\.\s*", r"\1. ", nombre)
                    nombre = re.split(r"[(,]", nombre)[0].strip().translate(LIGADURAS)   # sin autor pegado
                    if len(nombre.split()) >= 2:
                        cur = {"nombre": nombre, "pagina": pn + 1 - DESFASE_PAG, "texto": "", "introducida": "•" in marcas}
                        taxones.append(cur)
                        continue
                if cur:
                    cur["texto"] += " " + "".join(s["text"] for s in ln["spans"])
    return taxones


def altitud(texto: str):
    t = re.sub(r"(\w)- (\w)", r"\1\2", re.sub(r"\s+", " ", texto))
    i = t.find("Map ")
    m = RANGO.search(t[i:] if i >= 0 else t)
    if not m:
        return None, None, ""
    cifras = [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", m.group(1))]
    return min(cifras), max(cifras), re.sub(r"\s+", "", m.group(1)).replace("−", "–") + " m"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf", nargs="?", type=Path, default=PDF)
    ap.add_argument("--salida", type=Path, default=SALIDA)
    a = ap.parse_args()
    taxones = leer_encabezados(a.pdf)
    filas, padres = [], 0
    for k, t in enumerate(taxones):
        siguiente = taxones[k + 1]["nombre"] if k + 1 < len(taxones) else ""
        amin, amax, impreso = altitud(t["texto"])
        if amin is None and siguiente.startswith(t["nombre"] + " ") and INFRA.match(siguiente[len(t["nombre"]):]):
            padres += 1   # especie tratada por su subespecie/variedad: queda la del encabezado siguiente
            continue
        nota = f"Dorr 2014, p. {t['pagina']}" + (f"; en el parque: {impreso}" if impreso else "; el libro no da altitud")
        if t["introducida"]:
            nota += "; introducida en el parque («•», p. 2)"
        filas.append({"nombre_original": t["nombre"], "estados": "", "alt_min": amin if amin is not None else "",
                      "alt_max": amax if amax is not None else "", "notas": nota})
    if len(filas) != TAXONES_DEL_LIBRO:
        raise SystemExit(f"Se leyeron {len(filas)} taxones y el libro trata {TAXONES_DEL_LIBRO} (resumen, p. iii): revisar")
    with a.salida.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS_OUT, lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    sin = [f["nombre_original"] for f in filas if f["alt_min"] == ""]
    print(f"Taxones: {len(filas)} (especies tratadas por su subespecie/variedad: {padres})")
    print(f"Con altitud en el parque: {len(filas) - len(sin)}; sin altitud en el libro: {len(sin)} {sin}")
    print(f"Escrito {a.salida}")


if __name__ == "__main__":
    main()
