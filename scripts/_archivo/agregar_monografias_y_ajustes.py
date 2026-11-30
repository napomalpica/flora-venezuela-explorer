import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG_DIR = ROOT / "data-fuentes" / "regionales"
CSV_DIR = REG_DIR / "csv"
CATALOGO_CSV = REG_DIR / "catalogo_obras.csv"
GEOJSON_PATH = ROOT / "docs" / "data" / "zonas_regionales.geojson"


def circle_polygon(lon, lat, radius_km=3.0, steps=24):
    coords = []
    dlat = radius_km / 111.0
    dlon = radius_km / (111.0 * math.cos(math.radians(lat)))
    for i in range(steps):
        ang = 2 * math.pi * i / steps
        coords.append([round(lon + dlon * math.cos(ang), 5), round(lat + dlat * math.sin(ang), 5)])
    coords.append(coords[0])
    return [coords]


# 1. CSVs curados de las 4 monografías nacionales
MONOGRAFIAS_CSV = {
    "stylosanthes_calles_2016.csv": [
        ("Stylosanthes angustifolia", "", "30", "290", "Llanos Centrales y Orientales; rara (Rabinowitz)"),
        ("Stylosanthes capitata", "", "10", "300", "Llanos Orientales y Centrales; suelos arenosos ácidos; rara"),
        ("Stylosanthes falconensis", "FA", "900", "1200", "Endémica de la Sierra de San Luis (Falcón); propuesta EN (UICN)"),
        ("Stylosanthes gracilis", "", "15", "1200", "Principalmente oriente de Venezuela; sabanas; rara"),
        ("Stylosanthes guianensis", "", "10", "1900", "Distribución más amplia en Venezuela (incluye sur de 4°N); no rara"),
        ("Stylosanthes hamata", "", "0", "900", "Costas NO, centro-norte y NE, Andes y Llanos; no rara"),
        ("Stylosanthes humilis", "", "10", "700", "Llanos, piedemonte andino y costa NO; no rara"),
        ("Stylosanthes scabra", "", "630", "1200", "Andes, Cordillera de la Costa y norte de los Llanos; rara"),
        ("Stylosanthes sericeiceps", "ME", "500", "2500", "Endémica de Mérida; matorrales xerofíticos; muy rara, propuesta EN (UICN)"),
        ("Stylosanthes venezuelensis", "DC", "900", "1000", "Endémica de la Cordillera de la Costa (Caracas); muy rara, propuesta CR (UICN)"),
        ("Stylosanthes viscosa", "", "0", "725", "Oriente y occidente de Venezuela; sabanas y matorrales xerófilos; rara"),
    ],
    "psidium_rivero_2017.csv": [
        ("Calycolpus moritzianus", "LA ME TA", "400", "2400", "Cínaro / Cínare / Jumangue; bosques nublados y montanos (taxón relacionado)"),
        ("Psidium acutangulum", "AM AN AP BA BO CO DA GU", "50", "500", "Guayaba Pará / Aracá / Guayabo agrio; riberas y áreas anegadas"),
        ("Psidium guajava", "AM AP AR BO CA FA LA ME MI NE SU TA TR ZU", "68", "1800", "Guayabo / Guayaba; ampliamente cultivada y naturalizada"),
        ("Psidium guineense", "AM AP AR BA BO CA CO DA DC FA GU ME MI MO PO TA TR YA ZU", "50", "2200", "Guayabito sabanero / Guayaba brasilera; sabanas y chaparrales"),
        ("Psidium maribense", "AN AP AR BA BO DA GU", "40", "100", "Guayabito de agua / Guayabo tortuguero; riberas inundables"),
        ("Psidium salutare", "AM AP BA BO CO GU LA ME MO PO SU ZU", "50", "1850", "Guayabita / Guayabo rajado; sabanas y pastizales"),
        ("Psidium sartorianum", "AR BO DC FA LA MI MO SU ZU", "20", "1500", "Guayabita del Perú; bosque seco tropical, sabanas y bosque montano bajo"),
    ],
    "erythrina_avendano_2014.csv": [
        ("Erythrina abyssinica", "DC PO", "400", "900", "Bucare piñón; africana introducida/naturalizada; nuevo reporte DC"),
        ("Erythrina berteroana", "DC MI TR YA ZU", "50", "1800", "Bucare Anauco; nuevos reportes DC, MI, YA"),
        ("Erythrina cochleata", "ZU", "1000", "1030", "Bucare; Sierra de Perijá (San José de los Altos)"),
        ("Erythrina edulis", "ME MI TA", "1000", "3000", "Chachafruto; comestible; nuevos reportes ME, MI"),
        ("Erythrina fusca", "AN AP AR BA BO CA DA DC GU LA ME MI MO PO SU TA YA ZU", "5", "1950", "Bucare Anauco / Reinoso / Oparu; nuevo reporte PO"),
        ("Erythrina mitis", "AM AR BA BO CA CO DC FA LA ME MI PO SU TR VA YA ZU", "20", "1850", "Peonía / Perichique; endémica de Venezuela; nuevo reporte AR"),
        ("Erythrina pallida", "AN DC FA LA MI SU", "30", "900", "Bucare Peonía / Barisigua; nuevo reporte AN"),
        ("Erythrina poeppigiana", "AM AN AR BA BO CA CO DC FA GU LA ME MI MO PO SU TA TR VA YA ZU", "50", "2100", "Bucare / Bucare pelón; bosques semideciduos, nublados y cafetales"),
        ("Erythrina rubrinervia", "AM BA LA ME PO TA TR ZU", "270", "1900", "Bucare chochito / Chocho; nuevos reportes PO, ZU"),
        ("Erythrina variegata", "BO DC LA ME PO ZU", "80", "900", "Bucare blanco / Bucare de la India; introducida; nuevos reportes BO, LA, PO, ZU"),
        ("Erythrina velutina", "AN AR CA CO DC FA GU LA MI MO NE SU TA TR ZU", "0", "1300", "Bucare velludo; nuevos reportes LA, NE, TR"),
    ],
    "critonia_benitez_2011.csv": [
        ("Critonia eggersii", "ME", "1300", "1300", "Trepadora; sotobosque de selva siempreverde entre Estanques y Las Coloradas"),
        ("Critonia heteroneura", "AR DF MI TA TR YA", "1200", "2500", "Arbusto/árbol; selvas nubladas de Cordillera de la Costa y Andes"),
        ("Critonia morifolia", "AP AR DF ME TR", "250", "1650", "Arbusto/árbol escandente; bosques nublados, selvas siempreverdes y de galería"),
        ("Critonia naiguatensis", "AR DF", "1300", "1450", "Trepadora; Cordillera de la Costa (Cerro Naiguatá y P.N. Henri Pittier)"),
    ],
}

