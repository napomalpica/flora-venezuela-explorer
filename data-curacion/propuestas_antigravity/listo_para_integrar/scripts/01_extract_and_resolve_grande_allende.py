import csv, json, os, re, zipfile
from collections import defaultdict

BASE = r'C:\proyectos\portal_web_flora_venezuela'
OUT = os.path.join(BASE, 'data-curacion', 'propuestas_antigravity', 'listo_para_integrar')
os.makedirs(os.path.join(OUT, 'scripts'), exist_ok=True)

# ALL 300 vascular plant rows from Table 11.1 (pp. 219-228) of Grande Allende (2021)
# Tuple: (page, printed_name, group, family, invasiveness, footnote)
TABLE_11_1 = [
    # p. 219 (23 vascular rows; skips 3 algae + 1 liverwort Ricciocarpos natans)
    (219, "Selaginella kraussiana (Kunze) A. Braun", "Lycophyta", "Selaginellaceae", "4", ""),
    (219, "Nephrolepis brownii (Desv.) Hovenkamp & Miyam.", "Monilophyta", "Nephrolepidaceae", "3", ""),
    (219, "Nephrolepis cordifolia (L.) C. Presl", "Monilophyta", "Nephrolepidaceae", "3", ""),
    (219, "Pteris tripartita Sw.", "Monilophyta", "Pteridaceae", "2.5", ""),
    (219, "Pteris vittata L.", "Monilophyta", "Pteridaceae", "2.5", ""),
    (219, "Christella dentata (Forssk.) Brownsey & Jermy", "Monilophyta", "Thelypteridaceae", "4.5", ""),
    (219, "Macrothelypteris torresiana (Guadich.) Ching", "Monilophyta", "Thelypteridaceae", "4.5", ""),
    (219, "Amblovenatum opulentum (Kaulf.) J.P. Roux", "Monilophyta", "Thelypteridaceae", "4.5", ""),
    (219, "Asystasia gangetica (L.) T. Anderson ssp. gangetica", "Dicotyledoneae", "Acanthaceae", "2.5", ""),
    (219, "Asystasia gangetica (L.) T. Anderson ssp. micrantha (Nees) Ensermu", "Dicotyledoneae", "Acanthaceae", "2.5", ""),
    (219, "Barleria lupulina Lindl.", "Dicotyledoneae", "Acanthaceae", "2", ""),
    (219, "Hypoestes phyllostachya Baker", "Dicotyledoneae", "Acanthaceae", "2", ""),
    (219, "Thunbergia alata Bojer ex Sims", "Dicotyledoneae", "Acanthaceae", "4.5", ""),
    (219, "Chenopodiastrum murale (L.) S. Fuentes, Uotila & Borsch", "Dicotyledoneae", "Amaranthaceae", "2", ""),
    (219, "Cyathula prostrata (L.) Blume", "Dicotyledoneae", "Amaranthaceae", "3", ""),
    (219, "Gomphrena globosa L.", "Dicotyledoneae", "Amaranthaceae", "2.5", ""),
    (219, "Salsola kali L.", "Dicotyledoneae", "Amaranthaceae", "3", ""),
    (219, "Schinus terebinthifolia Raddi", "Dicotyledoneae", "Anacardiaceae", "3", ""),
    (219, "Calotropis gigantea (L.) Dryand.", "Dicotyledoneae", "Apocynaceae", "4", ""),
    (219, "Calotropis procera (Aiton) W.T. Aiton", "Dicotyledoneae", "Apocynaceae", "4", ""),
    (219, "Catharanthus roseus (L.) G. Don", "Dicotyledoneae", "Apocynaceae", "2", "a"),
    (219, "Cryptostegia grandiflora Roxb. R. Br.", "Dicotyledoneae", "Apocynaceae", "3", "a"),
    (219, "Cryptostegia madagascariensis Bojer ex Decne.", "Dicotyledoneae", "Apocynaceae", "3", ""),
    # p. 220 (32 rows)
    (220, "Gomphocarpus fruticosus (L.) W.T. Aiton", "Dicotyledoneae", "Apocynaceae", "2.5", ""),
    (220, "Stapelia gigantea N.E. Br.", "Dicotyledoneae", "Apocynaceae", "4.5", ""),
    (220, "Impatiens sodenii Engl. & Warb. ex Endl.", "Dicotyledoneae", "Balsaminaceae", "2", ""),
    (220, "Impatiens walleriana Hook. f.", "Dicotyledoneae", "Balsaminaceae", "4", ""),
    (220, "Cynoglossum amabile Stapf & J.R. Drumm.", "Dicotyledoneae", "Boraginaceae", "2", ""),
    (220, "Lappula squarrosa (Retz.) Dumort.", "Dicotyledoneae", "Boraginaceae", "3", ""),
    (220, "Cyanthillium cinereum (L.) H. Rob.", "Dicotyledoneae", "Compositae", "3", ""),
    (220, "Emilia sonchifolia (L.) DC. ex Wight", "Dicotyledoneae", "Compositae", "2.5", ""),
    (220, "Senecio vulgaris L.", "Dicotyledoneae", "Compositae", "2", ""),
    (220, "Silybum marianum (L.) Gaertn.", "Dicotyledoneae", "Compositae", "2", ""),
    (220, "Sonchus asper (L.) Hill", "Dicotyledoneae", "Compositae", "2.5", ""),
    (220, "Sonchus oleraceus L.", "Dicotyledoneae", "Compositae", "2.5", ""),
    (220, "Taraxacum officinale Weber ex F.H. Wigg.", "Dicotyledoneae", "Compositae", "4", ""),
    (220, "Tithonia diversifolia (Hemsl.) Gray", "Dicotyledoneae", "Compositae", "2.5", ""),
    (220, "Tithonia rotundifolia (Mill.) S.F. Blake", "Dicotyledoneae", "Compositae", "2", ""),
    (220, "Youngia japonica (L.) DC.", "Dicotyledoneae", "Compositae", "4", ""),
    (220, "Zinnia elegans Jacq.", "Dicotyledoneae", "Compositae", "3.5", ""),
    (220, "Brassica juncea (L.) Czern.", "Dicotyledoneae", "Cruciferae", "2", ""),
    (220, "Brassica nigra (L.) W.D.J. Koch", "Dicotyledoneae", "Cruciferae", "2", ""),
    (220, "Capsella bursa-pastoris (L.) Medik.", "Dicotyledoneae", "Cruciferae", "2", "a"),
    (220, "Cardamine africana L.", "Dicotyledoneae", "Cruciferae", "2", ""),
    (220, "Cardamine flexuosa With.", "Dicotyledoneae", "Cruciferae", "2", ""),
    (220, "Cardamine hirsuta L.", "Dicotyledoneae", "Cruciferae", "2", ""),
    (220, "Lepidium bipinnatifidum Desv.", "Dicotyledoneae", "Cruciferae", "2", ""),
    (220, "Lepidium didymum L.", "Dicotyledoneae", "Cruciferae", "2", ""),
    (220, "Lepidium virginicum L.", "Dicotyledoneae", "Cruciferae", "2", ""),
    (220, "Nasturtium officinale R. Br.", "Dicotyledoneae", "Cruciferae", "3.5", ""),
    (220, "Rorippa dubia (Pers.) H. Hara", "Dicotyledoneae", "Cruciferae", "2", ""),
    (220, "Rorippa indica (L.) Hiern", "Dicotyledoneae", "Cruciferae", "2", ""),
    (220, "Sisymbrium officinale (L.) Scop.", "Dicotyledoneae", "Cruciferae", "2", ""),
    (220, "Opuntia ficus-indica (L.) Mill.", "Dicotyledoneae", "Cactaceae", "3.5", ""),
    (220, "Hippobroma longiflora (L.) G. Don", "Dicotyledoneae", "Campanulaceae", "2", ""),
    # p. 221 (34 rows)
    (221, "Lonicera japonica Thunb.", "Dicotyledoneae", "Caprifoliaceae", "2", ""),
    (221, "Cerastium fontanum ssp. vulgare (Hartm.) Greuter & Burdet", "Dicotyledoneae", "Caryophyllaceae", "2", ""),
    (221, "Cerastium glomeratum Thuill.", "Dicotyledoneae", "Caryophyllaceae", "2", ""),
    (221, "Polycarpon tetraphyllum (L.) L.", "Dicotyledoneae", "Caryophyllaceae", "2", ""),
    (221, "Sagina procumbens L.", "Dicotyledoneae", "Caryophyllaceae", "2", ""),
    (221, "Silene gallica L.", "Dicotyledoneae", "Caryophyllaceae", "2", ""),
    (221, "Silene vulgaris (Moench) Garcke", "Dicotyledoneae", "Caryophyllaceae", "2", ""),
    (221, "Stellaria media (L.) Villars", "Dicotyledoneae", "Caryophyllaceae", "2", ""),
    (221, "Casuarina equisetifolia L.", "Dicotyledoneae", "Casuarinaceae", "3", ""),
    (221, "Terminalia catappa L.", "Dicotyledoneae", "Combretaceae", "4", ""),
    (221, "Convolvulus arvensis L.", "Dicotyledoneae", "Convolvulaceae", "2", ""),
    (221, "Ipomoea aquatica Forssk.", "Dicotyledoneae", "Convolvulaceae", "2", "b"),
    (221, "Ipomoea batatas (L.) Lam. cv.", "Dicotyledoneae", "Convolvulaceae", "2.5", ""),
    (221, "Ipomoea cairica (L.) Sweet", "Dicotyledoneae", "Convolvulaceae", "3", ""),
    (221, "Ipomoea dumetorum Willd.", "Dicotyledoneae", "Convolvulaceae", "2", "b"),
    (221, "Ipomoea fimbriosepala Choisy", "Dicotyledoneae", "Convolvulaceae", "2", ""),
    (221, "Ipomoea mauritiana Jacq.", "Dicotyledoneae", "Convolvulaceae", "2", ""),
    (221, "Ipomoea ochracea (Lindl.) G.Don", "Dicotyledoneae", "Convolvulaceae", "2.5", ""),
    (221, "Ipomoea purpurea (L.) Roth", "Dicotyledoneae", "Convolvulaceae", "2.5", ""),
    (221, "Ipomoea quamoclit L.", "Dicotyledoneae", "Convolvulaceae", "2", ""),
    (221, "Ipomoea tricolor Cav.", "Dicotyledoneae", "Convolvulaceae", "2", ""),
    (221, "Kalanchoe delagoensis Eckl. & Zeyh.", "Dicotyledoneae", "Crassulaceae", "3", ""),
    (221, "Kalanchoe x houghtonii D.B. Ward", "Dicotyledoneae", "Crassulaceae", "3", ""),
    (221, "Kalanchoe pinnata (Lam.) Pers.", "Dicotyledoneae", "Crassulaceae", "3", ""),
    (221, "Sedum dendroideum Moc. & Sessé ex DC.", "Dicotyledoneae", "Crassulaceae", "3", ""),
    (221, "Cucumis anguria L. var. anguria", "Dicotyledoneae", "Cucurbitaceae", "2", ""),
    (221, "Cucumis dipsaceus Ehrenb. ex Spach", "Dicotyledoneae", "Cucurbitaceae", "2", ""),
    (221, "Luffa aegyptiaca Mill.", "Dicotyledoneae", "Cucurbitaceae", "2", ""),
    (221, "Luffa cylindrica (L.) M. Roem.", "Dicotyledoneae", "Cucurbitaceae", "2", ""),
    (221, "Momordica charantia L.", "Dicotyledoneae", "Cucurbitaceae", "2.5", ""),
    (221, "Ricinus communis L.", "Dicotyledoneae", "Euphorbiaceae", "2.5", ""),
    (221, "Euphorbia cf. candelabrum Welw.", "Dicotyledoneae", "Euphorbiaceae", "3.5", ""),
    (221, "Abrus precatorius L.", "Dicotyledoneae", "Fabaceae", "3", ""),
    (221, "Abrus pulchellus Wall. ex Thwaites", "Dicotyledoneae", "Fabaceae", "3", ""),
    # p. 222 (33 rows)
    (222, "Albizia lebbeck (L.) Benth.", "Dicotyledoneae", "Fabaceae", "3", ""),
    (222, "Crotalaria spectabilis Roth", "Dicotyledoneae", "Fabaceae", "2", ""),
    (222, "Indigofera tinctoria L.", "Dicotyledoneae", "Fabaceae", "2", ""),
    (222, "Leucaena leucocephala (Lam.) de Wit", "Dicotyledoneae", "Fabaceae", "3.5", ""),
    (222, "Medicago polymorpha L.", "Dicotyledoneae", "Fabaceae", "2.5", ""),
    (222, "Mimosa scabrella Benth.", "Dicotyledoneae", "Fabaceae", "4", ""),
    (222, "Mucuna pruriens (L.) DC.", "Dicotyledoneae", "Fabaceae", "2", ""),
    (222, "Parkinsonia aculeata L.", "Dicotyledoneae", "Fabaceae", "2", ""),
    (222, "Trifolium repens L.", "Dicotyledoneae", "Fabaceae", "4", ""),
    (222, "Vicia sativa L.", "Dicotyledoneae", "Fabaceae", "2", ""),
    (222, "Zornia diphylla (L.) Pers.", "Dicotyledoneae", "Fabaceae", "2.5", ""),
    (222, "Erodium cicutarium (L.) L'Her. ex Ait.", "Dicotyledoneae", "Geraniaceae", "2.5", ""),
    (222, "Erodium moschatum (L.) L'Her. ex Ait.", "Dicotyledoneae", "Geraniaceae", "2.5", ""),
    (222, "Geranium bicknellii Britton", "Dicotyledoneae", "Geraniaceae", "2.5", ""),
    (222, "Scaevola taccada (Gaertn.) Roxb.", "Dicotyledoneae", "Goodeniaceae", "4", ""),
    (222, "Ajuga reptans L.", "Dicotyledoneae", "Lamiaceae", "3.5", ""),
    (222, "Leonotis nepetifolia (L.) R. Br.", "Dicotyledoneae", "Lamiaceae", "2", ""),
    (222, "Leonurus japonicus Houtt.", "Dicotyledoneae", "Lamiaceae", "2", ""),
    (222, "Mentha × piperita L.", "Dicotyledoneae", "Lamiaceae", "2", "a"),
    (222, "Mentha spicata L.", "Dicotyledoneae", "Lamiaceae", "2", "a"),
    (222, "Abelmoschus esculentus (L.) Moench", "Dicotyledoneae", "Malvaceae", "2", ""),
    (222, "Abelmoschus manihot (L.) Medik.", "Dicotyledoneae", "Malvaceae", "2", ""),
    (222, "Abelmoschus moschatus Medik.", "Dicotyledoneae", "Malvaceae", "2", ""),
    (222, "Hibiscus mechowii Garcke", "Dicotyledoneae", "Malvaceae", "3", ""),
    (222, "Malva parviflora L.", "Dicotyledoneae", "Malvaceae", "2", ""),
    (222, "Malva sylvestris L.", "Dicotyledoneae", "Malvaceae", "2", ""),
    (222, "Thespesia populnea (L.) Sol. ex Corrêa", "Dicotyledoneae", "Malvaceae", "3", ""),
    (222, "Azadirachta indica A. Juss.", "Dicotyledoneae", "Meliaceae", "3.5", ""),
    (222, "Nymphoides indica (L.) Kuntze", "Dicotyledoneae", "Menyanthaceae", "3", ""),
    (222, "Ficus benjamina L.", "Dicotyledoneae", "Moraceae", "2", ""),
    (222, "Ficus elastica Roxb. ex Hornem.", "Dicotyledoneae", "Moraceae", "2", ""),
    (222, "Ficus lyrata Warb.", "Dicotyledoneae", "Moraceae", "2", ""),
    (222, "Ficus microcarpa L.f.", "Dicotyledoneae", "Moraceae", "2", ""),
    # p. 223 (32 rows)
    (223, "Ficus religiosa L.", "Dicotyledoneae", "Moraceae", "2.5", ""),
    (223, "Syzygium jambos (L.) Alston", "Dicotyledoneae", "Myrtaceae", "3.5", ""),
    (223, "Fraxinus uhdei (Wenz.) Lingelsh.", "Dicotyledoneae", "Oleaceae", "3.5", ""),
    (223, "Fuchsia boliviana Carrière", "Dicotyledoneae", "Onagraceae", "2", ""),
    (223, "Oxalis tetraphylla Cav.", "Dicotyledoneae", "Oxalidaceae", "2", "b"),
    (223, "Argemone mexicana L.", "Dicotyledoneae", "Papaveraceae", "2", ""),
    (223, "Passiflora edulis L.", "Dicotyledoneae", "Passifloraceae", "2", "a"),
    (223, "Turnera ulmifolia L. var. ulmifolia", "Dicotyledoneae", "Passifloraceae", "2.5", "b"),
    (223, "Sesamum orientale L.", "Dicotyledoneae", "Pedaliaceae", "2.5", ""),
    (223, "Angelonia salicariifolia Humb. & Bonpl.", "Dicotyledoneae", "Plantaginaceae", "3", ""),
    (223, "Digitalis purpurea L.", "Dicotyledoneae", "Plantaginaceae", "3", ""),
    (223, "Maurandya scandens (Cav.) Pers.", "Dicotyledoneae", "Plantaginaceae", "2", ""),
    (223, "Plantago major L.", "Dicotyledoneae", "Plantaginaceae", "2", "a"),
    (223, "Veronica persica Poir.", "Dicotyledoneae", "Plantaginaceae", "2.5", ""),
    (223, "Veronica serpyllifolia L. var. serpyllifolia", "Dicotyledoneae", "Plantaginaceae", "3", ""),
    (223, "Antigonon leptopus Hook. & Arn.", "Dicotyledoneae", "Polygonaceae", "2", ""),
    (223, "Persicaria capitata (Buch.-Ham. ex D.Don) H.Gross", "Dicotyledoneae", "Polygonaceae", "4", ""),
    (223, "Persicaria nepalensis (Meisn.) H. Gross", "Dicotyledoneae", "Polygonaceae", "4", ""),
    (223, "Polygonum capitatum Korth. ex Meisn.", "Dicotyledoneae", "Polygonaceae", "3.5", ""),
    (223, "Rumex acetosella L.", "Dicotyledoneae", "Polygonaceae", "4.5", ""),
    (223, "Rumex conglomeratus Murray", "Dicotyledoneae", "Polygonaceae", "2", ""),
    (223, "Rumex crispus L.", "Dicotyledoneae", "Polygonaceae", "2", ""),
    (223, "Rumex obtusifolius L.", "Dicotyledoneae", "Polygonaceae", "2", ""),
    (223, "Anagallis arvensis L.", "Dicotyledoneae", "Primulaceae", "2", ""),
    (223, "Anagallis pumila Sw.", "Dicotyledoneae", "Primulaceae", "2", ""),
    (223, "Anagallis filiformis Cham. & Schltdl.", "Dicotyledoneae", "Primulaceae", "2", ""),
    (223, "Ziziphus mauritiana Lam.", "Dicotyledoneae", "Rhamnaceae", "2.5", ""),
    (223, "Alchemilla vulgaris L.", "Dicotyledoneae", "Rosaceae", "2", ""),
    (223, "Duchesnea indica (André) Focke", "Dicotyledoneae", "Rosaceae", "3", ""),
    (223, "Rubus illecebrosus Focke", "Dicotyledoneae", "Rosaceae", "2.5", ""),
    (223, "Rubus niveus Thunb.", "Dicotyledoneae", "Rosaceae", "3", ""),
    (223, "Rubus rosifolius Sm.", "Dicotyledoneae", "Rosaceae", "2.5", ""),
    # p. 224 (31 rows)
    (224, "Coffea arabica L.", "Dicotyledoneae", "Rubiaceae", "3", ""),
    (224, "Morinda citrifolia L.", "Dicotyledoneae", "Rubiaceae", "2", ""),
    (224, "Capsicum annuum L.", "Dicotyledoneae", "Solanaceae", "2", ""),
    (224, "Datura stramonium L.", "Dicotyledoneae", "Solanaceae", "2", ""),
    (224, "Nicotiana glauca Graham", "Dicotyledoneae", "Solanaceae", "3", ""),
    (224, "Nicotiana tabacum L.", "Dicotyledoneae", "Solanaceae", "2", ""),
    (224, "Physalis peruviana L.", "Dicotyledoneae", "Solanaceae", "2", ""),
    (224, "Solanum lycopersicum L.", "Dicotyledoneae", "Solanaceae", "2", ""),
    (224, "Sphenoclea zeylanica Gaertn.", "Dicotyledoneae", "Sphenocleaceae", "3", ""),
    (224, "Urtica dioica L.", "Dicotyledoneae", "Urticaceae", "2", ""),
    (224, "Lantana × strigocamara R.W. Sanders", "Dicotyledoneae", "Verbenaceae", "2.5", "b"),
    (224, "Tribulus cistoides L.", "Dicotyledoneae", "Zygophyllaceae", "3", ""),
    (224, "Tribulus terrestris L.", "Dicotyledoneae", "Zygophyllaceae", "3", "b"),
    (224, "Tribulus zeyheri subsp. macranthus (Hassk.) Hadidi", "Dicotyledoneae", "Zygophyllaceae", "3", ""),
    (224, "Zephyranthes carinata Herb", "Monocotyledoneae", "Amaryllidaceae", "2.5", "a"),
    (224, "Zephyranthes rosea Lindl.", "Monocotyledoneae", "Amaryllidaceae", "2.5", "a"),
    (224, "Typhonium roxburghii Schott", "Monocotyledoneae", "Araceae", "2", "a"),
    (224, "Zantedeschia aethiopica L.", "Monocotyledoneae", "Araceae", "2", "a"),
    (224, "Callisia gentlei var. elegans (Alexander ex H.E.Moore) D.R.Hunt", "Monocotyledoneae", "Commelinaceae", "2", "a"),
    (224, "Callisia fragrans (Lindl.) Woodson", "Monocotyledoneae", "Commelinaceae", "3", "a"),
    (224, "Callisia insignis C.B. Clarke", "Monocotyledoneae", "Commelinaceae", "2", "a"),
    (224, "Commelina diffusa Burm. f.", "Monocotyledoneae", "Commelinaceae", "4", ""),
    (224, "Murdannia nudiflora (L.) Brenan", "Monocotyledoneae", "Commelinaceae", "3.5", ""),
    (224, "Tradescantia fluminensis Vell.", "Monocotyledoneae", "Commelinaceae", "2.5", "a"),
    (224, "Tradescantia pallida (Rose) D.R. Hunt", "Monocotyledoneae", "Commelinaceae", "2", ""),
    (224, "Tradescantia zebrina Bosse var. zebrina", "Monocotyledoneae", "Commelinaceae", "3.5", ""),
    (224, "Tradescantia spathacea Sw.", "Monocotyledoneae", "Commelinaceae", "2", ""),
    (224, "Cyperus alternifolius ssp. flabelliformis Kük.", "Monocotyledoneae", "Cyperaceae", "3", ""),
    (224, "Cyperus macrostachyos Lam.", "Monocotyledoneae", "Cyperaceae", "2", ""),
    (224, "Cyperus iria L.", "Monocotyledoneae", "Cyperaceae", "3.5", ""),
    (224, "Cyperus papyrus L.", "Monocotyledoneae", "Cyperaceae", "2", "a"),
    # p. 225 (31 rows)
    (225, "Cyperus rotundus L.", "Monocotyledoneae", "Cyperaceae", "2.5", ""),
    (225, "Dioscorea alata L.", "Monocotyledoneae", "Dioscoreaceae", "3", ""),
    (225, "Dioscorea cayennensis Lam.", "Monocotyledoneae", "Dioscoreaceae", "3", ""),
    (225, "Agrostis capillaris L.", "Monocotyledoneae", "Gramineae", "3", ""),
    (225, "Agrostis stolonifera L.", "Monocotyledoneae", "Gramineae", "3", ""),
    (225, "Alopecurus geniculatus L.", "Monocotyledoneae", "Gramineae", "3", ""),
    (225, "Andropogon gayanus Kunth", "Monocotyledoneae", "Gramineae", "2.5", "a"),
    (225, "Anthoxanthum odoratum L.", "Monocotyledoneae", "Gramineae", "3", ""),
    (225, "Arthraxon hispidus (Thunb.) Makino", "Monocotyledoneae", "Gramineae", "2", ""),
    (225, "Arundo donax L.", "Monocotyledoneae", "Gramineae", "3.5", ""),
    (225, "Avena fatua L.", "Monocotyledoneae", "Gramineae", "2", ""),
    (225, "Avena sterilis ssp. ludoviciana (Durieu) Nyman", "Monocotyledoneae", "Gramineae", "2.5", ""),
    (225, "Bothriochloa insculpta (Hochst. ex A. Rich.) A. lamus", "Monocotyledoneae", "Gramineae", "2", ""),
    (225, "Bothriochloa ischaemum (L.) Keng", "Monocotyledoneae", "Gramineae", "2", ""),
    (225, "Bothriochloa pertusa (L.) A. Camus", "Monocotyledoneae", "Gramineae", "2.5", ""),
    (225, "Briza maxima L.", "Monocotyledoneae", "Gramineae", "2", "a"),
    (225, "Briza minor L.", "Monocotyledoneae", "Gramineae", "2", ""),
    (225, "Cenchrus ciliaris L.", "Monocotyledoneae", "Gramineae", "5", ""),
    (225, "Cenchrus longispinus (Hack.) Fernald", "Monocotyledoneae", "Gramineae", "2", ""),
    (225, "Cenchrus clandestinus (Hochst. ex Chiov.) Morrone", "Monocotyledoneae", "Gramineae", "4.5", ""),
    (225, "Cenchrus polystachios (L.) Morrone", "Monocotyledoneae", "Gramineae", "3", ""),
    (225, "Cenchrus purpureus (Schumach.) Morrone", "Monocotyledoneae", "Gramineae", "4.5", ""),
    (225, "Cenchrus setaceus (Forssk.) Morrone", "Monocotyledoneae", "Gramineae", "3", ""),
    (225, "Chloris gayana Kunth", "Monocotyledoneae", "Gramineae", "2", ""),
    (225, "Chloris pycnothrix Trin.", "Monocotyledoneae", "Gramineae", "2", "a"),
    (225, "Cynodon dactylon (L.) Pers.", "Monocotyledoneae", "Gramineae", "3.5", ""),
    (225, "Cynodon nlemfuensis Vanderyst", "Monocotyledoneae", "Gramineae", "2.5", ""),
    (225, "Dactylis glomerata L.", "Monocotyledoneae", "Gramineae", "3", ""),
    (225, "Dactyloctenium aegyptium (L.) Willd.", "Monocotyledoneae", "Gramineae", "3", ""),
    (225, "Dichanthium annulatum (Forssk.) Stapf", "Monocotyledoneae", "Gramineae", "2", ""),
    (225, "Dichanthium caricosum (L.) A. Camus", "Monocotyledoneae", "Gramineae", "2", ""),
    # p. 226 (29 rows)
    (226, "Digitaria bicornis (Lam.) Roem. & Schult.", "Monocotyledoneae", "Gramineae", "2", ""),
    (226, "Digitaria ciliaris (Retz) Koeler", "Monocotyledoneae", "Gramineae", "2.5", ""),
    (226, "Digitaria nuda Schumach.", "Monocotyledoneae", "Gramineae", "2", ""),
    (226, "Digitaria radicosa (J. Presl) Miq.", "Monocotyledoneae", "Gramineae", "2", ""),
    (226, "Digitaria velutina (Forssk.) P. Beauv.", "Monocotyledoneae", "Gramineae", "2.5", ""),
    (226, "Digitaria violascens Link", "Monocotyledoneae", "Gramineae", "2", ""),
    (226, "Echinochloa colona (L.) Link", "Monocotyledoneae", "Gramineae", "2.5", ""),
    (226, "Eleusine indica (L.) Gaertn.", "Monocotyledoneae", "Gramineae", "2.5", ""),
    (226, "Eragrostis amabilis (L.) Wight & Arn. ex Nees", "Monocotyledoneae", "Gramineae", "2", ""),
    (226, "Eragrostis atrovirens (Desf.) Trin. ex Steud.", "Monocotyledoneae", "Gramineae", "2", ""),
    (226, "Eragrostis cilianensis (All.) Vignolo ex Janch.", "Monocotyledoneae", "Gramineae", "2", ""),
    (226, "Eragrostis ciliaris (L.) R. Br.", "Monocotyledoneae", "Gramineae", "3.5", ""),
    (226, "Eragrostis gangetica (Roxb.) Steud.", "Monocotyledoneae", "Gramineae", "2", ""),
    (226, "Eragrostis japonica (Thunb.) Trin.", "Monocotyledoneae", "Gramineae", "3", ""),
    (226, "Eragrostis minor Host", "Monocotyledoneae", "Gramineae", "2", ""),
    (226, "Eragrostis mokensis Pilg.", "Monocotyledoneae", "Gramineae", "2", ""),
    (226, "Eragrostis paniciformis (A. Braun) Steud.", "Monocotyledoneae", "Gramineae", "2.5", ""),
    (226, "Eragrostis pilosa (L.) P. Beauv.", "Monocotyledoneae", "Gramineae", "2", ""),
    (226, "Eragrostis tenuifolia (A. Rich.) Hochst. ex Steud.", "Monocotyledoneae", "Gramineae", "2", ""),
    (226, "Eragrostis unioloides (Retz.) Trin.", "Monocotyledoneae", "Gramineae", "2", ""),
    (226, "Eragrostis viscosa (Retz.) Trin.", "Monocotyledoneae", "Gramineae", "2", ""),
    (226, "Hackelochloa granularis (L.) Kuntze", "Monocotyledoneae", "Gramineae", "3", ""),
    (226, "Hemarthria altissima (Poir.) Stapf & CE. Hubb.", "Monocotyledoneae", "Gramineae", "3", ""),
    (226, "Heteropogon contortus (L.) P. Beauv.", "Monocotyledoneae", "Gramineae", "3", ""),
    (226, "Heteropogon melanocarpus (Elliott) Benth.", "Monocotyledoneae", "Gramineae", "3", ""),
    (226, "Holcus lanatus L.", "Monocotyledoneae", "Gramineae", "3", ""),
    (226, "Hyparrhenia bracteata (Humb. & Bonpl. ex Willd.)", "Monocotyledoneae", "Gramineae", "3", ""),
    (226, "Hyparrhenia hirta (L.) Stapf", "Monocotyledoneae", "Gramineae", "3", ""),
    (226, "Hyparrhenia rufa (Nees) Stapf", "Monocotyledoneae", "Gramineae", "5", ""),
    # p. 227 (29 rows)
    (227, "Ischaemum rugosum Salisb.", "Monocotyledoneae", "Gramineae", "3", ""),
    (227, "Lolium arundinaceum (Schreb.) Darbysh.", "Monocotyledoneae", "Gramineae", "2", ""),
    (227, "Lolium multiflorum Lam.", "Monocotyledoneae", "Gramineae", "2", ""),
    (227, "Lolium perenne L.", "Monocotyledoneae", "Gramineae", "2", ""),
    (227, "Lolium temulentum L.", "Monocotyledoneae", "Gramineae", "2", ""),
    (227, "Megathyrsus maximus (Jacq.) B.K. Simon & W.L. Jacobs var. maximus", "Monocotyledoneae", "Gramineae", "5", ""),
    (227, "Megathyrsus maximus var. pubiglumis (K. Schum.) B.K. Simon & S.W.L. Jacobs", "Monocotyledoneae", "Gramineae", "2.5", "b"),
    (227, "Melinis minutiflora P. Beauv.", "Monocotyledoneae", "Gramineae", "5", ""),
    (227, "Melinis repens (Willd.) Zizka", "Monocotyledoneae", "Gramineae", "2.5", ""),
    (227, "Microchloa indica (L.f.) P. Beauv.", "Monocotyledoneae", "Gramineae", "3", ""),
    (227, "Oplismenus burmannii (Retz.) P. Beauv.", "Monocotyledoneae", "Gramineae", "4", ""),
    (227, "Oplismenus hirtellus (L.) P. Beauv.", "Monocotyledoneae", "Gramineae", "4", ""),
    (227, "Oryza rufipogon Griff.", "Monocotyledoneae", "Gramineae", "3", ""),
    (227, "Paspalum notatum Flüggé", "Monocotyledoneae", "Gramineae", "2", ""),
    (227, "Phalaris aquatica L.", "Monocotyledoneae", "Gramineae", "2", ""),
    (227, "Phalaris canariensis L.", "Monocotyledoneae", "Gramineae", "2", ""),
    (227, "Phleum pratense L.", "Monocotyledoneae", "Gramineae", "3", ""),
    (227, "Poa annua L.", "Monocotyledoneae", "Gramineae", "4", ""),
    (227, "Podagrostis aequivalvis (Trin.) Scribn. & Merr.", "Monocotyledoneae", "Gramineae", "3", ""),
    (227, "Polypogon mospeliensis (L.) Desf.", "Monocotyledoneae", "Gramineae", "3", ""),
    (227, "Polypogon viridis (Gouan) Breistr.", "Monocotyledoneae", "Gramineae", "4", ""),
    (227, "Pseudechinolaena polystachya (Kunth) Stapf", "Monocotyledoneae", "Gramineae", "4", ""),
    (227, "Rhytachne rottboellioides Desv. ex Ham.", "Monocotyledoneae", "Gramineae", "3", ""),
    (227, "Rottboellia cochinchinensis (Lour.) Clayton", "Monocotyledoneae", "Gramineae", "3", ""),
    (227, "Setaria barbata (Lam.) Kunth", "Monocotyledoneae", "Gramineae", "2", ""),
    (227, "Setaria geminata (Forssk.) Veldkamp", "Monocotyledoneae", "Gramineae", "3", ""),
    (227, "Setaria palmifolia (J. König) Stapf", "Monocotyledoneae", "Gramineae", "2", ""),
    (227, "Setaria poiretiana (Schult.) Kunth", "Monocotyledoneae", "Gramineae", "2", ""),
    (227, "Setaria sphacelata (Schumach.) M.B. Moss ex Stapf & C.E. Hubb.", "Monocotyledoneae", "Gramineae", "2", "a"),
    # p. 228 (26 rows)
    (228, "Setaria verticillata (L.) P. Beauv.", "Monocotyledoneae", "Gramineae", "2", ""),
    (228, "Setaria vulpiseta (Lam.) Roem. & Schult.", "Monocotyledoneae", "Gramineae", "3", ""),
    (228, "Sorghum arundinaceum (Desv.) Stapf", "Monocotyledoneae", "Gramineae", "2.5", ""),
    (228, "Sorghum bicolor (L.) Moench", "Monocotyledoneae", "Gramineae", "2", ""),
    (228, "Sorghum × drummondii (Nees ex Steud.) Millsp. & Chase", "Monocotyledoneae", "Gramineae", "2.5", ""),
    (228, "Sorghum halepense (L.) Pers.", "Monocotyledoneae", "Gramineae", "2.5", ""),
    (228, "Sporobolus junceus (P. Beauv.) Kunth", "Monocotyledoneae", "Gramineae", "3", ""),
    (228, "Tragus berteronianus Schult.", "Monocotyledoneae", "Gramineae", "3", ""),
    (228, "Themeda quadrivalvis (L.) Kuntze", "Monocotyledoneae", "Gramineae", "2.5", ""),
    (228, "Triticum aestivum L.", "Monocotyledoneae", "Gramineae", "2", ""),
    (228, "Urochloa arrecta (Hack. ex T. Durand & Schinz) Morrone & Zuloaga", "Monocotyledoneae", "Gramineae", "3", ""),
    (228, "Urochloa brizantha (Hochst. ex A. Rich.) R.D. Webster", "Monocotyledoneae", "Gramineae", "3", ""),
    (228, "Urochloa distachya (L.) T.Q. Nguyen", "Monocotyledoneae", "Gramineae", "3", ""),
    (228, "Urochloa humidicola (Rendle) Morrone & Zuloaga", "Monocotyledoneae", "Gramineae", "3", ""),
    (228, "Urochloa mutica (Forssk.) T.Q. Nguyen", "Monocotyledoneae", "Gramineae", "3", ""),
    (228, "Urochlo plantaginea (Link) R.D. Webster", "Monocotyledoneae", "Gramineae", "3", ""),
    (228, "Urochloa reptans (L.) Stapf", "Monocotyledoneae", "Gramineae", "3", ""),
    (228, "Vulpia bromoides (L.) Gray", "Monocotyledoneae", "Gramineae", "3", ""),
    (228, "Vulpia muralis (Kunth) Nees", "Monocotyledoneae", "Gramineae", "3", ""),
    (228, "Vulpia myuros (L.) C.C. Gmel.", "Monocotyledoneae", "Gramineae", "3", ""),
    (228, "Elodea canadensis Rich.", "Monocotyledoneae", "Hydrocharitaceae", "2", ""),
    (228, "Halophila stipulacea (Forssk.) Asch.", "Monocotyledoneae", "Hydrocharitaceae", "3", ""),
    (228, "Juncus conglomeratus L.", "Monocotyledoneae", "Juncaceae", "4", ""),
    (228, "Juncus tenuis Willd.", "Monocotyledoneae", "Juncaceae", "4", ""),
    (228, "Cocos nucifera L.", "Monocotyledoneae", "Palmae", "3", ""),
    (228, "Hedychium coronarium J. König", "Monocotyledoneae", "Zingiberaceae", "3", ""),
]

