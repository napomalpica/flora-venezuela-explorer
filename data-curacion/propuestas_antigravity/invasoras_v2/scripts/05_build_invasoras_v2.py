import csv
import json
import random
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
import pymupdf

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "invasoras_v2"
PDF_DIR = OUT / "pdfs_abiertos"
DF_REG = ROOT / "data-fuentes" / "regionales" / "pdfs"
DF_REG_VE = ROOT / "data-fuentes" / "regionales" / "pdfs_flora_venezuela"
DF_LIT = ROOT / "data-fuentes" / "biblioteca_referencia" / "literatura_cientifica_ve"

sys.path.insert(0, str(ROOT / "scripts"))
import citas

tabla_abrev = citas.abreviaturas()
vc = json.loads((OUT / "verified_citas_and_oa_search.json").read_text(encoding="utf-8"))["verified_citas"]
gbif_altas = json.loads((OUT / "gbif_altas_full.json").read_text(encoding="utf-8"))
flora = json.loads((ROOT / "docs/data/flora.json").read_text(encoding="utf-8"))
powo_by_sp = {s[3]: s[19] for s in flora["species"]}

# Map each read work's PDF path for automated verbatim quote verification
PDF_MAP = {
    "meier_2006": PDF_DIR / "Meier_2006_Persicaria_Avila.pdf",
    "delascio_nozawa_2010": PDF_DIR / "DelascioChitty_2010_Poa_annua_Polypogon_elongatus.pdf",
    "grande_nozawa_2010": DF_REG_VE / "OA_2010_Notas sobre la naturalización de Scaevola taccada (Gaertn.) Roxb. (Goodeniaceae) en l.pdf",
    "nozawa_grande_2010": DF_REG_VE / "OA_2010_First Report of eragrostis paniciformis (A. Braun) Steud. (Poaceae chloridoideae) in .pdf",
    "lujan_2011": PDF_DIR / "Lujan_2011_Asystasia_gangetica_Venezuela.pdf",
    "rodriguez_guia_2018": PDF_DIR / "RodriguezGuia_2018_Halophila_stipulacea_Yapascua.pdf",
    "finol_2019": PDF_DIR / "Finol_2019_Azadirachta_indica_LUZ.pdf",
    "herrando_moraira_2020": PDF_DIR / "HerrandoMoraira_2020_Kalanchoe_houghtonii.pdf",
    "figueroa_brante_2020": PDF_DIR / "Gayana_2020_bioinvasiones_marinas_Venezuela.pdf",
    "bello_pulido_2022": PDF_DIR / "BelloPulido_2022_Crotalaria_lanceolata_Sucre.pdf",
    "vera_2022": DF_LIT / "Vera_2022_Comunidades_vegetales_bajo_sombreado_Prosopis_juliflora_Sw.pdf",
    "barrios_montilla_2026": PDF_DIR / "BarriosMontilla_2026_Halophila_stipulacea_Cata.pdf",
    "rodriguez_guia_2026": PDF_DIR / "Macrofauna_Yapascua_Halophila_2026.pdf",
    "duno_de_stefano_2007_p299": DF_REG / "Flora_Llanos_VE_08_8catllanos_parte_02_catalogo_sis_liliopsida.pdf",
    "duno_de_stefano_2007_p323": DF_REG / "Flora_Llanos_VE_08_8catllanos_parte_02_catalogo_sis_liliopsida.pdf",
    "duno_de_stefano_2007_p453": DF_REG / "Flora_Llanos_VE_11_11catllanos_parte_02_catalogo_sis_magnoliopsida_c.pdf",
    "duno_de_stefano_2007_p455": DF_REG / "Flora_Llanos_VE_11_11catllanos_parte_02_catalogo_sis_magnoliopsida_c.pdf",
    "duno_de_stefano_2007_p476": DF_REG / "Flora_Llanos_VE_12_12catllanos_parte_02_catalogo_sis_magnoliopsida_de.pdf",
    "duno_de_stefano_2007_p477": DF_REG / "Flora_Llanos_VE_12_12catllanos_parte_02_catalogo_sis_magnoliopsida_de.pdf",
    "duno_de_stefano_2007_p624": DF_REG / "Flora_Llanos_VE_16_16catllanos_parte_02_catalogo_sis_magnoliopsida_nopq.pdf",
    "duno_de_stefano_2007_p632": DF_REG / "Flora_Llanos_VE_16_16catllanos_parte_02_catalogo_sis_magnoliopsida_nopq.pdf",
}

def norm_text(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"-\s+", "", s)
    s = s.replace("\u00ad", "")
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s

