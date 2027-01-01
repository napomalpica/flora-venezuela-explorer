// =============================================================================
// Configuración central del Explorador.
// Todo lo que describe fuentes, evidencias, capas y categorías vive aquí.
// Añadir una nueva fuente de evidencia = añadir una entrada a EVIDENCE y
// proveer su resolución en evidence.js (resolvers). La UI (insignias, filtros,
// contadores, leyendas, exportación) se genera a partir de este registro y de
// los datos reales: un tipo sin registros en el área no se muestra.
// =============================================================================

// Techo de altitud del país (m); el mismo valor que scripts/territorio.py → TECHO_ALTITUD_M (control C9)
export const TECHO_ALTITUD_M = 5000;

// Carpeta de datos del portal (docs/data). En la página publicada se redefine
// con window.FLORA_PORTAL_DATA antes de cargar los módulos.
export const PORTAL = (typeof window !== "undefined" && window.FLORA_PORTAL_DATA) || "../data/";

// ---------------------------------------------------------------------------
// Referencias bibliográficas de las fuentes principales. Es la ÚNICA fuente de
// verdad para nombrarlas y citarlas en la interfaz. Estilo botánico (el de Acta Bot.
// Venez. y Ernstia; decisión del autor, 2026-12-06), definido en scripts/citas.py:
//   «Apellido, I., I. Apellido & I. Apellido. Año. Título. Abrev. Revista Vol(núm): pp.»
//   nombre   : nombre correcto de la obra o base de datos
//   sigla    : sigla habitual (opcional), «WCVP»
//   corta    : cita narrativa, «Hokche et al. (2008)»
//   completa : referencia completa (listas de referencias)
// Usar las funciones refCite / refParen / refName / refFull en vez de escribir
// el nombre o la cita a mano. Las obras regionales se citan desde data/obras.json
// (data-curacion/citas_obras.csv). No añadir datos (páginas, ISBN, DOI) que no se
// hayan verificado.
// ---------------------------------------------------------------------------
export const REFS = {
  catalogo: {
    nombre: "Nuevo Catálogo de la Flora Vascular de Venezuela",
    corta: "Hokche et al. (2008)",
    completa: "Hokche, O., P. E. Berry & O. Huber (eds.). 2008. Nuevo catálogo de la flora vascular de Venezuela. Fundación Instituto Botánico de Venezuela Dr. Tobías Lasser, Caracas. 859 pp.",
  },
  // WCVP: se citan por separado el artículo metodológico (Govaerts et al. 2021) y la
  // base de datos de Kew (Govaerts 2026; DOI 10.34885/egs6-cp24, verificado por el autor).
  wcvp: {
    nombre: "World Checklist of Vascular Plants", sigla: "WCVP",
    corta: "Govaerts et al. (2021)",
    completa: "Govaerts, R., E. Nic Lughadha, N. Black, R. Turner & A. Paton. 2021. The World Checklist of Vascular Plants, a continuously updated resource for exploring global plant diversity. Sci. Data 8: 215. https://doi.org/10.1038/s41597-021-00997-6",
  },
  wcvpDatos: {
    nombre: "WCVP: World Checklist of Vascular Plants (base de datos)",
    corta: "Govaerts (2026)",
    completa: "Govaerts, R. (ed.). 2026. WCVP: World Checklist of Vascular Plants. Royal Botanic Gardens, Kew. https://doi.org/10.34885/egs6-cp24",
  },
  // Grupos de plantas (scripts/grupos_plantas.py): APG IV para las plantas con flores, PPG I para helechos y licófitos
  apg4: {
    nombre: "Angiosperm Phylogeny Group IV", sigla: "APG IV",
    corta: "APG IV (2016)",
    completa: "APG IV (The Angiosperm Phylogeny Group). 2016. An update of the Angiosperm Phylogeny Group classification for the orders and families of flowering plants: APG IV. Bot. J. Linn. Soc. 181(1): 1-20. https://doi.org/10.1111/boj.12385",
  },
  apg5: {
    nombre: "Angiosperm Phylogeny Group V", sigla: "APG V",
    corta: "APG V (2026)",
    completa: "APG V (The Angiosperm Phylogeny Group). 2026. Large-scale nuclear and plastid phylogenomic analyses inform an updated Angiosperm Phylogeny Group classification: APG V. J. Syst. Evol. 64(5): 845-874. https://doi.org/10.1111/jse.70096",
  },
  ppg1: {
    nombre: "Pteridophyte Phylogeny Group I", sigla: "PPG I",
    corta: "PPG I (2016)",
    completa: "PPG I (Pteridophyte Phylogeny Group). 2016. A community-derived classification for extant lycophytes and ferns. J. Syst. Evol. 54(6): 563-603. https://doi.org/10.1111/jse.12229",
  },
  powo: {
    nombre: "Plants of the World Online", sigla: "POWO",
    corta: "POWO (2026)",
    completa: "POWO. 2026. Plants of the World Online. Facilitated by the Royal Botanic Gardens, Kew. https://powo.science.kew.org/",
  },
  gbif: {
    nombre: "Global Biodiversity Information Facility", sigla: "GBIF",
    corta: "GBIF.org (2026)",
    // DOI verificado en la API de GBIF: corresponde a la descarga 0007594-261118162104854 (22-11-2026)
    completa: "GBIF.org. 2026. GBIF Occurrence Download, 22 de noviembre de 2026 (especímenes de herbario de Venezuela). https://doi.org/10.15468/dl.ap459n",
  },
  pterido: {
    nombre: "PteridoPortal",
    corta: "PteridoPortal (2026)",
    completa: "PteridoPortal. 2026. Pteridological Collections Consortium: occurrence dataset for Venezuela. Symbiota. https://pteridoportal.org/portal (consultado: 23 de noviembre de 2026).",
  },
  pteridoArticulo: {
    nombre: "The PteridoPortal (artículo descriptivo del portal)",
    corta: "Rothfels et al. (2025)",
    completa: "Rothfels, C. J., J. Lee, M. A. Sundue et al. 2025. The PteridoPortal: a publicly accessible collection of over three million records of extant and extinct pteridophytes. Appl. Plant Sci. 13(2): e70003. https://doi.org/10.1002/aps3.70003",
  },
  libroRojo: {
    nombre: "Libro Rojo de la Flora Venezolana, 2.ª edición",
    corta: "Huérfano et al. (2020)",
    completa: "Huérfano, A., I. Fedón & J. Mostacero (eds.). 2020. Libro rojo de la flora venezolana. Segunda edición. Instituto Experimental Jardín Botánico, Universidad Central de Venezuela, Caracas. Publicación electrónica. ISBN 978-980-18-1409-2.",
  },
  libroRojo2003: {
    nombre: "Libro Rojo de la Flora Venezolana, 1.ª edición",
    corta: "Llamozas et al. (2003)",
    completa: "Llamozas, S., R. Duno de Stefano, W. Meier, R. Riina, F. Stauffer, G. Aymard, O. Huber & R. Ortiz. 2003. Libro rojo de la flora venezolana. Provita, Fundación Polar y Fundación Instituto Botánico de Venezuela Dr. Tobías Lasser, Caracas. ISBN 980-6355-03-2.",
  },
  // Año, versión, DOI y fecha de descarga salen de la cita del eml.xml de la copia de la
  // UICN en GBIF (flora.json → meta.iucn_lista, build_web_data.py → leer_cita_iucn):
  // al cargar una versión nueva, la cita cambia sola. Se rellenan con rellenarCita().
  iucn: {
    nombre: "Lista Roja de Especies Amenazadas de la UICN",
    corta: "IUCN ({iucn_anio})",
    completa: "IUCN. {iucn_anio}. The IUCN Red List of Threatened Species. Version {iucn_lista_version}. https://www.iucnredlist.org. https://doi.org/{iucn_doi} (copia en GBIF.org; datos descargados: {iucn_fecha}).",
  },
  arbolesEndemicos: {
    nombre: "Lista roja de los árboles endémicos de Venezuela",
    corta: "Provita & BGCI (2022)",
    completa: "Provita & Botanic Gardens Conservation International (BGCI). 2022. Lista roja de los árboles endémicos de Venezuela (versión 1.17). Checklist dataset. Provita. https://doi.org/10.15468/vfkuxf (consultado en GBIF.org; licencia CC BY 4.0).",
  },
  // Listas nacionales de los países vecinos: solo cita de apoyo en la nota de endemismo
  // (scripts/listas_paises_vecinos.py). Año, versión, DOI y fecha de descarga salen del eml.xml
  // de cada lista (flora.json → meta.listas_vecinas) y se rellenan con rellenarCita().
  paisCO: {
    nombre: "Catálogo de Plantas y Líquenes de Colombia",
    corta: "Bernal et al. ({co_anio})",
    completa: "Bernal, R., S. R. Gradstein & M. Celis (eds.). {co_anio}. Catálogo de plantas y líquenes de Colombia. Versión {co_version}. Universidad Nacional de Colombia. Checklist dataset. https://doi.org/{co_doi} (copia en ChecklistBank; datos descargados: {co_fecha}).",
  },
  paisBR: {
    nombre: "Flora e Funga do Brasil: Lista Oficial",
    corta: "Flora e Funga do Brasil ({br_anio})",
    completa: "Flora e Funga do Brasil. {br_anio}. Flora e Funga do Brasil: Lista Oficial (versión del {br_version}). Instituto de Pesquisas Jardim Botânico do Rio de Janeiro. Checklist dataset. https://doi.org/{br_doi} (datos descargados: {br_fecha}).",
  },
  // GRIIS Venezuela: especies exóticas e invasoras, fuente aparte (scripts/griis_venezuela.py).
  // Año, versión, dirección y fecha de descarga salen del eml.xml (flora.json → meta.griis).
  invasoras2021: {
    nombre: "Biota exótica invasora de Venezuela (Grande Allende)",
    corta: "Grande Allende (2021)",
    completa: "Grande Allende, J. R. 2021. Invasive Alien Biota of Venezuela. Pp. 212-256. En: T. Pullaiah & M. R. Ielmini (eds.), Invasive Alien Species: Observations and Issues from Around the World, Vol. 4. John Wiley & Sons, Hoboken. https://doi.org/10.1002/9781119607045.ch44",
  },
  griis: {
    nombre: "Global Register of Introduced and Invasive Species – Venezuela (GRIIS)",
    corta: "Pagad ({griis_anio})",
    completa: "Pagad, S. {griis_anio}. Global Register of Introduced and Invasive Species – Venezuela. Versión {griis_version}. Invasive Species Specialist Group (ISSG). Checklist dataset. {griis_url} (datos descargados: {griis_fecha}; licencia CC BY 4.0).",
  },
  ecosistemas: {
    nombre: "Ambientes terrestres (Libro Rojo de los Ecosistemas Terrestres de Venezuela)",
    corta: "Huber & Oliveira-Miranda (2010)",
    completa: "Huber, O. & M. A. Oliveira-Miranda. 2010. Ambientes terrestres. Pp. 29-89. En: J. P. Rodríguez, F. Rojas-Suárez & D. Giraldo Hernández (eds.), Libro rojo de los ecosistemas terrestres de Venezuela. Provita, Shell Venezuela y Lenovo (Venezuela), Caracas.",
  },
  ecoFichas: {
    nombre: "Fichas de las formaciones vegetales (Libro Rojo de los Ecosistemas Terrestres de Venezuela)",
    corta: "Oliveira-Miranda et al. (2010)",
    completa: "Oliveira-Miranda, M. A., O. Huber, J. P. Rodríguez, F. Rojas-Suárez, R. De Oliveira-Miranda, M. Hernández-Montilla & S. Zambrano-Martínez. 2010. Riesgo de eliminación de los ecosistemas terrestres de Venezuela. Pp. 109-235. En: J. P. Rodríguez, F. Rojas-Suárez & D. Giraldo Hernández (eds.), Libro rojo de los ecosistemas terrestres de Venezuela. Provita, Shell Venezuela y Lenovo (Venezuela), Caracas.",
  },
  tdwg: {
    nombre: "World Geographical Scheme for Recording Plant Distributions (TDWG)",
    corta: "Brummitt (2001)",
    completa: "Brummitt, R. K. 2001. World geographical scheme for recording plant distributions. 2.ª ed. Hunt Institute for Botanical Documentation, Pittsburgh.",
  },
  huber1988: {
    nombre: "Vegetación y flora de Pantepui, Región Guayana",
    corta: "Huber (1988)",
    completa: "Huber, O. 1988. Vegetación y flora de Pantepui, Región Guayana. Acta Bot. Brasil. 1(2, supl.): 41-52. https://doi.org/10.1590/S0102-33061987000300005",
  },
  libroRojoEco: {
    nombre: "Libro Rojo de los Ecosistemas Terrestres de Venezuela",
    corta: "Rodríguez et al. (2010)",
    completa: "Rodríguez, J. P., F. Rojas-Suárez & D. Giraldo Hernández (eds.). 2010. Libro rojo de los ecosistemas terrestres de Venezuela. Provita, Shell Venezuela y Lenovo (Venezuela), Caracas. 324 pp. ISBN 978-980-6774-05-6.",
  },
  pittier1926: {
    nombre: "Manual de las plantas usuales de Venezuela",
    corta: "Pittier (1926)",
    completa: "Pittier, H. 1926. Manual de las plantas usuales de Venezuela. Litografía del Comercio, Caracas. 458 pp.",
  },
  pittier1939: {
    nombre: "Suplemento a las plantas usuales de Venezuela",
    corta: "Pittier (1939)",
    completa: "Pittier, H. 1939. Suplemento a las plantas usuales de Venezuela. Editorial Elite, Caracas. 129 pp.",
  },
  // Estudios etnobotánicos: solo nombres comunes e indígenas (nombres_comunes_etnobotanica.csv)
  etnoAro: {
    nombre: "Plantas útiles de los Pemón y de las comunidades mestizas en la cuenca del río Aro",
    corta: "Delascio-Chitty & Rivas (2020)",
    completa: "Delascio-Chitty, F. & P. Rivas. 2020. Plantas útiles de los Pemón y de las comunidades mestizas en la cuenca del río Aro, estado Bolívar, Venezuela. Antropológica 61(131-134): 37-58. https://saber.ucv.ve/ojs/index.php/rev_ant/article/view/27737",
  },
  etnoWarao: {
    nombre: "Etnobotánica medicinal de los indígenas Warao",
    corta: "Guanire et al. (2010)",
    completa: "Guanire, N., A. Aranguren & O. González Ñáñez. 2010. Etnobotánica medicinal de los indígenas Warao de Tucupita y de la Isla de Araguabisi en el estado Delta Amacuro, Venezuela. Bol. Antropol. 28(79): 139-158. https://www.redalyc.org/pdf/712/71224325003.pdf",
  },
  etnoYanomami: {
    nombre: "Use and significance of palms among the Yanomamï",
    corta: "Gertsch et al. (2002)",
    completa: "Gertsch, J., F. W. Stauffer, A. Narváez & O. Sticher. 2002. Use and significance of palms (Arecaceae) among the Yanomamï in southern Venezuela. J. Ethnobiol. 22(2): 219-246.",
  },
  etnoKarina: {
    nombre: "Plantas utilizadas por la tribu Kariña en Pueblo Nuevo del Caris",
    corta: "Díaz-Pérez & Rivero (2024)",
    completa: "Díaz-Pérez, W. A. & R. E. Rivero. 2024. Plantas utilizadas por la tribu Kariña en Pueblo Nuevo del Caris, estado Anzoátegui, Venezuela. Bol. Centro Invest. Biol. Univ. Zulia 58(2): 238-246. https://doi.org/10.5281/zenodo.14574743",
  },
  etnoPalmasAro: {
    nombre: "Palmas (Arecaceae) del Río Aro, Estado Bolívar, Venezuela",
    corta: "Delascio-Chitty (2019b)",
    completa: "Delascio-Chitty, F. 2019b. Palmas (Arecaceae) del Río Aro, Estado Bolívar, Venezuela. Mem. Fund. La Salle Ci. Nat. 77(185): 31-50. https://saber.ucv.ve/ojs/index.php/rev_mem/article/view/16965",
  },
  etnoPiaroaHuertos: {
    nombre: "Cultivating sociality: aesthetic factors in the composition and function of Piaroa homegardens",
    corta: "Heckler (2004)",
    completa: "Heckler, S. L. 2004. Cultivating sociality: aesthetic factors in the composition and function of Piaroa homegardens. J. Ethnobiol. 24(2): 203-232. https://ethnobiology.org/sites/default/files/pdfs/JoE/24-2/Heckler2004.pdf",
  },
  etnoPanare: {
    nombre: "Panare basketry: means of commercial exchange and artistic expression",
    corta: "Henley & Mattéi-Muller (1978)",
    completa: "Henley, P. & M.-C. Mattéi-Muller. 1978. Panare basketry: means of commercial exchange and artistic expression. Antropológica 49: 29-130. https://biblat.unam.mx/hevila/AntropologicaCaracas/1978/no49/2.pdf",
  },
  etnoParamo: {
    nombre: "Plants and people in the Venezuelan páramo",
    corta: "López-Zent (1993)",
    completa: "López-Zent, E. 1993. Plants and people in the Venezuelan páramo. Antropológica 79: 17-42. https://biblat.unam.mx/hevila/AntropologicaCaracas/1993/no79/2.pdf",
  },
  etnoWaraoUre: {
    nombre: "Ure (Colocasia esculenta-Araceae): An edible aroid of the Warao",
    corta: "Gomez-Beloz & Rivero (2006)",
    completa: "Gomez-Beloz, A. & T. Rivero. 2006. Ure (Colocasia esculenta-Araceae): An edible aroid of the Warao. Ethnobot. Res. Applic. 4: 103-111. https://ethnobotanyjournal.org/index.php/era/article/view/105",
  },
  etnoLaPalma: {
    nombre: "Useful plants in the lower basin of La Palma River (Trujillo, Venezuela)",
    corta: "Berlingeri et al. (2012)",
    completa: "Berlingeri, C. A., C. E. Benítez & M. B. Crespo. 2012. Useful plants in the lower basin of La Palma River (Trujillo, Venezuela). Acta Bot. Venez. 35(2): 219-246. https://saber.ucv.ve/ojs/index.php/rev_abv/article/view/5833",
  },
  etnoMercados: {
    nombre: "Caracterización del comercio de plantas medicinales en los mercados populares de Caracas, Venezuela",
    corta: "Giraldo et al. (2009)",
    completa: "Giraldo, D., E. Baquero, A. Bermúdez & M. A. Oliveira-Miranda. 2009. Caracterización del comercio de plantas medicinales en los mercados populares de Caracas, Venezuela. Acta Bot. Venez. 32(2): 267-301. https://saber.ucv.ve/ojs/index.php/rev_abv/article/view/931",
  },
  etnoMoron: {
    nombre: "Inventario de recursos botánicos útiles y potenciales de la cuenca del río Morón, estado Carabobo, Venezuela",
    corta: "Díaz & Ortega (2006)",
    completa: "Díaz, W. & F. Ortega. 2006. Inventario de recursos botánicos útiles y potenciales de la cuenca del río Morón, estado Carabobo, Venezuela. Ernstia 16(1): 31-67. https://saber.ucv.ve/ojs/index.php/rev_erns/article/view/663",
  },
  etnoGuaicaipuro: {
    nombre: "Plantas empleadas con fines terapéuticos utilizadas por cinco comunidades del municipio Guaicaipuro, estado Miranda",
    corta: "Blones et al. (2025)",
    completa: "Blones, J., A. Mora, I. Trujillo, S. Álvarez & Comunidades de Cocorote, Gavilán, Guareguare, Las Culebrillas y San Diego. 2025. Plantas empleadas con fines terapéuticos utilizadas por cinco comunidades del municipio Guaicaipuro, estado Miranda. Acta Biol. Venez. 45(1): 197-207. https://saber.ucv.ve/ojs/index.php/revista_abv/article/view/31819",
  },
  etnoPelelojo: {
    nombre: "Estudio etnobotánico de plantas medicinales en la comunidad campesina de Pelelojo, municipio Urdaneta, estado Aragua, Venezuela",
    corta: "Jaramillo et al. (2014)",
    completa: "Jaramillo, M. A., M. Castro, T. Ruiz-Zapata, M. Lastres, P. Torrecilla, M. Lapp, L. Hernández-Chong & D. Muñoz. 2014. Estudio etnobotánico de plantas medicinales en la comunidad campesina de Pelelojo, municipio Urdaneta, estado Aragua, Venezuela. Ernstia 24(1): 85-110. https://saber.ucv.ve/ojs/index.php/rev_erns/article/view/7069",
  },
  etnoSurAragua: {
    nombre: "Catálogo ilustrado de plantas útiles de comunidades del sur del estado Aragua",
    corta: "Ruiz-Zapata et al. (2015)",
    completa: "Ruiz-Zapata, T., M. Castro, M. Jaramillo, M. Lastres, P. Torrecilla, M. Lapp, L. Hernández-Chong & D. Muñoz. 2015. Catálogo ilustrado de plantas útiles de comunidades del sur del estado Aragua. Ernstia Ed. Especial 2015: 1-116. https://saber.ucv.ve/ojs/index.php/rev_erns/article/view/10989",
  },
  etnoPiaroa: {
    nombre: "5ta Feria del Copoazú (nota de prensa)",
    corta: "INCES Amazonas (2017)",
    completa: "INCES Amazonas. 2017. Inces participó en la 5ta Feria del Copoazú y 3era de las Palmas Comestibles del Amazonas. CFS Cacique Aramare, 8 de septiembre de 2017. https://cfscaciquearamare.blogspot.com/2017/09/inces-participo-en-la-5ta-feria-del.html",
  },
  georref: {
    nombre: "Georeferencing Best Practices (GBIF)",
    corta: "Chapman & Wieczorek (2020)",
    completa: "Chapman, A. D. & J. R. Wieczorek. 2020. Georeferencing Best Practices. GBIF Secretariat, Copenhague. https://doi.org/10.15468/doc-gg7h-s853",
  },
  // Esfuerzo de muestreo (scripts/esfuerzo_muestreo.py)
  chao1: {
    nombre: "Estimador de riqueza Chao1",
    corta: "Chao (1984)",
    completa: "Chao, A. 1984. Nonparametric estimation of the number of classes in a population. Scand. J. Statist. 11: 265-270.",
  },
  knowbr: {
    nombre: "KnowBR",
    corta: "Lobo et al. (2018)",
    completa: "Lobo, J. M., J. Hortal, J. L. Yela, A. Millán, D. Sánchez-Fernández, E. García-Roselló, J. González-Dacosta, J. Heine, L. González-Vilas & C. Guisande. 2018. KnowBR: An application to map the geographical variation of survey effort and identify well-surveyed areas from biodiversity databases. Ecol. Indicators 91: 241-248. https://doi.org/10.1016/j.ecolind.2018.03.077",
  },
  srtm: {
    nombre: "Modelo digital de elevación SRTM (30 m)",
    corta: "USGS (2014)",
    completa: "U.S. Geological Survey (USGS). 2014. Modelo digital de elevación de la misión de topografía por radar del transbordador espacial (SRTM), febrero de 2000, resolución de 1 arcosegundo (30 m). Centro de Observación y Ciencia de los Recursos Terrestres (EROS). https://www.usgs.gov/centers/eros/science/usgs-eros-archive-digital-elevation-shuttle-radar-topography-mission-srtm-1-arc",
  },
  provitaEstados: {
    nombre: "Límites estatales",
    corta: "Provita (s. f. b)",
    completa: "Provita. s. f. b. Límites estatales de Venezuela. Geoportal de Provita.",
  },
  provitaANP: {
    nombre: "Áreas naturales protegidas",
    corta: "Provita (2017)",
    completa: "Provita. 2017. Áreas naturales protegidas de Venezuela (capa ANP). Geoportal de Provita.",
  },
  provitaCuencas: {
    nombre: "Cuencas hidrográficas",
    corta: "Provita (s. f. a)",
    completa: "Provita. s. f. a. Cuencas hidrográficas de Venezuela. Geoportal de Provita.",
  },
  division1961: {
    nombre: "Código de la división político-territorial de la República",
    corta: "Dirección General de Estadística y Censos Nacionales (1961)",
    completa: "Dirección General de Estadística y Censos Nacionales. 1961. Código de la división político-territorial de la República. Ministerio de Fomento, Caracas.",
  },
  igvsbMunicipios: {
    nombre: "Límites municipales",
    corta: "IGVSB (2016)",
    completa: "Instituto Geográfico de Venezuela Simón Bolívar (IGVSB). 2016. Límites municipales de Venezuela. Capa vectorial (WGS84). Límite entre Andrés Mata y Bermúdez (Sucre): Instituto Nacional de Estadística (INE). 2001. Límites de parroquias del estado Sucre. Capa vectorial.",
  },
};

