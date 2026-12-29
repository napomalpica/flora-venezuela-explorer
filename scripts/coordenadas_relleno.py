"""
coordenadas_relleno.py
======================
Coordenadas de relleno de GBIF: el centro del país o de un estado asignado a ejemplares de
herbario cuya localidad no dice nada más preciso. No son lugares de colecta y no deben contar
como punto GPS (decisión del autor, 2026-12-03).

Origen del problema (descarga GBIF.org, 22 nov. 2026, DOI 10.15468/dl.ap459n):
  - 7,0758 / −65,9119: 26.447 ejemplares del Field Museum (F) de 5.391 especies, con localidad
    «Venezuela»: el centro del país. Cae en Bolívar y atribuía a ese estado miles de especies.
  - 7,122449 / −66,169564: 1.395 ejemplares del NHMUK de 725 especies, sin localidad.
  - 6,3333 / −63,5 (Bolívar), 3,5 / −66,0 (Amazonas) y los centros de otros 14 estados: ejemplares
    del Field Museum con localidad «Bolívar», «Amazonas», «Mérida»…

  - 8,0 / −66,0 y 8,001871 / −66,110932 (2026-12-29): grados enteros del país, que caen en Guárico, con
    ejemplares sin localidad (HIFP, AK, TRIN, VT) o de Mérida, Capacho, Caracas y Puerto Cabello (GOET).
    Leídas todas sus etiquetas, ninguna es de Guárico; Espino (7,983 / −66,033) queda fuera del radio.

Regla (la aplican procesar_gbif.py, generar_ocurrencias_gps.py, build_web_data.py y
procesar_ecosistemas.py, siempre con este módulo):
  1. Localidad que solo nombra el país («Venezuela»)            -> coordenada de relleno.
  2. Localidad que solo nombra un estado («Bolívar», «Edo. Mérida») -> coordenada de relleno.
  3. Coordenada repetida en ≥ MIN_REGISTROS registros, de los que ≥ MIN_FRACCION tienen la
     localidad vacía o solo administrativa (país o estado)      -> todos sus registros son de relleno.
  4. Coordenada a ≤ RADIO_CENTRO_KM de uno de los CENTROS_PAIS (el mismo centro con otros decimales:
     CJBG, 7,1225 / −66,16944, 127 ejemplares; FSU, 20; 2026-12-24) -> coordenada de relleno. El estado
     del registro («Bolivar State» en CJBG) sale de esa coordenada: solo vale el que nombre la localidad.
     Un estado distinto del que contiene el centro (Táchira, Aragua en 8,0 / −66,0) sí es de la etiqueta.
Un registro de relleno:
  - no cuenta como punto GPS («GPS · GBIF») ni da altitud (el DEM de un centroide no dice nada);
  - cuenta para un estado («Herbario · GBIF») solo si el propio registro nombra ese estado
    (stateProvince o localidad) y la coordenada cae dentro de él;
  - sigue contando como ejemplar de la especie en Venezuela (la presencia nacional es un dato real).
No se excluye toda localidad vacía: son miles de ejemplares de muchos herbarios con coordenadas
que pueden ser buenas.
"""

import collections
import csv
import io
import json
import math
import os
import re
import unicodedata
import zipfile

import leer_gbif  # lectura única de GBIF (TSV sin comillas)

MIN_REGISTROS = 100     # decisión del autor (2026-12-03)
MIN_FRACCION = 0.80     # decisión del autor (2026-12-03)
# (latitud, longitud, estado en el que cae)
CENTROS_PAIS = ((7.0758, -65.9119, "BO"), (7.122449, -66.169564, "BO"),   # centros de Venezuela que usan F y NHMUK
                (8.0, -66.0, "GU"), (8.001871, -66.110932, "GU"))         # en grados enteros: GOET, AK, HIFP, TRIN…
RADIO_CENTRO_KM = 2.5
DECIMALES_CLAVE = 4     # misma coordenada = iguales a 4 decimales (~11 m)

