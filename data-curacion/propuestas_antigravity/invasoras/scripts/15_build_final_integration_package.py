import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "invasoras"
PROP = OUT / "propuesta_integracion"
PROP.mkdir(parents=True, exist_ok=True)

flora = json.load(open(ROOT / "docs/data/flora.json", encoding="utf-8"))
sp_by_id = {s[0]: s for s in flora["species"]}
sp_by_powo = {s[19]: s for s in flora["species"]}
fams = flora["meta"]["familias"]
griis_portal = flora["meta"]["griis"]["especies"]

wcvp_aus = json.load(open(OUT / "wcvp_absent_check.json", encoding="utf-8"))
step13 = json.load(open(OUT / "step13_results.json", encoding="utf-8"))
gbif_cand = step13["gbif_absent_candidates"]

# ============================================================================
# 1. UPDATE bibliografia_invasoras.csv (add 5 verified refs -> 31 total)
# ============================================================================
bib_path = OUT / "bibliografia_invasoras.csv"
bib_rows = list(csv.DictReader(open(bib_path, encoding="utf-8")))
bib_by_id = {r["id_fuente"]: r for r in bib_rows}

# Polish Barrios 2026 & Koutika 2019 & Herrera 2016 manual
if "barrios_2026" in bib_by_id:
    bib_by_id["barrios_2026"]["cita_completa"] = (
        "Barrios-Montilla, J. & R. Fernández-Trómpiz. 2026. Primer registro de Halophila stipulacea "
        "(Forsskål) Ascherson 1867 en la bahía de Cata, estado Aragua, Venezuela. "
        "Bol. Inst. Oceanogr. Venezuela 65(2): 22-27. https://doi.org/10.5281/zenodo.21895920"
    )
if "koutika_richardson_2019" in bib_by_id:
    bib_by_id["koutika_richardson_2019"]["acceso_abierto"] = "si (SpringerOpen PDF descargado en pdfs_abiertos/)"
    bib_by_id["koutika_richardson_2019"]["verificacion"] = (
        "Verificado en Crossref (DOI 10.1186/s40663-019-0159-1) + PDF abierto leído (Koutika_Richardson_2019_Acacia_mangium.pdf)."
    )

EXTRA_REFS = [
    {
        "id_fuente": "delascio_nozawa_2010",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Delascio Chitty & Nozawa (2010)",
        "cita_completa": (
            "Delascio Chitty, F. & S. Nozawa. 2010. Poa annua L. y Polypogon elongatus Kunth (Poaceae), "
            "dos nuevas especies exóticas para la flora de la Guayana venezolana. Acta Bot. Venez. 33(2): 357-361."
        ),
        "doi_o_url": "https://saber.ucv.ve/ojs/index.php/rev_abv/article/view/2762",
        "acceso_abierto": "si (Saber UCV PDF descargado en pdfs_abiertos/)",
        "verificacion": "OpenAlex + Saber UCV + PDF abierto leído íntegramente (6 pp., Poa_annua_Polypogon_elongatus_Guayana_2010.pdf).",
        "alcance_venezuela": "Cumbre de Roraima-tepui, Los Arenales, PN Canaima (Bolívar, 2700 m)",
        "especies_clave": "Poa annua (F. Delascio Chitty 20705, VEN), Polypogon elongatus (F. Delascio Chitty 20717, VEN; exótica a la biorregión Guayana)",
        "prioridad_integracion": "1_inmediata",
    },
    {
        "id_fuente": "finol_et_al_2019",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Finol et al. (2019)",
        "cita_completa": (
            "Finol, W., A. Cardozo & M. Ocando. 2019. Desarrollo de Azadirachta indica bajo el dosel de especies leñosas. "
            "Elementos condicionantes. Bol. Centro Invest. Biol. (LUZ) 53(2): 151-160."
        ),
        "doi_o_url": "https://produccioncientificaluz.org/index.php/boletin/article/view/32964",
        "acceso_abierto": "si (LUZ PDF descargado en pdfs_abiertos/)",
        "verificacion": "OpenAlex + LUZ + PDF abierto leído íntegramente (12 pp., Azadirachta_indica_dosel_LUZ_2020.pdf).",
        "alcance_venezuela": "Bosque muy seco tropical, Maracaibo, estado Zulia",
        "especies_clave": "Azadirachta indica (reclutamiento espontáneo bajo 9 especies arbóreas nodrizas como Prosopis juliflora y Cordia dentata)",
        "prioridad_integracion": "1_inmediata",
    },
    {
        "id_fuente": "llambi_et_al_2003",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Llambí et al. (2003)",
        "cita_completa": (
            "Llambí, L. D., M. Fontaine, F. Rada, B. Saugier & L. Sarmiento. 2003. Ecophysiology of dominant plant species "
            "during old-field succession in a high tropical Andean ecosystem. Arct. Antarct. Alp. Res. 35(4): 447-453. "
            "https://doi.org/10.1657/1523-0430(2003)035[0447:EODPSD]2.0.CO;2"
        ),
        "doi_o_url": "https://doi.org/10.1657/1523-0430(2003)035[0447:EODPSD]2.0.CO;2",
        "acceso_abierto": "consultar BioOne / ULA",
        "verificacion": "Verificado en OpenAlex (DOI 10.1657/1523-0430(2003)035[0447:eodpsd]2.0.co;2, vol. 35(4): 447-453, año 2003).",
        "alcance_venezuela": "Páramo de Gavidia, Sierra Nevada de Mérida (estado Mérida)",
        "especies_clave": "Rumex acetosella (dominante pionera exótica en sucesión de páramos andinos)",
        "prioridad_integracion": "1_inmediata",
    },
    {
        "id_fuente": "llambi_et_al_2018",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Llambí et al. (2018)",
        "cita_completa": (
            "Llambí, L. D., N. Hupp, A. Sáez & R. M. Callaway. 2018. Reciprocal interactions between a facilitator, natives, "
            "and exotics in tropical alpine plant communities. Perspect. Plant Ecol. Evol. Syst. 30: 82-88. "
            "https://doi.org/10.1016/j.ppees.2017.05.002"
        ),
        "doi_o_url": "https://doi.org/10.1016/j.ppees.2017.05.002",
        "acceso_abierto": "cerrado (Elsevier)",
        "verificacion": "Verificado en OpenAlex (DOI 10.1016/j.ppees.2017.05.002, vol. 30: 82-88, publicado 2017/2018).",
        "alcance_venezuela": "Altos páramos de Mérida (Andes de Venezuela)",
        "especies_clave": "Rumex acetosella (interacción competitiva de exóticas con flora nativa en alta montaña)",
        "prioridad_integracion": "1_inmediata",
    },
    {
        "id_fuente": "aguas_et_al_2012",
        "tipo": "evaluacion_riesgo",
        "cita_corta": "Aguas et al. (2012)",
        "cita_completa": (
            "Aguas, A. J., A. E. García-Rivas, G. Velásquez, N. Casanova & V. Chang. 2012. Propuesta para el análisis de riesgo "
            "de la especie de planta exótica Morus alba L. (Moraceae) en Venezuela. Bioinvasiones 2(2): 12-22."
        ),
        "doi_o_url": "https://www.researchgate.net/",
        "acceso_abierto": "consultar Bioinvasiones / ResearchGate",
        "verificacion": "Cita bibliográfica confirmada (Bioinvasiones 2(2): 12-22, 2012; metodología I3N para Venezuela).",
        "alcance_venezuela": "Nacional con mayor vulnerabilidad en región andina (análisis de riesgo I3N)",
        "especies_clave": "Morus alba (morera, potencial invasor evaluado con herramienta I3N)",
        "prioridad_integracion": "2_complementaria",
    },
]

