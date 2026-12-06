# -*- coding: utf-8 -*-
"""
citas_protologos.py
===================
Aplica a data-curacion/protologos_ubicacion.csv la cita de cada obra en el estilo botánico del proyecto
(scripts/citas.py), tomada de data-curacion/citas_protologos.csv.

citas_protologos.csv es la tabla de curación: «cita_anterior» (la cadena que tenía la fila, estilo APA),
«cita» (la cita nueva), «estado» (completa / incompleta) y «verificacion» (dónde se comprobó cada dato:
Crossref, IPNI, SciELO, el escaneo de Internet Archive o el PDF). Una obra = una cadena de cita: todas las
filas de una misma obra llevan la misma «cita».

Uso:
  python scripts/citas_protologos.py            # sustituye las citas anteriores por las nuevas
  python scripts/citas_protologos.py --comprobar  # solo comprueba (código 1 si falta alguna cita)

Después hay que regenerar protologos.json y evidencia.json:
  python scripts/build_explorador_data.py --pasos evidencia
"""
from __future__ import annotations

import argparse
import csv
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUR = ROOT / "data-curacion"
F_CITAS = CUR / "citas_protologos.csv"
F_PROTOLOGOS = CUR / "protologos_ubicacion.csv"
ESTADOS = ("completa", "incompleta")


def cargar() -> list[dict]:
    """Filas de citas_protologos.csv (sin las líneas de comentario «#»)."""
    with F_CITAS.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))


def tabla() -> dict[str, str]:
    """{cita anterior o cita nueva: cita nueva}. La cita nueva se apunta a sí misma (aplicar dos veces no cambia nada)."""
    t = {}
    for r in cargar():
        if r["estado"] not in ESTADOS:
            sys.exit(f"citas_protologos.csv: estado «{r['estado']}» (válidos: {', '.join(ESTADOS)}) en «{r['cita'][:80]}»")
        for k in (r["cita_anterior"], r["cita"]):
            if k in t and t[k] != r["cita"]:
                sys.exit(f"citas_protologos.csv: «{k[:80]}» lleva a dos citas distintas")
            t[k] = r["cita"]
    return t


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[3])
    ap.add_argument("--comprobar", action="store_true", help="no escribe; falla si una cita no está en la tabla")
    a = ap.parse_args()

    t = tabla()
    texto = F_PROTOLOGOS.read_text(encoding="utf-8-sig")
    filas = list(csv.DictReader(io.StringIO(texto)))
    campos = list(filas[0].keys())
    faltan, cambios = set(), 0
    for r in filas:
        nueva = t.get(r["cita"])
        if nueva is None:
            faltan.add(r["cita"])
        elif nueva != r["cita"]:
            r["cita"] = nueva
            cambios += 1
    for c in sorted(faltan):
        print(f"FALTA en citas_protologos.csv: «{c}»")
    if a.comprobar:
        print(f"{len(filas)} filas; {cambios} con la cita anterior; {len(faltan)} citas sin entrada en la tabla")
        return 1 if (faltan or cambios) else 0
    if faltan:
        return 1
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=campos, lineterminator="\n")
    w.writeheader()
    w.writerows(filas)
    F_PROTOLOGOS.write_text(out.getvalue(), encoding="utf-8-sig", newline="")
    print(f"{F_PROTOLOGOS.relative_to(ROOT)}: {cambios} filas con la cita nueva ({len(filas)} filas)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
