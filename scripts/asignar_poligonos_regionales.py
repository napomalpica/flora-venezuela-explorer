# -*- coding: utf-8 -*-
"""
Asigna polígonos oficiales de Áreas Naturales Protegidas (Parques Nacionales, Monumentos
Naturales, etc.) y Cuencas Hidrográficas a las obras de catalogo_obras.csv dentro de
docs/data/zonas_regionales.geojson.

Solo se escriben los enlaces revisados de MAPEO_MANUAL. La coincidencia por nombre
(título / área geográfica contra los nombres de las capas) solo PROPONE candidatos, que se
listan para revisarlos: en la auditoría de 2026-12-02 los 7 enlaces automáticos existentes
eran erróneos (p. ej. «Delta Amacuro» → Cuenca Amacuro para el Guiana Shield; «Sierra de
Perijá» → PN Perijá para los páramos de toda la cordillera; río Aragua de Monagas → cuenca
Aragua de Anzoátegui). Una obra sin polígono se analiza por estado y altitud, que es lo
honesto cuando no se conoce su área de estudio.
Las obras con activo = NO en catalogo_obras.csv se omiten.

Tipo «paisaje» de MAPEO_MANUAL (decisión del autor, 2026-12-06): para una obra que abarca una
región natural de varios estados (p. ej. los Llanos), el área de estudio es la unidad de paisaje
del mapa del Libro Rojo de los Ecosistemas (Huber & Oliveira-Miranda 2010; paisajes.geojson)
recortada a (1) los estados que declara la obra en catalogo_obras.csv y (2) la cota máxima de la
obra (alt_max de data-curacion/altitud_obras.csv), leída en el modelo de elevación SRTM
(DEM_PAISAJE, remuestreado a DEM_FACTOR × 1″). Así no quedan «llanos» a 1.500 m en el piedemonte.
Los vacíos del DEM (ríos y lagunas) dentro de la unidad se conservan: son cuerpos de agua de la
llanura, no relieve. Sin cota máxima curada, la obra no se recorta y el script se detiene.

Obras sin ninguna capa que delimite su área (decisión del autor, 2026-12-06): si la propia obra
imprime las coordenadas de su área de estudio, data-curacion/ubicacion_obras.csv las guarda con
su página y aquí se convierten en un punto, varios puntos o el rectángulo de los extremos
impresos. Cada ubicación debe caer en un estado de la obra: si no, el script se detiene (una
coordenada mal impresa no se corrige sola).
"""

import csv
import json
import sys
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
DATA_DIR = ROOT / "docs" / "data"
CATALOGO_CSV = ROOT / "data-fuentes" / "regionales" / "catalogo_obras.csv"
ZONAS_GJ = DATA_DIR / "zonas_regionales.geojson"
ANP_GJ = DATA_DIR / "parques_nacionales.geojson"
CUENCAS_GJ = DATA_DIR / "cuencas_hidrograficas.geojson"
PAISAJES_GJ = ROOT / "docs" / "explorador" / "data" / "paisajes.geojson"
ESTADOS_GJ = ROOT / "docs" / "explorador" / "data" / "estados.geojson"
import zonas_web
from territorio import TOLERANCIA_FRONTERA_KM   # ubicaciones impresas junto a un límite de estado (ubicacion_obras.csv)
UBICACION_CSV = ROOT / "data-curacion" / "ubicacion_obras.csv"
DEM_PAISAJE = ROOT / "data-fuentes" / "gis" / "dem" / "ModelodeElevacion_SRTM_interp_WGS84" / "ModelodeElevacion_SRTM_interp_WGS84.tif"
DEM_FACTOR = 8          # lectura a 8″ (~250 m): suficiente para una región de miles de km²
SIMPLIFICAR = 0.002     # grados (~200 m)