// Valores de las citas que solo se conocen al cargar los datos (flora.json → meta).
// store.js → initCore llama a usarMetaEnCitas(meta) en cuanto lee flora.json.
let META_CITAS = {};
export function usarMetaEnCitas(meta = {}) { META_CITAS = meta || {}; }
const SIN_DATO = "no registrada";
function rellenarCita(texto = "", meta = META_CITAS) {
  const iu = meta.iucn_lista || {};
  const lv = meta.listas_vecinas || {};
  return texto
    .replace("{iucn_anio}", iu.anio || "s. f.")
    .replace("{iucn_lista_version}", iu.version || SIN_DATO)
    .replace(/ https:\/\/doi\.org\/\{iucn_doi\}/, iu.doi ? ` https://doi.org/${iu.doi}` : "")
    .replace("{iucn_fecha}", iucnDownloadDate(meta))
    // listas de los países vecinos ({co_anio}, {br_doi}…: flora.json → meta.listas_vecinas.CO / .BR)
    .replace(/ https:\/\/doi\.org\/\{(co|br)_doi\}/g, (_, p) => (lv[p.toUpperCase()]?.doi ? ` https://doi.org/${lv[p.toUpperCase()].doi}` : ""))
    // GRIIS Venezuela ({griis_anio}, {griis_version}, {griis_url}, {griis_fecha}: flora.json → meta.griis)
    .replace(/\{griis_(anio|version|url|fecha)\}/g, (_, campo) => {
      const v = meta.griis?.[campo];
      if (!v) return campo === "anio" ? "s. f." : SIN_DATO;
      return campo === "fecha" ? fechaLarga(v) : v;
    })
    .replace(/\{(co|br)_(anio|version|fecha)\}/g, (_, p, campo) => {
      const v = lv[p.toUpperCase()]?.[campo];
      if (!v) return campo === "anio" ? "s. f." : SIN_DATO;
      return campo === "anio" ? v : fechaLarga(v);
    });
}

// «2026-12-08» → «8 de diciembre de 2026»; cualquier otro texto se deja tal cual («1.1»).
function fechaLarga(v) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v || "");
  if (!m) return v;
  const mes = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"][Number(m[2]) - 1];
  return `${Number(m[3])} de ${mes} de ${m[1]}`;
}

// Cita completa (listas de referencias).
export function refFull(key, meta = META_CITAS) {
  const r = REFS[key];
  return r ? rellenarCita(r.completa, meta) : "";
}

// flora.json → meta.iucn_version guarda la FECHA DE DESCARGA de los datos de la
// UICN (AAAA-MM-DD), no la versión de la Lista Roja (esa va en meta.iucn_lista.version).
export function iucnDownloadDate(meta = META_CITAS) {
  const v = meta.iucn_version;
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v || "");
  if (!m) return v || "fecha no registrada";
  const mes = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"][Number(m[2]) - 1];
  return `${Number(m[3])} de ${mes} de ${m[1]}`;
}

// Formas de cita en el texto (estilo botánico: sin coma entre autor y año) derivadas de REFS:
//   refCite("catalogo")  → «Hokche et al. (2008)»               (narrativa)
//   refParen("catalogo") → «(Hokche et al. 2008)»               (entre paréntesis)
//   refName("catalogo")  → «Nuevo Catálogo de la Flora Vascular de Venezuela (Hokche et al. 2008)»
//   refName("wcvp")      → «World Checklist of Vascular Plants (WCVP; Govaerts et al. 2021)»
//   refIn("catalogo")    → «Hokche et al. 2008»                 (para «(…, p. 82)»)
// citaEnTexto convierte cualquier cita narrativa («Lárez et al. (2011)») a la forma entre paréntesis.
export const citaEnTexto = (cita) => (cita || "").replace(/\s*\((.*)\)$/, " $1");
export const refCite = (key) => rellenarCita(REFS[key]?.corta || "");
export const refIn = (key) => citaEnTexto(refCite(key));
export const refParen = (key) => `(${refIn(key)})`;
export const refName = (key) => {
  const r = REFS[key];
  const cita = refIn(key);
  const sigla = r?.sigla && !cita.startsWith(r.sigla) ? `${r.sigla}; ` : "";   // evita «POWO; POWO, 2026»
  return r ? `${r.nombre} (${sigla}${cita})` : "";
};
export const refNamed = refName;   // compatibilidad

