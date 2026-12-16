# -*- coding: utf-8 -*-
"""
franjas_srtm.py
===============
Franjas de altitud de 200 m calculadas del SRTM de 1 arcosegundo (USGS 2014), en todo el país.
Decisión del autor (2026-12-16): sustituyen a las franjas de la capa nacional
(data-fuentes/gis/Altura_UP_estados.geojson), que en la Guayana solo recogía unos 3.100 de los
4.270 km² que el SRTM sitúa por encima de 1.600 m. De esa capa se conservan los límites de los estados y
de las unidades de paisaje, que no cambian.

1. Capa  data-fuentes/gis/franjas_srtm.geojson  (mismos campos que Altura_UP_estados.geojson: DN = base de
   la franja). La lee build_explorador_data.altitude_bands(). Método, por estado y unidad de paisaje:
   - elevación media en celdas de 3″ (~90 m; BLOQUE = 3 píxeles);
   - franja de 200 m; las manchas menores de MIN_CELDAS celdas (~0,1 km²) pasan a la vecina mayor;
   - contornos suavizados sin huecos ni solapes entre franjas (coverage_simplify) y recortados con el
     límite exacto del estado y la unidad;
   - donde el SRTM no tiene dato se usa la franja de la capa nacional.
2. franja_punto(lon, lat): franja del píxel del SRTM en una coordenada (None si no hay dato). La usa
   procesar_gbif.IndiceEspacialDEM, y con él calidad_gbif.py.

Uso:
  python scripts/franjas_srtm.py            # genera la capa si falta o si cambió alguna fuente
  python scripts/franjas_srtm.py --forzar
"""
from __future__ import annotations

import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GIS = ROOT / "data-fuentes" / "gis"
RASTER = GIS / "dem" / "ModelodeElevacion_SRTM_interp_WGS84" / "ModelodeElevacion_SRTM_interp_WGS84.tif"
CAPA_NACIONAL = GIS / "Altura_UP_estados.geojson"
SALIDA = GIS / "franjas_srtm.geojson"
RASTER_BLOQUES = RASTER.with_name(RASTER.stem + "_bloques.tif")   # copia por bloques de 512 × 512

ANCHO_M = 200
TECHO_M = 4600          # última franja: 4.600 m o más
BLOQUE = 3              # píxeles de 1″ por celda
MIN_CELDAS = 12         # ~0,1 km²
SUAVIZADO = 0.0012      # grados (~130 m)
MARGEN = 30             # celdas alrededor de la unidad, para que el borde no altere las franjas
VERSION = 1