for er in EXTRA_REFS:
    if er["id_fuente"] not in bib_by_id:
        bib_rows.append(er)
        bib_by_id[er["id_fuente"]] = er

with open(bib_path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(bib_rows[0].keys()))
    w.writeheader()
    w.writerows(bib_rows)

# ============================================================================
# 2. UPDATE transcripciones_abiertas_invasoras.csv (add Delascio 2010 & Finol 2019 -> 16 rows)
# ============================================================================
trans_path = OUT / "transcripciones_abiertas_invasoras.csv"
trans_rows = list(csv.DictReader(open(trans_path, encoding="utf-8")))
existing_keys = {(r["obra"], r["especie"], r["estados"]) for r in trans_rows}

NEW_TRANS = [
    {
        "obra": "delascio_nozawa_2010",
        "especie": "Poa annua",
        "estados": "BO",
        "localidad": "Municipio Autónomo Gran Sabana, Parque Nacional Canaima, cumbre del Roraima-tepui, sector Los Arenales, 5°10'52,5\"N 60°46'47,7\"O (11-IV-2008)",
        "alt_min": "2700", "alt_max": "2700",
        "ejemplares": "F. Delascio Chitty 20705 (VEN)",
        "estatus_en_obra": "exótica cosmopolita introducida por turismo intensivo en cumbre tepuyana; amenaza potencial a flora nativa",
        "pagina_o_fuente": "Acta Bot. Venez. 33(2): 357-361, p. 359 (Saber UCV OA PDF)",
        "impacto_en_portal": "BO ya presente en flora.json; aporta ejemplar VEN exacto y sustento de invasión en cumbre tepuyana",
    },
    {
        "obra": "delascio_nozawa_2010",
        "especie": "Polypogon elongatus",
        "estados": "BO",
        "localidad": "Municipio Autónomo Gran Sabana, Parque Nacional Canaima, cumbre del Roraima-tepui, sector Los Arenales, 5°10'52,5\"N 60°46'47,7\"O (11-IV-2008)",
        "alt_min": "2700", "alt_max": "2700",
        "ejemplares": "F. Delascio Chitty 20717 (VEN)",
        "estatus_en_obra": "nativa en Andes y Cordillera de la Costa de Venezuela, pero EXÓTICA a la biorregión Guayana (introducida por turismo en Roraima-tepui)",
        "pagina_o_fuente": "Acta Bot. Venez. 33(2): 357-361, pp. 359-360 (Saber UCV OA PDF)",
        "impacto_en_portal": "Mantiene bio=Nativa a escala país (POWO) pero justifica categoría nativa_comportamiento_invasor en biorregión frágil (Pantepui)",
    },
    {
        "obra": "finol_et_al_2019",
        "especie": "Azadirachta indica",
        "estados": "ZU",
        "localidad": "Maracaibo, Bosque Muy Seco Tropical (400-600 mm precipitación anual), alrededores de Facultades de la Universidad del Zulia (mayo-julio 2017)",
        "alt_min": "0", "alt_max": "50",
        "ejemplares": "Muestreo cuantitativo de reclutamiento bajo dosel de 9 especies leñosas nodrizas (Prosopis juliflora, Cordia dentata, Quadrella odoratissima, etc.)",
        "estatus_en_obra": "reclutamiento espontáneo bajo dosel de leñosas nativas; señalada como transformadora de ecosistemas abiertos",
        "pagina_o_fuente": "Bol. Centro Invest. Biol. (LUZ) 53(2): 151-160, pp. 151-153 (LUZ OA PDF)",
        "impacto_en_portal": "Sustenta cambio de bio Cultivada -> Introducida para Azadirachta indica (id=11003, ya presente en 8 estados en flora.json)",
    },
]
for nt in NEW_TRANS:
    k = (nt["obra"], nt["especie"], nt["estados"])
    if k not in existing_keys:
        trans_rows.append(nt)