# ============================================================================
# 1. BUILD obras.csv (14 read + 16 unread referenced in pendientes.csv)
#    All authors copied directly from PDF header, Crossref, or DataCite.
# ============================================================================
OBRAS = [
    # --- READ WORKS (leida = si) ---
    {
        "obra_id": "meier_2006",
        "cita": "Meier, W. 2006. Contribución al conocimiento de Persicaria nepalensis (Meisn.) H. Gross y P. capitata (Buch.-Ham. ex D. Don) H. Gross, especies invasoras en el Parque Nacional El Ávila, Venezuela. Acta Bot. Venez. 29(1): 1-16.",
        "doi": "",
        "fuente_de_la_cita": "Cabecera del PDF (Saber UCV / SciELO Venezuela; 14 pp. en versión PDF sin paginación impresa, volumen 29(1) pp. 1-16 en SciELO)",
        "leida": "si",
        "url_abierta": "https://saber.ucv.ve/ojs/index.php/rev_abv/article/download/776/720",
    },
    {
        "obra_id": "duno_de_stefano_2007",
        "cita": "Duno de Stefano, R., G. Aymard & O. Huber (eds.). 2007. Catálogo anotado e ilustrado de la flora vascular de los Llanos de Venezuela. FUDENA, Fundación Empresas Polar & FIBV, Caracas. 738 pp.",
        "doi": "",
        "fuente_de_la_cita": "Portada del libro en data-fuentes/regionales/pdfs/ y data-curacion/citas_obras.csv",
        "leida": "si",
        "url_abierta": "",
    },
    {
        "obra_id": "delascio_nozawa_2010",
        "cita": "Delascio Chitty, F. & S. Nozawa. 2010. Poa annua L. y Polypogon elongatus Kunth (Poaceae), dos nuevas especies exóticas para la flora de la Guayana venezolana. Acta Bot. Venez. 33(2): 357-361.",
        "doi": "",
        "fuente_de_la_cita": "Cabecera del PDF impreso (p. 357, Saber UCV)",
        "leida": "si",
        "url_abierta": "https://saber.ucv.ve/ojs/index.php/rev_abv/article/download/2762/2648",
    },
    {
        "obra_id": "grande_nozawa_2010",
        "cita": "Grande, J. R. & S. Nozawa. 2010. Notas sobre la naturalización de Scaevola taccada (Gaertn.) Roxb. (Goodeniaceae) en las costas de Venezuela. Acta Bot. Venez. 33(1): 33-40.",
        "doi": "",
        "fuente_de_la_cita": "Cabecera del PDF impreso (p. 33) y data-curacion/citas_protologos.csv",
        "leida": "si",
        "url_abierta": "https://saber.ucv.ve/ojs/index.php/rev_abv/",
    },
    {
        "obra_id": "nozawa_grande_2010",
        "cita": "Nozawa, S. & J. R. Grande. 2010. Primer reporte de Eragrostis paniciformis (A. Braun) Steud. (Poaceae: Chloridoideae) para Venezuela. Ernstia 20(1): 81-88.",
        "doi": "",
        "fuente_de_la_cita": "Cabecera del PDF impreso (pp. 81-82) y data-curacion/citas_protologos.csv",
        "leida": "si",
        "url_abierta": "https://saber.ucv.ve/ojs/index.php/rev_erns/",
    },
    {
        "obra_id": "lujan_2011",
        "cita": "Luján, M., N. Gutiérrez & J. Gaviria. 2011. Asystasia gangetica (L.) T. Anders. subsp. micrantha (Nees) Ensermu (Acanthaceae), un nuevo reporte para Venezuela. Ernstia 21(2): 131-137.",
        "doi": "",
        "fuente_de_la_cita": "Cabecera del PDF impreso (pp. 131-132, Saber UCV)",
        "leida": "si",
        "url_abierta": "https://saber.ucv.ve/ojs/index.php/rev_erns/article/download/1784/1659",
    },
    {
        "obra_id": "rodriguez_guia_2018",
        "cita": "Rodríguez-Guia, A., C. Rodríguez & J. G. Rodríguez-Quintal. 2018. Halophila stipulacea (Hydrocharitaceae) en la Laguna de Yapascua, Parque Nacional San Esteban, Carabobo, Venezuela. Acta Bot. Venez. 41(1): 109-121.",
        "doi": "",
        "fuente_de_la_cita": "Cabecera del PDF impreso (p. 109, Saber UCV)",
        "leida": "si",
        "url_abierta": "https://saber.ucv.ve/ojs/index.php/rev_abv/article/download/16849/144814483295",
    },
    {
        "obra_id": "finol_2019",
        "cita": "Finol, W., A. Cardozo & M. Ocando. 2019. Desarrollo de Azadirachta indica bajo el dosel de especies leñosas. Elementos condicionantes. Bol. Centro Invest. Biol. Univ. Zulia 53(2): 151-160.",
        "doi": "",
        "fuente_de_la_cita": "Cabecera del PDF impreso (pp. 151-152, Producción Científica LUZ); abreviatura IPNI BPH-2 20022329-2",
        "leida": "si",
        "url_abierta": "https://produccioncientificaluz.org/index.php/boletin/article/download/32964/34568",
    },
    {
        "obra_id": "herrando_moraira_2020",
        "cita": vc["herrando_moraira_2020"]["cita"],
        "doi": "10.1038/s41598-020-60079-2",
        "fuente_de_la_cita": "Crossref (DOI 10.1038/s41598-020-60079-2; 14 autores: S. Herrando-Moraira, D. Vitales, N. Nualart, C. Gómez-Bellver, N. Ibáñez, S. Massó, P. Cachón-Ferrero, P. A. González-Gutiérrez, D. Guillot, I. Herrera, D. Shaw, A. Stinca, Z. Wang & J. López-Pujol) + PDF Nature OA",
        "leida": "si",
        "url_abierta": "https://www.nature.com/articles/s41598-020-60079-2.pdf",
    },
    {
        "obra_id": "figueroa_brante_2020",
        "cita": vc["gayana_2020"]["cita"],
        "doi": "10.4067/s0717-65382020000100001",
        "fuente_de_la_cita": "Crossref (DOI 10.4067/s0717-65382020000100001) + cabecera del PDF (SciELO Chile)",
        "leida": "si",
        "url_abierta": "https://www.scielo.cl/pdf/gayana/v84n1/0717-6538-gayana-84-01-1.pdf",
    },
    {
        "obra_id": "bello_pulido_2022",
        "cita": "Bello-Pulido, J. A., F. Marval Ugas, N. Avendaño, J. H. Peñuela, S. Díaz Fernández, M. J. Martínez Veneris & J. M. Cariaco Bello. 2022. Presencia en el estado Sucre (Venezuela) de la especie invasora Crotalaria lanceolata E. Mey. (Leguminosae-Faboideae). Mem. Fund. La Salle Ci. Nat. 80(189): 5-9. https://doi.org/10.5281/zenodo.6387518",
        "doi": "10.5281/zenodo.6387518",
        "fuente_de_la_cita": "Cabecera del PDF impreso (p. 5) + DataCite (DOI 10.5281/zenodo.6387518)",
        "leida": "si",
        "url_abierta": "https://zenodo.org/record/6387519/files/1-%20Memoria%20189%20Crotalaria%20lanceolata%20en%20Sucre.pdf",
    },
    {
        "obra_id": "vera_2022",
        "cita": "Vera, A. 2022. Comunidades vegetales bajo el sombreado de Prosopis juliflora (Sw.) DC., Ciudad Universitaria «Antonio Borjas Romero», Universidad del Zulia, Maracaibo, Venezuela. Bol. Centro Invest. Biol. Univ. Zulia 56(2): 276-290. https://doi.org/10.5281/zenodo.7469781",
        "doi": "10.5281/zenodo.7469781",
        "fuente_de_la_cita": "Cabecera del PDF impreso (p. 276) y data-curacion/citas_obras.csv (DOI Zenodo 10.5281/zenodo.7469781)",
        "leida": "si",
        "url_abierta": "",
    },
    {
        "obra_id": "barrios_montilla_2026",
        "cita": "Barrios-Montilla, J. & R. Fernández-Trómpiz. 2026. Primer registro de Halophila stipulacea (Forsskål) Ascherson 1867 en la bahía de Cata, estado Aragua, Venezuela. Bol. Inst. Oceanogr. Venez. 65(2): 22-27. https://doi.org/10.5281/zenodo.21895920",
        "doi": "10.5281/zenodo.21895920",
        "fuente_de_la_cita": "Cabecera del PDF (pp. 22-27) + DataCite (DOI 10.5281/zenodo.21895920) + OpenAlex (vol. 65(2))",
        "leida": "si",
        "url_abierta": "https://iov-udo.com/revista/index.php/boletin57-1/article/download/718/657",
    },
    {
        "obra_id": "rodriguez_guia_2026",
        "cita": "Rodríguez-Guía, A., C. Rodríguez & J. G. Rodríguez-Quintal. 2026. Macrofauna asociada a praderas de Thalassia testudinum y Halophila stipulacea (Hydrocharitaceae) en la Ensenada de Yapascua, Parque Nacional San Esteban, Venezuela. Bol. Inst. Oceanogr. Venez.: 125-136.",
        "doi": "",
        "fuente_de_la_cita": "Cabecera del PDF (pp. 125-136, aceptado febrero 2026; cita incompleta: el PDF no imprime volumen ni número)",
        "leida": "si",
        "url_abierta": "https://iov-udo.com/revista/index.php/boletin57-1/article/download/711/652",
    },
    # --- UNREAD WORKS (leida = no; ONLY referenced in pendientes.csv, NEVER in invasoras.csv) ---
    {
        "obra_id": "ojasti_2001",
        "cita": "Ojasti, J., E. González-Jiménez, E. Szeplaki Otahola & L. B. García Román. 2001. Informe sobre las especies exóticas en Venezuela. Ministerio del Ambiente y de los Recursos Naturales, Oficina Nacional de Diversidad Biológica, Caracas. 205 pp.",
        "doi": "",
        "fuente_de_la_cita": "Catálogo Google Books / ficha institucional MARN-ONDB (obra no leída; pendiente de copia PDF)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "baruch_et_al_1985",
        "cita": vc["baruch_et_al_1985"]["cita"],
        "doi": "10.1007/bf00384945",
        "fuente_de_la_cita": "Crossref (DOI 10.1007/bf00384945)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "baruch_1996",
        "cita": vc["baruch_1996"]["cita"],
        "doi": "10.1007/978-3-642-78969-4_5",
        "fuente_de_la_cita": "Crossref (DOI 10.1007/978-3-642-78969-4_5)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "barger_et_al_2003",
        "cita": vc["barger_et_al_2003"]["cita"],
        "doi": "10.1023/a:1023903901286",
        "fuente_de_la_cita": "Crossref (DOI 10.1023/a:1023903901286)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "llambi_et_al_2003",
        "cita": vc["llambi_et_al_2003"]["cita"],
        "doi": "10.1657/1523-0430(2003)035[0447:eodpsd]2.0.co;2",
        "fuente_de_la_cita": "Crossref (DOI 10.1657/1523-0430(2003)035[0447:eodpsd]2.0.co;2)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "baruch_jackson_2005",
        "cita": vc["baruch_jackson_2005"]["cita"],
        "doi": "10.1007/s00442-005-0153-x",
        "fuente_de_la_cita": "Crossref (DOI 10.1007/s00442-005-0153-x)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "herrera_nassar_2009",
        "cita": vc["herrera_nassar_2009"]["cita"],
        "doi": "10.1016/j.jaridenv.2009.05.004",
        "fuente_de_la_cita": "Crossref (DOI 10.1016/j.jaridenv.2009.05.004)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "herrera_et_al_2012",
        "cita": vc["herrera_et_al_2012"]["cita"],
        "doi": "10.1007/s10144-011-0282-5",
        "fuente_de_la_cita": "Crossref (DOI 10.1007/s10144-011-0282-5)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "aguas_et_al_2012",
        "cita": "Aguas, A. J., A. E. García-Rivas, G. Velásquez, N. Casanova & V. Chang. 2012. Propuesta para el análisis de riesgo de la especie de planta exótica Morus alba L. (Moraceae) en Venezuela. Bioinvasiones 2(2): 12-22.",
        "doi": "",
        "fuente_de_la_cita": "Registro bibliográfico (revista Bioinvasiones; obra no leída, pendiente de copia PDF)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "vera_et_al_2014",
        "cita": vc["vera_et_al_2014"]["cita"],
        "doi": "10.18475/cjos.v48i1.a11",
        "fuente_de_la_cita": "Crossref (DOI 10.18475/cjos.v48i1.a11)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "safont_et_al_2014",
        "cita": vc["safont_et_al_2014"]["cita"],
        "doi": "10.1080/14772000.2014.918061",
        "fuente_de_la_cita": "Crossref (DOI 10.1080/14772000.2014.918061)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "herrera_et_al_2016a",
        "cita": vc["herrera_et_al_2016a"]["cita"],
        "doi": "10.1016/j.jaridenv.2016.04.007",
        "fuente_de_la_cita": "Crossref (DOI 10.1016/j.jaridenv.2016.04.007)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "herrera_et_al_2016_manual",
        "cita": "Herrera, I., E. Goncalves, A. Pauchard & R. O. Bustamante (eds.). 2016. Manual de plantas invasoras de Sudamérica. Instituto de Ecología y Biodiversidad (IEB), Concepción. ISBN 978-956-362-998-9.",
        "doi": "",
        "fuente_de_la_cita": "Catálogo Biblioteca Digital CIREN / UdeC (obra no leída: enlace PDF LIB-UdeC expiró por timeout)",
        "leida": "no",
        "url_abierta": "https://bibliotecadigital.ciren.cl/handle/20.500.11836/7521",
    },
    {
        "obra_id": "rull_et_al_2016",
        "cita": vc["rull_et_al_2016"]["cita"],
        "doi": "10.1111/ddi.12469",
        "fuente_de_la_cita": "Crossref (DOI 10.1111/ddi.12469)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "herrera_et_al_2018",
        "cita": "Herrera, I., J. R. Ferrer-Paris, D. Benzo, S. Flores, B. García & J. M. Nassar. 2018. An invasive succulent plant (Kalanchoe daigremontiana) influences soil carbon and nitrogen mineralization in a Neotropical semiarid zone. Pedosphere 28(4): 632-643. https://doi.org/10.1016/s1002-0160(18)60029-3",
        "doi": "10.1016/s1002-0160(18)60029-3",
        "fuente_de_la_cita": "Crossref (DOI 10.1016/s1002-0160(18)60029-3; nombres normalizados de mayúsculas a caja estándar)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "llambi_et_al_2018",
        "cita": "Llambí, L. D., N. Hupp, A. Saez & R. Callaway. 2018. Reciprocal interactions between a facilitator, natives, and exotics in tropical alpine plant communities. Perspect. Pl. Ecol. Evol. Syst. 30: 82-88. https://doi.org/10.1016/j.ppees.2017.05.002",
        "doi": "10.1016/j.ppees.2017.05.002",
        "fuente_de_la_cita": "Crossref (DOI 10.1016/j.ppees.2017.05.002; abreviatura BPH-2)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "grande_allende_2021",
        "cita": "Grande Allende, J. R. 2021. Invasive Alien Biota of Venezuela. Pp. 212-256. En: T. Pullaiah & M. R. Ielmini (eds.), Invasive Alien Species: Observations and Issues from Around the World, Vol. 4. Wiley, Hoboken. https://doi.org/10.1002/9781119607045.ch44",
        "doi": "10.1002/9781119607045.ch44",
        "fuente_de_la_cita": "Crossref (DOI 10.1002/9781119607045.ch44; Crossref registra «Allende, José Ramón Grande», páginas 212-256)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "lopes_et_al_2023",
        "cita": vc["lopes_et_al_2023"]["cita"],
        "doi": "10.1016/j.pecon.2023.02.005",
        "fuente_de_la_cita": "Crossref (DOI 10.1016/j.pecon.2023.02.005; los 8 autores completos sin «et al.»)",
        "leida": "no",
        "url_abierta": "",
    },
    {
        "obra_id": "bello_pulido_2024",
        "cita": "Bello-Pulido, J., J. Barrios-Montilla, A. Quintero & J. F. Gamboa-Márquez. 2024. Registro de la fanerógama marina introducida Halophila stipulacea (Forssk.) Asch. 1867 en el Archipiélago de Los Roques, Venezuela. Mem. Fund. La Salle Ci. Nat. 82(192): 71-80.",
        "doi": "",
        "fuente_de_la_cita": "Bibliografía de Barrios-Montilla & Fernández-Trómpiz (2026, p. 26); obra no leída",
        "leida": "no",
        "url_abierta": "",
    },
]

