"""
control_centroides.py — Busca centroides entre los puntos de GBIF que el portal ya usa (solo lectura).

Regla del autor (2026-12-20): el centro de un estado, un municipio o el país no es un lugar de colecta;
ese ejemplar es «presencia en el estado», no un punto GPS. Este script aplica las condiciones de la
tarea 12 de Antigravity a los registros que pasan los filtros actuales (coordenadas_relleno.py y
calidad_gbif.py) y escribe los sospechosos. No cambia ningún dato del portal.

Motivos, por separado (un registro puede tener varios):
  solo_region       la localidad solo nombra un municipio, distrito, departamento o región amplia
  sin_localidad     la localidad está vacía
  incertidumbre     incertidumbre declarada > 10 km
  redondeada        latitud y longitud en grados o medios grados exactos
  centro            a < 2 km del centro geométrico del país, de un estado o de un municipio
«fuerte» = no es un punto según la regla: sin_localidad, solo_region o incertidumbre. «redondeada» y
«centro» solos son sospechas que hay que comprobar con la etiqueta: una coordenada redondeada cuya
etiqueta nombra un lugar concreto no es un centroide (decisión del autor, 2026-12-20; p. ej. 287
registros de «17 km E of El Pauji by road…» en 4,5 / −61,5).

Uso: python scripts/control_centroides.py [salida.csv]
"""
import collections
import csv
import json
import math
import os
import re
import sys

from shapely.geometry import shape
from shapely.ops import unary_union

import calidad_gbif
import coordenadas_relleno as cr
import generar_ocurrencias_gps as gps
import leer_gbif

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ZIP = os.path.join(RAIZ, "data-fuentes", "gbif_venezuela.zip")
SALIDA = os.path.join(RAIZ, "data-curacion", "centroides_sospechosos_gbif.csv")
MAX_INCERTIDUMBRE_M = 10_000
RADIO_CENTRO_KM = 2.0
# Regiones amplias que nombra la tarea 12; solas no sitúan un ejemplar
REGIONES = {"gran sabana", "la gran sabana", "llanos", "los llanos", "alto orinoco", "guayana", "andes", "los andes"}
MOTIVOS_FUERTES = {"sin_localidad", "solo_region", "incertidumbre"}
DIVISION = {"municipio", "mun", "mpio", "distrito", "distr", "dist", "dto", "departamento", "depto", "dept"}


def centros():
    """[(nombre, lat, lon)] de los centros geométricos de país, estados y municipios."""
    def leer(nombre):
        ruta = os.path.join(RAIZ, "docs", "explorador", "data", nombre + ".geojson")
        with open(ruta, encoding="utf-8") as f:
            return [(x["properties"], shape(x["geometry"]).buffer(0)) for x in json.load(f)["features"]]
    estados, municipios = leer("estados"), leer("municipios")
    todos = [("país", unary_union([g for _, g in estados]))]
    todos += [("estado " + p["name"], g) for p, g in estados]
    todos += [(f"municipio {p['name']} ({p['estado']})", g) for p, g in municipios]
    return [(n, g.centroid.y, g.centroid.x) for n, g in todos], {cr._norm(p["name"]) for p, _ in municipios}


def centro_cercano(lat, lon, lista):
    mejor = None
    for nombre, y, x in lista:
        if abs(lat - y) > 0.02:
            continue
        km = math.hypot((lat - y) * 110.57, (lon - x) * 111.32 * math.cos(math.radians(lat)))
        if km < RADIO_CENTRO_KM and (mejor is None or km < mejor[1]):
            mejor = (nombre, km)
    return mejor