with open(trans_path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(trans_rows[0].keys()))
    w.writeheader()
    w.writerows(trans_rows)

# ============================================================================
# 3. ENRICH griis_26_ausentes_evaluacion.csv WITH WCVP + GBIF DETAIL
# ============================================================================
aus_path = OUT / "griis_26_ausentes_evaluacion.csv"
aus_rows = list(csv.DictReader(open(aus_path, encoding="utf-8")))
for r in aus_rows:
    n = r["griis_nombre_cientifico"].replace(" × ", " ×").strip()
    parts = n.split()
    bino = f"{parts[0]} {parts[1]}" if len(parts) >= 2 else n
    w = wcvp_aus.get(bino)
    if w:
        r["wcvp_nombre_aceptado"] = w["accepted_name"]
        r["wcvp_powo_id"] = w["powo_id"]
        r["wcvp_estatus"] = w["input_status"]
        r["wcvp_ven"] = "i" if (w["wcvp_ven"] and w["wcvp_ven"]["introduced"] == "1") else ("n" if w["wcvp_ven"] else "ausente")
        r["en_portal_via_wcvp"] = f"SI (id={w['in_flora_by_powo'][0]}, {w['in_flora_by_powo'][1]})" if w["in_flora_by_powo"] else "no"
        if w["in_flora_by_powo"]:
            r["dictamen"] = "ya_en_portal_bajo_sinonimo_wcvp"
        elif bino == "Albizia procera":
            r["dictamen"] = "evidencia_debil_ejemplar_sin_localidad_revisar_imagen (Linden s.n., S.L., MeiseBG)"
        elif bino == "Solanum nigrum":
            r["dictamen"] = "12_ejemplares_IVIC_revisar_posible_confusion_con_S_americanum"
        elif bino == "Vachellia nilotica":
            r["dictamen"] = "2_ejemplares_IVIC_recientes_Los_Testigos_2014_candidata_inclusion"
        elif bino == "Psidium cattleianum":
            r["dictamen"] = "2_ejemplares_US_historicos_Caracas_1913_1921_probable_cultivada"
        elif bino in ("Typha latifolia", "Typha angustifolia"):
            r["dictamen"] = "ejemplares_herbario_revisar_posible_confusion_con_T_domingensis"
        elif bino == "Amaranthus retroflexus":
            r["dictamen"] = "en_WCVP_VEN_introducida_pero_sin_herbario_GBIF_VE"

with open(aus_path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(aus_rows[0].keys()))
    w.writeheader()
    w.writerows(aus_rows)

# ============================================================================
# 4. POLISH especies_invasoras_curadas.csv (populate WCVP powo_ids for absent 4 + update citations)
# ============================================================================
cur_path = OUT / "especies_invasoras_curadas.csv"
cur_rows = list(csv.DictReader(open(cur_path, encoding="utf-8")))

ABSENT_WCVP_FIX = {
    "Kalanchoe × houghtonii": ("60441904-2", "i", "AÑADIR_AL_PORTAL: aceptada en WCVP/POWO como introducida en VEN + NY-02859233 (1980) + 86 obs. GBIF VE + Herrando-Moraira et al. (2020, coautora I. Herrera)."),
    "Acacia mangium": ("470839-1", "ausente", "AÑADIR_AL_PORTAL: 7 ejemplares preservados en IVIC (MO, AN, BO, 2014-2022, p. ej. IVIC 62025, 31824, 46896) + Rojas-Sandoval et al. (2022) + Koutika & Richardson (2019)."),
    "Albizia procera": ("473360-1", "ausente", "NO_AÑADIR_SIN_VERIFICAR: único ejemplar GBIF VE (MeiseBG BR0000029371617, Linden s.n.) dice 'S.L.' sin localidad venezolana."),
    "Salsola kali": ("303401-2", "ausente", "NO_AÑADIR: 0 registros en GBIF VE y ausente en WCVP VEN pese a figurar Invasive en GRIIS."),
}

