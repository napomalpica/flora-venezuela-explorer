# -*- coding: utf-8 -*-
"""
powo_posterior.py
=================
Especies que POWO ya registra en Venezuela y la copia local de la WCVP todavía no. Única lectura de
data-curacion/distribucion_powo_posterior.csv (petición del autor, 2026-12-31).

POWO manda, pero la copia de la WCVP tiene fecha. Lo que POWO publica después se consulta a mano en su página
(bloquea las consultas automáticas) y se anota con la fecha de la consulta. Reglas:
  1. Si la copia de la WCVP ya registra la especie en Venezuela, manda ella: la fila sobra y se avisa.
  2. La especie pasa al nivel 1 de respaldo («Reconocida por POWO») y la ficha dice la fecha de la consulta.
  3. Los datos de la copia de la WCVP (wcvp.json, fuente WCVP de flora.json) no se tocan.
  4. Una especie que POWO dé solo de Venezuela sería endémica: eso cambia el estatus y no se hace aquí.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F_CSV = ROOT / "data-curacion" / "distribucion_powo_posterior.csv"
ESTATUS = {"nativa": "n", "introducida": "i"}


def leer() -> dict[str, dict]:
    """powo_id → fila; se detiene ante cualquier dato incompleto."""
    with F_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(l for l in f if not l.startswith("#")))
    for r in filas:
        r["areas"] = [a.strip() for a in r["areas_nativas"].split(";") if a.strip()]
        en_ven = "Venezuela" in r["areas"]
        if (r["estatus_venezuela"] not in ESTATUS or not re.fullmatch(r"\d{4}-\d\d-\d\d", r["fecha_consulta"])
                or not r["nombre"] or not r["enlace"].endswith(":" + r["powo_id"]) or not r["areas"]):
            raise SystemExit(f"distribucion_powo_posterior.csv: {r['nombre']}: faltan datos o no son válidos")
        if en_ven != (r["estatus_venezuela"] == "nativa"):
            raise SystemExit(f"distribucion_powo_posterior.csv: {r['nombre']}: el estatus no concuerda con las áreas nativas")
        if r["areas"] == ["Venezuela"]:
            raise SystemExit(f"distribucion_powo_posterior.csv: {r['nombre']}: solo de Venezuela sería endémica; decidir el estatus")
    if len({r["powo_id"] for r in filas}) != len(filas):
        raise SystemExit("distribucion_powo_posterior.csv: powo_id repetido")
    return {r["powo_id"]: r for r in filas}


def para_web(r: dict) -> dict:
    """Lo que muestra la ficha (respaldo.json → meta.powo_posterior)."""
    return {"e": ESTATUS[r["estatus_venezuela"]], "areas": r["areas"], "fecha": r["fecha_consulta"]}
