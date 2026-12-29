"""
Procesador Espacial de Ocurrencias GBIF para Flora Vascular de Venezuela (v2)
=============================================================================
Lee el archivo .zip en formato "Simple occurrence data" descargado de GBIF,
cruza cada coordenada (lon, lat) contra la capa vectorial `altura_estados.geojson`
(estados + franjas altitudinales DEM de 200 m) SIN requerir librerías GIS externas
(solo Python estándar + numpy + pandas), aplica filtros de calidad espacial y
detecta registros cultivados (LIVING_SPECIMEN, establishmentMeans MANAGED/CULTIVATED
o localidades explícitas de cultivo/jardines botánicos).

Salidas:
  - data-fuentes/adicionales/gbif_herbario.csv  (para `build_web_data.py`)
  - data-curacion/auditoria_gbif.csv            (resumen de control de calidad)

Cita oficial de la descarga GBIF:
  GBIF.org (22 November 2026) GBIF Occurrence Download https://doi.org/10.15468/dl.ap459n

Desarrollado por Napoleón H. Malpica
"""

import os
import io
import re
import csv
import sys
import math
import time
import json
import zipfile
import unicodedata
from collections import defaultdict, Counter
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coordenadas_relleno   # centro del país o de un estado: no es un lugar de colecta
from shapely import STRtree
from shapely.geometry import Point, Polygon
from territorio import TECHO_ALTITUD_M, TOLERANCIA_FRONTERA_GRADOS   # techo único de altitud de Venezuela y tolerancia de costa
import leer_gbif             # lectura única de GBIF (TSV sin comillas)
import calidad_gbif          # regla única de calidad de GBIF: conflicto de estado, cultivo, incertidumbre, altitud
import franjas_srtm

try:
    csv.field_size_limit(min(sys.maxsize, 2**31 - 1))
except Exception:
    pass

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if not os.path.exists(os.path.join(BASE_DIR, "docs")) and os.path.exists(os.path.join(os.getcwd(), "docs")):
    BASE_DIR = os.getcwd()

DIR_FUENTES = os.path.join(BASE_DIR, "data-fuentes")
DIR_ADICIONALES = os.path.join(DIR_FUENTES, "adicionales")
DIR_CURACION = os.path.join(BASE_DIR, "data-curacion")

CANDIDATOS_GEOJSON = [
    os.path.join(BASE_DIR, "data-fuentes", "gis", "altura_estados.geojson"),
    os.path.join(BASE_DIR, "Altura y estados.geojson"),
    "data-fuentes/gis/altura_estados.geojson",
    "Altura y estados.geojson",
]

# Parámetros de control de calidad espacial
MAX_UNCERTAINTY_ALT_M = 5000.0
CELL_DEG = 0.25
# Incertidumbre máxima para el estado, discordancia de altitud con el DEM y cultivo: calidad_gbif.py

RANKS_VALIDOS = {"SPECIES", "SUBSPECIES", "VARIETY", "FORM"}
BASIS_LABELS = {
    "PRESERVED_SPECIMEN": "GBIF (Herbario)",
    "LIVING_SPECIMEN": "GBIF (Herbario)",
    "HUMAN_OBSERVATION": "GBIF (Observaciones)",
    "MATERIAL_SAMPLE": "GBIF (Herbario)",
    "OBSERVATION": "GBIF (Observaciones)",
}


def localizar_zip_gbif():
    prioritarios = [
        os.path.join(DIR_FUENTES, "gbif_venezuela.zip"),
        os.path.join(BASE_DIR, "gbif_venezuela.zip"),
    ]
    for p in prioritarios:
        if os.path.exists(p):
            return p

    if os.path.isdir(DIR_FUENTES):
        zips = [
            os.path.join(DIR_FUENTES, f)
            for f in sorted(os.listdir(DIR_FUENTES))
            if f.lower().endswith(".zip") and "wcvp" not in f.lower() and "iucn" not in f.lower()
        ]
        if zips:
            return zips[0]
    return None