# Prose-only exotic/cultivated vascular plants treated in text (NOT in Table 11.1)
PROSE_ONLY = [
    (217, "Ficus cairica", "exotica", "excluded (exotic trees and shrubs not able to expand spontaneously)", "several exotic trees and shrubs... are not able to expand spontaneously, and are here excluded (viz. Ficus cairica", "Ojasti 2001"),
    (217, "Ficus costaricana", "exotica", "excluded (exotic trees and shrubs not able to expand spontaneously)", "several exotic trees and shrubs... are not able to expand spontaneously, and are here excluded (viz. Ficus cairica, Ficus costaricana", "Ojasti 2001"),
    (217, "Solanum quitoense", "cultivada", "excluded (not able to expand spontaneously; p. 215: native more or less domesticated)", "several exotic trees and shrubs... are not able to expand spontaneously, and are here excluded (... Solanum quitoense", "Ojasti 2001"),
    (232, "Kalanchoe daigremontiana", "exotica", "reported for Venezuela (previous records assignable to Kalanchoe x houghtonii)", "Kalanchoe daigremontiana has been reported for Venezuela many times, but correct use of the name is... first issued by Grande Allende (2019)", "Grande Allende 2019; Herrera 2007"),
    (232, "Mangifera indica", "cultivada", "widely cultivated; does not establish as reproductive populations", "Tree species widely cultivated by their fruits, as Mangifera indica, tend to survive for years after abandonment, but they do not establish", "Ojasti 2001"),
    (246, "Impatiens balsamina", "cultivada", "ornamental plant in northern Venezuela", "plants of Impatiens balsamina, a carrier agent recently popularized as an ornamental plant in northern Venezuela.", ""),
    (246, "Solanum tuberosum", "cultivada", "crop (potato plants, host of Tecia solanivora)", "one of the most important pests of potato plants (Solanum tuberosum)", "Torres et al. 1997"),
]