// Cita del propio explorador: los mismos datos que CITATION.cff (autor, año de publicación,
// título y repositorio), en el estilo botánico del proyecto. La ficha de especie y «Fuentes y
// método» la toman de aquí; con la fecha de consulta, porque los datos se actualizan.
// --- Licencias ----------------------------------------------------------------
// Única declaración de las licencias que muestra la web: pie de todas las páginas (pieLicencias),
// «Fuentes y método» (sección «Licencias») y páginas para buscadores. Cada una se comprobó en la propia
// fuente el 2026-12-27 (columna `visto`): API de GBIF, eml.xml o README de la descarga, o LICENSE del código.
// `lic: null` = la fuente no declara una licencia de reutilización en la copia usada: se dice, no se supone.
const CC = {
  by4: ["CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/deed.es"],
  by3: ["CC BY 3.0", "https://creativecommons.org/licenses/by/3.0/deed.es"],
  bync4: ["CC BY-NC 4.0", "https://creativecommons.org/licenses/by-nc/4.0/deed.es"],
  cc0: ["CC0 1.0", "https://creativecommons.org/publicdomain/zero/1.0/deed.es"],
  mit: ["MIT", "https://opensource.org/license/mit"],
};
export const LICENCIAS = [
  { grupo: "Trabajo propio del explorador", filas: [
    { que: "Código de la web y de los programas", lic: CC.mit, uso: "Uso libre, conservando el aviso de autoría.", visto: "LICENSE del repositorio" },
    { que: "Tablas de curación y textos del autor", lic: CC.by4, uso: "Uso libre, citando el explorador. No cubre los datos de terceros que contengan.", visto: "data-curacion/LICENSE" },
  ] },
  { grupo: "Bases de datos", filas: [
    { que: "Ejemplares de herbario de GBIF, con sus coordenadas", ref: "gbif", lic: CC.bync4, uso: "Prohibido el uso comercial. Hay que citar la descarga con su DOI. Los archivos de esta web que contienen esas coordenadas tienen la misma condición.", visto: "API de GBIF, descarga 10.15468/dl.ap459n" },
    { que: "Ejemplares de PteridoPortal", ref: "pterido", lic: CC.cc0, uso: "Sin restricciones; se cita la fuente.", visto: "eml.xml de la descarga" },
    { que: "Nombres y distribución mundial de la WCVP", ref: "wcvpDatos", lic: CC.by3, uso: "Uso libre, citando la fuente.", visto: "README_WCVP.xlsx de la descarga (versión 16)" },
    { que: "Lista Roja de la UICN: categorías y nombres comunes", ref: "iucn", lic: CC.by4, uso: "Es la licencia de la copia publicada en GBIF. Para usar la Lista Roja misma rigen las condiciones de la UICN. Esta web no usa sus logotipos ni marcas, y la UICN no la patrocina ni la avala.", visto: "eml.xml y API de GBIF, 10.15468/0qnb58" },
    { que: "Lista roja de los árboles endémicos de Venezuela", ref: "arbolesEndemicos", lic: CC.by4, uso: "Uso libre, citando la fuente.", visto: "API de GBIF, 10.15468/vfkuxf" },
    { que: "Especies exóticas e invasoras de GRIIS", ref: "griis", lic: CC.by4, uso: "Uso libre, citando la fuente.", visto: "eml.xml de la descarga" },
    { que: "Catálogo de Plantas y Líquenes de Colombia", ref: "paisCO", lic: CC.by4, uso: "Uso libre, citando la fuente.", visto: "eml.xml de la descarga" },
    { que: "Flora e Funga do Brasil", ref: "paisBR", lic: CC.by4, uso: "Uso libre, citando la fuente.", visto: "eml.xml de la descarga" },
  ] },
  { grupo: "Libros y artículos", filas: [
    { que: "Hokche et al. (2008), Libro Rojo, floras, inventarios y revisiones", lic: null, uso: "Los derechos son de sus autores y editores. Se toman datos (nombre, estado, altitud, categoría) y frases breves, con su cita y su página. Esta web no distribuye las obras.", visto: "sin licencia única" },
    { que: "Descripciones de especies", lic: null, etiqueta: "La de cada texto", uso: "Solo textos con licencia CC0 o CC BY. La ficha indica la obra y su licencia.", visto: "API de GBIF, por texto" },
    { que: "Fotografías de las fichas", lic: null, etiqueta: "La de cada foto", uso: "Se cargan de GBIF sin guardar copia. Cada foto lleva su autor y su licencia; algunas prohíben el uso comercial o las obras derivadas.", visto: "API de GBIF, por imagen" },
  ] },
  { grupo: "Mapas", filas: [
    { que: "Estados, áreas protegidas, cuencas y ecosistemas del Geoportal de Provita", ref: "provitaEstados", lic: null, uso: "Los derechos son de sus autores. Se muestran con fines académicos y con su cita. Para reutilizar las capas, solicita permiso a su titular.", visto: "la copia usada no declara licencia" },
    { que: "Límites municipales y de la Guayana Esequiba", ref: "igvsbMunicipios", lic: null, uso: "Los derechos son del instituto que los publica. Para reutilizar la capa, solicita permiso a su titular.", visto: "la copia usada no declara licencia" },
    { que: "Modelo de elevación SRTM", ref: "srtm", lic: null, etiqueta: "Dominio público", uso: "Datos del gobierno de los Estados Unidos; se cita al USGS.", visto: "etiqueta de dominio público del catálogo de datos del USGS (doi 10.5066/F7PR7TFT)" },
    { que: "Mapas de fondo de Esri y OpenStreetMap", lic: null, etiqueta: "La de cada servicio", uso: "Se cargan de sus servidores. La atribución aparece en la esquina del mapa.", visto: "atribución de cada servicio" },
  ] },
  { grupo: "Programas incluidos", filas: [
    { que: "MapLibre GL JS (BSD de 3 cláusulas), Turf, shpjs y JSZip (MIT)", lic: null, etiqueta: "BSD y MIT", uso: "Conservan sus avisos en docs/explorador/vendor/.", visto: "archivos LICENSE" },
  ] },
];
const enlaceLic = ([l, u]) => `<a href="${u}" target="_blank" rel="noopener license">${l}</a>`;
export const licenciaHTML = (f) => (f.lic ? enlaceLic(f.lic) : f.etiqueta || "No declarada");
// Pie de letra pequeña, igual en toda la web. `base`: "" en el explorador, "/explorador/" en docs/plantas/
export const pieLicencias = (base = "") => `<p><b>Licencias.</b> Código: ${enlaceLic(CC.mit)}. Tablas de curación y textos del autor: ${enlaceLic(CC.by4)}. Los datos de terceros pertenecen a sus autores y conservan su licencia: ejemplares de GBIF, ${enlaceLic(CC.bync4)}; PteridoPortal, ${enlaceLic(CC.cc0)}; WCVP, ${enlaceLic(CC.by3)}; Lista Roja de la UICN (copia en GBIF), árboles endémicos y GRIIS, ${enlaceLic(CC.by4)}. Las obras citadas y las capas de mapas sin licencia declarada siguen siendo de sus titulares. <b>Los datos que incluyen coordenadas de GBIF no pueden usarse con fines comerciales.</b> Ni las instituciones ni los autores citados avalan este sitio. <a href="${base}#/fuentes?sec=licencias">Todas las licencias y condiciones</a>.</p>`;

export const PROYECTO = {
  autores: "Malpica, N.",
  nombre: "Napoleon Malpica",   // igual que en su ORCID
  orcid: "0009-0003-0355-5570",
  anio: "2026",
  version: "1.0",   // la misma que CITATION.cff y los README (control C30)
  doi: "10.5281/zenodo.25799282",          // DOI de la versión en Zenodo, cuando exista (solo el identificador: 10.5281/zenodo.…)
  titulo: "Flora vascular de Venezuela: explorador botánico y geoespacial",
  repositorio: "https://github.com/napomalpica/flora-venezuela-explorer",
  sitio: "https://flora-venezuela-explorer.pages.dev",   // páginas para buscadores (scripts/paginas_buscadores.mjs)
  correo: "napomalpica@gmail.com",
};
// «Avisar de un error» de cada ficha: correo o aviso público en GitHub, con la especie y su dirección ya escritas
export function enlacesAviso(nombre, url) {
  const asunto = encodeURIComponent(`Error en la ficha de ${nombre}`);
  const cuerpo = encodeURIComponent(["Ficha: " + nombre, url, "", "Qué dato está mal:", "", "Dato correcto y fuente (obra y página, ejemplar o enlace):", ""].join("\r\n"));
  return {
    correo: `mailto:${PROYECTO.correo}?subject=${asunto}&body=${cuerpo}`,
    github: `${PROYECTO.repositorio}/issues/new?title=${asunto}&body=${cuerpo}`,
  };
}
export const fechaConsulta = (d = new Date()) => d.toLocaleDateString("es-VE", { day: "numeric", month: "long", year: "numeric" });
// «Malpica, N. 2026. Flora vascular de Venezuela: … Versión 1.0. Software y base de datos. https://…» (el DOI, si lo hay)
export const citaVersion = () =>
  `${PROYECTO.autores} ${PROYECTO.anio}. ${PROYECTO.titulo}. Versión ${PROYECTO.version}. Software y base de datos. ${PROYECTO.doi ? `https://doi.org/${PROYECTO.doi}` : PROYECTO.sitio}`;
export const citaProyecto = (fecha = fechaConsulta()) => `${citaVersion()} (consultado: ${fecha}).`;
// Ficha de una especie: «Malpica, N. 2026. Ficha de Aechmea fendleri Baker. En: Flora vascular … Versión 1.0. https://doi.org/… Ficha: https://…/#/taxon/powo:… (consultado: …).»
export const citaFicha = (nombre, url, fecha = fechaConsulta()) =>
  `${PROYECTO.autores} ${PROYECTO.anio}. Ficha de ${nombre.replace(/\.$/, "")}. En: ${PROYECTO.titulo}. Versión ${PROYECTO.version}. ${PROYECTO.doi ? `https://doi.org/${PROYECTO.doi}. ` : ""}Ficha: ${url} (consultado: ${fecha}).`;
// «Cómo citar» del pie, con el DOI enlazado: explorador y docs/plantas/
export const pieCita = () => {
  const u = PROYECTO.doi ? `https://doi.org/${PROYECTO.doi}` : PROYECTO.sitio;
  return `<p><b>Cómo citar.</b> ${citaVersion().replace(u, `<a href="${u}">${u}</a>`)}</p>`;
};

// Etiquetas de las fuentes nacionales de flora.json (meta.fuentes). La clave es la
// etiqueta tal como la escribe el pipeline; «label» se usa en leyendas y barras,
// «short» en insignias. Si aparece una fuente nueva sin entrada, se muestra su
// etiqueta original.
export const NATIONAL_SOURCES = {
  "Nuevo Catálogo (2008)": { label: refName("catalogo"), short: refCite("catalogo"), ref: "catalogo" },
  "WCVP / POWO (Kew)": { label: refName("wcvp"), short: `WCVP ${refParen("wcvp")}`, ref: "wcvp", nota: "solo las nativas" },
  "GBIF (Herbario)": { label: `GBIF · especímenes de herbario ${refParen("gbif")}`, short: "GBIF · herbario", ref: "gbif" },
  "PteridoPortal (Herbario)": { label: `PteridoPortal · especímenes de herbario ${refParen("pterido")}`, short: "PteridoPortal · herbario", ref: "pterido" },
  // Especies que solo documenta una obra regional o una revisión, aprobadas por el autor
  // (data-curacion/especies_nuevas_bibliografia.csv); la obra y la página van en la nota de la ficha.
  "Bibliografía regional y revisiones": { label: "Bibliografía regional y revisiones taxonómicas (especies añadidas por una obra)", short: "Bibliografía",
    // En el panel del país no va como barra: cada especie cuenta por la obra que la cita (evidence.js → pais)
    porObra: true },
};

// Compatibilidad con módulos que aún usan CITAS
export const CITAS = {
  catalogo: REFS.catalogo.completa,
  catalogoCorta: refName("catalogo"),
  dem: `SRTM, ${refIn("srtm")}`,
  gps: `${refIn("gbif")}; ${refIn("pterido")}`,
};

// Guayana Esequiba: se dibuja vacía en los mapas (js/esequibo.js); ningún dato ni conteo la incluye
export const ESEQUIBO = {
  nombre: "Guayana Esequiba",
  rotulo: ["Territorio en reclamación", "sin datos"],
  nota: "Este estudio no incluye la Guayana Esequiba, territorio en reclamación por Venezuela: aparece rayada en los mapas, sin datos.",
  notaZona: "de esta zona está en la Guayana Esequiba, territorio en reclamación por Venezuela que este estudio no incluye. No hay datos de esa parte.",
  notaZonaEntera: "Esta zona está en la Guayana Esequiba, territorio en reclamación por Venezuela que este estudio no incluye. Que no haya datos no significa que no haya plantas.",
};

export const PATHS = {
  flora: PORTAL + "flora.json",
  fichas: PORTAL + "fichas_detalle.json",
  gps: PORTAL + "ocurrencias_gps.json",
  ecoFlora: PORTAL + "ecosistemas_flora.json",
  estados: "data/estados.geojson",
  esequibo: "data/guayana_esequiba.geojson",
  evidencia: "data/evidencia.json",
  // Datos de cada ficha, repartidos en bloques por especie: tablas comunes; los bloques, en store.js → getFicha
  fichaComun: "data/ficha/comun.json",
  areasGps: "data/areas_gps.json",
  zonas: "data/zonas_web.json",   // áreas de estudio, cada polígono una sola vez (scripts/zonas_web.py): store.js → getZonas
  obras: "data/obras.json",
  pdfCitas: "data/pdf_citas.json",
  conservacion: "data/conservacion.json",
  // Localidad del tipo y material citado en la publicación original (build_explorador_data.py → protologos.json)
  protologos: "data/protologos.json",
  // Ejemplares sin coordenadas, con el estado de su etiqueta (scripts/ejemplares_etiqueta.py): evidencia «het»
  ejemplaresEtiqueta: "data/ejemplares_etiqueta.json",
  endemismoDuda: "data/endemismo_en_duda.json",
  // Nivel de respaldo florístico para especies sin POWO ni bibliografía venezolana (auditar_respaldo_especies.py)
  respaldo: "data/respaldo.json",
  nombresBuscador: "data/nombres_buscador.json",
  // Plantas citadas como invasoras, con cita y página (scripts/invasoras.py)
  invasoras: "data/invasoras.json",
  // Ejemplares cultivados de GBIF con coordenada (generar_ocurrencias_gps.py): evidencia «Cultivada (herbario)»
  cultivadas: "data/ocurrencias_cultivadas.json",
  // Municipios donde está registrada cada especie, cada vía por separado (scripts/municipios_especies.py)
  municipios: "data/municipios_especies.json",
  // Esfuerzo de muestreo en cuadros de 50 km (scripts/esfuerzo_muestreo.py)
  esfuerzo: "data/esfuerzo.geojson",
  // Opcional: generado por scripts/descargar_descripciones_gbif.py
  descripciones: "data/descripciones/indice.json",
};

