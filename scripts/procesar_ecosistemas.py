# -*- coding: utf-8 -*-
"""
Procesa la capa de Ecosistemas Terrestres de Venezuela (Huber & Oliveira-Miranda 2010;
Rodríguez et al. 2010) y cruza las especies vasculares válidas del portal (`flora.json`)
usando únicamente evidencia verificable (sin asignaciones artificiales solo por altitud):

  1. Evidencia espacial (Herbario GPS): cruce punto-en-polígono con índice R-tree (STRtree)
     de todos los especímenes georreferenciados de GBIF (`gbif_venezuela.zip`) y
     PteridoPortal (`SymbOutput_*.zip`) contra `Altura_ecosistemas_estados_web.geojson`.
  2. Evidencia bibliográfica — Libro Rojo de los Ecosistemas Terrestres (2010):
     extracción capítulo por capítulo de especies citadas en `libro_rojo_ecosistemas_terrestre.pdf`,
     validadas contra nombres aceptados y sinónimos de `flora.json`.
  3. Evidencia bibliográfica — Catálogos regionales especializados (`data-fuentes/regionales/compilado/*.json`):
     inventarios cuya formación vegetal está explícitamente definida.

Genera:
  - `docs/data/ecosistemas_flora.json`
"""

import csv
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import pymupdf
from shapely.geometry import Point, shape
from shapely.prepared import prep
from shapely.strtree import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flora_hash import sellar  # noqa: E402
import coordenadas_relleno  # noqa: E402  (centro del país o de un estado: no es un punto GPS)
import leer_gbif  # noqa: E402  (lectura única de GBIF)
import calidad_gbif  # noqa: E402  (regla única de calidad de GBIF: conflicto de estado, cultivo, incertidumbre, altitud)

csv.field_size_limit(min(sys.maxsize, 2**31 - 1))

ROOT = Path(__file__).resolve().parent.parent
DATA_FUENTES = ROOT / "data-fuentes"
DOCS_DATA = ROOT / "docs" / "data"
ECO_GEOJSON = DOCS_DATA / "Altura_ecosistemas_estados_web.geojson"
FLORA_JSON = DOCS_DATA / "flora.json"
# Listas compiladas de las obras regionales: paso intermedio del pipeline, fuera de docs/ (la web
# no las usa y no se publican; decisión del autor, 2026-12-12).
REGIONALES_DIR = ROOT / "data-fuentes" / "regionales" / "compilado"
OUT_JSON = DOCS_DATA / "ecosistemas_flora.json"
PDF_ECO = DATA_FUENTES / "libro_rojo_ecosistemas_terrestre.pdf"
GBIF_ZIP = DATA_FUENTES / "gbif_venezuela.zip"

# 20 formaciones vegetales naturales presentes en Altura_ecosistemas_estados_web.geojson
FV_CANONICAL_MAP = {
    "Arbustales espinosos": "Arbustales espinosos",
    "Arbustales litorales": "Arbustales litorales",
    "Arbustales ribereños": "Arbustales ribereños",
    "Arbustales siempreverdes per se": "Arbustales siempreverdes per se",
    "Arbustales tepuyanos": "Arbustales tepuyanos",
    "Arbustales y herbazales parameros": "Arbustales y herbazales parameros",
    "Bosques de manglares": "Bosques de manglares",
    "Bosques de palmas": "Bosques de palmas",
    "Bosques de pantano": "Bosques de pantano",
    "Bosques deciduos": "Bosques deciduos",
    "Bosques nublados": "Bosques nublados",
    "Bosques ribereños": "Bosques ribereños",
    "Bosques semideciduos": "Bosques semideciduos",
    "Bosques siempreverdes per se": "Bosques siempreverdes per se",
    "Herbazales arbustivos sobre arena": "Herbazales arbustivos sobre arena",
    "Herbazales sobre arena blanca": "Herbazales arbustivos sobre arena",
    "Herbazales de pantano": "Herbazales de pantano",
    "Herbazales litorales": "Herbazales litorales",
    "Herbazales tepuyanos": "Herbazales tepuyanos",
    "Sabanas abiertas": "Sabanas abiertas",
    "Sabanas arbustivas y/o arboladas": "Sabanas arbustivas y/o arboladas",
}

