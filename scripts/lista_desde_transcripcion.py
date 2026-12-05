# -*- coding: utf-8 -*-
"""
lista_desde_transcripcion.py
============================
Lista de especies de una obra regional a partir de su transcripción manual
(data-curacion/transcripciones/<id_obra>.csv), para obras cuya lista está en el PDF como imagen
(sin capa de texto utilizable), o que no publican lista y solo nombran sus especies en tablas
parciales y en la descripción del área estudiada (Las Claritas, Díaz 2014). El extractor genérico
(extraer_pdf_regional.py) tomaba todo binomio del texto corrido, sin página ni control.

Transcripción: columnas `pagina_pdf`, `taxon_impreso` (fila tal como la imprime la obra, con su
autor y su grafía; «*» u otras marcas al principio, según OBRAS[...]["marcas"]). Líneas que
empiezan por «#» = comentario.

Reglas:
  - «Género sp.», «sp. 1» (sin género), «Familia indeterminada» y similares: determinados solo a género; no se escriben
    (no se pueden cruzar con una especie) y se informan;
  - «cf.» / «aff.» se conservan en el nombre y se anotan;
  - rango infraespecífico (subsp., var., f.) se conserva;
  - la grafía es la de la obra; el cruce con la WCVP la resuelve (y deja constancia) o la deja
    sin cruzar. No se corrige aquí.
  - con OBRAS[...]["abreviado"], «E. spicata» es especie del último género escrito completo con esa
    inicial (y se comprueba que lo haya); OBRAS[...]["marcas_final"]: marcas al final del nombre
    («Azorella julianii Mathias & Constance*»), que se anotan;
  - control: el número de especies distintas debe coincidir con el que declara la obra o la
    diferencia debe estar explicada en OBRAS[...]["diferencia"].

Salida: data-fuentes/regionales/csv/<id_obra>.csv (nombre_original, estados, alt_min, alt_max,
notas). Altitud por especie solo si la transcripción trae alt_min / alt_max (material examinado
en el área); las tablas escaneadas no la dan.

Uso:
  python scripts/lista_desde_transcripcion.py <id_obra>
"""
from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRANS = ROOT / "data-curacion" / "transcripciones"
SALIDA = ROOT / "data-fuentes" / "regionales" / "csv"
COLS_OUT = ["nombre_original", "estados", "alt_min", "alt_max", "notas"]

OBRAS = {
    "varzeas_bajo_orinoco_diaz_2006": {
        "cita": "Díaz & Rosales 2006, Tabla 1",
        "marcas": {"*": "común con las planicies inundables del Amazonas (Tabla 1)"},
        "especies": 319, "fuente_total": "Resumen: «82 familias y 212 géneros representados por 319 especies»",
        "diferencia": "La Tabla 1 tiene 326 filas: 37 determinadas solo a género (no se escriben) y 289 con "
                      "epíteto, 287 especies distintas (Inga vera y Zygia latifolia aparecen con dos taxones "
                      "infraespecíficos). Contando las «sp.», la tabla da 324 especies frente a 319 del resumen: "
                      "la diferencia es de la propia obra.",
    },
    "las_claritas_sifontes_diaz_2014": {
        "cita": "Díaz 2014, Tabla II y sección «Estructura»",
        "especies": 38, "fuente_total": "Resultados (p. 73): «unas 30 familias y 38 especies»",
        "diferencia": "La obra no publica la lista: solo se pueden escribir las 10 especies de la Tabla II "
                      "(p. 74) y las que la sección «Estructura» (p. 75) nombra en el bosque muestreado: "
                      "20 especies y 7 determinadas solo a género. El resumen habla de 32 especies con IVI y "
                      "la Tabla III de 34: la obra no es coherente en el total.",
    },
    "yuca_zulia_pacheco_2007": {
        "cita": "Pacheco et al. 2007, Tabla 1",
        "especies": 83, "fuente_total": "Resumen y Resultados (pp. 96 y 100): «27 familias y 93 especies»",
        "diferencia": "83 especies con epíteto y 10 filas determinadas solo a género (no se escriben) = 93 "
                      "(19 monocotiledóneas y 74 dicotiledóneas, como dice la obra).",
    },
    "cerro_la_gruta_noguera_2004": {
        "cita": "Noguera & Ruiz-Zapata 2004, Tabla I",
        "especies": 85, "fuente_total": "Compendio y Resultados (pp. 83 y 87): «42 familias, 85 géneros y 94 especies»",
        "diferencia": "93 filas en la Tabla I (pp. 98-103): 85 especies con epíteto (7 «cf.», anotadas), 4 solo a "
                      "género (Macfadyena, Dalechampia, Struthantus, Solanum) y 4 indeterminadas (Gramineae, Myrtaceae, "
                      "Orchidaceae 2 y 3) = 93 frente a 94 del texto: 1 sin localizar (la tabla no imprime "
                      "«Orchidaceae indeterminada 1»). Trema micrantha figura sin marca de parcela (p. 102) y se escribe.",
    },
    "passiflora_hato_pinero_delascio_2006": {
        "cita": "Delascio-Chitty 2006, PDF de la revista",
        "especies": 7, "fuente_total": "Resumen: «siete especies y tres variedades»",
    },
    "desembocadura_rio_yaracuy_2025": {
        "cita": "Díaz-Pérez et al. 2025, Tabla 2",
        "especies": 8, "fuente_total": "Composición florística (p. 114): «8 especies pertenecientes a 6 familias»",
        "diferencia": "7 especies con epíteto y 1 determinada solo a género (Attalea sp.) = 8.",
    },
    "polylepis_merida_delgado_2025": {
        "cita": "Delgado & León-Vargas 2023 [2025], Tabla 3",
        "abreviado": True,
        "marcas_final": {"**": "especie introducida y naturalizada según la obra (Tabla 3)",
                         "*": "endémica según la obra (Tabla 3)"},
        "especies": 133, "fuente_total": "Resumen: «un total de 133 especies distribuidas en 87 géneros y 37 familias»",
        "diferencia": "133 filas = 132 binomios + Lycopodium clavatum subsp. contiguum, que la obra cuenta como "
                      "taxón aparte (133 del resumen). La discusión (p. 57) habla de 134: errata de la obra.",
    },
    "bambusoideae_yaracuy_marquez_2013": {
        "cita": "Márquez et al. 2013, Tabla I",
        "especies": 11, "fuente_total": "Resumen: «un total de 11 especies en los cinco municipios»",
        "diferencia": "9 especies con epíteto (Bambusa vulgaris con sus variedades vulgaris y vittata) y 2 "
                      "determinadas solo a género (Fargesia sp., Pleioblastus sp.) = 11.",
    },
}

