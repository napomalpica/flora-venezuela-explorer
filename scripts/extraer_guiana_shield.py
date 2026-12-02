# -*- coding: utf-8 -*-
"""
extraer_guiana_shield.py
========================
Lista venezolana, CON ESTADO POR ESPECIE, del
  Funk, V., T. Hollowell, P. Berry, C. Kelloff & S. N. Alexander. 2007. Checklist of the
  Plants of the Guiana Shield (Venezuela: Amazonas, Bolívar, Delta Amacuro; Guyana, Surinam,
  French Guiana). Contr. U.S. Natl. Herb. 55: 1-584.

Cada nombre aceptado del Checklist va en una línea con columnas de distribución a la
derecha: AM, BO, DA (Venezuela), GU, SU, FG. Los códigos son texto del PDF (no OCR) y están
en la misma línea que el nombre (misma coordenada y). Aquí:
  - solo se toman las líneas con al menos un código venezolano (AM, BO o DA);
  - un código con «?» (p. ej. «BO?») es dudoso: NO se pone en `estados`, se anota en `notas`;
  - las líneas de sinónimos («=Nombre») no llevan códigos y quedan fuera solas;
  - las notas entre corchetes del libro (p. ej. «[Mt. Roraima]») pasan a `notas` con la página;
  - PÁGINAS DESALINEADAS: si en una página aparece una fila de códigos sin nombre (o en la línea
    de continuación de un nombre), la maquetación del libro desplazó la columna y no se puede
    saber qué código va con qué especie (p. ej. p. 85, Commelinaceae: hay dos filas de códigos de
    más al final y Commelina erecta queda solo con «GU»). Los nombres de esas páginas NO se
    escriben con estado: van a data-curacion/guiana_shield_revision.csv con lo leído, para
    revisarlos a mano (no se omiten en silencio ni se les dan los estados de la obra).

Salida: data-fuentes/regionales/csv/guiana_shield_venezuela_funk_2007.csv
(nombre_original, estados, alt_min, alt_max, notas), el formato que lee
scripts/compilar_regionales.py; la altitud se deja vacía (usa la de la obra).

Uso:
  python scripts/extraer_guiana_shield.py <checklist.pdf> [--salida ruta.csv]
"""
from __future__ import annotations

import argparse
import csv
import re
from collections import Counter
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
SALIDA = ROOT / "data-fuentes" / "regionales" / "csv" / "guiana_shield_venezuela_funk_2007.csv"
REVISION = ROOT / "data-curacion" / "guiana_shield_revision.csv"

VEN = ("AM", "BO", "DA")
RE_COD = re.compile(r"^(AM|BO|DA|GU|SU|FG)(\?)?$")
X_COD = 285          # x mínima de la columna de códigos (págs. impares ≈ 298, pares ≈ 315)
TOL_Y = 2.5          # tolerancia vertical para agrupar palabras de una línea
RE_NOMBRE = re.compile(r"^[A-Z][a-zë\-]+ (?:\? )?(?:×\s?)?[a-zë\-]+")


def lineas(page):
    """Agrupa las palabras de la página en líneas por coordenada y."""
    out = []
    for w in sorted(page.get_text("words"), key=lambda w: (round(w[1], 1), w[0])):
        if out and abs(out[-1][0] - w[1]) <= TOL_Y:
            out[-1][1].append(w)
        else:
            out.append([w[1], [w]])
    return out


def extraer(pdf: Path):
    doc = pymupdf.open(pdf)
    filas, sin_nombre, otros = [], [], Counter()
    for i in range(doc.page_count):
        for _, ws in lineas(doc[i]):
            cods = [w for w in ws if w[0] >= X_COD and RE_COD.match(w[4])]
            texto = " ".join(w[4] for w in sorted(ws, key=lambda w: w[0]) if w[0] < X_COD).strip()
            if cods and not RE_NOMBRE.match(texto):
                # fila de códigos sin nombre: la columna está desalineada en esta página
                sin_nombre.append((i + 1, texto, [w[4] for w in cods]))
                continue
            ven = [w[4] for w in cods if w[4].rstrip("?") in VEN]
            if not ven:
                continue
            for w in ws:
                if w[0] >= X_COD and not RE_COD.match(w[4]):
                    otros[w[4]] += 1
            seguros = sorted({c for c in ven if not c.endswith("?")})
            dudosos = sorted({c.rstrip("?") for c in ven if c.endswith("?")} - set(seguros))
            notas = [f"Funk et al. 2007, p. {i + 1}"]
            notas += [f"nota del libro: {n}" for n in re.findall(r"\[[^\]]*\]", texto)]
            if dudosos:
                notas.append("registro dudoso («?») en " + " ".join(dudosos) + "; no se cuenta")
            filas.append({"nombre_original": texto, "estados": " ".join(seguros), "alt_min": "",
                          "alt_max": "", "notas": " · ".join(notas), "_pag": i + 1, "_ven": ven})
    return filas, sin_nombre, otros


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf", type=Path)
    ap.add_argument("--salida", type=Path, default=SALIDA)
    ap.add_argument("--revision", type=Path, default=REVISION)
    a = ap.parse_args()
    filas, sin_nombre, otros = extraer(a.pdf)
    malas = {p for p, _, _ in sin_nombre}
    revision = [f for f in filas if f["_pag"] in malas]
    filas = [f for f in filas if f["_pag"] not in malas]
    solo_dudosas = [f for f in filas if not f["estados"]]
    with a.salida.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["nombre_original", "estados", "alt_min", "alt_max", "notas"], extrasaction="ignore")
        w.writeheader()
        # Las que solo tienen códigos dudosos no se escriben: sin estado, el compilador les
        # daría los estados de la obra. Se informan aquí.
        w.writerows(f for f in filas if f["estados"])
    with a.revision.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["pagina", "nombre_original", "codigos_leidos_en_su_linea", "motivo", "decision"])
        for f in revision:
            w.writerow([f["_pag"], f["nombre_original"], " ".join(f["_ven"]),
                        "Página con la columna de distribución desalineada en el libro: el código leído puede ser de otra especie", ""])
    n_est = Counter(c for f in filas for c in f["estados"].split())
    print(f"{a.salida.relative_to(ROOT) if a.salida.is_relative_to(ROOT) else a.salida}: "
          f"{len(filas) - len(solo_dudosas):,} nombres con estado venezolano "
          f"(AM {n_est['AM']:,} · BO {n_est['BO']:,} · DA {n_est['DA']:,}); "
          f"páginas {min(f['_pag'] for f in filas)}–{max(f['_pag'] for f in filas)}")
    print(f"  omitidos por tener solo códigos dudosos («?»): {len(solo_dudosas)}"
          + (": " + "; ".join(f"{f['nombre_original']} ({' '.join(f['_ven'])}, p. {f['_pag']})" for f in solo_dudosas[:10]) if solo_dudosas else ""))
    print(f"  páginas con la columna de códigos desalineada: {sorted(malas)} → "
          f"{len(revision)} nombres con código venezolano a revisión ({a.revision.name}), sin estado")
    if otros:
        print(f"  otros textos en la columna de códigos: {otros.most_common(10)}")


if __name__ == "__main__":
    main()
