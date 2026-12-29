# -*- coding: utf-8 -*-
"""
autores.py
==========
Comparación de autores de nombres científicos (única definición: la usan
build_web_data.py, para desempatar homónimos de la WCVP en el cruce, y
auditar_autores_catalogo.py, para el cotejo Catálogo vs WCVP).

comparar(a, b) devuelve una clase, de más a menos parecida (ORDEN):
  igual              mismo autor (sin «in …», espacios, acentos ni mayúsculas)
  misma_persona      mismos autores escritos de otra forma (abreviatura, orden, errata de una letra)
  difiere_basionimo  coincide el autor principal; difiere o falta el del basiónimo «( )»
  autor_parcial      comparten algún autor (falta o sobra un coautor, o difiere la parte «ex»)
  autor_distinto     ningún autor en común
COINCIDE = clases que identifican el mismo nombre publicado (las tres primeras).
"""
from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

EQUIVALENTES_CSV = Path(__file__).resolve().parents[1] / "data-curacion" / "autores_catalogo_equivalentes.csv"


def _plano(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode()
    return t.lower()


# «H.B.K.» / «HBK» (Humboldt, Bonpland & Kunth, Nov. Gen. Sp.): el autor de esos nombres es Kunth (WCVP)
_HBK = re.compile(r"\bH\.?\s*B\.?\s*(?:&\s*)?K\b\.?")


def _sin_hbk(a: str) -> str:
    return _HBK.sub("Kunth", a or "")


def norm_autor(a: str) -> str:
    """Forma comparable: sin «in …» (lugar de publicación, no autoría), sin grafías entre
    corchetes, sin espacios, acentos ni mayúsculas."""
    a = re.sub(r"\[[^\]]*\]", "", _sin_hbk(a))
    a = re.sub(r"\s+in\s+.*$", "", a.strip())
    a = a.replace("–", "-")
    return re.sub(r"\s+", "", _plano(a))


def partes(a: str):
    """(autores del basiónimo, autores principales), cada uno como lista de apellidos."""
    a = re.sub(r"\[[^\]]*\]", "", _sin_hbk(a))
    a = re.sub(r"\s+in\s+.*$", "", a.strip())
    m = re.match(r"^\((.*?)\)\s*(.*)$", a)
    bas, pri = (m.group(1), m.group(2)) if m else ("", a)

    def apellidos(s):
        out = []
        for p in re.split(r"\s*(?:&|,|\bex\b|\bet al\.?)\s*", s):
            p = p.strip()
            if not p:
                continue
            # quita iniciales («C.H.», «J. W.») y deja el apellido (con partícula)
            p = re.sub(r"\b[A-Z][a-z]?\.\s*(?=[A-Z])", "", p)
            k = re.sub(r"[\s.\-]", "", _plano(p))
            out.append(re.sub(r"([aou])e", r"\1", k))       # «Kraenzl.» = «Kränzlin» (ä -> a / ae)
        return out
    return apellidos(bas), apellidos(pri)


def _lev(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _mismo_apellido(x: str, y: str) -> bool:
    """Mismo apellido: uno abrevia al otro («Sm.» = Smith, «Boeck.» = Boeckeler) o difieren en una
    sola letra, o en dos letras traspuestas, en apellidos de 4 o más (erratas del libro: «Valh» / «Vahl»,
    «Schultz» / «Schulz»)."""
    if not x or not y:
        return x == y
    corto, largo = sorted((x, y), key=len)
    return ((len(corto) >= 2 and largo.startswith(corto)) or (len(corto) >= 4 and _lev(x, y) <= 1)
            or (len(x) == len(y) >= 4 and sorted(x) == sorted(y) and sum(p != q for p, q in zip(x, y)) == 2))


def _mismas(xs, ys) -> bool:
    """Mismos autores, en cualquier orden («Planch. & Triana» = «Triana & Planch.»)."""
    if len(xs) != len(ys):
        return False
    libres = list(ys)
    for x in xs:
        k = next((i for i, y in enumerate(libres) if _mismo_apellido(x, y)), None)
        if k is None:
            return False
        libres.pop(k)
    return True


def comparar(a_cat: str, a_wcvp: str) -> str:
    if norm_autor(a_cat) == norm_autor(a_wcvp):
        return "igual"
    bc, pc = partes(a_cat)
    bw, pw = partes(a_wcvp)
    if _mismas(pc, pw):
        return "misma_persona" if _mismas(bc, bw) else "difiere_basionimo"
    # ¿comparten algún autor? (falta o sobra un coautor, o difiere la parte «ex»)
    if any(_mismo_apellido(x, y) for x in bc + pc for y in bw + pw):
        return "autor_parcial"
    return "autor_distinto"


def equivalentes_catalogo() -> dict:
    """{(nombre en minúsculas, autor que imprime el Nuevo Catálogo): autor de ese mismo nombre en la WCVP},
    cuando los dos citan el mismo nombre de forma distinta y la prueba está en el CSV (regla 8, homónimos)."""
    if not EQUIVALENTES_CSV.exists():
        return {}
    with open(EQUIVALENTES_CSV, encoding="utf-8-sig", newline="") as f:
        return {(r["nombre"].strip().lower(), r["autor_impreso"].strip()): r["autor_wcvp"].strip() for r in csv.DictReader(f)}


ORDEN = {"igual": 0, "misma_persona": 1, "difiere_basionimo": 2, "autor_parcial": 3, "autor_distinto": 4}
COINCIDE = ("igual", "misma_persona", "difiere_basionimo")   # el autor identifica el mismo nombre