# Validate every citation style with scripts/citas.revisar()
print("=== VALIDATING obras.csv WITH scripts/citas.revisar() ===")
style_issues = 0
for o in OBRAS:
    probs = citas.revisar(o["cita"], tabla_abrev)
    if probs:
        print(f"  STYLE WARN {o['obra_id']}: {probs} | {o['cita']}")
        style_issues += 1
print(f"Total obras: {len(OBRAS)} ({sum(1 for o in OBRAS if o['leida']=='si')} leídas, {sum(1 for o in OBRAS if o['leida']=='no')} no leídas), style_issues={style_issues}")

obras_path = OUT / "obras.csv"
with open(obras_path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["obra_id", "cita", "doi", "fuente_de_la_cita", "leida", "url_abierta"])
    w.writeheader()
    w.writerows(OBRAS)

# ============================================================================
# 2. BUILD invasoras.csv (ONLY READ WORKS, VERBATIM QUOTES < 25 WORDS VERIFIED IN PDF!)
#    Each entry carries internal _pdf_key and _pdf_page for 100% programmatic verification.
# ============================================================================
INV_RAW = [
    {
        "powo_id": powo_by_sp["Persicaria capitata"],
        "especie": "Persicaria capitata",
        "nombre_impreso": "Persicaria capitata (Buch.-Ham. ex D.Don) H.Gross",
        "categoria": "invasora",
        "obra_id": "meier_2006",
        "pagina": "1 del PDF",
        "frase_textual": "P. Capitata domina localmente en la zona de los deslaves ocurridos en diciembre de 1999 en el Cerro El Ávila",
        "lugar": "Parque Nacional El Ávila (Galipán, Hotel Humboldt); Colonia Tovar; Mérida",
        "estados": "AR DF ME",
        "ecosistema_impreso": "zona de los deslaves; grietas de los muros y a lo largo de los caminos",
        "leida": "si",
        "_pdf": PDF_MAP["meier_2006"], "_pdf_p": 1,
    },
    {
        "powo_id": powo_by_sp["Persicaria nepalensis"],
        "especie": "Persicaria nepalensis",
        "nombre_impreso": "Persicaria nepalensis (Meisn.) H.Gross",
        "categoria": "invasora",
        "obra_id": "meier_2006",
        "pagina": "1 del PDF",
        "frase_textual": "P. nepalensis es una maleza agresiva de los cultivos (especialmente en cultivos de fresa) y a lo largo de los caminos.",
        "lugar": "Parque Nacional El Ávila (Galipán, El Junquito); Colonia Tovar; Quebrada Azul y Pregonero",
        "estados": "AR DF TA",
        "ecosistema_impreso": "cultivos (especialmente en cultivos de fresa) y a lo largo de los caminos",
        "leida": "si",
        "_pdf": PDF_MAP["meier_2006"], "_pdf_p": 1,
    },
    {
        "powo_id": powo_by_sp["Poa annua"],
        "especie": "Poa annua",
        "nombre_impreso": "Poa annua L.",
        "categoria": "riesgo",
        "obra_id": "delascio_nozawa_2010",
        "pagina": "357",
        "frase_textual": "Estos taxa son exóticos a la biorregión, y dada su posible amenaza a la biodiversidad nativa como especie invasora",
        "lugar": "Parque Nacional Canaima, Roraima-tepui, Los Arenales",
        "estados": "BO",
        "ecosistema_impreso": "sustratos arenosos (cumbre de Roraima-tepui, 2700 m)",
        "leida": "si",
        "_pdf": PDF_MAP["delascio_nozawa_2010"], "_pdf_p": 1,
    },
    {
        "powo_id": powo_by_sp["Polypogon elongatus"],
        "especie": "Polypogon elongatus",
        "nombre_impreso": "Polypogon elongatus Kunth",
        "categoria": "riesgo",
        "obra_id": "delascio_nozawa_2010",
        "pagina": "357",
        "frase_textual": "Estos taxa son exóticos a la biorregión, y dada su posible amenaza a la biodiversidad nativa como especie invasora",
        "lugar": "Parque Nacional Canaima, Roraima-tepui, Los Arenales (nativa en Andes/Costa, exótica a Guayana)",
        "estados": "BO",
        "ecosistema_impreso": "suelos cenagoso-humídicos (cumbre de Roraima-tepui, 2700 m)",
        "leida": "si",
        "_pdf": PDF_MAP["delascio_nozawa_2010"], "_pdf_p": 1,
    },
    {
        "powo_id": powo_by_sp["Scaevola taccada"],
        "especie": "Scaevola taccada",
        "nombre_impreso": "Scaevola taccada (Gaertn.) Roxb.",
        "categoria": "naturalizada",
        "obra_id": "grande_nozawa_2010",
        "pagina": "33",
        "frase_textual": "En el presente artículo se reporta por primera vez la naturalización de Scaevola taccada (Goodeniaceae) en Venezuela.",
        "lugar": "Parque Nacional Morrocoy, Playa Varadero",
        "estados": "FA",
        "ecosistema_impreso": "costas arenosas (arena calcárea)",
        "leida": "si",
        "_pdf": PDF_MAP["grande_nozawa_2010"], "_pdf_p": 1,
    },
    {
        "powo_id": powo_by_sp["Eragrostis paniciformis"],
        "especie": "Eragrostis paniciformis",
        "nombre_impreso": "Eragrostis paniciformis (A. Braun) Steud.",
        "categoria": "naturalizada",
        "obra_id": "nozawa_grande_2010",
        "pagina": "81",
        "frase_textual": "La especie muestra comportamiento arvense, creciendo en lugares intervenidos expuestos al sol.",
        "lugar": "Sector San Eusebio, cerca de finca La Bravera; carretera hacia San Luis",
        "estados": "ME",
        "ecosistema_impreso": "lugares intervenidos expuestos al sol, en vegetación secundaria",
        "leida": "si",
        "_pdf": PDF_MAP["nozawa_grande_2010"], "_pdf_p": 1,
    },
    {
        "powo_id": powo_by_sp["Asystasia gangetica"],
        "especie": "Asystasia gangetica",
        "nombre_impreso": "Asystasia gangetica (L.) T. Anders. subsp. micrantha (Nees) Ensermu",
        "categoria": "naturalizada",
        "obra_id": "lujan_2011",
        "pagina": "131",
        "frase_textual": "La naturalización de esta especie exótica representa una amenaza potencial para varios cultivos y para la vegetación nativa",
        "lugar": "Finca El Pedregal, entre Guachizón y El Pinar, municipio Caracciolo Parra y Olmedo (sur del lago de Maracaibo)",
        "estados": "ME",
        "ecosistema_impreso": "plantación de cacao; bosque húmedo tropical con extensas áreas intervenidas",
        "leida": "si",
        "_pdf": PDF_MAP["lujan_2011"], "_pdf_p": 1,
    },
    {
        "powo_id": powo_by_sp["Halophila stipulacea"],
        "especie": "Halophila stipulacea",
        "nombre_impreso": "Halophila stipulacea (Forssk.) Asch.",
        "categoria": "invasora",
        "obra_id": "rodriguez_guia_2018",
        "pagina": "109",
        "frase_textual": "La especie Halophila stipulacea, considerada invasora en las costas del Caribe, fue reportada por primera vez en Venezuela en el año 2014",
        "lugar": "Laguna de Yapascua, Parque Nacional San Esteban",
        "estados": "CA",
        "ecosistema_impreso": "pradera de fanerógamas (zona más profunda e interna de la laguna)",
        "leida": "si",
        "_pdf": PDF_MAP["rodriguez_guia_2018"], "_pdf_p": 1,
    },
    {
        "powo_id": powo_by_sp["Azadirachta indica"],
        "especie": "Azadirachta indica",
        "nombre_impreso": "Azadirachta indica",
        "categoria": "invasora",
        "obra_id": "finol_2019",
        "pagina": "153",
        "frase_textual": "su alto grado de diseminación ha empezado a desplazar la vegetación autóctona de la localidad... considerándola así una planta invasora",
        "lugar": "Planicie de Maracaibo, Universidad del Zulia",
        "estados": "ZU",
        "ecosistema_impreso": "Bosque Muy Seco Tropical; vegetación xerófila secundaria",
        "leida": "si",
        "_pdf": PDF_MAP["finol_2019"], "_pdf_p": 4,
        "_verify_parts": ["su alto grado de diseminación ha empezado a desplazar la vegetación autóctona de la localidad", "considerándola así una planta invasora"],
    },
    {
        "powo_id": "60441904-2",
        "especie": "Kalanchoe × houghtonii",
        "nombre_impreso": "Kalanchoe × houghtonii",
        "categoria": "invasora",
        "obra_id": "herrando_moraira_2020",
        "pagina": "12",
        "frase_textual": "In Cerro Saroche, Venezuela, a semiarid site with a typical xeric environment composed of spiny scrubs and thorny forests, the nothospecies has spread",
        "lugar": "Cerro Saroche (y otros registros en Venezuela desde 1979-1984)",
        "estados": "LA",
        "ecosistema_impreso": "semiarid site with a typical xeric environment composed of spiny scrubs and thorny forests",
        "leida": "si",
        "_pdf": PDF_MAP["herrando_moraira_2020"], "_pdf_p": 12,
    },
    {
        "powo_id": powo_by_sp["Halophila stipulacea"],
        "especie": "Halophila stipulacea",
        "nombre_impreso": "Halophila stipulacea",
        "categoria": "invasora",
        "obra_id": "figueroa_brante_2020",
        "pagina": "7",
        "frase_textual": "Tracheophyta Halophila stipulacea Invasora IV, V",
        "lugar": "Ecorregiones marinas IV y V de Venezuela",
        "estados": "",
        "ecosistema_impreso": "",
        "leida": "si",
        "_pdf": PDF_MAP["figueroa_brante_2020"], "_pdf_p": 7,
        "_verify_parts": ["Halophila stipulacea", "Invasora", "IV, V"],
    },
    {
        "powo_id": powo_by_sp["Crotalaria lanceolata"],
        "especie": "Crotalaria lanceolata",
        "nombre_impreso": "Crotalaria lanceolata E. Mey.",
        "categoria": "invasora",
        "obra_id": "bello_pulido_2022",
        "pagina": "5",
        "frase_textual": "Se presenta el primer registro de la especie invasora Crotalaria lanceolata para el estado Sucre.",
        "lugar": "Barbacoas y Nurucual, linderos del Parque Nacional Mochima",
        "estados": "SU",
        "ecosistema_impreso": "vegetación secundaria; sabanas de pendientes",
        "leida": "si",
        "_pdf": PDF_MAP["bello_pulido_2022"], "_pdf_p": 1,
    },
    {
        "powo_id": powo_by_sp["Azadirachta indica"],
        "especie": "Azadirachta indica",
        "nombre_impreso": "Azadirachta indica",
        "categoria": "invasora",
        "obra_id": "vera_2022",
        "pagina": "276",
        "frase_textual": "Azadirachta indica y Cenchrus ciliaris mostraron conjuntamente los valores más elevados... lo cual se relaciona con su capacidad invasora y de especies naturalizadas",
        "lugar": "Ciudad Universitaria «Antonio Borjas Romero», Universidad del Zulia, Maracaibo",
        "estados": "ZU",
        "ecosistema_impreso": "Bosque muy seco tropical; matorral xerófilo secundario",
        "leida": "si",
        "_pdf": PDF_MAP["vera_2022"], "_pdf_p": 2,
        "_verify_parts": ["Azadirachta indica y Cenchrus ciliaris mostraron conjuntamente los valores más elevados", "lo cual se relaciona con su capacidad invasora y de especies naturalizadas"],
    },
    {
        "powo_id": powo_by_sp["Cenchrus ciliaris"],
        "especie": "Cenchrus ciliaris",
        "nombre_impreso": "Cenchrus ciliaris",
        "categoria": "invasora",
        "obra_id": "vera_2022",
        "pagina": "276",
        "frase_textual": "Azadirachta indica y Cenchrus ciliaris mostraron conjuntamente los valores más elevados... lo cual se relaciona con su capacidad invasora y de especies naturalizadas",
        "lugar": "Ciudad Universitaria «Antonio Borjas Romero», Universidad del Zulia, Maracaibo",
        "estados": "ZU",
        "ecosistema_impreso": "Bosque muy seco tropical; matorral xerófilo secundario",
        "leida": "si",
        "_pdf": PDF_MAP["vera_2022"], "_pdf_p": 2,
        "_verify_parts": ["Azadirachta indica y Cenchrus ciliaris mostraron conjuntamente los valores más elevados", "lo cual se relaciona con su capacidad invasora y de especies naturalizadas"],
    },
    {
        "powo_id": powo_by_sp["Halophila stipulacea"],
        "especie": "Halophila stipulacea",
        "nombre_impreso": "Halophila stipulacea (Forsskål) Ascherson 1867",
        "categoria": "invasora",
        "obra_id": "barrios_montilla_2026",
        "pagina": "22",
        "frase_textual": "una pradera extensa y de crecimiento denso de este pasto marino exótico... Esta especie invasora se caracteriza por su alta resiliencia",
        "lugar": "Bahía de Cata, Municipio Costa de Oro",
        "estados": "AR",
        "ecosistema_impreso": "fondos arenosos (playa de alta energía)",
        "leida": "si",
        "_pdf": PDF_MAP["barrios_montilla_2026"], "_pdf_p": 1,
        "_verify_parts": ["una pradera extensa y de crecimiento denso de este pasto marino exótico", "Esta especie invasora se caracteriza por su alta resiliencia"],
    },
    {
        "powo_id": powo_by_sp["Halophila stipulacea"],
        "especie": "Halophila stipulacea",
        "nombre_impreso": "Halophila stipulacea",
        "categoria": "invasora",
        "obra_id": "rodriguez_guia_2026",
        "pagina": "125",
        "frase_textual": "una mayor disponibilidad de recursos y complejidad física para el bentos, que la especie invasora H. stipulacea.",
        "lugar": "Ensenada de Yapascua, Parque Nacional San Esteban",
        "estados": "CA",
        "ecosistema_impreso": "pradera de pastos marinos",
        "leida": "si",
        "_pdf": PDF_MAP["rodriguez_guia_2026"], "_pdf_p": 1,
    },
    # --- Flora de los Llanos (Duno de Stefano et al. 2007): exotic/introduced + Eichhornia crassipes explicitly called invasora/naturalizada ---
    {
        "powo_id": powo_by_sp["Eleusine indica"],
        "especie": "Eleusine indica",
        "nombre_impreso": "Eleusine indica (L.) Gaertn.",
        "categoria": "invasora",
        "obra_id": "duno_de_stefano_2007",
        "pagina": "299",
        "frase_textual": "Nativa de la India, a veces invasora.",
        "lugar": "Llanos de Venezuela",
        "estados": "AN AP BA GU MO PO",
        "ecosistema_impreso": "Bosques caducifolios, bancos de sabana",
        "leida": "si",
        "_pdf": PDF_MAP["duno_de_stefano_2007_p299"], "_pdf_p": 85,
    },
    {
        "powo_id": powo_by_sp["Pontederia crassipes"],
        "especie": "Pontederia crassipes",
        "nombre_impreso": "Eichhornia crassipes (Mart.) Solms",
        "categoria": "invasora",
        "obra_id": "duno_de_stefano_2007",
        "pagina": "323",
        "frase_textual": "Frecuentemente escapada de cultivo, siendo una de las plantas acuáticas con mayor capacidad invasora de los trópicos.",
        "lugar": "Llanos de Venezuela (nativa según POWO; el estatus no cambia)",
        "estados": "AN AP BA CO GU MO PO TA",
        "ecosistema_impreso": "Esteros, lagunas, represa y aguas estancadas",
        "leida": "si",
        "_pdf": PDF_MAP["duno_de_stefano_2007_p323"], "_pdf_p": 109,
    },
    {
        "powo_id": powo_by_sp["Cucumis melo"],
        "especie": "Cucumis melo",
        "nombre_impreso": "Cucumis melo L.",
        "categoria": "invasora",
        "obra_id": "duno_de_stefano_2007",
        "pagina": "453",
        "frase_textual": "Introducida y ampliamente cultivada por sus frutos comestibles; ocasionalmente invasora.",
        "lugar": "Llanos de Venezuela",
        "estados": "AP BA CO GU MO PO TA",
        "ecosistema_impreso": "Asentamientos humanos, lugares intervenidos y lugares cultitivados",
        "leida": "si",
        "_pdf": PDF_MAP["duno_de_stefano_2007_p453"], "_pdf_p": 43,
    },
    {
        "powo_id": powo_by_sp["Momordica charantia"],
        "especie": "Momordica charantia",
        "nombre_impreso": "Momordica charantia L.",
        "categoria": "invasora",
        "obra_id": "duno_de_stefano_2007",
        "pagina": "455",
        "frase_textual": "Nativa de África y ampliamente distribuida en los trópicos de todo el mundo; cultivada por sus frutos dulces y jugosos; invasora.",
        "lugar": "Llanos de Venezuela",
        "estados": "AN AP BA CO GU MO TA",
        "ecosistema_impreso": "Bosques y lugares intervenidos",
        "leida": "si",
        "_pdf": PDF_MAP["duno_de_stefano_2007_p455"], "_pdf_p": 45,
    },
    {
        "powo_id": powo_by_sp["Phyllanthus urinaria"],
        "especie": "Phyllanthus urinaria",
        "nombre_impreso": "Phyllanthus urinaria L.",
        "categoria": "invasora",
        "obra_id": "duno_de_stefano_2007",
        "pagina": "476",
        "frase_textual": "Invasora nativa de Asia tropical, ampliamente distribuida en el Neotrópico.",
        "lugar": "Llanos de Venezuela",
        "estados": "PO",
        "ecosistema_impreso": "Vegetación secundaria y asentamientos humanos",
        "leida": "si",
        "_pdf": PDF_MAP["duno_de_stefano_2007_p476"], "_pdf_p": 20,
    },
    {
        "powo_id": powo_by_sp["Ricinus communis"],
        "especie": "Ricinus communis",
        "nombre_impreso": "Ricinus communis L.",
        "categoria": "invasora",
        "obra_id": "duno_de_stefano_2007",
        "pagina": "477",
        "frase_textual": "Nativa de África o India tropical; ampliamente naturalizada en los trópicos y subtrópicos; invasora.",
        "lugar": "Llanos de Venezuela",
        "estados": "AN AP BA PO",
        "ecosistema_impreso": "Lugares intervenidos",
        "leida": "si",
        "_pdf": PDF_MAP["duno_de_stefano_2007_p477"], "_pdf_p": 21,
    },
    {
        "powo_id": powo_by_sp["Plantago major"],
        "especie": "Plantago major",
        "nombre_impreso": "Plantago major L.",
        "categoria": "invasora",
        "obra_id": "duno_de_stefano_2007",
        "pagina": "624",
        "frase_textual": "Planta cosmopolita; a veces cultivada como medicinal... invasora.",
        "lugar": "Llanos de Venezuela",
        "estados": "BA CO MO PO",
        "ecosistema_impreso": "Lugares intervenidos, asentamientos humanos",
        "leida": "si",
        "_pdf": PDF_MAP["duno_de_stefano_2007_p624"], "_pdf_p": 22,
        "_verify_parts": ["Planta cosmopolita; a veces cultivada como medicinal", "invasora."],
    },
    {
        "powo_id": powo_by_sp["Portulaca grandiflora"],
        "especie": "Portulaca grandiflora",
        "nombre_impreso": "Portulaca grandiflora Hook.",
        "categoria": "naturalizada",
        "obra_id": "duno_de_stefano_2007",
        "pagina": "632",
        "frase_textual": "introducida y cultivada como ornamental por sus hermosas flores, a veces escapada de cultivo y naturalizada.",
        "lugar": "Llanos de Venezuela",
        "estados": "AP",
        "ecosistema_impreso": "Cerca de asentamientos humanos y lugares intervenidos",
        "leida": "si",
        "_pdf": PDF_MAP["duno_de_stefano_2007_p632"], "_pdf_p": 30,
    },
    {
        "powo_id": powo_by_sp["Portulaca oleracea"],
        "especie": "Portulaca oleracea",
        "nombre_impreso": "Portulaca oleracea L.",
        "categoria": "invasora",
        "obra_id": "duno_de_stefano_2007",
        "pagina": "632",
        "frase_textual": "Nativa del Viejo Mundo e introducida en el Nuevo Mundo... ocasionalmente invasora.",
        "lugar": "Llanos de Venezuela",
        "estados": "AN AP BA CO GU MO PO",
        "ecosistema_impreso": "Bancos de ríos, sabanas, lugares intervenidos, lugares cultivados, márgenes de caminos y asentamientos humanos",
        "leida": "si",
        "_pdf": PDF_MAP["duno_de_stefano_2007_p632"], "_pdf_p": 30,
        "_verify_parts": ["Nativa del Viejo Mundo e introducida en el Nuevo Mundo", "ocasionalmente invasora."],
    },
]

