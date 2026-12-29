# -*- coding: utf-8 -*-
"""
lugares_obras.py: obras regionales que describen varios lugares y nombran las especies de cada uno (p. ej.
Huber 1995, «Vegetation», tepuy por tepuy). Única lectura de data-curacion/lugares_obras.csv.

Una obra con lugares sigue siendo UNA obra. Cada especie lleva los lugares donde la obra la nombra
(columna `lugares` de su CSV → compilar_regionales → fichas_detalle → evidencia.json, tercer elemento de «reg»)
y el analizador (analisis.js → applicableWorks) la aplica lugar por lugar:
  - el área toca el polígono del lugar, en las cotas que da la obra, o cubre por completo sus estados → presencia;
  - lugar `extenso` (un río o su cuenca, un municipio entero: la obra no dice en qué punto vio la especie) que el área no
    cubre por completo → potencial, aunque toque su polígono;
  - lugar sin polígono, en un estado que el área cubre en parte → potencial, como el resto de la bibliografía
    sin localidad;
  - especie con estado pero sin lugar en él («widespread in Bolívar») → como el resto de la bibliografía por estado;
  - si la obra no da cotas del lugar, la altitud de la especie debe ser compatible con la del área;
  - lugar con polígono que el área no toca → la obra no dice nada de la especie en esa área.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUTA = ROOT / "data-curacion" / "lugares_obras.csv"
RUTA_ESPECIES = ROOT / "data-curacion" / "lugares_por_especie.csv"   # extraer_lugares_por_especie.py
CAPAS = {"anp": ("parques_nacionales.geojson", "nombre"), "cuenca": ("cuencas_hidrograficas.geojson", "Nombre"),
         "municipio": ("../explorador/data/municipios.geojson", "id"),         # por código: hay nombres repetidos
         "trazado": ("../../data-curacion/lugares_trazados.geojson", "nombre")}   # ríos y cuencas: trazar_rios.py
PRECISION = "lugar_de_la_obra"
# Las coordenadas de localidad van con dos decimales (~1 km): un pueblo o una isla a orillas de un río que es el
# límite del estado puede caer justo al otro lado. Hasta esta distancia se lleva al borde del estado de la obra.
TOLERANCIA_PUNTO_KM = 1.0


def cargar() -> dict[str, dict[str, dict]]:
    """{id_obra: {lugar: fila}}; estados como lista, alt_min/alt_max como int o None."""
    out = {}
    if not RUTA.exists():
        return out
    with RUTA.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(l for l in fh if not l.startswith("#")):
            r = {k: (v or "").strip() for k, v in r.items()}
            obra = out.setdefault(r["id_obra"], {})
            if r["lugar"] in obra or not r["nombre"] or not r["estados"] or not r["pagina"]:
                raise SystemExit(f"lugares_obras.csv: fila repetida o incompleta: {r['id_obra']} / {r['lugar']}")
            r["estados"] = r["estados"].split()
            for k in ("alt_min", "alt_max"):
                r[k] = int(r[k]) if r[k] else None
            if r.get("extenso") not in (None, "", "si"):
                raise SystemExit(f"lugares_obras.csv: {r['lugar']}: extenso debe ser «si» o vacío")
            obra[r["lugar"]] = r
    return out


def por_especie() -> dict[tuple[str, str], list[str]]:
    """{(id_obra, nombre_original): [lugares]} de las obras cuya lista no trae la columna `lugares`."""
    out, obras = {}, cargar()
    with RUTA_ESPECIES.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            ls = [x for x in r["lugares"].split(";") if x]
            malos = [x for x in ls if x not in obras.get(r["id_obra"], {})]
            if malos or not ls or (r["id_obra"], r["nombre_original"]) in out:
                raise SystemExit(f"lugares_por_especie.csv: {r['id_obra']} / {r['nombre_original']}: lugar desconocido o fila repetida {malos}")
            out[(r["id_obra"], r["nombre_original"])] = ls
    return out


def meta(id_obra: str) -> dict:
    """Lo que publica obras.json de cada lugar."""
    return {k: {"nombre": r["nombre"], "estados": r["estados"], **({"poligono": True} if r["poligono"] else {}),
                **({"cotas": True} if r["alt_min"] is not None or r["alt_max"] is not None else {}),
                **({"extenso": True} if r.get("extenso") else {})}
            for k, r in cargar().get(id_obra, {}).items()}


def _feature(oid: str, slug: str, r: dict, fuente: str, geom: dict) -> dict:
    return {"type": "Feature", "properties": {
        "id_obra": oid, "lugar": slug, "nombre": r["nombre"], "estados": " ".join(r["estados"]),
        "alt_min": r["alt_min"], "alt_max": r["alt_max"], "precision": PRECISION,
        "fuente_poligono": fuente}, "geometry": geom}


def _punto_en_estado(p: list, estados: list, estados_geo: dict):
    """[lon, lat] dentro de alguno de los estados del lugar (o llevado a su borde si está a menos de 1 km); None si no."""
    from shapely.geometry import Point
    from shapely.ops import nearest_points
    q = Point(p)
    gs = [estados_geo[e] for e in estados]
    if any(g.covers(q) for g in gs):
        return p
    g = min(gs, key=q.distance)
    if q.distance(g) * 111 > TOLERANCIA_PUNTO_KM:
        return None
    dentro = nearest_points(g.buffer(-0.004), q)[0]   # ~400 m hacia adentro, para que caiga en una celda del estado
    return [round(dentro.x, 4), round(dentro.y, 4)]


def features(estados_geo: dict) -> list[dict]:
    """Un polígono por lugar que una capa oficial delimita, recortado a los cerros de la obra si hace falta."""
    from shapely.geometry import box, mapping, shape
    from shapely.ops import unary_union
    capas, out = {}, []
    for oid, lugares in cargar().items():
        for slug, r in lugares.items():
            if not r["poligono"]:
                continue
            capa, nombre = r["poligono"].split(":", 1)
            if capa == "punto":   # «punto:lat lon; lat lon»: sitio concreto, con la fuente de la coordenada en `nota`
                pts = [[float(x) for x in p.split()][::-1] for p in nombre.split(";")]
                pts = [_punto_en_estado(p, r["estados"], estados_geo) for p in pts]
                if not r["nota"] or not all(pts):
                    raise SystemExit(f"lugares_obras.csv: {slug}: punto sin fuente o fuera de {r['estados']}")
                out.append(_feature(oid, slug, r, "coordenada de localidad",
                                    {"type": "Point", "coordinates": pts[0]} if len(pts) == 1 else
                                    {"type": "MultiPoint", "coordinates": pts}))
                continue
            if capa == "paisaje":   # unidad de paisaje en los estados del lugar, por debajo de su cota máxima (SRTM)
                from asignar_poligonos_regionales import geometria_paisaje
                if r["alt_max"] is None:
                    raise SystemExit(f"lugares_obras.csv: {slug}: «paisaje» sin alt_max (la cota máxima es obligatoria)")
                geom, km2, _ = geometria_paisaje(nombre, r["estados"], r["alt_max"])
                out.append(_feature(oid, slug, r, f"Unidad de paisaje «{nombre}» (Huber & Oliveira-Miranda 2010) en "
                                    f"{' '.join(r['estados'])}, por debajo de {r['alt_max']} m (SRTM)", geom))
                continue
            archivo, campo = CAPAS[capa]
            if capa not in capas:
                capas[capa] = json.loads((ROOT / "docs" / "data" / archivo).read_text(encoding="utf-8"))["features"]
            gs = [shape(f["geometry"]).buffer(0) for f in capas[capa] if (f["properties"].get(campo) or "").strip() == nombre]
            if not gs:
                raise SystemExit(f"lugares_obras.csv: {slug}: «{nombre}» no está en {archivo}")
            g = unary_union(gs)
            if r["recorte"]:
                (la0, la1), (lo0, lo1) = [[float(x) for x in p.split()] for p in r["recorte"].split(";")]
                g = g.intersection(box(lo0, la0, lo1, la1))
            if g.is_empty or not all(estados_geo[e].intersects(g) for e in r["estados"]):
                raise SystemExit(f"lugares_obras.csv: {slug}: el polígono no cae en {r['estados']}")
            if r.get("extenso"):   # cuenca entera: ~200 m de detalle bastan y la capa pesa la mitad
                g = g.simplify(0.002).buffer(0)
            g = unary_union([p for p in getattr(g, "geoms", [g]) if p.geom_type in ("Polygon", "MultiPolygon")])
            out.append(_feature(oid, slug, r, f"{nombre} ({Path(archivo).name})", mapping(g)))
    return out
