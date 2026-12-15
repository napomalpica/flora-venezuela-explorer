# -*- coding: utf-8 -*-
"""
municipios.py — capa de municipios y asignación de municipio a una coordenada
=============================================================================
Única definición de «municipio» del proyecto (petición del autor, 2026-12-15).

Capa: límites municipales oficiales, Instituto Geográfico de Venezuela Simón Bolívar (IGVSB) 2016,
data-fuentes/gis/municipios/ (no se publica el original). Trae 408 polígonos: 336 municipios (alguno en dos
partes), la Guayana Esequiba y 69 zonas donde los límites se solapan o no tienen jurisdicción. Esas zonas no
son de ningún municipio: un punto dentro de ellas queda sin municipio.

Límites de la capa: no dibuja el municipio Andrés Mata (Sucre): su capital, San José de Areocuar, cae dentro
de Bermúdez (NOTAS). Los nombres y los límites son los de la capa, no los de una ley posterior.

id de municipio = código de entidad + código de municipio de la capa (p. ej. 0207 = Río Negro, Amazonas).

Regla de asignación (`Municipios.de_coordenada`): el punto tiene municipio solo si
  1. cae dentro de un único municipio,
  2. todo su círculo de incertidumbre (calidad_gbif.radio_coordenada_grados) cabe en él, y
  3. el estado del municipio es el estado del punto según la capa de estados del proyecto.
Si no, el municipio es dudoso y no se asigna. El estado del ejemplar no cambia nunca.

Uso:  python scripts/municipios.py        (escribe docs/explorador/data/municipios.geojson)
"""
from __future__ import annotations

import csv
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import mapping
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
CAPA = (ROOT / "data-fuentes" / "gis" / "municipios" / "Limites_municipales_de_venezuela_IGVSB_WGS84"
        / "Limites_municipales_de_venezuela_IGVSB_WGS84.shp")
SALIDA = ROOT / "docs" / "explorador" / "data" / "municipios.geojson"
CITA = ("Instituto Geográfico de Venezuela Simón Bolívar (IGVSB). 2016. Límites municipales de Venezuela. "
        "Capa vectorial (WGS84).")
TOL_SIMPLIFICAR = 0.004   # grados (~440 m): solo para dibujar; la asignación usa la capa original

# dm_cent de la capa (código de entidad del INE) -> sigla del proyecto
ENTIDAD = {"01": "DF", "02": "AM", "03": "AN", "04": "AP", "05": "AR", "06": "BA", "07": "BO", "08": "CA",
           "09": "CO", "10": "DA", "11": "FA", "12": "GU", "13": "LA", "14": "ME", "15": "MI", "16": "MO",
           "17": "NE", "18": "PO", "19": "SU", "20": "TA", "21": "TR", "22": "YA", "23": "ZU", "24": "DF"}
# Erratas de la tabla de atributos: (código impreso, nombre) -> código. Fernando de Peñalver está en
# Anzoátegui (su polígono cae en ese estado) y el 0303 falta en la serie de Anzoátegui; Urumaco lleva el
# código de Miranda (Falcón) y el 1124 falta en la serie de Falcón.
CODIGO_CORREGIDO = {("0203", "Fernando de Peñalver"): "0303", ("1114", "Urumaco"): "1124"}
# Nombres mal escritos en la capa
NOMBRE_CORREGIDO = {"Paéz": "Páez", "José Antonio Paéz": "José Antonio Páez", "Pedro María Fréites": "Pedro María Freites",
                    "José Felipe Máquez Cañizales": "José Felipe Márquez Cañizales", "Tomas Lander": "Tomás Lander",
                    "Samuel Dario Maldonado": "Samuel Darío Maldonado", "Valdéz": "Valdez",
                    "Jesús María Semprúm": "Jesús María Semprún", "GUAYANA ESEQUIBA": "Guayana Esequiba",
                    # Lara: la capa imprime «Morón»; es el municipio de El Tocuyo, Morán (comprobado con 181
                    # ejemplares de GBIF cuya etiqueta dice «Municipio Morán» y cuya coordenada cae en él)
                    "Morón": "Morán"}
# Otros nombres con que las etiquetas y las obras llaman a un municipio de la capa (abreviados o anteriores)
F_NOMBRES = ROOT / "data-curacion" / "municipios_nombres.csv"
# Lo que hay que saber de un municipio de la capa (se publica con él)
NOTAS = {"1905": "La capa del IGVSB incluye en Bermúdez el territorio del municipio Andrés Mata."}


def clave(t: str) -> str:
    """Nombre sin acentos, «municipio», «autónomo» ni «bolivariano», en minúsculas: para comparar."""
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "")) if unicodedata.category(c) != "Mn").lower()
    t = re.sub(r"\b(municipios?|autonomos?|bolivariano|indigena|turistico)\b", " ", t)
    return re.sub(r"[^a-z]+", " ", t).strip()


def _nombre(nam: str) -> str:
    t = nam.replace("­", "").replace("\x81", "")
    t = re.sub(r"^Municipio\s+", "", re.sub(r"\s+", " ", t).strip())
    t = re.sub(r"^Autónomo\s+", "", t)
    return NOMBRE_CORREGIDO.get(t, t)

RX_MUNICIPIO = re.compile(r"\b(municipios?|mpio|mcpio|mun)\b\.?", re.I)
RX_DIVISION_ANTERIOR = re.compile(r"\b(distritos?|distr?|dt?tt?o|departamentos?|dep?to|dpto|dept)\b(?!\s+(?:capital|federal))", re.I)