print("\n=== VERIFYING 100% OF invasoras.csv QUOTES AGAINST ACTUAL PDF PAGES ===")
INV_COLS = ["powo_id", "especie", "nombre_impreso", "categoria", "obra_id", "pagina", "frase_textual", "lugar", "estados", "ecosistema_impreso", "leida"]
obras_leidas = {o["obra_id"] for o in OBRAS if o["leida"] == "si"}

for idx, row in enumerate(INV_RAW, 1):
    # Check rules
    assert row["obra_id"] in obras_leidas, f"Row {idx}: obra not read!"
    assert "VA" not in row["estados"].split(), f"Row {idx}: VA found in estados!"
    wc = len(row["frase_textual"].split())
    assert wc < 25, f"Row {idx} ({row['especie']}): quote has {wc} words (>=25)!"
    doc = pymupdf.open(row["_pdf"])
    page_txt = norm_text(doc[row["_pdf_p"] - 1].get_text())
    doc.close()
    parts = row.get("_verify_parts") or [row["frase_textual"]]
    for pt in parts:
        npt = norm_text(pt)
        if npt not in page_txt:
            raise AssertionError(f"Row {idx} ({row['especie']} / {row['obra_id']} p.{row['_pdf_p']}): NOT FOUND IN PDF!\n  Wanted: {npt}\n  Page sample: {page_txt[:500]}")
    print(f"  OK [{idx:2d}] {row['especie']:24s} | {row['obra_id']:22s} | {row['categoria']:12s} | {wc:2d}w | p.{row['pagina']}")

