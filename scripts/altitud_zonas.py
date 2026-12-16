#!/usr/bin/env python3
"""Altitud real de cada zona del analizador → docs/explorador/data/altitud_zonas.json.

Las franjas de 200 m de celdas.json sirven para repartir superficies y especies, pero no para decir
hasta dónde llega una zona («de 0 a más de 4.600 m» en Mérida). Aquí se calcula, píxel a píxel del
SRTM de 1″ (franjas_srtm.py):
  mín   cota que deja por debajo 1 km² de la zona (o el 0,1 % si es menor): los píxeles más bajos
        son ruido del radar sobre agua y costas. Nunca por debajo de 0 m.
  med   mediana: la mitad de la superficie está por debajo.
  máx   cota más alta del SRTM; si la zona contiene una cumbre de data-curacion/cumbres.csv con
        altura medida mayor, vale la de la obra, que se cita (el radar recorta las cumbres estrechas).
Estados: el máximo del SRTM es el de relieve_estados.json (polígonos sin simplificar).

    python scripts/altitud_zonas.py
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import franjas_srtm

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
EXP = ROOT / "docs" / "explorador" / "data"
CUMBRES = ROOT / "data-curacion" / "cumbres.csv"
SALIDA = EXP / "altitud_zonas.json"

RUIDO_KM2 = 1.0
RUIDO_PCT = 0.001
TOL_CUMBRE = 0.005      # grados (~550 m): una cumbre en el límite es de las zonas de ambos lados
BASE, NBINS = -100, 5300
TIRA = 512

CAPAS = {   # tipo: (archivo, clave de la zona en el analizador)
    "estado": (EXP / "estados.geojson", lambda p, i: p["id"]),
    "up": (EXP / "paisajes.geojson", lambda p, i: p["unidad"]),
    "formacion": (DATA / "Altura_ecosistemas_estados_web.geojson", lambda p, i: p.get("ecosistema") or p.get("FV_VE")),
    "municipio": (EXP / "municipios.geojson", lambda p, i: p["id"]),
    "cuencas": (DATA / "cuencas_hidrograficas.geojson", lambda p, i: str(i)),
    "anp": (DATA / "parques_nacionales.geojson", lambda p, i: str(i)),
}


def leer_cumbres():
    out = []
    with open(CUMBRES, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if not (r["cita"].strip() and r["referencia"].strip()):
                raise SystemExit(f"[altitud_zonas] cumbre sin cita: {r['nombre']}")
            out.append({"nombre": r["nombre"], "altura": int(r["altura_m"]), "lon": float(r["lon"]), "lat": float(r["lat"]),
                        "estados": r["estados"].split(), "cita": r["cita"], "referencia": r["referencia"]})
    return out


def resumen(h, cotas):
    """[mín, mediana, máx] de un histograma de superficies (km²) por cota."""
    tot = float(h.sum())
    if tot <= 0:
        return None
    ac = np.cumsum(h)
    lo = cotas[int(np.searchsorted(ac, min(RUIDO_KM2, tot * RUIDO_PCT)))]
    med = cotas[min(len(cotas) - 1, int(np.searchsorted(ac, tot / 2)))]
    hi = cotas[int(np.nonzero(h)[0][-1])]
    return [max(0, int(lo)), max(0, int(med)), max(0, int(hi))]


def histogramas(geoms, solapan):
    """Superficie (km²) por metro de altitud de cada geometría, leyendo el SRTM por tiras."""
    import rasterio
    from rasterio.features import rasterize
    from rasterio.windows import Window
    from shapely.geometry import box
    from shapely.strtree import STRtree
    H = np.zeros((len(geoms), NBINS))
    arbol = STRtree(geoms)
    with rasterio.open(franjas_srtm.raster_por_bloques()) as d:
        T = d.transform
        for f in range(0, d.height, TIRA):
            n = min(TIRA, d.height - f)
            y1, y0 = T.f + f * T.e, T.f + (f + n) * T.e
            idx = [int(i) for i in arbol.query(box(d.bounds.left, y0, d.bounds.right, y1)) if not geoms[i].is_empty]
            if not idx:
                continue
            x0 = min(geoms[i].bounds[0] for i in idx); x1 = max(geoms[i].bounds[2] for i in idx)
            c0 = max(0, int((x0 - T.c) / T.a) - 1); c1 = min(d.width, int((x1 - T.c) / T.a) + 2)
            if c1 <= c0:
                continue
            w = Window(c0, f, c1 - c0, n)
            a = d.read(1, window=w)
            tw = d.window_transform(w)
            ok = (a > BASE) & (a < BASE + NBINS) & (a != (d.nodata if d.nodata is not None else 32767))
            lat = (y0 + y1) / 2
            km2 = (111.195 * abs(T.e)) * (111.195 * T.a * np.cos(np.radians(lat)))
            for grupo in ([[i] for i in idx] if solapan else [idx]):
                z = rasterize([(geoms[i], i + 1) for i in grupo], out_shape=a.shape, transform=tw, fill=0, dtype="int32")
                m = ok & (z > 0)
                if m.any():
                    k = (z[m].astype(np.int64) - 1) * NBINS + (a[m].astype(np.int64) - BASE)
                    b = np.bincount(k)
                    r = np.nonzero(b)[0]
                    H[r // NBINS, r % NBINS] += b[r] * km2
    return H


def generar(log=print):
    from shapely import make_valid, union_all
    from shapely.geometry import Point, shape
    cumbres = leer_cumbres()
    out = {"meta": {
        "fuente": "SRTM de 1″ (USGS 2014); cumbres medidas: data-curacion/cumbres.csv",
        "campos": ["mín", "mediana", "máx", "índice de la cumbre medida (si el máximo es el suyo)"],
        "cumbres": [{k: c[k] for k in ("nombre", "altura", "lon", "lat", "cita", "referencia")} for c in cumbres]}}

    def con_cumbre(r, dentro):
        c = max((i for i, x in enumerate(cumbres) if dentro(x) and x["altura"] > r[2]), key=lambda i: cumbres[i]["altura"], default=None)
        return r if c is None else [r[0], r[1], cumbres[c]["altura"], c]

    # Cota máxima exacta de cada estado (polígonos sin simplificar, build_relieve.py)
    est = json.loads((EXP / "relieve_estados.json").read_text(encoding="utf-8"))["estados"]
    cotas = BASE + np.arange(NBINS)
    for tipo, (ruta, clave) in CAPAS.items():
        partes = {}
        for i, ft in enumerate(json.loads(ruta.read_text(encoding="utf-8"))["features"]):
            if ft.get("geometry"):
                partes.setdefault(clave(ft.get("properties") or {}, i), []).append(make_valid(shape(ft["geometry"])))
        ks = [k for k in partes if k is not None]
        gs = [partes[k][0] if len(partes[k]) == 1 else union_all(partes[k]) for k in ks]
        H = histogramas(gs, solapan=tipo == "anp")
        out[tipo] = {}
        for k, g, h in zip(ks, gs, H):
            r = resumen(h, cotas)
            if r and tipo == "estado":
                r[2] = est[k]["max"]
                out[tipo][k] = con_cumbre(r, lambda x: k in x["estados"])
            elif r:
                out[tipo][str(k)] = con_cumbre(r, lambda x: g.distance(Point(x["lon"], x["lat"])) <= TOL_CUMBRE)
        if tipo == "estado":
            r = resumen(H.sum(axis=0), cotas)
            r[2] = max(e["max"] for e in est.values())
            out["pais"] = {"VE": con_cumbre(r, lambda x: True)}
        log(f"   altitud por zona, {tipo}: {len(out[tipo])} de {len(ks)}")
    SALIDA.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = generar()
    for s, r in sorted(o["estado"].items()):
        print(s, r)
    print("VE", o["pais"])