for r in cur_rows:
    sp = r["especie_aceptada"]
    if sp in ABSENT_WCVP_FIX:
        pid_w, wv, nov = ABSENT_WCVP_FIX[sp]
        r["powo_id"] = pid_w
        r["wcvp_ven"] = wv
        r["novedades_de_pdfs_oa"] = nov
    elif sp == "Rumex acetosella":
        r["fuentes_verificadas"] = "Llambí et al. (2003) Arct. Antarct. Alp. Res. 35(4): 447-453; Llambí et al. (2018) Perspect. Plant Ecol. Evol. Syst. 30: 82-88; GRIIS Alien"
    elif sp == "Azadirachta indica":
        r["fuentes_verificadas"] = "Finol et al. (2019) Bol. Centro Invest. Biol. LUZ 53(2): 151-160; Ojasti (2001); GRIIS Alien"
        r["novedades_de_pdfs_oa"] = "Cambiar bio Cultivada -> Introducida: Finol et al. (2019, OA PDF) documentan reclutamiento espontáneo bajo 9 árboles nodriza en Maracaibo (ZU); ya presente en 8 estados en flora.json."
    elif sp == "Poa annua":
        r["fuentes_verificadas"] = "Delascio Chitty & Nozawa (2010) Acta Bot. Venez. 33(2): 357-361; Safont et al. (2014); Rull et al. (2016); GRIIS Alien"
        r["novedades_de_pdfs_oa"] = "Ejemplar VEN exacto en cumbre de Roraima-tepui (2700 m): F. Delascio Chitty 20705 (VEN), Delascio Chitty & Nozawa (2010, p. 359)."
    elif sp == "Polypogon elongatus":
        r["fuentes_verificadas"] = "Delascio Chitty & Nozawa (2010) Acta Bot. Venez. 33(2): 357-361; Safont et al. (2014); Rull et al. (2016)"
        r["novedades_de_pdfs_oa"] = "Nativa en Andes/Cordillera de la Costa, pero exótica a la Guayana venezolana (Roraima-tepui 2700 m, F. Delascio Chitty 20717, VEN, p. 360). NO cambiar bio=Nativa."
    elif sp == "Morus alba":
        r["fuentes_verificadas"] = "Aguas et al. (2012) Bioinvasiones 2(2): 12-22 (análisis de riesgo I3N)"

with open(cur_path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(cur_rows[0].keys()))
    w.writeheader()
    w.writerows(cur_rows)

# ============================================================================
# 5. GENERATE CLAUDE-CODE-READY INTEGRATION ARTIFACTS IN propuesta_integracion/
# ============================================================================

