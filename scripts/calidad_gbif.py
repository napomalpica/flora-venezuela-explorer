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
                       «Territorio Federal»). Se decide por grupo (misma coordenada, institución y
                       estado declarado), de forma automática con las PISTAS de abajo (decisión del
                       autor, 2026-12-08: «automático y sin necesidad de mi aprobación»); la columna
                       `decision` de data-curacion/conflictos_estado_gbif.csv, si se rellena, manda:
                         coordenada        la coordenada es buena: el registro cuenta con normalidad.
                         estado_declarado  la coordenada es errónea: no es punto GPS ni da altitud;
                                           cuenta como ejemplar (Herbario · GBIF) del estado declarado.
                         excluir           no es una localidad venezolana (p. ej. «Amazonas: Humaitá»,
                                           en Brasil, con la latitud sin signo: 7,52 N en lugar de S):
                                           el registro no cuenta en nada, ni como ejemplar del país.
                         (pendiente)       sin pistas o con pistas contradictorias: no cuenta en ningún
                                           estado ni como punto GPS, pero sigue siendo un ejemplar en
                                           Venezuela (como el relleno).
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
  altitud_fuera_de_nicho  coherencia ecológica de la especie: la franja DEM del punto queda a más de
                       NICHO_SALTO_M por encima o por debajo de TODOS los demás puntos de la especie
                       (con al menos NICHO_MIN_PUNTOS puntos distintos) y fuera del rango del Nuevo
                       Catálogo ± NICHO_MARGEN_CATALOGO_M (si lo tiene). Ejemplos: *Valeriana
                       phylicoides* (páramo) a 10 m; especies de tierras bajas a 1.800 m en una
                       coordenada redondeada del macizo guayanés. El punto no es GPS ni da altitud;
                       cuenta en el estado de la coordenada solo si la etiqueta declara ese mismo estado;
                       sigue siendo un ejemplar en Venezuela. Auditoría:
                       data-curacion/altitud_fuera_de_nicho_gbif.csv (decision = mantener lo anula).

PISTAS de un grupo en conflicto (cada una se calcula con datos independientes del propio grupo):
  extranjero                    la localidad nombra un lugar de otro país (data-curacion/
                                localidades_fuera_de_venezuela.csv, topónimos con su fuente) -> excluir.
  fuera_de_tierra               la coordenada no cae en ningún estado (mar u otro país).
  tipografia                    un error típico de tecleo devuelve la coordenada al estado declarado:
                                latitud ± 10 (1,186 por 11,186), × 10, / 10, o grados y minutos leídos
                                como decimales (9,45 por 9°45' = 9,75; solo si el punto dista > 50 km,
                                para no confundir un desplazamiento pequeño con una frontera).
  coordenada_comodin            la misma coordenada e institución lleva registros de >= 3 estados declarados
                                distintos: es una coordenada por defecto (p. ej. la sede del IVIC, en
                                Miranda, para ejemplares de Yaracuy).
  coordenada_de_relleno         la mitad o más de los registros del grupo tienen coordenada de relleno
                                (scripts/coordenadas_relleno.py: centro del país o de un estado).
  localidad_nombra_declarado / _coordenada / localidad_contradice_declarado
                                la localidad nombra un estado de forma explícita («Estado Yaracuy»,
                                «(Trujillo state)», «Territorio Delta Amacuro») o una isla de ALIAS_ESTADO
                                («Archipiélago Los Roques»): el declarado, el de la coordenada u otro
                                distinto del declarado (este último cuenta contra el declarado: MO escribe
                                «Distrito Federal» para Los Roques; el grupo queda pendiente si no hay más).
  altitud_apoya_declarado / _coordenada
                                mediana de la altitud de las etiquetas: lejos (> 400 m) de la franja DEM
                                de la coordenada y dentro del rango de altitud del estado declarado
                                (± 200 m), o al revés (≤ 200 m de la coordenada y fuera del estado).
  gemela_en_declarado / _coordenada
                                la misma localidad (texto normalizado de > 10 letras y >= 2 palabras) en otros
                                registros sin conflicto, ≥ 80 % de ellos (y al menos 2) en ese estado.
  catalogo_apoya_declarado / _coordenada
                                el Nuevo Catálogo da la especie en el estado declarado y no en el de la
                                coordenada (o al revés), en ≥ 2/3 de las especies del grupo con estados.
  ejemplares_apoyan_declarado / _coordenada
                                los demás ejemplares de GBIF de la especie (sin conflicto, ni relleno,
                                ni cultivados; ≥ 3) están en el estado declarado y ninguno en el de la
                                coordenada (o al revés), en ≥ 2/3 de las especies del grupo.
  duplicado_decidido            grupo sin pistas suficientes que toma la propuesta de los grupos de otras
                                instituciones con la misma coordenada y el mismo estado declarado (duplicados
                                de una colecta), si todos coinciden.
Propuesta: extranjero -> excluir; si no, gana el lado con más pistas cuando el otro no tiene ninguna
o tiene al menos 2 menos (fuera_de_tierra, tipografia, coordenada_comodin y coordenada_de_relleno
cuentan a favor del declarado; localidad_contradice_declarado, en contra); empate o diferencia de 1
con pistas en ambos lados -> pendiente; localidad_contradice_declarado sola nunca da la coordenada por buena. La decisión aplicada es la del autor si la hay; si no, la
propuesta.