def solo_region(localidad, municipios):
    t = cr._norm(localidad)
    if not t:
        return False
    # quita el estado y las palabras administrativas, y mira si queda solo una división o región
    palabras = [x for x in t.split() if x not in cr.PALABRAS_ADMIN]
    resto = " ".join(palabras)
    for estado in sorted(cr.ESTADOS, key=len, reverse=True):
        quitado = " ".join(re.sub(rf"\b{estado}\b", " ", resto, count=1).split())
        if quitado in REGIONES:
            return True
    if resto in REGIONES:
        return True
    # «Municipio X» / «Distrito X»; el nombre solo («Upata») puede ser el pueblo y no se marca
    if DIVISION & set(t.split()):
        nombre = " ".join(x for x in t.split() if x not in DIVISION and x not in cr.PALABRAS_ADMIN)
        return nombre in municipios
    return False


def evaluar(row, lat, lon, lista, municipios):
    motivos = []
    if not cr._norm(row.get("locality")):
        motivos.append("sin_localidad")
    elif solo_region(row.get("locality"), municipios):
        motivos.append("solo_region")
    inc = calidad_gbif._float(row.get("coordinateUncertaintyInMeters"))
    if inc is not None and inc > MAX_INCERTIDUMBRE_M:
        motivos.append("incertidumbre")
    if (lat * 2).is_integer() and (lon * 2).is_integer():
        motivos.append("redondeada")
    c = centro_cercano(lat, lon, lista)
    if c:
        motivos.append("centro")
    return motivos, c


def main():
    salida = sys.argv[1] if len(sys.argv) > 1 else SALIDA
    lista, municipios = centros()
    mapas = gps.load_flora_lookup()
    exacto, bino = mapas[0], mapas[1]
    relleno = cr.detectar_coordenadas(ZIP)
    calidad = calidad_gbif.cargar(ZIP)
    total, por_motivo, filas = 0, collections.Counter(), []
    puntos, malos = collections.defaultdict(int), collections.defaultdict(int)
    fuertes = 0
    for row in leer_gbif.filas_zip(ZIP):
        try:
            lat, lon = float(row["decimalLatitude"]), float(row["decimalLongitude"])
        except (TypeError, ValueError):
            continue
        if not (gps.VE_LAT_MIN <= lat <= gps.VE_LAT_MAX and gps.VE_LON_MIN <= lon <= gps.VE_LON_MAX):
            continue
        if cr.motivo(row, lat, lon, relleno) or calidad.motivo_no_gps(row):
            continue
        sp = gps.match_species_id(row, exacto, bino)
        if sp is None:
            continue
        total += 1
        motivos, c = evaluar(row, lat, lon, lista, municipios)
        fuerte = any(m in MOTIVOS_FUERTES for m in motivos)
        k = (sp, round(lat, 3), round(lon, 3))
        puntos[k] += 1
        malos[k] += fuerte
        if not motivos:
            continue
        fuertes += fuerte
        por_motivo.update(motivos)
        filas.append([row["gbifID"], row.get("species"), row.get("institutionCode"), row.get("stateProvince"),
                      row.get("locality"), lat, lon, row.get("coordinateUncertaintyInMeters"), "; ".join(motivos),
                      "si" if fuerte else "no", c[0] if c else "", round(c[1], 2) if c else ""])
    filas.sort(key=lambda f: (f[9] != "si", f[8], f[5], f[6], f[0]))
    with open(salida, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow("gbif_id,especie,institucion,estado_etiqueta,localidad,lat,lon,incertidumbre_m,motivos,fuerte,"
                   "centro_de,km_al_centro".split(","))
        w.writerows(filas)
    perdidos = {k for k in puntos if malos[k] == puntos[k]}
    antes, despues = {k[0] for k in puntos}, {k[0] for k in puntos if k not in perdidos}
    print(f"Registros con punto: {total}; sospechosos: {len(filas)}; fuertes: {fuertes}")
    for m, n in por_motivo.most_common():
        print(f"  {m}: {n}")
    print(f"Puntos especie-lugar: {len(puntos)}; saldrían {len(perdidos)}")
    print(f"Especies con punto de GBIF: {len(antes)} -> {len(despues)}")


if __name__ == "__main__":
    main()
