# -*- coding: utf-8 -*-
"""
Procesa la capa de Ecosistemas Terrestres de Venezuela (Huber & Oliveira-Miranda, 2010;
Rodríguez et al., 2010) y cruza las especies vasculares válidas del portal (`flora.json`)
usando únicamente evidencia verificable (sin asignaciones artificiales solo por altitud):

  1. Evidencia espacial (Herbario GPS): cruce punto-en-polígono con índice R-tree (STRtree)
     de todos los especímenes georreferenciados de GBIF (`gbif_venezuela.zip`) y
     PteridoPortal (`SymbOutput_*.zip`) contra `Altura_ecosistemas_estados_web.geojson`.
  2. Evidencia bibliográfica — Libro Rojo de los Ecosistemas Terrestres (2010):
     extracción capítulo por capítulo de especies citadas en `libro_rojo_ecosistemas_terrestre.pdf`,
     validadas contra nombres aceptados y sinónimos de `flora.json`.
  3. Evidencia bibliográfica — Catálogos regionales especializados (`docs/data/regionales/*.json`):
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

csv.field_size_limit(min(sys.maxsize, 2**31 - 1))

ROOT = Path(__file__).resolve().parent.parent
DATA_FUENTES = ROOT / "data-fuentes"
DOCS_DATA = ROOT / "docs" / "data"
ECO_GEOJSON = DOCS_DATA / "Altura_ecosistemas_estados_web.geojson"
FLORA_JSON = DOCS_DATA / "flora.json"
REGIONALES_DIR = DOCS_DATA / "regionales"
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

# Rangos altitudinales ecológicos aproximados según Huber & Oliveira-Miranda (2010)
ECO_ALT_BOOK_APROX = {
    "Bosques siempreverdes per se": [0, 1500],
    "Bosques nublados": [500, 3200],
    "Bosques de palmas": [0, 1200],
    "Bosques de pantano": [0, 300],
    "Bosques de manglares": [0, 50],
    "Bosques semideciduos": [0, 1200],
    "Bosques deciduos": [0, 600],
    "Bosques ribereños": [0, 1500],
    "Arbustales siempreverdes per se": [0, 2000],
    "Arbustales espinosos": [0, 1500],
    "Arbustales ribereños": [0, 400],
    "Arbustales litorales": [0, 100],
    "Arbustales y herbazales parameros": [2500, 4800],
    "Arbustales tepuyanos": [1500, 3000],
    "Sabanas abiertas": [0, 1400],
    "Sabanas arbustivas y/o arboladas": [0, 1400],
    "Herbazales de pantano": [0, 300],
    "Herbazales arbustivos sobre arena": [50, 1200],
    "Herbazales tepuyanos": [1500, 3000],
    "Herbazales litorales": [0, 50],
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

ECO_RED_LIST_2010 = {
    "Bosques siempreverdes per se": {"cat": "LC", "label": "Preocupación Menor (LC)", "loss_pct": "~8%", "desc": "Reducción nacional moderada (~8%, ~26.930 km² entre 1988 y 2010); mayor extensión en Guayana."},
    "Bosques nublados": {"cat": "VU", "label": "Vulnerable (VU)", "loss_pct": "Fragmentado", "desc": "Alta fragmentación y presión en cordilleras y cerros aislados; clave para regulación hídrica y endemismos."},
    "Bosques de palmas": {"cat": "LC", "label": "Preocupación Menor (LC)", "loss_pct": "~2,5% país", "desc": "Morichales y chaguaramales (Mauritia, Roystonea, Euterpe); vulnerables a drenaje e intervención local."},
    "Bosques de pantano": {"cat": "LC", "label": "Preocupación Menor (LC)", "loss_pct": "Local", "desc": "Suelos saturados o inundados (Pterocarpus, Symphonia); concentrados en Delta Amacuro y Sucre."},
    "Bosques de manglares": {"cat": "NT", "label": "Casi Amenazada (NT)", "loss_pct": "Presión costera", "desc": "Bosques litorales y estuarinos (Rhizophora, Avicennia, Laguncularia); expuestos a cambios costeros e intervención."},
    "Bosques semideciduos": {"cat": "EN", "label": "En Peligro (EN)", "loss_pct": "Alta pérdida", "desc": "Fuerte transformación histórica a uso agropecuario y sabanización en tierras bajas y piedemontes."},
    "Bosques deciduos": {"cat": "EN", "label": "En Peligro (EN)", "loss_pct": "Alta pérdida", "desc": "Uno de los bosques más intervenidos del norte de Venezuela; remanentes fragmentados en valles y colinas."},
    "Bosques ribereños": {"cat": "LC", "label": "Preocupación Menor (LC)", "loss_pct": "Variable", "desc": "Corredores fluviales de alta diversidad; reducciones locales en piedemontes y expansión en otras cuencas."},
    "Arbustales siempreverdes per se": {"cat": "LC", "label": "Preocupación Menor (LC)", "loss_pct": "Bajo", "desc": "Comunidades leñosas húmedas, especialmente en Guayana (aguas negras y escarpes); alta singularidad florística."},
    "Arbustales espinosos": {"cat": "NT", "label": "Casi Amenazada (NT)", "loss_pct": "Local", "desc": "Espinares y cardonales de zonas áridas y semiáridas; transformación local por pastoreo, leña y urbanización."},
    "Arbustales ribereños": {"cat": "LC", "label": "Preocupación Menor (LC)", "loss_pct": "Bajo", "desc": "Boyales y arbustales inundables de aguas negras (<400 m, Amazonas/Casiquiare); alta especificidad ecológica."},
    "Arbustales litorales": {"cat": "NT", "label": "Casi Amenazada (NT)", "loss_pct": "Costero", "desc": "Matorrales y espinares de franja costera e insular; expuestos a desarrollo costero y turismo."},
    "Arbustales y herbazales parameros": {"cat": "LC", "label": "Preocupación Menor (LC)", "loss_pct": ">30% interv.", "desc": "Páramos andinos (>2.500 m) con alto endemismo (Espeletia); LC nacional con intervención local."},
    "Arbustales tepuyanos": {"cat": "LC", "label": "Preocupación Menor (LC)", "loss_pct": "Bajo", "desc": "Cumbres tepuyanas del Escudo Guayanés (Pantepui); altísimo endemismo y protección legal amplia."},
    "Sabanas abiertas": {"cat": "VU", "label": "Vulnerable (VU)", "loss_pct": "~31%", "desc": "Pérdida estimada cercana a 31% entre 1988 y 2010 por conversión agrícola, forestal y cambios de régimen."},
    "Sabanas arbustivas y/o arboladas": {"cat": "VU", "label": "Vulnerable (VU)", "loss_pct": "~22%", "desc": "Reducción aproximada de 22% entre 1988 y 2010 en Llanos y Guayana por intensificación agropecuaria."},
    "Herbazales de pantano": {"cat": "LC", "label": "Preocupación Menor (LC)", "loss_pct": "Bajo/Local", "desc": "Comunidades herbáceas anegadas del Delta y humedales; LC nacional con presiones puntuales."},
    "Herbazales arbustivos sobre arena": {"cat": "LC", "label": "Preocupación Menor (LC)", "loss_pct": "Bajo/Local", "desc": "Vegetación sobre arenas blancas oligotróficas (Amazonas/Guayana); muy rica en especies endémicas especializadas."},
    "Herbazales tepuyanos": {"cat": "LC", "label": "Preocupación Menor (LC)", "loss_pct": "Bajo", "desc": "Herbazales de turba y roca en cumbres tepuyanas y Gran Sabana; extraordinario endemismo."},
    "Herbazales litorales": {"cat": "NT", "label": "Casi Amenazada (NT)", "loss_pct": "Costero", "desc": "Comunidades halófitas y psamófilas en playas y depresiones salinas; sensibles a ocupación costera."},
}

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

    def add_point(sci_name, lon_s, lat_s, unc_s, src_key):
        if not sci_name or not lon_s or not lat_s:
            return
        if unc_s:
            try:
                if float(str(unc_s).replace(",", ".")) > 15000.0:
                    return
            except ValueError:
                pass
        parts = re.sub(r"[^A-Za-z\- ]", " ", str(sci_name)).split()
        if len(parts) < 2:
            return
        sp_id = by_norm.get(f"{parts[0].lower()} {parts[1].lower()}")
        if not sp_id:
            return
        try:
            lon = float(str(lon_s).replace(",", "."))
            lat = float(str(lat_s).replace(",", "."))
        except ValueError:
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
                with zf.open(member) as fh:
                    sample = fh.read(4096).decode("utf-8", errors="replace")
                    first_line = sample.splitlines()[0] if sample else ""
                    delim = "\t" if first_line.count("\t") >= first_line.count(",") else ","
                with zf.open(member) as fh:
                    reader = csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8", errors="replace"), delimiter=delim)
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
            if sp_id:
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
    if not REGIONALES_DIR.exists():
        return eco_sp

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

    total_unique = len({sid for s in eco_sp.values() for sid in s})
    print(f"  Inventarios regionales especializados ({obras_usadas} obras): {total_unique:,} especies únicas")
    return eco_sp


def main():
    if not ECO_GEOJSON.exists():
        raise FileNotFoundError(f"No se encontró {ECO_GEOJSON}")

    print("1. Cargando polígonos de ecosistemas...")
    gj = json.loads(ECO_GEOJSON.read_text(encoding="utf-8"))
    geoms = []
    prep_geoms = []
    geom_ecos = []
    eco_dem_ranges = {}

    for feat in gj.get("features", []):
        props = feat.get("properties") or {}
        raw_fv = str(props.get("FV_VE") or "").strip()
        canon_fv = FV_CANONICAL_MAP.get(raw_fv)
        if not canon_fv:
            continue
        dn = props.get("DN")
        if dn is not None:
            try:
                dn_val = int(float(dn))
                r = eco_dem_ranges.setdefault(canon_fv, [dn_val, dn_val + 200])
                r[0] = min(r[0], dn_val)
                r[1] = max(r[1], dn_val + 200)
            except ValueError:
                pass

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
    reg_eco_sp = extract_species_from_regionales(valid_ids, by_norm, by_powo)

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

    eco_names_sorted = sorted(ECO_RED_LIST_2010.keys())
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
        rl = ECO_RED_LIST_2010[name]
        book_alt = ECO_ALT_BOOK_APROX.get(name, [0, 3000])
        dem_alt = eco_dem_ranges.get(name, book_alt)
        ecosistemas_meta.append({
            "name": name,
            "cat": rl["cat"],
            "label": rl["label"],
            "lossPct": rl["loss_pct"],
            "desc": rl["desc"],
            "altMinBook": book_alt[0],
            "altMaxBook": book_alt[1],
            "altMinDem": dem_alt[0],
            "altMaxDem": dem_alt[1],
            "altMinEff": book_alt[0],
            "altMaxEff": book_alt[1],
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
        },
        "ecosistemas": ecosistemas_meta,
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