El estado de la coordenada y la distancia se miden sobre docs/explorador/data/estados.geojson (la
capa de la web). Distancias en km aproximados (1° = 111,32 km). Las referencias del Catálogo se leen
de docs/data/flora.json + docs/explorador/data/evidencia.json (claves cat y catAlt, que salen solo del
Catálogo y no dependen de GBIF), por nombre aceptado o sinónimo; si sus flora_hash no coinciden, no
se usan.
"""

import collections
import csv
import hashlib
import io
import json
import math
import os
import re
import unicodedata
import zipfile

import coordenadas_relleno
import leer_gbif
from territorio import TECHO_ALTITUD_M

DISTANCIA_CONFLICTO_KM = 10.0   # tolerancia de frontera y de coordenadas redondeadas (0,1° ≈ 11 km)
MAX_INCERTIDUMBRE_M = 20000.0   # la de Herbario · GBIF (procesar_gbif.py); antes 15 km en build_web_data y procesar_ecosistemas
MAX_DIF_ALTITUD_DEM_M = 800.0   # la de procesar_gbif.py (MAX_ELEV_DEM_DIFF_M)
KM_POR_GRADO = 111.32
DECIMALES_GRUPO = 4

# Pistas de los conflictos
DISTANCIA_MIN_TIPOGRAFIA_GM_KM = 50.0   # grados-minutos: solo si el punto dista más (desplazamiento ≤ 0,4°)
ALTITUD_LEJOS_M = 400.0
ALTITUD_CERCA_M = 200.0
MARGEN_ESTADO_M = 200.0
GEMELA_MIN_LETRAS = 10        # y al menos dos palabras («colonia tovar» sí; «el valle» no)
COMODIN_MIN_ESTADOS = 3       # misma coordenada e institución con >= 3 estados declarados: coordenada comodín
FRACCION_RELLENO = 0.5
GEMELA_MIN_REGISTROS = 2
GEMELA_FRACCION = 0.8
FRACCION_ESPECIES = 2 / 3
EJEMPLARES_MIN = 3

# Coherencia altitudinal de la especie
NICHO_SALTO_M = 1000.0
NICHO_MIN_PUNTOS = 6
NICHO_MARGEN_CATALOGO_M = 500.0
NICHO_DECIMALES = 3            # punto distinto = coordenada a 3 decimales (~110 m), como ocurrencias_gps.json

MOTIVOS = ("conflicto_estado", "cultivado", "incertidumbre", "altitud_discordante", "altitud_fuera_de_nicho")
DECISIONES = ("coordenada", "estado_declarado", "excluir")
DECISIONES_NICHO = ("mantener",)
PISTAS_DECLARADO = ("fuera_de_tierra", "tipografia", "coordenada_comodin", "coordenada_de_relleno",
                    "localidad_nombra_declarado", "altitud_apoya_declarado", "gemela_en_declarado",
                    "catalogo_apoya_declarado", "ejemplares_apoyan_declarado")
PISTAS_COORDENADA = ("localidad_nombra_coordenada", "localidad_contradice_declarado", "altitud_apoya_coordenada",
                     "gemela_en_coordenada", "catalogo_apoya_coordenada", "ejemplares_apoyan_coordenada")
PISTAS = ("extranjero",) + PISTAS_DECLARADO + PISTAS_COORDENADA + ("duplicado_decidido",)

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
RUTA_FLORA = os.path.join(BASE_DIR, "docs", "data", "flora.json")
RUTA_EVIDENCIA = os.path.join(BASE_DIR, "docs", "explorador", "data", "evidencia.json")
RUTA_CACHE = os.path.join(BASE_DIR, "data-fuentes", "adicionales", "calidad_gbif.json")
RUTA_AUDITORIA = os.path.join(BASE_DIR, "data-curacion", "conflictos_estado_gbif.csv")
RUTA_AUDITORIA_NICHO = os.path.join(BASE_DIR, "data-curacion", "altitud_fuera_de_nicho_gbif.csv")
RUTA_EXTRANJERAS = os.path.join(BASE_DIR, "data-curacion", "localidades_fuera_de_venezuela.csv")
VERSION_REGLA = 2


def _norm(texto):
    t = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z ]+", " ", t).split())


def _norm_loc(texto):
    """Localidad para comparar: minúsculas, sin tildes, con las cifras y la puntuación como espacios."""
    t = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def _norm_nombre(texto):
    return " ".join(str(texto or "").replace("×", "x ").lower().split())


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


def clave_nicho(especie, lat, lon):
    return f"{especie}|{round(lat, NICHO_DECIMALES)}|{round(lon, NICHO_DECIMALES)}"


def _leer_csv_curacion(ruta):
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        lineas = [l for l in f if not l.startswith("#")]
    return list(csv.DictReader(lineas))


def _extranjeras():
    """[(patrón compilado, lugar, país)] de data-curacion/localidades_fuera_de_venezuela.csv."""
    return [(re.compile(r["patron"]), r["lugar"], r["pais"]) for r in _leer_csv_curacion(RUTA_EXTRANJERAS)]


def _referencia_catalogo():
    """{nombre normalizado: [estados del Catálogo, [alt mín, alt máx] o None]}.

    Del Nuevo Catálogo (cat, catAlt de evidencia.json), por nombre aceptado de flora.json y por sus
    sinónimos. None si flora.json y evidencia.json no llevan el mismo flora_hash (entre build_web_data.py
    y build_explorador_data.py, dentro del flujo base): entonces cargar() usa la referencia guardada en la
    caché, que va por nombre y no depende de los ids."""
    try:
        with open(RUTA_FLORA, encoding="utf-8") as f:
            flora = json.load(f)
        with open(RUTA_EVIDENCIA, encoding="utf-8") as f:
            ev = json.load(f)
    except (OSError, ValueError):
        return None
    if (flora.get("meta") or {}).get("flora_hash") != (ev.get("meta") or {}).get("flora_hash"):
        return None
    por_id = {}
    for s in flora["species"]:
        e = ev["species"].get(str(s[0])) or {}
        cat = sorted(e.get("cat") or [])
        alt = e.get("catAlt")
        if cat or alt:
            por_id[s[0]] = [cat, list(alt[:2]) if alt else None]
    out = {}
    for s in flora["species"]:
        if s[0] in por_id:
            out[_norm_nombre(s[3])] = por_id[s[0]]
    for syn in flora.get("synonyms", []):
        n = _norm_nombre(syn[0])
        if syn[1] in por_id and n not in out:
            out[n] = por_id[syn[1]]
    return out


_NOMBRES_ESTADO = sorted(coordenadas_relleno.ESTADOS.items(), key=lambda kv: -len(kv[0]))
_RX_ESTADO_EXPLICITO = [
    (re.compile(r"\b(?:estado|edo|est|state of|territorio federal|territorio|terr|t f)\s+" + n.replace(" ", r"\s+") + r"\b"), s)
    for n, s in _NOMBRES_ESTADO] + [
    (re.compile(r"\b" + n.replace(" ", r"\s+") + r"\s+state\b"), s) for n, s in _NOMBRES_ESTADO] + [
    (re.compile(r"\b" + a.replace(" ", r"\s+") + r"\b"), s) for a, s in ALIAS_ESTADO if " " in a]


def estados_nombrados(localidad_norm):
    """Siglas que la localidad (normalizada con _norm_loc) nombra de forma explícita: «Estado X», «X state»,
    «Territorio (Federal) X» o una isla de varias palabras de ALIAS_ESTADO («los roques»)."""
    return {s for rx, s in _RX_ESTADO_EXPLICITO if rx.search(localidad_norm)}


def _nombre_especie(row):
    return (row.get("species") or "").strip()


# ---------------------------------------------------------------------------
# Evaluación de la descarga (una vez; se guarda en caché)
# ---------------------------------------------------------------------------
def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def _firma(ruta_zip, interno, ref, decisiones, decisiones_nicho):
    def stat(p):
        st = os.stat(p)
        return [os.path.basename(p), st.st_size, int(st.st_mtime)]
    with open(RUTA_EXTRANJERAS, encoding="utf-8") as f:
        extranjeras = f.read()
    return [stat(ruta_zip), interno, stat(RUTA_ESTADOS), stat(RUTA_DEM_ESTADOS), VERSION_REGLA,
            DISTANCIA_CONFLICTO_KM, MAX_INCERTIDUMBRE_M, MAX_DIF_ALTITUD_DEM_M, DECIMALES_GRUPO,
            CULT_LOC_RE.pattern, ALIAS_ESTADO, COMODIN_MIN_ESTADOS, FRACCION_RELLENO,
            DISTANCIA_MIN_TIPOGRAFIA_GM_KM, ALTITUD_LEJOS_M, ALTITUD_CERCA_M, MARGEN_ESTADO_M, GEMELA_MIN_LETRAS,
            GEMELA_MIN_REGISTROS, GEMELA_FRACCION, FRACCION_ESPECIES, EJEMPLARES_MIN,
            NICHO_SALTO_M, NICHO_MIN_PUNTOS, NICHO_MARGEN_CATALOGO_M, NICHO_DECIMALES,
            coordenadas_relleno.MIN_REGISTROS, coordenadas_relleno.MIN_FRACCION,
            _hash(ref), _hash(extranjeras),
            _hash({k: v["decision"] for k, v in decisiones.items() if v["decision"]}),
            _hash({k: v["decision"] for k, v in decisiones_nicho.items() if v["decision"]})]


def _grados_minutos(x):
    """9,45 leído como 9°45' -> 9,75 (None si la parte decimal no puede ser minutos)."""
    s = -1.0 if x < 0 else 1.0
    a = abs(x)
    g = int(a)
    m = round((a - g) * 100, 6)
    return s * (g + m / 60.0) if m < 60 else None