inv_path = OUT / "invasoras.csv"
with open(inv_path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=INV_COLS)
    w.writeheader()
    for row in INV_RAW:
        w.writerow({c: row[c] for c in INV_COLS})

# ============================================================================
# 3. BUILD altas.csv (every specimen of absent candidates with verbatim label + silvestre/cultivado/no lo dice)
# ============================================================================
POWO_ABSENT = {
    "Kalanchoe × houghtonii": ("60441904-2", "i (introducida en VEN)"),
    "Salsola tragus": ("307757-2", "ausente"),
    "Acacia mangium": ("470839-1", "ausente"),
    "Vachellia nilotica": ("77089275-1", "ausente"),
    "Albizia procera": ("473360-1", "ausente"),
    "Psidium cattleianum": ("600760-1", "ausente"),  # WCVP accepted spelling: Psidium cattleyanum
    "Solanum nigrum": ("30048260-2", "ausente"),
    "Typha latifolia": ("836870-1", "ausente"),
    "Typha angustifolia": ("259280-2", "ausente"),
}

def classify_origin(sp_name: str, lbl: str) -> str:
    low = lbl.lower()
    if any(k in low for k in ["sembradío", "sembradio", "sembrado en un jardín", "jardín botánico", "jardin botanico", "cultivada en", "vivero", "arboreto"]):
        return "cultivado"
    if any(k in low for k in ["en campos cultivados o tierras preparadas para cultivo", "escapada de cultivo", "along mountain trail", "en moving stones", "in moving stones", "paramo de piedras blancas", "zona inundada", "orilla de la carretera", "terrenos muy alterados", "espinares", "cardonal"]):
        return "silvestre"
    return "no lo dice"