def mapear_sigla_estado(raw_id, raw_name=""):
    """Sigla del Nuevo Catálogo (2008) para un polígono de altura_estados.geojson.

    El NOMBRE tiene prioridad sobre el `id`: la capa asigna id "DF" tanto a
    Distrito Capital como a Dependencias Federales, y "VA" a La Guaira.
      Dependencias Federales           -> DE
      Distrito Capital, La Guaira/Vargas -> DF (antiguo Distrito Federal del Catálogo)
    """
    n = unicodedata.normalize("NFD", str(raw_name or "")).encode("ascii", "ignore").decode().upper()
    if "DEPENDENCIAS" in n:
        return "DE"
    if "VARGAS" in n or "GUAIRA" in n or "DISTRITO" in n:
        return "DF"
    s = str(raw_id or "").strip().upper()
    if s in ("VA", "DC", "LG"):
        return "DF"
    if len(s) == 2 and s.isalpha():
        return s
    return s


def contar_decimales(raw_str):
    s = str(raw_str or "").strip()
    if "." not in s:
        return 0
    dec = s.split(".", 1)[1].rstrip("0")
    return len(dec)


class IndiceEspacialDEM:
    """Estado y franja de 200 m de una coordenada. El estado sale de `altura_estados.geojson` (índice en
    cuadrícula); la franja, del píxel del SRTM (franjas_srtm.franja_punto; decisión del autor, 2026-12-16),
    y solo si el SRTM no tiene dato, de esa capa."""

    def __init__(self, ruta_geojson):
        t0 = time.time()
        print(f"Cargando capa vectorial de estados y altitudes: {ruta_geojson}")
        with open(ruta_geojson, "r", encoding="utf-8") as f:
            gj = json.load(f)

        has_zero = any(
            feat.get("properties", {}).get("DN") == 0
            for feat in gj.get("features", [])
        )

        self.polys = []
        self._arbol = None   # solo se construye si algún punto cae fuera de la capa
        self.grid = defaultdict(list)

        for feat in gj.get("features", []):
            p = feat.get("properties", {})
            sig = mapear_sigla_estado(p.get("id") or p.get("sigla"), p.get("name") or p.get("nombre"))
            if not sig:
                continue
            dn_raw = p.get("DN", p.get("DM", 0))
            try:
                dn = int(float(dn_raw))
            except (TypeError, ValueError):
                dn = 0

            if has_zero:
                alt_min = max(0, dn)
                alt_max = 5000 if dn >= 4600 else dn + 200
            else:
                alt_min = max(0, dn - 200)
                alt_max = 5000 if dn >= 4600 else max(200, dn)

            geom = feat.get("geometry") or {}
            gtype = geom.get("type")
            coords = geom.get("coordinates") or []
            poly_list = [coords] if gtype == "Polygon" else (coords if gtype == "MultiPolygon" else [])

            for rings in poly_list:
                if not rings:
                    continue
                ext = np.asarray(rings[0], dtype=np.float64)
                if ext.ndim != 2 or len(ext) < 3:
                    continue
                minx, miny = float(ext[:, 0].min()), float(ext[:, 1].min())
                maxx, maxy = float(ext[:, 0].max()), float(ext[:, 1].max())
                holes = [
                    np.asarray(h, dtype=np.float64)
                    for h in rings[1:]
                    if len(h) >= 3
                ]
                idx = len(self.polys)
                self.polys.append((sig, alt_min, alt_max, minx, miny, maxx, maxy, ext, holes))

                ix0, ix1 = int(math.floor(minx / CELL_DEG)), int(math.floor(maxx / CELL_DEG))
                iy0, iy1 = int(math.floor(miny / CELL_DEG)), int(math.floor(maxy / CELL_DEG))
                for ix in range(ix0, ix1 + 1):
                    for iy in range(iy0, iy1 + 1):
                        self.grid[(ix, iy)].append(idx)

        print(
            f"  Índice espacial listo: {len(self.polys):,} polígonos en "
            f"{len(self.grid):,} celdas ({time.time() - t0:.1f} s)."
        )

    @staticmethod
    def _en_anillo(x, y, ring):
        x1 = ring[:-1, 0]
        y1 = ring[:-1, 1]
        x2 = ring[1:, 0]
        y2 = ring[1:, 1]
        cond = (y1 > y) != (y2 > y)
        if not np.any(cond):
            return False
        x1c, y1c, x2c, y2c = x1[cond], y1[cond], x2[cond], y2[cond]
        x_int = x1c + (y - y1c) * (x2c - x1c) / (y2c - y1c)
        return bool(np.count_nonzero(x < x_int) & 1)

    def ubicar(self, lon, lat):
        cands = self.grid.get((int(math.floor(lon / CELL_DEG)), int(math.floor(lat / CELL_DEG)))) or ()
        for idx in cands:
            sig, amin, amax, minx, miny, maxx, maxy, ext, holes = self.polys[idx]
            if lon < minx or lon > maxx or lat < miny or lat > maxy:
                continue
            if self._en_anillo(lon, lat, ext):
                en_hueco = False
                for h in holes:
                    if self._en_anillo(lon, lat, h):
                        en_hueco = True
                        break
                if not en_hueco:
                    fr = franjas_srtm.franja_punto(lon, lat)
                    if fr:
                        amin, amax = fr[0], 5000 if fr[0] >= franjas_srtm.TECHO_M else fr[1]
                    return (sig, amin, amax)
        return self._junto_al_borde(lon, lat)

    def _junto_al_borde(self, lon, lat):
        """Punto fuera de la capa por menos de TOLERANCIA_FRONTERA_KM (costa, ribera): el polígono más cercano."""
        if self._arbol is None:
            self._arbol = STRtree([Polygon(p[7]) for p in self.polys])
        cerca = self._arbol.query_nearest(Point(lon, lat), max_distance=TOLERANCIA_FRONTERA_GRADOS)
        if not len(cerca):
            return None
        sig, amin, amax = self.polys[int(min(cerca))][:3]
        fr = franjas_srtm.franja_punto(lon, lat)
        if fr:
            amin, amax = fr[0], 5000 if fr[0] >= franjas_srtm.TECHO_M else fr[1]
        return (sig, amin, amax)


