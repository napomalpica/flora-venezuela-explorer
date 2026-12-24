"""
14_build_pilot_tables.py
Genera y valida los tres CSV entregables de la Fase 0 (Piloto) en 0_piloto/:
  - ejemplares.csv
  - correcciones.csv
  - especies_revisadas.csv
Todo sale de los registros verificados de gbif_venezuela_completa.zip, museum_portals_cache.json,
lecturas directas de imagen (lotes 1-5), local_dups_and_wcvp.json, lugares_obras.csv,
ubicacion_obras.csv, nominatim_cache.json y GeoValidator (estados, municipios, centroides, SRTM).
"""
import csv
import json
import os
import re
import sys

BASE = r"C:\proyectos\portal_web_flora_venezuela"
PILOT = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto")
CACHE = os.path.join(PILOT, "cache")
sys.path.insert(0, os.path.join(PILOT, "scripts"))
from geo_utils import GeoValidator

VALID_ESTADOS = {
    "AM", "AN", "AP", "AR", "BA", "BO", "CA", "CO", "DA", "DE", "DF", "FA",
    "GU", "LA", "ME", "MI", "MO", "NE", "PO", "SU", "TA", "TR", "YA", "ZU"
}

EJ_COLS = [
    "gbif_id", "institucion", "codigo_barras", "nombre_en_ejemplar", "nombre_portal", "powo_id",
    "colector", "numero", "fecha", "etiqueta_transcrita", "leido_en", "estado", "municipio",
    "nivel", "lat", "lon", "incertidumbre_m", "origen_coordenada", "fuente_toponimo",
    "altitud_m", "cultivada", "tipo", "determinador", "anio_det", "url_museo", "url_imagen",
    "confianza", "nota"
]

CORR_COLS = [
    "gbif_id", "especie", "powo_id", "dato", "valor_actual", "valor_correcto",
    "prueba", "url_museo", "confianza"
]

ESP_COLS = [
    "powo_id", "nombre", "herbarios_consultados", "ejemplares_leidos", "resultado", "nota"
]