// ---------------------------------------------------------------------------
// Tipos de evidencia a escala subnacional (estado o polígono).
//  key      : clave usada en data/evidencia.json y areas_gps.json
//  scopes   : en qué tipos de área puede existir
//  method   : naturaleza metodológica (se muestra en la leyenda)
//  audit    : true = no es una fuente primaria, sino un control de calidad
//  presence : qué afirma sobre la presencia en el área seleccionada
//     "area"       documenta la presencia DENTRO del área (GPS, obra que estudia
//                  la zona, registro por estado cuando el área cubre ≥ 98 % del estado,
//                  sea del Catálogo, de herbario o de una obra regional sin localidad)
//     (ausente)    no confirma la presencia (registro dudoso, potencial: puede estar o no)
//   Un registro por estado (estado + altitud) en un estado cubierto solo en parte es
//   POTENCIAL, venga del Catálogo («pot») o de una obra regional («regp», «revp»): las
//   tres son el mismo tipo de dato y se muestran por separado (decisión del autor, 2026-12-02).
//   Cualquier evidencia con `presence` excluye las etiquetas potenciales.
// ---------------------------------------------------------------------------
export const EVIDENCE = [
  {
    base: true, key: "cat", short: refCite("catalogo"), label: refName("catalogo"),
    color: "#2f6fb5", method: "Literatura de referencia nacional",
    desc: `El estado figura en la distribución de la especie según el ${refName("catalogo")}. La distribución es una transcripción del libro impreso, cotejada con él fila a fila; cada error corregido está documentado con su página (data-curacion/correcciones_catalogo.csv).`,
    scopes: ["estado", "custom"], stateList: true, presence: "area",
  },
  {
    key: "catQ", short: `${refCite("catalogo")} · dudoso`, label: `${refName("catalogo")} · registro dudoso («?»)`,
    color: "#9cbde3", method: "Literatura de referencia nacional, con signo de duda",
    desc: "El Nuevo Catálogo de la Flora Vascular de Venezuela (Hokche et al. 2008) cita la especie en este estado con un signo de interrogación (p. ej. «FA?»): los autores consideraron el registro dudoso. NO se cuenta como presencia confirmada ni entra en la distribución consolidada de la especie; se muestra para que el dato sea visible y auditable.",
    scopes: ["estado", "custom"], stateList: true, doubtful: true,
  },
  {
    base: true, key: "gg", short: "GPS · GBIF", label: `Ocurrencia georreferenciada · GBIF ${refParen("gbif")}`,
    color: "#6c9a1f", method: "Coordenada dentro del polígono",
    desc: "Al menos un registro de GBIF con coordenadas que caen dentro del área (cruce punto-en-polígono). Se indica el nº de registros. No cuentan las coordenadas de relleno: el centro del país o de un estado asignado a ejemplares cuya localidad solo dice «Venezuela» o el nombre de un estado (sobre todo del Field Museum), porque no son lugares de colecta. Tampoco cuentan, con la misma regla que «Herbario · GBIF» (calidad_gbif.py): los ejemplares cultivados (jardín botánico, vivero, arboreto…; se ven aparte, en la capa «Ejemplares cultivados»), los de incertidumbre mayor de 20 km, aquellos cuya altitud de etiqueta difiere más de 800 m del relieve en su coordenada, aquellos cuya coordenada cae a 10 km o más del estado que declara la etiqueta (p. ej. ejemplares de Los Roques con la latitud mal escrita, que caían en Amazonas), salvo que las pistas (Catálogo, demás ejemplares de la especie, altitud, localidad) indiquen que la coordenada es buena, y los puntos cuya altitud queda a más de 1.000 m de todos los demás puntos de la especie y fuera del rango del Catálogo (p. ej. un frailejón a 100 m). Cada corrección se explica en la ficha de la especie.",
    scopes: ["estado", "anp", "cuencas", "ecosistemas", "custom"], counted: true, presence: "area",
  },
  {
    base: true, key: "gp", short: "GPS · PteridoPortal", label: `Ocurrencia georreferenciada · PteridoPortal ${refParen("pterido")}`,
    color: "#138a72", method: "Coordenada dentro del polígono",
    desc: "Al menos un espécimen de PteridoPortal con coordenadas dentro del área. Se indica el nº de registros.",
    scopes: ["estado", "anp", "cuencas", "ecosistemas", "custom"], counted: true, presence: "area",
  },
  {
    base: true, key: "hg", short: "Herbario · GBIF", label: `Espécimen de herbario · GBIF ${refParen("gbif")} · estado por coordenada filtrada`,
    color: "#d9a21b", method: "Coordenada del espécimen cruzada con los límites estatales, tras control de calidad",
    desc: "Registro de GBIF no clasificado como observación (espécimen preservado, vivo, muestra o sin tipo declarado) cuya coordenada cae dentro del estado según la capa de límites estatales del proyecto. Regla de calidad común a todos los usos de GBIF (calidad_gbif.py): solo cuentan para el estado las coordenadas con incertidumbre ≤ 20 km o sin incertidumbre declarada; se descartan los registros cuya altitud de etiqueta difiere más de 800 m del relieve; los cultivados (jardín, vivero, ejemplar vivo) nunca cuentan aquí: van a la evidencia aparte «Cultivada · herbario GBIF» (y marcan como cultivada una especie que no tiene otros registros), y si la coordenada cae a 10 km o más del estado que declara la etiqueta, se decide de forma automática con pistas independientes (Hokche et al. 2008, los demás ejemplares de la especie, la altitud de la etiqueta, otros ejemplares de la misma localidad, errores típicos de tecleo, coordenadas por defecto de una institución; data-curacion/conflictos_estado_gbif.csv): si la coordenada es buena cuenta con normalidad; si es errónea, cuenta solo para el estado declarado; si las pistas no bastan, no cuenta en ningún estado; si la localidad está en otro país, no cuenta. Un punto con la altitud muy fuera del rango del resto de la especie solo cuenta para su estado si la etiqueta lo declara. Cada corrección se explica en la ficha de la especie. Fuera de esos casos no se usa el estado escrito en la etiqueta (stateProvince), salvo en las coordenadas de relleno (centro del país o de un estado): esas solo cuentan para el estado si el propio registro lo nombra y la coordenada cae dentro de él. «GPS · GBIF» incluye además las observaciones; por eso ambas evidencias se muestran por separado.",
    scopes: ["estado", "custom"], stateList: true, presence: "area",
  },
  {
    base: true, key: "hp", short: "Herbario · PteridoPortal", label: `Espécimen de herbario · PteridoPortal ${refParen("pterido")} · estado declarado`,
    color: "#a8661c", method: "Estado escrito en la etiqueta del espécimen",
    desc: "El estado aparece declarado en especímenes de herbario de PteridoPortal. Si el ejemplar tiene coordenada y esta cae en otro estado, se decide con las mismas pistas que en GBIF (calidad_gbif.py): se usa el estado de la etiqueta, el de la coordenada o ninguno si no hay pistas suficientes. Los ejemplares cultivados van aparte.",
    scopes: ["estado", "custom"], stateList: true, presence: "area",
  },
  {
    // Decisión del autor (2026-12-26): cuenta como presencia en el estado, aparte de las demás fuentes de herbario
    marcada: true, key: "het", short: "Herbario · etiqueta", label: "Espécimen de herbario sin coordenadas · estado de la etiqueta",
    color: "#7a5c2e", method: "Estado escrito en la etiqueta, revisado ejemplar por ejemplar",
    desc: "Ejemplares sin coordenadas cuya etiqueta (o la ficha del herbario) dice en qué estado se colectaron. Se buscaron y revisaron uno a uno para las especies que no tenían ninguna ubicación. Si la localidad se puede situar con 10 km o menos de margen, el mapa muestra un punto aproximado, que nunca se mezcla con los GPS.",
    scopes: ["estado", "custom"], stateList: true, presence: "area",
  },
  {
    marcada: true, key: "reg", short: "Biblio. regional", label: "Bibliografía florística regional",
    color: "#c8553d", method: "Cita en inventario o catálogo regional",
    desc: "La especie (o un sinónimo) aparece citada en una obra florística regional cuya área cubre el estado o polígono. Se listan las obras.",
    scopes: ["estado", "zonas"], presence: "area", works: true,
  },
  {
    marcada: true, key: "lre", short: "Libro Rojo de los Ecosistemas", label: `Nombrada al describir la formación · ${refName("libroRojoEco")}`,
    color: "#8e5ea2", method: "Especie nombrada en la descripción o la ficha de la formación vegetal",
    desc: `El ${refName("libroRojoEco")} nombra la especie al describir la formación vegetal (descripción general de ${refCite("ecosistemas")} o ficha de ${refCite("ecoFichas")}). Solo se asigna cuando la zona analizada es una o varias formaciones vegetales.`,
    scopes: ["ecosistemas", "custom"], presence: "area",
  },
  {
    marcada: true, key: "mune", short: "Etiqueta con municipio", label: "Espécimen de herbario · municipio escrito en la etiqueta",
    color: "#b7791f", method: "Municipio escrito en la etiqueta del espécimen",
    desc: "La etiqueta de un ejemplar de GBIF o PteridoPortal de 1990 o después nombra el municipio («Municipio Río Negro»), pero su coordenada no basta para situarlo en él. Antes de 1990 el municipio era una parte del distrito y no se usa; el distrito sí, cuando ocupaba el mismo territorio que el municipio actual (Dirección General de Estadística y Censos Nacionales 1961). Solo se asigna cuando la zona analizada son municipios enteros.",
    scopes: ["custom"], presence: "area",
  },
  {
    marcada: true, key: "munb", short: "Bibliografía con municipio", label: "Bibliografía que sitúa la especie en el municipio",
    color: "#a8452f", method: "Municipio que da la obra, o único municipio donde cae toda su área de estudio",
    desc: "Una obra regional, un protólogo o una revisión da el municipio de la especie, o toda el área de estudio de la obra cae en un solo municipio. Solo se asigna cuando la zona analizada son municipios enteros.",
    scopes: ["custom"], presence: "area", works: true,
  },
  {
    marcada: true, key: "lrf", short: refCite("libroRojo"), label: `Ficha del ${refName("libroRojo")}`,
    color: "#b23a48", method: "Estados citados en la ficha de la especie",
    desc: `El estado aparece en la sección «Distribución y hábitat» de la ficha de la especie en el ${refName("libroRojo")}. Por ahora solo están transcritas las fichas de la selección de especies del estado Lara (data-curacion/libro_rojo_2020_fichas_lara.csv, con la página de cada ficha).`,
    scopes: ["estado", "custom"], stateList: true, presence: "area",
  },
  {
    // Obras sobre plantas exóticas e invasoras de Venezuela (invasoras.json): citan la especie en el
    // país, sin estado; solo existen a escala nacional (evidence.js → pais)
    marcada: true, key: "exo", short: refCite("invasoras2021"), label: "Obras sobre plantas exóticas e invasoras de Venezuela",
    color: "#8a5a83", method: "Especie citada para Venezuela, sin estado",
    desc: `La especie figura para Venezuela en una obra sobre plantas exóticas e invasoras, sobre todo ${refName("invasoras2021")} ${refParen("invasoras2021")}. No dice en qué estado.`,
    scopes: ["pais"], presence: "area",
  },
  {
    marcada: true, key: "arb", short: refCite("arbolesEndemicos"), label: refName("arbolesEndemicos"),
    color: "#4f6d7a", method: "Estados de la evaluación publicada en GBIF",
    desc: `El estado figura en la distribución de la especie en la Lista roja de los árboles endémicos de Venezuela ${refParen("arbolesEndemicos")}, según la evaluación UICN citada para cada especie. Si la fuente solo indica «Venezuela», la especie no se asigna a ningún estado.`,
    scopes: ["estado", "custom"], stateList: true, presence: "area",
  },
  {
    marcada: true, key: "pro", short: "Protólogo", label: "Publicación original de la especie (protólogo) o literatura taxonómica",
    color: "#7a5195", method: "Localidad del ejemplar tipo y del material que cita la obra, leída en la publicación con su página",
    desc: "El estado es el de la localidad del ejemplar tipo, o de otros ejemplares que la publicación cita (paratipos, material examinado), en la obra donde se describió la especie o en una revisión taxonómica. Cada dato se leyó en la obra y lleva su cita y su página.",
    scopes: ["estado", "custom"], stateList: true, presence: "area",
  },
  {
    key: "proQ", short: "Protólogo · dudoso", label: "Protólogo o literatura taxonómica · estado dudoso («?»)",
    color: "#c9b3dc", method: "Localidad de la obra que puede estar en este estado o en otro",
    desc: "La localidad que da la publicación (por ejemplo, un río o un camino que cruza un límite) puede estar en este estado o en uno vecino. No se cuenta como presencia confirmada.",
    scopes: ["estado", "custom"], stateList: true, doubtful: true,
  },
  // Plantas cultivadas (decisión del autor, 2026-12-08: el catálogo también interesa por sus plantas
  // cultivadas). Documentan el cultivo en el estado, no la presencia silvestre: se guardan y se muestran
  // aparte, no entran en la coropleta por defecto ni en la presencia confirmada, nunca dan altitud y no
  // impiden la etiqueta «potencial». Se pueden activar en la leyenda y en el filtro por fuente.
  {
    key: "hgc", short: "Cultivada · herbario GBIF", label: `Cultivada (herbario) · ejemplar de una planta cultivada · GBIF ${refParen("gbif")}`,
    color: "#b08d57", method: "Coordenada del ejemplar cultivado cruzada con los límites estatales",
    desc: "Ejemplar de GBIF de una planta cultivada (jardín botánico, vivero, invernadero, arboreto, huerto o ejemplar vivo de una colección; calidad_gbif.py) cuya coordenada cae en el estado, con las demás reglas de calidad de «Herbario · GBIF». Documenta que la especie se cultiva allí, no que crezca de forma silvestre: no cuenta como presencia, no da puntos GPS de presencia (sus coordenadas se ven aparte, en la capa «Ejemplares cultivados») ni altitud.",
    scopes: ["estado", "custom"], stateList: true, cultivated: true,
  },
  {
    key: "hpc", short: "Cultivada · herbario PteridoPortal", label: `Cultivada (herbario) · ejemplar de una planta cultivada · PteridoPortal ${refParen("pterido")}`,
    color: "#c9a36b", method: "Estado de la etiqueta del ejemplar cultivado, con la regla de calidad de «Herbario · PteridoPortal»",
    desc: "Ejemplar de PteridoPortal de una planta cultivada (jardín botánico, vivero o ejemplar vivo; calidad_gbif.py) en el estado. Documenta que la especie se cultiva allí, no que crezca de forma silvestre: no cuenta como presencia, no da puntos GPS de presencia (sus coordenadas se ven aparte, en la capa «Ejemplares cultivados») ni altitud.",
    scopes: ["estado", "custom"], stateList: true, cultivated: true,
  },
  {
    key: "proC", short: "Cultivada · revisión", label: "Cultivada · material de plantas cultivadas citado en una revisión taxonómica",
    color: "#9d86b8", method: "Material examinado de plantas cultivadas, leído en la obra con su página",
    desc: "Una revisión taxonómica cita ejemplares de plantas cultivadas en el estado (huerto, jardín). Documenta que la especie se cultiva allí, no que crezca de forma silvestre: no cuenta como presencia (data-curacion/protologos_ubicacion.csv, columna cultivada).",
    scopes: ["estado", "custom"], stateList: true, cultivated: true,
  },
  {
    key: "regc", short: "Cultivada · bibliografía regional", label: "Cultivada · planta cultivada citada en una obra florística regional",
    color: "#d9a066", method: "Fila de la lista de la obra que la da como cultivada, con su página",
    desc: "Una obra regional (inventario o estudio etnobotánico) cita la especie como planta cultivada en el estado (conuco, huerto, jardín). Documenta que la especie se cultiva allí, no que crezca de forma silvestre: no cuenta como presencia ni da altitud (compilar_regionales.py; nota «cultivada según la obra»). Se listan las obras.",
    scopes: ["estado", "custom"], stateList: true, cultivated: true, works: true,
  },
  {
    key: "res", short: "Sin desglose", label: "Estado consolidado sin fuente desagregada",
    color: "#8a8a8a", method: "Control de auditoría",
    desc: "El estado figura en los datos de partida del portal, pero ninguna de las fuentes lo confirma. Se muestra para no ocultarlo, y no se cuenta como presencia.",
    scopes: ["estado", "custom"], audit: true, stateList: true,
  },
  // --- Evidencias exclusivas del analizador de áreas (polígonos dibujados o subidos) ---
  {
    marcada: true, key: "rega", short: "Biblio. regional · en la zona", label: "Bibliografía regional: levantamiento florístico hecho en la zona",
    color: "#c8553d", method: "Intersección del área de estudio de la obra",
    desc: "La especie está citada en un estudio regional cuya área o localidad de estudio está dentro de la zona, entera o al menos en su mitad.",
    scopes: ["custom"], presence: "area", works: true,
  },
  {
    marcada: true, key: "regt", short: "Biblio. regional · estado completo", label: "Bibliografía regional: obra sin localidad que cita la especie en un estado que el área cubre por completo",
    color: "#e07b5f", method: "Estado de la cita, cubierto ≥ 98 % por el área",
    desc: "La especie está citada en una obra florística regional sin área de estudio delimitada en nuestros datos, para un estado que el área cubre por completo (≥ 98 %, sin recorte). Igual que Hokche et al. (2008) en un estado completo, documenta la presencia en el área.",
    scopes: ["custom"], presence: "area", works: true,
  },
  {
    marcada: true, key: "regp", short: "Potencial (bibliografía regional)", label: "Potencial según bibliografía regional sin localidad (estado + altitud)",
    color: "#d9b8a8", method: "Proyección: estado de la cita + altitud de la especie frente a la del área",
    desc: "Presencia no confirmada: la especie puede estar en el área o no. Una obra florística regional cita la especie en un estado que el área cubre solo en parte, o su área de estudio entra en la zona en menos de la mitad, y la altitud de la especie (Hokche et al. 2008 o respaldo) es compatible con la del área. Es el mismo tipo de dato que «Potencial (Catálogo)» y se muestra por separado. Solo se asigna si la especie no tiene ninguna evidencia de presencia en el área.",
    scopes: ["custom"], inferred: true, works: true,
  },
  {
    marcada: true, key: "rev", short: "Revisión taxonómica", label: "Revisión taxonómica nacional en un estado cubierto por completo",
    color: "#b07aa1", method: "Revisión con especímenes en un estado cubierto ≥ 98 % por el área",
    desc: "Especie tratada en una revisión taxonómica de alcance nacional que la cita en un estado que el área cubre por completo.",
    scopes: ["custom"], presence: "area", works: true,
  },
  {
    marcada: true, key: "revp", short: "Potencial (revisión taxonómica)", label: "Potencial según revisión taxonómica nacional (estado + altitud)",
    color: "#d8c3d2", method: "Proyección: estado de la cita + altitud de la especie frente a la del área",
    desc: "Presencia no confirmada: la especie puede estar en el área o no. Una revisión taxonómica nacional cita la especie en un estado que el área cubre solo en parte, con altitud compatible. Solo se asigna si la especie no tiene ninguna evidencia de presencia en el área.",
    scopes: ["custom"], inferred: true, works: true,
  },
  {
    marcada: true, key: "pot", short: "Potencial (Catálogo)", label: `Potencial según el ${refName("catalogo")} (estado + altitud)`,
    color: "#b9b9ae", method: "Proyección: estado del Catálogo + altitud del Catálogo (o de respaldo, GBIF/bibliografía) frente a la altitud del área",
    desc: `Presencia no confirmada: la especie puede estar en el área o no. El ${refName("catalogo")} registra la especie en un estado que el área cubre solo en parte (menos del 98 % del estado, o con recorte altitudinal), y el rango de altitud que da el Catálogo para la especie se solapa con el del área. Si el Catálogo no da altitud, se usa una altitud de respaldo declarada: la de los ejemplares de GBIF (al menos 2, validada con el modelo de elevación) o, si no hay, la de la bibliografía regional; la ficha indica cuál. La especie no tiene ninguna otra evidencia en el área: ni GPS, ni bibliografía regional aplicable, ni registro estatal de un estado cubierto por completo.`,
    scopes: ["custom"], inferred: true,
  },
];
export const EVIDENCE_BY_KEY = Object.fromEntries(EVIDENCE.map((e) => [e.key, e]));
// Evidencias que evidencia.json guarda como LISTA de siglas estatales por especie
// (las de recuento, gg/gp, son objetos {estado: nº}; reg es [obra, estados]).
// Añadir una fuente nueva de este tipo = declarar stateList: true en su entrada.
export const STATE_LIST_KEYS = EVIDENCE.filter((e) => e.stateList).map((e) => e.key);
// Evidencias de RECUENTO por estado (puntos GPS: {estado: nº}) y de auditoría («Sin desglose»):
// derivadas de las marcas «counted» y «audit», para no repetir las claves en otros módulos.
export const COUNTED_KEYS = EVIDENCE.filter((e) => e.counted).map((e) => e.key);
export const AUDIT_KEYS = EVIDENCE.filter((e) => e.audit).map((e) => e.key);
// Evidencias que documentan la presencia DENTRO del área (presence: "area").
export const IN_AREA_KEYS = EVIDENCE.filter((e) => e.presence === "area").map((e) => e.key);
// Evidencias reales de presencia. Una especie con cualquiera de ellas nunca lleva una
// etiqueta potencial («pot», «regp», «revp»).
export const PRESENCE_KEYS = EVIDENCE.filter((e) => e.presence).map((e) => e.key);
// Evidencias que CONFIRMAN una especie en un estado concreto (presencia por estado, ni dudosa ni
// de auditoría): se usan para acotar las obras regionales que no dicen en qué estado está cada
// especie (p. ej. Meier 2004, suplemento a la Flora del Ávila: Distrito Capital y Miranda, sin desglose).
// Evidencias de la coropleta por estado marcadas por defecto: las de presencia. Los registros dudosos
// («?»), «Sin desglose» y las plantas cultivadas se pueden añadir en la leyenda, pero no inflan el mapa
// por defecto.
export const CHOR_DEFAULT_KEYS = EVIDENCE.filter((e) => e.scopes.includes("estado") && !e.doubtful && !e.audit && !e.cultivated).map((e) => e.key);
// ¿La evidencia cuenta como presencia? Solo las declaradas con «presence»; nunca los registros dudosos
// («?»), la auditoría («Sin desglose»), las plantas cultivadas ni los potenciales. Única definición para
// la ficha, el minimapa, «Con ubicación», el alcance de los gráficos y los recuentos de estados.
export const cuentaComoPresencia = (k) => {
  const d = EVIDENCE_BY_KEY[k];
  return Boolean(d?.presence) && !d.doubtful && !d.audit && !d.cultivated && !d.inferred;
};
// Una entrada con «presence» y a la vez dudosa, de auditoría, cultivada o potencial es un error de
// configuración: contaría como presencia en el analizador (PRESENCE_KEYS) y no en la ficha.
for (const e of EVIDENCE) {
  if (e.presence && (e.doubtful || e.audit || e.cultivated || e.inferred)) throw new Error(`config.js: «${e.key}» no puede ser presencia y a la vez dudosa, de auditoría, cultivada o potencial`);
}
export const STATE_CONFIRM_KEYS = EVIDENCE.filter((e) => cuentaComoPresencia(e.key) && (e.stateList || e.counted)).map((e) => e.key);
// Fuentes base, activadas por defecto en el filtro por fuente de cada área (decisión del autor,
// 2026-12-02): las cuatro fuentes nacionales de la base (Nuevo Catálogo, WCVP, GBIF y
// PteridoPortal) en todas sus formas de presencia. WCVP solo da la distribución por país, así que
// dentro de Venezuela no tiene evidencia propia; a escala nacional son las claves src0…src3.
export const BASE_KEYS = EVIDENCE.filter((e) => e.base).map((e) => e.key);
// Marcadas por defecto en el filtro por fuente: las fuentes base y la bibliografía que documenta
// presencia en el área (marcada: true → Libro Rojo de los Ecosistemas y obras regionales con
// presencia; decisión del autor, 2026-12-02) y, desde el 2026-12-07 (decisión del autor), las
// potenciales del Nuevo Catálogo («pot») y de la bibliografía regional sin localidad («regp»):
// entran en la lista, cada una en su barra y siempre separadas de la presencia confirmada.
// Desde el 2026-12-20 (decisión del autor) también las revisiones taxonómicas y los estados que dan las
// listas rojas: son distribución publicada. Quedan desmarcados los dudosos, la auditoría y las cultivadas.
export const DEFAULT_EV_KEYS = EVIDENCE.filter((e) => e.base || e.marcada).map((e) => e.key);
// Evidencias que enlazan obras bibliográficas (record.obrasBy[key]).
export const WORK_KEYS = EVIDENCE.filter((e) => e.works).map((e) => e.key);