# Libro Rojo de los Ecosistemas Terrestres (2010): dónde se describe cada formación.
# El paso de página impresa a página del PDF NO es fijo (las láminas de mapas no llevan número:
# cap. I pp. 44–57 → PDF = impresa + 1; fichas → PDF = impresa − 1): lo calcula
# indice_paginas_impresas() leyendo el número impreso de cada página.
#
# Fichas (cap. III, Oliveira-Miranda et al. 2010): páginas completas. Las fichas conjuntas del libro
# (palmas + pantano, espinosos + litorales, arbustales + herbazales tepuyanos) cuentan para ambas.
ECO_PDF_PRINTED_PAGES = {
    "Bosques siempreverdes per se": [(124, 129)],
    "Bosques nublados": [(130, 135)],
    "Bosques de palmas": [(136, 142)],
    "Bosques de pantano": [(136, 142)],
    "Bosques de manglares": [(143, 149)],
    "Bosques semideciduos": [(150, 155)],
    "Bosques deciduos": [(156, 163)],
    "Bosques ribereños": [(164, 170)],
    "Arbustales siempreverdes per se": [(171, 175)],
    "Arbustales espinosos": [(176, 183)],
    "Arbustales litorales": [(176, 183)],
    "Arbustales ribereños": [(184, 187)],
    "Arbustales y herbazales parameros": [(188, 192)],
    "Arbustales tepuyanos": [(193, 199)],
    "Herbazales tepuyanos": [(193, 199)],
    "Sabanas abiertas": [(200, 205)],
    "Sabanas arbustivas y/o arboladas": [(206, 210)],
    "Herbazales de pantano": [(211, 215)],
    "Herbazales arbustivos sobre arena": [(216, 219)],
    "Herbazales litorales": [(220, 224)],
}

# Descripción general (cap. I, Huber & Oliveira-Miranda 2010): una página trata varias formaciones,
# así que solo cuenta el párrafo de cada una: (página inicial, página final, texto con que empieza,
# texto con que termina —sin incluirlo—; "" = hasta el final de la página final). Textos literales
# del libro; si no se encuentran, el proceso se detiene.
ECO_PDF_SEGMENTOS_CAP1 = {
    "Bosques siempreverdes per se": [(45, 45, "a) Bosques siempreverdes per se:", "b) Bosques nublados:")],
    "Bosques nublados": [(45, 45, "b) Bosques nublados:", "c) Bosques de palmas:")],
    "Bosques de palmas": [(45, 45, "c) Bosques de palmas:", "d) Bosques de pantano:")],
    "Bosques de pantano": [(45, 46, "d) Bosques de pantano:", "e) Bosques de manglares:")],
    "Bosques de manglares": [(46, 46, "e) Bosques de manglares:", "2. Bosques semideciduos"),
                             (54, 54, "En los sitios más húmedos", "")],
    "Bosques semideciduos": [(46, 46, "2. Bosques semideciduos", "3. Bosques deciduos")],
    "Bosques deciduos": [(46, 46, "3. Bosques deciduos", "Foto 4.")],
    "Bosques ribereños": [(47, 47, "4. Bosques ribereños", "Foto 6.")],
    "Arbustales siempreverdes per se": [(48, 48, "a) Arbustales siempreverdes per se:", "b) Arbustales parameros:")],
    "Arbustales y herbazales parameros": [(48, 48, "b) Arbustales parameros:", "Foto 9."),
                                          (50, 50, "c) Herbazales parameros:", "d) Herbazales de pantano:")],
    "Arbustales tepuyanos": [(49, 49, "c) Arbustales tepuyanos:", "6. Arbustales espinosos")],
    "Arbustales espinosos": [(49, 49, "6. Arbustales espinosos", "7. Arbustales ribereños")],
    "Arbustales litorales": [(49, 49, "Un subtipo de arbustales espinosos", "7. Arbustales ribereños"),
                             (55, 55, "La mayoría de las costas venezolanas", "De igual forma, los palmares introducidos")],
    "Arbustales ribereños": [(49, 49, "7. Arbustales ribereños", "")],
    "Sabanas abiertas": [(50, 50, "a) Sabanas abiertas:", "b) Sabanas arbustivas")],
    "Sabanas arbustivas y/o arboladas": [(50, 50, "b) Sabanas arbustivas y/o arboladas:", "c) Herbazales parameros:")],
    "Herbazales de pantano": [(50, 50, "d) Herbazales de pantano:", "e) Herbazales arbustivos sobre arena:")],
    "Herbazales arbustivos sobre arena": [(50, 50, "e) Herbazales arbustivos sobre arena:", "Foto 13."),
                                          (66, 66, "Una característica sobresaliente", "Por otra parte")],
    "Herbazales tepuyanos": [(51, 51, "f) Herbazales tepuyanos:", "g) Herbazales litorales:")],
    "Herbazales litorales": [(51, 51, "g) Herbazales litorales:", "Foto 15."),
                             (55, 55, "Otro tipo de vegetación característico", "La mayoría de las costas venezolanas")],
}

