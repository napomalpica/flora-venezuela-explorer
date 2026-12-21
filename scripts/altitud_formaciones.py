# -*- coding: utf-8 -*-
"""
altitud_formaciones.py
======================
Rango de altitud de cada formación vegetal SEGÚN LA BIBLIOGRAFÍA, con cita y página
(data-curacion/altitud_formaciones.csv) → docs/explorador/data/formaciones_alt.json.

Fuente principal: Libro Rojo de los Ecosistemas Terrestres de Venezuela (2010): descripción
general (Huber & Oliveira-Miranda, pp. 44–51) y fichas (Oliveira-Miranda et al., pp. 124–227).
El CSV tiene una fila por formación:
  - alt_min y alt_max vacíos: el libro no da altitud; la fila documenta qué dice (nota) y no se
    exporta (el analizador aplica la regla de bordes).
  - alt_max vacío: el libro solo da el límite inferior (p. ej. páramos); sin techo (null).

El analizador del explorador lo usa como altitud por defecto al analizar una formación: las
partes que el mapa de formaciones (escala nacional) sitúa fuera de ese rango se dejan fuera,
porque son probables errores del mapa. Las formaciones sin rango verificado aquí usan la regla
de bordes (franjas < 2 % de su superficie, analisis.js → BORDE_FORMACION_PCT).
La ficha rápida de la formación muestra este rango con su cita en lugar del aproximado sin
página de scripts/procesar_ecosistemas.py (ECO_ALT_BOOK_APROX).

Uso: python scripts/altitud_formaciones.py   (también lo ejecuta build_explorador_data.py, paso «obras»)
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import citas

ROOT = Path(__file__).resolve().parents[1]
ENTRADA = ROOT / "data-curacion" / "altitud_formaciones.csv"
SALIDA = ROOT / "docs" / "explorador" / "data" / "formaciones_alt.json"
CELDAS = ROOT / "docs" / "explorador" / "data" / "celdas.json"


def generar() -> dict:
    nombres = set(json.loads(CELDAS.read_text(encoding="utf-8"))["formaciones"]) if CELDAS.exists() else None
    out, sin_rango = {}, []
    with ENTRADA.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            f = r["formacion"].strip()
            if nombres is not None and f not in nombres:
                raise ValueError(f"altitud_formaciones.csv: «{f}» no es una formación de la capa")
            if not r["cita"].strip() or not r["pagina"].strip() or not r["nota"].strip():
                raise ValueError(f"altitud_formaciones.csv: falta cita, página o nota para «{f}»")
            if not r["alt_min"].strip() and not r["alt_max"].strip():
                sin_rango.append(f)
                continue
            a0 = int(r["alt_min"])
            a1 = int(r["alt_max"]) if r["alt_max"].strip() else None
            if a1 is not None and a0 >= a1:
                raise ValueError(f"altitud_formaciones.csv: fila incompleta o rango inválido para «{f}»")
            out[f] = {"alt_min": a0, "alt_max": a1, "cita": r["cita"].strip(), "pagina": r["pagina"].strip(), "nota": citas.nota_publica(r["nota"])}
    payload = {"meta": {"fuente": "data-curacion/altitud_formaciones.csv (rangos de la bibliografía, con página)",
                        "sin_rango": sorted(sin_rango)}, "formaciones": out}
    SALIDA.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = generar()
    print(f"{SALIDA.relative_to(ROOT)}: {len(o)} formaciones con rango de la bibliografía"
          f" ({sum(v['alt_max'] is None for v in o.values())} sin techo)")
