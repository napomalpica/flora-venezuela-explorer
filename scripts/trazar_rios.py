# -*- coding: utf-8 -*-
"""
trazar_rios.py: lugares de las obras que son un río o su cuenca y que ninguna capa delimita bien.

La capa original de cuencas llama «Icabarú» a un polígono de Guyana (corregido: nombres_cuencas.csv) y «Orinoco» a un tramo de 4.000 km² junto a
Puerto Ayacucho; su «Guainía» no llega al río. Aquí se trazan con el modelo de elevación (SRTM, USGS 2014) y el
límite de estados, y se escriben en data-curacion/lugares_trazados.geojson, que lee lugares_obras.py
(«trazado:<nombre>»). Son zonas aproximadas para situar citas, no cartografía hidrográfica.

  - Río Orinoco: cauce seguido aguas abajo sobre el SRTM desde su nacimiento hasta
    Barrancas y, en el delta, por el Río Grande hasta Boca Grande, con una franja de
    ANCHO_KM a cada lado, separado por estado.
  - Río Guainía: en Venezuela es el tramo fronterizo con Colombia, desde donde el límite alcanza el río hasta la
    boca del Casiquiare; la misma franja, solo del lado venezolano.
  - Cuenca del Icabarú: terreno que drena al punto donde el río entra en el Caroní.
  - Los demás ríos, caños y sierras: data-curacion/lugares_mapa.csv, leídos en el mapa topográfico del propio libro
    (Huber & Berry 1995).

Control: cada trazado debe pasar cerca de los sitios conocidos de CONTROL (se detiene si no).
Uso: python scripts/trazar_rios.py
"""
import csv
import heapq
import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import shapes
from rasterio.windows import from_bounds
from shapely.geometry import LineString, Point, box, mapping, shape
from shapely.ops import substring, unary_union

from asignar_poligonos_regionales import ESTADOS_GJ
from calidad_gbif import RUTA_DEM_RASTER

ROOT = Path(__file__).resolve().parents[1]
SALIDA = ROOT / "data-curacion" / "lugares_trazados.geojson"
MAPA = ROOT / "data-curacion" / "lugares_mapa.csv"
PASO = 12          # celdas de 30 m agrupadas (≈ 370 m); vale el mínimo, que conserva el cauce
ANCHO_KM = 5       # franja a cada lado: las localidades de ribera y el error del trazado caben en ella
KM = 1 / 111.0
NACIMIENTO_ORINOCO, BOCA_ORINOCO = (2.33, -63.37), (8.62, -60.55)
DELTA = [(8.55, -61.85), (8.58, -60.99), BOCA_ORINOCO]   # Río Grande: Santa Catalina, Curiapo y la boca, en línea recta
GUAINIA = ((2.79, -67.84), (1.97, -67.12))      # llegada del límite al río y boca del Casiquiare
ICABARU_RIO, ICABARU_BOCA = (4.32, -61.75), (4.75, -62.25)
# (lat, lon) de poblaciones a orillas del río, aguas abajo
CONTROL = {
    "Río Orinoco": [(3.17, -65.55), (4.05, -67.70), (5.66, -67.63), (7.64, -66.17), (8.14, -63.55), (8.37, -62.65), (8.70, -62.20)],
    "Río Guainía": [(2.75, -67.57)],            # Maroa
    "Cuenca del Icabarú": [(4.33, -61.75), (4.38, -61.63), (4.27, -61.80)],   # Icabarú, río Samay, boca del Uaiparú
}


def dem(sur, norte, oeste, este):
    """Mínimo del SRTM por bloque de PASO × PASO; nan sin datos. → matriz, transformación."""
    with rasterio.open(RUTA_DEM_RASTER) as d:
        w = from_bounds(oeste, sur, este, norte, d.transform).round_offsets().round_lengths()
        h, a = int(w.height) // PASO, int(w.width) // PASO
        out = np.full((h, a), np.nan, dtype="float32")
        t = d.window_transform(w)
        for i in range(h):
            fila = d.read(1, window=rasterio.windows.Window(w.col_off, w.row_off + i * PASO, a * PASO, PASO)).astype("float32")
            fila[fila >= d.nodata] = np.inf
            m = fila.reshape(PASO, a, PASO).min(axis=(0, 2))
            out[i] = np.where(np.isinf(m), np.nan, m)
    return out, t * t.scale(PASO, PASO)


def drenaje(z, semillas):
    """Inundación por prioridad desde las semillas: por dónde sale el agua de cada celda y el orden de llegada."""
    h, a = z.shape
    plano = np.where(np.isnan(z), np.inf, z).ravel()
    baja = np.full(plano.size, -1, dtype="int64")
    visto = np.isinf(plano)
    cola, orden, n = [], [], 0
    for s in semillas:
        visto[s] = True
        heapq.heappush(cola, (plano[s], n, s)); n += 1
    while cola:
        alt, _, c = heapq.heappop(cola)
        orden.append(c)
        f, k = divmod(c, a)
        for df in (-1, 0, 1):
            for dk in (-1, 0, 1):
                ff, kk = f + df, k + dk
                if (df or dk) and 0 <= ff < h and 0 <= kk < a:
                    v = ff * a + kk
                    if not visto[v]:
                        visto[v] = True
                        baja[v] = c
                        heapq.heappush(cola, (max(alt, plano[v]), n, v)); n += 1
    return baja, orden


