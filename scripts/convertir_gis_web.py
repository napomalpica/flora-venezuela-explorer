# -*- coding: utf-8 -*-
"""
Convierte los shapefiles de Parques Nacionales y Cuencas Hidrográficas
en data-fuentes/gis/ a GeoJSON ligeros en docs/data/ para el portal web.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GIS_DIR = ROOT / "data-fuentes" / "gis"
OUT_DIR = ROOT / "docs" / "data"

try:
    import geopandas as gpd
except ImportError:
    print("Falta geopandas. Instala con: pip install geopandas")
    sys.exit(1)

CAPAS = [
    (
        GIS_DIR / "parques_nacionales" / "parques_nacionales" / "230729_ANP_VEN_WGS84.shp",
        OUT_DIR / "parques_nacionales.geojson",
        0.002,
    ),
    (
        GIS_DIR / "cuencas_hidrograficas" / "241115_Cuencas_hidrograficas_WGS84.shp",
        OUT_DIR / "cuencas_hidrograficas.geojson",
        0.003,
    ),
]


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for shp_path, out_path, tol in CAPAS:
        if not shp_path.exists():
            print(f"[NO ENCONTRADO] {shp_path}")
            continue
        gdf = gpd.read_file(shp_path)
        if gdf.crs and gdf.crs.to_epsg() != 4326:
            gdf = gdf.to_crs(epsg=4326)

        gdf["geometry"] = gdf["geometry"].simplify(tol, preserve_topology=True)
        cols = [c for c in gdf.columns if c != "geometry"]
        print(f"\n=== {shp_path.name} ({len(gdf)} polígonos) ===")
        print("Columnas:", cols)
        print("Muestra fila 1:", gdf[cols].iloc[0].to_dict() if len(gdf) else {})

        gj = json.loads(gdf.to_json())
        with out_path.open("w", encoding="utf-8") as f:
            json.dump(gj, f, separators=(",", ":"), ensure_ascii=False)
        size_kb = out_path.stat().st_size / 1024
        print(f"-> Guardado en {out_path} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()