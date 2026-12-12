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