for fname, rows in MONOGRAFIAS_CSV.items():
    out = CSV_DIR / fname
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["nombre_original", "estados", "alt_min", "alt_max", "notas"])
        w.writerows(rows)
    print(f"CSV curado listo: {out.name} ({len(rows)} spp.)")


# 2. Metadatos de las 4 monografías para catalogo_obras.csv
NUEVAS_MONOGRAFIAS = [
    {
        "id_obra": "stylosanthes_calles_2016",
        "titulo": "Estudios biogeográficos de las especies venezolanas de Stylosanthes (Leguminosae)",
        "autores": "T. Calles, R. Schultze-Kraft & O. Guenni",
        "anio": "2016",
        "categoria": "Monografía / Sinopsis",
        "estados": "DC FA ME",
        "area_geografica": "Distribución nacional (con foco en Llanos Orientales y 3 endémicas montanas)",
        "alt_min": "0",
        "alt_max": "2500",
        "especies_reportadas": "11",
        "archivo_pdf": "Check BIOGEOGRAPHICAL STUDIES OF VENEZUELAN SPECIES OF STYLOSANTHES (LEGUMINOSAE).pdf",
        "archivo_csv": "stylosanthes_calles_2016.csv",
        "pag_inicio": "1",
        "pag_fin": "24",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Calles, T., R. Schultze-Kraft & O. Guenni. 2016. Biogeographical studies of Venezuelan species of Stylosanthes (Leguminosae). Acta Bot. Venez. 39(2): 180-202.",
        "url": "http://www.redalyc.org/articulo.oa?id=86253677003",
        "activo": "SI",
    },
    {
        "id_obra": "psidium_rivero_2017",
        "titulo": "Contribuciones al estudio sistemático de especies de Psidium (Myrtaceae) de Venezuela",
        "autores": "G. Rivero-Maldonado, D. Pacheco-Rivera, A. B. Sánchez-Urdaneta, M. Quirós & G. Sthormes-Méndez",
        "anio": "2017",
        "categoria": "Monografía / Sinopsis",
        "estados": "AM AN AP AR BA BO CA CO DA DC FA GU LA ME MI MO NE PO SU TA TR YA ZU",
        "area_geografica": "Distribución nacional (con énfasis en el occidente del país)",
        "alt_min": "20",
        "alt_max": "2400",
        "especies_reportadas": "7",
        "archivo_pdf": "CONTRIBUCIONES AL ESTUDIO SISTEMÁTICO en venezuela.pdf",
        "archivo_csv": "psidium_rivero_2017.csv",
        "pag_inicio": "1",
        "pag_fin": "45",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Rivero-Maldonado, G., D. Pacheco-Rivera, A. B. Sánchez-Urdaneta, M. Quirós de González & G. Sthormes-Méndez. 2017. Contribuciones al estudio sistemático de especies de Psidium (Myrtaceae) de Venezuela. Acta Bot. Venez. 40(1): 53-96.",
        "url": "http://www.redalyc.org/articulo.oa?id=86254887003",
        "activo": "SI",
    },
    {
        "id_obra": "erythrina_avendano_2014",
        "titulo": "El género Erythrina L. (Leguminosae-Faboideae) en Venezuela",
        "autores": "N. Avendaño & A. Castillo",
        "anio": "2014",
        "categoria": "Monografía / Sinopsis",
        "estados": "AM AN AP AR BA BO CA CO DA DC FA GU LA ME MI MO NE PO SU TA TR VA YA ZU",
        "area_geografica": "Distribución nacional (24 entidades federales)",
        "alt_min": "0",
        "alt_max": "3000",
        "especies_reportadas": "11",
        "archivo_pdf": "EL GÉNERO ERYTHRINA L. (LEGUMINOSAE-FABOIDEAE) EN VENEZUELA.pdf",
        "archivo_csv": "erythrina_avendano_2014.csv",
        "pag_inicio": "1",
        "pag_fin": "43",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Avendaño, N. & A. Castillo. 2014. El género Erythrina L. (Leguminosae-Faboideae) en Venezuela. Acta Bot. Venez. 37(2): 123-164.",
        "url": "http://www.redalyc.org/articulo.oa?id=86243121002",
        "activo": "SI",
    },
    {
        "id_obra": "critonia_benitez_2011",
        "titulo": "Especies venezolanas del género Critonia (Asteraceae)",
        "autores": "C. E. Benítez de Rojas",
        "anio": "2011",
        "categoria": "Monografía / Sinopsis",
        "estados": "AP AR DF ME MI TA TR YA",
        "area_geografica": "Cordillera de la Costa, Andes y Reserva Forestal San Camilo",
        "alt_min": "250",
        "alt_max": "2500",
        "especies_reportadas": "4",
        "archivo_pdf": "ESPECIES VENEZOLANAS DEL GÉNERO CRITONIA.pdf",
        "archivo_csv": "critonia_benitez_2011.csv",
        "pag_inicio": "1",
        "pag_fin": "11",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Benítez de Rojas, C. E. 2011. Especies venezolanas del género Critonia (Asteraceae). Acta Bot. Venez. 34(2): 407-416.",
        "url": "http://www.redalyc.org/articulo.oa?id=86224344008",
        "activo": "SI",
    },
]