# 5a. Controlled mapping from each curated species to normalized ecosistemas + fuentes_ids
CURATED_SCHEMA_MAP = {
    "Albizia lebbeck": ("invasora_documentada", "bosque_seco|area_perturbada", "griis_venezuela_2022|ojasti_2001", "Árbol exótico naturalizado e invasor en bosques secos y áreas perturbadas de tierras bajas."),
    "Albizia procera": ("invasora_en_griis", "sabanas|bosque_seco|area_perturbada", "griis_venezuela_2022", "Marcada invasora en GRIIS; no incluir en flora.json hasta verificar ejemplar Linden s.n. (S.L., MeiseBG)."),
    "Calotropis procera": ("invasora_documentada", "matorral_xerofilo|area_perturbada", "griis_venezuela_2022|ojasti_2001", "Arbusto africano invasor en zonas áridas, playas y potreros secos del norte de Venezuela."),
    "Cenchrus clandestinus": ("invasora_documentada", "paramo|bosque_nublado|agroecosistema", "griis_venezuela_2022|ojasti_2001", "Pasto africano (kikuyo) agresivo en páramos, bosques montanos y pastizales de altura."),
    "Cyperus rotundus": ("invasora_documentada", "agroecosistema|humedal|area_perturbada", "griis_venezuela_2022|ojasti_2001", "Maleza pantropical invasora en cultivos, suelos húmedos y áreas intervenidas."),
    "Murdannia nudiflora": ("invasora_documentada", "agroecosistema|humedal|area_perturbada", "griis_venezuela_2022", "Hierba asiática invasora en cultivos húmedos y bordes de caminos."),
    "Persicaria capitata": ("invasora_documentada", "bosque_nublado|area_perturbada", "meier_2006|griis_venezuela_2022", "Invasora agresiva en deslaves de 1999 y bosques nublados del PN El Ávila (850-2120 m) y Colonia Tovar (Meier 2006)."),
    "Persicaria nepalensis": ("invasora_documentada", "bosque_nublado|agroecosistema", "meier_2006|griis_venezuela_2022", "Invasora en cultivos de altura, bordes de caminos y bosques montanos de AR, DF, VA y TA hasta 2900 m (Meier 2006)."),
    "Pinus halepensis": ("invasora_en_griis", "bosque_nublado|area_perturbada", "griis_venezuela_2022", "Marcada invasora en GRIIS Venezuela; verificar grado de naturalización en campo."),
    "Pontederia crassipes": ("nativa_comportamiento_invasor", "humedal", "griis_venezuela_2022", "Nativa según POWO/WCVP (NO cambiar bio); marcada invasora en GRIIS por proliferación masiva en embalses y cuerpos de agua eutrofizados."),
    "Psidium guajava": ("invasora_en_griis", "sabanas|area_perturbada", "griis_venezuela_2022", "Marcada invasora en GRIIS Venezuela; ampliamente naturalizada en potreros y vegetación secundaria."),
    "Rottboellia cochinchinensis": ("invasora_documentada", "agroecosistema|sabanas|area_perturbada", "griis_venezuela_2022|ojasti_2001", "Gramínea paleotropical invasora muy agresiva en cultivos anuales y sabanas intervenidas."),
    "Rumex obtusifolius": ("invasora_documentada", "paramo|bosque_nublado|agroecosistema", "griis_venezuela_2022", "Maleza europea invasora en pastizales y bosques montanos andinos."),
    "Salsola kali": ("invasora_en_griis", "matorral_xerofilo", "griis_venezuela_2022", "Marcada invasora en GRIIS pero sin respaldo en WCVP VEN ni GBIF VE; no incluir en flora.json."),
    "Kalanchoe daigremontiana": ("invasora_documentada", "matorral_xerofilo", "herrera_nassar_2009|herrera_et_al_2012|herrera_et_al_2016|herrera_et_al_2018|herrando_moraira_2020", "Citada como invasora en PN Cerro Saroche (LA); Herrando-Moraira et al. (2020, coautora I. Herrera) corrigen que la invasora corresponde al híbrido Kalanchoe × houghtonii."),
    "Kalanchoe × houghtonii": ("invasora_documentada", "matorral_xerofilo|area_perturbada", "herrando_moraira_2020|herrera_nassar_2009|herrera_et_al_2016|herrera_et_al_2018", "Híbrido invasor en Venezuela desde 1979-1984 con impacto demostrado sobre reclutamiento de cactáceas nativas y ciclos de C/N en PN Cerro Saroche (LA); aceptado en WCVP VEN."),
    "Stapelia gigantea": ("invasora_documentada", "matorral_xerofilo", "herrera_nassar_2009|herrera_et_al_2016|griis_venezuela_2022", "Suculenta africana invasora con impacto demostrado sobre el reclutamiento de plántulas nativas en el PN Cerro Saroche (LA)."),
    "Halophila stipulacea": ("invasora_documentada", "pradera_marina", "vera_et_al_2014|rodriguez_guia_2018|bello_pulido_2024|barrios_2026", "Fanerógama marina invasora del Indo-Pacífico en expansión por costas e islas venezolanas (VA, CA, DE Los Roques, AR Bahía de Cata); compite con Thalassia testudinum."),
    "Melinis minutiflora": ("invasora_documentada", "sabanas|bosque_nublado", "baruch_et_al_1985|baruch_1996|barger_et_al_2003|baruch_jackson_2005|lopes_et_al_2023", "Pasto africano invasor en sabanas y laderas montanas; incrementa intensidad y frecuencia de incendios y desplaza gramíneas nativas."),
    "Hyparrhenia rufa": ("invasora_documentada", "sabanas", "baruch_et_al_1985|baruch_1996|baruch_jackson_2005|lopes_et_al_2023", "Pasto africano (yaraguá) dominante e invasor en sabanas estacionales de los Llanos; desplaza a Trachypogon."),
    "Megathyrsus maximus": ("invasora_documentada", "sabanas|bosque_seco|area_perturbada", "baruch_1996|lopes_et_al_2023|ojasti_2001", "Pasto africano (guinea) invasor en sabanas, bordes de bosques secos y áreas perturbadas a escala nacional."),
    "Urochloa eminii": ("invasora_documentada", "sabanas", "baruch_1996|rojas_sandoval_2022|lopes_et_al_2023", "Pasto africano forrajero naturalizado e invasor de alto riesgo en sabanas de la Orinoquía."),
    "Urochloa mutica": ("invasora_documentada", "humedal|sabanas", "ojasti_2001|griis_venezuela_2022", "Pasto africano invasor en humedales, esteros y riberas inundables (en GRIIS como Brachiaria mutica)."),
    "Poa annua": ("invasora_documentada", "cumbre_tepuyana|paramo", "delascio_nozawa_2010|safont_et_al_2014|rull_et_al_2016", "Gramínea exótica cosmopolita introducida por turismo hasta la cumbre de Roraima-tepui (2700 m, Delascio Chitty 20705 VEN) y común en páramos."),
    "Polypogon elongatus": ("nativa_comportamiento_invasor", "cumbre_tepuyana", "delascio_nozawa_2010|safont_et_al_2014|rull_et_al_2016", "Nativa en Andes y Cordillera de la Costa de Venezuela (NO cambiar bio), pero exótica a la biorregión Guayana e introducida por turismo en la cumbre de Roraima-tepui (Delascio Chitty 20717 VEN)."),
    "Rumex acetosella": ("invasora_documentada", "paramo|agroecosistema", "llambi_et_al_2003|llambi_et_al_2018", "Hierba europea invasora dominante en barbechos y en expansión hacia el superpáramo andino venezolano."),
    "Azadirachta indica": ("invasora_potencial_o_local", "bosque_seco|matorral_xerofilo|area_perturbada", "finol_et_al_2019|ojasti_2001|griis_venezuela_2022", "Árbol asiático (neem) con reclutamiento espontáneo demostrado bajo árboles nodriza en bosque muy seco de Zulia (Finol et al. 2019) y áreas semiáridas."),
    "Acacia mangium": ("invasora_potencial_o_local", "sabanas|humedal", "koutika_richardson_2019|rojas_sandoval_2022", "Árbol australiano invasor en sabanas ácidas y morichales de la Orinoquía; respaldado en Venezuela por 7 ejemplares IVIC (AN, BO, MO, 2014-2022)."),
    "Leucaena leucocephala": ("invasora_documentada", "bosque_seco|matorral_xerofilo|area_perturbada", "ojasti_2001|herrera_et_al_2016_manual|griis_venezuela_2022", "Leguminosa arbórea de alto impacto global naturalizada e invasora en bosques secos y bordes viales."),
    "Syzygium jambos": ("invasora_documentada", "bosque_humedo|bosque_nublado", "ojasti_2001|herrera_et_al_2016_manual", "Árbol asiático invasor en bosques húmedos premontanos, cafetales y quebradas de la Cordillera de la Costa y Andes."),
    "Spathodea campanulata": ("invasora_potencial_o_local", "bosque_humedo|area_perturbada", "ojasti_2001|herrera_et_al_2016_manual|griis_venezuela_2022", "Árbol africano escapado e invasor local en bosques secundarios húmedos y áreas periurbanas."),
    "Hedychium coronarium": ("invasora_documentada", "humedal|bosque_nublado", "ojasti_2001|herrera_et_al_2016_manual", "Hierba rizomatosa asiática invasora en riberas de quebradas y bosques nublados húmedos."),
    "Dracaena trifasciata": ("invasora_potencial_o_local", "matorral_xerofilo|bosque_seco|area_perturbada", "ojasti_2001", "Suculenta africana clonal naturalizada en matorrales xerófilos y bosques secos periurbanos (antes Sansevieria trifasciata)."),
    "Ricinus communis": ("invasora_documentada", "area_perturbada|humedal", "ojasti_2001|griis_venezuela_2022", "Arbusto africano naturalizado e invasor en riberas perturbadas y terrenos baldíos a escala nacional."),
    "Morus alba": ("evaluada_alto_riesgo_i3n", "bosque_nublado|agroecosistema", "aguas_et_al_2012", "Evaluada con alto potencial de invasión en Venezuela mediante protocolo I3N, con máxima vulnerabilidad en los Andes."),
    "Crotalaria lanceolata": ("invasora_documentada", "sabanas|area_perturbada", "bello_pulido_2022", "Leguminosa africana invasora documentada en vegetación secundaria de los linderos del PN Mochima, Sucre (IRBR, 2020) y Táchira (MO, 1976)."),
    "Asystasia gangetica": ("invasora_documentada", "agroecosistema|bosque_humedo|area_perturbada", "torres_lujan_2011|griis_venezuela_2022", "Hierba paleotropical invasora en Venezuela; Luján et al. (2011) reportan por primera vez la subsp. micrantha (más agresiva) en Mérida (MERC) y documentan 13 estados en VEN."),
    "Tithonia diversifolia": ("invasora_potencial_o_local", "sabanas|area_perturbada", "rojas_sandoval_2022", "Arbusto invasor en bordes de caminos, riberas y sabanas perturbadas; alto riesgo en la cuenca del Orinoco."),
    "Cenchrus purpureus": ("invasora_documentada", "humedal|sabanas|area_perturbada", "rojas_sandoval_2022|griis_venezuela_2022", "Pasto africano (elefante) naturalizado e invasor en riberas y sabanas perturbadas de la Orinoquía."),
    "Urochloa brizantha": ("invasora_potencial_o_local", "sabanas", "rojas_sandoval_2022|lopes_et_al_2023", "Pasto africano forrajero con alto riesgo de expansión invasora en sabanas neotropicales y Orinoquía."),
    "Cynodon dactylon": ("invasora_documentada", "sabanas|agroecosistema|area_perturbada", "rojas_sandoval_2022|griis_venezuela_2022", "Gramínea exótica invasora en sabanas perturbadas, cultivos y áreas urbanas."),
    "Bambusa vulgaris": ("invasora_potencial_o_local", "humedal|bosque_humedo", "rojas_sandoval_2022|griis_venezuela_2022", "Bambú asiático clonal naturalizado en riberas y bosques húmedos secundarios."),
    "Pinus caribaea": ("invasora_potencial_o_local", "sabanas", "rojas_sandoval_2022|ojasti_2001|griis_venezuela_2022", "Conífera plantada extensivamente en sabanas orientales (Uverito: AN, MO, BO) con riesgo de escape e invasión en sabanas arenosas."),
    "Elaeis guineensis": ("invasora_potencial_o_local", "humedal|bosque_humedo", "rojas_sandoval_2022|griis_venezuela_2022", "Palma africana citada como naturalizada/invasora potencial en humedales, morichales y riberas perturbadas de la Orinoquía."),
    "Ischaemum rugosum": ("invasora_documentada", "humedal|agroecosistema", "rojas_sandoval_2022|griis_venezuela_2022", "Gramínea paleotropical invasora en arrozales y humedales alterados de los Llanos."),
    "Momordica charantia": ("invasora_potencial_o_local", "bosque_humedo|area_perturbada", "rojas_sandoval_2022|griis_venezuela_2022", "Trepadora paleotropical ampliamente naturalizada en bosques secundarios y áreas perturbadas."),
    "Trifolium repens": ("invasora_potencial_o_local", "paramo|agroecosistema", "rojas_sandoval_2022", "Leguminosa europea naturalizada en pastizales de altura y páramos intervenidos."),
}

