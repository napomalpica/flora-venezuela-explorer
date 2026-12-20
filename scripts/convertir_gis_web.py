# -*- coding: utf-8 -*-
"""
Convierte los shapefiles de Parques Nacionales y Cuencas Hidrográficas
en data-fuentes/gis/ a GeoJSON ligeros en docs/data/ para el portal web.

Los nombres de cuenca con errata en la capa original se corrigen con
data-curacion/nombres_cuencas.csv. Para aplicar solo esos nombres, sin volver a
convertir las capas: python scripts/convertir_gis_web.py --nombres
Después: python scripts/build_explorador_data.py --pasos areas,celdas
"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GIS_DIR = ROOT / "data-fuentes" / "gis"
OUT_DIR = ROOT / "docs" / "data"

CUENCAS = OUT_DIR / "cuencas_hidrograficas.geojson"
NOMBRES = ROOT / "data-curacion" / "nombres_cuencas.csv"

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


def corregir_nombres_cuencas():
    """Aplica nombres_cuencas.csv al GeoJSON publicado; se detiene si un nombre no corresponde a una única cuenca."""
    with NOMBRES.open(encoding="utf-8-sig", newline="") as fh:
        filas = list(csv.DictReader(l for l in fh if not l.startswith("#")))
    gj = json.loads(CUENCAS.read_text(encoding="utf-8"))
    for r in filas:
        hay = [f for f in gj["features"] if f["properties"]["Nombre"] in (r["nombre_capa"], r["nombre"])]
        if len(hay) != 1:
            raise SystemExit(f"nombres_cuencas.csv: «{r['nombre_capa']}» corresponde a {len(hay)} cuencas")
        hay[0]["properties"]["Nombre"] = r["nombre"]
    CUENCAS.write_text(json.dumps(gj, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"Nombres de cuenca corregidos: {len(filas)}")


def main():
    if "--nombres" in sys.argv:
        corregir_nombres_cuencas()
        return
    try:
        import geopandas as gpd
    except ImportError:
        sys.exit("Falta geopandas. Instala con: pip install geopandas")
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
    corregir_nombres_cuencas()


if __name__ == "__main__":
    main()