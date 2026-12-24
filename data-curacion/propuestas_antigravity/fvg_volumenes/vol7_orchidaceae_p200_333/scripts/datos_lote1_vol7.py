"""
datos_lote1_vol7.py
Transcripción curada y verificada de los 50 géneros de Orchidaceae en
Flora of the Venezuelan Guayana, Vol. 7 (2003), pp. 200-333 (1. Acacallis .. 50. Epidendrum).

Cada entrada en TAXA tiene:
  (pagina, taxon_impreso, autor_impreso, alt_min, alt_max, distribuciones, nota)
donde `distribuciones` es lista de (estado, lugar_impreso_o_vacio, nota_extra_opcional).
- Si un estado aparece como "widespread", "northern Bolívar", "southeastern Bolívar", etc.,
  el lugar va vacío ("") y el matiz (si aporta algo) va en nota.
- Las especies no presentes en Venezuela (Elleanthus malpighiiflorus, p. 315, solo Brasil)
  y las cortadas al final del lote (Epidendrum althausenii, p. 333-334) se documentan en
  GENEROS_CONTROL y DUDAS_EXTRA, no en TAXA.
"""

# (gnum, genero, en_clave, numeradas_en_lote, total_impreso_libro, nota_diferencia)
GENEROS_CONTROL = [
    (1,  "Acacallis",      2,  2,  2,  ""),
    (2,  "Acineta",        0,  1,  1,  "Sin clave (1 especie)"),
    (3,  "Aganisia",       0,  1,  1,  "Sin clave (1 especie)"),
    (4,  "Aracamunia",     0,  1,  1,  "Sin clave (1 especie)"),
    (5,  "Aspasia",        0,  1,  1,  "Sin clave (1 especie)"),
    (6,  "Aspidogyne",     4,  4,  4,  ""),
    (7,  "Barbosella",     0,  1,  1,  "Sin clave (1 especie)"),
    (8,  "Baskervilla",    0,  1,  1,  "Sin clave (1 especie)"),
    (9,  "Batemannia",     2,  2,  2,  ""),
    (10, "Bifrenaria",     3,  3,  3,  ""),
    (11, "Bletia",         0,  1,  1,  "Sin clave (1 especie)"),
    (12, "Bollea",         0,  1,  1,  "Sin clave (1 especie)"),
    (13, "Brachionidium",  5,  5,  5,  "Libro menciona B. renzii del lado guyanés de Roraima-tepui como casi segura/esperada (p. 244), excluida"),
    (14, "Brachystele",    0,  1,  1,  "Sin clave (1 especie)"),
    (15, "Braemia",        0,  1,  1,  "Sin clave (1 especie)"),
    (16, "Brassavola",     2,  2,  2,  ""),
    (17, "Brassia",        8,  8,  8,  ""),
    (18, "Bulbophyllum",   8,  8,  8,  "Libro menciona 3 especies esperadas (B. kegelii, B. aristatum, B. bracteolatum) p. 253, excluidas"),
    (19, "Campylocentrum", 9,  9,  9,  ""),
    (20, "Catasetum",      25, 25, 25, "Libro declara 21 especies + 4 híbridos naturales en el área de la flora (p. 260)"),
    (21, "Cattleya",       3,  3,  3,  "Libro menciona C. eldorado como esperada en frontera con Brasil (p. 270), excluida"),
    (22, "Caularthron",    2,  2,  2,  ""),
    (23, "Chaubardia",     0,  1,  1,  "Sin clave (1 especie)"),
    (24, "Chaubardiella",  0,  1,  1,  "Sin clave (1 especie)"),
    (25, "Cheiradenia",    0,  1,  1,  "Sin clave (1 especie)"),
    (26, "Chelyorchis",    0,  1,  1,  "Sin clave (1 especie)"),
    (27, "Cleistes",       8,  8,  8,  ""),
    (28, "Clowesia",       0,  1,  1,  "Sin clave (1 especie)"),
    (29, "Cochleanthes",   0,  1,  1,  "Sin clave (1 especie)"),
    (30, "Comparettia",    0,  1,  1,  "Sin clave (1 especie)"),
    (31, "Coryanthes",     8,  8,  8,  ""),
    (32, "Cranichis",      0,  1,  1,  "Sin clave (1 especie)"),
    (33, "Cryptarrhena",   0,  1,  1,  "Sin clave (1 especie)"),
    (34, "Cryptocentrum",  2,  2,  2,  "C. peruvianum solo se trata como subsp. peruvianum (p. 290-291)"),
    (35, "Cyclopogon",     2,  2,  2,  "Libro menciona material estéril no identificado de una tercera especie (p. 291), excluido"),
    (36, "Cycnoches",      5,  5,  5,  ""),
    (37, "Cyrtopodium",    5,  5,  5,  ""),
    (38, "Diadenium",      0,  1,  1,  "Sin clave (1 especie)"),
    (39, "Dichaea",        15, 15, 15, "D. latifolia solo se trata como var. longa (p. 302)"),
    (40, "Dimerandra",     2,  2,  2,  ""),
    (41, "Dipteranthus",   0,  1,  1,  "Sin clave (1 especie)"),
    (42, "Discyphus",      0,  1,  1,  "Sin clave (1 especie)"),
    (43, "Dryadella",      0,  1,  1,  "Sin clave (1 especie)"),
    (44, "Duckeella",      2,  2,  2,  ""),
    (45, "Dunstervillea",  0,  1,  1,  "Sin clave (1 especie)"),
    (46, "Elleanthus",     10, 10, 10, "10 impresas; E. malpighiiflorus (p. 315) conocida solo del lado brasileño de Sierra de la Neblina, excluida del CSV de Venezuela (quedan 9)"),
    (47, "Eloyella",       0,  1,  1,  "Sin clave (1 especie)"),
    (48, "Eltroplectris",  0,  1,  1,  "Sin clave (1 especie)"),
    (49, "Encyclia",       12, 12, 12, ""),
    (50, "Epidendrum",     66, 2,  66, "Género cortado al final del PDF (p. 333): clave completa (65 especies + 1 híbrido = 66, pp. 326-333), solo 2 fichas completas en p. 333 (E. agathosmicum, E. alsum); E. althausenii inicia en p. 333 y sigue en p. 334 (Lote 2)"),
]