assert len(TABLE_11_1) == 300, len(TABLE_11_1)

# Load flora.json
fl = json.load(open(os.path.join(BASE, 'docs', 'data', 'flora.json'), encoding='utf-8'))
flora_by_powo = {sp[19]: sp[3] for sp in fl['species'] if sp[19]}
flora_by_name = {sp[3]: sp[19] for sp in fl['species']}

# Load WCVP names
print("Loading WCVP...")
by_id = {}
by_name = defaultdict(list)
with zipfile.ZipFile(os.path.join(BASE, 'data-wcvp', 'wcvp (3).zip')) as zf:
    with zf.open('wcvp_names.csv') as f:
        rdr = csv.DictReader((line.decode('utf-8') for line in f), delimiter='|')
        for r in rdr:
            by_id[r['plant_name_id']] = r
            by_name[r['taxon_name']].append(r)

print(f"Loaded {len(by_id)} WCVP records.")

SPELLING_MAP = {
    "Urochlo plantaginea": "Urochloa plantaginea",
    "Polypogon mospeliensis": "Polypogon monspeliensis",
    "Ficus cairica": "Ficus carica",
    "Euphorbia cf. candelabrum": "Euphorbia candelabrum",
    "Dioscorea cayennensis": "Dioscorea cayenensis",
    "Oplismenus burmannii": "Oplismenus burmanni",
    "Urochloa distachya": "Urochloa distachyos",
}

