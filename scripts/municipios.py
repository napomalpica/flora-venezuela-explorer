# -*- coding: utf-8 -*-
"""
municipios.py — capa de municipios y asignación de municipio a una coordenada
=============================================================================
Única definición de «municipio» del proyecto (petición del autor, 2026-12-15).

Capa: límites municipales oficiales, Instituto Geográfico de Venezuela Simón Bolívar (IGVSB) 2016,
data-fuentes/gis/municipios/ (no se publica el original). Trae 408 polígonos: 336 municipios (alguno en dos
partes), la Guayana Esequiba y 69 zonas donde los límites se solapan o no tienen jurisdicción. Esas zonas no
son de ningún municipio: un punto dentro de ellas queda sin municipio.

Andrés Mata (Sucre, 1902) no está en la capa: su territorio va dentro de Bermúdez. Se separa con las parroquias
del INE (2001), que coinciden con la capa: el 98,9 % del Andrés Mata del INE cae en ese polígono, y Andrés Mata +
Bermúdez del INE son el mismo territorio (93,7 % de superficie común). El límite exterior es el del IGVSB; solo el
que separa a los dos municipios es del INE (`separar_andres_mata`; decisión del autor, 2026-12-15).
Los nombres y los límites son los de la capa, no los de una ley posterior.

Distritos y departamentos anteriores a 1990: solo equivalen a un municipio si el territorio es el mismo
(data-curacion/distritos_municipios.csv; decisión del autor, 2026-12-15). Criterio: ninguno de los municipios
actuales salió de él: ni su capital ni sus parroquias eran parte del distrito en la división del censo de 1961.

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
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
CAPA = (ROOT / "data-fuentes" / "gis" / "municipios" / "Limites_municipales_de_venezuela_IGVSB_WGS84"
        / "Limites_municipales_de_venezuela_IGVSB_WGS84.shp")
CAPA_INE = ROOT / "data-fuentes" / "gis" / "municipios" / "INE_2001_parroquias_sucre" / "sucre_parroquias.shp"
F_DISTRITOS = ROOT / "data-curacion" / "distritos_municipios.csv"
SALIDA = ROOT / "docs" / "explorador" / "data" / "municipios.geojson"
SALIDA_ESEQUIBO = SALIDA.with_name("guayana_esequiba.geojson")
CITA = ("Instituto Geográfico de Venezuela Simón Bolívar (IGVSB). 2016. Límites municipales de Venezuela. "
        "Capa vectorial (WGS84). Límite entre Andrés Mata y Bermúdez (Sucre): Instituto Nacional de Estadística "
        "(INE). 2001. Límites de parroquias del estado Sucre. Capa vectorial.")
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
NOTAS = {i: "El límite entre Andrés Mata y Bermúdez es el de las parroquias del INE (2001): la capa del IGVSB los une."
         for i in ("1902", "1905")}
PASO_REPARTO = 0.0005     # grados (~55 m): avance del reparto de las franjas que el INE y el IGVSB trazan distinto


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


def separar_andres_mata(bermudez):
    """(Andrés Mata, Bermúdez) dentro del polígono «Bermúdez» del IGVSB, según las parroquias del INE. Las franjas
    del borde que el INE no cubre van al municipio más cercano."""
    import geopandas as gpd
    if not CAPA_INE.exists():
        raise SystemExit(f"Falta la capa de parroquias del INE: {CAPA_INE.relative_to(ROOT)}")
    d = gpd.read_file(CAPA_INE)
    a, b = (_poligonos(unary_union([shapely.make_valid(g) for g in d[d.COD_MUNIC == c].geometry])).intersection(bermudez)
            for c in ("02", "05"))
    b = b.difference(a)
    while bermudez.difference(unary_union([a, b])).area > 1e-9:
        na = a.buffer(PASO_REPARTO).intersection(bermudez).difference(b)
        b = _poligonos(b.buffer(PASO_REPARTO).intersection(bermudez).difference(na))
        a = _poligonos(na)
    return a, _poligonos(bermudez.difference(a))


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
        if "1902" in partes:
            raise SystemExit("municipios: la capa ya trae Andrés Mata (1902): quitar separar_andres_mata")
        a, b = separar_andres_mata(_poligonos(unary_union(partes["1905"])))
        partes["1902"], partes["1905"], nombres["1902"] = [a], [b], "Andrés Mata"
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
        self._distrito = {}
        with F_DISTRITOS.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                i = r["municipio_id"]
                if self.nombre.get(i) != r["municipio"] or self.estado[i] != r["estado"]:
                    raise SystemExit(f"distritos_municipios.csv: {i} no es «{r['municipio']}» ({r['estado']})")
                for n in r["distrito"].split(";"):
                    self._distrito[(r["estado"], clave(n))] = i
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
            plural = x[1].lower().endswith("s")
            # «Municipios A, B y C»: la lista sigue tras cada coma hasta la «y»; lo que venga después es otra cosa
            # («municipios Iribarren y Palavecino, Lara»)
            for trozo in re.split(r"[;:.)\[]", resto)[0].split(","):
                partes = re.split(r"\s+[ye]\s+", trozo) if plural else [trozo]
                hallados = [i for i in map(lambda q: self._primer_nombre(q, estado), partes) if i]
                out += [i for i in dict.fromkeys(hallados) if i not in out]
                if not plural or not hallados or len(partes) > 1:
                    break
        return out

    def _primer_nombre(self, texto: str, estado: str):
        """id del municipio con cuyo nombre empieza el texto (el nombre más largo posible), o None."""
        w = clave(texto).split()
        return next((i for n in range(min(len(w), 6), 0, -1) if (i := self.por_nombre(" ".join(w[:n]), estado))), None)

    def de_distrito(self, texto: str, estado: str):
        """id del municipio que hoy ocupa el mismo territorio que el distrito o departamento que nombra el texto
        (distritos_municipios.csv). None si nombra varios, o alguno que no coincide con un solo municipio."""
        hall = set()
        for x in RX_DIVISION_ANTERIOR.finditer(texto):
            if re.fullmatch(r"distritos|departamentos", x[1], re.I):
                return None
            w = clave(re.split(r"[,;:.()\[]", texto[x.end():].lstrip(" ."))[0]).split()
            n = next((n for n in range(min(len(w), 5), 0, -1) if (estado, " ".join(w[:n])) in self._distrito), 0)
            if not n or w[n:n + 1] in (["y"], ["e"], ["and"], ["o"]):
                return None
            hall.add(self._distrito[(estado, " ".join(w[:n]))])
        return next(iter(hall)) if len(hall) == 1 else None

    def por_nombre(self, nombre: str, estado: str):
        """id del municipio con ese nombre en ese estado; None si no hay uno solo."""
        s = self._por_nombre.get((estado, clave(nombre)), set())
        return next(iter(s)) if len(s) == 1 else None


def _redondear(c):
    if isinstance(c, (list, tuple)) and c and isinstance(c[0], (int, float)):
        return [round(c[0], 4), round(c[1], 4)]
    return [_redondear(x) for x in c]


def escribir_esequibo() -> None:
    """Contorno de la Guayana Esequiba (territorio en reclamación; dm_cent 26 de la capa del IGVSB, 2016) para
    dibujarla vacía en los mapas. El estudio no la incluye: ningún dato ni conteo usa este polígono."""
    import geopandas as gpd
    d = gpd.read_file(CAPA).to_crs(4326)
    g = shapely.make_valid(d[d.dm_cent == "26"].geometry.union_all())
    estados = json.loads(SALIDA.with_name("estados.geojson").read_text(encoding="utf-8"))["features"]
    g = _poligonos(g.simplify(TOL_SIMPLIFICAR).difference(unary_union([shapely.make_valid(shape(f["geometry"])) for f in estados])))
    # fuera las astillas que deja la diferencia de trazado entre las dos capas
    g = max(g.geoms, key=lambda p: p.area) if g.geom_type == "MultiPolygon" else g
    c = shapely.maximum_inscribed_circle(g).coords[0]   # centro de la parte más ancha: ahí cabe el rótulo
    geo = mapping(g)
    feat = {"type": "Feature", "properties": {"name": "Guayana Esequiba", "rotulo": [round(c[0], 3), round(c[1], 3)]},
            "geometry": {"type": geo["type"], "coordinates": _redondear(geo["coordinates"])}}
    with SALIDA_ESEQUIBO.open("w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "meta": {"cita": CITA.split(" Límite entre")[0]}, "features": [feat]}, f,
                  ensure_ascii=False, separators=(",", ":"))
    print(f"{SALIDA_ESEQUIBO.relative_to(ROOT)}: {SALIDA_ESEQUIBO.stat().st_size / 1e3:.0f} KB")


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
    escribir_esequibo()