# Build invasoras_venezuela_borrador.csv (exclude the 2 unverified absent species Albizia procera & Salsola kali from active portal draft? Better: include a column estado_en_catalogo so Claude Code sees all 47 clearly!)
borrador_rows = []
used_fuentes = set()
for r in cur_rows:
    sp = r["especie_aceptada"]
    cat, ecos, fids, nota = CURATED_SCHEMA_MAP[sp]
    for fid in fids.split("|"):
        assert fid in bib_by_id, f"Missing fuente id {fid}"
        used_fuentes.add(fid)
    pid = r["portal_id"]
    if pid:
        estado_cat = "en_flora_json"
    elif sp in ("Kalanchoe × houghtonii", "Acacia mangium"):
        estado_cat = "proponer_inclusion_flora_json"
    else:
        estado_cat = "excluir_sin_respaldo_verificado_ve"
    borrador_rows.append({
        "powo_id": r["powo_id"],
        "especie_aceptada": sp,
        "portal_id": pid,
        "estado_en_catalogo": estado_cat,
        "categoria": cat,
        "ecosistemas": ecos,
        "fuentes_ids": fids,
        "conflicto_nativa": "si" if r["portal_bio"] == "Nativa" else "no",
        "nota_ve": nota,
    })

borrador_path = PROP / "invasoras_venezuela_borrador.csv"
with open(borrador_path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(borrador_rows[0].keys()))
    w.writeheader()
    w.writerows(borrador_rows)

