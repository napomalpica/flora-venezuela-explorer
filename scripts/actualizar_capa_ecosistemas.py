# -*- coding: utf-8 -*-
"""
Convierte data-fuentes/gis/ecosistemas/101231_Formaciones_vegetales_2010_WGS84.shp
a docs/data/Altura_ecosistemas_estados_web.geojson reparando geometrías y conservando
las claves de atributos esperadas por analizador.js y generar_detalle_fichas.py.
"""

import json
import shutil
from pathlib import Path
import geopandas as gpd

ROOT = Path(__file__).resolve().parent.parent
SHP_PATH = ROOT / "data-fuentes" / "gis" / "ecosistemas" / "101231_Formaciones_vegetales_2010_WGS84.shp"
OUT_PATH = ROOT / "docs" / "data" / "Altura_ecosistemas_estados_web.geojson"
BAK_PATH = ROOT / "data-fuentes" / "_respaldos" / "Altura_ecosistemas_estados_web.geojson.bak"   # nunca en docs/, que se publica


def detect_existing_key():
    """Detecta qué nombre de columna usaba el GeoJSON anterior para mantener 100% compatibilidad."""
    if not OUT_PATH.exists():
        return None
    try:
        gj = json.loads(OUT_PATH.read_text(encoding="utf-8"))
        feats = gj.get("features") or []
        if feats:
            props = feats[0].get("properties") or {}
            print("Claves del GeoJSON anterior:", list(props.keys()))
            for k in props.keys():
                if any(w in k.lower() for w in ("eco", "form", "fv_", "veg", "nom", "tipo", "cat")):
                    return k
    except Exception as e:
        print("No se pudo leer el GeoJSON anterior:", e)
    return None


def main():
    if not SHP_PATH.exists():
        raise FileNotFoundError(f"No se encontró {SHP_PATH}")

    old_key = detect_existing_key()

    # Respaldo de seguridad del archivo anterior
    if OUT_PATH.exists() and not BAK_PATH.exists():
        BAK_PATH.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(OUT_PATH, BAK_PATH)
        print(f"[Respaldo creado] {BAK_PATH.name}")

    gdf = gpd.read_file(SHP_PATH)
    if gdf.crs and gdf.crs.to_epsg() != 4326:
        gdf = gdf.to_crs(epsg=4326)

    # Limpiar nulos y reparar geometrías inválidas
    gdf["FV_VE"] = gdf["FV_VE"].fillna("Sin clasificar").astype(str).str.strip()
    gdf["geometry"] = gdf["geometry"].buffer(0)

    # Disolver por formación vegetal para garantizar polígonos sin duplicados
    gdf = gdf.dissolve(by="FV_VE", as_index=False)

    # Simplificación ligera para rendimiento web manteniendo fidelidad topológica
    gdf["geometry"] = gdf["geometry"].simplify(0.0015, preserve_topology=True)
    gdf["geometry"] = gdf["geometry"].buffer(0)

    # Mantener compatibilidad directa con las claves que lean analizador.js y generar_detalle_fichas.py
    gdf["ecosistema"] = gdf["FV_VE"]
    if old_key and old_key not in gdf.columns:
        gdf[old_key] = gdf["FV_VE"]

    gj = json.loads(gdf.to_json())
    OUT_PATH.write_text(json.dumps(gj, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")

    size_kb = OUT_PATH.stat().st_size / 1024
    print(f"\n[OK] Nueva capa generada: {OUT_PATH.name} ({size_kb:.1f} KB)")
    print(f"     Formaciones incluidas ({len(gdf)}):")
    for nom in sorted(gdf["FV_VE"].tolist()):
        print(f"       - {nom}")


if __name__ == "__main__":
    main()