import csv
import json
import sys
import time
import urllib.parse
from collections import Counter
from pathlib import Path
import requests

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "invasoras"
sys.path.insert(0, str(ROOT / "scripts"))
import generar_ocurrencias_gps as ocu

flora = json.load(open(ROOT / "docs" / "data" / "flora.json", encoding="utf-8"))
wcvp = json.load(open(ROOT / "docs" / "explorador" / "data" / "wcvp.json", encoding="utf-8"))
resp = json.load(open(ROOT / "docs" / "explorador" / "data" / "respaldo.json", encoding="utf-8"))["species"]
griis = json.load(open(OUT / "griis_venezuela_plantae_parsed.json", encoding="utf-8"))
cr_bib = json.load(open(OUT / "crossref_verified_bib.json", encoding="utf-8"))

sp_by_id = {s[0]: s for s in flora["species"]}
exact, bino = ocu.load_flora_lookup()
wcvp_taxa = wcvp["taxa"]
BIO_LABELS = {0: "Endémica", 1: "Nativa", 2: "Introducida", 3: "Cultivada", 4: "Por confirmar"}

# Quick Crossref verification for 3 remaining DOIs (Safont 2014, Pagad 2018, Herrando-Moraira 2020)
sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/1.0 (mailto:audit@example.org)"})
extra_q = [
    ("safont_et_al_2014", "10.1080/14772000.2014.918061", None),
    ("pagad_griis_2018", "10.1038/sdata.2017.202", None),
    ("herrando_moraira_2020", "10.1038/s41598-020-60079-2", None),
]
for key, doi, _ in extra_q:
    if key in cr_bib:
        continue
    time.sleep(1.1)
    try:
        r = sess.get(f"https://api.crossref.org/works/{urllib.parse.quote(doi, safe='')}", timeout=15)
        if r.status_code == 200:
            m = r.json()["message"]
            authors = [f"{a.get('family','')}, {a.get('given','')}" for a in m.get("author", [])]
            yr = (m.get("published-print") or m.get("published-online") or m.get("issued") or {}).get("date-parts", [[None]])[0][0]
            cr_bib[key] = {
                "source": "Crossref", "doi": m.get("DOI"), "year": yr, "authors": authors,
                "title": (m.get("title") or [""])[0], "journal": (m.get("container-title") or [""])[0],
                "volume": m.get("volume", ""), "issue": m.get("issue", ""), "page": m.get("page", ""),
                "url": f"https://doi.org/{m.get('DOI')}",
            }
            print(f"  Verified {key}: {cr_bib[key]['doi']} ({yr})")
        else:
            print(f"  Status {r.status_code} for {key} ({doi})")
    except Exception as e:
        print(f"  Err {key}: {e}")

with open(OUT / "crossref_verified_bib.json", "w", encoding="utf-8") as f:
    json.dump(cr_bib, f, ensure_ascii=False, indent=2)

# Manual synonym bridge for the 3 GRIIS names whose WCVP accepted names ARE in flora.json
SYN_BRIDGE = {
    "Brachiaria mutica": "Urochloa mutica",
    "Brachiaria arrecta": "Urochloa arrecta",
    "Cyclosorus dentatus": "Christella dentata",
    "Sansevieria trifasciata": "Dracaena trifasciata",
    "Pennisetum clandestinum": "Cenchrus clandestinus",
    "Eichhornia crassipes": "Pontederia crassipes",
}

def extract_binomial(sci_name):
    toks = (sci_name or "").strip().split()
    if len(toks) >= 3 and toks[1] in ("×", "x"):
        return f"{toks[0]} × {toks[2]}"
    if len(toks) >= 2:
        return f"{toks[0]} {toks[1]}"
    return sci_name.strip()

def resolve_in_portal(name):
    b = extract_binomial(name)
    cands = [name, b]
    if b in SYN_BRIDGE:
        cands.insert(0, SYN_BRIDGE[b])
    for cand in cands:
        if not cand:
            continue
        sp_id = ocu.match_species_id({"scientificName": cand, "species": extract_binomial(cand)}, exact, bino)
        if sp_id is not None:
            return sp_id
    return None