def celda(t, z, latlon, radio=6):
    """Celda más baja cerca del punto (el cauce)."""
    k, f = ~t * (latlon[1], latlon[0])
    f, k = int(f), int(k)
    v = z[max(0, f - radio):f + radio + 1, max(0, k - radio):k + radio + 1]
    i, j = np.unravel_index(np.nanargmin(v), v.shape)
    return (max(0, f - radio) + i) * z.shape[1] + max(0, k - radio) + j


def lonlat(t, a, c):
    f, k = divmod(int(c), a)
    return t * (k + .5, f + .5)


def orinoco():
    """Por tramos entre poblaciones ribereñas: en las llanuras y el delta el SRTM solo no distingue el cauce principal."""
    pasos, ruta = [NACIMIENTO_ORINOCO, *CONTROL["Río Orinoco"]], []
    ini = None
    for p, q in zip(pasos, pasos[1:]):
        m = 0.7
        z, t = dem(max(0.65, min(p[0], q[0]) - m), max(p[0], q[0]) + m, min(p[1], q[1]) - m, min(-59.8, max(p[1], q[1]) + m))
        fin = celda(t, z, q, 12)
        baja, _ = drenaje(z, [fin])
        k, f = ~t * (ini[0], ini[1]) if ini else (0, 0)
        c = int(f) * z.shape[1] + int(k) if ini else celda(t, z, p)
        while c >= 0:
            ruta.append(lonlat(t, z.shape[1], c)); c = baja[c]
        ini = ruta[-1]
    return LineString(ruta + [(lo, la) for la, lo in DELTA]).simplify(0.004)


def red():
    """Drenaje de toda la Guayana: celda de salida, orden de inundación y celdas aguas arriba."""
    z, t = dem(0.65, 8.9, -68.2, -59.8)
    h, a = z.shape
    hueco = np.isnan(z)
    orilla = np.zeros(z.shape, bool); orilla[[0, -1]] = True; orilla[:, [0, -1]] = True
    for d in (1, -1):
        for eje in (0, 1):
            orilla |= np.roll(hueco, d, eje)
    baja, orden = drenaje(z, np.flatnonzero((orilla & ~hueco).ravel()))
    acum = (~hueco).ravel().astype("float64")
    for c in reversed(orden):
        if baja[c] >= 0:
            acum[baja[c]] += acum[c]
    return z, t, baja, orden, acum


def cuenca(nombre, rio, boca, R, radio_rio=14, radio_boca=0.14):
    """Terreno que drena al río hasta su boca. `rio`: un punto de su curso; `boca`: donde entra en otro río.

    Desde el punto (la celda con más agua a unos 5 km) se baja por el cauce, y la boca es la confluencia con el mayor
    salto de caudal a menos de ~15 km de la que se lee en el mapa."""
    z, t, baja, orden, acum = R
    h, a = z.shape
    k, f = ~t * (rio[1], rio[0]); f, k = int(f), int(k)
    A = acum.reshape(h, a)
    v = A[f - radio_rio:f + radio_rio + 1, k - radio_rio:k + radio_rio + 1]
    i, j = np.unravel_index(v.argmax(), v.shape)
    c = (f - radio_rio + i) * a + k - radio_rio + j
    mejor, salto = None, 1.0
    while baja[c] >= 0:
        if Point(lonlat(t, a, c)).distance(Point(boca[::-1])) < radio_boca and acum[baja[c]] / acum[c] > salto:
            mejor, salto = c, acum[baja[c]] / acum[c]
        c = baja[c]
    if mejor is None:
        if Point(lonlat(t, a, c)).distance(Point(boca[::-1])) > 2 * radio_boca:
            raise SystemExit(f"trazar_rios.py: {nombre}: el cauce no pasa por la boca {boca}")
        mejor = c   # desemboca en el borde del modelo (río fronterizo o mar)
    dentro = np.zeros(z.size, "uint8"); dentro[mejor] = 1
    for c in orden:                       # la inundación visita cada celda después de aquella a la que drena
        if baja[c] >= 0 and dentro[baja[c]]:
            dentro[c] = 1
    g = unary_union([shape(s) for s, v in shapes(dentro.reshape(h, a), transform=t) if v == 1])
    print(f"    boca {lonlat(t, a, mejor)[1]:.2f} {lonlat(t, a, mejor)[0]:.2f}, caudal ×{salto:.1f}")
    return g.simplify(0.004).buffer(0)


