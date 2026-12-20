import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "invasoras"

flora = json.load(open(ROOT / "docs" / "data" / "flora.json", encoding="utf-8"))
fams = flora["meta"]["familias"]
griis_portal = flora["meta"]["griis"]["especies"]
sp_by_id = {s[0]: s for s in flora["species"]}

# 1. Polish bibliografia_invasoras.csv (exact pages from downloaded PDFs + add Bello-Pulido et al. 2024)
bib_path = OUT / "bibliografia_invasoras.csv"
bib_rows = list(csv.DictReader(open(bib_path, encoding="utf-8")))
for r in bib_rows:
    if r["id_fuente"] == "bello_pulido_2022":
        r["cita_completa"] = (
            "Bello-Pulido, J. A., F. Marval Ugas, N. Avendaño, J. H. Peñuela, S. Díaz Fernández, "
            "M. J. Martínez Veneris & J. M. Cariaco Bello. 2022. Presencia en el estado Sucre (Venezuela) "
            "de la especie invasora Crotalaria lanceolata E. Mey. (Leguminosae-Faboideae). "
            "Mem. Fund. La Salle Ci. Nat. 80(189): 5-9. https://doi.org/10.5281/zenodo.6387518"
        )
        r["alcance_venezuela"] = "Estado Sucre (Barbacoas y Nurucual, linderos PN Mochima) + confirma Táchira 1976 (MO)"
        r["verificacion"] = "DataCite verificado + PDF abierto leído íntegramente (5 pp., BelloPulido_2022_Crotalaria_lanceolata_Sucre.pdf)."
    elif r["id_fuente"] == "torres_lujan_2011":
        r["cita_corta"] = "Luján et al. (2011)"
        r["cita_completa"] = (
            "Luján, M., N. Gutiérrez & J. Gaviria. 2011. Asystasia gangetica (L.) T. Anders. subsp. micrantha "
            "(Nees) Ensermu (Acanthaceae), un nuevo reporte para Venezuela. Ernstia 21(2): 131-137."
        )
        r["alcance_venezuela"] = "Estado Mérida (Sur del Lago, plantación de cacao, subsp. micrantha) + revisión de herbarios VEN/MERC/MERF en 13 estados (subsp. gangetica)"
        r["especies_clave"] = "Asystasia gangetica subsp. micrantha (M. Luján 396, MERC); A. gangetica subsp. gangetica (añade FA y VA en VEN)"
        r["verificacion"] = "OpenAlex + Saber UCV + PDF abierto leído íntegramente (7 pp., TorresLujan_2011_Asystasia_gangetica_Venezuela.pdf)."
    elif r["id_fuente"] == "rodriguez_guia_2018":
        r["cita_completa"] = (
            "Rodríguez-Guia, A., C. Rodríguez & J. G. Rodríguez-Quintal. 2018. Halophila stipulacea "
            "(Hydrocharitaceae) en la Laguna de Yapascua, Parque Nacional San Esteban, Carabobo, Venezuela. "
            "Acta Bot. Venez. 41(1): 109-121."
        )
        r["especies_clave"] = "Halophila stipulacea (A. Rodríguez LUC 1370; cobertura 40-100%, biomasa 40,62 g/m²)"
        r["verificacion"] = "OpenAlex + Saber UCV + PDF abierto leído íntegramente (13 pp., RodriguezGuia_2018_Halophila_stipulacea_Yapascua.pdf)."
    elif r["id_fuente"] == "barrios_2026":
        r["cita_corta"] = "Barrios-Montilla & Fernández-Trómpiz (2026)"
        r["cita_completa"] = (
            "Barrios-Montilla, J. & R. Fernández-Trómpiz. 2026. Primer registro de Halophila stipulacea "
            "(Forsskål) Ascherson 1867 en la bahía de Cata, estado Aragua, Venezuela. "
            "Bol. Inst. Oceanogr. Venezuela (pp. 22-27). https://doi.org/10.5281/zenodo.21895920"
        )
        r["acceso_abierto"] = "si (Bol. Inst. Oceanogr. / Zenodo PDF descargado en pdfs_abiertos/)"
        r["especies_clave"] = "Halophila stipulacea (pradera densa 2-12 m de profundidad, playa de alta energía, aguas servidas)"
        r["verificacion"] = "OpenAlex + DOI Zenodo + PDF abierto leído íntegramente (6 pp., Barrios_2026_Halophila_stipulacea_Cata.pdf)."

