# -*- coding: utf-8 -*-
"""
Copia ligera de las áreas de estudio para la web: docs/explorador/data/zonas_web.json.

docs/data/zonas_regionales.geojson repite el mismo polígono en cada obra que cita el lugar (p. ej. la sierra de
Maigualida). Aquí cada geometría se guarda una sola vez y cada área lleva su número:
    {"geometrias": [geometría, …], "areas": [[propiedades, nº de geometría], …]}
El orden de las áreas es el del original: celdas.json y areas_gps.json las indexan por posición. No se simplifica
ni se redondea nada. La lee store.js → getZonas; verificar_curacion.py (C24) comprueba que reconstruye el original.

El original sigue siendo la única fuente: la usan los demás scripts. Lo ejecutan asignar_poligonos_regionales.py
y el paso «areas» de build_explorador_data.py.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIGEN = ROOT / "docs" / "data" / "zonas_regionales.geojson"
SALIDA = ROOT / "docs" / "explorador" / "data" / "zonas_web.json"


def escribir() -> None:
    vistas, geometrias, areas = {}, [], []
    for f in json.loads(ORIGEN.read_text(encoding="utf-8"))["features"]:
        k = json.dumps(f["geometry"])
        if k not in vistas:
            vistas[k] = len(geometrias)
            geometrias.append(f["geometry"])
        areas.append([f["properties"], vistas[k]])
    with SALIDA.open("w", encoding="utf-8", newline="\n") as s:
        json.dump({"geometrias": geometrias, "areas": areas}, s, separators=(",", ":"), ensure_ascii=False)
    print(f"{SALIDA.name}: {len(areas)} áreas, {len(geometrias)} geometrías distintas, {SALIDA.stat().st_size / 1e6:.1f} MB")


def leer() -> list:
    """Las áreas tal como las reconstruye la web."""
    d = json.loads(SALIDA.read_text(encoding="utf-8"))
    return [{"type": "Feature", "properties": p, "geometry": d["geometrias"][g]} for p, g in d["areas"]]


if __name__ == "__main__":
    escribir()