# 5b. Build fuentes_invasoras_config.json (ready to merge into docs/explorador/js/config.js & fuentes.js)
fuentes_cfg = {}
for fid in sorted(used_fuentes):
    b = bib_by_id[fid]
    fuentes_cfg[fid] = {
        "nombre": b["cita_corta"],
        "corta": b["cita_corta"],
        "completa": b["cita_completa"],
        "url": b["doi_o_url"],
        "acceso_abierto": b["acceso_abierto"],
        "verificacion": b["verificacion"],
    }
(PROP / "fuentes_invasoras_config.json").write_text(
    json.dumps(fuentes_cfg, ensure_ascii=False, indent=2), encoding="utf-8"
)

# 5c. Build propuestas_curacion_flora.csv (11 surgical, verified proposals for flora.json)
prop_cur = [
    {
        "accion": "AÑADIR_ESPECIE",
        "especie": "Kalanchoe × houghtonii",
        "portal_id": "",
        "powo_id": "60441904-2",
        "campo": "especie_nueva",
        "valor_actual": "AUSENTE",
        "valor_propuesto": "Introducida (bio=2); estados=LA, FA, MI",
        "prueba_primaria": "WCVP VEN=introduced (powo 60441904-2); NY-02859233 (1980, https://www.gbif.org/occurrence/6191574815) + 86 obs. GBIF VE; Herrando-Moraira et al. (2020, Sci. Rep. 10: 3143, OA HTML en pdfs_abiertos/, coautora I. Herrera).",
        "prioridad": "alta",
    },
    {
        "accion": "AÑADIR_ESPECIE",
        "especie": "Acacia mangium",
        "portal_id": "",
        "powo_id": "470839-1",
        "campo": "especie_nueva",
        "valor_actual": "AUSENTE",
        "valor_propuesto": "Introducida (bio=2); estados=AN, BO, MO",
        "prueba_primaria": "7 ejemplares preservados en IVIC: IVIC 62025 (MO, Maturín, 2022, https://www.gbif.org/occurrence/4905627251), IVIC 31824 (AN, 2014, https://www.gbif.org/occurrence/4905668828), IVIC 46896 (BO, 2014, https://www.gbif.org/occurrence/4905648437); Rojas-Sandoval et al. (2022); Koutika & Richardson (2019).",
        "prioridad": "alta",
    },
    {
        "accion": "MODIFICAR_ESTADOS_Y_ALTITUD",
        "especie": "Halophila stipulacea",
        "portal_id": "8413",
        "powo_id": "431764-1",
        "campo": "estados; alt_min; alt_max",
        "valor_actual": "states=['DE']; alt=1-40 m",
        "valor_propuesto": "añadir VA, CA, AR (total: AR, CA, DE, VA); corregir alt=0-0 m (fanerógama marina submareal 1.5-12 m prof.)",
        "prueba_primaria": "VA: Vera et al. (2014, Caribb. J. Sci. 48(1): 66-70); CA: A. Rodríguez LUC 1370 (Rodríguez-Guia et al. 2018, Acta Bot. Venez. 41(1): 109-121, p. 112, PDF en pdfs_abiertos/); DE: Bello-Pulido et al. (2024, Mem. FLASA 82(192): 71-80); AR: Bahía de Cata (Barrios-Montilla & Fernández-Trómpiz 2026, Bol. Inst. Oceanogr. Ven. 65(2): 22-27, p. 23, PDF en pdfs_abiertos/).",
        "prioridad": "alta",
    },
    {
        "accion": "MODIFICAR_ESTADOS_Y_ALTITUD",
        "especie": "Crotalaria lanceolata",
        "portal_id": "7007",
        "powo_id": "322602-2",
        "campo": "estados; alt_min; alt_max",
        "valor_actual": "states=['TA']; alt=1000-1000 m",
        "valor_propuesto": "añadir SU (total: SU, TA); precisar TA alt=950-1050 m",
        "prueba_primaria": "SU: Barbacoas y Nurucual, PN Mochima (IRBR, 2020) y TA: T. Croat 38435 (MO, 950-1050 m, 1976) en Bello-Pulido et al. (2022, Mem. Fund. La Salle Ci. Nat. 80(189): 5-9, pp. 6-7, PDF en pdfs_abiertos/).",
        "prioridad": "alta",
    },
    {
        "accion": "MODIFICAR_ESTADOS",
        "especie": "Asystasia gangetica",
        "portal_id": "21",
        "powo_id": "45742-1",
        "campo": "estados",
        "valor_actual": "17 estados (sin FA ni VA)",
        "valor_propuesto": "añadir FA y VA (+ nota de primer registro nacional subsp. micrantha en ME)",
        "prueba_primaria": "FA: W. Meier & G. Forbes 12815 (VEN, 500-600 m); VA: R. Veracierto 18 (VEN, 20 m); ME subsp. micrantha: M. Luján 396 (MERC, 200 m) en Luján et al. (2011, Ernstia 21(2): 131-137, pp. 134-135, PDF en pdfs_abiertos/).",
        "prioridad": "alta",
    },
    {
        "accion": "MODIFICAR_BIO_ESTADOS_Y_ALTITUD",
        "especie": "Persicaria capitata",
        "portal_id": "15647",
        "powo_id": "60433515-2",
        "campo": "bio; estados; alt_min",
        "valor_actual": "bio=Cultivada (3); states=['AR', 'DF']; alt=1570-2777 m",
        "valor_propuesto": "bio=Introducida (2); añadir VA y MI (total: AR, DF, MI, VA); bajar alt_min a 850 m",
        "prueba_primaria": "W. Meier 6414 (VEN), W. Meier & G. Forbes 9520, 9546, 9577 (VEN, US, MY, K, MO) en Meier (2006, Acta Bot. Venez. 29(1): 1-16, HTML en pdfs_abiertos/); invasora dominante en deslaves 1999 del PN El Ávila.",
        "prioridad": "alta",
    },
    {
        "accion": "MODIFICAR_ESTADOS_Y_ALTITUD",
        "especie": "Persicaria nepalensis",
        "portal_id": "15652",
        "powo_id": "60433514-2",
        "campo": "estados; alt_max",
        "valor_actual": "states=['AR', 'BA', 'DF', 'LA', 'TA']; alt=1000-2700 m",
        "valor_propuesto": "añadir VA; subir alt_max a 2900 m",
        "prueba_primaria": "VA: San Isidro de Galipán-Macuto (W. Meier 9284, 9475 VEN); TA: 44 km NO de Pregonero, 2700-2900 m (V. M. Badillo et al. 7873 MY) en Meier (2006, Acta Bot. Venez. 29(1): 1-16, HTML en pdfs_abiertos/).",
        "prioridad": "media",
    },
    {
        "accion": "MODIFICAR_BIO",
        "especie": "Stapelia gigantea",
        "portal_id": "1039",
        "powo_id": "101594-1",
        "campo": "bio",
        "valor_actual": "bio=Cultivada (3)",
        "valor_propuesto": "bio=Introducida (2)",
        "prueba_primaria": "Invasora demostrada en matorrales xerófilos del PN Cerro Saroche (LA) con impacto sobre plántulas nativas: Herrera & Nassar (2009, DOI 10.1016/j.jaridenv.2009.05.004) y Herrera et al. (2016a, DOI 10.1016/j.jaridenv.2016.04.007).",
        "prioridad": "alta",
    },
    {
        "accion": "MODIFICAR_BIO",
        "especie": "Azadirachta indica",
        "portal_id": "11003",
        "powo_id": "1213180-2",
        "campo": "bio",
        "valor_actual": "bio=Cultivada (3); states=['AN','AR','CA','DF','FA','PO','SU','ZU']",
        "valor_propuesto": "bio=Introducida (2)",
        "prueba_primaria": "Reclutamiento espontáneo demostrado bajo dosel de 9 especies leñosas nodrizas en bosque muy seco tropical de Maracaibo (ZU): Finol et al. (2019, Bol. Centro Invest. Biol. LUZ 53(2): 151-160, PDF en pdfs_abiertos/).",
        "prioridad": "media",
    },
    {
        "accion": "REVISAR_BIO_Y_NOTA",
        "especie": "Kalanchoe daigremontiana",
        "portal_id": "5061",
        "powo_id": "274315-1",
        "campo": "bio; nota",
        "valor_actual": "bio=Cultivada (3)",
        "valor_propuesto": "Mantener o revisar a Introducida con nota cruzada hacia Kalanchoe × houghtonii",
        "prueba_primaria": "Herrando-Moraira et al. (2020, Sci. Rep. 10: 3143) corrigen que las poblaciones invasoras del PN Cerro Saroche corresponden a K. × houghtonii.",
        "prioridad": "media",
    },
    {
        "accion": "EVALUAR_INCLUSION_SECUNDARIA",
        "especie": "Vachellia nilotica",
        "portal_id": "",
        "powo_id": "77089275-1",
        "campo": "especie_nueva",
        "valor_actual": "AUSENTE",
        "valor_propuesto": "Introducida (bio=2); estados=DE (Archipiélago Los Testigos)",
        "prueba_primaria": "En GRIIS Venezuela (Alien) + 2 ejemplares recientes en IVIC: Ángel Fernández et al. 35181 y 35182 (2014, Isla Testigo Grande, IVIC 32796/32797, https://www.gbif.org/occurrence/4905647195).",
        "prioridad": "baja",
    },
]

prop_cur_path = PROP / "propuestas_curacion_flora.csv"
with open(prop_cur_path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(prop_cur[0].keys()))
    w.writeheader()
    w.writerows(prop_cur)

print("=== STEP 15 COMPLETE ===")
print("bibliografia_invasoras.csv:", len(bib_rows), "refs")
print("transcripciones_abiertas_invasoras.csv:", len(trans_rows), "rows")
print("especies_invasoras_curadas.csv:", len(cur_rows), "species")
print("propuesta_integracion/invasoras_venezuela_borrador.csv:", len(borrador_rows), "rows", dict(Counter(r["estado_en_catalogo"] for r in borrador_rows)))
print("  categorias:", dict(Counter(r["categoria"] for r in borrador_rows)))
print("propuesta_integracion/fuentes_invasoras_config.json:", len(fuentes_cfg), "cited refs")
print("propuesta_integracion/propuestas_curacion_flora.csv:", len(prop_cur), "surgical proposals")