def _poligonos(g):
    """Solo la parte poligonal (make_valid puede dejar líneas sueltas)."""
    if g.geom_type in ("Polygon", "MultiPolygon"):
        return g
    return unary_union([x for x in g.geoms if x.geom_type in ("Polygon", "MultiPolygon")])


class Municipios:
    def __init__(self):
        import geopandas as gpd
        if not CAPA.exists():
            raise SystemExit(f"Falta la capa de municipios: {CAPA.relative_to(ROOT)}")
        d = gpd.read_file(CAPA).to_crs(4326)
        partes, nombres, zonas = defaultdict(list), {}, []
        for _, r in d.iterrows():
            g = shapely.make_valid(r.geometry)
            cod = f"{r.dm_cent}{r.dm_cmun}"
            if r.dm_cmun == "00":
                zonas.append(g)
                continue
            if r.dm_cent == "26":       # Guayana Esequiba: no es un municipio
                continue
            nom = _nombre(r.nam)
            cod = CODIGO_CORREGIDO.get((cod, nom), cod)
            if nombres.setdefault(cod, nom) != nom:
                raise SystemExit(f"municipios: el código {cod} tiene dos nombres («{nombres[cod]}» y «{nom}»)")
            partes[cod].append(g)
        self.ids = sorted(partes)
        self.nombre = nombres
        self.estado = {i: ENTIDAD[i[:2]] for i in self.ids}
        self.geoms = [_poligonos(unary_union(partes[i])) for i in self.ids]
        self.bordes = [g.boundary for g in self.geoms]
        for g in self.geoms + self.bordes:
            shapely.prepare(g)
        self.arbol = shapely.STRtree(self.geoms)
        self.zonas = zonas
        self.arbol_zonas = shapely.STRtree(zonas)
        self._por_nombre = defaultdict(set)
        for i in self.ids:
            self._por_nombre[(self.estado[i], clave(self.nombre[i]))].add(i)
        with F_NOMBRES.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                i = r["municipio_id"]
                if self.nombre.get(i) != r["municipio"] or self.estado[i] != r["estado"]:
                    raise SystemExit(f"municipios_nombres.csv: {i} no es «{r['municipio']}» ({r['estado']})")
                self._por_nombre[(r["estado"], clave(r["nombre_impreso"]))].add(i)
        self._cache = {}

    def de_coordenada(self, lat: float, lon: float, radio: float, estado: str | None):
        """id del municipio, o None si es dudoso (ver la regla en la cabecera)."""
        k = (lat, lon)
        if k not in self._cache:
            p = shapely.Point(lon, lat)
            dentro = [int(i) for i in self.arbol.query(p, predicate="intersects")]
            if len(dentro) != 1 or len(self.arbol_zonas.query(p, predicate="intersects")):
                self._cache[k] = None
            else:
                self._cache[k] = (dentro[0], shapely.distance(p, self.bordes[dentro[0]]))
        x = self._cache[k]
        if x is None or x[1] < radio:
            return None
        i = self.ids[x[0]]
        return i if estado is None or self.estado[i] == estado else None

    def distancia_km(self, i: str, lat: float, lon: float) -> float:
        return shapely.distance(self.geoms[self.ids.index(i)], shapely.Point(lon, lat)) * 111.32

    def en_texto(self, texto: str, estado: str):
        """ids de los municipios que nombra un texto («Municipio X», «Municipios X y Z», «Mun. X»…) dentro de
        un estado. [] si no nombra ninguno de la capa o si el texto habla también de un distrito o departamento:
        hasta 1989 el municipio era una división del distrito, no el municipio actual."""
        if not estado or RX_DIVISION_ANTERIOR.search(texto):
            return []
        out = []
        for x in RX_MUNICIPIO.finditer(texto):
            resto = re.sub(r"\([^)]*\)", " ", texto[x.end():])
            trozo = re.split(r"[,;:.)\[]", resto)[0]
            for parte in (re.split(r"\s+[ye]\s+", trozo) if x[1].lower().endswith("s") else [trozo]):
                w = clave(parte).split()
                for n in range(min(len(w), 6), 0, -1):
                    i = self.por_nombre(" ".join(w[:n]), estado)
                    if i:
                        if i not in out:
                            out.append(i)
                        break
        return out

    def por_nombre(self, nombre: str, estado: str):
        """id del municipio con ese nombre en ese estado; None si no hay uno solo."""
        s = self._por_nombre.get((estado, clave(nombre)), set())
        return next(iter(s)) if len(s) == 1 else None


def _redondear(c):
    if isinstance(c, (list, tuple)) and c and isinstance(c[0], (int, float)):
        return [round(c[0], 4), round(c[1], 4)]
    return [_redondear(x) for x in c]


def escribir_geojson(m: Municipios) -> None:
    # coverage_simplify simplifica una sola vez los límites comunes: los municipios vecinos siguen encajando
    simples = shapely.coverage_simplify(m.geoms, TOL_SIMPLIFICAR)
    feats = []
    for i, g in zip(m.ids, simples):
        geo = mapping(g)
        feats.append({"type": "Feature", "properties": {"id": i, "name": m.nombre[i], "estado": m.estado[i],
                                                        **({"nota": NOTAS[i]} if i in NOTAS else {})},
                      "geometry": {"type": geo["type"], "coordinates": _redondear(geo["coordinates"])}})
    with SALIDA.open("w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "meta": {"cita": CITA}, "features": feats}, f,
                  ensure_ascii=False, separators=(",", ":"))
    print(f"{SALIDA.relative_to(ROOT)}: {len(feats)} municipios, {SALIDA.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    escribir_geojson(Municipios())