def extract_search_name(printed):
    s = printed.strip()
    if ' cf. ' in s:
        parts = s.split()
        cand = f"{parts[0]} {parts[1]} {parts[2]}"
        return SPELLING_MAP.get(cand, cand)
    # Only replace standalone hybrid sign '×' or ' x ' (never letter x inside words!)
    s_norm = re.sub(r'(?<=\s)[x×](?=\s)', '×', s)
    s_norm = re.sub(r'×', ' × ', s_norm)
    s_norm = re.sub(r'\s+', ' ', s_norm).strip()
    m = re.match(r'^([A-Z][a-z]+)\s+(×\s+)?([a-z-]+)(?:\s+.*?)?\s+(ssp\.|subsp\.|var\.)\s+([a-z-]+)', s_norm)
    if m:
        gen, hyb, ep, rk, inf = m.groups()
        rk_norm = 'subsp.' if rk in ('ssp.', 'subsp.') else 'var.'
        hyb_s = '× ' if hyb else ''
        full_inf = f"{gen} {hyb_s}{ep} {rk_norm} {inf}"
        if full_inf in by_name:
            return full_inf
        return SPELLING_MAP.get(f"{gen} {hyb_s}{ep}", f"{gen} {hyb_s}{ep}")
    m2 = re.match(r'^([A-Z][a-z]+)\s+(×\s+)?([a-z-]+)', s_norm)
    if m2:
        gen, hyb, ep = m2.groups()
        hyb_s = '× ' if hyb else ''
        nm = f"{gen} {hyb_s}{ep}"
        return SPELLING_MAP.get(nm, nm)
    return s

