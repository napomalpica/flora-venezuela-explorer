"""
ETL Modular de Producción para el Portal Web: Flora Vascular de Venezuela (v4.1)
================================================================================
Reconcilia los 3 grandes catálogos florísticos de plantas vasculares contra el
estándar taxonómico WCVP / POWO (Royal Botanic Gardens, Kew), aplica las capas
de evaluación de conservación (Libro Rojo de Venezuela 2020 e IUCN Red List) e
incorpora el cruce espacial punto-en-polígono (Shapely) para confirmar entidades
federales desde coordenadas reales de herbario (GBIF y PteridoPortal).

Reglas científicas y de curación:
  1. Solo plantas vasculares (Angiospermas, Gimnospermas, Pteridófitas y Licófitas).
  2. Solo nombres ACEPTADOS en WCVP/POWO (`taxon_status == Accepted`, rango `Species`)
     entran en la tabla principal de especies válidas (0 sinónimos duplicados).
  3. Columna vertebral florística (presencia en Venezuela) basada únicamente en los
     3 grandes catálogos: Nuevo Catálogo (2008), WCVP / POWO (Kew) y GBIF (Herbario)
     (más fuentes adicionales curadas como PteridoPortal). El Excel base no transcribe los
     pteridófitos, licófitos ni gimnospermas del Catálogo: salen de la transcripción del libro
     impreso (pp. 113–182; data-curacion/catalogo_2008_escaneo.csv, scripts/leer_catalogo_escaneo.py),
     con la misma forma de registro y la misma fuente «Nuevo Catálogo (2008)».
  4. El Libro Rojo de la Flora Venezolana (2020) opera como capa de evaluación de
     conservación y endemismo (igual que IUCN Red List): enriquece especies ya
     respaldadas en los catálogos, registra trazabilidad cuando el cruce es vía
     sinónimo o fusión POWO, y no introduce especies huérfanas sin respaldo florístico.
     La CATEGORÍA final sale de la lista roja completa publicada en el libro
     (pp. 81-127; data-curacion/libro_rojo_2020_lista_roja.csv), que sustituye a las
     columnas EX-NT del Excel base (incompletas y con filas desplazadas). Reglas en
     scripts/lista_roja_2020.py.
  5. Estatus Biogeográfico en 4 categorías claras (`bio_status`):
       0 = Endémica de Venezuela
       1 = Nativa de Venezuela (No Endémica)
       2 = Introducida / Naturalizada
       3 = Cultivada (desactivada por defecto en la web y activable en 1 clic).
     POWO manda. Si la WCVP no registra la especie en Venezuela (ni nativa ni introducida), «nativa»
     no es más que el valor por defecto, y se corrige (decisión del autor, 2026-12-08), con nota en la
     ficha: (a) si POWO la da nativa solo fuera de la región neotropical, no puede ser nativa del
     país → Introducida / Naturalizada; (b) si GRIIS Venezuela (Pagad 2022; scripts/griis_venezuela.py)
     la registra como exótica → Introducida / Naturalizada. GRIIS nunca cambia el estatus de una
     especie que la WCVP registra en Venezuela; su marca de exótica o invasora se muestra aparte
     (flora.json → meta.griis). (c) Las especies de data-curacion/cultivadas_naturalizadas.csv, que las
     fuentes daban solo como cultivadas y una obra posterior cita reproduciéndose solas
     (invasoras_venezuela.csv) → Introducida / Naturalizada (decisión del autor, 2026-12-20).
  6. Regla restrictiva de endemismo (veto de POWO) y filtro biogeográfico Neotropical
     para especies silvestres que solo aportan las colecciones de herbario (GBIF y
     PteridoPortal): si no están ya respaldadas por el Catálogo, otra fuente curada o la
     WCVP en Venezuela, solo entran si la WCVP las da nativas en Sudamérica/Caribe.
  7. Cero datos inventados: estados y altitudes se conjugan únicamente a partir de
     registros reales (incluyendo cruce espacial punto-en-polígono confirmado por GPS);
     si faltan, quedan vacíos (`[]` / `null`). Se excluyen sp., cf. y aff.
  8. Homónimos de la WCVP: el cruce es por nombre sin autor. Si la WCVP tiene ese nombre
     para VARIAS especies aceptadas y la fuente trae el autor (hoy, el Nuevo Catálogo de la Flora Vascular de Venezuela:
     data-curacion/catalogo_2008_autores.csv, leído del PDF), se usa el registro cuyo autor
     coincide (igual, misma persona o mismo autor principal; scripts/autores.py), solo si
     lleva a una única especie; si ese registro no lleva a ninguna especie aceptada (nombre
     «sin ubicar»), la entrada no se une. Si no, se cruza como siempre. Las equivalencias manuales
     mandan sobre esta regla. Cada desempate que cambia la especie queda en
     data-curacion/homonimos_desempatados.csv y en una nota de la ficha (decisión del
     autor, 2026-12-03). GBIF no lo necesita: agrupa por la especie que GBIF ya asignó.

Desarrollado por Napoleón H. Malpica
"""

import os
import re
import csv
import io
import sys
import glob
import json
import zipfile
import difflib
import unicodedata
from collections import defaultdict, Counter
import numpy as np
import pandas as pd

try:
    from shapely.geometry import Point, shape
    from shapely.prepared import prep
    from shapely.strtree import STRtree
    SHAPELY_DISPONIBLE = True
except ImportError:
    SHAPELY_DISPONIBLE = False

csv.field_size_limit(min(sys.maxsize, 2**31 - 1))

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if not os.path.exists(os.path.join(BASE_DIR, "docs")) and os.path.exists(os.path.join(os.getcwd(), "docs")):
    BASE_DIR = os.getcwd()

# ==========================================================================
# PARÁMETROS CONFIGURABLES
# ==========================================================================
FILTRO_NEOTROPICAL_GBIF_EXCLUSIVAS = True
MIN_REGISTROS_GBIF_EXCLUSIVA = 1
VETO_POWO_ENDEMISMO = True  # Regla restrictiva: si POWO indica que NO es endémica, no se cuenta como endémica
ENRIQUECER_ESTADOS_POR_GPS = True

REGIONES_NEOTROPICALES_ADMITIDAS = {
    "NORTHERN SOUTH AMERICA",
    "WESTERN SOUTH AMERICA",
    "BRAZIL",
    "SOUTHERN SOUTH AMERICA",
    "CARIBBEAN",
}
AREAS_EXCLUIDAS_NEOTROPICO = {"GAL"}

BIO_STATUS_LIST = [
    "Endémica de Venezuela",
    "Nativa de Venezuela (No Endémica)",
    "Introducida / Naturalizada",
    "Cultivada",
]

DATA_FUENTES_DIR = os.path.join(BASE_DIR, "data-fuentes")

CANDIDATOS_EXCEL = [
    os.path.join(DATA_FUENTES_DIR, "Base de datos, Plantas vasculares VE.xlsx"),
    os.path.join(BASE_DIR, "Base de datos, Plantas vasculares VE.xlsx"),
    os.path.join(BASE_DIR, "data", "Base de datos, Plantas vasculares VE.xlsx"),
    "Base de datos, Plantas vasculares VE.xlsx",
]

CANDIDATOS_WCVP = [
    os.path.join(BASE_DIR, "data-wcvp", "wcvp.zip"),
    os.path.join(BASE_DIR, "data-wcvp", "wcvp (3).zip"),
    os.path.join(BASE_DIR, "wcvp.zip"),
    os.path.join(BASE_DIR, "wcvp (3).zip"),
    "wcvp.zip",
    "wcvp (3).zip",
]

CANDIDATOS_IUCN = [
    os.path.join(BASE_DIR, "data-iucn", "iucn-latest.zip"),
    os.path.join(BASE_DIR, "data", "iucn", "iucn-latest.zip"),
    os.path.join("data-iucn", "iucn-latest.zip"),
    "iucn-latest.zip",
]

GBIF_ZIP_PATH = os.path.join(DATA_FUENTES_DIR, "gbif_venezuela.zip")
# Capa de límites estatales para la confirmación por GPS (FASE 5). Es la MISMA capa que usa
# build_explorador_data.py, de modo que los estados confirmados por GPS en flora.json y en el
# explorador salen del mismo cruce. (Altura_ecosistemas_estados_web.geojson ya no sirve: desde
# actualizar_capa_ecosistemas.py contiene solo formaciones vegetales disueltas, sin estados.)
GEOJSON_ESTADOS_PATH = os.path.join(BASE_DIR, "data-fuentes", "gis", "Altura_UP_estados.geojson")
CARPETA_ADICIONALES = os.path.join(DATA_FUENTES_DIR, "adicionales")
CARPETA_CURACION = os.path.join(BASE_DIR, "data-curacion")
ARCHIVO_OVERRIDES = os.path.join(CARPETA_CURACION, "equivalencias_manuales.csv")
# Correcciones revisadas de filas del Excel base contra el PDF del Nuevo Catálogo (2008).
# El Excel NO se modifica: las correcciones se aplican al leerlo y quedan registradas.
ARCHIVO_CORRECCIONES_CATALOGO = os.path.join(CARPETA_CURACION, "correcciones_catalogo.csv")
ARCHIVO_INFORME_CORRECCIONES = os.path.join(CARPETA_CURACION, "correcciones_catalogo_aplicadas.csv")
SALIDA_JSON = os.path.join(BASE_DIR, "docs", "data", "flora.json")

ESTADOS_VALIDOS = {
    "AM", "AN", "AP", "AR", "BA", "BO", "CA", "CO", "DA", "DF", "DE",
    "FA", "GU", "LA", "ME", "MI", "MO", "NE", "PO", "SU", "TA", "TR", "YA", "ZU"
}

ESTADO_NOMBRE_A_SIGLA = {
    "AM": "AM", "AMAZONAS": "AM",
    "AN": "AN", "ANZOATEGUI": "AN",
    "AP": "AP", "APURE": "AP",
    "AR": "AR", "ARAGUA": "AR",
    "BA": "BA", "BARINAS": "BA",
    "BO": "BO", "BOLIVAR": "BO",
    "CA": "CA", "CARABOBO": "CA",
    "CO": "CO", "COJEDES": "CO",
    "DA": "DA", "DELTA AMACURO": "DA",
    "DF": "DF", "DC": "DF", "VA": "DF", "LG": "DF",
    "DISTRITO CAPITAL": "DF", "DISTRITO FEDERAL": "DF",
    "DISTRITO CAPITAL Y LA GUAIRA": "DF",
    "VARGAS": "DF", "LA GUAIRA": "DF",
    "ESTADO VARGAS": "DF", "ESTADO LA GUAIRA": "DF",
    "DE": "DE", "DEPENDENCIAS FEDERALES": "DE", "FEDERAL DEPENDENCIES": "DE",
    "FA": "FA", "FALCON": "FA",
    "GU": "GU", "GUARICO": "GU",
    "LA": "LA", "LARA": "LA",
    "ME": "ME", "MERIDA": "ME",
    "MI": "MI", "MIRANDA": "MI",
    "MO": "MO", "MONAGAS": "MO",
    "NE": "NE", "NUEVA ESPARTA": "NE",
    "PO": "PO", "PORTUGUESA": "PO",
    "SU": "SU", "SUCRE": "SU",
    "TA": "TA", "TACHIRA": "TA",
    "TR": "TR", "TRUJILLO": "TR",
    "YA": "YA", "YARACUY": "YA",
    "ZU": "ZU", "ZULIA": "ZU",
}

MAPA_CATEGORIAS_IUCN = {
    "extinct": "EX",
    "extinct in the wild": "EW",
    "critically endangered": "CR",
    "endangered": "EN",
    "vulnerable": "VU",
    "near threatened": "NT",
    "least concern": "LC",
    "data deficient": "DD",
    "conservation dependent": "NT",
    "ex": "EX", "ew": "EW", "cr": "CR", "en": "EN",
    "vu": "VU", "nt": "NT", "lc": "LC", "dd": "DD",
}

PRIORIDAD_IUCN = {"EX": 1, "EW": 2, "CR": 3, "EN": 4, "VU": 5, "NT": 6, "LC": 7, "DD": 8, "NE": 99}
PRIORIDAD_LR = {"EX": 1, "ER": 2, "CR": 3, "EN": 4, "VU": 5, "NT": 6, "LC": 7, "DD": 8, "NE": 99}
INFRA_RE = re.compile(r"\b(?:ssp\.?|subsp\.?|var\.?|f\.|forma|cv\.)\b", re.IGNORECASE)
BRACKETS_RE = re.compile(r"\[[^\]]*\]")

def normalizar_texto_estado(texto):
    s = str(texto or "").replace("\u00ad", "")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"[^a-zA-Z0-9\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip().upper()
    return s


def resolver_sigla_estado_geojson(props):
    if not isinstance(props, dict):
        return ""
    for key in ("ESTADO", "estado", "Estado", "nombre", "NOMBRE", "name", "NAME", "ENTIDAD", "entidad"):
        val = props.get(key)
        if val:
            norm = normalizar_texto_estado(val)
            norm = re.sub(r"^(?:VE|ESTADO)\s+", "", norm)
            if norm in ESTADO_NOMBRE_A_SIGLA:
                return ESTADO_NOMBRE_A_SIGLA[norm]
    for key in ("sigla", "SIGLA", "id", "ID", "code", "CODE"):
        val = props.get(key)
        if val:
            norm = normalizar_texto_estado(val)
            norm = re.sub(r"^VE\s+", "", norm)
            if norm in ESTADO_NOMBRE_A_SIGLA:
                return ESTADO_NOMBRE_A_SIGLA[norm]
    return ""


def tiene_determinacion_incierta(texto):
    """Detecta sp., spp., cf. o aff. para excluir identificaciones abiertas o inciertas."""
    if not texto:
        return False
    tokens = re.split(r"[\s,;()\[\]]+", str(texto).strip().lower())
    return any(t.rstrip(".") in {"sp", "spp", "cf", "aff"} for t in tokens if t)


def levenshtein_dist(a, b):
    if len(a) < len(b):
        return levenshtein_dist(b, a)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for ca in a:
        curr = [prev[0] + 1]
        for j, cb in enumerate(b):
            curr.append(min(prev[j + 1] + 1, curr[j] + 1, prev[j] + (ca != cb)))
        prev = curr
    return prev[-1]


def _quitar_flexion_latina(ep):
    for suf in ("orum", "arum", "ensis", "ense", "ius", "ium", "ia", "us", "um", "is", "ae", "a", "e", "i"):
        if ep.endswith(suf) and len(ep) - len(suf) >= 3:
            return ep[:-len(suf)]
    return ep


# Umbrales de la regla de grafías (única definición; los usa también grafias_obras_regionales.py).
# Las dos reglas no son la misma a propósito: aquí, género O epíteto distintos y sin familia; en las
# obras regionales, la distancia del binomio entero, pero solo dentro de la familia que imprime la obra
# (unirlas quitaría 44 uniones de obras ya revisadas; auditoría D2, 2026-12-12).
MAX_LETRAS_GRAFIA = 2          # letras de diferencia como máximo
MIN_LETRAS_EPITETO_2 = 7       # un epíteto con 2 letras de diferencia debe tener al menos 7


def es_variante_ortografica_segura(orig_binom, cand_binom, exact_names_set=None):
    o = orig_binom.lower().replace("× ", "").replace("×", "").strip()
    c = cand_binom.lower().replace("× ", "").replace("×", "").strip()
    if exact_names_set and c in exact_names_set:
        return False

    op = o.split()
    cp = c.split()
    if len(op) < 2 or len(cp) < 2:
        return False
    og, oe = op[0], op[1]
    cg, ce = cp[0], cp[1]

    oe_nh = oe.replace("-", "")
    ce_nh = ce.replace("-", "")

    if og == cg and (oe_nh == ce_nh or (oe_nh.startswith("x") and oe_nh[1:] == ce_nh)):
        return True
    if og == cg and oe_nh.replace("oe", "ae") == ce_nh.replace("oe", "ae"):
        return True
    if og == cg and _quitar_flexion_latina(oe_nh) == _quitar_flexion_latina(ce_nh):
        return True

    d_g = levenshtein_dist(og, cg)
    d_e = levenshtein_dist(oe_nh, ce_nh)

    if d_g > 0 and d_e > 0:
        return False
    if d_g > 0:
        return d_g <= MAX_LETRAS_GRAFIA and og[:2] == cg[:2]
    if d_e > MAX_LETRAS_GRAFIA:
        return False
    if oe_nh[:2] != ce_nh[:2]:
        if not (len(oe_nh) >= 4 and sorted(oe_nh[:2]) == sorted(ce_nh[:2])):
            return False
    if d_e == MAX_LETRAS_GRAFIA and min(len(oe_nh), len(ce_nh)) < MIN_LETRAS_EPITETO_2:
        return False
    return True


def extraer_binomio_limpio(texto, genero_col=""):
    if pd.isna(texto):
        return ""
    s = str(texto).replace("\n", " ").strip()
    s = BRACKETS_RE.sub(" ", s)
    s = " ".join(s.split())
    g = "" if pd.isna(genero_col) else " ".join(str(genero_col).replace("\n", " ").strip().split())

    partes = [p.strip("(),.;:\"'“”") for p in s.split() if p.strip("(),.;:\"'“”")]
    if len(partes) >= 2:
        gen_e = partes[0]
        idx_ep = 1
        while idx_ep < len(partes) and partes[idx_ep].lower() in ("x", "×", "aff", "cf", "sp"):
            idx_ep += 1
        if idx_ep >= len(partes):
            return gen_e.capitalize()
        ep_e = partes[idx_ep]
        if g and len(gen_e) == len(g) - 1 and g.lower().endswith(gen_e.lower()):
            gen_e = g
        return f"{gen_e.capitalize()} {ep_e.lower()}"
    if len(partes) == 1:
        return partes[0].capitalize()
    return g.capitalize()


# Registro de cada sigla de estado reescrita por clean_states_list (auditoría H14): se escribe en
# data-curacion/siglas_estados_normalizadas.csv para que ninguna normalización quede sin constancia.
SIGLAS_NORMALIZADAS = Counter()


def clean_states_list(val):
    if pd.isna(val):
        return []
    raw = str(val).upper().strip()
    # Solo errores de transcripción inequívocos (dos siglas pegadas o una letra repetida). Las siglas
    # ambiguas (DC, DCA, ACO, MLA, MNE, OCO, UTA) no se adivinan: cada caso va a correcciones_catalogo.csv
    # con su página (decisión del autor, 2026-12-03). «DC», que el Catálogo imprime en una entrada, es el
    # Distrito Capital = DF; su caso tiene corrección propia (C2142). Una sigla que no está aquí ni es
    # válida se descarta y la auditoría la marca.
    replacements = {
        "AMBO": "AM BO", "ARBA": "AR BA", "BABO": "BA BO",
        "CACO": "CA CO", "CADF": "CA DF", "FAGU": "FA GU",
        "LAME": "LA ME", "MEMI": "ME MI", "MIMO": "MI MO",
        "TATR": "TA TR",
        "APP": "AP", "BOO": "BO", "GGU": "GU", "DDA": "DA",
        "DED": "DE", "MOM": "MO",
    }
    tokens = re.split(r"[\s,;|/]+", raw)
    valid = []
    for t in tokens:
        tc = t.rstrip(".?").strip()
        if tc in replacements:
            SIGLAS_NORMALIZADAS[(tc, replacements[tc], str(val).strip())] += 1
            for sub in replacements[tc].split():
                if sub in ESTADOS_VALIDOS and sub not in valid:
                    valid.append(sub)
        elif tc in ESTADOS_VALIDOS:
            if tc not in valid:
                valid.append(tc)
    return sorted(valid)


def separar_estados_dudosos(val):
    """Devuelve (firmes, dudosos) de una celda de estados del Catálogo.

    El Nuevo Catálogo de la Flora Vascular de Venezuela marca con «?» los registros estatales dudosos (p. ej. «DA?»).
    clean_states_list() descarta ese signo, así que aquí se separan ANTES de limpiar:
    una sigla con «?» nunca se convierte en presencia firme. Si la misma sigla aparece
    también sin «?», prevalece la firme."""
    if pd.isna(val):
        return [], []
    tokens = [t for t in re.split(r"[\s,;|/]+", str(val).upper().strip()) if t]
    firmes = clean_states_list(" ".join(t for t in tokens if not t.endswith("?")))
    dudosos = [s for s in clean_states_list(" ".join(t for t in tokens if t.endswith("?")))
               if s not in firmes]
    return firmes, dudosos