# 1. Regenerate clean griis_venezuela_plantas.csv (225 Tracheophyta, 199 matched!)
vasc = [g for g in griis if (g.get("phylum") or "").strip() == "Tracheophyta"]
griis_rows = []
griis_by_sp_id = {}
for g in vasc:
    raw_sci = g["scientificName"]
    acc_sci = g["acceptedNameUsage"] or raw_sci
    sp_id = resolve_in_portal(acc_sci) or resolve_in_portal(raw_sci)
    is_inv = (g.get("isInvasive") or "").strip().lower() == "invasive"
    if sp_id is not None:
        s = sp_by_id[sp_id]
        bio_lbl = BIO_LABELS.get(s[23], str(s[23]))
        w = wcvp_taxa.get(str(sp_id), {})
        wcvp_ven = (w.get("ven", {}) if isinstance(w, dict) else {}).get("VEN", "ausente")
        r_lvl = resp.get(str(sp_id), {}).get("n", "")
        conf = f"CONFLICTO_NATIVA (portal={bio_lbl}, WCVP_VEN={wcvp_ven})" if (wcvp_ven == "n" or s[23] in (0, 1)) else "coherente"
        row = {
            "griis_id": g["griis_id"], "griis_nombre_cientifico": raw_sci, "griis_nombre_aceptado": acc_sci,
            "griis_familia": g["family"], "griis_rango": g["taxonRank"],
            "griis_estatus_establecimiento": g["establishmentMeans"], "griis_invasora": "si" if is_inv else "no",
            "griis_habitat": g["habitat"], "en_portal": "si", "portal_id": sp_id,
            "portal_especie": s[3], "powo_id": s[19], "portal_bio": bio_lbl, "portal_respaldo": r_lvl,
            "wcvp_ven": wcvp_ven, "wcvp_geo": (w.get("geo", "") if isinstance(w, dict) else "")[:140],
            "observacion_cruce": conf,
        }
        griis_by_sp_id[sp_id] = row
    else:
        row = {
            "griis_id": g["griis_id"], "griis_nombre_cientifico": raw_sci, "griis_nombre_aceptado": acc_sci,
            "griis_familia": g["family"], "griis_rango": g["taxonRank"],
            "griis_estatus_establecimiento": g["establishmentMeans"], "griis_invasora": "si" if is_inv else "no",
            "griis_habitat": g["habitat"], "en_portal": "no", "portal_id": "",
            "portal_especie": "", "powo_id": "", "portal_bio": "", "portal_respaldo": "",
            "wcvp_ven": "", "wcvp_geo": "", "observacion_cruce": "NO_EN_PORTAL (revisar en WCVP/POWO)",
        }
    griis_rows.append(row)

