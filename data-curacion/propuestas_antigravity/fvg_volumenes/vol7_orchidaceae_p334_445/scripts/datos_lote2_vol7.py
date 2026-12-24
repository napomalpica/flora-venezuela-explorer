"""
datos_lote2_vol7.py
Transcripción curada y verificada de los 38 géneros de Orchidaceae en
Flora of the Venezuelan Guayana, Vol. 7 (2003), Lote 2: pp. 334-445
(50. Epidendrum [continuación desde p. 333] hasta 87. Maxillaria [completo en p. 445]).

Cada entrada en TAXA tiene:
  (pagina, taxon_impreso, autor_impreso, alt_min, alt_max, distribuciones, nota)
donde `distribuciones` es lista de (estado, lugar_impreso_o_vacio, nota_extra_opcional).
"""

# (gnum, genero, en_clave, numeradas_en_lote, total_impreso_libro, nota_diferencia)
GENEROS_CONTROL = [
    (50, "Epidendrum",     66, 64, 66, "Continúa del Lote 1 (2 completas en p. 333: E. agathosmicum, E. alsum). En Lote 2 hay 64 fichas (incl. E. althausenii pp. 333-334 y el híbrido E. ibaguense × E. secundum); se excluyen E. commelinispathum (p. 336, solo lado brasileño / expected) y E. sp. A (p. 345) -> 62 taxones en CSV Lote 2"),
    (51, "Epistephium",    7,  7,  7,  ""),
    (52, "Eriopsis",       3,  3,  3,  ""),
    (53, "Erycina",        2,  2,  2,  ""),
    (54, "Erythrodes",     2,  2,  2,  ""),
    (55, "Eulophia",       0,  1,  1,  "Sin clave (1 especie)"),
    (56, "Eurystyles",     0,  1,  1,  "Sin clave (1 especie)"),
    (57, "Galeandra",      10, 10, 10, ""),
    (58, "Galeottia",      2,  2,  2,  ""),
    (59, "Gomphichis",     2,  2,  2,  ""),
    (60, "Gongora",        2,  2,  2,  "Libro declara 3-5 en Venezuela, 2 tratadas y en clave del área (p. 371)"),
    (61, "Guanchezia",     0,  1,  1,  "Sin clave (1 especie, monotípico)"),
    (62, "Habenaria",      31, 31, 30, "Libro declara 30 en el área (p. 372), imprime 31 fichas (incluye 2 esperadas: H. amambayensis p. 376, H. ayangannensis p. 377; y 2 innominadas: H. sp. A p. 382, H. sp. B p. 383), todas excluidas -> 27 taxones en CSV"),
    (63, "Helonoma",       3,  3,  3,  ""),
    (64, "Hexisea",        2,  2,  2,  ""),
    (65, "Houlletia",      2,  2,  2,  ""),
    (66, "Huntleya",       0,  1,  1,  "Sin clave (1 especie)"),
    (67, "Hylaeorchis",    0,  1,  1,  "Sin clave (1 especie, monotípico)"),
    (68, "Ionopsis",       2,  2,  2,  ""),
    (69, "Isochilus",      0,  1,  1,  "Sin clave (1 especie)"),
    (70, "Jacquiniella",   3,  3,  3,  ""),
    (71, "Kegeliella",     0,  1,  1,  "Sin clave (1 especie)"),
    (72, "Koellensteinia", 6,  6,  6,  ""),
    (73, "Leochilus",      0,  1,  1,  "Sin clave (1 especie)"),
    (74, "Lepanthes",      10, 10, 10, "Libro menciona material adicional no identificado en herbarios (p. 403), excluido"),
    (75, "Lepanthopsis",   4,  4,  4,  ""),
    (76, "Leucohyle",      0,  1,  1,  "Sin clave (1 especie)"),
    (77, "Ligeophila",     3,  3,  3,  ""),
    (78, "Liparis",        3,  3,  3,  "L. nervosa dividida en subsp. nervosa (incluida) y subsp. A (p. 413, excluida por innominada)"),
    (79, "Lockhartia",     3,  3,  3,  ""),
    (80, "Lueddemannia",   0,  1,  1,  "Sin clave (1 especie)"),
    (81, "Lycaste",        2,  2,  2,  ""),
    (82, "Lyroglossa",     0,  1,  1,  "Sin clave (1 especie)"),
    (83, "Macradenia",     3,  3,  3,  ""),
    (84, "Macroclinium",   2,  2,  2,  ""),
    (85, "Malaxis",        0,  1,  1,  "Sin clave (1 especie)"),
    (86, "Masdevallia",    6,  6,  6,  ""),
    (87, "Maxillaria",     60, 60, 60, "Género completo en p. 445 (59 especies + 1 híbrido M. ×dunstervillei = 60); M. scorpioidea (p. 443, planta cultivada, estado incierto 'probably Bolívar') excluida a dudas.csv -> 59 taxones en CSV"),
]