def sierra(sur_oeste, norte_este, altitud):
    """Terreno por encima de `altitud` dentro del rectángulo, sin manchas de menos de 20 km²."""
    z, t = dem(sur_oeste[0], norte_este[0], sur_oeste[1], norte_este[1])
    m = (np.nan_to_num(z, nan=-1) >= altitud).astype("uint8")
    g = unary_union([shape(s) for s, v in shapes(m, transform=t) if v == 1]).buffer(0.004).buffer(-0.004)
    partes = [p for p in getattr(g, "geoms", [g]) if p.area * 12300 > 20]
    return unary_union([type(p)(p.exterior, [h for h in p.interiors if type(p)(h).area * 12300 > 5]) for p in partes]).simplify(0.004).buffer(0)


def main():
    est = {f["properties"]["id"]: shape(f["geometry"]).buffer(0) for f in json.loads(Path(ESTADOS_GJ).read_text(encoding="utf-8"))["features"]}
    feats = []

    def add(nombre, g, metodo, control):
        for la, lo in CONTROL[control]:
            if Point(lo, la).distance(control_geom[control]) > ANCHO_KM * KM:
                raise SystemExit(f"trazar_rios.py: {control} no pasa por {la}, {lo} (a {Point(lo, la).distance(control_geom[control]) / KM:.1f} km)")
        print(f"  {nombre}: {g.area * 12300:,.0f} km²")
        feats.append({"type": "Feature", "properties": {"nombre": nombre, "metodo": metodo}, "geometry": mapping(g)})

    control_geom = {}
    rio = control_geom["Río Orinoco"] = orinoco()
    print(f"  Orinoco: {rio.length * 111:,.0f} km trazados")
    for s in ("AM", "BO", "DA"):
        add(f"Río Orinoco ({s})", rio.buffer(ANCHO_KM * KM).intersection(est[s]).simplify(0.003).buffer(0),
            f"cauce sobre SRTM, franja de {ANCHO_KM} km", "Río Orinoco")
    # Corredor ribereño del bajo Orinoco, con sus dos orillas: recuadro que imprimen Díaz & Rosales (2006, PDF p. 3)
    add("Bajo Orinoco (El Almacén - Punta Cabriales)",
        rio.buffer(ANCHO_KM * KM).intersection(unary_union([est[s] for s in ("AN", "BO", "DA", "MO")]))
        .intersection(box(-64.0, 7.83333, -62.33333, 8.6)).simplify(0.003).buffer(0),
        f"cauce sobre SRTM, franja de {ANCHO_KM} km, entre 7°50'-8°36' N y 62°20'-64°00' O", "Río Orinoco")
    am = max(getattr(est["AM"], "geoms", [est["AM"]]), key=lambda x: x.area)
    borde = LineString(am.exterior.coords)
    d0, d1 = sorted(borde.project(Point(lo, la)) for la, lo in GUAINIA)
    tramo = min((substring(borde, d0, d1), LineString(list(substring(borde, d1, borde.length).coords) + list(substring(borde, 0, d0).coords))), key=lambda x: x.length)
    control_geom["Río Guainía"] = tramo
    add("Río Guainía", tramo.buffer(ANCHO_KM * KM).intersection(est["AM"]).simplify(0.003).buffer(0),
        f"límite de Amazonas a lo largo del río, franja de {ANCHO_KM} km", "Río Guainía")
    R = red()
    g = control_geom["Cuenca del Icabarú"] = cuenca("Icabarú", ICABARU_RIO, ICABARU_BOCA, R)
    add("Cuenca del Icabarú", g.intersection(est["BO"]).buffer(0), "cuenca sobre SRTM hasta su boca en el Caroní", "Cuenca del Icabarú")
    with MAPA.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(l for l in fh if not l.startswith("#")):
            pts = [tuple(map(float, p.split())) for p in r["coordenadas"].split(";")]
            if r["tipo"] == "cuenca":
                g = cuenca(r["nombre"], *pts, R)
            elif r["tipo"] == "linea":
                g = LineString([(lo, la) for la, lo in pts]).buffer(float(r["valor"]) * KM)
            elif r["tipo"] == "sierra":
                g = sierra(*pts, float(r["valor"]))
            else:
                raise SystemExit(f"lugares_mapa.csv: tipo desconocido: {r['tipo']}")
            g = g.intersection(unary_union([est[e] for e in r["estados"].split()])).buffer(0)
            if g.is_empty:
                raise SystemExit(f"lugares_mapa.csv: {r['nombre']} no cae en {r['estados']}")
            print(f"  {r['nombre']}: {g.area * 12300:,.0f} km²")
            feats.append({"type": "Feature", "properties": {"nombre": r["nombre"], "metodo": f"{r['tipo']} (lugares_mapa.csv)"}, "geometry": mapping(g)})
    SALIDA.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False,
                                 default=float).replace('}}, {"type"', '}},\n{"type"') + "\n", encoding="utf-8")
    print(f"Escrito {SALIDA.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