# 3. Ajustes exactos de páginas, especies reportadas y autores para los 4 inventarios recién revisados
AJUSTES = {
    "chaguaramal_paria_colonnello_2012": {
        "autores": "G. Colonnello, L. Rodríguez & R. Guinaglia",
        "area_geografica": "Chaguaramal al sur de Catuaro Abajo, borde NO del P.N. Turuépano (10°34'14\"N, 63°03'11\"O)",
        "especies_reportadas": "75",
        "pag_inicio": "15",
        "pag_fin": "16",
        "url": "http://www.redalyc.org/articulo.oa?id=86225571001",
    },
    "rio_san_jose_imataca_diaz_2010": {
        "area_geografica": "Río San José, Campamento El Buey, Reserva Forestal de Imataca (8°14'18\"N, 62°10'45\"O)",
        "alt_min": "350",
        "alt_max": "380",
        "especies_reportadas": "77",
        "pag_inicio": "17",
        "pag_fin": "22",
        "url": "http://www.redalyc.org/articulo.oa?id=86215605001",
    },
    "caparo_lenosas_leon_2014": {
        "area_geografica": "Unidad Experimental Reserva Forestal Caparo (7°24'–7°27'N, 70°56'–70°57'O)",
        "alt_min": "140",
        "alt_max": "140",
        "especies_reportadas": "69",
        "pag_inicio": "7",
        "pag_fin": "10",
        "url": "http://www.redalyc.org/articulo.oa?id=86243121001",
    },
    "gran_sabana_ramirez_2012": {
        "area_geografica": "7 comunidades herbáceo-arbustivas (Parupa, Mareman, Liworiwo, Jardín), P.N. Canaima",
        "especies_reportadas": "356",
        "pag_inicio": "37",
        "pag_fin": "57",
        "url": "http://www.redalyc.org/articulo.oa?id=86230266004",
    },
    "cienaga_la_palmita_zulia_2010": {
        "activo": "NO",
    },
}