ALTAS_ROWS = []
for key in ["Kalanchoe × houghtonii", "Salsola tragus", "Acacia mangium", "Vachellia nilotica", "Albizia procera", "Psidium cattleianum", "Solanum nigrum", "Typha latifolia", "Typha angustifolia"]:
    d = gbif_altas[key]
    acc_name = "Psidium cattleyanum" if key == "Psidium cattleianum" else key
    pid, wven = POWO_ABSENT[key]
    for s in d["specimens"]:
        lbl_parts = []
        for fld in ["stateProvince", "locality", "verbatimLocality", "habitat", "occurrenceRemarks", "establishmentMeans"]:
            v = (s.get(fld) or "").strip()
            if v and v not in lbl_parts:
                lbl_parts.append(v)
        lbl = " | ".join(lbl_parts)
        orig = classify_origin(acc_name, lbl)
        if acc_name == "Kalanchoe × houghtonii":
            nota = "Secuencia GenBank referida al ejemplar NY-02859233 (1980); además Herrando-Moraira et al. (2020) reasignan a esta especie las poblaciones invasoras de Cerro Saroche (Lara) previamente determinadas como K. daigremontiana (p. ej. IVIC 25393). WCVP la da introducida en VEN."
        elif acc_name == "Salsola tragus":
            nota = "Determinada como Salsola kali var. tenuifolia Tausch (sinónimo de Salsola tragus L. en WCVP); maleza en campos cultivados de Quíbor (Lara). Los 3 registros son duplicados de Ángel Fernández 11959."
        elif acc_name == "Acacia mangium":
            nota = "4 de los 7 ejemplares IVIC son explícitamente cultivados (2 de «Sembradío de acacias» en Uverito, 1 del Jardín Botánico del Orinoco, 1 «Sembrado en un jardín de una casa»); los otros 3 no indican si son silvestres o plantados."
        elif acc_name == "Vachellia nilotica":
            nota = "2 colectas recientes de IVIC en Isla Testigo Grande (Archipiélago Los Testigos, DE); la etiqueta no indica si son silvestres o cultivadas."
        elif acc_name == "Albizia procera":
            nota = "Único ejemplar preservado en GBIF VE: Linden s.n. sin fecha y localidad «S.L.» (sin localidad venezolana verificable). Marcada Invasive en GRIIS."
        elif acc_name == "Psidium cattleyanum":
            nota = "2 colectas históricas de Caracas (1913 y 1921, US); la etiqueta no indica si son cultivadas o silvestres."
        elif acc_name == "Solanum nigrum":
            nota = "12 ejemplares en GBIF VE (IVIC, US, MNHN, ESA); requiere revisión taxonómica por frecuente confusión histórica con Solanum americanum en el Neotrópico."
        else:
            nota = "Requiere revisión taxonómica por posible confusión con Typha domingensis en Venezuela."
        ALTAS_ROWS.append({
            "powo_id": pid,
            "especie_wcvp": acc_name,
            "wcvp_ven": wven,
            "gbif_id": s["gbifID"],
            "url_gbif": s["url"],
            "institucion": s["institutionCode"],
            "catalogo": s["catalogNumber"],
            "nombre_en_gbif": s["scientificName"],
            "colector": s["recordedBy"],
            "numero": s["recordNumber"],
            "fecha": s["eventDate"],
            "estado_gbif": s["stateProvince"],
            "etiqueta_textual": lbl,
            "condicion_etiqueta": orig,
            "obs_ciudadanas_gbif_ve": d["human_obs_count"],
            "nota": nota,
        })