def resolve_to_species(search_name, family_hint=''):
    cands = by_name.get(search_name, [])
    if not cands:
        return None, "NOT_FOUND"
    # Prefer Accepted, then Synonym (exclude Misapplied / Illegitimate if Accepted/Synonym exists)
    # Match family if ambiguous
    fam_equiv = {
        'Compositae': 'Asteraceae',
        'Cruciferae': 'Brassicaceae',
        'Gramineae': 'Poaceae',
        'Palmae': 'Arecaceae',
    }
    f_exp = fam_equiv.get(family_hint, family_hint)
    if len(cands) > 1 and f_exp:
        fam_cands = [c for c in cands if c['family'] == f_exp]
        if fam_cands:
            cands = fam_cands
    # Prefer Accepted -> Synonym -> Unplaced -> Illegitimate -> Artificial Hybrid
    rank_order = {'Accepted': 0, 'Synonym': 1, 'Artificial Hybrid': 2, 'Unplaced': 3, 'Illegitimate': 4, 'Invalid': 5, 'Misapplied': 6}
    cands_sorted = sorted(cands, key=lambda c: rank_order.get(c['taxon_status'], 9))
    chosen = cands_sorted[0]
    acc_id = chosen['accepted_plant_name_id'] or chosen['plant_name_id']
    acc = by_id.get(acc_id, chosen)
    # Climb to Species rank if infraspecific
    while acc['taxon_rank'] in ('Subspecies', 'Variety', 'Form', 'Subvariety', 'Nothosubspecies', 'Nothovariety') and acc.get('parent_plant_name_id'):
        parent = by_id.get(acc['parent_plant_name_id'])
        if not parent:
            break
        acc = parent
        if acc['accepted_plant_name_id'] and acc['accepted_plant_name_id'] != acc['plant_name_id']:
            acc = by_id.get(acc['accepted_plant_name_id'], acc)
    status_note = f"{chosen['taxon_status']}->{acc['taxon_status']}({acc['taxon_rank']})"
    if len(cands) > 1:
        uniq_acc = set(by_id.get(c['accepted_plant_name_id'] or c['plant_name_id'], c)['powo_id'] for c in cands if c['taxon_status'] in ('Accepted', 'Synonym'))
        if len(uniq_acc) > 1:
            status_note += f" [AMBIG:{len(uniq_acc)}]"
    return acc, status_note