# Catálogos regionales especializados del portal cuyo ecosistema es explícito e inequívoco
REGIONAL_TO_ECO = {
    "manglares_sucre_cumana_2010": ["Bosques de manglares"],
    "paramos_monocot_briceno_2006": ["Arbustales y herbazales parameros"],
    "chaguaramal_paria_colonnello_2012": ["Bosques de palmas"],
    "chaguaramales_aroa_colonnello_2015": ["Bosques de palmas"],
    "rio_san_jose_imataca_diaz_2010": ["Bosques ribereños"],
    "bosques_riberenos_aroa_alvarado_2008": ["Bosques ribereños"],
    "rio_kakada_caura_diaz_2012": ["Bosques ribereños"],
    "cano_kani_caura_diaz_2012": ["Bosques ribereños"],
    "sipapo_camaripano_2003": ["Bosques ribereños"],
    "araya_bello_2021": ["Arbustales espinosos"],
    "araya_suroccidental_jimenez_2017": ["Arbustales espinosos"],
    "chama_seco_aranguren_2015": ["Arbustales espinosos"],
    "sierra_baragua_mondragon_2015": ["Arbustales espinosos"],
    "puerto_ayacucho_nozawa_2019": ["Sabanas arbustivas y/o arboladas"],
    "arbustivas_cuao_sipapo_avendano_2006": ["Arbustales siempreverdes per se"],
    "la_trilla_pittier_leython_2006": ["Bosques semideciduos"],
    "caparo_lenosas_leon_2014": ["Bosques semideciduos"],
    "las_claritas_sifontes_diaz_2014": ["Bosques siempreverdes per se"],
    "las_delicias_bolivar_diaz_2007": ["Bosques siempreverdes per se"],
}

FORMACIONES_CSV = ROOT / "data-curacion" / "formaciones_libro_rojo.csv"


def cargar_formaciones_libro_rojo():
    """Categoría de riesgo nacional y descripción breve de cada formación, curadas del Libro Rojo de
    los Ecosistemas Terrestres (2010) con su página: data-curacion/formaciones_libro_rojo.csv.
    categoria/criterio/pagina_categoria/cita_categoria: sección «Situación» de la ficha
    (Oliveira-Miranda et al. 2010). descripcion/pagina_descripcion: resumen en lenguaje llano de
    la descripción general (Huber & Oliveira-Miranda 2010, cap. I)."""
    out = {}
    with FORMACIONES_CSV.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            nombre = r["formacion"].strip()
            if r["categoria"] not in {"CR", "EN", "VU", "NT", "LC", "DD"} or not r["pagina_categoria"] or not r["cita_categoria"]:
                raise ValueError(f"formaciones_libro_rojo.csv: categoría sin página o cita para «{nombre}»")
            out[nombre] = r
    faltan = sorted(set(ECO_PDF_PRINTED_PAGES) - set(out))
    if faltan:
        raise ValueError(f"formaciones_libro_rojo.csv: faltan {faltan}")
    return out

BINOMIAL_RX = re.compile(r"\b([A-Z][a-z]{2,})\s+([a-z][a-z\-]{2,})\b")


