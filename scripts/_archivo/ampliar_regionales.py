import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG_DIR = ROOT / "data-fuentes" / "regionales"
CSV_DIR = REG_DIR / "csv"
CATALOGO_CSV = REG_DIR / "catalogo_obras.csv"
GEOJSON_PATH = ROOT / "docs" / "data" / "zonas_regionales.geojson"


def circle_polygon(lon, lat, radius_km=4.0, steps=24):
    coords = []
    dlat = radius_km / 111.0
    dlon = radius_km / (111.0 * math.cos(math.radians(lat)))
    for i in range(steps):
        ang = 2 * math.pi * i / steps
        coords.append([round(lon + dlon * math.cos(ang), 5), round(lat + dlat * math.sin(ang), 5)])
    coords.append(coords[0])
    return [coords]


def bbox_polygon(lon_min, lat_min, lon_max, lat_max):
    return [[
        [lon_min, lat_min], [lon_max, lat_min],
        [lon_max, lat_max], [lon_min, lat_max], [lon_min, lat_min],
    ]]


# 1. CSVs curados para los 2 PDFs que dieron 0% por formato de tabla
CERRO_EL_CAFE = [
    "Blechnum occidentale", "Blechnum fraxineum", "Cyathea pauciflora", "Nephrolepis pendula",
    "Pteridium arachnoideum", "Pteridium caudatum", "Sticherus nudus", "Lygodium venustum",
    "Pteris quadriaurita", "Thelypteris dentata", "Pinus caribaea", "Bomarea edulis",
    "Caladium bicolor", "Philodendron aristeguietae", "Philodendron inaequilaterum",
    "Spathiphyllum lanceifolium", "Dichromena ciliata", "Cipura paludosa", "Habenaria obtusa",
    "Cleistes rosea", "Axonopus canescens", "Chusquea fendleri", "Hyparrhenia rufa",
    "Lasiacis procerrima", "Melinis minutiflora", "Rhynchelytrum repens",
    "Pappophorum mucronulatum", "Paspalum stellatum", "Urochloa decumbens",
    "Ruellia humboldtiana", "Anacardium occidentale", "Xylopia aromatica",
    "Allamanda cathartica", "Peltastes colombianus", "Acanthospermum australe",
    "Ayapana amygdalina", "Chromolaena odorata", "Conocliniopsis prasiifolia",
    "Egletes prostrata", "Elephantopus mollis", "Ichthyothere terminalis",
    "Lepidaploa remotiflora", "Lycoseris latifolia", "Onoseris onoseroides",
    "Oyedaea verbesinoides", "Tagetes verticillata", "Tithonia diversifolia",
    "Unxia camphorata", "Godmania aesculifolia", "Dolichandra unguis-cati",
    "Tecoma stans", "Cochlospermum vitifolium", "Cordia bonplandii",
    "Protium tenuifolium", "Tetragastris mucronata", "Clusia minor",
    "Vismia baccifera", "Vismia baccifera subsp. dealbata", "Jacquemontia sphaerostigma",
    "Merremia macrocalyx", "Momordica charantia", "Davilla nitida",
    "Dalechampia tiliifolia", "Mabea montana", "Centrosema brasilianum",
    "Centrosema pascuorum", "Chamaecrista diphylla", "Chamaecrista nictitans subsp. patellaria",
    "Chamaecrista trichopoda", "Clitoria dendrina", "Desmodium barbatum",
    "Gliricidia sepium", "Machaerium acuminatum", "Macroptilium lathyroides",
    "Mimosa albida", "Mimosa pudica", "Stylosanthes gracilis", "Stylosanthes humilis",
    "Vigna linearis", "Koellikeria erinoides", "Sinningia elatior", "Lacistema aggregatum",
    "Hyptis brachiata", "Hyptis dilatata", "Byrsonima crassifolia", "Melochia spicata",
    "Pavonia cancellata", "Peltaea speciosa", "Sida hyssopifolia", "Sida linifolia",
    "Clidemia hirta", "Clidemia sericea", "Clidemia urceolata", "Miconia ciliata",
    "Miconia fallax", "Miconia lacera", "Miconia macrothyrsa", "Miconia rubiginosa",
    "Miconia rufescens", "Cissampelos ovalifolia", "Ficus eximia", "Stylogyne longifolia",
    "Eugenia punicifolia", "Myrcia fallax", "Passiflora foetida", "Piper hispidum",
    "Piper marginatum", "Polygala violacea", "Securidaca pubescens", "Borreria capitata",
    "Borreria capitata var. tenella", "Borreria verticillata", "Coccocypselum lanceolatum",
    "Coutarea hexandra", "Declieuxia fruticosa", "Diodia teres", "Palicourea angustifolia",
    "Palicourea rigida", "Rondeletia venezuelensis", "Rudgea hostmanniana",
    "Sipanea hispida var. hispida", "Cupania americana", "Buchnera rosea",
    "Escobedia grandiflora", "Turnera longipes", "Turnera scabra", "Aegiphila integrifolia",
    "Lantana camara", "Stachytarpheta cayennensis", "Stachytarpheta mutabilis", "Cissus erosa",
]