def procesar_gbif():
    t_inicio = time.time()
    ruta_zip = localizar_zip_gbif()
    if not ruta_zip:
        raise FileNotFoundError(
            "No se encontró el archivo .zip de GBIF en 'data-fuentes/'. "
            "Descarga 'Simple occurrence data' de GBIF y guárdalo como 'data-fuentes/gbif_venezuela.zip'."
        )

    ruta_gj = next((p for p in CANDIDATOS_GEOJSON if os.path.exists(p)), None)
    if not ruta_gj:
        raise FileNotFoundError("No se encontró 'data-fuentes/gis/altura_estados.geojson'.")

    indice = IndiceEspacialDEM(ruta_gj)

    print("Detectando coordenadas de relleno (centro del país o de un estado)...")
    relleno = coordenadas_relleno.detectar_coordenadas(ruta_zip)
    print(f"  Coordenadas repetidas sin localidad (regla 3): {len(relleno)}")
    relleno_por_motivo = Counter()
    calidad = calidad_gbif.cargar(ruta_zip)

    print(f"Leyendo ocurrencias GBIF desde: {ruta_zip}")
    stats = Counter()
    agregado = {}
    cache_coords = {}

    with zipfile.ZipFile(ruta_zip, "r") as zf:
        csv_names = [n for n in zf.namelist() if n.lower().endswith((".csv", ".txt", ".tsv"))]
        if not csv_names:
            raise ValueError("El archivo .zip de GBIF no contiene ningún CSV/TSV.")
        target_csv = csv_names[0]
        print(f"  Archivo interno detectado: {target_csv}")

        with zf.open(target_csv) as raw:
            text_stream = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
            reader = leer_gbif.lector(text_stream, "\t")

            for row in reader:
                stats["filas_totales"] += 1

                occ_st = (row.get("occurrenceStatus") or "PRESENT").strip().upper()
                if occ_st == "ABSENT":
                    stats["descartadas_absent"] += 1
                    continue

                basis = (row.get("basisOfRecord") or "").strip().upper()
                if basis == "FOSSIL_SPECIMEN":
                    stats["descartadas_fosil"] += 1
                    continue
                fuente = BASIS_LABELS.get(basis, "GBIF (Herbario)")

                # Especímenes cultivados (en vez de descartar LIVING_SPECIMEN): regla de calidad_gbif.py
                es_cult_row = calidad_gbif.es_cultivado(row)

                rank = (row.get("taxonRank") or "").strip().upper()
                if rank and rank not in RANKS_VALIDOS:
                    stats["descartadas_sin_especie"] += 1
                    continue

                sp_name = (row.get("species") or "").strip().strip('"')
                if not sp_name or " " not in sp_name:
                    stats["descartadas_sin_especie"] += 1
                    continue

                fam_name = (row.get("family") or "").strip().strip('"').upper()
                lat_raw = (row.get("decimalLatitude") or "").strip()
                lon_raw = (row.get("decimalLongitude") or "").strip()

                try:
                    lat = float(lat_raw)
                    lon = float(lon_raw)
                except (ValueError, TypeError):
                    stats["descartadas_sin_coords"] += 1
                    continue

                if not (-90 <= lat <= 90 and -180 <= lon <= 180) or (lat == 0.0 and lon == 0.0):
                    stats["descartadas_sin_coords"] += 1
                    continue

                unc_raw = (row.get("coordinateUncertaintyInMeters") or "").strip()
                unc = None
                if unc_raw:
                    try:
                        unc = float(unc_raw)
                    except ValueError:
                        unc = None

                elev_raw = (row.get("elevation") or "").strip()
                elev_label = None
                if elev_raw:
                    try:
                        ev = float(elev_raw)
                        if 0.0 <= ev <= TECHO_ALTITUD_M:
                            elev_label = int(round(ev))
                    except ValueError:
                        elev_label = None

                coord_key = (round(lon, 4), round(lat, 4))
                if coord_key in cache_coords:
                    ubic = cache_coords[coord_key]
                else:
                    ubic = indice.ubicar(lon, lat)
                    cache_coords[coord_key] = ubic

                # Conflicto de estado (calidad_gbif.py): la coordenada cae lejos del estado que declara el
                # registro. Sin decisión del autor no cuenta en ningún estado, pero sigue siendo un ejemplar
                # en Venezuela (como las coordenadas de relleno); con «estado_declarado», cuenta como ejemplar
                # de ese estado, sin altitud (la coordenada es errónea); con «excluir» (no es una localidad
                # venezolana, p. ej. Humaitá, Amazonas de Brasil, con la latitud sin signo) no cuenta.
                motivos_calidad = calidad.motivos(row)
                conflicto = "conflicto_estado" in motivos_calidad
                if conflicto:
                    dec = calidad.decision(row) or "pendiente"
                    stats["conflicto_estado_" + dec] += 1
                    if dec == "excluir":
                        continue
                    sig_decl = calidad.estado_herbario(row, None)
                    if sig_decl:
                        ubic = (sig_decl, None, None)
                    elif ubic is not None:
                        ubic = ("", None, None)

                # Altitud fuera del nicho de la especie (calidad_gbif.py): la coordenada no es fiable; no da
                # altitud y cuenta en su estado solo si la etiqueta declara ese mismo estado.
                fuera_nicho = "altitud_fuera_de_nicho" in motivos_calidad
                if fuera_nicho and ubic is not None:
                    stats["altitud_fuera_de_nicho"] += 1
                    ubic = (calidad.estado_herbario(row, ubic[0]) or "", None, None)
                # Coordenada aproximada (calidad_gbif.py, B+D 2026-12-12): la altitud de la etiqueta no cabe en
                # el terreno del círculo de incertidumbre. La coordenada no se usa; el ejemplar cuenta en el
                # estado que declara su etiqueta, con la altitud de la etiqueta.
                coord_aprox = "altitud_discordante" in motivos_calidad and not conflicto
                if coord_aprox and ubic is not None:
                    stats["coordenada_aproximada"] += 1
                    ubic = (calidad.estado_herbario(row, ubic[0]) or "", None, None)
                # Coordenada errónea comprobada con la etiqueta (coordenadas_erroneas_gbif.csv): cuenta en el estado
                # de la localidad, con la altitud de la etiqueta.
                erronea = "coordenada_erronea" in motivos_calidad
                if erronea:
                    stats["coordenada_erronea"] += 1
                    ubic = (calidad.estado_herbario(row, None), None, None)
                # Identificación no creíble para el lugar (identificaciones_dudosas_gbif.csv): ni estado ni altitud
                dudosa = "identificacion_dudosa" in motivos_calidad
                if dudosa and ubic is not None:
                    stats["identificacion_dudosa"] += 1
                    ubic = ("", None, None)
                sin_coordenada = conflicto or fuera_nicho or coord_aprox or erronea or dudosa

                if ubic is None:
                    stats["fuera_de_poligonos_ve"] += 1
                    continue

                sigla, dem_min, dem_max = ubic

                estado_ok = bool(sigla) and ((unc is None) or (unc <= calidad_gbif.MAX_INCERTIDUMBRE_M))
                prec_ok = contar_decimales(lat_raw) >= 2 and contar_decimales(lon_raw) >= 2
                alt_unc_ok = (unc is None) or (unc <= MAX_UNCERTAINTY_ALT_M)

                alt_min_usar = None
                alt_max_usar = None
                alt_de_dem = False   # la altitud sale del modelo de elevación, no de la etiqueta

                # Coordenada de relleno (scripts/coordenadas_relleno.py): no da altitud, y el estado
                # solo cuenta si el propio registro lo nombra y la coordenada cae dentro de él.
                motivo_relleno = coordenadas_relleno.motivo(row, lat, lon, relleno)
                if motivo_relleno:
                    relleno_por_motivo[motivo_relleno] += 1
                    stats["relleno_" + motivo_relleno] += 1
                    estado_ok = coordenadas_relleno.estado_declarado(row) == sigla
                    if not estado_ok:
                        stats["relleno_sin_estado"] += 1
                elif elev_label is not None and calidad.altitud_etiqueta_valida(row):
                    # La altitud de la etiqueta es el dato del colector: vale aunque la coordenada no sea
                    # fiable (B, 2026-12-12), salvo cultivado, conflicto sin resolver o altitud atípica
                    alt_min_usar = elev_label
                    alt_max_usar = elev_label
                    stats["altitud_etiqueta_validada"] += 1
                elif elev_label is not None:
                    stats["altitud_etiqueta_no_usada"] += 1
                elif sin_coordenada:
                    pass  # sin altitud de etiqueta y la coordenada no es fiable: el DEM no se usa
                elif alt_unc_ok and prec_ok:
                    alt_min_usar = dem_min
                    alt_max_usar = dem_max
                    alt_de_dem = True
                    stats["altitud_desde_dem"] += 1
                else:
                    stats["sin_altitud_por_baja_precision"] += 1

                # Sin estado ni altitud: un conflicto de estado sigue contando como ejemplar en Venezuela
                # (calidad_gbif.py), como el relleno; la incertidumbre alta sin altitud no cuenta.
                # Un centro del país con cientos de km de incertidumbre y sin ningún lugar escrito tampoco prueba nada.
                sin_lugar = (motivo_relleno == "centro_del_pais" and unc is not None and unc > calidad_gbif.MAX_INCERTIDUMBRE_M
                             and not (row.get("locality") or "").strip())
                if not estado_ok and alt_min_usar is None and (not motivo_relleno or sin_lugar) and not sin_coordenada:
                    stats["descartadas_alta_incertidumbre"] += 1
                    continue
                if not estado_ok and sin_coordenada:
                    stats["ejemplar_sin_estado_por_" + ("conflicto" if conflicto else "nicho" if fuera_nicho else "coordenada_erronea" if erronea else "identificacion_dudosa" if dudosa else "coordenada_aproximada")] += 1

                key = (fuente, sp_name)
                if key not in agregado:
                    agregado[key] = {
                        "nombre": sp_name,
                        "familia": fam_name,
                        "fuente": fuente,
                        "estados_wild": set(),
                        "alts_min_wild": [],
                        "alts_max_wild": [],
                        "alts_dem": [],
                        "estados_cult": set(),
                        "n_wild": 0,
                        "n_cult": 0,
                    }
                ent = agregado[key]
                if not ent["familia"] and fam_name:
                    ent["familia"] = fam_name

                if es_cult_row:
                    ent["n_cult"] += 1
                    if estado_ok:
                        ent["estados_cult"].add(sigla)
                    stats["registros_cultivados_gbif"] += 1
                else:
                    ent["n_wild"] += 1
                    if estado_ok:
                        ent["estados_wild"].add(sigla)
                    if alt_min_usar is not None and alt_max_usar is not None:
                        ent["alts_min_wild"].append(alt_min_usar)
                        ent["alts_max_wild"].append(alt_max_usar)
                        if alt_de_dem:
                            ent["alts_dem"].append((alt_min_usar, alt_max_usar))

                stats["registros_aceptados"] += 1

    os.makedirs(DIR_ADICIONALES, exist_ok=True)
    os.makedirs(DIR_CURACION, exist_ok=True)

    filas_salida = []
    for (fuente, sp_name), ent in sorted(agregado.items()):
        # Estados y altitud: solo de los ejemplares silvestres. Los cultivados (parques, jardines, viveros)
        # nunca dan presencia silvestre ni altitud: sus estados van aparte, en «estados_cultivados»
        # (evidencia «Cultivada (herbario)», decisión del autor, 2026-12-08). Si TODOS los registros de
        # GBIF son cultivados, la especie se exporta etiquetada como "Cultivada".
        ests = sorted(ent["estados_wild"])
        amn = min(ent["alts_min_wild"]) if ent["alts_min_wild"] else ""
        amx = max(ent["alts_max_wild"]) if ent["alts_max_wild"] else ""
        n_alt = len(ent["alts_min_wild"])
        estatus_origen = "" if ent["n_wild"] > 0 else "Cultivada"

        filas_salida.append({
            "nombre": ent["nombre"],
            "familia": ent["familia"],
            "estados": " ".join(ests),
            "alt_min": amn,
            "alt_max": amx,
            "fuente": ent["fuente"],
            "estatus_origen": estatus_origen,
            "registros_gbif": ent["n_wild"] + ent["n_cult"],
            # Estados de los ejemplares cultivados (jardines, viveros, LIVING_SPECIMEN; calidad_gbif.py),
            # siempre por separado: evidencia «Cultivada (herbario)» (hgc), nunca presencia silvestre.
            "estados_cultivados": " ".join(sorted(ent["estados_cult"])),
            "registros_cultivados": ent["n_cult"],
            "registros_con_alt": n_alt,
            # Parte de la altitud estimada con el modelo de elevación (franja de 200 m del SRTM en la
            # coordenada) para ejemplares sin altitud en la etiqueta: la ficha la muestra aparte, para
            # que se sepa de dónde sale (auditoría D1, 2026-12-12).
            "alt_min_dem": min(a for a, _ in ent["alts_dem"]) if ent["alts_dem"] else "",
            "alt_max_dem": max(b for _, b in ent["alts_dem"]) if ent["alts_dem"] else "",
            "registros_alt_dem": len(ent["alts_dem"]),
        })

    df_out = pd.DataFrame(filas_salida)
    ruta_salida = os.path.join(DIR_ADICIONALES, "gbif_herbario.csv")
    df_out.to_csv(ruta_salida, index=False, encoding="utf-8-sig")

    coordenadas_relleno.escribir_auditoria(os.path.join(DIR_CURACION, "coordenadas_relleno.csv"),
                                           relleno, relleno_por_motivo)
    calidad_gbif.escribir_auditoria(calidad)

    aud_df = pd.DataFrame([{"metrica": k, "valor": v} for k, v in stats.items()])
    ruta_aud = os.path.join(DIR_CURACION, "auditoria_gbif.csv")
    aud_df.to_csv(ruta_aud, index=False, encoding="utf-8-sig")

    print("\n================ RESUMEN PROCESAMIENTO GBIF (v2) ================")
    print(f"Tiempo total: {time.time() - t_inicio:.1f} s | Coordenadas únicas evaluadas: {len(cache_coords):,}")
    for k, v in stats.items():
        print(f"  - {k:34s}: {v:,}")
    print(f"Especies únicas exportadas (antes de reconciliar con POWO): {len(df_out):,}")
    if len(df_out):
        con_est = int((df_out["estados"].astype(str).str.len() > 0).sum())
        con_alt = int((df_out["alt_min"].astype(str).str.len() > 0).sum())
        solo_cult = int((df_out["estatus_origen"] == "Cultivada").sum())
        print(f"  - Con al menos 1 estado asignado : {con_est:,}")
        print(f"  - Con rango altitudinal validado : {con_alt:,}")
        print(f"  - Marcadas solo como Cultivadas  : {solo_cult:,}")
    print(f"Archivo listo para compilar: {ruta_salida}")
    print("Siguiente paso: ejecuta `python scripts/build_web_data.py` para fusionar con el portal.")


if __name__ == "__main__":
    procesar_gbif()
