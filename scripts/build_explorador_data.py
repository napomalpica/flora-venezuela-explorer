# -*- coding: utf-8 -*-
"""
build_explorador_data.py
========================
Genera los datos auxiliares que consume el Explorador (docs/explorador/).
NO modifica ningún archivo existente del portal: solo lee y escribe en
docs/explorador/data/.

Salidas
-------
1. estados.geojson
   Límites estatales obtenidos por disolución (unión) de
   data-fuentes/gis/Altura_UP_estados.geojson por sigla del Catálogo, resuelta por NOMBRE
   (DF = Distrito Capital + La Guaira; DE = Dependencias Federales).
   Simplificados (tolerancia 0.003°) solo para visualización.

2. evidencia.json
   Evidencia de presencia por especie y por estado, SEPARADA POR FUENTE:
     cat   -> Nuevo Catálogo (2008): estados declarados en el registro original
              (data-curacion/auditoria_taxonomia.csv, fuentes que contienen "Catálogo"),
              tras aplicar data-curacion/correcciones_catalogo.csv.
     catQ  -> Nuevo Catálogo (2008), estado marcado con «?» (registro dudoso):
              columna estados_dudosos de auditoria_taxonomia.csv. NO es presencia firme.
     hg    -> GBIF (Herbario): estado por coordenada del ejemplar (procesar_gbif.py).
     hp    -> PteridoPortal (Herbario): estado declarado (auditoria_taxonomia.csv).
     gg    -> GBIF con coordenada: punto de docs/data/ocurrencias_gps.json (src "G")
              que cae dentro del polígono estatal (punto-en-polígono, Shapely).
     gp    -> PteridoPortal con coordenada: idem, src "P".
     reg   -> Bibliografía regional: obras de docs/data/fichas_detalle.json -> regionales.
     lrf   -> Libro Rojo de la Flora Venezolana, 2.ª ed. (Huérfano et al. 2020): estados
              citados en la ficha de la especie (data-curacion/libro_rojo_2020_fichas_lara.csv,
              transcrito de la selección de fichas para el estado Lara, con página).
     arb   -> Lista roja de los árboles endémicos de Venezuela (Provita & BGCI 2022, GBIF,
              DOI 10.15468/vfkuxf): estados de cada evaluación
              (data-fuentes/listas_rojas/arboles_endemicos_provita_bgci_2022.csv).
     pro   -> Protólogo o literatura taxonómica: estado de la localidad del tipo (y del material
              que cita la obra), leído en la publicación original con su página
              (data-curacion/protologos_ubicacion.csv; el detalle va a protologos.json).
     proQ  -> Protólogo con estado dudoso («AM?»: la localidad de la obra puede estar en ese estado
              o en otro, decisión del autor). NO es presencia, como catQ.
     res   -> Residuo de auditoría: estados presentes en flora.json (campo 15) que no se
              explican por ninguna de las fuentes anteriores. Se publica para que no se
              oculte nada y pueda auditarse.
   Las fuentes NO se fusionan: una especie puede tener varias en el mismo estado.

3. areas_gps.json
   Para cada polígono de las capas ANP, cuencas, formaciones vegetales y zonas de
   obras regionales: especies con puntos GPS dentro, separadas por fuente (G/P) y
   con número de registros (suma del campo n de ocurrencias_gps.json).

4. wcvp.json
   Complemento nomenclatural y de distribución global tomado del WCVP
   (data-wcvp/wcvp*.zip), unido por powo_id: autores, lugar y año de publicación,
   forma de vida, clima, área geográfica, y áreas TDWG nivel 3 nativas/introducidas.

5. paisajes.geojson
   Unidades de paisaje (Huber & Oliveira-Miranda 2010) con su región, para dibujarlas y elegirlas.
   Las franjas de 200 m del analizador (celdas.json) salen del SRTM: scripts/franjas_srtm.py.

7. conservacion.json
   Historia y fuentes de la categoría de amenaza por especie, cada fuente por separado:
     lr03 -> Libro Rojo 2003 (Llamozas et al. 2003) según las tablas de cambios de la
             2.ª edición (Huérfano et al. 2020, pp. 129-131): cambio de categoría con su
             argumento, nombre usado en 2003 o eliminación de la lista
             (data-curacion/libro_rojo_2020_cambios_2003.csv).
     lrf  -> ficha del Libro Rojo 2020: categoría, criterios, altitud y página.
     arb  -> categoría y cita de la evaluación en la lista de árboles endémicos (2022).
   Los nombres se cruzan con flora.json (nombre aceptado o sinónimo); lo que no cruza
   se lista en data-curacion/auditoria_fuentes_conservacion.csv.

9. protologos.json
   Detalle de «pro» por especie: localidad, altitud, ejemplares, cita completa, página, enlace y
   dónde se leyó (BHL/Internet Archive, Plazi o la revista). Cruce por powo_id, solo si el nombre
   del CSV es el nombre aceptado de flora.json (los ids de flora.json no son estables).

8. catalogo_nombres.json
   Cómo figura cada especie en el Nuevo Catálogo (Hokche et al. 2008): nombre, autor y
   publicación tal como los imprime el libro, con su página
   (data-curacion/catalogo_2008_autores.csv, leído del PDF con scripts/leer_catalogo_pdf.py).
   Cruce exacto por nombre con flora.json (aceptado o sinónimo; IndiceNombres). Es un dato
   del Catálogo, aparte del autor de la WCVP (flora.json, que es el que se muestra como
   autoridad del nombre). El cotejo de ambos autores: scripts/auditar_autores_catalogo.py.

6. obras.json
   regionales_index.json con citas/URL completadas desde data-curacion/obras_complemento.csv
   y, para cada obra con polígono, `estados_sin_poligono`: estados declarados por la obra
   que su polígono no toca (el analizador aplica en ellos el criterio territorial).
   `sin_desglose: true` = obra de varios estados que da a todas sus especies los mismos (única definición:
   obras_sin_desglose, sobre evidencia.json); la aplica analisis.js -> obraDocumentaEstado.

Uso
---
    python scripts/build_explorador_data.py                 # todos los pasos
    python scripts/build_explorador_data.py --pasos evidencia,obras
(desde la raíz del repositorio). Pasos: estados, evidencia, areas, wcvp, catalogo, altitud, celdas, obras.
«evidencia» escribe evidencia.json, conservacion.json y protologos.json. Requiere: pandas, shapely>=2.
"""
from __future__ import annotations

import csv
import glob
import io
import json
import sys
import re
import time
import unicodedata
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import zonas_web
from territorio import AREAS_VENEZUELA, TOLERANCIA_FRONTERA_GRADOS  # noqa: E402  (territorio venezolano en TDWG: VEN + VNA)
from flora_hash import sellar  # noqa: E402
from traducir_wcvp import area_tdwg, bioma, forma_de_vida, tabla_tdwg  # noqa: E402

try:
    from shapely.geometry import shape, mapping, Point
    from shapely.ops import unary_union
    from shapely import STRtree
    from shapely.prepared import prep
except ImportError:  # pragma: no cover
    sys.exit("Falta shapely>=2 (pip install shapely)")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
# Capa de estados × unidades de paisaje × altitud (Geoportal de Provita): fuente local, no se publica
ALTURA_UP = ROOT / "data-fuentes" / "gis" / "Altura_UP_estados.geojson"
CUR = ROOT / "data-curacion"
OUT = ROOT / "docs" / "explorador" / "data"
OUT.mkdir(parents=True, exist_ok=True)

SIMPLIFY_TOL = 0.003  # grados (~330 m), solo para la capa visual de estados

csv.field_size_limit(10**9)


def log(msg: str) -> None:
    print(msg, flush=True)


def load_json(p: Path):
    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


# celdas.json no guarda ids de especie, pero su «gps_celda» va en paralelo, posición a posición, a
# ocurrencias_gps.json: lleva el mismo sello para delatar que uno se regeneró sin el otro (auditoría C1).
CON_IDS_DE_ESPECIE = {"evidencia.json", "conservacion.json", "protologos.json", "ejemplares_etiqueta.json", "wcvp.json", "catalogo_nombres.json", "nombres_comunes.json", "nombres_buscador.json", "rasgos_fvg.json", "areas_gps.json", "celdas.json"}


