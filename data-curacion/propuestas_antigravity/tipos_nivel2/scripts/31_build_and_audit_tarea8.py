import csv
import json
import re
import sys
from pathlib import Path
import pymupdf

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
sys.path.insert(0, str(ROOT / "scripts"))
import citas

OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "tipos_nivel2"
CACHE = OUT / "ia_txt_cache"
PDFS = OUT / "pdfs_abiertos"
IMGS = OUT / "imagenes_verificacion"

# Remove oversized 40 MB secondary 2018 PDF; keep the two original Blumea 2005 protologue PDFs
big_pdf = PDFS / "Pirie_et_al_2018_PhytoKeys_112_Cremastosperma.pdf"
if big_pdf.exists():
    big_pdf.unlink()

# Exact columns of data-curacion/protologos_ubicacion.csv
PROTO_COLS = [
    "nombre_aceptado", "powo_id", "estados", "localidad", "alt_min", "alt_max",
    "evidencia", "ejemplares", "cita", "pagina", "url", "leido_en", "nota",
    "fuera_de_venezuela", "cultivada"
]

# 13 rows whose original protologues were READ verbatim (4 in Venezuela -> suben a nivel 2; 9 fuera_de_venezuela)
proto_rows = [
    # --- 4 TIPOS EN VENEZUELA (PUEDEN SUBIR DE NIVEL 3 A NIVEL 2) ---
    {
        "nombre_aceptado": "Nectandra moritziana",
        "powo_id": "466780-1",
        "estados": "AR",
        "localidad": "Colonia Tovar («Colonie Tovar in Columbien»)",
        "alt_min": "",
        "alt_max": "",
        "evidencia": "tipo",
        "ejemplares": "Moritz 908 (B; BM000993973)",
        "cita": "Nees von Esenbeck, C. G. 1848. Laurineae. En: J. F. Klotzsch, Beiträge zu einer Flora der Aequinoctial-Gegenden der neuen Welt. Linnaea 21: 487-526.",
        "pagina": "503-504",
        "url": "https://archive.org/details/mobot31753002428503",
        "leido_en": "Internet Archive mobot31753002428503 (BHL; imagen de p. 504 verificada)",
        "nota": "Nombre aceptado en WCVP (466780-1), donde figura erróneamente solo en Colombia por el uso decimonónico de «in Columbien». El protólogo imprime «Colonie Tovar in Columbien. Moritz n. 908.— Quina incolis» (Colonia Tovar, Aragua, Venezuela). Sube a nivel 2.",
        "fuera_de_venezuela": "",
        "cultivada": "",
    },
    {
        "nombre_aceptado": "Huperzia affinis",
        "powo_id": "77120504-1",
        "estados": "DF?",
        "localidad": "«Caraccas» (síntipo venezolano; otro síntipo en Pichincha, Ecuador)",
        "alt_min": "",
        "alt_max": "",
        "evidencia": "síntipo (sinónimo reemplazado Lycopodium affine Hook. & Grev., nom. illeg.)",
        "ejemplares": "Parker s.n. [1] (E00429087); Jameson s.n. (Pichincha)",
        "cita": "Greville, R. K. & W. J. Hooker. 1831. Enumeratio Filicum. Part I. Lycopodineae. Bot. Misc. 2: 360-403.",
        "pagina": "364",
        "url": "https://archive.org/details/mobot31753002221502",
        "leido_en": "Internet Archive mobot31753002221502 (BHL)",
        "nota": "Huperzia affinis Trevis. (77120504-1, aceptado en WCVP) es nom. nov. basado en Lycopodium affine Hook. & Grev. (nom. illeg., non Bory 1804). El protólogo imprime «Hab. Mountain of Pichincha, in Peru [Ecuador]. Professor W. Jameson. Caraccas. Mr. Parker». No imprime estado (ciudad o antigua provincia de Caracas): se marca DF?. Sube a nivel 2.",
        "fuera_de_venezuela": "",
        "cultivada": "",
    },
    {
        "nombre_aceptado": "Palicourea vagans",
        "powo_id": "181253-2",
        "estados": "",
        "localidad": "«Venezuela: Funck & Schlim 1296!» (síntipo venezolano; otro síntipo en Mt. Quindío, Colombia)",
        "alt_min": "",
        "alt_max": "",
        "evidencia": "síntipo",
        "ejemplares": "Funck & Schlim 1296 (BM000058157); Triana 131 (1666) (Colombia)",
        "cita": "Wernham, H. F. 1917. Tropical American Rubiaceae.—IX. J. Bot. 55: 279-285.",
        "pagina": "281-282",
        "url": "https://archive.org/details/journalofbotanyb55trim",
        "leido_en": "Internet Archive journalofbotanyb55trim (BHL)",
        "nota": "Nombre aceptado en WCVP (181253-2, donde aparece solo en Colombia). El protólogo imprime explícitamente «Venezuela: Funck & Schlim 1296!» sin estado (no se asigna estado). Sube a nivel 2; conviene revisar la etiqueta física de BM000058157 cuando el servidor de imágenes de NHMUK esté operativo para confirmar que Funck & Schlim 1296 no sea de Pamplona (Colombia).",
        "fuera_de_venezuela": "",
        "cultivada": "",
    },
    {
        "nombre_aceptado": "Pteris lechleri",
        "powo_id": "17213840-1",
        "estados": "",
        "localidad": "«Venezuela (Funk et Schlim. n. 599.)»",
        "alt_min": "",
        "alt_max": "",
        "evidencia": "tipo (sinónimo Pteris obscura Mett.)",
        "ejemplares": "Funck & Schlim 599 (BM013736914)",
        "cita": "Kuhn, M. 1869. Reliquiae Mettenianae. Linnaea 36: 41-169.",
        "pagina": "90-91",
        "url": "https://archive.org/details/mobot31753002428644",
        "leido_en": "Internet Archive mobot31753002428644 (BHL; imagen de p. 91 verificada)",
        "nota": "Pteris obscura Mett. (Linnaea 36: 90-91, 1869) es sinónimo aceptado de Pteris lechleri Mett. (17213840-1) en WCVP; el tipo de P. lechleri s. str. es de Perú (Lechler 2533). El protólogo de P. obscura imprime únicamente «Venezuela (Funk et Schlim. n. 599.).» en p. 91 (sin estado). Sube a nivel 2.",
        "fuera_de_venezuela": "",
        "cultivada": "",
    },
    # --- 9 PROTÓLOGOS LEÍDOS CUYO TIPO ESTÁ FUERA DE VENEZUELA (NO SUBEN A NIVEL 2) ---
    {
        "nombre_aceptado": "Acalypha membranacea",
        "powo_id": "337599-1",
        "estados": "",
        "localidad": "«Crescit in insula Cuba. (Ramon de la Sagra.)»",
        "alt_min": "",
        "alt_max": "",
        "evidencia": "tipo",
        "ejemplares": "Ramón de la Sagra s.n.",
        "cita": "Richard, A. 1850. Botánica. Fanerogamia ó plantas vasculares. En: R. de la Sagra, Historia física, política y natural de la isla de Cuba 11: 1-339. Arthus Bertrand, París.",
        "pagina": "204-205",
        "url": "https://archive.org/details/mobot31753000317229",
        "leido_en": "Internet Archive mobot31753000317229 (BHL)",
        "nota": "El tipo de A. membranacea A.Rich. es de Cuba. El ejemplar venezolano G00324464 (Fendler, Colonia Tovar / Biscaina) marcado «Syntype» en CJBG es en realidad síntipo de Acalypha schiedeana var. latifolia Müll.Arg. (Prodr. 15(2): 832, 1866: Fendler 1260, Biscayna = A. schiedeana, 1501-2), redeterminado por Levin (2005) como A. membranacea.",
        "fuera_de_venezuela": "Cuba",
        "cultivada": "",
    },
    {
        "nombre_aceptado": "Astrocasia jacobinensis",
        "powo_id": "963765-1",
        "estados": "",
        "localidad": "«In Brasiliae provincia Bahiensi prope \"Jacobine\" (Blanchet n. 3291!)»",
        "alt_min": "",
        "alt_max": "",
        "evidencia": "tipo (basiónimo Phyllanthus jacobinensis Müll.Arg.)",
        "ejemplares": "Blanchet 3291",
        "cita": "Müller, J. 1863. Euphorbiaceae. Vorläufige Mittheilungen aus dem für De Candolle's Prodromus bestimmten Manuscript über diese Familie. Linnaea 32: 1-126.",
        "pagina": "6",
        "url": "https://archive.org/details/linnaea32unse",
        "leido_en": "Internet Archive linnaea32unse (BHL)",
        "nota": "El tipo de Phyllanthus jacobinensis Müll.Arg. (= Astrocasia jacobinensis, 963765-1) es de Bahia, Brasil. El ejemplar INPA 160345 (1042660692, n.º 129816, Cerro de la Neblina) es un error de transcripción de INPA por Phyllanthus jablonskianus Steyerm. & Luteyn (Ann. Missouri Bot. Gard. 71: 317, 1984; Steyermark 129816, 282767-2).",
        "fuera_de_venezuela": "Brasil",
        "cultivada": "",
    },
    {
        "nombre_aceptado": "Cremastosperma stenophyllum",
        "powo_id": "77065689-1",
        "estados": "",
        "localidad": "Ecuador, Pichincha: Tinalandia, km 112 on road from Quito to Santo Domingo de los Colorados",
        "alt_min": "500",
        "alt_max": "1000",
        "evidencia": "tipo",
        "ejemplares": "Knapp & Mallet 6159 (QCNE; QCA)",
        "cita": "Pirie, M. D. 2005. New species of Cremastosperma (Annonaceae) from Colombia, Ecuador, and Panama. Blumea 50(1): 41-60. https://doi.org/10.3767/000651905X623274",
        "pagina": "56-58",
        "url": "https://repository.naturalis.nl/pub/525144/BLUM2005050001004.pdf",
        "leido_en": "PDF abierto en pdfs_abiertos/Pirie_2005_Blumea_50_41_60_stenophyllum.pdf (Naturalis)",
        "nota": "Endémica de Ecuador (Pichincha y Bolívar). El ejemplar venezolano INBIO:PORT:46232 (4603433662, Díaz & Niño 231, Carabobo, Río Morón) es en realidad isotipo de Cremastosperma venezuelanum Pirie (Blumea 50(1): 34-36, 2005, 77065679-1; PDF leído en pdfs_abiertos/Pirie_2005_Blumea_50_33_40_venezuelanum.pdf), mal ingresado como C. stenophyllum.",
        "fuera_de_venezuela": "Ecuador",
        "cultivada": "",
    },
    {
        "nombre_aceptado": "Dioscorea monadelpha",
        "powo_id": "1104644-2",
        "estados": "",
        "localidad": "«Bolivia: Chaco, Tatarenda (Fries a. 1902 no. 1543 ♂ — Typus in herb. Holm.!)»",
        "alt_min": "",
        "alt_max": "",
        "evidencia": "tipo (sinónimo Dioscorea friesii R.Knuth)",
        "ejemplares": "R. E. Fries 1543 (S)",
        "cita": "Knuth, R. 1925. Dioscoreaceae novae. I. Repert. Spec. Nov. Regni Veg. 21: 77-81.",
        "pagina": "77",
        "url": "https://archive.org/details/repertoriumspecbd21",
        "leido_en": "Internet Archive repertoriumspecbd21",
        "nota": "El tipo de Dioscorea friesii R.Knuth (sinónimo de D. monadelpha en WCVP) es Fries 1543 (Bolivia), NO Spruce 3083 (BM000938038, San Carlos de Río Negro, Amazonas), que heredó la etiqueta «Isotype» de otro nombre en NHMUK tras ser determinado por F. Ayala Flores como D. friesii.",
        "fuera_de_venezuela": "Bolivia",
        "cultivada": "",
    },
    {
        "nombre_aceptado": "Mendoncia orbicularis",
        "powo_id": "157184-2",
        "estados": "",
        "localidad": "«Ecuador. At the foot of Mt. Chimborazo, 923 m., fl. July, Spruce 6213»",
        "alt_min": "923",
        "alt_max": "923",
        "evidencia": "tipo",
        "ejemplares": "R. Spruce 6213",
        "cita": "Turrill, W. B. 1919. XXXI.—A revision of the genus Mendoncia. Bull. Misc. Inform. Kew 1919(10): 407-425. https://doi.org/10.2307/4111757",
        "pagina": "423",
        "url": "https://archive.org/details/mobot31753002257217",
        "leido_en": "Internet Archive mobot31753002257217 (BHL; imagen de pp. 423-424 verificada)",
        "nota": "El tipo de M. orbicularis Turrill es Spruce 6213 (Ecuador). El ejemplar venezolano BM000992426 (Spruce 3285, Casiquiare/Vasiva/Pacimoni) es tipo de Mendoncia obovata Lindau (Bull. Herb. Boissier 5: 646-647, 1897, 157182-2), especie aceptada y distinta en WCVP y mantenida aparte por el propio Turrill (p. 424).",
        "fuera_de_venezuela": "Ecuador",
        "cultivada": "",
    },
    {
        "nombre_aceptado": "Miconia inconspicua",
        "powo_id": "572608-1",
        "estados": "",
        "localidad": "Brasil, Minas Gerais, prope Caldas («Plantae Regnellianae ... II. 110»)",
        "alt_min": "",
        "alt_max": "",
        "evidencia": "tipo",
        "ejemplares": "Regnell II. 110",
        "cita": "Miquel, F. A. G. 1849. Melastomaceae. En: Plantae Regnellianae. Linnaea 22: 537-543.",
        "pagina": "542-543",
        "url": "https://archive.org/details/mobot31753002548839",
        "leido_en": "Internet Archive mobot31753002548839 (BHL)",
        "nota": "Miconia inconspicua Miq. es de Minas Gerais (Brasil). El ejemplar G00319557 (Spruce, prope Esmeralda, Amazonas) es isotipo de Acanthella conferta Cogn. (Fl. Bras. 14(4): 6-7, 1886, Spruce 3222; Unplaced en WCVP, basado en Melastoma confertum Vell. = Acanthella sprucei Hook.f., 323188-2), confundido por el backbone de GBIF con Miconia conferta Cogn. (= M. inconspicua).",
        "fuera_de_venezuela": "Brasil",
        "cultivada": "",
    },
    {
        "nombre_aceptado": "Polylepis ochreata",
        "powo_id": "206506-2",
        "estados": "",
        "localidad": "«Équateur : sur le versant occidental du Pichincha, h. 3600 m. (Jameson, exsicc., ann. 1856, n. 73)»",
        "alt_min": "3600",
        "alt_max": "3600",
        "evidencia": "tipo (basiónimo Acaena ochreata Wedd.)",
        "ejemplares": "Jameson 73",
        "cita": "Weddell, H. A. 1861. Chloris Andina: essai d'une flore de la région alpine des Cordillères de l'Amérique du Sud 2: 1-316. P. Bertrand, París.",
        "pagina": "240",
        "url": "https://archive.org/details/mobot31753002679485",
        "leido_en": "Internet Archive mobot31753002679485 (BHL)",
        "nota": "El tipo de Acaena ochreata Wedd. (= Polylepis ochreata, 206506-2) es de Pichincha, Ecuador. El ejemplar venezolano BM000602017 (Moritz 1120, Sierra Nevada, Páramo de la Culata) es isotipo de Polylepis hypargyrea Bitter (Bot. Jahrb. Syst. 45: 600-601, 1911), sinónimo en WCVP de Polylepis sericea Wedd. (310983-2), no de P. ochreata.",
        "fuera_de_venezuela": "Ecuador",
        "cultivada": "",
    },
    {
        "nombre_aceptado": "Terminalia corrugata",
        "powo_id": "77164560-1",
        "estados": "",
        "localidad": "«Serra Pontada regione montium Jutahy inter Almeirim et Prainha civitatis Pará» (basiónimo Buchenavia corrugata Ducke; sinónimo B. tomentosa Eichler en Bahia y Minas Gerais)",
        "alt_min": "",
        "alt_max": "",
        "evidencia": "tipo (basiónimo Buchenavia corrugata Ducke)",
        "ejemplares": "A. Ducke (HJBR 17677)",
        "cita": "Ducke, A. 1925. Plantes nouvelles ou peu connues de la région amazonienne (IIIe Partie). Arch. Jard. Bot. Rio de Janeiro 4: 1-208.",
        "pagina": "150",
        "url": "https://archive.org/details/archivosdojardim34jard",
        "leido_en": "Internet Archive archivosdojardim34jard (BHL)",
        "nota": "Tanto Buchenavia corrugata Ducke (Pará, Brasil) como B. tomentosa Eichler (Flora 49: 166, 1866: Bahia y Minas Gerais, Brasil) son tipos brasileños. El ejemplar venezolano G00177915 (Spruce 3453, Casiquiare/Vasiva/Pacimoni) es isolectotipo de Buchenavia reticulata Eichler (Flora 49: 166, 1866), sinónimo en WCVP de Terminalia pulcherrima (77164580-1), no de T. corrugata.",
        "fuera_de_venezuela": "Brasil",
        "cultivada": "",
    },
    {
        "nombre_aceptado": "Triolena spicata",
        "powo_id": "258514-2",
        "estados": "",
        "localidad": "«In montibus prov. Chocoensis Novo-Granatensium, ad alt. 600 ped. (Triana n. 3869)»",
        "alt_min": "183",
        "alt_max": "183",
        "evidencia": "tipo (basiónimo Diolena spicata Triana)",
        "ejemplares": "Triana 3869 (BM000953990)",
        "cita": "Triana, J. 1871. Les Mélastomacées. Trans. Linn. Soc. London 28(1): 1-188.",
        "pagina": "81",
        "url": "https://archive.org/details/mobot31753002271572",
        "leido_en": "Internet Archive mobot31753002271572 (BHL)",
        "nota": "Tipo de Chocó, Colombia (600 pies = ca. 183 m; publicado en 1871-1872). NHMUK codificó erróneamente BM000953990 (Triana 3869, colector registrado como «Anon.») como Venezuela con centroide genérico 7,1224 / -66,1696.",
        "fuera_de_venezuela": "Colombia",
        "cultivada": "",
    },
]

