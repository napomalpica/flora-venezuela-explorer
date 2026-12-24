"""
geo_utils.py — Utilidades geograficas de solo lectura para validacion de localidades y centroides
(estados.geojson, municipios.geojson, SRTM DEM, ocurrencias_gps.json, lugares_obras.csv).
"""
import csv
import json
import math
import os
import re
import unicodedata
from shapely.geometry import shape, Point
from shapely.ops import unary_union
from shapely.prepared import prep

BASE = r"C:\proyectos\portal_web_flora_venezuela"
RUTA_ESTADOS = os.path.join(BASE, "docs", "explorador", "data", "estados.geojson")
RUTA_MUNICIPIOS = os.path.join(BASE, "docs", "explorador", "data", "municipios.geojson")
RUTA_DEM = os.path.join(BASE, "data-fuentes", "gis", "dem", "ModelodeElevacion_SRTM_interp_WGS84",
                        "ModelodeElevacion_SRTM_interp_WGS84.tif")
RUTA_GPS = os.path.join(BASE, "docs", "data", "ocurrencias_gps.json")
RUTA_FLORA = os.path.join(BASE, "docs", "data", "flora.json")
RUTA_LUGARES_OBRAS = os.path.join(BASE, "data-curacion", "lugares_obras.csv")
RUTA_LUGARES_MAPA = os.path.join(BASE, "data-curacion", "lugares_mapa.csv")

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(min(1.0, math.sqrt(a)))

class GeoValidator:
    def __init__(self):
        with open(RUTA_ESTADOS, encoding="utf-8") as f:
            est_gj = json.load(f)
        with open(RUTA_MUNICIPIOS, encoding="utf-8") as f:
            mun_gj = json.load(f)

        self.estados = {}
        self.estados_prep = {}
        self.centroids = []
        all_est = []
        for feat in est_gj["features"]:
            g = shape(feat["geometry"])
            all_est.append(g)
            p = feat["properties"]
            sid = p.get("id", "")
            nom = p.get("name", p.get("nombre", sid))
            self.estados[sid] = (nom, g)
            self.estados_prep[sid] = prep(g)
            c = g.centroid
            self.centroids.append(("estado", sid, nom, c.y, c.x))

        pais_c = unary_union(all_est).centroid
        self.centroids.append(("pais", "VE", "Venezuela", pais_c.y, pais_c.x))

        self.municipios = []
        for feat in mun_gj["features"]:
            g = shape(feat["geometry"])
            p = feat["properties"]
            mid = p.get("id", "")
            nom = p.get("name", p.get("nombre", mid))
            est = p.get("estado", "")
            self.municipios.append((mid, nom, est, g, prep(g)))
            c = g.centroid
            self.centroids.append(("municipio", mid, f"{nom} ({est})", c.y, c.x))

        self._raster = None
        if os.path.exists(RUTA_DEM):
            import rasterio
            self._raster = rasterio.open(RUTA_DEM)

        # Load existing species GPS points
        with open(RUTA_FLORA, encoding="utf-8") as f:
            flora = json.load(f)
        powo_idx = next(i for i, v in enumerate(flora["species"][0]) if isinstance(v, str) and re.match(r"^\d+-\d+$", v))
        self.powo_to_sid = {s[powo_idx]: s[0] for s in flora["species"]}
        with open(RUTA_GPS, encoding="utf-8") as f:
            gps = json.load(f)
        self.sp_points = {}
        for sid, la, lo, src, cnt in gps["points"]:
            self.sp_points.setdefault(sid, []).append((la, lo))

    def estado_de_punto(self, lat, lon):
        pt = Point(lon, lat)
        for sid, (nom, g) in self.estados.items():
            if self.estados_prep[sid].covers(pt):
                return sid, nom
        # Check within 0.5 km of border/coast
        best = None
        for sid, (nom, g) in self.estados.items():
            d = g.distance(pt) * 111.32
            if d <= 0.5 and (best is None or d < best[0]):
                best = (d, sid, nom)
        if best:
            return best[1], best[2]
        return None, None

    def municipio_de_punto(self, lat, lon):
        pt = Point(lon, lat)
        for mid, nom, est, g, pg in self.municipios:
            if pg.covers(pt):
                return mid, nom, est
        return None, None, None

    def centroide_cercano(self, lat, lon, max_km=2.5):
        hits = []
        for tipo, cod, nom, cla, clo in self.centroids:
            if abs(lat - cla) > 0.04 or abs(lon - clo) > 0.04:
                continue
            d = haversine_km(lat, lon, cla, clo)
            if d <= max_km:
                hits.append({"tipo": tipo, "codigo": cod, "nombre": nom,
                             "dist_km": round(d, 3), "c_lat": round(cla, 5), "c_lon": round(clo, 5)})
        hits.sort(key=lambda x: x["dist_km"])
        return hits

    def elevacion_dem(self, lat, lon, radio_m=1000):
        if not self._raster:
            return None
        import numpy as np
        from rasterio.windows import from_bounds, Window
        r_deg = max(0.001, radio_m / 111320.0)
        lienzo = Window(0, 0, self._raster.width, self._raster.height)
        try:
            w = from_bounds(lon - r_deg, lat - r_deg, lon + r_deg, lat + r_deg, self._raster.transform).intersection(lienzo)
            w = Window(int(w.col_off), int(w.row_off), max(1, int(round(w.width))), max(1, int(round(w.height))))
            a = self._raster.read(1, window=w).astype(float)
            if self._raster.nodata is not None:
                a[a == self._raster.nodata] = np.nan
            if np.isfinite(a).any():
                return {"min": round(float(np.nanmin(a))), "median": round(float(np.nanmedian(a))), "max": round(float(np.nanmax(a)))}
        except Exception:
            pass
        return None

    def existe_punto_especie_cerca(self, powo_id, lat, lon, km=1.0):
        sid = self.powo_to_sid.get(powo_id)
        if not sid or sid not in self.sp_points:
            return False
        for la, lo in self.sp_points[sid]:
            if haversine_km(lat, lon, la, lo) < km:
                return True
        return False

    def es_redondeada_medio_grado(self, lat, lon):
        return abs(lat * 2 - round(lat * 2)) < 1e-4 and abs(lon * 2 - round(lon * 2)) < 1e-4

    def close(self):
        if self._raster:
            self._raster.close()