def dump_json(obj, p: Path) -> None:
    if p.name in CON_IDS_DE_ESPECIE:
        sellar(obj)   # flora_hash del flora.json usado: delata desfases de ids (scripts/flora_hash.py)
    with p.open("w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    log(f"   -> {p.relative_to(ROOT)} ({p.stat().st_size/1e6:.2f} MB)")


def fix(geom):
    g = shape(geom)
    if not g.is_valid:
        g = g.buffer(0)
    return g


def round_coords(obj, nd=4):
    """Redondea coordenadas. Acepta listas de coordenadas o un diccionario de geometría
    GeoJSON (antes los diccionarios se devolvían sin redondear). En una colección de
    geometrías conserva solo las partes poligonales."""
    if isinstance(obj, dict):
        if obj.get("type") == "GeometryCollection":
            polys = []
            for g in obj.get("geometries", []):
                if g["type"] == "Polygon":
                    polys.append(g["coordinates"])
                elif g["type"] == "MultiPolygon":
                    polys.extend(g["coordinates"])
            return {"type": "MultiPolygon", "coordinates": round_coords(polys, nd)}
        if "coordinates" in obj:
            return {**obj, "coordinates": round_coords(obj["coordinates"], nd)}
        return obj
    if isinstance(obj, (list, tuple)):
        if obj and isinstance(obj[0], (int, float)):
            return [round(obj[0], nd), round(obj[1], nd)]
        return [round_coords(o, nd) for o in obj]
    return obj


# ---------------------------------------------------------------------------
# 1. Estados
# ---------------------------------------------------------------------------
# Unidad de análisis = sigla del Nuevo Catálogo (2008). El Catálogo usa:
#   DF = antiguo Distrito Federal (hoy Distrito Capital + estado La Guaira/Vargas)
#   DE = Dependencias Federales
# La propiedad `id` de Altura_UP_estados.geojson NO es fiable: asigna "DF" tanto a
# Distrito Capital como a Dependencias Federales, y "VA" a La Guaira. Por eso la sigla
# se resuelve por NOMBRE con la misma regla del pipeline principal
# (build_web_data.resolver_sigla_estado_geojson), única fuente de verdad en Python.
_RESOLVER = None


def clean_name(s) -> str:
    return str(s or "").replace("­", "").strip()  # quita guiones blandos ("Bolí­var")


def state_code(props: dict) -> str:
    global _RESOLVER
    if _RESOLVER is None:
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_web_data as bwd
        _RESOLVER = bwd.resolver_sigla_estado_geojson
    sid = _RESOLVER({"name": clean_name(props.get("name"))})
    if not sid:
        raise SystemExit(f"Polígono estatal sin sigla resoluble: {props}")
    return sid


def dissolve_states(verbose: bool = True):
    """Geometrías estatales completas (sin simplificar) por sigla del Catálogo.

    Única definición de "estado" para todo el pipeline: la usan build_states()
    (capa visual) y scripts/build_relieve.py (estadísticas del DEM), de modo que
    los conteos por estado y las altitudes por estado parten del mismo polígono.
    Devuelve ({sigla: geometría shapely}, {sigla: nombre}, {sigla: [componentes]}).
    """
    gj = load_json(ALTURA_UP)
    parts = defaultdict(list)
    comps = defaultdict(set)
    for ft in gj["features"]:
        p = ft["properties"]
        if not p.get("name"):
            continue
        sid = state_code(p)
        parts[sid].append(fix(ft["geometry"]))
        comps[sid].add(clean_name(p.get("name")))
    names = {sid: " y ".join(sorted(c)) for sid, c in comps.items()}
    if verbose:
        for sid, c in sorted(comps.items()):
            if len(c) > 1:
                log(f"   {sid} agrupa varias entidades actuales: {', '.join(sorted(c))}")
    full = {sid: unary_union(parts[sid]) for sid in sorted(parts)}
    return full, names, {sid: sorted(c) for sid, c in comps.items()}


def build_states():
    log("1) Disolviendo Altura_UP_estados.geojson por sigla del Catálogo (resuelta por nombre)...")
    full, names, comps = dissolve_states()
    feats = []
    for sid in sorted(full):
        u = full[sid]
        s = u.simplify(SIMPLIFY_TOL, preserve_topology=True)
        feats.append({
            "type": "Feature",
            "properties": {"id": sid, "name": names[sid], "componentes": sorted(comps[sid])},
            "geometry": round_coords(mapping(s)),
        })
    dump_json({"type": "FeatureCollection", "features": feats}, OUT / "estados.geojson")
    log(f"   {len(full)} estados: {' '.join(sorted(full))}")
    return full, names


# ---------------------------------------------------------------------------
# 2. Punto en polígono genérico
# ---------------------------------------------------------------------------
class PolyIndex:
    def __init__(self, geoms, keys, tolerancia=0):
        self.tolerancia = tolerancia   # grados: un punto fuera de todos va al polígono más cercano
        self.geoms = geoms
        self.keys = keys
        self.prep = [prep(g) for g in geoms]
        self.tree = STRtree(geoms)

    def hits(self, lon, lat):
        pt = Point(lon, lat)
        dentro = False
        for i in self.tree.query(pt):
            if self.prep[i].contains(pt):
                dentro = True
                yield self.keys[i]
        if not dentro and self.tolerancia:
            cerca = self.tree.query_nearest(pt, max_distance=self.tolerancia)
            if len(cerca):
                yield self.keys[int(min(cerca))]


def points_by_polygon(points, index: PolyIndex):
    """Devuelve {key: {"G": {sp: n}, "P": {sp: n}}} y nº de puntos ubicados."""
    out = defaultdict(lambda: {"G": defaultdict(int), "P": defaultdict(int)})
    cache = {}
    placed = 0
    for sp, lat, lon, src, n in points:
        k = (lat, lon)
        if k not in cache:
            cache[k] = list(index.hits(lon, lat))
        hk = cache[k]
        if hk:
            placed += 1
        for key in hk:
            out[key][src][sp] += int(n or 1)
    return out, placed


# ---------------------------------------------------------------------------
# 3. Evidencia por estado
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# 2-bis. Fuentes de conservación (Libro Rojo 2003/2020, árboles endémicos 2022)
# ---------------------------------------------------------------------------
F_LR_CAMBIOS = CUR / "libro_rojo_2020_cambios_2003.csv"
F_LR_FICHAS = CUR / "libro_rojo_2020_fichas_lara.csv"
F_ARBOLES = ROOT / "data-fuentes" / "listas_rojas" / "arboles_endemicos_provita_bgci_2022.csv"
F_AUDIT_CONS = CUR / "auditoria_fuentes_conservacion.csv"
F_PROTOLOGOS = CUR / "protologos_ubicacion.csv"


def _sin_acentos(t: str) -> str:
    t = unicodedata.normalize("NFD", str(t or ""))
    return "".join(c for c in t if unicodedata.category(c) != "Mn").lower().strip()


# Nombre de estado tal como aparece en las fuentes -> sigla del proyecto.
# DF = Distrito Capital + La Guaira (antiguo Distrito Federal, estado Vargas).
ESTADO_SIGLA = {_sin_acentos(k): v for k, v in {
    "Amazonas": "AM", "Anzoátegui": "AN", "Apure": "AP", "Aragua": "AR", "Barinas": "BA",
    "Bolívar": "BO", "Carabobo": "CA", "Cojedes": "CO", "Delta Amacuro": "DA",
    "Distrito Capital": "DF", "Distrito Federal": "DF", "La Guaira": "DF", "Vargas": "DF",
    "Dependencias Federales": "DE", "Falcón": "FA", "Guárico": "GU", "Lara": "LA",
    "Mérida": "ME", "Miranda": "MI", "Monagas": "MO", "Nueva Esparta": "NE",
    "Portuguesa": "PO", "Sucre": "SU", "Táchira": "TA", "Trujillo": "TR", "Yaracuy": "YA",
    "Zulia": "ZU",
}.items()}


def _leer_csv(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(line for line in f if not line.startswith("#")))


class IndiceNombres:
    """Cruce exacto (sin autores) con flora.json: primero nombre aceptado, luego sinónimo.
    Un sinónimo que apunta a más de una especie aceptada se declara ambiguo (no se cruza)."""

    def __init__(self, flora):
        self.acc = {}
        for s in flora["species"]:
            self.acc.setdefault(_sin_acentos(s[3]), set()).add(s[0])
        self.syn = {}
        for row in flora.get("synonyms") or []:
            self.syn.setdefault(_sin_acentos(row[0]), set()).add(row[1])
        self.name = {s[0]: s[3] for s in flora["species"]}

    def buscar(self, *nombres):
        """Devuelve (id | None, resultado, nombre_usado)."""
        for n in nombres:
            k = _sin_acentos(n)
            if not k:
                continue
            ids = self.acc.get(k)
            if ids and len(ids) == 1:
                return next(iter(ids)), "aceptado", n
            ids = self.syn.get(k)
            if ids and len(ids) == 1:
                return next(iter(ids)), "sinonimo", n
            if ids:
                return None, "ambiguo", n
        return None, "sin_cruce", nombres[0]


def load_conservation_sources(flora, valid_states):
    """Lee las tres fuentes y devuelve (estados_por_fuente, conservacion, auditoria)."""
    idx = IndiceNombres(flora)
    estados = {"lrf": defaultdict(set), "arb": defaultdict(set)}
    cons = defaultdict(dict)
    audit = []

    def nombre_fuente(sp, usado):
        """Nombre con el que la fuente cita la especie, si difiere del aceptado."""
        return {} if _sin_acentos(usado) == _sin_acentos(idx.name.get(sp, "")) else {"nf": usado}

    def anotar(fuente, nombre, res, sp, extra=""):
        audit.append({"fuente": fuente, "nombre_fuente": nombre, "resultado": res,
                      "id": sp if sp is not None else "", "nombre_aceptado": idx.name.get(sp, ""), "nota": extra})

    # Libro Rojo 2020: fichas (selección del estado Lara)
    if F_LR_FICHAS.exists():
        for r in _leer_csv(F_LR_FICHAS):
            sp, res, usado = idx.buscar(r["nombre"])
            anotar("lrf", r["nombre"], res, sp)
            if sp is None:
                continue
            sts = {s for s in r["estados"].split() if s in valid_states}
            estados["lrf"][sp] |= sts
            a0, a1 = r.get("alt_min"), r.get("alt_max")
            cons[sp]["lrf"] = {
                "c": r["categoria"], "cr": r["criterios"], "p": int(r["pagina_libro"]),
                "est": sorted(sts), **({"alt": [int(a0), int(a1)]} if a0 and a1 else {}),
                **({"dud": r["estados_dudosos"].split()} if r.get("estados_dudosos") else {}),
                **nombre_fuente(sp, usado),
            }
    else:
        log(f"   [omitido] no existe {F_LR_FICHAS.relative_to(ROOT)}")

    # Libro Rojo 2003 según las tablas de cambios de la 2.ª edición
    if F_LR_CAMBIOS.exists():
        filas = _leer_csv(F_LR_CAMBIOS)
        orden = {"cambio_categoria": 0, "eliminada": 1, "nombre_actualizado": 2}
        for r in sorted(filas, key=lambda r: orden[r["tipo"]]):
            sp, res, usado = idx.buscar(r["nombre_2020"], r["nombre_2003"])
            anotar("lr03", r["nombre_2020"] or r["nombre_2003"], res, sp, r["tipo"])
            if sp is None or "lr03" in cons[sp]:
                continue   # un cambio de categoría ya incluye el nombre de 2003
            e = {"t": {"cambio_categoria": "cambio", "eliminada": "eliminada", "nombre_actualizado": "nombre"}[r["tipo"]],
                 "p": int(r["pagina_libro"])}
            if r["tipo"] == "cambio_categoria":
                e.update({"c03": r["cat_2003"], "c20": r["cat_2020"], "arg": r["argumento"]})
            if r["tipo"] == "eliminada":
                e["arg"] = r["argumento"]
            if r["nombre_2003"] and _sin_acentos(r["nombre_2003"]) != _sin_acentos(idx.name.get(sp, "")):
                e["n03"] = r["nombre_2003"]
            if r["nombre_2020"]:
                e.update(nombre_fuente(sp, r["nombre_2020"]))
            cons[sp]["lr03"] = e
    else:
        log(f"   [omitido] no existe {F_LR_CAMBIOS.relative_to(ROOT)}")

    # Árboles endémicos (Provita & BGCI 2022, vía GBIF)
    if F_ARBOLES.exists():
        sin_estado = 0
        for r in _leer_csv(F_ARBOLES):
            sp, res, usado = idx.buscar(r["nombre"])
            anotar("arb", r["nombre"], res, sp)
            if sp is None:
                continue
            sts = set()
            for e in r["estados"].split(";"):
                sig = ESTADO_SIGLA.get(_sin_acentos(e))
                if sig in valid_states:
                    sts.add(sig)
                elif e.strip():
                    sin_estado += 1   # p. ej. «Venezuela»: presencia nacional sin estado
            estados["arb"][sp] |= sts
            cons[sp]["arb"] = {"c": r["categoria"], "k": int(r["gbif_key"]), "est": sorted(sts),
                               "ref": r["fuente_evaluacion"], **nombre_fuente(sp, usado)}
        if sin_estado:
            log(f"   árboles endémicos: {sin_estado} localidades sin estado reconocible (se conservan solo como presencia nacional)")
    else:
        log(f"   [omitido] no existe {F_ARBOLES.relative_to(ROOT)} (ejecuta scripts/descargar_arboles_endemicos.py)")

    with F_AUDIT_CONS.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["fuente", "nombre_fuente", "resultado", "id", "nombre_aceptado", "nota"])
        w.writeheader()
        w.writerows(audit)
    resumen = defaultdict(lambda: defaultdict(int))
    for a in audit:
        resumen[a["fuente"]][a["resultado"]] += 1
    log("   cruce de nombres (conservación): " + "; ".join(f"{k}: {dict(v)}" for k, v in resumen.items()))
    return estados, cons


def leido_publico(texto):
    """Dónde se leyó una obra, para la web: sin nombres de archivo ni notas sobre ellos (decisión del
    autor, 2026-12-12: se cita la obra, nunca el archivo). protologos_ubicacion.csv los conserva."""
    import re
    t = (texto or "").strip()
    if "PDF" not in t and ".pdf" not in t.lower():
        return t
    notas = []
    for x in re.split(r";\s*(?![^()]*\))|[();]|,\s*(?=parte )", re.sub(r"\((pid|SciELO)[^()]*\)", "", t)):
        x = re.sub(r"\s+([,;.])", r"\1", x.strip(" ,)"))
        if not x or re.fullmatch(r"\d+|[a-z]+\d{4}", x) or ".pdf" in x.lower() or re.match(r"(PDF|Revista$|el (nombre del )?archivo|página impresa = PDF|copia de|BioStor)", x):
            continue
        notas.append(x)
    return "; ".join(["Copia de la publicación original", *notas])