YUCA_ZULIA = [
    "Mollugo verticillata", "Amaranthus dubius", "Froelichia interrupta", "Calotropis procera",
    "Heliotropium angiospermum", "Heliotropium curassavicum", "Heliotropium filiforme",
    "Heliotropium indicum", "Chamaecrista desvauxii", "Chamaecrista nictitans",
    "Cleome spinosa", "Cyanthillium cinereum", "Eclipta alba", "Tridax procumbens",
    "Convolvulus nodiflorus", "Evolvulus alsinoides", "Evolvulus filipes", "Evolvulus tenuis",
    "Ipomoea batatas", "Ipomoea cairica", "Ipomoea crassicaulis", "Ipomoea hederifolia",
    "Ipomoea quinquefolia", "Ipomoea trifida", "Jacquemontia agrestis", "Citrullus lanatus",
    "Cucumis anguria", "Cucurbita maxima", "Momordica charantia", "Cyperus ferax",
    "Cyperus oxylepis", "Croton glandulosus", "Croton lobatus", "Euphorbia heterophylla",
    "Euphorbia hirta", "Euphorbia thymifolia", "Phyllanthus niruri", "Anthephora hermaphrodita",
    "Aristida venezuelae", "Cenchrus ciliaris", "Cenchrus echinatus", "Cenchrus pilosus",
    "Chloris inflata", "Cynodon dactylon", "Cynodon plectostachyus", "Dactyloctenium aegyptium",
    "Digitaria bicornis", "Digitaria ciliaris", "Eragrostis ciliaris", "Melinis repens",
    "Sporobolus virginicus", "Urochloa fasciculata", "Urochloa mollis", "Pavonia sidifolia",
    "Sida acuta", "Sida aggregata", "Sida rhombifolia", "Craniolaria annua",
    "Acacia macracantha", "Mimosa camporum", "Mimosa pudica", "Boerhavia diffusa",
    "Boerhavia erecta", "Ludwigia affinis", "Crotalaria retusa", "Desmodium scorpiurus",
    "Indigofera hirsuta", "Phaseolus lathyroides", "Stylosanthes guianensis", "Tephrosia cinerea",
    "Passiflora foetida", "Portulaca oleracea", "Portulaca pilosa", "Borreria capitata",
    "Melochia caracasana", "Melochia pyramidata", "Melochia tomentosa", "Scoparia dulcis",
    "Corchorus aestuans", "Corchorus pilolobus", "Piriqueta undulata", "Lantana armata",
    "Stachytarpheta cayennensis",
]

CSV_DIR.mkdir(parents=True, exist_ok=True)

