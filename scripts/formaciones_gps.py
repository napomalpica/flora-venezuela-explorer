# -*- coding: utf-8 -*-
"""
formaciones_gps.py — ejemplares cuya formación vegetal está clara en el mapa nacional
=====================================================================================
Única definición. Aviso del autor (2026-12-29): la ficha del araguaney decía «Bosques de manglares» y «Cuerpos de
agua», porque bastaba que un punto cayera dentro de un polígono. Dos de esos ejemplares, del Cerro Chichiriviche,
dicen en su etiqueta «bosque tropófilo»: caen a 100-350 m del borde del manglar y su coordenada está redondeada
al minuto (± 0,9 km). Y el mapa es de escala nacional: `contraste` mide cuánto coincide con el ambiente que
escribió el colector (unas 6 de cada 10 localidades, también lejos de los bordes). Por eso la ficha y el filtro
por formación ya NO deducen el ambiente de una especie del mapa: solo usan la bibliografía (procesar_ecosistemas.py).

El mapa sirve para analizar una formación como zona. Ahí un ejemplar cuenta solo si:
  1. es punto GPS del portal (calidad_gbif, coordenadas_relleno);
  2. la coordenada cae dentro de esa formación, y ninguna otra unidad del mapa (incluidos los cuerpos de agua y las
     áreas intervenidas) queda dentro de su margen: el círculo de incertidumbre de la coordenada
     (calidad_gbif.radio_coordenada_grados) o MARGEN_MAPA_KM, el que sea mayor. El borde con el mar no cuenta.

Salida: data-fuentes/adicionales/formaciones_gps.json (intermedio local, sellado):
  puntos          en paralelo a ocurrencias_gps.json → points: ejemplares de ese punto que cumplen 1 y 2
  meta.contraste  [localidades en que el mapa coincide con la etiqueta, localidades comparadas]
Lo lee build_explorador_data.py (celdas.json → gps_formacion, meta.formacion_contraste).
Pasarlo después de generar_ocurrencias_gps.py o si cambia la capa de formaciones.
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import shape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calidad_gbif  # noqa: E402
import coordenadas_relleno  # noqa: E402
import generar_ocurrencias_gps as ocu  # noqa: E402
import leer_gbif  # noqa: E402
from flora_hash import FLORA, flora_hash, sellar  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CAPA = ROOT / "docs" / "data" / "Altura_ecosistemas_estados_web.geojson"
GPS = ROOT / "docs" / "data" / "ocurrencias_gps.json"
SALIDA = ROOT / "data-fuentes" / "adicionales" / "formaciones_gps.json"

MARGEN_MAPA_KM = 1.0   # imprecisión mínima que se supone al borde del mapa (0,5 mm a 1:2.000.000, la escala del mapa de 1988)
KM = calidad_gbif.KM_POR_GRADO

# 20 formaciones vegetales naturales de la capa (y sus alias)
FV_CANONICAL_MAP = {n: n for n in (
    "Arbustales espinosos", "Arbustales litorales", "Arbustales ribereños", "Arbustales siempreverdes per se",
    "Arbustales tepuyanos", "Arbustales y herbazales parameros", "Bosques de manglares", "Bosques de palmas",
    "Bosques de pantano", "Bosques deciduos", "Bosques nublados", "Bosques ribereños", "Bosques semideciduos",
    "Bosques siempreverdes per se", "Herbazales arbustivos sobre arena", "Herbazales de pantano",
    "Herbazales litorales", "Herbazales tepuyanos", "Sabanas abiertas", "Sabanas arbustivas y/o arboladas")}
FV_CANONICAL_MAP["Herbazales sobre arena blanca"] = "Herbazales arbustivos sobre arena"

# Ambiente escrito en la etiqueta → formaciones del mapa con las que coincide (solo para medir el contraste)
SECO = r"(?<!semi)(?<!semi-)\bdecidu?o|trop[oó]fil|bosque seco"
ETIQUETAS = [(re.compile(rx, re.I), set(ok)) for rx, ok in (
    (r"\bmanglar|mangrove", ["Bosques de manglares"]),
    (r"p[aá]ramo", ["Arbustales y herbazales parameros"]),
    (r"bosques? nublad|cloud ?forest", ["Bosques nublados"]),
    (SECO, ["Bosques deciduos", "Bosques semideciduos"]),
    (r"espinar|cardonal|thorn ?scrub", ["Arbustales espinosos", "Arbustales litorales"]),
    (r"\bsabana (?!de)|\bsavanna", ["Sabanas abiertas", "Sabanas arbustivas y/o arboladas"]))]


class Mapa:
    """Unidades del mapa: en cuál cae una coordenada y si hay otra dentro de un radio."""

    def __init__(self):
        partes, self.nombre, tramos, self.de_tramo = [], [], [], []
        for f in json.loads(CAPA.read_text(encoding="utf-8"))["features"]:
            crudo = str(f["properties"].get("FV_VE") or "").strip()
            n = FV_CANONICAL_MAP.get(crudo, crudo)
            for g in shapely.get_parts(shapely.make_valid(shape(f["geometry"]))):
                if g.geom_type != "Polygon":
                    continue
                partes.append(g)
                self.nombre.append(n)
                for anillo in (g.exterior, *g.interiors):
                    c = shapely.get_coordinates(anillo)
                    tramos.append(np.stack([c[:-1], c[1:]], axis=1))
                    self.de_tramo += [n] * (len(c) - 1)
        self.arbol = shapely.STRtree(partes)
        self.bordes = shapely.STRtree(shapely.linestrings(np.concatenate(tramos)))   # rápido: tramos, no polígonos enteros

    def unidad(self, casos):
        """[(lat, lon, radio en grados)] → nombre de la única unidad dentro del radio, o None."""
        pts = shapely.points([c[1] for c in casos], [c[0] for c in casos])
        dentro, cerca = defaultdict(set), defaultdict(set)
        for i, k in zip(*self.arbol.query(pts, predicate="intersects").tolist()):
            dentro[i].add(self.nombre[k])
        for i, k in zip(*self.bordes.query(pts, predicate="dwithin", distance=np.array([c[2] for c in casos])).tolist()):
            cerca[i].add(self.de_tramo[k])
        return [next(iter(dentro[i])) if len(dentro[i]) == 1 and cerca[i] <= dentro[i] else None for i in range(len(casos))]


def ejemplares():
    """(id de especie, lat, lon, fuente, margen en grados, localidad) de cada ejemplar que es punto GPS del portal."""
    exact, bino = ocu.load_flora_lookup()
    gbif, pter = ocu.discover_dwc_sources()
    for fuentes, src in ((gbif, "G"), (pter, "P")):
        kw = {"fuente": "pterido"} if src == "P" else {}
        for fp, interno in fuentes:
            relleno = coordenadas_relleno.detectar_coordenadas(fp, interno, **kw)
            cal = calidad_gbif.cargar(fp, interno, **kw)
            for row in (leer_gbif.filas_pteridoportal if kw else leer_gbif.filas_gbif_zip)(fp, interno):
                try:
                    lat, lon = float(row.get("decimalLatitude") or ""), float(row.get("decimalLongitude") or "")
                except ValueError:
                    continue
                if coordenadas_relleno.motivo(row, lat, lon, relleno) or cal.motivo_no_gps(row):
                    continue
                sp = ocu.match_species_id(row, exact, bino)
                if sp is not None:
                    yield sp, lat, lon, src, max(calidad_gbif.radio_coordenada_grados(row), MARGEN_MAPA_KM / KM), row.get("locality") or ""


def cargar():
    """formaciones_gps.json, comprobando que corresponde a los datos actuales."""
    if not SALIDA.exists():
        raise SystemExit(f"Falta {SALIDA.name}: ejecuta scripts/formaciones_gps.py")
    d = json.loads(SALIDA.read_text(encoding="utf-8"))
    n = len(json.loads(GPS.read_text(encoding="utf-8"))["points"])
    if d["meta"].get("flora_hash") != flora_hash(json.loads(FLORA.read_text(encoding="utf-8"))) or len(d["puntos"]) != n:
        raise SystemExit(f"{SALIDA.name} no corresponde a flora.json u ocurrencias_gps.json: ejecuta scripts/formaciones_gps.py")
    return d


def main():
    puntos = json.loads(GPS.read_text(encoding="utf-8"))["points"]
    pos = {(p[0], p[1], p[2], p[3]): i for i, p in enumerate(puntos)}
    filas = [e for e in ejemplares() if (e[0], round(e[1], 3), round(e[2], 3), e[3]) in pos]
    casos = sorted({(la, lo, r) for _, la, lo, _, r, _ in filas})
    unidad = dict(zip(casos, Mapa().unidad(casos)))
    cuenta, contraste = [0] * len(puntos), {}
    for sp, la, lo, src, r, localidad in filas:
        n = unidad[(la, lo, r)]
        if not n:
            continue
        cuenta[pos[(sp, round(la, 3), round(lo, 3), src)]] += 1
        ambientes = [i for i, (rx, _) in enumerate(ETIQUETAS) if rx.search(localidad)] if n in FV_CANONICAL_MAP else []
        if len(ambientes) == 1:
            contraste[(ambientes[0], round(la, 3), round(lo, 3))] = n in ETIQUETAS[ambientes[0]][1]
    d = {"meta": {"margen_mapa_km": MARGEN_MAPA_KM, "ejemplares": len(filas), "ejemplares_precisos": sum(cuenta),
                  "contraste": [sum(contraste.values()), len(contraste)]},
         "puntos": cuenta}
    sellar(d)
    SALIDA.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{SALIDA.name}: {d['meta']}")


if __name__ == "__main__":
    main()