# ==============================================================================
# 1. EJEMPLARES (30 especies de prioridad 1, deduplicados por colector+numero)
# ==============================================================================
ejemplares = [
    # [01] Anthurium angustatum (84554-1) - P/BR
    dict(
        gbif_id="439303712", institucion="P", codigo_barras="P00129680",
        nombre_en_ejemplar="Pothos angustatus Kunth", nombre_portal="Anthurium angustatum", powo_id="84554-1",
        colector="A. J. A. Bonpland & F. W. H. A. von Humboldt", numero="s.n.", fecha="",
        etiqueta_transcrita="Crescit in sylvis orinocensibus inter Rio Mataveni et rupem Aricagua. (Prov. de la Nueva Guayana. / habitat ad Orenocum.",
        leido_en="imagen", estado="", municipio="", nivel="pais",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="isotype", determinador="Kunth", anio_det="1815",
        url_museo="https://science.mnhn.fr/institution/mnhn/collection/p/item/p00129680",
        url_imagen="http://mediaphoto.mnhn.fr/media/1443763168169uVFyN1b53ncyHTfN",
        confianza="media",
        nota="Duplicados GBIF: 436972661 (P00129681), 2997091125 (REFLORA P00129681), 2997323218 (REFLORA P00129680). Rio Mataveni es afluente colombiano del Orinoco frente a Amazonas; etiqueta cita Prov. de la Nueva Guayana (siglo XIX) sin precisar margen venezolana/colombiana ni estado actual."
    ),
    # [02] Besleria ardens (378080-1) - P/BR
    dict(
        gbif_id="1839374243", institucion="BR", codigo_barras="BR0000005108329",
        nombre_en_ejemplar="Besleria ardens Decne.", nombre_portal="Besleria ardens", powo_id="378080-1",
        colector="N. Funck & L. J. Schlim", numero="116", fecha="1846-01/1846-02",
        etiqueta_transcrita="Venezuela, prov. de Caracas, Galipan. Hauteur 5000 pds, fl. en fevrier 184[ilegible]",
        leido_en="imagen", estado="DF", municipio="Vargas", nivel="punto",
        lat="10.560469", lon="-66.875796", incertidumbre_m="4000",
        origen_coordenada="georreferenciada", fuente_toponimo="Nominatim (Topo Galipán, San Antonio de Galipán, Parroquia Macuto, Mun. Vargas, DF)",
        altitud_m="1624", cultivada="no", tipo="type", determinador="J. L. Clark", anio_det="2002",
        url_museo="https://www.botanicalcollections.be/specimen/BR0000005108329",
        url_imagen="https://www.botanicalcollections.be/specimen/BR0000005108329",
        confianza="alta",
        nota="Duplicados GBIF: 439496287 (P00606340, 'Venezuela, prov. de Caracas, Galipan, 1846. fl. en jan.'), 437498182 (P00606341, 'Venezuela, prov. de Caracas. 3500 pds.'), 1144610662 (G00370705, 1350 m). Error en GBIF MNHN: interpreta '3500 pds.' (pieds franceses ≈ 1137 m) como 3500 m; BR imprime '5000 pds' (≈ 1624 m), concordante con SRTM de Galipán (1105-2139 m)."
    ),
    # [03] Encyclia hermentiana (630954-1) - P/BR
    dict(
        gbif_id="439118174", institucion="P", codigo_barras="P00410680",
        nombre_en_ejemplar="Encyclium hermentianum Brongn. ex Neumann", nombre_portal="Encyclia hermentiana", powo_id="630954-1",
        colector="Quesnel", numero="s.n.", fecha="1845-07",
        etiqueta_transcrita="Hort. Bot. PARISIENSIS. Anno 1845. Julio / mr Quesnel. Havre / Laguayra.",
        leido_en="imagen", estado="", municipio="", nivel="pais",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="si", tipo="type", determinador="A. Brongniart", anio_det="1845",
        url_museo="https://science.mnhn.fr/institution/mnhn/collection/p/item/p00410680",
        url_imagen="http://mediaphoto.mnhn.fr/media/14423583169000upDr3rfmZWdVOgu",
        confianza="media",
        nota="Duplicado GBIF REFLORA del mismo pliego: 2997349482. Cultivada en Hort. Bot. Parisiensis (1845); 'Laguayra' en el siglo XIX puede ser solo el puerto de envío, no el sitio silvestre de colecta."
    ),
    # [04] Peperomia pyrifolia (679589-1) - P/BR
    dict(
        gbif_id="438682381", institucion="P", codigo_barras="P00669284",
        nombre_en_ejemplar="Peperomia pyrifolia Kunth", nombre_portal="Peperomia pyrifolia", powo_id="679589-1",
        colector="A. J. A. Bonpland & F. W. H. A. von Humboldt", numero="391", fecha="",
        etiqueta_transcrita="AMÉRIQUE ÉQUATORIALE. no. 391. [ficha MNHN añade de Nov. gen. sp.: Crescit in fissuris rupium et ad arbores in Nova Andalusia, prope coenobium Caripense]",
        leido_en="imagen", estado="", municipio="", nivel="pais",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="holotype", determinador="Kunth", anio_det="",
        url_museo="https://science.mnhn.fr/institution/mnhn/collection/p/item/p00669284",
        url_imagen="http://mediaphoto.mnhn.fr/media/1443861519021jaaipqaC3nVwjwnJ",
        confianza="media",
        nota="La etiqueta física del pliego solo imprime 'AMÉRIQUE ÉQUATORIALE. no. 391.'; la localidad 'prope coenobium Caripense' (Caripe, Monagas) no está escrita en la etiqueta sino añadida entre corchetes por MNHN desde el protólogo (Nov. Gen. Sp.). Queda en nivel pais como etiqueta; el protólogo corresponde a evidencia 'pro' aparte."
    ),
    # [05] Anguloa × ruckeri (616518-1) - P/BR
    dict(
        gbif_id="437486979", institucion="P", codigo_barras="P00449411",
        nombre_en_ejemplar="Anguloa ruckeri Lindl.", nombre_portal="Anguloa × ruckeri", powo_id="616518-1",
        colector="N. Funck & L. J. Schlim", numero="1493", fecha="1847-05",
        etiqueta_transcrita="Venezuela, prov. de Merida. Hauteur 6000 -. terrestre. 1847. fl. en Mai.",
        leido_en="imagen", estado="ME", municipio="", nivel="estado",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="1949", cultivada="no", tipo="", determinador="", anio_det="",
        url_museo="https://science.mnhn.fr/institution/mnhn/collection/p/item/p00449411",
        url_imagen="http://mediaphoto.mnhn.fr/media/1441306258209L6Ya12WBQq2V6UFx",
        confianza="media",
        nota="Duplicado GBIF REFLORA del mismo pliego: 2997330967 (además duplicados en BR 4072669007/4072749635 bajo Anguloa hohenlohii). Error en GBIF MNHN: registra 'Hauteur 6000' como 6000 m; Funck & Schlim usaban pieds franceses (6000 pds ≈ 1949 m). Confianza media porque 'prov. de Merida' en 1847 incluía parte del actual Táchira."
    ),
    # [06] Chamaecrista cultrifolia (54434-2) - P/BR (5 colectas distintas)
    dict(
        gbif_id="464816853", institucion="P", codigo_barras="P00679257",
        nombre_en_ejemplar="Cassia cultrifolia Kunth", nombre_portal="Chamaecrista cultrifolia", powo_id="54434-2",
        colector="A. J. A. Bonpland & F. W. H. A. von Humboldt", numero="s.n.", fecha="",
        etiqueta_transcrita="Orinoco [Nov. gen. sp. : Crescit ad ripam fluminis Orinoci]",
        leido_en="ficha_museo", estado="", municipio="", nivel="pais",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="holotype", determinador="Kunth", anio_det="",
        url_museo="https://science.mnhn.fr/institution/mnhn/collection/p/item/p00679257",
        url_imagen="http://mediaphoto.mnhn.fr/media/1444849990323isog8SvehBoZSFso",
        confianza="media",
        nota="Duplicado negativo B: 1211535476 (bnegative1679) y F 1228445896. 'Orinoco' cruza varios estados (AM, AP, BO, AN, GU, MO, DA); imagen no leída por límite de cuota del navegador."
    ),
    dict(
        gbif_id="1258977867", institucion="MO", codigo_barras="1733681",
        nombre_en_ejemplar="Cassia cultrifolia Kunth", nombre_portal="Chamaecrista cultrifolia", powo_id="54434-2",
        colector="Gerrit Davidse", numero="2825", fecha="1971-11-02",
        etiqueta_transcrita="Amazonas: 12.5 km south of Puerto Ayacucho, small hill with one surface bare rock between road and the Río Orinoco. Base of hill.",
        leido_en="registro_gbif", estado="AM", municipio="Atures", nivel="municipio",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="", determinador="R. Liesner", anio_det="1971",
        url_museo="https://www.tropicos.org/specimen/1733681", url_imagen="",
        confianza="media",
        nota="Sin imagen en Tropicos/GBIF; 12,5 km al sur de Puerto Ayacucho entre la carretera y el Orinoco corresponde al Municipio Atures (AM). Se deja en municipio al no tener imagen de etiqueta ni coordenada directa."
    ),
    dict(
        gbif_id="1259093388", institucion="MO", codigo_barras="1839125",
        nombre_en_ejemplar="Cassia cultrifolia Kunth", nombre_portal="Chamaecrista cultrifolia", powo_id="54434-2",
        colector="Gerrit Davidse", numero="4433", fecha="1973-11-24",
        etiqueta_transcrita="Bolívar: 28 km W of the Río Caura along Highway 19 between Caicara and Ciudad Bolívar. Open Trachypogon vestitus savanna with very few trees.",
        leido_en="registro_gbif", estado="BO", municipio="", nivel="estado",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="60", cultivada="no", tipo="", determinador="R. Liesner", anio_det="1975",
        url_museo="https://www.tropicos.org/specimen/1839125", url_imagen="",
        confianza="media",
        nota="Sin imagen en Tropicos/GBIF. Aviso taxonómico: el duplicado en US (1318285182) está determinado como Chamaecrista diphylla."
    ),
    dict(
        gbif_id="2515475044", institucion="U", codigo_barras="U.1300959",
        nombre_en_ejemplar="Cassia cultrifolia Kunth", nombre_portal="Chamaecrista cultrifolia", powo_id="54434-2",
        colector="J. P. Schulz & L. Rodríguez Poveda", numero="223", fecha="1965-12",
        etiqueta_transcrita="Venezuela, Edo. Guárico, ± 5 km S. de Calabozo (cerca Estac. Biol. de los Llanos)",
        leido_en="imagen", estado="GU", municipio="Francisco de Miranda", nivel="punto",
        lat="8.933333", lon="-67.416667", incertidumbre_m="5000",
        origen_coordenada="georreferenciada", fuente_toponimo="data-curacion/lugares_obras.csv (Estación Biológica de los Llanos, Calabozo)",
        altitud_m="", cultivada="no", tipo="", determinador="R. Barneby", anio_det="1974",
        url_museo="https://data.biodiversitydata.nl/naturalis/specimen/U.1300959",
        url_imagen="https://medialib.naturalis.nl/file/id/U.1300959/format/large",
        confianza="alta",
        nota="Determinada por el especialista R. Barneby (1974). Punto de Estación Biológica de los Llanos en lugares_obras.csv (8.933333, -67.416667, SRTM 81-130 m, 0 centroides a <2 km); radio de 5 km cubre '± 5 km S. de Calabozo (cerca Estac. Biol. de los Llanos)'."
    ),
    dict(
        gbif_id="2517410881", institucion="U", codigo_barras="U.1300958",
        nombre_en_ejemplar="Cassia cultrifolia Kunth", nombre_portal="Chamaecrista cultrifolia", powo_id="54434-2",
        colector="J. A. Steyermark", numero="88335", fecha="1961-01-10",
        etiqueta_transcrita="Estado Bolivar, Savanna bordering morichal northwest of camp, vicinity of camp 5 kms. from Hato de Nuria, E. of Miamo. Altiplanicie de Nuria.",
        leido_en="ficha_museo", estado="BO", municipio="", nivel="estado",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="", determinador="", anio_det="",
        url_museo="https://data.biodiversitydata.nl/naturalis/specimen/U.1300958",
        url_imagen="https://medialib.naturalis.nl/file/id/U.1300958/format/large",
        confianza="media",
        nota="Posible duplicado con errata de número en RB (1423966787, RB00145061, 'Steyermark 88355', 400 m, det. I.A.C. Coutinho 2025; pero US 88355 es Crotalaria stipularia). Aviso: duplicados de Steyermark 88335 en NY/US/F figuran como Chamaecrista diphylla. Imagen no leída por límite de cuota del navegador."
    ),
    # [07] Cyathea axillaris (17535880-1) - P/BR
    dict(
        gbif_id="4072654899", institucion="BR", codigo_barras="BR0000032234527",
        nombre_en_ejemplar="Cyathea axillaris (Raddi) Lellinger", nombre_portal="Cyathea axillaris", powo_id="17535880-1",
        colector="J. W. K. Moritz", numero="s.n.", fecha="",
        etiqueta_transcrita="Col. Tovar [Country: Venezuela]",
        leido_en="registro_gbif", estado="AR", municipio="Tovar", nivel="municipio",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="", determinador="", anio_det="",
        url_museo="https://www.botanicalcollections.be/specimen/BR0000032234527",
        url_imagen="https://iiif-manifest.oxalis.br.fgov.be/specimen/BR0000032234527/manifest",
        confianza="media",
        nota="Colonia Tovar (Mun. Tovar, Aragua). Se deja en nivel municipio y confianza media porque no se abrió la imagen del pliego por límite de cuota del navegador."
    ),
    dict(
        gbif_id="2513587426", institucion="L", codigo_barras="L.1284615",
        nombre_en_ejemplar="Alsophila leucolepis Mart.", nombre_portal="Cyathea axillaris", powo_id="17535880-1",
        colector="Hb. Smith", numero="s.n.", fecha="",
        etiqueta_transcrita="Venezuela. Hb. Smith",
        leido_en="imagen", estado="", municipio="", nivel="pais",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="", determinador="E. Rosenstock", anio_det="1910",
        url_museo="https://data.biodiversitydata.nl/naturalis/specimen/L.1284615",
        url_imagen="https://medialib.naturalis.nl/file/id/L.1284615/format/large",
        confianza="alta",
        nota="Sin localidad dentro de Venezuela. Corrección de colector respecto a GBIF/Naturalis: la etiqueta dice 'Hb. Smith' (ex herbarium Smith), no 'L. B. Smith'."
    ),
    # [08] Cyrtochilum examinans (75468-2) - P/BR
    dict(
        gbif_id="4073224868", institucion="BR", codigo_barras="BR0000032813418",
        nombre_en_ejemplar="Oncidium examinans Lindl.", nombre_portal="Cyrtochilum examinans", powo_id="75468-2",
        colector="", numero="44 L.", fecha="",
        etiqueta_transcrita="Caracas.",
        leido_en="imagen", estado="", municipio="", nivel="pais",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="", determinador="", anio_det="",
        url_museo="https://www.botanicalcollections.be/specimen/BR0000032813418",
        url_imagen="https://www.botanicalcollections.be/specimen/BR0000032813418",
        confianza="media",
        nota="Etiqueta antigua del 'HERBIER ALFRED COGNIAUX' sin colector ni fecha (Meise/GBIF atribuye erróneamente 'Cogniaux A.' como colector). 'Caracas.' solo en una etiqueta antigua puede ser puerto de envío o provincia histórica: nivel pais sin estado."
    ),
    # [09] Diplazium cultrifolium (17086510-1) - P/BR
    dict(
        gbif_id="4073111564", institucion="BR", codigo_barras="BR0000032317831",
        nombre_en_ejemplar="Diplazium cultrifolium (L.) Kunze", nombre_portal="Diplazium cultrifolium", powo_id="17086510-1",
        colector="M. Martens", numero="221", fecha="",
        etiqueta_transcrita="caracas",
        leido_en="registro_gbif", estado="", municipio="", nivel="pais",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="", determinador="", anio_det="",
        url_museo="https://www.botanicalcollections.be/specimen/BR0000032317831",
        url_imagen="https://iiif-manifest.oxalis.br.fgov.be/specimen/BR0000032317831/manifest",
        confianza="media",
        nota="'caracas' solo en una etiqueta antigua puede ser puerto de envío o provincia histórica: nivel pais sin estado. Imagen no leída por límite de cuota del navegador."
    ),
    dict(
        gbif_id="2514843202", institucion="L", codigo_barras="L.3540036",
        nombre_en_ejemplar="Diplazium cultrifolium (L.) Kunze", nombre_portal="Diplazium cultrifolium", powo_id="17086510-1",
        colector="[ilegible]", numero="1[ilegible]", fecha="",
        etiqueta_transcrita="Venezuela / dupl. [ilegible] N° 1[ilegible]",
        leido_en="imagen", estado="", municipio="", nivel="pais",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="", determinador="E. Rosenstock", anio_det="1910",
        url_museo="https://data.biodiversitydata.nl/naturalis/specimen/L.3540036",
        url_imagen="https://medialib.naturalis.nl/file/id/L.3540036/format/large",
        confianza="alta",
        nota="Solo indica país ('Venezuela') en etiqueta atada al tallo; Naturalis transcribe 'Reinwardt, CGC 16', parcialmente cubierto por el tallo en la imagen."
    ),
    # [10] Elaphoglossum scolopendrifolium (17105370-1) - P/BR
    dict(
        gbif_id="4073096997", institucion="BR", codigo_barras="BR0000032272604",
        nombre_en_ejemplar="Acrostichum hybridum Bory", nombre_portal="Elaphoglossum scolopendrifolium", powo_id="17105370-1",
        colector="N. Funck & L. J. Schlim", numero="1590", fecha="",
        etiqueta_transcrita="Venezuela,, prov. de Merida / Sr: Nevada / Hauteur 9000 pds / fl. en mai",
        leido_en="imagen", estado="ME", municipio="", nivel="estado",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="2924", cultivada="no", tipo="", determinador="", anio_det="",
        url_museo="https://www.botanicalcollections.be/specimen/BR0000032272604",
        url_imagen="https://www.botanicalcollections.be/specimen/BR0000032272604",
        confianza="alta",
        nota="Duplicado GBIF: 4072665359 (BR0000032272598). 'Sr: Nevada' = Sierra Nevada de Mérida (estado ME, región montañosa amplia > 10 km: sin punto). Altitud '9000 pds' (pieds franceses ≈ 2924 m) ausente en GBIF. La lámina lleva pegado 'Acrostichum hybridum Bory' (sello H. Christ), pero el portal de Meise lo archiva como Elaphoglossum scolopendrifolium."
    ),
    # [11] Amalophyllon roezlii (60452312-2) - US -> EXCLUIDO de ejemplares.csv por ser "cf." en la imagen US 2908716!
    # [12] Callitriche hegelmaieriana (77219264-1) - US
    dict(
        gbif_id="1317809778", institucion="US", codigo_barras="US 2591546A",
        nombre_en_ejemplar="Callitriche hegelmaieri Lansdown & Hassemer", nombre_portal="Callitriche hegelmaieriana", powo_id="77219264-1",
        colector="J. A. Steyermark, F. Delascio, G. C. K. Dunsterville & E. Dunsterville", numero="103550", fecha="1970-08-07",
        etiqueta_transcrita="ESTADO LARA: Distrito Jiménez: selva nublada, entre la Encrucijada y el camino al Parque Nacional Yacambú de El Blanquito, 10-15 Kms. SSE de Sanare. altura: 1750-1800 metros",
        leido_en="imagen", estado="LA", municipio="Andrés Eloy Blanco", nivel="punto",
        lat="9.7072", lon="-69.5956", incertidumbre_m="6000",
        origen_coordenada="georreferenciada", fuente_toponimo="Clúster GBIF (22 registros fiables de El Blanquito, PN Yacambú, Lara)",
        altitud_m="1750-1800", cultivada="no", tipo="", determinador="R. V. Lansdown", anio_det="2019",
        url_museo="https://collections.nmnh.si.edu/search/botany/?ark=ark:/65665/31ad82742153e424ca9393b8db1cc15c3",
        url_imagen="https://collections.nmnh.si.edu/media/?i=16239995&h=2000",
        confianza="alta",
        nota="GBIF truncaba la localidad ('SSE de') y omitía la altitud (1750-1800 m), recuperados de la imagen US. SRTM en (9.7072, -69.5956): 1498-2074 m (mediana 1794 m), concordante con la etiqueta; 0 centroides a <2 km. Determinación original: Callitriche deflexa var. subsessilis (J. Wurdack 1971), redeterminada por el autor de la especie (R. V. Lansdown 2019)."
    ),
    # [13] Cnidoscolus fimbriatus (77089697-1) - US
    dict(
        gbif_id="1322834229", institucion="US", codigo_barras="US 2583571",
        nombre_en_ejemplar="Cnidoscolus fimbriatus Breckon", nombre_portal="Cnidoscolus fimbriatus", powo_id="77089697-1",
        colector="J. A. Steyermark & M. Rabe", numero="97217", fecha="1966-09-03",
        etiqueta_transcrita="ESTADO TRUJILLO: selva tropófila, inmediaciones del Salto La Nevera, 15 Km. al sur de La Puerta. altura: 1800 metros",
        leido_en="imagen", estado="TR", municipio="", nivel="estado",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="1800", cultivada="no", tipo="type", determinador="F. J. Fernández Casas", anio_det="2008",
        url_museo="https://collections.nmnh.si.edu/search/botany/?ark=ark:/65665/3f92a703acaae46ed8858e983e1b26e19",
        url_imagen="https://collections.nmnh.si.edu/media/?i=15355290&h=2000",
        confianza="alta",
        nota="Duplicado GBIF: 912229207 (K000254123; NY 2012781603 bajo C. kunthianus). La etiqueta de revisión (2008) anota 09°08'14\"N, 70°42'10\"W, que corresponde al pueblo de La Puerta (no a '15 km al sur de La Puerta', donde además se aproxima al límite con Mérida; un registro GBIF de Salto La Nevera en 9.02, -70.72 cae en ME, condición e). Por eso queda en estado TR sin punto."
    ),
    # [14] Microchilus hyphaematicus (77235015-1) - US (2 colectas con etiqueta; Fendler 2139 sin etiqueta legible queda en dudas)
    dict(
        gbif_id="1998592381", institucion="AMES", codigo_barras="00103151",
        nombre_en_ejemplar="Physurus pittieri Schltr.", nombre_portal="Microchilus hyphaematicus", powo_id="77235015-1",
        colector="H. F. Pittier", numero="5955", fecha="1913-05-19/1913-05-24",
        etiqueta_transcrita="Miranda: Guinana Estate (Cardenas) Siquia Valley, 750 m",
        leido_en="ficha_museo", estado="MI", municipio="", nivel="estado",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="750", cultivada="no", tipo="isotype", determinador="G. A. Romero & I. Ferreras", anio_det="2009",
        url_museo="https://data.huh.harvard.edu/databases/specimen_search.php?mode=details&id=26324",
        url_imagen="http://nrs.harvard.edu/urn-3:FMUS.HUH:s18-00103151-319661-1",
        confianza="media",
        nota="Duplicados GBIF: 1317422494 (US 601672, sin localidad en GBIF), 1998966365 (AMES 00287067, dibujo del tipo), y probablemente 6917457494 (K001782237, 'Pittier 5455' posible errata de número, portal Kew bloqueado por Cloudflare). 'Siquia Valley' = Valle de Siquire (MI), pero el SRTM de Parroquia Siquire (241-390 m) difiere de los 750 m de la etiqueta y no se abrió la imagen por límite de cuota."
    ),
    dict(
        gbif_id="4905633201", institucion="IVIC", codigo_barras="57727",
        nombre_en_ejemplar="Aspidogyne hyphaematica (Rchb.f.) Garay", nombre_portal="Microchilus hyphaematicus", powo_id="77235015-1",
        colector="R. Wingfield & H. van der Werff", numero="6591", fecha="1978-08-25",
        etiqueta_transcrita="FALCÓN | Sierra San Luis, arriba del Hotel Parador. Selva nublada.",
        leido_en="registro_gbif", estado="FA", municipio="", nivel="estado",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="1480", cultivada="no", tipo="", determinador="R. Wingfield", anio_det="",
        url_museo="https://www.gbif.org/occurrence/4905633201", url_imagen="",
        confianza="media",
        nota="IVIC sin portal web público ni imagen en GBIF. El clúster GBIF de 'Hotel Parador' (11.17, -69.58) tiene SRTM 512-1020 m, >450 m por debajo de los 1480 m de la etiqueta ('arriba del Hotel Parador'), por lo que queda en nivel estado FA."
    ),
    # [15] Piper canovillosum (1002967-1) - US
    dict(
        gbif_id="1322729794", institucion="US", codigo_barras="US 2541219",
        nombre_en_ejemplar="Piper canovillosum Steyerm.", nombre_portal="Piper canovillosum", powo_id="1002967-1",
        colector="J. A. Steyermark & M. Rabe", numero="97257", fecha="1966-09-03/1966-09-04",
        etiqueta_transcrita="ESTADO TRUJILLO: carretera vieja entre Trujillo y Boconó, entre Urbina y San Rafael. Rich wet cloud forest, 30 km. from Bocono. altura: 2300-2500 metros",
        leido_en="imagen", estado="TR", municipio="", nivel="estado",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="2300-2500", cultivada="no", tipo="holotype", determinador="J. A. Steyermark", anio_det="1981",
        url_museo="https://collections.nmnh.si.edu/search/botany/?ark=ark:/65665/3f485e8f9c99c41febafdc8bea118f7f6",
        url_imagen="https://collections.nmnh.si.edu/media/?i=10063574&h=2000",
        confianza="alta",
        nota="Imagen US recupera texto completo omitido en GBIF ('carretera vieja entre Trujillo y Boconó... 30 km. from Bocono, 2300-2500 m'). Tramo carretero entre dos caseríos sin coordenada exacta ni certeza de radio <= 10 km: queda en nivel estado TR."
    ),
    # [16] Piptadenia voronoffii (514462-1) - US (4 colectas distintas)
    dict(
        gbif_id="1319910255", institucion="US", codigo_barras="US 1283477",
        nombre_en_ejemplar="Piptadenia voronoffii Pittier", nombre_portal="Piptadenia voronoffii", powo_id="514462-1",
        colector="H. F. Pittier", numero="12223", fecha="1926-10-10",
        etiqueta_transcrita="In dry forest, between Ortíz and Guárico Bridge, Guárico.",
        leido_en="imagen", estado="GU", municipio="", nivel="estado",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="isotype", determinador="H. F. Pittier", anio_det="1927",
        url_museo="https://collections.nmnh.si.edu/search/botany/?ark=ark:/65665/377c93ab5371d4219bfdf25e18c24de9c",
        url_imagen="https://collections.nmnh.si.edu/media/?i=10096326&h=2000",
        confianza="alta",
        nota="Duplicados GBIF: 1928190218 (NY 3252), 1848912055 (M-0218750), 1998635732 (A 00064059), 1265791886 (F V0360980F, coordenada descartada 7.0758,-65.9119 por condición a/centroide del país con localidad 'Venezuela'), 4929852243 (PH00030877), 1228416699 (F). Posible duplicado sin número con misma fecha y localidad: 2859442170 (CM113136, E. Holt s.n.). Tramo entre Ortiz y Puente de Guárico sin punto exacto <= 10 km."
    ),
    dict(
        gbif_id="4905607453", institucion="IVIC", codigo_barras="38993",
        nombre_en_ejemplar="Piptadenia voronoffii Pittier", nombre_portal="Piptadenia voronoffii", powo_id="514462-1",
        colector="G. Adamo, A. Muñoz & R. Skwierinski", numero="8", fecha="1982-06-26",
        etiqueta_transcrita="Mérida. Mpio. Sucre | La Variante, Parque M.O.P",
        leido_en="registro_gbif", estado="ME", municipio="Sucre", nivel="municipio",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="", determinador="G. Adamo", anio_det="1982",
        url_museo="https://www.gbif.org/occurrence/4905607453", url_imagen="",
        confianza="media",
        nota="IVIC sin portal web público ni imagen en GBIF; 'La Variante' en Mun. Sucre (Mérida) sin coordenada verificada."
    ),
    dict(
        gbif_id="4905658447", institucion="IVIC", codigo_barras="35966",
        nombre_en_ejemplar="Piptadenia voronoffii Pittier", nombre_portal="Piptadenia voronoffii", powo_id="514462-1",
        colector="R. Rico, G. Adamo & B. Briceño", numero="328", fecha="1984-10-11",
        etiqueta_transcrita="Mérida. Dtto. Sucre | Mpio. San Juan de Lagunillas, Laguna de Caparú, 3ª Terraza aluvíal de la margen izquierda del río Chama",
        leido_en="registro_gbif", estado="ME", municipio="Sucre", nivel="municipio",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="1840", cultivada="no", tipo="", determinador="R. Rico", anio_det="1985",
        url_museo="https://www.gbif.org/occurrence/4905658447", url_imagen="",
        confianza="media",
        nota="Laguna de Caparú (Parroquia San Juan, Mun. Sucre, ME) está en 8.493, -71.335 (SRTM ~825 m), pero GBIF registra altitud 1840 m (probable errata por 840 m; diferencia >1000 m, condición e). Al no poder verificar la etiqueta en imagen (IVIC sin portal), se deja en nivel municipio sin punto."
    ),
    dict(
        gbif_id="4905658578", institucion="IVIC", codigo_barras="35995",
        nombre_en_ejemplar="Piptadenia voronoffii Pittier", nombre_portal="Piptadenia voronoffii", powo_id="514462-1",
        colector="R. Rico", numero="365", fecha="1984-12-04",
        etiqueta_transcrita="Mérida. Dtto. Sucre | Mpio. San Juan de Lagunillas, terrenos aledaños a la Laguna de Caparú",
        leido_en="registro_gbif", estado="ME", municipio="Sucre", nivel="municipio",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="1840", cultivada="no", tipo="", determinador="R. Rico", anio_det="1986",
        url_museo="https://www.gbif.org/occurrence/4905658578", url_imagen="",
        confianza="media",
        nota="Mismo caso que IVIC 35966: altitud declarada 1840 m incompatible con SRTM de Laguna de Caparú (~825 m, condición e; probable errata por 840 m). Queda en nivel municipio Sucre sin punto."
    ),
    # [17] Pitcairnia olivaestevae (60445574-2) - US (4 colectas distintas; 2 con GPS impreso en etiqueta!)
    dict(
        gbif_id="1322624747", institucion="US", codigo_barras="US 3503514",
        nombre_en_ejemplar="Pitcairnia oliva-estevae J.R.Grant", nombre_portal="Pitcairnia olivaestevae", powo_id="60445574-2",
        colector="J. R. Grant & F. Oliva-Esteva", numero="99-03415", fecha="1999-04-17",
        etiqueta_transcrita="Venezuela. TRUJILLO: On road from Guanareto Bocono, 2 km past Batatal, 09° 19' 730\" N, 070° 08' 850\" W, 1586 m",
        leido_en="imagen", estado="TR", municipio="Boconó", nivel="punto",
        lat="9.328833", lon="-70.1475", incertidumbre_m="500",
        origen_coordenada="etiqueta", fuente_toponimo="",
        altitud_m="1586", cultivada="no", tipo="holotype", determinador="J. R. Grant", anio_det="2007",
        url_museo="https://collections.nmnh.si.edu/search/botany/?ark=ark:/65665/3efdd2d8687cc4f6ebe6f234d92f19bb2",
        url_imagen="https://collections.nmnh.si.edu/media/?i=10136511&h=2000",
        confianza="alta",
        nota="Duplicado GBIF del holotipo (pliego 1 de 2): 1320691311 (US 3503513). Coordenadas GPS Garmin en minutos decimales (09°19.730'N, 70°08.850'W) impresas en la etiqueta y omitidas en GBIF; SRTM en el punto 1555 m (radio 1 km: 1359-1883 m, mediana 1590 m vs. 1586 m de etiqueta), 0 centroides a <2 km."
    ),
    dict(
        gbif_id="2625842593", institucion="US", codigo_barras="US 3503510",
        nombre_en_ejemplar="Pitcairnia oliva-estevae J.R.Grant", nombre_portal="Pitcairnia olivaestevae", powo_id="60445574-2",
        colector="J. R. Grant & F. Oliva-Esteva", numero="99-03411", fecha="1999-04-17",
        etiqueta_transcrita="Venezuela. PORTUGUESA: 10 km from Campo Elias, 46 km from Bocono, on road from Guanare, 09° 23' 488\" N, 070° 01' 654\" W, 429 m",
        leido_en="imagen", estado="PO", municipio="", nivel="punto",
        lat="9.391467", lon="-70.027567", incertidumbre_m="500",
        origen_coordenada="etiqueta", fuente_toponimo="",
        altitud_m="429", cultivada="no", tipo="paratype", determinador="J. R. Grant", anio_det="2007",
        url_museo="https://collections.nmnh.si.edu/search/botany/?ark=ark:/65665/3660f86c0448e47e1ba17de6484159b08",
        url_imagen="https://collections.nmnh.si.edu/media/?i=14678614&h=2000",
        confianza="media",
        nota="Duplicado GBIF del paratipo (pliego 2 de 2): 2643369658 (US 3503511). Coordenadas GPS Garmin en minutos decimales (09°23.488'N, 70°01.654'W) impresas en etiqueta y omitidas en GBIF; cae en Portuguesa (PO), zona de solapamiento limítrofe sin polígono municipal IGVSB, 0 centroides a <2 km. Confianza media: la etiqueta dice 429 m y el SRTM da unos 800 m (763 m en el punto; mediana 848 m en radio 1 km)."
    ),
    dict(
        gbif_id="2625878711", institucion="US", codigo_barras="US 3503512",
        nombre_en_ejemplar="Pitcairnia oliva-estevae J.R.Grant", nombre_portal="Pitcairnia olivaestevae", powo_id="60445574-2",
        colector="F. Oliva-Esteva", numero="s.n.", fecha="1995-10",
        etiqueta_transcrita="At the foot of the Andes, near Biscucuy, Portuguesa State.",
        leido_en="imagen", estado="PO", municipio="Sucre", nivel="punto",
        lat="9.356334", lon="-69.985611", incertidumbre_m="6000",
        origen_coordenada="georreferenciada", fuente_toponimo="Nominatim (Biscucuy, Parroquia Sucre, Municipio Sucre, Portuguesa)",
        altitud_m="", cultivada="no", tipo="paratype", determinador="J. R. Grant", anio_det="",
        url_museo="https://collections.nmnh.si.edu/search/botany/?ark=ark:/65665/39acbc14add4c4cb4867debc291373651",
        url_imagen="https://collections.nmnh.si.edu/media/?i=14706320&h=2000",
        confianza="media",
        nota="Corrección de fecha respecto a GBIF: la etiqueta imprime 'octubre 1995' (GBIF decía 1995-11). Radio de 6 km alrededor de Biscucuy cubre 'near Biscucuy' (dista 6,0 km del paratipo 99-03411; 0 centroides a <2 km)."
    ),
    dict(
        gbif_id="3342723312", institucion="RB", codigo_barras="RB01443698",
        nombre_en_ejemplar="Pitcairnia oliva-estevae J.R.Grant", nombre_portal="Pitcairnia olivaestevae", powo_id="60445574-2",
        colector="F. Oliva-Esteva & E. M. C. Leme", numero="7670", fecha="2008-12",
        etiqueta_transcrita="Venezuela: Sem local exato.",
        leido_en="registro_gbif", estado="", municipio="", nivel="pais",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="", determinador="", anio_det="",
        url_museo="https://www.gbif.org/occurrence/3342723312",
        url_imagen="http://jbrj-public-img.s3-sa-east-1.amazonaws.com/JPG/rb/1/44/36/98/01443698.jpg",
        confianza="alta",
        nota="Portal REFLORA (reflora.jbrj.gov.br) protegido por desafío anti-bot Anubis PoW (no rodeado). Registro sin localidad dentro de Venezuela."
    ),
    # [18] Steiractinia tachirensis (243700-2) - US
    dict(
        gbif_id="1321406684", institucion="US", codigo_barras="US 2597198",
        nombre_en_ejemplar="Steiractinia tachirensis Aristeg.", nombre_portal="Steiractinia tachirensis", powo_id="243700-2",
        colector="L. Aristeguieta", numero="2542", fecha="1956-09-27",
        etiqueta_transcrita="La Grita-El Cobre. Edo. Táchira.",
        leido_en="imagen", estado="TA", municipio="", nivel="estado",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="isotype", determinador="S. Díaz P.", anio_det="1987",
        url_museo="https://collections.nmnh.si.edu/search/botany/?ark=ark:/65665/3b9ee5b905ff74afa814720cb4edf8da9",
        url_imagen="https://collections.nmnh.si.edu/media/?i=10057812&h=2000",
        confianza="alta",
        nota="Duplicado GBIF: 1929203722 (NY 260035; portal NYBG bloqueado 403). Etiqueta 'La Grita-El Cobre' sin la palabra 'entre' no se sitúa en el punto medio (cruza los municipios Jáuregui y José María Vargas): queda en estado TA sin punto. Nota taxonómica en etiqueta: redeterminada como Steiractinia schlimii S.F.Blake por S. Díaz & C. Vélez (1989); el portal sigue WCVP/POWO."
    ),
    # [19] Zanthoxylum magnifasciculatum (77175399-1) - US (2 colectas)
    dict(
        gbif_id="2268960847", institucion="L", codigo_barras="101067341",
        nombre_en_ejemplar="Zanthoxylum magnifasciculatum Reynel", nombre_portal="Zanthoxylum magnifasciculatum", powo_id="77175399-1",
        colector="Otto Huber", numero="352", fecha="1976-01-04",
        etiqueta_transcrita="Aragua: Parque Nac. Henry Pittier, por debajo del Pico Guacamayo.",
        leido_en="registro_gbif", estado="AR", municipio="Ocumare de La Costa de Oro", nivel="punto",
        lat="10.365", lon="-67.66694", incertidumbre_m="3000",
        origen_coordenada="georreferenciada", fuente_toponimo="data-curacion/ubicacion_obras.csv (pico_guacamaya_cardozo_2012, confirmado con clúster GBIF 10.37,-67.67)",
        altitud_m="1680", cultivada="no", tipo="holotype", determinador="C. Reynel", anio_det="",
        url_museo="https://www.tropicos.org/specimen/101067341", url_imagen="",
        confianza="media",
        nota="Duplicado GBIF en Naturalis (sin especie asignada): 2517640856 ('En la selva nublada alta por debajo del Pico Guacamayo'). SRTM radio 1 km: 1094-1905 m (mediana 1612 m vs. 1680 m etiqueta); 0 centroides a <2 km. Confianza media por ausencia de imagen."
    ),
    dict(
        gbif_id="2284185282", institucion="US", codigo_barras="US 2683637",
        nombre_en_ejemplar="Zanthoxylum magnifasciculatum Reynel", nombre_portal="Zanthoxylum magnifasciculatum", powo_id="77175399-1",
        colector="J. A. Steyermark, V. Carreño Espinoza & E. Diederichs", numero="106762", fecha="1972-12-27/1972-12-30",
        etiqueta_transcrita="ESTADO YARACUY: Selva nublada virgen en la fila de la cumbre, El Amparo hacia Candelaria, a 7-10 Km. al Norte de Salom. Altura: 1200—1300 metros",
        leido_en="imagen", estado="YA", municipio="Nirgua", nivel="municipio",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="1200-1300", cultivada="no", tipo="", determinador="Y. Londoño-Echeverri", anio_det="",
        url_museo="https://collections.nmnh.si.edu/search/botany/?ark=ark:/65665/34642f36296ee42e696a60d17d74bdb35",
        url_imagen="https://collections.nmnh.si.edu/media/?i=13503287&h=2000",
        confianza="alta",
        nota="Salom pertenece al Municipio Nirgua (Yaracuy). El desplazamiento simple 8,5 km al N de Salom (10.253,-68.487) da SRTM 583-1147 m (inferior a 1200-1300 m de la fila de cumbre); sin conocer la ubicación exacta de 'El Amparo hacia Candelaria' se deja en municipio Nirgua sin punto."
    ),
    # [20] Elleanthus galipanensis (630742-1) - US (3 colectas)
    dict(
        gbif_id="2273849842", institucion="NY", codigo_barras="4070606",
        nombre_en_ejemplar="Elleanthus galipanensis Schltr.", nombre_portal="Elleanthus galipanensis", powo_id="630742-1",
        colector="H. F. Pittier", numero="9911", fecha="1921-11-25",
        etiqueta_transcrita="Altos de Galipán, Boca de Tigre.",
        leido_en="registro_gbif", estado="DF", municipio="Vargas", nivel="municipio",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="1600", cultivada="no", tipo="", determinador="O. Ames", anio_det="",
        url_museo="https://www.gbif.org/occurrence/2273849842",
        url_imagen="http://sweetgum.nybg.org/images3/3518/256/04070606.jpg",
        confianza="media",
        nota="Duplicado GBIF: 1576158832 (USF 50999; coordenada descartada 9.358,-62.518 por condición e: cae en Monagas, >480 km al ESE de Galipán!). Además AMES 1999238783 y US 1321104636 (bajo E. aurantiacus) confirman 'Distrito Federal'. NY tiene fecha 1911-11-25 y USF 1921-11-25. Portal NYBG bloqueado 403 e imagen USF no leída por límite de cuota; queda en municipio Vargas (DF) sin punto."
    ),
    dict(
        gbif_id="2273849613", institucion="NY", codigo_barras="4070607",
        nombre_en_ejemplar="Elleanthus galipanensis Schltr.", nombre_portal="Elleanthus galipanensis", powo_id="630742-1",
        colector="A. Allart", numero="100", fecha="1924-10",
        etiqueta_transcrita="Los Venados, near Caracas",
        leido_en="registro_gbif", estado="DF", municipio="Bolivariano Libertador", nivel="municipio",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="", determinador="", anio_det="",
        url_museo="https://www.gbif.org/occurrence/2273849613",
        url_imagen="http://sweetgum.nybg.org/images3/3518/257/04070607.jpg",
        confianza="media",
        nota="Portal NYBG bloqueado (HTTP 403). Los Venados (vertiente sur de El Ávila, Parroquia San Bernardino, Mun. Bolivariano Libertador, DF); queda en municipio al no haberse leído la imagen."
    ),
    dict(
        gbif_id="1998523060", institucion="AMES", codigo_barras="00099032",
        nombre_en_ejemplar="Elleanthus galipanensis Schltr.", nombre_portal="Elleanthus galipanensis", powo_id="630742-1",
        colector="H. F. Pittier", numero="6218", fecha="1913-05-20",
        etiqueta_transcrita="Around Galipán, near the crest of Cerro de Avila, 2100 m",
        leido_en="ficha_museo", estado="DF", municipio="Vargas", nivel="punto",
        lat="10.560469", lon="-66.875796", incertidumbre_m="4000",
        origen_coordenada="georreferenciada", fuente_toponimo="Nominatim (Topo Galipán, San Antonio de Galipán, Mun. Vargas, DF)",
        altitud_m="2100", cultivada="no", tipo="isotype", determinador="G. A. Romero & I. Ferreras", anio_det="2010",
        url_museo="https://data.huh.harvard.edu/databases/specimen_search.php?mode=details&id=72236",
        url_imagen="http://nrs.harvard.edu/urn-3:FMUS.HUH:s18-00099032-326179-1",
        confianza="media",
        nota="Duplicados GBIF: 1998772323 (AMES 00099033), 1320675966 (US 601950), 6917395060 (K001575935; también US 1319334727 bajo E. aurantiacus). AMES escribe stateProvince='Miranda', pero Galipán y la cresta del Ávila sobre Galipán pertenecen a DF (Vargas/Libertador); SRTM radio 1 km alcanza 2139 m (vs. 2100 m etiqueta), 0 centroides a <2 km. Confianza media por no haberse abierto la imagen."
    ),
    # [21] Anthurium alfcardozoi (77295732-1) - OTHER
    dict(
        gbif_id="1261065251", institucion="MO", codigo_barras="366907",
        nombre_en_ejemplar="Anthurium alfcardozii Croat", nombre_portal="Anthurium alfcardozoi", powo_id="77295732-1",
        colector="A. Cardozo & D. Hidalgo", numero="1792", fecha="1991-06-22",
        etiqueta_transcrita="Alrededor de El Refugio, Selva Nublada Superior, Parque Nacional Henri Pittier, Edo. Aragua, Venezuela. ± 1750 msnm.",
        leido_en="imagen", estado="AR", municipio="", nivel="estado",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="1750", cultivada="no", tipo="holotype", determinador="T. B. Croat", anio_det="2020",
        url_museo="https://www.tropicos.org/specimen/366907",
        url_imagen="https://images.mobot.org/tropicosimages3/detailimages/TropicosImageVol3/100724000/2DB8664B-C464-42B3-AD85-624374E81EAF.jpg",
        confianza="alta",
        nota="La imagen de MO recupera 'Alrededor de El Refugio' omitido en GBIF. Sin coordenada verificada en fuentes locales/Nominatim para 'El Refugio' dentro del PN Henri Pittier: queda en nivel estado AR."
    ),
    # [22] Anthurium georgetatei (77295736-1) - OTHER
    dict(
        gbif_id="4031381610", institucion="MO", codigo_barras="101526954",
        nombre_en_ejemplar="Anthurium georgetatei Croat", nombre_portal="Anthurium georgetatei", powo_id="77295736-1",
        colector="G. H. H. Tate", numero="855", fecha="",
        etiqueta_transcrita="S bank of Cano Negro, savanna hills [Summit Mt. Duida, Amazonas; 4400 ft = 1341 m]",
        leido_en="registro_gbif", estado="AM", municipio="Alto Orinoco", nivel="municipio",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="1341", cultivada="no", tipo="holotype", determinador="T. B. Croat", anio_det="2020",
        url_museo="https://www.tropicos.org/specimen/101526954", url_imagen="",
        confianza="media",
        nota="Duplicados GBIF: 4061204789 (NY/Tropicos 101526955), 1261085313 (K/Tropicos 386189); el duplicado US 1322695296 (bajo A. tatei) confirma 'Amazonas, Summit Mt. Duida' (Mun. Alto Orinoco). No se usa el punto 'Caño Negro' de lugares_obras.csv (3.34,-65.49, SRTM 205-374 m) por incompatibilidad altitudinal con los 1341 m de la cumbre (condición e)."
    ),
    # [23] Begonia wageneriana (105999-1) - OTHER (ambos cultivados en Europa!)
    dict(
        gbif_id="144842324", institucion="B", codigo_barras="B 10 0243041",
        nombre_en_ejemplar="Begonia wageneriana (Klotzsch) Hook.", nombre_portal="Begonia wageneriana", powo_id="105999-1",
        colector="H. Wagener", numero="s.n.", fecha="1854-12",
        etiqueta_transcrita="Venezuela / Augustin, Wildpark bei Potsdam. Decbr 1854.",
        leido_en="imagen", estado="", municipio="", nivel="pais",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="si", tipo="", determinador="E. Irmscher", anio_det="",
        url_museo="https://herbarium.bgbm.org/object/B100243041",
        url_imagen="https://image.bgbm.org/images/internal/HerbarThumbs/B100243041__1_1700",
        confianza="alta",
        nota="Corrección de transcripción de B/JACQ ('Augustin ?, Wildpark bei Vatidam ?.'): la imagen dice literalmente 'Augustin, Wildpark bei Potsdam' (cultivada en Alemania a partir de material venezolano de Wagener). Otro registro en GBIF (912582036, K000761010) también es cultivado ('Hort. Kew', portal Kew bloqueado 403)."
    ),
    # [24] Brassavola retusa (618054-1) - OTHER
    dict(
        gbif_id="1054235376", institucion="K", codigo_barras="K000061903",
        nombre_en_ejemplar="Brassavola retusa Lindl.", nombre_portal="Brassavola retusa", powo_id="618054-1",
        colector="s.coll.", numero="s.n.", fecha="1847-03-05",
        etiqueta_transcrita="Maracaibo",
        leido_en="registro_gbif", estado="", municipio="", nivel="pais",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="type", determinador="J. Lindley", anio_det="",
        url_museo="https://www.gbif.org/occurrence/1054235376",
        url_imagen="https://images.data.kew.org/image/271645d6-5172-4705-9ec3-2cdd8a28b6d6/original",
        confianza="media",
        nota="Duplicado GBIF del mismo pliego: 2998569179. Portal e imágenes de Kew bloqueados por Cloudflare (HTTP 403). 'Maracaibo' solo en una etiqueta de 1847 puede ser puerto de envío (ya anotado como ZU? en protologos_ubicacion.csv, Noguera-Savelli 2010): nivel pais sin estado."
    ),
    # [25] Cipuropsis asmussii (77165382-1) - OTHER
    dict(
        gbif_id="1830991706", institucion="WU", codigo_barras="WU0017182",
        nombre_en_ejemplar="Cipuropsis asmussii Gouda", nombre_portal="Cipuropsis asmussii", powo_id="77165382-1",
        colector="M. Speckmaier", numero="s.n.", fecha="1999",
        etiqueta_transcrita="Estado Aragua, Cerro Paujil. 1200 m [27 Aug 2024 cult. in hort. bot. Vindob. HBV 0026256 = B01B118]",
        leido_en="imagen", estado="AR", municipio="", nivel="estado",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="1200", cultivada="no", tipo="", determinador="W. Till", anio_det="",
        url_museo="https://wu.jacq.org/WU0017182",
        url_imagen="https://object.jacq.org/europeana/WU/2230432.jpg",
        confianza="alta",
        nota="Duplicados GBIF de la misma colecta/accesión viva (B01B118-1, florecida en HBV en 2015): 3408948331 (WU0133002), 3408948332 (WU0133003), 3408948339 (WU0133001), 3408948340 (WU0133000). Procedencia silvestre en Estado Aragua, Cerro Paujil (1200 m); el pliego se preparó de la planta florecida en cultivo en Viena. No confundir con Cerro Paují de Bolívar (lugares_obras.csv); sin coordenada verificada en Aragua."
    ),
    # [26] Comparettia minuta (77102041-1) - OTHER
    dict(
        gbif_id="1999020935", institucion="AMES", codigo_barras="00287213",
        nombre_en_ejemplar="Neokoehleria minuta Garay & Dunst.", nombre_portal="Comparettia minuta", powo_id="77102041-1",
        colector="Graf s.n. sub G. C. K. Dunsterville", numero="820", fecha="1963",
        etiqueta_transcrita="Tiara forest towards El Consejo; 1371 m",
        leido_en="ficha_museo", estado="AR", municipio="", nivel="estado",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="1371", cultivada="no", tipo="holotype", determinador="G. A. Romero & I. Ferreras", anio_det="2010",
        url_museo="https://data.huh.harvard.edu/databases/specimen_search.php?mode=details&id=217720",
        url_imagen="https://s3.amazonaws.com/herbaria1/GPI-Types/HUHGPI0045/Orchidaceae/full/full_AMES00287213.jpg",
        confianza="media",
        nota="Duplicados GBIF del mismo tipo/colección: 1998838317 (AMES 00083015), 5185335320 (AMES 00926056), 912041209 (K 41810.000, espíritu sin localidad). 'Tiara forest towards El Consejo' cruza hacia el Mun. José Rafael Revenga/Santos Michelena sin certeza de municipio: queda en estado AR, municipio vacío. Imagen no abierta por límite de cuota."
    ),
    # [27] Croton lagunillae (77221317-1) - OTHER
    dict(
        gbif_id="2423522168", institucion="MICH", codigo_barras="1664749",
        nombre_en_ejemplar="Croton guildingii subsp. tiarensis P.E.Berry & Riina", nombre_portal="Croton lagunillae", powo_id="77221317-1",
        colector="Laura Barreto", numero="100", fecha="2000-03-24",
        etiqueta_transcrita="Aragua-Miranda: Loma de Hierro, en sabana de Trachypogon",
        leido_en="registro_gbif", estado="AR", municipio="Santos Michelena", nivel="punto",
        lat="10.147222", lon="-67.149167", incertidumbre_m="3000",
        origen_coordenada="museo", fuente_toponimo="",
        altitud_m="", cultivada="no", tipo="", determinador="P. E. Berry", anio_det="2019",
        url_museo="https://www.gbif.org/occurrence/2423522168", url_imagen="",
        confianza="media",
        nota="Sinónimo exacto de Croton lagunillae en WCVP; determinada por el especialista P. E. Berry (2019). Coordenada del museo (10.147222, -67.149167) cae en Loma de Hierro, Mun. Santos Michelena, AR (SRTM 765-1359 m, 0 centroides a <2 km). Confianza media por ausencia de imagen. (Otros registros: ENA 3349980118/BOLD 2250648751 con centroide país 7.148,-66.365 descartado por condición a; FI-HCI-00247592 con determinación dudosa '?' en dudas del informe.)"
    ),
    # [28] Cypholoron convexum (899668-1) - OTHER
    dict(
        gbif_id="2513191876", institucion="L", codigo_barras="L 0281450",
        nombre_en_ejemplar="Cypholoron convexa Schuiteman & A.Vogel", nombre_portal="Cypholoron convexum", powo_id="899668-1",
        colector="A. Vogel", numero="78-032", fecha="1978-02-11",
        etiqueta_transcrita="Hab. VENEZUELA, Estado Tachira, ca 14 km south of San Cristobal, near Santa Ana, epiphytic on lichen-covered branches of Coffea spec., common.",
        leido_en="imagen", estado="TA", municipio="Córdoba", nivel="punto",
        lat="7.63878", lon="-72.282149", incertidumbre_m="5000",
        origen_coordenada="georreferenciada", fuente_toponimo="Nominatim (Santa Ana del Táchira, Mun. Córdoba, Táchira; confirmado por clúster GBIF 7.60,-72.22)",
        altitud_m="", cultivada="no", tipo="holotype", determinador="A. Schuiteman", anio_det="1981",
        url_museo="https://data.biodiversitydata.nl/naturalis/specimen/L%20%200281450",
        url_imagen="https://medialib.naturalis.nl/file/id/L0281450_MLN/format/large",
        confianza="alta",
        nota="CONTRADICCIÓN GBIF/NATURALIS: GBIF y la API de Naturalis registran stateProvince='Barinas', pero la imagen del holotipo imprime literalmente 'Estado Tachira, ca 14 km south of San Cristobal, near Santa Ana' (manda la etiqueta: TA, Mun. Córdoba). Pliego preparado en VIII-1981 de planta colectada silvestre el 11-2-1978 y cultivada en Hortus VU Amsterdam. 0 centroides a <2 km."
    ),
    # [29] Epidendrum morilloi (77115094-1) - OTHER
    dict(
        gbif_id="2268947370", institucion="MER", codigo_barras="101050368",
        nombre_en_ejemplar="Epidendrum morilloi Hágsater & E.Santiago", nombre_portal="Epidendrum morilloi", powo_id="77115094-1",
        colector="G. N. Morillo", numero="13854", fecha="2009-01",
        etiqueta_transcrita="Mérida: Margen de la carretera Mérida–Barinitas, parche de selva montano baja (nublada), 1350 m",
        leido_en="registro_gbif", estado="ME", municipio="", nivel="estado",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="1350", cultivada="no", tipo="holotype", determinador="", anio_det="",
        url_museo="https://www.tropicos.org/specimen/101050368", url_imagen="",
        confianza="media",
        nota="Duplicado GBIF (isótipo): 4061325799 (AMO/Tropicos 103052160). Carretera Mérida–Barinitas es un tramo largo sin punto exacto <= 10 km; sin imagen disponible en Tropicos/GBIF."
    ),
    # [30] Gonolobus scaber (112440-2) - OTHER
    dict(
        gbif_id="1257543176", institucion="MO", codigo_barras="100189465",
        nombre_en_ejemplar="Gonolobus scaber K.Schum.", nombre_portal="Gonolobus scaber", powo_id="112440-2",
        colector="C. F. E. Otto", numero="s.n.", fecha="1841-09",
        etiqueta_transcrita="Caracas, cultivated in Berlin Botanical Garden",
        leido_en="registro_gbif", estado="", municipio="", nivel="pais",
        lat="", lon="", incertidumbre_m="", origen_coordenada="", fuente_toponimo="",
        altitud_m="", cultivada="si", tipo="holotype", determinador="", anio_det="",
        url_museo="https://www.tropicos.org/specimen/100189465", url_imagen="",
        confianza="media",
        nota="Duplicado negativo B: 1211537749 (bnegative4100, imagen 404 en BGBM) y F 1228504842. CONTRADICCIÓN Tropicos/GBIF: asigna stateProvince='Bolívar' a la localidad 'Caracas, cultivated in Berlin Botanical Garden' (error evidente de base de datos). Además es material cultivado en Berlín de procedencia histórica 'Caracas' (posible puerto de envío): queda en pais y cultivada=si."
    ),
]