if not any(r["id_fuente"] == "bello_pulido_2024" for r in bib_rows):
    bib_rows.append({
        "id_fuente": "bello_pulido_2024",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Bello-Pulido et al. (2024)",
        "cita_completa": (
            "Bello-Pulido, J., J. Barrios-Montilla, A. Quintero & J. F. Gamboa-Márquez. 2024. "
            "Registro de la fanerógama marina introducida Halophila stipulacea (Forssk.) Asch. 1867 "
            "en el Archipiélago de Los Roques, Venezuela. Mem. Fund. La Salle Ci. Nat. 82(192): 71-80."
        ),
        "doi_o_url": "https://fundacionlasalle.org.ve/",
        "acceso_abierto": "consultar Memoria FLASA / Zenodo",
        "verificacion": "Citado íntegramente en Barrios-Montilla & Fernández-Trómpiz (2026, p. 26).",
        "alcance_venezuela": "Archipiélago de Los Roques (Dependencias Federales, DE)",
        "especies_clave": "Halophila stipulacea (invasora marina en praderas insulares de Los Roques)",
        "prioridad_integracion": "2_complementaria",
    })

with open(bib_path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(bib_rows[0].keys()))
    w.writeheader()
    w.writerows(bib_rows)

# 2. Polish especies_invasoras_curadas.csv (fix familia bug + add portal_griis_actual + estados_portal_actual + novedades_pdf)
cur_path = OUT / "especies_invasoras_curadas.csv"
cur_rows = list(csv.DictReader(open(cur_path, encoding="utf-8")))

MISSING_FAMILIES = {
    "Albizia procera": "FABACEAE",
    "Salsola kali": "AMARANTHACEAE",
    "Kalanchoe × houghtonii": "CRASSULACEAE",
    "Acacia mangium": "FABACEAE",
}

PDF_UPDATES = {
    "Crotalaria lanceolata": "Añade estado SU (Barbacoas y Nurucual, linderos PN Mochima, IRBR, Bello-Pulido et al. 2022, p. 7); en portal solo figuraba TA.",
    "Asystasia gangetica": "Añade estados FA (W. Meier & G. Forbes 12815, VEN) y VA (R. Veracierto 18, VEN) + primer registro nacional de subsp. micrantha en ME (M. Luján 396, MERC, Luján et al. 2011, pp. 134-135).",
    "Halophila stipulacea": "Añade estados VA (Vera et al. 2014), CA (A. Rodríguez LUC 1370, Rodríguez-Guia et al. 2018, p. 112) y AR (Bahía de Cata, Barrios-Montilla & Fernández-Trómpiz 2026, p. 23); corregir alt_min/max (hoy figura 1-40 m siendo marina submareal 0 m, 1.5-12 m prof.).",
    "Persicaria capitata": "Cambiar bio Cultivada -> Introducida; añade estados VA y MI; bajar alt_min de 1570 a 850 m (Meier 2006, pp. 1-16, especímenes VEN/MY/K/MO/US).",
    "Persicaria nepalensis": "Añade estado VA (San Isidro de Galipán - Macuto) y subir alt_max de 2700 a 2900 m (Pregonero, TA, Badillo et al. 7873 MY; Meier 2006).",
    "Kalanchoe daigremontiana": "Revisar bio (Cultivada -> Introducida) y nota taxonómica: Herrando-Moraira et al. (2020, coautora I. Herrera) corrigen que la invasora de PN Cerro Saroche corresponde al híbrido Kalanchoe × houghtonii.",
    "Kalanchoe × houghtonii": "Añadir al portal como especie aceptada introducida/invasora en Venezuela (LA, FA, MI; registros desde 1979-1984; Herrando-Moraira et al. 2020 Sci. Rep. 10: 3143).",
    "Stapelia gigantea": "Cambiar bio Cultivada -> Introducida; invasora demostrada en matorrales xerófilos del PN Cerro Saroche, LA (Herrera & Nassar 2009; Herrera et al. 2016a).",
}