// Grupos del panel de un área (decisión del autor, 2026-12-20): las fuentes se leen en cuatro grupos, y
// cada grupo se abre para ver y marcar sus fuentes una a una. El número de un grupo es la UNIÓN de sus
// especies, nunca la suma. «nombres» = cómo se llama cada fuente en el panel, en lenguaje llano.
export const EVIDENCE_GROUPS = [
  { id: "catalogo", nombre: refName("catalogo"), color: "#2f6fb5", desc: "La obra de referencia de la flora del país: dice en qué estados vive cada especie.",
    nombres: { cat: refName("catalogo") } },
  { id: "herbario", nombre: "Herbarios", color: "#d9a21b", desc: "Plantas colectadas y guardadas en herbarios (GBIF y PteridoPortal).",
    nombres: {
      gg: "Con coordenadas dentro del polígono · GBIF", gp: "Con coordenadas dentro del polígono · PteridoPortal",
      hg: "Colectadas en el estado · GBIF", hp: "Colectadas en el estado · PteridoPortal", het: "Sin coordenadas, con el estado en la etiqueta", mune: "La etiqueta nombra el municipio" } },
  { id: "estudios", nombre: "Bibliografía", color: "#c8553d", desc: "Floras, inventarios, revisiones de especialistas y listas rojas que citan cada planta.",
    nombres: {
      reg: "Floras e inventarios regionales", rega: "Estudios hechos en esta zona", regt: "Floras que citan la planta en el estado",
      rev: "Revisiones de familias y géneros", pro: "Descripciones de especies y revisiones con ejemplares citados", munb: "Obras que nombran el municipio",
      lrf: "Libro Rojo de la Flora: lugares de cada ficha", arb: "Lista roja de los árboles endémicos: estados de cada árbol", lre: "Libro Rojo de los Ecosistemas: plantas de la formación",
      exo: "Obras sobre plantas exóticas e invasoras" } },
  { id: "aparte", nombre: "Posibles, dudosas y cultivadas", color: "#b9b9ae", desc: "Se cuentan aparte: no son registros de plantas silvestres en la zona.",
    nombres: {
      pot: `Posibles según el ${refName("catalogo")}`, regp: "Posibles según floras regionales", revp: "Posibles según revisiones",
      catQ: `Dudosas («?») en el ${refName("catalogo")}`, proQ: "Dudosas («?») en otras publicaciones", res: "Sin fuente identificada",
      hgc: "Cultivadas · GBIF", hpc: "Cultivadas · PteridoPortal", proC: "Cultivadas · revisiones", regc: "Cultivadas · obras regionales" } },
];
// Plantas posibles cuando la zona son estados enteros: solo las dan estudios repartidos entre varios estados
export const POSIBLES_ESTADO_ENTERO = "Las citan estudios cuya área también ocupa otros estados y que no dicen en cuál de ellos crece cada planta.";
// Por qué una obra solo da plantas posibles en una zona (analisis.js → works[].vinculo): títulos de su lista
export const VINCULOS_OBRA = [
  ["parte", "Su área de estudio entra en la zona solo en parte"],
  ["estado", "Citan la planta en el estado, sin un sitio preciso en la zona"],
  ["otra", "Estudian otra región, pero dan los estados de cada planta en todo el país"],
];
// Encabezado de cada fuente en la tabla de estados de la ficha (si falta, su `short`)
export const COLUMNA_FICHA = {
  gg: "Con coordenadas · GBIF", gp: "Con coordenadas · PteridoPortal", hg: "Herbarios · GBIF", hp: "Herbarios · PteridoPortal",
  het: "Herbarios · sin coordenadas", reg: "Floras y estudios", pro: "Descripción original y revisiones", proQ: "Revisiones · dudoso",
  hgc: "Cultivada · GBIF", hpc: "Cultivada · PteridoPortal", proC: "Cultivada · revisiones", regc: "Cultivada · estudios", res: "Sin fuente clara",
};
export const NOMBRE_LLANO = Object.assign({}, ...EVIDENCE_GROUPS.map((g) => g.nombres));
// Toda fuente declarada debe estar en un grupo, y en «aparte» solo las que no cuentan como presencia
for (const e of EVIDENCE) {
  const g = EVIDENCE_GROUPS.find((x) => x.nombres[e.key]);
  if (!g) throw new Error(`config.js: «${e.key}» no está en ningún grupo de EVIDENCE_GROUPS`);
  if ((g.id === "aparte") === cuentaComoPresencia(e.key)) throw new Error(`config.js: «${e.key}» está en un grupo que no le corresponde`);
}

