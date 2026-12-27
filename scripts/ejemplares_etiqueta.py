# -*- coding: utf-8 -*-
"""
ejemplares_etiqueta.py
======================
Ejemplares de herbario sin coordenadas que dan el estado en la etiqueta (evidencia «het»). Única lectura
de data-curacion/ejemplares_etiqueta.csv, que se revisa a mano, ejemplar por ejemplar.

Decisión del autor (2026-12-26): cuentan como presencia en ese estado, como fuente aparte. Si la localidad
se sitúa con MAX_INCERTIDUMBRE_M o menos de margen, el ejemplar lleva además un punto, marcado como situado
a partir de la localidad: nunca se mezcla con los puntos GPS (ocurrencias_gps.json) ni decide si una especie
está dentro de un polígono; solo se dibuja.

Salida: docs/explorador/data/ejemplares_etiqueta.json (la escribe build_explorador_data.py, paso «evidencia»).
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F_EJEMPLARES = ROOT / "data-curacion" / "ejemplares_etiqueta.csv"
MAX_INCERTIDUMBRE_M = 10_000
ORIGENES = ("etiqueta", "localidad")        # coordenada impresa en la etiqueta / situada a partir de la localidad
LEIDO = ("imagen", "ficha", "gbif")         # etiqueta vista en la imagen / ficha del museo / registro en GBIF
TIPOS = ("", "tipo", "holotipo", "isotipo", "paratipo")
# Descarga de GBIF con todos los registros de plantas de Venezuela, también los que no tienen coordenadas
DESCARGA = {"doi": "https://doi.org/10.15468/dl.q4n35m", "fecha": "2026-12-20"}


def leer() -> list[dict]:
    with F_EJEMPLARES.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))


def cargar(flora: dict, estados_de_punto) -> tuple[dict[int, set], dict]:
    """({id de especie: {estados}}, contenido del JSON). Un dato incoherente detiene el paso.

    estados_de_punto(lon, lat) -> siglas de los estados donde cae un punto. Las siglas de estado las
    comprueba quien llama, contra la capa de estados."""
    por_powo = {s[19]: s for s in flora["species"] if s[19]}
    estados, det, vistos = defaultdict(set), defaultdict(list), set()
    for r in leer():
        quien = f"ejemplares_etiqueta.csv: {r['nombre_aceptado']} ({r['herbario']} {r['codigo']})"
        mal = lambda t: SystemExit(f"{quien}: {t}")  # noqa: E731
        s = por_powo.get(r["powo_id"])
        if s is None or s[3] != r["nombre_aceptado"]:
            raise mal("el identificador y el nombre no son los de flora.json")
        if not r["gbif_id"].isdigit() or r["gbif_id"] in vistos:
            raise mal("gbif_id vacío o repetido")
        vistos.add(r["gbif_id"])
        if not r["estado"] or not r["herbario"] or not r["etiqueta"]:
            raise mal("faltan el estado, el herbario o la etiqueta")
        if r["leido_en"] not in LEIDO or r["tipo"] not in TIPOS:
            raise mal(f"leido_en «{r['leido_en']}» o tipo «{r['tipo']}» desconocido")
        a0, a1 = r["alt_min"], r["alt_max"]
        if (a0 or a1) and not (a0 and a1 and int(a0) <= int(a1)):
            raise mal("altitud incompleta o invertida")
        punto = None
        if r["lat"] or r["lon"] or r["incertidumbre_m"] or r["origen_punto"]:
            punto = [round(float(r["lat"]), 3), round(float(r["lon"]), 3), int(r["incertidumbre_m"]), r["origen_punto"]]
            if punto[2] > MAX_INCERTIDUMBRE_M or punto[3] not in ORIGENES:
                raise mal("punto con demasiada incertidumbre o sin origen")
            if r["estado"] not in estados_de_punto(float(r["lon"]), float(r["lat"])):
                raise mal(f"el punto no cae en {r['estado']}")
        estados[s[0]].add(r["estado"])
        det[s[0]].append({k: v for k, v in {
            "est": r["estado"], "mun": r["municipio"], "herb": r["herbario"], "gbif": int(r["gbif_id"]),
            "nombre": "" if r["nombre_en_ejemplar"].startswith(s[3]) else r["nombre_en_ejemplar"],
            "col": f"{r['colector']} {r['numero']}".strip(), "fecha": r["fecha"], "tipo": r["tipo"], "etq": r["etiqueta"],
            "alt": [int(a0), int(a1)] if a0 else None, "pt": punto, "leido": r["leido_en"],
            "url": r["url_imagen"] if r["leido_en"] == "imagen" and r["url_imagen"] else r["url"], "nota": r["nota"],
        }.items() if v})
    datos = {"meta": {"fuente": "data-curacion/ejemplares_etiqueta.csv", "descarga": DESCARGA,
                      "especies": len(det), "ejemplares": len(vistos),
                      "con_punto": sum(1 for l in det.values() for d in l if d.get("pt"))},
             "species": {str(k): v for k, v in sorted(det.items())}}
    return estados, datos