altas_path = OUT / "altas.csv"
with open(altas_path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(ALTAS_ROWS[0].keys()))
    w.writeheader()
    w.writerows(ALTAS_ROWS)
print(f"\naltas.csv: {len(ALTAS_ROWS)} specimen rows across {len(POWO_ABSENT)} absent taxa")
print("  condicion_etiqueta:", dict(Counter(r["condicion_etiqueta"] for r in ALTAS_ROWS)))

# ============================================================================
# 4. BUILD pendientes.csv (species without read-work evidence in invasoras.csv + works needed)
# ============================================================================
PEND_ROWS = [
    ("Melinis minutiflora", powo_by_sp["Melinis minutiflora"], "baruch_et_al_1985|baruch_1996|barger_et_al_2003|baruch_jackson_2005|lopes_et_al_2023|grande_allende_2021", "Artículos cerrados (Springer/Elsevier/Wiley); no leídos."),
    ("Hyparrhenia rufa", powo_by_sp["Hyparrhenia rufa"], "baruch_et_al_1985|baruch_1996|baruch_jackson_2005|lopes_et_al_2023|grande_allende_2021", "Artículos cerrados (Springer/Elsevier/Wiley); no leídos."),
    ("Megathyrsus maximus", powo_by_sp["Megathyrsus maximus"], "baruch_1996|ojasti_2001|lopes_et_al_2023|grande_allende_2021", "Obras cerradas o sin copia PDF local; no leídas."),
    ("Urochloa eminii", powo_by_sp["Urochloa eminii"], "baruch_1996|lopes_et_al_2023|grande_allende_2021", "Obras cerradas; Rojas-Sandoval/Salgado-Negret (2022) descartada por ser de la Orinoquia colombiana."),
    ("Urochloa mutica", powo_by_sp["Urochloa mutica"], "ojasti_2001|grande_allende_2021", "Solo en GRIIS (Alien); falta leer Ojasti (2001) o Grande Allende (2021)."),
    ("Urochloa brizantha", powo_by_sp["Urochloa brizantha"], "lopes_et_al_2023|grande_allende_2021", "Obras cerradas; sin lectura de evidencia específica en Venezuela."),
    ("Stapelia gigantea", powo_by_sp["Stapelia gigantea"], "herrera_nassar_2009|herrera_et_al_2016a|grande_allende_2021", "Artículos cerrados de Elsevier (PN Cerro Saroche, Lara); no leídos."),
    ("Kalanchoe daigremontiana", powo_by_sp["Kalanchoe daigremontiana"], "herrera_nassar_2009|herrera_et_al_2012|herrera_et_al_2016a|herrera_et_al_2018", "Herrando-Moraira et al. (2020, leída) aclaran que las poblaciones invasoras de Cerro Saroche corresponden a K. × houghtonii; falta verificar si existe invasión de K. daigremontiana s. str. en Venezuela."),
    ("Rumex acetosella", powo_by_sp["Rumex acetosella"], "llambi_et_al_2003|llambi_et_al_2018|grande_allende_2021", "Artículos cerrados (BioOne/Elsevier/Wiley) sobre páramos de Mérida; no leídos."),
    ("Cenchrus clandestinus", powo_by_sp["Cenchrus clandestinus"], "ojasti_2001|grande_allende_2021|herrera_et_al_2016_manual", "Ya marcada Invasive en GRIIS; falta leer obra venezolana que documente invasión."),
    ("Calotropis procera", powo_by_sp["Calotropis procera"], "ojasti_2001|grande_allende_2021", "Ya marcada Invasive en GRIIS; falta leer obra venezolana."),
    ("Albizia lebbeck", powo_by_sp["Albizia lebbeck"], "ojasti_2001|grande_allende_2021", "Ya marcada Invasive en GRIIS; falta leer obra venezolana."),
    ("Cyperus rotundus", powo_by_sp["Cyperus rotundus"], "ojasti_2001|grande_allende_2021", "Ya marcada Invasive en GRIIS; falta leer obra venezolana."),
    ("Murdannia nudiflora", powo_by_sp["Murdannia nudiflora"], "grande_allende_2021", "Ya marcada Invasive en GRIIS; falta leer obra venezolana."),
    ("Pinus halepensis", powo_by_sp["Pinus halepensis"], "grande_allende_2021", "Ya marcada Invasive en GRIIS; falta leer obra venezolana."),
    ("Psidium guajava", powo_by_sp["Psidium guajava"], "grande_allende_2021", "Ya marcada Invasive en GRIIS; falta leer obra venezolana."),
    ("Rottboellia cochinchinensis", powo_by_sp["Rottboellia cochinchinensis"], "ojasti_2001|grande_allende_2021", "Ya marcada Invasive en GRIIS; falta leer obra venezolana."),
    ("Rumex obtusifolius", powo_by_sp["Rumex obtusifolius"], "grande_allende_2021", "Ya marcada Invasive en GRIIS; falta leer obra venezolana."),
    ("Leucaena leucocephala", powo_by_sp["Leucaena leucocephala"], "ojasti_2001|herrera_et_al_2016_manual|grande_allende_2021", "Obras no leídas; en GRIIS solo figura como Alien."),
    ("Syzygium jambos", powo_by_sp["Syzygium jambos"], "ojasti_2001|herrera_et_al_2016_manual|grande_allende_2021", "Obras no leídas; no figura en GRIIS."),
    ("Spathodea campanulata", powo_by_sp["Spathodea campanulata"], "ojasti_2001|herrera_et_al_2016_manual|grande_allende_2021", "Obras no leídas; en GRIIS solo figura como Alien."),
    ("Hedychium coronarium", powo_by_sp["Hedychium coronarium"], "ojasti_2001|herrera_et_al_2016_manual|grande_allende_2021", "Obras no leídas; no figura en GRIIS."),
    ("Morus alba", powo_by_sp["Morus alba"], "aguas_et_al_2012", "Análisis de riesgo I3N publicado en Bioinvasiones 2(2): 12-22; falta conseguir el PDF."),
    ("Acacia mangium", "470839-1", "grande_allende_2021", "Ausente de flora.json; 4 de 7 ejemplares IVIC son cultivados y 3 no especifican condición; Koutika & Richardson (2019) solo citan plantaciones en los años 80 en Venezuela."),
    ("Pinus caribaea", powo_by_sp["Pinus caribaea"], "ojasti_2001|grande_allende_2021", "Falta obra leída que documente escape o invasión en Venezuela."),
    ("Cenchrus purpureus", powo_by_sp["Cenchrus purpureus"], "ojasti_2001|grande_allende_2021", "Descartada Salgado-Negret et al. (2022) por ser de Colombia; falta obra venezolana leída."),
    ("Cynodon dactylon", powo_by_sp["Cynodon dactylon"], "ojasti_2001|grande_allende_2021", "Descartada Salgado-Negret et al. (2022) por ser de Colombia; falta obra venezolana leída."),
    ("Bambusa vulgaris", powo_by_sp["Bambusa vulgaris"], "ojasti_2001|grande_allende_2021", "Descartada Salgado-Negret et al. (2022) por ser de Colombia; falta obra venezolana leída."),
    ("Elaeis guineensis", powo_by_sp["Elaeis guineensis"], "ojasti_2001|grande_allende_2021", "Descartada Salgado-Negret et al. (2022) por ser de Colombia; falta obra venezolana leída."),
    ("Ischaemum rugosum", powo_by_sp["Ischaemum rugosum"], "ojasti_2001|grande_allende_2021", "Descartada Salgado-Negret et al. (2022) por ser de Colombia; falta obra venezolana leída."),
    ("Tithonia diversifolia", powo_by_sp["Tithonia diversifolia"], "grande_allende_2021", "Descartada Salgado-Negret et al. (2022) por ser de Colombia; falta obra venezolana leída."),
    ("Trifolium repens", powo_by_sp["Trifolium repens"], "grande_allende_2021", "Descartada Salgado-Negret et al. (2022) (solo aparecía en una referencia bibliográfica); falta obra venezolana leída."),
    ("Dracaena trifasciata", powo_by_sp["Dracaena trifasciata"], "ojasti_2001|grande_allende_2021", "Falta obra venezolana leída que documente naturalización o invasión."),
    ("Halophila stipulacea (primer registro VA y Los Roques DE)", powo_by_sp["Halophila stipulacea"], "vera_et_al_2014|bello_pulido_2024", "Ya documentada en invasoras.csv para CA, AR y DF/CA por 4 obras leídas; faltan PDFs de Vera et al. (2014, Vargas/DF) y Bello-Pulido et al. (2024, Los Roques/DE)."),
    ("Especies exóticas de Roraima-tepui (13 spp.)", "", "safont_et_al_2014|rull_et_al_2016", "Poa annua y Polypogon elongatus ya respaldadas por Delascio Chitty & Nozawa (2010, leída); falta PDF de Safont et al. (2014) para las 11 exóticas restantes de la cumbre."),
]

