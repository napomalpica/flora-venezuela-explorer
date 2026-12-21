# -*- coding: utf-8 -*-
"""
territorio.py
=============
Definición única del territorio venezolano en las áreas TDWG (nivel 3) de la WCVP y regla
de endemismo según WCVP. La usan build_web_data.py, build_explorador_data.py,
lista_roja_2020.py y notas_endemismo.py.

  - VEN = Venezuela continental; VNA = Antillas Venezolanas (islas venezolanas).
    En la WCVP, Aruba es ARU y Bonaire/Curaçao son NLA (Netherlands Antilles), así que VNA
    solo cubre territorio venezolano. Comprobado en el volcado WCVP de GBIF
    (DOI 10.15468/6h8ucr): Agave arubensis -> ARU; Pavonia cochensis (isla de Coche) -> VNA.
  - Endémica según WCVP: el conjunto de áreas nativas no está vacío, está contenido en
    {VEN, VNA} y ninguna lleva la marca location_doubtful.
"""
from __future__ import annotations

AREAS_VENEZUELA = frozenset({"VEN", "VNA"})
# Techo de altitud de Venezuela (Pico Bolívar ≈ 4.978 m): ninguna altitud de una fuente puede
# superarlo. Única definición para el Excel del Catálogo, GBIF y las fichas (auditoría E1, 2026-12-12:
# las fichas aceptaban hasta 5.100 m y publicaban 5.060 m en dos especies de tierras bajas y medias).
TECHO_ALTITUD_M = 5000
FLAG_DUDOSA = 2          # wcvp.json: 1 = extinto en el área, 2 = localidad dudosa

# Áreas TDWG vecinas de Venezuela (auditar_respaldo_especies.py): frontera terrestre (CLM, BZN,
# GUY), Trinidad y Tobago (TRT), el resto del Escudo Guayanés (SUR, FRG) y las islas frente a
# Falcón (ARU = Aruba; NLA = Bonaire y Curaçao).
PAISES_VECINOS = frozenset({"CLM", "BZN", "GUY", "TRT", "SUR", "FRG", "ARU", "NLA"})

# Zona cercana a Venezuela (decisión del autor, 2026-12-08): los países vecinos más
# las Antillas Menores (LEE = Islas de Sotavento, WIN = Islas de Barlovento), Panamá (PAN) y Ecuador
# (ECU, por la continuidad de los Andes a través de Colombia). Una especie sin estatus WCVP en
# Venezuela que POWO da nativa en esta zona puede estar en el país; si la da nativa solo
# FUERA de esta zona, la ficha lo advierte. No cambia el estatus ni el nivel de respaldo.
ZONA_CERCANA = PAISES_VECINOS | frozenset({"LEE", "WIN", "PAN", "ECU"})

# Región neotropical = continente TDWG 8 (Southern America: Sudamérica, Centroamérica y Caribe)
# más la región 79 (México), que el esquema pone en el continente 7. Se deriva de la jerarquía
# de wcvp.json["areas"] ([código, nombre, región, continente], nombres de data-curacion/tdwg_es.csv).
CONTINENTE_NEOTROPICAL = "Sudamérica, Centroamérica y Caribe"
REGION_MEXICO = "México"


def areas_neotropicales(areas) -> frozenset:
    """Códigos TDWG de nivel 3 de la región neotropical, a partir de wcvp.json["areas"]."""
    codigos = frozenset(a[0] for a in areas if a[3] == CONTINENTE_NEOTROPICAL or a[2] == REGION_MEXICO)
    faltan = (AREAS_VENEZUELA | PAISES_VECINOS | {"MXT"}) - codigos
    if faltan:
        raise ValueError(f"Jerarquía TDWG inesperada en wcvp.json: faltan {sorted(faltan)}")
    return codigos


def endemica_wcvp(nat, areas) -> bool | None:
    """nat: lista de wcvp.json ("nat": índice de área o [índice, flags]); areas: wcvp.json["areas"].
    True si la WCVP la da como nativa solo de Venezuela; False si la registra nativa fuera (o con
    localidad dudosa); None si la WCVP no tiene distribución nativa para el taxón."""
    if not nat:
        return None
    items = [(x, 0) if isinstance(x, int) else (x[0], x[1]) for x in nat]
    return all(areas[i][0] in AREAS_VENEZUELA and not fl & FLAG_DUDOSA for i, fl in items)