// Qué dice cada fuente, en una frase para un estudiante (hoja «Cómo leer» del Excel de una zona: excel_zona.js).
// «La zona» es la que eligió el lector; las fuentes que solo dan el estado entran cuando la zona lo cubre entero.
export const FUENTE_EXPLICADA = {
  cat: "La obra de referencia de la flora del país dice que la planta vive en el estado.",
  gg: "Ejemplares de herbario de GBIF con coordenadas que caen dentro de la zona.",
  gp: "Ejemplares de herbario de PteridoPortal (helechos y afines) con coordenadas que caen dentro de la zona.",
  hg: "Hay ejemplares de herbario de GBIF recolectados en el estado.",
  hp: "Hay ejemplares de herbario de PteridoPortal cuya etiqueta nombra el estado.",
  het: "Hay ejemplares de herbario sin coordenadas cuya etiqueta nombra el estado.",
  mune: "La etiqueta de un ejemplar de herbario nombra el municipio.",
  reg: "Floras, inventarios o estudios publicados que citan la planta.",
  rega: "Estudios publicados cuyo lugar de trabajo está dentro de la zona, entero o al menos la mitad.",
  regt: "Floras o estudios publicados que citan la planta en el estado, sin decir un lugar más preciso.",
  rev: "Trabajos de especialistas sobre una familia o un género que citan la planta en el estado.",
  pro: "La publicación donde se describió la especie, o una revisión de especialistas, cita ejemplares del estado.",
  munb: "Una obra publicada sitúa la planta en el municipio.",
  lrf: "La ficha de la planta en el Libro Rojo de la Flora Venezolana nombra el estado.",
  arb: "La lista roja de los árboles endémicos de Venezuela da la planta en el estado.",
  lre: "El Libro Rojo de los Ecosistemas nombra la planta al describir este tipo de vegetación.",
  exo: "Una obra sobre plantas exóticas e invasoras cita la planta en Venezuela.",
  pot: "Posible: la obra de referencia da la planta en un estado que la zona ocupa solo en parte, y su altitud es compatible con la de la zona.",
  regp: "Posible: un estudio cita la planta en el estado, o en un lugar que entra en la zona en menos de la mitad, y su altitud es compatible.",
  revp: "Posible: un trabajo de especialistas cita la planta en el estado, y su altitud es compatible con la de la zona.",
  catQ: "La obra de referencia cita la planta en el estado con un signo de duda («?»).",
  proQ: "La localidad que da una publicación puede estar en este estado o en uno vecino.",
  res: "El estado figura en los datos de partida del proyecto, pero ninguna fuente lo confirma.",
  hgc: "Hay ejemplares de GBIF de plantas sembradas (jardín, vivero, huerto) en el estado.",
  hpc: "Hay ejemplares de PteridoPortal de plantas sembradas en el estado.",
  proC: "Un trabajo de especialistas cita plantas sembradas en el estado.",
  regc: "Un estudio publicado cita la planta como sembrada en el estado.",
};
for (const e of EVIDENCE) if (!FUENTE_EXPLICADA[e.key]) throw new Error(`config.js: falta «${e.key}» en FUENTE_EXPLICADA`);

// Valores de la columna «¿Está en la zona?» del Excel, en el orden de la lista. La clase de cada planta sale de
// evidence.js → presenceClass; aquí solo están su nombre, su color y su explicación.
export const CLASES_EXCEL = {
  registrada: {
    label: "Registrada", color: "#c7e39a",
    explica: "Presencia confirmada por al menos una fuente: hay ejemplares recolectados en la zona, o una publicación la cita en ella.",
    explicaPais: "Al menos una fuente la registra en Venezuela.",
    motivo: { coordenadas: "Hay ejemplares recolectados dentro de la zona, con coordenadas.", citada: "Al menos una fuente la da en la zona, sin coordenadas dentro de ella.", pais: "Al menos una fuente la registra en Venezuela." },
    labelEstudio: "Citada", explicaEstudio: "El estudio la cita entre las plantas del lugar.",
  },
  posible: {
    label: "Posible", color: "#ffe08a",
    explica: "Potencial, sin confirmar: podría crecer en la zona, porque una fuente la da en el mismo estado o en un lugar que entra en ella solo en parte, y su altitud es compatible. Ninguna fuente la ha registrado dentro.",
    motivo: "Las fuentes la dan en el estado o cerca, a una altitud compatible, pero ninguna la registra dentro de la zona.",
  },
  dudosa: {
    label: "Dudosa", color: "#c3d5ec",
    explica: "La única fuente que la da en la zona lo hace con dudas. No se cuenta como registrada.",
    motivo: "La fuente que la cita tiene dudas de que esté aquí.",
  },
  cultivada: {
    label: "Cultivada", color: "#e3c9a4",
    explica: "Aquí solo consta como planta sembrada, por ejemplo en un jardín o un huerto. No crece sola, que se sepa.",
    explicaPais: "En Venezuela solo se conoce sembrada.",
    motivo: "Solo consta como planta sembrada.",
    labelEstudio: "Cultivada", explicaEstudio: "El estudio la cita solo como planta sembrada.",
  },
  cuestionada: {
    label: "En duda en el país", color: "#d8d8d0",
    explica: "La presencia de esta planta en Venezuela está en duda. No se cuenta entre las especies del país.",
    motivo: "Su presencia en Venezuela está en duda; la ficha explica por qué.",
  },
};

// Grandes tipos de vegetación para la descripción de un área (perfil.js), según la clasificación de
// las formaciones vegetales de Huber & Oliveira-Miranda (2010, pp. 44–53): 1–4 bosques, 5–7
// arbustales (incluye los parameros, 5b), 8 herbazales (incluye las sabanas, 8a–b), 11 áreas
// intervenidas y 12 cuerpos de agua. Cada formación de la capa entra en el primer grupo cuyo
// patrón casa con su nombre.
export const GRUPOS_FORMACION = [
  { id: "bosques", color: "#2f6b3a", label: "bosques", art: "los", test: /^Bosques/ },
  { id: "arbustales", color: "#8a9a3b", label: "arbustales", art: "los", test: /^Arbustales/ },
  { id: "herbazales", color: "#d9b44a", label: "sabanas y otros herbazales", art: "las", test: /^(Sabanas|Herbazales)/ },
  { id: "intervenidas", color: "#b9b2a6", label: "áreas intervenidas", art: "las", test: /^Áreas intervenidas/,
    nota: "terreno donde ya no se reconoce la vegetación original: cultivos, pastos, plantaciones forestales, minas, industrias y ciudades", pagina: "53" },
  { id: "agua", color: "#4a90c2", label: "cuerpos de agua", art: "los", test: /^Cuerpos de agua/ },
];

// Paleta para fuentes nacionales (meta.fuentes de flora.json). Se asigna por
// nombre; las fuentes nuevas que aparezcan en los datos reciben un color de la
// paleta de reserva, sin tocar código.
// Colores de las regiones de paisaje (capa «Unidades de paisaje»), en el orden de la clasificación
// de Huber & Oliveira-Miranda (2010): A costas e islas, B llanuras bajas, C colinas, D montañas.
export const REGIONES_PAISAJE = [
  ["Costas e Islas", "Costas e islas", "#efd94f"],
  ["Llanuras bajas", "Llanuras bajas", "#8fd17a"],
  ["Colinas", "Colinas", "#dcc39a"],
  ["Montañas", "Montañas", "#8aa6c4"],
];

export const NATIONAL_SOURCE_COLORS = {
  "Nuevo Catálogo (2008)": "#2f6fb5",
  "WCVP / POWO (Kew)": "#4b4b4b",
  "GBIF (Herbario)": "#d9a21b",
  "PteridoPortal (Herbario)": "#a8661c",
  "Bibliografía regional y revisiones": "#c8553d",
};
export const FALLBACK_PALETTE = ["#5b8db8", "#b5651d", "#7a9e3b", "#9b59b6", "#c0392b", "#16a085", "#7f8c8d"];

// ---------------------------------------------------------------------------
// Capas del mapa (menú lateral estilo GFW).
// type: "areas" = polígonos seleccionables para análisis.
// ---------------------------------------------------------------------------
export const LAYER_GROUPS = [
  { id: "analizar", label: "Analizar", icon: "polygon" },
  { id: "relieve", label: "Relieve", icon: "mountain" },
  { id: "biodiversidad", label: "Distribución", icon: "leaf" },
  { id: "ecosistemas", label: "Ecosistemas", icon: "eco" },
  { id: "conservacion", label: "Áreas protegidas", icon: "shield" },
  { id: "agua", label: "Hidrografía", icon: "water" },
  { id: "literatura", label: "Literatura", icon: "book" },
  { id: "exploracion", label: "Exploración", icon: "grid" },
];

// Nivel de conocimiento botánico de cada cuadro (campo «k» de esfuerzo.geojson, 0 a 3). Los umbrales están en
// scripts/esfuerzo_muestreo.py → UMBRALES y llegan en meta.umbrales: aquí solo los nombres y colores.
export const NIVELES_CONOCIMIENTO = [
  { label: "Casi sin explorar", color: "#fdf1b8", frase: "El explorador casi no tiene colectas ni estudios de este lugar; puede haber estudios publicados que aún no incluye." },
  { label: "Poco explorado", color: "#c2dc80", frase: "Hay algunas colectas o estudios de esta zona." },
  { label: "Conocido a medias", color: "#5fa346", frase: "Hay una base de colectas o de estudios, y aún quedan especies por registrar." },
  { label: "Mejor conocido", color: "#17501c", frase: "Tiene muchas colectas y la mayoría de las especies esperadas ya están registradas." },
];

// Página «¿Dónde se ha muestreado la flora?»: parte mínima de un cuadro entero que debe ser tierra para entrar en
// la lista (deja fuera los trozos de costa y frontera).
export const MUESTREO_MIN_TIERRA = 0.5;

// Vistas de la capa «Esfuerzo de muestreo»: cada una muestra UN dato (campo `prop`), nunca una suma de fuentes.
// cortes: inicio de cada clase a partir de la segunda; nulo = color y texto de los cuadros sin ese dato.
// Cuadros rayados del «Resumen»: su nivel se debe a los estudios (esfuerzo.geojson → kb), no a las colectas
export const NIVEL_POR_ESTUDIOS = {
  label: "Rayado: el nivel se debe a los estudios",
  nota: "Con sus colectas de herbario solas, el cuadro estaría en un nivel más bajo.",
  corto: "por los estudios, no por las colectas",
};
export const ESFUERZO_VISTAS = [
  { id: "nivel", prop: "k", label: "Resumen", cortes: [1, 2, 3], colores: NIVELES_CONOCIMIENTO.map((n) => n.color), clases: NIVELES_CONOCIMIENTO.map((n) => n.label),
    nota: "Combina las colectas de herbario y los estudios publicados." },
  { id: "colectas", prop: "d", label: "Colectas", cortes: [0.5, 2, 8, 30, 100], colores: ["#f7fbe6", "#dcecae", "#b1d46c", "#74ab3c", "#3b7722", "#173f12"],
    clases: ["menos de 0,5", "0,5 a 2", "2 a 8", "8 a 30", "30 a 100", "100 o más"], nota: "Colectas de herbario por cada 100 km²." },
  { id: "completitud", prop: "c", label: "Completitud", cortes: [30, 40, 50, 60, 70], colores: ["#eaf4f7", "#bfe0e6", "#85c1d0", "#4797b8", "#236796", "#0d3460"],
    clases: ["menos de 30 %", "30 a 39 %", "40 a 49 %", "50 a 59 %", "60 a 69 %", "70 % o más"], nulo: { color: "#dedcd4", label: "Muy pocas colectas para calcularla" },
    nota: "Especies registradas en herbario, de las que se esperaría encontrar." },
  { id: "ultima", prop: "y", label: "Última colecta", cortes: [1980, 1990, 2000, 2010, 2020], colores: ["#fff5dc", "#fddca0", "#f9b45c", "#e67f2b", "#b64d12", "#6f2708"],
    clases: ["antes de 1980", "1980 a 1989", "1990 a 1999", "2000 a 2009", "2010 a 2019", "2020 o después"], nulo: { color: "#dedcd4", label: "Sin colectas" },
    nota: "Año del ejemplar de herbario más reciente." },
  { id: "estudios", prop: "e", label: "Estudios", cortes: [1, 2, 3, 6, 11], colores: ["#faf7fb", "#e2d6ea", "#c2a9d4", "#9b76b8", "#714796", "#43206a"],
    clases: ["ninguno", "solo de un área mayor que incluye el cuadro", "1 de un lugar del cuadro", "2 a 4", "5 a 9", "10 o más"], nota: "Obras publicadas que estudian el cuadro o un lugar de él." },
];

// Mapa de calor de las plantas del filtro (js/calor.js, js/views/mapa_calor.js). El radio es el que dice la leyenda.
export const CALOR = {
  radioKm: 25,
  paso: 0.05,   // grados por celda (unos 5,5 km)
  rampa: ["#ffe9a8", "#fdc25e", "#f58b35", "#dc4c25", "#a81d24", "#5e0a22"],
  accesos: [
    { label: "Todas", bio: "", threat: "" },
    { label: "Endémicas", bio: "0", threat: "" },
    { label: "Amenazadas (Libro Rojo)", bio: "", threat: "lr" },
    { label: "Amenazadas (UICN)", bio: "", threat: "iu" },
    { label: "Endémicas y amenazadas (Libro Rojo)", bio: "0", threat: "lr" },
  ],
};

