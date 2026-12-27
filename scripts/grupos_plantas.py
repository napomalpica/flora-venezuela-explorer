"""Grupo de cada familia de plantas vasculares: única definición.

  data-curacion/grupos_familias.csv   familia, grupo, fuente, nota
    → build_web_data.py (flora.json → meta.clados y campo 17 de cada especie)

Clasificación (decisión del autor, 2026-12-27: la más actual y correcta):
  - Plantas con flores: Angiosperm Phylogeny Group IV (2016). Las antiguas «dicotiledóneas» no son un
    grupo natural: se reparten entre eudicotiledóneas, magnólidas y otras líneas.
  - Helechos y licófitos: Pteridophyte Phylogeny Group I (2016), dos clases distintas
    (Polypodiopsida y Lycopodiopsida). Los licófitos no son helechos.
  - «Otras angiospermas» NO es un grupo natural: reúne las líneas que APG IV deja fuera de los tres
    grandes grupos (Amborellales, Nymphaeales, Austrobaileyales, Chloranthales y Ceratophyllales).
La familia de cada especie es siempre la de POWO/WCVP; aquí solo se dice a qué grupo pertenece.

El identificador es la posición en GRUPOS. Los cuatro primeros conservan el sitio de la lista anterior
para que los enlaces guardados (#/especies?clade=1) sigan abriendo el grupo que toca.
"""
import csv
import os

RUTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data-curacion", "grupos_familias.csv")
GRUPOS = [
    "Eudicotiledóneas",
    "Monocotiledóneas",
    "Helechos",
    "Gimnospermas",
    "Magnólidas",
    "Otras angiospermas",
    "Licófitos",
]
HELECHOS, GIMNOSPERMAS, LICOFITOS = 2, 3, 6


def cargar(ruta=RUTA):
    """{FAMILIA: id del grupo}. Se detiene ante un grupo desconocido o una familia repetida."""
    out = {}
    with open(ruta, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            fam = r["familia"].strip().upper()
            if r["grupo"] not in GRUPOS or not r["fuente"].strip():
                raise SystemExit(f"grupos_familias.csv: fila no válida para {fam}: grupo {r['grupo']!r}, fuente {r['fuente']!r}")
            if fam in out:
                raise SystemExit(f"grupos_familias.csv: {fam} está repetida")
            out[fam] = GRUPOS.index(r["grupo"])
    return out


_FAMILIAS = None


def grupo_id(familia, si_falta=None):
    """Id del grupo de una familia. Una familia que no está en la tabla detiene el proceso, salvo que se
    pase `si_falta` (nombres de familia de las fuentes, antes de cruzarlos con la WCVP)."""
    global _FAMILIAS
    if _FAMILIAS is None:
        _FAMILIAS = cargar()
    g = _FAMILIAS.get(str(familia or "").strip().upper(), si_falta)
    if g is None:
        raise SystemExit(f"La familia {familia} no tiene grupo: añádela a data-curacion/grupos_familias.csv con su fuente.")
    return g