TAXA = [
    # 1. Acacallis (p. 230)
    (230, "Acacallis cyanea", "Lindl.", 100, 500, [
        ("AM", "basin of Brazo Casiquiare", ""),
        ("AM", "La Esmeralda", ""),
        ("AM", "basin of Río Atabapo", ""),
        ("AM", "Río Sipapo", ""),
        ("AM", "Río Ventuari", ""),
        ("AM", "Tamatama", ""),
        ("AM", "Yavita", ""),
    ], ""),
    (230, "Acacallis fimbriata", "(Rchb. f.) Schltr.", 100, 100, [
        ("AM", "Caño Ucata southeast of Síquita", ""),
        ("AM", "near Maroa", ""),
        ("AM", "San Carlos de Río Negro", ""),
    ], "impreso ca. 100 m"),

    # 2. Acineta (p. 231)
    (231, "Acineta alticola", "C. Schweinf.", 100, 2500, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Cerro Guaiquinima", ""),
        ("BO", "Cerro Sarisariñama", ""),
        ("BO", "Macizo del Chimantá [Toronó-tepui]", ""),
        ("BO", "Ptari-tepui", ""),
        ("BO", "Río Uiri-yuk in Río Cuyuní basin", ""),
        ("AM", "upper Río Orinoco", ""),
        ("AM", "Cerro Sipapo", ""),
    ], "impreso (100-)500-2500 m"),

    # 3. Aganisia (p. 232)
    (232, "Aganisia pulchella", "Lindl.", 400, 1000, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Gran Sabana", ""),
        ("BO", "Macizo del Chimantá [Acopán-tepui]", ""),
        ("BO", "Río Churún near Guarimba", ""),
    ], "nota menciona planta con inflorescencia vieja en Caño Ucata (AM), no confirmada"),

    # 4. Aracamunia (p. 234)
    (234, "Aracamunia liesneri", "Carnevali & I. Ramírez", 1500, 1600, [
        ("AM", "Cerro Aracamuni", ""),
    ], ""),

    # 5. Aspasia (p. 234)
    (234, "Aspasia variegata", "Lindl.", 100, 400, [
        ("DA", "Río Amacuro", ""),
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Río Caroní", ""),
        ("BO", "Río Caura", ""),
        ("BO", "Río Cuyuní", ""),
        ("BO", "Río Parguaza", ""),
        ("AM", "Cerro Yutajé", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Sipapo", ""),
    ], ""),

    # 6. Aspidogyne (p. 236)
    (236, "Aspidogyne confusa", "(C. Schweinf.) Garay", 300, 1100, [
        ("BO", "Río Caroní basin", ""),
        ("AM", "Cerro Duida", ""),
    ], ""),
    (236, "Aspidogyne pumila", "(Cogn.) Garay", 200, 300, [
        ("BO", "Río Caura basin", ""),
    ], ""),
    (236, "Aspidogyne robusta", "(C. Schweinf.) Garay", 900, 1400, [
        ("BO", "", "impreso southeastern Bolívar"),
    ], ""),
    (236, "Aspidogyne steyermarkii", "Carnevali & Foldats", 500, 500, [
        ("BO", "Sierra de Lema", ""),
    ], "impreso ca. 500 m"),

    # 7. Barbosella (p. 237)
    (237, "Barbosella orbicularis", "Luer", 700, 1300, [
        ("BO", "Cerro Jaua", ""),
        ("BO", "Cerro Sarisariñama", ""),
        ("BO", "Río Icabarú basin", ""),
        ("BO", "Serranía Marutaní", ""),
    ], ""),

    # 8. Baskervilla (p. 237)
    (237, "Baskervilla colombiana", "Garay", 1900, 2000, [
        ("BO", "Macizo del Chimantá", ""),
    ], "nota: material venezolano podría representar especie no descrita"),

    # 9. Batemannia (p. 239)
    (239, "Batemannia colleyi", "Lindl.", 50, 400, [
        ("BO", "Gran Sabana", ""),
        ("BO", "Río Parguaza basin", ""),
        ("AM", "basin of Río Cataniapo", ""),
        ("AM", "basin of Río Sipapo", ""),
    ], ""),
    (239, "Batemannia lepida", "Rchb. f.", 100, 200, [
        ("AM", "Brazo Casiquiare", ""),
        ("AM", "Río Siapa", ""),
        ("AM", "San Carlos de Río Negro", ""),
    ], ""),

    # 10. Bifrenaria (pp. 240-241)
    (240, "Bifrenaria longicornis", "Lindl.", 50, 600, [
        ("BO", "upper Río Caroní", ""),
        ("BO", "Río Parguaza", ""),
        ("AM", "Río Atabapo", ""),
        ("AM", "Río Casiquiare", ""),
        ("AM", "Río Negro", ""),
        ("AM", "Río Sipapo", ""),
    ], ""),
    (241, "Bifrenaria steyermarkii", "(Foldats) Garay & Dunst.", 900, 1200, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], ""),
    (241, "Bifrenaria venezuelana", "C. Schweinf.", 100, 1400, [
        ("BO", "Cerro Guaiquinima", ""),
        ("BO", "Cerro Ichún", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Río Negro", ""),
        ("AM", "Sierra de la Neblina", ""),
        ("AM", "road between Yavita and Maroa", ""),
    ], ""),

    # 11. Bletia (p. 241)
    (241, "Bletia stenophylla", "Schltr.", 800, 1900, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Cerro Murú near Aravinquén", ""),
        ("BO", "Gran Sabana", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("AM", "Sierra Parima", ""),
    ], ""),

    # 12. Bollea (p. 243)
    (243, "Bollea hemixantha", "Rchb. f.", 100, 1300, [
        ("BO", "Río Icabarú", ""),
        ("BO", "Río Kukenán", ""),
        ("BO", "Santa María de Erebato", ""),
        ("AM", "Río Siapa", ""),
        ("AM", "Sierra de la Neblina", ""),
        ("AM", "Simarawochi", ""),
    ], ""),

    # 13. Brachionidium (pp. 244-245)
    (244, "Brachionidium brevicaudatum", "Rolfe", 1000, 2300, [
        ("BO", "Cerro Venamo", ""),
        ("BO", "Roraima-tepui", ""),
        ("BO", "Sororopán-tepui", ""),
    ], ""),
    (244, "Brachionidium julianii", "Carnevali & I. Ramírez", 2500, 2600, [
        ("AM", "Cerro Marahuaka", ""),
    ], ""),
    (244, "Brachionidium longicaudatum", "Ames & C. Schweinf.", 1900, 2700, [
        ("BO", "Kukenán-tepui", ""),
        ("AM", "Cerro Duida", ""),
        ("AM", "Cerro Marahuaka", ""),
    ], ""),
    (245, "Brachionidium neblinense", "Carnevali & I. Ramírez", 2000, 2000, [
        ("AM", "Sierra de la Neblina", ""),
    ], "impreso ca. 2000 m"),
    (245, "Brachionidium parvum", "Cogn.", 500, 1800, [
        ("BO", "near El Paují", ""),
        ("AM", "Cerro Yutajé", ""),
        ("AM", "Sierra Tapirapecó", ""),
    ], ""),

    # 14. Brachystele (p. 246)
    (246, "Brachystele guayanensis", "(Lindl.) Schltr.", 50, 1200, [
        ("BO", "Río Caroní basin", ""),
        ("BO", "near Río Parguaza", ""),
        ("AM", "near Samariapo", ""),
    ], ""),

    # 15. Braemia (p. 247)
    (247, "Braemia vittata", "(Lindl.) Jenny", 50, 500, [
        ("BO", "Kilómetro 88", ""),
        ("BO", "Macizo del Chimantá [Chimantá-tepui]", ""),
        ("BO", "Río Chicanán", ""),
        ("BO", "Río Paragua", ""),
        ("AM", "Río Atabapo", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Cunucunuma", ""),
        ("AM", "Río Guainía", ""),
        ("AM", "Río Sipapo", ""),
        ("AM", "Río Yatúa", ""),
    ], ""),

    # 16. Brassavola (p. 248)
    (248, "Brassavola cucullata", "(L.) R. Br.", 50, 400, [
        ("BO", "lower Río Caroní", ""),
        ("BO", "Río Caura", ""),
        ("BO", "Río Cuyuní", ""),
        ("BO", "Serranía de Imataca", ""),
        ("AM", "upper Río Negro", ""),
    ], ""),
    (248, "Brassavola martiana", "Lindl.", 50, 400, [
        ("BO", "Río Caroní basin", ""),
        ("BO", "Río Caura basin", ""),
        ("BO", "Río Cuyuní basin", ""),
        ("BO", "Río Parguaza basin", ""),
        ("AM", "", "impreso Amazonas (widespread)"),
    ], ""),

    # 17. Brassia (p. 251)
    (251, "Brassia angusta", "Lindl.", 100, 1300, [
        ("BO", "upper Río Paragua basin", ""),
        ("AM", "Río Casiquiare", ""),
        ("AM", "Río Siapa", ""),
        ("AM", "Sierra Parima", ""),
    ], ""),
    (251, "Brassia bidens", "Lindl.", 100, 1400, [
        ("BO", "Río Caroní", ""),
        ("BO", "Río Parguaza", ""),
        ("AM", "Río Casiquiare basin", ""),
        ("AM", "Río Cataniapo basin", ""),
        ("AM", "Río Negro basin", ""),
        ("AM", "Río Sipapo basin", ""),
        ("AM", "Río Ventuari basin", ""),
    ], ""),
    (251, "Brassia caudata", "(L.) Lindl.", 50, 600, [
        ("BO", "Río Cuyuní basin", ""),
        ("AM", "middle Río Orinoco", ""),
    ], ""),
    (251, "Brassia forgetiana", "hort. ex C. Schweinf.", 300, 600, [
        ("BO", "upper Río Caroní", ""),
        ("BO", "Río Paragua", ""),
        ("AM", "Río Padamo", ""),
        ("AM", "Río Siapa", ""),
    ], ""),
    (251, "Brassia lanceana", "Lindl.", 100, 300, [
        ("BO", "Río Caura", ""),
        ("BO", "Río Paragua", ""),
        ("AM", "Río Atacavi basin", ""),
        ("AM", "Río Siapa basin", ""),
        ("AM", "Río Temi basin", ""),
    ], ""),
    (251, "Brassia lawrenceana", "Lindl.", 400, 600, [
        ("BO", "Río Caroní", ""),
        ("BO", "Río Paragua", ""),
    ], ""),
    (251, "Brassia macrostachya", "Lindl.", 100, 500, [
        ("BO", "Río Caroní basin", ""),
        ("AM", "", "impreso southern Amazonas"),
    ], ""),
    (251, "Brassia neglecta", "Rchb. f.", 0, 200, [
        ("DA", "Caño Araguao", ""),
        ("DA", "Ibaruma near Río Cuyubini", ""),
        ("BO", "Río Paragua basin", ""),
    ], "impreso near sea level to 200 m"),

    # 18. Bulbophyllum (pp. 254-255)
    (254, "Bulbophyllum dunstervillei", "Garay", 1200, 1400, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], ""),
    (254, "Bulbophyllum exaltatum", "Lindl.", 800, 1800, [
        ("BO", "Río Caroní basin", ""),
        ("BO", "Río Caura basin", ""),
        ("BO", "Río Cuyuní basin", ""),
        ("AM", "Río Cunucunuma", ""),
    ], "impreso 800-1500(-1800) m"),
    (254, "Bulbophyllum geraense", "Rchb. f.", 1800, 1800, [
        ("BO", "Roraima-tepui", ""),
    ], "impreso ca. 1800 m; conocida de un solo ejemplar posiblemente mal determinado según el libro"),
    (254, "Bulbophyllum meridense", "Rchb. f.", 900, 1400, [
        ("BO", "Río Caroní basin", ""),
        ("AM", "Cerro Duida", ""),
    ], ""),
    (254, "Bulbophyllum meristorhachis", "Garay & Dunst.", 500, 600, [
        ("BO", "Río Churún near Guarimba", ""),
    ], ""),
    (255, "Bulbophyllum oerstedii", "(Rchb. f.) Hemsl.", 50, 1200, [
        ("BO", "upper Río Caura basin", ""),
        ("BO", "Uaipán-tepui", ""),
        ("AM", "Río Orinoco basin", ""),
        ("AM", "upper Río Sipapo basin", ""),
    ], "impreso 50-500(-1200) m"),
    (255, "Bulbophyllum roraimense", "Rolfe", 900, 2700, [
        ("BO", "southern Gran Sabana", ""),
        ("BO", "Roraima-tepui", ""),
    ], ""),
    (255, "Bulbophyllum setigerum", "Lindl.", 100, 200, [
        ("AM", "Río Atabapo", ""),
        ("AM", "Río Casiquiare", ""),
        ("AM", "Río Negro", ""),
        ("AM", "Río Sipapo", ""),
    ], ""),

    # 19. Campylocentrum (pp. 257-259)
    (257, "Campylocentrum fasciola", "(Lindl.) Cogn.", 100, 400, [
        ("DA", "Río Toro", ""),
        ("BO", "Altiplanicie de Nuria", ""),
        ("AM", "Río Ventuari", ""),
        ("AM", "San Carlos de Río Negro", ""),
    ], ""),
    (257, "Campylocentrum hondurense", "Ames", 200, 200, [
        ("AM", "Río Mavaca", ""),
    ], "impreso ca. 200 m"),
    (258, "Campylocentrum huebneri", "Mansf.", 100, 200, [
        ("AM", "Río Baría", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "San Carlos de Río Negro", ""),
        ("AM", "Tamatama", ""),
    ], ""),
    (258, "Campylocentrum lansbergii", "(Rchb. f.) Schltr.", 50, 900, [
        ("DA", "Caño Atoiba north of Caño Araguao", ""),
        ("DA", "Caño Güiniquina", ""),
        ("DA", "Río Amacuro", ""),
        ("BO", "Icabarú", ""),
        ("BO", "La Escalera", ""),
    ], ""),
    (258, "Campylocentrum micranthum", "(Lindl.) Rolfe", 50, 1100, [
        ("DA", "Caño Capure", ""),
        ("DA", "Río Acure", ""),
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Perai-tepui", ""),
        ("BO", "Río Caura", ""),
    ], ""),
    (258, "Campylocentrum nataliae", "Carnevali & I. Ramírez", 300, 1000, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], ""),
    (258, "Campylocentrum pachyrrhizum", "(Rchb. f.) Rolfe", 200, 900, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Santa María de Erebato", ""),
        ("BO", "Serranía de Imataca", ""),
    ], ""),
    (258, "Campylocentrum panamense", "Ames", 100, 600, [
        ("BO", "Chalimana rapids on upper Río Paragua", ""),
        ("AM", "Río Cuntinamo", ""),
        ("AM", "upper Río Orinoco opposite Caño Pato", ""),
        ("AM", "Río Padamo at Raudal Caballete", ""),
    ], ""),
    (258, "Campylocentrum poeppigii", "(Rchb. f.) Rolfe", 100, 300, [
        ("BO", "Río Caura", ""),
        ("AM", "upper Río Orinoco", ""),
    ], ""),

    # 20. Catasetum (pp. 262-265)
    (262, "Catasetum barbatum", "(Lindl.) Lindl.", 50, 1200, [
        ("DA", "Río Cuyubini", ""),
        ("BO", "Río Carrao", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Sipapo", ""),
        ("AM", "around San Fernando de Atabapo", ""),
    ], ""),
    (262, "Catasetum bergoldianum", "Foldats", 50, 100, [
        ("AM", "near Puerto Ayacucho", ""),
        ("AM", "Raudal de Maipures", ""),
        ("AM", "Río Cataniapo basin", ""),
        ("AM", "Río Sipapo basin", ""),
    ], ""),
    (262, "Catasetum bicallosum", "Cogn.", None, None, [
        ("AM", "upper Río Orinoco", ""),
    ], "conocida solo del tipo (upper Río Orinoco); sin altitud impresa"),
    (262, "Catasetum bicolor", "Klotzsch", 50, 200, [
        ("BO", "Río Suapure", ""),
        ("AM", "Río Cataniapo basin", ""),
        ("AM", "Río Ventuari basin", ""),
    ], ""),
    (263, "Catasetum callosum", "Lindl.", 600, 600, [
        ("AM", "Culebra", ""),
    ], "impreso ca. 600 m"),
    (263, "Catasetum collare", "Cogn.", 50, 500, [
        ("BO", "Canaima", ""),
        ("AM", "lower Río Cataniapo basin", ""),
        ("AM", "upper Río Orinoco", ""),
    ], ""),
    (263, "Catasetum costatum", "Rchb. f.", 500, 1300, [
        ("AM", "Cerro Duida", ""),
        ("AM", "Sierra de la Neblina", ""),
        ("AM", "Sierra Parima", ""),
    ], ""),
    (263, "Catasetum cristatum", "Lindl.", 50, 1000, [
        ("BO", "between El Dorado and Santa Elena de Uairén", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "around San Fernando de Atabapo", ""),
    ], ""),
    (263, "Catasetum discolor", "(Lindl.) Lindl.", 1000, 2300, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Gran Sabana", ""),
        ("BO", "Roraima-tepui", ""),
        ("BO", "Sororopán-tepui", ""),
        ("BO", "Río Churún near Guarimba", ""),
        ("BO", "Río Uaiparú", ""),
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Cerro Duida", ""),
    ], ""),
    (263, "Catasetum ×dunstervillei", "G.A. Romero & Carnevali", 50, 100, [
        ("BO", "Río Chaviripa", ""),
        ("AM", "around Puerto Ayacucho", ""),
    ], "híbrido natural entre C. pileatum y C. discolor"),
    (263, "Catasetum ferox", "Kraenzl.", 100, 200, [
        ("AM", "Maroa", ""),
    ], ""),
    (263, "Catasetum gomezii", "G.A. Romero & Carnevali", 50, 100, [
        ("AM", "Río Cataniapo", ""),
    ], ""),
    (263, "Catasetum longifolium", "Lindl.", 100, 700, [
        ("BO", "near Santa Elena de Uairén", ""),
        ("AM", "Río Baría", ""),
        ("AM", "Río Autana and its tributaries", ""),
        ("AM", "Río Cuao", ""),
    ], ""),
    (264, "Catasetum macrocarpum", "Rich. ex Kunth", 50, 200, [
        ("BO", "Río Caura", ""),
        ("BO", "Río Suapure", ""),
        ("AM", "Río Cataniapo", ""),
    ], ""),
    (264, "Catasetum maroaënse", "G.A. Romero & C. Gómez", 100, 200, [
        ("AM", "near Maroa", ""),
    ], ""),
    (264, "Catasetum merchae", "G.A. Romero", 50, 100, [
        ("AM", "Río Cataniapo", ""),
    ], ""),
    (264, "Catasetum microglossum", "Rolfe", 50, 100, [
        ("AM", "between Solano and San Carlos de Río Negro", ""),
    ], ""),
    (264, "Catasetum parguazense", "G.A. Romero & Carnevali", 50, 1000, [
        ("BO", "Río Carrao basin", ""),
        ("BO", "Río Parguaza", ""),
    ], ""),
    (264, "Catasetum pileatum", "Rchb. f.", 50, 200, [
        ("BO", "Río Parguaza", ""),
        ("AM", "upper Río Orinoco basin", ""),
    ], ""),
    (264, "Catasetum planiceps", "Lindl.", 50, 500, [
        ("BO", "Cerro Altamira", ""),
        ("BO", "Cerro Bolívar", ""),
        ("BO", "Cerro Toribio", ""),
        ("BO", "Río Paragua", ""),
        ("BO", "Roraima-tepui", ""),
        ("AM", "around Puerto Ayacucho", ""),
    ], ""),
    (264, "Catasetum rivularium", "Barb. Rodr.", 100, 200, [
        ("AM", "Caño Cabeza de Manteco", ""),
        ("AM", "Río Autana", ""),
    ], ""),
    (264, "Catasetum ×roseo-album", "(Hook.) Lindl.", 50, 100, [
        ("BO", "Canaima", ""),
        ("BO", "Río Parguaza", ""),
        ("AM", "La Esmeralda", ""),
        ("AM", "near Puerto Ayacucho", ""),
        ("AM", "Río Cataniapo basin", ""),
        ("AM", "Río Sipapo basin", ""),
    ], "híbrido natural entre C. discolor y C. longifolium"),
    (265, "Catasetum ×tapiriceps", "Rchb. f.", 50, 100, [
        ("BO", "Río Parguaza", ""),
        ("AM", "", "impreso northeastern Amazonas"),
    ], "híbrido natural entre C. macrocarpum y C. pileatum"),
    (265, "Catasetum ×wendlingeri", "Foldats", 50, 100, [
        ("BO", "Caripo", ""),
        ("AM", "around Puerto Ayacucho", ""),
    ], "híbrido natural entre C. pileatum y C. planiceps"),
    (265, "Catasetum yavitaënse", "G.A. Romero & C. Gómez", 100, 200, [
        ("AM", "Caño Pasa", ""),
        ("AM", "Río Cataniapo basin", ""),
        ("AM", "near Yavita", ""),
    ], ""),

    # 21. Cattleya (p. 270)
    (270, "Cattleya jenmanii", "Rolfe", 600, 1100, [
        ("BO", "basin of upper Río Caroní", ""),
        ("BO", "Río Caura", ""),
    ], ""),
    (270, "Cattleya lawrenceana", "Rchb. f.", 400, 1900, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Cerro Guaiquinima", ""),
        ("BO", "Gran Sabana", ""),
        ("AM", "Cerro Sipapo", ""),
    ], ""),
    (270, "Cattleya violacea", "(H.B.K.) Rolfe", 0, 600, [
        ("AM", "", "impreso widespread in the flora area"),
        ("BO", "", "impreso widespread in the flora area"),
        ("DA", "", "impreso widespread in the flora area"),
    ], "impreso near sea level to 300(-600) m"),

    # 22. Caularthron (p. 272)
    (272, "Caularthron bicornutum", "(Hook.) Raf.", 100, 300, [
        ("BO", "Río Icabarú", ""),
        ("BO", "Río Uaiparú", ""),
        ("AM", "basin of Río Casiquiare", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Negro", ""),
        ("AM", "Río Ventuari", ""),
    ], ""),
    (272, "Caularthron bilamellatum", "(Rchb. f.) R.E. Schult.", 200, 400, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "near Puerto Ordaz", ""),
        ("BO", "Represa Guri", ""),
        ("BO", "lower Río Caura basin", ""),
    ], ""),

    # 23. Chaubardia (p. 274)
    (274, "Chaubardia surinamensis", "Rchb. f.", 300, 500, [
        ("BO", "upper Río Paragua", ""),
        ("BO", "Río Erebato", ""),
        ("BO", "Salto Chalimano on Río Paramichi", ""),
    ], ""),

    # 24. Chaubardiella (p. 275)
    (275, "Chaubardiella tigrina", "(Garay & Dunst.) Garay", 600, 800, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "base of Salto Ángel", ""),
    ], ""),

    # 25. Cheiradenia (p. 276)
    (276, "Cheiradenia cuspidata", "Lindl.", 300, 900, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Campamento La Reforma-CVG", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Río Aonda on Auyán-tepui", ""),
        ("BO", "Río Chicanán", ""),
        ("BO", "Río Paragua", ""),
        ("BO", "base of Salto Ángel", ""),
        ("BO", "Serranía de Imataca", ""),
    ], ""),

    # 26. Chelyorchis (p. 277)
    (277, "Chelyorchis ampliata", "(Lindl.) Dressler & N.H. Williams", 0, 200, [
        ("DA", "Río Amacuro", ""),
        ("BO", "lower Río Caroní", ""),
    ], "impreso near sea level to 200 m"),

    # 27. Cleistes (pp. 279-280)
    (279, "Cleistes huberi", "Carnevali & I. Ramírez", 2100, 2800, [
        ("BO", "Aparamán-tepui", ""),
        ("BO", "Kukenán-tepui", ""),
        ("BO", "Roraima-tepui", ""),
        ("BO", "Tramen-tepui", ""),
        ("BO", "Yuruaní-tepui", ""),
    ], ""),
    (279, "Cleistes lepida", "(Rchb. f.) Schltr.", 2000, 2300, [
        ("BO", "Macizo del Chimantá [Toronó-tepui]", ""),
    ], "nota: colecciones venezolanas podrían representar especie distinta"),
    (279, "Cleistes parviflora", "Lindl.", 1100, 2600, [
        ("BO", "", "impreso common in Bolívar and Amazonas"),
        ("AM", "", "impreso common in Bolívar and Amazonas"),
    ], "impreso (1100-)1500-2600 m"),
    (279, "Cleistes rosea", "Lindl.", 50, 1300, [
        ("BO", "", "impreso Bolívar (widespread)"),
        ("AM", "", "impreso Amazonas (widespread)"),
    ], ""),
    (279, "Cleistes stricta", "(C. Schweinf.) Garay & Dunst.", 1500, 2200, [
        ("BO", "Jaua-Sarisariñama massif", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),
    (279, "Cleistes tenuis", "(Rchb. f.) Schltr.", 50, 1200, [
        ("BO", "Río Uairén", ""),
        ("AM", "basin of Río Casiquiare", ""),
        ("AM", "Río Negro", ""),
        ("AM", "Río Sipapo", ""),
    ], "impreso 50-400(-1200) m"),
    (279, "Cleistes triflora", "(C. Schweinf.) Carnevali & I. Ramírez", 1300, 1900, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Kavanayén", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Roraima-tepui", ""),
    ], ""),
    (280, "Cleistes unifoliata", "(C. Schweinf.) Carnevali & I. Ramírez", 900, 2200, [
        ("BO", "Amaruay-tepui", ""),
        ("BO", "Cerro Guanacoco", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Ptari-tepui", ""),
    ], ""),

    # 28. Clowesia (p. 281)
    (281, "Clowesia warczewiczii", "(Lindl. & Paxton) Dodson", 50, 500, [
        ("BO", "Río Paragua", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Sipapo", ""),
    ], ""),

    # 29. Cochleanthes (p. 282)
    (282, "Cochleanthes flabelliformis", "(Sw.) R.E. Schult. & Garay", 600, 600, [
        ("BO", "Altiplanicie de Nuria", ""),
    ], "impreso ca. 600 m"),

    # 30. Comparettia (p. 284)
    (284, "Comparettia falcata", "Poepp. & Endl.", 1000, 2000, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),

    # 31. Coryanthes (pp. 285-287)
    (285, "Coryanthes albertinae", "H. Karst.", 50, 500, [
        ("BO", "Gran Sabana", "impreso Gran Sabana according to Dunsterville"),
        ("AM", "Río Cataniapo", ""),
        ("AM", "upper Río Orinoco", ""),
    ], ""),
    (285, "Coryanthes cataniapoënsis", "G.A. Romero & Carnevali", 100, 100, [
        ("AM", "Río Cataniapo", ""),
    ], "impreso ca. 100 m"),
    (285, "Coryanthes feildingii", "Lindl.", 400, 500, [
        ("BO", "Río Icabarú", ""),
        ("BO", "upper Río Caura", ""),
    ], ""),
    (285, "Coryanthes gomezii", "G.A. Romero & G. Gerlach", 100, 200, [
        ("AM", "Río Cataniapo", ""),
    ], ""),
    (285, "Coryanthes macrantha", "(Hook.) Hook.", 50, 500, [
        ("BO", "near Isla Anacoco", ""),
        ("BO", "Río Caura", ""),
        ("BO", "between Río Icabarú and Uaiparú", ""),
        ("AM", "Río Cataniapo", ""),
    ], ""),
    (287, "Coryanthes maculata", "Hook.", 800, 1000, [
        ("BO", "Río Caruay", ""),
    ], ""),
    (287, "Coryanthes pegiae", "G.A. Romero", 50, 100, [
        ("AM", "Raudal Rabipelado", ""),
        ("AM", "Río Cataniapo", ""),
    ], ""),
    (287, "Coryanthes rutkisii", "Foldats", 1000, 1500, [
        ("BO", "Luepa", ""),
    ], ""),

    # 32. Cranichis (p. 287)
    (287, "Cranichis diphylla", "Sw.", 500, 1000, [
        ("BO", "Río Maurak headwaters near El Paují", ""),
    ], ""),

    # 33. Cryptarrhena (p. 289)
    (289, "Cryptarrhena kegelii", "Rchb. f.", 600, 800, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Auyán-tepui", ""),
    ], ""),

    # 34. Cryptocentrum (pp. 290-291)
    (290, "Cryptocentrum dunstervilleorum", "Carnevali & G.A. Romero", 600, 1400, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "headwaters of Río Chicanán", ""),
    ], ""),
    (291, "Cryptocentrum peruvianum subsp. peruvianum", "", 500, 1600, [
        ("AM", "Caño Piedra on Cerro Sipapo massif", ""),
    ], "única subespecie en el área de la flora"),

    # 35. Cyclopogon (pp. 291-292)
    (291, "Cyclopogon cranichoides", "(Griseb.) Schltr.", 300, 700, [
        ("BO", "Altiplanicie de Nuria", ""),
    ], ""),
    (291, "Cyclopogon elatus", "(Sw.) Schltr.", 500, 600, [
        ("BO", "Altiplanicie de Nuria", ""),
    ], ""),

    # 36. Cycnoches (pp. 294-296)
    (294, "Cycnoches chlorochilon", "Klotzsch", 50, 100, [
        ("BO", "Río Cuchivero", ""),
    ], "nota menciona polinarios en abejas Eulaema cingulata en Río Cataniapo (AM), sin ejemplar vegetal"),
    (294, "Cycnoches haagii", "Barb. Rodr.", 50, 1000, [
        ("BO", "Kavanayén", ""),
        ("BO", "Río Paragua", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Padamo", ""),
    ], ""),
    (295, "Cycnoches loddigesii", "Lindl.", 200, 1000, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Cerro Muribata", ""),
        ("BO", "Río Caura", ""),
        ("BO", "Salto Pará", ""),
    ], ""),
    (295, "Cycnoches lusiae", "G. Romero & Garay", None, None, [
        ("BO", "Distrito Cedeño", ""),
    ], "sin altitud impresa"),
    (295, "Cycnoches thurstonorum", "Dodson", 100, 100, [
        ("AM", "San Carlos de Río Negro", ""),
    ], "impreso ca. 100 m; determinación tentativa según el libro"),

    # 37. Cyrtopodium (pp. 297-298)
    (297, "Cyrtopodium andersonii", "(Lamb. ex Andrews) R. Br.", 300, 1500, [
        ("DA", "Serranía de Imataca", ""),
        ("BO", "between El Pao and San Félix", ""),
        ("BO", "Gran Sabana", ""),
        ("BO", "Río Caura", ""),
        ("AM", "Río Yureba", ""),
    ], ""),
    (297, "Cyrtopodium cristatum", "Lindl.", 100, 1800, [
        ("BO", "Gran Sabana", ""),
        ("AM", "upper Río Ventuari", ""),
    ], ""),
    (297, "Cyrtopodium fowliei", "L.C. Menezes", 800, 900, [
        ("BO", "San Ignacio", ""),
    ], ""),
    (297, "Cyrtopodium graniticum", "G.A. Romero & Carnevali", 50, 100, [
        ("AM", "Piedra Cocuy", ""),
        ("AM", "Puerto Ayacucho", ""),
    ], ""),
    (297, "Cyrtopodium parviflorum", "Lindl.", 200, 1800, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Auyán-tepui", ""),
        ("BO", "near Kavanayén", ""),
        ("BO", "Río El Toro", ""),
        ("BO", "Roraima-tepui", ""),
        ("BO", "near Santa Elena de Uairén", ""),
    ], ""),

    # 38. Diadenium (p. 298)
    (298, "Diadenium barkeri", "(Lindl.) Benth. & Hook. f.", 500, 900, [
        ("BO", "near Perai-tepui", ""),
        ("BO", "Icabarú", ""),
    ], ""),

    # 39. Dichaea (pp. 301-305)
    (301, "Dichaea ancoraelabia", "C. Schweinf.", 100, 300, [
        ("AM", "Raudal Remo on Río Siapa", ""),
        ("AM", "basin of Río Casiquiare", ""),
        ("AM", "Río Cunucunuma", ""),
        ("AM", "Río Ocamo", ""),
    ], ""),
    (301, "Dichaea camaridioides", "Schltr.", 1200, 1300, [
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "upper Río Yameduaka near Cerro Duida", ""),
    ], ""),
    (302, "Dichaea hookeri", "Garay & Sweet", 100, 500, [
        ("DA", "Río Acure", ""),
        ("BO", "Río Caroní basin", ""),
        ("BO", "southwest of Urimán", ""),
        ("AM", "basin of Río Atabapo", ""),
        ("AM", "Río Negro", ""),
        ("AM", "Río Ventuari", ""),
    ], ""),
    (302, "Dichaea hystricina", "Rchb. f.", 600, 1700, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "basin of Río Caroní", ""),
        ("BO", "Río Cuyuní", ""),
        ("BO", "Serranía de Maigualida", ""),
        ("AM", "Cerro Aracamuni", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], ""),
    (302, "Dichaea kegelii", "Rchb. f.", 300, 400, [
        ("BO", "Cerro Ichún", ""),
        ("BO", "93 km south of El Dorado", ""),
    ], ""),
    (302, "Dichaea latifolia var. longa", "(Schltr.) Folsom", 500, 1500, [
        ("BO", "Cerro Marutaní", ""),
        ("BO", "Sierra Pakaraima", ""),
        ("BO", "Urimán", ""),
    ], "única variedad en el área de la flora"),
    (302, "Dichaea panamensis", "Lindl.", 50, 600, [
        ("DA", "Sacupana", ""),
        ("BO", "El Paují", ""),
        ("BO", "near Cerro Guaiquinima", ""),
        ("AM", "Río Cataniapo basin", ""),
        ("AM", "Río Sipapo basin", ""),
    ], ""),
    (303, "Dichaea pendula", "(Aubl.) Cogn.", 800, 2100, [
        ("AM", "Sierra de la Neblina", ""),
        ("BO", "Cerro Uroi", ""),
        ("BO", "El Paují", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("BO", "Ptari-tepui", ""),
        ("BO", "Roraima-tepui", ""),
    ], "impreso (800-)1000-2100 m"),
    (303, "Dichaea picta", "Rchb. f.", 50, 1000, [
        ("DA", "Río Amacuro", ""),
        ("DA", "Río Araguao", ""),
        ("DA", "Río Grande", ""),
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Río Caroní", ""),
        ("BO", "Río Caura", ""),
        ("BO", "Río Parguaza", ""),
        ("AM", "Cerro Yutajé", ""),
        ("AM", "Río Casiquiare", ""),
        ("AM", "Río Negro", ""),
    ], ""),
    (303, "Dichaea robusta", "Schltr.", 50, 1500, [
        ("DA", "Agua Muerta", ""),
        ("BO", "basin of Río Caroní", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], "impreso (50-)400-1500 m"),
    (303, "Dichaea splitgerberi", "Rchb. f.", 50, 1300, [
        ("DA", "Río Acure", ""),
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "El Paují", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Ptari-tepui", ""),
        ("BO", "San Ignacio de Yuruaní", ""),
        ("AM", "Cerro Aratitiyope", ""),
        ("AM", "Cerro Huachamacari", ""),
        ("AM", "Cerro Duida", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "near San Carlos de Río Negro", ""),
        ("AM", "northwest of Yutajé", ""),
    ], ""),
    (304, "Dichaea tachirensis", "G.A. Romero & Carnevali", 1000, 2000, [
        ("AM", "Cerro Marahuaka", ""),
    ], "incluida por cita de Dunsterville & Garay (1979); autores no vieron ejemplar del área"),
    (304, "Dichaea trinitensis", "Gleason", 50, 200, [
        ("AM", "basin of Río Casiquiare", ""),
        ("AM", "basin of Río Cataniapo", ""),
        ("AM", "Río Sipapo", ""),
    ], ""),
    (305, "Dichaea trulla", "Rchb. f.", 100, 1500, [
        ("BO", "", "impreso Bolívar (widespread)"),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "basin of Río Casiquiare", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Negro", ""),
        ("AM", "Río Sipapo", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], "impreso 100-800(-1500) m"),
    (305, "Dichaea venezuelensis", "Carnevali & I. Ramírez", 400, 900, [
        ("BO", "Río Caroní basin", ""),
        ("AM", "Río Ararí", ""),
    ], ""),

    # 40. Dimerandra (p. 306)
    (306, "Dimerandra elegans", "(Focke) Siegerist", 0, 300, [
        ("DA", "Río Acure", ""),
        ("DA", "Sacupana", ""),
        ("BO", "", "impreso northwestern Bolívar"),
        ("AM", "near Samariapo", ""),
    ], "impreso near sea level to 300 m"),
    (306, "Dimerandra emarginata", "(G. Mey.) Hoehne", 0, 100, [
        ("DA", "", "impreso southeastern Delta Amacuro"),
        ("BO", "", "impreso northeastern Bolívar"),
    ], "impreso near sea level to 100 m"),

    # 41. Dipteranthus (p. 307)
    (307, "Dipteranthus planifolius", "(Rchb. f.) Garay", 400, 1100, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], ""),

    # 42. Discyphus (p. 308)
    (308, "Discyphus scopulariae", "(Rchb. f.) Schltr.", 200, 200, [
        ("BO", "Río Paragua", ""),
    ], "impreso ca. 200 m"),

    # 43. Dryadella (p. 309)
    (309, "Dryadella lueriana", "Carnevali & G.A. Romero", 1600, 1700, [
        ("BO", "Cerro Guaiquinima", ""),
    ], ""),

    # 44. Duckeella (pp. 310-311)
    (310, "Duckeella alticola", "C. Schweinf.", 1300, 2000, [
        ("BO", "", "impreso Bolívar (widespread)"),
        ("AM", "Cerro Huachamacari", ""),
    ], ""),
    (311, "Duckeella pauciflora", "Garay", 50, 500, [
        ("AM", "", "impreso Amazonas (widespread)"),
    ], "impreso 50-200(-500) m"),

    # 45. Dunstervillea (p. 311)
    (311, "Dunstervillea mirabilis", "Garay", 400, 1400, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Río Carrao", ""),
    ], ""),

    # 46. Elleanthus (pp. 313-315; E. malpighiiflorus p. 315 solo lado brasileño -> excluida)
    (313, "Elleanthus arpophyllostachys", "(Rchb. f.) Rchb. f.", 600, 1500, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Cerro Guaiquinima", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Macizo del Chimantá [Apacará-tepui]", ""),
        ("AM", "Cerro Aracamuni", ""),
    ], ""),
    (313, "Elleanthus caravata", "(Aubl.) Rchb. f.", 300, 1300, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Aparamán-tepui", ""),
        ("BO", "Jaua-Sarisariñama massif", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Río Paragua", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Cerro Yapacana", ""),
    ], ""),
    (313, "Elleanthus columnaris", "(Lindl.) Rchb. f.", 700, 2200, [
        ("BO", "Cerro Guaiquinima", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Serranía Marutaní", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], "impreso (700-)1200-2200 m"),
    (313, "Elleanthus confusus", "Garay", 700, 2600, [
        ("BO", "", "impreso Bolívar (widespread)"),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Cerro Yaví", ""),
        ("AM", "Sierra de la Neblina", ""),
    ], "impreso (700-)1400-2600 m"),
    (313, "Elleanthus gracilis", "(Rchb. f.) Rchb. f.", 100, 2200, [
        ("BO", "Macizo del Chimantá [Toronó-tepui]", ""),
        ("BO", "Roraima-tepui", ""),
        ("AM", "near San Carlos de Río Negro", "incluida con reserva por el libro (ca. 100 m, ejemplar en mal estado)"),
    ], "impreso (100-)1500-2200 m"),
    (313, "Elleanthus graminifolius", "(Barb. Rodr.) Løjtn.", 200, 1500, [
        ("BO", "", "impreso Bolívar (widespread)"),
        ("AM", "", "impreso Amazonas (widespread)"),
    ], "impreso (200-)500-1500 m"),
    (315, "Elleanthus norae", "Garay & Dunst.", 1300, 2600, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Macizo del Chimantá", ""),
        ("AM", "Cerro Coro Coro", ""),
        ("AM", "Cerro Marahuaka", ""),
        ("AM", "Sierra Parima", ""),
    ], "impreso (1300-)1600-2600 m"),
    (315, "Elleanthus sphaerocephalus", "Schltr.", 700, 1300, [
        ("BO", "La Escalera to Cerro Venamo region", ""),
        ("BO", "Río Chicanán", ""),
        ("AM", "Sierra Parima", ""),
    ], ""),
    (315, "Elleanthus wageneri", "(Rchb. f.) Rchb. f.", 1400, 1800, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], ""),

    # 47. Eloyella (p. 316)
    (316, "Eloyella panamensis", "(Dressler) Dodson", 100, 200, [
        ("BO", "Río Nichare", ""),
    ], ""),

    # 48. Eltroplectris (p. 316)
    (316, "Eltroplectris calcarata", "(Sw.) Garay & H.R. Sweet", 400, 500, [
        ("BO", "Cerro Arimagua southeast of Báquiro", ""),
    ], ""),

    # 49. Encyclia (pp. 319-324)
    (319, "Encyclia auyantepuiensis", "Carnevali & I. Ramírez", 1000, 1100, [
        ("BO", "Auyán-tepui", ""),
    ], ""),
    (320, "Encyclia chloroleuca", "(Hook.) Neumann", 100, 600, [
        ("DA", "Río Amacuro", ""),
        ("DA", "Serranía de Imataca", ""),
        ("BO", "near Icabarú", ""),
        ("BO", "Río Cuyuní basin", ""),
        ("AM", "Río Atacavi", ""),
        ("AM", "Río Cataniapo", ""),
        ("AM", "Río Sipapo", ""),
    ], ""),
    (320, "Encyclia conchaechila", "(Barb. Rodr.) Porto & Brade", 100, 200, [
        ("AM", "Río Sipapo basin", ""),
    ], "impreso ca. 100-200 m"),
    (320, "Encyclia cordigera", "(H.B.K.) Dressler", 50, 400, [
        ("BO", "Cerro Bolívar", ""),
        ("BO", "lower Río Caroní basin", ""),
        ("BO", "Río Paragua basin", ""),
        ("BO", "near Upata", ""),
        ("BO", "near Tumeremo", ""),
    ], "impreso ca. 50-400 m"),
    (320, "Encyclia diurna", "(Jacq.) Schltr.", 100, 200, [
        ("BO", "Serranía de Imataca", ""),
    ], "nota: material del área casi con certeza pertenece a otra especie según el libro"),
    (321, "Encyclia granitica", "(Bateman ex Lindl.) Schltr.", 0, 400, [
        ("DA", "", "impreso southern Delta Amacuro"),
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "Serranía de Imataca", ""),
        ("BO", "near Tumeremo", ""),
    ], "impreso near sea level to 400 m"),
    (321, "Encyclia guianensis", "Carnevali & G.A. Romero", 200, 500, [
        ("BO", "Altiplanicie de Nuria", ""),
        ("BO", "La Escalera to Cerro Venamo region", ""),
    ], ""),
    (321, "Encyclia ivonae", "Carnevali & G.A. Romero", 700, 1300, [
        ("BO", "Auyán-tepui", ""),
        ("BO", "Gran Sabana", ""),
        ("BO", "near Perai-tepui", ""),
    ], ""),
    (321, "Encyclia leucantha", "Schltr.", 50, 200, [
        ("BO", "", "impreso northern Bolívar"),
        ("AM", "", "impreso northern half of Amazonas"),
    ], "impreso ca. 50-200 m"),
    (321, "Encyclia pachyantha", "(Lindl.) Hoehne", 50, 50, [
        ("DA", "Río Amacuro", ""),
    ], "impreso ca. 50 m"),
    (324, "Encyclia pilosa", "(C. Schweinf.) Carnevali & I. Ramírez", 700, 1500, [
        ("AM", "Cerro Duida", ""),
        ("AM", "Cerro Parú", ""),
    ], ""),
    (324, "Encyclia remotiflora", "(C. Schweinf.) Carnevali & I. Ramírez", 100, 200, [
        ("AM", "Caño Guachapana", ""),
        ("AM", "Caño Temi", ""),
        ("AM", "Caño Yagua", ""),
        ("AM", "Río Atacavi", ""),
    ], ""),

    # 50. Epidendrum (solo 2 completas en p. 333; E. althausenii cortada p. 333-334 -> Lote 2)
    (333, "Epidendrum agathosmicum", "Rchb. f.", 100, 200, [
        ("AM", "between Samariapo and San Fernando de Atabapo", ""),
    ], ""),
    (333, "Epidendrum alsum", "Ridl.", 2700, 2900, [
        ("BO", "summit of Roraima-tepui", "impreso summit of Roraima-tepui and neighboring tepuis"),
    ], ""),
]