def base_franja(m: float) -> int:
    return min(TECHO_M, max(0, int(m // ANCHO_M) * ANCHO_M))


def raster_por_bloques() -> Path:
    """Copia del SRTM guardada por bloques: el original va por filas enteras (54.978 píxeles) y leer un
    punto obligaba a descomprimir 512 filas. Mismos valores; se rehace si el original es más nuevo."""
    if not RASTER.exists():
        raise FileNotFoundError(f"[franjas_srtm] falta el modelo de elevación: {RASTER}")
    if not RASTER_BLOQUES.exists() or RASTER_BLOQUES.stat().st_mtime < RASTER.stat().st_mtime:
        import rasterio
        from rasterio.windows import Window
        tmp = RASTER_BLOQUES.with_suffix(".tmp.tif")
        with rasterio.open(RASTER) as o:
            perfil = {**o.profile, "driver": "GTiff", "tiled": True, "blockxsize": 512, "blockysize": 512,
                      "compress": "deflate", "predictor": 2, "zlevel": 1, "BIGTIFF": "IF_SAFER"}
            with rasterio.open(tmp, "w", **perfil) as d:
                for f in range(0, o.height, 512):
                    w = Window(0, f, o.width, min(512, o.height - f))
                    d.write(o.read(1, window=w), 1, window=w)
        tmp.replace(RASTER_BLOQUES)
    return RASTER_BLOQUES


_raster = None
_bloques: dict = {}


def franja_punto(lon: float, lat: float):
    """(mín, máx) de la franja de 200 m del píxel del SRTM, o None si no hay dato."""
    global _raster
    import rasterio
    from rasterio.windows import Window
    if _raster is None:
        _raster = rasterio.open(raster_por_bloques())
    col, fila = ~_raster.transform * (lon, lat)
    col, fila = math.floor(col), math.floor(fila)
    if not (0 <= col < _raster.width and 0 <= fila < _raster.height):
        return None
    k = (fila // 512, col // 512)
    if k not in _bloques:
        if len(_bloques) > 600:
            _bloques.clear()
        _bloques[k] = _raster.read(1, window=Window(k[1] * 512, k[0] * 512, min(512, _raster.width - k[1] * 512),
                                                    min(512, _raster.height - k[0] * 512)))
    v = float(_bloques[k][fila % 512, col % 512])
    if v == _raster.nodata or not -100 < v < 5100:
        return None
    a0 = base_franja(v)
    return a0, a0 + ANCHO_M


def _firma():
    return [VERSION, BLOQUE, MIN_CELDAS, SUAVIZADO] + [[p.name, p.stat().st_size, int(p.stat().st_mtime)] for p in (RASTER, CAPA_NACIONAL)]


def asegurar(forzar=False) -> Path:
    """Genera la capa si falta o si cambiaron las fuentes o el método."""
    if SALIDA.exists() and not forzar:
        with SALIDA.open(encoding="utf-8") as f:
            cab = f.readline()
        if json.dumps(_firma()) in cab:
            return SALIDA
    generar()
    return SALIDA


def generar():
    import numpy as np
    import rasterio
    import shapely
    from rasterio.features import rasterize, shapes, sieve
    from rasterio.transform import Affine
    from rasterio.windows import Window
    from shapely.geometry import MultiPolygon, mapping, shape

    t0 = time.time()
    with CAPA_NACIONAL.open(encoding="utf-8") as f:
        capa = json.load(f)["features"]
    grupos = defaultdict(list)
    for ft in capa:
        p = ft["properties"]
        if p.get("DN") is None or not ft.get("geometry"):
            continue
        clave = json.dumps({k: v for k, v in p.items() if k != "DN"}, ensure_ascii=False, sort_keys=True)
        grupos[clave].append((int(p["DN"]), shapely.make_valid(shape(ft["geometry"]))))

    def poligonal(g):
        if g.geom_type in ("Polygon", "MultiPolygon"):
            return g
        ps = [x for x in getattr(g, "geoms", []) if x.geom_type in ("Polygon", "MultiPolygon")]
        return shapely.union_all(ps) if ps else MultiPolygon()

    salida, sin_dato = [], 0
    with rasterio.open(RASTER) as r:
        for n, (clave, piezas) in enumerate(sorted(grupos.items()), 1):
            region = poligonal(shapely.union_all([g for _, g in piezas]))
            x0, y0, x1, y1 = region.bounds
            inv = ~r.transform
            c0, f0 = inv * (x0, y1)
            c1, f1 = inv * (x1, y0)
            # ventana alineada a la misma malla de celdas en todo el país
            c0 = max(0, math.floor(c0 / BLOQUE) - MARGEN) * BLOQUE
            f0 = max(0, math.floor(f0 / BLOQUE) - MARGEN) * BLOQUE
            c1 = min(r.width // BLOQUE, math.ceil(c1 / BLOQUE) + MARGEN) * BLOQUE
            f1 = min(r.height // BLOQUE, math.ceil(f1 / BLOQUE) + MARGEN) * BLOQUE
            T = r.transform * Affine.translation(c0, f0) * Affine.scale(BLOQUE)
            a = r.read(1, window=Window(c0, f0, c1 - c0, f1 - f0)).astype("float32")
            malo = (a <= -100) | (a >= 5100)
            if r.nodata is not None:
                malo |= a == r.nodata
            a[malo] = 0
            h, w = a.shape[0] // BLOQUE, a.shape[1] // BLOQUE
            suma = a.reshape(h, BLOQUE, w, BLOQUE).sum(axis=(1, 3))
            buenos = (~malo).reshape(h, BLOQUE, w, BLOQUE).sum(axis=(1, 3))
            media = np.where(buenos > 0, suma / np.maximum(buenos, 1), 0)
            b = np.clip(media // ANCHO_M, 0, TECHO_M // ANCHO_M).astype("uint8")
            if (buenos == 0).any():
                nac = rasterize([(g, dn // ANCHO_M) for dn, g in piezas], out_shape=b.shape, transform=T, fill=0, dtype="uint8")
                dentro = rasterize([(region, 1)], out_shape=b.shape, transform=T, fill=0, dtype="uint8")
                sin_dato += int(((buenos == 0) & (dentro == 1)).sum())
                b = np.where(buenos == 0, nac, b).astype("uint8")
            if b.size > MIN_CELDAS:
                b = sieve(b, MIN_CELDAS, connectivity=4)
            geoms, vals = [], []
            for g, v in shapes(b, transform=T, connectivity=4):
                geoms.append(shape(g)); vals.append(int(v))
            geoms = shapely.coverage_simplify(np.array(geoms), SUAVIZADO)
            toca = shapely.intersects(geoms, region) if len(geoms) < 2000 else shapely.intersects(geoms, shapely.box(x0, y0, x1, y1))
            por_franja = defaultdict(list)
            for g, v, t in zip(geoms, vals, toca):
                if t:
                    por_franja[v].append(g)
            props = json.loads(clave)
            for v, gs in sorted(por_franja.items()):
                g = poligonal(shapely.intersection(shapely.union_all(gs), region))
                if g.is_empty:
                    continue
                g = shapely.set_precision(g, 1e-6)
                salida.append({"type": "Feature", "properties": {**props, "DN": v * ANCHO_M}, "geometry": mapping(g)})
            print(f"  {n}/{len(grupos)} {props.get('name')} · {(props.get('Subregión') or '')[:50]}: {len(por_franja)} franjas, "
                  f"{len(geoms):,} manchas ({time.time() - t0:.0f} s)", flush=True)
    with SALIDA.open("w", encoding="utf-8") as f:
        f.write('{"type": "FeatureCollection", "firma": ' + json.dumps(_firma()) + ', "features": [\n')
        f.write(",\n".join(json.dumps(x, ensure_ascii=False) for x in salida))
        f.write("\n]}\n")
    print(f"[franjas_srtm] {len(salida)} franjas en {len(grupos)} unidades; celdas de 3″ sin dato del SRTM: {sin_dato:,} "
          f"→ {SALIDA.relative_to(ROOT)} ({SALIDA.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    asegurar("--forzar" in sys.argv)