# 1. Check all citations with scripts/citas.revisar()
print("=== VALIDATING CITATIONS WITH scripts/citas.revisar() ===")
n_warn = 0
for r in proto_rows:
    probs = citas.revisar(r["cita"])
    if probs:
        n_warn += len(probs)
        print(f"  WARN [{r['nombre_aceptado']}]: {probs} -> {r['cita']}")
print(f"Total citation warnings: {n_warn}")

# 2. Write protologos_tipos.csv
with open(OUT / "protologos_tipos.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=PROTO_COLS)
    w.writeheader()
    w.writerows(proto_rows)
print(f"Wrote protologos_tipos.csv ({len(proto_rows)} rows)")

# 3. Build evaluacion_17_tipos.csv (all 17 Fase C types)
EVAL_COLS = [
    "especie_fase_c", "powo_id", "gbif_id", "institucion", "catalogo",
    "colector_numero", "nombre_wcvp_estatus", "nombre_realmente_tipificado",
    "especie_aceptada_del_ejemplar_en_wcvp", "protologo_leido", "pais_del_tipo_del_nombre_fase_c",
    "sube_a_nivel_2", "estado_propuesto", "resumen_prueba"
]
eval_rows = [
    ("Nectandra moritziana", "466780-1", "1055541646", "NHMUK", "BM000993973", "Moritz 908", "Aceptado", "Nectandra moritziana Klotzsch ex Nees (Linnaea 21: 503-504, 1848)", "Nectandra moritziana (466780-1)", "si", "Venezuela", "si", "AR", "Protólogo leído en IA mobot31753002428503 (imagen p. 504): «Colonie Tovar in Columbien. Moritz n. 908». Colonia Tovar es Aragua, Venezuela."),
    ("Huperzia affinis", "77120504-1", "PP5568221", "RBG", "E00429087", "C. S. Parker 1", "Aceptado (nom. nov. de Lycopodium affine Hook. & Grev.)", "Lycopodium affine Hook. & Grev. (Bot. Misc. 2: 364, 1831)", "Huperzia affinis (77120504-1)", "si", "Venezuela y Ecuador (síntipos)", "si", "DF?", "Protólogo leído en IA mobot31753002221502 (p. 364): «Mountain of Pichincha, in Peru [Ecuador]. Professor W. Jameson. Caraccas. Mr. Parker». Estado dudoso (ciudad o provincia histórica) -> DF?."),
    ("Palicourea vagans", "181253-2", "1057266211", "NHMUK", "BM000058157", "Funck & Schlim 1296", "Aceptado", "Palicourea vagans Wernham (J. Bot. 55: 281-282, 1917)", "Palicourea vagans (181253-2)", "si", "Venezuela y Colombia (síntipos)", "si", "", "Protólogo leído en IA journalofbotanyb55trim (p. 282): «Colombia: Mt. Quindio... Triana 131 (1666)! Venezuela: Funck & Schlim 1296!». No imprime estado."),
    ("Pteris lechleri", "17213840-1", "3981046807", "NHMUK", "BM013736914", "Funck & Schlim 599", "Aceptado (Pteris obscura Mett. es sinónimo en WCVP)", "Pteris obscura Mett. (Linnaea 36: 90-91, 1869)", "Pteris lechleri (17213840-1)", "si", "Venezuela (sinónimo P. obscura; P. lechleri s. str. en Perú)", "si", "", "Protólogo de P. obscura leído en IA mobot31753002428644 (imagen p. 91): «Venezuela (Funk et Schlim. n. 599.).». Sin estado impreso. Sinónimo aceptado de P. lechleri en WCVP."),
    ("Acalypha membranacea", "337599-1", "1144570642", "CJBG", "G00324464", "Fendler [1260]", "Aceptado", "Acalypha schiedeana var. latifolia Müll.Arg. (Linnaea 34: 20, 1865; Prodr. 15(2): 832, 1866)", "Acalypha schiedeana (1501-2)", "si", "Cuba", "no", "", "Protólogo de A. membranacea leído en IA mobot31753000317229 (p. 204): Cuba (R. de la Sagra). G00324464 (Fendler, Biscaina) es síntipo de A. schiedeana var. latifolia (Prodr. 15(2): 832), redeterminado por Levin (2005)."),
    ("Anthodiscus klugii", "15005-2", "1042545095", "INPA", "215495", "«Mike Hopkins 397» (1995-04)", "Aceptado", "Ninguno (error de curación INPA)", "No aplicable (colecta de 1995; duplicado en MO = Knab-Vispo & Rodríguez 397)", "no (obra cerrada: Brittonia 23: 443, 1971)", "No leído (WCVP: Ecuador a W Bolivia)", "no", "", "Ejemplar colectado en abril de 1995, 24 años después del protólogo (1971). INPA asignó erróneamente colector «Mike Hopkins» y «Isótipo». No se cita obra cerrada no leída."),
    ("Astrocasia jacobinensis", "963765-1", "1042660692", "INPA", "160345", "Steyermark & Luteyn 129816 (INPA: «Mike Hopkins»)", "Aceptado (basiónimo Phyllanthus jacobinensis Müll.Arg.)", "Phyllanthus jablonskianus Steyerm. & Luteyn (Ann. Missouri Bot. Gard. 71: 317, 1984)", "Phyllanthus jablonskianus (282767-2)", "si", "Brasil (Bahia)", "no", "", "Protólogo de P. jacobinensis leído en IA linnaea32unse (p. 6): «In Brasiliae provincia Bahiensi prope Jacobine (Blanchet n. 3291!)». INPA mal-transcribió P. jablonskianus (Steyermark 129816, leído en IA mobot31753003566384 p. 317)."),
    ("Cremastosperma stenophyllum", "77065689-1", "4603433662", "INBIO", "46232", "W. Díaz & S. M. Niño 231 [30|2]", "Aceptado", "Cremastosperma venezuelanum Pirie (Blumea 50: 34-36, 2005)", "Cremastosperma venezuelanum (77065679-1)", "si", "Ecuador (Pichincha)", "no", "", "Ambos PDF de Blumea 50(1) (2005) leídos en pdfs_abiertos/. C. stenophyllum (p. 56-58) es de Ecuador (Knapp & Mallet 6159). INBIO 46232 (Díaz & Niño 231, Carabobo) es isotipo de C. venezuelanum (p. 34-36)."),
    ("Dioscorea monadelpha", "1104644-2", "1057615494", "NHMUK", "BM000938038", "Spruce 3083", "Aceptado (D. friesii R.Knuth es sinónimo en WCVP)", "Otro nombre no especificado en ficha NHMUK (NO D. friesii)", "Indeterminado (Spruce 3083 det. F. Ayala Flores como D. friesii)", "si", "Bolivia (sinónimo D. friesii)", "no", "", "Protólogo de D. friesii leído en IA repertoriumspecbd21 (p. 77): «Bolivia: Chaco, Tatarenda (Fries a. 1902 no. 1543)». Spruce 3083 (Amazonas) no es tipo de D. friesii."),
    ("Mendoncia orbicularis", "157184-2", "1056411355", "NHMUK", "BM000992426", "Spruce 3285", "Aceptado", "Mendoncia obovata Lindau (Bull. Herb. Boissier 5: 646-647, 1897)", "Mendoncia obovata (157182-2)", "si", "Ecuador (Chimborazo)", "no", "", "Protólogo de M. orbicularis leído en IA mobot31753002257217 (imagen p. 423): «Ecuador. At the foot of Mt. Chimborazo, 923 m., Spruce 6213». Spruce 3285 es tipo de M. obovata Lindau (leído en IA bulletindelherbi05herb p. 646-647 y Turrill p. 424)."),
    ("Miconia ellsworthii", "77207777-1", "1057158387", "NHMUK", "BM001008306", "Moritz 945", "Aceptado (nom. nov. de Clidemia killipii Gleason)", "Calophysa testiculata Triana (Trans. Linn. Soc. London 28: 140, 1871 publ. 1872)", "Miconia neopilosa (77207921-1)", "si (C. testiculata); no (C. killipii 1941 cerrada)", "No leído para C. killipii (WCVP: W Colombia); C. testiculata en Colombia y Mérida", "no", "", "BM001008306 (Moritz 945) lleva verbatim «Clidemia killipii var. testiculata (Triana) L.Uribe» y es síntipo de Calophysa testiculata Triana (leído en IA mobot31753002271572 p. 140) = Miconia neopilosa (77207921-1). GBIF perdió el rango varietal (TAXON_MATCH_HIGHERRANK)."),
    ("Miconia inconspicua", "572608-1", "1144572040", "CJBG", "G00319557", "Spruce [3222]", "Aceptado", "Acanthella conferta Cogn. (Fl. Bras. 14(4): 6-7, 1886, Unplaced en WCVP; basado en Melastoma confertum Vell.)", "Acanthella sprucei (323188-2)", "si", "Brasil (Minas Gerais)", "no", "", "Protólogo de M. inconspicua leído en IA mobot31753002548839 (p. 542-543): Brasil, Caldas (Regnell II. 110). G00319557 (Spruce 3222, Esmeralda) es Acanthella conferta Cogn. (leído en IA mobot31753002771480 p. 6-7) = A. sprucei; GBIF lo confundió con Miconia conferta Cogn."),
    ("Passiflora pamplonensis", "675302-1", "1056176104", "NHMUK", "BM000601937", "Funck & Schlim 1385", "Aceptado", "Passiflora pamplonensis Planch. & Linden (Ann. Sci. Nat. Bot. sér. 5, 17: 137, 1873)", "Passiflora pamplonensis (675302-1)", "no (tomo 17 sér. 5 Bot. 1873 no disponible en IA)", "No leído (WCVP: Colombia, Santander)", "no", "", "Protólogo de 1873 no hallado en abierto en IA (los tomos digitalizados son Zoología o serie 4). NHMUK usa centroide genérico de Venezuela (7,1224 / -66,1696) sin localidad; WCVP asigna Colombia (Santander). Sin lectura directa, no se integra."),
    ("Philodendron meraense", "77204542-1", "1261061966", "MO", "363720", "Steyermark, Davidse & Stoddart 122927", "Aceptado", "«Philodendron maraense Croat» (nombre manuscrito inédito, ausente en WCVP/IPNI)", "No publicado (Distrito Mara, Zulia)", "no (Webbia 74: 221, 2019 sin PDF abierto directo)", "No leído (WCVP: Ecuador)", "no", "", "Imagen directa de MO 3320666 (Tropicos 363720) verificada: etiqueta manuscrita «Philodendron maraense Croat, det. Thomas Croat, 2019» (Distrito Mara, Zulia). GBIF lo emparejó por similitud ortográfica con P. meraense Croat (2019, Ecuador)."),
    ("Polylepis ochreata", "206506-2", "1057469435", "NHMUK", "BM000602017", "Moritz 1120", "Aceptado (basiónimo Acaena ochreata Wedd.)", "Polylepis hypargyrea Bitter (Bot. Jahrb. Syst. 45: 600-601, 1911)", "Polylepis sericea (310983-2)", "si", "Ecuador (Pichincha)", "no", "", "Protólogo de A. ochreata leído en IA mobot31753002679485 (p. 240): Ecuador, Pichincha, 3600 m (Jameson 73). Moritz 1120 (Páramo de la Culata, Mérida) es isotipo de P. hypargyrea Bitter (leído en IA mobot31753002221072 p. 600-601) = P. sericea Wedd."),
    ("Terminalia corrugata", "77164560-1", "1144607169", "CJBG", "G00177915", "Spruce 3453", "Aceptado (basiónimo Buchenavia corrugata Ducke; syn. B. tomentosa Eichler)", "Buchenavia reticulata Eichler (Flora 49: 166, 1866)", "Terminalia pulcherrima (77164580-1)", "si", "Brasil (Pará; sinónimo B. tomentosa en Bahia/Minas Gerais)", "no", "", "Protólogos de B. corrugata (IA archivosdojardim34jard p. 150: Pará) y B. tomentosa (IA mobot31753002307137 p. 166: Bahia/Minas Gerais) leídos. G00177915 (Spruce 3453) tiene typifiedName=Buchenavia reticulata Eichler (= T. pulcherrima, 77164580-1)."),
    ("Triolena spicata", "258514-2", "1056554272", "NHMUK", "BM000953990", "Triana 3869 (NHMUK: «Anon.»)", "Aceptado (basiónimo Diolena spicata Triana)", "Diolena spicata Triana (Trans. Linn. Soc. London 28: 81, 1871 publ. 1872)", "Triolena spicata (258514-2)", "si", "Colombia (Chocó)", "no", "", "Protólogo de D. spicata leído en IA mobot31753002271572 (p. 81): «In montibus prov. Chocoensis Novo-Granatensium, ad alt. 600 ped. (Triana n. 3869)». Error de país en NHMUK."),
]

with open(OUT / "evaluacion_17_tipos.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(EVAL_COLS)
    w.writerows(eval_rows)
print(f"Wrote evaluacion_17_tipos.csv ({len(eval_rows)} rows)")

# 4. MANDATORY VERIFICATION AUDIT: re-open every single original source file (17/17)!
print("\n=== MANDATORY 17/17 RE-VERIFICATION AUDIT (RE-OPENING PRIMARY SOURCES) ===")
audit_checks = [
    ("1. Nectandra moritziana", "IA mobot31753002428503 + img p.504", CACHE / "mobot31753002428503_djvu.txt", r"Colonie Tovar.*908"),
    ("2. Huperzia affinis", "IA mobot31753002221502 p.364", CACHE / "mobot31753002221502_djvu.txt", r"Caraccas\.\s*Mr\.\s*Parker"),
    ("3. Palicourea vagans", "IA journalofbotanyb55trim p.282", CACHE / "journalofbotanyb55trim_djvu.txt", r"Yenezuela:.*12.*G!|Venezuela:.*1296"),
    ("4. Pteris lechleri (P. obscura)", "IA mobot31753002428644 + img p.91", CACHE / "mobot31753002428644_djvu.txt", r"Pteris obscura Mett"),
    ("5. Acalypha membranacea", "IA mobot31753000317229 p.204", CACHE / "mobot31753000317229_djvu.txt", r"ACALYPHA MEMBRANACEA.*Crescit in insula Cuba"),
    ("6. Anthodiscus klugii", "GBIF verbatim 1042545095", OUT / "tipos_17_verbatim.json", r"1995-04.*215495|215495.*1995-04"),
    ("7. Astrocasia jacobinensis", "IA linnaea32unse p.6 + AnnMO71 p.317", CACHE / "linnaea32unse_djvu.txt", r"Ph\.\s*jacobinensis.*Jacobine.*3291"),
    ("8. Cremastosperma stenophyllum", "PDF Pirie 2005 Blumea 50:56-58", PDFS / "Pirie_2005_Blumea_50_41_60_stenophyllum.pdf", r"C\.\s*stenophyllum.*Ecuador"),
    ("9. Dioscorea monadelpha (D. friesii)", "IA repertoriumspecbd21 p.77", CACHE / "repertoriumspecbd21_djvu.txt", r"Dioscorea Friesii.*Bolivia: Chaco, Tatarenda.*1543"),
    ("10. Mendoncia orbicularis", "IA mobot31753002257217 img p.423 + BullHerbBoiss5 p.647", CACHE / "bulletindelherbi05herb_djvu.txt", r"Mendoncia obovata.*Spruce n\.\s*3285"),
    ("11. Miconia ellsworthii (C. testiculata)", "IA mobot31753002271572 p.140", CACHE / "mobot31753002271572_djvu.txt", r"TESTICULATA.*Andium Meridensium"),
    ("12. Miconia inconspicua", "IA mobot31753002548839 p.542 + FlBras14_4 p.6-7", CACHE / "mobot31753002771480_djvu.txt", r"ACANTHELLA CONFERTA.*Esmeralda.*3222"),
    ("13. Passiflora pamplonensis", "WCVP + GBIF verbatim 1056176104", OUT / "wcvp_17_full.json", r"Passiflora pamplonensis.*Colombia \(Santander\)"),
    ("14. Philodendron meraense", "GBIF verbatim 1261061966 + img MO363720", OUT / "tipos_17_verbatim.json", r"Philodendron maraense Croat & Mines"),
    ("15. Polylepis ochreata", "IA mobot31753002679485 p.240 + BotJahrb45 p.601", CACHE / "mobot31753002679485_djvu.txt", r"OCHREATA.*Pichincha.*3600"),
    ("16. Terminalia corrugata", "IA archivosdojardim34jard p.150 + Flora49 p.166", CACHE / "archivosdojardim34jard_djvu.txt", r"Buchenavia corrugata.*Serra Pontada.*Pará"),
    ("17. Triolena spicata", "IA mobot31753002271572 p.81", CACHE / "mobot31753002271572_djvu.txt", r"Chocoensis Novo-Granaten.*3869"),
]

n_pass = 0
for label, src, fpath, pat in audit_checks:
    if fpath.suffix == ".pdf":
        doc = pymupdf.open(fpath)
        txt = "\n".join(pg.get_text() for pg in doc)
    else:
        txt = fpath.read_text(encoding="utf-8", errors="replace")
    txt_flat = re.sub(r"\s+", " ", txt)
    ok = bool(re.search(pat, txt_flat, re.IGNORECASE))
    if ok:
        n_pass += 1
    print(f"  [{'PASS' if ok else 'FAIL'}] {label:42s} | {src}")
print(f"Audit score: {n_pass}/{len(audit_checks)}")