# Nombres en español de las áreas TDWG más frecuentes en las notas (el resto conserva el
# nombre de la WCVP). Brummitt (2001), World Geographical Scheme for Recording Plant Distributions.
AREAS_ES = {
    "VEN": "Venezuela", "VNA": "Antillas Venezolanas", "CLM": "Colombia", "BZN": "Brasil (Norte)",
    "GUY": "Guyana", "ECU": "Ecuador", "PER": "Perú", "BOL": "Bolivia", "FRG": "Guayana Francesa",
    "COS": "Costa Rica", "SUR": "Surinam", "PAN": "Panamá", "MXT": "México (Sureste)",
    "TRT": "Trinidad y Tobago", "BZC": "Brasil (Centro-Oeste)", "GUA": "Guatemala",
    "MXS": "México (Suroeste)", "MXG": "México (Golfo)", "BZE": "Brasil (Nordeste)", "BLZ": "Belice",
    "BZL": "Brasil (Sureste)", "HON": "Honduras", "NIC": "Nicaragua", "LEE": "Islas de Sotavento (Antillas Menores)",
    "WIN": "Islas de Barlovento (Antillas Menores)", "ELS": "El Salvador", "MXE": "México (Noreste)",
    "MXC": "México (Centro)", "HAI": "Haití", "DOM": "República Dominicana", "CUB": "Cuba",
    "JAM": "Jamaica", "NLA": "Antillas Neerlandesas (Bonaire y Curaçao)", "MXN": "México (Noroeste)",
    "BZS": "Brasil (Sur)", "PUE": "Puerto Rico", "AGE": "Argentina (Noreste)", "ARU": "Aruba",
    "ZAI": "República Democrática del Congo", "IND": "India", "SPA": "España", "POR": "Portugal",
    "FRA": "Francia", "CHC": "China (Centro-Sur)", "BAH": "Bahamas",
}


def nombre_area(code: str, nombre_wcvp: str) -> str:
    return AREAS_ES.get(code, nombre_wcvp)

# Un punto que cae fuera de la capa de estados por menos de esta distancia (línea de costa o ribera
# dibujada con poca precisión) pertenece al estado más cercano. Única definición: procesar_gbif.py,
# calidad_gbif.py, build_explorador_data.py y asignar_poligonos_regionales.py.
TOLERANCIA_FRONTERA_KM = 0.5
TOLERANCIA_FRONTERA_GRADOS = TOLERANCIA_FRONTERA_KM / 111.0

# Guayana Esequiba: el estudio no la incluye y los mapas la dibujan vacía (decisión del autor, 2026-12-21).
# Un punto dentro de su contorno y a más de esta distancia de todo estado no se publica (mismo umbral que el
# conflicto de estado, calidad_gbif.py). Más cerca se conserva: en la zona del Roraima los trazados de las
# capas de estados y de municipios difieren unos kilómetros.
DIST_ESEQUIBO_KM = 10.0


def en_esequiba(puntos) -> list[bool]:
    """Para cada (lat, lon): si queda dentro de la Guayana Esequiba, lejos del límite de los estados."""
    import json
    from pathlib import Path

    import shapely
    from shapely.geometry import shape
    datos = Path(__file__).resolve().parents[1] / "docs" / "explorador" / "data"
    leer = lambda n: [shape(f["geometry"]) for f in json.loads((datos / n).read_text(encoding="utf-8"))["features"]]  # noqa: E731
    puntos = list(puntos)
    dentro = shapely.contains_xy(leer("guayana_esequiba.geojson")[0], [p[1] for p in puntos], [p[0] for p in puntos])
    estados = leer("estados.geojson")
    return [bool(d) and min(e.distance(shapely.Point(p[1], p[0])) for e in estados) * 111.0 > DIST_ESEQUIBO_KM
            for d, p in zip(dentro, puntos)]
