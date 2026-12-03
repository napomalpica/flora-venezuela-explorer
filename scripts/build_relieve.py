"""
build_relieve.py — Relieve (DEM) para el Explorador.

Genera, a partir del modelo digital de elevación del proyecto (SRTM de 1
arcosegundo, USGS 2014, distribuido por el Geoportal de Provita):

1. docs/explorador/data/relieve_estados.json
   Estadísticas altitudinales por estado (sigla del Nuevo Catálogo):
   mínimo y máximo con su coordenada, media, mediana y percentiles 5/95
   ponderados por superficie, superficie con dato y sin dato, e histograma de
   superficie (km²) en intervalos de BIN m. Es la fuente de los límites del
   selector de altitud y de las superficies que muestra la web.

2. docs/explorador/data/dem/{z}/{x}/{y}.webp   (teselas de elevación)
   WebP sin pérdida, 256 px, Web Mercator. Codificación propia:
       elevación (m) = R*256 + G - 10000
       B = código de estado (1..N según meta.codigos; 0 = fuera de los estados;
           255 = sin dato de elevación)
   La web decodifica estos píxeles para colorear por altitud, resaltar un rango
   y mostrar la cota bajo el cursor. El estado de cada píxel se asigna con la
   MISMA regla que las estadísticas (centro del píxel dentro del polígono).

3. docs/explorador/data/sombreado/{z}/{x}/{y}.webp  (sombreado del relieve)
   Escala de grises con transparencia fuera del DEM. Solo visual.

Reglas metodológicas
--------------------
- Un píxel pertenece a un estado si su CENTRO cae dentro del polígono estatal
  (rasterio.features.rasterize, all_touched=False). Los polígonos son los de
  build_explorador_data.dissolve_states(): la misma definición de estado que
  usa el resto del explorador.
- Superficie de cada píxel: área elipsoidal WGS84 exacta de la celda
  latitud-longitud (varía con la latitud).
- El valor NoData del DEM (lagos, vacíos) no se rellena ni se interpola: se
  cuenta aparte como superficie sin dato.
- Las teselas son una representación remuestreada (promedio) para el mapa. Las
  cifras de la web salen SIEMPRE de relieve_estados.json, no de las teselas.

Uso
---
    pip install rasterio
    python scripts/build_relieve.py --dem "RUTA/ModelodeElevacion_SRTM_interp_WGS84.tif"

    Opciones útiles:
      --stats-overview N   lee las estadísticas desde la pirámide N (0 = ×2, 1 = ×4...).
                           Por defecto se usa la resolución completa (exacta).
      --zmax 10            zoom máximo de las teselas (10 ≈ 150 m/píxel).
      --solo-stats / --solo-teselas
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np

try:
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.features import rasterize
    from rasterio.transform import Affine
    from rasterio.warp import reproject
    from rasterio.windows import Window, from_bounds
except ImportError:  # pragma: no cover
    sys.exit("Falta rasterio (pip install rasterio)")

from shapely.geometry import box, mapping
from shapely.ops import transform as shp_transform

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_explorador_data as bed  # noqa: E402  (misma definición de estados)

ROOT = bed.ROOT
OUT = bed.OUT
DEFAULT_DEM = ROOT / "data-fuentes" / "gis" / "dem" / "ModelodeElevacion_SRTM_interp_WGS84" / "ModelodeElevacion_SRTM_interp_WGS84.tif"

BIN = 10                 # m, resolución del histograma
ELEV_FLOOR = -500        # m, límite inferior admitido (por debajo = error del DEM)
ELEV_CEIL = 6500         # m
ENC_OFFSET = 10000       # codificación de teselas: v = elev + 10000
B_NODATA = 255
TILE = 256
STRIP_ROWS = 1024

DEM_CITA = ("U.S. Geological Survey (USGS). 2014. Modelo digital de elevación de Venezuela de la misión SRTM "
            "(febrero de 2000), 1 arcosegundo (≈30 m). Capa ModelodeElevacion_SRTM_interp_WGS84, Geoportal de Provita: "
            "las áreas sin dato del radar se rellenaron por interpolación (gdal_fillnodata.py -md 200).")
# Debe coincidir con REFS.srtm.completa en docs/explorador/js/config.js (crédito de los metadatos: «USGS 2014»).

log = bed.log

# ---------------------------------------------------------------------------
# Geodesia
# ---------------------------------------------------------------------------
_A = 6378137.0
_F = 1 / 298.257223563
_E2 = _F * (2 - _F)
_E = math.sqrt(_E2)
_B2 = (_A * (1 - _F)) ** 2


def _q(phi):
    s = np.sin(phi)
    return s / (1 - _E2 * s * s) + (1 / (2 * _E)) * np.log((1 + _E * s) / (1 - _E * s))


def cell_area_km2(lat_top, lat_bot, dlon_deg):
    """Área elipsoidal (km²) de celdas lat-lon entre lat_bot y lat_top (arrays)."""
    q1 = _q(np.radians(lat_bot))
    q2 = _q(np.radians(lat_top))
    return np.abs(_B2 * np.radians(dlon_deg) / 2 * (q2 - q1)) / 1e6


# ---------------------------------------------------------------------------
# Lectura del DEM
# ---------------------------------------------------------------------------
def open_dem(path: Path, overview: int | None):
    if overview is None:
        return rasterio.open(path)
    return rasterio.open(path, overview_level=overview)


def check_dem(src):
    if src.crs is None or src.crs.to_epsg() != 4326:
        sys.exit(f"El DEM debe estar en WGS84 geográficas (EPSG:4326); tiene {src.crs}")
    if src.transform.b != 0 or src.transform.d != 0:
        sys.exit("El DEM no puede estar rotado.")


# ---------------------------------------------------------------------------
# 1. Estadísticas por estado
# ---------------------------------------------------------------------------
def state_stats(src, states: dict, codes: dict):
    T = src.transform
    nodata = src.nodata
    nb = (ELEV_CEIL - ELEV_FLOOR) // BIN
    n_st = len(codes) + 1
    hist = np.zeros(n_st * nb, dtype=np.float64)      # km² por estado × intervalo
    npix = np.zeros(n_st, dtype=np.int64)
    nodata_km2 = np.zeros(n_st)
    nodata_px = np.zeros(n_st, dtype=np.int64)
    out_of_range = np.zeros(n_st, dtype=np.int64)
    sum_w = np.zeros(n_st)
    vmin = np.full(n_st, np.iinfo(np.int32).max, dtype=np.int64)
    vmax = np.full(n_st, np.iinfo(np.int32).min, dtype=np.int64)
    pmin = [None] * n_st
    pmax = [None] * n_st

    xs = [g.bounds for g in states.values()]
    bx = (min(b[0] for b in xs), min(b[1] for b in xs), max(b[2] for b in xs), max(b[3] for b in xs))
    win = from_bounds(*bx, transform=T).round_offsets().round_lengths()
    c0 = max(0, int(win.col_off)); r0 = max(0, int(win.row_off))
    c1 = min(src.width, int(win.col_off + win.width) + 1); r1 = min(src.height, int(win.row_off + win.height) + 1)
    shapes = [(mapping(g), codes[s]) for s, g in states.items()]
    log(f"   ventana {c1 - c0} × {r1 - r0} píxeles · resolución {abs(T.a) * 3600:.3f}″ · NoData={nodata}")
    t0 = time.time()
    for rs in range(r0, r1, STRIP_ROWS):
        re_ = min(r1, rs + STRIP_ROWS)
        w = Window(c0, rs, c1 - c0, re_ - rs)
        wt = src.window_transform(w)
        a = src.read(1, window=w)
        lab = rasterize(shapes, out_shape=a.shape, transform=wt, fill=0, dtype="uint8", all_touched=False)
        if not lab.any():
            continue
        lat_top = T.f + T.e * np.arange(rs, re_)
        area_row = cell_area_km2(lat_top, lat_top + T.e, abs(T.a))   # (filas,)
        area = np.broadcast_to(area_row[:, None], a.shape)
        inside = lab > 0
        nd = inside & (a == nodata) if nodata is not None else np.zeros_like(inside)
        if nd.any():
            np.add.at(nodata_km2, lab[nd], area[nd])
            nodata_px += np.bincount(lab[nd], minlength=n_st)
        ok = inside & ~nd
        oor = ok & ((a < ELEV_FLOOR) | (a >= ELEV_CEIL))
        if oor.any():
            out_of_range += np.bincount(lab[oor], minlength=n_st)
            ok &= ~oor
        if not ok.any():
            continue
        L = lab[ok].astype(np.int64)
        V = a[ok].astype(np.int64)
        A_ = area[ok]
        npix += np.bincount(L, minlength=n_st)
        sum_w += np.bincount(L, weights=A_ * V, minlength=n_st)
        hist += np.bincount(L * nb + (V - ELEV_FLOOR) // BIN, weights=A_, minlength=n_st * nb)
        rr, cc = np.nonzero(ok)
        for code in np.unique(L):
            m = L == code
            v = V[m]
            i_lo, i_hi = int(np.argmin(v)), int(np.argmax(v))
            if v[i_lo] < vmin[code]:
                vmin[code] = v[i_lo]; pmin[code] = (rr[m][i_lo] + rs, cc[m][i_lo] + c0)
            if v[i_hi] > vmax[code]:
                vmax[code] = v[i_hi]; pmax[code] = (rr[m][i_hi] + rs, cc[m][i_hi] + c0)
        done = (re_ - r0) / (r1 - r0)
        if int(done * 10) != int(((rs - r0) / (r1 - r0)) * 10):
            log(f"   {done * 100:5.1f} % · {time.time() - t0:.0f} s")
    hist = hist.reshape(n_st, nb)

    def xy(rc):
        lon, lat = T * (rc[1] + 0.5, rc[0] + 0.5)
        return [round(lon, 5), round(lat, 5)]

    def pct(h, base, p):
        c = np.cumsum(h)
        k = int(np.searchsorted(c, p * c[-1]))
        return base + k * BIN  # límite inferior del intervalo de 10 m

    out = {}
    for s, code in codes.items():
        if npix[code] == 0:
            log(f"   [aviso] {s}: sin píxeles con dato")
            continue
        h = hist[code]
        i0 = (int(vmin[code]) - ELEV_FLOOR) // BIN
        i1 = (int(vmax[code]) - ELEV_FLOOR) // BIN
        hs = h[i0:i1 + 1]
        base = ELEV_FLOOR + i0 * BIN
        km2 = float(hs.sum())
        out[s] = {
            "min": int(vmin[code]), "max": int(vmax[code]),
            "min_xy": xy(pmin[code]), "max_xy": xy(pmax[code]),
            "media": round(float(sum_w[code] / km2), 1),
            "p05": pct(hs, base, 0.05), "p50": pct(hs, base, 0.50), "p95": pct(hs, base, 0.95),
            "km2": round(km2, 3),
            "km2_sin_dato": round(float(nodata_km2[code]), 3),
            "pix": int(npix[code]), "pix_sin_dato": int(nodata_px[code]),
            "pix_fuera_rango": int(out_of_range[code]),
            "h0": base,
            "h": [round(float(x), 4) for x in hs],
        }
    log(f"   estadísticas en {time.time() - t0:.0f} s")
    return out


# ---------------------------------------------------------------------------
# 2-3. Teselas
# ---------------------------------------------------------------------------
R_MERC = 6378137.0
HALF = math.pi * R_MERC


def lonlat_to_merc(lon, lat):
    x = np.radians(lon) * R_MERC
    y = R_MERC * np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))
    return x, y


def tile_bounds(z, x, y):
    n = 2 ** z
    size = 2 * HALF / n
    return (-HALF + x * size, HALF - (y + 1) * size, -HALF + (x + 1) * size, HALF - y * size)


def tile_range(bx, z):
    n = 2 ** z

    def tx(lon):
        return int((lon + 180) / 360 * n)

    def ty(lat):
        r = math.radians(lat)
        return int((1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * n)

    return range(tx(bx[0]), tx(bx[2]) + 1), range(ty(bx[3]), ty(bx[1]) + 1)


def hillshade(elev, cell_m, z_exag, az=315.0, alt=45.0):
    """Sombreado de Horn. elev con 1 píxel de margen; devuelve el interior."""
    e = elev * z_exag
    dzdx = ((e[:-2, 2:] + 2 * e[1:-1, 2:] + e[2:, 2:]) - (e[:-2, :-2] + 2 * e[1:-1, :-2] + e[2:, :-2])) / (8 * cell_m)
    dzdy = ((e[2:, :-2] + 2 * e[2:, 1:-1] + e[2:, 2:]) - (e[:-2, :-2] + 2 * e[:-2, 1:-1] + e[:-2, 2:])) / (8 * cell_m)
    slope = np.arctan(np.hypot(dzdx, dzdy))
    aspect = np.arctan2(dzdy, -dzdx)
    zen = math.radians(90 - alt)
    azr = math.radians(360 - az + 90)
    hs = np.cos(zen) * np.cos(slope) + np.sin(zen) * np.sin(slope) * np.cos(azr - aspect)
    return np.clip(hs, 0, 1)


def z_exaggeration(z):
    # Solo estético: a escala pequeña el relieve se aplana visualmente.
    return {4: 6, 5: 5, 6: 4, 7: 3, 8: 2.2, 9: 1.7}.get(z, 1.4)


def write_img(path: Path, arr, mode, lossless: bool):
    """WebP: sin pérdida para la elevación (se decodifica en la web), con pérdida
    controlada para el sombreado (solo visual)."""
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray(arr, mode)
    if lossless:
        im.save(path, "WEBP", lossless=True, method=6, exact=True)
    else:
        im.convert("RGBA").save(path, "WEBP", quality=72, alpha_quality=60, method=6)


def build_tiles(src, states: dict, codes: dict, zmin: int, zmax: int, out_dem: Path, out_hs: Path):
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 3857, always_xy=True).transform
    merc = {s: shp_transform(tr, g) for s, g in states.items()}
    xs = [g.bounds for g in states.values()]
    bx = (min(b[0] for b in xs), min(b[1] for b in xs), max(b[2] for b in xs), max(b[3] for b in xs))
    nodata = src.nodata
    n_tiles = 0
    bytes_dem = bytes_hs = 0
    t0 = time.time()
    for z in range(zmin, zmax + 1):
        size = 2 * HALF / 2 ** z
        px = size / TILE
        simp = {s: g.simplify(px * 0.25, preserve_topology=True) for s, g in merc.items()}
        xr, yr = tile_range(bx, z)
        nz = 0
        for x in xr:
            for y in yr:
                b = tile_bounds(z, x, y)
                tb = box(*b)
                shapes = [(mapping(g), codes[s]) for s, g in simp.items() if g.intersects(tb)]
                # rejilla con 1 píxel de margen (sombreado sin costuras)
                dst_T = Affine(px, 0, b[0] - px, 0, -px, b[3] + px)
                N = TILE + 2
                # ventana de lectura en el DEM (lon/lat del borde con margen)
                lon0 = math.degrees((b[0] - px) / R_MERC); lon1 = math.degrees((b[2] + px) / R_MERC)
                lat0 = math.degrees(2 * math.atan(math.exp((b[1] - px) / R_MERC)) - math.pi / 2)
                lat1 = math.degrees(2 * math.atan(math.exp((b[3] + px) / R_MERC)) - math.pi / 2)
                win = from_bounds(lon0, lat0, lon1, lat1, transform=src.transform)
                win = win.intersection(Window(0, 0, src.width, src.height)) if _overlaps(win, src) else None
                if win is None:
                    continue
                win = win.round_offsets().round_lengths()
                if win.width < 1 or win.height < 1:
                    continue
                # lectura decimada: como mucho ~4× la resolución de destino
                scale = max(1.0, min(win.width / (N * 4), win.height / (N * 4)))
                oh, ow = max(1, int(win.height / scale)), max(1, int(win.width / scale))
                a = src.read(1, window=win, out_shape=(oh, ow), resampling=Resampling.average if scale > 1 else Resampling.nearest)
                wt = src.window_transform(win) * Affine.scale(win.width / ow, win.height / oh)
                dst = np.full((N, N), nodata if nodata is not None else -32768, dtype=np.float32)
                reproject(a.astype(np.float32), dst, src_transform=wt, src_crs="EPSG:4326", src_nodata=nodata,
                          dst_transform=dst_T, dst_crs="EPSG:3857", dst_nodata=nodata, resampling=Resampling.average)
                valid = dst != nodata
                lab = rasterize(shapes, out_shape=(N, N), transform=dst_T, fill=0, dtype="uint8", all_touched=False) if shapes else np.zeros((N, N), np.uint8)
                if not valid[1:-1, 1:-1].any() and not lab[1:-1, 1:-1].any():
                    continue
                elev = np.where(valid, np.rint(dst), 0).astype(np.int32)
                # --- elevación codificada
                inner = (slice(1, -1), slice(1, -1))
                v = np.clip(elev[inner] + ENC_OFFSET, 0, 65535)
                rgb = np.zeros((TILE, TILE, 3), np.uint8)
                rgb[..., 0] = v >> 8
                rgb[..., 1] = v & 255
                bch = lab[inner].copy()
                bch[~valid[inner]] = B_NODATA
                rgb[..., 2] = bch
                p = out_dem / str(z) / str(x) / f"{y}.webp"
                write_img(p, rgb, "RGB", True); bytes_dem += p.stat().st_size
                # --- sombreado (relleno de NoData por el vecino válido más cercano solo
                #     para calcular pendientes; esos píxeles quedan transparentes)
                ef = _fill_nearest(elev.astype(np.float32), valid)
                lat_c = math.degrees(2 * math.atan(math.exp(((b[1] + b[3]) / 2) / R_MERC)) - math.pi / 2)
                cell_m = px * math.cos(math.radians(lat_c))
                hs = hillshade(ef, cell_m, z_exaggeration(z))
                la = np.zeros((TILE, TILE, 2), np.uint8)
                la[..., 0] = np.rint(hs * 255).astype(np.uint8)
                la[..., 1] = np.where(valid[inner], 255, 0)
                p = out_hs / str(z) / str(x) / f"{y}.webp"
                write_img(p, la, "LA", False); bytes_hs += p.stat().st_size
                n_tiles += 1; nz += 1
        log(f"   z{z}: {nz} teselas · {time.time() - t0:.0f} s")
    log(f"   {n_tiles} teselas · elevación {bytes_dem / 1e6:.1f} MB · sombreado {bytes_hs / 1e6:.1f} MB")
    return n_tiles


def _overlaps(win, src):
    return not (win.col_off >= src.width or win.row_off >= src.height or win.col_off + win.width <= 0 or win.row_off + win.height <= 0)


def _fill_nearest(a, valid):
    if valid.all() or not valid.any():
        return a
    from scipy import ndimage
    idx = ndimage.distance_transform_edt(~valid, return_distances=False, return_indices=True)
    return a[tuple(idx)]


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dem", type=Path, default=DEFAULT_DEM, help="GeoTIFF/VRT del DEM en EPSG:4326")
    ap.add_argument("--stats-overview", type=int, default=None, help="nivel de pirámide para las estadísticas (por defecto: resolución completa)")
    ap.add_argument("--tiles-overview", type=int, default=None, help="nivel de pirámide para las teselas (por defecto el 0 = ×2 si existe; basta hasta z10; -1 = resolución completa)")
    ap.add_argument("--zmin", type=int, default=4)
    ap.add_argument("--zmax", type=int, default=10)
    ap.add_argument("--solo-stats", action="store_true")
    ap.add_argument("--solo-teselas", action="store_true")
    ap.add_argument("--etiqueta-lectura", default=None, help="texto que describe cómo se leyó el DEM (se guarda en meta)")
    args = ap.parse_args()
    if not args.dem.exists():
        sys.exit(f"No existe el DEM: {args.dem}\nIndica la ruta con --dem.")

    t0 = time.time()
    log("Relieve · polígonos estatales (build_explorador_data.dissolve_states)...")
    states, names, _ = bed.dissolve_states(verbose=False)
    codes = {s: i + 1 for i, s in enumerate(sorted(states))}

    with rasterio.open(args.dem) as base:
        check_dem(base)
        base_res = abs(base.transform.a) * 3600
        ovs = base.overviews(1)

    if not args.solo_teselas:
        lvl = args.stats_overview
        log(f"1) Estadísticas por estado ({'resolución completa' if lvl is None else f'pirámide nivel {lvl}'})...")
        with open_dem(args.dem, lvl) as src:
            check_dem(src)
            res = abs(src.transform.a) * 3600
            st = state_stats(src, states, codes)
        lectura = args.etiqueta_lectura or (
            f"resolución completa ({res:.2f}″)" if lvl is None else
            f"pirámide ×{ovs[lvl] if lvl < len(ovs) else '?'} del DEM ({res:.2f}″, vecino más cercano según el DEM de origen)")
        meta = {
            "fuente": DEM_CITA,
            "archivo_dem": args.dem.name,
            "resolucion_origen_arcsec": round(base_res, 4),
            "resolucion_usada_arcsec": round(res, 4),
            "resolucion_usada_m_ecuador": round(res / 3600 * math.pi / 180 * 6378137, 1),
            "lectura": lectura,
            # exacta solo si se leyó a la resolución nativa del SRTM (1″), sin pirámides
            "exacta": lvl is None and abs(res - base_res) < 1e-6 and base_res <= 1.0001,
            "regla_pixel": "centro del píxel dentro del polígono estatal",
            "capa_estados": "data-fuentes/gis/Altura_UP_estados.geojson disuelto por sigla (build_explorador_data.dissolve_states)",
            "area": "elipsoidal WGS84 por celda",
            "bin_m": BIN,
            "histograma": "h[i] = km² con elevación en [h0 + i·bin_m, h0 + (i+1)·bin_m) m; elevaciones enteras",
            "percentiles": "p05/p50/p95 ponderados por superficie; se da el límite inferior del intervalo de bin_m m",
            "codigos": codes,
            "nombres": names,
            "generado": date.today().isoformat(),
        }
        doc = {"meta": meta, "estados": st}
        p = OUT / "relieve_estados.json"
        bed.dump_json(doc, p)
        for s in sorted(st):
            e = st[s]
            log(f"   {s}: {e['min']:>5}–{e['max']:>5} m · {e['km2']:>10,.0f} km² · sin dato {e['km2_sin_dato']:,.1f} km²")

    if not args.solo_stats:
        tlvl = args.tiles_overview if args.tiles_overview is not None else (0 if ovs else None)
        if tlvl is not None and tlvl < 0:
            tlvl = None
        log(f"2) Teselas z{args.zmin}–z{args.zmax} ({'resolución completa' if tlvl is None else f'pirámide nivel {tlvl}'})...")
        out_dem = OUT / "dem"; out_hs = OUT / "sombreado"
        with open_dem(args.dem, tlvl) as src:
            check_dem(src)
            n = build_tiles(src, states, codes, args.zmin, args.zmax, out_dem, out_hs)
            tres = abs(src.transform.a) * 3600
        xs = [g.bounds for g in states.values()]
        bnds = [round(min(b[0] for b in xs), 4), round(min(b[1] for b in xs), 4), round(max(b[2] for b in xs), 4), round(max(b[3] for b in xs), 4)]
        info = {"zmin": args.zmin, "zmax": args.zmax, "tile": TILE, "teselas": n, "bounds": bnds,
                "codificacion": {"elev": f"R*256+G-{ENC_OFFSET}", "B": "código de estado (meta.codigos de relieve_estados.json); 0 = fuera; 255 = sin dato"},
                "formato": "webp", "remuestreo": "promedio", "lectura": f"{tres:.2f}″ ({'resolución completa del archivo' if tlvl is None else f'pirámide nivel {tlvl}'})", "codigos": codes, "generado": date.today().isoformat()}
        (OUT / "dem").mkdir(parents=True, exist_ok=True)
        # elimina teselas de ejecuciones anteriores que ya no se generaron
        for d, keep in ((out_dem, ".webp"), (out_hs, ".webp")):
            for f in d.rglob("*.png"):
                f.unlink()
        (OUT / "dem" / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"Listo en {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