out_cur = []
for r in cur_rows:
    sp_name = r["especie_aceptada"]
    pid = r.get("portal_id", "").strip()
    if pid:
        s = sp_by_id[int(pid)]
        r["familia"] = fams[s[1]]
        r["estados_portal_actual"] = " ".join(s[15]) if s[15] else ""
        g = griis_portal.get(s[19])
        r["en_portal_griis_actual"] = ("invasora" if g[1] else "exotica") if g else "no"
    else:
        r["familia"] = MISSING_FAMILIES.get(sp_name, "")
        r["estados_portal_actual"] = ""
        r["en_portal_griis_actual"] = "ausente_en_portal"

    # Update states/sources for the 3 refined PDF species
    if sp_name == "Crotalaria lanceolata":
        r["estados_o_areas_ve"] = "SU (Barbacoas y Nurucual, linderos PN Mochima), TA (San Cristóbal - Chorro del Indio, 1976)"
        r["fuentes_verificadas"] = "Bello-Pulido et al. (2022) Mem. Fund. La Salle Ci. Nat. 80(189): 5-9 (10.5281/zenodo.6387518)"
    elif sp_name == "Asystasia gangetica":
        r["estados_o_areas_ve"] = "ME (subsp. micrantha, Sur del Lago 200 m) + 13 estados revisados en VEN/MERC/MERF (incl. FA y VA ausentes en portal)"
        r["fuentes_verificadas"] = "Luján et al. (2011) Ernstia 21(2): 131-137 (subsp. micrantha); GRIIS Alien"
    elif sp_name == "Halophila stipulacea":
        r["estados_o_areas_ve"] = "VA (Puerto Azul), CA (Laguna de Yapascua, PN San Esteban), DE (Los Roques), AR (Bahía de Cata)"
        r["fuentes_verificadas"] = "Vera et al. (2014) Caribb. J. Sci. 48(1): 66-70; Rodríguez-Guia et al. (2018) Acta Bot. Venez. 41(1): 109-121; Bello-Pulido et al. (2024) Mem. FLASA 82(192): 71-80; Barrios-Montilla & Fernández-Trómpiz (2026) Bol. Inst. Oceanogr. Ven."
        r["alerta_o_conflicto"] = "CORREGIR_ESTADOS_Y_ALTITUD (en portal solo tiene DE y alt=1-40 m; es marina submareal con registros en VA, CA, DE, AR)"

    r["novedades_de_pdfs_oa"] = PDF_UPDATES.get(sp_name, "")
    out_cur.append(r)

fields_cur = [
    "especie_aceptada", "portal_id", "powo_id", "familia", "portal_bio", "wcvp_ven",
    "en_griis_ve", "griis_invasora", "en_portal_griis_actual", "categoria_propuesta",
    "ecosistemas_ve", "estados_portal_actual", "estados_o_areas_ve",
    "fuentes_verificadas", "alerta_o_conflicto", "novedades_de_pdfs_oa"
]
with open(cur_path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields_cur)
    w.writeheader()
    w.writerows(out_cur)