export const LAYERS = [
  {
    id: "estados", group: "biodiversidad", areaType: "estado", selectable: true, defaultOn: true,
    label: "Riqueza de especies por estado",
    source: "estados", path: "data/estados.geojson", idProp: "id", nameProp: "name",
    citation: `Límites estatales: ${refCite("provitaEstados")}. Modelo de elevación SRTM: ${refCite("srtm")}.`,
    info: "Número de especies con al menos una de las evidencias activas en cada estado, tras aplicar los filtros taxonómicos.",
  },
  {
    id: "calor", group: "biodiversidad", areaType: "estado", selectable: true, defaultOn: false,
    label: "Mapa de calor",
    citation: `${refCite("gbif")}; ${refCite("pterido")}. Límites estatales: ${refCite("provitaEstados")}.`,
    info: `Dónde se concentran las plantas elegidas en «Filtrar plantas», por ejemplo las endémicas o las amenazadas. Cuenta especies distintas con ejemplares a menos de ${CALOR.radioKm} km de cada lugar; las que no tienen coordenadas no aparecen.`,
  },
  {
    id: "esfuerzo", group: "exploracion", areaType: "esfuerzo", selectable: true, defaultOn: false,
    label: "Esfuerzo de muestreo",
    path: "data/esfuerzo.geojson", nameProp: "nombre",
    citation: `Ejemplares: ${refCite("gbif")} y ${refCite("pterido")}. Estudios: obras regionales, protólogos y revisiones del explorador. Completitud: estimador Chao1 ${refParen("chao1")}.`,
    info: "Dónde se ha muestreado más la flora y dónde menos, en cuadros de 50 × 50 km: cuanto más oscuro, más conocido. Haz clic en un cuadro para ver sus colectas y sus estudios.",
  },
  {
    id: "municipios", group: "biodiversidad", areaType: "municipios", selectable: true, defaultOn: false,
    label: "Municipios",
    path: "data/municipios.geojson", nameProp: "name",
    citation: `${refCite("igvsbMunicipios")}; líneas simplificadas para dibujarlas.`,
    info: "Haz clic en un municipio para ver las plantas registradas en él. Las zonas donde los límites se solapan no tienen municipio asignado. El límite entre Andrés Mata y Bermúdez (Sucre) es el del INE (2001).",
  },
  {
    id: "gps", group: "biodiversidad", type: "points", defaultOn: false,
    label: "Ocurrencias georreferenciadas",
    source: "gps",
    citation: `${refCite("gbif")}; ${refCite("pterido")}. Coordenadas redondeadas a 3 decimales.`,
    info: "Cada punto es una coordenada única (≈110 m) de un taxón; el tamaño refleja el nº de registros. Respeta los filtros taxonómicos.",
  },
  {
    id: "cultivadas", group: "biodiversidad", type: "points", defaultOn: false,
    label: "Ejemplares cultivados (GBIF y PteridoPortal)",
    source: "cultivadas",
    citation: `${refCite("gbif")}; ${refCite("pterido")}. Ejemplares de plantas cultivadas (jardín botánico, vivero, arboreto, ejemplar vivo). Coordenadas redondeadas a 3 decimales.`,
    info: "Dónde se ha recolectado cada especie como planta cultivada. No es presencia silvestre: estos puntos no cuentan en los análisis de área ni dan altitud. Respeta los filtros taxonómicos.",
  },
  {
    id: "etiqueta", group: "biodiversidad", type: "points", defaultOn: false,
    label: "Ejemplares situados por su localidad",
    source: "ejemplaresEtiqueta",
    citation: `${refCite("gbif")} y fichas de los herbarios.`,
    info: "Ejemplares sin coordenadas que se han situado por la localidad de su etiqueta. El punto es aproximado (margen de hasta 10 km) y no cuenta como registro GPS. Respeta los filtros taxonómicos.",
  },
  {
    id: "ecosistemas", group: "ecosistemas", areaType: "ecosistemas", selectable: true, defaultOn: false,
    label: "Formaciones vegetales",
    path: PORTAL + "Altura_ecosistemas_estados_web.geojson", nameProp: "ecosistema",
    citation: `Mapa: ${refCite("ecosistemas")}. Categoría de riesgo: ${refCite("ecoFichas")}. Ambos en ${refCite("libroRojoEco")}.`,
    info: "Las 20 formaciones vegetales naturales de Venezuela. El color indica su riesgo de desaparecer a escala nacional según el Libro Rojo. Haz clic en una para ver su descripción, altitud y plantas.",
  },
  {
    id: "paisajes", group: "ecosistemas", areaType: "paisajes", selectable: true, defaultOn: false,
    label: "Unidades de paisaje",
    path: "data/paisajes.geojson", nameProp: "unidad",
    citation: `${refIn("ecosistemas")}, pp. 54-85, en ${refCite("libroRojoEco")}; capa del Geoportal de Provita.`,
    info: "Clasificación de los paisajes vegetales de Venezuela en regiones (costas e islas, llanuras bajas, colinas y montañas) y subregiones. El color indica la región. Haz clic en una unidad para analizar sus plantas.",
  },
  {
    id: "anp", group: "conservacion", areaType: "anp", selectable: true, defaultOn: false,
    label: "Áreas naturales protegidas",
    path: PORTAL + "parques_nacionales.geojson", nameProp: "nombre",
    citation: `${refCite("provitaANP")}.`,
    info: "Parques nacionales, monumentos naturales y otras figuras. El clic abre el informe completo del área, con los mismos criterios que cualquier zona.",
  },
  {
    id: "cuencas", group: "agua", areaType: "cuencas", selectable: true, defaultOn: false,
    label: "Cuencas hidrográficas",
    path: PORTAL + "cuencas_hidrograficas.geojson", nameProp: "Nombre",
    citation: `${refCite("provitaCuencas")}.`,
    info: "El clic abre el informe completo de la cuenca, con los mismos criterios que cualquier zona.",
  },
  {
    id: "zonas", group: "literatura", areaType: "zonas", selectable: true, defaultOn: false,
    label: "Áreas de estudio de obras regionales",
    path: PATHS.zonas, nameProp: "nombre", idProp: "id_obra",
    citation: "El sitio de cada estudio sale de las coordenadas, el mapa o la localidad que da la propia publicación.",
    info: "Dónde se hizo cada estudio de plantas. Pulsa un área o un punto para ver la publicación y las plantas que cita.",
  },
];

// Cómo se dibujó el área de un estudio (zonas_regionales.geojson → precision), en lenguaje llano
const PRECISION_AREA = [
  [/^lugar_de_la_obra/, "Lugar que nombra el estudio"],
  [/^coordenadas/, "Coordenadas que da el estudio"],
  [/^aproximado/, "Aproximado, según la descripción del estudio"],
  [/^esquematico/, "Esquemático"],
];
export function precisionArea(p) {
  const base = PRECISION_AREA.find(([re]) => re.test(p.precision || ""))?.[1] || "";
  // La fuente del polígono, sin el nombre del archivo; un código de municipio no le dice nada al lector
  const fuente = String(p.fuente_poligono || "").replace(/\s*\([^)]*\.geojson[^)]*\)/g, "").trim()
    .replace(/\b[A-Z]{2}\b(?: [A-Z]{2}\b)*/g, (t) => (t.split(" ").every((s) => STATES[s]) ? t.split(" ").map((s) => STATES[s]).join(", ") : t));
  return [base, /[a-z]/i.test(fuente) ? fuente : ""].filter(Boolean).join(": ");
}

// Mapas base y relieve: definidos en config_mapa.js (módulo propio para que la
// configuración cartográfica crezca sin tocar este archivo).
export { BASEMAPS, DEFAULT_BASEMAP, RELIEF } from "./config_mapa.js";

// ---------------------------------------------------------------------------
// Categorías de conservación
// ---------------------------------------------------------------------------
// Texto de una categoría para la interfaz. «NE» no es una categoría de riesgo
// sino la ausencia de evaluación: se muestra solo «No evaluada», sin el código.
export function consLabel(code) {
  const c = CONS[code];
  if (!c) return code;
  return c.noCode ? c.label : `${code} · ${c.label}`;
}

// En las tablas CSV se conserva el código oficial de la categoría, salvo
// «NE», que se escribe «No evaluada».
export function csvCons(code) { return CONS[code]?.noCode ? CONS[code].label : code; }

export const CONS_ORDER = ["EX", "EW", "ER", "CR", "EN", "VU", "NT", "LC", "DD", "NE"];
export const CONS = {
  EX: { label: "Extinta", explica: "Extinta: ya no queda ningún individuo vivo.", color: "#111111", ink: "#fff" },
  EW: { label: "Extinta en estado silvestre", explica: "Extinta en estado silvestre: solo sobrevive cultivada o fuera de su área natural.", color: "#542344", ink: "#fff" },
  ER: { label: "Extinta a nivel regional", explica: "Extinta a nivel regional: desapareció de Venezuela, pero vive en otros países.", color: "#6d28d9", ink: "#fff" },
  CR: { label: "En peligro crítico", explica: "En peligro crítico: riesgo de extinción extremadamente alto. Amenazada.", color: "#d81e05", ink: "#fff" },
  EN: { label: "En peligro", explica: "En peligro: riesgo de extinción muy alto. Amenazada.", color: "#fc7f3f" },
  VU: { label: "Vulnerable", explica: "Vulnerable: riesgo de extinción alto. Amenazada.", color: "#e8c900" },
  NT: { label: "Casi amenazada", explica: "Casi amenazada: está cerca de cumplir los criterios de amenaza.", color: "#a7c62a" },
  LC: { label: "Preocupación menor", explica: "Preocupación menor: no está amenazada por ahora.", color: "#60c659" },
  DD: { label: "Datos insuficientes", explica: "Datos insuficientes: falta información para saber si está amenazada.", color: "#a3a39a" },
  NE: { label: "No evaluada", explica: "Nadie ha evaluado todavía su riesgo. No significa que esté a salvo.", color: "#e3e3dc", noCode: true },
};
// Color del texto sobre el color de una categoría (blanco en las oscuras)
export const consInk = (code) => CONS[code]?.ink || "#222";
export const THREAT_LR = ["EX", "ER", "CR", "EN", "VU"];
export const THREAT_IUCN = ["EX", "EW", "CR", "EN", "VU"];

// Estatus biogeográfico: de dónde viene la planta. Mismo orden que flora.json → meta.bio_statuses (nombres).
// Las plantas invasoras y naturalizadas son subcategorías del estatus (INVASORAS[c].bio), no otra clasificación;
// que la presencia esté más o menos documentada es otra pregunta: RESPALDO_NIVELES (decisión del autor, 2026-12-20).
export const BIO_ESTATUS = [
  { color: "#c8553d", explica: "Solo crece de forma natural en Venezuela, según la WCVP. Si la especie se publicó después de la copia de la WCVP que usa el explorador, según la obra que la describe." },
  { color: "#6c9a1f", explica: "Crece de forma natural en Venezuela y también en otros países. Incluye las especies que POWO no registra en Venezuela y que ninguna fuente da como introducidas ni cultivadas." },
  { color: "#d9a21b", explica: "Llegó por acción humana y vive sin cultivo. Si una obra o el registro GRIIS dice cómo se comporta, figura en una de sus subcategorías." },
  { color: "#8a8a8a", explica: "En Venezuela solo se conoce sembrada." },
];
// Rótulo de una especie cuestionada (nivel 4, no se cuenta): su presencia está en duda, así que no se dice si es
// nativa o introducida (decisión del autor, 2026-12-30). No es un valor del estatus: flora.json no cambia.
export const ESTATUS_SIN_CONFIRMAR = {
  label: "Estatus sin confirmar",
  explica: "Su presencia en Venezuela está en duda, así que no se puede decir si es nativa o introducida.",
};
export const BIO_COLORS = BIO_ESTATUS.map((e) => e.color);

// Especie publicada después de la copia de la WCVP que usa el explorador (flora.json → meta.nombres_posteriores;
// scripts/nombres_posteriores.py). Única redacción de la nota: la usan la ficha y las páginas para buscadores.
export const notaPosterior = (N, fechaWcvp) => `Especie publicada el ${fechaLarga(N.fecha)} (${citaEnTexto(N.corta)}). Todavía no está en la copia de la WCVP que usa el explorador, del ${fechaLarga(fechaWcvp)}: el nombre y el autor son los de IPNI. ${N.frase
  ? `Figura como endémica porque esa obra solo la conoce de Venezuela («${N.frase}», p. ${N.p}); se revisará cuando POWO publique su distribución.`
  : `Según esa obra, vive también en ${N.otros}.`}`;

// Especie que POWO ya registra en Venezuela y la copia de la WCVP del explorador todavía no (scripts/powo_posterior.py).
export const notaPowoPosterior = (P, fechaWcvp) => `POWO la registra como ${P.e === "n" ? "nativa de" : "introducida en"} Venezuela (página consultada el ${fechaLarga(P.fecha)}). La copia de la WCVP que usa el explorador, del ${fechaLarga(fechaWcvp)}, todavía no lo recoge.`;

// Estados: nombres y región (de ESTADOS_META del portal original).
export const STATES = {
  AM: "Amazonas", AN: "Anzoátegui", AP: "Apure", AR: "Aragua", BA: "Barinas", BO: "Bolívar",
  CA: "Carabobo", CO: "Cojedes", DA: "Delta Amacuro", DF: "Distrito Capital y La Guaira (antiguo D. Federal)",
  DE: "Dependencias Federales", FA: "Falcón", GU: "Guárico", LA: "Lara", ME: "Mérida",
  MI: "Miranda", MO: "Monagas", NE: "Nueva Esparta", PO: "Portuguesa", SU: "Sucre",
  TA: "Táchira", TR: "Trujillo", YA: "Yaracuy", ZU: "Zulia",
};

export const PAGE_SIZE = 50;

// Estatus de la WCVP con que se guarda un sinónimo (flora.json → synonyms[i][2]), en español.
// Las etiquetas «Sinónimo» y «Variante ortográfica» ya las escribe build_web_data.py.
export const SYN_STATUS_ES = {
  Illegitimate: "Nombre ilegítimo", Invalid: "Nombre inválido",
  Orthographic: "Variante ortográfica (estatus de la WCVP)", Misapplied: "Nombre mal aplicado",
};
export const synStatus = (st) => SYN_STATUS_ES[st] || st;

