# -*- coding: utf-8 -*-
"""
extraer_cuyagua_ocr.py
======================
Lista de especies de
  Alvarado, H. & M. Ponce. 2002. Composición florística preliminar de una selva estacional de
  los alrededores de Cuyagua, Parque Nacional Henri Pittier, estado Aragua, Venezuela.
  Ernstia 12(1-2): 43-72.

El PDF es escaneado (sin capa de texto): se pasa por OCR (Tesseract, español, 300 ppp). El
artículo declara 99 especies y 37 familias de angiospermas (Compendio, p. 43), en una parcela
de 0,1 ha a 390 m s.m. Cada especie va en negrita bajo su familia, seguida de «N.V.:» (nombre
vulgar) y una descripción. Aquí se toman las líneas con forma de nombre científico dentro de
la sección florística (págs. 47-60 de la revista):
  - 92 nombres con epíteto, con su página (página de la revista = página del PDF + 42);
  - 7 determinados solo a género («Inga sp.», etc.) no se escriben: no se pueden cruzar
    con una especie. Se informan.
  - «cf.» y «aff.» se conservan en el nombre y se anotan en `notas`.
Las grafías son las del artículo (p. ej. «Malphigia», «Zyziphus», «Chioccoca»): se cotejaron
con la imagen de las páginas y no son errores del OCR; el cruce con WCVP las resuelve con nota.
Estado: AR; altitud vacía (usa la de la obra en catalogo_obras.csv).

Requiere: tesseract-ocr con el idioma «spa».
Uso:
  python scripts/extraer_cuyagua_ocr.py <articulo.pdf>
"""
from __future__ import annotations

import csv
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
SALIDA = ROOT / "data-fuentes" / "regionales" / "csv" / "cuyagua_pittier_alvarado_2017.csv"
DESFASE_PAGINA = 42            # p. 1 del PDF = p. 43 de Ernstia 12(1-2)
ESPERADAS = 99                 # Compendio del artículo
PAG_LISTA = range(5, 19)       # páginas del PDF con la lista florística

RE_FAMILIA = re.compile(r"^[A-ZÁÉÍÓÚ]{4,}(ACEAE|AE)\b")
# «sp.» primero; tras «cf.» el artículo escribe a veces el epíteto con mayúscula («Arrabidaea cf. Corallina»)
RE_NOMBRE = re.compile(r"^([A-Z][a-z]+) ((?:cf\.|aff\.) )?(sp\.|[a-z][a-z\-]+|(?<=cf\. )[A-Z][a-z\-]+)(.*)$")
NO_NOMBRE = re.compile(r"^(Hojas|Flores|Fruto|Frutos|Trepadora|Arbusto|Arbolito|Arbol|Árbol|Hierba|Estípite|Sotobosque|"
                       r"Areas|Áreas|Tallo|Tallos|Planta|Epífita|Epifita|Liana|En|Con|Látex|Inflorescencia|Bejuco|"
                       r"Selva|Hemiparásita|Machaerium acuminatum\.)\b")


def ocr(pdf: Path, carpeta: Path) -> dict[int, list[str]]:
    doc = pymupdf.open(pdf)
    out = {}
    for i in PAG_LISTA:
        png = carpeta / f"p{i:02d}.png"
        doc[i - 1].get_pixmap(dpi=300).save(png)
        subprocess.run(["tesseract", str(png), str(png.with_suffix("")), "-l", "spa", "--psm", "6"],
                       check=True, capture_output=True)
        out[i] = png.with_suffix(".txt").read_text(encoding="utf-8").splitlines()
    return out


def limpiar(linea: str) -> str:
    l = linea.strip().strip("|").strip()
    l = re.sub(r"\s*N\.V\.:.*$", "", l)          # «Amyris balsamifera L.N.V.: candil»
    l = re.sub(r"\s*[:;|]+\s*$", "", l)
    return re.sub(r"\s{2,}", " ", l)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    pdf = Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as tmp:
        paginas = ocr(pdf, Path(tmp))
    filas, solo_genero = [], []
    for pag, lineas in paginas.items():
        for bruta in lineas:
            l = limpiar(bruta)
            if not l or RE_FAMILIA.match(l) or NO_NOMBRE.match(l):
                continue
            m = RE_NOMBRE.match(l)
            if not m or len(l.split()) > 12:
                continue
            p_rev = pag + DESFASE_PAGINA
            if m.group(3) == "sp.":
                solo_genero.append(f"{m.group(1)} sp. (p. {p_rev})")
                continue
            if not re.match(r"^\s*(\(|[A-Z]|ex\b|in\b|f\.|var\.|subsp\.|$)", m.group(4)):
                continue   # frase de texto, no un nombre con autor
            notas = [f"Alvarado & Ponce 2002, p. {p_rev}"]
            if m.group(2):
                notas.append(f"identificación «{m.group(2).strip()}» en la obra")
            filas.append({"nombre_original": l, "estados": "AR", "alt_min": "", "alt_max": "", "notas": " · ".join(notas)})
    with SALIDA.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["nombre_original", "estados", "alt_min", "alt_max", "notas"])
        w.writeheader()
        w.writerows(filas)
    total = len(filas) + len(solo_genero)
    print(f"{SALIDA.relative_to(ROOT)}: {len(filas)} nombres con epíteto")
    print(f"  solo a género (no se escriben): {len(solo_genero)}: {', '.join(solo_genero)}")
    print(f"  total {total} = {ESPERADAS} declaradas en el artículo: {'OK' if total == ESPERADAS else 'NO COINCIDE: revisar'}")


if __name__ == "__main__":
    main()
