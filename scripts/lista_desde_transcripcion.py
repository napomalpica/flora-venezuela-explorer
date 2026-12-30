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
  - columna opcional `nota`: nota de la fila (p. ej. «nuevo registro para el estado según la obra»,
    «observada y no colectada»), que se añade a las notas;
  - OBRAS[...]["con_autor"]: nombre_original con el autor impreso (desempate de homónimos, regla 8);
  - OBRAS[...]["no_cuentan"]: {nombre: motivo} de filas que la obra imprime pero que no se escriben
    porque otra obra dice que el nombre está mal aplicado en Venezuela (decisión del autor) o porque la
    propia obra da la especie por desaparecida del área; el motivo,
    con su cita, queda aquí y en la nota de la ficha (protologos_ubicacion.csv);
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
    "maigualida_zent_2004": {
        "cita": "Zent & Zent 2004, Tabla 2",
        "abreviado": True,
        "especies": 533, "fuente_total": "Resumen (p. 2453): «65 families, 232 genera and 533 species» en las 4 ha",
        "diferencia": "La obra no publica la lista completa: solo la Tabla 2, con las 25 especies de mayor IVI de "
                      "cada parcela (100 filas). Se escriben las que tienen epíteto; cada fila lleva el estado de "
                      "su parcela.",
    },
    "unellez_guanare_aponte_2017": {
        "cita": "Aponte et al. 2017, Anexo A",
        "marcas_final": {"*+": "en las parcelas de este estudio y en las de Falcón (2010) (Anexo A)",
                         "*": "en las parcelas de este estudio (Anexo A)",
                         "+": "en las parcelas de Falcón (2010), en el mismo campus y la finca San Miguel (Anexo A)"},
        "especies": 98, "fuente_total": "Resultados (p. 453): «un listado de 98 especies, 84 géneros y 41 familias», "
                                         "con «cinco especies identificadas hasta género o familia y dos sin identificar»",
        "diferencia": "El Anexo A tiene 95 filas: 89 con epíteto, 4 solo a género (Mikania, Cordia, Eugenia, Marlierea) "
                      "y 2 lianas sin identificar. Frente a las 98 del texto faltan 3 filas en el anexo: diferencia "
                      "de la propia obra.",
    },
    "paramo_guaramacal_cuello_2010": {
        "cita": "Cuello et al. 2010, Appendix 1",
        "abreviado": True,
        "marcas_final": {"*": "introducida según la obra (Appendix 1)"},
        "no_cuentan": {
            "Elaphoglossum muscosum": "Vasco (2011, Blumea 56(2): 186 y 189) restringe E. muscosum a México, "
                "Centroamérica septentrional, las Antillas Mayores y el sur de Brasil, y dice que en el norte de "
                "Sudamérica el nombre se aplica a E. lehmannianum; lo más probable es que la cita de Guaramacal "
                "sea esa misma aplicación (decisión del autor, 2026-12-06)",
        },
        "especies": 229, "fuente_total": "Methods (p. 179): «255 vascular plant taxa» en el Appendix 1; "
                                          "229 determinadas a especie o infraespecie (p. 180)",
        "diferencia": "255 filas = 255 taxones de la p. 179: 230 con epíteto (4 marcadas «*», introducidas; la obra excluye 3 malezas de sus análisis y cuenta 229). Se escriben las que "
                      "tienen epíteto; no se escriben las determinadas solo a género, «Puya sp. nov.» ni la fórmula "
                      "de híbrido Hypericum juniperinum × cardonae. Los nombres «ined.» (no publicados) se escriben "
                      "tal como los imprime la obra y el cruce con la WCVP los deja sin unir.",
    },
    "bosques_guaramacal_cuello_2009": {
        "cita": "Cuello & Cleef 2009, Appendix 1",
        "abreviado": True,
        "especies": 486, "fuente_total": "Resultados (p. 114): 388 morfoespecies en las parcelas (309 determinadas "
                                         "a especie, 55 a género, 9 a familia y 15 sin determinar) y «an additional "
                                         "177 species» anotadas o colectadas para describir el bosque, fuera de las parcelas",
        "diferencia": "El Appendix 1 (pp. 149-152) tiene 528 entradas: 460 con epíteto (459 especies; las de «*», "
                      "anotadas fuera de las parcelas, se anotan) y 68 determinadas solo a género («sp.», «sp.1», "
                      "«Pilea A») o indeterminadas, que no se escriben. La obra no suma sus dos cifras en un total: "
                      "309 determinadas a especie en las parcelas + 177 adicionales = 486; la diferencia con 459 es "
                      "de la propia obra (las 177 incluyen entradas solo a género).",
    },
    "la_montana_merida_kelly_1994": {
        "cita": "Kelly et al. 1994, Tabla 2",
        "no_cuentan": {
            "Elaphoglossum muscosum": "Vasco (2011, Blumea 56(2): 186 y 189) restringe E. muscosum a México, "
                "Centroamérica septentrional, las Antillas Mayores y el sur de Brasil, y dice que en el norte de "
                "Sudamérica el nombre se aplica a E. lehmannianum; se trata como en Cuello et al. (2010)",
        },
        "especies": 219, "fuente_total": "Resultados (p. 433) y resumen: «219 taxa» en la parcela de 1,5 ha (Tabla 2)",
        "diferencia": "La Tabla 2 numera los 219 taxones. Se escriben los que tienen epíteto; los determinados solo a "
                      "género, a familia o sin determinar («indet», «Lauraceae (8 morphospecies)») no se escriben.",
    },
    "epifitas_la_montana_kelly_2004": {
        "cita": "Kelly et al. 2004, Appendix 1",
        "no_cuentan": {
            "Elaphoglossum muscosum": "Vasco (2011, Blumea 56(2): 186 y 189) restringe E. muscosum a México, "
                "Centroamérica septentrional, las Antillas Mayores y el sur de Brasil, y dice que en el norte de "
                "Sudamérica el nombre se aplica a E. lehmannianum; se trata como en Cuello et al. (2010)",
        },
        "especies": 159, "fuente_total": "Tabla 2 (p. 646): especies vasculares dependientes de toda la parcela de 1,5 ha "
                                         "(17 + 3 + 5 + 6 + 84 + 4 trepadoras, hemiepífitas, hemiparásitas y epífitas "
                                         "angiospermas, y 4 + 36 pteridófitos = 159)",
        "diferencia": "159 filas vasculares en el Appendix 1 = 159 de la Tabla 2. Se escriben las que tienen epíteto; las "
                      "determinadas solo a género o a familia no se escriben. Briófitos y líquenes no se toman.",
    },
    "bajo_caura_rosales_2001": {
        "cita": "Rosales et al. 2001, Tabla 2",
        "especies": 90, "fuente_total": "Resultados (p. 106): «A list of 90 species with at least 10 individuals in the "
                                        "51 sample plots» (Tabla 2); la riqueza total del corredor es de 258 especies (p. 106), "
                                        "pero la obra no publica esa lista",
        "diferencia": "La Tabla 2 (pp. 109-111) tiene 90 filas: 83 con epíteto, 4 solo a género («Licania sp.», «Trichilia sp.») "
                      "y 3 solo a familia (no se escriben).",
    },
    "caatinga_la_esmeralda_coomes_1996": {
        "cita": "Coomes & Grubb 1996, Tablas 6 y 7",
        "abreviado": True,
        "especies": 77, "fuente_total": "La obra no da un total de especies: se toman todas las filas de las Tablas 6 "
                                        "(árboles y arbustos) y 7 (hierbas, trepadoras y epífitas)",
        "diferencia": "77 filas con nombre (sin las «Unknown genus», «Undetermined», «unidentified» ni «Fern sp.»). Se "
                      "escriben las que tienen epíteto; las determinadas solo a género no se escriben.",
    },
    "sabanas_parupa_ramirez_2007": {
        "cita": "Ramírez et al. 2007, Tabla A1",
        "especies": 106, "fuente_total": "Resultados (p. 319): «The number of species recorded in all studied savannas "
                                         "was 106 (Appendix 1)»",
        "diferencia": "106 filas en la Tabla A1: 105 con epíteto y «Axonopus sp.» (solo a género, no se escribe).",
    },
    "trepadoras_joti_zent_2016": {
        "cita": "Zent & Zent 2016, Tabla 1",
        "especies": 136, "fuente_total": "Resumen: «alrededor de 130 especies (en 50 familias)» determinadas; la Tabla 1 "
                                         "tiene 136 filas con nombre latino",
        "diferencia": "136 filas con nombre latino (algunos nombres se repiten en varias filas, una por nombre jotï). Se "
                      "escriben las que tienen epíteto; las determinadas solo a género no se escriben. La obra no "
                      "explica los códigos de localidad de cada fila: se usan los estados de la obra (AM BO).",
    },
    "rio_aro_pemon_delascio_2020": {
        "cita": "Delascio-Chitty & Rivas 2020, Tabla 3 y texto",
        "con_autor": True,
        "especies": 68, "fuente_total": "Resumen y Tabla 2 (pp. 37 y 41): «68 especies con una función utilitaria»",
        "diferencia": "Tabla 3: 68 especies = 68. Se añaden 13 maderables de la cuenca (p. 45) y 17 cultivos observados "
                      "(pp. 45-46) que la tabla no incluye. La lista de las 563 especies colectadas no se publica.",
    },
    "karina_caris_diaz_2024": {
        "cita": "Díaz-Pérez & Rivero 2024, Tabla 1",
        "con_autor": True,
        "especies": 10, "fuente_total": "Resumen y Resultados (pp. 238 y 241): «10 especies vegetales útiles»",
        "diferencia": "10 filas en la Tabla 1; Piper sp. e Imperata sp. están determinadas solo a género y no se escriben.",
    },
    "palmas_rio_aro_delascio_2019": {
        "cita": "Delascio-Chitty 2019b",
        "con_autor": True,
        "especies": 16, "fuente_total": "Resumen (p. 31): «13 géneros y 16 especies»",
    },
    "huertos_piaroa_heckler_2004": {
        "cita": "Heckler 2004",
        "con_autor": True,
        "especies": 66, "fuente_total": "La obra no da un total; el Apéndice 1 (pp. 229-232) tiene 66 filas con epíteto",
        "diferencia": "65 especies en 66 filas: Capsicum annuum figura como cultivada tradicional y como silvestre. No se escriben las plantas determinadas solo a género.",
    },
    "rio_la_palma_berlingeri_2012": {
        "cita": "Berlingeri et al. 2012",
        "con_autor": True,
        "especies": 117, "fuente_total": "Resumen (p. 219): 117 especies",
        "diferencia": "El Anexo 1 tiene 83 taxones con epíteto; los demás están determinados solo a género y no se escriben.",
    },
    "mineria_bolivar_diaz_2009": {
        "cita": "Díaz-Pérez & Elcoro 2009",
        "con_autor": True,
        "especies": 157, "fuente_total": "Resumen (p. 453): 157 especies",
        "diferencia": "157 filas en la Tabla 1 = 157; las determinadas solo a género no se escriben.",
    },
    "cayo_borracho_barrios_2011": {
        "cita": "Barrios & Ramírez 2011",
        "con_autor": True,
        "especies": 23, "fuente_total": "Tabla 1 (pp. 261-262): 23 especies",
        "diferencia": "23 filas = 23; Chamaesyce sp. no se escribe.",
    },
    "rio_moron_diaz_2006": {
        "cita": "Díaz & Ortega 2006",
        "con_autor": True,
        "especies": 455, "fuente_total": "La obra declara 455 especies",
        "diferencia": "La Tabla 1 publicada tiene unas 440 filas, contadas las indeterminadas; solo se escriben las que tienen epíteto.",
    },
    "rio_del_medio_cardozo_2007": {
        "cita": "Cardozo López & Conde 2007",
        "con_autor": True,
        "especies": 72, "fuente_total": "La obra declara 72 especies",
        "diferencia": "55 con epíteto en el Anexo 1; las demás están determinadas solo a género o familia.",
    },
    "manglar_borburata_castillo_2025": {
        "cita": "Castillo et al. 2025, Tabla 1",
        "con_autor": True,
        "especies": 3, "fuente_total": "Tabla 1 (p. 97): 3 especies",
    },
    "cleome_aragua_ruiz_2006": {
        "cita": "Ruiz Zapata 2006",
        "con_autor": True,
        "especies": 8, "fuente_total": "Resultados: ocho especies de Cleome",
    },
    "orquideoflorula_la_cuchilla_leopardi_2010": {
        "cita": "Leopardi 2010, Tabla 1",
        "con_autor": True,
        "especies": 47, "fuente_total": "Resultados (p. 542): 47 especies",
        "diferencia": "47 = 41 que cuentan + 4 que la obra solo da como afines («aff.») + Lockhartia sp. y Mormodes sp.",
        "no_cuentan": {
            "Cyrtopodium aff. willmorei": "la obra solo la da como afín",
            "Epidendrum secundum": "la obra la da como «vel sp. aff.»",
            "Epidendrum aff. siphonosepalum": "la obra solo la da como afín",
            "Govenia utriculata": "la obra la da como «vel sp. aff.»",
        },
    },
    "manglares_la_tortuga_del_monaco_2010": {
        "cita": "Del Mónaco et al. 2010",
        "especies": 4, "fuente_total": "Tabla 1 (p. 305) y praderas de Thalassia (p. 301): 3 mangles y 1 hierba marina",
    },
    "orquideoflorula_araya_leopardi_2009": {
        "cita": "Leopardi et al. 2009",
        "con_autor": True,
        "especies": 8, "fuente_total": "Resultados (p. 162): ocho especies",
    },
    "halofitas_falcon_medina_2008": {
        "cita": "Medina et al. 2008",
        "con_autor": True,
        "especies": 18, "fuente_total": "Resultados (p. 55): 18 especies",
    },
    "pteridofitas_el_guacharo_caldera_2021": {
        "cita": "Caldera-Vera et al. 2021, Tabla 1",
        "con_autor": True,
        "especies": 66, "fuente_total": "Resultados (p. 51): 66 especies",
    },
    "mina_la_victoria_diaz_2009": {
        "cita": "Díaz & Febres 2009, Cuadro 1",
        "con_autor": True,
        "especies": 61, "fuente_total": "Resultados (p. 101): 61 especies y 52 géneros",
        "diferencia": "El Cuadro 1 tiene 67 filas con epíteto y Phoradendron sp.: la diferencia con las 61 del texto es de la propia obra.",
    },
    "malezas_maracaibo_villarreal_2010": {
        "cita": "Villarreal et al. 2010, Tabla 1",
        "abreviado": True,
        "con_autor": True,
        "especies": 85, "fuente_total": "Resumen y Tabla 1: 85 especies",
        "diferencia": "83 con epíteto; Centrosema sp. y Ludwigia sp. no se escriben.",
    },
    "asa_karon_diaz_perez_2022": {
        "cita": "Díaz-Pérez et al. 2022 [2023]",
        "no_cuentan": {
            "Emmotum fagifolium": "Duno de Stefano (2013, p. 170) lo limita a las tierras bajas de las Guayanas y Brasil; "
                "la planta de Venezuela es E. conjunctum (también Nuevo Catálogo 2008, p. 421)",
        },
        "especies": 304, "fuente_total": "Texto (p. 7): 304 especies; el resumen dice 344 taxones",
        "diferencia": "La obra remite a un Anexo 1 que el PDF publicado no trae: la lista sale de las Tablas 1-10 (310 nombres distintos con epíteto, contadas las variantes de grafía). El resumen y el texto dan totales distintos.",
    },
    "punta_delgada_bello_2020": {
        "cita": "Bello Pulido et al. 2020",
        "con_autor": True,
        "especies": 181, "fuente_total": "La obra declara 181 especies",
        "diferencia": "181 filas = 181; Azolla sp. no se escribe.",
    },
    "fosas_san_tome_gordon_2018": {
        "cita": "Gordon-Colón et al. 2018",
        "con_autor": True,
        "especies": 49, "fuente_total": "Tabla 1 (pp. 12-13): 49 especies",
        "diferencia": "49 filas = 49; Pavonia sp. no se escribe.",
    },
    "rio_quediches_alvarado_2010": {
        "cita": "Alvarado Álvarez 2010",
        "con_autor": True,
        "especies": 24, "fuente_total": "La obra declara 24 especies",
        "diferencia": "18 con epíteto en la Tabla II; las demás están determinadas solo a género.",
    },
    "cerro_la_gruta_noguera_2002": {
        "cita": "Noguera & Ruiz Zapata 2002",
        "especies": 188, "fuente_total": "Tablas V-IX (pp. 130-136): 188 = 77 + 36 + 31 + 36 + 8",
        "diferencia": "175 con epíteto; las demás están determinadas solo a género o sin determinar.",
    },
    "pelelojo_jaramillo_2014": {
        "cita": "Jaramillo et al. 2014",
        "con_autor": True,
        "especies": 82, "fuente_total": "82 especies en la Tabla II",
        "diferencia": "82 filas = 82; no se escriben las cinco que la obra da como compradas en el mercado ni Tagetes sp.",
    },
    "palmas_zulia_arias_2012": {
        "cita": "Arias & Stauffer 2012",
        "con_autor": True,
        "especies": 27, "fuente_total": "Tabla I (pp. 122-123): 27 taxones",
        "diferencia": "27 filas = 27; las tres determinadas solo a género no se escriben y Euterpe precatoria figura con dos variedades.",
    },
    "subparamo_pittier_ortiz_2017": {
        "cita": "Ortiz & Fernández-Badillo 2017",
        "con_autor": True,
        "no_cuentan": {"Lycopodium vestitum": "Meier (2004, p. 258): nombre mal aplicado en la cordillera de la Costa (El Ávila)"},
        "especies": 97, "fuente_total": "Resumen (p. 19): 97 especies",
        "diferencia": "La obra no publica la lista: solo se escriben las especies que nombra en el texto.",
    },
    "rios_paria_gordon_2003": {
        "cita": "Gordon 2003",
        "con_autor": True,
        "especies": 110, "fuente_total": "La obra declara 110 especies",
        "diferencia": "El Anexo 1 publica 80 con epíteto; los 10 helechos no se listan y las demás están determinadas solo a género.",
    },
    "estacion_llanos_ramirez_2003": {
        "cita": "Ramírez 2003",
        "especies": 220, "fuente_total": "La obra declara 220 especies",
    },
    "lago_guanoco_gonzalez_2004": {
        "cita": "González & Vásquez 2004",
        "especies": 38, "fuente_total": "La obra no da un total: especies que nombra como presentes en el lago",
    },
    "palmas_surumoni_stauffer_2000": {
        "cita": "Stauffer & Listabarth 2000",
        "especies": 20, "fuente_total": "Tabla 1 (p. 14): 20 especies",
    },
    "epifitas_surumoni_hernandez_2000": {
        "cita": "Hernández-Rosas 2000",
        "especies": 11, "fuente_total": "La obra no publica la lista completa: 11 especies nombradas en la p. 49",
    },
    "sabanas_venturini_gordon_2001": {
        "cita": "Gordon et al. 2001",
        "con_autor": True,
        "especies": 5, "fuente_total": "Resumen y Tabla 3 (p. 46): 5 especies",
    },
    "agricultura_pume_saturno_2016": {
        "cita": "Saturno & Zent 2016",
        "especies": 14, "fuente_total": "La obra no da un total: se toman las 14 especies con nombre científico completo "
                                        "del Cuadro 1, del texto (pp. 663-664) y del Cuadro 2",
    },
    "cultivos_jodi_zent_2012": {
        "cita": "Zent & Zent 2012, Tabla 4",
        "especies": 60, "fuente_total": "La obra no da un total: la Tabla 4 (pp. 313-315) tiene 60 filas con nombre "
                                        "latino (y 7 con «?»)",
        "diferencia": "60 filas con nombre latino. Se escriben las que tienen epíteto; las determinadas solo a género "
                      "no se escriben. Toda fila es una planta cultivada según la obra (nota de cada fila).",
    },
    "embalse_pueblo_viejo_pietrangeli_2011": {
        "cita": "Pietrangeli et al. 2011, Tabla 1",
        "especies": 257, "fuente_total": "Resultados (p. 243) y resumen: «257 especies, agrupadas en 196 géneros y 66 familias»",
        "diferencia": "257 filas numeradas en la Tabla 1: 27 «Desconocido MP-…» (no se transcriben) y 230 con nombre; "
                      "se escriben las que tienen epíteto, no las determinadas solo a género.",
    },
    "tercer_puente_orinoco_diaz_2009": {
        "cita": "Díaz-Pérez 2009, Anexo 1",
        "especies": 110, "fuente_total": "Resumen y Resultados (pp. 337 y 340): «110 especies pertenecientes a 92 géneros y 49 familias»",
        "diferencia": "El Anexo 1 (pp. 348-354) tiene 109 filas: 1 sin localizar frente a las 110 del texto. "
                      "Se escriben las que tienen epíteto (no las «sp.»); el nombre común entre paréntesis no se toma.",
    },
    "laguna_ojo_agua_diaz_perez_2021": {
        "cita": "Díaz-Pérez et al. 2021, Tabla 2",
        "especies": 18, "fuente_total": "Resultados (p. 191): «11 familias, 17 géneros y 18 especies (Tabla 2)»",
        "diferencia": "18 filas en la Tabla 2 (p. 192): 13 con epíteto (1 «cf.»), 4 solo a género y 1 Myrtaceae indeterminada.",
    },
    "bochinche_corregente_diaz_perez_2022": {
        "cita": "Díaz-Pérez & Rivero 2022, Tablas 1-2",
        "especies": 133, "fuente_total": "Discusión (p. 114): «53 familias, 103 géneros y 133 especies»",
        "diferencia": "Tabla 1 (bosque, 98 especies) y Tabla 2 (matorral, 38), con especies comunes a ambas. Se escriben las "
                      "que tienen epíteto; las determinadas solo a género no se escriben.",
    },
    "yudi_erebato_diaz_perez_2022": {
        "cita": "Díaz-Pérez et al. 2022, Tabla 2",
        "especies": 149, "fuente_total": "Resultados (p. 232): «42 familias y 111 géneros de plantas representadas por 149 especies»",
        "diferencia": "Tabla 2 («Lista preliminar», pp. 232-237): se escriben las que tienen epíteto; las determinadas solo a "
                      "género («sp.», «cf. Guarea sp.») no se escriben.",
    },
    "supamo_parapapoy_diaz_perez_2026": {
        "cita": "Díaz-Pérez et al. 2026, Tablas 1-5",
        "especies": 196, "fuente_total": "Resultados (p. 17): «71 familias, 155 géneros y 196 especies»",
        "diferencia": "Tablas 1-5 (una por comunidad, pp. 7-17), con especies repetidas entre comunidades. Se escriben las "
                      "que tienen epíteto; las determinadas solo a género no se escriben.",
    },
    "dendrologico_cuao_sipapo_morales_2005": {
        "cita": "Morales Rojas & Castillo Suárez 2005, catálogo",
        "especies": 137, "fuente_total": "Resumen: «35 familias repartidas en 95 géneros y 137 especies arbóreas»",
    },
    "isla_zapara_villarreal_2014": {
        "cita": "Villarreal et al. 2014, Tabla 2",
        "marcas_final": {"**": "nuevo reporte para el estado Zulia según la obra (Tabla 2)",
                         "*": "no reportada por Hokche et al. (2008) para el Zulia según la obra (Tabla 2)"},
        "especies": 33, "fuente_total": "Resumen y Resultados (p. 7): «20 familias, 31 géneros y 33 especies»",
    },
    "prosopis_luz_maracaibo_vera_2022": {
        "cita": "Vera 2022, Tabla 1",
        "especies": 25, "fuente_total": "Resumen y Resultados (p. 282): «25 especies»",
    },
    "aguaro_guariquito_montes_2013": {
        "cita": "Montes et al. 2013, Tabla 1",
        "especies": 264, "fuente_total": "Resultados (p. 225): «264 especies pertenecientes a 60 familias (Tabla 1)»",
        "diferencia": "La Tabla 1 (pp. 229-234) da 256 filas con nombre de especie en la capa de texto: 8 sin localizar "
                      "frente a las 264 del texto (filas partidas o con caracteres ilegibles en el PDF).",
    },
    "pn_mochima_cumana_2008": {
        "cita": "Cumana Campos 2008, Tablas II-IV",
        "con_autor": True,
        "especies": 1124, "fuente_total": "Compendio y Tabla I (pp. 107 y 117): «1.124 especies y 632 géneros de 156 "
                                           "familias» (832 Magnoliopsida, 219 Liliopsida, 73 Pteridophyta)",
        "diferencia": "1.110 filas transcritas (825 de la Tabla II completa de la addenda, 214 de la III y 71 de la IV), "
                      "1.109 especies distintas (Ruellia geminiflora y su var. angustifolia), frente a 1.124 del texto "
                      "(832, 219 y 73). Dos lecturas OCR independientes de la addenda y la capa de texto de las páginas "
                      "impresas dan las mismas filas, y el conteo de casillas de las páginas revisadas coincide: la "
                      "diferencia es de la obra (p. ej. Solanaceae: 24 filas en la addenda frente a 29 del texto; "
                      "Poaceae: 83 frente a 89).",
    },
    "laguna_los_patos_cumana_2010": {
        "cita": "Cumana Campos 2010, Tabla 1",
        "con_autor": True,
        "no_cuentan": {
            "Najas marina": "la propia obra dice que «han desaparecido» del parque y que se cita solo «para poner en "
                            "evidencia la alteración de la composición florística» (p. 131)",
            "Nymphaea amazonum": "la propia obra dice que «han desaparecido» del parque y que se cita solo «para poner "
                                 "en evidencia la alteración de la composición florística» (p. 131)",
        },
        "especies": 61, "fuente_total": "Resumen y Resultados (pp. 127 y 129): «61 especies pertenecientes a 31 familias»",
        "diferencia": "La Tabla 1 tiene 61 filas = 61 especies; se escriben 59: Najas marina y Nymphaea amazonum, que la "
                      "obra da por desaparecidas del parque, no cuentan (como en Laguna El Morro).",
    },
    "kanarakuni_delascio_2023": {
        "cita": "Delascio-Chitty & Brewer-Carías 2023, Anexos 1 y 3",
        "con_autor": True,
        "especies": 321, "fuente_total": "Diversidad florística (p. 115): 289 especies colectadas (Anexo 1) y 32 "
                                          "observadas sin colectar (Anexo 3): «al menos 321»",
        "diferencia": "Anexo 1: 289 entradas (Tectaria incisa figura dos veces, en Dryopteridaceae y en Tectariaceae: "
                      "288 especies distintas). Anexo 3: 32 filas, 30 con epíteto (Brosimum sp. y Moronobea sp. no se "
                      "escriben). 288 + 30 = 318 frente a las 321 que da la obra.",
    },
    "bosques_secos_fajardo_2005": {
        "cita": "Fajardo et al. 2005, Appendix 2 y Figura 5",
        "con_autor": True,
        "especies": 0, "fuente_total": "la obra no declara un total de especies distintas; Appendix 2: 45 + 27 + 36 + 26 + 31 lianas (con repeticiones entre bosques); la Figura 5 nombra 28 especies (30 filas al repetirse dos)",
        "diferencia": "Las cinco listas de lianas coinciden con el total que imprime la obra; contando las especies repetidas una sola vez quedan menos.",
    },
    "recursos_hoti_zent_2002": {
        "cita": "Zent & Zent 2002",
        "especies": 0, "fuente_total": "la obra no declara un total; Tabla I: 28 árboles; Tabla III: 10 palmas",
        "diferencia": "La obra no publica una lista de la flora: solo las especies de sus tablas.",
    },
    "ecotono_merida_llambi_2015": {
        "cita": "Llambí 2015",
        "especies": 0, "fuente_total": "revisión sin lista; la transecta de Yánez (1998) registró 287 especies que la obra no publica",
        "diferencia": "La obra es una revisión: solo las especies que nombra en localidades concretas de Mérida.",
    },
    "inselbergs_guayana_groger_2007": {
        "cita": "Gröger & Huber 2007",
        "con_autor": True,
        "especies": 614, "fuente_total": "p. 604: «614 species of vascular plants from 107 different families (Gröger 1995)»",
        "diferencia": "La obra no publica la lista de 614 especies (Gröger 1995): solo las que nombra en el texto y en las figuras.",
    },
    "gradiente_gran_sabana_dezzeo_2004": {
        "cita": "Dezzeo et al. 2004",
        "especies": 17, "fuente_total": "Tabla 7: 17 taxones que suman cerca del 60 % del IVI de cada bosque",
        "diferencia": "La Tabla 7 tiene 10 filas con epíteto y 7 solo a género; se añaden 3 especies que nombra el texto (pp. 190-191). La lista completa de las parcelas no se publica.",
    },
    "endemicas_carabobo_varela_2014": {
        "cita": "Varela & Artigas 2014, Tabla III",
        "con_autor": True,
        "especies": 16, "fuente_total": "Compendio (p. 111): «una lista con 16 especies endémicas»",
    },
    "vegetacion_guayana_huber_1995": {
        "cita": "Huber 1995, cap. 3",
        "no_cuentan": {
            "Cynometra parviflora": "no está en la WCVP, y el nombre más parecido (C. pauciflora) es un árbol africano, "
                                    "Zenkerella citrina; puede ser una errata de C. parvifolia, pero la obra no lo aclara",
        },
        "especies": 0, "fuente_total": "la obra no declara un total: describe la vegetación lugar por lugar",
        "diferencia": "No es una lista de flora: solo las especies que el capítulo sitúa en cada lugar.",
    },
    "vegetacion_herbacea_guayana_huber_2006": {
        "cita": "Huber 2006",
        "especies": 0, "fuente_total": "la obra no declara un total: describe los herbazales y sabanas por lugar",
        "diferencia": "No es una lista de flora: solo las especies que el artículo sitúa en un lugar venezolano.",
    },
    "pantepui_huber_rull_2019": {
        "cita": "Huber & Rull 2019, cap. 7",
        "especies": 0, "fuente_total": "la obra no declara un total: describe 40 tipos de vegetación",
        "diferencia": "No es una lista de flora: solo las especies que el capítulo sitúa en cada tepuy o lugar.",
    },
    "flora_guayana_vol2_1995": {
        "cita": "Berry et al. 1995",
        "con_autor": True,   # solo en los homónimos de la WCVP
        "pagina": "p.",   # escaneo en varias partes: se cita la página impresa del libro
        "especies": 1285, "fuente_total": "p. xi: 671 de helechos y afines y 614 de plantas con semilla",
        "diferencia": "La p. xi cuenta además las entradas sin nombre («sp. A», «aff.»), que no se usan. Cotejo familia por "
                      "familia: coinciden todas salvo una especie de más o de menos en Amaranthaceae, Annonaceae, Apocynaceae y Araceae, "
                      "y un Blechnum híbrido que el libro no suma.",
    },
    "flora_guayana_vol3_1997": {
        "cita": "Berry et al. 1997",
        "con_autor": True,   # solo en los homónimos de la WCVP
        "pagina": "p.",   # página impresa del libro
        "especies": 0, "fuente_total": "volumen completo salvo la p. 272 (parte de Erechtites), que falta en el escaneo; Bignoniaceae, de la versión en línea",
        "diferencia": "Cotejado con el número de especies que da el libro: Arecaceae 68 = 68, Aristolochiaceae 12 = 12, "
                      "Asclepiadaceae 91 = 91; Araliaceae 64 = 57 + 5 que la obra solo espera encontrar + 2 sin nombre, que no "
                      "se usan; Asteraceae y las familias de las pp. 273-748, género por género (no se usan las especies que la obra solo espera, las «sp. A», «var. A» ni «aff.»); Bignoniaceae 132 = 132 (apéndice A de la web de la obra).",
    },
    "flora_guayana_vol4_1998": {
        "cita": "Berry et al. 1998",
        "con_autor": True,   # solo en los homónimos de la WCVP
        "pagina": "p.",
        "especies": 142, "fuente_total": "Clusiaceae, única familia leída (apéndice A de la web de la obra)",
        "diferencia": "142 = 129 con nombre + 13 que la obra deja sin nombre («sp. A», «aff.»), que no se usan.",
    },
    "flora_guayana_vol5_1999": {
        "cita": "Berry et al. 1999",
        "con_autor": True,   # solo en los homónimos de la WCVP
        "pagina": "p.",   # página impresa del libro
        "especies": 0, "fuente_total": "volumen completo, pp. 1-795 (Eriocaulaceae a Lentibulariaceae); faltan en el escaneo las pp. 84-85 (Acalypha villosa)",
        "diferencia": "Cotejado género por género con los totales del libro: no se usan las especies que la obra solo espera encontrar "
                      "ni las «sp. A»; Acalypha villosa (pp. 84-85) y una de las dos Hura no tienen distribución legible en el escaneo; en las pp. 616-795, algunos lugares de Cypella linearis, Humiria balsamifera var. subsessilis, Leretia cordata, Pleurisanthes emarginata, Persea fluviatilis y Gustavia hexapetala (altitud) no se leen.",
    },
    "flora_guayana_vol6_2001": {
        "cita": "Berry et al. 2001",
        "con_autor": True,   # solo en los homónimos de la WCVP
        "pagina": "p.",   # página impresa del libro
        "especies": 0, "fuente_total": "volumen completo, Liliaceae a Myrsinaceae (pp. 1-776)",
        "diferencia": "Cotejado familia por familia con el número de especies que da el libro: no se usan las especies que la obra "
                      "solo espera encontrar ni las «sp. A».",
    },
    "flora_guayana_vol7_2003": {
        "cita": "Berry et al. 2003",
        "con_autor": True,   # solo en los homónimos de la WCVP
        "pagina": "p.",   # página impresa del libro
        "especies": 0, "fuente_total": "Orchidaceae, pp. 200-445 (Acacallis a Maxillaria); el resto del volumen no está leído",
        "diferencia": "Cotejado género por género con el número de especies que da el libro: no se usan las especies que la obra solo "
                      "espera encontrar ni las «sp. A».",
    },
    "bosques_llanos_aymard_2007": {
        "cita": "Aymard & González 2007",
        "especies": 0, "fuente_total": "la obra no declara un total: describe la vegetación lugar por lugar",
        "diferencia": "No es una lista de flora: solo las especies que el capítulo sitúa en cada lugar.",
    },
    "morichales_llanos_fernandez_2007": {
        "cita": "Fernández 2007",
        "especies": 0, "fuente_total": "la obra no declara un total: describe la vegetación lugar por lugar",
        "diferencia": "No es una lista de flora: solo las especies que el capítulo sitúa en cada lugar.",
    },
    "acuaticas_apure_rial_2007": {
        "cita": "Rial 2007",
        "especies": 0, "fuente_total": "la obra no declara un total: describe la vegetación lugar por lugar",
        "diferencia": "No es una lista de flora: solo las especies que el capítulo sitúa en cada lugar.",
    },
    "pico_guacamaya_cardozo_2012": {
        "cita": "Cardozo López 2012, Tabla I",
        "con_autor": True,
        "especies": 240, "fuente_total": "p. 82: 78 familias, 164 géneros y 240 especies",
        "diferencia": "La Tabla I tiene 243 filas: 220 con epíteto (219 especies; Myrcia guianensis con dos variedades), "
                      "22 determinadas solo a género y «Smilax af. Smilax cumanensis», que no se escriben.",
    },
    "isla_larga_mochima_bello_2014": {
        "cita": "Bello Pulido et al. 2014, Tabla 1",
        "pagina": "p.",
        "con_autor": True,
        "especies": 59, "fuente_total": "Resumen (p. 249): 59 especies de angiospermas",
        "diferencia": "La Tabla 1 incluye tres filas sin epíteto (Axonopus sp., Oxalis sp., Poaceae sp1.), que no se escriben.",
    },
    "margarita_gonzalez_2007": {
        "cita": "González 2007, anexo 1",
        "pagina": "p.",
        "especies": 0, "fuente_total": "la obra declara 102 comunidades, no un total de especies",
        "diferencia": "El anexo 1 imprime 101 filas legibles; solo da las especies dominantes y acompañantes de cada comunidad.",
    },
    "punta_piedras_vera_2009": {
        "cita": "Vera et al. 2009, Cuadro 1",
        "pagina": "p.",
        "con_autor": True,
        "especies": 45, "fuente_total": "Cuadro 1 (p. 275): 45 especies",
        "diferencia": "Seis filas solo llevan el género (Ipomoea, Stylosanthes, Sida, Mimosa, Coccoloba, Phoradendron sp.) y no se escriben.",
    },
    "bocaripo_chacopata_bello_2016": {
        "cita": "Bello Pulido et al. 2016, Tabla 1",
        "pagina": "p.",
        "con_autor": True,
        "especies": 180, "fuente_total": "Resumen (p. 523): 180 especies y tres taxones infraespecíficos",
        "diferencia": "Zornia sp. y Capsicum sp. no se escriben.",
    },
    "isleta_hicacal_vera_2019": {
        "cita": "Vera et al. 2019, Tabla 1",
        "pagina": "p.",
        "con_autor": True,
        "especies": 140, "fuente_total": "Tabla 1 y p. 61: 140 especies",
        "diferencia": "139 filas con su nombre: Melinis repens está impresa además, por error de composición, en la línea de Lasiacis cf. anomala. Las determinadas solo a género no se escriben.",
    },
    "cerro_la_cerbatana_cortez_2001": {
        "cita": "Cortez 2001",
        "pagina": "p.",
        "con_autor": True,
        "especies": 41, "fuente_total": "42 taxones tratados (pp. 10-28)",
        "diferencia": "41 especies y el híbrido Blechnum occidentale × polypodioides (p. 11), que no se escribe.",
    },
    "el_dorado_tumeremo_rangel_2023": {
        "cita": "Rangel et al. 2023, Tabla 1",
        "pagina": "p.",
        "con_autor": True,
        "no_cuentan": {
            "Fagara schinifolia f. macrocarpa": "nombre de una especie de Zanthoxylum de Asia oriental; no puede ser el «mapurite blanco» de las parcelas",
            "Chimarrhis cubensis": "la propia obra le da dos nombres: Chimarrhis cubensis en la Tabla 2A y C. macrocarpa o C. microcarpa en la Fig. 3",
        },
        "especies": 95, "fuente_total": "Resumen: 95 especies",
        "diferencia": "La Tabla 1 publicada solo imprime 40 de las 95 filas (faltan de la A a la C y de la J a la S). Se toman esas y las de la Tabla 2A.",
    },
    "san_eusebio_rangel_2024": {
        "cita": "Rangel et al. 2024, Tabla 1",
        "pagina": "p.",
        "con_autor": True,
        "no_cuentan": {
            "Beilschmiedia sulcata": "Ferrer-Pereira (2009, p. 247) excluye la especie de la flora de Venezuela: el nombre está mal aplicado",
            "Eschweilera monosperma": "combinación que no existe: el autor impreso (Gagnon & G.P.Lewis) y la familia (Fabaceae) son de Libidibia monosperma, de La Española y Puerto Rico (WCVP)",
        },
        "especies": 22, "fuente_total": "Resumen: 22 especies",
        "diferencia": "Inga sp. no se escribe; Beilschmiedia sulcata y Eschweilera monosperma no cuentan (ver no_cuentan).",
    },
    "cumbres_gloria_gamez_2020": {
        "cita": "Gámez et al. 2020, Cuadro 2",
        "pagina": "p.",
        "con_autor": True,
        "especies": 127, "fuente_total": "Cuadro 2: 127 especies, con dos subespecies y dos híbridos",
        "diferencia": "Los dos híbridos de Espeletia no se escriben, ni las determinadas solo a género; las dos subespecies de Draba pulvinata son una especie.",
    },
    "islas_guri_aymard_1997": {
        "cita": "Aymard et al. 1997, Anexo 1",
        "pagina": "p.",
        "con_autor": True,
        "especies": 604, "fuente_total": "Resumen y p. 209: 604 especies",
        "diferencia": "El Anexo 1 tiene 606 filas; las determinadas solo a género no se escriben.",
    },
    "rancho_grande_seres_1993": {
        "cita": "Seres & Ramírez 1993, Cuadro 1",
        "pagina": "p.",
        "con_autor": True,
        "especies": 28, "fuente_total": "Cuadro 1: 28 especies",
        "diferencia": "El Cuadro 1 imprime 29 filas; tres solo llevan el género y no se escriben.",
    },
    "bosques_gradiente_guayana_hernandez_2012": {
        "cita": "Hernández et al. 2012, Tabla 7",
        "pagina": "p.",
        "con_autor": True,
        "especies": 0, "fuente_total": "la obra no publica la lista completa",
        "diferencia": "La Tabla 7 solo da los árboles de mayor valor de importancia de cada tipo de bosque.",
    },
    "cayo_tortuguillo_mendoza_2014": {
        "cita": "Mendoza Gamboa 2014, Tabla 1",
        "pagina": "p.",
        "con_autor": True,
        "especies": 16, "fuente_total": "Tabla 1: 16 filas",
        "diferencia": "Alternanthera sp. y Ditaxis sp. no se escriben.",
    },
    "endemicas_lara_alvarado_2015": {
        "cita": "Alvarado & Mondragón 2015, Tabla 5",
        "con_autor": True,
        "especies": 13, "fuente_total": "Tabla 5: 13 especies",
    },
    # --- Lote 27 (2026-12-17) ---
    "la_trilla_leython_2002": {
        "cita": "Leython & Ruiz Zapata 2002, Tabla I",
        "pagina": "p.",
        "con_autor": True,   # autor impreso, para los homónimos de la WCVP
        "especies": 124, "fuente_total": "Compendio y Tabla II (pp. 91 y 101): 129 especies, 113 dicotiledóneas y 16 monocotiledóneas",
        "diferencia": "Las 129 filas de la Tabla I = 129 del texto; 5 no llegan a especie (Phoradendron sp., Smilax sp., "
                      "Olyra sp. y dos «Sp. A») y no se escriben. Obra distinta y anterior a la_trilla_pittier_leython_2006 "
                      "(misma parcela): sus 88 especies están todas en esta lista.",
    },
    # --- Lote 2 de Antigravity (2026-12-18) ---
    "isla_la_tortuga_veliz_2021": {
        "cita": "Véliz et al. 2021, Tabla 1",
        "pagina": "p.",
        "con_autor": True,
        "especies": 67, "fuente_total": "Resumen y Resultados (pp. 261 y 264): 67 especies, 58 géneros, 35 familias",
    },
    "hato_el_frio_rial_2006": {
        "cita": "Rial 2006, Anexo 1",
        "pagina": "p.",
        "con_autor": True,
        "especies": 69, "fuente_total": "Resumen y Resultados (pp. 403 y 406): 69 especies",
        "diferencia": "Eleocharis sp., Melochia sp. y Utricularia spp. no llegan a especie y no se escriben.",
    },
    "caparo_patios_rolas_lozada_2006": {
        "cita": "Lozada et al. 2006, Tabla II",
        "pagina": "p.",
        "especies": 73, "fuente_total": "Resumen y Resultados (pp. 828 y 832): 73 especies",
        "diferencia": "11 filas solo a género (Banara sp., Inga sp1-sp3, Ocotea sp., etc.) no se escriben. "
                      "Los 6 taxones del sotobosque que solo nombran el texto y las figuras (p. 833) no se toman.",
    },
    "margarita_coche_johnston_1909": {
        "cita": "Johnston 1909, catálogos de Margarita y Coche",
        "pagina": "p.",
        "con_autor": True,
        "especies": 634, "fuente_total": "P. 284: «634 plants» de Margarita y Coche (p. 286 da 644 para Margarita)",
        "diferencia": "La obra no cuadra en el total (634 en la p. 284, 644 en la p. 286). Una fila por especie y "
                      "localidad; las de tierra firme y Puerto Rico que la obra cita como distribución no se toman. "
                      "Las 24 entradas solo a género o familia no se escriben. «Palma Carana» (p. 193) no tiene binomio.",
    },
    "terepaima_lara_diaz_2009": {
        "cita": "Díaz et al. 2009, Tabla I",
        "pagina": "p.",
        "con_autor": True,
        "especies": 462, "fuente_total": "Compendio y Resultados (pp. 1 y 3): «93 familias, 322 géneros y 462 especies» más 25 sin determinar",
        "diferencia": "La Tabla I imprime 493 filas (4 duplicadas con el mismo número UCOB: Tovomitopsis membranacea 3692, "
                      "Sloanea brevispina 4185, Mimosa albida 7130 y Mimosa arenosa 7127 → 489 filas únicas: 463 con "
                      "epíteto y 26 solo a género, que no se escriben). Diferencia de 1 especie frente a las 462 del texto "
                      "(de la propia obra).",
    },
    "los_roques_bello_2026": {
        "cita": "Bello Pulido et al. 2026, Tabla 1",
        "pagina": "p.",
        "con_autor": True,
        "especies": 95, "fuente_total": "Resumen y Tabla 2 (pp. 183 y 190): «95 especies de angiospermas» (p. 186 dice 94; p. 190 dice 92)",
        "diferencia": "La Tabla 1 (pp. 187-189) tiene 97 filas: 96 con epíteto y «Spartina sp.» (solo a género, no se escribe). "
                      "La diferencia frente a 95/94/92 del texto es de la propia obra.",
    },
    "bosques_caracas_pedraza_2023": {
        "cita": "Pedraza et al. 2023 [2025], Tabla 3 y Fig. 3",
        "pagina": "p.",
        "con_autor": True,
        "especies": 0, "fuente_total": "Tabla 3 (pp. 80-81): 46 especies de helechos en El Laurel y 35 en Sartenejas (58 distintas); "
                                       "Fig. 3 y p. 77: especies leñosas con IVI de El Laurel (este estudio) y Sartenejas (Baruch & Nozawa 2014)",
        "diferencia": "La obra no da un total unificado de helechos + árboles; se toman todas las especies con epíteto "
                      "de la Tabla 3, de la Fig. 3 (paneles a-d) y del texto (pp. 75 y 77), separadas por parche (el_laurel y sartenejas).",
    },
    "rio_tocuyo_falcon_alvarado_2025": {
        "cita": "Alvarado-Álvarez et al. 2025, Tablas 2-6 y texto",
        "pagina": "p.",
        "con_autor": True,
        "especies": 0, "fuente_total": "la obra no declara un total de especies: publica 5 tablas fitosociológicas (Tablas 2-6) y 3 inventarios/descripciones en texto",
        "diferencia": "Se toman todas las especies con epíteto de las localidades venezolanas estudiadas (Boca Tocuyo, "
                      "Boca de Aroa, Morrocoy y Caño del Cerrito); se omiten las determinadas solo a género y las dos "
                      "especies citadas de Kolbek & Alves (1993) para el sureste de Brasil (p. 55).",
    },
    "el_caimital_barinas_rangel_2021": {
        "cita": "Rangel et al. 2021, Tabla 1",
        "pagina": "p.",
        "con_autor": True,
        "especies": 63, "fuente_total": "Resumen y Resultados (pp. 55 y 57): «27 familias y 63 especies» (Tabla 1, p. 58)",
        "diferencia": "La Tabla 1 tiene 63 filas: 58 con epíteto y 5 determinadas solo a género (Cinchona, Guapira, Gustavia, "
                      "Protium, Trichilia sp.), que no se escriben.",
    },
    "malezas_chivacoa_yaracuy_perez_2014": {
        "cita": "Pérez et al. 2014, Tabla I",
        "pagina": "p.",
        "con_autor": True,
        "especies": 24, "fuente_total": "Compendio y Resultados (pp. 25 y 30): «24 especies de malezas agrupadas en 14 familias» (Tabla I)",
    },
    "el_polaco_bolivar_diaz_2023": {
        "cita": "Díaz-Pérez et al. 2023, Anexo 1",
        "pagina": "p.",
        "con_autor": True,
        "especies": 228, "fuente_total": "Discusión (pp. 97-98): «228 especies de plantas vasculares (Anexo 1)», con 195 hasta especie",
        "diferencia": "El Anexo 1 (pp. 101-107) tiene exactamente 228 filas: 197 con epíteto (29 solo a género y 2 «Indet. sp.», "
                      "que no se escriben; la obra cuenta 195 hasta especie en p. 98).",
    },
    "adiciones_cojedes_delascio_2019": {
        "cita": "Delascio-Chitty 2019a, lista de especies (pp. 124-125)",
        "con_autor": True,
        "especies": 20,
        "fuente_total": "Resumen (p. 123): «una lista de 20 especies»",
    },
    "bloque_junin_llanos_gordon_2012": {
        "cita": "Gordon & Pardo 2012, Anexo 1",
        "con_autor": True,
        "especies": 171,
        "fuente_total": "Resumen (p. 99): 171 especies promisorias de las 377 identificadas",
        "diferencia": "El Anexo 1 imprime 172 filas: repite «Borreria capitata» (sinónimo de Spermacoce capitata) bajo otra familia. No publica las demás especies identificadas. Las filas determinadas solo a género no se escriben.",
    },
    "bosque_deciduo_arboreo_cojedes_camacaro_2013a": {
        "cita": "Camacaro et al. 2013a, Cuadros 1 y 2",
        "con_autor": True,
        "especies": 80,
        "fuente_total": "Resumen (p. 1): 80 especies, cuatro sin identificar (p. 3)",
        "diferencia": "El Cuadro 1 (p. 4) imprime 76 filas, 4 sin identificar; Pseudolmedia laevis solo está en el Cuadro 2 (p. 5). Las demás no se publican.",
    },
    "bosque_deciduo_herbaceo_cojedes_camacaro_2013b": {
        "cita": "Camacaro et al. 2013b, Cuadros 1-3",
        "con_autor": True,
        "no_cuentan": {
            "Eleocharis mitrata":
                "«E. mitrata Makino» lleva en la WCVP a E. kamtschatica, asiática; la obra no permite saber qué especie es (2026-12-20)",
        },
        "especies": 98,
        "fuente_total": "Resumen (p. 121): 98 especies, una sin identificar",
        "diferencia": "97 nombres en los Cuadros 1-3. Las filas determinadas solo a género no se escriben.",
    },
    "calabozo_arroz_vivas_2010": {
        "cita": "Vivas & Astudillo 2010, cuadro de la p. 371",
        "con_autor": True,
        "especies": 15,
        "fuente_total": "Cuadro de la p. 371: 15 filas",
    },
    "ceiba_mocha_infante_gamez_2014": {
        "cita": "Gámez et al. 2014, cuadro de la p. 180",
        "con_autor": True,
        "especies": 24,
        "fuente_total": "Resumen (p. 177): 24 especies en 14 familias",
    },
    "epifitas_morichal_maturin_romero_2025": {
        "cita": "Romero Castrillo & Sánchez-Mercado 2025, Tabla 1",
        "con_autor": True,
        "especies": 23,
        "fuente_total": "Tabla 1 (p. 109): 23 filas; el texto no declara un total",
    },
    "guaribe_bosque_seco_miliani_2008": {
        "cita": "Miliani et al. 2008, Cuadro 1",
        "con_autor": True,
        "especies": 21,
        "fuente_total": "Conclusiones (p. 214): 21 especies",
        "diferencia": "Las filas determinadas solo a género no se escriben.",
    },
    "guaribe_dos_fincas_rengifo_2008": {
        "cita": "Rengifo et al. 2008, Cuadro 1",
        "con_autor": True,
        "especies": 26,
        "fuente_total": "Resumen (p. 207): 26 especies en cada finca",
        "diferencia": "El Cuadro 1 (p. 209) tiene 26 nombres entre las dos fincas. Las filas determinadas solo a género no se escriben.",
    },
    "hato_el_frio_llanos_galan_2006": {
        "cita": "Galán de Mera et al. 2006, Tablas 2-12",
        "con_autor": True,
        "no_cuentan": {
            "Oryza perennis":
                "la obra se refiere a un arroz silvestre («especie de Centroamérica y N de América del Sur»), pero la WCVP lleva O. perennis Moench a O. sativa, el arroz cultivado, de Asia (2026-12-20)",
            "Xyris caroliniana":
                "POWO la da nativa solo de Estados Unidos y Cuba; un inventario sin ejemplar citado no corrobora el registro de herbario (2026-12-20, pendiente del autor)",
        },
        "especies": 0,
        "fuente_total": "la obra no declara un total de especies",
        "diferencia": "Solo los inventarios propios de los autores en Venezuela: fuera las columnas tomadas de otras obras y las de otros países.",
    },
    "la_iguana_mantecal_zoppi_2009": {
        "cita": "Zoppi de Roa et al. 2009, Tabla 1",
        "con_autor": True,
        "especies": 11,
        "fuente_total": "Resumen (p. 69): 11 especies",
        "diferencia": "Las filas determinadas solo a género no se escriben.",
    },
    "las_delicias_morichal_maturin_sanchez_2022": {
        "cita": "Sánchez-Mercado et al. 2022, Tabla 1",
        "con_autor": True,
        "especies": 10,
        "fuente_total": "Resumen (p. 35): 10 especies en 8 familias",
    },
    "llanos_altos_centrales_soler_2014": {
        "cita": "Soler et al. 2014, Cuadro 1",
        "con_autor": True,
        "especies": 34,
        "fuente_total": "La obra cita 34 especies leñosas",
        "diferencia": "Solo publica las 18 con valor de pastoreo (Cuadro 1, p. 54).",
    },
    "mapirito_morichal_maturin_romero_2023": {
        "cita": "Romero Castrillo & Sánchez-Mercado 2023, Tabla 1",
        "con_autor": True,
        "no_cuentan": {
            "Strelitzia reginae":
                "ornamental exótica; el nombre común que da la obra («riquiriqui o platanillo») apunta a una Heliconia (2026-12-20)",
        },
        "especies": 22,
        "fuente_total": "Resumen (p. 73): 22 especies en 14 familias",
        "diferencia": "Strelitzia reginae no se escribe (ver no_cuentan).",
    },
    "nicolasito_santa_rita_demartino_2002": {
        "cita": "De Martino et al. 2002, Cuadro 5",
        "con_autor": True,
        "no_cuentan": {
            "Bulbostylis guianensis":
                "el nombre impreso («Aubl.») no está en la WCVP; la unión por parecido llevaba a B. guineensis, africana (2026-12-20)",
        },
        "especies": 231,
        "fuente_total": "Compendio (p. 1): 231 especies",
        "diferencia": "El Cuadro 5 (pp. 24-30, escaneo leído en la imagen) tiene filas sin nombre científico. Las filas determinadas solo a género no se escriben.",
    },
    "paria_humedales_sucre_gordon_2021": {
        "cita": "Gordon Colón et al. 2021, Tabla 10",
        "con_autor": True,
        "especies": 99,
        "fuente_total": "Resultados (p. 242): 99 especies",
        "diferencia": "La Tabla 10 (pp. 247-248) imprime 81 taxones; la lista completa no está en el PDF publicado. Las filas determinadas solo a género no se escriben.",
    },
    "rio_tigre_morichal_pena_2019": {
        "cita": "Peña-Colmenarez & Gordon-Colón 2019 [2020], Anexo 1",
        "con_autor": True,
        "especies": 218,
        "fuente_total": "Resumen (p. 137): 218 especies",
        "diferencia": "Anexo 1 (pp. 224-228). Las filas determinadas solo a género no se escriben.",
    },
    "valle_pascua_arvenses_gamez_2011": {
        "cita": "Gámez López et al. 2011, Cuadro 1",
        "con_autor": True,
        "especies": 29,
        "fuente_total": "Resumen (p. 133): 29 especies",
        "diferencia": "Las filas determinadas solo a género no se escriben.",
    },
}