TAXA = [
    # 50. Epidendrum (continuación del Lote 1: pp. 333-345; 62 taxones válidos en Lote 2)
    # Excluidas: E. commelinispathum (p. 336, solo lado brasileño / expected), E. sp. A (p. 345)
    (334, "Epidendrum althausenii", "A.D. Hawkes", 50, 200, [
        ("DA", "Río Acure", ""),
        ("AM", "between La Esmeralda and Ocamo", ""),
    ], "tratamiento inicia en p. 333 (Lote 1) y distribución en p. 334"),
    (334, "Epidendrum amazonicoriifolium", "Hágsater", 400, 2000, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Cerro Guaiquinima", ""),
        ("BO", "Cerro Uaipán", ""),
        ("BO", "Gran Sabana", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Serranía Marutaní", ""),
        ("BO", "Sierra Pakaraima", ""),
        ("BO", "Sororopán-tepui", ""),
        ("AM", "Cerro Duida", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Sierra Parima", ""),
    ], "impreso 400-1700(-2000) m"),
    (334, "Epidendrum anceps", "Jacq.", 100, 600, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "lower Río Caura", ""),
    ], ""),
    (334, "Epidendrum apuahuense", "Mansf.", 100, 200, [
        ("AM", "Laja Budare on Río Temi", ""),
        ("AM", "Río Autana", ""),
        ("AM", "San Felipe", ""),
        ("AM", "Yavita to Maroa road", ""),
    ], ""),
    (334, "Epidendrum attenuatum", "Lindl.", 1900, 2300, [
        ("BO", "Macizo del Chimantá", ""),
    ], ""),
    (334, "Epidendrum calanthum", "Rchb. f. & Warsz.", 400, 1600, [
        ("BO", "Gran Sabana", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], ""),
    (335, "Epidendrum carpophorum", "Barb. Rodr.", 700, 1500, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Amaruay-tepui", ""),
        ("BO", "Cerro Guaiquinima", ""),
        ("BO", "Gran Sabana", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("AM", "Cerro Aracamuni", ""),
    ], ""),
    (335, "Epidendrum caurense", "Carnevali & G.A. Romero", 300, 300, [
        ("BO", "Las Pavas falls at Río Caura", ""),
    ], "impreso ca. 300 m"),
    (335, "Epidendrum chimantense", "Hágsater & Carnevali", 400, 2300, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Urimán", ""),
    ], "impreso (400-)1500-2300 m"),
    (335, "Epidendrum churunense", "Garay & Dunst.", 400, 500, [
        ("BO", "Río Chicanán", ""),
        ("BO", "Río Churún near Guarimba", ""),
    ], ""),
    (335, "Epidendrum ciliare var. squamatum", "Schnee", 50, 400, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "La Paragua", ""),
    ], "única variedad en el área de la flora"),
    (336, "Epidendrum compressum", "Griseb.", 50, 600, [
        ("DA", "Río Amacuro", ""),
        ("BO", "Río Churún near Guarimba", ""),
        ("BO", "Río Toro", ""),
        ("BO", "base of Roraima-tepui", ""),
        ("BO", "Serranía de Imataca", ""),
        ("AM", "Río Padamo", ""),
        ("AM", "Río Siapa", ""),
        ("AM", "Río Sipapo", ""),
        ("AM", "San Fernando de Atabapo", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),
    (336, "Epidendrum congestoides", "Ames & C. Schweinf.", 0, 50, [
        ("DA", "Caño Grande", ""),
        ("DA", "Caño Simoina west of Isla Cocuina", ""),
    ], "impreso near sea level to 50 m"),
    (336, "Epidendrum coronatum", "Ruiz & Pav.", 100, 300, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Río Caura", ""),
        ("AM", "upper Río Ventuari", ""),
    ], ""),
    (336, "Epidendrum cristatum", "Ruiz & Pav.", 200, 600, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Río Paragua", ""),
        ("BO", "Río Paramichi", ""),
    ], ""),
    (337, "Epidendrum densiflorum", "Hook.", 500, 1100, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Santa Elena de Uairén", ""),
    ], ""),
    (337, "Epidendrum dichaeoides", "Carnevali & G.A. Romero", 100, 600, [
        ("AM", "Brazo Casiquiare", ""),
        ("AM", "Caño Yagua", ""),
        ("AM", "Río Ararí", ""),
        ("AM", "Río Negro", ""),
        ("AM", "near San Carlos de Río Negro", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], "impreso 100-200(-600) m"),
    (337, "Epidendrum durum", "Lindl.", 800, 1900, [
        ("BO", "", "impreso Bolívar and Amazonas (locally common in the Gran Sabana area and tepui slopes)"),
        ("AM", "", "impreso Bolívar and Amazonas (lower and intermediate slopes of the tepuis)"),
    ], "impreso 800-1400(-1900) m"),
    (337, "Epidendrum flexuosum", "G. Mey.", 0, 500, [
        ("DA", "Río Amacuro", ""),
        ("DA", "Río Cuyubini", ""),
        ("BO", "Río Acanán", ""),
        ("BO", "Río Carapo", ""),
        ("BO", "Río Cuyuní", ""),
        ("BO", "Río Venamo", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Cuao", ""),
        ("AM", "Río Siapa", ""),
        ("AM", "Río Ventuari", ""),
        ("AM", "San Carlos de Río Negro", ""),
    ], "impreso near sea level to 200(-500) m"),
    (337, "Epidendrum hombersleyi", "Summerh.", 50, 200, [
        ("AM", "Pimichín", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "San Carlos de Río Negro", ""),
    ], ""),
    (338, "Epidendrum ibaguense", "H.B.K.", 50, 1500, [
        ("BO", "", "impreso Bolívar (widespread, particularly in the Gran Sabana area)"),
        ("AM", "Cerro Aratitiyope", ""),
        ("AM", "near Puerto Ayacucho", ""),
        ("AM", "Río Negro", ""),
        ("AM", "upper Río Orinoco", ""),
    ], ""),
    (338, "Epidendrum ibaguense × Epidendrum secundum", "", 1200, 1500, [
        ("BO", "near El Soldado Pionero", ""),
        ("BO", "Río Tarotá", ""),
        ("BO", "Gran Sabana", "impreso elsewhere in the Gran Sabana"),
    ], "híbrido natural; impreso Epidendrum ibaguense H.B.K. × Epidendrum secundum Jacq."),
    (338, "Epidendrum imthurnii", "Ridl. ex Thurn", 1400, 2900, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Cerro Guanacoco", ""),
        ("BO", "Ilú-tepui", ""),
        ("BO", "Kamarkawarai-tepui", ""),
        ("BO", "Kukenán-tepui", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Murisipán-tepui", ""),
        ("BO", "Ptari-tepui", ""),
        ("BO", "Roraima-tepui", ""),
        ("AM", "Cerro Duida", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Serranía de la Neblina", ""),
    ], "impreso (1400-)1800-2900 m"),
    (338, "Epidendrum klotzscheanum", "Rchb. f.", 2000, 2500, [
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Cerro Yaví", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),
    (339, "Epidendrum leucochilum", "Klotzsch", 400, 700, [
        ("BO", "Río Carrao", ""),
    ], "conocida en el área de un único ejemplar cultivado en México presuntamente de Río Carrao; presencia dudosa según el libro"),
    (339, "Epidendrum longicolle", "Lindl.", 50, 1000, [
        ("DA", "Río Amacuro", ""),
        ("BO", "Río Caroní basin", ""),
        ("BO", "Río Caura basin", ""),
        ("BO", "Serranía de Imataca", ""),
        ("AM", "Río Casiquiare basin", ""),
        ("AM", "Río Negro basin", ""),
        ("AM", "Sierra Parima", ""),
        ("AM", "Yavita-Maroa road", ""),
    ], ""),
    (339, "Epidendrum macrocarpum", "Rich.", 100, 1000, [
        ("BO", "Río Caroní", ""),
        ("BO", "Río Caura", ""),
        ("BO", "Río Cuyuní", ""),
        ("AM", "", "impreso Amazonas (widespread)"),
    ], "impreso 100-700(-1000) m"),
    (339, "Epidendrum magnicallosum", "C. Schweinf.", 50, 200, [
        ("AM", "near San Carlos de Río Negro", ""),
        ("AM", "road between Yavita and Maroa", ""),
    ], ""),
    (339, "Epidendrum micronocturnum", "Carnevali & G.A. Romero", 300, 900, [
        ("BO", "El Paují", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Río Aonda on Auyán-tepui", ""),
    ], ""),
    (339, "Epidendrum microphyllum", "Lindl.", None, None, [
        ("DA", "Sacupana", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Roraima-tepui", ""),
        ("AM", "Río Ventuari", ""),
        ("AM", "Yavita-Maroa road", ""),
    ], "sin altitud impresa"),
    (340, "Epidendrum miserrimum", "Rchb. f.", 900, 1400, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Río Cuyuní basin", ""),
        ("AM", "Cerro Avispa", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Sierra Parima", ""),
    ], ""),
    (340, "Epidendrum montigenum", "Ridl. ex Thurn", 2400, 2800, [
        ("BO", "Ilú-tepui", ""),
        ("BO", "Kukenán-tepui", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Roraima-tepui", ""),
    ], ""),
    (340, "Epidendrum myrmecophorum", "Barb. Rodr.", 100, 900, [
        ("BO", "Río Caura", ""),
        ("BO", "San Ignacio de Yuruaní", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Cuntinamo", ""),
        ("AM", "near San Carlos de Río Negro", ""),
    ], ""),
    (340, "Epidendrum nocturnum", "Jacq.", 0, 1000, [
        ("DA", "", "impreso widespread in lowlands of Delta Amacuro, Bolívar, and Amazonas"),
        ("BO", "", "impreso widespread in lowlands of Delta Amacuro, Bolívar, and Amazonas"),
        ("AM", "", "impreso widespread in lowlands of Delta Amacuro, Bolívar, and Amazonas"),
    ], "impreso near sea level to 1000 m"),
    (340, "Epidendrum norae", "Carnevali & G.A. Romero", 50, 200, [
        ("BO", "Cabruta in Río Parguaza area", ""),
        ("AM", "Caño Majagua tributary of Río Parucito", ""),
        ("AM", "Río Yureba", ""),
        ("AM", "Río Yutajé", ""),
    ], ""),
    (341, "Epidendrum nuriense", "Carnevali & Hágsater", 500, 700, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], ""),
    (341, "Epidendrum orchidiflorum", "Salzm.", 50, 1400, [
        ("BO", "", "impreso Bolívar (widespread)"),
        ("AM", "", "impreso Amazonas (widespread)"),
    ], ""),
    (341, "Epidendrum pachyphyton", "Garay", 1400, 1800, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Jaua-Sarisariñama massif", ""),
        ("BO", "Kamarkawarai-tepui", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Cerro Sipapo", ""),
    ], ""),
    (341, "Epidendrum prostratum", "(Lindl.) Cogn.", 100, 300, [
        ("BO", "between El Dorado and Kilómetro 88", ""),
    ], ""),
    (341, "Epidendrum pseudoramosum", "Schltr.", 600, 2500, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Cerro Venamo", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Ptari-tepui", ""),
    ], "impreso (600-)1000-1800(-2500) m"),
    (341, "Epidendrum purpurascens", "H. Focke", None, None, [
        ("BO", "El Pao", ""),
        ("BO", "Serranía de Imataca", ""),
        ("AM", "Puerto Ayacucho", ""),
        ("AM", "Río Manapiare basin", ""),
        ("AM", "Río Parucito basin", ""),
    ], "sin altitud impresa"),
    (341, "Epidendrum ramosum", "Jacq.", 200, 2500, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Auyán-tepui", ""),
        ("BO", "Cerro Venamo area", ""),
        ("BO", "Jaua-Sarisariñama massif", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Roraima-tepui", ""),
        ("BO", "Serranía de Imataca", ""),
        ("AM", "Río Siapa", ""),
        ("AM", "Sierra Parima", ""),
    ], "impreso (200-)600-1600(-2500) m"),
    (342, "Epidendrum repens", "Cogn.", 1300, 2800, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Ptari-tepui", ""),
        ("BO", "Roraima-tepui", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),
    (342, "Epidendrum rigidum", "Jacq.", 50, 1500, [
        ("DA", "Río Amacuro", ""),
        ("BO", "", "impreso Bolívar (throughout)"),
        ("AM", "Caño Manapiare", ""),
        ("AM", "San Juan de Ucata south of Río Guayapo", ""),
        ("AM", "Sierra Parima", ""),
    ], "impreso 50-1000(-1500) m"),
    (342, "Epidendrum saxatile", "Lindl.", 900, 2000, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Roraima-tepui", ""),
        ("BO", "Sororopán-tepui", ""),
        ("AM", "Cerro Parú", ""),
        ("AM", "Cerro Sipapo", ""),
    ], ""),
    (342, "Epidendrum schlimii", "Rchb. f.", 1000, 1400, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], ""),
    (342, "Epidendrum sculptum", "Rchb. f.", 300, 400, [
        ("DA", "east of Río Grande", ""),
    ], ""),
    (342, "Epidendrum secundum", "Jacq.", 700, 2600, [
        ("BO", "", "impreso Bolívar (widespread)"),
        ("AM", "", "impreso Amazonas (widespread)"),
    ], ""),
    (343, "Epidendrum sertorum", "Garay & Dunst.", 100, 200, [
        ("AM", "Río Orinoco at Munduapo", ""),
    ], ""),
    (343, "Epidendrum smaragdinum", "Lindl.", 100, 400, [
        ("BO", "Cerro Jaua", ""),
        ("AM", "Brazo Casiquiare", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "near San Carlos de Río Negro", ""),
    ], ""),
    (343, "Epidendrum splendens", "Schltr.", 500, 1500, [
        ("BO", "Auyán-tepui", ""),
    ], ""),
    (343, "Epidendrum stalkyi", "Carnevali & G.A. Romero", 1700, 1800, [
        ("BO", "Cerro Jaua", ""),
    ], ""),
    (343, "Epidendrum stamfordianum", "Bateman", 100, 200, [
        ("BO", "Río Parguaza", ""),
        ("BO", "near Tumeremo", ""),
        ("AM", "near Puerto Ayacucho", ""),
        ("AM", "Río Sipapo", ""),
    ], ""),
    (344, "Epidendrum strobiliferum", "Rchb. f.", 0, 1400, [
        ("DA", "", "impreso widespread in Delta Amacuro, Bolívar, and Amazonas"),
        ("BO", "", "impreso widespread in Delta Amacuro, Bolívar, and Amazonas"),
        ("AM", "", "impreso widespread in Delta Amacuro, Bolívar, and Amazonas"),
    ], "impreso near sea level to 1400 m"),
    (344, "Epidendrum strobiloides", "Garay & Dunst.", 100, 1000, [
        ("BO", "", "impreso Bolívar (northeasternmost part)"),
    ], ""),
    (344, "Epidendrum tumuc-humaciense", "(Veyret) Carnevali & G.A. Romero", 700, 2300, [
        ("BO", "", "impreso Bolívar (widespread)"),
        ("AM", "", "impreso Amazonas (widespread)"),
    ], ""),
    (344, "Epidendrum ulei", "Schltr.", 1000, 2700, [
        ("BO", "", "impreso Bolívar (widespread)"),
        ("AM", "", "impreso Amazonas (widespread)"),
    ], "impreso (1000-)1500-2700 m"),
    (344, "Epidendrum unguiculatum", "(C. Schweinf.) Garay & Dunst.", 100, 300, [
        ("AM", "Río Orinoco at Raudal Monserrat", ""),
    ], ""),
    (345, "Epidendrum urbanianum", "Cogn.", 2000, 2200, [
        ("BO", "Macizo del Chimantá", ""),
        ("AM", "Cerro Yaví", ""),
    ], ""),
    (345, "Epidendrum urichianum", "Carnevali, Foldats & I. Ramírez", 1400, 2000, [
        ("BO", "Cerro Venamo", ""),
        ("BO", "Ptari-tepui", ""),
        ("AM", "Cerro Yutajé", ""),
    ], ""),
    (345, "Epidendrum vincentinum", "Lindl.", 600, 1300, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Cerro Duida", ""),
    ], ""),
    (345, "Epidendrum violascens", "Ridl. ex Thurn", 1500, 2600, [
        ("BO", "", "impreso Bolívar (widespread on tepui tops)"),
        ("AM", "Cerro Sipapo", ""),
        ("AM", "Cerro Yutajé", ""),
    ], ""),

    # 51. Epistephium (pp. 354-355; 7 spp)
    (354, "Epistephium duckei", "Huber", 400, 1500, [
        ("BO", "", "impreso Bolívar (widespread but more common in Río Caroní basin)"),
        ("AM", "Sierra Parima", ""),
    ], "impreso (400-)700-1500 m"),
    (354, "Epistephium elatum", "H.B.K.", 1100, 1300, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Río Uarama", ""),
    ], "nota: material del área asignado a E. elatum con reserva"),
    (354, "Epistephium ellipticum", "L.O. Williams & Summerh.", 100, 1700, [
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Uonquén", ""),
        ("AM", "30 km north of Puerto Ayacucho", ""),
        ("AM", "Rincones de Chacorro", ""),
        ("AM", "near Yavita", ""),
    ], "impreso 100-1100(-1700) m"),
    (354, "Epistephium hernandii", "Garay", 800, 1700, [
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Cerro Aratitiyope", ""),
        ("AM", "Cerro Autana", ""),
        ("AM", "Cerro Duida", ""),
        ("AM", "Cerro Huachamacari", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Cerro Sipapo", ""),
    ], ""),
    (354, "Epistephium parviflorum", "Lindl.", 100, 1400, [
        ("BO", "Cerro Guaiquinima", ""),
        ("BO", "Cerro Pitón", ""),
        ("BO", "Río Chibau in Río Chicanán basin", ""),
        ("BO", "Serranía Caráruban near Guarimba", ""),
        ("BO", "Serranía Marutaní", ""),
        ("AM", "", "impreso Amazonas (widespread but more abundant in the southern half)"),
    ], "impreso 100-800(-1400) m"),
    (355, "Epistephium sclerophyllum", "Lindl.", 100, 900, [
        ("AM", "Brazo Casiquiare", ""),
        ("AM", "Cerro Yapacana", ""),
        ("AM", "Río Pasimoni", ""),
        ("AM", "Río Yatúa", ""),
    ], "impreso 100-200(-900) m"),
    (355, "Epistephium subrepens", "Hoehne", 100, 1500, [
        ("BO", "", "impreso Bolívar (widespread)"),
        ("AM", "", "impreso Amazonas (widespread)"),
    ], ""),

    # 52. Eriopsis (p. 358; 3 spp)
    (358, "Eriopsis biloba", "Lindl.", 100, 2300, [
        ("BO", "Gran Sabana", ""),
        ("AM", "base of Cerro Autana", ""),
        ("AM", "base of Cerro Sipapo", ""),
        ("AM", "near Maroa", ""),
    ], ""),
    (358, "Eriopsis rutidobulbon", "Hook.", 1000, 1200, [
        ("BO", "La Escalera", ""),
    ], ""),
    (358, "Eriopsis sceptrum", "Rchb. f.", 100, 1800, [
        ("BO", "Río Acanán", ""),
        ("BO", "Río Icabarú", ""),
        ("AM", "Río Atacavi", ""),
        ("AM", "Río Autana", ""),
        ("AM", "Río Sipapo", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], "impreso 100-600(-1800) m"),

    # 53. Erycina (p. 360; 2 spp)
    (360, "Erycina glossomystax", "(Rchb. f.) N.H. Williams & M.W. Chase", 50, 500, [
        ("BO", "Río Caroní basin", ""),
        ("BO", "Río Caura basin", ""),
        ("AM", "Río Cataniapo basin", ""),
        ("AM", "Río Gavilán basin", ""),
    ], ""),
    (360, "Erycina pusilla", "(L.) N.H. Williams & M.W. Chase", 0, 700, [
        ("DA", "Caño Atoiba", ""),
        ("DA", "Río Amacuro", ""),
        ("BO", "Río Cuyuní basin", ""),
        ("BO", "Río Paragua basin", ""),
        ("AM", "Brazo Casiquiare", ""),
        ("AM", "Río Yatúa", ""),
    ], "impreso near sea level to 700 m"),

    # 54. Erythrodes (p. 361; 2 spp)
    (361, "Erythrodes arietina", "(Rchb. f. & Warm.) Ames", 400, 1500, [
        ("BO", "upper Río Caroní basin", ""),
        ("AM", "Cerro Huachamacari", ""),
    ], ""),
    (361, "Erythrodes paleacea", "(Schltr.) Ames", 600, 1600, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),

    # 55. Eulophia (p. 362; 1 sp)
    (362, "Eulophia alta", "(L.) Fawc. & Rendle", 50, 1500, [
        ("DA", "Caño Araguao", ""),
        ("DA", "Río Cuyubini", ""),
        ("BO", "Gran Sabana", ""),
        ("AM", "around Puerto Ayacucho", ""),
    ], ""),

    # 56. Eurystyles (p. 363; 1 sp)
    (363, "Eurystyles cotyledon", "Wawra", 1200, 1200, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], "impreso ca. 1200 m"),

    # 57. Galeandra (pp. 365-367; 10 spp)
    (365, "Galeandra badia", "Garay & G.A. Romero", 100, 200, [
        ("BO", "tributary of Río Carrao", ""),
    ], ""),
    (365, "Galeandra beyrichii", "Rchb. f.", 1100, 1300, [
        ("BO", "tributary of Río Kukenán", ""),
        ("BO", "base of Roraima-tepui", ""),
    ], ""),
    (365, "Galeandra carnevaliana", "G.A. Romero & Warford", 200, 200, [
        ("BO", "road between Ciudad Bolívar and Ciudad Piar", ""),
    ], "impreso ca. 200 m"),
    (365, "Galeandra devoniana", "R.H. Schomb. ex Lindl.", 50, 200, [
        ("AM", "Brazo Casiquiare", ""),
        ("AM", "Río Negro", ""),
        ("AM", "Río Sipapo", ""),
    ], ""),
    (365, "Galeandra duidensis", "Garay & G.A. Romero", 1200, 1200, [
        ("AM", "Cerro Duida", ""),
    ], "impreso ca. 1200 m"),
    (365, "Galeandra macroplectra", "G.A. Romero & Warford", 50, 200, [
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Ventuari", ""),
    ], ""),
    (365, "Galeandra magnicolumna", "G.A. Romero & Warford", 100, 200, [
        ("AM", "Río Pavones", ""),
    ], ""),
    (365, "Galeandra minax", "Rchb. f.", 50, 200, [
        ("AM", "Cerro Moriche", ""),
        ("AM", "Río Cataniapo", ""),
    ], ""),
    (367, "Galeandra stangeana", "Rchb. f.", 50, 200, [
        ("AM", "San Fernando de Atabapo", ""),
    ], ""),
    (367, "Galeandra stylomisantha", "(Vell.) Hoehne", 1200, 1400, [
        ("BO", "Kamarata", ""),
        ("BO", "Roraima-tepui", ""),
        ("BO", "Santa Elena de Uairén", ""),
        ("AM", "Sierra Parima", ""),
    ], ""),

    # 58. Galeottia (pp. 368-369; 2 spp)
    (368, "Galeottia burkei", "(Rchb. f.) Dressler & Christenson", 1000, 2200, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Cerro El Sol", ""),
        ("BO", "Cerro Guaiquinima", ""),
        ("BO", "Cerro Guanay", ""),
        ("BO", "Jaua-Sarisariñama massif", ""),
        ("BO", "Macizo del Chimantá [Acopán-tepui]", ""),
        ("BO", "Ptari-tepui", ""),
        ("BO", "base of Roraima-tepui", ""),
        ("BO", "Sierra Pakaraima", ""),
        ("BO", "Uaipán-tepui", ""),
        ("AM", "Cerro Duida", ""),
        ("AM", "Cerro Sipapo", ""),
        ("AM", "Cerro Yapacana", ""),
        ("AM", "Río Atabapo basin", ""),
        ("AM", "Río Iguapo", ""),
        ("AM", "Río Matacuni", ""),
        ("AM", "Sierra Parima", ""),
    ], ""),
    (368, "Galeottia jorisiana", "(Rolfe) Schltr.", 1000, 2000, [
        ("BO", "Cerro Guaiquinima", ""),
        ("BO", "Macizo del Chimantá [Amurí-tepui]", ""),
        ("BO", "Serranía Marutaní", ""),
        ("BO", "Uaipán-tepui", ""),
        ("BO", "Uei-tepui", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),

    # 59. Gomphichis (p. 369; 2 spp)
    (369, "Gomphichis adnata", "(Ridl. ex Thurn) Schltr.", 1800, 1800, [
        ("BO", "Roraima-tepui", ""),
    ], "impreso ca. 1800 m"),
    (369, "Gomphichis costaricensis", "(Schltr.) Ames, Hubb. & C. Schweinf.", 1500, 2100, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Roraima-tepui", ""),
        ("BO", "Sororopán-tepui", ""),
    ], ""),

    # 60. Gongora (p. 371; 2 spp)
    (371, "Gongora atropurpurea", "Hook.", 50, 2000, [
        ("DA", "", "impreso Delta Amacuro (locality not given)"),
        ("BO", "Río Antavari", ""),
        ("AM", "San Carlos", ""),
    ], ""),
    (371, "Gongora pleiochroma", "Rchb. f.", 100, 200, [
        ("DA", "Río Acure", ""),
        ("BO", "Río Cachimi", ""),
        ("BO", "Río Erebato", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Cuao", ""),
        ("AM", "Río Siapa", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], "nota: determinación tentativa por grupo taxonómico difícil"),

    # 61. Guanchezia (p. 372; 1 sp)
    (372, "Guanchezia maguirei", "(C. Schweinf.) G.A. Romero & Carnevali", 1200, 1600, [
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Cerro Autana", ""),
        ("AM", "Cerro Duida", ""),
        ("AM", "Cerro Parú", ""),
        ("AM", "Cerro Sipapo", ""),
        ("AM", "Cerro Yapacana", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),

    # 62. Habenaria (pp. 376-383; 27 taxones válidos en VE)
    # Excluidas: H. amambayensis (expected, p. 376), H. ayangannensis (expected, p. 377), H. sp. A (p. 382), H. sp. B (p. 383)
    (376, "Habenaria armata", "Rchb. f.", 100, 1700, [
        ("BO", "near El Paují", ""),
        ("BO", "Gran Sabana", ""),
        ("AM", "Coromoto", ""),
        ("AM", "near Puerto Ayacucho", ""),
    ], "impreso (100-)800-1700 m"),
    (377, "Habenaria caldensis", "Kraenzl.", 1200, 2300, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Ptari-tepui", ""),
        ("BO", "Sororopán-tepui", ""),
    ], ""),
    (377, "Habenaria distans", "Griseb.", 1200, 1900, [
        ("BO", "headwaters of Río Erebato", ""),
    ], ""),
    (377, "Habenaria dusenii", "Schltr.", 50, 600, [
        ("BO", "Cerro Guacamaya", ""),
        ("AM", "Puerto Ayacucho", ""),
        ("AM", "Río Siapa", ""),
        ("AM", "near Santa Bárbara del Orinoco", ""),
    ], ""),
    (378, "Habenaria ernestii", "Schltr.", 100, 2100, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Gran Sabana", ""),
        ("BO", "Roraima-tepui", ""),
        ("AM", "near Santa Bárbara del Orinoco", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], "impreso (100-)800-2100 m; errata del libro: cita Sierra Parima dentro de Bolívar (omitida en BO, ver dudas.csv)"),
    (378, "Habenaria floribunda", "Lindl.", 100, 1900, [
        ("BO", "Canaima", ""),
        ("BO", "La Escalera", ""),
        ("BO", "Macizo del Chimantá [Apacará-tepui]", ""),
        ("BO", "Río Venamo", ""),
    ], ""),
    (378, "Habenaria heptadactyla", "Rchb. f.", 50, 1500, [
        ("BO", "Gran Sabana", ""),
        ("AM", "near Puerto Ayacucho", ""),
    ], ""),
    (378, "Habenaria huberi", "Carnevali & Morillo", 100, 300, [
        ("AM", "Río Culebra", ""),
        ("AM", "Río Parú", ""),
    ], ""),
    (379, "Habenaria lehmanniana", "Kraenzl.", 1200, 2200, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "La Escalera-Cerro Venamo general zone", ""),
        ("BO", "Ptari-tepui", ""),
    ], ""),
    (379, "Habenaria leprieuri", "Rchb. f.", 50, 1100, [
        ("BO", "Gran Sabana", ""),
        ("AM", "La Esmeralda", ""),
        ("AM", "near Puerto Ayacucho", ""),
        ("AM", "Santa Bárbara del Orinoco", ""),
    ], ""),
    (379, "Habenaria longicauda", "Hook.", 50, 1200, [
        ("DA", "Caño Acoimo near Río Orocoima", ""),
        ("BO", "near Caicara del Orinoco", ""),
        ("BO", "near Ciudad Piar", ""),
        ("BO", "Serranía de los Pijiguaos", ""),
        ("AM", "near Puerto Ayacucho", ""),
        ("AM", "Sierra Parima", ""),
    ], ""),
    (379, "Habenaria mesodactyla", "Griseb.", 1000, 1300, [
        ("BO", "El Dorado to Cerro Venamo", ""),
        ("BO", "Gran Sabana", ""),
    ], ""),
    (380, "Habenaria monorrhiza", "(Sw.) Rchb. f.", 1200, 2200, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Cerro Venamo", ""),
    ], ""),
    (380, "Habenaria nilssonii", "Foldats", 1200, 2200, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Luepa to Cerro Venamo", ""),
    ], ""),
    (380, "Habenaria obtusa", "Lindl.", 100, 2500, [
        ("BO", "Canaima", ""),
        ("BO", "La Escalera", ""),
        ("BO", "Sabana de Arecuna", ""),
        ("BO", "near Santa Elena de Uairén", ""),
    ], ""),
    (380, "Habenaria parviflora", "Lindl.", 1100, 2800, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Río Tírica", ""),
        ("BO", "Roraima-tepui", ""),
        ("BO", "Sororopán-tepui", ""),
        ("BO", "Uei-tepui", ""),
    ], ""),
    (381, "Habenaria pratensis var. parviflora", "Cogn.", None, None, [
        ("BO", "", "impreso Bolívar (cited by J. Renz 1992)"),
    ], "única variedad en Venezuela; sin altitud impresa; autores no vieron material auténtico de Venezuela"),
    (381, "Habenaria pygmaea", "C. Schweinf. & R.E. Schult.", 100, 200, [
        ("AM", "Río Guayapo", ""),
    ], ""),
    (381, "Habenaria quadrata", "Lindl.", 100, 100, [
        ("BO", "near Caicara", ""),
        ("AM", "Raudal de Atures", ""),
    ], "impreso ca. 100 m"),
    (381, "Habenaria quinqueseta", "(Michx.) Sw.", 100, 100, [
        ("BO", "Río Caroní", ""),
    ], "impreso ca. 100 m; autores no vieron material auténtico del área"),
    (381, "Habenaria repens", "Nutt.", 100, 100, [
        ("DA", "Sacupana", ""),
        ("BO", "Río Caroní", ""),
        ("BO", "near Tumeremo", ""),
    ], "impreso ca. 100 m"),
    (382, "Habenaria roraimensis", "Rolfe", 800, 2800, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Kukenán-tepui", ""),
        ("BO", "La Escalera", ""),
        ("BO", "Roraima-tepui", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], "impreso (800-)1500-2800 m"),
    (382, "Habenaria schomburgkii", "Lindl.", 1100, 1500, [
        ("BO", "La Escalera", ""),
        ("BO", "near Santa Teresita de Kavanayén", ""),
    ], ""),
    (382, "Habenaria setacea var. setacea", "", 1200, 1200, [
        ("BO", "Kukenán-tepui", ""),
    ], "única variedad en el área de la flora"),
    (382, "Habenaria sprucei", "Cogn.", 1300, 1300, [
        ("BO", "Río Kukenán basin", ""),
    ], "impreso ca. 1300 m"),
    (382, "Habenaria trifida", "H.B.K.", 1200, 1300, [
        ("BO", "near Santa Elena de Uairén", ""),
        ("AM", "Cerro Autana", ""),
        ("AM", "lower Río Ventuari", ""),
    ], ""),

    # 63. Helonoma (pp. 385-386; 3 spp)
    (385, "Helonoma americana", "(C. Schweinf. & Garay) Garay", 500, 2000, [
        ("BO", "Amaruay-tepui", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Cerro Autana", ""),
    ], ""),
    (386, "Helonoma bifida", "(Ridl. ex Thurn) Garay", 1600, 2500, [
        ("BO", "Aprada-tepui", ""),
        ("BO", "Kamarkawarai-tepui", ""),
        ("BO", "Kukenán-tepui", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Ptari-tepui", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),
    (386, "Helonoma chiropterae", "(Szlach.) Carnevali & G.A. Romero", 2500, 2500, [
        ("AM", "Cerro Marahuaka", ""),
    ], "impreso ca. 2500 m"),

    # 64. Hexisea (pp. 387-388; 2 spp)
    (387, "Hexisea bidentata", "Lindl.", 100, 1900, [
        ("BO", "", "impreso widespread in Bolívar and Amazonas"),
        ("AM", "", "impreso widespread in Bolívar and Amazonas"),
    ], "impreso 100-1500(-1900) m"),
    (387, "Hexisea imbricata", "(Lindl.) Rchb. f.", 200, 1300, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Cerro Tonoro", ""),
        ("BO", "upper Río Caura basin", "impreso upper Río Caura basin near Santa Elena de Uairén"),
        ("BO", "near Santa Elena de Uairén", "impreso upper Río Caura basin near Santa Elena de Uairén"),
        ("BO", "Serranía Marutaní", ""),
        ("AM", "Cerro Autana", ""),
        ("AM", "Cerro Duida", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Cerro Yapacana", ""),
    ], ""),

    # 65. Houlletia (p. 390; 2 spp)
    (390, "Houlletia odoratissima", "Linden ex Lindl.", 1000, 2000, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Cerro Jaua", ""),
        ("BO", "Ilú-tepui", ""),
        ("BO", "La Escalera", ""),
        ("AM", "Cerro Duida", ""),
        ("AM", "Cerro Sipapo", ""),
    ], "impreso (1000-)1500-2000 m"),
    (390, "Houlletia roraimensis", "Rolfe", 1900, 2300, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Macizo del Chimantá [Abacapá-tepui]", ""),
        ("BO", "Macizo del Chimantá [Toronó-tepui]", ""),
        ("BO", "Ptari-tepui", ""),
        ("BO", "Roraima-tepui", ""),
        ("AM", "Cerro Sipapo", ""),
    ], ""),

    # 66. Huntleya (p. 390; 1 sp)
    (390, "Huntleya meleagris", "Lindl.", 600, 900, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Icabarú", ""),
    ], ""),

    # 67. Hylaeorchis (pp. 392-393; 1 sp)
    (392, "Hylaeorchis petiolaris", "(Schltr.) Carnevali & G.A. Romero", 50, 1200, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Gran Sabana", ""),
        ("BO", "Río Carrao", ""),
        ("AM", "", "impreso Amazonas (common and widespread)"),
    ], "impreso 50-800(-1200) m"),

    # 68. Ionopsis (pp. 394-395; 2 spp)
    (394, "Ionopsis satyrioides", "(Sw.) Rchb. f.", 100, 1000, [
        ("DA", "Serranía de Imataca", ""),
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "upper Río Caroní basin", ""),
    ], ""),
    (395, "Ionopsis utricularioides", "(Sw.) Lindl.", 100, 1000, [
        ("DA", "Río Amacuro", ""),
        ("DA", "Serranía de Imataca", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "upper Río Caroní basin", ""),
        ("BO", "Río Caura basin", ""),
        ("BO", "Río Parguaza basin", ""),
        ("AM", "Río Cataniapo basin", ""),
        ("AM", "Río Ventuari", ""),
    ], "impreso 100-500(-1000) m"),

    # 69. Isochilus (p. 396; 1 sp)
    (396, "Isochilus linearis", "(Jacq.) R. Br.", 900, 1100, [
        ("BO", "Río Pacairao", ""),
        ("BO", "near Santa Elena de Uairén", ""),
    ], ""),

    # 70. Jacquiniella (pp. 397-398; 3 spp)
    (397, "Jacquiniella globosa", "(Jacq.) Schltr.", 100, 1700, [
        ("BO", "", "impreso Bolívar (widespread)"),
        ("AM", "", "impreso Amazonas (widespread)"),
    ], "impreso (100-)500-1600(-1700) m"),
    (398, "Jacquiniella steyermarkii", "Carnevali & Dressler", 700, 1400, [
        ("BO", "basin of Río Caroní", ""),
        ("BO", "Río Parguaza", ""),
        ("AM", "Cerro Marahuaka", ""),
    ], ""),
    (398, "Jacquiniella teretifolia", "(Sw.) Britton & P. Wilson", 600, 2500, [
        ("BO", "Río Caroní basin", ""),
        ("AM", "Cerro Autana", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Cerro Sipapo", ""),
        ("AM", "Cerro Yapacana", ""),
        ("AM", "Cerro Yaví", ""),
    ], ""),

    # 71. Kegeliella (p. 399; 1 sp)
    (399, "Kegeliella orientalis", "G. Gerlach", 1100, 1100, [
        ("BO", "Guayaraca", ""),
    ], "impreso ca. 1100 m"),

    # 72. Koellensteinia (pp. 400-401; 6 spp)
    (400, "Koellensteinia carraöensis", "Garay & Dunst.", 500, 500, [
        ("BO", "Río Carrao", ""),
    ], "impreso ca. 500 m"),
    (400, "Koellensteinia graminea", "(Lindl.) Rchb. f.", 50, 900, [
        ("DA", "San Víctor", ""),
        ("BO", "Río Toro", ""),
        ("BO", "Río Uaiparú", ""),
        ("BO", "Urimán", ""),
        ("AM", "Cerro Duida", ""),
        ("AM", "Cerro Sipapo", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Sipapo", ""),
    ], ""),
    (401, "Koellensteinia hyacinthoides", "Schltr.", 100, 200, [
        ("AM", "Caño Ucata southeast of Síquita", ""),
        ("AM", "Cerro Yapacana", ""),
        ("AM", "near San Carlos de Río Negro", ""),
        ("AM", "Yavita-Maroa road", ""),
    ], ""),
    (401, "Koellensteinia lilijae", "Foldats", 100, 100, [
        ("AM", "Río Atabapo basin", ""),
    ], "impreso ca. 100 m"),
    (401, "Koellensteinia roraimae", "Schltr.", None, None, [
        ("BO", "Roraima-tepui", ""),
    ], "sin altitud impresa; conocida solo del tipo destruido en Berlín en 1943"),
    (401, "Koellensteinia tricolor", "(Lindl.) Rchb. f.", 500, 1200, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Ilú-tepui", ""),
        ("BO", "Río Carrao", ""),
        ("BO", "Río Carún", ""),
        ("BO", "around Santa Elena de Uairén", ""),
        ("AM", "Caño Ucata southeast of Síquita", ""),
    ], ""),

    # 73. Leochilus (p. 402; 1 sp)
    (402, "Leochilus labiatus", "(Sw.) Kuntze", 700, 900, [
        ("BO", "Santa Elena de Uairén", ""),
    ], "epífita silvestre frecuentemente sobre árboles cultivados según la obra"),

    # 74. Lepanthes (pp. 404-406; 10 spp)
    (404, "Lepanthes aithalos", "Carnevali & I. Ramírez", 1100, 1900, [
        ("BO", "Jaua-Sarisariñama massif", ""),
    ], ""),
    (404, "Lepanthes cercion", "Luer & Escobar", 1300, 1300, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], "impreso ca. 1300 m"),
    (404, "Lepanthes duidensis", "Ames & C. Schweinf.", 1300, 1900, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Cerro Duida", ""),
        ("AM", "Cerro Marahuaka", ""),
    ], ""),
    (404, "Lepanthes dussii", "Urb.", 1200, 1900, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),
    (405, "Lepanthes exilis", "C. Schweinf.", 1600, 2500, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Jaua-Sarisariñama massif", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Ptari-tepui", ""),
    ], ""),
    (405, "Lepanthes helicocephala", "Rchb. f.", 100, 200, [
        ("BO", "Río Toro", ""),
        ("AM", "Río Autana", ""),
        ("AM", "Río Casiquiare", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "near San Carlos de Río Negro", ""),
    ], ""),
    (405, "Lepanthes marahuacensis", "Carnevali & I. Ramírez", 2700, 2700, [
        ("AM", "Cerro Marahuaka", ""),
    ], "impreso ca. 2700 m"),
    (406, "Lepanthes pariaënsis", "Foldats", 700, 1900, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Jaua-Sarisariñama massif", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Sierra Pakaraima", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),
    (406, "Lepanthes pectinata", "Luer", 900, 1700, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Cerro Guaiquinima", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], ""),
    (406, "Lepanthes unitrinervis", "Carnevali & I. Ramírez", 2500, 2700, [
        ("BO", "Ilú-tepui", ""),
        ("BO", "Roraima-tepui", ""),
    ], ""),

    # 75. Lepanthopsis (pp. 407-408; 4 spp)
    (407, "Lepanthopsis floripecten", "(Rchb. f.) Ames", 900, 1900, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Cerro Guaiquinima", ""),
        ("BO", "Jaua-Sarisariñama massif", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Macizo del Chimantá [Toronó-tepui]", ""),
        ("BO", "Serranía Marutaní", ""),
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Cerro Aratitiyope", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Cerro Parú", ""),
    ], ""),
    (408, "Lepanthopsis obliquipetala", "(Ames & C. Schweinf.) Luer", 1500, 2000, [
        ("BO", "Macizo del Chimantá", ""),
        ("AM", "Cerro Aracamuni", ""),
    ], ""),
    (408, "Lepanthopsis pulchella", "Garay & Dunst.", 1200, 1700, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], ""),
    (408, "Lepanthopsis vinacea", "C. Schweinf.", 1300, 2000, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Jaua-Sarisariñama massif", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Ptari-tepui", ""),
        ("BO", "Uei-tepui", ""),
    ], ""),

    # 76. Leucohyle (p. 409; 1 sp)
    (409, "Leucohyle mutica", "(Rchb. f. & Wullschl.) Schltr.", 50, 500, [
        ("DA", "Río Cuyubini", ""),
        ("BO", "middle Río Caura", ""),
    ], ""),

    # 77. Ligeophila (pp. 410-411; 3 spp)
    (410, "Ligeophila amazonica", "Garay", 1000, 1200, [
        ("AM", "Cerro Huachamacari", ""),
    ], ""),
    (410, "Ligeophila juruensis", "(Hoehne) Garay", 700, 1200, [
        ("BO", "Kukenán-tepui", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Uaipán-tepui", ""),
        ("AM", "Río Cataniapo", ""),
    ], ""),
    (410, "Ligeophila stigmatoptera", "(Rchb. f.) Garay", 500, 1200, [
        ("BO", "near Cerro Venamo", ""),
        ("BO", "Río Paragua basin", ""),
        ("AM", "Cerro Yapacana", ""),
        ("AM", "near Puerto Ayacucho", ""),
    ], ""),

    # 78. Liparis (pp. 412-413; 3 spp; L. nervosa subsp. A excluida por innominada)
    (412, "Liparis jamaicensis", "Lindl. ex Griseb.", 1000, 1300, [
        ("BO", "Cerro Kukenán", ""),
        ("BO", "Gran Sabana", ""),
    ], ""),
    (413, "Liparis nervosa subsp. nervosa", "", 0, 300, [
        ("DA", "Caño Simoina", ""),
        ("BO", "basin of Río Caura", ""),
        ("AM", "basin of Río Casiquiare", ""),
    ], "impreso near sea level to 300 m; L. nervosa subsp. A excluida a dudas.csv por innominada"),
    (413, "Liparis verticillata", "G.A. Romero & Garay", 2500, 2500, [
        ("BO", "Cerro Kukenán", ""),
    ], "impreso ca. 2500 m"),

    # 79. Lockhartia (pp. 414-415; 3 spp)
    (414, "Lockhartia acuta", "(Lindl.) Rchb. f.", 0, 50, [
        ("DA", "", "impreso Delta Amacuro (locality not given); citada por Foldats (1970) como 'Woolley', origen incierto"),
    ], "impreso near sea level to 50 m"),
    (415, "Lockhartia imbricata", "(Lam.) Hoehne", 50, 500, [
        ("DA", "Cuyubini", ""),
        ("DA", "basin of Río Acure", ""),
        ("BO", "Río Parguaza", ""),
        ("AM", "basin of Río Cataniapo", ""),
        ("AM", "Río Ventuari", ""),
    ], ""),
    (415, "Lockhartia latilabris", "C. Schweinf.", 600, 1700, [
        ("BO", "Amaruay-tepui", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Sororopán-tepui", ""),
    ], ""),

    # 80. Lueddemannia (p. 416; 1 sp)
    (416, "Lueddemannia pescatorei", "(Lindl.) Linden & Rchb. f.", 1500, 1500, [
        ("BO", "Cerro Jaua", ""),
    ], "impreso ca. 1500 m"),

    # 81. Lycaste (p. 417; 2 spp)
    (417, "Lycaste fulvescens", "Hook.", 1900, 1900, [
        ("BO", "Jaua-Sarisariñama massif", ""),
    ], "impreso ca. 1900 m"),
    (417, "Lycaste macrophylla", "(Poepp. & Endl.) Lindl.", 500, 600, [
        ("BO", "Auyán-tepui", ""),
    ], ""),

    # 82. Lyroglossa (p. 418; 1 sp)
    (418, "Lyroglossa grisebachii", "(Cogn.) Schltr.", None, None, [
        ("BO", "", "impreso Bolívar (locality not given); citada por Schlechter (1919)"),
    ], "sin altitud impresa (elevation not known)"),

    # 83. Macradenia (p. 420; 3 spp)
    (420, "Macradenia brassavolae", "Rchb. f.", 100, 200, [
        ("AM", "Río Ventuari basin", ""),
    ], ""),
    (420, "Macradenia lutescens", "R. Br.", 50, 600, [
        ("BO", "Río Paragua basin", ""),
        ("AM", "Río Cataniapo basin", ""),
    ], ""),
    (420, "Macradenia rubescens", "Barb. Rodr.", 50, 50, [
        ("DA", "Caño Araguao", ""),
    ], "impreso ca. 50 m"),

    # 84. Macroclinium (pp. 421-422; 2 spp)
    (421, "Macroclinium mirabile", "(C. Schweinf.) Dodson", 50, 600, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Río Chicanán", ""),
        ("BO", "Río Parguaza", ""),
        ("BO", "Río Uaiparú", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Casiquiare", ""),
    ], ""),
    (422, "Macroclinium wullschlaegelianum", "(H. Focke) Dodson", 50, 700, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Río Caura basin", ""),
    ], ""),

    # 85. Malaxis (p. 422; 1 sp)
    (422, "Malaxis maguirei", "C. Schweinf.", 1100, 2300, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Macizo del Chimantá [Apacará-tepui]", ""),
        ("BO", "Macizo del Chimantá [Toronó-tepui]", ""),
        ("BO", "Roraima-tepui", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], "nota: material venezolano podría representar especie no descrita"),

    # 86. Masdevallia (pp. 424-425; 6 spp)
    (424, "Masdevallia guayanensis", "Lindl.", None, None, [
        ("BO", "Roraima-tepui", ""),
    ], "sin altitud impresa"),
    (424, "Masdevallia manarana", "Carnevali & I. Ramírez", 1800, 1900, [
        ("AM", "Sierra de la Neblina", ""),
    ], ""),
    (424, "Masdevallia norae", "Luer", 100, 1000, [
        ("BO", "Río Caroní basin", ""),
        ("AM", "Río Casiquiare basin", ""),
        ("AM", "Río Negro basin", ""),
    ], "impreso (100-)300-1000 m"),
    (425, "Masdevallia picturata", "Rchb. f.", 1300, 2000, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("AM", "Cerro Sipapo", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),
    (425, "Masdevallia sprucei", "Rchb. f.", 100, 900, [
        ("BO", "Perai-tepui", ""),
        ("AM", "Mawishiña on upper Río Cunucunuma", ""),
        ("AM", "Río Casiquiare basin", ""),
        ("AM", "San Carlos de Río Negro", ""),
    ], ""),
    (425, "Masdevallia wendlandiana", "Rchb. f.", 100, 1000, [
        ("BO", "Río Caroní basin", ""),
        ("BO", "Río Caura basin", ""),
        ("AM", "Río Casiquiare basin", ""),
        ("AM", "Río Sipapo basin", ""),
    ], ""),

    # 87. Maxillaria (pp. 433-445; 59 taxones válidos en VE; M. scorpioidea p. 443 excluida por cultivada + estado incierto)
    (433, "Maxillaria acutifolia", "Lindl.", 1000, 1400, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], ""),
    (434, "Maxillaria alba", "(Hook.) Lindl.", 400, 600, [
        ("BO", "Río Carrao", ""),
        ("AM", "Río Ararí", ""),
    ], ""),
    (434, "Maxillaria albiflora", "Ames & C. Schweinf.", 800, 2000, [
        ("BO", "Kukenán-tepui", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Ptari-tepui", ""),
    ], ""),
    (434, "Maxillaria alpestris", "Lindl.", 1300, 2300, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Jaua-Sarisariñama massif", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Ptari-tepui", ""),
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Cerro Avispa", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),
    (434, "Maxillaria alticola", "C. Schweinf.", 1900, 2600, [
        ("BO", "Kamarkawarai-tepui", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),
    (434, "Maxillaria aurea", "(Poepp. & Endl.) L.O. Williams", 900, 2400, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Ilú-tepui", ""),
        ("BO", "Jaua-Sarisariñama massif", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Roraima-tepui", ""),
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Cerro Duida", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Cerro Sipapo", ""),
        ("AM", "Cerro Yaví", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], "impreso (900-)1200-2100(-2400) m"),
    (435, "Maxillaria auyantepuiensis", "Foldats", 500, 1400, [
        ("BO", "Gran Sabana", ""),
        ("BO", "Jaua-Sarisariñama massif", ""),
    ], ""),
    (435, "Maxillaria bolivarensis", "C. Schweinf.", 50, 1400, [
        ("DA", "Río Amacuro", ""),
        ("DA", "Serranía de Imataca", ""),
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Cerro Venamo", ""),
        ("BO", "Gran Sabana", ""),
        ("BO", "Jaua-Sarisariñama massif", ""),
        ("BO", "Serranía de Imataca", ""),
        ("AM", "Sierra Parima", ""),
    ], ""),
    (435, "Maxillaria brachybulbon", "Schltr.", 100, 1400, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Río Atacavi", ""),
        ("AM", "Serranía Batata", ""),
    ], ""),
    (435, "Maxillaria camaridii", "Rchb. f.", 50, 400, [
        ("DA", "Río Grande", ""),
        ("DA", "Güiniquina", ""),
        ("BO", "", "impreso Bolívar (throughout)"),
        ("AM", "", "impreso Amazonas (throughout)"),
    ], ""),
    (435, "Maxillaria chlorantha", "Lindl.", 1400, 1500, [
        ("AM", "Cerro Aracamuni", ""),
    ], ""),
    (435, "Maxillaria colemanii", "Carnevali & W. Fritz", 1500, 1500, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], "impreso ca. 1500 m"),
    (436, "Maxillaria conferta", "(Griseb.) C. Schweinf. ex León", 100, 1000, [
        ("DA", "Río Amacuro", ""),
        ("BO", "Auyán-tepui", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Río Canaracuni", ""),
        ("BO", "Río Paragua", ""),
        ("AM", "Cerro Huachamacari", ""),
        ("AM", "Río Ararí", ""),
        ("AM", "near San Carlos de Río Negro", ""),
        ("AM", "Sierra Parima", ""),
    ], "impreso 100-600(-1000) m"),
    (436, "Maxillaria connellii", "Rolfe", 1600, 2000, [
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Ptari-tepui", ""),
        ("BO", "Roraima-tepui", ""),
    ], ""),
    (436, "Maxillaria cryptobulbon", "Carnevali & J.T. Atwood", 400, 700, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),
    (436, "Maxillaria desvauxiana", "Rchb. f.", 50, 1400, [
        ("BO", "Río Carrao", ""),
        ("AM", "Río Casiquiare basin", ""),
        ("AM", "Río Sipapo basin", ""),
        ("AM", "Río Ventuari basin", ""),
    ], ""),
    (437, "Maxillaria discolor", "(Lodd. ex Lindl.) Rchb. f.", 50, 1000, [
        ("DA", "Río Acure", ""),
        ("BO", "Río Caroní basin", ""),
        ("BO", "Río Cuyuní basin", ""),
    ], "impreso 50-600(-1000) m"),
    (437, "Maxillaria ×dunstervillei", "Carnevali & I. Ramírez", 2000, 2400, [
        ("AM", "Sierra de la Neblina", ""),
    ], "híbrido natural entre M. meridensis y M. quelchii"),
    (437, "Maxillaria eburnea", "Lindl.", None, None, [
        ("AM", "near Cerro Marahuaka", ""),
    ], "sin altitud impresa (elevation uncertain but probably high)"),
    (437, "Maxillaria equitans", "(Schltr.) Garay", 100, 300, [
        ("AM", "Paso de Ganado", ""),
        ("AM", "Río Mavaca", ""),
    ], ""),
    (437, "Maxillaria foldatsiana", "Carnevali & I. Ramírez", 1200, 1200, [
        ("BO", "Cerro Guaiquinima", ""),
        ("BO", "Gran Sabana", ""),
        ("BO", "Uaipán-tepui", ""),
    ], "impreso ca. 1200 m"),
    (437, "Maxillaria grobyoides", "Garay & Dunst.", 400, 900, [
        ("BO", "upper Río Caroní basin", ""),
        ("AM", "Cerro Aracamuni", ""),
    ], ""),
    (438, "Maxillaria guadalupensis", "Cogn.", 1300, 2500, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Ptari-tepui", ""),
        ("AM", "Cerro Marahuaka", ""),
    ], "errata del libro: cita Sierra Parima dentro de Bolívar (omitida en BO, ver dudas.csv)"),
    (438, "Maxillaria guareimensis", "Rchb. f.", 700, 1200, [
        ("BO", "Cerro Guaiquinima", ""),
        ("BO", "Roraima-tepui", ""),
        ("AM", "Cerro Yutajé", ""),
    ], ""),
    (438, "Maxillaria imbricata", "Barb. Rodr.", 1000, 1200, [
        ("BO", "upper Río Caroní basin", ""),
        ("BO", "upper Río Cuyuní basin", ""),
    ], ""),
    (438, "Maxillaria kegelii", "Rchb. f.", 100, 200, [
        ("AM", "Río Mawarinuma", ""),
    ], ""),
    (438, "Maxillaria lasallei", "Foldats", 700, 1500, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], ""),
    (439, "Maxillaria longipetiolata", "Ames & C. Schweinf.", 100, 1400, [
        ("BO", "Cerro Guaiquinima", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("AM", "Maroa", ""),
    ], "impreso (100-)700-1400 m"),
    (439, "Maxillaria loretoensis", "C. Schweinf.", 50, 400, [
        ("BO", "Macizo del Chimantá", ""),
        ("AM", "Río Casiquiare basin", ""),
        ("AM", "Río Negro basin", ""),
    ], ""),
    (439, "Maxillaria luteoalba", "Lindl.", 100, 800, [
        ("BO", "Cerro Guaiquinima", ""),
        ("AM", "lower Río Ventuari basin", ""),
    ], ""),
    (439, "Maxillaria mapiriensis", "(Kraenzl.) L.O. Williams", 700, 2600, [
        ("BO", "", "impreso Bolívar (widespread above 700 m)"),
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Cerro Huachamacari", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Cerro Parú", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),
    (440, "Maxillaria marmoliana", "Dodson", 500, 1500, [
        ("BO", "Río Carrao", ""),
        ("AM", "Cerro Aracamuni", ""),
    ], ""),
    (440, "Maxillaria meridensis", "Lindl.", 1300, 2500, [
        ("BO", "", "impreso common species in highlands of the whole flora area (1300-2500 m; DA excluido por altitud)"),
        ("AM", "", "impreso common species in highlands of the whole flora area (1300-2500 m; DA excluido por altitud)"),
    ], ""),
    (440, "Maxillaria nasuta", "Rchb. f.", 100, 1700, [
        ("BO", "Río Caroní basin", ""),
        ("BO", "Río Cuyuní basin", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Río Sipapo basin", ""),
        ("AM", "Río Casiquiare basin", ""),
        ("AM", "Sierra Parima", ""),
    ], "impreso (100-)400-1200(-1700) m"),
    (440, "Maxillaria notylioglossa", "Rchb. f.", 400, 2000, [
        ("BO", "Río Caura basin", ""),
        ("AM", "Cerro Aratitiyope", ""),
        ("AM", "Cerro Autana", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Cerro Sipapo", ""),
        ("AM", "Río Ocamo basin", ""),
    ], ""),
    (440, "Maxillaria nuriensis", "Carnevali & I. Ramírez", 600, 700, [
        ("BO", "Altiplanicie de Nuria", ""),
    ], ""),
    (440, "Maxillaria ochroleuca var. longipes", "Sander", 400, 1500, [
        ("BO", "Jaua-Sarisariñama massif", ""),
        ("BO", "upper Río Caura basin", ""),
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Cerro Autana", ""),
        ("AM", "Sierra Parima", ""),
    ], "única variedad/subespecie en Venezuela"),
    (440, "Maxillaria parkeri", "Hook.", 50, 900, [
        ("BO", "Río Caroní", ""),
        ("BO", "Río Paragua", ""),
        ("AM", "Río Casiquiare", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Sipapo", ""),
    ], ""),
    (441, "Maxillaria pauciflora", "Barb. Rodr.", 200, 300, [
        ("AM", "Misión Río Mavaca", ""),
    ], ""),
    (441, "Maxillaria porrecta", "Lindl.", 500, 1800, [
        ("BO", "", "impreso Bolívar (widespread)"),
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Sierra Parima", ""),
    ], "impreso 500-1500(-1800) m"),
    (441, "Maxillaria proboscidea", "Rchb. f.", 100, 200, [
        ("AM", "Río Autana", ""),
    ], ""),
    (442, "Maxillaria pterocarpa", "Barb. Rodr.", 700, 700, [
        ("BO", "Cerro Guaiquinima", ""),
    ], "impreso ca. 700 m; nota: podría representar otro taxón posiblemente no descrito"),
    (442, "Maxillaria quelchii", "Rolfe", 1600, 2000, [
        ("BO", "", "impreso common in the flora area on tepui tops (1600-2000 m; DA excluido por altitud)"),
        ("AM", "", "impreso common in the flora area on tepui tops (1600-2000 m; DA excluido por altitud)"),
    ], ""),
    (442, "Maxillaria ramosa", "Ruiz & Pav.", 700, 1500, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], ""),
    (442, "Maxillaria reichenheimiana", "Endres & Rchb. f.", 600, 1400, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Auyán-tepui", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Río Uairén basin", ""),
        ("AM", "Cerro Autana", ""),
    ], ""),
    (442, "Maxillaria rigida", "Barb. Rodr.", 1100, 1600, [
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Cerro Autana", ""),
        ("AM", "Cerro Duida", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Sierra Tapirapecó", ""),
    ], ""),
    (443, "Maxillaria rufescens", "Lindl.", 50, 2000, [
        ("DA", "Río Cuyubini", ""),
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Río Cuyuní basin", ""),
        ("BO", "Río Paragua basin", ""),
        ("BO", "Serranía de Imataca", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Río Casiquiare basin", ""),
    ], "impreso 50-1300(-2000) m"),
    (443, "Maxillaria santanae", "Carnevali & I. Ramírez", 600, 1000, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Perai-tepui", ""),
        ("AM", "Cerro Marahuaka", ""),
    ], ""),
    (443, "Maxillaria schlechteri", "Foldats", 2000, 2000, [
        ("BO", "Roraima-tepui", ""),
    ], "impreso ca. 2000 m; nota: no recolectada desde el siglo pasado, podría ser M. meridensis mal determinada"),
    (443, "Maxillaria setigera", "Lindl.", 50, 600, [
        ("BO", "Río Aonda on Auyán-tepui", ""),
        ("AM", "basin of Río Casiquiare", ""),
        ("AM", "Río Sipapo", ""),
        ("AM", "Río Ventuari", ""),
    ], ""),
    (444, "Maxillaria splendens", "Poepp. & Endl.", 200, 1300, [
        ("BO", "upper Río Caroní basin", ""),
        ("BO", "upper Río Caura basin", ""),
        ("AM", "Cerro Autana", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Cerro Sipapo", ""),
        ("AM", "Río Autana", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Casiquiare basin", ""),
    ], "impreso (200-)500-1300 m"),
    (444, "Maxillaria squamata", "Barb. Rodr.", 100, 500, [
        ("BO", "Río Icabarú", ""),
        ("AM", "", "impreso Amazonas (widespread)"),
    ], ""),
    (444, "Maxillaria stenophylla", "Rchb. f.", 1900, 1900, [
        ("BO", "Macizo del Chimantá [Apacará-tepui]", ""),
    ], "impreso ca. 1900 m"),
    (444, "Maxillaria superflua", "Rchb. f.", 50, 800, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Río Caroní", ""),
        ("BO", "Río Caura", ""),
        ("BO", "Río Cuyuní", ""),
        ("AM", "Río Casiquiare", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Negro", ""),
        ("AM", "Río Sipapo", ""),
        ("AM", "Río Ventuari", ""),
        ("AM", "Yavita to Maroa road", ""),
    ], "impreso 50-400(-800) m"),
    (445, "Maxillaria tenuis", "C. Schweinf.", 50, 200, [
        ("AM", "Maroa", ""),
        ("AM", "near San Carlos de Río Negro", ""),
    ], ""),
    (445, "Maxillaria uncata", "Lindl.", 50, 1200, [
        ("AM", "", "impreso widespread species in the flora area"),
        ("BO", "", "impreso widespread species in the flora area"),
        ("DA", "", "impreso widespread species in the flora area"),
    ], "impreso 50-600(-1200) m"),
    (445, "Maxillaria villosa", "(Barb. Rodr.) Cogn.", 100, 700, [
        ("BO", "Sierra de Lema", ""),
        ("AM", "Brazo Casiquiare", ""),
        ("AM", "Río Negro", ""),
        ("AM", "Yavita to Maroa road", ""),
    ], "impreso 100-600(-700) m"),
    (445, "Maxillaria violaceopunctata", "Rchb. f.", 50, 1200, [
        ("DA", "basin of Río Amacuro", ""),
        ("DA", "Río Cuyubini", ""),
        ("BO", "Kavanayén", ""),
        ("BO", "Río Canaracuni", ""),
        ("BO", "lower Río Caura basin", ""),
        ("BO", "Serranía de Imataca", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Siapa", ""),
        ("AM", "Río Sipapo", ""),
        ("AM", "Yavita to Maroa road", ""),
    ], ""),
    (445, "Maxillaria xylobiiflora", "Schltr.", 100, 1000, [
        ("BO", "Río Caroní basin", ""),
        ("BO", "Río Paragua basin", ""),
        ("AM", "Río Ararí", ""),
        ("AM", "Río Sipapo basin", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),
]