# Nombre normalizado -> sigla del Nuevo Catálogo (2008). DF = antiguo Distrito Federal
# (Distrito Capital + La Guaira/Vargas), como en el resto del pipeline.
ESTADOS = {
    "amazonas": "AM", "anzoategui": "AN", "apure": "AP", "aragua": "AR", "barinas": "BA",
    "bolivar": "BO", "carabobo": "CA", "cojedes": "CO", "delta amacuro": "DA",
    "dependencias federales": "DE", "distrito federal": "DF", "distrito capital": "DF",
    "vargas": "DF", "la guaira": "DF", "falcon": "FA", "guarico": "GU", "lara": "LA",
    "merida": "ME", "miranda": "MI", "monagas": "MO", "nueva esparta": "NE",
    "portuguesa": "PO", "sucre": "SU", "tachira": "TA", "trujillo": "TR", "yaracuy": "YA",
    "zulia": "ZU",
}
# Palabras que acompañan a un nombre administrativo sin añadir precisión («Estado Bolívar»,
# «Territorio Federal Amazonas», «State of Mérida», «Venezuela: Bolívar»).
PALABRAS_ADMIN = {"estado", "edo", "state", "of", "territorio", "terr", "federal", "tf", "t", "f",
                  "departamento", "dept", "republica", "bolivariana", "de", "del", "la", "venezuela"}


def _norm(texto):
    t = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z ]+", " ", t).split())


def localidad_administrativa(localidad):
    """'vacia' | 'pais' | sigla del estado | None (la localidad dice algo más preciso).

    Es administrativa si, quitado el nombre de un estado, solo quedan palabras de PALABRAS_ADMIN."""
    t = _norm(localidad)
    if not t:
        return "vacia"
    tokens = t.split()
    for nombre, sigla in ESTADOS.items():
        partes = nombre.split()
        for i in range(len(tokens) - len(partes) + 1):
            if tokens[i:i + len(partes)] == partes:
                resto = tokens[:i] + tokens[i + len(partes):]
                if all(x in PALABRAS_ADMIN for x in resto):
                    return sigla
    if "venezuela" in tokens and all(x in PALABRAS_ADMIN for x in tokens):
        return "pais"
    return None


def centro_del_pais(lat, lon):
    """Sigla del estado en el que cae el centro del país si la coordenada está a ≤ RADIO_CENTRO_KM de él
    (regla 4); None si no lo está."""
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return None
    return next((sigla for a, o, sigla in CENTROS_PAIS
                 if math.hypot((lat - a) * 110.6, (lon - o) * 111.3 * math.cos(math.radians(a))) <= RADIO_CENTRO_KM), None)


def estado_declarado(row):
    """Sigla del estado que nombra el propio registro (stateProvince o localidad), o None."""
    del_centro = centro_del_pais(row.get("decimalLatitude"), row.get("decimalLongitude"))
    for campo in ("stateProvince", "locality"):
        a = localidad_administrativa(row.get(campo))
        if campo == "stateProvince" and del_centro and a == del_centro:
            continue   # el estado del registro se dedujo del centroide
        if a not in (None, "vacia", "pais"):
            return a
    return None


def clave(lat, lon):
    return (round(lat, DECIMALES_CLAVE), round(lon, DECIMALES_CLAVE))