def load_protologos(flora, valid_states):
    """Estados por especie de data-curacion/protologos_ubicacion.csv y protologos.json con el detalle.

    Cada fila es una lectura de la obra (tipo, paratipos o distribución) con su página. Se cruza por
    powo_id y se exige que el nombre sea el aceptado de flora.json: si no, la fila se descarta con aviso.
    Una sigla de estado desconocida detiene el paso (nada se reinterpreta). Una sigla con «?»
    (p. ej. «AM?») es un estado dudoso: va a la evidencia proQ, que no cuenta como presencia.
    La columna fuera_de_venezuela anota el país donde la obra sitúa el tipo o el material cuando
    está fuera del país (la ficha lo explica junto al endemismo: POWO/WCVP manda).
    La columna cultivada = «si» marca el material que la obra cita de plantas cultivadas (huertos,
    jardines): sus estados van a la evidencia proC («Cultivada · revisión»), aparte de la presencia
    silvestre (decisión del autor, 2026-12-08)."""
    import citas
    estados = defaultdict(set)  # una fila sin estado (la obra no lo da) solo va al detalle
    dudosos = defaultdict(set)
    cultivados = defaultdict(set)
    det = defaultdict(list)
    if not F_PROTOLOGOS.exists():
        log(f"   [omitido] no existe {F_PROTOLOGOS.relative_to(ROOT)}")
        return estados, dudosos, cultivados
    por_powo = {s[19]: s for s in flora["species"] if s[19]}
    descartadas = []
    for r in _leer_csv(F_PROTOLOGOS):
        s = por_powo.get(r["powo_id"].strip())
        if s is None or _sin_acentos(s[3]) != _sin_acentos(r["nombre_aceptado"]):
            descartadas.append(r["nombre_aceptado"])
            continue
        todos = r["estados"].split()
        sts = [x for x in todos if not x.endswith("?")]
        stq = [x[:-1] for x in todos if x.endswith("?")]
        malas = [x for x in sts + stq if x not in valid_states]
        if malas:
            sys.exit(f"protologos_ubicacion.csv: sigla de estado desconocida {malas} en {r['nombre_aceptado']}")
        a0, a1 = r["alt_min"].strip(), r["alt_max"].strip()
        if (a0 or a1) and not (a0 and a1 and int(a0) <= int(a1)):
            sys.exit(f"protologos_ubicacion.csv: altitud incompleta o invertida en {r['nombre_aceptado']}")
        cult = (r.get("cultivada") or "").strip().lower()
        if cult not in ("", "si"):
            sys.exit(f"protologos_ubicacion.csv: cultivada debe ser «si» o vacía ({r['nombre_aceptado']}: {cult!r})")
        if cult and (stq or not sts):
            sys.exit(f"protologos_ubicacion.csv: una fila cultivada necesita estados firmes ({r['nombre_aceptado']})")
        if cult:
            cultivados[s[0]] |= set(sts)
        elif sts:
            estados[s[0]] |= set(sts)
        if stq:
            dudosos[s[0]] |= set(stq)
        det[s[0]].append({k: v for k, v in {
            "est": sts, "estQ": stq, "cult": 1 if cult else 0, "fuera": (r.get("fuera_de_venezuela") or "").strip(), "loc": r["localidad"], "alt": [int(a0), int(a1)] if a0 else None,
            "ev": r["evidencia"], "ej": r["ejemplares"], "cita": r["cita"], "p": r["pagina"],
            "url": r["url"], "leido": leido_publico(r["leido_en"]), "nota": citas.nota_publica(r["nota"]),
            "corta": citas.corta(r["cita"]),
        }.items() if v})
    if descartadas:
        log(f"   AVISO protólogos sin cruce exacto (powo_id + nombre aceptado), no se usan: {', '.join(descartadas)}")
    obras = {d["cita"] for l in det.values() for d in l}
    # Citas que no se han podido completar (data-curacion/citas_protologos.csv, estado «incompleta»):
    # la web las marca como tales (scripts/citas_protologos.py)
    import citas_protologos
    incompletas = sorted({r["cita"] for r in citas_protologos.cargar() if r["estado"] == "incompleta"} & obras)
    dump_json({"meta": {"generado": time.strftime("%Y-%m-%d %H:%M"),
                        "fuente": str(F_PROTOLOGOS.relative_to(ROOT)).replace("\\", "/"),
                        "especies": len(det), "obras": len(obras),
                        "con_estado": sum(1 for l in det.values() if any(d.get("est") for d in l)),
                        "citas_incompletas": incompletas},
               "species": {str(k): v for k, v in sorted(det.items())}}, OUT / "protologos.json")
    log(f"   protólogos: {len(det)} especies, {len(obras)} obras; material cultivado: "
        f"{sum(len(v) for v in cultivados.values())} pares especie-estado")
    return estados, dudosos, cultivados


def build_conservation(cons):
    meta = {
        "generado": time.strftime("%Y-%m-%d %H:%M"),
        "fuentes_archivo": {
            "lr03": "data-curacion/libro_rojo_2020_cambios_2003.csv (Huérfano et al. 2020, pp. 129-131)",
            "lrf": "data-curacion/libro_rojo_2020_fichas_lara.csv (Huérfano et al. 2020, fichas; selección del estado Lara)",
            "arb": "data-fuentes/listas_rojas/arboles_endemicos_provita_bgci_2022.csv (GBIF, DOI 10.15468/vfkuxf)",
        },
    }
    if F_ARBOLES.exists():
        with F_ARBOLES.open("r", encoding="utf-8") as f:
            cab = [line[1:].strip() for line in f if line.startswith("#")]
        meta["arb_descarga"] = " · ".join(cab)
    dump_json({"meta": meta, "species": {str(k): v for k, v in sorted(cons.items())}}, OUT / "conservacion.json")
    log(f"   conservacion.json: {len(cons)} especies")


def build_evidence(states_full, flora, fichas, points):
    log("2) Reconstruyendo evidencia estatal por fuente...")
    species = flora["species"]
    pid_to_id = {s[19]: s[0] for s in species}
    valid_states = set(states_full)

    ev = defaultdict(lambda: {"cat": set(), "catQ": set(), "hg": set(), "hgc": set(), "hp": set(), "hpc": set(), "het": set(),
                              "lrf": set(), "arb": set(), "pro": set(), "proQ": set(), "proC": set(),
                              "gg": {}, "gp": {}, "reg": [], "regc": set(), "regcO": [], "res": set()})

    # 2a. Registros originales (auditoria_taxonomia.csv)
    stats = defaultdict(int)
    with (CUR / "auditoria_taxonomia.csv").open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            sp = pid_to_id.get((row.get("powo_id") or "").strip())
            if sp is None:
                stats["sin_especie_aceptada"] += 1
                continue
            sts = {s for s in (row.get("estados") or "").split() if s in valid_states}
            fuentes = row.get("fuentes") or ""
            if "Catálogo" in fuentes or "Catalogo" in fuentes:
                ev[sp]["cat"] |= sts
                ev[sp]["catQ"] |= {s for s in (row.get("estados_dudosos") or "").split() if s in valid_states}
                stats["cat"] += 1
            elif fuentes.startswith("GBIF"):
                ev[sp]["hg"] |= sts
                # Ejemplares cultivados (procesar_gbif.py → estados_cultivados): «Cultivada (herbario)», aparte
                ev[sp]["hgc"] |= {s for s in (row.get("estados_cultivados") or "").split() if s in valid_states}
                stats["gbif_herb"] += 1
            elif fuentes.startswith("PteridoPortal"):
                ev[sp]["hp"] |= sts
                # Ejemplares cultivados (procesar_pteridoportal.py → estados_cultivados): «Cultivada · herbario
                # PteridoPortal», aparte de la de GBIF (decisión del autor, 2026-12-12)
                ev[sp]["hpc"] |= {s for s in (row.get("estados_cultivados") or "").split() if s in valid_states}
                stats["pterido_herb"] += 1
            else:
                stats["otras(" + fuentes + ")"] += 1
    log(f"   auditoria_taxonomia: {dict(stats)}")

    # 2a-bis. Listas rojas con distribución estatal (cada una por separado)
    cons_states, cons = load_conservation_sources(flora, valid_states)
    for key, by_sp in cons_states.items():
        for sp, sts in by_sp.items():
            ev[sp][key] |= sts
    build_conservation(cons)

    # 2a-ter. Protólogos y literatura taxonómica (localidad del tipo, con página)
    pro_firmes, pro_dudosos, pro_cult = load_protologos(flora, valid_states)
    for sp, sts in pro_firmes.items():
        ev[sp]["pro"] |= sts
    for sp, sts in pro_dudosos.items():
        ev[sp]["proQ"] |= sts
    for sp, sts in pro_cult.items():
        ev[sp]["proC"] |= sts

    idx = PolyIndex(list(states_full.values()), list(states_full.keys()), TOLERANCIA_FRONTERA_GRADOS)

    # 2a-quater. Ejemplares sin coordenadas, con el estado de su etiqueta (scripts/ejemplares_etiqueta.py)
    import ejemplares_etiqueta
    et_estados, et_datos = ejemplares_etiqueta.cargar(flora, lambda lon, lat: set(idx.hits(lon, lat)))
    malas = {s for sts in et_estados.values() for s in sts} - valid_states
    if malas:
        sys.exit(f"ejemplares_etiqueta.csv: sigla de estado desconocida {sorted(malas)}")
    for sp, sts in et_estados.items():
        ev[sp]["het"] |= sts
    dump_json(et_datos, OUT / "ejemplares_etiqueta.json")

    # 2b. GPS -> estado (punto en polígono)
    by_state, placed = points_by_polygon(points, idx)
    for st, d in by_state.items():
        for src, key in (("G", "gg"), ("P", "gp")):
            for sp, n in d[src].items():
                ev[sp][key][st] = ev[sp][key].get(st, 0) + n
    log(f"   puntos GPS ubicados en algún estado: {placed:,}/{len(points):,}")

    # 2c. Bibliografía regional
    for sid, d in fichas["species"].items():
        for r in d.get("regionales", []) or []:
            sts = sorted(s for s in (r.get("states") or []) if s in valid_states)
            # Planta que la obra da como cultivada: sus estados van a «regc» (no son presencia silvestre;
            # decisión del autor, 2026-12-13); la obra solo entra en «reg» si también la da silvestre
            if not r.get("cultivada"):
                # tercer elemento: lugares de la obra donde nombra la especie (scripts/lugares_obras.py)
                ev[int(sid)]["reg"].append([r["id"], sts] + ([r["lugares"]] if r.get("lugares") else []))
            cult = sorted(s for s in (r.get("states_cult") or []) if s in valid_states)
            if cult:
                ev[int(sid)]["regc"].update(cult)
                ev[int(sid)]["regcO"].append([r["id"], cult])

    # 2c-bis. Altitud propia del Catálogo
    cat_alt = catalog_altitude(flora)

    # 2d. Residuo de auditoría
    res_pairs = 0
    for s in species:
        e = ev[s[0]]
        explained = e["cat"] | e["hg"] | e["hp"] | e["lrf"] | e["arb"] | e["pro"] | e["het"] | set(e["gg"]) | set(e["gp"])
        # (las evidencias cultivadas, hgc, hpc y proC, no entran en el campo 15: no pueden explicar un residuo)
        for _, sts, *_ in e["reg"]:
            explained |= set(sts)
        rest = {x for x in s[15] if x not in explained}
        if rest:
            e["res"] = rest
            res_pairs += len(rest)
    log(f"   residuo (estados de flora.json sin fuente desagregada): {res_pairs} pares especie-estado")

    out = {}
    fichas_sp = (fichas or {}).get("species", {})
    n_ref = Counter()
    for sp, e in ev.items():
        o = {}
        e["catQ"] -= e["cat"]  # si otra fila del Catálogo lo da como firme, prevalece la firme
        e["proQ"] -= e["pro"]  # idem con los protólogos
        for k in ("cat", "catQ", "hg", "hgc", "hp", "hpc", "het", "lrf", "arb", "pro", "proQ", "proC", "regc", "res"):
            if e[k]:
                o[k] = sorted(e[k])
        for k in ("gg", "gp"):
            if e[k]:
                o[k] = dict(sorted(e[k].items()))
        if e["reg"]:
            o["reg"] = e["reg"]
        if e["regcO"]:
            o["regcO"] = e["regcO"]
        if sp in cat_alt:
            o["catAlt"] = cat_alt[sp]
        elif o.get("cat"):
            ref = altitud_respaldo(fichas_sp.get(str(sp)) or {})
            if ref:
                o["altRef"] = ref
                n_ref[ref[2]] += 1
        if o:
            out[str(sp)] = o
    meta = {
        "generado": time.strftime("%Y-%m-%d %H:%M"),
        "especies_con_evidencia": len(out),
        "puntos_gps_total": len(points),
        "puntos_gps_en_estados": placed,
        "pares_residuo": res_pairs,
        "fuentes_archivo": {
            "cat": "data-curacion/auditoria_taxonomia.csv (Nuevo Catálogo 2008, con correcciones_catalogo.csv)",
            "catQ": "data-curacion/auditoria_taxonomia.csv, columna estados_dudosos (Catálogo marca «?»)",
            "hg": "data-curacion/auditoria_taxonomia.csv (GBIF Herbario, estado por coordenada)",
            "hgc": ("data-curacion/auditoria_taxonomia.csv, columna estados_cultivados (ejemplares cultivados de GBIF: "
                    "jardín, vivero, ejemplar vivo…; calidad_gbif.es_cultivado). No es presencia silvestre ni da altitud"),
            "hp": ("data-curacion/auditoria_taxonomia.csv (PteridoPortal, estado declarado; si la coordenada lo "
                   "contradice, decide la regla de calidad de calidad_gbif.py)"),
            "hpc": ("data-curacion/auditoria_taxonomia.csv, columna estados_cultivados de PteridoPortal (ejemplares "
                    "cultivados; calidad_gbif.es_cultivado). No es presencia silvestre ni da altitud"),
            "het": ("data-curacion/ejemplares_etiqueta.csv (ejemplares sin coordenadas, con el estado de su etiqueta, "
                    "revisados uno a uno; detalle en ejemplares_etiqueta.json)"),
            "gg": "docs/data/ocurrencias_gps.json (src G) × estados.geojson",
            "gp": "docs/data/ocurrencias_gps.json (src P) × estados.geojson",
            "reg": "docs/data/fichas_detalle.json → regionales",
            "regc": ("docs/data/fichas_detalle.json → regionales, filas «cultivada según la obra» (states_cult; "
                     "compilar_regionales.es_fila_cultivada). No es presencia silvestre ni da altitud; «regcO» = "
                     "[obra, estados]"),
            "lrf": "data-curacion/libro_rojo_2020_fichas_lara.csv (Huérfano et al. 2020, fichas)",
            "arb": "data-fuentes/listas_rojas/arboles_endemicos_provita_bgci_2022.csv (Provita & BGCI 2022, GBIF)",
            "pro": "data-curacion/protologos_ubicacion.csv (protólogo o literatura taxonómica, con página; detalle en protologos.json)",
            "proQ": "data-curacion/protologos_ubicacion.csv, estados con «?» (dudosos; no son presencia)",
            "proC": "data-curacion/protologos_ubicacion.csv, filas con cultivada = si (material de plantas cultivadas; no es presencia silvestre)",
            "res": "docs/data/flora.json campo 15 menos todas las anteriores",
            "catAlt": "Transcripción del Nuevo Catálogo (Hoja1, Altitud min/max) con la limpieza de build_web_data.py",
            "altRef": ("Altitud de RESPALDO solo para especies con estados del Catálogo y sin altitud del "
                       "Catálogo: [mín, máx, «gbif»] (rango GBIF validado contra el DEM, con al menos 2 ejemplares; fichas_detalle.json) o "
                       "[mín, máx, «reg», [obras]] (bibliografía regional). Nunca sustituye a catAlt."),
        },
        "altitud_respaldo": dict(n_ref),
    }
    log(f"   altitud de respaldo (sin altitud del Catálogo): {dict(n_ref)}")
    dump_json({"meta": meta, "species": out}, OUT / "evidencia.json")


