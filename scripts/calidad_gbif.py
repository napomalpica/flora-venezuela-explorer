"""
calidad_gbif.py
===============
Regla única de calidad de los registros de GBIF (decisión del autor, 2026-12-08). Antes, cada uno de
los cinco scripts que leen la descarga de GBIF aplicaba sus propios filtros: `procesar_gbif.py`
(Herbario · GBIF, `hg`) apartaba los cultivados, la incertidumbre > 20 km y la altitud de etiqueta
incompatible con el DEM; `generar_ocurrencias_gps.py` (GPS · GBIF, `gg`) no aplicaba ninguno;
`build_web_data.py` y `procesar_ecosistemas.py` solo la incertidumbre (> 15 km), y
`generar_detalle_fichas.py` tomaba la altitud de toda etiqueta. Ninguno comparaba el estado que
declara el ejemplar con el de su coordenada.

Caso que lo destapó: ejemplares de Los Roques (UIS 17602, 17613, 17917…; Ángel Fernández, 2012) con
la latitud 1,186 en lugar de ~11,8: *Rhizophora mangle*, *Avicennia germinans* y *Batis maritima*
figuraban en Amazonas solo por ellos. Otros: «Colonia Tovar, Aragua» georreferenciada en Tovar,
Mérida (TCD); Caripe (Monagas) en Miranda; 657 ejemplares de MO de «Puerto Ayacucho, Caño Cataniapo»
con una coordenada en Apure.

Motivos (un registro puede tener varios):
  conflicto_estado     el registro declara un estado (stateProvince, o la localidad si solo nombra un
                       estado) y su coordenada cae a ≥ DISTANCIA_CONFLICTO_KM de él (o fuera del país).
                       Puede estar mal la coordenada o el estado declarado (p. ej. MO escribe
                       «Dependencias Federales» para localidades de Amazonas, por el antiguo
                       «Territorio Federal»): se decide por grupo (misma coordenada, institución y
                       estado declarado) en data-curacion/conflictos_estado_gbif.csv, columna `decision`:
                         coordenada        la coordenada es buena: el registro cuenta con normalidad.
                         estado_declarado  la coordenada es errónea: no es punto GPS ni da altitud;
                                           cuenta como ejemplar (Herbario · GBIF) del estado declarado.
                         excluir           no es una localidad venezolana (p. ej. «Amazonas: Humaitá»,
                                           en Brasil, con la latitud sin signo: 7,52 N en lugar de S):
                                           el registro no cuenta en nada, ni como ejemplar del país.
                         (vacía)           pendiente: no cuenta en ningún estado ni como punto GPS, pero
                                           sigue siendo un ejemplar en Venezuela (como el relleno).
  cultivado            LIVING_SPECIMEN, establishmentMeans MANAGED/CULTIVATED o localidad de jardín
                       botánico, vivero, arboreto… (CULT_LOC_RE). No es punto GPS ni da altitud de la
                       especie silvestre; procesar_gbif.py lo sigue usando para marcar como Cultivada
                       una especie que solo tiene registros cultivados.
  incertidumbre        coordinateUncertaintyInMeters > MAX_INCERTIDUMBRE_M: no es punto GPS ni da
                       estado. Sin altitud de etiqueta, el registro no cuenta (como antes en procesar_gbif.py:
                       un ejemplar con 500 u 850 km de incertidumbre no prueba ni el país).
  altitud_discordante  la altitud de la etiqueta difiere > MAX_DIF_ALTITUD_DEM_M de la franja DEM de
                       la coordenada (altura_estados.geojson): o la coordenada o la altitud están mal
                       (p. ej. etiquetas en pies). El registro no cuenta en nada.

El estado de la coordenada y la distancia se miden sobre docs/explorador/data/estados.geojson (la
capa de la web). Distancias en km aproximados (1° = 111,32 km).
"""

import collections
import csv
import hashlib
import io
import json
import os
import re
import unicodedata
import zipfile

import coordenadas_relleno

DISTANCIA_CONFLICTO_KM = 10.0   # tolerancia de frontera y de coordenadas redondeadas (0,1° ≈ 11 km)
MAX_INCERTIDUMBRE_M = 20000.0   # la de Herbario · GBIF (procesar_gbif.py); antes 15 km en build_web_data y procesar_ecosistemas
MAX_DIF_ALTITUD_DEM_M = 800.0   # la de procesar_gbif.py (MAX_ELEV_DEM_DIFF_M)
KM_POR_GRADO = 111.32
DECIMALES_GRUPO = 4

MOTIVOS = ("conflicto_estado", "cultivado", "incertidumbre", "altitud_discordante")
DECISIONES = ("coordenada", "estado_declarado", "excluir")

