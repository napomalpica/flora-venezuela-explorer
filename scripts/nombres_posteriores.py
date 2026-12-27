# -*- coding: utf-8 -*-
"""
nombres_posteriores.py
======================
Especies publicadas después de la copia local de la WCVP. Única lectura de
data-curacion/nombres_posteriores_wcvp.csv (petición del autor, 2026-12-27).

POWO/WCVP manda, pero su copia tiene fecha: un nombre publicado más tarde no puede estar en ella. Mientras
falte, la especie se toma de la obra que la describe (nombre, autor e identificador de IPNI, que es el que
usará POWO). Reglas:
  1. Si la copia de la WCVP ya trae el nombre, con cualquier estatus, manda ella: la fila no se usa y se avisa.
  2. La especie nunca se atribuye a la WCVP: no cuenta como reconocida por POWO ni como endémica según POWO.
  3. solo_venezuela = si: la obra dice, en la frase citada, que solo se conoce de Venezuela. Figura como
     endémica según esa obra, con nota en la ficha, hasta que la WCVP publique su distribución.
  4. El nombre solo cruza si es idéntico: nunca se une a él otro nombre por parecido.
Los estados salen de protologos_ubicacion.csv, y la especie entra por especies_nuevas_bibliografia.csv.
"""
from __future__ import annotations

import csv
import zipfile
from pathlib import Path

import citas

ROOT = Path(__file__).resolve().parents[1]
F_NOMBRES = ROOT / "data-curacion" / "nombres_posteriores_wcvp.csv"
PREFIJO = "posterior:"   # identificador interno; el de la WCVP (plant_name_id) es numérico


def leer() -> list[dict]:
    with F_NOMBRES.open("r", encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(l for l in f if not l.startswith("#")))
    for r in filas:
        solo = r["solo_venezuela"] == "si"
        if r["solo_venezuela"] not in ("", "si") or solo != bool(r["frase"] and r["pagina_frase"]) or solo == bool(r["otros_paises"]):
            raise SystemExit(f"nombres_posteriores_wcvp.csv: {r['nombre']}: solo_venezuela = si exige la frase y su página, "
                             "y si no, los otros países")
        if not all(r[k] for k in ("nombre", "autor", "familia", "ipni_id", "fecha", "publicacion", "cita")):
            raise SystemExit(f"nombres_posteriores_wcvp.csv: {r['nombre']}: faltan datos")
    if len({r["ipni_id"] for r in filas}) != len(filas):
        raise SystemExit("nombres_posteriores_wcvp.csv: ipni_id repetido")
    return filas


def fecha_wcvp(ruta_zip) -> str:
    """Fecha de los datos de la copia de la WCVP (AAAA-MM-DD), la del propio archivo de nombres."""
    with zipfile.ZipFile(ruta_zip) as z:
        return "-".join(f"{x:02d}" for x in z.getinfo("wcvp_names.csv").date_time[:3])


def para_web(r: dict) -> dict:
    """Lo que muestra la ficha (flora.json → meta.nombres_posteriores.especies)."""
    return {k: v for k, v in {
        "fecha": r["fecha"], "pub": r["publicacion"], "corta": citas.corta(r["cita"]), "cita": r["cita"],
        "frase": r["frase"], "p": r["pagina_frase"], "otros": r["otros_paises"],
    }.items() if v}