INFRA = r"(?:subsp|ssp|var|f)\."
RE_TAXON = re.compile(
    rf"^(?P<gen>[A-Z][a-zäëïöü]+)\s+(?P<q>(?:cf|aff)\.?\s+)?(?P<ep>[a-z][a-z\-]+)"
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
        ma = re.match(r"^([A-Z][a-z]?)\.\s+(?=[a-z])", t)   # «E. spicata»; «Ch. purdieana» (Chusquea)
        if cfg.get("abreviado") and ma:
            if not ultimo_genero or not ultimo_genero.startswith(ma.group(1)):
                raise SystemExit(f"Género abreviado sin género previo con esa inicial: {t}")
            t_lista = t
            t = ultimo_genero + " " + t[ma.end():]
        else:
            t_lista = t
        q_inicial = re.match(r"^(cf|aff)\.\s+", t)
        if q_inicial:
            # «cf. Aspidosperma megalocarpon»: la obra pone la marca delante del género
            resto = t[q_inicial.end():].split(None, 1)
            t = f"{resto[0]} {q_inicial.group(1)}. {resto[1] if len(resto) > 1 else ''}".strip()
        # «Catasetum ×tapiriceps»: híbrido con nombre propio, que la WCVP trata como una especie más
        hibrido = re.match(r"^([A-Z][a-zë]+)\s+(?:×\s*|x\s+)(?=[a-z]{3})", t)
        if hibrido:
            t = f"{hibrido.group(1)} {t[hibrido.end():]}"
        mt = RE_TAXON.match(t)
        if mt and re.match(r"^\S+\s+[a-z\-]+\s+[×x]\s", t):
            # fórmula de híbrido entre dos especies («H. juniperinum × cardonae»): no es una especie
            solo_genero.append(t)
            continue
        if not mt or mt["ep"] in ("sp", "spp", "af", "indeterminada", "indeterminado", "indet"):
            mg = re.match(r"^([A-Z][a-zë]+)\b", t)
            if mg and not ma:
                # «Huperzia sp.», «Pilea A» seguidos de «H. mollicoma», «P. rhombea» (Cuello & Cleef 2009)
                ultimo_genero = mg.group(1)
            solo_genero.append(t)
            continue
        nombre = f"{mt['gen']} {mt['ep']}"
        if hibrido:
            nombre = f"{mt['gen']} x {mt['ep']}"
            t = t.replace(f"{mt['gen']} ", f"{mt['gen']} x ", 1)
        if mt["q"]:
            q = mt["q"].strip().rstrip(".") + "."
            nombre = f"{mt['gen']} {q} {mt['ep']}"
            notas.append(f"determinada como «{q}» en la obra")
        if mt["rango"]:
            nombre += f" {mt['rango']} {mt['infra']}"
        ultimo_genero = mt["gen"]
        if nombre in cfg.get("no_cuentan", {}):
            print(f"  [NO CUENTA] {nombre} (PDF p. {r['pagina_pdf']}): {cfg['no_cuentan'][nombre]}")
            continue
        especies.add((mt["gen"], mt["ep"]))
        # altitud opcional (columnas alt_min / alt_max de la transcripción): la que la obra da al
        # material examinado en el área (Delascio-Chitty 2006), nunca la de la especie en el país
        if (r.get("nota") or "").strip():
            notas.append(r["nota"].strip())
        # «versión en línea, …»: la obra se leyó en la web y no da página
        donde = r["pagina_pdf"] if r["pagina_pdf"].startswith("versión") else f"{cfg.get('pagina', 'PDF p.')} {r['pagina_pdf']}"
        # con_autor: el nombre sale con el autor que imprime la obra (regla 8 de homónimos en compilar_regionales.py)
        filas.append({"nombre_original": t if cfg.get("con_autor") else nombre, "estados": (r.get("estados") or "").strip(), "alt_min": (r.get("alt_min") or "").strip(),
                      "alt_max": (r.get("alt_max") or "").strip(),
                      "lugares": (r.get("lugar") or "").strip(),
                      "municipios": (r.get("municipios") or "").strip(),   # municipio impreso de la especie
                      "notas": "; ".join([f"{cfg['cita']} ({donde}): {t_lista}"] + notas)})
    print(f"{a.id_obra}: {len(filas)} filas con epíteto, {len(especies)} especies; "
          f"{len(solo_genero)} solo a género (no se escriben). La obra declara {cfg['especies']} "
          f"({cfg['fuente_total']}).")
    if len(especies) != cfg["especies"] and not cfg.get("diferencia"):
        raise SystemExit("Diferencia sin explicar: añadir OBRAS[...]['diferencia']")
    out = SALIDA / f"{a.id_obra}.csv"
    with out.open("w", encoding="utf-8", newline="") as fh:
        # lugares: solo en obras que nombran las especies de varios lugares (scripts/lugares_obras.py)
        cols = COLS_OUT + [c for c in ("lugares", "municipios") if any(f[c] for f in filas)]
        w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)
    print(f"Escrito {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