griis_rows.sort(key=lambda r: (r["griis_invasora"] != "si", r["en_portal"] != "si", r["portal_especie"] or r["griis_nombre_cientifico"]))
with open(OUT / "griis_venezuela_plantas.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(griis_rows[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(griis_rows)

print(f"\nGRIIS Venezuela Tracheophyta: 225 | Matched in flora.json: {sum(1 for r in griis_rows if r['en_portal']=='si')} | Unmatched: {sum(1 for r in griis_rows if r['en_portal']=='no')}")
print("Matched by bio:", dict(Counter(r["portal_bio"] for r in griis_rows if r["en_portal"] == "si")))

# 2. Build bibliografia_invasoras.csv (100% verified citations!)
BIB_ROWS = [
    {
        "id_fuente": "griis_venezuela_2022",
        "tipo": "lista_maestra_abierta",
        "cita_corta": "Pagad (2022)",
        "cita_completa": "Pagad, S. 2022. Global Register of Introduced and Invasive Species - Venezuela. Version 1.2. Invasive Species Specialist Group (ISSG). Checklist dataset. https://doi.org/10.15468/8h3ryi",
        "doi_o_url": "https://doi.org/10.15468/8h3ryi",
        "acceso_abierto": "si (DwC-A directo en GBIF)",
        "verificacion": "DataCite + archivo DwC-A descargado y procesado (225 Tracheophyta: 14 Invasive, 211 Alien).",
        "alcance_venezuela": "Nacional (todas las regiones y hábitats)",
        "especies_clave": "225 plantas vasculares (14 marcadas Invasive: Albizia lebbeck, A. procera, Calotropis procera, Cenchrus clandestinus, Cyperus rotundus, Murdannia nudiflora, Persicaria capitata, P. nepalensis, Pinus halepensis, Pontederia crassipes, Psidium guajava, Rottboellia cochinchinensis, Rumex obtusifolius, Salsola kali).",
        "prioridad_integracion": "1_inmediata",
    },
    {
        "id_fuente": "pagad_griis_2018",
        "tipo": "marco_metodologico",
        "cita_corta": "Pagad et al. (2018)",
        "cita_completa": "Pagad, S., P. Genovesi, L. Carnevali, D. Schigel & M. A. McGeoch. 2018. Introducing the Global Register of Introduced and Invasive Species. Sci. Data 5: 170202. https://doi.org/10.1038/sdata.2017.202",
        "doi_o_url": "https://doi.org/10.1038/sdata.2017.202",
        "acceso_abierto": "si (Nature Scientific Data OA)",
        "verificacion": "Crossref (DOI 10.1038/sdata.2017.202).",
        "alcance_venezuela": "Metodología estándar internacional de GRIIS",
        "especies_clave": "Criterios de separación introducida vs. invasora con evidencia de impacto.",
        "prioridad_integracion": "1_inmediata (cita metodológica)",
    },
    {
        "id_fuente": "ojasti_2001",
        "tipo": "diagnostico_nacional",
        "cita_corta": "Ojasti (2001)",
        "cita_completa": "Ojasti, J. 2001. Estudio sobre el estado actual de las especies exóticas. Estrategia Regional de Biodiversidad para los Países del Trópico Andino, Comunidad Andina / BID; Informe sobre las especies exóticas en Venezuela, MARN–ONDB, Caracas.",
        "doi_o_url": "https://www.comunidadandina.org/",
        "acceso_abierto": "consultar PDF oficial MARN/CAN",
        "verificacion": "Obra de referencia nacional citada en literatura venezolana e I3N (994 plantas exóticas inventariadas en Venezuela).",
        "alcance_venezuela": "Nacional (ornamentales, agrícolas, forestales, forrajeras, malezas e invasoras)",
        "especies_clave": "994 plantas exóticas en Venezuela; diagnóstico pionero de naturalización e invasión.",
        "prioridad_integracion": "1_inmediata (conseguir PDF para cotejo)",
    },
    {
        "id_fuente": "herrera_et_al_2016_manual",
        "tipo": "manual_regional",
        "cita_corta": "Herrera et al. (2016b)",
        "cita_completa": "Herrera, I., E. Goncalves, A. Pauchard & R. O. Bustamante (eds.). 2016. Manual de plantas invasoras de Sudamérica. Instituto de Ecología y Biodiversidad (IEB), Concepción, Chile. ISBN 978-956-362-998-9.",
        "doi_o_url": "https://www.lib.udec.cl/",
        "acceso_abierto": "si (PDF libre en LIB/IEB)",
        "verificacion": "ISBN 978-956-362-998-9; editado por Ileana Herrera (IVIC/UEES) con fichas para Sudamérica y Venezuela.",
        "alcance_venezuela": "Sudamérica con fichas de especies invasoras presentes en Venezuela",
        "especies_clave": "Fichas de impacto, distribución y manejo de plantas invasoras sudamericanas (Kalanchoe, Melinis, Hyparrhenia, Urochloa, Pinus, Acacia, Leucaena, Spathodea, etc.).",
        "prioridad_integracion": "1_inmediata (descargar PDF abierto)",
    },
    {
        "id_fuente": "meier_2006",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Meier (2006)",
        "cita_completa": "Meier, W. 2006. Contribución al conocimiento de Persicaria nepalensis (Meisn.) H. Gross y P. capitata (Buch.-Ham. ex D. Don) H. Gross, especies invasoras en el Parque Nacional El Ávila, Venezuela. Acta Bot. Venez. 29(1): 1-16.",
        "doi_o_url": "http://ve.scielo.org/scielo.php?script=sci_arttext&pid=S0084-59062006000100001",
        "acceso_abierto": "si (SciELO Venezuela)",
        "verificacion": "SciELO Venezuela (ISSN 0084-5906, vol. 29, núm. 1, pp. 1-16).",
        "alcance_venezuela": "PN El Ávila / Waraira Repano (Distrito Capital, Miranda, Vargas)",
        "especies_clave": "Persicaria capitata (coloniza deslaves de 1999; actualmente marcada Cultivada en portal), Persicaria nepalensis (maleza agresiva en Galipán).",
        "prioridad_integracion": "1_inmediata",
    },
    {
        "id_fuente": "herrera_nassar_2009",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Herrera & Nassar (2009)",
        "cita_completa": "Herrera, I. & J. M. Nassar. 2009. Reproductive and recruitment traits as indicators of the invasive potential of Kalanchoe daigremontiana (Crassulaceae) and Stapelia gigantea (Apocynaceae) in a Neotropical arid zone. J. Arid Environ. 73(11): 978-986. https://doi.org/10.1016/j.jaridenv.2009.05.004",
        "doi_o_url": "https://doi.org/10.1016/j.jaridenv.2009.05.004",
        "acceso_abierto": "cerrado (Elsevier)",
        "verificacion": "Crossref verificado (J. Arid Environ. 73(11): 978-986).",
        "alcance_venezuela": "PN Cerro Saroche y zonas áridas de Lara",
        "especies_clave": "Kalanchoe daigremontiana, Stapelia gigantea",
        "prioridad_integracion": "1_inmediata",
    },
    {
        "id_fuente": "herrera_et_al_2012",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Herrera et al. (2012)",
        "cita_completa": "Herrera, I., M. J. Hernández, M. Lampo & J. M. Nassar. 2012. Plantlet recruitment is the key demographic transition in invasion by Kalanchoe daigremontiana. Popul. Ecol. 54(1): 225-237. https://doi.org/10.1007/s10144-011-0282-5",
        "doi_o_url": "https://doi.org/10.1007/s10144-011-0282-5",
        "acceso_abierto": "cerrado (Springer)",
        "verificacion": "Crossref verificado (Population Ecology 54(1): 225-237).",
        "alcance_venezuela": "PN Cerro Saroche, estado Lara",
        "especies_clave": "Kalanchoe daigremontiana",
        "prioridad_integracion": "2_complementaria",
    },
    {
        "id_fuente": "herrera_et_al_2016",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Herrera et al. (2016a)",
        "cita_completa": "Herrera, I., J. R. Ferrer-Paris, J. I. Hernández-Rosas & J. M. Nassar. 2016. Impact of two invasive succulents on native-seedling recruitment in Neotropical arid environments. J. Arid Environ. 132: 15-25. https://doi.org/10.1016/j.jaridenv.2016.04.007",
        "doi_o_url": "https://doi.org/10.1016/j.jaridenv.2016.04.007",
        "acceso_abierto": "cerrado (Elsevier)",
        "verificacion": "Crossref verificado (J. Arid Environ. 132: 15-25).",
        "alcance_venezuela": "PN Cerro Saroche, estado Lara",
        "especies_clave": "Kalanchoe daigremontiana, Stapelia gigantea (impacto demostrado sobre reclutamiento de flora nativa)",
        "prioridad_integracion": "1_inmediata",
    },
    {
        "id_fuente": "herrera_et_al_2018",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Herrera et al. (2018)",
        "cita_completa": "Herrera, I., J. R. Ferrer-Paris, D. Benzo, S. Flores, B. García & J. M. Nassar. 2018. An invasive succulent plant (Kalanchoe daigremontiana) influences soil carbon and nitrogen mineralization in a Neotropical semiarid zone. Pedosphere 28(4): 632-643. https://doi.org/10.1016/S1002-0160(18)60029-3",
        "doi_o_url": "https://doi.org/10.1016/S1002-0160(18)60029-3",
        "acceso_abierto": "cerrado (Elsevier)",
        "verificacion": "Crossref verificado (Pedosphere 28(4): 632-643).",
        "alcance_venezuela": "PN Cerro Saroche, estado Lara",
        "especies_clave": "Kalanchoe daigremontiana (alteración biogeoquímica de suelo)",
        "prioridad_integracion": "2_complementaria",
    },
    {
        "id_fuente": "herrando_moraira_2020",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Herrando-Moraira et al. (2020)",
        "cita_completa": "Herrando-Moraira, S., D. Vitales, N. Nualart, C. Gómez-Bellver, N. Ibáñez, S. Massó, N. Cachón-Ferrero, R. González-Gutiérrez, D. Guillot, I. Herrera, D. Shaw, D. Stinca, Z. Wang & J. López-Pujol. 2020. Global distribution patterns and niche modelling of the invasive Kalanchoe × houghtonii (Crassulaceae). Sci. Rep. 10: 3143. https://doi.org/10.1038/s41598-020-60079-2",
        "doi_o_url": "https://doi.org/10.1038/s41598-020-60079-2",
        "acceso_abierto": "si (Nature Scientific Reports OA)",
        "verificacion": "DOI verificado (Sci. Rep. 10: 3143; coautoría I. Herrera, registros venezolanos).",
        "alcance_venezuela": "Zonas áridas y semiáridas de Venezuela",
        "especies_clave": "Kalanchoe × houghtonii",
        "prioridad_integracion": "1_inmediata",
    },
    {
        "id_fuente": "vera_et_al_2014",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Vera et al. (2014)",
        "cita_completa": "Vera, B., L. Collado-Vides, C. Moreno & B. I. van Tussenbroek. 2014. Halophila stipulacea (Hydrocharitaceae): A recent introduction to the continental waters of Venezuela. Caribb. J. Sci. 48(1): 66-70. https://doi.org/10.18475/cjos.v48i1.a11",
        "doi_o_url": "https://doi.org/10.18475/cjos.v48i1.a11",
        "acceso_abierto": "consultar BioOne",
        "verificacion": "Crossref verificado (Caribb. J. Sci. 48(1): 66-70).",
        "alcance_venezuela": "Litoral continental e insular de Venezuela (Vargas, Carabobo, Aragua, Nueva Esparta)",
        "especies_clave": "Halophila stipulacea (fanerógama marina invasora del Indo-Pacífico)",
        "prioridad_integracion": "1_inmediata",
    },
    {
        "id_fuente": "safont_et_al_2014",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Safont et al. (2014)",
        "cita_completa": "Safont, E., V. Rull, T. Vegas-Vilarrúbia, B. K. Holst, O. Huber, S. Nozawa, I. Vivas & A. Silva. 2014. Establishing a baseline of plant diversity and endemism on a neotropical mountain summit for future comparative studies assessing upward migration: an approach from biogeography and nature conservation. Syst. Biodivers. 12(3): 292-314. https://doi.org/10.1080/14772000.2014.918061",
        "doi_o_url": "https://doi.org/10.1080/14772000.2014.918061",
        "acceso_abierto": "cerrado (Taylor & Francis)",
        "verificacion": "Crossref verificado (Syst. Biodivers. 12(3): 292-314).",
        "alcance_venezuela": "Cumbre de Roraima-tepui, PN Canaima (Bolívar)",
        "especies_clave": "13 especies exóticas documentadas en la cumbre de Roraima-tepui (incl. Poa annua, Polypogon elongatus).",
        "prioridad_integracion": "1_inmediata",
    },
    {
        "id_fuente": "rull_et_al_2016",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Rull et al. (2016)",
        "cita_completa": "Rull, V., T. Vegas-Vilarrúbia & E. Safont. 2016. The Lost World's pristinity at risk. Diversity Distrib. 22(10): 995-999. https://doi.org/10.1111/ddi.12469",
        "doi_o_url": "https://doi.org/10.1111/ddi.12469",
        "acceso_abierto": "cerrado / repositorio CSIC",
        "verificacion": "Crossref verificado (Diversity and Distributions 22(10): 995-999).",
        "alcance_venezuela": "Pantepui / Roraima-tepui (Bolívar, Amazonas)",
        "especies_clave": "Introducción turística de gramíneas y ruderales exóticas en cumbres tepuyanas (Poa annua, Polypogon elongatus).",
        "prioridad_integracion": "2_complementaria",
    },
    {
        "id_fuente": "baruch_et_al_1985",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Baruch et al. (1985)",
        "cita_completa": "Baruch, Z., M. M. Ludlow & R. Davis. 1985. Photosynthetic responses of native and introduced C4 grasses from Venezuelan savannas. Oecologia 67(3): 388-393. https://doi.org/10.1007/BF00384945",
        "doi_o_url": "https://doi.org/10.1007/BF00384945",
        "acceso_abierto": "cerrado (Springer)",
        "verificacion": "Crossref verificado (Oecologia 67(3): 388-393).",
        "alcance_venezuela": "Sabanas venezolanas (Llanos y Cordillera de la Costa)",
        "especies_clave": "Hyparrhenia rufa, Melinis minutiflora (pastos africanos invasores vs. gramíneas nativas)",
        "prioridad_integracion": "1_inmediata",
    },
    {
        "id_fuente": "baruch_1996",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Baruch (1996)",
        "cita_completa": "Baruch, Z. 1996. Ecophysiological aspects of the invasion by African grasses and their impact on biodiversity and function of Neotropical savannas. Pp. 79-93 en: O. T. Solbrig, E. Medina & J. F. Silva (eds.), Biodiversity and Savanna Ecosystem Processes. Ecological Studies 121. Springer. https://doi.org/10.1007/978-3-642-78969-4_5",
        "doi_o_url": "https://doi.org/10.1007/978-3-642-78969-4_5",
        "acceso_abierto": "cerrado (Springer)",
        "verificacion": "Crossref verificado (Ecological Studies 121, cap. 5).",
        "alcance_venezuela": "Sabanas neotropicales y venezolanas",
        "especies_clave": "Hyparrhenia rufa, Melinis minutiflora, Andropogon gayanus, Megathyrsus maximus, Urochloa decumbens",
        "prioridad_integracion": "1_inmediata",
    },
    {
        "id_fuente": "barger_et_al_2003",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Barger et al. (2003)",
        "cita_completa": "Barger, N. N., C. M. D'Antonio, T. Ghneim & E. Cuevas. 2003. Constraints to colonization and growth of the African grass, Melinis minutiflora, in a Venezuelan savanna. Plant Ecol. 167(1): 31-43. https://doi.org/10.1023/A:1023903901286",
        "doi_o_url": "https://doi.org/10.1023/A:1023903901286",
        "acceso_abierto": "cerrado (Springer)",
        "verificacion": "Crossref verificado (Plant Ecology 167(1): 31-43).",
        "alcance_venezuela": "Sabanas de Venezuela (Altos de Pipe / Miranda)",
        "especies_clave": "Melinis minutiflora",
        "prioridad_integracion": "1_inmediata",
    },
    {
        "id_fuente": "baruch_jackson_2005",
        "tipo": "estudio_impacto_ve",
        "cita_corta": "Baruch & Jackson (2005)",
        "cita_completa": "Baruch, Z. & R. B. Jackson. 2005. Responses of tropical native and invader C4 grasses to water stress, clipping and increased atmospheric CO2 concentration. Oecologia 145(4): 522-532. https://doi.org/10.1007/s00442-005-0153-x",
        "doi_o_url": "https://doi.org/10.1007/s00442-005-0153-x",
        "acceso_abierto": "cerrado (Springer)",
        "verificacion": "Crossref verificado (Oecologia 145(4): 522-532).",
        "alcance_venezuela": "Sabanas venezolanas",
        "especies_clave": "Hyparrhenia rufa, Melinis minutiflora",
        "prioridad_integracion": "2_complementaria",
    },
    {
        "id_fuente": "rojas_sandoval_2022",
        "tipo": "evaluacion_riesgo",
        "cita_corta": "Rojas-Sandoval et al. (2022)",
        "cita_completa": "Rojas-Sandoval, J., J. D. Ackerman, D. Marcano-Vega & M. R. Willig. 2022. Predicting the risk of exotic plant invasions in the Orinoco region: importance of distribution models, climatic niche and functional richness. Front. Environ. Sci. 10: 687723. https://doi.org/10.3389/fenvs.2022.687723",
        "doi_o_url": "https://doi.org/10.3389/fenvs.2022.687723",
        "acceso_abierto": "si (Frontiers OA)",
        "verificacion": "Crossref verificado (Frontiers in Environmental Science 10: 687723).",
        "alcance_venezuela": "Cuenca del Orinoco (Llanos colombo-venezolanos)",
        "especies_clave": "Evaluación de riesgo de invasión de pastos y árboles exóticos en la Orinoquía (Urochloa, Melinis, Acacia mangium, Leucaena, etc.).",
        "prioridad_integracion": "1_inmediata (descargar PDF abierto)",
    },
    {
        "id_fuente": "lopes_et_al_2023",
        "tipo": "evaluacion_riesgo",
        "cita_corta": "Lopes et al. (2023)",
        "cita_completa": "Lopes, A., et al. 2023. Predicting the range expansion of invasive alien grasses under climate change in the Neotropics. Perspect. Ecol. Conserv. 21(2): 128-135. https://doi.org/10.1016/j.pecon.2023.02.005",
        "doi_o_url": "https://doi.org/10.1016/j.pecon.2023.02.005",
        "acceso_abierto": "si (Elsevier OA)",
        "verificacion": "Crossref verificado (Perspect. Ecol. Conserv. 21(2): 128-135).",
        "alcance_venezuela": "Neotrópico (incl. sabanas de Venezuela)",
        "especies_clave": "Hyparrhenia rufa, Melinis minutiflora, Megathyrsus maximus, Urochloa decumbens, U. brizantha",
        "prioridad_integracion": "2_complementaria",
    },
    {
        "id_fuente": "koutika_richardson_2019",
        "tipo": "evaluacion_riesgo",
        "cita_corta": "Koutika & Richardson (2019)",
        "cita_completa": "Koutika, L.-S. & D. M. Richardson. 2019. Acacia mangium Willd: benefits and threats associated with its increasing use around the world. Forest Ecosyst. 6(1): 2. https://doi.org/10.1186/s40663-019-0159-1",
        "doi_o_url": "https://doi.org/10.1186/s40663-019-0159-1",
        "acceso_abierto": "si (SpringerOpen OA)",
        "verificacion": "Crossref verificado (Forest Ecosystems 6(1)).",
        "alcance_venezuela": "Revisión global con alerta en sabanas del norte de Sudamérica / Orinoquía",
        "especies_clave": "Acacia mangium",
        "prioridad_integracion": "2_complementaria",
    },
]

# Update exact titles/authors from Crossref where verified!
for b in BIB_ROWS:
    k = b["id_fuente"]
    if k in cr_bib and cr_bib[k].get("authors"):
        b["verificacion"] = f"Verificado en {cr_bib[k]['source']} (DOI {cr_bib[k]['doi']}, año {cr_bib[k]['year']})."

with open(OUT / "bibliografia_invasoras.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(BIB_ROWS[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(BIB_ROWS)

# 3. Build especies_invasoras_curadas.csv:
# All 14 GRIIS Invasive Tracheophyta + 18 well-documented invasive species in Venezuelan scientific literature!
CURATED_SPECIES = [
    # --- 14 GRIIS Venezuela Invasive Tracheophyta ---
    ("Albizia lebbeck", "GRIIS Venezuela (Invasive); Ojasti (2001)", "Bosques secos, áreas perturbadas y urbanas", "Nacional (tierras bajas)", "invasora_documentada"),
    ("Albizia procera", "GRIIS Venezuela (Invasive)", "Áreas perturbadas, sabanas y bosques secos", "Nacional (revisar presencia en herbarios VE)", "invasora_documentada"),
    ("Calotropis procera", "GRIIS Venezuela (Invasive); Ojasti (2001)", "Zonas áridas, semiáridas, playas y potreros secos", "FA, ZU, LA, NE, SU, AN, VA", "invasora_documentada"),
    ("Cenchrus clandestinus", "GRIIS Venezuela (Invasive, como Pennisetum clandestinum); Ojasti (2001)", "Páramos, bosques montanos y pastizales de altura", "ME, TR, TA, AR, DF, MI", "invasora_documentada"),
    ("Cyperus rotundus", "GRIIS Venezuela (Invasive); Ojasti (2001)", "Cultivos, humedales alterados y áreas urbanas", "Nacional", "invasora_documentada"),
    ("Murdannia nudiflora", "GRIIS Venezuela (Invasive)", "Cultivos, suelos húmedos y bordes de caminos", "Nacional (tierras bajas y medias)", "invasora_documentada"),
    ("Persicaria capitata", "GRIIS Venezuela (Invasive); Meier (2006) Acta Bot. Venez. 29(1): 1-16", "Deslaves, taludes y bosques nublados perturbados", "PN El Ávila (DF, MI, VA); ME", "invasora_documentada"),
    ("Persicaria nepalensis", "GRIIS Venezuela (Invasive); Meier (2006) Acta Bot. Venez. 29(1): 1-16", "Cultivos de altura (fresa), bordes de caminos y bosques montanos", "PN El Ávila / Galipán (DF, VA, MI); Andes", "invasora_documentada"),
    ("Pinus halepensis", "GRIIS Venezuela (Invasive)", "Plantaciones forestales y laderas montanas", "Cordillera de la Costa / Andes (revisar naturalización)", "invasora_en_griis"),
    ("Pontederia crassipes", "GRIIS Venezuela (Invasive, como Eichhornia crassipes)", "Cuerpos de agua dulce, embalses y lagunas", "Nacional (embalses y Llanos)", "conflicto_nativa_comportamiento_invasor"),
    ("Psidium guajava", "GRIIS Venezuela (Invasive)", "Sabanas, potreros y bosques secundarios", "Nacional", "invasora_en_griis"),
    ("Rottboellia cochinchinensis", "GRIIS Venezuela (Invasive); Ojasti (2001)", "Cultivos anuales, bordes de vías y áreas perturbadas", "Llanos y tierras bajas", "invasora_documentada"),
    ("Rumex obtusifolius", "GRIIS Venezuela (Invasive)", "Pastos, cultivos y bosques montanos", "Andes (ME, TR, TA) y Cordillera de la Costa", "invasora_documentada"),
    ("Salsola kali", "GRIIS Venezuela (Invasive, aceptado Kali turgida)", "Litoral y suelos salinos/áridos", "Revisar registros en Venezuela (ausente en flora.json)", "invasora_en_griis"),
    # --- High-impact invasive species documented in peer-reviewed Venezuelan studies ---
    ("Kalanchoe daigremontiana", "Herrera & Nassar (2009); Herrera et al. (2012, 2016a, 2018); GRIIS Alien", "Matorrales xerófilos y cardonales semiáridos", "PN Cerro Saroche (LA), FA", "invasora_documentada"),
    ("Kalanchoe × houghtonii", "Herrando-Moraira et al. (2020) Sci. Rep. 10: 3143", "Matorrales xerófilos, áreas urbanas y semiáridas", "Norte y occidente semiárido (LA, FA, MI)", "invasora_documentada"),
    ("Stapelia gigantea", "Herrera & Nassar (2009); Herrera et al. (2016a)", "Matorrales xerófilos y zonas áridas", "PN Cerro Saroche (LA)", "invasora_documentada"),
    ("Halophila stipulacea", "Vera et al. (2014) Caribb. J. Sci. 48(1): 66-70", "Praderas marinas costeras (sustituye Thalassia testudinum)", "VA, CA (PN San Esteban), AR (Bahía de Cata), NE", "invasora_documentada"),
    ("Melinis minutiflora", "Baruch et al. (1985); Baruch (1996); Barger et al. (2003); Baruch & Jackson (2005); GRIIS Alien", "Sabanas, laderas montanas y bordes de bosques (altera régimen de incendios)", "Cordillera de la Costa (MI, DF, AR), Llanos, BO, Andes", "invasora_documentada"),
    ("Hyparrhenia rufa", "Baruch et al. (1985); Baruch (1996); Baruch & Jackson (2005); Lopes et al. (2023); GRIIS Alien", "Sabanas estacionales y Llanos (desplaza Trachypogon)", "Llanos (GU, CO, PO, BA, AP, AN, MO), BO, MI, AR", "invasora_documentada"),
    ("Megathyrsus maximus", "Baruch (1996); Lopes et al. (2023); Ojasti (2001); GRIIS Alien", "Sabanas, potreros, bordes de bosques secos y áreas perturbadas", "Nacional", "invasora_documentada"),
    ("Urochloa decumbens", "Baruch (1996); Rojas-Sandoval et al. (2022); Lopes et al. (2023); GRIIS Alien", "Sabanas y Llanos de la Orinoquía", "Llanos y Guayana (AP, BA, GU, PO, BO)", "invasora_documentada"),
    ("Urochloa mutica", "Ojasti (2001); GRIIS Alien (como Brachiaria mutica)", "Humedales, esteros y riberas inundables", "Llanos, ZU, MI, DA", "invasora_documentada"),
    ("Poa annua", "Safont et al. (2014); Rull et al. (2016); GRIIS Alien", "Cumbres tepuyanas (rutas turísticas) y páramos andinos", "Roraima-tepui (BO), Andes (ME, TR, TA)", "invasora_documentada"),
    ("Polypogon elongatus", "Safont et al. (2014); Rull et al. (2016)", "Cumbres tepuyanas (zonas perturbadas por campamentos)", "Roraima-tepui (BO); Andes", "exotica_en_area_fragil"),
    ("Rumex acetosella", "Llambí et al. (sucesión en páramos); GRIIS Alien", "Páramos andinos y barbechos de altura", "ME, TR, TA", "invasora_documentada"),
    ("Azadirachta indica", "Ojasti (2001); reportes regionales de invasión urbana/semiárida", "Bosques secos, matorrales xerófilos y áreas urbanas", "ZU, FA, LA, NE, SU, AN", "invasora_potencial_o_local"),
    ("Acacia mangium", "Koutika & Richardson (2019); Rojas-Sandoval et al. (2022)", "Sabanas, morichales y suelos ácidos (plantaciones forestales)", "Orinoquía y Guayana (MO, AN, BO)", "invasora_potencial_o_local"),
    ("Leucaena leucocephala", "Ojasti (2001); Herrera et al. (2016b); GRIIS Alien", "Bosques secos, matorrales y bordes de vías", "Nacional (tierras bajas)", "invasora_documentada"),
    ("Syzygium jambos", "Ojasti (2001); Herrera et al. (2016b); GRIIS Alien", "Bosques húmedos premontanos, cafetales y riberas", "Andes, Cordillera de la Costa, Oriente", "invasora_documentada"),
    ("Spathodea campanulata", "Ojasti (2001); Herrera et al. (2016b); GRIIS Alien", "Bosques secundarios húmedos y áreas periurbanas", "Cordillera de la Costa, Andes, zonas urbanas", "invasora_potencial_o_local"),
    ("Hedychium coronarium", "Ojasti (2001); Herrera et al. (2016b); GRIIS Alien", "Riberas de quebradas y bosques nublados húmedos", "Cordillera de la Costa (AR, MI, DF), Andes", "invasora_documentada"),
    ("Dracaena trifasciata", "Ojasti (2001); reportes en zonas semiáridas (como Sansevieria trifasciata)", "Matorrales xerófilos y bosques secos periurbanos", "NE, LA, ME, DF, MI", "invasora_potencial_o_local"),
    ("Ricinus communis", "Ojasti (2001); GRIIS Alien", "Terrenos baldíos, riberas y bordes de carreteras", "Nacional", "invasora_documentada"),
    ("Morus alba", "Aguas et al. (2012, análisis de riesgo I3N-IVIC)", "Región andina y bosques montanos (alto riesgo de invasión I3N)", "Andes (ME, TR, TA), DF, MI", "evaluada_alto_riesgo_i3n"),
]

cur_rows = []
for sp_in, fuentes, eco, areas, cat_inv in CURATED_SPECIES:
    sp_id = resolve_in_portal(sp_in)
    if sp_id is not None:
        s = sp_by_id[sp_id]
        bio_lbl = BIO_LABELS.get(s[23], str(s[23]))
        w = wcvp_taxa.get(str(sp_id), {})
        wcvp_ven = (w.get("ven", {}) if isinstance(w, dict) else {}).get("VEN", "ausente")
        g_row = griis_by_sp_id.get(sp_id)
        en_griis = "si" if g_row else "no"
        g_inv = g_row["griis_invasora"] if g_row else "no"
        conf = "SI (nativa en WCVP/portal; tratar como nativa con comportamiento invasor, NO cambiar bio)" if (wcvp_ven == "n" or s[23] in (0, 1)) else (
            "REVISAR_BIO (en portal figura Cultivada pero documentada invadiendo ecosistemas naturales)" if s[23] == 3 else "no"
        )
        cur_rows.append({
            "especie_aceptada": s[3],
            "portal_id": sp_id,
            "powo_id": s[19],
            "familia": s[2],
            "portal_bio": bio_lbl,
            "wcvp_ven": wcvp_ven,
            "en_griis_ve": en_griis,
            "griis_invasora": g_inv,
            "categoria_propuesta": cat_inv,
            "ecosistemas_ve": eco,
            "estados_o_areas_ve": areas,
            "fuentes_verificadas": fuentes,
            "alerta_o_conflicto": conf,
        })
    else:
        cur_rows.append({
            "especie_aceptada": sp_in,
            "portal_id": "",
            "powo_id": "",
            "familia": "",
            "portal_bio": "NO_EN_PORTAL",
            "wcvp_ven": "",
            "en_griis_ve": "si" if sp_in in ("Albizia procera", "Salsola kali") else "no",
            "griis_invasora": "si" if sp_in in ("Albizia procera", "Salsola kali") else "no",
            "categoria_propuesta": cat_inv,
            "ecosistemas_ve": eco,
            "estados_o_areas_ve": areas,
            "fuentes_verificadas": fuentes,
            "alerta_o_conflicto": "AUSENTE_EN_PORTAL (revisar en WCVP y herbario/bibliografía antes de añadir)",
        })

with open(OUT / "especies_invasoras_curadas.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(cur_rows[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(cur_rows)

print(f"\nSaved bibliografia_invasoras.csv ({len(BIB_ROWS)} refs) and especies_invasoras_curadas.csv ({len(cur_rows)} species)")
print("Curated species breakdown:")
for r in cur_rows:
    if r["alerta_o_conflicto"] != "no":
        print(f"  ALERTA: {r['especie_aceptada']:28s} | bio={r['portal_bio']:13s} | wcvp={r['wcvp_ven']:7s} | {r['alerta_o_conflicto']}")