def load_species_lookup(flora_json_path):
    data = json.loads(flora_json_path.read_text(encoding="utf-8"))
    by_norm = {}
    by_powo = {}
    valid_ids = set()
    for arr in data.get("species", []):
        sp_id = int(arr[0])
        valid_ids.add(sp_id)
        if arr[19]:
            by_powo[str(arr[19])] = sp_id
        name = str(arr[3] or "").strip()
        parts = re.sub(r"[^A-Za-z\- ]", " ", name).split()
        if len(parts) >= 2:
            by_norm[f"{parts[0].lower()} {parts[1].lower()}"] = sp_id

    for syn in data.get("synonyms", []):
        syn_name = str(syn[0] or "").strip()
        acc_id = int(syn[1])
        parts = re.sub(r"[^A-Za-z\- ]", " ", syn_name).split()
        if len(parts) >= 2:
            key = f"{parts[0].lower()} {parts[1].lower()}"
            if key not in by_norm:
                by_norm[key] = acc_id

    return valid_ids, by_norm, by_powo


def pick_occurrence_member(zf):
    names = [n for n in zf.namelist() if not n.endswith("/") and n.lower().endswith((".csv", ".txt", ".tsv"))]
    if not names:
        return None
    for n in names:
        if "occurrence" in n.lower():
            return n
    return max(names, key=lambda n: zf.getinfo(n).file_size)


def collect_occurrence_points(by_norm):
    """Lee coordenadas únicas (lon, lat) de GBIF y PteridoPortal para especies de flora.json."""
    occ_by_sp = {}
    stats = {"gbif_rows": 0, "gbif_pts": 0, "pterido_rows": 0, "pterido_pts": 0}

    def add_point(sci_name, lon_s, lat_s, unc_s, src_key, fila=None, relleno=None, calidad=None):
        if not sci_name or not lon_s or not lat_s:
            return
        if unc_s:
            try:
                if float(str(unc_s).replace(",", ".")) > calidad_gbif.MAX_INCERTIDUMBRE_M:
                    return
            except ValueError:
                pass
        parts = re.sub(r"[^A-Za-z\- ]", " ", str(sci_name)).split()
        if len(parts) < 2:
            return
        sp_id = by_norm.get(f"{parts[0].lower()} {parts[1].lower()}")
        if sp_id is None:
            return
        try:
            lon = float(str(lon_s).replace(",", "."))
            lat = float(str(lat_s).replace(",", "."))
        except ValueError:
            return
        # Coordenada de relleno de GBIF (centro del país o de un estado): no es un lugar de colecta
        if relleno is not None and coordenadas_relleno.motivo(fila, lat, lon, relleno):
            stats["gbif_relleno"] = stats.get("gbif_relleno", 0) + 1
            return
        # Regla única de calidad de GBIF (calidad_gbif.py): no es punto GPS
        if calidad is not None:
            m = calidad.motivo_no_gps(fila)
            if m:
                stats["gbif_calidad_" + m] = stats.get("gbif_calidad_" + m, 0) + 1
                return
        if -74.0 <= lon <= -59.5 and 0.4 <= lat <= 12.6:
            pts = occ_by_sp.setdefault(sp_id, set())
            pt_key = (round(lon, 4), round(lat, 4))
            if pt_key not in pts:
                pts.add(pt_key)
                stats[src_key] += 1

    # 1. GBIF (detecta automáticamente .csv o occurrence.txt y delimitador \t o ,)
    if GBIF_ZIP.exists():
        with zipfile.ZipFile(GBIF_ZIP, "r") as zf:
            member = pick_occurrence_member(zf)
            if member:
                print(f"  Leyendo GBIF: {GBIF_ZIP.name} -> {member}")
                relleno_gbif = coordenadas_relleno.detectar_coordenadas(GBIF_ZIP, member)
                calidad = calidad_gbif.cargar(GBIF_ZIP, member)
                with zf.open(member) as fh:
                    sample = fh.read(4096).decode("utf-8", errors="replace")
                    first_line = sample.splitlines()[0] if sample else ""
                    delim = "\t" if first_line.count("\t") >= first_line.count(",") else ","
                with zf.open(member) as fh:
                    reader = leer_gbif.filas(io.TextIOWrapper(fh, encoding="utf-8", errors="replace", newline=""), delim)
                    for row in reader:
                        stats["gbif_rows"] += 1
                        cc = (row.get("countryCode") or "").strip().upper()
                        if cc and cc != "VE":
                            continue
                        sp_col = row.get("species") or row.get("scientificName") or ""
                        add_point(
                            sp_col,
                            row.get("decimalLongitude"),
                            row.get("decimalLatitude"),
                            row.get("coordinateUncertaintyInMeters"),
                            "gbif_pts",
                            row,
                            relleno_gbif,
                            calidad,
                        )

    # 2. PteridoPortal
    for pzip in sorted(DATA_FUENTES.glob("SymbOutput_*.zip")):
        with zipfile.ZipFile(pzip, "r") as zf:
            member = pick_occurrence_member(zf)
            if not member:
                continue
            print(f"  Leyendo PteridoPortal: {pzip.name} -> {member}")
            raw_bytes = zf.read(member)
            try:
                raw_bytes[:4096].decode("utf-8")
                enc = "utf-8"
            except UnicodeDecodeError:
                enc = "cp1252"
            text = raw_bytes.decode(enc, errors="replace")
            first_line = text.splitlines()[0] if text else ""
            delim = "\t" if first_line.count("\t") > first_line.count(",") else ","
            reader = csv.DictReader(io.StringIO(text), delimiter=delim)
            for row in reader:
                stats["pterido_rows"] += 1
                sp_col = row.get("scientificName") or row.get("sciname") or ""
                add_point(
                    sp_col,
                    row.get("decimalLongitude"),
                    row.get("decimalLatitude"),
                    row.get("coordinateUncertaintyInMeters"),
                    "pterido_pts",
                )

    print(
        f"  Ocurrencias leídas -> GBIF: {stats['gbif_rows']:,} filas ({stats['gbif_pts']:,} loc. únicas) | "
        f"PteridoPortal: {stats['pterido_rows']:,} filas ({stats['pterido_pts']:,} loc. únicas) | "
        f"Especies con GPS: {len(occ_by_sp):,}"
    )
    return occ_by_sp


