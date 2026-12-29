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
  * La especie (`species`) es la de la WCVP cuando GBIF une el nombre del ejemplar a otra
    (data-curacion/especies_gbif_vs_wcvp.csv, generado por especies_gbif_wcvp.py; POWO manda).

  * Un ejemplar cuya localidad está en otro país (data-curacion/ejemplares_fuera_de_venezuela_gbif.csv) no se lee:
    no cuenta en nada (la ficha lo dice).
  * La fecha es la corregida si la del registro es una errata comprobada (data-curacion/fechas_erroneas_gbif.csv).

La calidad (calidad_gbif.py) y las coordenadas de relleno (coordenadas_relleno.py) se aplican
después, en cada script, sobre estas mismas filas.
"""
import csv
import os
import sys

# Única descarga de GBIF que usa el portal. Cualquier otra que haya en el repositorio (p. ej. gbif_venezuela_completa.zip,
# material de la tarea 12) repite los mismos ejemplares y los contaría dos veces.
ZIP_PORTAL = "gbif_venezuela.zip"

csv.field_size_limit(min(sys.maxsize, 2**31 - 1))


RUTA_ESPECIES_WCVP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data-curacion", "especies_gbif_vs_wcvp.csv")
_especies_wcvp = None


def se_aplica(fila):
    """¿Se aplica esta fila de especies_gbif_vs_wcvp.csv? La `decision` del autor manda."""
    decision = (fila.get("decision") or "").strip().lower()
    return decision == "aceptar" or (fila["estado"] == "aplicada" and decision != "rechazar")


def especies_wcvp():
    """{(nombre del ejemplar, especie de GBIF): especie de la WCVP} que se aplica."""
    global _especies_wcvp
    if _especies_wcvp is None:
        with open(RUTA_ESPECIES_WCVP, encoding="utf-8-sig", newline="") as f:
            _especies_wcvp = {(r["nombre_ejemplar"], r["especie_gbif"]): r["especie_wcvp"]
                              for r in csv.DictReader(f) if se_aplica(r)}
    return _especies_wcvp


RUTA_FECHAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data-curacion", "fechas_erroneas_gbif.csv")
_fechas = None


def fechas_corregidas():
    """{gbifID: (fecha de GBIF, fecha corregida)}, sin las anuladas con `decision` = «mantener»."""
    global _fechas
    if _fechas is None:
        with open(RUTA_FECHAS, encoding="utf-8-sig", newline="") as f:
            _fechas = {r["gbif_id"]: (r["fecha_gbif"], r["fecha_corregida"]) for r in csv.DictReader(f)
                       if (r["decision"] or "").strip() != "mantener"}
    return _fechas


def _corregir_fecha(row):
    """Solo si GBIF conserva la fecha errónea: si una descarga nueva ya la trae bien, manda la de GBIF."""
    c = fechas_corregidas().get((row.get("gbifID") or "").strip())
    if c and (row.get("eventDate") or "").strip() == c[0]:
        partes = c[1].split("-")
        row["eventDate"] = c[1]
        for campo, v in zip(("year", "month", "day"), partes):
            if campo in row:
                row[campo] = str(int(v))


RUTA_FUERA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data-curacion", "ejemplares_fuera_de_venezuela_gbif.csv")
_fuera = None


def fuera_de_venezuela():
    """{gbifID: fila} de los ejemplares que GBIF o PteridoPortal («PP» + id) dan en Venezuela y cuya localidad está en otro país, leídos uno a uno
    (`decision` = «mantener» lo anula)."""
    global _fuera
    if _fuera is None:
        with open(RUTA_FUERA, encoding="utf-8-sig", newline="") as f:
            _fuera = {r["gbif_id"]: r for r in csv.DictReader(f) if (r["decision"] or "").strip() != "mantener"}
    return _fuera


class _LectorGBIF(csv.DictReader):
    """Lector del TSV de GBIF con la especie de la WCVP (la de GBIF queda en `species_gbif`)."""

    def __next__(self):
        row = super().__next__()
        while (row.get("gbifID") or "").strip() in fuera_de_venezuela():
            row = super().__next__()
        sp = (row.get("species") or "").strip()
        nueva = especies_wcvp().get(((row.get("scientificName") or "").strip(), sp))
        if nueva:
            row["species_gbif"], row["species"] = sp, nueva
        _corregir_fecha(row)
        return row


def lector(stream, delimitador="\t", especie_wcvp=True):
    if delimitador == "\t":
        clase = _LectorGBIF if especie_wcvp else csv.DictReader
        return clase(stream, delimiter="\t", quoting=csv.QUOTE_NONE)
    return csv.DictReader(stream, delimiter=delimitador)


def es_registro_valido(row):
    if (row.get("occurrenceStatus") or "PRESENT").strip().upper() == "ABSENT":
        return False
    if (row.get("basisOfRecord") or "").strip().upper() == "FOSSIL_SPECIMEN":
        return False
    return True


def filas(stream, delimitador="\t", especie_wcvp=True):
    for row in lector(stream, delimitador, especie_wcvp):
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
                row = normalizar_pteridoportal(row)
                if row["gbifID"] not in fuera_de_venezuela():
                    yield row


def filas_gbif_zip(ruta_zip, interno=None, validar=True, especie_wcvp=True):
    """Filas de la descarga de GBIF (zip con un TSV)."""
    with zipfile.ZipFile(ruta_zip) as zf:
        interno = interno or next(n for n in zf.namelist() if n.lower().endswith((".csv", ".txt", ".tsv")))
        with zf.open(interno) as raw:
            t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
            yield from (filas if validar else lector)(t, "\t", especie_wcvp)


def filas_zip(ruta_zip, interno=None, fuente="gbif", validar=True):
    """Filas de una descarga según su fuente: «gbif» o «pterido»."""
    if fuente == "pterido":
        return filas_pteridoportal(ruta_zip, interno, validar)
    return filas_gbif_zip(ruta_zip, interno, validar)