MIN_EJEMPLARES_GBIF = 2


def altitud_respaldo(ficha):
    """Altitud de respaldo (decisión del autor, 2026-12-01) para una especie que el Catálogo
    cita en algún estado pero sin altitud: primero GBIF (rango ya validado contra el DEM en
    procesar_gbif.py), si no la bibliografía regional (envolvente de sus obras). Se guarda
    con su fuente para mostrarla siempre como tal; nunca se mezcla con catAlt."""
    g = (ficha.get("fuentes") or {}).get("gbif") or {}
    a0, a1 = g.get("alt_min"), g.get("alt_max")
    # al menos MIN_EJEMPLARES_GBIF ejemplares: uno solo puede ser un error de georreferencia
    # (decisión del autor, 2026-12-01); si no, se pasa a la bibliografía regional
    if (a0 is not None or a1 is not None) and (g.get("gps_count") or 0) >= MIN_EJEMPLARES_GBIF:
        a0, a1 = (a0 if a0 is not None else a1), (a1 if a1 is not None else a0)
        return [int(a0), int(a1), "gbif"]
    obras = [r for r in ficha.get("regionales") or [] if r.get("alt_min") is not None or r.get("alt_max") is not None]
    if obras:
        vals = [v for r in obras for v in (r.get("alt_min"), r.get("alt_max")) if v is not None]
        return [int(min(vals)), int(max(vals)), "reg", sorted({r["id"] for r in obras})]
    return None


# ---------------------------------------------------------------------------
# 3b. Altitud según el Nuevo Catálogo (2008), sin mezclar con otras fuentes
# ---------------------------------------------------------------------------
def catalog_altitude(flora):
    """Devuelve {sp_id: [alt_min, alt_max]} tomada SOLO del Nuevo Catálogo (Hoja1 del
    Excel base y, para los pteridófitos, licófitos y gimnospermas, data-curacion/catalogo_2008_escaneo.csv), con las mismas reglas de limpieza del pipeline principal
    (scripts/build_web_data.py -> leer_fuente_excel_principal). Cuando varias filas
    del Catálogo (p. ej. sinónimos) recaen en la misma especie aceptada, se toma la
    envolvente de sus rangos."""
    excel = ROOT / "data-fuentes" / "Base de datos, Plantas vasculares VE.xlsx"
    if not excel.exists():
        # Sin el Excel (dato de terceros no versionado) se conserva la altitud del
        # Catálogo ya publicada, para no borrarla al regenerar otras evidencias.
        prev = OUT / "evidencia.json"
        if prev.exists():
            old = load_json(prev)["species"]
            out = {int(k): v["catAlt"] for k, v in old.items() if "catAlt" in v}
            log(f"   [aviso] no se encontró el Excel base: se conserva catAlt de la versión publicada ({len(out):,} especies)")
            return out
        log("   [omitido] no se encontró el Excel base: sin altitud del Catálogo")
        return {}
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_web_data as bwd  # reglas de limpieza del propio proyecto
    registros, _ = bwd.leer_fuente_excel_principal(str(excel))
    # pteridófitos, licófitos y gimnospermas (pp. 113–182), que el Excel no tiene: transcripción del libro impreso
    registros += bwd.leer_catalogo_escaneo()
    pid_to_id = {s[19]: s[0] for s in flora["species"]}
    binom_pid = {}
    with (CUR / "auditoria_taxonomia.csv").open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if "Cat" in (row.get("fuentes") or "") and row.get("binomio_limpio"):
                binom_pid.setdefault(row["binomio_limpio"], row.get("powo_id") or "")
    out, sin_par = {}, 0
    for r in registros:
        sp = pid_to_id.get(binom_pid.get(r["nombre_original"], ""))
        if sp is None:
            sin_par += 1
            continue
        a0, a1 = r["alt_min"], r["alt_max"]
        if a0 is None and a1 is None:
            continue
        a0 = a0 if a0 is not None else a1
        a1 = a1 if a1 is not None else a0
        if sp in out:
            out[sp] = [min(out[sp][0], a0), max(out[sp][1], a1)]
        else:
            out[sp] = [a0, a1]
    log(f"   altitud del Catálogo: {len(out):,} especies (filas sin especie aceptada: {sin_par})")
    return out


# ---------------------------------------------------------------------------
# 4. GPS por polígono de capas
# ---------------------------------------------------------------------------
LAYERS = {
    # clave: (archivo, función que devuelve la clave legible del feature)
    "anp": ("parques_nacionales.geojson", lambda p, i: i),
    "cuencas": ("cuencas_hidrograficas.geojson", lambda p, i: i),
    "municipio": ("../explorador/data/municipios.geojson", lambda p, i: p["id"]),   # scripts/municipios.py
    "ecosistemas": ("Altura_ecosistemas_estados_web.geojson", lambda p, i: i),
    "zonas": ("zonas_regionales.geojson", lambda p, i: i),
}


def zonas_ids():
    """Sello de orden: id_obra de cada polígono de zonas_regionales.geojson, por posición.
    celdas.json y areas_gps.json indexan las zonas por POSICIÓN; si la capa cambia (se quita o
    añade una obra) sin regenerarlos, las zonas apuntarían a obras equivocadas. El explorador y
    scripts/verificar_analisis_areas.mjs comparan este sello con la capa."""
    ps = [ft.get("properties") or {} for ft in load_json(DATA / "zonas_regionales.geojson")["features"]]
    return [f"{p.get('id_obra')}#{p['lugar']}" if p.get("lugar") else p.get("id_obra") for p in ps]


def build_area_gps(points):
    log("3) Cruce GPS × polígonos de capas temáticas...")
    out = {}
    for layer, (fname, keyf) in LAYERS.items():
        path = DATA / fname
        if not path.exists():
            log(f"   [omitido] {fname} no existe")
            continue
        gj = load_json(path)
        geoms, keys = [], []
        for i, ft in enumerate(gj["features"]):
            if not ft.get("geometry"):
                continue
            g = fix(ft["geometry"])
            if g.is_empty or g.geom_type in ("Point", "MultiPoint"):
                continue
            geoms.append(g)
            keys.append(keyf(ft["properties"], i))
        idx = PolyIndex(geoms, keys)
        res, placed = points_by_polygon(points, idx)
        layer_out = {}
        for k, d in res.items():
            layer_out[str(k)] = {
                "G": sorted([[sp, n] for sp, n in d["G"].items()]),
                "P": sorted([[sp, n] for sp, n in d["P"].items()]),
            }
        out[layer] = layer_out
        log(f"   {layer}: {len(geoms)} polígonos, {placed:,} puntos dentro")
    out["zonas_ids"] = zonas_ids()
    dump_json(out, OUT / "areas_gps.json")


# ---------------------------------------------------------------------------
# 5. Complemento WCVP
# ---------------------------------------------------------------------------
def open_wcvp_member(zf: zipfile.ZipFile, name: str):
    return io.TextIOWrapper(zf.open(name), encoding="utf-8", newline="")