def classify_functional_habit(hab_raw, fam_up=""):
    if pd.isna(hab_raw) or not str(hab_raw).strip():
        if fam_up == "ARECACEAE":
            return "Palma"
        return "No especificado"
    h = str(hab_raw).strip().rstrip(".").lower()
    if "epífit" in h or "epifit" in h or "hemiepífit" in h or "epiphyt" in h:
        return "Epífita / Hemiepífita"
    if "caulirrósula" in h or "caulirrosula" in h or "rósula" in h or "rosula" in h:
        return "Caulirrósula / Roseta Andina"
    if "liana" in h or "trepador" in h or "treadora" in h or "bejuco" in h or "climb" in h or "scrambl" in h:
        return "Liana / Trepadora"
    if "parásit" in h or "parasit" in h or "hemiparásit" in h or "saprófit" in h or "holoparasit" in h or "mycoheterotroph" in h:
        return "Parásita / Micoheterótrofa"
    if "palma" in h or fam_up == "ARECACEAE":
        return "Palma"
    if h.startswith("arbol") or h.startswith("árbol") or "tree" in h:
        return "Árbol"
    if "subshrub" in h or "sufrútice" in h or "sufrutice" in h or "súfrutice" in h or "subarbusto" in h:
        return "Sufrútice / Subarbusto"
    if h.startswith("arbusto") or h == "c" or "shrub" in h:
        return "Arbusto"
    if (
        "hierba" in h or "herb" in h or "acuática" in h or "rastrera" in h
        or "sisymbrium" in h or "perennial" in h or "annual" in h
        or "biennial" in h or "geophyte" in h or "hydrophyte" in h
        or "lithophyte" in h or "helophyte" in h or "succulent" in h or "bamboo" in h
    ):
        return "Hierba"
    return "No especificado"


def construir_trazabilidad_lr(acc_name, lr_entries):
    """Genera nota transparente si el Libro Rojo 2020 cruzó vía sinónimo, variante o fusión POWO."""
    seen = []
    seen_low = set()
    for nm, st in lr_entries:
        if nm and nm.lower() not in seen_low:
            seen_low.add(nm.lower())
            seen.append((nm, st))
    if not seen:
        return ""
    if len(seen) > 1:
        names_str = ", ".join(nm for nm, _ in seen)
        return f"Fusión POWO (evaluada en Libro Rojo 2020 como: {names_str})"
    nm, st = seen[0]
    if nm.lower() != acc_name.lower() or st != "Accepted":
        st_lbl = "Sinónimo" if st == "Synonym" else ("Variante ortográfica" if st == "Accepted" else st)
        return f"Evaluada en Libro Rojo 2020 como: {nm} ({st_lbl})"
    return ""


# ==========================================================================
# 1. CARGA DEL DICCIONARIO MAESTRO WCVP / POWO (100% PLANTAS VASCULARES)
# ==========================================================================
# Territorio venezolano en las áreas TDWG de la WCVP (VEN + VNA): ver scripts/territorio.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from territorio import AREAS_VENEZUELA, TECHO_ALTITUD_M, ZONA_CERCANA, nombre_area  # noqa: E402
from autores import COINCIDE, ORDEN, comparar, equivalentes_catalogo  # noqa: E402  (regla 8: homónimos)
import coordenadas_relleno  # noqa: E402  (centro del país o de un estado: no es un punto GPS)
import calidad_gbif  # noqa: E402  (regla única de calidad de GBIF: conflicto de estado, cultivo, incertidumbre, altitud)
import grupos_plantas  # noqa: E402  (grupo de cada familia: APG IV y PPG I)
import griis_venezuela  # noqa: E402  (GRIIS Venezuela: exóticas e invasoras, fuente aparte; regla 5)
import invasoras  # noqa: E402  (obras que citan plantas naturalizadas o invasoras; regla 5c)
import leer_gbif  # noqa: E402  (lectura única de la descarga de GBIF: TSV sin comillas)
from citas import nota_publica  # noqa: E402  (notas de curación tal como se publican)
import nombres_posteriores  # noqa: E402  (especies publicadas después de la copia de la WCVP)
import nombres_cuestionados  # noqa: E402  (nombres que el Catálogo excluye o da como dudosos)


class WCVPBackbone:
    def __init__(self, ruta_zip):
        self.ruta_zip = ruta_zip
        self.ven_ids = set()
        self.ven_native_ids = set()
        self.ven_introduced_ids = set()
        self.introducida_en = defaultdict(set)   # pid -> áreas venezolanas (VEN/VNA) donde WCVP la da introducida
        self.ven_endemic_ids = set()
        self.has_wcvp_dist_ids = set()
        self.sa_ids = set()
        self.sa_carib_native_ids = set()
        self.acc_by_id = {}
        self.cands_by_name = defaultdict(list)
        self.autores_pid = {}   # plant_name_id -> taxon_authors de los nombres indexados en cands_by_name
        self.names_by_genus = defaultdict(set)
        self.genera_by_family = defaultdict(set)
        self.ven_acc_species_ids = set()
        # pid -> nativa (cualquier marca) en la región neotropical: continente TDWG 8 (Sudamérica,
        # Centroamérica y Caribe) + región 79 (México), la misma definición de scripts/territorio.py
        self.nativa_neotropico_ids = set()
        # especies publicadas después de esta copia (nombres_posteriores.py): id interno -> fila del CSV
        self.posteriores = {}

    def cargar(self, nombres_objetivo_set, generos_objetivo_set, familias_objetivo_set):
        print(f"Cargando WCVP/POWO desde: {self.ruta_zip}")
        areas_nativas = defaultdict(set)      # pid -> áreas TDWG nativas (cualquier marca)
        nativas_dudosas = defaultdict(set)    # pid -> áreas nativas con location_doubtful
        posteriores = {f["nombre"].lower(): f for f in nombres_posteriores.leer()}

        with zipfile.ZipFile(self.ruta_zip, "r") as zf:
            with zf.open("wcvp_distribution.csv") as raw:
                reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", errors="ignore"), delimiter="|")
                for r in reader:
                    pid = r["plant_name_id"]
                    if not pid:
                        continue
                    area = (r.get("area_code_l3") or "").strip().upper()
                    cont = (r.get("continent") or "").strip().upper()
                    reg = (r.get("region") or "").strip().upper()
                    intro = (r.get("introduced") or "0").strip()
                    doubt = (r.get("location_doubtful") or "0").strip()

                    if area in AREAS_VENEZUELA:
                        self.ven_ids.add(pid)
                        if intro == "0" and doubt == "0":
                            self.ven_native_ids.add(pid)
                        elif intro == "1":
                            self.ven_introduced_ids.add(pid)
                            self.introducida_en[pid].add(area)
                    if cont == "SOUTHERN AMERICA":
                        self.sa_ids.add(pid)
                        if (
                            intro == "0"
                            and doubt == "0"
                            and reg in REGIONES_NEOTROPICALES_ADMITIDAS
                            and area not in AREAS_EXCLUIDAS_NEOTROPICO
                        ):
                            self.sa_carib_native_ids.add(pid)
                    if intro == "0":
                        areas_nativas[pid].add(area)
                        if (r.get("continent_code_l1") or "").strip() == "8" or (r.get("region_code_l2") or "").strip() == "79":
                            self.nativa_neotropico_ids.add(pid)
                        if doubt != "0":
                            nativas_dudosas[pid].add(area)
                        self.has_wcvp_dist_ids.add(pid)

            # Endémica según WCVP: área nativa no vacía, toda dentro de Venezuela (VEN/VNA) y sin
            # marca dudosa. La misma regla usan lista_roja_2020.py y notas_endemismo.py.
            self.ven_endemic_ids = {pid for pid in self.ven_native_ids
                                    if areas_nativas[pid] <= AREAS_VENEZUELA and not nativas_dudosas[pid]}

            with zf.open("wcvp_names.csv") as raw:
                reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", errors="ignore"), delimiter="|")
                for r in reader:
                    pid = r["plant_name_id"]
                    st = r["taxon_status"]
                    rk = r["taxon_rank"]
                    tn = r["taxon_name"].strip()
                    fam = r["family"].strip()
                    fam_u = fam.upper()
                    gen = r["genus"].strip()
                    gen_l = gen.lower()
                    acc_id = r["accepted_plant_name_id"].strip()

                    if st == "Accepted":
                        self.acc_by_id[pid] = {
                            "id": pid,
                            "name": tn,
                            "family": fam_u if fam_u else "SIN FAMILIA",
                            "genus": gen.capitalize() if gen else (tn.split()[0] if tn else ""),
                            "powo_id": r["powo_id"].strip(),
                            "rank": rk,
                            "parent_id": r["parent_plant_name_id"].strip(),
                            "lifeform": r["lifeform_description"].strip(),
                            "authors": r["taxon_authors"].strip(),
                            "geographic_area": (r.get("geographic_area") or "").strip(),
                        }
                        if pid in self.ven_native_ids and rk == "Species":
                            self.ven_acc_species_ids.add(pid)

                    nl = tn.lower()
                    n_nox = nl.replace("× ", "").replace("×", "").strip()
                    if posteriores.pop(nl, None):
                        print(f"  AVISO: la WCVP ya trae «{tn}» ({st}): manda ella; su fila de "
                              "nombres_posteriores_wcvp.csv sobra")

                    if rk == "Species":
                        if gen_l in generos_objetivo_set or fam_u in familias_objetivo_set:
                            self.names_by_genus[gen_l].add(n_nox)
                            if fam_u:
                                self.genera_by_family[fam_u].add(gen_l)

                    if nl in nombres_objetivo_set or n_nox in nombres_objetivo_set or (
                        rk == "Species" and (gen_l in generos_objetivo_set or fam_u in familias_objetivo_set)
                    ):
                        tup = (pid, st, rk, fam_u, acc_id, tn)
                        self.autores_pid[pid] = (r.get("taxon_authors") or "").strip()
                        self.cands_by_name[nl].append(tup)
                        if n_nox != nl:
                            self.cands_by_name[n_nox].append(tup)

        # Solo por nombre idéntico: no entran en names_by_genus, así que ningún otro nombre se les une por parecido
        for nl, f in posteriores.items():
            pid = nombres_posteriores.PREFIJO + f["ipni_id"]
            self.posteriores[pid] = f
            self.acc_by_id[pid] = {"id": pid, "name": f["nombre"], "family": f["familia"], "genus": f["nombre"].split()[0],
                                   "powo_id": f["ipni_id"], "rank": "Species", "parent_id": "", "lifeform": "",
                                   "authors": f["autor"], "geographic_area": ""}
            self.cands_by_name[nl].append((pid, "Accepted", "Species", f["familia"], pid, f["nombre"]))
            self.autores_pid[pid] = f["autor"]
        if self.posteriores:
            print(f"  Especies publicadas después de esta copia de la WCVP: {len(self.posteriores)}")

        print(
            f"  WCVP listo: {len(self.acc_by_id):,} nombres aceptados globales | "
            f"{len(self.ven_acc_species_ids):,} especies vasculares nativas en VEN | "
            f"{len(self.ven_endemic_ids):,} endémicas exclusivas de VEN | "
            f"{len(self.ven_introduced_ids):,} introducidas en VEN."
        )

    def _rollup_to_species(self, acc_id):
        acc = self.acc_by_id.get(acc_id)
        if not acc:
            return None, None
        steps = 0
        while acc and acc["rank"] != "Species" and acc.get("parent_id") and steps < 3:
            parent = self.acc_by_id.get(acc["parent_id"])
            if not parent:
                break
            acc = parent
            steps += 1
        return acc["id"], acc

    def _elegir_mejor_candidato(self, cands, fam_up):
        validity_tier = {
            "Accepted": 0,
            "Synonym": 0,
            "Artificial Hybrid": 1,
            "Illegitimate": 2,
            "Invalid": 2,
            "Misapplied": 2,
            "Orthographic": 2,
            "Unplaced": 3,
        }
        status_prio = {
            "Accepted": 0, "Synonym": 1, "Artificial Hybrid": 2,
            "Illegitimate": 3, "Invalid": 4, "Misapplied": 5,
            "Orthographic": 6, "Unplaced": 7
        }

        def score(c):
            pid, st, rk, f_u, acc_id, tn = c
            has_acc = 0 if (acc_id and acc_id in self.acc_by_id) else 1
            v_tier = validity_tier.get(st, 3)
            not_acc = 0 if st == "Accepted" else 1
            in_ven = 0 if (pid in self.ven_ids or acc_id in self.ven_ids) else 1
            fam_ok = 0 if (fam_up and f_u == fam_up) else 1
            in_sa = 0 if (pid in self.sa_ids or acc_id in self.sa_ids) else 1
            return (has_acc, v_tier, not_acc, in_ven, fam_ok, in_sa, status_prio.get(st, 9), 0 if rk == "Species" else 1)

        # Un nombre mal aplicado (Misapplied) nunca se usa para cruzar (regla taxonómica de CLAUDE.md):
        # se descarta como candidato. Si solo quedan nombres mal aplicados, se devuelve uno sin nombre
        # aceptado, de modo que la entrada queda sin unir y figura en la auditoría. Un caso que el autor
        # haya resuelto va en equivalencias_manuales.csv (p. ej. Pachira quinata → Pochota fendleri).
        validos = [c for c in cands if c[1] != "Misapplied"]
        if not validos:
            pid, st, rk, f_u, acc_id, tn = min(cands, key=score)
            return pid, st, rk, f_u, None, tn
        return min(validos, key=score)

    def _desempatar_por_autor(self, cands, autor, fam_up):
        """Regla 8: si los registros de este nombre llevan a varias especies aceptadas, el que
        tiene el autor de la fuente (clase COINCIDE de scripts/autores.py). None si no hay
        homonimia, si ningún autor coincide o si los que coinciden llevan a especies distintas.
        SIN_UBICAR si el autor identifica un registro que no lleva a ninguna especie aceptada (p. ej.
        ilegítimo que remite a un nombre «Unplaced»): como todo nombre sin ubicar, no se une."""
        destino = {}
        for c in cands:
            if c[1] == "Misapplied":
                continue
            sp = self._rollup_to_species(c[4])[0] if c[4] else None
            destino[c] = sp
        if len({d for d in destino.values() if d}) < 1 or len(set(destino.values())) < 2:
            return None
        clase = {c: comparar(autor, self.autores_pid.get(c[0], "")) for c in destino}
        mejor = min(clase.values(), key=ORDEN.get)
        if mejor not in COINCIDE:
            return None
        top = [c for c in destino if clase[c] == mejor]
        dest_top = {destino[c] for c in top}
        if dest_top == {None}:
            return SIN_UBICAR
        if len(dest_top) != 1:
            return None
        return self._elegir_mejor_candidato(top, fam_up)

    def resolver(self, binomio_limpio, fam_up="", overrides=None, allow_fuzzy=True, exact_names_set=None, autor=""):
        key = binomio_limpio.lower().strip()
        if not key:
            return {"matched": False, "acc_id": None, "acc": None, "wcvp_status": "Inválido", "match_method": "Vacío", "matched_name": ""}

        if overrides and key in overrides:
            target = overrides[key].lower().strip()
            cands = self.cands_by_name.get(target)
            if cands:
                pid, st, rk, f_u, acc_id, tn = self._elegir_mejor_candidato(cands, fam_up)
                acc_id, acc = self._rollup_to_species(acc_id) if acc_id else (None, None)
                return {
                    "matched": acc is not None,
                    "acc_id": acc_id if acc else None,
                    "acc": acc,
                    "wcvp_status": st,
                    "match_method": "Manual (PDF/Curado)",
                    "matched_name": tn,
                }

        if " " not in key:
            return {"matched": False, "acc_id": None, "acc": None, "wcvp_status": "Inválido", "match_method": "Sin epíteto", "matched_name": ""}

        cands = self.cands_by_name.get(key)
        if cands:
            elegido = self._elegir_mejor_candidato(cands, fam_up)
            metodo, desempate = "Exacto", None
            por_autor = self._desempatar_por_autor(cands, autor, fam_up) if autor else None
            if por_autor is SIN_UBICAR:
                sin_autor = self._rollup_to_species(elegido[4])[0] if elegido[4] else None
                sp_sin = self.acc_by_id.get(sin_autor) if sin_autor else None
                return {
                    "matched": False, "acc_id": None, "acc": None,
                    "wcvp_status": "Unplaced", "match_method": "Sin ubicar (desempate por autor)",
                    "matched_name": elegido[5],
                    "desempate": {
                        "autor_fuente": autor, "autor_wcvp_elegido": "", "estatus_wcvp_elegido": "sin ubicar",
                        "autor_wcvp_sin_desempate": self.autores_pid.get(elegido[0], ""),
                        "especie_sin_desempate": sp_sin["name"] if sp_sin else "",
                        "powo_sin_desempate": sp_sin["powo_id"] if sp_sin else "",
                    },
                }
            if por_autor is not None:
                sin_autor = self._rollup_to_species(elegido[4])[0] if elegido[4] else None
                con_autor = self._rollup_to_species(por_autor[4])[0]
                if con_autor != sin_autor:
                    sp_sin = self.acc_by_id.get(sin_autor) if sin_autor else None
                    desempate = {
                        "autor_fuente": autor,
                        "autor_wcvp_elegido": self.autores_pid.get(por_autor[0], ""),
                        "estatus_wcvp_elegido": por_autor[1],
                        "autor_wcvp_sin_desempate": self.autores_pid.get(elegido[0], ""),
                        "especie_sin_desempate": sp_sin["name"] if sp_sin else "",
                        "powo_sin_desempate": sp_sin["powo_id"] if sp_sin else "",
                    }
                    metodo = "Exacto (desempate por autor)"
                elegido = por_autor
            pid, st, rk, f_u, acc_id, tn = elegido
            acc_id, acc = self._rollup_to_species(acc_id) if acc_id else (None, None)
            if acc:
                return {
                    "matched": True,
                    "acc_id": acc_id,
                    "acc": acc,
                    "wcvp_status": st,
                    "match_method": metodo,
                    "matched_name": tn,
                    "desempate": desempate,
                }
            return {
                "matched": False,
                "acc_id": None,
                "acc": None,
                "wcvp_status": st,
                "match_method": "Unplaced",
                "matched_name": tn,
            }

        if not allow_fuzzy:
            return {
                "matched": False,
                "acc_id": None,
                "acc": None,
                "wcvp_status": "NO_MATCH",
                "match_method": "Sin coincidencia",
                "matched_name": "",
            }

        partes = key.split()
        gen, ep = partes[0], partes[1]
        pool = self.names_by_genus.get(gen, set())
        hit_name = None
        method = ""

        ep_clean = ep.replace("-", "")
        if ep_clean.startswith("x") and f"{gen} {ep_clean[1:]}" in pool:
            cand_nm = f"{gen} {ep_clean[1:]}"
            if es_variante_ortografica_segura(key, cand_nm, exact_names_set):
                hit_name = cand_nm
                method = "Ortográfico (híbrido)"

        if not hit_name:
            for suf in ("s", "i", "ii", "a", "e", "us", "um", "is", "ae"):
                cand_nm = f"{gen} {ep}{suf}"
                if cand_nm in pool and es_variante_ortografica_segura(key, cand_nm, exact_names_set):
                    hit_name = cand_nm
                    method = "Ortográfico (sufijo)"
                    break

        if not hit_name and pool:
            close = difflib.get_close_matches(key, sorted(pool), n=5, cutoff=0.88)   # orden fijo (auditoría G1)
            if close:
                best_close = None
                best_rank = (9, 9, 9)
                for cl in close:
                    if not es_variante_ortografica_segura(key, cl, exact_names_set):
                        continue
                    cs = self.cands_by_name.get(cl, [])
                    if not cs:
                        continue
                    pid, st, rk, f_u, acc_id, tn = self._elegir_mejor_candidato(cs, fam_up)
                    if acc_id and acc_id in self.acc_by_id:
                        r_sc = (
                            0 if (pid in self.ven_ids or acc_id in self.ven_ids) else 1,
                            0 if (pid in self.sa_ids or acc_id in self.sa_ids) else 1,
                            levenshtein_dist(key, cl),
                        )
                        if r_sc < best_rank:
                            best_rank = r_sc
                            best_close = cl
                if best_close:
                    hit_name = best_close
                    method = "Ortográfico (similitud)"

        if not hit_name and fam_up and fam_up in self.genera_by_family:
            gen_pool = sorted(self.genera_by_family[fam_up])   # orden fijo (auditoría G1)
            close_gens = difflib.get_close_matches(gen, gen_pool, n=3, cutoff=0.85)
            for cg in close_gens:
                cand_nm = f"{cg} {ep}"
                if cand_nm in self.names_by_genus.get(cg, set()) and es_variante_ortografica_segura(key, cand_nm, exact_names_set):
                    hit_name = cand_nm
                    method = "Ortográfico (género)"
                    break

        if hit_name and hit_name in self.cands_by_name:
            pid, st, rk, f_u, acc_id, tn = self._elegir_mejor_candidato(self.cands_by_name[hit_name], fam_up)
            acc_id, acc = self._rollup_to_species(acc_id) if acc_id else (None, None)
            if acc:
                return {
                    "matched": True,
                    "acc_id": acc_id,
                    "acc": acc,
                    "wcvp_status": st,
                    "match_method": method,
                    "matched_name": tn,
                }

        return {
            "matched": False,
            "acc_id": None,
            "acc": None,
            "wcvp_status": "NO_MATCH",
            "match_method": "Sin coincidencia",
            "matched_name": "",
        }