# ==============================================================================
# 2. CORRECCIONES (los 14 puntos sospechosos del portal confirmados como centroides/erroneos;
#    los otros 6 de los 20 auditados resultaron buenos y se documentan en INFORME.md)
# ==============================================================================
correcciones = [
    dict(
        gbif_id="1144570629", especie="Acalypha macrostachya", powo_id="1362-2",
        dato="coordenada", valor_actual="7.1225, -66.16944 (BO)", valor_correcto="sin coordenada (nivel estado AR)",
        prueba="Centroide del país (0,97 km de 7.1266,-66.1617; condición a + b + e + <2 km). Etiqueta: \"Vénézuela - a few miles N. of Consejo; 3000'. Venezuela\" (A. Fendler, 1855-03-13; El Consejo está en Aragua, no en Bolívar; CJBG repite esta coordenada en 94 registros). También corrige estado: Bolivar State -> AR.",
        url_museo="https://www.gbif.org/occurrence/1144570629", confianza="alta"
    ),
    dict(
        gbif_id="1144570835", especie="Acalypha schiedeana", powo_id="1501-2",
        dato="coordenada", valor_actual="7.1225, -66.16944 (BO)", valor_correcto="sin coordenada (nivel estado AR)",
        prueba="Centroide del país (0,97 km; condición a + b + e + <2 km). Etiqueta: \"Vénézuela - Biscaina; 3200'. Venezuela.\" (A. Fendler, 1854-05-26; La Biscaina está en Aragua, confirmado por clúster GBIF en 10.42,-67.28; CJBG asignó el centroide de Venezuela en Bolívar). También corrige estado: Bolivar State -> AR.",
        url_museo="https://www.gbif.org/occurrence/1144570835", confianza="alta"
    ),
    dict(
        gbif_id="4153065933", especie="Sporobolus cubensis", powo_id="422688-1",
        dato="coordenada", valor_actual="7.120874, -66.178047 (BO)", valor_correcto="sin coordenada (nivel estado MO)",
        prueba="Centroide del país (1,90 km; condición a + b + e + <2 km; localidad vacía en FSU, repetida en 19 registros). Duplicados US 3092924636 y PAC 6947200513 (Pursell, Curry & Kremer 8603, 1967-03-30) prueban: \"Monagas, Open sabana between 3.5 and 5.5 km. n.e. of Jusepin\" (~420 km al NE).",
        url_museo="https://www.gbif.org/occurrence/4153065933", confianza="alta"
    ),
    dict(
        gbif_id="4153068996", especie="Spermacoce verticillata", powo_id="767031-1",
        dato="coordenada", valor_actual="7.120874, -66.178047 (BO)", valor_correcto="sin coordenada (nivel pais)",
        prueba="Centroide del país (1,90 km; condición a + b + <2 km): localidad y estado completamente vacíos en FSU (Pursell, Curry & Kremer 8066, 1967-02-18); misma coordenada comodín de país usada en 19 registros de FSU.",
        url_museo="https://www.gbif.org/occurrence/4153068996", confianza="alta"
    ),
    dict(
        gbif_id="2284213786", especie="Bredemeyera floribunda", powo_id="690122-1",
        dato="coordenada", valor_actual="10.25, -68.75 (YA)", valor_correcto="sin coordenada (nivel estado YA)",
        prueba="Coordenada aproximada impresa en etiqueta (leída en imagen US 3084399: \"Aprox. 10° 15' Lat. N, 68° 45' Log. O.\"), a 1,60 km del centroide de Yaracuy y en Mun. La Trinidad (SRTM 159-224 m), ~12 km al S de la localidad real \"Dtto. San Felipe. Parque Nacional Yurubí. Sector 2,5km al N-O de San Felipe, 300 m\" (condición c >10 km + <2 km centroide estado).",
        url_museo="https://collections.nmnh.si.edu/search/botany/?ark=ark:/65665/3712e91ad92cc471181dff25557368ae2", confianza="alta"
    ),
    dict(
        gbif_id="1563339113", especie="Neltuma juliflora", powo_id="509505-1",
        dato="coordenada", valor_actual="10.6833, -71.6896 (ZU)", valor_correcto="sin coordenada (nivel estado ZU)",
        prueba="Centroide municipal/urbano de Maracaibo (0,76 km del centroide del Mun. Maracaibo; condición a + <2 km). Imagen US 2282625 leída: \"Venezuela. - Maracaibo\" (Mocquerys, 1893-94), sin coordenadas ni lugar concreto (y Maracaibo en el siglo XIX puede ser puerto de envío).",
        url_museo="https://collections.nmnh.si.edu/search/botany/?ark=ark:/65665/3ea1c54fbf8a1437d82bbeb38f775a73c", confianza="alta"
    ),
    dict(
        gbif_id="2268778905", especie="Salvia coccinea", powo_id="455978-1",
        dato="coordenada", valor_actual="10.476, -66.983 (DF)", valor_correcto="sin coordenada (nivel estado DF)",
        prueba="Centroide urbano/municipal de Caracas (1,44 km del centroide de Mun. Libertador; condiciones b + e + <2 km). Imagen USF 92965 leída: \"on the old cartroad between La Guaira and Caracas. Alt. 900-1000 ft\" (~275-305 m), sin coordenadas; 10.476,-66.983 cae a 1119 m SRTM (>800 m de desfase) y USF la repite para \"Caracas.\".",
        url_museo="https://www.gbif.org/occurrence/2268778905", confianza="alta"
    ),
    dict(
        gbif_id="1260438160", especie="Laguncularia racemosa", powo_id="170672-1",
        dato="coordenada", valor_actual="10.63472, -62.23472 (SU)", valor_correcto="10.641667, -62.075 (SU)",
        prueba="Error de transcripción de longitud en MO (~17,5 km al O, a 1,32 km del centroide del Mun. Valdez y tierra adentro a 110 m SRTM; condiciones c + e). Imagen MO 306039 leída literalmente: \"West coast of Ens Patao. Scrub. 62°4.5'W, 10°38.5'N. Elev. 0 feet\" (= 10.641667, -62.075, confirmado por duplicado K 1020042466).",
        url_museo="https://www.tropicos.org/specimen/306039", confianza="alta"
    ),
    dict(
        gbif_id="2452767909", especie="Syngonanthus humboldtii", powo_id="248272-2",
        dato="coordenada", valor_actual="5.0, -63.0 (BO)", valor_correcto="sin coordenada (nivel estado BO)",
        prueba="Coordenada redondeada al grado entero (condición d + e). Ficha speciesLink/GBIF: \"Cerro Guaiquinima.\" (Boom 9511, 1990-02-12); 5.0,-63.0 cae a >100 km al SE de Cerro Guaiquinima (~5.8°N,-63.6°W).",
        url_museo="https://specieslink.net/guid/7/230361", confianza="alta"
    ),
    dict(
        gbif_id="1087632085", especie="Solanum velutinum", powo_id="821435-1",
        dato="coordenada", valor_actual="10.0, -66.0 (MI)", valor_correcto="sin coordenada (nivel estado MI)",
        prueba="Coordenada redondeada al grado entero (condición d + e). Ficha speciesLink/GBIF: \"Instituto Venezolano Investigaciones Científicas, (IVIC). Reserva Biológica\" (Ramírez 2069); 10.0,-66.0 cae en Mun. Páez, a >116 km al ESE del IVIC (Altos de Pipe, ~10.40,-66.98).",
        url_museo="https://specieslink.net/guid/220/89396", confianza="alta"
    ),
    dict(
        gbif_id="4035439604", especie="Brocchinia acuminata", powo_id="36673-2",
        dato="coordenada", valor_actual="8.0, -66.0 (GU)", valor_correcto="sin coordenada (nivel estado BO)",
        prueba="Coordenada redondeada al grado entero en los Llanos de Guárico (condición a + d + e; localidad vacía en GBIF). Imagen HIFP_021689 confirma \"No. 7081\" (VEN) y su duplicado Tropicos 4061943076 (Foldats 7081) prueba \"Bolívar: right side of Angel Falls\" (>440 km al SE). También corrige estado: GU -> BO.",
        url_museo="https://www.gbif.org/occurrence/4035439604", confianza="alta"
    ),
    dict(
        gbif_id="4533909948", especie="Diplazium expansum", powo_id="17086820-1",
        dato="coordenada", valor_actual="10.384666, -67.616901 (AR)", valor_correcto="sin coordenada (nivel estado AR)",
        prueba="Incertidumbre declarada de 16.429 m (>10 km, condición c + a; GeoLocate sobre \"Henri Pittier National Park\"). Imagen DEK000091211 leída: \"Rancho Grande National Park, ca. 20-30 km. nw. of Maracay\", sin coordenadas impresas.",
        url_museo="https://midwestherbaria.org/portal/collections/individual/index.php?occid=6031077", confianza="alta"
    ),
    dict(
        gbif_id="2651335096", especie="Ruehssia macrophylla", powo_id="100911-1",
        dato="coordenada", valor_actual="10.997072, -63.91133 (NE)", valor_correcto="sin coordenada (nivel municipio García NE)",
        prueba="Incertidumbre declarada de 14.179 m (>10 km, condición c + a + e; GeoLocate sobre \"Island of Margarita\", cae en montaña a 871 m SRTM). Imagen MIN 174331 leída: \"ISLAND OF MARGARITA, Venezuela. / El Valle\" (Miller & Johnston 17), sin coordenadas impresas.",
        url_museo="https://bellatlas.umn.edu/collections/individual/index.php?occid=2747392", confianza="alta"
    ),
    dict(
        gbif_id="1257508395", especie="Gnetum paniculatum", powo_id="111375-2",
        dato="coordenada", valor_actual="4.9, -67.566667 (AM)", valor_correcto="sin coordenada (nivel municipio Autana AM)",
        prueba="Misma coordenada asignada por MO a 841 registros de 670 localidades claramente distintas en Amazonas (desde Río Cataniapo en Atures hasta Río Sipapo en Autana; condición b). Imagen MO 100147507 (480x640): \"Río Sipapo, entre Raudal Caldero y [ilegible]. Municipio Autana, Edo. Amazonas.\".",
        url_museo="https://www.tropicos.org/specimen/100147507", confianza="alta"
    ),
]