resolved = []
by_powo = defaultdict(list)
problems = []

for pg, nm, grp, fam, inv, fn in TABLE_11_1:
    sn = extract_search_name(nm)
    acc, note = resolve_to_species(sn, fam)
    if not acc:
        problems.append((pg, nm, sn, "NOT_FOUND"))
        continue
    pid = acc['powo_id']
    in_fl = 'si' if pid in flora_by_powo else 'no'
    if 'AMBIG' in note or acc['taxon_status'] not in ('Accepted', 'Artificial Hybrid'):
        problems.append((pg, nm, sn, f"{pid} {acc['taxon_name']} {note} in_flora={in_fl}"))
    rec = {'src': 'table', 'page': pg, 'printed': nm, 'search': sn, 'fam': fam, 'inv': inv, 'fn': fn, 'powo_id': pid, 'especie': acc['taxon_name'], 'wcvp_status': acc['taxon_status'], 'in_flora': in_fl, 'note': note}
    resolved.append(rec)
    by_powo[pid].append(rec)

for pg, nm, cat, cat_imp, frase, cita_a in PROSE_ONLY:
    sn = extract_search_name(nm)
    acc, note = resolve_to_species(sn, '')
    if not acc:
        problems.append((pg, nm, sn, "PROSE_NOT_FOUND"))
        continue
    pid = acc['powo_id']
    in_fl = 'si' if pid in flora_by_powo else 'no'
    rec = {'src': 'prose', 'page': pg, 'printed': nm, 'search': sn, 'cat': cat, 'cat_imp': cat_imp, 'frase': frase, 'cita_a': cita_a, 'powo_id': pid, 'especie': acc['taxon_name'], 'wcvp_status': acc['taxon_status'], 'in_flora': in_fl, 'note': note}
    resolved.append(rec)
    by_powo[pid].append(rec)