CULT_LOC_RE = re.compile(
    r"\b(?:jard[ií]n\s+bot[aá]nico|botanical\s+garden|cultivad[ao]s?|cultivated|vivero|invernadero|greenhouse|arboretum|huerto)\b",
    re.IGNORECASE,
)

# Topónimos de una sola entidad que algunos herbarios escriben en stateProvince en lugar del estado
# (solo islas: no hay ambigüedad). «Depend. Federales» abreviado.
ALIAS_ESTADO = (
    ("depend federales", "DE"), ("dependencia federal", "DE"), ("los roques", "DE"), ("la orchila", "DE"),
    ("isla de aves", "DE"), ("las aves", "DE"), ("la tortuga", "DE"), ("la blanquilla", "DE"),
    ("los testigos", "DE"), ("los monjes", "DE"),
    ("margarita", "NE"), ("coche", "NE"), ("cubagua", "NE"),
)

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RUTA_ESTADOS = os.path.join(BASE_DIR, "docs", "explorador", "data", "estados.geojson")
RUTA_DEM_ESTADOS = os.path.join(BASE_DIR, "data-fuentes", "gis", "altura_estados.geojson")
RUTA_CACHE = os.path.join(BASE_DIR, "data-fuentes", "adicionales", "calidad_gbif.json")
RUTA_AUDITORIA = os.path.join(BASE_DIR, "data-curacion", "conflictos_estado_gbif.csv")
VERSION_REGLA = 1


def _norm(texto):
    t = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z ]+", " ", t).split())


def estado_declarado(row):
    """Sigla del estado que declara el registro, o None.

    Primero la regla de coordenadas_relleno (stateProvince o localidad solo administrativos); si no,
    un único nombre de estado contenido en stateProvince («Amazonas, Venezuela»), o un alias de isla."""
    e = coordenadas_relleno.estado_declarado(row)
    if e:
        return e
    sp = _norm(row.get("stateProvince"))
    if not sp:
        return None
    hallados = {s for nombre, s in coordenadas_relleno.ESTADOS.items() if re.search(r"\b" + nombre + r"\b", sp)}
    if len(hallados) == 1:
        return hallados.pop()
    if not hallados:
        for alias, s in ALIAS_ESTADO:
            if re.search(r"\b" + alias + r"\b", sp):
                return s
    return None


def es_cultivado(row):
    basis = (row.get("basisOfRecord") or "").strip().upper()
    est = (row.get("establishmentMeans") or "").strip().upper()
    loc = (row.get("locality") or "").strip()
    return basis == "LIVING_SPECIMEN" or est in ("MANAGED", "CULTIVATED") or bool(loc and CULT_LOC_RE.search(loc))