def build_wcvp(flora):
    zips = sorted(glob.glob(str(ROOT / "data-wcvp" / "wcvp*.zip")))
    if not zips:
        log("4) [omitido] No hay data-wcvp/wcvp*.zip")
        return
    log(f"4) Complemento WCVP desde {Path(zips[-1]).name}...")
    wanted = {s[19]: s[0] for s in flora["species"]}
    zf = zipfile.ZipFile(zips[-1])
    names_member = next(n for n in zf.namelist() if n.endswith("wcvp_names.csv"))
    dist_member = next(n for n in zf.namelist() if n.endswith("wcvp_distribution.csv"))

    taxa = {}
    pnid_to_sp = {}
    formula_genero = {}   # notogéneros: «Brassica × Mutarda» (hybrid_formula de la fila del género)
    rd = csv.DictReader(open_wcvp_member(zf, names_member), delimiter="|")
    for r in rd:
        if r.get("taxon_rank") == "Genus" and r.get("genus_hybrid") and r.get("hybrid_formula"):
            formula_genero[r["genus"]] = r["hybrid_formula"].strip()
        pid = r.get("powo_id") or r.get("ipni_id")
        sp = wanted.get(pid)
        if sp is None or r.get("taxon_status") != "Accepted":
            continue
        pnid_to_sp[r["plant_name_id"]] = sp
        pub = (r.get("place_of_publication") or "").strip()
        vol = (r.get("volume_and_page") or "").strip()
        taxa[sp] = {
            "a": (r.get("taxon_authors") or "").strip(),
            "pub": re.sub(r"\s+,", ",", (pub + (" " + vol if vol else "")).strip()),
            "yr": (r.get("first_published") or "").strip().strip("()"),
            # Forma de vida y bioma en español (scripts/traducir_wcvp.py)
            "lf": forma_de_vida(r.get("lifeform_description") or ""),
            "cl": bioma(r.get("climate_description") or ""),
            "geo": (r.get("geographic_area") or "").strip(),
            "rk": (r.get("taxon_rank") or "").strip(),
            # Híbridos (signo «×» del nombre): «g» = notogénero (× delante del género), «s» =
            # notoespecie (× delante del epíteto); hf = padres según la WCVP (hybrid_formula)
            "hy": "g" if (r.get("genus_hybrid") or "").strip() else "s" if (r.get("species_hybrid") or "").strip() else "",
            "hf": (r.get("hybrid_formula") or "").strip(),
            "_gen": (r.get("genus") or "").strip(),
        }
    log(f"   taxones aceptados emparejados: {len(taxa):,}/{len(wanted):,}")

    tdwg = tabla_tdwg()
    areas = {}
    area_list = []
    nat = defaultdict(list)
    intro = defaultdict(list)
    ven = {}
    ven_dudosa = {}   # áreas de Venezuela que la WCVP marca con presencia dudosa (location_doubtful)
    rd = csv.DictReader(open_wcvp_member(zf, dist_member), delimiter="|")
    for r in rd:
        sp = pnid_to_sp.get(r["plant_name_id"])
        if sp is None:
            continue
        code = r.get("area_code_l3") or ""
        if not code:
            continue
        if code not in areas:
            areas[code] = len(area_list)
            # Nombres TDWG en español (data-curacion/tdwg_es.csv); se detiene si falta alguno
            area_list.append([code, *area_tdwg(tdwg, code, r.get("region") or "", r.get("continent") or "")])
        ai = areas[code]
        flag = 0
        if r.get("extinct") == "1":
            flag |= 1
        if r.get("location_doubtful") == "1":
            flag |= 2
        item = ai if flag == 0 else [ai, flag]
        (intro if r.get("introduced") == "1" else nat)[sp].append(item)
        if code in AREAS_VENEZUELA:
            ven.setdefault(sp, {})[code] = "i" if r.get("introduced") == "1" else "n"
            if flag & 2:
                ven_dudosa.setdefault(sp, []).append(code)
    for sp, t in taxa.items():
        gen = t.pop("_gen", "")
        if t.get("hy") == "g" and not t.get("hf"):
            t["hfg"] = formula_genero.get(gen, "")   # sin fórmula propia: la del notogénero
        if nat.get(sp):
            t["nat"] = nat[sp]
        if intro.get(sp):
            t["int"] = intro[sp]
        if ven.get(sp):
            t["ven"] = ven[sp]
        if ven_dudosa.get(sp):
            t["venQ"] = ven_dudosa[sp]
        for k in [k for k, v in t.items() if v in ("", None)]:
            del t[k]
    dump_json({
        "meta": {"fuente": Path(zips[-1]).name, "taxones": len(taxa), "idioma": "es (forma de vida, bioma y áreas TDWG traducidos; «geo» es el resumen original en inglés)",
                 "flags": {"1": "extinto en el área", "2": "localidad dudosa"}},
        "areas": area_list,
        "taxa": {str(k): v for k, v in taxa.items()},
    }, OUT / "wcvp.json")


# ---------------------------------------------------------------------------
# 6. Capa altitud × estado × unidad de paisaje (para el analizador de áreas)
# ---------------------------------------------------------------------------
ALT_SIMPLIFY_TOL = 0.0025


def short_up(s: str) -> str:
    """'Subregión D.5. Cordillera de la Costa Oriental' -> 'Cordillera de la Costa Oriental'"""
    import re
    return re.sub(r"^(Subregi[oó]n|Regi[oó]n)\s+[A-Z](\.\d+)*\.?\s*", "", str(s or "")).strip()


def altitude_bands(capa=None):
    """Franjas de 200 m del SRTM por estado y unidad de paisaje (scripts/franjas_srtm.py; decisión del autor,
    2026-12-16) como [(propiedades, geometría a resolución completa)].
    Propiedades: s (sigla), a0/a1 (m), u (unidad de paisaje), r (región)."""
    import franjas_srtm
    # con capa=ALTURA_UP, las franjas de la capa nacional (solo para los límites de las unidades de paisaje)
    gj = load_json(capa or franjas_srtm.asegurar())
    has_zero = any((f["properties"].get("DN") == 0) for f in gj["features"])
    out = []
    for ft in gj["features"]:
        p = ft["properties"]
        dn = p.get("DN")
        if dn is None:
            continue
        g = fix(ft["geometry"])
        if g.is_empty:
            continue
        # Misma convención que el portal original (map.js, preprocessAltitudeGeoJSON)
        if has_zero:
            a0, a1 = (4600, 9999) if dn >= 4600 else (max(0, dn), max(0, dn) + 200)
        else:
            a0, a1 = (max(0, dn - 200), 9999) if dn >= 4600 else (max(0, dn - 200), max(200, dn))
        out.append(({"s": state_code(p), "a0": a0, "a1": a1,
                     "u": short_up(p.get("Subregión")), "r": short_up(p.get("Región")).split(".")[0].strip()}, g))
    return out


PAISAJE_SIMPLIFY_TOL = 0.004   # grados (~440 m): capa solo para dibujar y elegir la unidad


def build_paisajes(bandas):
    """Capa de unidades de paisaje (Huber & Oliveira-Miranda 2010): las bandas de altitud de cada
    unidad unidas en un solo polígono, con su región (Costas e islas, Llanuras bajas, Colinas,
    Montañas). Solo para dibujar y elegir la unidad en el mapa: los cálculos usan celdas.json."""
    from shapely.ops import unary_union
    por_unidad, region = defaultdict(list), {}
    for props, g in bandas:
        if props.get("u"):
            por_unidad[props["u"]].append(g)
            region[props["u"]] = props.get("r") or ""
    feats = []
    for u in sorted(por_unidad):
        g = unary_union(por_unidad[u]).simplify(PAISAJE_SIMPLIFY_TOL, preserve_topology=True)
        if not g.is_empty:
            feats.append({"type": "Feature", "properties": {"unidad": u, "region": region[u]}, "geometry": round_coords(mapping(g))})
    dump_json({"type": "FeatureCollection", "features": feats}, OUT / "paisajes.geojson")
    log(f"   unidades de paisaje: {len(feats)}")


def build_altitude_layer():
    log("5) Unidades de paisaje (límites de la capa nacional)...")
    build_paisajes(altitude_bands(ALTURA_UP))


# ---------------------------------------------------------------------------
# 5-bis. Celdas de análisis: estado × unidad de paisaje × banda de 200 m × formación
# ---------------------------------------------------------------------------
CELL_SIMPLIFY_TOL = 0.004   # grados (~440 m), solo para dibujar y cruzar polígonos dibujados
CELL_MANCHA_MIN = 0.2       # km²: en celdas_geo.json se quitan manchas y huecos menores (nunca la mancha mayor)