# 3. Rewrite transcripciones_abiertas_invasoras.csv with 100% verbatim PDF coordinates, vouchers, dates, and pages
trans_rows = [
    {
        "obra": "meier_2006",
        "especie": "Persicaria nepalensis",
        "estados": "AR",
        "localidad": "Distrito Ricaurte: Colonia Tovar, 10°24'30\"N 67°17'30\"O",
        "alt_min": "1700", "alt_max": "1750",
        "ejemplares": "W. Meier & G. Forbes 9522 (K, M, MERF, MO, MY, NY, PORT, US, VEN)",
        "estatus_en_obra": "invasora / maleza agresiva",
        "pagina_o_fuente": "Acta Bot. Venez. 29(1): 1-16 (SciELO OA)",
        "impacto_en_portal": "Ya en portal (AR); confirma ejemplares múltiples",
    },
    {
        "obra": "meier_2006",
        "especie": "Persicaria nepalensis",
        "estados": "DF VA",
        "localidad": "PN El Ávila: Galipán, San Isidro de Galipán - Macuto, El Junquito, Alto de Izcaragua",
        "alt_min": "1700", "alt_max": "2050",
        "ejemplares": "W. Meier 9284, 9475; W. Meier & G. Forbes 9494, 9498 (VEN, MO, NY, US, K)",
        "estatus_en_obra": "invasora / maleza agresiva en cultivos de fresa y bordes de caminos",
        "pagina_o_fuente": "Acta Bot. Venez. 29(1): 1-16 (SciELO OA)",
        "impacto_en_portal": "AÑADE estado VA (actualmente solo AR BA DF LA TA)",
    },
    {
        "obra": "meier_2006",
        "especie": "Persicaria nepalensis",
        "estados": "TA",
        "localidad": "Distrito Junín: Quebrada Azul entre El Reposo y La Legía; Distrito Uribante: 44 km NO de Pregonero",
        "alt_min": "2150", "alt_max": "2900",
        "ejemplares": "V. M. Badillo, C. E. Benítez de Rojas & T. Ruiz 7873 (MY)",
        "estatus_en_obra": "naturalizada / invasora",
        "pagina_o_fuente": "Acta Bot. Venez. 29(1): 1-16 (SciELO OA)",
        "impacto_en_portal": "EXTIENDE alt_max de 2700 a 2900 m",
    },
    {
        "obra": "meier_2006",
        "especie": "Persicaria capitata",
        "estados": "AR",
        "localidad": "Distrito Ricaurte: carretera Colonia Tovar - La Victoria, Potrero Perdido, Cruz Verde",
        "alt_min": "1600", "alt_max": "2060",
        "ejemplares": "Y. Castillo S. s/n (MY); W. Meier & G. Forbes 9520, 9546 (K, M, MO, MY, VEN)",
        "estatus_en_obra": "naturalizada / invasora",
        "pagina_o_fuente": "Acta Bot. Venez. 29(1): 1-16 (SciELO OA)",
        "impacto_en_portal": "CAMBIA bio Cultivada -> Introducida",
    },
    {
        "obra": "meier_2006",
        "especie": "Persicaria capitata",
        "estados": "DF VA",
        "localidad": "PN El Ávila: teleférico - Hotel Humboldt, Quebrada San José de Galipán, San Isidro de Galipán - Macuto",
        "alt_min": "850", "alt_max": "2120",
        "ejemplares": "W. Meier 6414 (VEN); W. Meier & J. L. Hernández-Bretón 9043 (VEN); A. Narváez 107 (VEN); W. Meier & G. Forbes 9577 (US, VEN)",
        "estatus_en_obra": "invasora dominante en deslaves de diciembre 1999 y muros/caminos",
        "pagina_o_fuente": "Acta Bot. Venez. 29(1): 1-16 (SciELO OA)",
        "impacto_en_portal": "AÑADE estado VA; EXTIENDE alt_min de 1570 a 850 m; CAMBIA bio Cultivada -> Introducida",
    },
    {
        "obra": "meier_2006",
        "especie": "Persicaria capitata",
        "estados": "AR MI DF",
        "localidad": "Colonia Tovar: Geremba, Arco de Colonia Tovar, 10°25'30\"N 67°14'30\"O",
        "alt_min": "2150", "alt_max": "2200",
        "ejemplares": "W. Meier & G. Forbes (29/11/2003)",
        "estatus_en_obra": "naturalizada / invasora",
        "pagina_o_fuente": "Acta Bot. Venez. 29(1): 1-16 (SciELO OA)",
        "impacto_en_portal": "AÑADE estado MI",
    },
    {
        "obra": "herrando_moraira_2020",
        "especie": "Kalanchoe × houghtonii",
        "estados": "LA",
        "localidad": "Parque Nacional Cerro Saroche (y registros venezolanos desde 1979-1984; coautora I. Herrera)",
        "alt_min": "", "alt_max": "",
        "ejemplares": "Poblaciones estudiadas por Herrera & Nassar (2009) y Herrera et al. (2012, 2016a, 2018), previamente identificadas como K. daigremontiana",
        "estatus_en_obra": "invasora con impacto demostrado sobre reclutamiento de cactáceas nativas y ciclos edáficos de C y N",
        "pagina_o_fuente": "Sci. Rep. 10: 3143 (Nature OA)",
        "impacto_en_portal": "AÑADE taxón ausente en flora.json (Kalanchoe × houghtonii) + corrige identidad taxonómica de la invasión en PN Cerro Saroche",
    },
    {
        "obra": "bello_pulido_2022",
        "especie": "Crotalaria lanceolata",
        "estados": "SU",
        "localidad": "Linderos del Parque Nacional Mochima: Barbacoas (10°19'25\"N 64°10'48\"O, autopista A. J. de Sucre sector INPARQUE, 26-IX-2020) y Nurucual (10°17'08\"N 64°23'55\"O, distribuidor La Leona, 26-XI-2020)",
        "alt_min": "", "alt_max": "",
        "ejemplares": "Muestras determinadas y depositadas en Herbario IRBR (Universidad de Oriente, Cumaná)",
        "estatus_en_obra": "especie exótica invasora (primer registro para el estado Sucre)",
        "pagina_o_fuente": "Mem. Fund. La Salle Ci. Nat. 80(189): 5-9, pp. 6-7 (Zenodo OA PDF)",
        "impacto_en_portal": "AÑADE estado SU (en portal solo figuraba TA)",
    },
    {
        "obra": "bello_pulido_2022",
        "especie": "Crotalaria lanceolata",
        "estados": "TA",
        "localidad": "Entre San Cristóbal y Chorro del Indio, 07°43'41\"N 72°00'00\"O (22-VIII-1976)",
        "alt_min": "950", "alt_max": "1050",
        "ejemplares": "T. Croat 38435 (MO)",
        "estatus_en_obra": "registro histórico confirmado en Venezuela",
        "pagina_o_fuente": "Mem. Fund. La Salle Ci. Nat. 80(189): 5-9, p. 6 (Zenodo OA PDF)",
        "impacto_en_portal": "Confirma TA y precisa altitud 950-1050 m (en portal figura 1000-1000 m)",
    },
    {
        "obra": "torres_lujan_2011",
        "especie": "Asystasia gangetica subsp. micrantha",
        "estados": "ME",
        "localidad": "Municipio Caracciolo Parra y Olmedo, entre Guachizón y El Pinar cerca de Tucaní, finca El Pedregal (plantación de cacao, sur del lago de Maracaibo), 15-IX-2010",
        "alt_min": "200", "alt_max": "200",
        "ejemplares": "M. Luján 396 (MERC; 3 especímenes revisados)",
        "estatus_en_obra": "primer reporte para Venezuela; invasora paleotropical agresiva, amenaza para cultivos y flora nativa",
        "pagina_o_fuente": "Ernstia 21(2): 131-137, pp. 132, 134-135 (Saber UCV OA PDF)",
        "impacto_en_portal": "Documenta subespecie invasora más agresiva (subsp. micrantha) en ME",
    },
    {
        "obra": "torres_lujan_2011",
        "especie": "Asystasia gangetica",
        "estados": "FA VA",
        "localidad": "Falcón: Sierra de San Luis, lado sur, Cabure, 11°08'N 69°37'O, 500-600 m (18-I-2006); Vargas: La Guaira, Caraballeda, Los Corales, 10°30'N 67°20'O, 20 m (I-1984)",
        "alt_min": "20", "alt_max": "600",
        "ejemplares": "W. Meier & G. Forbes 12815 (VEN); R. Veracierto 18 (VEN)",
        "estatus_en_obra": "introducida y naturalizada (material examinado de subsp. gangetica en 13 estados)",
        "pagina_o_fuente": "Ernstia 21(2): 131-137, pp. 134-135 (Saber UCV OA PDF)",
        "impacto_en_portal": "AÑADE estados FA y VA a Asystasia gangetica (id=21, ausentes hoy en flora.json)",
    },
    {
        "obra": "rodriguez_guia_2018",
        "especie": "Halophila stipulacea",
        "estados": "CA",
        "localidad": "Parque Nacional San Esteban, zona interna de la Laguna de Yapascua, 10°28'23\"N 67°53'45\"O (temporada de lluvia 2015)",
        "alt_min": "0", "alt_max": "0",
        "ejemplares": "A. Rodríguez LUC 1370 (Herbario 'Helga Lindorf', Universidad de Carabobo)",
        "estatus_en_obra": "fanerógama marina invasora del Indo-Pacífico (cobertura 40-100%, biomasa 40,62 ± 28,43 g/m²)",
        "pagina_o_fuente": "Acta Bot. Venez. 41(1): 109-121, pp. 111-112 (Saber UCV OA PDF)",
        "impacto_en_portal": "AÑADE estado CA (hoy en portal solo figura DE) y corrige altitud terrestre errónea (1-40 m -> marina 0 m)",
    },
    {
        "obra": "barrios_2026",
        "especie": "Halophila stipulacea",
        "estados": "AR",
        "localidad": "Municipio Costa de Oro, Bahía de Cata, 10°29'42,9\"N 67°44'36,2\"O (arribadas 21-IX-2024; pradera submareal densa 2-12 m prof., colecta manual a 8 m el 22-XII-2024)",
        "alt_min": "0", "alt_max": "0",
        "ejemplares": "Muestras examinadas en Estación Científica Henri Pittier (Ocumare de la Costa); registro fotográfico subacuático",
        "estatus_en_obra": "fanerógama marina invasora (primer registro de forma densa en playa de alta energía en Venezuela, favorecida por aguas servidas)",
        "pagina_o_fuente": "Bol. Inst. Oceanogr. Venezuela, pp. 22-27, p. 23 (Zenodo OA PDF)",
        "impacto_en_portal": "AÑADE estado AR a Halophila stipulacea (id=8413); además cita Bello-Pulido et al. (2024) en Los Roques (DE)",
    },
]

trans_path = OUT / "transcripciones_abiertas_invasoras.csv"
with open(trans_path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(trans_rows[0].keys()))
    w.writeheader()
    w.writerows(trans_rows)

print("=== POLISHED INVASORAS CSVs ===")
print("bibliografia_invasoras.csv:", len(bib_rows), "verified refs")
print("especies_invasoras_curadas.csv:", len(out_cur), "species")
print("  families top 5:", Counter(r["familia"] for r in out_cur).most_common(5))
print("  en_portal_griis_actual:", dict(Counter(r["en_portal_griis_actual"] for r in out_cur)))
print("  portal_bio:", dict(Counter(r["portal_bio"] for r in out_cur)))
print("transcripciones_abiertas_invasoras.csv:", len(trans_rows), "verbatim rows")