# Diccionario opcional para forzar enlaces manuales: "id_obra": ("anp"|"cuenca", "Nombre exacto")
MAPEO_MANUAL = {
    # Dorr (2014) estudia el PN «General Cruz Carrillo en Guaramacal» (215 km², pág. iii del
    # libro); el título de la obra no repite el nombre oficial de la capa ANP.
    "guaramacal_monocot_dorr_2014": ("anp", "General Cruz Carrillo en Guaramacal"),
    # Meier (2005): el área de estudio es el Monumento Natural Cerro Platillón (9°50'-9°56' N, 67°27'-67°36' O; PDF p. 4)
    "cerro_platillon_meier_2005": ("anp", "Juan Germán Roscio"),
    # Varela et al. (2015): «toda la franja marino-costera de la Península de Paraguaná», 0-10 m (PDF p. 3)
    "paraguana_costera_varela_2015": ("cuenca", "Península de Paraguaná"),
    # Delascio-Chitty & Rivas (2020) estudian «la cuenca del río Aro» (p. 39: 14.574 km², 30-500 m; municipios
    # Angostura, Heres y Sucre). La cuenca «Aro» de la capa oficial mide 16.953 km²: misma cuenca, otro trazado.
    "rio_aro_pemon_delascio_2020": ("cuenca", "Aro"),
    # Delascio-Chitty (2019): palmas de la misma cuenca
    "palmas_rio_aro_delascio_2019": ("cuenca", "Aro"),
    # Meier (2004) estudia el «Parque Nacional El Ávila» (pp. 5 y 27), hoy PN Waraira Repano
    # en la capa oficial (mismo parque, nombre oficial desde 2011).
    "avila_meier_2004": ("anp", "Waraira Repano"),
    # Cumana Campos 2008: colecciones de «diferentes áreas que actualmente forman parte del Parque Nacional Mochima»
    "pn_mochima_cumana_2008": ("anp", "Mochima"),
    # Lote 27 (2026-12-17): inventarios completos de parques nacionales con polígono oficial en ANP_GJ
    "terepaima_lara_diaz_2009": ("anp", "Terepaima"),
    "los_roques_bello_2026": ("anp", "Archipiélago de Los Roques"),
    # Los Llanos: la Flora de los Llanos (Duno de Stefano et al. 2007) y sus adiciones (Aymard 2017) tienen su
    # polígono en lugares_obras.csv (lugar «llanos», tipo «paisaje»).
    # Sin polígono de una capa, revisado (2026-12-05): paramos_dicot_briceno_2002 y
    # paramos_monocot_briceno_2006 (páramos de varios estados, no el PN Perijá), mucubaji_vivas_2011
    # (un valle morrénico, no todo el PN Sierra Nevada), ciudad_bolivar_diaz_2007,
    # hato_pinero_delascio_2001, passiflora_hato_pinero_delascio_2006 y
    # ruderales_san_antonio_tachira_nozawa_2008. Desde el 2026-12-06, las que imprimen coordenadas
    # tienen punto o rectángulo en data-curacion/ubicacion_obras.csv; las demás (sin coordenadas
    # impresas, o revisiones de un género sin área de estudio) se analizan por estado y altitud.
}