# ==============================================================================
# 3. ESPECIES REVISADAS (las 30 especies de prioridad 1 del piloto)
# ==============================================================================
PILOT_30_META = [
    ("84554-1", "Anthurium angustatum", "P, GBIF, Naturalis", 1, "sin_localidad",
     "Solo localidad histórica imprecisa ('inter Rio Mataveni et rupem Aricagua, Prov. de la Nueva Guayana') en frontera Orinoco CO/VE; nivel pais."),
    ("378080-1", "Besleria ardens", "P, BR, G (SSL error), GBIF, Naturalis", 1, "punto",
     "Gana estado DF, municipio Vargas y punto georreferenciado en Galipán (Funck & Schlim 116); corregida errata altitudinal de MNHN (3500 pds., no 3500 m)."),
    ("630954-1", "Encyclia hermentiana", "P, GBIF, Naturalis", 1, "sin_localidad",
     "Único ejemplar (P00410680) cultivado en Hort. Bot. Parisiensis (1845) con procedencia portuaria histórica 'Laguayra'; cultivada=si, nivel pais."),
    ("679589-1", "Peperomia pyrifolia", "P, GBIF, Naturalis", 1, "sin_localidad",
     "La etiqueta física de P00669284 solo dice 'AMÉRIQUE ÉQUATORIALE. no. 391.'; 'prope coenobium Caripense' (Caripe, MO) proviene del protólogo (evidencia 'pro', no de la etiqueta)."),
    ("616518-1", "Anguloa × ruckeri", "P, BR, K (403), GBIF, Naturalis", 1, "estado",
     "Gana estado ME (confianza media: 'prov. de Merida' en 1847); corregida errata altitudinal de MNHN (6000 pieds ≈ 1949 m, no 6000 m). Dos registros extra en K sin localidad."),
    ("54434-2", "Chamaecrista cultrifolia", "P, B, MO, RB (Anubis PoW), U, GBIF, Naturalis", 5, "punto",
     "Gana estados GU, AM y BO, municipio Atures/Francisco de Miranda y punto en Estación Biológica de los Llanos (U.1300959, det. Barneby 1974). Discrepancias taxonómicas con C. diphylla anotadas en BO."),
    ("17535880-1", "Cyathea axillaris", "BR, L, SD, GBIF, Naturalis", 2, "municipio",
     "Gana estado AR y municipio Tovar (BR0000032234527, 'Col. Tovar'); L.1284615 solo dice 'Venezuela. Hb. Smith' (sin localidad). SD sin localidad omitido."),
    ("75468-2", "Cyrtochilum examinans", "BR, GBIF, Naturalis", 1, "sin_localidad",
     "Solo 'Caracas.' en etiqueta antigua del Herbier Cogniaux (posible puerto de envío): nivel pais, sin estado."),
    ("17086510-1", "Diplazium cultrifolium", "BR, L, GBIF, Naturalis", 2, "sin_localidad",
     "BR0000032317831 solo dice 'caracas' (etiqueta antigua, posible puerto de envío: nivel pais, sin estado); L.3540036 solo dice 'Venezuela'."),
    ("17105370-1", "Elaphoglossum scolopendrifolium", "BR, GBIF, Naturalis", 1, "estado",
     "Gana estado ME ('prov. de Merida; Sr: Nevada', Funck & Schlim 1590, 9000 pds ≈ 2924 m; Sierra Nevada es región amplia >10 km)."),
    ("60452312-2", "Amalophyllon roezlii", "US, GBIF, Naturalis", 0, "sin_ejemplares",
     "Único registro venezolano (US 2908716, Ruíz-Terán & López Figueiras 633, Canaguá-Mucuchachí, ME) resultó ser 'Amalophyllon cf. roezlii' al leer la imagen (GBIF omitió el 'cf.'); excluido según regla."),
    ("77219264-1", "Callitriche hegelmaieriana", "US, GBIF, Naturalis", 1, "punto",
     "Gana estado LA, municipio Andrés Eloy Blanco y punto en El Blanquito / PN Yacambú (US 2591546A, det. R. V. Lansdown 2019; etiqueta completa recuperada en imagen)."),
    ("77089697-1", "Cnidoscolus fimbriatus", "US, K (403), NY (403), GBIF, Naturalis", 1, "estado",
     "Gana estado TR (US 2583571, Salto La Nevera, 15 km S de La Puerta, 1800 m, det. Fernández Casas 2008). Coordenada de La Puerta en revisión 2008 descartada por >10 km."),
    ("77235015-1", "Microchilus hyphaematicus", "US, AMES, K (403), IVIC, GBIF, Naturalis", 2, "estado",
     "Gana estados MI (Pittier 5955, Siquire) y FA (Wingfield & van der Werff 6591, Sierra San Luis, 1480 m). Fendler 2139 (K/AMES) sin localidad en GBIF/portal bloqueado."),
    ("1002967-1", "Piper canovillosum", "US, GBIF, Naturalis", 1, "estado",
     "Gana estado TR (US 2541219 holotipo, carretera vieja Trujillo–Boconó entre Urbina y San Rafael, 2300-2500 m; texto completo recuperado en imagen)."),
    ("514462-1", "Piptadenia voronoffii", "US, NY (403), M, A, F, PH, CM, IVIC, GBIF, Naturalis", 4, "municipio",
     "Gana estados GU (Pittier 12223, Ortiz–Puente de Guárico; descartado centroide país de F) y ME + municipio Sucre (IVIC 38993/35966/35995; descartado punto en Laguna de Caparú por altitud 1840 vs ~825 m)."),
    ("60445574-2", "Pitcairnia olivaestevae", "US, RB (Anubis PoW), GBIF, Naturalis", 4, "punto",
     "Gana estados TR y PO, municipio Boconó/Sucre y 3 puntos: 2 por GPS impreso en etiqueta omitido en GBIF (holotipo US 3503514 en TR; paratipo US 3503510 en PO) y 1 georreferenciado en Biscucuy (US 3503512)."),
    ("243700-2", "Steiractinia tachirensis", "US, NY (403), GBIF, Naturalis", 1, "estado",
     "Gana estado TA (US 2597198, 'La Grita-El Cobre' sin 'entre': queda en estado sin punto). Anotada redeterminación a S. schlimii (Díaz & Vélez 1989)."),
    ("77175399-1", "Zanthoxylum magnifasciculatum", "US, MO/Tropicos, L, GBIF, Naturalis", 2, "punto",
     "Gana estados AR (punto en Pico Guacamaya desde ubicacion_obras.csv, Huber 352) y YA + municipio Nirgua (US 2683637, 7-10 km N de Salom, 1200-1300 m)."),
    ("630742-1", "Elleanthus galipanensis", "US, NY (403), AMES, K (403), USF, GBIF, Naturalis", 3, "punto",
     "Gana estado DF, municipios Vargas/Libertador y punto en Galipán (AMES 00099032, Pittier 6218). Descartada coordenada errónea de USF 50999 (caía en Monagas)."),
    ("77295732-1", "Anthurium alfcardozoi", "MO/Tropicos, GBIF, Naturalis", 1, "estado",
     "Gana estado AR (MO 366907 holotipo, 'Alrededor de El Refugio, PN Henri Pittier, ± 1750 m', recuperado de la imagen)."),
    ("77295736-1", "Anthurium georgetatei", "MO/Tropicos, NY (403), K (403), US, GBIF, Naturalis", 1, "municipio",
     "Gana estado AM y municipio Alto Orinoco (Tate 855, Caño Negro / cumbre Cerro Duida, 1341 m; no se usa punto de piedemonte de lugares_obras.csv por desfase altitudinal)."),
    ("105999-1", "Begonia wageneriana", "B/JACQ, K (403), GBIF, Naturalis", 1, "sin_localidad",
     "Los dos ejemplares conocidos son cultivados en Europa (B 10 0243041 'Wildpark bei Potsdam', K000761010 'Hort. Kew') sin localidad venezolana más allá del país; cultivada=si."),
    ("618054-1", "Brassavola retusa", "K (403), GBIF, Naturalis", 1, "sin_localidad",
     "Solo 'Maracaibo' en etiqueta de 1847 (K000061903, posible puerto de envío; portal Kew bloqueado 403): nivel pais, sin estado."),
    ("77165382-1", "Cipuropsis asmussii", "WU/JACQ, GBIF, Naturalis", 1, "estado",
     "Gana estado AR (WU0017182, Speckmaier s.n., Cerro Paujil, 1200 m; pliego preparado en cultivo en Viena de colecta silvestre de Aragua)."),
    ("77102041-1", "Comparettia minuta", "AMES, K (403), GBIF, Naturalis", 1, "estado",
     "Gana estado AR, municipio vacío (AMES 00287213, Dunsterville 820, 'Tiara forest towards El Consejo', 1371 m; sin punto por desfase SRTM)."),
    ("77221317-1", "Croton lagunillae", "MICH, FI-GEN, ENA, F, GBIF, Naturalis", 1, "punto",
     "Gana estado AR, municipio Santos Michelena y punto en Loma de Hierro (MICH 1664749, det. P.E. Berry 2019). FI-HCI-00247592 (Estanques, ME) queda en dudas por determinación '?'; BOLD 2250648751 descartado por centroide país."),
    ("899668-1", "Cypholoron convexum", "L/Naturalis, GBIF", 1, "punto",
     "Gana estado TA, municipio Córdoba y punto en Santa Ana del Táchira (L 0281450 holotipo); corregido error grave de GBIF/Naturalis que ponía 'Barinas'."),
    ("77115094-1", "Epidendrum morilloi", "MER (vía Tropicos), AMO (vía Tropicos), GBIF, Naturalis", 1, "estado",
     "Gana estado ME (MER 101050368 holotipo, Morillo 13854, carretera Mérida–Barinitas, 1350 m)."),
    ("112440-2", "Gonolobus scaber", "B (img 404), MO/Tropicos, F, GBIF, Naturalis", 1, "sin_localidad",
     "Cultivado en el Jardín Botánico de Berlín (1841) de material rotulado 'Caracas' (Tropicos le asigna erróneamente 'Bolívar'); cultivada=si, nivel pais."),
]

