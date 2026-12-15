# -*- coding: utf-8 -*-
"""
lugares_obras.py: obras regionales que describen varios lugares y nombran las especies de cada uno (p. ej.
Huber 1995, «Vegetation», tepuy por tepuy). Única lectura de data-curacion/lugares_obras.csv.

Una obra con lugares sigue siendo UNA obra. Cada especie lleva los lugares donde la obra la nombra
(columna `lugares` de su CSV → compilar_regionales → fichas_detalle → evidencia.json, tercer elemento de «reg»)
y el analizador (analisis.js → applicableWorks) la aplica lugar por lugar:
  - el área toca el polígono del lugar, en las cotas que da la obra, o cubre por completo sus estados → presencia;
  - lugar sin polígono, en un estado que el área cubre en parte → potencial, como el resto de la bibliografía
    sin localidad;
  - lugar con polígono que el área no toca → la obra no dice nada de la especie en esa área.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUTA = ROOT / "data-curacion" / "lugares_obras.csv"
CAPAS = {"anp": ("parques_nacionales.geojson", "nombre"), "cuenca": ("cuencas_hidrograficas.geojson", "Nombre")}
PRECISION = "lugar_de_la_obra"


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
            obra[r["lugar"]] = r
    return out


def meta(id_obra: str) -> dict:
    """Lo que publica obras.json de cada lugar."""
    return {k: {"nombre": r["nombre"], "estados": r["estados"], **({"poligono": True} if r["poligono"] else {})}
            for k, r in cargar().get(id_obra, {}).items()}


def _feature(oid: str, slug: str, r: dict, fuente: str, geom: dict) -> dict:
    return {"type": "Feature", "properties": {
        "id_obra": oid, "lugar": slug, "nombre": r["nombre"], "estados": " ".join(r["estados"]),
        "alt_min": r["alt_min"], "alt_max": r["alt_max"], "precision": PRECISION,
        "fuente_poligono": fuente}, "geometry": geom}


def features(estados_geo: dict) -> list[dict]:
    """Un polígono por lugar que una capa oficial delimita, recortado a los cerros de la obra si hace falta."""
    from shapely.geometry import Point, box, mapping, shape
    from shapely.ops import unary_union
    capas, out = {}, []
    for oid, lugares in cargar().items():
        for slug, r in lugares.items():
            if not r["poligono"]:
                continue
            capa, nombre = r["poligono"].split(":", 1)
            if capa == "punto":   # «punto:lat lon; lat lon»: sitio concreto, con la fuente de la coordenada en `nota`
                pts = [[float(x) for x in p.split()][::-1] for p in nombre.split(";")]
                if not r["nota"] or not all(any(estados_geo[e].covers(Point(p)) for e in r["estados"]) for p in pts):
                    raise SystemExit(f"lugares_obras.csv: {slug}: punto sin fuente o fuera de {r['estados']}")
                out.append(_feature(oid, slug, r, "coordenada de localidad",
                                    {"type": "Point", "coordinates": pts[0]} if len(pts) == 1 else
                                    {"type": "MultiPoint", "coordinates": pts}))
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
            g = unary_union([p for p in getattr(g, "geoms", [g]) if p.geom_type in ("Polygon", "MultiPolygon")])
            out.append(_feature(oid, slug, r, f"{nombre} ({archivo})", mapping(g)))
    return out