def indice_paginas_impresas(doc):
    """{página impresa: índice 0-based en el PDF}, leído del número impreso en la cabecera o el pie
    de cada página. Una página sin número se asigna solo si sus vecinas numeradas tienen el mismo
    desfase (misma tirada sin láminas intercaladas); si no, queda fuera y se avisa al pedirla."""
    desfase = {}
    for i in range(len(doc)):
        lineas = [l.strip() for l in doc[i].get_text().splitlines() if l.strip()]
        nums = {int(l) - i for l in lineas[:3] + lineas[-2:] if re.fullmatch(r"\d{1,3}", l)}
        if len(nums) == 1:
            desfase[i] = nums.pop()
    numeradas = sorted(desfase)
    for a, b in zip(numeradas, numeradas[1:]):
        if desfase[a] == desfase[b]:
            for i in range(a + 1, b):
                desfase[i] = desfase[a]
    return {i + d: i for i, d in desfase.items()}


def extract_species_from_redbook_pdf(by_norm):
    """Extrae especies vasculares de flora.json citadas explícitamente en cada ficha del Libro Rojo (2010)."""
    eco_sp = {}
    if not PDF_ECO.exists():
        print(f"  [Aviso] No se encontró {PDF_ECO}")
        return eco_sp

    doc = pymupdf.open(PDF_ECO)
    indice = indice_paginas_impresas(doc)
    pedidas = {p for rs in ECO_PDF_PRINTED_PAGES.values() for a, b in rs for p in range(a, b + 1)}
    pedidas |= {p for segs in ECO_PDF_SEGMENTOS_CAP1.values() for a, b, _, _ in segs for p in range(a, b + 1)}
    faltan = sorted(pedidas - set(indice))
    if faltan:
        raise ValueError(f"Libro Rojo de Ecosistemas: no se localizan en el PDF las páginas impresas {faltan}")

    def texto(p0, p1):
        t = " ".join(doc[indice[p]].get_text() for p in range(p0, p1 + 1)).replace("\xad", "")   # guion blando
        return re.sub(r"\s+", " ", re.sub(r"-\s*\n\s*", "", t))

    def especies(txt, found):
        for m in BINOMIAL_RX.finditer(txt):
            sp_id = by_norm.get(f"{m.group(1).lower()} {m.group(2).lower()}")
            if sp_id is not None:
                found.add(sp_id)

    for eco_name in ECO_PDF_PRINTED_PAGES.keys() | ECO_PDF_SEGMENTOS_CAP1.keys():
        found = set()
        for p_start, p_end in ECO_PDF_PRINTED_PAGES.get(eco_name, []):
            especies(texto(p_start, p_end), found)
        for p_start, p_end, ini, fin in ECO_PDF_SEGMENTOS_CAP1.get(eco_name, []):
            t = texto(p_start, p_end)
            i = t.find(ini)
            j = t.find(fin, i + len(ini)) if fin else len(t)
            if i < 0 or j < 0:
                raise ValueError(f"Libro Rojo de Ecosistemas, {eco_name}: no se encuentra «{ini if i < 0 else fin}» en pp. {p_start}–{p_end}")
            especies(t[i:j], found)
        if found:
            eco_sp[eco_name] = found
    doc.close()
    total_unique = len({sid for s in eco_sp.values() for sid in s})
    print(f"  Libro Rojo de Ecosistemas (2010): {total_unique:,} especies únicas citadas en las fichas")
    return eco_sp