INFRA = r"(?:subsp|ssp|var|f)\."
RE_TAXON = re.compile(
    rf"^(?P<gen>[A-Z][a-z]+)\s+(?P<q>(?:cf|aff)\.?\s+)?(?P<ep>[a-z][a-z\-]+)"
    rf"(?:.*?\s(?P<rango>{INFRA})\s+(?P<infra>[a-z][a-z\-]+))?")


def leer(id_obra: str):
    p = TRANS / f"{id_obra}.csv"
    with p.open(encoding="utf-8") as fh:
        return list(csv.DictReader(l for l in fh if not l.startswith("#")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("id_obra", choices=sorted(OBRAS))
    a = ap.parse_args()
    cfg = OBRAS[a.id_obra]
    filas, solo_genero, especies = [], [], set()
    ultimo_genero = None
    for r in leer(a.id_obra):
        t = r["taxon_impreso"].strip()
        notas = []
        for m, txt in sorted(cfg.get("marcas_final", {}).items(), key=lambda x: -len(x[0])):
            if t.endswith(m):
                notas.append(txt)
                break
        for m, txt in cfg.get("marcas", {}).items():
            if t.startswith(m):
                t = t[len(m):].strip()
                notas.append(txt)
        ma = re.match(r"^([A-Z])\.\s+(?=[a-z])", t)
        if cfg.get("abreviado") and ma:
            if not ultimo_genero or ultimo_genero[0] != ma.group(1):
                raise SystemExit(f"Género abreviado sin género previo con esa inicial: {t}")
            t_lista = t
            t = ultimo_genero + " " + t[ma.end():]
        else:
            t_lista = t
        mt = RE_TAXON.match(t)
        if not mt or mt["ep"] in ("sp", "spp", "indeterminada", "indeterminado", "indet"):
            solo_genero.append(t)
            continue
        nombre = f"{mt['gen']} {mt['ep']}"
        if mt["q"]:
            q = mt["q"].strip().rstrip(".") + "."
            nombre = f"{mt['gen']} {q} {mt['ep']}"
            notas.append(f"determinada como «{q}» en la obra")
        if mt["rango"]:
            nombre += f" {mt['rango']} {mt['infra']}"
        especies.add((mt["gen"], mt["ep"]))
        ultimo_genero = mt["gen"]
        # altitud opcional (columnas alt_min / alt_max de la transcripción): la que la obra da al
        # material examinado en el área (Delascio-Chitty 2006), nunca la de la especie en el país
        filas.append({"nombre_original": nombre, "estados": "", "alt_min": (r.get("alt_min") or "").strip(),
                      "alt_max": (r.get("alt_max") or "").strip(),
                      "notas": "; ".join([f"{cfg['cita']} (PDF p. {r['pagina_pdf']}): {t_lista}"] + notas)})
    print(f"{a.id_obra}: {len(filas)} filas con epíteto, {len(especies)} especies; "
          f"{len(solo_genero)} solo a género (no se escriben). La obra declara {cfg['especies']} "
          f"({cfg['fuente_total']}).")
    if len(especies) != cfg["especies"] and not cfg.get("diferencia"):
        raise SystemExit("Diferencia sin explicar: añadir OBRAS[...]['diferencia']")
    out = SALIDA / f"{a.id_obra}.csv"
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS_OUT, lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    print(f"Escrito {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
