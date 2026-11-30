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
   docs/data/Altura_UP_estados.geojson por sigla del Catálogo, resuelta por NOMBRE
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

5. altitud_up.geojson
   Bandas altitudinales de 200 m (DEM, Geoportal de Provita) cruzadas con estados y
   unidades de paisaje; base del analizador de áreas (misma convención de bandas que
   el portal original).

6. obras.json
   regionales_index.json con citas/URL completadas desde data-curacion/obras_complemento.csv
   y, para cada obra con polígono, `estados_sin_poligono`: estados declarados por la obra
   que su polígono no toca (el analizador aplica en ellos el criterio territorial).

Uso
---
    python scripts/build_explorador_data.py
(desde la raíz portal_web_flora_venezuela/). Requiere: pandas, shapely>=2.
"""
from __future__ import annotations

import csv
import glob
import io
import json
import sys
import re
import time
import zipfile
from collections import defaultdict
from pathlib import Path

try:
    from shapely.geometry import shape, mapping, Point
    from shapely.ops import unary_union
    from shapely import STRtree
    from shapely.prepared import prep
except ImportError:  # pragma: no cover
    sys.exit("Falta shapely>=2 (pip install shapely)")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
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


def dump_json(obj, p: Path) -> None:
    with p.open("w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    log(f"   -> {p.relative_to(ROOT)} ({p.stat().st_size/1e6:.2f} MB)")


def fix(geom):
    g = shape(geom)
    if not g.is_valid:
        g = g.buffer(0)
    return g


def round_coords(obj, nd=4):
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
    gj = load_json(DATA / "Altura_UP_estados.geojson")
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
    def __init__(self, geoms, keys):
        self.geoms = geoms
        self.keys = keys
        self.prep = [prep(g) for g in geoms]
        self.tree = STRtree(geoms)

    def hits(self, lon, lat):
        pt = Point(lon, lat)
        for i in self.tree.query(pt):
            if self.prep[i].contains(pt):
                yield self.keys[i]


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
def build_evidence(states_full, flora, fichas, points):
    log("2) Reconstruyendo evidencia estatal por fuente...")
    species = flora["species"]
    pid_to_id = {s[19]: s[0] for s in species}
    valid_states = set(states_full)

    ev = defaultdict(lambda: {"cat": set(), "catQ": set(), "hg": set(), "hp": set(),
                              "gg": {}, "gp": {}, "reg": [], "res": set()})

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
                stats["gbif_herb"] += 1
            elif fuentes.startswith("PteridoPortal"):
                ev[sp]["hp"] |= sts
                stats["pterido_herb"] += 1
            else:
                stats["otras(" + fuentes + ")"] += 1
    log(f"   auditoria_taxonomia: {dict(stats)}")

    # 2b. GPS -> estado (punto en polígono)
    idx = PolyIndex(list(states_full.values()), list(states_full.keys()))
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
            ev[int(sid)]["reg"].append([r["id"], sts])

    # 2c-bis. Altitud propia del Catálogo
    cat_alt = catalog_altitude(flora)

    # 2d. Residuo de auditoría
    res_pairs = 0
    for s in species:
        e = ev[s[0]]
        explained = e["cat"] | e["hg"] | e["hp"] | set(e["gg"]) | set(e["gp"])
        for _, sts in e["reg"]:
            explained |= set(sts)
        rest = {x for x in s[15] if x not in explained}
        if rest:
            e["res"] = rest
            res_pairs += len(rest)
    log(f"   residuo (estados de flora.json sin fuente desagregada): {res_pairs} pares especie-estado")

    out = {}
    for sp, e in ev.items():
        o = {}
        e["catQ"] -= e["cat"]  # si otra fila del Catálogo lo da como firme, prevalece la firme
        for k in ("cat", "catQ", "hg", "hp", "res"):
            if e[k]:
                o[k] = sorted(e[k])
        for k in ("gg", "gp"):
            if e[k]:
                o[k] = dict(sorted(e[k].items()))
        if e["reg"]:
            o["reg"] = e["reg"]
        if sp in cat_alt:
            o["catAlt"] = cat_alt[sp]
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
            "hp": "data-curacion/auditoria_taxonomia.csv (PteridoPortal, estado declarado)",
            "gg": "docs/data/ocurrencias_gps.json (src G) × estados.geojson",
            "gp": "docs/data/ocurrencias_gps.json (src P) × estados.geojson",
            "reg": "docs/data/fichas_detalle.json → regionales",
            "res": "docs/data/flora.json campo 15 menos todas las anteriores",
            "catAlt": "Excel base (Hoja1, Altitud min/max) con la limpieza de build_web_data.py",
        },
    }
    dump_json({"meta": meta, "species": out}, OUT / "evidencia.json")


# ---------------------------------------------------------------------------
# 3b. Altitud según el Nuevo Catálogo (2008), sin mezclar con otras fuentes
# ---------------------------------------------------------------------------
def catalog_altitude(flora):
    """Devuelve {sp_id: [alt_min, alt_max]} tomada SOLO del Nuevo Catálogo (Hoja1 del
    Excel base), con las mismas reglas de limpieza del pipeline principal
    (scripts/build_web_data.py -> leer_fuente_excel_principal). Cuando varias filas
    del Catálogo (p. ej. sinónimos) recaen en la misma especie aceptada, se toma la
    envolvente de sus rangos."""
    excel = ROOT / "data-fuentes" / "Base de datos, Plantas vasculares VE.xlsx"
    if not excel.exists():
        log("   [omitido] no se encontró el Excel base: sin altitud del Catálogo")
        return {}
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_web_data as bwd  # reglas de limpieza del propio proyecto
    registros, _ = bwd.leer_fuente_excel_principal(str(excel))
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
    "ecosistemas": ("Altura_ecosistemas_estados_web.geojson", lambda p, i: i),
    "zonas": ("zonas_regionales.geojson", lambda p, i: i),
}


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
    rd = csv.DictReader(open_wcvp_member(zf, names_member), delimiter="|")
    for r in rd:
        pid = r.get("powo_id") or r.get("ipni_id")
        sp = wanted.get(pid)
        if sp is None or r.get("taxon_status") != "Accepted":
            continue
        pnid_to_sp[r["plant_name_id"]] = sp
        pub = (r.get("place_of_publication") or "").strip()
        vol = (r.get("volume_and_page") or "").strip()
        taxa[sp] = {
            "a": (r.get("taxon_authors") or "").strip(),
            "pub": (pub + (" " + vol if vol else "")).strip(),
            "yr": (r.get("first_published") or "").strip().strip("()"),
            "lf": (r.get("lifeform_description") or "").strip(),
            "cl": (r.get("climate_description") or "").strip(),
            "geo": (r.get("geographic_area") or "").strip(),
            "rk": (r.get("taxon_rank") or "").strip(),
        }
    log(f"   taxones aceptados emparejados: {len(taxa):,}/{len(wanted):,}")

    areas = {}
    area_list = []
    nat = defaultdict(list)
    intro = defaultdict(list)
    ven = {}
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
            area_list.append([code, r.get("area") or code, r.get("region") or "", r.get("continent") or ""])
        ai = areas[code]
        flag = 0
        if r.get("extinct") == "1":
            flag |= 1
        if r.get("location_doubtful") == "1":
            flag |= 2
        item = ai if flag == 0 else [ai, flag]
        (intro if r.get("introduced") == "1" else nat)[sp].append(item)
        if code in ("VEN", "VNA"):
            ven.setdefault(sp, {})[code] = "i" if r.get("introduced") == "1" else "n"
    for sp, t in taxa.items():
        if nat.get(sp):
            t["nat"] = nat[sp]
        if intro.get(sp):
            t["int"] = intro[sp]
        if ven.get(sp):
            t["ven"] = ven[sp]
        for k in [k for k, v in t.items() if v in ("", None)]:
            del t[k]
    dump_json({
        "meta": {"fuente": Path(zips[-1]).name, "taxones": len(taxa),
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


def build_altitude_layer():
    log("5) Capa de bandas altitudinales por estado y unidad de paisaje...")
    gj = load_json(DATA / "Altura_UP_estados.geojson")
    has_zero = any((f["properties"].get("DN") == 0) for f in gj["features"])
    feats = []
    for ft in gj["features"]:
        p = ft["properties"]
        dn = p.get("DN")
        if dn is None:
            continue
        g = fix(ft["geometry"]).simplify(ALT_SIMPLIFY_TOL, preserve_topology=True)
        if g.is_empty:
            continue
        # Misma convención que el portal original (map.js, preprocessAltitudeGeoJSON)
        if has_zero:
            a0, a1 = (4600, 9999) if dn >= 4600 else (max(0, dn), max(0, dn) + 200)
        else:
            a0, a1 = (max(0, dn - 200), 9999) if dn >= 4600 else (max(0, dn - 200), max(200, dn))
        feats.append({"type": "Feature", "properties": {
            "s": state_code(p), "a0": a0, "a1": a1,
            "u": short_up(p.get("Subregión")), "r": short_up(p.get("Región")).split(".")[0].strip(),
        }, "geometry": round_coords(mapping(g))})
    dump_json({"type": "FeatureCollection", "features": feats}, OUT / "altitud_up.geojson")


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
    idx = load_json(DATA / "regionales_index.json")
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
    for o in obras:
        gs = geom_by_obra.get(o.get("id_obra"))
        if not gs:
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
    dump_json({"total_obras": len(obras), "obras": obras}, OUT / "obras.json")
    log(f"   campos completados desde obras_complemento.csv: {n}")


# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    flora = load_json(DATA / "flora.json")
    fichas = load_json(DATA / "fichas_detalle.json")
    points = load_json(DATA / "ocurrencias_gps.json")["points"]
    states_full, _ = build_states()
    build_evidence(states_full, flora, fichas, points)
    build_area_gps(points)
    build_wcvp(flora)
    build_altitude_layer()
    build_obras(states_full)
    log(f"Listo en {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