def _float(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def clave_grupo(lat, lon, institucion, declarado):
    return f"{round(lat, DECIMALES_GRUPO)}|{round(lon, DECIMALES_GRUPO)}|{institucion or ''}|{declarado}"


# ---------------------------------------------------------------------------
# Evaluación de la descarga (una vez; se guarda en caché)
# ---------------------------------------------------------------------------
def _firma(ruta_zip, interno):
    def stat(p):
        st = os.stat(p)
        return [os.path.basename(p), st.st_size, int(st.st_mtime)]
    return [stat(ruta_zip), interno, stat(RUTA_ESTADOS), stat(RUTA_DEM_ESTADOS), VERSION_REGLA,
            DISTANCIA_CONFLICTO_KM, MAX_INCERTIDUMBRE_M, MAX_DIF_ALTITUD_DEM_M, DECIMALES_GRUPO,
            CULT_LOC_RE.pattern, ALIAS_ESTADO]


def _evaluar(ruta_zip, interno):
    from shapely.geometry import Point, shape
    from shapely import STRtree
    from shapely.prepared import prep
    from procesar_gbif import IndiceEspacialDEM  # importación tardía: procesar_gbif importa este módulo

    gj = json.load(open(RUTA_ESTADOS, encoding="utf-8"))
    geoms = {f["properties"]["id"]: shape(f["geometry"]) for f in gj["features"]}
    siglas = list(geoms)
    arbol = STRtree([geoms[s] for s in siglas])
    prep_geoms = {s: prep(g) for s, g in geoms.items()}
    dem = IndiceEspacialDEM(RUTA_DEM_ESTADOS)

    cache_estado, cache_dist, cache_dem = {}, {}, {}

    def estado_coord(lat, lon):
        k = (lat, lon)
        if k not in cache_estado:
            p = Point(lon, lat)
            cache_estado[k] = next((siglas[i] for i in arbol.query(p) if prep_geoms[siglas[i]].covers(p)), None)
        return cache_estado[k]

    def distancia_km(sigla, lat, lon):
        k = (sigla, lat, lon)
        if k not in cache_dist:
            cache_dist[k] = geoms[sigla].distance(Point(lon, lat)) * KM_POR_GRADO
        return cache_dist[k]

    registros = {}
    grupos = {}
    with zipfile.ZipFile(ruta_zip) as zf:
        nombre = interno or next(n for n in zf.namelist() if n.lower().endswith((".csv", ".txt", ".tsv")))
        with zf.open(nombre) as raw:
            lector = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline=""),
                                    delimiter="\t", quoting=csv.QUOTE_NONE)
            for row in lector:
                gid = (row.get("gbifID") or "").strip()
                lat, lon = _float(row.get("decimalLatitude")), _float(row.get("decimalLongitude"))
                if not gid or lat is None or lon is None or (lat == 0 and lon == 0):
                    continue
                motivos = []
                grupo = None
                decl = estado_declarado(row)
                if decl and decl in geoms:
                    ec = estado_coord(lat, lon)
                    if ec != decl:
                        d = distancia_km(decl, lat, lon)
                        if d >= DISTANCIA_CONFLICTO_KM:
                            motivos.append("conflicto_estado")
                            grupo = clave_grupo(lat, lon, row.get("institutionCode"), decl)
                            g = grupos.get(grupo)
                            if g is None:
                                g = grupos[grupo] = {"estado_coordenada": ec or "", "distancia_km": round(d, 1),
                                                     "registros": 0, "especies": collections.Counter(),
                                                     "localidades": collections.Counter(), "gbif": []}
                            g["registros"] += 1
                            g["especies"][(row.get("species") or row.get("scientificName") or "").strip()] += 1
                            g["localidades"][(row.get("locality") or "(vacía)").strip()[:120]] += 1
                            if len(g["gbif"]) < 5:
                                g["gbif"].append(gid)
                if es_cultivado(row):
                    motivos.append("cultivado")
                unc = _float(row.get("coordinateUncertaintyInMeters"))
                if unc is not None and unc > MAX_INCERTIDUMBRE_M:
                    motivos.append("incertidumbre")
                elev = _float(row.get("elevation"))
                if elev is not None and 0.0 <= elev <= 5050.0:
                    k = (round(lon, 4), round(lat, 4))
                    if k not in cache_dem:
                        cache_dem[k] = dem.ubicar(lon, lat)
                    u = cache_dem[k]
                    if u is not None and abs(round(elev) - 0.5 * (u[1] + u[2])) > MAX_DIF_ALTITUD_DEM_M:
                        motivos.append("altitud_discordante")
                if motivos:
                    registros[gid] = [motivos, grupo] if grupo else [motivos]
    grupos_out = {}
    for k, g in grupos.items():
        grupos_out[k] = {"estado_coordenada": g["estado_coordenada"], "distancia_km": g["distancia_km"],
                         "registros": g["registros"], "especies": len(g["especies"]),
                         "ejemplos_especies": "; ".join(s for s, _ in g["especies"].most_common(4)),
                         "localidades": " | ".join(f"{l} ({c})" for l, c in g["localidades"].most_common(2)),
                         "gbif_ids": " ".join(g["gbif"])}
    return {"registros": registros, "grupos": grupos_out}


def _leer_decisiones(ruta=RUTA_AUDITORIA):
    """{clave_grupo: {"decision", "nota_revision"}} de la auditoría (si existe)."""
    out = {}
    if not os.path.exists(ruta):
        return out
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        lineas = [l for l in f if not l.startswith("#")]
    for r in csv.DictReader(lineas):
        dec = (r.get("decision") or "").strip()
        if dec and dec not in DECISIONES:
            raise ValueError(f"[calidad_gbif] decisión no válida «{dec}» en {os.path.basename(ruta)} "
                             f"(admitidas: {', '.join(DECISIONES)} o vacía)")
        k = clave_grupo(float(r["lat"]), float(r["lon"]), r["institucion"], r["estado_declarado"])
        out[k] = {"decision": dec, "nota_revision": (r.get("nota_revision") or "").strip()}
    return out