# ==============================================================================
# 4. VALIDACIONES AUTOMÁTICAS ESTRICTAS ANTES DE ESCRIBIR
# ==============================================================================
gv = GeoValidator()
errors = []

seen_coll_num = set()
for i, r in enumerate(ejemplares, 1):
    # Check required fields
    if not r["etiqueta_transcrita"].strip():
        errors.append(f"ejemplar #{i} ({r['gbif_id']}): etiqueta_transcrita vacia")
    if not r["url_museo"].strip():
        errors.append(f"ejemplar #{i} ({r['gbif_id']}): url_museo vacio")
    if re.search(r"\b(sp\.|cf\.|aff\.)\b", r["nombre_en_ejemplar"], re.I):
        errors.append(f"ejemplar #{i} ({r['gbif_id']}): nombre con sp./cf./aff.: {r['nombre_en_ejemplar']}")
    if r["leido_en"] not in ("imagen", "ficha_museo", "registro_gbif"):
        errors.append(f"ejemplar #{i}: leido_en invalido: {r['leido_en']}")
    if r["nivel"] not in ("punto", "municipio", "estado", "pais"):
        errors.append(f"ejemplar #{i}: nivel invalido: {r['nivel']}")
    if r["confianza"] not in ("alta", "media"):
        errors.append(f"ejemplar #{i}: confianza invalida: {r['confianza']}")
    if r["cultivada"] not in ("si", "no"):
        errors.append(f"ejemplar #{i}: cultivada invalida: {r['cultivada']}")
    # State rules
    if r["nivel"] == "pais":
        if r["estado"] or r["municipio"]:
            errors.append(f"ejemplar #{i}: nivel pais con estado/municipio no vacio")
    else:
        if r["estado"] not in VALID_ESTADOS:
            errors.append(f"ejemplar #{i}: estado invalido {r['estado']!r}")
    if r["nivel"] == "estado" and r["municipio"]:
        errors.append(f"ejemplar #{i}: nivel estado con municipio no vacio")
    # Coordinate rules
    if r["nivel"] == "punto":
        if not (r["lat"] and r["lon"] and r["incertidumbre_m"] and r["origen_coordenada"]):
            errors.append(f"ejemplar #{i}: nivel punto incompleto")
        else:
            la, lo, unc = float(r["lat"]), float(r["lon"]), float(r["incertidumbre_m"])
            if unc > 10000:
                errors.append(f"ejemplar #{i}: incertidumbre > 10000 m ({unc})")
            if gv.es_redondeada_medio_grado(la, lo):
                errors.append(f"ejemplar #{i}: coordenada redondeada a 0.5/1 grado")
            st_pt, _ = gv.estado_de_punto(la, lo)
            if st_pt != r["estado"]:
                errors.append(f"ejemplar #{i}: punto cae en {st_pt}, etiqueta dice {r['estado']}")
            if gv.existe_punto_especie_cerca(r["powo_id"], la, lo, 1.0):
                errors.append(f"ejemplar #{i}: especie ya tiene punto a < 1 km en ocurrencias_gps.json")
            cc = gv.centroide_cercano(la, lo, 2.0)
            if cc:
                errors.append(f"ejemplar #{i}: punto a < 2 km de centroide {cc}")
    else:
        if any(r[k] for k in ("lat", "lon", "incertidumbre_m", "origen_coordenada", "fuente_toponimo")):
            errors.append(f"ejemplar #{i}: nivel {r['nivel']} tiene campos de coordenada no vacios")
    # Duplicate collector+number check within same species (ignoring s.n.)
    if r["numero"] and r["numero"].lower() not in ("s.n.", "sn", "[ilegible]"):
        c0 = r["colector"].split()[0].lower() if r["colector"].strip() else ""
        kdup = (r["powo_id"], c0, r["numero"].lower())
        if kdup in seen_coll_num:
            errors.append(f"ejemplar #{i}: duplicado colector+numero {kdup}")
        seen_coll_num.add(kdup)