def extract_species_from_regionales(valid_ids, by_norm, by_powo):
    """Extrae especies confirmadas en catálogo base desde inventarios regionales especializados."""
    eco_sp = {}
    por_obra = {}   # {formación: {obra: set(especies)}}: cada inventario por separado, para citarlo
    if not REGIONALES_DIR.exists():
        return eco_sp, por_obra

    obras_usadas = 0
    for obra_id, eco_list in REGIONAL_TO_ECO.items():
        fp = REGIONALES_DIR / f"{obra_id}.json"
        if not fp.exists():
            continue
        data = json.loads(fp.read_text(encoding="utf-8"))
        sp_ids = set()
        for sp in data.get("species", []):
            # por powoId y nombre, nunca por el «baseId» guardado (ids de flora.json inestables)
            sid = by_powo.get(str(sp.get("powoId") or ""))
            if sid is None:
                parts = re.sub(r"[^A-Za-z\- ]", " ", str(sp.get("name") or "")).split()
                sid = by_norm.get(f"{parts[0].lower()} {parts[1].lower()}") if len(parts) >= 2 else None
            if sid is not None and sid in valid_ids:
                sp_ids.add(sid)
        if sp_ids:
            obras_usadas += 1
            for eco_name in eco_list:
                eco_sp.setdefault(eco_name, set()).update(sp_ids)
                por_obra.setdefault(eco_name, {})[obra_id] = sp_ids

    total_unique = len({sid for s in eco_sp.values() for sid in s})
    print(f"  Inventarios regionales especializados ({obras_usadas} obras): {total_unique:,} especies únicas")
    return eco_sp, por_obra