class Calidad:
    """Veredicto de cada registro de la descarga, con las decisiones del autor aplicadas."""

    def __init__(self, datos, decisiones):
        self.registros = datos["registros"]
        self.grupos = datos["grupos"]
        self.decisiones = decisiones
        self.cuenta = collections.Counter()

    def _info(self, row):
        return self.registros.get((row.get("gbifID") or "").strip())

    def decision(self, row):
        """Decisión del grupo de un registro en conflicto: 'coordenada', 'estado_declarado' o ''."""
        info = self._info(row)
        if not info or len(info) < 2:
            return ""
        return self.decisiones.get(info[1], {}).get("decision", "")

    def motivos(self, row):
        """Motivos vigentes del registro (un conflicto resuelto a favor de la coordenada no cuenta)."""
        info = self._info(row)
        if not info:
            return []
        m = list(info[0])
        if "conflicto_estado" in m and self.decision(row) == "coordenada":
            m.remove("conflicto_estado")
        return m

    def motivo_no_gps(self, row):
        """Primer motivo por el que el registro no es punto GPS (ni da estado por coordenada), o None."""
        m = self.motivos(row)
        if m:
            self.cuenta[m[0]] += 1
            return m[0]
        return None

    def estado_herbario(self, row, sigla_coordenada):
        """Estado al que cuenta el ejemplar en «Herbario · GBIF», o None.

        Conflicto pendiente o «excluir» -> ninguno; decidido «estado_declarado» -> el declarado; si no,
        el de la coordenada (salvo incertidumbre alta o altitud discordante)."""
        m = self.motivos(row)
        if "altitud_discordante" in m or "incertidumbre" in m:
            return None
        if "conflicto_estado" in m:
            return estado_declarado(row) if self.decision(row) == "estado_declarado" else None
        return sigla_coordenada

    def altitud_etiqueta_valida(self, row):
        """La altitud de la etiqueta vale para el rango de la especie silvestre."""
        m = self.motivos(row)
        return "cultivado" not in m and "altitud_discordante" not in m


_CACHE_MEM = {}


def cargar(ruta_zip, interno=None):
    """Calidad de la descarga (calculada una vez y guardada en data-fuentes/adicionales/)."""
    ruta_zip = str(ruta_zip)
    clave = (os.path.abspath(ruta_zip), interno)
    if clave in _CACHE_MEM:
        return _CACHE_MEM[clave]
    firma = _firma(ruta_zip, interno)
    datos = None
    try:
        with open(RUTA_CACHE, encoding="utf-8") as f:
            guardado = json.load(f)
        if guardado.get("firma") == json.loads(json.dumps(firma)):
            datos = guardado["datos"]
    except (OSError, ValueError, KeyError):
        pass
    if datos is None:
        print("  [calidad_gbif] Evaluando los registros de GBIF (una vez; se guarda en caché)...")
        datos = _evaluar(ruta_zip, interno)
        os.makedirs(os.path.dirname(RUTA_CACHE), exist_ok=True)
        with open(RUTA_CACHE, "w", encoding="utf-8") as f:
            json.dump({"firma": firma, "datos": datos}, f, ensure_ascii=False)
    cal = Calidad(datos, _leer_decisiones())
    _CACHE_MEM[clave] = cal
    return cal


def escribir_auditoria(cal, ruta=RUTA_AUDITORIA):
    """data-curacion/conflictos_estado_gbif.csv: un grupo por coordenada, institución y estado declarado.

    Conserva `decision` y `nota_revision` del archivo anterior."""
    previas = _leer_decisiones(ruta)
    por_motivo = collections.Counter(m for info in cal.registros.values() for m in info[0])
    pend = sum(1 for k in cal.grupos if not previas.get(k, {}).get("decision"))
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        f.write("# Registros de GBIF cuyo estado declarado no es el de su coordenada (scripts/calidad_gbif.py). "
                "Generado: solo se editan «decision» y «nota_revision».\n")
        f.write(f"# Conflicto: la coordenada cae a >= {DISTANCIA_CONFLICTO_KM:g} km del estado declarado. decision: "
                "coordenada (cuenta con normalidad) | estado_declarado (coordenada errónea: cuenta solo como "
                "ejemplar del estado declarado) | excluir (no es una localidad venezolana: no cuenta en nada) | "
                "vacía (pendiente: no cuenta en ningún estado; sigue siendo un ejemplar en Venezuela).\n")
        f.write("# Registros por motivo (toda la descarga): "
                + "; ".join(f"{m} = {por_motivo[m]}" for m in MOTIVOS) + f". Grupos pendientes: {pend} de {len(cal.grupos)}.\n")
        w = csv.writer(f)
        w.writerow(["lat", "lon", "institucion", "estado_declarado", "estado_coordenada", "distancia_km",
                    "registros", "especies", "ejemplos_especies", "localidades", "gbif_ids", "decision", "nota_revision"])
        for k, g in sorted(cal.grupos.items(), key=lambda kv: (-kv[1]["registros"], kv[0])):
            lat, lon, inst, decl = k.split("|")
            p = previas.get(k, {})
            w.writerow([lat, lon, inst, decl, g["estado_coordenada"], g["distancia_km"], g["registros"],
                        g["especies"], g["ejemplos_especies"], g["localidades"], g["gbif_ids"],
                        p.get("decision", ""), p.get("nota_revision", "")])


def resumen(cal):
    """Recuento de registros con cada motivo vigente (toda la descarga, con las decisiones aplicadas)."""
    c = collections.Counter()
    for gid, info in cal.registros.items():
        m = list(info[0])
        if "conflicto_estado" in m and len(info) > 1 and cal.decisiones.get(info[1], {}).get("decision") == "coordenada":
            m.remove("conflicto_estado")
        for x in m:
            c[x] += 1
    return dict(c)