# ==========================================================================
# 2. CARGA DE IUCN RED LIST
# ==========================================================================
def leer_cita_iucn(eml_txt):
    """Versión, año, DOI y fecha de descarga de la Lista Roja, leídos de la cita que
    el propio conjunto declara en eml.xml (copia de la UICN en GBIF), p. ej.:
    «IUCN (2026). The IUCN Red List of Threatened Species. Version 2026-1.
    https://www.iucnredlist.org. Downloaded on 2026-07-28. https://doi.org/10.15468/0qnb58».
    La web cita la Lista Roja con estos valores (config.js → REFS.iucn), nunca con
    una versión escrita a mano. Si la cita no trae versión o año, se detiene: no se
    publica una cita que no corresponda a los datos cargados."""
    m = re.search(r"<citation[^>]*>(.*?)</citation>", eml_txt, re.S)
    cita = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
    anio = re.search(r"IUCN \((\d{4})\)", cita)
    version = re.search(r"Version (\d{4}-\d+)", cita)
    descarga = re.search(r"Downloaded on (\d{4}-\d{2}-\d{2})", cita)
    doi = re.search(r"https?://doi\.org/(10\.\S+?)\.?(?:\s|$)", cita)
    if not (anio and version):
        raise ValueError(
            "eml.xml de la Lista Roja de la UICN sin año o versión en su cita "
            f"(<citation>: {cita!r}). Revisa la descarga antes de publicar."
        )
    return {
        "anio": anio.group(1),
        "version": version.group(1),
        "descarga": descarga.group(1) if descarga else "",
        "doi": doi.group(1) if doi else "",
        "cita_fuente": cita,
    }


def elegir_evaluacion_iucn(aceptado, nombres, lookup):
    """(evaluación que se publica, [[nombre, categoría, enlace]] de las demás con otra categoría).
    Si la UICN evaluó la especie con su nombre aceptado, manda esa evaluación; la de un sinónimo es de un
    concepto más estrecho y la ficha la cita aparte. Sin ella, la de mayor amenaza entre los sinónimos."""
    evs = {}
    for n in nombres:
        e = lookup.get(n)
        if e:
            evs.setdefault(e["u"], e)
    if not evs:
        return None, []
    propia = lookup.get(aceptado.lower())
    mejor = (propia if propia and propia["t"] == "Aceptado"
             else min(evs.values(), key=lambda e: PRIORIDAD_IUCN.get(e["c"], 99)))
    return mejor, [[e["n"], e["c"], e["u"]] for u, e in sorted(evs.items()) if u != mejor["u"] and e["c"] != mejor["c"]]


def cargar_lookup_iucn(ruta_zip):
    """Devuelve (lookup, fecha de descarga, cita de la versión cargada)."""
    if not ruta_zip or not os.path.exists(ruta_zip):
        return {}, "No disponible", {}

    taxon_cols = [
        "taxonID", "scientificName", "kingdom", "phylum", "class", "order",
        "family", "genus", "specificEpithet", "scientificNameAuthorship",
        "taxonRank", "infraspecificEpithet", "taxonomicStatus",
        "acceptedNameUsageID", "bibliographicCitation", "references"
    ]
    dist_cols = [
        "taxonID", "countryCode", "locality", "source",
        "establishmentMeans", "threatStatus", "occurrenceStatus"
    ]
    vern_cols = ["taxonID", "language", "vernacularName", "isPreferredName"]

    with zipfile.ZipFile(ruta_zip, "r") as zf:
        if "eml.xml" not in zf.namelist():
            raise ValueError(f"{ruta_zip} no trae eml.xml: no se puede saber qué versión de la Lista Roja es.")
        eml_txt = zf.read("eml.xml").decode("utf-8", errors="ignore")
        cita_iucn = leer_cita_iucn(eml_txt)
        m = re.search(r"<pubDate>\s*([0-9\-]+)\s*</pubDate>", eml_txt)
        fecha_pub = cita_iucn["descarga"] or (m.group(1).strip() if m else "")

        df_tax = pd.read_csv(zf.open("taxon.txt"), sep="\t", header=None, names=taxon_cols, low_memory=False)
        df_dist = pd.read_csv(zf.open("distribution.txt"), sep="\t", header=None, names=dist_cols, low_memory=False)
        df_vern = pd.read_csv(zf.open("vernacularname.txt"), sep="\t", header=None, names=vern_cols, low_memory=False)

    df_pl = df_tax[df_tax["kingdom"].astype(str).str.upper() == "PLANTAE"].copy()
    df_pl["taxonID_str"] = df_pl["taxonID"].astype(str)
    df_pl["accepted_str"] = df_pl["acceptedNameUsageID"].astype(str)
    df_dist["taxonID_str"] = df_dist["taxonID"].astype(str)
    df_vern["taxonID_str"] = df_vern["taxonID"].astype(str)

    df_dist["IUCN_Codigo"] = df_dist["threatStatus"].astype(str).str.strip().str.lower().map(MAPA_CATEGORIAS_IUCN)
    df_dist = df_dist[df_dist["IUCN_Codigo"].notna()].copy()
    df_dist["_prio"] = df_dist["IUCN_Codigo"].map(PRIORIDAD_IUCN).fillna(99)
    df_dist_unico = df_dist.sort_values("_prio").drop_duplicates("taxonID_str", keep="first")[
        ["taxonID_str", "IUCN_Codigo"]
    ]

    df_pl_sp = df_pl[(df_pl["taxonomicStatus"] == "accepted") & (df_pl["taxonRank"] == "species")].copy()
    df_pl_sp = df_pl_sp.merge(df_dist_unico, on="taxonID_str", how="inner")
    df_pl_sp["clave_cruce"] = (
        df_pl_sp["genus"].astype(str).str.strip() + " " + df_pl_sp["specificEpithet"].astype(str).str.strip()
    ).str.lower()

    sp_ids = set(df_pl_sp["taxonID_str"])
    df_vern_es = df_vern[(df_vern["taxonID_str"].isin(sp_ids)) & (df_vern["language"] == "spa")].copy()
    df_vern_es = df_vern_es.sort_values("isPreferredName", ascending=False)
    vern_es = (
        df_vern_es.groupby("taxonID_str")["vernacularName"]
        .apply(lambda s: "; ".join(dict.fromkeys(s.dropna().astype(str))))
        .rename("vern_es")
    )
    df_pl_sp = df_pl_sp.merge(vern_es, left_on="taxonID_str", right_index=True, how="left")

    df_pl_syn = df_pl[(df_pl["taxonomicStatus"] == "synonym") & (df_pl["accepted_str"].isin(sp_ids))].copy()
    df_pl_syn = df_pl_syn[~df_pl_syn["scientificName"].astype(str).str.contains(INFRA_RE, na=False)].copy()
    df_pl_syn["clave_cruce"] = df_pl_syn["scientificName"].apply(lambda x: extraer_binomio_limpio(x).lower())

    cols_eval = ["taxonID_str", "scientificName", "IUCN_Codigo", "vern_es", "references"]
    acc_part = df_pl_sp[["clave_cruce"] + cols_eval].copy()
    acc_part["tipo"] = "Aceptado"
    acc_part["_prio"] = 0

    syn_part = (
        df_pl_syn[["clave_cruce", "accepted_str"]]
        .merge(df_pl_sp[cols_eval], left_on="accepted_str", right_on="taxonID_str", how="inner")
        .drop(columns=["accepted_str"])
    )
    syn_part["tipo"] = "Sinónimo"
    syn_part["_prio"] = 1

    comb = (
        pd.concat([acc_part, syn_part], ignore_index=True)
        .sort_values(["clave_cruce", "_prio"])
        .drop_duplicates(subset=["clave_cruce"], keep="first")
    )

    lookup = {}
    for row in comb.itertuples(index=False):
        url_raw = "" if pd.isna(row.references) else str(row.references).strip()
        short_path = url_raw.replace("https://www.iucnredlist.org/species/", "")
        lookup[row.clave_cruce] = {
            "c": row.IUCN_Codigo,
            "n": "" if pd.isna(row.scientificName) else str(row.scientificName).strip(),
            "t": row.tipo,
            "u": short_path,
            "v": "" if pd.isna(row.vern_es) else str(row.vern_es).strip(),
        }
    return lookup, fecha_pub, cita_iucn


def cargar_overrides_manuales():
    os.makedirs(CARPETA_CURACION, exist_ok=True)
    base_verificadas = {
        "imeria nemorabilis": "Imeria memorabilis",
        "coespeletia marcana": "Coespeletia marcanoana",
        "ficus cuatrecasana": "Ficus cuatrecasasiana",
        "cybianthus glabrus": "Cybianthus glaber",
        "barbosella shista": "Barbosella schista",
        "telipogon antioquiensis": "Telipogon antioquianus",
    }
    if not os.path.exists(ARCHIVO_OVERRIDES):
        with open(ARCHIVO_OVERRIDES, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["nombre_original", "nombre_aceptado_powo", "nota"])
        return dict(base_verificadas)

    overrides = dict(base_verificadas)
    df_ov = pd.read_csv(ARCHIVO_OVERRIDES)
    for r in df_ov.itertuples(index=False):
        orig = str(getattr(r, "nombre_original", "") or "").strip().lower()
        dest = str(getattr(r, "nombre_aceptado_powo", "") or "").strip()
        if orig and dest and dest.lower() != "nan":
            overrides[orig] = dest
    return overrides


# ==========================================================================
# 3. ADAPTADORES DE FUENTES DE DATOS (MODULAR)
# ==========================================================================
# Informe de la última lectura del Excel: una fila por corrección, con su resultado.
INFORME_CORRECCIONES_CATALOGO = []
ACCIONES_CORRECCION = ("corregir", "renombrar", "excluir", "familia", "altitud")   # «familia»: solo familia_corregida; «altitud»: solo la altitud, sin tocar los estados


def _celda_texto(v):
    return "" if pd.isna(v) else re.sub(r"\s+", " ", str(v).replace("\xa0", " ")).strip()