def main():
    if not ECO_GEOJSON.exists():
        raise FileNotFoundError(f"No se encontró {ECO_GEOJSON}")

    print("1. Cargando polígonos de ecosistemas...")
    gj = json.loads(ECO_GEOJSON.read_text(encoding="utf-8"))
    geoms = []
    prep_geoms = []
    geom_ecos = []

    for feat in gj.get("features", []):
        props = feat.get("properties") or {}
        raw_fv = str(props.get("FV_VE") or "").strip()
        canon_fv = FV_CANONICAL_MAP.get(raw_fv)
        if not canon_fv:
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
                geom_ecos.append(canon_fv)
        except Exception:
            continue

    tree = STRtree(geoms)
    print(f"  Polígonos naturales indexados con STRtree: {len(geoms):,}")

    print("2. Cargando catálogo y fuentes de evidencia...")
    valid_ids, by_norm, by_powo = load_species_lookup(FLORA_JSON)
    occ_by_sp = collect_occurrence_points(by_norm)
    book_eco_sp = extract_species_from_redbook_pdf(by_norm)
    reg_eco_sp, reg_por_obra = extract_species_from_regionales(valid_ids, by_norm, by_powo)

    print("3. Ejecutando cruce espacial punto-en-polígono (GBIF + PteridoPortal)...")
    gps_by_sp = {}
    for sp_id, pts in occ_by_sp.items():
        matched = set()
        for lon, lat in pts:
            pt = Point(lon, lat)
            for ci in tree.query(pt):
                eco_name = geom_ecos[ci]
                if eco_name in matched:
                    continue
                if prep_geoms[ci].covers(pt):
                    matched.add(eco_name)
        if matched:
            gps_by_sp[sp_id] = matched

    bib_by_sp = {}
    for eco_name, sids in book_eco_sp.items():
        for sid in sids:
            bib_by_sp.setdefault(sid, set()).add(eco_name)
    for eco_name, sids in reg_eco_sp.items():
        for sid in sids:
            bib_by_sp.setdefault(sid, set()).add(eco_name)

    formaciones = cargar_formaciones_libro_rojo()
    eco_names_sorted = sorted(formaciones.keys())
    eco_to_idx = {name: i for i, name in enumerate(eco_names_sorted)}

    counts_gps = {n: 0 for n in eco_names_sorted}
    counts_bib = {n: 0 for n in eco_names_sorted}
    counts_tot = {n: 0 for n in eco_names_sorted}

    all_sp_ids = sorted(set(gps_by_sp.keys()) | set(bib_by_sp.keys()))
    species_eco_rows = []
    for sp_id in all_sp_ids:
        g_set = gps_by_sp.get(sp_id, set())
        b_full = bib_by_sp.get(sp_id, set())
        b_only = b_full - g_set
        g_idxs = sorted(eco_to_idx[n] for n in g_set if n in eco_to_idx)
        b_idxs = sorted(eco_to_idx[n] for n in b_only if n in eco_to_idx)
        if g_idxs or b_idxs:
            species_eco_rows.append([sp_id, g_idxs, b_idxs])
            for n in g_set:
                if n in counts_gps:
                    counts_gps[n] += 1
            for n in b_full:
                if n in counts_bib:
                    counts_bib[n] += 1
            for n in (g_set | b_full):
                if n in counts_tot:
                    counts_tot[n] += 1

    ecosistemas_meta = []
    for name in eco_names_sorted:
        f = formaciones[name]
        ecosistemas_meta.append({
            "name": name,
            "cat": f["categoria"],
            "criterio": f["criterio"],
            "catPagina": f["pagina_categoria"],
            "catCita": f["cita_categoria"],
            "desc": f["descripcion"],
            "descPagina": f["pagina_descripcion"],
            "speciesTotal": counts_tot[name],
            "speciesGps": counts_gps[name],
            "speciesBib": counts_bib[name],
        })

    out_payload = {
        "meta": {
            "source": "Huber & Oliveira-Miranda (2010); Rodríguez, Rojas-Suárez & Giraldo Hernández (eds., 2010)",
            "geojson": "Altura_ecosistemas_estados_web.geojson",
            "totalGpsSpecies": len(gps_by_sp),
            "totalBibSpecies": len(bib_by_sp),
            "totalVerifiedSpecies": len(species_eco_rows),
            # Nombres de la capa que son la misma formación (FV_CANONICAL_MAP)
            "alias": {k: v for k, v in FV_CANONICAL_MAP.items() if k != v},
        },
        "ecosistemas": ecosistemas_meta,
        # Fuentes bibliográficas COMPLETAS por formación, cada una por separado (sin descontar el GPS):
        #   libroRojo: especies que el Libro Rojo de los Ecosistemas nombra al describir la formación
        #   inventarios: {obra regional hecha en esa formación (REGIONAL_TO_ECO): especies}
        "libroRojo": {n: sorted(book_eco_sp.get(n, ())) for n in eco_names_sorted if book_eco_sp.get(n)},
        "inventarios": {n: {o: sorted(ids) for o, ids in sorted(reg_por_obra[n].items())} for n in eco_names_sorted if reg_por_obra.get(n)},
        "speciesEco": species_eco_rows,
    }

    sellar(out_payload)   # flora_hash del flora.json usado (scripts/flora_hash.py)
    OUT_JSON.write_text(json.dumps(out_payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"\n[OK] Generado {OUT_JSON} ({OUT_JSON.stat().st_size/1024:.1f} KB)")
    print(f"  Especies verificadas totales: {len(species_eco_rows):,} (GPS herbario: {len(gps_by_sp):,} | Bibliografía: {len(bib_by_sp):,})")
    print("\n--- RESUMEN POR ECOSISTEMA (Total | GPS Herbario | Libro Rojo + Regionales) ---")
    for name in eco_names_sorted:
        print(f"  {name:<36} : {counts_tot[name]:>5,} spp. (GPS: {counts_gps[name]:>5,} | Bib: {counts_bib[name]:>4,})")


if __name__ == "__main__":
    main()