with open(CATALOGO_CSV, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    fieldnames = reader.fieldnames
    obras = list(reader)

for o in obras:
    if o["id_obra"] in AJUSTES:
        o.update(AJUSTES[o["id_obra"]])

ids = {o["id_obra"] for o in obras}
agregadas = 0
for m in NUEVAS_MONOGRAFIAS:
    if m["id_obra"] not in ids:
        obras.append(m)
        agregadas += 1

with open(CATALOGO_CSV, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    w.writerows(obras)
print(f"Catálogo actualizado: +{agregadas} monografías, {len(AJUSTES)} registros afinados (total: {len(obras)} obras)")

# 4. Actualizar coordenadas exactas en zonas_regionales.geojson
GEO_FIX = {
    "chaguaramal_paria_colonnello_2012": {
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-63.05306, 10.57056, radius_km=3.5)},
        "precision": "coordenadas_gps_pdf",
    },
    "rio_san_jose_imataca_diaz_2010": {
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-62.17917, 8.23833, radius_km=4.0)},
        "precision": "coordenadas_gps_pdf",
    },
    "caparo_lenosas_leon_2014": {
        "geometry": {
            "type": "Polygon",
            "coordinates": [[
                [-71.02, 7.36], [-70.90, 7.36], [-70.90, 7.49], [-71.02, 7.49], [-71.02, 7.36]
            ]],
        },
        "precision": "coordenadas_pdf_unidad_experimental",
    },
}

with open(GEOJSON_PATH, "r", encoding="utf-8") as f:
    gj = json.load(f)

for ft in gj["features"]:
    oid = ft["properties"].get("id_obra")
    if oid in GEO_FIX:
        ft["geometry"] = GEO_FIX[oid]["geometry"]
        ft["properties"]["precision"] = GEO_FIX[oid]["precision"]

with open(GEOJSON_PATH, "w", encoding="utf-8") as f:
    json.dump(gj, f, ensure_ascii=False, indent=2)
print("GeoJSON afinado con coordenadas exactas para Chaguaramal, Imataca (Río San José) y Caparo.")