def _geometria_ligera(g):
    """Celda para celdas_geo.json: sin manchas ni huecos diminutos y simplificada. Las superficies que
    muestra la web salen de celdas.json, calculadas con la geometría completa."""
    from shapely.geometry import MultiPolygon, Polygon
    km2 = lambda p: p.area * 111.32 * 110.57 * 0.99   # aproximada: solo decide qué mancha es diminuta
    ps = [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon"]
    if not ps:
        return g
    mayor = max(ps, key=lambda p: p.area)
    return MultiPolygon([Polygon(p.exterior, [h for h in p.interiors if km2(Polygon(h)) >= CELL_MANCHA_MIN])
                         for p in ps if p is mayor or km2(p) >= CELL_MANCHA_MIN]).simplify(CELL_SIMPLIFY_TOL, preserve_topology=True)


def build_celdas(points):
    """Base del analizador de áreas. Cada celda = banda altitudinal (estado, unidad de
    paisaje, 200 m) ∩ formación vegetal (Huber & Oliveira-Miranda 2010). Superficies
    geodésicas (WGS84) calculadas con la geometría completa. Escribe:
      celdas.json      índice ligero: celdas, superficies, piezas de ANP/cuencas/municipios/zonas
                       por celda y celda de cada punto GPS (alineada con ocurrencias_gps.json)
      celdas_geo.json  geometría simplificada de las celdas (solo para polígonos dibujados
                       o subidos y para dibujar un recorte en el mapa)
    La capa de formaciones tiene solapes entre polígonos: cada trozo se asigna a la
    PRIMERA formación de la capa que lo contiene (sin contar dos veces la superficie);
    los solapes se listan en data-curacion/auditoria_solapes_formaciones.csv."""
    from concurrent.futures import ThreadPoolExecutor
    from shapely import STRtree as _Tree
    from shapely.geometry import Point as _P
    import formaciones_gps
    fg = formaciones_gps.cargar()   # al principio: si falta o no corresponde, se detiene sin calcular nada
    try:
        from pyproj import Geod
    except ImportError:  # pragma: no cover
        sys.exit("Falta pyproj (pip install pyproj) para las superficies geodésicas")
    geod = Geod(ellps="WGS84")
    area = lambda g: abs(geod.geometry_area_perimeter(g)[0]) if not g.is_empty else 0.0

    log("5-bis) Celdas de análisis (banda × formación vegetal)...")
    bands = altitude_bands()
    eco_gj = load_json(DATA / "Altura_ecosistemas_estados_web.geojson")
    names, eco_geoms = [], []
    for ft in eco_gj["features"]:
        nm = (ft["properties"].get("ecosistema") or ft["properties"].get("FV_VE") or "").strip()
        if nm not in names:
            names.append(nm)
            eco_geoms.append(fix(ft["geometry"]))
        else:   # mismo nombre en varias piezas: se unen
            k = names.index(nm)
            eco_geoms[k] = unary_union([eco_geoms[k], fix(ft["geometry"])])
    # Formaciones disjuntas (orden de la capa) + auditoría de solapes
    disj, acc, solapes = [], None, []
    for k, g in enumerate(eco_geoms):
        if acc is not None and g.intersects(acc):
            ov = g.intersection(acc)
            if area(ov) > 1e4:
                for j in range(k):
                    a = area(g.intersection(eco_geoms[j])) if g.intersects(eco_geoms[j]) else 0
                    if a > 1e4:
                        solapes.append({"formacion": names[k], "solapa_con": names[j], "km2": round(a / 1e6, 2), "asignado_a": names[j]})
            g = g.difference(acc)
        disj.append(g)
        acc = g if acc is None else unary_union([acc, g])
    with (CUR / "auditoria_solapes_formaciones.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["formacion", "solapa_con", "km2", "asignado_a"], lineterminator="\n")
        w.writeheader(); w.writerows(solapes)
    log(f"   solapes entre formaciones: {len(solapes)} pares, {sum(x['km2'] for x in solapes):.0f} km² (auditoría en data-curacion/)")

    tree_e = _Tree(disj)
    cells, geoms = [], []
    for props, b in bands:
        used = None
        for j in sorted(int(x) for x in tree_e.query(b)):
            if not b.intersects(disj[j]):
                continue
            g = b.intersection(disj[j])
            a = area(g)
            if a < 1e3:
                continue
            cells.append([props["s"], props["u"], props["a0"], props["a1"], j, round(a)]); geoms.append(g)
        rest = b.difference(acc)
        a = area(rest)
        if a >= 1e3:
            cells.append([props["s"], props["u"], props["a0"], props["a1"], -1, round(a)]); geoms.append(rest)
    log(f"   {len(cells):,} celdas · {sum(c[5] for c in cells) / 1e6:,.0f} km²"
        f" (sin formación asignada: {sum(c[5] for c in cells if c[4] < 0) / 1e6:,.0f} km²)")
    tree_c = _Tree(geoms)

    def cortes(g):
        """La geometría y sus trozos en cada celda (en hilos: shapely libera el intérprete al cortar)."""
        geom = fix(g)
        return geom, [(i, geoms[i].intersection(geom)) for i in sorted(int(x) for x in tree_c.query(geom, predicate="intersects"))]

    def repartir(gs):
        """[(superficie, [[celda, m²], …]), …] de cada geometría, en el mismo orden."""
        salida = []
        with ThreadPoolExecutor(4) as ex:
            for geom, trozos in ex.map(cortes, gs):
                medidos = [[i, round(a)] for i, a in ((i, area(t)) for i, t in trozos) if a >= 1e3]
                salida.append((round(area(geom)), medidos))
        return salida

    capas = {}
    for key in ("anp", "cuencas", "municipio"):
        fname, keyf = LAYERS[key]
        gj = load_json(DATA / fname)
        con = [(str(keyf(ft["properties"], i)), ft["geometry"]) for i, ft in enumerate(gj["features"]) if ft.get("geometry")]
        capas[key] = {k: trozos for (k, _), (_, trozos) in zip(con, repartir([g for _, g in con]))}
        log(f"   {key}: {len(capas[key])} polígonos repartidos en celdas")
    zonas = {}
    fts = load_json(DATA / "zonas_regionales.geojson")["features"]
    # Muchas obras comparten área (un parque, un municipio): cada una se mide una sola vez
    unicas = {json.dumps(ft["geometry"]): ft["geometry"] for ft in fts if ft.get("geometry") and "Point" not in ft["geometry"]["type"]}
    hechas = dict(zip(unicas, repartir(unicas.values())))
    log(f"   zonas de obras: {len(unicas)} áreas distintas repartidas en celdas")
    for i, ft in enumerate(fts):
        g = ft.get("geometry")
        if not g:
            continue
        if g["type"] in ("Point", "MultiPoint"):
            pts = [g["coordinates"]] if g["type"] == "Point" else g["coordinates"]
            zonas[str(i)] = {"puntos": sorted({int(c) for x, y in pts for c in tree_c.query(_P(x, y), predicate="intersects")})}
        else:
            m2, trozos = hechas[json.dumps(g)]
            zonas[str(i)] = {"area": m2, "celdas": trozos}
    # Celda de cada punto GPS (misma posición que en ocurrencias_gps.json → points)
    pts = [_P(p[2], p[1]) for p in points]
    pi, ci = tree_c.query(pts, predicate="intersects")
    pcell = [-1] * len(points)
    for a, b in zip(pi.tolist(), ci.tolist()):
        if pcell[a] < 0:
            pcell[a] = b
    log(f"   puntos GPS asignados a una celda: {sum(1 for c in pcell if c >= 0):,}/{len(points):,}")
    # Ejemplares de cada punto cuya formación está clara en el mapa (para analizar una formación como zona)
    dump_json({
        "meta": {"generado": time.strftime("%Y-%m-%d %H:%M"), "n_puntos_gps": len(points),
                 "formacion_contraste": fg["meta"]["contraste"], "formacion_margen_km": fg["meta"]["margen_mapa_km"],
                 "campos_celda": ["estado", "unidad_paisaje", "alt_min", "alt_max", "formacion (índice; -1 = sin formación)", "superficie_m2"],
                 "fuentes": "Franjas de 200 m del SRTM de 1″ (USGS 2014; scripts/franjas_srtm.py) × unidades de paisaje y formaciones vegetales (Huber & Oliveira-Miranda 2010)"},
        "formaciones": names, "celdas": cells, "anp": capas["anp"], "cuencas": capas["cuencas"], "municipio": capas["municipio"],
        "zonas": zonas, "zonas_ids": zonas_ids(), "gps_celda": pcell, "gps_formacion": fg["puntos"],
    }, OUT / "celdas.json")
    feats = [{"type": "Feature", "properties": {"c": i}, "geometry": round_coords(mapping(_geometria_ligera(g)), nd=3)}
             for i, g in enumerate(geoms)]
    dump_json({"type": "FeatureCollection", "features": feats}, OUT / "celdas_geo.json")


# ---------------------------------------------------------------------------
# 7. Índice de obras regionales con correcciones curadas
# ---------------------------------------------------------------------------
def build_obras(states_full):
    log("6) Índice de obras (regionales_index.json + obras_complemento.csv)...")
    # Estados declarados por cada obra que su polígono (zonas_regionales.geojson) NO toca.
    zonas = load_json(DATA / "zonas_regionales.geojson")
    geom_by_obra = {}
    for ft in zonas["features"]:
        oid = (ft.get("properties") or {}).get("id_obra")
        if oid and ft.get("geometry"):
            geom_by_obra.setdefault(oid, []).append(fix(ft["geometry"]))
    idx = load_json(ROOT / "data-fuentes" / "regionales" / "compilado" / "regionales_index.json")
    obras = idx.get("obras") or []
    comp = {}
    p = CUR / "obras_complemento.csv"
    if p.exists():
        with p.open("r", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                comp[r["id_obra"]] = r
    n = 0
    for o in obras:
        c = comp.get(o.get("id_obra"))
        if not c:
            continue
        for k_src, k_dst in (("cita_completa", "cita_completa"), ("url", "url")):
            if (c.get(k_src) or "").strip():
                o[k_dst] = c[k_src].strip()
                n += 1
        if (c.get("nota") or "").strip():
            o["nota_curacion"] = c["nota"].strip()
    # Citas bibliográficas verificadas contra los PDF (fuente de verdad para la
    # interfaz). cita_corta = forma para el texto ("Autor et al. (año)");
    # cita_completa = referencia completa; verificacion = de dónde se tomó.
    p = CUR / "citas_obras.csv"
    citas = {}
    if p.exists():
        with p.open("r", encoding="utf-8-sig", newline="") as f:
            citas = {r["id_obra"]: r for r in csv.DictReader(f)}
    sin_cita = []
    for o in obras:
        c = citas.get(o.get("id_obra"))
        if not c:
            sin_cita.append(o.get("id_obra"))
            continue
        o["cita_corta"] = c["cita_corta"].strip()
        o["cita_completa"] = c["cita_completa"].strip()
        o["cita_verificacion"] = c["verificacion"].strip()
        m = re.search(r"\(([^()]*(?:\[[^\]]*\])?)\)\s*$", o["cita_corta"])
        if m:
            o["anio_cita"] = m.group(1)
    if sin_cita:
        log("   ATENCIÓN obras sin cita verificada en citas_obras.csv: " + ", ".join(sin_cita))
    incompletos = []
    import lugares_obras
    for o in obras:
        lug = lugares_obras.meta(o.get("id_obra"))
        if lug:   # se aplica lugar por lugar (analisis.js → applicableWorks), no por los estados de la obra
            o["lugares"] = lug
            o["tiene_poligono"] = any(x.get("poligono") for x in lug.values())
            o.pop("estados_sin_poligono", None)
            continue
        gs = geom_by_obra.get(o.get("id_obra"))
        if not gs:
            # Sin polígono en zonas_regionales.geojson: se analiza por estado y altitud.
            o["tiene_poligono"] = False
            o.pop("estados_sin_poligono", None)
            continue
        g = unary_union(gs)
        tocados = {sid for sid, sg in states_full.items() if sg.intersects(g)}
        faltan = sorted(s for s in (o.get("estados") or []) if s not in tocados)
        o["tiene_poligono"] = True
        if faltan:
            o["estados_sin_poligono"] = faltan
            incompletos.append(f"{o['id_obra']} ({' '.join(faltan)})")
    if incompletos:
        log("   polígonos que no cubren estados declarados: " + "; ".join(incompletos))
    # El comienzo del resumen de cada obra (copiado de su PDF) no se publica: la web no lo muestra y es
    # texto de la obra (decisión del autor, 2026-12-12: se cita la obra, no se reproduce).
    for o in obras:
        o.pop("resumen_obra", None)
        o.pop("resumen_origen", None)
        # Nombre del archivo del PDF local: solo sirve al pipeline (la web no nombra los archivos)
        o.pop("pdf_verificado", None)
    sin_desglose = obras_sin_desglose(obras, load_json(OUT / "evidencia.json")["species"])
    for o in obras:
        o.pop("sin_desglose", None)
        if o["id_obra"] in sin_desglose:
            o["sin_desglose"] = True
    log(f"   obras de varios estados sin desglose por especie: {len(sin_desglose)}")
    dump_json({"total_obras": len(obras), "obras": obras}, OUT / "obras.json")
    log(f"   campos completados desde obras_complemento.csv: {n}")


def obras_sin_desglose(obras, evidencia) -> set[str]:
    """Obras de varios estados que no dicen en cuál está cada especie: todas llevan los estados de la obra."""
    estados = {o["id_obra"]: set(o.get("estados") or []) for o in obras}
    out = {i for i, e in estados.items() if len(e) > 1}
    for e in evidencia.values():
        for oid, sts, *_ in e.get("reg") or []:
            if sts and set(sts) != estados.get(oid):
                out.discard(oid)
    return out


# ---------------------------------------------------------------------------
def build_catalogo_nombres(flora):
    src = CUR / "catalogo_2008_autores.csv"
    if not src.exists():
        log("5b) [omitido] No hay data-curacion/catalogo_2008_autores.csv")
        return
    log("5b) Nombres y autores del Nuevo Catálogo (catalogo_2008_autores.csv)...")
    idx = IndiceNombres(flora)
    # Especie que el pipeline asignó a cada nombre del Catálogo (auditoria_taxonomia.csv): manda sobre
    # el cruce por nombre, porque resuelve los homónimos por el autor (regla 8 de build_web_data.py)
    pid_to_id = {s[19]: s[0] for s in flora["species"]}
    asignada = {}
    for row in _leer_csv(CUR / "auditoria_taxonomia.csv"):
        if "Cat" in (row.get("fuentes") or "") and row.get("powo_id") in pid_to_id:
            asignada.setdefault(row["binomio_limpio"].strip().lower(), set()).add(pid_to_id[row["powo_id"]])
    # Altitud impresa con extremos entre paréntesis («870–980 (1400) m»), para mostrarla tal cual
    impresa = {(r["nombre"], r["pagina"]): r["altitud_impresa"] for r in _leer_csv(CUR / "catalogo_2008_altitudes.csv")}
    out = defaultdict(list)
    res = Counter()
    for r in _leer_csv(src):
        ids = asignada.get(r["nombre"].strip().lower(), set())
        if len(ids) == 1:
            sid, como = next(iter(ids)), "pipeline"
        else:
            sid, como, _ = idx.buscar(r["nombre"])
        res[como] += 1
        if sid is None:
            continue
        fila = [r["nombre"], r["autor"], r["publicacion"], int(r["pagina"])]
        if (r["nombre"], r["pagina"]) in impresa:
            fila.append(impresa[r["nombre"], r["pagina"]])
        out[str(sid)].append(fila)
    for sid, v in out.items():   # primero la entrada con el nombre aceptado, luego por página
        v.sort(key=lambda x, n=idx.name[int(sid)]: (x[0] != n, x[3], x[0]))
    log(f"   entradas: {sum(res.values()):,} | especie asignada por el pipeline: {res['pipeline']:,} | "
        f"cruce por nombre aceptado: {res['aceptado']:,} | "
        f"por sinónimo: {res['sinonimo']:,} | ambiguas: {res['ambiguo']:,} | sin cruce: {res['sin_cruce']:,}")
    dump_json({
        "meta": {
            "fuente": "Hokche, O., P. E. Berry & O. Huber (eds.). 2008. Nuevo Catálogo de la Flora Vascular de Venezuela.",
            "archivo": "data-curacion/catalogo_2008_autores.csv",
            "cobertura": "Pteridófitos y licófitos (pp. 113–176) y gimnospermas (pp. 179–182), transcritos del escaneo del libro impreso, y dicotiledóneas y monocotiledóneas (pp. 185–830)",
            "campos": ["nombre", "autor", "publicacion", "pagina", "altitud impresa (solo si lleva extremos entre paréntesis)"],
            "cruce": dict(res),
        },
        "species": dict(out),
    }, OUT / "catalogo_nombres.json")


# ---------------------------------------------------------------------------
# Nombres comunes de las obras que los imprimen junto a cada taxón. Hoy: Flora de los Llanos
# (Duno de Stefano et al. 2007), cabecera de cada entrada tras la raya (scripts/estados_flora_llanos.py
# → data-curacion/flora_llanos_estados.csv). Cruce: nombre impreso → especie POWO que le asignó
# compilar_regionales.py (origNames de la obra compilada) → id de flora.json por powo_id.
NOMBRES_COMUNES = {
    "flora_llanos_duno_2007": {
        "archivo": CUR / "flora_llanos_estados.csv",
        "cita": "Duno de Stefano et al. 2007",
        "obra": "Flora de los Llanos",
        # Notas explicativas, p. 189
        "alcance": "nombres usados en la ecorregión de los Llanos o, en su defecto, los que cita la "
                   "Flora of the Venezuelan Guayana (p. 189)",
    },
    # Pittier (1926): lista propia con el cruce WCVP de cada binomio (scripts/extraer_nombres_pittier.py)
    "pittier_1926": {
        "archivo": CUR / "pittier_1926_nombres.csv",
        "con_powo": True,
        "cita": "Pittier 1926",
        "obra": "Manual de las plantas usuales de Venezuela",
        "alcance": "nombre de la entrada, sus sinónimos vulgares («Sin.:», con la región entre paréntesis) "
                   "y los nombres que remiten a ella («Véase»)",
    },
    # Su Suplemento de 1939 (scripts/extraer_suplemento_pittier.py); se cita aparte del Manual
    "pittier_1939": {
        "archivo": CUR / "pittier_1939_nombres.csv",
        "con_powo": True,
        "cita": "Pittier 1939",
        "obra": "Suplemento a las plantas usuales de Venezuela",
        "alcance": "lista de árboles y arbustos con sus nombres (pp. 29-60) y adiciones a los nombres "
                   "vernaculares del Manual de 1926 (pp. 61-114)",
    },
}


PITTIER_CORREGIDOS = {r["leido"].lower(): r["correcto"] for r in csv.DictReader(open(CUR / "pittier_nombres_corregidos.csv", encoding="utf-8"))}
PITTIER_USADOS = set()
# Comentarios entre paréntesis mal leídos (la región o la fuente que cita Pittier)
PITTIER_OCR = (("II. & B.", "H. & B."), ("flde Alvarado", "fide Alvarado"), ("Mueuchíes", "Mucuchíes"), ("Ll. Alvarado", "L. Alvarado"),
               (" (id)", ""), (" (id.)", ""), ("Bio Chico", "Río Chico"), ("Cuinaná", "Cumaná"), ("Garabobo", "Carabobo"), ("espnela", "espuela"))


def _separa_pittier(t):
    """Nombres de una lista de Pittier: separados por punto y coma o por coma fuera de paréntesis. Lo que no es un
    nombre o está mal leído se corrige en pittier_nombres_corregidos.csv («correcto» vacío: no es un nombre)."""
    out = []
    for x in re.split(r"[;,](?![^(]*\))|\s:\s", t):
        x = x.strip(" .,")
        for mal, bien in PITTIER_OCR:
            x = x.replace(mal, bien)
        base = re.sub(r"\s*\([^)]*\)?", "", x).strip()
        k = base.lower()
        if k in PITTIER_CORREGIDOS:
            PITTIER_USADOS.add(k)
            out += [y for y in PITTIER_CORREGIDOS[k].split("; ") if y]
        elif base and base != "comp":
            out.append(x if x.count("(") == x.count(")") else base)
    return out


def _filas_con_powo(cfg):
    """Filas ya cruzadas con la WCVP: (pagina, taxon, nombres, {powo_id})."""
    for r in _leer_csv(cfg["archivo"]):
        if not r.get("powo_id") or r.get("decision") == "rechazar":
            continue
        if r.get("metodo") == "grafia" and r.get("decision") != "aceptar":
            continue
        vistos = {}                      # una vez cada nombre, con su región o su lengua si alguna mención la da
        for campo in ("nombre_comun", "sinonimos", "remisiones"):
            for x in _separa_pittier(r.get(campo) or ""):
                k = clave_nombre(x)
                if k and (k not in vistos or "(" in x and "(" not in vistos[k]):
                    vistos[k] = x
        vern = list(vistos.values())
        taxon = (r.get("nombre_cruzado") or r["binomio"]).strip()
        taxon = taxon[:1].upper() + taxon[1:]
        yield int(r["pagina"]), taxon, vern, {r["powo_id"]}


# Estudios etnobotánicos que solo se usan por sus nombres (nombres_comunes_etnobotanica.csv, transcritos a mano y
# vistos en la imagen de su tabla). No dan presencia por estado. Referencias: config.js → REFS.
ETNOBOTANICA = {
    "etno_aro_delascio_2020": ("Delascio-Chitty & Rivas 2020", "Plantas útiles de los Pemón y de las comunidades mestizas en la cuenca del río Aro",
                               "nombres en español y en pemón de la cuenca del río Aro, Bolívar (Tabla 3 y texto)"),
    "etno_warao_guanire_2010": ("Guanire et al. 2010", "Etnobotánica medicinal de los indígenas Warao de Tucupita y de la Isla de Araguabisi",
                                "nombres en warao de Tucupita y Araguabisi, Delta Amacuro (Cuadros 4 y 5)"),
    "etno_yanomami_gertsch_2002": ("Gertsch et al. 2002", "Use and significance of palms (Arecaceae) among the Yanomamï in southern Venezuela",
                                   "nombres yanomami de las palmas del alto Orinoco, Amazonas (Tabla 1)"),
    "etno_karina_diaz_2024": ("Díaz-Pérez & Rivero 2024", "Plantas utilizadas por la tribu Kariña en Pueblo Nuevo del Caris",
                              "nombres en español usados en una comunidad kariña de Anzoátegui (Tabla 1)"),
    "etno_palmas_aro_delascio_2019": ("Delascio-Chitty 2019b", "Palmas (Arecaceae) del Río Aro, Estado Bolívar, Venezuela",
        "nombres en español y en pemón de las palmas del río Aro, Bolívar"),
    "etno_piaroa_heckler_2004": ("Heckler 2004", "Cultivating sociality: aesthetic factors in the composition and function of Piaroa homegardens",
        "nombres en piaroa y en español de los huertos del valle del Manapiare, Amazonas (Apéndice 1)"),
    "etno_panare_henley_1978": ("Henley & Mattéi-Muller 1978", "Panare basketry: means of commercial exchange and artistic expression",
        "nombres en panare y en español de las plantas de la cestería, Bolívar"),
    "etno_paramo_lopez_1993": ("López-Zent 1993", "Plants and people in the Venezuelan páramo",
        "nombres usados en el páramo de Mérida (Tabla 5)"),
    "etno_warao_gomez_2006": ("Gomez-Beloz & Rivero 2006", "Ure (Colocasia esculenta-Araceae): An edible aroid of the Warao",
        "nombres en warao del subtribo Winikina, Delta Amacuro"),
    "etno_la_palma_berlingeri_2012": ("Berlingeri et al. 2012", "Useful plants in the lower basin of La Palma River (Trujillo, Venezuela)",
        "nombres usados en la cuenca baja del río La Palma, Trujillo (Anexo 1)"),
    "etno_mercados_giraldo_2009": ("Giraldo et al. 2009", "Caracterización del comercio de plantas medicinales en los mercados populares de Caracas, Venezuela",
        "nombres con que se venden en los mercados populares de Caracas (Tabla 1)"),
    "etno_moron_diaz_2006": ("Díaz & Ortega 2006", "Inventario de recursos botánicos útiles y potenciales de la cuenca del río Morón, estado Carabobo, Venezuela",
        "nombres usados en la cuenca del río Morón, Carabobo (Tabla 1)"),
    "etno_guaicaipuro_blones_2025": ("Blones et al. 2025", "Plantas empleadas con fines terapéuticos utilizadas por cinco comunidades del municipio Guaicaipuro, estado Miranda",
        "nombres usados en cinco comunidades de Guaicaipuro, Miranda (Tabla 1)"),
    "etno_pelelojo_jaramillo_2014": ("Jaramillo et al. 2014", "Estudio etnobotánico de plantas medicinales en la comunidad campesina de Pelelojo, municipio Urdaneta, estado Aragua, Venezuela",
        "nombres usados en Pelelojo, Aragua (Tabla II)"),
    "etno_sur_aragua_ruiz_2015": ("Ruiz-Zapata et al. 2015", "Catálogo ilustrado de plantas útiles de comunidades del sur del estado Aragua",
        "nombres usados en Pelelojo y Valle de La Cruz, Aragua"),
    "etno_piaroa_inces_2017": ("INCES Amazonas 2017", "5ta Feria del Copoazú y 3era de las Palmas Comestibles del Amazonas",
                               "nombre piaroa del copoazú, Amazonas (nota de prensa en línea)"),
}


def _fuentes_nombres_revisadas():
    """Obras regionales, Flora of the Venezuelan Guayana y etiquetas de herbario leídas por
    scripts/extraer_nombres_comunes.py, más las fichas del Libro Rojo 2020:
    (id, cita breve, obra, alcance, [(pagina, taxon, nombres, {powo_id})])."""
    citas_obras = {r["id_obra"]: r["cita_corta"] for r in _leer_csv(CUR / "citas_obras.csv")}
    por_obra = defaultdict(list)
    for r in _leer_csv(CUR / "nombres_comunes_obras.csv"):
        if r["decision"] not in ("", "excluir"):
            raise SystemExit(f"nombres_comunes_obras.csv: decision desconocida: {r['decision']}")
        if not r["decision"]:
            nombres = [n for n in (r["nombres_corregidos"] or r["nombres"]).split("; ") if n]
            por_obra[r["id_obra"]].append((r["pagina"], r["taxon"], nombres, {r["powo_id"]}))
    for oid, filas in por_obra.items():
        m = load_json(ROOT / "data-fuentes" / "regionales" / "compilado" / f"{oid}.json")["meta"]
        cita = re.sub(r" \((.*)\)$", r" \1", citas_obras[oid])      # «Dorr (2014)» -> «Dorr 2014», como las demás fuentes
        yield oid, cita, m["titulo"], "nombres que la obra imprime junto a la especie", filas
    lr = [(r["pagina_libro"], r["nombre"], [n.strip(" .") for n in r["nombre_comun"].split(",") if n.strip(" .")], r["nombre"])
          for r in _leer_csv(F_LR_FICHAS) if r["nombre_comun"]]
    yield "libro_rojo_2020", "Huérfano et al. 2020", "Libro Rojo de la Flora Venezolana", "nombres de la ficha de la especie (fichas del estado Lara)", lr
    etno = defaultdict(list)
    for r in _leer_csv(CUR / "nombres_comunes_etnobotanica.csv"):
        etno[r["id_fuente"]].append((r["pagina"], r["taxon"], r["nombres"].split("; "), r["nombre_cruzado"] or r["taxon"]))
    if set(etno) != set(ETNOBOTANICA):
        raise SystemExit(f"nombres_comunes_etnobotanica.csv: fuentes sin declarar o sin filas: {set(etno) ^ set(ETNOBOTANICA)}")
    for oid, (cita, obra, alcance) in ETNOBOTANICA.items():
        yield oid, cita, obra, alcance, etno[oid]
    etq = defaultdict(list)
    for r in _leer_csv(CUR / "nombres_comunes_etiquetas.csv"):
        if r["decision"] not in ("", "excluir"):
            raise SystemExit(f"nombres_comunes_etiquetas.csv: decision desconocida: {r['decision']}")
        if not r["decision"]:
            etq[(r["powo_id"], r["especie"])].append(r)
    # Quinto campo: el ejemplar de cada nombre, en el mismo orden
    yield "etiquetas", "GBIF", "Etiquetas de herbario", "nombre escrito por el colector en la etiqueta de un ejemplar de Venezuela", [
        ("", e, [r["nombre"] for r in rs], {p}, [r["ejemplares"].split("; ")[0] for r in rs]) for (p, e), rs in etq.items()]


def clave_nombre(n: str) -> str:
    """Nombre común sin tildes, guiones, apóstrofos ni paréntesis: dos grafías con la misma clave son el mismo nombre."""
    n = "".join(c for c in unicodedata.normalize("NFD", re.sub(r"\([^)]*\)", " ", n)) if not unicodedata.combining(c))
    return " ".join(re.findall(r"[^\W_]+", n.lower()))


def lenguas_de(textos) -> dict:
    """{texto entre paréntesis: lengua indígena} para los que nombran una (lenguas_indigenas.csv). «voz de origen caribe»
    habla del origen de una palabra que ya es del español de Venezuela: no cuenta."""
    grafias = sorted(((clave_nombre(g), r["lengua"]) for r in _leer_csv(CUR / "lenguas_indigenas.csv") for g in r["grafias"].split("; ")),
                     key=lambda x: -len(x[0]))
    out = {}
    for t in textos:
        k = f" {clave_nombre(t)} "
        if not re.search(r" (origen|voz|comunmente) ", k):
            for g, lengua in grafias:
                if f" {g} " in k:
                    out[t] = lengua
                    break
    return out


def nombres_impresos(especies, flora, pid_to_id):
    """Binomios que imprimen las obras (regionales, Nuevo Catálogo, Pittier y las de nombres comunes) y que no son ni
    el nombre aceptado ni un sinónimo de flora.json: otra combinación o una errata de la obra. [nombre, id, …]"""
    norma = _sin_acentos
    conocidos = {norma(s[3]) for s in flora["species"]} | {norma(x[0]) for x in flora["synonyms"]}
    genero = re.compile(r"[A-Z][a-zë-]{3,}$")
    quien = defaultdict(set)

    def pon(impreso, sid):
        p = re.sub(r"\s+[×x]\s+|\s*×\s*", " ", impreso or "").split()
        if len(p) > 1 and genero.match(p[0]) and re.match(r"[a-zë-]{4,}$", p[1]) and norma(f"{p[0]} {p[1]}") not in conocidos:
            quien[f"{p[0]} {p[1]}"].add(sid)

    for f in sorted((ROOT / "data-fuentes" / "regionales" / "compilado").glob("*.json")):
        for sp in load_json(f).get("species") or []:
            if (sid := pid_to_id.get(sp.get("powoId"))) is not None:
                for n in sp.get("origNames") or []:
                    pon(n, sid)
    for sid, filas in load_json(OUT / "catalogo_nombres.json")["species"].items():
        for c in filas:
            pon(c[0], int(sid))
    for sid, filas in especies.items():
        for fila in filas:
            pon(fila[2], int(sid))
    return [[n, *sorted(ids)] for n, ids in sorted(quien.items())]


def build_nombres_buscador(especies, flora, pid_to_id):
    """nombres_buscador.json: índice inverso para el buscador, [nombre, [id, nº de fuentes, …]]. Los de la UICN
    no se repiten: ya van en flora.json (campo 18)."""
    grafias, quien = defaultdict(Counter), defaultdict(lambda: defaultdict(set))
    for sid, filas in especies.items():
        for f in filas:
            for n in f[3]:
                k = clave_nombre(n)
                if len(k) < 2:
                    continue
                limpio = " ".join(re.sub(r"\([^)]*\)", " ", n).split()).strip(" .,;")
                grafias[k][limpio[:1].upper() + limpio[1:]] += 1
                quien[k][int(sid)].add(f[0])
    # La grafía que se muestra: la más usada; la que lleva tildes cuenta por tres, porque muchas obras y
    # etiquetas las omiten
    tildes = lambda n: sum(ord(c) > 127 for c in n)  # noqa: E731
    nombres = [[max(grafias[k].items(), key=lambda x: (x[1] * (3 if tildes(x[0]) else 1), x[0]))[0],
                [v for sid, o in sorted(quien[k].items(), key=lambda x: (-len(x[1]), x[0])) for v in (sid, len(o))]] for k in sorted(quien)]
    impresos = nombres_impresos(especies, flora, pid_to_id)
    dump_json({"meta": {"campos": ["nombre", "id_especie, numero_de_fuentes, ..."], "campos_impresos": ["nombre científico impreso en una obra, ni aceptado ni sinónimo", "id_especie, ..."]},
               "nombres": nombres, "impresos": impresos}, OUT / "nombres_buscador.json")
    log(f"   buscador: {len(nombres):,} nombres comunes distintos y {len(impresos):,} nombres científicos impresos en las obras")


def build_nombres_comunes(flora):
    log("5c) Nombres comunes de las obras y de las etiquetas de herbario...")
    pid_to_id = {s[19]: s[0] for s in flora["species"]}
    out, meta = defaultdict(list), {}
    for oid, cfg in NOMBRES_COMUNES.items():
        if cfg.get("con_powo"):
            filas = _filas_con_powo(cfg)
        else:
            comp = load_json(ROOT / "data-fuentes" / "regionales" / "compilado" / f"{oid}.json")
            por_nombre = {}
            for sp in comp["species"]:
                for n in sp.get("origNames") or []:
                    por_nombre.setdefault(n, set()).add(sp["powoId"])
            filas = ((int(r["pagina"]), r["taxon"],
                      [x.strip() for x in (r.get("nombres_comunes") or "").split(";") if x.strip()],
                      por_nombre.get(r["taxon"], set())) for r in _leer_csv(cfg["archivo"]))
        n_tax = n_sin = 0
        for pagina, taxon, vern, pids in filas:
            if not vern:
                continue
            n_tax += 1
            ids = {pid_to_id[p] for p in pids if p in pid_to_id}
            if len(ids) != 1:      # sin especie en flora.json (híbrido artificial, sin cruce) o ambigua
                n_sin += 1
                continue
            out[str(next(iter(ids)))].append([oid, pagina, taxon, vern])
        meta[oid] = {k: cfg[k] for k in ("cita", "obra", "alcance")}
        log(f"   {oid}: {n_tax} taxones con nombres comunes; {n_tax - n_sin} unidos a una especie, {n_sin} sin especie")
    por_nombre = {s[3]: s[0] for s in flora["species"]}
    sinon = defaultdict(set)
    for x in flora["synonyms"]:
        sinon[x[0]].add(x[1])
    if sin_usar := set(PITTIER_CORREGIDOS) - PITTIER_USADOS:
        raise SystemExit(f"pittier_nombres_corregidos.csv: no aparecen {sorted(sin_usar)}")
    for oid, cita, obra, alcance, filas in _fuentes_nombres_revisadas():
        n_sin = 0
        for pagina, taxon, vern, pids, *resto in filas:
            if isinstance(pids, str):       # el Libro Rojo y los estudios etnobotánicos dan el nombre, no el identificador
                k = " ".join(pids.split()[:2])
                ids = {por_nombre[n] for n in (pids, k) if n in por_nombre} or sinon[k]
            else:
                ids = {pid_to_id[p] for p in pids if p in pid_to_id}
            if len(ids) != 1:
                n_sin += 1
                continue
            out[str(next(iter(ids)))].append([oid, int(pagina) if str(pagina).isdigit() else pagina, taxon, vern, *resto])
        meta[oid] = {"cita": cita, "obra": obra, "alcance": alcance}
        log(f"   {oid}: {len(filas)} taxones con nombres comunes; {n_sin} sin especie")
    build_nombres_buscador(out, flora, pid_to_id)
    entre = {m for filas in out.values() for f in filas for n in f[3] for m in re.findall(r"\(([^()]+)\)", n)}
    lenguas = lenguas_de(sorted(entre))
    con = {s for s, filas in out.items() for f in filas for n in f[3] for m in re.findall(r"\(([^()]+)\)", n) if m in lenguas}
    log(f"   nombres en {len(set(lenguas.values()))} lenguas indígenas: {len(con):,} especies")
    dump_json({"meta": {"fuentes": meta, "lenguas": lenguas, "campos": ["obra", "pagina", "taxon_impreso", "nombres", "ejemplares (solo etiquetas)"]},
               "species": dict(out)}, OUT / "nombres_comunes.json")
    log(f"   especies con nombres comunes: {len(out):,}")


# ---------------------------------------------------------------------------
# Cómo es la planta y dónde crece según la Flora of the Venezuelan Guayana: data-curacion/rasgos_fvg.csv
# (scripts/rasgos_fvg.py, datos sueltos, nunca frases de la obra). Mismo cruce que los nombres comunes.
def build_rasgos_fvg(flora):
    log("5d) Rasgos de la Flora of the Venezuelan Guayana (rasgos_fvg.csv)...")
    pid_to_id = {s[19]: s[0] for s in flora["species"]}
    filas = defaultdict(list)
    for r in _leer_csv(CUR / "rasgos_fvg.csv"):
        if r["decision"] not in ("", "excluir"):
            raise SystemExit(f"rasgos_fvg.csv: decision desconocida: {r['decision']}")
        if not r["decision"]:
            filas[r["id_obra"]].append(r)
    lista = lambda x: [y for y in x.split("; ") if y]
    # Todos los volúmenes integrados, también los que aún no tienen rasgos: la ficha da sus lugares
    obras = sorted(f.stem for f in (ROOT / "data-fuentes" / "regionales" / "compilado").glob("flora_guayana_vol*.json"))
    out, sin = defaultdict(list), 0
    for oid, rs in filas.items():
        por_nombre = defaultdict(set)
        for sp in load_json(ROOT / "data-fuentes" / "regionales" / "compilado" / f"{oid}.json")["species"]:
            for n in sp.get("origNames") or []:
                por_nombre[n].add(sp["powoId"])
        for r in rs:
            ids = {pid_to_id[p] for p in por_nombre.get(r["taxon"], ()) if p in pid_to_id}
            if len(ids) != 1:
                sin += 1
                continue
            e = {"o": oid, "p": int(r["pagina"]), "n": r["taxon"], "porte": lista(r["porte"]), "modo": lista(r["modo"]),
                 "alt": [float(r["altura_min"]) if r["altura_min"] else None, float(r["altura_max"]), r["unidad"], r["altura_de"]] if r["altura_max"] else None,
                 "flor": r["flor"], "fruto": r["fruto"], "amb": lista(r["ambientes"]),
                 "sitios": dict(x.split("=") for x in lista(r["sitios"]))}
            out[str(next(iter(ids)))].append({k: v for k, v in e.items() if v})
    dump_json({"meta": {"fuente": "data-curacion/rasgos_fvg.csv", "obras": obras}, "species": dict(out)}, OUT / "rasgos_fvg.json")
    log(f"   especies: {len(out):,}; filas sin especie en flora.json: {sin}")


PASOS = ("estados", "evidencia", "areas", "wcvp", "catalogo", "nombres", "rasgos", "altitud", "celdas", "obras")


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Datos del Explorador")
    ap.add_argument("--pasos", default=",".join(PASOS), help="Lista separada por comas: " + ", ".join(PASOS))
    pasos = {p.strip() for p in ap.parse_args().pasos.split(",") if p.strip()}
    if pasos - set(PASOS):
        sys.exit(f"Pasos desconocidos: {', '.join(sorted(pasos - set(PASOS)))}")
    t0 = time.time()
    flora = load_json(DATA / "flora.json")
    points = load_json(DATA / "ocurrencias_gps.json")["points"] if pasos & {"evidencia", "areas", "celdas"} else None
    states_full = None
    if pasos & {"estados", "evidencia", "obras"}:
        states_full, _ = build_states()
    if "evidencia" in pasos:
        build_evidence(states_full, flora, load_json(DATA / "fichas_detalle.json"), points)
    if "areas" in pasos:
        build_area_gps(points)
        zonas_web.escribir()   # copia de las áreas de estudio que descarga la web
    if "wcvp" in pasos:
        build_wcvp(flora)
    if "catalogo" in pasos:
        build_catalogo_nombres(flora)
    if "nombres" in pasos:
        build_nombres_comunes(flora)
    if "rasgos" in pasos:
        build_rasgos_fvg(flora)
    if "altitud" in pasos:
        build_altitude_layer()
    if "celdas" in pasos:
        build_celdas(points)
        import altitud_zonas         # mínimo, mediana y máximo reales de cada zona (SRTM y cumbres medidas)
        altitud_zonas.generar(log)
    if "obras" in pasos:
        build_obras(states_full)
        import altitud_formaciones   # rangos de altitud de las formaciones según la bibliografía
        log(f"   formaciones con altitud de la bibliografía: {len(altitud_formaciones.generar())}")
    # Bloques de las fichas (copian archivos de este script y de otros). A mitad de un flujo, los que se generan
    # después aún son del flora.json anterior: ahí los escribe el último paso de actualizar_portal.py
    import fichas_bloques
    try:
        fichas_bloques.generar(log)
    except fichas_bloques.Desfase as e:
        log(f"   ficha/: sin regenerar todavía ({e}); ejecuta al final python scripts/fichas_bloques.py")
    log(f"Listo en {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
