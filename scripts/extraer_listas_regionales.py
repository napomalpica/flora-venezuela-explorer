# -*- coding: utf-8 -*-
"""
extraer_listas_regionales.py
============================
Lista de especies de una obra regional leída de la propia lista de la obra (entradas de un
catálogo o filas de su tabla de especies), con la página de cada una. Sustituye, obra por obra,
la lista del extractor genérico (extraer_pdf_regional.py), que tomaba todo binomio del texto:
sinónimos, especies citadas en la discusión o comparadas con otras zonas.

Modos (OBRAS[...]):
  - por letra (por defecto): cada entrada empieza por el nombre en la letra de `fuente`
    (negrita cursiva, cursiva) y sigue el autor en redonda; el nombre puede partirse en 2-3
    líneas. Con `genero`, «P. acuminata» se completa con el último encabezado de género en esa
    letra («Prestoea»). Los colectores en cursiva («A. Castillo 4558») no abren entrada (llevan
    cifras). Los nombres entre corchetes (sinónimos) van en redonda y no cuentan.
  - «bloque» (PDF sin cursivas): cada entrada es un párrafo cuya primera línea empieza por el
    nombre y el autor.
  - «linea» (tabla de especies): cada línea de la columna de especies que empieza por el nombre
    (seguido del autor o sola). Solo la columna de la izquierda (no los nombres comunes). Con
    `abreviado`, «S. italica» es especie del último género con esa inicial. `paginas_extra`:
    otras tablas de la obra con especies registradas en el área (cuadros de IVI de las parcelas).

Reglas comunes:
  - un binomio con el género abreviado solo cuenta si sigue rango infraespecífico (var., subsp.,
    f.), salvo con `abreviado` o `genero`;
  - «Género sp.» no se escribe (no se puede cruzar con una especie); «cf.», «aff.» y «x» se
    conservan en el nombre; la grafía es la de la obra (el cruce con la WCVP la resuelve o la deja
    sin cruzar, con constancia);
  - altitud (`altitud`: True): la que la entrada da a la especie («…; 100-1200 m snm»), con los
    extremos impresos, paréntesis incluidos («(1500-) 1950-2600 m snm» → 1500–2600). Nunca el
    rango de la obra;
  - estados (`estados_ve`: True): las siglas que la entrada imprime tras «VE» («VE ta, tr, me
    (Mucubají)»); ver estados_impresos();
  - control: el número de especies distintas debe coincidir con el que declara la obra
    (OBRAS[...]["especies"], con su página) o la diferencia debe estar explicada en
    OBRAS[...]["diferencia"]; si no, el script se detiene.

Salida: data-fuentes/regionales/csv/<id_obra>.csv (nombre_original, estados, alt_min, alt_max,
notas), con la cita y la página de cada entrada en `notas`.

Uso:
  python scripts/extraer_listas_regionales.py <id_obra> [--salida ruta.csv] [--comparar]
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

import unicodedata

import pymupdf
from territorio import TECHO_ALTITUD_M  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / "data-fuentes" / "regionales"
TRANS = ROOT / "data-curacion" / "transcripciones"
PDF_DIRS = [REG / "pdfs", REG / "pdfs_flora_venezuela",
            ROOT / "data-fuentes" / "biblioteca_referencia" / "literatura_cientifica_ve"]
COLS_OUT = ["nombre_original", "estados", "alt_min", "alt_max", "notas"]

# Configuración por obra: páginas del PDF (1 = primera), desfase de página impresa, cómo
# reconocer la negrita cursiva y el total de especies que declara la obra (con su página).
OBRAS = {
    "puerto_ayacucho_nozawa_2019": {
        "pdf": "Check actabotanica,+Gestor_a+de+la+revista,+2.+Florística_Puerto_Ayacucho (1).pdf",
        "paginas": (12, 54), "desfase": 30,   # pág. impresa = pág. PDF + 30 (PDF 15 = p. 45)
        "fuente": "BoldIt",
        "especies": 563, "pagina_total": 31,
        "cita": "Nozawa et al. 2019",
        "diferencia": "Se leen 559 especies frente a 563 del resumen (p. 31). Cada género en negrita tiene su "
                      "especie en la lista y los recuentos por familia no se pueden sumar (formatos distintos; "
                      "las familias grandes lo dan en otro sitio): las 4 restantes no se han localizado.",
    },
    "arbustivas_cuao_sipapo_avendano_2006": {
        "pdf": "CATALOGO DE ESPECIES ARBUSTIVAS Cuao SIpapo.pdf",
        "paginas": (9, 20), "desfase": 233,   # PDF 10 = p. 243
        "fuente": "Times-Italic",             # entrada: nombre en cursiva y autor en redonda
        "especies": 74, "pagina_total": 235,  # Resumen y p. 238
        "cita": "Avendaño & Castillo 2006",
        # Cada entrada da hábitat y altitud de la especie («Bosques ribereños…, 100-225 m snm»),
        # antes de «Área de estudio»: es la altitud que la obra da a la especie.
        "altitud": True,
    },
    "trepadoras_cuao_sipapo_fedon_2005": {
        "pdf": "FEDON_2005_Angiospermas_Trepadoras_bosques_riberenos_seccion_cuenca_baja.pdf",
        "paginas": (5, 38), "desfase": 0,     # versión HTML de la revista: sin paginación impresa
        "fuente": "Times New Roman,Italic",   # «Forsteronia laurifolia» en cursiva, autor en redonda
        "especies": 109, "pagina_total": "Resumen",
        "cita": "Fedón & Castillo 2005, PDF de la revista",
        # Como Avendaño & Castillo 2006 y Camaripano-Venero & Castillo 2003 (mismo grupo y formato):
        # «Bosques ribereños de aguas negras; 50-200 m snm. Río Sipapo: …», altitud que la obra da a la especie
        "altitud": True,
    },
    "planicie_orinoco_monagas_larez_2017": {
        "pdf": "Larez_2018_FLORISTICA_ESTRUCTURA_VEGETACION_SECTOR_PLANICIE_ALUVIAL_RIO.pdf",
        "paginas": (20, 33), "desfase": 58,   # Anexo 1; PDF 1 = p. 59 (Ernstia 27(1) 2017: 59-91)
        "fuente": "BoldItal",                 # nombre en negrita cursiva, autor en redonda
        "especies": 262, "pagina_total": 59,  # Resumen
        "cita": "Lárez et al. 2017, Anexo 1",
        "diferencia": "Se leen 250 especies; el Anexo 1 tiene además 10 entradas determinadas solo a género "
                      "(«Fymbristilis», Leptochloa, Panicum, Arrabidaea, Dimorphandra, Phaseolus, Marlierea, "
                      "Elvasia, Triplaris y Lantana) y «Ruprechtia aff. tenuiflora», "
                      "que no se escribe (determinación no segura; el nombre está partido en tres tipos de letra). "
                      "250 + 10 + 1 = 261 frente a 262 del resumen: 1 sin localizar.",
    },
    "sipapo_camaripano_2003": {
        "pdf": "Camaripano-Venero & Castillo 2003_Espermatofitas_Cuao-Sipapo.pdf",
        "paginas": (16, 138), "desfase": 0,   # PDF de SciELO: sin paginación de la revista
        "modo": "bloque",                     # sin cursivas: entrada = párrafo que empieza por el nombre
        "especies": 614, "pagina_total": "Resumen",
        "cita": "Camaripano-Venero & Castillo 2003, PDF de SciELO",
        "diferencia": "Se leen 607 especies con epíteto y 3 entradas determinadas solo a género (Guatteria sp., "
                      "Copaifera sp., Caraipa sp.): 610 frente a 614 del resumen. Las 4 restantes no se han "
                      "localizado entre las entradas del catálogo.",
        # «Árbol; bosque ribereño…; 100-1200 m snm. Río Sipapo: …»: altitud que la obra da a la especie
        "altitud": True,
    },
    "paramos_monocot_briceno_2006": {
        "pdf": "Catalogo_Paramos_Venezuela_Monocotiledoneas_Briceno_Morillo_2006.pdf",
        "paginas": (5, 41), "desfase": 87,    # PDF 5 = p. 92; p. 129 ya es discusión (cita otras especies)
        # cabeceras y pies de página que cortan una entrada («…1675-3700 m 119 Catálogo de las plantas …
        # 6.CatalogodePlantas 4/24/06 11:22 PM Page 119 snm»)
        "ruido": r"\s*\d*\s*(?:Catálogo de las plantas …|Briceño y Morillo)\s*\d*|\s*6\.CatalogodePlantas.*?Page \d+",
        "fuente": "Times-Italic",             # entrada: «P. acuminata» en cursiva, autor en redonda
        "genero": "Times-Bold",               # encabezado de género en negrita («Prestoea Hook.f.»)
        "especies": 520, "pagina_total": 89,  # Resumen
        "cita": "Briceño & Morillo 2006",
        "diferencia": "Se leen 511 especies frente a 520 del resumen. La propia obra no cuadra: el resumen da "
                      "200 Orchidaceae y el encabezado de la familia, 202 (p. 102). Las 9 restantes no se han "
                      "localizado. Los nombres entre corchetes son sinónimos y no se toman.",
        # «… bm, sub, (1500-) 1950-2600 m snm»: intervalo de la especie en todo el país (p. 91:
        # «se incluye la información disponible para toda el área de distribución de la especie en el país»)
        "altitud": True,
        "estados_ve": True,                   # «VE tr, me (Pmo La Culata)»: estados de cada especie (p. 91)
        "embebidas": {"Calamagrostis intermedia": ["C. killipii"]},
        # No es entrada: «Foldats (1969) coloca las muestras andinas en Venezuela bajo Habenaria roraimensis
        # Rolfe», comentario de H. gollmeri (p. 107)
        "excluir": {"Habenaria roraimensis"},
    },
    "paramos_dicot_briceno_2002": {
        "pdf": "Briceno_2002_Catalogo_abreviado_plantas_flores_paramos_Venezuela_Parte.pdf",
        "paginas": (5, 81), "desfase": 0,     # versión HTML de la revista: sin paginación impresa
        "fuente": "Times New Roman,Italic",   # entrada: «A. crenata» en cursiva, autor en redonda
        "genero": "Times New Roman,Bold",     # encabezado de género en negrita («Azorella Lam.»)
        "punto_redondo": True,                # «A» «. » «leptophyllum»: el punto va en redonda
        "genero_con_autor": True,             # «Cardamine L.» en un solo fragmento en negrita
        "especies": 917, "pagina_total": "Resumen",
        "cita": "Briceño & Morillo 2002, PDF de la revista",
        "diferencia": "Se leen 915 especies y 3 entradas determinadas solo a género («C. sp. A», Asteraceae; "
                      "«F. sp. A» y «F. sp. B», Theaceae): 918 frente a 917 del resumen; la suma de los "
                      "encabezados de familia da 916 (la obra no cuadra en 1). Los nombres entre corchetes son sinónimos y no se toman. Sin altitud legible "
                      "en 6 entradas: Conyza perijaensis (no la da), Gamochaeta badillana («3000 m.», sin snm), "
                      "Siphocampylus penduliflorus («100-¿3300?»), Hypericum carinosum («2600-3288 (4500)»), "
                      "Weinmannia glabra («2000-37500», errata) y Gaultheria erecta («1700-2600 (3000 4000)»); "
                      "no se corrigen a mano.",
        # «… bm, sub, 900-3600 m snm»: intervalo de la especie en todo el país (Materiales y métodos:
        # «La altitud incluida en el catálogo constituye la información disponible para toda el área
        # de distribución de la especie en el país»)
        "altitud": True,
        # «VE ta, tr, me (Piedras Blancas)»: estados de cada especie; la localidad entre paréntesis es de la
        # última sigla (Materiales y métodos, PDF p. 4)
        "estados_ve": True, "cultivada": r"\bCultivada\.",
        # Entradas que el PDF pega a la anterior, sin línea propia (p. 21: «… CO, EC, PE. L. saxatilis
        # V.M.Badillo, VE ta (Tamá)…»)
        "embebidas": {"Lucilia kunthiana": ["L. saxatilis"], "Verbesina acuminata": ["V. negrensis"],
                      "Centropogon alatus": ["C. australis"], "Passiflora mixta": ["P. truxillensis"],
                      "Peperomia mollis": ["P. peruviana"], "Symplocos rigidissima": ["S. suaveolens"]},
    },
    "mucubaji_vivas_2011": {
        "pdf": "Vivas_2012_CATALOGO_PLANTAS_VASCULARES_VALLE_MORRENICO_MUCUBAJI_ESTADO.pdf",
        "paginas": (17, 37), "desfase": 0,    # «Catálogo de las especies», pp. 17-37 (pág. impresa = PDF)
        "fuente": "Times-BoldItalic",         # «83.- Lachemilla ramosissima (Rothm.) Rothm.»
        "numerado": True,
        "especies": 89, "pagina_total": 1,    # Resumen
        "cita": "Vivas et al. 2011",
        "diferencia": "88 especies y 1 entrada determinada solo a género (33. Carex sp.) = 89 del resumen "
                      "(entradas numeradas 1-89; Hesperomeles obtusifolia lleva además su variedad típica). "
                      "El archivo se llama «Vivas_2012», pero la cabecera es Ernstia 21(1) 2011: 1-43.",
    },
    "ciudad_bolivar_diaz_2007": {
        "pdf": "P_2007_Catalogo_plantas_vasculares_alrededores_estado_Bolivar_Venezuela.pdf",
        "paginas": (7, 90), "desfase": 0,     # versión HTML de la revista: sin paginación impresa
        "fuente": "Verdana,Italic",           # «Acrostichum danaeifolium» en cursiva, autor en redonda
        "especies": 868, "pagina_total": "Resumen",
        "cita": "Díaz & Delascio-Chitty 2007, PDF de la revista",
        "prefijo": r"\*",                    # «*» en redonda: especie registrada en Flora of the Venezuelan Guayana
        "adicionales": "ciudad_bolivar_diaz_2007_adicionales.csv",
        "cita_adicionales": "Díaz & Delascio-Chitty 2007, PDF de la revista",
        "diferencia": "Se leen 847 especies (5 de ellas compuestas en la línea del colector anterior, en "
                      "transcripción) y 11 entradas determinadas solo a género (Encyclia, Epidendrum, Duguetia, "
                      "Lonchocarpus sp. A-C, Vigna, Utricularia, Ouratea, Apinagia, Rhyncholacis): 858 frente "
                      "a 868 del resumen; las 10 restantes no se han localizado en el catálogo. Las especies "
                      "con «*» son las que la obra toma de Flora of the Venezuelan Guayana para el área.",
    },
    "caura_ven_rodriguez_2008": {
        "pdf": "R_2011_COLECCION_PLANTAS_VASCULARES_LACUENCA_DELRIO_CAURA_ESTADO.pdf",
        "paginas": (13, 142), "desfase": 106,  # lista comentada, pp. 119-248 (PDF 13 = p. 119)
        "fuente": "Times-Italic",              # «Asplenium auritum» en cursiva, autor en redonda
        "especies": 1913, "pagina_total": "Resumen",
        "cita": "Rodríguez et al. 2008",
        "diferencia": "Se leen 1907 especies frente a 1913 del resumen (que incluye 18 subespecies y 16 "
                      "variedades); las 6 restantes no se han localizado. Las 9 entradas con «Cultivada.» (el "
                      "resumen dice 10) se conservan con la nota «cultivada según la obra». 177 entradas no "
                      "dan altitud (la obra la da «de acuerdo a su disponibilidad en el rótulo»).",
        # «… río Caura (alrededores del salto Pará). 220-240; 300 m snm.»: altitud de los ejemplares
        # en la cuenca, «de acuerdo a su disponibilidad en el rótulo» (Resumen); varias cotas separadas
        # por «; » se leen todas (extremos)
        "altitud": True, "punto_y_coma": True,
        "cultivada": r"\bCultivad[ao]\.",
    },
    "hato_pinero_delascio_2001": {
        "pdf": "CHITTY_2001_NUEVAS_ADICIONES_FLORA_ESTADOCOJEDES_VENEZUELA_COLECCIONADAS_HATO.pdf",
        "paginas": (1, 6), "desfase": 0,      # versión HTML de la revista: sin paginación impresa
        "fuente": "Times New Roman,Italic",   # «Abrus precatorius» en cursiva, autor en redonda
        "especies": None, "pagina_total": "",
        "cita": "Delascio-Chitty 2001, PDF de la revista",
        # el PDF pone «-lineata» en redonda (p. 2): «Matelea purpureo-lineata» va en la transcripción;
        # cabecera de página en cursiva (p. 4)
        "excluir": ("Nuevas adiciones", "Matelea purpureo"),
        "adicionales": "hato_pinero_delascio_2001_adicionales.csv",
        "cita_adicionales": "Delascio-Chitty 2001, PDF de la revista",
        "diferencia": "La obra no da el total de la lista: 29 especies (una con su subespecie, Hibiscus "
                      "striatus subsp. lambertianus; otra, Brosimum alicastrum subsp. bolivarense).",
        # «El Esparrame, 60 m snm, 6/02/1998, F. Delascio 17518»: altitud del ejemplar en el hato
        "altitud": True,
    },
    "ruderales_san_antonio_tachira_nozawa_2008": {
        "pdf": "NOZAWA_2011_LISTA_PRELIMINAR_HIERBAS_RUDERALES_QUE_CRECEN_SAN.pdf",
        "paginas": (3, 5), "desfase": 306,    # lista, pp. 309-311 (PDF 4 = p. 310)
        "fuente": "Times-Italic",             # «Sida spinosa» en cursiva, autor en redonda
        "prefijo": r"\*{1,2}",               # «*» nuevo para Táchira, «**» nuevo para la biorregión andina
        "excluir": ("Lista preliminar",),     # cabecera de página en cursiva
        "especies": 90, "pagina_total": 307,  # Resumen
        "cita": "Nozawa et al. 2008",
        "diferencia": "87 especies distintas, «Ruellia aff. tuberosa» (que la obra cuenta aparte de R. tuberosa) "
                      "y 2 entradas determinadas solo a género (Jacquemontia sp., Tribulus sp.) = 90 del resumen. "
                      "El archivo se llama «NOZAWA_2011», pero el pie de la p. 307 dice Acta Bot. Venez. 31(1): "
                      "307-314, 2008.",
    },
    # --- Tablas de especies con autor (modo «linea») ---
    "rio_kakada_caura_diaz_2012": {
        "pdf": "OA_2012_Composición florística, estructura y diversidad del bosque ribereño del Río.pdf",
        "paginas": (4, 6), "desfase": 274,    # Cuadro 1, pp. 278-280
        "modo": "linea",
        "especies": 110, "pagina_total": 275,  # Resumen
        "cita": "Díaz et al. 2012",
        "paginas_extra": [(7, 9)],            # Cuadros 3, 5 y 7 (IVI de las parcelas), pp. 281-283
        "diferencia": "El Cuadro 1 da 80 especies y 30 filas determinadas solo a género (= 110 del resumen). "
                      "Los cuadros de IVI de las parcelas (Cuadros 3, 5 y 7) nombran especies que el Cuadro 1 "
                      "no incluye: se añaden, con su página.",
    },
    "las_delicias_bolivar_diaz_2007": {
        "pdf": "OA_2007_Composición florística y estructura de bosques en los asentamientos campesi.pdf",
        "paginas": (19, 24), "desfase": 0,    # Anexo 1, pp. 19-24
        "modo": "linea",
        "especies": None, "pagina_total": "",
        "cita": "Díaz 2007",
        "paginas_extra": [(9, 11)],           # tablas de IVI de los bosques deciduo y semideciduo, pp. 9-11
        "diferencia": "La obra no da el total del Anexo 1 (lista de plantas coleccionadas y observadas). Las "
                      "tablas de IVI de las parcelas (pp. 9-11) nombran especies que el Anexo 1 no incluye: "
                      "se añaden, con su página.",
    },
    "araya_suroccidental_jimenez_2017": {
        "pdf": "Check ASPECTOS FLORÍSTICOS, FENOLÓGICOS Y ETNOBOTÁNICOS EN EL SECTOR SUROCCIDENTAL DE LA PENÍNSULA DE ARAYA, VENEZUELA.pdf",
        "paginas": (8, 11), "desfase": 209,   # Tabla 1, pp. 217-220
        "modo": "linea", "abreviado": True,   # «C. dipsaceus» bajo «Cucumis anguria»
        "especies": 93, "pagina_total": 211,  # Resumen
        "cita": "Jiménez et al. 2017, Tabla 1",
        "diferencia": "Se leen 90 especies frente a 93 del resumen; los recuentos por familia del texto "
                      "(p. 220: Fabaceae 14, Poaceae 11, Euphorbiaceae 7, Cactaceae 6, Apocynaceae y Malvaceae 5) "
                      "coinciden con la tabla. Las 3 restantes no se han localizado.",
    },
    "caparo_lenosas_leon_2014": {
        "pdf": "ELEMENTOS XILEMÁTICOS DE CONDUCCIÓN EN Barinas.pdf",
        "paginas": (7, 10), "desfase": 89,    # Tabla 1, pp. 96-99
        "modo": "linea", "abreviado": True,
        "especies": 69, "pagina_total": 91,   # Título y resumen
        "cita": "León 2014, Tabla 1",
        "diferencia": "68 especies y 1 fila determinada solo a género (Annona sp.) = 69 del título.",
        "sustituir": {"À": "fl"},             # el PDF codifica la ligadura «fl» como «À» («grandiÀora»)
    },
    "sierra_baragua_mondragon_2015": {
        "pdf": None, "paginas": (7, 11), "desfase": 90,    # Cuadro 3, pp. 97-101
        "modo": "linea",
        "especies": 118, "pagina_total": 103, "cita": "Mondragón & Alvarado 2015, Cuadro 3",
        "diferencia": "103 especies y 15 filas determinadas solo a género = 118 de las Conclusiones (p. 103).",
    },
    "la_cumaca_varela_2015": {
        "pdf": None, "paginas": (3, 3), "desfase": 2,      # Tabla 1, p. 5
        "modo": "linea", "x_max": 300,
        "especies": 95, "pagina_total": 3, "cita": "Varela et al. 2015, Tabla 1",
        "adicionales": "la_cumaca_varela_2015_adicionales.csv", "cita_adicionales": "Varela et al. 2015",
        "diferencia": "El PDF publicado solo trae la primera página de la Tabla 1 (p. 5), repetida como "
                      "«Tabla 2» en la p. 6; el resto de la lista (desde Caesalpiniaceae) no está en el PDF. "
                      "Se escriben las de esa página y las que la obra nombra en otras partes: los 20 nuevos "
                      "registros del Apéndice 1 (con la altitud de su ejemplar en la finca) y los frutales y "
                      "ornamentales no nativos del texto (p. 7). El resto de las 95 no puede leerse.",
    },
    "cienaga_la_palmita_vera_2010": {
        "pdf": None, "paginas": (7, 8), "desfase": 21,     # Tabla 1, pp. 28-29
        "modo": "linea", "abreviado": True, "quitar": r"^(?:a,b|a|b)(?=[A-Z][a-z])",
        "especies": 48, "pagina_total": 23, "cita": "Vera et al. 2010, Tabla 1",
        "diferencia": "La Tabla 1 tiene 48 filas: 45 especies, Phoradendron sp. y dos «No identificada» "
                      "(Malpighiaceae y Menispermaceae).",
    },
    "arboreas_maracaibo_soto_2014": {
        "pdf": None, "paginas": (8, 13), "desfase": 340,   # Cuadro 1, pp. 348-353
        "modo": "linea", "abreviado": True,
        "especies": 43, "pagina_total": 341, "cita": "Soto et al. 2014, Cuadro 1",
        "diferencia": "El Cuadro 1 (tabla girada, pp. 348-353) tiene 41 filas, todas con especie, frente a "
                      "las 43 del resumen y del texto (p. 347): la diferencia es de la propia obra. "
                      "«Erythrina indica Lam. picta Hort.» (p. 350) se escribe como Erythrina indica.",
    },
    "cerro_platillon_meier_2005": {
        "pdf": None, "paginas": (17, 25), "desfase": 37,   # Anexo 1, pp. 54-62
        "modo": "linea", "x_max": 300, "quitar": r"^\*", "marca": "*",
        "altitud": True, "alt_columna": 600,               # columnas «alt. min.» y «alt. max.»
        "especies": None, "pagina_total": "39 (resumen: 174 reportes nuevos para Guárico, marcados con «*»)",
        "cita": "Meier 2005, Anexo 1",
        # «Adiantum tetraphyllum vel aff.» (p. 62): «o próxima a», se escribe como aff.
        "sustituir": {"Adiantum tetraphyllum vel aff.": "Adiantum aff. tetraphyllum"},
        "diferencia": "La obra no da el total de especies; el control es la marca «*» (primer reporte para "
                      "Guárico): 174 filas marcadas = 174 reportes nuevos del resumen (p. 39). 14 filas "
                      "determinadas solo a género y 5 «N.I.» no se escriben. Vismia baccifera subsp. dealbata "
                      "(rango en la línea siguiente, p. 56) se escribe como Vismia baccifera.",
    },
    "cerro_copey_xena_1998": {
        "pdf": "Bolmmf_s05A_1998_pp147-166.pdf",
        "paginas": (8, 11), "desfase": 146,                # Appendix 1, pp. 154-157 (PDF 8 = p. 154)
        "modo": "linea", "abreviado": True,                # «W. fruticosa» = Wedelia, fila anterior
        "paginas_cifradas": (8,),                          # p. 154: fuente desplazada 29 posiciones
        "especies": 117, "pagina_total": "147 (resumen) y 150", "cita": "Xena de Enrech et al. 1998, Appendix 1",
    },
    "chama_seco_aranguren_2015": {
        "pdf": None, "paginas": (24, 24), "desfase": 61,   # Appendix 1, p. 85 (dos columnas)
        "modo": "linea", "x_max": 600,
        "especies": 62, "pagina_total": 63, "cita": "Aranguren et al. 2015, Appendix 1",
    },
    "paraguana_costera_varela_2015": {
        "pdf": None, "paginas": (5, 7), "desfase": 247,    # Tabla I, pp. 252-254
        "modo": "linea", "separar_pegados": True, "quitar_tildes": True, "x_min": 120,   # columna «Especie» desde ~141 pt
        # erratas de composición del artículo impreso (espacio desplazado, pp. 252 y 253)
        "sustituir": {"Sesuviumed monstonei": "Sesuvium edmonstonei", "Chaetocalyxs candens": "Chaetocalyx scandens"},
        "especies": 83, "pagina_total": 249, "cita": "Varela 2015, Tabla I",
        "diferencia": "76 especies y 7 filas determinadas solo a género = 83 del resumen.",
    },
    "delta_monagas_larez_2011": {
        "pdf": None, "paginas": (14, 28), "desfase": 287,  # catálogo, pp. 301-315
        "fuente": "Italic",                                # nombre en cursiva, autor en redonda
        # cabecera de las páginas impares y título en cursiva de la bibliografía (p. 314)
        "excluir": ("Plantas vasculares", "Fish community"),
        "especies": 181, "pagina_total": 289, "cita": "Lárez et al. 2011",
        "diferencia": "169 especies y 12 entradas determinadas solo a género = 181 del resumen (p. 289). "
                      "Los encabezados de familia («(2 gén., 3 spp.)») suman 178: la diferencia es de la obra.",
    },
    "cucurital_rodriguez_2018": {
        "pdf": None, "paginas": (36, 107), "desfase": 0,   # Anexo 1, pp. 36-107
        "fuente": "Italic",                                # nombre en cursiva, autor en redonda
        # cada entrada da la cota de sus ejemplares en la cuenca («420, 1150 m snm»)
        "altitud": True,
        "especies": 1049, "pagina_total": 1, "cita": "Rodríguez et al. 2018, Anexo 1",
        "diferencia": "Se leen 968 especies; el texto (p. 20) da 966 taxones identificados hasta especie y el "
                      "Anexo tiene además 54 entradas determinadas solo a género. La obra no cuadra en el total: "
                      "la Tabla 1 y el resumen dan 1049 y los encabezados de familia del Anexo suman 1117.",
    },
    "flora_llanos_duno_2007": {
        "pdf": None,
        # catálogo sistemático (parte 2), un PDF por grupo; las notas (parte 06) no son entradas
        "partes": [
            "Flora_Llanos_VE_07_7catllanos_parte_02_catalogo_sis_pteridophyta.pdf",
            "Flora_Llanos_VE_08_8catllanos_parte_02_catalogo_sis_liliopsida.pdf",
            "9catllanos_parte_02_catalogo_sis_magnoliopsida_a.pdf",
            "Flora_Llanos_VE_10_10catllanos_parte_02_catalogo_sis_magnoliopsida_b.pdf",
            "Flora_Llanos_VE_11_11catllanos_parte_02_catalogo_sis_magnoliopsida_c.pdf",
            "Flora_Llanos_VE_12_12catllanos_parte_02_catalogo_sis_magnoliopsida_de.pdf",
            "Flora_Llanos_VE_13_13catllanos_parte_02_catalogo_sis_magnoliopsida_f.pdf",
            "Flora_Llanos_VE_14_14catllanos_parte_02_catalogo_sis_magnoliopsida_ghkl.pdf",
            "Flora_Llanos_VE_15_15catllanos_parte_02_catalogo_sis_magnoliopsida_m.pdf",
            "Flora_Llanos_VE_16_16catllanos_parte_02_catalogo_sis_magnoliopsida_nopq.pdf",
            "Flora_Llanos_VE_17_17catllanos_parte_02_catalogo_sis_magnoliopsida_r.pdf",
            "Flora_Llanos_VE_18_18catllanos_parte_02_catalogo_sis_magnoliopsida_s.pdf",
            "Flora_Llanos_VE_19_19catllanos_parte_02_catalogo_sis_magnoliopsida_tuvz.pdf",
        ],
        # nombres y estados llaneros por la maqueta del PDF (scripts/estados_flora_llanos.py):
        # campo 3 de cada entrada, «distribución en los Llanos (por estado)», p. 189
        "lector": "estados_flora_llanos",
        "fuente_pagina": "Hoefler",                        # número de página impreso
        "fuente": "Palatino-Bold",                         # entrada: nombre en negrita, autor en redonda
        "desplazado": True,
        "excluir": ("Referencias bibliograficas",),       # encabezado de la bibliografía de cada familia
        "especies": 3219, "pagina_total": "Diversidad, Tabla 5", "cita": "Duno de Stefano et al. 2007",
        "diferencia": "Se leen 3538 taxones y 3219 binomios distintos, lo que declaran la Tabla 5 y la fila "
                      "TOTAL de la Tabla 8 (Diversidad). Dos de esos binomios son erratas del libro en la línea de "
                      "una variedad («Clicoria falcata var. falcata», magnoliopsida f, y «Sabiacea villosa var. "
                      "adpressa», magnoliopsida r, bajo Clitoria falcata y Sabicea villosa): se dejan tal como se "
                      "imprimen y el cruce con la WCVP las resuelve; sin ellas quedan 3217 especies, la suma por "
                      "familia de la Tabla 8. Los sinónimos (cursiva bajo el nombre aceptado) no se toman. La "
                      "lectura por la maqueta recupera Kalanchoe pinnata (p. 452) y Catasetum x tapiriceps "
                      "(p. 283), que la lectura anterior perdía.",
    },
    "bosque_deciduo_lopez_ramirez_2004": {
        "pdf": "OA_2004_Composición florística y abundancia de las especies en un remanente de bosque deciduo.pdf",
        "paginas": (26, 33), "desfase": 28,                # Anexo 1, pp. 54-61 (escaneo con OCR)
        "fuente": "Italic",
        # errores del OCR, comprobados en la imagen de la página
        "sustituir": {"Mandevi/la": "Mandevilla", "Emiliafosbergii": "Emilia fosbergii",
                      "Capparisflexuosa": "Capparis flexuosa", "Prokiaflava": "Prokia flava",
                      "Guapiraferrugínea": "Guapira ferruginea", "CojJea": "Coffea",
                      "Tillandsiaflexuosa": "Tillandsia flexuosa", "Urochloafasciculata": "Urochloa fasciculata",
                      "solandrijlorum": "solandriflorum", "caracas ana": "caracasana", "ni!": "nil",
                      "corniculataL.": "corniculata L.", "gossypiifolta": "gossypiifolia", "Ntssolia": "Nissolia",
                      "Paull inia": "Paullinia", "minutijlora": "minutiflora"},
        # grafías del propio artículo (no del OCR), se dejan: Minilkara, Onciduin, Phoradedron, Dioscoria,
        # Sorgum, Dolichus, Setcreasea, Steniphoma, Astromium, Phytolaca
        "adicionales": "bosque_deciduo_lopez_ramirez_2004_adicionales.csv",
        "cita_adicionales": "López & Ramírez 2004",
        "especies": 308, "pagina_total": "Resumen y Anexo 1", "cita": "López & Ramírez 2004, Anexo 1",
        "diferencia": "El Anexo 1 tiene 308 filas: 307 especies y una variedad de una especie ya listada "
                      "(Setaria setosa var. leiophylla, en redonda tras el autor, p. 61); la obra cuenta las 308 "
                      "filas como especies. Se añaden 3 especies de los censos (Anexos 2 y 3) que el Anexo 1 no "
                      "incluye (Furcraea geminispina, F. humboldtiana, Ocimum micranthum): 310.",
    },
    "cuenca_alta_rio_aragua_calzadilla_2008": {
        "pdf": "OA_2008_FLORA Y VEGETACIÓN DE LA CUENCA ALTA DEL RÍO ARAGUA, MUNICIPIO PIAR, ESTADO MONAGAS, .pdf",
        "paginas": (5, 18), "desfase": 250,                # Tabla 1, pp. 255-268
        "fuente": "Italic", "abreviado": True,             # «A. pulcherrima» = género de la fila anterior
        "sustituir": {"Zanthxy lum": "Zanthxylum"},       # espacio de composición en «Zanthxy lum sp.» (p. 265)
        "adicionales": "cuenca_alta_rio_aragua_calzadilla_2008_adicionales.csv",
        "cita_adicionales": "Calzadilla & Lárez 2008",
        "especies": 522, "pagina_total": 251, "cita": "Calzadilla & Lárez 2008, Tabla 1",
        "diferencia": "La Tabla 1 tiene 509 especies (3 solo con su subespecie o variedad) y 16 filas determinadas "
                      "solo a género (525 filas) frente a 522 del resumen. Se añade Lonchocarpus hedyosmus, que el "
                      "texto da como árbol dominante de los bosques de galería (p. 254) y la tabla trae solo como "
                      "«Lonchocarpus sp.»; Cordia alba, nombrada solo entre los usos (p. 270), no se añade.",
    },
    "turbera_sphagnum_merida_acero_2016": {
        "pdf": "OA_2016_Characterization of a Sphagnum L. peat bog associated to a montane forest in Mérida, .pdf",
        "paginas": (12, 18), "desfase": 203,               # Tabla 3, pp. 215-221
        "fuente": "Italic",
        # la columna «Distribución altitudinal» es el rango general de cada especie (literatura), no su
        # altitud en la turbera: no se usa
        "especies": 57, "pagina_total": 204, "cita": "Acero-Rodríguez & León Vargas 2016, Tabla 3",
        "adicionales": "turbera_sphagnum_merida_acero_2016_adicionales.csv",
        "cita_adicionales": "Acero-Rodríguez & León Vargas 2016",
        "diferencia": "51 especies y 6 filas determinadas solo a género = 57 del resumen. Incluye musgos y "
                      "hepáticas, que no cruzan con la WCVP. Se añaden 3 especies que la descripción del área "
                      "nombra en el bosque que rodea la turbera (p. 206).",
    },
    "la_increible_el_callao_diaz_2017": {
        "pdf": "OA_2017_CARACTERIZACIÓN FLORÍSTICA Y ESTRUCTURAL DEL BOSQUE SEMICADUCIFOLIO ‘LA INCREIBLE 6’,.pdf",
        "paginas": (25, 28), "desfase": 10,                # Anexo 1, pp. 35-38
        "fuente": "BoldItal",                              # nombre en negrita cursiva, autor en redonda
        "adicionales": "la_increible_el_callao_diaz_2017_adicionales.csv", "cita_adicionales": "Díaz et al. 2017",
        "especies": 72, "pagina_total": 11, "cita": "Díaz et al. 2017, Anexo 1",
        "diferencia": "58 especies y 14 filas determinadas solo a género = 72 del resumen. Se añaden 7 especies "
                      "de las parcelas (Tablas II y IV) y del sotobosque (p. 25) que el Anexo 1 no incluye; las "
                      "especies de la p. 14 son de otros estudios de la región y no se toman.",
    },
    "villa_universitaria_trujillo_angel_2018": {
        "pdf": "OA_2018_COMPOSICIÓN FLORÍSTICA Y ESTRUCTURA DEL BOSQUE SEMIDECIDUO DE LA VILLA UNIVERSITARIA,.pdf",
        "paginas": (10, 13), "desfase": 110,               # Tabla I, pp. 120-123
        "fuente": "BoldItal",                              # nombre en negrita cursiva, autor en redonda
        "especies": 71, "pagina_total": 119, "cita": "Angel et al. 2018, Tabla I",
        "diferencia": "62 especies y 9 filas determinadas solo a género = 71 del texto.",
    },
    "cerro_el_cafe_hernandez_2017": {
        "pdf": "INVENTARIO FLORÍSTICO DEL CERRO EL CAFÉ,.pdf",
        "paginas": (23, 34), "desfase": 144,               # Anexo 1, pp. 167-178
        "fuente": "BoldItal",                              # nombre en negrita cursiva, autor en redonda
        "especies": 153, "pagina_total": 151, "cita": "Hernández & Varela 2017, Anexo 1",
        "diferencia": "131 taxones y 22 filas solo a género o indeterminadas = 153 del texto; el anexo "
                      "repite la fila de Peltastes colombianus (pp. 170 y 172).",
    },
    "fosas_petroleras_hernandez_2017": {
        "pdf": None, "paginas": (10, 11), "desfase": 29,   # Tabla 4, pp. 39-40
        "modo": "linea", "abreviado": True,
        "especies": 40, "pagina_total": 31, "cita": "Hernández et al. 2017, Tabla 4",
        "diferencia": "39 especies y 1 fila determinada solo a género = 40 del resumen.",
    },
    "cerro_quemado_puerto_ordaz_2023": {
        "pdf": None, "paginas": (7, 9), "desfase": 43,     # Tabla 1, pp. 50-52
        "modo": "linea", "abreviado": True,
        "especies": 73, "pagina_total": "Resumen", "cita": "Cerro Quemado 2023, Tabla 1",
        "diferencia": "La Tabla 1 da 68 especies y 6 filas determinadas solo a género (74) frente a 73 del resumen.",
    },
    "la_trilla_pittier_leython_2006": {
        "pdf": None, "paginas": (5, 7), "desfase": 301,    # Tabla 1, pp. 306-308
        "paginas_extra": [(10, 11)],                       # perfiles de las parcelas (Figs. 2-4), pp. 311-312
        "modo": "linea", "abreviado": True,
        "especies": None, "pagina_total": "", "cita": "Leython 2006, Tabla 1",
        "diferencia": "La obra da la riqueza por parcela (49, 47…), no el total de la Tabla 1. Las leyendas de "
                      "los perfiles de las parcelas (Figs. 2-4) nombran especies que la Tabla 1 no incluye: se añaden.",
    },
    "chaguaramal_paria_colonnello_2012": {
        "pdf": None, "paginas": (7, 16), "desfase": -1,    # Tablas 1-4, pp. 6-15
        "modo": "linea", "abreviado": True,
        "especies": None, "pagina_total": "", "cita": "Colonnello et al. 2012",
        "diferencia": "La obra no da un total de especies: se toman las de sus Tablas 1 a 4 (cobertura, IVI, "
                      "tallos y estratos).",
    },
    "coromoto_cuao_guevara_2009": {
        "pdf": None, "paginas": (14, 19), "desfase": 274,  # lista, pp. 288-293
        "modo": "linea", "abreviado": True,
        "especies": 240, "pagina_total": 276, "cita": "Guevara et al. 2009",
        "diferencia": "Se leen 172 especies con epíteto y 58 filas determinadas solo a género (230) frente a 240 "
                      "del resumen; las 10 restantes no se han localizado.",
    },
    "cano_kani_caura_diaz_2012": {
        "pdf": None, "paginas": (15, 19), "desfase": 110,  # lista, pp. 125-129
        "paginas_extra": [(6, 6)],                         # tabla de las parcelas, p. 116
        "modo": "linea", "abreviado": True,
        "especies": None, "pagina_total": "", "cita": "Díaz et al. 2012",
        "diferencia": "El resumen da 29 especies en las parcelas (0,2 ha); la lista final reúne también las "
                      "observadas fuera de ellas y no da total.",
    },
    "rio_el_tacal_sucre_bello_2021": {
        "pdf": None, "paginas": (16, 30), "desfase": 42,   # Anexo 1, pp. 58-72
        "modo": "linea", "abreviado": True,
        "especies": 520, "pagina_total": "Resumen", "cita": "Bello Pulido et al. 2021, Anexo 1",
        "diferencia": "511 especies y 6 filas determinadas solo a género (517) frente a 520 del resumen; las 3 "
                      "restantes no se han localizado. El Anexo reúne el inventario de 2005-2006 y el de 2019-2021.",
    },
    "araya_bello_2021": {
        "pdf": None, "paginas": (7, 23), "desfase": 0,     # Tabla 1 (PDF 7-23)
        "modo": "linea", "abreviado": True,
        "especies": 381, "pagina_total": "Resumen", "cita": "Bello Pulido 2021, Tabla 1 (PDF)",
        "diferencia": "366 especies y 10 filas determinadas solo a género (376) frente a 381 del resumen; las 5 "
                      "restantes no se han localizado.",
    },
    "laguna_el_morro_valerio_2013": {
        "pdf": None, "paginas": (3, 5), "desfase": 150,    # Tabla 1, pp. 153-155
        "modo": "linea", "abreviado": True,
        "especies": 98, "pagina_total": 151, "cita": "Valerio et al. 2013, Tabla 1",
        "diferencia": "86 especies y 10 filas determinadas solo a género (96) frente a 98 del resumen.",
    },
}

INFRA = re.compile(r"^(var|subsp|ssp|f)\.$")


def es_nombre(txt: str) -> bool:
    """Fragmento en la letra de las entradas que puede abrir una entrada: empieza por género (o
    inicial) y no lleva cifras (descarta los colectores de «Exsiccata», también en cursiva).
    Las ligaduras (ﬂ, ﬀ: «Passiﬂora», «Wolfﬁa», Flora de los Llanos) se descomponen antes."""
    txt = unicodedata.normalize("NFKD", txt)
    return (bool(re.match(r"^\*?[A-Z][a-z]*\.?(\s|$)", txt.strip())) and not re.search(r"\d", txt)
            and " et al" not in txt)


def decodificar(spans):
    """Texto con el código desplazado (Flora de los Llanos, helechos: «A» + «VSOHQLXP IRUPRVXP» =
    Asplenium formosum): la fuente incrustada pone cada minúscula 29 posiciones antes
    («s» → «V»). Solo se decodifica el fragmento que sigue a la inicial del género en un fragmento
    propio y que consta únicamente de esos caracteres, para no tocar texto en mayúsculas real.
    También: el género que empieza por H, cifrado entero («+XSHU]LD» = Huperzia, p. 203), y el
    epíteto infraespecífico en negrita tras «var.» / «subsp.» en redonda («var. IDOFDWD» = falcata)."""
    cifra = r"[A-Z\[\\\]^_` ÀÁs\x10]{3,}"
    # «À» y «Á» son las ligaduras fi y fl («PWHULGRÀWDV» = pteridofitas, «GHÁHFWHQV» = deflectens);
    # «s» es la «ë» («I» + «VRsWHV» = Isoëtes, p. 201) y «\x10» el guion («VDQFWD\x10PDUWDH»)
    tabla = {" ": " ", "À": "fi", "Á": "fl", "s": "e", "\x10": "-"}

    def dec(s):
        return "".join(tabla.get(c) or chr(ord(c) + 29) for c in s)

    for k in range(len(spans)):
        s = spans[k]["text"]
        ant = spans[k - 1] if k else None
        if "Bold" not in spans[k]["font"]:
            continue
        if (ant and re.fullmatch(r"[A-Z]", ant["text"]) and ant["font"] == spans[k]["font"]
                and re.fullmatch(cifra, s)):
            spans[k]["text"] = dec(s)
        elif k == 0 and re.fullmatch(r"\+" + cifra, s):
            spans[k]["text"] = dec(s)
        elif (ant and ant["text"].strip() in ("var.", "subsp.", "f.") and "Bold" not in ant["font"]
              and re.fullmatch(r"[A-Z\[\\\]^_`ÀÁs\x10]{3,} ?", s)):
            spans[k]["text"] = dec(s)


def entradas(cfg: dict, pdf: Path):
    """[(nombre, página, texto de la entrada)]: el texto llega hasta la entrada siguiente."""
    doc = pymupdf.open(pdf)
    out, buf, pag, cuerpo = [], None, None, []
    genero = ""   # género del último encabezado (cfg["genero"]: letra del encabezado de género)

    def cerrar():
        nonlocal buf
        if buf:
            out.append([re.sub(r"\s+", " ", buf.replace("*", "")).strip(), pag, cuerpo])
        buf = None

    p0, p1 = cfg["paginas"]
    for pn in range(p0 - 1, p1):
        for b in doc[pn].get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                if cfg.get("desplazado"):
                    decodificar(ln["spans"])
                # «sustituir»: errores de lectura del OCR, comprobados en la imagen de la página
                # («Mandevi/la», «Capparisflexuosa»; López & Ramírez 2004)
                for s in ln["spans"]:
                    for a, b_ in cfg.get("sustituir", {}).items():
                        s["text"] = s["text"].replace(a, b_)
                # «punto_redondo»: el punto de la inicial del género va en redonda entre dos
                # fragmentos en cursiva («A» «. » «leptophyllum», Briceño & Morillo 2002): se lee
                # como parte del nombre
                if cfg.get("punto_redondo"):
                    ss = ln["spans"]
                    for k in range(1, len(ss) - 1):
                        if (ss[k]["text"].strip() == "." and cfg["fuente"] not in ss[k]["font"]
                                and cfg["fuente"] in ss[k - 1]["font"] and cfg["fuente"] in ss[k + 1]["font"]
                                and re.fullmatch(r"[A-Z][a-z]?", ss[k - 1]["text"].strip())):
                            ss[k]["font"] = ss[k - 1]["font"]
                sp = [s for s in ln["spans"] if s["text"].strip()]
                if not sp:
                    continue
                # «numerado»: la entrada empieza por su número en redonda («83.- » «Lachemilla
                # ramosissima», Vivas et al. 2011; a veces partido: «67» «.- » «Paspalum pygmaeum»,
                # p. 28). «prefijo»: otra marca en redonda delante del nombre («*» = especie tomada
                # de Flora of the Venezuelan Guayana, Díaz & Delascio-Chitty 2007)
                prefijo = cfg.get("prefijo") or (r"\d+\s*\.-?" if cfg.get("numerado") else None)
                if prefijo:
                    for k in (1, 2):
                        if (len(sp) > k and cfg["fuente"] in sp[k]["font"]
                                and re.fullmatch(r"\s*(?:" + prefijo + r")\s*", "".join(x["text"] for x in sp[:k]))):
                            sp = sp[k:]
                            break
                # familia y primera especie en la misma línea («Cochlospermaceae» + «Cochlospermum
                # orinocense», Calzadilla & Lárez 2008, p. 258): se salta la familia
                if (cfg["fuente"] not in sp[0]["font"] and len(sp) > 1
                        and re.fullmatch(r"[A-Z][a-z]+(?:aceae|ae)", sp[0]["text"].strip())
                        and cfg["fuente"] in sp[1]["font"]):
                    sp = sp[1:]
                linea = "".join(s["text"] for s in sp)
                # género solo en una línea y «aff. aduncus» en la siguiente, que empieza en redonda
                # («Struthantus» / «aff.» «aduncus», López & Ramírez 2004, p. 57)
                sigue_aff = (buf is not None and len(buf.replace("*", "").split()) < 2
                             and re.fullmatch(r"\s*(?:aff|cf)\.\s*", sp[0]["text"]) and len(sp) > 1
                             and cfg["fuente"] in sp[1]["font"])
                if sigue_aff or cfg["fuente"] in sp[0]["font"] and (es_nombre(sp[0]["text"]) or
                                                       (buf is not None and len(buf.replace("*", "").split()) < 2)
                                                       or (buf is not None and buf.rstrip().endswith("-")
                                                           and re.match(r"[a-z]", sp[0]["text"].strip()))):
                    bi = ""
                    resto = ln["spans"][ln["spans"].index(sp[0]):]
                    for k, s in enumerate(resto):
                        # no cortan el nombre (Rodríguez et al. 2018): un espacio en redonda entre
                        # género y epíteto («Bonnetia» « » «sessilis»), «aff.» / «cf.» en redonda
                        # («Mabea» « aff. » «nitida») y una letra suelta en redonda dentro del
                        # epíteto («Pteridium» «aff» «. » «a» «rachnoideum», p. 40; «Ocotea» « aff. ce»
                        # «rnua», p. 43)
                        sig = resto[k + 1] if k + 1 < len(resto) else None
                        # ni el rango infraespecífico en redonda seguido del epíteto en la letra de
                        # las entradas («Lindsaea lancea» « var. » «falcata», Flora de los Llanos)
                        if (cfg["fuente"] not in s["font"] and s["text"].strip()
                                and not re.fullmatch(r"\s*(?:aff|cf)\.?\s*", s["text"])
                                and not (re.fullmatch(r"\s*(?:var|subsp|ssp|f)\.\s*", s["text"])
                                         and sig and cfg["fuente"] in sig["font"])
                                and not (re.fullmatch(r"\s*(?:(?:aff|cf)\.?\s*)?[a-z]{1,3}", s["text"])
                                         and sig and cfg["fuente"] in sig["font"])):
                            break
                        bi += s["text"]
                    for a, b_ in cfg.get("sustituir", {}).items():   # también si cruza fragmentos
                        bi = bi.replace(a, b_)
                    largo_impreso = len(bi)       # el resto de la línea empieza tras el nombre impreso
                    if buf is not None and buf.rstrip().endswith("-"):
                        buf = buf.rstrip() + bi.strip()   # epíteto partido con guion («sancto-» / «josephense»)
                    elif buf is not None and len(buf.replace("*", "").split()) < 2:
                        buf += " " + bi          # nombre partido en varias líneas
                    else:
                        cerrar()
                        # «P. acuminata» bajo el encabezado «Prestoea»: género completo
                        # («Ch. altissima» bajo «Chamissoa», «Ph. spectabilis» bajo «Phoradendron»)
                        m_ab = re.match(r"^\*?([A-Z][a-z]?)\.\s*", bi)
                        if genero and m_ab and genero.startswith(m_ab.group(1)):
                            bi = genero + " " + bi[m_ab.end():]
                        buf, pag, cuerpo = bi, pn + 1 + cfg["desfase"], []
                        out_texto = linea[largo_impreso:]
                        cuerpo.append(out_texto)
                    if largo_impreso < len(linea):
                        cerrar()                  # tras el nombre viene el autor: entrada completa
                else:
                    cerrar()
                    # «genero_con_autor»: el encabezado lleva el autor en el mismo fragmento en
                    # negrita («Cardamine L.», Briceño & Morillo 2002, p. 32)
                    m_gen = re.match(r"^([A-Z][a-z]+)(?:\s|$)" if cfg.get("genero_con_autor") else r"^([A-Z][a-z]+)$",
                                     sp[0]["text"].strip())
                    if cfg.get("genero") and cfg["genero"] in sp[0]["font"] and m_gen:
                        genero = m_gen.group(1)
                        cuerpo = []               # el encabezado cierra la entrada anterior
                        continue
                    cuerpo.append(linea)          # texto de la última entrada abierta
    cerrar()
    ruido = re.compile(cfg["ruido"]) if cfg.get("ruido") else None
    return [(n, p, ruido.sub("", " ".join(c)) if ruido else " ".join(c)) for n, p, c in out]


RE_ENTRADA_BLOQUE = re.compile(
    r"^(?!\S+ (?:de|del|y|en)(?:\s|$))([A-Z][a-z]+ (?:(?:cf|aff)\. )?(?:[x×] ?)?[a-z][a-z\-]+(?: (?:subsp|var|f)\. [a-z][a-z\-]+)?)"
    r"(?=\s*$|\s+(?:\(|[A-Z]|ex |in |subsp\.|var\.|f\.|aff|cf))")


def entradas_bloque(cfg: dict, pdf: Path):
    """Modo «bloque» (PDF sin cursivas): cada entrada es un párrafo cuya primera línea empieza por
    el nombre y su autor (o termina en el nombre); siguen hábito, hábitat y altitud, a veces en
    otro párrafo. Un párrafo que no abre entrada se añade a la entrada abierta."""
    doc = pymupdf.open(pdf)
    out = []
    p0, p1 = cfg["paginas"]
    for pn in range(p0 - 1, p1):
        for b in doc[pn].get_text("dict")["blocks"]:
            lineas = ["".join(s["text"] for s in l["spans"]).strip() for l in b.get("lines", [])]
            lineas = [l for l in lineas if l]
            if not lineas:
                continue
            texto = " ".join(lineas)
            m = RE_ENTRADA_BLOQUE.match(lineas[0])
            if m:
                out.append([m.group(1), pn + 1 + cfg["desfase"], [texto[len(m.group(1)):]]])
            elif out and not re.match(r"^[A-Z]{4,}", lineas[0]):    # no es encabezado de familia
                out[-1][2].append(texto)
            elif re.match(r"^[A-Z]{4,}", lineas[0]):
                out.append(["", None, []])                           # corta la entrada anterior
    return [(n, p, " ".join(c)) for n, p, c in out if n]


RE_ENTRADA_LINEA = re.compile(
    r"^(?!\S+ (?:de|del|y|en)(?:\s|$))(?!(?:Area|Área|Total|Especie|Familia|Nombre|En|Caura|Estos|Estas|Este|Esta|Los|Las|El|La|Manglar|Sin|Estrato|No|Otros) )((?:[A-Z][a-z]+|[A-Z]\.) (?:(?:cf|aff)\. )?(?:[x×] ?)?(?!ex(?:\s|$))[a-z][a-z\-]+"
    r"(?: (?:subsp|var|f)\. [a-z][a-z\-]+)?)(?=\s*$|\s+(?:\(|[A-Z]|ex |in |subsp\.|var\.|f\.))")


def descifrar_pagina(t: str) -> str:
    """Página entera con la fuente desplazada 29 posiciones (Xena de Enrech et al. 1998, Apéndice 1,
    p. 154: «-XVWLFLDVHFXQGD» = Justicia secunda): cada carácter salvo el espacio."""
    return "".join(c if c == " " else chr(ord(c) + 29) for c in t)


def unir_fila(pagina, cifrada: bool = False):
    """[(x0, y0, texto)] de las líneas de la página, uniendo las piezas de una misma fila que el
    texto justificado separa («Aspidosperma» | «cuspa»: misma altura, separadas < 40 pt).
    `cifrada`: la página entera viene con la fuente desplazada (descifrar_pagina)."""
    piezas = []
    for b in pagina.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = "".join(s["text"] for s in l["spans"])
            if cifrada:
                t = descifrar_pagina(t)
            t = " ".join(t.split())   # «Attalea  racemosa»
            if not t:
                continue
            x0, y0, x1, y1 = l["bbox"]
            if l["dir"][1] < -0.9:   # tabla girada (texto de abajo arriba): coordenadas de la tabla
                h = pagina.rect.height
                x0, y0, x1 = h - y1, x0, h - y0
            piezas.append([x0, y0, x1, t])
    piezas.sort(key=lambda p: (round(p[1]), p[0]))
    out = []
    for p in piezas:
        # solo la continuación del nombre: la pieza siguiente empieza en minúscula o la anterior es
        # una sola palabra (el género, no la familia: «Leguminosae» | «Acacia paniculata»); nunca dos
        # entradas vecinas
        if out and abs(p[1] - out[-1][1]) < 2 and 0 <= p[0] - out[-1][2] < 40 and                 (p[3][:1].islower() or (len(out[-1][3].split()) == 1 and not out[-1][3].lower().endswith("ae"))):
            out[-1][2] = p[2]
            out[-1][3] += " " + p[3]
        else:
            out.append(p)
    return [(x0, y0, t) for x0, y0, _, t in out]


RE_FAMILIA_DELANTE = re.compile(r"^(?:[A-Z][a-z]+(?:aceae|oideae)|[A-Z]+ACEAE)\s*(?:\([^)]*\)\s*)?")   # «Fabaceae (X)», «ACANTHACEAE», «Caesalpinioideae»


def entradas_linea(cfg: dict, pdf: Path):
    """Modo «línea» (tabla de especies con autor): cada línea de la columna de especies que
    empieza por el nombre seguido del autor (o sola) es una fila. La columna es la de la izquierda:
    en cada página solo cuentan las líneas que empiezan a menos de 30 pt del margen de la primera
    columna (así no entran los nombres comunes, «Vara blanca», de la columna siguiente)."""
    doc = pymupdf.open(pdf)
    out, solo_genero = [], 0
    # «paginas_extra»: otras tablas de la obra con especies registradas en el área (p. ej. cuadros
    # de IVI de las parcelas) que la lista general omite
    paginas = [pn for p0, p1 in [cfg["paginas"]] + list(cfg.get("paginas_extra", [])) for pn in range(p0 - 1, p1)]
    n_marca = 0
    for pn in paginas:
        lineas, alts = [], []
        for x0, y0, t in unir_fila(doc[pn], cifrada=pn + 1 in cfg.get("paginas_cifradas", ())):
            # «alt_columna»: altitud mínima y máxima en columnas propias de la fila («800 1000»,
            # Meier 2005, Anexo 1); se toman de la pieza de la misma fila a la derecha de ese x
            if cfg.get("alt_columna") and x0 >= cfg["alt_columna"] and re.fullmatch(r"\d{2,4}(?: \d{2,4})?", t):
                alts.append((y0, t.split()))
                continue
            # leyenda numerada: «4. Erythroxylum densum», «60. C. minor» (Xena de Enrech et al. 1998)
            t = re.sub(r"^\d{1,3}\.\s+(?=[A-Z](?:[a-z]+|\.) ?[a-z])", "", t)
            for a, b_ in cfg.get("sustituir", {}).items():
                t = t.replace(a, b_)
            # tilde errónea en el epíteto («Batis marítima», Varela 2015, p. 252): se lee sin tilde.
            # Solo en las obras que lo piden: en general la tilde separa títulos («Riqueza florística»)
            if cfg.get("quitar_tildes"):
                t = "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))
            if cfg.get("separar_pegados"):   # «Cnidoscolus urens(L.) Arthur», «Corchorus hirsutusL.»
                t = re.sub(r"(?<=[a-z])(?=\(|[A-Z])", " ", t)
            lineas.append((x0, y0, t))

        def limpiar(t):
            """Quita las llamadas pegadas al nombre («a,bLaguncularia», «*Hygrophila») y cuenta la
            «marca» de la obra (p. ej. «*» = nuevo registro para el estado)."""
            marcada = bool(cfg.get("marca") and t.startswith(cfg["marca"]))
            if cfg.get("quitar"):
                t = re.sub(cfg["quitar"], "", t)
            return t, marcada

        def con_alt(y, cuerpo):
            par = next((v for ya, v in alts if abs(ya - y) < 2), None)
            if not par:
                return cuerpo
            return f"{cuerpo} {par[0]}-{par[-1]} m snm"   # forma que lee altitud()

        filas = []   # (x, y, texto, marcada, viene_con_familia)
        for x, y, t in lineas:
            mf = RE_FAMILIA_DELANTE.match(t)   # «Fabaceae (Caesalpinoideae) Senna alata (L.) Roxb.»
            if mf:
                resto, marcada = limpiar(t[mf.end():])
                if RE_ENTRADA_LINEA.match(resto):
                    filas.append((x, y, resto, marcada, True))
                    continue
            t2, marcada = limpiar(t)
            filas.append((x, y, t2, marcada, False))
        cand = [(x, y, t, mk, fam, RE_ENTRADA_LINEA.match(t)) for x, y, t, mk, fam in filas]
        sp = [(x, t) for x, _, t, _, fam in filas if not fam and re.match(r"^[A-Z][a-z]+ (?:cf\. |aff\. )?spp?\.?(?:\s|$)", t)]
        xs = [x for x, _, _, _, fam, m in cand if m and not fam] + [x for x, _ in sp]
        if not xs and not any(fam for *_, fam, _ in cand):
            continue
        # columna de especies: margen de la primera columna + 30 pt, o «x_max» (pt) si la tabla
        # centra los nombres (La Cumaca: nombres centrados, nombres comunes desde ~330 pt);
        # «x_min» deja fuera el texto corrido a la izquierda de la tabla (Paraguaná, p. 252)
        x_min = cfg.get("x_min", 0)
        xs = [x for x in xs if x >= x_min]
        lim = cfg["x_max"] if cfg.get("x_max") else (min(xs) + 30 if xs else 0)
        solo_genero += sum(1 for x, _ in sp if x_min <= x <= lim)
        for x, y, t, mk, fam, m in cand:
            if m and (fam or x_min <= x <= lim):
                out.append((m.group(1), pn + 1 + cfg["desfase"], con_alt(y, t[len(m.group(1)):])))
                n_marca += mk
    print(f"  filas determinadas solo a género («sp.»), no se escriben: {solo_genero}")
    if cfg.get("marca"):
        print(f"  filas con la marca «{cfg['marca']}»: {n_marca}")
    return out


# Altitud de la entrada: «…, 100-225 m snm», «50-1.800 m s.n.m.», «300 m snm» (punto de miles), con
# extremos entre paréntesis («(1500-) 1950-2600 (-3100) m snm»): se toman los extremos impresos,
# paréntesis incluidos, como en extraer_guaramacal_dorr.py.
N = r"(\d{1,2}\.\d{3}|\d{1,4})"
RE_ALT = re.compile(rf"(?:\(\s*{N}\s*[-–]\s*\)\s*)?{N}(?:\s*[-–]\s*{N})?(?:\s*\(\s*[-–]\s*{N}\s*\))?"
                    rf"\s*m\.?\s*s\.?\s*n\.?\s*m")
# Sin «snm»: «100-400m. Río Sipapo», «50-600 m Río…» (nunca «Arbusto 1-5 m de alto»)
RE_ALT_SIN_SNM = re.compile(rf"{N}\s*[-–]\s*{N}\s*m(?=\s*\.|\s+R[ií]o\b)")


# Lista de cotas de los ejemplares: «420, 1150 m snm», «370, 430, 476, 915, 1150 m snm» (Rodríguez
# et al. 2018): se toman la menor y la mayor. Separador «, » con espacio (nunca «1,800»).
RE_ALT_LISTA = re.compile(r"((?:\d{2,4}(?:\s*[-–]\s*\d{2,4})?,\s+)+\d{2,4}(?:\s*[-–]\s*\d{2,4})?)\s*m\.?\s*s\.?\s*n\.?\s*m")
# Con «punto_y_coma» (OBRAS[...]): cotas de varias localidades separadas también por «; » («220-240;
# 300 m snm», Rodríguez et al. 2008)
RE_ALT_LISTA_PC = re.compile(r"((?:\d{2,4}(?:\s*[-–]\s*\d{2,4})?[,;]\s+)+\d{2,4}(?:\s*[-–]\s*\d{2,4})?)\s*m\.?\s*s\.?\s*n\.?\s*m")


def altitud(texto: str, punto_y_coma: bool = False):
    ml = (RE_ALT_LISTA_PC if punto_y_coma else RE_ALT_LISTA).search(texto)
    if ml:
        cifras = [int(x) for x in re.findall(r"\d{2,4}", ml.group(1))]
        return (min(cifras), max(cifras)) if max(cifras) <= TECHO_ALTITUD_M else ("", "")
    m = RE_ALT.search(texto) or RE_ALT_SIN_SNM.search(texto)
    if not m:
        return "", ""
    cifras = [int(g.replace(".", "")) for g in m.groups() if g]
    return (min(cifras), max(cifras)) if max(cifras) <= TECHO_ALTITUD_M else ("", "")


# Siglas de los estados en Briceño & Morillo (2002, PDF pp. 4-5; 2006, p. 91). Una sigla incompleta solo se
# completa si lleva a un único estado («z» → zu, «l» → la); «m», «t» y «mr» no se asignan.
SIGLAS_VE = set("am an ap ar ba bo ca co da df fa gu la me mi mo ne po su ta tr zu ya".split())
SIGLAS_INCOMPLETAS = {"z": "zu", "l": "la"}


def estados_impresos(texto: str) -> tuple[list[str], str]:
    """(estados, nota) de una entrada «… [sinónimos] VE ta, tr, me (Mucubají) sub, 3400-4300 m snm…»: la primera
    serie de siglas tras «VE», fuera de los corchetes. Sin siglas («VE, CO, EC») → [] (la obra no da el estado)."""
    fuera = re.sub(r"\[[^\]]*?(?:\]|\)(?= ?VE\b)|(?= VE [a-z]{2}\b))", " ", re.sub(r"\s+", " ", texto))
    ests, notas = [], []
    for m in re.finditer(r"\bVE\b[\s:]*((?:¿?[a-z]{1,2}\??(?=[\s,.\-(])[\s,.\-]*)+)", fuera):
        crudas = re.findall(r"¿?[a-z]+\??", m.group(1))
        for k in crudas:
            if k in SIGLAS_VE:
                ests.append(k.upper())
            elif k in SIGLAS_INCOMPLETAS:
                ests.append(SIGLAS_INCOMPLETAS[k].upper())
                notas.append(f"la obra imprime «{k}» por «{SIGLAS_INCOMPLETAS[k]}»")
            elif "?" in k:
                notas.append(f"la obra da {k.strip('¿?').upper()} con duda («{k}»): no se asigna")
            elif k not in ("bm", "be", "mt"):   # abreviaturas de ecosistemas
                notas.append(f"sigla «{k}», incompleta o errónea en la obra: no se asigna")
        break
    return list(dict.fromkeys(ests)), "; ".join(notas)


def separar_embebidas(ents, embebidas: dict):
    """Abre una entrada para cada especie que el PDF pega al final de la anterior."""
    out = []
    for n, pag, txt in ents:
        for ab in embebidas.get(n, []):
            i = txt.find(ab)
            if i < 0:
                raise SystemExit(f"«{ab}» no está en la entrada de {n}")
            out.append((n, pag, txt[:i]))
            n, txt = f"{n.split()[0]} {ab.split()[1]}", txt[i + len(ab):]
        out.append((n, pag, txt))
    return out


def normalizar(ents, abreviado: bool = False):
    """[(nombre, página, texto)] de taxones: binomios completos y sus infraespecíficos. Con
    `abreviado`, «T. singularis» (tabla que abrevia el género repetido) cuenta como especie del
    último género con esa inicial; si no, un género abreviado solo cuenta con rango infraespecífico."""
    taxones, genero_por_inicial = [], {}
    for n, pag, txt in ents:
        # tilde errónea en un epíteto («Crotalaria pílosa», Nozawa et al. 2019, p. 65)
        n = "".join(c for c in unicodedata.normalize("NFKD", n) if not unicodedata.combining(c))
        w = n.split()
        calif = ""
        if len(w) >= 3 and w[1] in ("cf.", "aff.", "x", "×"):    # «Rollinia cf. exsucca», «Catasetum x tapiriceps»
            calif = w[1].replace("×", "x")
            w = [w[0]] + w[2:]
        if len(w) < 2 or not re.match(r"^[a-z][a-z\-]+\.?$", w[1]) or w[1] in ("et", "sp.", "sp", "spp.", "spp"):
            # «Tabernaemontana sp.» (o el género solo) fija el género de la abreviatura siguiente
            # («T. amigdalifolia», Calzadilla & Lárez 2008, p. 255)
            if w and re.match(r"^[A-Z][a-z]{2,}$", w[0]):
                genero_por_inicial[w[0][0]] = w[0]
            continue
        if re.match(r"^[A-Z][a-z]+$", w[0]):
            genero_por_inicial[w[0][0]] = w[0]
            nombre = " ".join(w[:2])
            if len(w) >= 4 and INFRA.match(w[2]) and re.match(r"^[a-z][a-z\-]+$", w[3]):
                nombre += f" {w[2]} {w[3]}"
        elif re.match(r"^[A-Z]\.$", w[0]) and len(w) >= 4 and INFRA.match(w[2]) and w[0][0] in genero_por_inicial:
            nombre = f"{genero_por_inicial[w[0][0]]} {w[1]} {w[2]} {w[3]}"
        elif abreviado and re.match(r"^[A-Z]\.$", w[0]) and w[0][0] in genero_por_inicial:
            nombre = f"{genero_por_inicial[w[0][0]]} {w[1]}"
            if len(w) >= 4 and INFRA.match(w[2]) and re.match(r"^[a-z][a-z\-]+$", w[3]):
                nombre += f" {w[2]} {w[3]}"
        else:
            continue
        if calif:
            g, ep, *resto = nombre.split()
            nombre = " ".join([g, calif, ep] + resto)
        taxones.append((nombre.rstrip("."), pag, txt))
    vistos, out = set(), []
    for n, pag, txt in taxones:
        if n not in vistos:
            vistos.add(n)
            out.append((n, pag, txt))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("id_obra", choices=sorted(OBRAS))
    ap.add_argument("--salida", type=Path)
    ap.add_argument("--comparar", action="store_true", help="compara con la lista actual y no escribe")
    a = ap.parse_args()
    cfg = OBRAS[a.id_obra]
    if not cfg.get("pdf"):   # el de catalogo_obras.csv
        with (REG / "catalogo_obras.csv").open(encoding="utf-8-sig") as fh:
            cfg["pdf"] = next(r["archivo_pdf"] for r in csv.DictReader(fh) if r["id_obra"] == a.id_obra)
    pdf = next((d / cfg["pdf"] for d in PDF_DIRS if (d / cfg["pdf"]).exists()), None)
    if not pdf:
        raise SystemExit(f"No está el PDF {cfg['pdf']} en data-fuentes/regionales/pdfs*")
    lector = {"bloque": entradas_bloque, "linea": entradas_linea}.get(cfg.get("modo"), entradas)
    lugares_fila = {}   # {taxón: [lugares]} en una obra con lugares (scripts/lugares_obras.py): una fila por lugar
    estados_fila = {}   # {taxón: (estados, nota)} cuando la obra da el estado de cada entrada
    if cfg.get("lector") == "estados_flora_llanos":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import estados_flora_llanos
        res = estados_flora_llanos.estados_por_taxon()
        # «Ternstroemia sp.» y semejantes (sin epíteto) no son taxones de la lista
        ents = [(nm, v[2], "") for nm, v in res.items() if len(nm.split()) >= 2]
        lugares = estados_flora_llanos.lugares_por_taxon(res)
        lugares_fila = {nm: v[0] for nm, v in lugares.items()}
        estados_fila = {nm: (v[0], "; ".join(x for x in (v[1], lugares[nm][1]) if x)) for nm, v in res.items()}
    elif cfg.get("partes"):
        # obra repartida en varios PDF (Flora de los Llanos): cada parte entera, con la página
        # impresa leída de su primera página
        ents = []
        for nombre in cfg["partes"]:
            f = next(d / nombre for d in PDF_DIRS if (d / nombre).exists())
            doc = pymupdf.open(f)
            impresa = next(int(s["text"]) for b in doc[0].get_text("dict")["blocks"] for l in b.get("lines", [])
                           for s in l["spans"] if cfg["fuente_pagina"] in s["font"] and s["text"].strip().isdigit())
            ents += lector({**cfg, "paginas": (1, len(doc)), "desfase": impresa - 1}, f)
    else:
        ents = lector(cfg, pdf)
    tax = normalizar(ents, abreviado=cfg.get("abreviado", False))
    if cfg.get("embebidas"):
        tax = separar_embebidas(tax, cfg["embebidas"])
    if cfg.get("estados_ve"):
        estados_fila = {n: estados_impresos(txt) for n, _, txt in tax}
    # «excluir»: cursivas que no son entradas (cabecera de página, título de una obra citada)
    tax = [x for x in tax if x[0] not in cfg.get("excluir", ())]
    especies = {" ".join([x for x in n.split() if x not in ("cf.", "aff.", "x")][:2]) for n, _, _ in tax}
    # «adicionales»: especies de la lista que la obra da fuera de la tabla legible (transcripción
    # curada en data-curacion/transcripciones/, con página y, si la obra la da, altitud en el área)
    adicionales = []
    if cfg.get("adicionales"):
        with (TRANS / cfg["adicionales"]).open(encoding="utf-8") as fh:
            adicionales = list(csv.DictReader(l for l in fh if not l.startswith("#")))
        n0 = len(especies)
        especies |= {" ".join(r["taxon_impreso"].split()[:2]) for r in adicionales}
        print(f"  adicionales ({cfg['adicionales']}): {len(adicionales)} filas, {len(especies) - n0} especies nuevas")
    print(f"{a.id_obra}: {len(tax)} taxones, {len(especies)} especies; la obra declara {cfg['especies']} "
          f"(p. {cfg['pagina_total']})")
    salida = a.salida or REG / "csv" / f"{a.id_obra}.csv"
    if a.comparar:
        with salida.open(encoding="utf-8-sig") as fh:
            antes = {" ".join(r["nombre_original"].split()[:2]) for r in csv.DictReader(fh)}
        print(f"Lista actual: {len(antes)} especies. Salen {len(antes - especies)}, entran {len(especies - antes)}")
        print("  salen:", sorted(antes - especies))
        print("  entran:", sorted(especies - antes))
        return
    if cfg["especies"] is not None and len(especies) != cfg["especies"] and not cfg.get("diferencia"):
        raise SystemExit(f"{len(especies)} especies leídas y la obra declara {cfg['especies']}: "
                         "revisar y explicar la diferencia en OBRAS[...]['diferencia']")
    with salida.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS_OUT + (["lugares"] if lugares_fila else []), lineterminator="\n")
        w.writeheader()
        for n, pag, txt in tax:
            amin, amax = altitud(txt, cfg.get("punto_y_coma", False)) if cfg.get("altitud") else ("", "")
            # «cultivada»: la entrada dice que el ejemplar estaba cultivado («Ll. Williams 11905.
            # Cultivada.», Rodríguez et al. 2008): se anota, no se descarta
            marca = ("; cultivada según la obra" if cfg.get("cultivada") and re.search(cfg["cultivada"], txt) else "")
            ests, nota = estados_fila.get(n, (None, ""))
            # «-»: la obra da el estado de cada entrada y esta no tiene ninguno (compilar_regionales.py
            # no le pone entonces los estados de la obra)
            est = "" if ests is None else (" ".join(ests) or "-")
            fila = {"nombre_original": n, "estados": est, "alt_min": amin, "alt_max": amax,
                    "notas": f"{cfg['cita']}, p. {pag}{marca}" + (f"; {nota}" if nota else "")}
            for lugar in lugares_fila.get(n) or [None]:
                w.writerow({**fila, **({"lugares": lugar or ""} if lugares_fila else {})})
        for r in adicionales:
            w.writerow({"nombre_original": r["taxon_impreso"], "estados": "", "alt_min": r["alt_min"],
                        "alt_max": r["alt_max"], "notas": f"{cfg['cita_adicionales']}, {r['parte']}, p. {r['pagina']}"})
    if cfg.get("altitud"):
        print(f"  con altitud en la entrada: {sum(1 for _, _, t in tax if altitud(t, cfg.get("punto_y_coma", False))[0] != '')} de {len(tax)}")
    print(f"Escrito {salida}")


if __name__ == "__main__":
    main()