def detectar_coordenadas(ruta_zip, interno=None, fuente="gbif"):
    """Coordenadas de relleno por la regla 3, con un resumen por coordenada para la auditoría.

    El resultado se guarda junto a la descarga (data-fuentes/adicionales/coordenadas_relleno.json)
    y se reutiliza mientras la descarga y los umbrales sean los mismos."""
    st = os.stat(ruta_zip)
    firma = [fuente, os.path.basename(str(ruta_zip)), st.st_size, int(st.st_mtime), interno, MIN_REGISTROS, MIN_FRACCION,
             DECIMALES_CLAVE, sorted(PALABRAS_ADMIN), sorted(leer_gbif.fuera_de_venezuela())]
    # Caché por fuente: GBIF y PteridoPortal (desde el 2026-12-12) se evalúan por separado
    cache = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data-fuentes", "adicionales",
                         "coordenadas_relleno.json" if fuente == "gbif" else f"coordenadas_relleno_{fuente}.json")
    try:
        with open(cache, encoding="utf-8") as f:
            guardado = json.load(f)
        if guardado.get("firma") == firma:
            return {tuple(json.loads(k)): v for k, v in guardado["relleno"].items()}
    except (OSError, ValueError, KeyError):
        pass
    relleno = _detectar(ruta_zip, interno, fuente)
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    with open(cache, "w", encoding="utf-8") as f:
        json.dump({"firma": firma, "relleno": {json.dumps(list(k)): v for k, v in relleno.items()}}, f, ensure_ascii=False)
    return relleno


def _detectar(ruta_zip, interno, fuente="gbif"):
    total = collections.Counter()
    admin = collections.Counter()
    especies = collections.defaultdict(set)
    instituciones = collections.defaultdict(collections.Counter)
    localidades = collections.defaultdict(collections.Counter)
    for row in leer_gbif.filas_zip(ruta_zip, interno, fuente, validar=False):
        try:
            k = clave(float(row.get("decimalLatitude")), float(row.get("decimalLongitude")))
        except (TypeError, ValueError):
            continue
        total[k] += 1
        if localidad_administrativa(row.get("locality")) is not None:
            admin[k] += 1
        especies[k].add(row.get("species") or "")
        instituciones[k][row.get("institutionCode") or "(sin código)"] += 1
        localidades[k][(row.get("locality") or "(vacía)")[:40]] += 1
    relleno = {}
    for k, n in total.items():
        if n >= MIN_REGISTROS and admin[k] / n >= MIN_FRACCION:
            relleno[k] = {
                "registros": n, "especies": len(especies[k]),
                "fraccion_localidad_administrativa": round(admin[k] / n, 3),
                "instituciones": "; ".join(f"{i} ({c})" for i, c in instituciones[k].most_common(3)),
                "localidades": "; ".join(f"{l} ({c})" for l, c in localidades[k].most_common(3)),
            }
    return relleno


def motivo(row, lat, lon, relleno):
    """Motivo por el que la coordenada del registro es de relleno, o None si es un lugar de colecta."""
    a = localidad_administrativa(row.get("locality"))
    if a == "pais":
        return "localidad_solo_pais"
    if a not in (None, "vacia"):
        return "localidad_solo_estado"
    if clave(lat, lon) in relleno:
        return "coordenada_repetida_sin_localidad"
    if centro_del_pais(lat, lon):
        return "centro_del_pais"
    return None


def escribir_auditoria(ruta_csv, relleno, por_motivo):
    """data-curacion/coordenadas_relleno.csv: coordenadas de la regla 3 y recuento por motivo."""
    with open(ruta_csv, "w", encoding="utf-8", newline="") as f:
        f.write("# Coordenadas de relleno de GBIF (scripts/coordenadas_relleno.py). Generado: no editar.\n")
        f.write(f"# Regla 3: coordenada con >= {MIN_REGISTROS} registros y >= {MIN_FRACCION:.0%} con localidad "
                "vacía o que solo nombra el país o un estado.\n")
        f.write("# Registros excluidos por motivo: "
                + "; ".join(f"{m} = {n}" for m, n in sorted(por_motivo.items())) + "\n")
        w = csv.writer(f)
        w.writerow(["lat", "lon", "registros", "especies", "fraccion_localidad_administrativa",
                    "instituciones", "localidades"])
        for (lat, lon), d in sorted(relleno.items(), key=lambda x: -x[1]["registros"]):
            w.writerow([lat, lon, d["registros"], d["especies"], d["fraccion_localidad_administrativa"],
                        d["instituciones"], d["localidades"]])