with open(CSV_DIR / "cerro_el_cafe_hernandez_2017.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["nombre_original", "estados", "alt_min", "alt_max", "notas"])
    for sp in sorted(set(CERRO_EL_CAFE)):
        w.writerow([sp, "CA", "550", "1200", "Cerro El Café, Naguanagua"])
print(f"CSV curado actualizado: cerro_el_cafe_hernandez_2017.csv ({len(set(CERRO_EL_CAFE))} taxones)")

with open(CSV_DIR / "yuca_zulia_pacheco_2007.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["nombre_original", "estados", "alt_min", "alt_max", "notas"])
    for sp in sorted(set(YUCA_ZULIA)):
        w.writerow([sp, "ZU", "0", "600", "Arvense asociada a cultivo de yuca (J.E. Losada, Mara, Miranda)"])
print(f"CSV curado actualizado: yuca_zulia_pacheco_2007.csv ({len(set(YUCA_ZULIA))} taxones)")


# 2. Agregar los 10 inventarios regionales nuevos ya presentes en data-fuentes/regionales/pdfs/
NUEVAS_OBRAS = [
    {
        "id_obra": "sipapo_camaripano_2003",
        "titulo": "Catálogo de espermatófitas del bosque estacionalmente inundable del río Sipapo",
        "autores": "B. Camaripano-Venero & A. Castillo",
        "anio": "2003",
        "categoria": "Inventario regional",
        "estados": "AM",
        "area_geografica": "Bosque estacionalmente inundable del río Sipapo (Mun. Autana)",
        "alt_min": "80",
        "alt_max": "150",
        "especies_reportadas": "614",
        "archivo_pdf": "Camaripano-Venero & Castillo 2003_Espermatofitas_Cuao-Sipapo.pdf",
        "archivo_csv": "sipapo_camaripano_2003.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Camaripano-Venero, B. & A. Castillo. 2003. Catálogo de espermatófitas del bosque estacionalmente inundable del río Sipapo, estado Amazonas, Venezuela. Acta Bot. Venez. 26(2): 125-229.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "arbustivas_cuao_sipapo_avendano_2006",
        "titulo": "Catálogo de especies arbustivas de los bosques ribereños del área Cuao-Sipapo-Orinoco Medio",
        "autores": "N. Avendaño & A. Castillo",
        "anio": "2006",
        "categoria": "Inventario regional",
        "estados": "AM",
        "area_geografica": "Bosques ribereños Cuao-Sipapo-Orinoco Medio (Mun. Autana)",
        "alt_min": "70",
        "alt_max": "150",
        "especies_reportadas": "",
        "archivo_pdf": "CATALOGO DE ESPECIES ARBUSTIVAS Cuao SIpapo.pdf",
        "archivo_csv": "arbustivas_cuao_sipapo_avendano_2006.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Avendaño, N. & A. Castillo. 2006. Catálogo de especies arbustivas de los bosques ribereños en el área Cuao-Sipapo-Orinoco Medio, Municipio Autana, estado Amazonas. Acta Bot. Venez. 29(2): 235-256.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "planicie_deltaica_gonzalez_2023",
        "titulo": "Florística y fisonomía de bosques de la planicie deltáica al sur de Río Grande (Delta del Orinoco)",
        "autores": "V. González et al.",
        "anio": "2023",
        "categoria": "Inventario regional",
        "estados": "DA",
        "area_geografica": "Subregión natural Planicie Deltáica al sur de Río Grande, Delta del Orinoco",
        "alt_min": "0",
        "alt_max": "30",
        "especies_reportadas": "",
        "archivo_pdf": "Check anabonilla,+06.+González+y+col+Extenso delta.pdf",
        "archivo_csv": "planicie_deltaica_gonzalez_2023.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "González, V. et al. 2023. Florística y fisonomía de bosques de la subregión natural Planicie Deltáica al sur de Río Grande (Delta del Orinoco). Acta Biol. Venez. 43(1): 49-58.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "la_cumaca_varela_2015",
        "titulo": "Inventario florístico de la finca La Cumaca y adiciones a la flora de Carabobo",
        "autores": "C. Varela, C. Contreras & F. Vera",
        "anio": "2015",
        "categoria": "Inventario regional",
        "estados": "CA",
        "area_geografica": "Finca La Cumaca, Municipio San Diego, estado Carabobo",
        "alt_min": "450",
        "alt_max": "700",
        "especies_reportadas": "",
        "archivo_pdf": "Check art01.pdf",
        "archivo_csv": "la_cumaca_varela_2015.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "2",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Varela, C., C. Contreras & F. Vera. 2015. Inventario florístico de la finca La Cumaca y nuevas adiciones a la flora vascular del estado Carabobo, Venezuela. Faraute Ciens. y Tec. 10(1): 3-11.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "laguna_el_morro_valerio_2013",
        "titulo": "Inventario florístico de plantas vasculares litorales de la Laguna El Morro, Isla de Margarita",
        "autores": "L. Valerio González et al.",
        "anio": "2013",
        "categoria": "Inventario regional",
        "estados": "NE",
        "area_geografica": "Laguna costera El Morro, Isla de Margarita, estado Nueva Esparta",
        "alt_min": "0",
        "alt_max": "15",
        "especies_reportadas": "",
        "archivo_pdf": "Check art04.pdf",
        "archivo_csv": "laguna_el_morro_valerio_2013.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "2",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Valerio, L., Y. González, S. Levy & P. Lacabana. 2013. Inventario florístico de plantas vasculares litorales de la Laguna El Morro, Isla de Margarita, estado Nueva Esparta, Venezuela. Saber 25(2): 151-159.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "araya_suroccidental_jimenez_2017",
        "titulo": "Aspectos florísticos, fenológicos y etnobotánicos del sector suroccidental de la Península de Araya",
        "autores": "E. Jiménez, V. Acosta & R. Velásquez",
        "anio": "2017",
        "categoria": "Inventario regional",
        "estados": "SU",
        "area_geografica": "Sector suroccidental de la Península de Araya (Tras de La Vela, estado Sucre)",
        "alt_min": "0",
        "alt_max": "120",
        "especies_reportadas": "",
        "archivo_pdf": "Check ASPECTOS FLORÍSTICOS, FENOLÓGICOS Y ETNOBOTÁNICOS EN EL SECTOR SUROCCIDENTAL DE LA PENÍNSULA DE ARAYA, VENEZUELA.pdf",
        "archivo_csv": "araya_suroccidental_jimenez_2017.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Jiménez, E., V. Acosta & R. Velásquez. 2017. Aspectos florísticos, fenológicos y etnobotánicos en el sector suroccidental de la Península de Araya, Venezuela. Acta Bot. Venez. 40(2): 211-237.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "chaguaramal_paria_colonnello_2012",
        "titulo": "Caracterización estructural y florística de un bosque con palmas anegado (Chaguaramal), Península de Paria",
        "autores": "G. Colonnello, L. Rodríguez & R. Guinaglia",
        "anio": "2012",
        "categoria": "Inventario regional",
        "estados": "SU",
        "area_geografica": "Chaguaramal al sur de Catuaro Abajo, borde NO del P.N. Turuépano (10°34'14\"N, 63°03'11\"O)",
        "alt_min": "0",
        "alt_max": "30",
        "especies_reportadas": "75",
        "archivo_pdf": "Check CARACTERIZACIÓN ESTRUCTURAL Y FLORÍSTICA DE Morichal Sucre.pdf",
        "archivo_csv": "chaguaramal_paria_colonnello_2012.csv",
        "pag_inicio": "15",
        "pag_fin": "16",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Colonnello, G., L. Rodríguez & R. Guinaglia. 2012. Caracterización estructural y florística de un bosque con palmas anegado (Chaguaramal), Península de Paria, estado Sucre, Venezuela. Acta Bot. Venez. 35(1): 1-26.",
        "url": "http://www.redalyc.org/articulo.oa?id=86225571001",
        "activo": "SI",
    },
    {
        "id_obra": "rio_san_jose_imataca_diaz_2010",
        "titulo": "Composición florística del bosque ribereño del río San José, Reserva Forestal de Imataca",
        "autores": "W. A. Díaz, J. Rueda, O. Acosta, O. Martínez & H. Castellanos",
        "anio": "2010",
        "categoria": "Inventario regional",
        "estados": "BO",
        "area_geografica": "Río San José, Campamento El Buey, Reserva Forestal de Imataca (8°14'18\"N, 62°10'45\"O)",
        "alt_min": "350",
        "alt_max": "380",
        "especies_reportadas": "77",
        "archivo_pdf": "COMPOSICION_FLORISTICA_DEL_BOSQUE_RIBEREño Bolivar-imataca.pdf",
        "archivo_csv": "rio_san_jose_imataca_diaz_2010.csv",
        "pag_inicio": "17",
        "pag_fin": "22",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Díaz, W. A., J. Rueda, O. Acosta, O. Martínez & H. Castellanos. 2010. Composición florística del bosque ribereño del río San José, Reserva Forestal de Imataca, estado Bolívar, Venezuela. Acta Bot. Venez. 33(1): 1-21.",
        "url": "http://www.redalyc.org/articulo.oa?id=86215605001",
        "activo": "SI",
    },
    {
        "id_obra": "caparo_lenosas_leon_2014",
        "titulo": "69 especies leñosas de la Reserva Forestal Caparo (estudio xilemático)",
        "autores": "W. J. León H.",
        "anio": "2014",
        "categoria": "Temático / Ecosistema",
        "estados": "BA",
        "area_geografica": "Unidad Experimental Reserva Forestal Caparo (7°24'–7°27'N, 70°56'–70°57'O)",
        "alt_min": "140",
        "alt_max": "140",
        "especies_reportadas": "69",
        "archivo_pdf": "ELEMENTOS XILEMÁTICOS DE CONDUCCIÓN EN Barinas.pdf",
        "archivo_csv": "caparo_lenosas_leon_2014.csv",
        "pag_inicio": "7",
        "pag_fin": "10",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "León H., W. J. 2014. Elementos xilemáticos de conducción en 69 especies leñosas de la Reserva Forestal Caparo (Barinas, Venezuela). Acta Bot. Venez. 37(2): 91-121.",
        "url": "http://www.redalyc.org/articulo.oa?id=86243121001",
        "activo": "SI",
    },
    {
        "id_obra": "gran_sabana_ramirez_2012",
        "titulo": "Florística y grupos funcionales de plantas en comunidades herbáceo-arbustivas del sector Gran Sabana",
        "autores": "N. Ramírez, O. Hokche & H. Briceño",
        "anio": "2012",
        "categoria": "Inventario regional",
        "estados": "BO",
        "area_geografica": "7 comunidades herbáceo-arbustivas (Parupa, Mareman, Liworiwo, Jardín), P.N. Canaima",
        "alt_min": "800",
        "alt_max": "1450",
        "especies_reportadas": "356",
        "archivo_pdf": "FLORÍSTICA Y GRUPOS FUNCIONALES DE PLANTAS EN Gran Sabana Bolivar.pdf",
        "archivo_csv": "gran_sabana_ramirez_2012.csv",
        "pag_inicio": "37",
        "pag_fin": "57",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Ramírez, N., O. Hokche & H. Briceño. 2012. Florística y grupos funcionales de plantas en comunidades herbáceo-arbustivas del sector Gran Sabana, estado Bolívar, Venezuela. Acta Bot. Venez. 35(2): 247-302.",
        "url": "http://www.redalyc.org/articulo.oa?id=86230266004",
        "activo": "SI",
    },
]

with open(CATALOGO_CSV, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    fieldnames = reader.fieldnames
    existentes = list(reader)

ids_existentes = {r["id_obra"] for r in existentes}
agregadas = 0
for o in NUEVAS_OBRAS:
    if o["id_obra"] not in ids_existentes:
        existentes.append(o)
        agregadas += 1

with open(CATALOGO_CSV, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    w.writerows(existentes)
print(f"Catálogo maestro actualizado: +{agregadas} obras nuevas (total: {len(existentes)})")


# 3. Agregar las 10 nuevas zonas geográficas al GeoJSON (con GPS exactos donde aplica)
NUEVAS_ZONAS = [
    {
        "type": "Feature",
        "properties": {"id_obra": "sipapo_camaripano_2003", "nombre": "Río Sipapo (Camaripano-Venero & Castillo 2003)", "estados": "AM", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": bbox_polygon(-67.80, 4.65, -67.45, 5.05)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "arbustivas_cuao_sipapo_avendano_2006", "nombre": "Área Cuao-Sipapo-Orinoco Medio (Avendaño & Castillo 2006)", "estados": "AM", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": bbox_polygon(-67.85, 4.85, -67.55, 5.15)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "planicie_deltaica_gonzalez_2023", "nombre": "Planicie Deltáica al sur de Río Grande (González et al. 2023)", "estados": "DA", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": bbox_polygon(-61.75, 8.20, -60.85, 8.65)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "la_cumaca_varela_2015", "nombre": "Finca La Cumaca, San Diego (Varela et al. 2015)", "estados": "CA", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-67.95, 10.27, radius_km=3.0)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "laguna_el_morro_valerio_2013", "nombre": "Laguna El Morro, Isla de Margarita (Valerio et al. 2013)", "estados": "NE", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-63.82, 10.96, radius_km=2.5)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "araya_suroccidental_jimenez_2017", "nombre": "Sector suroccidental Península de Araya (Jiménez et al. 2017)", "estados": "SU", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": bbox_polygon(-64.30, 10.55, -64.12, 10.64)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "chaguaramal_paria_colonnello_2012", "nombre": "Chaguaramal, Península de Paria (Colonnello et al. 2012)", "estados": "SU", "precision": "coordenadas_gps_pdf"},
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-63.05306, 10.57056, radius_km=3.5)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "rio_san_jose_imataca_diaz_2010", "nombre": "Río San José, Reserva Forestal Imataca (Díaz et al. 2010)", "estados": "BO", "precision": "coordenadas_gps_pdf"},
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-62.17917, 8.23833, radius_km=4.0)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "caparo_lenosas_leon_2014", "nombre": "Unidad Experimental Caparo (León 2014)", "estados": "BA", "precision": "coordenadas_pdf_unidad_experimental"},
        "geometry": {"type": "Polygon", "coordinates": bbox_polygon(-71.02, 7.36, -70.90, 7.49)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "gran_sabana_ramirez_2012", "nombre": "Sector Gran Sabana (Ramírez, Hokche & Briceño 2012)", "estados": "BO", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": bbox_polygon(-61.85, 4.55, -60.75, 5.85)},
    },
]

with open(GEOJSON_PATH, "r", encoding="utf-8") as f:
    gj = json.load(f)

z_existentes = {ft["properties"]["id_obra"] for ft in gj["features"]}
z_add = 0
for ft in NUEVAS_ZONAS:
    if ft["properties"]["id_obra"] not in z_existentes:
        gj["features"].append(ft)
        z_add += 1

with open(GEOJSON_PATH, "w", encoding="utf-8") as f:
    json.dump(gj, f, ensure_ascii=False, indent=2)

print(f"GeoJSON actualizado: +{z_add} zonas nuevas (total: {len(gj['features'])})")