gv.close()

if errors:
    print("VALIDATION ERRORS:")
    for e in errors:
        print("  -", e)
    sys.exit(1)

# Write CSVs
def write_csv(path, cols, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for row in rows:
            w.writerow({c: row[c] for c in cols})

write_csv(os.path.join(PILOT, "ejemplares.csv"), EJ_COLS, ejemplares)
write_csv(os.path.join(PILOT, "correcciones.csv"), CORR_COLS, correcciones)
esp_rows = [
    dict(zip(ESP_COLS, row)) for row in PILOT_30_META
]
write_csv(os.path.join(PILOT, "especies_revisadas.csv"), ESP_COLS, esp_rows)

import collections
print("ALL VALIDATIONS PASSED (0 errors).")
print(f"ejemplares.csv: {len(ejemplares)} filas")
print("  por nivel:", dict(collections.Counter(r["nivel"] for r in ejemplares)))
print("  por leido_en:", dict(collections.Counter(r["leido_en"] for r in ejemplares)))
print("  por institucion:", dict(collections.Counter(r["institucion"] for r in ejemplares)))
print("  por origen_coordenada (punto):", dict(collections.Counter(r["origen_coordenada"] for r in ejemplares if r["nivel"] == "punto")))
print("  cultivadas:", sum(1 for r in ejemplares if r["cultivada"] == "si"))
print(f"correcciones.csv: {len(correcciones)} filas")
print(f"especies_revisadas.csv: {len(esp_rows)} filas")
print("  por resultado:", dict(collections.Counter(r["resultado"] for r in esp_rows)))