def _evaluar(ruta_zip, interno, ref, decisiones, decisiones_nicho):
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
    rango_estado = {}
    for sig, amin, amax, *_ in dem.polys:
        r = rango_estado.setdefault(sig, [amin, amax])
        r[0], r[1] = min(r[0], amin), max(r[1], amax)
    relleno = coordenadas_relleno.detectar_coordenadas(ruta_zip, interno)
    extranjeras = _extranjeras()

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

    def franja(lat, lon):
        k = (round(lon, 4), round(lat, 4))
        if k not in cache_dem:
            cache_dem[k] = dem.ubicar(lon, lat)
        return cache_dem[k]

    registros = {}
    grupos = {}
    gemelas = collections.defaultdict(collections.Counter)        # localidad -> {estado: registros}
    estados_especie = collections.defaultdict(collections.Counter)  # especie -> {estado: registros}
    elegibles = []   # (especie, lat3, lon3, franja media, gbifID, grupo) para la coherencia altitudinal
    declarados_coord = collections.defaultdict(set)   # (lat4, lon4, institución) -> estados declarados

    with zipfile.ZipFile(ruta_zip) as zf:
        nombre = interno or next(n for n in zf.namelist() if n.lower().endswith((".csv", ".txt", ".tsv")))
        with zf.open(nombre) as raw:
            lector = leer_gbif.lector(io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline=""), "\t")
            for row in lector:
                gid = (row.get("gbifID") or "").strip()
                lat, lon = _float(row.get("decimalLatitude")), _float(row.get("decimalLongitude"))
                if not gid or lat is None or lon is None or (lat == 0 and lon == 0):
                    continue
                motivos = []
                grupo = None
                decl = estado_declarado(row)
                ec = estado_coord(lat, lon)
                loc_n = _norm_loc(row.get("locality"))
                especie = _nombre_especie(row)
                es_relleno = coordenadas_relleno.motivo(row, lat, lon, relleno) is not None
                if decl:
                    declarados_coord[(round(lat, DECIMALES_GRUPO), round(lon, DECIMALES_GRUPO),
                                      row.get("institutionCode") or "")].add(decl)
                if decl and decl in geoms and ec != decl:
                    d = distancia_km(decl, lat, lon)
                    if d >= DISTANCIA_CONFLICTO_KM:
                        motivos.append("conflicto_estado")
                        grupo = clave_grupo(lat, lon, row.get("institutionCode"), decl)
                        g = grupos.get(grupo)
                        if g is None:
                            g = grupos[grupo] = {"lat": lat, "lon": lon, "decl": decl,
                                                 "estado_coordenada": ec or "", "distancia_km": round(d, 1),
                                                 "registros": 0, "especies": collections.Counter(),
                                                 "localidades": collections.Counter(),
                                                 "loc_norm": collections.Counter(), "elevs": [], "gbif": [],
                                                 "relleno": 0, "inst": row.get("institutionCode") or ""}
                        g["registros"] += 1
                        g["relleno"] += es_relleno
                        g["especies"][especie or (row.get("scientificName") or "").strip()] += 1
                        g["localidades"][(row.get("locality") or "(vacía)").strip()[:120]] += 1
                        g["loc_norm"][loc_n] += 1
                        e = _float(row.get("elevation"))
                        if e is not None and 0.0 <= e <= TECHO_ALTITUD_M:
                            g["elevs"].append(e)
                        if len(g["gbif"]) < 5:
                            g["gbif"].append(gid)
                cultivado = es_cultivado(row)
                if cultivado:
                    motivos.append("cultivado")
                unc = _float(row.get("coordinateUncertaintyInMeters"))
                if unc is not None and unc > MAX_INCERTIDUMBRE_M:
                    motivos.append("incertidumbre")
                u = franja(lat, lon)
                elev = _float(row.get("elevation"))
                if elev is not None and 0.0 <= elev <= TECHO_ALTITUD_M and u is not None \
                        and abs(round(elev) - 0.5 * (u[1] + u[2])) > MAX_DIF_ALTITUD_DEM_M:
                    motivos.append("altitud_discordante")
                if motivos:
                    registros[gid] = [motivos, grupo or ""]

                limpio = not es_relleno and not ({"cultivado", "incertidumbre", "altitud_discordante"} & set(motivos))
                if limpio and not grupo and ec:
                    if especie:
                        estados_especie[especie][ec] += 1
                    if decl == ec and len(loc_n) > GEMELA_MIN_LETRAS and " " in loc_n:
                        gemelas[loc_n][ec] += 1
                if limpio and especie and ec and u is not None:
                    elegibles.append((especie, round(lat, NICHO_DECIMALES), round(lon, NICHO_DECIMALES),
                                      0.5 * (u[1] + u[2]), gid, grupo or ""))

    # --- Pistas y propuesta de cada grupo en conflicto ---------------------------------------
    def a_favor(especies, fn):
        """(especies que apoyan el declarado, las que apoyan la coordenada, especies con información)."""
        sd = sc = n = 0
        for esp in especies:
            r = fn(esp)
            if r is None:
                continue
            n += 1
            sd += r == "d"
            sc += r == "c"
        return sd, sc, n

    grupos_out = {}
    for k, g in grupos.items():
        decl, ec, lat, lon = g["decl"], g["estado_coordenada"], g["lat"], g["lon"]
        pistas = []
        textos = " | ".join(g["loc_norm"])
        lugar = next((f"{lugar_} ({pais})" for rx, lugar_, pais in extranjeras if rx.search(textos)), "")
        if lugar:
            pistas.append("extranjero")
        if not ec:
            pistas.append("fuera_de_tierra")
        cands = [(lat + 10, lon), (lat - 10, lon), (lat * 10, lon), (lat / 10, lon), (lat, lon + 10), (lat, lon - 10)]
        if g["distancia_km"] > DISTANCIA_MIN_TIPOGRAFIA_GM_KM:
            glat, glon = _grados_minutos(lat), _grados_minutos(lon)
            cands += [(glat, lon), (lat, glon), (glat, glon)]
        if any(la is not None and lo is not None and 0 < la < 13.5 and -74 < lo < -59
               and distancia_km(decl, la, lo) < DISTANCIA_CONFLICTO_KM for la, lo in cands):
            pistas.append("tipografia")
        if len(declarados_coord.get((round(lat, DECIMALES_GRUPO), round(lon, DECIMALES_GRUPO), g["inst"]), ())) \
                >= COMODIN_MIN_ESTADOS:
            pistas.append("coordenada_comodin")
        if g["relleno"] >= FRACCION_RELLENO * g["registros"]:
            pistas.append("coordenada_de_relleno")
        nombrados = set().union(*(estados_nombrados(l) for l in g["loc_norm"]))
        if decl in nombrados:
            pistas.append("localidad_nombra_declarado")
        if ec and ec in nombrados:
            pistas.append("localidad_nombra_coordenada")
        elif nombrados - {decl}:
            pistas.append("localidad_contradice_declarado")
        u = franja(lat, lon)
        if g["elevs"] and u is not None and decl in rango_estado:
            e = sorted(g["elevs"])[len(g["elevs"]) // 2]
            mid = 0.5 * (u[1] + u[2])
            rd = rango_estado[decl]
            en_decl = rd[0] - MARGEN_ESTADO_M <= e <= rd[1] + MARGEN_ESTADO_M
            if abs(e - mid) > ALTITUD_LEJOS_M and en_decl:
                pistas.append("altitud_apoya_declarado")
            elif abs(e - mid) <= ALTITUD_CERCA_M and not en_decl:
                pistas.append("altitud_apoya_coordenada")
        tot = collections.Counter()
        for loc_n, n in g["loc_norm"].items():
            if loc_n in gemelas:
                tot.update(gemelas[loc_n])
        if tot:
            top, n = tot.most_common(1)[0]
            if n >= GEMELA_MIN_REGISTROS and n / sum(tot.values()) >= GEMELA_FRACCION:
                if top == decl:
                    pistas.append("gemela_en_declarado")
                elif top == ec:
                    pistas.append("gemela_en_coordenada")

        def por_catalogo(esp):
            info = ref.get(_norm_nombre(esp))
            if not info or not info[0]:
                return None
            cat = set(info[0])
            return "d" if decl in cat and ec not in cat else ("c" if ec and ec in cat and decl not in cat else "")

        def por_ejemplares(esp):
            c = estados_especie.get(esp)
            if not c or sum(c.values()) < EJEMPLARES_MIN:
                return None
            return "d" if c[decl] and not c[ec] else ("c" if ec and c[ec] and not c[decl] else "")

        for fn, nombre_p in ((por_catalogo, "catalogo_apoya"), (por_ejemplares, "ejemplares_apoyan")):
            sd, sc, n = a_favor(g["especies"], fn)
            if n:
                if sd >= FRACCION_ESPECIES * n:
                    pistas.append(nombre_p + "_declarado")
                elif sc >= FRACCION_ESPECIES * n:
                    pistas.append(nombre_p + "_coordenada")
        a_decl = [p for p in pistas if p in PISTAS_DECLARADO]
        a_coord = [p for p in pistas if p in PISTAS_COORDENADA]
        # localidad_contradice_declarado cuenta en contra del declarado, pero no basta para dar por buena
        # la coordenada (la localidad nombra un tercer estado).
        a_coord_propias = [p for p in a_coord if p != "localidad_contradice_declarado"]
        nd, nc = len(a_decl), len(a_coord)
        if "extranjero" in pistas:
            propuesta = "excluir"
        elif nd > nc and (nc == 0 or nd - nc >= 2):
            propuesta = "estado_declarado"
        elif a_coord_propias and nc > nd and (nd == 0 or nc - nd >= 2):
            propuesta = "coordenada"
        else:
            propuesta = ""
        grupos_out[k] = {"estado_coordenada": ec, "distancia_km": g["distancia_km"],
                         "registros": g["registros"], "especies": len(g["especies"]),
                         "ejemplos_especies": "; ".join(s for s, _ in g["especies"].most_common(4)),
                         "localidades": " | ".join(f"{l} ({c})" for l, c in g["localidades"].most_common(2)),
                         "gbif_ids": " ".join(g["gbif"]), "pistas": [p for p in PISTAS if p in pistas],
                         "lugar_extranjero": lugar, "propuesta": propuesta}

    # Duplicados: un grupo pendiente hereda la propuesta de los grupos con la misma coordenada y el mismo
    # estado declarado en otras instituciones (los duplicados de una colecta repiten la georreferencia),
    # solo si todos los decididos coinciden.
    por_sitio = collections.defaultdict(set)
    for k, g in grupos_out.items():
        if g["propuesta"]:
            lat_, lon_, _, decl_ = k.split("|")
            por_sitio[(lat_, lon_, decl_)].add(g["propuesta"])
    for k, g in grupos_out.items():
        if not g["propuesta"]:
            lat_, lon_, _, decl_ = k.split("|")
            props = por_sitio.get((lat_, lon_, decl_), set())
            if len(props) == 1:
                g["propuesta"] = next(iter(props))
                g["pistas"] = g["pistas"] + ["duplicado_decidido"]

    def decision_efectiva(k):
        return (decisiones.get(k, {}).get("decision") or grupos_out.get(k, {}).get("propuesta") or "") if k else ""

    # --- Coherencia altitudinal de cada especie ------------------------------------------------
    puntos = collections.defaultdict(dict)   # especie -> {(lat3, lon3): [franja media, [gbifIDs]]}
    for esp, la, lo, mid, gid, grupo in elegibles:
        if grupo and decision_efectiva(grupo) != "coordenada":
            continue
        p = puntos[esp].setdefault((la, lo), [mid, []])
        p[1].append(gid)
    nicho = {}
    for esp, pts in puntos.items():
        if len(pts) < NICHO_MIN_PUNTOS:
            continue
        alts = sorted(v[0] for v in pts.values())
        info = ref.get(_norm_nombre(esp))
        cat_alt = info[1] if info else None
        for (la, lo), (mid, gids) in pts.items():
            otros_max = alts[-2] if mid == alts[-1] else alts[-1]
            otros_min = alts[1] if mid == alts[0] else alts[0]
            if not (mid > otros_max + NICHO_SALTO_M or mid < otros_min - NICHO_SALTO_M):
                continue
            if cat_alt and cat_alt[0] - NICHO_MARGEN_CATALOGO_M <= mid <= cat_alt[1] + NICHO_MARGEN_CATALOGO_M:
                continue
            kn = clave_nicho(esp, la, lo)
            nicho[kn] = {"altitud": round(mid), "otros_min": round(otros_min), "otros_max": round(otros_max),
                         "puntos": len(pts), "catalogo": cat_alt, "registros": len(gids), "gbif_ids": " ".join(gids[:5])}
            if decisiones_nicho.get(kn, {}).get("decision") == "mantener":
                continue
            for gid in gids:
                info_r = registros.setdefault(gid, [[], ""])
                info_r[0].append("altitud_fuera_de_nicho")
                if len(info_r) < 3:
                    info_r.append(kn)
    return {"registros": registros, "grupos": grupos_out, "nicho": nicho}


def _leer_decisiones(ruta=RUTA_AUDITORIA):
    """{clave_grupo: {"decision", "nota_revision"}} de la auditoría (si existe)."""
    out = {}
    for r in _leer_csv_curacion(ruta):
        dec = (r.get("decision") or "").strip()
        if dec and dec not in DECISIONES:
            raise ValueError(f"[calidad_gbif] decisión no válida «{dec}» en {os.path.basename(ruta)} "
                             f"(admitidas: {', '.join(DECISIONES)} o vacía)")
        k = clave_grupo(float(r["lat"]), float(r["lon"]), r["institucion"], r["estado_declarado"])
        out[k] = {"decision": dec, "nota_revision": (r.get("nota_revision") or "").strip()}
    return out


def _leer_decisiones_nicho(ruta=RUTA_AUDITORIA_NICHO):
    """{clave_nicho: {"decision", "nota_revision"}} de la auditoría de altitud fuera de nicho."""
    out = {}
    for r in _leer_csv_curacion(ruta):
        dec = (r.get("decision") or "").strip()
        if dec and dec not in DECISIONES_NICHO:
            raise ValueError(f"[calidad_gbif] decisión no válida «{dec}» en {os.path.basename(ruta)} "
                             f"(admitidas: {', '.join(DECISIONES_NICHO)} o vacía)")
        k = clave_nicho(r["especie"], float(r["lat"]), float(r["lon"]))
        out[k] = {"decision": dec, "nota_revision": (r.get("nota_revision") or "").strip()}
    return out


class Calidad:
    """Veredicto de cada registro de la descarga, con las decisiones (automáticas o del autor) aplicadas."""

    def __init__(self, datos, decisiones, decisiones_nicho):
        self.registros = datos["registros"]
        self.grupos = datos["grupos"]
        self.nicho = datos["nicho"]
        self.decisiones = decisiones
        self.decisiones_nicho = decisiones_nicho
        self.cuenta = collections.Counter()

    def _info(self, row):
        return self.registros.get((row.get("gbifID") or "").strip())

    def decision_grupo(self, k):
        """Decisión aplicada a un grupo: la del autor si la hay; si no, la propuesta automática."""
        if not k:
            return ""
        return self.decisiones.get(k, {}).get("decision") or self.grupos.get(k, {}).get("propuesta", "")

    def origen_decision(self, k):
        return "autor" if self.decisiones.get(k, {}).get("decision") else "automatica"

    def decision(self, row):
        """Decisión del grupo de un registro en conflicto: 'coordenada', 'estado_declarado', 'excluir' o ''."""
        info = self._info(row)
        return self.decision_grupo(info[1]) if info else ""

    def motivos(self, row):
        """Motivos vigentes del registro (un conflicto resuelto a favor de la coordenada no cuenta)."""
        info = self._info(row)
        if not info:
            return []
        m = list(info[0])
        if "conflicto_estado" in m and self.decision_grupo(info[1]) == "coordenada":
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

        Conflicto pendiente o «excluir» -> ninguno; «estado_declarado» -> el declarado; fuera de nicho ->
        el de la coordenada solo si la etiqueta declara ese mismo estado; si no, el de la coordenada
        (salvo incertidumbre alta o altitud discordante)."""
        m = self.motivos(row)
        if "altitud_discordante" in m or "incertidumbre" in m:
            return None
        if "conflicto_estado" in m:
            return estado_declarado(row) if self.decision(row) == "estado_declarado" else None
        if "altitud_fuera_de_nicho" in m:
            return sigla_coordenada if sigla_coordenada and estado_declarado(row) == sigla_coordenada else None
        return sigla_coordenada

    def altitud_etiqueta_valida(self, row):
        """La altitud de la etiqueta vale para el rango de la especie silvestre (no si es cultivado, si
        difiere del DEM, si el punto queda fuera del nicho o si hay un conflicto de estado no resuelto a
        favor de la coordenada: como en procesar_gbif.py, ese registro no da altitud)."""
        m = self.motivos(row)
        return not ({"cultivado", "altitud_discordante", "altitud_fuera_de_nicho", "conflicto_estado"} & set(m))

    def correcciones(self, row):
        """Correcciones que se muestran en la ficha: [("conflicto", clave_grupo)] y/o [("nicho", clave)]."""
        info = self._info(row)
        if not info:
            return []
        out = []
        if "conflicto_estado" in info[0]:
            out.append(("conflicto", info[1]))
        if "altitud_fuera_de_nicho" in info[0] and len(info) > 2:
            out.append(("nicho", info[2]))
        return out


_CACHE_MEM = {}


def cargar(ruta_zip, interno=None):
    """Calidad de la descarga (calculada una vez y guardada en data-fuentes/adicionales/)."""
    ruta_zip = str(ruta_zip)
    if interno is None:   # misma clave de caché con y sin el nombre interno (procesar_gbif no lo pasa)
        with zipfile.ZipFile(ruta_zip) as zf:
            interno = next(n for n in zf.namelist() if n.lower().endswith((".csv", ".txt", ".tsv")))
    clave = (os.path.abspath(ruta_zip), interno)
    if clave in _CACHE_MEM:
        return _CACHE_MEM[clave]
    decisiones = _leer_decisiones()
    decisiones_nicho = _leer_decisiones_nicho()
    try:
        with open(RUTA_CACHE, encoding="utf-8") as f:
            guardado = json.load(f)
    except (OSError, ValueError):
        guardado = {}
    ref = _referencia_catalogo()
    if ref is None:
        # flora.json recién regenerado y evidencia.json aún del flujo anterior: la referencia del Catálogo
        # (por nombre, independiente de GBIF) es la guardada con la última evaluación.
        ref = guardado.get("ref")
        if ref is None:
            print("  [calidad_gbif] AVISO: flora.json y evidencia.json con distinto flora_hash y sin referencia "
                  "guardada: las pistas del Catálogo no se usan en esta pasada.")
            ref = {}
    firma = _firma(ruta_zip, interno, ref, decisiones, decisiones_nicho)
    datos = None
    if guardado.get("firma") == json.loads(json.dumps(firma)):
        datos = guardado.get("datos")
    if datos is None:
        print("  [calidad_gbif] Evaluando los registros de GBIF (una vez; se guarda en caché)...")
        datos = _evaluar(ruta_zip, interno, ref, decisiones, decisiones_nicho)
        os.makedirs(os.path.dirname(RUTA_CACHE), exist_ok=True)
        with open(RUTA_CACHE, "w", encoding="utf-8") as f:
            json.dump({"firma": firma, "ref": ref, "datos": datos}, f, ensure_ascii=False)
    cal = Calidad(datos, decisiones, decisiones_nicho)
    _CACHE_MEM[clave] = cal
    return cal


def escribir_auditoria(cal, ruta=RUTA_AUDITORIA, ruta_nicho=RUTA_AUDITORIA_NICHO):
    """Escribe las dos auditorías; si un archivo está abierto en otro programa (p. ej. Excel en Windows),
    avisa y sigue: son salidas generadas y se reescriben en la próxima ejecución."""
    try:
        _escribir_auditoria(cal, ruta, ruta_nicho)
    except PermissionError as e:
        print(f"  [calidad_gbif] AVISO: no se pudo escribir la auditoría ({e.filename}: ¿abierta en Excel?). "
              "Ciérrala y ejecuta: python scripts/calidad_gbif.py")


def _escribir_auditoria(cal, ruta=RUTA_AUDITORIA, ruta_nicho=RUTA_AUDITORIA_NICHO):
    """data-curacion/conflictos_estado_gbif.csv (un grupo por coordenada, institución y estado declarado)
    y data-curacion/altitud_fuera_de_nicho_gbif.csv (un punto por especie y coordenada).

    Conservan `decision` y `nota_revision` del archivo anterior."""
    previas = _leer_decisiones(ruta)
    por_motivo = collections.Counter(m for info in cal.registros.values() for m in info[0])
    aplicadas = collections.Counter(cal.decision_grupo(k) or "pendiente" for k in cal.grupos)
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        f.write("# Registros de GBIF cuyo estado declarado no es el de su coordenada (scripts/calidad_gbif.py). "
                "Generado: solo se editan «decision» y «nota_revision».\n")
        f.write(f"# Conflicto: la coordenada cae a >= {DISTANCIA_CONFLICTO_KM:g} km del estado declarado. "
                "«propuesta» sale de las «pistas» (ver calidad_gbif.py); «decision_aplicada» = decision del autor si "
                "la hay, si no la propuesta: coordenada (cuenta con normalidad) | estado_declarado (coordenada errónea: "
                "cuenta solo como ejemplar del estado declarado) | excluir (no es una localidad venezolana: no cuenta "
                "en nada) | pendiente (sin pistas o contradictorias: no cuenta en ningún estado; sigue siendo un "
                "ejemplar en Venezuela).\n")
        f.write("# Registros por motivo (toda la descarga): "
                + "; ".join(f"{m} = {por_motivo[m]}" for m in MOTIVOS)
                + f". Grupos: {len(cal.grupos)}; decisión aplicada: "
                + "; ".join(f"{d} = {n}" for d, n in sorted(aplicadas.items())) + ".\n")
        w = csv.writer(f)
        w.writerow(["lat", "lon", "institucion", "estado_declarado", "estado_coordenada", "distancia_km",
                    "registros", "especies", "ejemplos_especies", "localidades", "gbif_ids", "pistas", "propuesta",
                    "decision_aplicada", "decision", "nota_revision"])
        for k, g in sorted(cal.grupos.items(), key=lambda kv: (-kv[1]["registros"], kv[0])):
            lat, lon, inst, decl = k.split("|")
            p = previas.get(k, {})
            w.writerow([lat, lon, inst, decl, g["estado_coordenada"], g["distancia_km"], g["registros"],
                        g["especies"], g["ejemplos_especies"], g["localidades"], g["gbif_ids"],
                        " ".join(g["pistas"]), g["propuesta"] or "pendiente", cal.decision_grupo(k) or "pendiente",
                        p.get("decision", ""), p.get("nota_revision", "")])

    previas_n = _leer_decisiones_nicho(ruta_nicho)
    with open(ruta_nicho, "w", encoding="utf-8", newline="") as f:
        f.write("# Puntos de GBIF con una altitud incoherente con el resto de la especie (scripts/calidad_gbif.py, "
                "motivo altitud_fuera_de_nicho). Generado: solo se editan «decision» (mantener = el punto cuenta con "
                "normalidad) y «nota_revision».\n")
        f.write(f"# Regla: especie con >= {NICHO_MIN_PUNTOS} puntos distintos; la franja DEM del punto queda a más de "
                f"{NICHO_SALTO_M:g} m de todos los demás y fuera del rango del Nuevo Catálogo ± "
                f"{NICHO_MARGEN_CATALOGO_M:g} m. Puntos: {len(cal.nicho)}.\n")
        w = csv.writer(f)
        w.writerow(["especie", "lat", "lon", "altitud_franja", "otros_min", "otros_max", "puntos_especie",
                    "catalogo_alt", "registros", "gbif_ids", "decision", "nota_revision"])
        for k, n in sorted(cal.nicho.items()):
            esp, lat, lon = k.rsplit("|", 2)
            p = previas_n.get(k, {})
            cat = n["catalogo"]
            w.writerow([esp, lat, lon, n["altitud"], n["otros_min"], n["otros_max"], n["puntos"],
                        f"{cat[0]}-{cat[1]}" if cat else "", n["registros"], n["gbif_ids"],
                        p.get("decision", ""), p.get("nota_revision", "")])


def resumen(cal):
    """Recuento de registros con cada motivo vigente (toda la descarga, con las decisiones aplicadas)."""
    c = collections.Counter()
    for gid, info in cal.registros.items():
        m = list(info[0])
        if "conflicto_estado" in m and cal.decision_grupo(info[1]) == "coordenada":
            m.remove("conflicto_estado")
        for x in m:
            c[x] += 1
    return dict(c)


if __name__ == "__main__":
    # Reescribe las auditorías con la caché vigente (la evaluación completa la hace procesar_gbif.py).
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from procesar_gbif import localizar_zip_gbif
    c = cargar(localizar_zip_gbif())
    _escribir_auditoria(c)
    print("Auditorías escritas:", os.path.relpath(RUTA_AUDITORIA, BASE_DIR), "y", os.path.relpath(RUTA_AUDITORIA_NICHO, BASE_DIR))
    print("Motivos vigentes (registros):", resumen(c))
