# -*- coding: utf-8 -*-
"""
traducir_wcvp.py
================
Traducción al español de los campos descriptivos de la WCVP que muestra el explorador:

  - lifeform_description (forma de vida, p. ej. «climbing shrub or tree» → «arbusto trepador o árbol»):
    vocabulario cerrado de la WCVP, traducido por palabra con concordancia de género.
  - climate_description (bioma).
  - nombres de las áreas TDWG (niveles 1–3): data-curacion/tdwg_es.csv.

Un término que no esté en estas tablas detiene el proceso: nada se publica a medio traducir.
Uso: lo importa scripts/build_explorador_data.py (paso «wcvp»).
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TDWG_CSV = ROOT / "data-curacion" / "tdwg_es.csv"

# Sustantivos: (español, género). «annual», «perennial» y «biennial» son hierbas en la WCVP.
_NOMBRES = {
    "annual": ("hierba anual", "f"), "perennial": ("hierba perenne", "f"), "biennial": ("hierba bienal", "f"),
    "hydroannual": ("hierba anual acuática", "f"), "hydroperennial": ("hierba perenne acuática", "f"),
    "bamboo": ("bambú", "m"), "chamaephyte": ("caméfito", "m"), "climber": ("trepadora", "f"),
    "epiphyte": ("epífita", "f"), "geophyte": ("geófito", "m"), "hydrogeophyte": ("geófito acuático", "m"),
    "helophyte": ("helófito", "m"), "hemiparasite": ("hemiparásita", "f"), "holoparasite": ("holoparásita", "f"),
    "holomycotroph": ("holomicótrofa", "f"), "liana": ("liana", "f"), "lithophyte": ("litófita", "f"),
    "shrub": ("arbusto", "m"), "subshrub": ("subarbusto", "m"), "hydrosubshrub": ("subarbusto acuático", "m"),
    "tree": ("árbol", "m"), "succulent": ("suculenta", "f"),
}
# Adjetivos: (masculino, femenino)
_ADJ = {
    "annual": ("anual", "anual"), "perennial": ("perenne", "perenne"), "biennial": ("bienal", "bienal"),
    "climbing": ("trepador", "trepadora"), "scrambling": ("escandente", "escandente"),
    "pseudobulbous": ("pseudobulboso", "pseudobulbosa"), "rhizomatous": ("rizomatoso", "rizomatosa"),
    "tuberous": ("tuberoso", "tuberosa"), "bulbous": ("bulboso", "bulbosa"), "caudex": ("con cáudex", "con cáudex"),
    "epiphytic": ("epífito", "epífita"), "lithophytic": ("litófito", "litófita"),
    "hemiepiphytic": ("hemiepífito", "hemiepífita"), "hemillithophytic": ("hemilitófito", "hemilitófita"),
    "hemiparasitic": ("hemiparásito", "hemiparásita"), "holoparasitic": ("holoparásito", "holoparásita"),
    "holomycotrophic": ("holomicotrófico", "holomicotrófica"), "herbaceous": ("herbáceo", "herbácea"),
    "monocarpic": ("monocárpico", "monocárpica"), "semiaquatic": ("semiacuático", "semiacuática"),
    "semisucculent": ("semisuculento", "semisuculenta"), "succulent": ("suculento", "suculenta"),
}
_CLIMA = {
    "wet tropical": "tropical húmedo", "seasonally dry tropical": "tropical estacionalmente seco",
    "subtropical": "subtropical", "montane tropical": "tropical de montaña", "temperate": "templado",
    "subalpine or subarctic": "subalpino o subártico", "desert or dry shrubland": "desierto o matorral seco",
    "subtropical or tropical": "subtropical o tropical",
}


def _elemento(palabras: list[str], nombre_comun: str | None = None) -> str:
    """[«a veces»] adjetivos… sustantivo → «sustantivo adjetivos» con concordancia."""
    a_veces = palabras[:1] == ["sometimes"]
    if a_veces:
        palabras = palabras[1:]
    *mods, nucleo = palabras
    if nucleo not in _NOMBRES:
        raise ValueError(f"forma de vida WCVP: sustantivo desconocido «{nucleo}»")
    nombre, g = _NOMBRES[nucleo]
    adjs = []
    for m in mods:
        if m not in _ADJ:
            raise ValueError(f"forma de vida WCVP: adjetivo desconocido «{m}»")
        adjs.append(_ADJ[m][0 if g == "m" else 1])
    if a_veces and adjs:
        adjs[0] = "a veces " + adjs[0]
    con = [x for x in adjs if x.startswith("con ")]
    return " ".join([nombre] + [x for x in adjs if not x.startswith("con ")] + con)


def forma_de_vida(texto: str) -> str:
    """«climbing shrub or tree» → «arbusto trepador o árbol»;
    «tuberous or rhizomatous geophyte» → «geófito tuberoso o rizomatoso»."""
    t = (texto or "").strip()
    if not t:
        return ""
    items = [i.split() for i in re.split(r",\s*|\s+or\s+", t)]
    # Adjetivo suelto coordinado con el siguiente («epiphytic or lithophytic chamaephyte»)
    if len(items) == 2 and len(items[0]) == 1 and items[0][0] in _ADJ and items[0][0] not in _NOMBRES:
        *mods, nucleo = items[1]
        if nucleo not in _NOMBRES or any(m not in _ADJ for m in mods):
            raise ValueError(f"forma de vida WCVP: «{t}»")
        nombre, g = _NOMBRES[nucleo]
        k = 0 if g == "m" else 1
        return f"{nombre} {_ADJ[items[0][0]][k]} o {' '.join(_ADJ[m][k] for m in mods)}"
    partes = [_elemento(i) for i in items]
    return partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " o " + partes[-1]


def bioma(texto: str) -> str:
    t = (texto or "").strip()
    if not t:
        return ""
    if t not in _CLIMA:
        raise ValueError(f"bioma WCVP sin traducir: «{t}»")
    return _CLIMA[t]


def tabla_tdwg() -> dict[tuple[str, str], str]:
    """{(nivel, clave): nombre en español}; nivel 3 por código, niveles 1–2 por nombre en inglés."""
    with TDWG_CSV.open(encoding="utf-8-sig", newline="") as fh:
        return {(r["nivel"], r["clave"]): r["nombre_es"] for r in csv.DictReader(fh)}


def area_tdwg(tabla: dict, codigo: str, region: str, continente: str) -> tuple[str, str, str]:
    try:
        return tabla[("3", codigo)], tabla[("2", region)], tabla[("1", continente)]
    except KeyError as e:
        raise ValueError(f"área TDWG sin traducir en data-curacion/tdwg_es.csv: {e}") from None