print(f"\nTotal entries processed: {len(resolved)} (unique powo_ids: {len(by_powo)})")
print(f"In flora.json: {sum(1 for p in by_powo if p in flora_by_powo)}, NOT in flora.json: {sum(1 for p in by_powo if p not in flora_by_powo)}")

print("\n=== PROBLEMS / AMBIGUITIES / NON-ACCEPTED ===")
for pr in problems:
    print(" ", pr)

print("\n=== MERGED DUPLICATE POWO_IDs (multiple printed entries -> same species) ===")
for pid, lst in by_powo.items():
    if len(lst) > 1:
        print(f"  {pid} ({lst[0]['especie']}): " + " | ".join(f"p.{x['page']} {x['printed']} (inv={x.get('inv', x.get('cat'))})" for x in lst))

print("\n=== NOT IN FLORA.JSON (candidatas_nuevas candidates) ===")
for pid, lst in sorted(by_powo.items(), key=lambda kv: kv[1][0]['especie']):
    if pid not in flora_by_powo:
        print(f"  {pid:12s} | {lst[0]['especie']:32s} | {lst[0]['src']:5s} | inv/cat={lst[0].get('inv', lst[0].get('cat'))} | printed={lst[0]['printed']}")

print("\n=== SPECIAL WCVP INSPECTIONS ===")
for nm in ['Brassica juncea', 'Sinapis juncea', 'Luffa aegyptiaca', 'Luffa cylindrica', 'Eragrostis amabilis', 'Eragrostis viscosa', 'Asystasia gangetica subsp. micrantha', 'Polygonum capitatum', 'Oxalis tetraphylla']:
    print(f"  [{nm}]:")
    for c in by_name.get(nm, []):
        acc = by_id.get(c['accepted_plant_name_id'] or c['plant_name_id'], c)
        print(f"    id={c['powo_id']} status={c['taxon_status']} auth={c['taxon_authors']} -> acc={acc['powo_id']} {acc['taxon_name']} ({acc['taxon_status']}) in_flora={acc['powo_id'] in flora_by_powo}")