pend_path = OUT / "pendientes.csv"
with open(pend_path, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["especie", "powo_id", "obras_por_conseguir", "motivo"])
    w.writerows(PEND_ROWS)
print(f"pendientes.csv: {len(PEND_ROWS)} rows")

# ============================================================================
# 5. MANDATORY 20-ROW RANDOM VERIFICATION AUDIT (re-opening original sources!)
# ============================================================================
rng = random.Random(20261219)
# Sample 20 random rows from invasoras.csv (25 rows total -> 20 random rows!)
sample_indices = sorted(rng.sample(range(len(INV_RAW)), 20))
audit_lines = []
failures = 0
for idx in sample_indices:
    r = INV_RAW[idx]
    doc = pymupdf.open(r["_pdf"])
    raw_pg = doc[r["_pdf_p"] - 1].get_text()
    doc.close()
    norm_pg = norm_text(raw_pg)
    parts = r.get("_verify_parts") or [r["frase_textual"]]
    ok = all(norm_text(p) in norm_pg for p in parts)
    # Grab a short live snippet around the match
    first_pt = norm_text(parts[0])
    pos = norm_pg.find(first_pt)
    snippet = norm_pg[max(0, pos - 20):pos + len(first_pt) + 30] if pos >= 0 else "NO ENCONTRADO"
    if not ok:
        failures += 1
    audit_lines.append({
        "fila_csv": idx + 2,  # 1-indexed including header
        "especie": r["especie"],
        "obra_id": r["obra_id"],
        "pagina": r["pagina"],
        "archivo_fuente": r["_pdf"].name,
        "extracto_fuente": snippet[:130],
        "coincide": "SI" if ok else "NO",
    })

(OUT / "auditoria_20_aleatorias.json").write_text(json.dumps({"failures": failures, "sample": audit_lines}, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\n=== 20-ROW RANDOM VERIFICATION AUDIT: {20 - failures}/20 COINCIDEN (failures={failures}) ===")
for a in audit_lines:
    print(f"  fila {a['fila_csv']:2d} | {a['especie']:22s} | {a['obra_id']:22s} | p.{a['pagina']:9s} | {a['coincide']}")