// Respaldo de la presencia en Venezuela (scripts/auditar_respaldo_especies.py → data/respaldo.json).
// Única declaración de los niveles en la web: nombre, explicación en lenguaje llano (selector del catálogo
// y del mapa, ficha) y aviso visible. Los nombres son los de NIVELES_RESPALDO en el script. Las especies
// del nivel 4 no cuentan en ningún total (respaldo.json → meta.niveles_sin_contar; decisión del autor, 2026-12-20).
export const RESPALDO_NIVELES = {
  1: {
    color: "#6f9a24",   // diagrama de «Fuentes y método»
    label: "Reconocida por POWO",
    sencillo: "La lista mundial de Kew (POWO) la registra en Venezuela.",   // hoja «Cómo leer» del Excel
    explica: "POWO (Plants of the World Online, Kew), la referencia taxonómica del portal, la registra en Venezuela.",
    // En la ficha, con el estatus de la especie según la WCVP (wcvp.json → ven), p. ej. «introducida en Venezuela»
    explicaEspecie: "POWO (Plants of the World Online, Kew) la registra como {estatus}.",
  },
  2: {
    color: "#97bd3d",   // diagrama de «Fuentes y método»
    label: "Documentada en Venezuela, fuera de POWO",
    sencillo: "La lista mundial de Kew no la registra en Venezuela, pero sí obras sobre la flora del país o varios ejemplares de herbario.",   // hoja «Cómo leer» del Excel
    explica: "POWO no la registra en Venezuela, pero la documenta una obra venezolana (Hokche et al. 2008, obras regionales, protólogos, Libro Rojo) o el herbario: al menos 2 ejemplares, uno con coordenadas válidas, de una especie que POWO da nativa en un país vecino.",
    // En la ficha, según quién la documenta (respaldo.json → d)
    fichaPor: {
      "obra": "POWO no la registra en Venezuela, pero sí la citan obras sobre la flora del país.",
      "herbario": "POWO no la registra en Venezuela, pero hay al menos dos ejemplares recolectados en el país, y POWO la da nativa en un país vecino.",
      "obra y herbario": "POWO no la registra en Venezuela, pero la citan obras sobre la flora del país y hay ejemplares recolectados aquí.",
    },
  },
  3: {
    color: "#d9a21b",   // diagrama de «Fuentes y método»
    label: "Registro de herbario sin corroborar",
    sencillo: "Solo hay ejemplares de herbario y ninguna otra fuente los confirma. Conviene revisar su identificación.",   // hoja «Cómo leer» del Excel
    explica: "Solo la documentan ejemplares de herbario (GBIF o PteridoPortal) que no alcanzan el nivel 2: un único ejemplar, sin coordenadas válidas, de una especie que POWO no da nativa en ningún país vecino o con un registro que Hokche et al. (2008) dan como dudoso.",
    ficha: "Solo la respaldan ejemplares de herbario; lo explica el aviso de arriba.",
    aviso: {
      short: "Sin corroborar",
      cls: "pill-warn",
      alertCls: "respaldo-warn",
      nota: "Conviene revisar la identificación antes de darla por presente.",
    },
  },
  // Decisión del autor (2026-12-12): se siguen las revisiones taxonómicas. scripts/nombres_cuestionados.py
  // (afirmaciones) y scripts/auditar_respaldo_especies.py (regla cronológica).
  4: {
    color: "#8e3b2a",   // diagrama de «Fuentes y método»
    label: "Cuestionada por la bibliografía",
    sencillo: "Su presencia en Venezuela está en duda. No se cuenta entre las especies del país.",   // hoja «Cómo leer» del Excel
    explica: "POWO no la registra en Venezuela y Hokche et al. (2008) excluyen el nombre, o una revisión dice que está mal aplicado en el país o excluye la especie, o Kew solo la da en otra región del mundo y nada confirma la cita. Ninguna obra posterior la documenta en Venezuela (el Libro Rojo no basta, porque no es una revisión taxonómica). No cuenta en el total de especies.",
    ficha: "POWO no la registra en Venezuela y su presencia está en duda; lo explica el aviso de arriba. No se cuenta en el total de especies.",
    aviso: {
      short: "Cuestionada",
      cls: "pill-doubt",
      alertCls: "respaldo-doubt",
      titulo: "Esta especie no se cuenta en la flora de Venezuela",
      nota: "Los registros con este nombre pueden ser de otra planta.",
    },
  },
  // Control: hoy ninguna especie está en este nivel y la web no lo muestra (store.js → nivelesRespaldo)
  5: {
    color: "#c8553d",   // diagrama de «Fuentes y método»
    label: "Fuera de su área conocida",
    explica: "Solo la documentan ejemplares de herbario y POWO no la da nativa en el Neotrópico (Sudamérica, Centroamérica, Caribe y México).",
    aviso: {
      short: "Fuera de su área",
      cls: "pill-doubt",
      alertCls: "respaldo-doubt",
      nota: "Puede ser una identificación errónea, un error de etiqueta o una introducción que POWO no recoge.",
    },
  },
};
// Afirmaciones de la bibliografía que cuestionan la presencia de un nombre en Venezuela
// (respaldo.json → species[id].q = [clase, obra, año, página, texto, nombre]; scripts/nombres_cuestionados.py)
// `tipo` va en las tablas descargables; `frase` sigue a la obra en la ficha, y `otroNombre` la sustituye si la
// obra habla de otro nombre ({n}) que POWO une a esta especie.
// Motivos de la auditoría para el nivel 3 (respaldo.json → m), como los dice la ficha. Vacío: ya lo dice la frase.
export const RESPALDO_MOTIVOS = {
  "solo 1 ejemplar": "", "sin GPS válido": "",
  "sin evidencia estatal": "No se sabe en qué estado se recolectó.",
  "no nativa en país vecino": "POWO no la da como nativa en ningún país vecino.",
  "cultivada solo por GBIF (sin cita en obras venezolanas)": "GBIF la da como cultivada.",
  "Hokche et al. (2008) dan el registro de Venezuela como dudoso": "Hokche et al. (2008) consideran dudoso su registro en el país.",
};
export const NOMBRES_CUESTIONADOS = {
  excluida: { tipo: "excluye el nombre de la flora de Venezuela",
    frase: "no la acepta como planta de Venezuela", otroNombre: "no acepta para Venezuela el nombre {n}" },
  mal_aplicado: { tipo: "dice que el nombre está mal aplicado en Venezuela",
    frase: "dice que en Venezuela se ha usado este nombre, por error, para otra planta",
    otroNombre: "dice que en Venezuela se ha usado el nombre {n}, por error, para otra planta" },
  dudosa: { tipo: "da el registro de Venezuela como dudoso",
    frase: "considera dudoso que crezca en Venezuela", otroNombre: "considera dudoso el registro en Venezuela de {n}" },
  // data-curacion/nombres_fuera_de_area.csv (decisión del autor, 2026-12-29)
  fuera_de_area: { tipo: "solo da la especie en otra región del mundo",
    frase: "solo la registra en otra región del mundo", otroNombre: "solo registra {n} en otra región del mundo" },
};
// Endémica según POWO/WCVP que otras obras citan también fuera del país (scripts/endemismo_en_duda.py): sigue
// contando como endémica (decisión del autor, 2026-12-28). Etiqueta de la cabecera y nota de la ficha.
export const ENDEMISMO_DUDA = {
  short: "Endemismo en duda",
  titulo: { uno: "Otra obra la cita también fuera de Venezuela", varios: "Otras obras la citan también fuera de Venezuela", posible: "Una obra cree que también puede vivir fuera de Venezuela" },
  intro: "Según POWO/WCVP, esta especie solo vive en Venezuela, así que aquí se cuenta como endémica. Lo que dice la bibliografía:",
  posible: "la obra solo lo da como posible o probable",
  nota: "La diferencia puede deberse a que cada obra entiende la especie de otra manera, o a que falta incorporar o comprobar esos registros.",
};
// Título y cierre del recuadro en los niveles 2 y 3 (el 1 está en CUESTIONADA_POWO y el 4 en RESPALDO_NIVELES)
export const CUESTIONADA_DOCUMENTADA = {
  titulo: "Las fuentes no coinciden sobre su presencia en Venezuela",
  nota: "Otra obra sí la documenta en el país, así que la especie se cuenta.",
};
// Especie que POWO registra en Venezuela (nivel 1) pero que la bibliografía cuestiona: cuenta como presente
// (POWO manda) y la ficha lo dice (decisión del autor, 2026-12-12). Etiqueta de la cabecera y nota.
// Registro que el Nuevo Catálogo da como dudoso (clase «dudosa»): no anula ninguna obra; solo impide que el
// herbario baste para el nivel 2 (decisión del autor, 2026-12-12). Cabecera de la nota de la ficha.
export const REGISTRO_DUDOSO = {
  titulo: "Su presencia en Venezuela es dudosa",
  nota: "Solo hay ejemplares de herbario, y ninguna otra obra la confirma.",
};
export const CUESTIONADA_POWO = {
  short: "Cuestionada en la bibliografía",
  cls: "pill-warn",
  titulo: "Las fuentes no coinciden sobre su presencia en Venezuela",
  nota: "POWO, la referencia mundial que sigue este portal, sí la registra en el país, así que la especie se cuenta.",
};
// Plantas citadas como invasoras (scripts/invasoras.py → data/invasoras.json; decisión del autor, 2026-12-19).
// Subcategorías del estatus `bio` (índice de BIO_ESTATUS), que sigue a POWO/WCVP. Única declaración en la web:
// en el filtro son los valores «bio.clase» (store.js → estatusOpciones), p. ej. bio=2.natural.
export const INVASORAS = {
  natural: {
    bio: 2, label: "Invasora de ambientes naturales", short: "Invasora", cls: "pill-doubt",
    explica: "Planta introducida de grado 3 o más en la escala de Grande Allende (2021): se ha extendido por ambientes naturales o seminaturales de Venezuela.",
  },
  alterado: {
    bio: 2, label: "Naturalizada en ambientes alterados", short: "Citada como invasora de ambientes alterados", cls: "pill-warn",
    explica: "Planta introducida de grado 2 o 2,5 en la escala de Grande Allende (2021): se reproduce sola en bordes de camino, barbechos o plantaciones forestales. Esa obra usa «invasora» en sentido amplio; aquí se reserva para las que invaden ambientes naturales o así las llama otra fuente.",
  },
  otra: {
    bio: 2, label: "Citada como invasora por otra fuente", short: "Citada como invasora", cls: "pill-warn",
    explica: "Otra obra o el registro GRIIS la citan como invasora; Grande Allende (2021) no le da un grado, o le da menos de 3.",
  },
  nativa: {
    bio: 1, label: "Nativa según POWO, exótica según otra obra", short: "Nativa; otra obra la cita como exótica o invasora", cls: "pill-warn",
    explica: "Una obra la trata como exótica o invasora, pero POWO la da nativa de Venezuela. El portal sigue a POWO: la muestra como nativa y no la cuenta entre las invasoras.",
  },
};
// Escala de Cronk & Fuller (1995) tal como la usa Grande Allende (2021, p. 228)
export const GRADOS_INVASION = {
  2: "bordes de camino, barbechos o plantaciones forestales",
  3: "ambientes naturales o seminaturales",
  4: "ambientes naturales de alto valor de conservación",
  5: "puede causar extinciones locales",
};
export const gradoInvasion = (g) => `grado ${String(g).replace(".", ",")} (${GRADOS_INVASION[Math.floor(g)]}${g % 1 ? ", con invasividad intensa" : ""})`;

export const RESPALDO_ORDER = Object.keys(RESPALDO_NIVELES);
export const respaldoNivel = (n) => RESPALDO_NIVELES[n] || null;

// ---------------------------------------------------------------------------
// Estatus «… y cultivada» tal como lo imprime el Nuevo Catálogo (flora.json → meta.cultivada_catalogo,
// scripts/build_web_data.py; decisión del autor, 2026-12-08). El estatus de conteos y filtros (bio) no
// cambia: la especie sigue contando como endémica, nativa o introducida; la ficha añade «y cultivada».
// ---------------------------------------------------------------------------
export const ESTATUS_CULTIVADA = {
  0: "Endémica y cultivada",
  1: "Nativa y cultivada",
  2: "Introducida y cultivada",
};

// ---------------------------------------------------------------------------
// Correcciones de registros de herbario de GBIF y de PteridoPortal (scripts/calidad_gbif.py, la misma regla
// para cada fuente → data/correcciones_gbif.json). Única declaración de los textos: fuentes (`f` de cada
// entrada), tipos de corrección (`t`) y pistas (`pistas`). La ficha de la especie las muestra como nota en
// «Distribución en Venezuela» (views/taxon.js → correccionesBlock).
// ---------------------------------------------------------------------------
export const CORRECCIONES_GBIF = {
  fuentes: { G: "GBIF", P: "PteridoPortal" },
  tipos: {
    estado_declarado: { label: "Se siguió la etiqueta", efecto: "La coordenada parece errónea: cuenta el estado de la etiqueta, y el punto no se dibuja en el mapa." },
    coordenada: { label: "Se siguió la coordenada", efecto: "El estado de la etiqueta parece erróneo: cuenta el de la coordenada." },
    estado_localidad: { label: "Se siguió la localidad", efecto: "Ni el estado anotado ni la coordenada son correctos: cuenta el estado de la localidad, y el punto no se dibuja en el mapa." },
    pendiente: { label: "Sin resolver", efecto: "No se sabe cuál de los dos datos está mal: no cuenta en ningún estado ni se dibuja en el mapa, pero sí como planta recolectada en Venezuela." },
    excluir: { label: "Fuera de Venezuela", efecto: "La localidad está fuera de Venezuela: el ejemplar no se cuenta." },
    otro_pais: { label: "Fuera de Venezuela", efecto: "Figura en Venezuela por error: el ejemplar no se cuenta." },
    nicho: { label: "Punto a una altitud impropia de la especie", efecto: "El punto no se dibuja en el mapa; el ejemplar cuenta en ese estado solo si también lo dice su etiqueta." },
    coord_aprox: { label: "Coordenada aproximada", efecto: "La coordenada no marca el sitio exacto de la recolección, así que el punto no se dibuja en el mapa. Sí cuentan el estado y la altitud de la etiqueta." },
    coord_fuera: { label: "Coordenada fuera de Venezuela", efecto: "El punto no se dibuja en el mapa ni da estado: la etiqueta no dice en qué estado se recolectó." },
    coord_erronea: { label: "Coordenada errónea", efecto: "El punto no se dibuja en el mapa; cuenta el estado de la localidad que dice la etiqueta." },
    ident_dudosa: { label: "Registro dudoso para el lugar", efecto: "No cuenta en ningún estado, ni en el mapa ni para la altitud, hasta que alguien revise el ejemplar en el herbario." },
    redeterminado: { label: "Identificación en duda", efecto: "Aquí conserva su nombre, pero conviene revisar el ejemplar antes de citar la especie para Venezuela." },
    alt_atipica: { label: "Altitud poco creíble", efecto: "Puede ser un error al escribirla (por ejemplo, pies por metros): esa altitud no se usa, pero el ejemplar sigue contando." },
    alt_cumbre: { label: "Altitud imposible en ese estado", efecto: "Probable errata (por ejemplo, pies por metros): esa altitud no se usa, pero el ejemplar y su punto en el mapa siguen contando." },
  },
  pistas: {
    extranjero: "la localidad nombra un lugar de otro país",
    fuera_de_tierra: "la coordenada cae en el mar o fuera del país",
    tipografia: "un error típico de tecleo en la coordenada la devuelve al estado de la etiqueta",
    coordenada_comodin: "la institución usa esa misma coordenada para ejemplares de 3 o más estados",
    coordenada_de_relleno: "es una coordenada de relleno (centro del país o de un estado)",
    localidad_nombra_declarado: "la localidad nombra el estado de la etiqueta",
    localidad_nombra_coordenada: "la localidad nombra el estado de la coordenada",
    localidad_contradice_declarado: "la localidad nombra otro estado",
    altitud_apoya_declarado: "la altitud de la etiqueta encaja con el estado de la etiqueta y no con la coordenada",
    altitud_apoya_coordenada: "la altitud de la etiqueta encaja con la coordenada",
    gemela_en_declarado: "otros ejemplares de la misma localidad están en el estado de la etiqueta",
    gemela_en_coordenada: "otros ejemplares de la misma localidad están en el estado de la coordenada",
    catalogo_apoya_declarado: "Hokche et al. (2008) registran la especie en el estado de la etiqueta, no en el de la coordenada",
    catalogo_apoya_coordenada: "Hokche et al. (2008) registran la especie en el estado de la coordenada, no en el de la etiqueta",
    ejemplares_apoyan_declarado: "los demás ejemplares de la especie en la misma fuente están en el estado de la etiqueta y ninguno en el de la coordenada",
    ejemplares_apoyan_coordenada: "los demás ejemplares de la especie en la misma fuente están en el estado de la coordenada y ninguno en el de la etiqueta",
    duplicado_decidido: "duplicados de la misma colecta en otros herbarios, con la misma coordenada y el mismo estado, se decidieron así",
  },
};
