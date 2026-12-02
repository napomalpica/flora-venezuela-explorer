# -*- coding: utf-8 -*-
"""
extraer_anexos_bolivar.py
=========================
Lista de especies del anexo de dos obras regionales de Bolívar (PDF con capa de texto), con
controles de recuento contra lo que declara cada artículo:

  gran_sabana_ramirez_2012
    Ramírez, N., O. Hokche & H. Briceño. 2012. Florística y grupos funcionales de plantas en
    comunidades herbáceo-arbustivas del sector Gran Sabana, estado Bolívar, Venezuela.
    Acta Bot. Venez. 35(2): 247-302.
    Anexo 1 (pp. 282-302 de la revista; tabla girada). El género se abrevia («M. gracilis») y
    se reconstruye con el último género escrito completo. Control: 356 especies y, por
    familia, Melastomataceae 30, Asteraceae 28, Poaceae 28, Cyperaceae 26, Orchidaceae 21
    (Resultados, p. 256).

  rio_san_jose_imataca_diaz_2010
    Díaz, W. A., J. Rueda, O. Acosta, O. Martínez & H. Castellanos. 2010. Composición
    florística del bosque ribereño del río San José, Reserva Forestal de Imataca, estado
    Bolívar, Venezuela. Acta Bot. Venez. 33(1): 1-21.
    Anexo 1 (pp. 16-21). En la capa de texto el género sale a veces en minúscula
    («attalea maripa»): se pone la inicial en mayúscula. Control: 45 familias. El texto del
    artículo dice 77 especies y 73 géneros (p. 5), pero el anexo tiene 76 filas y 71 géneros
    (cotejado con la imagen de cada página): se usa el anexo y la diferencia se informa.

Las determinaciones solo a género («sp.») se escriben (son parte de la obra) pero el cruce con
WCVP no las une a ninguna especie. Estado: BO; altitud vacía (usa la de la obra en
catalogo_obras.csv). Salida: data-fuentes/regionales/csv/<id_obra>.csv.

Uso:
  python scripts/extraer_anexos_bolivar.py gran_sabana_ramirez_2012 <pdf>
  python scripts/extraer_anexos_bolivar.py rio_san_jose_imataca_diaz_2010 <pdf>
"""
from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
CSV_DIR = ROOT / "data-fuentes" / "regionales" / "csv"
RE_FAM = re.compile(r"^[A-Z][a-z]+aceae$")


def gran_sabana(doc):
    """Anexo 1, págs. 37-57 del PDF (= 282-302 de la revista)."""
    cab = {"Anexo", "Familia", "Especie", "Comunidades", "Forma", "Tipo", "Ramírez", "Florística", "Endemismo", "Sustrato"}
    ent = re.compile(r"^([A-Z][a-z]{2,}|[A-Z]\.)\s+(.+)$")
    fam = gen = None
    out = []
    for i in range(36, 57):
        for l in doc[i].get_text().splitlines():
            l = l.strip()
            if RE_FAM.match(l):
                fam = l
                continue
            m = ent.match(l)
            if not m or fam is None or m.group(1) in cab:
                continue
            resto = m.group(2)
            if not re.match(r"^(\(|sp\b|aff\.|cf\.|×|[a-z])", resto):
                continue                         # forma de vida, sustrato, «Íd.», etc.
            g = m.group(1)
            if g.endswith("."):
                if not gen or gen[0] != g[0]:
                    raise ValueError(f"p. {i + 1}: abreviatura «{l}» sin género previo que empiece por {g[0]}")
                g = gen
            else:
                gen = g
            out.append({"familia": fam, "nombre": f"{g} {resto}", "pag": i + 1 + 245})
    return out


def imataca(doc):
    """Anexo 1, págs. 17-22 del PDF (= 16-21 de la revista)."""
    sp = re.compile(r"^([A-Za-z][a-z]+)\s+((?:cf\.\s+)?(?:sp\.|[a-z][a-z\-]{3,}))(.*)$")
    no = re.compile(r"^(Pozo|Campamento|SE|Guamo|Cabeza|Palo|de|Composición|Díaz)\b")
    fam = None
    out = []
    for i in range(16, 22):
        for l in doc[i].get_text().splitlines():
            l = l.strip()
            if RE_FAM.match(l):
                fam = l
                continue
            m = sp.match(l)
            if not m or not fam or no.match(l):
                continue
            out.append({"familia": fam, "nombre": f"{m.group(1).capitalize()} {m.group(2)}{m.group(3)}".strip(), "pag": i + 1 - 1})
    return out


OBRAS = {
    "gran_sabana_ramirez_2012": {
        "fn": gran_sabana, "cita": "Ramírez et al. 2012", "esperadas": 356,
        "familias": {"Melastomataceae": 30, "Asteraceae": 28, "Poaceae": 28, "Cyperaceae": 26, "Orchidaceae": 21},
    },
    "rio_san_jose_imataca_diaz_2010": {
        "fn": imataca, "cita": "Díaz et al. 2010", "esperadas": 76, "n_familias": 45,
        "nota": "El texto del artículo declara 77 especies y 73 géneros; el anexo tiene 76 filas y 71 géneros.",
    },
}


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in OBRAS:
        sys.exit(__doc__)
    oid, pdf = sys.argv[1], Path(sys.argv[2])
    cfg = OBRAS[oid]
    filas = cfg["fn"](pymupdf.open(pdf))
    fams = Counter(f["familia"] for f in filas)
    errores = []
    if len(filas) != cfg["esperadas"]:
        errores.append(f"{len(filas)} especies leídas ≠ {cfg['esperadas']} esperadas")
    for f, n in cfg.get("familias", {}).items():
        if fams[f] != n:
            errores.append(f"{f}: {fams[f]} ≠ {n}")
    if "n_familias" in cfg and len(fams) != cfg["n_familias"]:
        errores.append(f"{len(fams)} familias ≠ {cfg['n_familias']}")
    if errores:
        sys.exit("Los controles no cuadran (¿otro PDF?): " + "; ".join(errores))
    salida = CSV_DIR / f"{oid}.csv"
    with salida.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["nombre_original", "estados", "alt_min", "alt_max", "notas"])
        for f in filas:
            w.writerow([f["nombre"], "BO", "", "", f"{cfg['cita']}, p. {f['pag']} (Anexo 1, {f['familia']})"])
    sp = sum(1 for f in filas if re.search(r"\bsp\.", f["nombre"]))
    print(f"{salida.relative_to(ROOT)}: {len(filas)} especies ({sp} solo a género), {len(fams)} familias. Controles OK."
          + (f" Nota: {cfg['nota']}" if cfg.get("nota") else ""))


if __name__ == "__main__":
    main()