def cargar_correcciones_catalogo():
    """Lee data-curacion/correcciones_catalogo.csv (si existe) y valida su contenido.

    Columnas usadas: id, accion (corregir|renombrar|excluir|familia|altitud), aplicar (si|no), fila_excel,
    especie_excel, estados_excel_actual, estados_corregidos, estados_dudosos,
    alt_min_corregida, alt_max_corregida ("vacio" = el Catálogo no da altitud),
    endemica_corregida (0 | 1 | vacío = sin cambio; «Endémica» según el Catálogo),
    familia_corregida (familia del Catálogo cuando el Excel la transcribió mal; se aplica antes del
    cruce con WCVP porque la familia desempata homónimos y acota la búsqueda de erratas),
    nombre_corregido, pagina_catalogo. Un error de formato detiene el proceso.
    """
    if not os.path.exists(ARCHIVO_CORRECCIONES_CATALOGO):
        return []
    with open(ARCHIVO_CORRECCIONES_CATALOGO, encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    for c in filas:
        cid = c.get("id") or "?"
        accion = (c.get("accion") or "").strip().lower()
        if accion not in ACCIONES_CORRECCION:
            raise ValueError(f"[Correcciones] {cid}: acción desconocida «{accion}»")
        for campo in ("estados_corregidos", "estados_dudosos"):
            malos = [s for s in (c.get(campo) or "").split() if s not in ESTADOS_VALIDOS]
            if malos:
                raise ValueError(f"[Correcciones] {cid}: siglas no válidas en {campo}: {malos}")
        for campo in ("alt_min_corregida", "alt_max_corregida"):
            v = (c.get(campo) or "").strip().lower()
            if v and v != "vacio" and not v.isdigit():
                raise ValueError(f"[Correcciones] {cid}: {campo} debe ser un entero o «vacio»")
        if (c.get("endemica_corregida") or "").strip() not in ("", "0", "1"):
            raise ValueError(f"[Correcciones] {cid}: endemica_corregida debe ser 0, 1 o vacío")
        if accion == "familia" and not (c.get("familia_corregida") or "").strip():
            raise ValueError(f"[Correcciones] {cid}: «familia» exige familia_corregida")
        if accion == "altitud" and not ((c.get("alt_min_corregida") or "").strip() and (c.get("alt_max_corregida") or "").strip()):
            raise ValueError(f"[Correcciones] {cid}: «altitud» exige alt_min_corregida y alt_max_corregida")
        if accion == "renombrar" and not (c.get("nombre_corregido") or "").strip():
            raise ValueError(f"[Correcciones] {cid}: «renombrar» exige nombre_corregido")
    return filas


def _emparejar_correcciones(df, correcciones):
    """Asigna cada corrección a UNA fila del Excel por nombre + estados actuales
    (guardas contra un Excel ya editado); el nº de fila solo desempata duplicados.
    Devuelve {índice_df: corrección} y rellena INFORME_CORRECCIONES_CATALOGO."""
    INFORME_CORRECCIONES_CATALOGO.clear()
    nombres = df["Especie"].map(_celda_texto)
    estados = df["Estados"].map(lambda v: " ".join(str(v).split()) if pd.notna(v) else "")
    por_indice = {}
    for c in correcciones:
        esperado = " ".join((c.get("estados_excel_actual") or "").split())
        cand = list(df.index[(nombres == (c.get("especie_excel") or "").strip()) & (estados == esperado)])
        fila = int(c["fila_excel"]) if str(c.get("fila_excel") or "").strip().isdigit() else None
        if len(cand) > 1 and fila is not None:
            cand = [i for i in cand if i + 2 == fila]
        aplicar = (c.get("aplicar") or "").strip().lower() in ("si", "sí")
        if len(cand) != 1:
            resultado = "sin_coincidencia" if not cand else "ambigua"
        elif not aplicar:
            resultado = "pendiente (aplicar=no)"
        elif cand[0] in por_indice:
            resultado = f"conflicto con {por_indice[cand[0]].get('id')}"
        else:
            resultado = "aplicada"
            por_indice[cand[0]] = c
        INFORME_CORRECCIONES_CATALOGO.append({
            "id": c.get("id", ""), "accion": c.get("accion", ""), "resultado": resultado,
            "fila_excel": (cand[0] + 2) if len(cand) == 1 else (fila or ""),
            "especie_excel": c.get("especie_excel", ""), "pagina_catalogo": c.get("pagina_catalogo", ""),
        })
    return por_indice


def _aplicar_correccion(rec, c):
    """Aplica una corrección a un registro ya construido. Devuelve False si la fila se excluye."""
    accion = c["accion"].strip().lower()
    rec["correccion_catalogo"] = c.get("id", "")
    if accion == "excluir":
        return False
    if accion == "renombrar":
        nuevo = c["nombre_corregido"].strip()
        rec["nombre_original"] = nuevo
        rec["nombre_crudo"] = nuevo
    if (c.get("estados_corregidos") or "").strip() or accion == "corregir":
        rec["estados"] = clean_states_list(c.get("estados_corregidos") or "")
        rec["estados_dudosos"] = clean_states_list(c.get("estados_dudosos") or "")
    for campo, destino in (("alt_min_corregida", "alt_min"), ("alt_max_corregida", "alt_max")):
        v = (c.get(campo) or "").strip().lower()
        if v == "vacio":
            rec[destino] = None
        elif v:
            rec[destino] = int(v)
    v = (c.get("endemica_corregida") or "").strip()
    if v in ("0", "1"):
        rec["end_cat"] = int(v)
    return True


# TECHO_ALTITUD_M: techo único de Venezuela (Pico Bolívar ≈ 4.978 m), de territorio.py


def _validar_fila_excel(rec, row, corr, fila):
    """Valores imposibles que quedan tras aplicar la corrección revisada de la fila (si la hay).
    Devuelve una lista de textos; vacía si la fila es válida."""
    out = []
    c = corr or {}
    end = pd.to_numeric(row.get("Endemica"), errors="coerce")
    if pd.notna(end) and end not in (0, 1) and (c.get("endemica_corregida") or "").strip() not in ("0", "1"):
        out.append(f"fila {fila}: Endemica = {row.get('Endemica')}")
    tiene_alt_corr = bool((c.get("alt_min_corregida") or "").strip() or (c.get("alt_max_corregida") or "").strip())
    for col in ("Altitud min", "Altitud max"):
        v = row.get(col)
        if pd.notna(v) and str(v).strip() and pd.isna(pd.to_numeric(v, errors="coerce")) and not tiene_alt_corr:
            out.append(f"fila {fila}: {col} = «{v}» (texto)")
    a, b = rec.get("alt_min"), rec.get("alt_max")
    for nombre, v in (("mínima", a), ("máxima", b)):
        if v is not None and not (0 <= v <= TECHO_ALTITUD_M):
            out.append(f"fila {fila}: altitud {nombre} {v} m fuera de 0–{TECHO_ALTITUD_M} m")
    if a is not None and b is not None and a > b:
        out.append(f"fila {fila}: altitud mínima {a} > máxima {b}")
    return out


def _cols_correccion(rec):
    """Columnas de trazabilidad de la corrección para auditoria_taxonomia.csv."""
    return {"estados_dudosos": " ".join(rec.get("estados_dudosos") or []),
            # Estados de ejemplares cultivados de GBIF (procesar_gbif.py): evidencia «Cultivada (herbario)»,
            # aparte; nunca entran en los estados de la especie ni en su altitud.
            "estados_cultivados": " ".join(rec.get("estados_cultivados") or []),
            "correccion_catalogo": rec.get("correccion_catalogo", "")}


# Altitudes del Excel sin fuente que no se usan (filas «fuera del Catálogo»): [(nombre, mín, máx)]
ALTITUD_SIN_FUENTE_EXCEL = []


def leer_fuente_excel_principal(ruta_excel):
    """
    Separa el Excel en:
      - registros_catalogo: especies presentes en Nuevo Catálogo (2008), con su
        evaluación del Libro Rojo (2020) adjunta si aplica.
      - registros_solo_lr: filas marcadas como PLANTA FUERA DEL CATALOGO == 1
        (evaluaciones del Libro Rojo 2020 que solo se aplican en Fase 4 si la
        especie ya existe en WCVP-VEN, GBIF o Nuevo Catálogo).
    Aplica data-curacion/correcciones_catalogo.csv (filas revisadas contra el PDF).
    Los estados que el Catálogo marca con «?» quedan en rec["estados_dudosos"] y NO
    en rec["estados"].
    """
    df = pd.read_excel(ruta_excel, sheet_name="Hoja1")
    if "Genero " not in df.columns and "Genero" in df.columns:
        df["Genero "] = df["Genero"]
    # Se empareja ANTES de las limpiezas de abajo, sobre los valores tal como están en el Excel
    correcciones_por_indice = _emparejar_correcciones(df, cargar_correcciones_catalogo())

    # Sin parches silenciosos: los valores imposibles del Excel (Endemica distinta de 0/1, texto en
    # una altitud, altitud fuera de 0–5.000 m, mínimo > máximo) deben llevar una corrección revisada
    # en correcciones_catalogo.csv; si no, _validar_fila_excel detiene el pipeline.
    bloque = df["Unnamed: 9"].ffill().fillna("DICOTILEDÓNEAS").astype(str) if "Unnamed: 9" in df.columns else pd.Series(["DICOTILEDÓNEAS"] * len(df))
    clados_raw = np.where(bloque.str.contains("MONOCOT", case=False, na=False), 1, 0)
    es_no_nativa_bloque = bloque.str.contains("NO NATIV", case=False, na=False).to_numpy()

    alt_min_c = pd.to_numeric(df["Altitud min"], errors="coerce").to_numpy(dtype=float)
    alt_max_c = pd.to_numeric(df["Altitud max"], errors="coerce").to_numpy(dtype=float)
    problemas_excel = []

    cats_lr_orden = ["EX", "ER", "CR", "EN", "VU", "NT"]
    registros_catalogo = []
    registros_solo_lr = []

    for i in range(len(df)):
        row = df.iloc[i]
        fam = str(row["Familia"]).strip().upper() if pd.notna(row["Familia"]) else "SIN FAMILIA"
        corr = correcciones_por_indice.get(df.index[i])
        if corr is not None and (corr.get("familia_corregida") or "").strip():
            fam = corr["familia_corregida"].strip().upper()   # antes del hábito, el clado y el cruce
        binom = extraer_binomio_limpio(row["Especie"], row["Genero "])
        fuera_cat = pd.to_numeric(row.get("PLANTA FUERA DEL CATALOGO", 0), errors="coerce") == 1.0
        end_cat = 1 if pd.to_numeric(row.get("Endemica", 0), errors="coerce") == 1.0 else 0
        # «Endemica LR» del Excel solo indica que la fila es del Libro Rojo (tiene_lr). El
        # endemismo del Libro Rojo NO se toma de aquí: sale del «*» de la lista publicada
        # (scripts/lista_roja_2020.py, regla 7), que es la fuente principal.
        end_lr_excel = 1 if pd.to_numeric(row.get("Endemica LR", 0), errors="coerce") == 1.0 else 0
        end_lr = 0

        lr_activas = []
        for c in cats_lr_orden:
            if c in row and pd.notna(row[c]):
                try:
                    if float(row[c]) == 1.0:
                        lr_activas.append(c)
                except ValueError:
                    pass
        lr_code = lr_activas[0] if lr_activas else "NE"
        lr_extra = lr_activas[1:] if len(lr_activas) > 1 else []
        tiene_lr = bool(fuera_cat or end_lr_excel == 1 or lr_code != "NE")
        estados_firmes, estados_dudosos = separar_estados_dudosos(row.get("Estados", ""))

        rec = {
            "fuentes": [] if fuera_cat else ["Nuevo Catálogo (2008)"],
            "tiene_lr": tiene_lr,
            "solo_lr": bool(fuera_cat),
            "es_gbif": False,
            "n_registros": 1,
            "estatus_origen": "Cultivada" if es_no_nativa_bloque[i] else "",
            "nombre_original": binom,
            "nombre_crudo": "" if pd.isna(row["Especie"]) else str(row["Especie"]).replace("\n", " ").strip(),
            "familia_original": fam,
            "habito": classify_functional_habit(row.get("Forma de vida", ""), fam),
            "habito_impreso": "" if pd.isna(row.get("Forma de vida", "")) else str(row.get("Forma de vida", "")).strip(),
            "end_cat": end_cat,
            "end_lr": end_lr,
            "lr_code": lr_code,
            "lr_extra": lr_extra,
            "alt_min": None if np.isnan(alt_min_c[i]) else int(alt_min_c[i]),
            "alt_max": None if np.isnan(alt_max_c[i]) else int(alt_max_c[i]),
            "estados": estados_firmes,
            "nota": "" if ("Unnamed: 17" not in df.columns or pd.isna(row["Unnamed: 17"])) else str(row["Unnamed: 17"]).strip(),
            "clado_id": grupos_plantas.grupo_id(fam, int(clados_raw[i])),
            "estados_dudosos": estados_dudosos,
            "correccion_catalogo": "",
        }
        if corr is not None and not _aplicar_correccion(rec, corr):
            continue  # fila excluida por una corrección revisada
        # Una sola cota en el Excel = altitud ÚNICA del Catálogo («700 m» transcrito solo en una
        # columna): [X, X], el mismo criterio que catAlt en build_explorador_data.py; nunca «hasta X».
        if rec["alt_min"] is None and rec["alt_max"] is not None:
            rec["alt_min"] = rec["alt_max"]
        elif rec["alt_max"] is None and rec["alt_min"] is not None:
            rec["alt_max"] = rec["alt_min"]
        problemas_excel += _validar_fila_excel(rec, row, corr, df.index[i] + 2)

        if fuera_cat:
            # Fila «fuera del Catálogo» (capa del Libro Rojo 2020): el Excel no dice de dónde sale su altitud
            # y el Libro Rojo no la da; sin fuente, no se usa (decisión del autor, 2026-12-12: Mikania
            # johnstonii 0–1.000 m y Oxycarpha suaedifolia 0–100 m, las dos únicas con altitud).
            if rec["alt_min"] is not None or rec["alt_max"] is not None:
                ALTITUD_SIN_FUENTE_EXCEL.append((rec["nombre_original"], rec["alt_min"], rec["alt_max"]))
            rec["alt_min"] = rec["alt_max"] = None
            registros_solo_lr.append(rec)
        else:
            registros_catalogo.append(rec)

    if problemas_excel:
        raise ValueError(
            "[Excel base] valores imposibles sin corrección revisada en data-curacion/correcciones_catalogo.csv "
            f"({len(problemas_excel)}): " + "; ".join(problemas_excel[:25]))
    return registros_catalogo, registros_solo_lr


ESCANEO_CATALOGO_CSV = os.path.join(CARPETA_CURACION, "catalogo_2008_escaneo.csv")


HABITO_PTERIDO = re.compile(r"^(?:Hierba|Ep[ií]fita|Hemiep[ií]fita|Terrestre|Sax[ií]cola|Rup[ií]cola|Trepadora|"
                            r"Subtrepadora|Acu[aá]tica|Lit[oó]fita|Helecho|[ÁA]rbol|Arbusto|Liana)")


def _habito_impreso(texto):
    """Frase de hábito de una entrada del Catálogo («Hierba terrestre», «Epífita o saxícola»,
    «Helecho arborescente»): la primera frase que empieza por una palabra de hábito. Lo que
    classify_functional_habit no reconoce («Terrestre», «Helecho arborescente») queda «No especificado»."""
    return next((f for f in texto.split(". ") if HABITO_PTERIDO.match(f)), "")


# entradas aceptadas del libro que el Excel base omitió (leídas del PDF)
OMITIDAS_EXCEL_CSV = os.path.join(CARPETA_CURACION, "catalogo_2008_omitidas_excel.csv")
REUBICADOS_ESCANEO_CSV = os.path.join(CARPETA_CURACION, "catalogo_2008_escaneo_reubicados.csv")


def _filas_escaneo():
    """Entradas completas de data-curacion/catalogo_2008_escaneo.csv (sin los encabezados de especies con
    variedades) y los híbridos escritos como fórmula, que se dejan fuera."""
    filas, formulas = [], []
    for ruta in (ESCANEO_CATALOGO_CSV, OMITIDAS_EXCEL_CSV):
        if not os.path.exists(ruta):
            continue
        with open(ruta, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(line for line in f if not line.startswith("#")):
                if r["completa"] != "1":
                    continue
                if "×" in r["nombre"].split()[2:3]:
                    formulas.append(r["nombre"])
                    continue
                filas.append(r)
    return filas, formulas


def _es_infraespecifico(nombre):
    return bool(re.search(r"\s(var|subsp)\.\s", nombre))


def nombres_infra_escaneo():
    """Variedades y subespecies impresas en el escaneo, para indexarlas en la WCVP antes del cruce."""
    return {r["nombre"] for r in _filas_escaneo()[0] if _es_infraespecifico(r["nombre"])}


def calcular_reubicados_escaneo(backbone, overrides):
    """Variedades y subespecies del escaneo que la WCVP (nombre exacto, sin parecidos) lleva a una especie
    aceptada distinta de la de su binomio (p. ej. «Lindsaea lancea var. remota» = Lindsaea pusilla).
    POWO manda: esa entrada se une a esa especie, no a la del binomio. Escribe la auditoría
    data-curacion/catalogo_2008_escaneo_reubicados.csv, que lee leer_catalogo_escaneo (también desde
    build_explorador_data.py → catalog_altitude, para que la altitud siga la misma regla)."""
    filas_out = []
    for r in _filas_escaneo()[0]:
        nombre = r["nombre"]
        if not _es_infraespecifico(nombre):
            continue
        res_i = backbone.resolver(nombre, r["familia"], overrides=overrides, allow_fuzzy=False)
        if not (res_i["matched"] and res_i["acc"]):
            continue
        binom = extraer_binomio_limpio(nombre)
        res_b = backbone.resolver(binom, r["familia"], overrides=overrides, allow_fuzzy=False)
        if res_b["matched"] and res_b["acc_id"] == res_i["acc_id"]:
            continue
        filas_out.append([nombre, r["pagina"], r["familia"], binom,
                          res_b["acc"]["name"] if res_b["matched"] and res_b["acc"] else "",
                          res_i["wcvp_status"], res_i["acc"]["name"], res_i["acc"]["powo_id"]])
    with open(REUBICADOS_ESCANEO_CSV, "w", encoding="utf-8", newline="") as f:
        f.write("# Variedades y subespecies del Nuevo Catálogo (Hokche et al. 2008; pteridófitos, licófitos y "
                "gimnospermas, transcripción del escaneo) que la WCVP, por su nombre exacto, lleva a una especie "
                "aceptada distinta de la de su binomio. Sus estados y su altitud se asignan a esa especie, con nota "
                "en la ficha (POWO manda). Generado por scripts/build_web_data.py (calcular_reubicados_escaneo).\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["nombre_catalogo", "pagina", "familia_catalogo", "binomio", "especie_del_binomio",
                    "estatus_wcvp", "especie_wcvp", "powo_id"])
        w.writerows(sorted(filas_out))
    print(f"  Catálogo, escaneo: {len(filas_out)} variedades o subespecies que la WCVP une a otra especie "
          f"({os.path.basename(REUBICADOS_ESCANEO_CSV)})")
    return {r[0]: (r[6], r[1]) for r in filas_out}


def _leer_reubicados_escaneo():
    if not os.path.exists(REUBICADOS_ESCANEO_CSV):
        return {}
    with open(REUBICADOS_ESCANEO_CSV, encoding="utf-8", newline="") as f:
        return {r["nombre_catalogo"]: (r["especie_wcvp"], r["pagina"])
                for r in csv.DictReader(line for line in f if not line.startswith("#"))}


def leer_catalogo_escaneo(reubicados=None):
    """Pteridófitos y licófitos (pp. 113–176) y gimnospermas (pp. 179–182) del Nuevo Catálogo, que el
    Excel base no incluye: data-curacion/catalogo_2008_escaneo.csv, leído de la transcripción del escaneo
    del libro con scripts/leer_catalogo_escaneo.py. Un registro por binomio, con la misma forma que los del
    Excel (fuente «Nuevo Catálogo (2008)»), a partir de sus entradas completas (no los encabezados de
    especies con variedades):
      - estados: unión de las siglas firmes; dudosos («?»): las que ninguna entrada da como firmes;
      - altitud: envolvente de las entradas con rango; una sola cota = [X, X]; «< X m» no da altitud
        (solo máximo: el mínimo no se inventa);
      - endémica solo si todas sus entradas completas lo son (una variedad endémica no hace endémica a
        la especie, como el «*» del Libro Rojo); «Endémica?» no cuenta (endemica_dudosa);
      - clado según el grupo de la transcripción (pteridófitos 2, gimnospermas 3; Taxodiaceae del libro
        no está en grupos_familias.csv porque POWO pone Taxodium en Cupressaceae);
      - un híbrido escrito como fórmula («Marsilea deflexa × polycarpa») no es un nombre de la WCVP y no
        se une a ninguno de sus progenitores: queda fuera, con aviso;
      - una variedad o subespecie que la WCVP lleva a otra especie (`reubicados`, o si es None
        data-curacion/catalogo_2008_escaneo_reubicados.csv; ver calcular_reubicados_escaneo) es un
        registro aparte, con su nombre completo (el cruce la lleva a esa especie) y una nota.
    El estatus impreso va por catalogo_2008_estatus.csv (leer_estatus_catalogo), como el del resto del libro."""
    if reubicados is None:
        reubicados = _leer_reubicados_escaneo()
    filas_todas, formulas = _filas_escaneo()
    por_clave = {}
    for r in filas_todas:
        clave = r["nombre"] if r["nombre"] in reubicados else extraer_binomio_limpio(r["nombre"])
        por_clave.setdefault(clave, []).append(r)
    recs = []
    for clave, filas in por_clave.items():
        firmes = sorted({s for r in filas for s in r["estados"].split()})
        dudosos = sorted({s for r in filas for s in r["dudosos"].split()} - set(firmes))
        alts = [(int(r["alt_min"]), int(r["alt_max"])) for r in filas if r["alt_min"] and r["alt_max"]]
        fam = filas[0]["familia"]
        clase = {r["clase_estatus"] for r in filas}
        nota = ""
        if clave in reubicados:
            destino, pag = reubicados[clave]
            nota = (f"Nuevo Catálogo de la Flora Vascular de Venezuela (Hokche et al. 2008), p. {pag}: «{clave}», que la WCVP une a {destino}; "
                    f"sus estados y su altitud se asignan a esa especie, no a {extraer_binomio_limpio(clave)}")
        recs.append({
            "fuentes": [FUENTE_CATALOGO],
            "tiene_lr": False, "solo_lr": False, "es_gbif": False, "n_registros": 1,
            "estatus_origen": "Cultivada" if clase == {"cultivada"} else "",
            "nombre_original": clave,
            "nombre_crudo": filas[0]["nombre"],
            "familia_original": fam,
            "habito": classify_functional_habit(_habito_impreso(filas[0]["texto"]), fam),
            "habito_impreso": _habito_impreso(filas[0]["texto"]),
            "end_cat": int(all(r["endemica"] == "1" for r in filas)),
            "end_lr": 0, "lr_code": "NE", "lr_extra": [],
            "alt_min": min(a for a, _ in alts) if alts else None,
            "alt_max": max(b for _, b in alts) if alts else None,
            "estados": firmes,
            "nota": nota,
            "clado_id": grupos_plantas.grupo_id(fam, {"pteridofitos": grupos_plantas.HELECHOS, "gimnospermas": grupos_plantas.GIMNOSPERMAS, "angiospermas": 0}[filas[0]["grupo"]]),
            "estados_dudosos": dudosos,
            "correccion_catalogo": "",
            "escaneo_catalogo": True,
        })
    if formulas:
        print(f"  [Catálogo, escaneo] híbridos escritos como fórmula, sin nombre en la WCVP: {', '.join(formulas)}")
    por_grupo = Counter(r["clado_id"] for r in recs)
    print(f"  Catálogo, transcripción del escaneo (pp. 113–182): {len(recs):,} registros "
          f"(helechos {por_grupo[grupos_plantas.HELECHOS]:,}; licófitos {por_grupo[grupos_plantas.LICOFITOS]:,}; gimnospermas {por_grupo[grupos_plantas.GIMNOSPERMAS]:,}; "
          f"omitidas en el Excel {por_grupo[0] + por_grupo[1]:,}; "
          f"variedades unidas a otra especie {sum(1 for c in por_clave if c in reubicados)})")
    return recs


def _cargar_familias_genero_catalogo():
    """Familia de cada género según el Catálogo (leída del PDF) más los géneros que el Catálogo no
    acepta, comprobados en la WCVP (data-curacion/familias_genero_manual.csv)."""
    out = {}
    for nombre in ("catalogo_2008_generos.csv", "familias_genero_manual.csv"):
        p = os.path.join(CARPETA_CURACION, nombre)
        if os.path.exists(p):
            with open(p, encoding="utf-8", newline="") as f:
                for r in csv.DictReader(line for line in f if not line.startswith("#")):
                    out.setdefault(r["genero"], r["familia"].upper())
    return out


FAMILIA_GENERO_CATALOGO = _cargar_familias_genero_catalogo()


def _cargar_autores_catalogo():
    """nombre (minúsculas) -> (autor, página) tal como los imprime el Catálogo (regla 8).
    Un nombre impreso con dos autores distintos no se usa para desempatar."""
    out, dudosos = {}, set()
    p = os.path.join(CARPETA_CURACION, "catalogo_2008_autores.csv")
    if os.path.exists(p):
        with open(p, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(line for line in f if not line.startswith("#")):
                k, a = r["nombre"].strip().lower(), r["autor"].strip()
                if not a:
                    continue
                if k in out and out[k][0] != a:
                    dudosos.add(k)
                out.setdefault(k, (a, r["pagina"]))
    return {k: v for k, v in out.items() if k not in dudosos}


AUTORES_CATALOGO = _cargar_autores_catalogo()
# Autor impreso → autor de ese mismo nombre en la WCVP, cuando solo cambia la forma de citarlo (con su prueba)
EQUIV_AUTOR = equivalentes_catalogo()
HOMONIMOS_DESEMPATADOS = []   # filas de data-curacion/homonimos_desempatados.csv
SIN_UBICAR = object()         # regla 8: el autor de la fuente identifica un nombre sin ubicar
FAMILIAS_ADICIONALES_CORREGIDAS = []   # (archivo, nombre, familia de la fuente, familia del Catálogo)


def leer_fuentes_adicionales():
    """
    Lee cualquier CSV o XLSX adicional en `data-fuentes/adicionales/`.
    Se ordena para procesar PRIMERO fuentes bibliográficas/curadas (ej. cultivadas del Catálogo 2008)
    y DESPUÉS GBIF, de modo que GBIF enriquezca estados y altitudes de las especies ya registradas.

    Las colecciones de herbario (GBIF y PteridoPortal: fuente «… (Herbario)») van a la lista de
    herbario, que pasa por el filtro neotropical de la FASE 3; las demás, a la de fuentes curadas
    (FASE 1). Antes PteridoPortal entraba como fuente curada y creaba especies sin filtro (p. ej.
    helechos que la WCVP solo da en el Pacífico; auditar_respaldo_especies.py, nivel 5).
    """
    if not os.path.isdir(CARPETA_ADICIONALES):
        return [], []
    registros_curados = []
    registros_gbif = []

    fnames = sorted(os.listdir(CARPETA_ADICIONALES), key=lambda f: (1 if "gbif" in f.lower() else 0, f.lower()))
    for fname in fnames:
        fpath = os.path.join(CARPETA_ADICIONALES, fname)
        if not os.path.isfile(fpath):
            continue
        low = fname.lower()
        if low.endswith(".csv"):
            df_ex = pd.read_csv(fpath)
        elif low.endswith((".xlsx", ".xls")):
            df_ex = pd.read_excel(fpath)
        else:
            continue

        cols_map = {str(c).strip().lower(): c for c in df_ex.columns}
        col_nom = cols_map.get("nombre") or cols_map.get("especie") or cols_map.get("scientificname")
        if not col_nom:
            print(f"  [Aviso] Se omitió {fname}: falta columna 'nombre' o 'especie'.")
            continue

        fuente_def = os.path.splitext(fname)[0].replace("_", " ").strip()
        col_fam = cols_map.get("familia") or cols_map.get("family")
        col_est = cols_map.get("estados") or cols_map.get("states")
        col_amin = cols_map.get("alt_min") or cols_map.get("altitud min")
        col_amax = cols_map.get("alt_max") or cols_map.get("altitud max")
        col_hab = cols_map.get("habito") or cols_map.get("forma de vida")
        col_fnt = cols_map.get("fuente")
        col_nreg = cols_map.get("registros_gbif") or cols_map.get("n_registros")
        col_orig = cols_map.get("estatus_origen") or cols_map.get("origen")
        col_cult = cols_map.get("estados_cultivados")

        for _, row in df_ex.iterrows():
            binom = extraer_binomio_limpio(row[col_nom])
            if not binom:
                continue
            fam = str(row[col_fam]).strip().upper() if (col_fam and pd.notna(row[col_fam])) else ""
            fnt = str(row[col_fnt]).strip() if (col_fnt and pd.notna(row[col_fnt])) else fuente_def
            es_gbif = "GBIF" in fnt.upper() or "gbif" in low
            es_herbario = es_gbif or "(HERBARIO)" in fnt.upper() or "pteridoportal" in low
            # Fuente derivada del Catálogo (p. ej. cultivadas, transcrita a mano): si la familia no es
            # la que el propio Catálogo da al género, se usa la del Catálogo (familia vecina alfabética,
            # p. ej. ORCHIDACEAE por POACEAE). data-curacion/catalogo_2008_generos.csv, leído del PDF.
            if "CAT" in fnt.upper() and binom:
                fam_cat = FAMILIA_GENERO_CATALOGO.get(binom.split()[0])
                if fam_cat and fam and fam != fam_cat:
                    FAMILIAS_ADICIONALES_CORREGIDAS.append((fname, binom, fam, fam_cat))
                    fam = fam_cat
            est_orig = str(row[col_orig]).strip() if (col_orig and pd.notna(row[col_orig])) else ""
            if est_orig.lower() == "nan":
                est_orig = ""
            amn = pd.to_numeric(row[col_amin], errors="coerce") if col_amin else np.nan
            amx = pd.to_numeric(row[col_amax], errors="coerce") if col_amax else np.nan
            if pd.notna(amn) and pd.notna(amx) and amn > amx:
                amn, amx = amx, amn
            n_reg = 1
            if col_nreg and pd.notna(row[col_nreg]):
                try:
                    n_reg = max(1, int(float(row[col_nreg])))
                except (ValueError, TypeError):
                    n_reg = 1

            rec = {
                "fuentes": [fnt],
                "tiene_lr": False,
                "solo_lr": False,
                "es_gbif": es_gbif,
                # PteridoPortal conserva el cruce por similitud que tenía como fuente curada;
                # GBIF exige cruce exacto o curado.
                "cruce_aproximado": es_herbario and not es_gbif,
                "n_registros": n_reg,
                "estatus_origen": est_orig,
                "nombre_original": binom,
                "nombre_crudo": str(row[col_nom]).strip(),
                "familia_original": fam,
                "habito": classify_functional_habit(row[col_hab] if col_hab else "", fam),
                "end_cat": 0,
                "end_lr": 0,
                "lr_code": "NE",
                "lr_extra": [],
                "alt_min": None if pd.isna(amn) else int(amn),
                "alt_max": None if pd.isna(amx) else int(amx),
                "estados": clean_states_list(row[col_est]) if col_est else [],
                "estados_cultivados": (clean_states_list(row[col_cult])
                                       if col_cult and pd.notna(row[col_cult]) else []),
                "nota": "",
                "clado_id": grupos_plantas.grupo_id(fam, 0),
            }
            if es_herbario:
                registros_gbif.append(rec)
            else:
                registros_curados.append(rec)

        print(f"  Fuente adicional cargada: {fname} ({len(df_ex):,} filas)")
    return registros_curados, registros_gbif


FUENTE_BIBLIOGRAFIA = "Bibliografía regional y revisiones"
ESPECIES_NUEVAS_BIBLIO_CSV = os.path.join(CARPETA_CURACION, "especies_nuevas_bibliografia.csv")
CONCEPTO_NOMBRES_CSV = os.path.join(CARPETA_CURACION, "concepto_nombres_obras.csv")
ESTATUS_CATALOGO_CSV = os.path.join(CARPETA_CURACION, "catalogo_2008_estatus.csv")
FUENTE_CATALOGO = "Nuevo Catálogo (2008)"


def leer_estatus_catalogo():
    """{binomio: {"clase", "frases", "paginas", "dudoso"}} del estatus que IMPRIME el Nuevo Catálogo
    (data-curacion/catalogo_2008_estatus.csv, leído del PDF con scripts/leer_catalogo_pdf.py --estatus).

    Por binomio, con las entradas completas (no los encabezados de especies con variedades): nativa si
    alguna entrada es nativa o no imprime estatus (en el Catálogo, sin frase = nativa; p. ej. «Nativa y
    cultivada», «También cultivada»); si no, introducida si alguna lo es; si no, cultivada. Las de clase
    «desconocido» no deciden. Es el estatus del libro impreso: manda sobre la transcripción de cultivadas
    (nuevo_catalogo_2008_cultivadas.csv, que daba como «Cultivada» entradas «Nativa y cultivada» o
    «Introducida y cultivada») y sobre la marca «cultivado» de GBIF. POWO/WCVP sigue mandando sobre él."""
    out = {}
    if not os.path.exists(ESTATUS_CATALOGO_CSV):
        return out
    por_bin = {}
    with open(ESTATUS_CATALOGO_CSV, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(l for l in f if not l.startswith("#")):
            if r["completa"] != "1" or r["clase"] == "desconocido":
                continue
            por_bin.setdefault(r["binomio"], []).append(r)
    for b, filas in por_bin.items():
        clases = {("nativa" if r["clase"] == "sin_estatus" else r["clase"]) for r in filas}
        clase = next(c for c in ("nativa", "introducida", "cultivada") if c in clases)
        elegidas = [r for r in filas if (("nativa" if r["clase"] == "sin_estatus" else r["clase"]) == clase)]
        out[b] = {
            "clase": clase,
            "frases": [r["frase_estatus"] for r in elegidas if r["frase_estatus"]],
            "paginas": sorted({int(r["pagina"]) for r in elegidas if r["pagina"]}),
            "dudoso": all(r["dudoso"] == "1" for r in elegidas),
        }
    return out


def leer_cultivadas_naturalizadas():
    """{powo_id: fila + "obras"} de data-curacion/cultivadas_naturalizadas.csv (regla 5c). Cada especie debe
    tener en invasoras_venezuela.csv al menos una obra que la cite como invasora o naturalizada."""
    dir_cur = os.path.dirname(ESTATUS_CATALOGO_CSV)
    filas_inv, obras = invasoras.leer()
    out = {}
    with open(os.path.join(dir_cur, "cultivadas_naturalizadas.csv"), encoding="utf-8", newline="") as f:
        for r in csv.DictReader(l for l in f if not l.startswith("#")):
            citas = [i for i in filas_inv if i["powo_id"] == r["powo_id"] and i["categoria"] in ("invasora", "naturalizada")]
            if not citas or bool(r["frase_catalogo"]) != bool(r["pagina_catalogo"]) or r["powo_id"] in out:
                raise SystemExit(f"cultivadas_naturalizadas.csv: fila no válida o sin obra que la respalde: {r['especie']}")
            out[r["powo_id"]] = {**r, "obras": citas}
    return out


def frase_cultivada_naturalizada(r):
    """Nota de la ficha: qué imprime el Catálogo y qué obra la cita fuera de cultivo."""
    como = f", como {r['nombre_catalogo']}" if r["nombre_catalogo"] != r["especie"].replace(" × ", " x ") else ""
    cat = (f"el Nuevo Catálogo de la Flora Vascular de Venezuela (Hokche et al. 2008, p. {r['pagina_catalogo']}{como}) dice «{r['frase_catalogo']}»"
           if r["frase_catalogo"] else "el Nuevo Catálogo de la Flora Vascular de Venezuela (Hokche et al. 2008) no la cita")
    extra = f" {r['nota_revision']}" if r["nota_revision"] else ""
    ga = next((i for i in r["obras"] if i["obra_id"] == "grande_allende_2021"), None)
    if not ga:
        raise SystemExit(f"cultivadas_naturalizadas.csv: {r['especie']} no está en Grande Allende (2021)")
    return (f"Estatus: {cat}.{extra} Grande Allende (2021, p. {ga['pagina']}) la cita como invasora, y su lista solo "
            "incluye plantas introducidas que se reproducen solas (p. 212). POWO/WCVP no la registra en Venezuela. "
            "Figura como Introducida / Naturalizada.")


ESTATUS_CATALOGO = {}   # se llena en construir_json_web


def leer_concepto_nombres():
    """{nombre_flora: [filas]} de data-curacion/concepto_nombres_obras.csv: obras que usan un nombre en un
    sentido más amplio que POWO (incluyen en él un taxón que POWO acepta aparte). Solo nota, nunca cruce."""
    out = {}
    if not os.path.exists(CONCEPTO_NOMBRES_CSV):
        return out
    with open(CONCEPTO_NOMBRES_CSV, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(l for l in f if not l.startswith("#")):
            if r["relacion"] not in ("sinonimo", "subespecie") or not r["pagina"].strip():
                raise SystemExit(f"concepto_nombres_obras.csv: relación o página inválida en {r}")
            out.setdefault(r["nombre_flora"].strip(), []).append(r)
    return out


def frase_concepto(filas, nativas_ven):
    """«Duno de Stefano et al. (2007, p. 370) incluyen a Bidens cynapiifolia como sinónimo; en POWO es otra
    especie, nativa de Venezuela, ...»"""
    partes = []
    for r in filas:
        rel = "como sinónimo" if r["relacion"] == "sinonimo" else "como subespecie"
        otra = (f"«{r['nombre_obra']}», que en POWO es «{r['nombre_powo']}»"
                if r["nombre_obra"] != r["nombre_powo"] else f"«{r['nombre_obra']}»")
        nativa = " (nativa de Venezuela)" if r["nombre_powo"] in nativas_ven else ""
        autores, anio = r["cita_corta"].rsplit(" ", 1)
        partes.append(f"{autores} ({anio}, p. {r['pagina']}) incluyen en este nombre, {rel}, a {otra}{nativa}")
    return ("Concepto del nombre: " + "; ".join(partes) + ". POWO las trata como especies distintas: los "
            "registros venezolanos de este nombre pueden corresponder a esa otra especie.")


def leer_notas_equivalencias():
    """{nombre aceptado: nota} de equivalencias_manuales.csv, columna `nota_ficha`: lo que la ficha explica cuando el
    nombre de una obra lleva a otra especie por una decisión que no es una simple errata (Securidaca volubilis)."""
    with open(ARCHIVO_OVERRIDES, encoding="utf-8-sig", newline="") as fh:
        return {r["nombre_aceptado_powo"].strip(): r["nota_ficha"].strip() for r in csv.DictReader(fh)
                if (r.get("nota_ficha") or "").strip()}


def leer_especies_nuevas_bibliografia():
    """Especies que una obra regional o una revisión documenta en Venezuela y que ninguna fuente base
    trae, aprobadas por el autor (data-curacion/especies_nuevas_bibliografia.csv, decision = añadir;
    2026-12-06). Entran como fuente curada propia («Bibliografía regional y revisiones»), separada
    del Catálogo, con el estatus de la columna `estatus` (Nativa / Introducida / Cultivada: el que da
    la obra, y nunca Nativa si la WCVP no la da nativa en América). Los estados son los que la obra
    da por especie; vacío si la obra no los desglosa. El cruce es por el nombre aceptado de la WCVP."""
    if not os.path.exists(ESPECIES_NUEVAS_BIBLIO_CSV):
        return []
    with open(ESPECIES_NUEVAS_BIBLIO_CSV, encoding="utf-8") as fh:
        filas = list(csv.DictReader(l for l in fh if not l.startswith("#")))
    recs = []
    for r in filas:
        if (r.get("decision") or "").strip().lower() != "añadir":
            continue
        binom = extraer_binomio_limpio(r["nombre_wcvp"])
        fam = (r.get("familia") or "").strip().upper()
        estatus = (r.get("estatus") or "").strip()
        nota = (f"Añadida por la bibliografía: {r['obra']}, p. {r['pagina']}, la cita en Venezuela como "
                f"«{r['nombre_en_obra'].strip()}»")
        if (r.get("nota") or "").strip():
            nota += f" ({nota_publica(r['nota'])})"
        if estatus:   # vacío: la obra no dice el estatus
            nota += f". Estatus según la obra: {estatus}"
        if estatus and estatus != "Nativa" and (r.get("nota_revision") or "").strip():
            nota += f" ({r['obra']}, {nota_publica(r['nota_revision']).rstrip('.')})"
        recs.append({
            "fuentes": [FUENTE_BIBLIOGRAFIA], "tiene_lr": False, "solo_lr": False, "es_gbif": False,
            "cruce_aproximado": False, "n_registros": 1,
            "estatus_origen": estatus if estatus in ("Cultivada", "Introducida") else "",
            "nombre_original": binom, "nombre_crudo": r["nombre_wcvp"], "familia_original": fam,
            "habito": classify_functional_habit("", fam), "end_cat": 0, "end_lr": 0, "lr_code": "NE",
            "lr_extra": [], "alt_min": None, "alt_max": None,
            "estados": clean_states_list(r.get("estados") or ""), "nota": nota + ".",
            "clado_id": grupos_plantas.grupo_id(fam, 0),
        })
    print(f"  Especies nuevas de la bibliografía aprobadas por el autor: {len(recs)} "
          f"({os.path.basename(ESPECIES_NUEVAS_BIBLIO_CSV)})")
    return recs


def conjugar_rango_altitud(pares_alt):
    validos = [(a, b) for (a, b) in pares_alt if a is not None or b is not None]
    if not validos:
        return None, None
    if len(validos) == 1:
        return validos[0][0], validos[0][1]
    todos = []
    for a, b in validos:
        if a is not None:
            todos.append(a)
        if b is not None:
            todos.append(b)
    return min(todos), max(todos)


# ==========================================================================
# 3b. CRUCE ESPACIAL PUNTO-EN-POLÍGONO (GBIF + PTERIDOPORTAL -> ESTADOS)
# ==========================================================================
def _elegir_miembro_ocurrencias(zf):
    names = [n for n in zf.namelist() if not n.endswith("/") and n.lower().endswith((".csv", ".txt", ".tsv"))]
    if not names:
        return None
    for n in names:
        if "occurrence" in n.lower():
            return n
    return max(names, key=lambda n: zf.getinfo(n).file_size)


def enriquecer_estados_por_gps(validas_por_acc_id, backbone, overrides):
    """
    Ejecuta cruce espacial punto-en-polígono (Shapely STRtree + prepared geometries)
    usando coordenadas reales de `data-fuentes/gbif_venezuela.zip` y
    `data-fuentes/SymbOutput_*.zip` contra `docs/data/Altura_ecosistemas_estados_web.geojson`.
    Solo añade el estado cuando la coordenada cae dentro del polígono de la entidad
    federal correspondiente. Excluye sp., cf., aff. y coordenadas con incertidumbre > 15 km.
    """
    resumen = {
        "activo": False,
        "poligonos_indexados": 0,
        "gbif_filas": 0,
        "gbif_pts": 0,
        "pterido_filas": 0,
        "pterido_pts": 0,
        "especies_con_gps": 0,
        "especies_enriquecidas": 0,
        "especies_sin_estado_rescatadas": 0,
        "pares_estado_agregados": 0,
    }
    auditoria_gps_rows = []

    if not ENRIQUECER_ESTADOS_POR_GPS:
        return resumen, auditoria_gps_rows
    # Con ENRIQUECER_ESTADOS_POR_GPS activo, omitir esta fase cambiaría en silencio la
    # distribución estatal de cientos de especies: por eso cualquier fallo detiene el proceso.
    if not SHAPELY_DISPONIBLE:
        raise RuntimeError("[GPS] Shapely no está instalado (pip install shapely). "
                           "Instálalo o pon ENRIQUECER_ESTADOS_POR_GPS = False de forma explícita.")
    if not os.path.exists(GEOJSON_ESTADOS_PATH):
        raise RuntimeError(f"[GPS] No se encontró la capa estatal {GEOJSON_ESTADOS_PATH}.")

    pterido_zips = sorted(glob.glob(os.path.join(DATA_FUENTES_DIR, "SymbOutput_*.zip")))
    if not os.path.exists(GBIF_ZIP_PATH) and not pterido_zips:
        raise RuntimeError("[GPS] No se encontraron gbif_venezuela.zip ni SymbOutput_*.zip en data-fuentes/.")

    print("\nFASE 5: Cruce espacial punto-en-polígono para confirmación de estados (Shapely)...")
    with open(GEOJSON_ESTADOS_PATH, "r", encoding="utf-8") as f:
        gj = json.load(f)

    geoms = []
    prep_geoms = []
    geom_siglas = []

    for feat in gj.get("features", []):
        props = feat.get("properties") or {}
        sigla = resolver_sigla_estado_geojson(props)
        if sigla not in ESTADOS_VALIDOS:
            continue
        geom = feat.get("geometry")
        if not geom:
            continue
        try:
            shp = shape(geom)
            if not shp.is_valid:
                shp = shp.buffer(0)
            if not shp.is_empty:
                geoms.append(shp)
                prep_geoms.append(prep(shp))
                geom_siglas.append(sigla)
        except Exception:
            continue

    if not geoms:
        raise RuntimeError(f"[GPS] {GEOJSON_ESTADOS_PATH} no contiene polígonos con sigla estadal resoluble.")
    faltan = ESTADOS_VALIDOS - set(geom_siglas)
    if faltan:
        raise RuntimeError(f"[GPS] La capa estatal no cubre las siglas: {' '.join(sorted(faltan))}")
    print(f"  Siglas indexadas: {' '.join(sorted(set(geom_siglas)))}")

    tree = STRtree(geoms)
    resumen["activo"] = True
    resumen["poligonos_indexados"] = len(geoms)
    print(f"  Polígonos estadales indexados (STRtree): {len(geoms):,}")

    # Índice rápido de nombres ya presentes en validas_por_acc_id (aceptados + sinónimos)
    nombre_a_acc_id = {}
    for acc_id, entry in validas_por_acc_id.items():
        nombre_a_acc_id[entry["name"].lower()] = acc_id
    for acc_id, entry in validas_por_acc_id.items():
        for nm in entry["nombres_para_iucn"]:
            if nm and nm not in nombre_a_acc_id:
                nombre_a_acc_id[nm] = acc_id
        for syn in entry["sinonimos_nombres"]:
            sl = syn.lower()
            if sl and sl not in nombre_a_acc_id:
                nombre_a_acc_id[sl] = acc_id

    resolver_cache = {}

    def resolver_acc_id_valido(raw_sci, raw_sp="", raw_qual=""):
        if tiene_determinacion_incierta(raw_sci) or tiene_determinacion_incierta(raw_qual) or tiene_determinacion_incierta(raw_sp):
            return None
        cand_raw = (raw_sp or raw_sci or "").strip()
        if not cand_raw:
            return None
        partes = re.sub(r"[^A-Za-z\- ]", " ", cand_raw).split()
        if len(partes) < 2:
            return None
        key = f"{partes[0].lower()} {partes[1].lower()}"

        if key in nombre_a_acc_id:
            return nombre_a_acc_id[key]
        if key in resolver_cache:
            return resolver_cache[key]

        res = backbone.resolver(key, "", overrides=overrides, allow_fuzzy=False)
        acc_id = res["acc_id"] if (res["matched"] and res["acc_id"] in validas_por_acc_id) else None
        resolver_cache[key] = acc_id
        return acc_id

    occ_por_acc_id = defaultdict(set)
    fuentes_gps_por_acc_id = defaultdict(set)

    def registrar_punto(raw_sci, raw_sp, raw_qual, lon_s, lat_s, unc_s, occ_status, fuente_tag, stat_key,
                        fila=None, relleno=None, calidad=None):
        if occ_status and str(occ_status).strip().upper() == "ABSENT":
            return
        if not lon_s or not lat_s:
            return
        if unc_s:
            try:
                if float(str(unc_s).replace(",", ".")) > calidad_gbif.MAX_INCERTIDUMBRE_M:  # única definición: calidad_gbif.py
                    return
            except ValueError:
                pass
        try:
            lon = float(str(lon_s).replace(",", "."))
            lat = float(str(lat_s).replace(",", "."))
        except ValueError:
            return
        if not (-74.0 <= lon <= -59.5 and 0.4 <= lat <= 12.6):
            return
        # Coordenada de relleno de GBIF (centro del país o de un estado): no es un lugar de colecta
        if relleno is not None and coordenadas_relleno.motivo(fila, lat, lon, relleno):
            resumen["gbif_coordenadas_relleno"] = resumen.get("gbif_coordenadas_relleno", 0) + 1
            return
        # Regla única de calidad de GBIF (calidad_gbif.py): conflicto de estado sin resolver, cultivado,
        # incertidumbre alta o altitud incompatible con el DEM -> no da estado por coordenada
        if calidad is not None:
            m = calidad.motivo_no_gps(fila)
            if m:
                resumen["gbif_calidad_" + m] = resumen.get("gbif_calidad_" + m, 0) + 1
                return

        acc_id = resolver_acc_id_valido(raw_sci, raw_sp, raw_qual)
        if not acc_id:
            return

        pt_key = (round(lon, 4), round(lat, 4))
        if pt_key not in occ_por_acc_id[acc_id]:
            occ_por_acc_id[acc_id].add(pt_key)
            resumen[stat_key] += 1
        fuentes_gps_por_acc_id[acc_id].add(fuente_tag)

    # 1. GBIF
    if os.path.exists(GBIF_ZIP_PATH):
        with zipfile.ZipFile(GBIF_ZIP_PATH, "r") as zf:
            member = _elegir_miembro_ocurrencias(zf)
            if member:
                print(f"  Leyendo coordenadas GBIF: {os.path.basename(GBIF_ZIP_PATH)} -> {member}")
                relleno_gbif = coordenadas_relleno.detectar_coordenadas(GBIF_ZIP_PATH, member)
                calidad = calidad_gbif.cargar(GBIF_ZIP_PATH, member)
                with zf.open(member) as fh:
                    sample = fh.read(4096).decode("utf-8", errors="replace")
                    first_line = sample.splitlines()[0] if sample else ""
                    delim = "\t" if first_line.count("\t") >= first_line.count(",") else ","
                with zf.open(member) as fh:
                    # leer_gbif: TSV sin comillas, sin ausencias ni fósiles (auditoría E2)
                    for row in leer_gbif.filas(io.TextIOWrapper(fh, encoding="utf-8", errors="replace", newline=""), delim):
                        resumen["gbif_filas"] += 1
                        cc = (row.get("countryCode") or "").strip().upper()
                        if cc and cc != "VE":
                            continue
                        registrar_punto(
                            row.get("scientificName") or "",
                            row.get("species") or "",
                            row.get("identificationQualifier") or "",
                            row.get("decimalLongitude"),
                            row.get("decimalLatitude"),
                            row.get("coordinateUncertaintyInMeters"),
                            row.get("occurrenceStatus"),
                            "GBIF (GPS)",
                            "gbif_pts",
                            row,
                            relleno_gbif,
                            calidad,
                        )

    # 2. PteridoPortal (SymbOutput_*.zip)
    for pzip in pterido_zips:
        with zipfile.ZipFile(pzip, "r") as zf:
            member = _elegir_miembro_ocurrencias(zf)
            if not member:
                continue
            print(f"  Leyendo coordenadas PteridoPortal: {os.path.basename(pzip)} -> {member}")
            # Misma regla de calidad y de relleno que GBIF, con los registros de PteridoPortal (2026-12-12)
            relleno_p = coordenadas_relleno.detectar_coordenadas(pzip, member, fuente="pterido")
            calidad_p = calidad_gbif.cargar(pzip, member, fuente="pterido")
            for row in leer_gbif.filas_pteridoportal(pzip, member):
                resumen["pterido_filas"] += 1
                registrar_punto(
                    row.get("scientificName") or row.get("sciname") or "",
                    "",
                    row.get("identificationQualifier") or "",
                    row.get("decimalLongitude"),
                    row.get("decimalLatitude"),
                    row.get("coordinateUncertaintyInMeters"),
                    row.get("occurrenceStatus"),
                    "PteridoPortal (GPS)",
                    "pterido_pts",
                    row,
                    relleno_p,
                    calidad_p,
                )

    resumen["especies_con_gps"] = len(occ_por_acc_id)
    print(
        f"  Ocurrencias georreferenciadas -> GBIF: {resumen['gbif_filas']:,} filas ({resumen['gbif_pts']:,} loc. únicas) | "
        f"PteridoPortal: {resumen['pterido_filas']:,} filas ({resumen['pterido_pts']:,} loc. únicas) | "
        f"Especies válidas con GPS: {resumen['especies_con_gps']:,}"
    )

    # Caché espacial por coordenada única (evita repetir covers() en localidades compartidas)
    coord_a_estados = {}

    def estados_en_coordenada(pt_key):
        if pt_key in coord_a_estados:
            return coord_a_estados[pt_key]
        pt = Point(pt_key[0], pt_key[1])
        encontrados = set()
        for ci in tree.query(pt):
            idx_c = int(ci)
            sig = geom_siglas[idx_c]
            if sig in encontrados:
                continue
            if prep_geoms[idx_c].covers(pt):
                encontrados.add(sig)
        res_tuple = tuple(sorted(encontrados))
        coord_a_estados[pt_key] = res_tuple
        return res_tuple

    for acc_id, pts in occ_por_acc_id.items():
        entry = validas_por_acc_id[acc_id]
        prev_estados = set(entry["estados"])
        confirmados_gps = set()
        for pt_key in pts:
            confirmados_gps.update(estados_en_coordenada(pt_key))

        nuevos = sorted(confirmados_gps - prev_estados)
        if nuevos:
            entry["estados"].update(nuevos)
            resumen["especies_enriquecidas"] += 1
            resumen["pares_estado_agregados"] += len(nuevos)
            if not prev_estados:
                resumen["especies_sin_estado_rescatadas"] += 1
            auditoria_gps_rows.append({
                "nombre_aceptado_powo": entry["name"],
                "familia": entry["family"],
                "powo_id": entry["powo_id"],
                "estados_previos": " ".join(sorted(prev_estados)),
                "estados_agregados_gps": " ".join(nuevos),
                "estados_finales": " ".join(sorted(entry["estados"])),
                "n_localidades_gps": len(pts),
                "fuentes_gps": " | ".join(sorted(fuentes_gps_por_acc_id[acc_id])),
            })

    print(
        f"  Cruce espacial completado: {resumen['especies_enriquecidas']:,} especies enriquecidas "
        f"(+{resumen['pares_estado_agregados']:,} registros especie-estado; "
        f"{resumen['especies_sin_estado_rescatadas']:,} especies que no tenían estado previo)."
    )
    return resumen, auditoria_gps_rows


# ==========================================================================
# 4. COMPILACIÓN DE LA MEGA BASE DE DATOS RECONCILIADA CON POWO (v4.1)
# ==========================================================================
def construir_json_web(incluir_wcvp_ven_adicionales=True):
    ruta_excel = next((p for p in CANDIDATOS_EXCEL if os.path.exists(p)), None)
    if not ruta_excel:
        raise FileNotFoundError("No se encontró 'Base de datos, Plantas vasculares VE.xlsx'.")

    ruta_wcvp = next((p for p in CANDIDATOS_WCVP if os.path.exists(p)), None)
    if not ruta_wcvp:
        raise FileNotFoundError("No se encontró 'wcvp.zip' o 'wcvp (3).zip'. Colócalo en data-wcvp/wcvp.zip.")

    ruta_iucn = next((p for p in CANDIDATOS_IUCN if os.path.exists(p)), None)
    lookup_iucn, fecha_iucn, cita_iucn = cargar_lookup_iucn(ruta_iucn)
    overrides = cargar_overrides_manuales()
    ESTATUS_CATALOGO.clear()
    ESTATUS_CATALOGO.update(leer_estatus_catalogo())
    if not ESTATUS_CATALOGO:
        raise SystemExit(f"Falta {ESTATUS_CATALOGO_CSV}: ejecute scripts/leer_catalogo_pdf.py --estatus.")

    registros_excel, registros_solo_lr = leer_fuente_excel_principal(ruta_excel)
    if ALTITUD_SIN_FUENTE_EXCEL:
        print(f"  Altitud del Excel sin fuente, no usada (filas fuera del Catálogo): {ALTITUD_SIN_FUENTE_EXCEL}")
    # el Excel base no tiene los pteridófitos: van aparte, como entradas del mismo Catálogo
    registros_excel += leer_catalogo_escaneo()
    registros_adicionales_curados, registros_gbif = leer_fuentes_adicionales()
    registros_adicionales_curados += leer_especies_nuevas_bibliografia()
    registros_crudos = registros_excel + registros_solo_lr + registros_adicionales_curados + registros_gbif

    nombres_excel_exactos = {
        r["nombre_original"].lower().replace("× ", "").replace("×", "").strip()
        for r in (registros_excel + registros_solo_lr) if r["nombre_original"]
    }

    nombres_obj = {r["nombre_original"].lower() for r in registros_crudos if r["nombre_original"]}
    # variedades y subespecies del escaneo del Catálogo: se indexan para ver a qué especie las lleva la WCVP
    infra_escaneo = nombres_infra_escaneo()
    nombres_obj.update(n.lower() for n in infra_escaneo)
    # nombres que el Catálogo excluye o da como dudosos: se cruzan con la WCVP (nombres_cuestionados.py)
    nombres_obj.update(n.lower() for n in nombres_cuestionados.nombres_a_resolver())
    nombres_obj.update(v.lower() for v in overrides.values())
    # GRIIS Venezuela (regla 5): sus nombres se resuelven con la WCVP como los de cualquier fuente
    griis_regs = griis_venezuela.leer()
    griis_cita = griis_venezuela.leer_cita()
    nombres_obj.update(b.lower() for g in griis_regs for b in (g["binomio"], g["binomio_aceptado_griis"]) if b)
    generos_obj = {n.split()[0] for n in nombres_obj if " " in n}
    familias_obj = {r["familia_original"] for r in registros_crudos if r["familia_original"]}

    backbone = WCVPBackbone(ruta_wcvp)
    backbone.cargar(nombres_obj, generos_obj, familias_obj)

    # escaneo del Catálogo: una variedad que la WCVP une a otra especie va a esa especie (POWO manda)
    reubicados_escaneo = calcular_reubicados_escaneo(backbone, overrides)
    if reubicados_escaneo:
        nuevos_escaneo = leer_catalogo_escaneo(reubicados_escaneo)
        registros_excel[:] = [r for r in registros_excel if not r.get("escaneo_catalogo")] + nuevos_escaneo
        registros_crudos = registros_excel + registros_solo_lr + registros_adicionales_curados + registros_gbif
        nombres_excel_exactos.update(r["nombre_original"].lower() for r in nuevos_escaneo)

    # nombres del Catálogo que niegan o ponen en duda la presencia → especie de la WCVP (lo usa el respaldo)
    nombres_cuestionados.calcular(backbone, overrides)

    # GRIIS → especie aceptada de la WCVP: primero el nombre de GRIIS (POWO manda); si la WCVP no lo
    # resuelve, el que GRIIS acepta. Sin parecidos (allow_fuzzy=False); el autor decide los homónimos.
    griis_por_acc = defaultdict(list)
    griis_sin_cruce = []
    for g in griis_regs:
        res = backbone.resolver(g["binomio"], "", overrides=overrides, allow_fuzzy=False, autor=g["autor"])
        if not (res["matched"] and res["acc"]) and g["binomio_aceptado_griis"]:
            res = backbone.resolver(g["binomio_aceptado_griis"], "", overrides=overrides, allow_fuzzy=False,
                                    autor=g["autor_aceptado_griis"])
        if res["matched"] and res["acc"]:
            griis_por_acc[res["acc_id"]].append(g)
        else:
            griis_sin_cruce.append(g["nombre"])

    validas_por_acc_id = {}
    sinonimos_crudos = []
    auditoria_rows = []
    auditoria_lr_rows = []
    gbif_excluidas_rows = []
    stats_cruce = Counter()
    fusiones_detalle = []
    gbif_stats = Counter()
    lr_stats = Counter()

    def _crear_entrada(acc_id, acc):
        return {
            "acc_id": acc_id,
            "name": acc["name"],
            "family": acc["family"],
            "genus": acc["genus"],
            "powo_id": acc["powo_id"],
            "habitos_cand": [],
            "wcvp_lifeform": acc["lifeform"],
            "end_cat_raw": 0,
            "end_lr_raw": 0,
            "end_powo": 1 if acc_id in backbone.ven_endemic_ids else 0,
            "marcado_cultivada": False,
            "marcado_introducida": False,
            "estatus_catalogo": [],      # estatus impreso en el Catálogo de cada nombre que la une
            "lr_codes": set(),
            "lr_orig_entries": [],
            "pares_alt": [],
            "estados": set(),
            "notas": [],
            "clado_id": grupos_plantas.grupo_id(acc["family"]),   # sin respaldo: una familia sin grupo detiene el proceso
            "fuentes": set(),
            "nombres_para_iucn": [acc["name"].lower()],
            "sinonimos_nombres": [],
            "componentes": [],
        }

    def _aplicar_registro(rec, res, acc_id, acc, crear_si_falta=True):
        if acc_id not in validas_por_acc_id:
            if not crear_si_falta:
                return False
            validas_por_acc_id[acc_id] = _crear_entrada(acc_id, acc)

        entry = validas_por_acc_id[acc_id]
        # Solo fuentes florísticas (nunca se agrega "Libro Rojo (2020)" como catálogo florístico)
        for fn in rec["fuentes"]:
            if fn and fn != "Libro Rojo (2020)":
                entry["fuentes"].add(fn)
        if acc_id in backbone.ven_native_ids:
            entry["fuentes"].add("WCVP / POWO (Kew)")
        # Forma de vida: solo la que imprime el Nuevo Catálogo; si no la da, la de la WCVP (ver habito_final)
        if FUENTE_CATALOGO in rec["fuentes"] and rec.get("habito_impreso"):
            hab_cat = classify_functional_habit(rec["habito_impreso"])
            if hab_cat != "No especificado":
                entry["habitos_cand"].append(rec["habito"])
        if rec["end_cat"]:
            entry["end_cat_raw"] = 1
        if rec["end_lr"]:
            entry["end_lr_raw"] = 1

        est_o = (rec.get("estatus_origen") or "").lower()
        est_cat = (ESTATUS_CATALOGO.get(rec["nombre_original"])
                   if FUENTE_CATALOGO in rec["fuentes"] else None)
        if est_cat:
            # El Catálogo impreso da el estatus de este nombre: manda sobre el de la transcripción
            if (rec["nombre_original"], est_cat) not in entry["estatus_catalogo"]:
                entry["estatus_catalogo"].append((rec["nombre_original"], est_cat))
        else:
            if "cultivad" in est_o:
                entry["marcado_cultivada"] = True
            if "introducid" in est_o or "naturalizad" in est_o:
                entry["marcado_introducida"] = True

        if rec["lr_code"] != "NE":
            entry["lr_codes"].add(rec["lr_code"])
        for ex in rec["lr_extra"]:
            entry["lr_codes"].add(ex)
        if rec.get("tiene_lr"):
            entry["lr_orig_entries"].append((rec["nombre_original"], res["wcvp_status"]))

        if rec["alt_min"] is not None or rec["alt_max"] is not None:
            entry["pares_alt"].append((rec["alt_min"], rec["alt_max"]))
        entry["estados"].update(rec["estados"])
        if rec["nota"] and rec["nota"] not in entry["notas"]:
            entry["notas"].append(rec["nota"])
        orig_name = rec["nombre_original"]
        if orig_name.lower() not in entry["nombres_para_iucn"]:
            entry["nombres_para_iucn"].append(orig_name.lower())

        entry["componentes"].append({
            "nombre": orig_name,
            "estados": rec["estados"],
            "alt": (rec["alt_min"], rec["alt_max"]),
        })

        es_sinonimo = (
            res["wcvp_status"] != "Accepted"
            or orig_name.lower() != acc["name"].lower()
        )
        fuentes_syn = {fn for fn in rec["fuentes"] if fn and fn != "Libro Rojo (2020)"}
        if es_sinonimo and res["match_method"] != "Manual (PDF/Curado)":
            etiqueta_estatus = (
                "Sinónimo" if res["wcvp_status"] == "Synonym"
                else ("Variante ortográfica" if res["wcvp_status"] == "Accepted" else res["wcvp_status"])
            )
            if rec.get("solo_lr"):
                etiqueta_estatus = f"{etiqueta_estatus} (Libro Rojo 2020)"
            sinonimos_crudos.append({
                "syn_name": orig_name,
                "acc_id": acc_id,
                "status_label": etiqueta_estatus,
                "match_method": res["match_method"],
                "fuentes": fuentes_syn,
                "orig_family": rec["familia_original"],
            })
            if orig_name not in entry["sinonimos_nombres"]:
                entry["sinonimos_nombres"].append(orig_name)
        elif es_sinonimo and res["match_method"] == "Manual (PDF/Curado)" and res["matched_name"].lower() != acc["name"].lower():
            syn_real = res["matched_name"]
            sinonimos_crudos.append({
                "syn_name": syn_real,
                "acc_id": acc_id,
                "status_label": "Sinónimo (Libro Rojo 2020)" if rec.get("solo_lr") else "Sinónimo",
                "match_method": res["match_method"],
                "fuentes": fuentes_syn,
                "orig_family": rec["familia_original"],
            })
            if syn_real not in entry["sinonimos_nombres"]:
                entry["sinonimos_nombres"].append(syn_real)
        # Equivalencia manual cuyo nombre original SÍ es un nombre de la WCVP (no una errata de grafía),
        # p. ej. Pachira quinata, mal aplicado a Pochota fendleri: se conserva como sinónimo con el
        # estatus que la WCVP le da hacia esta especie, para que la ficha lo muestre y la lista del
        # Libro Rojo pueda cruzarlo (equivalencias_manuales.csv; decisión del autor, 2026-12-03).
        if (es_sinonimo and res["match_method"] == "Manual (PDF/Curado)"
                and orig_name.lower() != acc["name"].lower()
                and " " in orig_name.strip()                      # nombre de especie, no un género suelto
                and orig_name.lower() in backbone.cands_by_name
                and orig_name not in entry["sinonimos_nombres"]):
            estatus = [c[1] for c in backbone.cands_by_name[orig_name.lower()]
                       if c[4] and backbone._rollup_to_species(c[4])[0] == acc_id]
            sinonimos_crudos.append({
                "syn_name": orig_name,
                "acc_id": acc_id,
                "status_label": estatus[0] if estatus else "Nombre usado en la fuente",
                "match_method": res["match_method"],
                "fuentes": fuentes_syn,
                "orig_family": rec["familia_original"],
            })
            entry["sinonimos_nombres"].append(orig_name)
        return True

    # FASE 1: Procesar fuentes florísticas curadas nacionales (Nuevo Catálogo 2008 + adicionales curados)
    ids_excel = {id(r) for r in registros_excel}
    for rec in registros_excel + registros_adicionales_curados:
        orig_name = rec["nombre_original"]
        # Regla 8: autor del nombre tal como lo imprime el Catálogo (solo filas del Catálogo)
        autor_cat, pag_cat = AUTORES_CATALOGO.get(orig_name.lower(), ("", "")) if id(rec) in ids_excel else ("", "")
        res = backbone.resolver(
            orig_name,
            rec["familia_original"],
            overrides=overrides,
            allow_fuzzy=True,
            exact_names_set=nombres_excel_exactos if id(rec) in ids_excel else None,
            autor=EQUIV_AUTOR.get((orig_name.lower(), autor_cat), autor_cat),
        )
        if res.get("desempate"):
            HOMONIMOS_DESEMPATADOS.append({
                "fuente": "Nuevo Catálogo (2008)", "nombre": orig_name, "pagina": pag_cat,
                **res["desempate"],
                "especie_asignada": res["acc"]["name"] if res["acc"] else "(sin unir: nombre sin ubicar en la WCVP)",
                "powo_asignado": res["acc"]["powo_id"] if res["acc"] else "",
            })

        fuentes_aud = list(rec["fuentes"]) + (["Libro Rojo (2020)"] if rec.get("tiene_lr") else [])
        auditoria_rows.append({
            "fuentes": " | ".join(fuentes_aud),
            "nombre_excel": rec["nombre_crudo"],
            "binomio_limpio": orig_name,
            "familia_original": rec["familia_original"],
            "metodo_cruce": res["match_method"],
            "estatus_wcvp": res["wcvp_status"],
            "nombre_emparejado_wcvp": res["matched_name"],
            "nombre_aceptado_powo": res["acc"]["name"] if res["acc"] else "",
            "familia_aceptada_powo": res["acc"]["family"] if res["acc"] else "",
            "powo_id": res["acc"]["powo_id"] if res["acc"] else "",
            "estados": " ".join(rec["estados"]),
            **_cols_correccion(rec),
            "requiere_revision": (
                "NO" if (res["matched"] and res["match_method"] in ("Exacto", "Exacto (desempate por autor)", "Manual (PDF/Curado)"))
                else ("VERIFICAR_ORTOGRAFIA" if res["matched"] else "SI")
            ),
        })

        if rec.get("tiene_lr"):
            es_exacto_lr = bool(res["matched"] and res["wcvp_status"] == "Accepted" and orig_name.lower() == res["acc"]["name"].lower())
            auditoria_lr_rows.append({
                "origen_fila": "Nuevo Catálogo (2008) + Libro Rojo (2020)",
                "nombre_libro_rojo": orig_name,
                "categoria_lr": rec["lr_code"],
                "endemica_lr": rec["end_lr"],
                "estatus_wcvp": res["wcvp_status"],
                "metodo_cruce": res["match_method"],
                "nombre_aceptado_powo": res["acc"]["name"] if res["acc"] else "",
                "resultado_capa_lr": (
                    "APLICADA_EXACTA" if es_exacto_lr
                    else (f"APLICADA_VIA_{res['wcvp_status'].upper()}" if res["matched"] else "EXCLUIDA_SIN_CRUCE_POWO")
                ),
            })
            if res["matched"]:
                lr_stats["aplicadas_exactas" if es_exacto_lr else f"aplicadas_via_{res['wcvp_status']}"] += 1
            else:
                lr_stats["excluidas_sin_cruce_powo"] += 1

        if not res["matched"]:
            stats_cruce[res["match_method"]] += 1
            continue

        stats_cruce[f"{res['match_method']} ({res['wcvp_status']})"] += 1
        _aplicar_registro(rec, res, res["acc_id"], res["acc"], crear_si_falta=True)
        if res.get("desempate") and res["acc_id"] in validas_por_acc_id:
            d = res["desempate"]
            nota = (f"Homónimo resuelto por el autor: el Nuevo Catálogo de la Flora Vascular de Venezuela (Hokche et al. 2008, p. {pag_cat}) cita "
                    f"«{orig_name} {d['autor_fuente']}», que en la WCVP es {'el nombre aceptado' if d['estatus_wcvp_elegido'] == 'Accepted' else 'sinónimo'} "
                    f"de esta especie. La WCVP usa el mismo nombre, con otro autor ({d['autor_wcvp_sin_desempate'] or 'sin autor'}), "
                    f"para {d['especie_sin_desempate'] or 'otro taxón'}; sin el autor, la entrada del Catálogo se habría unido a esa especie.")
            notas_sp = validas_por_acc_id[res["acc_id"]]["notas"]
            if nota not in notas_sp:
                notas_sp.append(nota)

    # FASE 2: Incorporar especies vasculares nativas de Venezuela en WCVP (VEN)
    wcvp_nuevas_agregadas = 0
    wcvp_solo_ids = set()
    if incluir_wcvp_ven_adicionales:
        for pid in sorted(backbone.ven_acc_species_ids):
            if pid in validas_por_acc_id:
                validas_por_acc_id[pid]["fuentes"].add("WCVP / POWO (Kew)")
                continue
            acc = backbone.acc_by_id.get(pid)
            if not acc:
                continue
            validas_por_acc_id[pid] = _crear_entrada(pid, acc)
            validas_por_acc_id[pid]["fuentes"].add("WCVP / POWO (Kew)")
            wcvp_nuevas_agregadas += 1
            wcvp_solo_ids.add(pid)

    # Confirmadas en Venezuela: ya registradas por una fuente curada o la WCVP las da nativas
    # (FASE 2) o introducidas en VEN/VNA. Una colección de herbario solo pasa el filtro
    # neotropical si la especie no está confirmada; una introducida que POWO registra en
    # Venezuela no se descarta por no ser nativa de Sudamérica (p. ej. Pteris vittata).
    confirmadas_ven_ids = (
        set(validas_por_acc_id.keys()) | set(backbone.ven_acc_species_ids) | set(backbone.ven_introduced_ids)
    )

    # FASE 3: Procesar colecciones de herbario (GBIF y PteridoPortal)
    wcvp_enriquecidas_por_gbif = set()
    gbif_nuevas_neotropicales = set()
    gbif_nuevas_cultivadas = set()

    for rec in registros_gbif:
        orig_name = rec["nombre_original"]
        res = backbone.resolver(
            orig_name,
            rec["familia_original"],
            overrides=overrides,
            allow_fuzzy=rec.get("cruce_aproximado", False),  # GBIF exige cruce exacto o curado
            exact_names_set=None,
        )

        if not res["matched"]:
            auditoria_rows.append({
                "fuentes": " | ".join(rec["fuentes"]),
                "nombre_excel": rec["nombre_crudo"],
                "binomio_limpio": orig_name,
                "familia_original": rec["familia_original"],
                "metodo_cruce": res["match_method"],
                "estatus_wcvp": res["wcvp_status"],
                "nombre_emparejado_wcvp": res["matched_name"],
                "nombre_aceptado_powo": "",
                "familia_aceptada_powo": "",
                "powo_id": "",
                "estados": " ".join(rec["estados"]),
                **_cols_correccion(rec),
                "requiere_revision": "SI",
            })
            stats_cruce[res["match_method"]] += 1
            continue

        acc_id = res["acc_id"]
        acc = res["acc"]
        ya_confirmada_ven = acc_id in confirmadas_ven_ids
        es_gbif_cultivada = "cultivad" in (rec.get("estatus_origen") or "").lower()

        if FILTRO_NEOTROPICAL_GBIF_EXCLUSIVAS and not ya_confirmada_ven and not es_gbif_cultivada:
            es_neotropical = acc_id in backbone.sa_carib_native_ids
            cumple_min_reg = rec["n_registros"] >= MIN_REGISTROS_GBIF_EXCLUSIVA

            if not es_neotropical or not cumple_min_reg:
                motivo = (
                    "Fuera de Sudamérica/Caribe (WCVP)"
                    if not es_neotropical
                    else f"Menos de {MIN_REGISTROS_GBIF_EXCLUSIVA} especímenes en la colección"
                )
                gbif_stats[f"excluidas: {motivo}"] += 1
                gbif_excluidas_rows.append({
                    "fuente": " | ".join(rec["fuentes"]),
                    "nombre_gbif": rec["nombre_crudo"],
                    "nombre_aceptado_powo": acc["name"],
                    "familia_powo": acc["family"],
                    "powo_id": acc["powo_id"],
                    "area_geografica_wcvp": acc.get("geographic_area", ""),
                    "registros_gbif": rec["n_registros"],
                    "estados_gbif": " ".join(rec["estados"]),
                    "alt_min_m": rec["alt_min"] if rec["alt_min"] is not None else "",
                    "alt_max_m": rec["alt_max"] if rec["alt_max"] is not None else "",
                    "motivo_exclusion": motivo,
                })
                auditoria_rows.append({
                    "fuentes": " | ".join(rec["fuentes"]),
                    "nombre_excel": rec["nombre_crudo"],
                    "binomio_limpio": orig_name,
                    "familia_original": rec["familia_original"],
                    "metodo_cruce": f"Excluida GBIF ({motivo})",
                    "estatus_wcvp": res["wcvp_status"],
                    "nombre_emparejado_wcvp": res["matched_name"],
                    "nombre_aceptado_powo": acc["name"],
                    "familia_aceptada_powo": acc["family"],
                    "powo_id": acc["powo_id"],
                    "estados": " ".join(rec["estados"]),
                    **_cols_correccion(rec),
                    "requiere_revision": "EXCLUIDA_BIOGEO",
                })
                continue

        auditoria_rows.append({
            "fuentes": " | ".join(rec["fuentes"]),
            "nombre_excel": rec["nombre_crudo"],
            "binomio_limpio": orig_name,
            "familia_original": rec["familia_original"],
            "metodo_cruce": res["match_method"],
            "estatus_wcvp": res["wcvp_status"],
            "nombre_emparejado_wcvp": res["matched_name"],
            "nombre_aceptado_powo": acc["name"],
            "familia_aceptada_powo": acc["family"],
            "powo_id": acc["powo_id"],
            "estados": " ".join(rec["estados"]),
            **_cols_correccion(rec),
            "requiere_revision": (
                "VERIFICAR_ORTOGRAFIA"
                if rec.get("cruce_aproximado") and res["match_method"] not in ("Exacto", "Exacto (desempate por autor)", "Manual (PDF/Curado)")
                else "NO"
            ),
        })

        stats_cruce[f"{res['match_method']} ({res['wcvp_status']})"] += 1
        if acc_id in wcvp_solo_ids and (rec["estados"] or rec["alt_min"] is not None or rec["alt_max"] is not None):
            wcvp_enriquecidas_por_gbif.add(acc_id)
        if not ya_confirmada_ven:
            if es_gbif_cultivada:
                gbif_nuevas_cultivadas.add(acc_id)
                gbif_stats["aceptadas_nuevas_cultivadas"] += 1
            else:
                gbif_nuevas_neotropicales.add(acc_id)
                gbif_stats["aceptadas_nuevas_neotropicales"] += 1
        else:
            gbif_stats["aceptadas_enriquecen_confirmadas"] += 1

        _aplicar_registro(rec, res, acc_id, acc, crear_si_falta=True)

    # FASE 4: Capa de Conservación — Libro Rojo (2020) para especies fuera del Catálogo 2008
    # Solo se aplica si la especie ya existe en los 3 grandes catálogos (Nuevo Catálogo, WCVP-VEN o GBIF).
    lr_sin_respaldo = []
    for rec in registros_solo_lr:
        orig_name = rec["nombre_original"]
        res = backbone.resolver(
            orig_name,
            rec["familia_original"],
            overrides=overrides,
            allow_fuzzy=True,
            exact_names_set=nombres_excel_exactos,
        )

        if not res["matched"]:
            lr_stats["excluidas_sin_cruce_powo"] += 1
            auditoria_lr_rows.append({
                "origen_fila": "Solo Libro Rojo (2020)",
                "nombre_libro_rojo": orig_name,
                "categoria_lr": rec["lr_code"],
                "endemica_lr": rec["end_lr"],
                "estatus_wcvp": res["wcvp_status"],
                "metodo_cruce": res["match_method"],
                "nombre_aceptado_powo": "",
                "resultado_capa_lr": "EXCLUIDA_SIN_CRUCE_POWO",
            })
            auditoria_rows.append({
                "fuentes": "Libro Rojo (2020) [Capa conservación]",
                "nombre_excel": rec["nombre_crudo"],
                "binomio_limpio": orig_name,
                "familia_original": rec["familia_original"],
                "metodo_cruce": res["match_method"],
                "estatus_wcvp": res["wcvp_status"],
                "nombre_emparejado_wcvp": res["matched_name"],
                "nombre_aceptado_powo": "",
                "familia_aceptada_powo": "",
                "powo_id": "",
                "estados": " ".join(rec["estados"]),
                **_cols_correccion(rec),
                "requiere_revision": "SI",
            })
            continue

        acc_id = res["acc_id"]
        acc = res["acc"]
        if acc_id not in validas_por_acc_id:
            lr_stats["excluidas_sin_respaldo_3_catalogos"] += 1
            lr_sin_respaldo.append((orig_name, acc["name"], rec["lr_code"]))
            auditoria_lr_rows.append({
                "origen_fila": "Solo Libro Rojo (2020)",
                "nombre_libro_rojo": orig_name,
                "categoria_lr": rec["lr_code"],
                "endemica_lr": rec["end_lr"],
                "estatus_wcvp": res["wcvp_status"],
                "metodo_cruce": res["match_method"],
                "nombre_aceptado_powo": acc["name"],
                "resultado_capa_lr": "EXCLUIDA_SIN_RESPALDO_FLORISTICO",
            })
            auditoria_rows.append({
                "fuentes": "Libro Rojo (2020) [Capa conservación]",
                "nombre_excel": rec["nombre_crudo"],
                "binomio_limpio": orig_name,
                "familia_original": rec["familia_original"],
                "metodo_cruce": "Excluida (sin respaldo en los 3 catálogos florísticos)",
                "estatus_wcvp": res["wcvp_status"],
                "nombre_emparejado_wcvp": res["matched_name"],
                "nombre_aceptado_powo": acc["name"],
                "familia_aceptada_powo": acc["family"],
                "powo_id": acc["powo_id"],
                "estados": " ".join(rec["estados"]),
                **_cols_correccion(rec),
                "requiere_revision": "EXCLUIDA_SOLO_LR",
            })
            continue

        es_exacto_lr = bool(res["wcvp_status"] == "Accepted" and orig_name.lower() == acc["name"].lower())
        lr_stats["aplicadas_exactas" if es_exacto_lr else f"aplicadas_via_{res['wcvp_status']}"] += 1
        auditoria_lr_rows.append({
            "origen_fila": "Solo Libro Rojo (2020) -> Respaldada en WCVP/GBIF",
            "nombre_libro_rojo": orig_name,
            "categoria_lr": rec["lr_code"],
            "endemica_lr": rec["end_lr"],
            "estatus_wcvp": res["wcvp_status"],
            "metodo_cruce": res["match_method"],
            "nombre_aceptado_powo": acc["name"],
            "resultado_capa_lr": (
                "APLICADA_EXACTA" if es_exacto_lr else f"APLICADA_VIA_{res['wcvp_status'].upper()}"
            ),
        })
        auditoria_rows.append({
            "fuentes": "Libro Rojo (2020) [Capa conservación]",
            "nombre_excel": rec["nombre_crudo"],
            "binomio_limpio": orig_name,
            "familia_original": rec["familia_original"],
            "metodo_cruce": res["match_method"],
            "estatus_wcvp": res["wcvp_status"],
            "nombre_emparejado_wcvp": res["matched_name"],
            "nombre_aceptado_powo": acc["name"],
            "familia_aceptada_powo": acc["family"],
            "powo_id": acc["powo_id"],
            "estados": " ".join(rec["estados"]),
            **_cols_correccion(rec),
            "requiere_revision": "NO" if res["match_method"] in ("Exacto", "Manual (PDF/Curado)") else "VERIFICAR_ORTOGRAFIA",
        })
        _aplicar_registro(rec, res, acc_id, acc, crear_si_falta=False)

    # FASE 5: Confirmación espacial punto-en-polígono (GBIF + PteridoPortal -> Estados)
    resumen_gps, auditoria_gps_rows = enriquecer_estados_por_gps(validas_por_acc_id, backbone, overrides)

    # ==========================================================================
    # RESOLUCIÓN DE ESTATUS BIOGEOGRÁFICO (4 CATEGORÍAS + VETO RESTRICTIVO POWO)
    # ==========================================================================
    lista_validas = sorted(validas_por_acc_id.values(), key=lambda x: (x["family"], x["name"]))
    familias_unicas = sorted({x["family"] for x in lista_validas})
    fam_to_idx = {f: i for i, f in enumerate(familias_unicas)}

    # Solo los grandes catálogos florísticos (sin Libro Rojo como catálogo)
    fuentes_orden_base = ["Nuevo Catálogo (2008)", "WCVP / POWO (Kew)", "GBIF (Herbario)"]
    fuentes_todas = set()
    for x in lista_validas:
        fuentes_todas.update(x["fuentes"])
    # La bibliografía (fuente añadida el 2026-12-06) va al final: los índices srcN de las fuentes
    # anteriores (p. ej. PteridoPortal = src3) no cambian.
    fuentes_extras = sorted(fuentes_todas - set(fuentes_orden_base), key=lambda f: (f == FUENTE_BIBLIOGRAFIA, f))
    fuentes_lista = [f for f in fuentes_orden_base if f in fuentes_todas] + fuentes_extras
    fuente_to_idx = {f: i for i, f in enumerate(fuentes_lista)}

    for x in lista_validas:
        if x["habitos_cand"]:
            x["habito_final"], x["habito_fuente"] = Counter(x["habitos_cand"]).most_common(1)[0][0], 0
        elif classify_functional_habit(x["wcvp_lifeform"]) != "No especificado":
            x["habito_final"], x["habito_fuente"] = classify_functional_habit(x["wcvp_lifeform"], x["family"]), 1
        else:   # ninguna fuente la da: «Palma» si la familia es Arecaceae; si no, «No especificado»
            x["habito_final"], x["habito_fuente"] = classify_functional_habit("", x["family"]), 2

    habitos_unicos = sorted({x["habito_final"] for x in lista_validas})
    hab_to_idx = {h: i for i, h in enumerate(habitos_unicos)}

    acc_id_to_num = {}
    species_payload = []
    validas_csv_rows = []
    bio_counts = Counter()
    vetos_powo_count = 0
    contradice_endemismo = set()     # ids con veto de POWO, para lista_roja_2020 (regla 7)
    notas_cultivada_vna = 0          # cultivadas del Catálogo naturalizadas en VNA según WCVP (nota en ficha)
    estatus_fuera_neotropico = []    # sin estatus WCVP en Venezuela y nativas solo fuera del Neotrópico → introducida
    estatus_por_griis = []           # sin estatus WCVP en Venezuela y exóticas según GRIIS → introducida
    cultivadas_nat = leer_cultivadas_naturalizadas()   # regla 5c
    estatus_por_obra = []            # cultivadas que una obra cita reproduciéndose solas → introducida
    cultivada_catalogo = {}          # powo_id -> [frase del Catálogo, páginas]: nativa/introducida y cultivada
    iucn_otras = {}            # powo_id -> evaluaciones de la UICN de sinónimos con otra categoría
    estatus_por_catalogo = Counter()  # sin estatus WCVP en Venezuela: estatus decidido por el Catálogo impreso
    griis_especies = {}              # powo_id -> [binomio con que la nombra GRIIS, 1 si invasora]
    nativa_ven = {}                  # id -> 1 nativa / 2 introducida en Venezuela (WCVP)
    concepto_nombres = leer_concepto_nombres()   # obras con un concepto más amplio que POWO (solo nota)
    concepto_usados = set()
    notas_equiv = leer_notas_equivalencias()
    nombres_nativos_ven = {v["name"] for v in lista_validas if v.get("acc_id") in backbone.ven_native_ids}

    for idx_num, x in enumerate(lista_validas):
        acc_id = x["acc_id"]
        acc_id_to_num[acc_id] = idx_num

        powo_contradice_endemismo = (
            VETO_POWO_ENDEMISMO
            and (acc_id in backbone.has_wcvp_dist_ids)
            and (acc_id not in backbone.ven_endemic_ids)
        )
        vetada_este = False
        if powo_contradice_endemismo:
            contradice_endemismo.add(idx_num)
        if acc_id in backbone.ven_native_ids:
            nativa_ven[idx_num] = 1
        elif acc_id in backbone.ven_introduced_ids:
            nativa_ven[idx_num] = 2
        if powo_contradice_endemismo:
            if x["end_cat_raw"] == 1 or x["end_lr_raw"] == 1:
                vetos_powo_count += 1
                vetada_este = True
            end_cat_f = 0
            end_lr_f = 0
            end_powo_f = 0
        else:
            end_cat_f = x["end_cat_raw"]
            end_lr_f = x["end_lr_raw"]
            end_powo_f = x["end_powo"]

        # Estatus impreso en el Catálogo (todas las entradas que se unen a la especie): nativa si alguna
        # lo es, si no introducida, si no cultivada (leer_estatus_catalogo).
        clases_cat = {e["clase"] for _, e in x["estatus_catalogo"]}
        clase_cat = next((c for c in ("nativa", "introducida", "cultivada") if c in clases_cat), "")
        posterior = backbone.posteriores.get(acc_id)
        if end_cat_f == 1 or end_lr_f == 1 or end_powo_f == 1:
            bio_status = 0  # Endémica de Venezuela
        elif posterior and posterior["solo_venezuela"]:
            bio_status = 0  # Endémica según la obra que la describe: la WCVP aún no la trae (nombres_posteriores.py)
        elif acc_id in backbone.ven_native_ids:
            bio_status = 1  # Nativa de Venezuela (No Endémica)
        elif acc_id in backbone.ven_introduced_ids:
            bio_status = 2  # Introducida / Naturalizada (WCVP)
        elif clase_cat:
            # La WCVP no la registra en Venezuela: manda el estatus impreso en el Catálogo, por encima de
            # la transcripción de cultivadas y de la marca «cultivado» de GBIF (p. ej. Agave vivipara,
            # «Nativa y cultivada», p. 673). Las reglas (a) y (b) de abajo siguen aplicándose.
            bio_status = {"nativa": 1, "introducida": 2, "cultivada": 3}[clase_cat]
            estatus_por_catalogo[clase_cat] += 1
        elif x["marcado_introducida"]:
            bio_status = 2  # Introducida / Naturalizada
        elif x["marcado_cultivada"]:
            bio_status = 3  # Cultivada
        else:
            bio_status = 1  # Nativa de Venezuela (No Endémica), salvo las dos reglas siguientes
        motivo_estatus = ""
        if bio_status == 1 and acc_id not in backbone.ven_native_ids:
            # La WCVP no registra la especie en Venezuela: «nativa» sería solo el valor por defecto.
            # (a) POWO la da nativa solo fuera de la región neotropical → no puede ser nativa del país.
            # (b) GRIIS Venezuela la registra como exótica. En ambos casos: Introducida / Naturalizada.
            if acc_id in backbone.has_wcvp_dist_ids and acc_id not in backbone.nativa_neotropico_ids:
                bio_status, motivo_estatus = 2, "fuera_neotropico"
                estatus_fuera_neotropico.append(x["name"])
            elif griis_por_acc.get(acc_id):
                bio_status, motivo_estatus = 2, "griis"
                estatus_por_griis.append(x["name"])
        if x["powo_id"] in cultivadas_nat:
            # (c) cultivada según las fuentes del catálogo, pero una obra posterior la cita reproduciéndose sola
            if bio_status != 3 or x["name"] != cultivadas_nat[x["powo_id"]]["especie"]:
                raise SystemExit(f"cultivadas_naturalizadas.csv: {x['name']} ya no figura como cultivada "
                                 f"({BIO_STATUS_LIST[bio_status]}) o cambió de nombre: revisar la fila")
            bio_status, motivo_estatus = 2, "obra"
            estatus_por_obra.append(x["name"])
        if griis_por_acc.get(acc_id):
            gs = griis_por_acc[acc_id]
            griis_especies[x["powo_id"]] = [" / ".join(sorted({g["binomio"] for g in gs})),
                                            int(any(g["invasora"] for g in gs))]

        # «Nativa y cultivada», «Introducida y cultivada»… tal como lo imprime el Catálogo (decisión del
        # autor, 2026-12-08): el estatus sigue siendo nativa / introducida (conteos y filtros), y la ficha
        # dice además «y cultivada», con la frase y la página. Solo si la clase del Catálogo coincide con
        # el estatus publicado y la frase afirma el cultivo (no «posiblemente cultivada», ni «cultivada?»).
        if clase_cat and bio_status in (0, 1, 2) and clase_cat == ("introducida" if bio_status == 2 else "nativa"):
            frases = [(n, e) for n, e in x["estatus_catalogo"] if e["clase"] == clase_cat]
            con_cultivo = [(n, f, e["paginas"]) for n, e in frases for f in e["frases"]
                           if re.search(r"(?<!posiblemente )(?<!probablemente )cultivad[ao](?!\?)", f, re.I)]
            if con_cultivo:
                cultivada_catalogo[x["powo_id"]] = [
                    " / ".join(dict.fromkeys(f for _, f, _ in con_cultivo)),
                    sorted({p for _, _, ps in con_cultivo for p in ps})]

        bio_counts[BIO_STATUS_LIST[bio_status]] += 1

        lr_sorted = sorted(x["lr_codes"], key=lambda c: PRIORIDAD_LR.get(c, 99))
        lr_code = lr_sorted[0] if lr_sorted else "NE"
        lr_extra = ",".join(lr_sorted[1:]) if len(lr_sorted) > 1 else ""
        lr_trace = construir_trazabilidad_lr(x["name"], x["lr_orig_entries"])

        best_iucn, otras_iucn = elegir_evaluacion_iucn(x["name"], x["nombres_para_iucn"], lookup_iucn)
        if otras_iucn:
            iucn_otras[x["powo_id"]] = otras_iucn

        iu_code = best_iucn["c"] if best_iucn else "NE"
        iu_acc = best_iucn["n"] if best_iucn else ""
        iu_tipo = best_iucn["t"] if best_iucn else ""
        iu_url = best_iucn["u"] if best_iucn else ""
        iu_vern = best_iucn["v"] if best_iucn else ""

        amn, amx = conjugar_rango_altitud(x["pares_alt"])
        ests = sorted(x["estados"])
        notas_list = list(x["notas"])
        # Cultivada según el Catálogo, pero WCVP la registra introducida (naturalizada) SOLO en las
        # Antillas Venezolanas: POWO manda (Introducida / Naturalizada) y la ficha lo explica
        # (decisión del autor, 2026-12-01).
        cultivada_cat = (clase_cat == "cultivada" if clase_cat
                         else x["marcado_cultivada"] and not x["marcado_introducida"])
        if (bio_status == 2 and cultivada_cat and acc_id in backbone.ven_introduced_ids
                and backbone.introducida_en.get(acc_id) == {"VNA"}):
            notas_list.append("Estatus: el Nuevo Catálogo de la Flora Vascular de Venezuela (Hokche et al. 2008) la da como cultivada; POWO/WCVP la "
                              "registra como introducida (naturalizada) en las Antillas Venezolanas. Siguiendo a POWO, "
                              "figura como Introducida / Naturalizada.")
            notas_cultivada_vna += 1
        if motivo_estatus:
            fuente_txt = "el Nuevo Catálogo de la Flora Vascular de Venezuela (Hokche et al. 2008)" if "Nuevo Catálogo (2008)" in x["fuentes"] else "sus fuentes"
            gs = griis_por_acc.get(acc_id, [])
            griis_txt = (f" GRIIS Venezuela (Pagad {griis_cita['anio']}) la registra como especie exótica"
                         f"{' e invasora' if any(g['invasora'] for g in gs) else ''}." if gs else "")
            if motivo_estatus == "obra":
                notas_list.append(frase_cultivada_naturalizada(cultivadas_nat[x["powo_id"]]))
            elif motivo_estatus == "fuera_neotropico":
                notas_list.append(
                    "Estatus: POWO/WCVP la da como nativa solo fuera de la región neotropical y no la registra en "
                    f"Venezuela; según POWO no puede ser nativa del país.{griis_txt} Figura como Introducida / "
                    f"Naturalizada; su presencia en Venezuela se apoya en {fuente_txt}. También puede ser que "
                    "en Venezuela el nombre se haya aplicado a otra especie: hay que revisar los ejemplares.")
            else:
                notas_list.append(
                    f"Estatus: POWO/WCVP no registra esta especie en Venezuela.{griis_txt} Siguiendo a GRIIS, figura "
                    "como Introducida / Naturalizada.")
        if x["name"] in concepto_nombres:
            notas_list.append(frase_concepto(concepto_nombres[x["name"]], nombres_nativos_ven))
            concepto_usados.add(x["name"])
        if x["name"] in notas_equiv:
            notas_list.append(notas_equiv[x["name"]])
        # Especies con veto: la nota la escribe scripts/notas_endemismo.py (obra, página y áreas WCVP)
        nota = " | ".join(notas_list)
        src_idxs = sorted(fuente_to_idx[f] for f in x["fuentes"] if f in fuente_to_idx)
        syn_names = sorted(set(x["sinonimos_nombres"]))

        if len(x["componentes"]) > 1:
            fusiones_detalle.append((x["name"], x["componentes"], ests, (amn, amx)))

        # 0:id, 1:fam_idx, 2:genero, 3:nombre_aceptado, 4:hab_idx,
        # 5:end_cat, 6:end_lr, 7:lr_code, 8:lr_extra, 9:iu_code,
        # 10:iu_acc, 11:iu_tipo, 12:iu_url, 13:amn, 14:amx, 15:ests,
        # 16:nota, 17:clado_id, 18:iu_vern,
        # 19:powo_id, 20:src_idxs, 21:end_powo, 22:syn_count, 23:bio_status,
        # 24:lr_trace, 25:autor del nombre aceptado según la WCVP (taxon_authors; POWO manda),
        # 26:fuente de la forma de vida (0 Nuevo Catálogo, 1 WCVP, 2 ninguna: deducida de la familia o sin dato)
        species_payload.append([
            idx_num,
            fam_to_idx[x["family"]],
            x["genus"],
            x["name"],
            hab_to_idx[x["habito_final"]],
            end_cat_f,
            end_lr_f,
            lr_code,
            lr_extra,
            iu_code,
            iu_acc,
            iu_tipo,
            iu_url,
            amn,
            amx,
            ests,
            nota,
            x["clado_id"],
            iu_vern,
            x["powo_id"],
            src_idxs,
            end_powo_f,
            len(syn_names),
            bio_status,
            lr_trace,
            backbone.acc_by_id.get(x["acc_id"], {}).get("authors", ""),
            x["habito_fuente"],
        ])

        validas_csv_rows.append({
            "id": idx_num,
            "powo_id": x["powo_id"],
            "familia": x["family"],
            "genero": x["genus"],
            "nombre_cientifico_aceptado": x["name"],
            "autor_wcvp": backbone.acc_by_id.get(x["acc_id"], {}).get("authors", ""),
            "estatus_taxonomico": "Aceptado (POWO)",
            "estatus_biogeografico": BIO_STATUS_LIST[bio_status],
            "clado": grupos_plantas.GRUPOS[x["clado_id"]],
            "forma_de_vida": x["habito_final"],
            "fuente_forma_de_vida": ("Nuevo Catálogo (2008)", "WCVP", "")[x["habito_fuente"]],
            "fuentes": " | ".join(fuentes_lista[i] for i in src_idxs),
            "endemica_catalogo_2008": end_cat_f,
            "endemica_libro_rojo_2020": end_lr_f,
            "endemica_powo_ven": end_powo_f,
            "endemismo_vetado_por_powo": 1 if vetada_este else 0,
            "_end_cat_excel": x["end_cat_raw"],   # para recalcular el veto tras la lista del Libro Rojo
            "libro_rojo_2020": lr_code,
            "trazabilidad_libro_rojo": lr_trace,
            "iucn_red_list": iu_code,
            "alt_min_m": amn if amn is not None else "",
            "alt_max_m": amx if amx is not None else "",
            "estados": " ".join(ests),
            "sinonimos_vinculados": "; ".join(syn_names),
        })

    syn_agrupados = {}
    for s in sinonimos_crudos:
        if s["acc_id"] not in acc_id_to_num:
            continue
        acc_num = acc_id_to_num[s["acc_id"]]
        k = (s["syn_name"].lower(), acc_num)
        if k not in syn_agrupados:
            syn_agrupados[k] = {
                "syn_name": s["syn_name"],
                "acc_num": acc_num,
                "acc_id": s["acc_id"],
                "status_label": s["status_label"],
                "match_method": s["match_method"],
                "fuentes": set(s["fuentes"]),
                "orig_family": s["orig_family"],
            }
        else:
            syn_agrupados[k]["fuentes"].update(s["fuentes"])

    def autor_wcvp_sinonimo(nombre, acc_id):
        """Autor según la WCVP del registro de este nombre que lleva a la especie aceptada. Solo si el
        nombre de la fuente es exactamente un nombre de la WCVP (una variante ortográfica no tiene autor
        propio) y si los registros que llevan a la especie coinciden en el autor; si no, vacío."""
        n = nombre.strip().lower()
        autores = {backbone.autores_pid.get(c[0], "") for c in backbone.cands_by_name.get(n, [])
                   if c[5].strip().lower() == n
                   and (c[0] == acc_id or (c[4] and backbone._rollup_to_species(c[4])[0] == acc_id))}
        return autores.pop() if len(autores) == 1 else ""

    synonyms_payload = []
    sinonimos_csv_rows = []
    for item in sorted(syn_agrupados.values(), key=lambda z: (z["syn_name"], z["acc_num"])):
        src_idxs = sorted(fuente_to_idx[f] for f in item["fuentes"] if f in fuente_to_idx)
        acc_sp = lista_validas[item["acc_num"]]
        # Un nombre no es sinónimo de sí mismo: el cruce pasó por un registro ilegítimo del mismo nombre
        # (Lecythis ollaria). Con otro autor es un homónimo y sí se muestra.
        if item["syn_name"] == acc_sp["name"] and not autor_wcvp_sinonimo(item["syn_name"], item["acc_id"]):
            continue
        synonyms_payload.append([
            item["syn_name"],
            item["acc_num"],
            item["status_label"],
            src_idxs,
            item["orig_family"],
            autor_wcvp_sinonimo(item["syn_name"], item["acc_id"]),
        ])
        sinonimos_csv_rows.append({
            "nombre_sinonimo": item["syn_name"],
            "autor_wcvp": synonyms_payload[-1][5],
            "estatus_taxonomico": item["status_label"],
            "metodo_cruce": item["match_method"],
            "familia_original": item["orig_family"],
            "nombre_aceptado_powo": acc_sp["name"],
            "familia_aceptada_powo": acc_sp["family"],
            "powo_id_aceptado": acc_sp["powo_id"],
            "fuentes": " | ".join(fuentes_lista[i] for i in src_idxs),
        })

    sin_uso = set(concepto_nombres) - concepto_usados
    if sin_uso:
        raise SystemExit(f"concepto_nombres_obras.csv: nombres que no están en flora.json: {sorted(sin_uso)}")
    print(f"  - Notas de concepto del nombre (concepto_nombres_obras.csv): {len(concepto_usados)}")

    payload = {
        "meta": {
            "total": len(species_payload),
            "total_synonyms": len(synonyms_payload),
            "wcvp_reconciled": True,
            "gbif_neotropical_filter": FILTRO_NEOTROPICAL_GBIF_EXCLUSIVAS,
            "gbif_min_records_exclusive": MIN_REGISTROS_GBIF_EXCLUSIVA,
            "powo_veto_endemismo": VETO_POWO_ENDEMISMO,
            "gps_state_enrichment": resumen_gps["activo"],
            "iucn_cargada": bool(lookup_iucn),
            "iucn_version": fecha_iucn,   # fecha de descarga (AAAA-MM-DD), no la versión
            # Versión de la Lista Roja cargada, de la cita de su eml.xml (config.js → REFS.iucn)
            "iucn_lista": cita_iucn,
            # powo_id → [[nombre evaluado, categoría, enlace]]: la UICN evaluó además un sinónimo, con otra categoría
            "iucn_otras": iucn_otras,
            "familias": familias_unicas,
            "habitos": habitos_unicos,
            "clados": grupos_plantas.GRUPOS,
            "bio_statuses": BIO_STATUS_LIST,
            # Área de territorio.ZONA_CERCANA: la ficha dice si POWO da nativa cerca una especie que no registra en Venezuela
            "zona_cercana": {"codigos": sorted(ZONA_CERCANA), "nombres": sorted(nombre_area(c, c) for c in ZONA_CERCANA)},
            "fuentes": fuentes_lista,
            # Especies publicadas después de la copia de la WCVP (nombres_posteriores.py): powo_id → datos para la ficha
            "nombres_posteriores": {"wcvp_fecha": nombres_posteriores.fecha_wcvp(ruta_wcvp), "especies": {
                x["powo_id"]: nombres_posteriores.para_web(backbone.posteriores[x["acc_id"]])
                for x in lista_validas if x["acc_id"] in backbone.posteriores}},
            # Correcciones revisadas aplicadas al Excel base (detalle en
            # data-curacion/correcciones_catalogo_aplicadas.csv)
            "correcciones_catalogo": dict(Counter(r["resultado"] for r in INFORME_CORRECCIONES_CATALOGO)),
            # GRIIS Venezuela (config.js → REFS.griis; huecos {griis_anio}, {griis_version}, {griis_url},
            # {griis_fecha}): especies cruzadas por powo_id → [nombre en GRIIS, 1 si invasora]
            # Nativas o introducidas que el Catálogo da además como cultivadas («Nativa y cultivada»,
            # «Introducida y cultivada»…): powo_id -> [frase impresa, páginas] (config.js → ESTATUS_CULTIVADA)
            "cultivada_catalogo": cultivada_catalogo,
            "griis": {**griis_cita, "vasculares": len(griis_regs),
                      "invasoras": sum(g["invasora"] for g in griis_regs),
                      "cruzadas_flora": len(griis_especies),
                      "estatus_por_griis": sorted(estatus_por_griis),
                      "estatus_fuera_neotropico": sorted(estatus_fuera_neotropico),
                      "especies": griis_especies},
        },
        "species": species_payload,
        "synonyms": synonyms_payload,
    }

    # Sello de coherencia de ids: lo copian todos los archivos derivados (scripts/flora_hash.py)
    from flora_hash import flora_hash
    payload["meta"]["flora_hash"] = flora_hash(payload)

    # Categoría del Libro Rojo 2020 desde la lista completa publicada (ver regla 4)
    import lista_roja_2020
    stats_lista_lr = lista_roja_2020.aplicar(payload, contradice_endemismo=contradice_endemismo, nativa_ven=nativa_ven)
    # mega_flora_venezuela_valida.csv se arma antes de aplicar la lista: se actualiza aquí con lo que la lista
    # cambió (categoría, trazabilidad, endemismo del Libro Rojo y estatus biogeográfico), para que el CSV
    # publicado diga lo mismo que flora.json. El veto de POWO se recalcula con el «*» de la lista publicada
    # (las columnas del Libro Rojo del Excel no se usan).
    estrella_lr = payload.get("_endemica_libro", {})
    for fila, a in zip(validas_csv_rows, payload["species"]):
        assert fila["id"] == a[lista_roja_2020.I_ID]
        end_cat_excel = fila.pop("_end_cat_excel")
        fila["libro_rojo_2020"] = a[lista_roja_2020.I_LR] or "NE"
        fila["trazabilidad_libro_rojo"] = a[lista_roja_2020.I_LR_TRACE]
        fila["endemica_libro_rojo_2020"] = a[lista_roja_2020.I_END_LR]
        fila["estatus_biogeografico"] = BIO_STATUS_LIST[a[lista_roja_2020.I_BIO]]
        fila["endemismo_vetado_por_powo"] = int(a[0] in contradice_endemismo and (end_cat_excel == 1 or a[0] in estrella_lr))
    # Endemismo que POWO contradice: nota con la obra, la página y las áreas WCVP (POWO manda)
    import notas_endemismo
    notas_endemismo.aplicar(payload, contradice_endemismo)

    os.makedirs(os.path.dirname(SALIDA_JSON), exist_ok=True)
    with open(SALIDA_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    os.makedirs(CARPETA_CURACION, exist_ok=True)
    pd.DataFrame(auditoria_rows).to_csv(
        os.path.join(CARPETA_CURACION, "auditoria_taxonomia.csv"), index=False, encoding="utf-8-sig"
    )
    # Regla 8: homónimos de la WCVP resueltos por el autor de la fuente (solo los que cambian la especie)
    cols_hom = ["fuente", "nombre", "pagina", "autor_fuente", "autor_wcvp_elegido", "estatus_wcvp_elegido",
                "especie_asignada", "powo_asignado", "autor_wcvp_sin_desempate", "especie_sin_desempate",
                "powo_sin_desempate"]
    pd.DataFrame(HOMONIMOS_DESEMPATADOS, columns=cols_hom).sort_values(["nombre", "pagina"]).to_csv(
        os.path.join(CARPETA_CURACION, "homonimos_desempatados.csv"), index=False, encoding="utf-8-sig"
    )
    print(f"Homónimos de la WCVP resueltos por el autor del Catálogo (regla 8): {len(HOMONIMOS_DESEMPATADOS)}")
    if INFORME_CORRECCIONES_CATALOGO:
        pd.DataFrame(INFORME_CORRECCIONES_CATALOGO).to_csv(
            ARCHIVO_INFORME_CORRECCIONES, index=False, encoding="utf-8-sig"
        )
        resumen_corr = Counter(r["resultado"] for r in INFORME_CORRECCIONES_CATALOGO)
        print(f"Correcciones del Catálogo: {dict(resumen_corr)}")
        no_aplicadas = [r for r in INFORME_CORRECCIONES_CATALOGO
                        if r["resultado"] not in ("aplicada", "pendiente (aplicar=no)")]
        for r in no_aplicadas:
            print(f"  [AVISO] {r['id']} {r['especie_excel']}: {r['resultado']} "
                  "(¿el Excel ya se corrigió o cambió? revisa correcciones_catalogo.csv)")
    if FAMILIAS_ADICIONALES_CORREGIDAS:
        ruta_fam = os.path.join(CARPETA_CURACION, "familias_fuentes_adicionales_corregidas.csv")
        pd.DataFrame(FAMILIAS_ADICIONALES_CORREGIDAS, columns=["archivo", "nombre", "familia_fuente", "familia_catalogo"]
                     ).to_csv(ruta_fam, index=False, encoding="utf-8-sig")
        print(f"Familias corregidas con el Catálogo en fuentes adicionales: {len(FAMILIAS_ADICIONALES_CORREGIDAS)} "
              f"(detalle en {os.path.relpath(ruta_fam, BASE_DIR)})")
    pd.DataFrame(auditoria_lr_rows).to_csv(
        os.path.join(CARPETA_CURACION, "auditoria_libro_rojo.csv"), index=False, encoding="utf-8-sig"
    )
    pd.DataFrame([{"sigla_original": o, "siglas_resultado": r, "celda_original": c, "veces": n}
                  for (o, r, c), n in sorted(SIGLAS_NORMALIZADAS.items())],
                 columns=["sigla_original", "siglas_resultado", "celda_original", "veces"]).to_csv(
        os.path.join(CARPETA_CURACION, "siglas_estados_normalizadas.csv"), index=False, encoding="utf-8-sig")
    if SIGLAS_NORMALIZADAS:
        print(f"Siglas de estado normalizadas: {sum(SIGLAS_NORMALIZADAS.values())} "
              "(detalle en data-curacion/siglas_estados_normalizadas.csv)")
    pd.DataFrame(validas_csv_rows).to_csv(
        os.path.join(CARPETA_CURACION, "mega_flora_venezuela_valida.csv"), index=False, encoding="utf-8-sig"
    )
    pd.DataFrame(sinonimos_csv_rows).to_csv(
        os.path.join(CARPETA_CURACION, "mega_flora_sinonimos.csv"), index=False, encoding="utf-8-sig"
    )
    if gbif_excluidas_rows:
        pd.DataFrame(gbif_excluidas_rows).to_csv(
            os.path.join(CARPETA_CURACION, "gbif_excluidas_filtro_biogeo.csv"), index=False, encoding="utf-8-sig"
        )
    if auditoria_gps_rows:
        pd.DataFrame(auditoria_gps_rows).to_csv(
            os.path.join(CARPETA_CURACION, "auditoria_estados_gps.csv"), index=False, encoding="utf-8-sig"
        )

    size_mb = os.path.getsize(SALIDA_JSON) / (1024 * 1024)
    print("\n================ RESUMEN DE COMPILACIÓN POWO (v4.1 — Catálogos + Conservación + GPS Estados) ================")
    print(f"Registros crudos procesados: {len(registros_crudos):,}")
    for k, v in stats_cruce.most_common():
        print(f"  - {k:44s}: {v:,}")

    print("\nCapa de Conservación — Libro Rojo de Venezuela (2020):")
    for k, v in lr_stats.most_common():
        print(f"  - {k:44s}: {v:,}")
    print("  Lista roja publicada (pp. 81-127), aplicada sobre la capa anterior:")
    for k, v in sorted(stats_lista_lr.items(), key=lambda kv: -kv[1]):
        if not k.startswith("cambio_"):
            print(f"  - {k:44s}: {v:,}")
    if lr_sin_respaldo:
        print(f"  - Excluidas por no figurar en los 3 catálogos florísticos ({len(lr_sin_respaldo)}):")
        for orig, acc_n, cat in lr_sin_respaldo:
            print(f"      * {orig} (POWO: {acc_n}) [{cat}]")

    if resumen_gps["activo"]:
        print("\nConfirmación espacial de estados (Shapely punto-en-polígono):")
        print(f"  - Polígonos indexados ({os.path.basename(GEOJSON_ESTADOS_PATH)}) : {resumen_gps['poligonos_indexados']:,}")
        print(f"  - Especies válidas con coordenadas GPS verificadas             : {resumen_gps['especies_con_gps']:,}")
        print(f"  - Especies con al menos 1 estado nuevo confirmado por GPS      : {resumen_gps['especies_enriquecidas']:,}")
        print(f"  - Especies rescatadas (sin estado previo -> con estado GPS)    : {resumen_gps['especies_sin_estado_rescatadas']:,}")
        print(f"  - Total nuevos pares especie-estado confirmados                : {resumen_gps['pares_estado_agregados']:,}")

    print("\nDistribución por Estatus Biogeográfico (4 categorías):")
    for label in BIO_STATUS_LIST:
        print(f"  - {label:36s}: {bio_counts[label]:,}")
    print(f"  - Endemismos nacionales vetados por POWO (presentes fuera de VEN): {vetos_powo_count:,}")
    print(f"  - Cultivadas del Catálogo naturalizadas en las Antillas Venezolanas (WCVP), con nota: {notas_cultivada_vna:,}")
    print(f"  - Nativas / introducidas que el Catálogo da además como cultivadas (ficha «… y cultivada»): "
          f"{len(cultivada_catalogo):,}")
    print(f"  - Sin estatus WCVP en VEN, estatus del Catálogo impreso (catalogo_2008_estatus.csv): "
          f"{dict(estatus_por_catalogo)} (antes de las reglas (a) y (b))")
    print(f"  - Sin estatus WCVP en VEN y nativas solo fuera del Neotrópico -> Introducida, con nota: {len(estatus_fuera_neotropico):,}")
    print(f"  - Sin estatus WCVP en VEN y exóticas según GRIIS -> Introducida, con nota: {len(estatus_por_griis):,} {estatus_por_griis}")
    if len(estatus_por_obra) != len(cultivadas_nat):
        raise SystemExit(f"cultivadas_naturalizadas.csv: especies que no están en el catálogo: "
                         f"{sorted({r['especie'] for r in cultivadas_nat.values()} - set(estatus_por_obra))}")
    print(f"  - Cultivadas que una obra cita reproduciéndose solas -> Introducida, con nota: {len(estatus_por_obra):,}")
    print(f"  - GRIIS Venezuela: {len(griis_regs)} vasculares, {len(griis_especies)} en flora.json, "
          f"{sum(v[1] for v in griis_especies.values())} invasoras en flora.json; sin cruce WCVP: {len(griis_sin_cruce)}")

    if registros_gbif:
        print("\nControl biogeográfico de las colecciones de herbario (GBIF y PteridoPortal):")
        print(f"  - Especies WCVP-VEN enriquecidas con GBIF                      : {len(wcvp_enriquecidas_por_gbif):,}")
        print(f"  - Nuevas exclusivas de GBIF silvestres (Sudamérica/Caribe)     : {len(gbif_nuevas_neotropicales):,}")
        print(f"  - Nuevas exclusivas de GBIF etiquetadas como Cultivadas        : {len(gbif_nuevas_cultivadas):,}")
        for gk, gv in gbif_stats.most_common():
            if gk.startswith("excluidas:"):
                print(f"  - Filas GBIF {gk:52s}: {gv:,}")

    print(f"\nEspecies fusionadas (2+ registros -> 1 válida): {len(fusiones_detalle):,}")
    print(f"TOTAL ESPECIES VASCULARES VÁLIDAS ÚNICAS (POWO Accepted): {len(species_payload):,}")
    print(f"TOTAL SINÓNIMOS VINCULADOS (excluidos de conteos): {len(synonyms_payload):,}")
    print(f"Familias válidas: {len(familias_unicas):,} | Catálogos florísticos: {fuentes_lista}")
    print(f"IUCN cargada: {bool(lookup_iucn)} (versión {cita_iucn.get('version', '—')}, descargada el {fecha_iucn})")
    print(f"Archivo web generado: {SALIDA_JSON} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    construir_json_web(incluir_wcvp_ven_adicionales=True)