def norm(txt: str) -> str:
    s = unicodedata.normalize("NFD", str(txt or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^a-zA-Z0-9\s]", " ", s).lower()
    return re.sub(r"\s+", " ", s).strip()


def load_geojson(path: Path):
    if not path.exists():
        return {"type": "FeatureCollection", "features": []}
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def build_reference_index():
    refs = []
    if ANP_GJ.exists():
        for ft in load_geojson(ANP_GJ).get("features", []):
            p = ft.get("properties") or {}
            nombre = str(p.get("nombre") or "").strip()
            cat = str(p.get("categoria") or p.get("acronimo") or "ANP").strip()
            if norm(nombre):
                refs.append({
                    "tipo": "anp",
                    "nombre": nombre,
                    "label": f"{cat} {nombre}",
                    "norm": norm(nombre),
                    "geometry": ft.get("geometry"),
                })

    if CUENCAS_GJ.exists():
        for ft in load_geojson(CUENCAS_GJ).get("features", []):
            p = ft.get("properties") or {}
            nombre = str(p.get("Nombre") or p.get("nombre") or "").strip()
            if norm(nombre):
                refs.append({
                    "tipo": "cuenca",
                    "nombre": nombre,
                    "label": f"Cuenca {nombre}",
                    "norm": norm(nombre),
                    "geometry": ft.get("geometry"),
                })
    # Priorizar nombres más largos/específicos primero
    refs.sort(key=lambda r: (0 if r["tipo"] == "anp" else 1, -len(r["norm"])))
    return refs


def geometria_paisaje(unidad: str, estados: list[str], alt_max: int):
    """Unidad de paisaje ∩ estados de la obra ∩ DEM ≤ alt_max. Devuelve (geometría GeoJSON, km²)."""
    import numpy as np
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.features import shapes
    from rasterio.windows import from_bounds
    from shapely.geometry import mapping, shape
    from shapely.ops import unary_union
    from pyproj import Geod

    up = [shape(f["geometry"]) for f in load_geojson(PAISAJES_GJ)["features"] if (f.get("properties") or {}).get("unidad") == unidad]
    if not up:
        raise SystemExit(f"paisajes.geojson no tiene la unidad «{unidad}»")
    est = [shape(f["geometry"]) for f in load_geojson(ESTADOS_GJ)["features"] if f["properties"]["id"] in estados]
    if len(est) != len(estados):
        raise SystemExit(f"estados.geojson no tiene todas las siglas {estados}")
    base = unary_union(up).buffer(0).intersection(unary_union(est).buffer(0))
    with rasterio.open(DEM_PAISAJE) as src:
        win = from_bounds(*base.bounds, transform=src.transform).round_offsets().round_lengths()
        h, w = int(win.height // DEM_FACTOR), int(win.width // DEM_FACTOR)
        z = src.read(1, window=win, out_shape=(h, w), resampling=Resampling.nearest)
        tr = src.window_transform(win) * rasterio.Affine.scale(win.width / w, win.height / h)
        bajo = ((z <= alt_max) | (z == src.nodata)).astype("uint8")
    cota = unary_union([shape(g) for g, v in shapes(bajo, mask=bajo.astype(bool), transform=tr) if v == 1])
    g = base.intersection(cota.buffer(0)).simplify(SIMPLIFICAR, preserve_topology=True).buffer(0)
    km2 = abs(Geod(ellps="WGS84").geometry_area_perimeter(g)[0]) / 1e6
    base_km2 = abs(Geod(ellps="WGS84").geometry_area_perimeter(base)[0]) / 1e6
    return mapping(g), round(km2), round(base_km2)


def ubicaciones_impresas() -> dict[str, dict]:
    """{id_obra: fila} de ubicacion_obras.csv, con la geometría GeoJSON en «geometry»."""
    if not UBICACION_CSV.exists():
        return {}
    with UBICACION_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(l for l in f if not l.startswith("#")))
    out = {}
    for r in filas:
        pares = [[float(v) for v in c.split()] for c in r["coordenadas"].split(";") if c.strip()]
        g = r["geometria"].strip()
        if g == "punto" and len(pares) == 1:
            geom = {"type": "Point", "coordinates": [pares[0][1], pares[0][0]]}
        elif g == "puntos" and len(pares) > 1:
            geom = {"type": "MultiPoint", "coordinates": [[lon, lat] for lat, lon in pares]}
        elif g == "rectangulo" and len(pares) == 2:
            (la0, la1), (lo0, lo1) = pares
            if not (la0 < la1 and lo0 < lo1):
                raise SystemExit(f"ubicacion_obras.csv: {r['id_obra']}: rectángulo con extremos invertidos")
            geom = {"type": "Polygon", "coordinates": [[[lo0, la0], [lo1, la0], [lo1, la1], [lo0, la1], [lo0, la0]]]}
        else:
            raise SystemExit(f"ubicacion_obras.csv: {r['id_obra']}: geometría «{g}» con {len(pares)} coordenadas")
        out[r["id_obra"].strip()] = dict(r, geometry=geom)
    return out


def main():
    import lugares_obras   # obras que nombran las especies de varios lugares (lugares_obras.csv)
    if not CATALOGO_CSV.exists():
        raise FileNotFoundError(f"No se encontró {CATALOGO_CSV}")

    refs = build_reference_index()
    zonas = load_geojson(ZONAS_GJ)
    # Toda área se rehace en cada ejecución desde su registro (ubicacion_obras.csv, lugares_obras.csv o MAPEO_MANUAL).
    # No se conserva ningún polígono anterior sin registro: los dibujados a mano, sin prueba, se retiraron el 2026-12-29
    # (algunos estaban a más de 100 km del sitio que imprime la obra).
    con_lugares = set(lugares_obras.cargar())
    ubicadas = ubicaciones_impresas()
    dobles = (con_lugares & set(ubicadas)) | (con_lugares & set(MAPEO_MANUAL)) | (set(ubicadas) & set(MAPEO_MANUAL))
    if dobles:
        raise SystemExit(f"Obras con el área registrada en dos sitios: {sorted(dobles)}")
    registradas = con_lugares | set(ubicadas) | set(MAPEO_MANUAL)
    huerfanas = sorted({ft["properties"].get("id_obra") for ft in zonas.get("features", [])} - registradas)
    if huerfanas:
        print(f"  [RETIRADAS] áreas sin registro: {huerfanas}")
    features = []

    # Detectar qué obras ya tienen polígono real (no solo Point)
    has_polygon = set()
    point_idx_by_id = {}
    for i, ft in enumerate(features):
        oid = (ft.get("properties") or {}).get("id_obra")
        gtype = (ft.get("geometry") or {}).get("type", "")
        if not oid:
            continue
        if gtype in ("Polygon", "MultiPolygon"):
            has_polygon.add(oid)
        elif gtype == "Point":
            point_idx_by_id[oid] = i

    with CATALOGO_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        obras = list(csv.DictReader(f))

    added = 0
    replaced_pts = 0
    to_remove_indices = set()

    propuestas = []
    for o in obras:
        oid = (o.get("id_obra") or "").strip()
        if not oid or oid in has_polygon or oid in con_lugares:
            continue
        if (o.get("activo") or "SI").strip().upper() != "SI":
            continue

        chosen = None
        if oid in MAPEO_MANUAL and MAPEO_MANUAL[oid][0] == "paisaje":
            import altitud_obras
            unidad = MAPEO_MANUAL[oid][1]
            estados = (o.get("estados") or "").split()
            alt = altitud_obras.cargar().get(oid) or {}
            if alt.get("alt_max") is None:
                raise SystemExit(f"{oid}: tipo «paisaje» sin alt_max en altitud_obras.csv (la cota máxima es obligatoria)")
            geom, km2, base_km2 = geometria_paisaje(unidad, estados, alt["alt_max"])
            chosen = {"label": f"Unidad de paisaje «{unidad}» (Huber & Oliveira-Miranda 2010) en {' '.join(estados)}; "
                               f"por debajo de {alt['alt_max']} m (SRTM): {km2:,} km² de {base_km2:,} km²".replace("²,", "²").replace(",", "."),
                      "geometry": geom}
            print(f"  [PAISAJE] {oid}: {chosen['label']}")
        elif oid in MAPEO_MANUAL:
            m_tipo, m_nom = MAPEO_MANUAL[oid]
            m_norm = norm(m_nom)
            # Nombre exacto; si no lo hay, el único que lo contenga («Aro» no es «Capanaparo»)
            cand = [r for r in refs if r["tipo"] == m_tipo and r["norm"] == m_norm] \
                or [r for r in refs if r["tipo"] == m_tipo and re.search(rf"\b{re.escape(m_norm)}\b", r["norm"])]
            if len({r["label"] for r in cand}) != 1:
                raise SystemExit(f"{oid}: «{m_nom}» de MAPEO_MANUAL lleva a {[r['label'] for r in cand]} (debe ser uno)")
            chosen = cand[0]
        else:
            hay = norm(f"{o.get('titulo', '')} {o.get('area_geografica', '')}")
            for r in refs:
                # un nombre de menos de 4 letras (Aro) no se propone por coincidencia: solo se asigna a mano
                if len(r["norm"]) >= 4 and re.search(rf"\b{re.escape(r['norm'])}\b", hay):
                    # Para cuencas, exigir contexto de cuenca/río para evitar falsos positivos
                    if r["tipo"] == "cuenca" and not re.search(r"\b(cuenca|rio|cano|delta)\b", hay):
                        continue
                    chosen = r
                    break

        if not chosen or not chosen["geometry"]:
            continue
        if oid not in MAPEO_MANUAL:
            propuestas.append(f"  [PROPUESTA] {oid:40s} -> {chosen['label']} (revisar; añadir a MAPEO_MANUAL si es correcta)")
            continue

        new_feat = {
            "type": "Feature",
            "properties": {
                "id_obra": oid,
                "titulo": o.get("titulo", ""),
                "fuente_poligono": chosen["label"],
            },
            "geometry": chosen["geometry"],
        }
        features.append(new_feat)
        has_polygon.add(oid)
        added += 1

        if oid in point_idx_by_id:
            to_remove_indices.add(point_idx_by_id[oid])
            replaced_pts += 1

        print(f"  [OK] {oid:40s} -> {chosen['label']}")

    # Obras con coordenadas impresas (ubicacion_obras.csv)
    from shapely.geometry import mapping, shape
    from shapely.ops import unary_union
    estados_geo = {f["properties"]["id"]: shape(f["geometry"]).buffer(0) for f in load_geojson(ESTADOS_GJ)["features"]}
    por_id = {(o.get("id_obra") or "").strip(): o for o in obras}
    for oid, u in ubicadas.items():
        o = por_id.get(oid)
        if not o:
            raise SystemExit(f"ubicacion_obras.csv: «{oid}» no está en catalogo_obras.csv")
        if oid in has_polygon or oid in point_idx_by_id:
            continue
        g = shape(u["geometry"])
        estados = (o.get("estados") or "").split()
        if not any(estados_geo[s].intersects(g) for s in estados if s in estados_geo):
            # tolerancia de frontera: un punto impreso «aproximadamente» junto a un límite que sigue un río
            # (la capa de estados es de escala nacional); más allá, se detiene para revisar la obra
            cerca = [s for s in estados if s in estados_geo
                     and estados_geo[s].buffer(TOLERANCIA_FRONTERA_KM / 111.0).intersects(g)]
            if not cerca:
                raise SystemExit(f"ubicacion_obras.csv: {oid}: la ubicación impresa no cae en {estados} (revisar la obra)")
            print(f"  [FRONTERA] {oid}: la ubicación impresa queda a menos de {TOLERANCIA_FRONTERA_KM} km de {cerca}")
        geometria = u["geometry"]
        if g.geom_type == "Polygon":
            # un rectángulo de coordenadas solo cuenta dentro de los estados de la obra (como las unidades de paisaje)
            dentro = unary_union([estados_geo[s] for s in estados if s in estados_geo]).intersection(g)
            if not dentro.is_empty and dentro.area < g.area * 0.999:
                print(f"  [RECORTE] {oid}: el rectángulo impreso se limita a {estados} "
                      f"({dentro.area / g.area:.1%} de su superficie)")
                geometria = mapping(dentro.buffer(0))
        features.append({"type": "Feature", "properties": {
            "id_obra": oid, "nombre": o.get("area_geografica") or o.get("titulo", ""), "estados": o.get("estados", ""),
            "precision": "coordenadas_impresas_" + u["geometria"].strip(),
            "fuente_poligono": f"Coordenadas publicadas ({u['pagina']}): {u['texto_impreso']}"},
            "geometry": geometria})
        has_polygon.add(oid)
        added += 1
        print(f"  [UBICACIÓN] {oid:40s} -> {u['geometria']} ({u['pagina']})")

    for ft in lugares_obras.features(estados_geo):
        features.append(ft)
        added += 1
        print(f"  [LUGAR] {ft['properties']['id_obra']}: {ft['properties']['nombre']}")

    if propuestas:
        print("\nCoincidencias por nombre NO aplicadas (verificar con la obra antes de usarlas):")
        print("\n".join(propuestas))

    if to_remove_indices:
        features = [ft for i, ft in enumerate(features) if i not in to_remove_indices]

    if added > 0:
        zonas["features"] = features
        with ZONAS_GJ.open("w", encoding="utf-8") as f:
            json.dump(zonas, f, separators=(",", ":"), ensure_ascii=False)
        print(f"\nActualizado {ZONAS_GJ.name}: +{added} polígonos oficiales ({replaced_pts} puntos reemplazados).")
    else:
        print("\nNo hubo polígonos nuevos que asignar automáticamente.")
    zonas_web.escribir()   # la copia sin polígonos repetidos que descarga la web


if __name__ == "__main__":
    main()