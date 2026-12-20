"""
leer_gbif.py — Lectura única de las descargas Darwin Core de GBIF (y de otras fuentes DwC).

Todos los scripts que leen data-fuentes/gbif_venezuela.zip deben leerlo igual (auditoría E2,
2026-12-12). La descarga simple de GBIF es un TSV SIN comillas: una comilla doble dentro de un
campo (colector, localidad) es texto, no un delimitador. Leída con las comillas por defecto de
csv, esa comilla absorbía varias líneas en un solo campo y se perdían en silencio 117 filas
(94 ejemplares georreferenciados en Venezuela). Por eso:

  * lector(stream, delimitador): con tabulador, csv.DictReader con quoting=csv.QUOTE_NONE; con
    otro delimitador (p. ej. el CSV de PteridoPortal, que sí entrecomilla), el lector por defecto.
  * es_registro_valido(row): descarta los registros de ausencia (occurrenceStatus = ABSENT) y los
    fósiles (basisOfRecord = FOSSIL_SPECIMEN), como procesar_gbif.py.
  * filas(stream, delimitador): las filas válidas del lector.

La calidad (calidad_gbif.py) y las coordenadas de relleno (coordenadas_relleno.py) se aplican
después, en cada script, sobre estas mismas filas.
"""
import csv
import sys

# Única descarga de GBIF que usa el portal. Cualquier otra que haya en el repositorio (p. ej. gbif_venezuela_completa.zip,
# material de la tarea 12) repite los mismos ejemplares y los contaría dos veces.
ZIP_PORTAL = "gbif_venezuela.zip"

csv.field_size_limit(min(sys.maxsize, 2**31 - 1))


def lector(stream, delimitador="\t"):
    if delimitador == "\t":
        return csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)
    return csv.DictReader(stream, delimiter=delimitador)


def es_registro_valido(row):
    if (row.get("occurrenceStatus") or "PRESENT").strip().upper() == "ABSENT":
        return False
    if (row.get("basisOfRecord") or "").strip().upper() == "FOSSIL_SPECIMEN":
        return False
    return True


def filas(stream, delimitador="\t"):
    for row in lector(stream, delimitador):
        if es_registro_valido(row):
            yield row


# ---------------------------------------------------------------------------
# PteridoPortal (Symbiota, occurrences.csv): mismas reglas de calidad que GBIF (decisión del autor,
# 2026-12-12). El CSV de Symbiota sí entrecomilla los campos y viene en UTF-8 o Windows-1252; sus filas
# se devuelven con los campos que usan calidad_gbif.py y coordenadas_relleno.py con el nombre de GBIF:
#   gbifID     «PP» + id de Symbiota (no choca con los gbifID numéricos de GBIF)
#   species    binomio de genus + specificEpithet (o de scientificName): binomio_pteridoportal()
#   elevation  media de minimumElevationInMeters y maximumElevationInMeters (o la que haya)
# Los demás campos (stateProvince, locality, institutionCode, coordenadas, incertidumbre,
# basisOfRecord, establishmentMeans, cultivationStatus…) ya tienen el nombre Darwin Core.
# ---------------------------------------------------------------------------
import io
import re
import zipfile

PREFIJO_PTERIDO = "PP"


def binomio_pteridoportal(row):
    """Binomio de una fila de PteridoPortal ('' si es sp., cf., aff. o no es un binomio). Única definición
    (antes en procesar_pteridoportal.extract_binomial)."""
    gen = (row.get("genus") or "").strip()
    ep = (row.get("specificEpithet") or "").strip().lower()
    if gen and ep and re.match(r"^[A-Za-z\-]+$", gen) and re.match(r"^[a-z\-]{2,}$", ep):
        if ep not in ("sp", "spp", "cf", "aff", "indet"):
            return f"{gen.capitalize()} {ep}"
    sc = (row.get("scientificName") or "").strip()
    if not sc:
        return ""
    parts = [p.strip("(),.;:") for p in sc.split() if p.strip("(),.;:")]
    if len(parts) < 2:
        return ""
    g = parts[0]
    idx = 1
    while idx < len(parts) and parts[idx].lower() in ("x", "×", "cf.", "cf", "aff.", "aff"):
        idx += 1
    if idx >= len(parts):
        return ""
    e = parts[idx].lower()
    if not re.match(r"^[A-Z][a-z\-]{2,}$", g) or not re.match(r"^[a-z\-]{2,}$", e):
        return ""
    if e in ("sp", "spp", "indet", "nov"):
        return ""
    return f"{g} {e}"


def _num(v):
    try:
        return float(str(v).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None


def normalizar_pteridoportal(row):
    """Añade a una fila de PteridoPortal gbifID, species y elevation (ver arriba). Devuelve la misma fila."""
    row["gbifID"] = PREFIJO_PTERIDO + (row.get("id") or "").strip()
    if not row.get("species"):
        row["species"] = binomio_pteridoportal(row)
    if not (row.get("elevation") or "").strip():
        vals = [x for x in (_num(row.get("minimumElevationInMeters")), _num(row.get("maximumElevationInMeters")))
                if x is not None]
        row["elevation"] = str(sum(vals) / len(vals)) if vals else ""
    return row


def codificacion_pteridoportal(zf, interno):
    """UTF-8 (con o sin BOM) o Windows-1252, según la muestra del principio del archivo."""
    with zf.open(interno) as raw:
        muestra = raw.read(200_000)
    try:
        muestra.decode("utf-8-sig")
        return "utf-8-sig"
    except UnicodeDecodeError:
        return "cp1252"


def interno_pteridoportal(zf):
    return next(n for n in zf.namelist() if n.lower().endswith("occurrences.csv"))


def filas_pteridoportal(ruta_zip, interno=None, validar=True):
    """Filas normalizadas de un SymbOutput_*.zip de PteridoPortal (sin ausencias ni fósiles si validar)."""
    with zipfile.ZipFile(ruta_zip) as zf:
        interno = interno or interno_pteridoportal(zf)
        enc = codificacion_pteridoportal(zf, interno)
        with zf.open(interno) as raw:
            for row in csv.DictReader(io.TextIOWrapper(raw, encoding=enc, errors="replace", newline="")):
                if validar and not es_registro_valido(row):
                    continue
                yield normalizar_pteridoportal(row)


def filas_gbif_zip(ruta_zip, interno=None, validar=True):
    """Filas de la descarga de GBIF (zip con un TSV)."""
    with zipfile.ZipFile(ruta_zip) as zf:
        interno = interno or next(n for n in zf.namelist() if n.lower().endswith((".csv", ".txt", ".tsv")))
        with zf.open(interno) as raw:
            t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
            yield from (filas(t, "\t") if validar else lector(t, "\t"))


def filas_zip(ruta_zip, interno=None, fuente="gbif", validar=True):
    """Filas de una descarga según su fuente: «gbif» o «pterido»."""
    if fuente == "pterido":
        return filas_pteridoportal(ruta_zip, interno, validar)
    return filas_gbif_zip(ruta_zip, interno, validar)
