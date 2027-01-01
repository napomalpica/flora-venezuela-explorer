# Método y fuentes

Detalle técnico del proyecto: de dónde sale cada dato, qué reglas se aplican y cómo se comprueba. La presentación, para todo el mundo, está en el [README](../README.md); la explicación para lectores de la web, en [Fuentes y método](https://flora-venezuela-explorer.pages.dev/explorador/#/fuentes).

## Alcance

- **Plantas:** vasculares (helechos, licófitos, gimnospermas y angiospermas) registradas en Venezuela. Los nombres aceptados siguen la WCVP/POWO. Las determinaciones *sp.*, *cf.* y *aff.* no entran en la lista.
- **Territorio:** Venezuela según la WCVP (áreas TDWG VEN + VNA, las Antillas Venezolanas). Única definición: [`scripts/territorio.py`](../scripts/territorio.py). El estudio no incluye la Guayana Esequiba.
- **Qué es:** una recopilación que registra *quién dice* que una especie está en un sitio.
- **Qué no es:** una revisión taxonómica nueva, un trabajo de campo ni un modelo de distribución.
- **Si las fuentes no coinciden,** deciden reglas escritas: POWO/WCVP manda en nombres y endemismo; el Catálogo impreso manda sobre su transcripción. Cada decisión queda en `data-curacion/`, con su fuente y su página.

## Fuentes principales

| Fuente | Para qué se usa |
|---|---|
| Hokche, Berry & Huber (eds.) 2008, *Nuevo Catálogo de la Flora Vascular de Venezuela* | Lista nacional: estados, altitud y endemismo. Transcrito a mano por el autor (2015-2020) y cotejado fila a fila con el libro. |
| WCVP / POWO (Govaerts et al. 2021; Govaerts 2026) | Nombres aceptados, autores, distribución mundial y si la especie es nativa o introducida. |
| GBIF ([10.15468/dl.ap459n](https://doi.org/10.15468/dl.ap459n)) | Ejemplares de herbario: 312.163 filas; 224.496 registros con coordenadas pasan el control de calidad. |
| PteridoPortal (Rothfels et al. 2025) | Ejemplares de helechos y licófitos: 46.915 filas; 18.793 registros con coordenadas tras el control. |
| Huérfano, Fedón & Mostacero (eds.) 2020, *Libro Rojo de la Flora Venezolana*, 2.ª ed. | Categorías nacionales de amenaza y endemismo: 6.120 entradas cotejadas con el libro. |
| Llamozas et al. 2003, *Libro Rojo de la Flora Venezolana* | Categorías anteriores (cambios de 2003 a 2020). |
| Lista Roja de la UICN (versión 2026-1) | Categorías mundiales de amenaza. |
| Provita & BGCI 2022 | Lista roja de los árboles endémicos de Venezuela. |
| Rodríguez, Rojas-Suárez & Giraldo Hernández (eds.) 2010, *Libro Rojo de los Ecosistemas Terrestres de Venezuela* | Formaciones vegetales: descripción, altitud, riesgo y especies que nombra. |
| Bibliografía regional y taxonómica | 190 obras regionales (inventarios, listas y floras locales) y 233 protólogos y revisiones que citan 737 especies (652 con estado). |
| USGS EROS | Modelo de elevación SRTM, febrero de 2000, 1″ (30 m). |
| Geoportal de Provita | Límites de estados, áreas protegidas y cuencas. |
| IGVSB 2016 | Límites de los municipios. |

## La regla central: las fuentes nunca se mezclan

Cada tipo de evidencia se guarda, se cuenta y se muestra por separado. Todas se declaran en un único sitio, [`docs/explorador/js/config.js`](../docs/explorador/js/config.js).

| Evidencia | Qué significa |
|---|---|
| Nuevo Catálogo (Hokche et al. 2008) | El libro da la especie en ese estado. |
| GPS · GBIF / GPS · PteridoPortal | Hay ejemplares con coordenadas dentro del área. |
| Herbario · GBIF / Herbario · PteridoPortal | Estado del ejemplar, por su coordenada o por su etiqueta. |
| Ejemplar sin coordenadas | Estado que da la etiqueta, revisado uno a uno. |
| Bibliografía regional | La especie está en la lista de un estudio hecho en esa zona o estado. |
| Protólogos y revisiones | Estado de la localidad tipo o del material examinado, leído en la obra, con su página. |
| Libro Rojo de los Ecosistemas | El libro nombra la especie al describir la formación vegetal. |
| Cultivada | La planta se cultiva allí. No cuenta como presencia silvestre. |
| Sin desglose | El dato existe, pero ninguna fuente lo explica. Se muestra para auditarlo; no cuenta como presencia. |
| Potencial | **No es evidencia de presencia.** La especie está citada en el estado y su altitud coincide con la de la zona. |

Los registros dudosos («?») tampoco cuentan como presencia.

### Control de calidad de los ejemplares

[`scripts/calidad_gbif.py`](../scripts/calidad_gbif.py) y [`scripts/coordenadas_relleno.py`](../scripts/coordenadas_relleno.py) no usan como punto en el mapa:

- las coordenadas de relleno (el centro del país o de un estado);
- los ejemplares cultivados;
- las coordenadas con una incertidumbre mayor de 20 km;
- las que quedan a 10 km o más del estado que declara el propio ejemplar, salvo que otras pistas den la razón a la coordenada;
- aquellas en que la altitud de la etiqueta difiere más de 800 m del terreno;
- las que quedan a más de 1.000 m de altitud de todos los demás puntos de la especie.

Cada corrección se explica en la ficha de la especie. Las decisiones están en `data-curacion/`, por ejemplo en [`conflictos_estado_gbif.csv`](../data-curacion/conflictos_estado_gbif.csv).

## Respaldo de la presencia

Cada especie tiene un nivel ([`scripts/auditar_respaldo_especies.py`](../scripts/auditar_respaldo_especies.py)):

| Nivel | Qué significa | Especies |
|---|---|---|
| 1 | POWO/WCVP la registra en Venezuela | 16.972 |
| 2 | POWO no la registra, pero la documenta una obra venezolana, o el herbario con al menos 2 ejemplares, uno con coordenadas válidas, si es nativa en un país vecino | 1.394 |
| 3 | Solo consta por ejemplares de herbario que nadie más confirma | 1.042 |
| 4 | La bibliografía la cuestiona: el nombre está mal aplicado en Venezuela o la especie se excluye, y ninguna obra posterior la documenta (el Libro Rojo no basta: no es una revisión taxonómica) | 134 |

La copia de la WCVP es del 4 de junio de 2026. Lo que POWO añade después se consulta a mano en su página y se anota con su fecha en [`distribucion_powo_posterior.csv`](../data-curacion/distribucion_powo_posterior.csv).

Los niveles 1 a 3 suman las especies del total. Las del nivel 4 conservan su ficha, pero no cuentan. El nivel es independiente del **estatus** (endémica, nativa, introducida o cultivada), que dice de dónde viene la planta.

## Reglas de curación

- Solo se usan como especies los nombres aceptados en la WCVP o, si se publicaron después de la copia usada, los que recoge IPNI. Un nombre mal aplicado nunca sirve para cruzar, y uno que POWO deja sin ubicar no se une a otro.
- Un nombre que no está en la WCVP solo se une a uno parecido si es de la misma familia y difiere en 2 letras como máximo, siempre con una nota.
- Lo que falta no se supone: queda vacío.
- Los datos originales no se tocan. Las correcciones van en `data-curacion/`, con su fuente y su página.
- Las reglas completas están al principio de [`scripts/build_web_data.py`](../scripts/build_web_data.py), y las decisiones del autor, en [`CLAUDE.md`](../CLAUDE.md).

## Comprobaciones

- `node scripts/verificar_analisis_areas.mjs` recalcula los conteos de áreas a partir de los datos y comprueba que todos los archivos son de la misma versión.
- `python scripts/verificar_curacion.py` revisa las tablas de curación, las citas y las cifras de este documento y de los README.
- Las dos se ejecutan en GitHub en cada cambio ([guía 6](06_verificacion_automatica.md)). El proceso completo no, porque los datos originales de terceros no están en el repositorio.

## Datos y tecnología

- `docs/data/flora.json`: especies, sinónimos, estatus, distribución y fuentes.
- `docs/explorador/data/`: evidencia por estado, protólogos, respaldo, conservación, obras y capas del mapa.
- `data-curacion/`: correcciones, equivalencias, auditorías y transcripciones ([qué es cada archivo](../data-curacion/README.md)).
- Tablas de cada versión: `node scripts/exportar_version.mjs 1.0` las escribe en CSV y `python scripts/verificar_version.py 1.0` las comprueba.

```mermaid
flowchart LR
    A["Fuentes originales<br/>Catálogo 2008 · WCVP/POWO · GBIF<br/>PteridoPortal · UICN · Libros Rojos<br/>mapas · bibliografía"] --> B["Programas en Python<br/>scripts/"]
    C["Curación manual<br/>data-curacion/"] --> B
    B --> D["Datos para la web<br/>JSON y GeoJSON en docs/"]
    D --> E["Web estática<br/>HTML · CSS · JavaScript<br/>MapLibre GL · Turf"]
```

- **Datos:** Python 3.13, pandas, NumPy, SciPy, Shapely, GeoPandas, PyMuPDF, openpyxl, rasterio, pyproj y Pillow ([`requirements.txt`](../requirements.txt)). [`actualizar_portal.py`](../actualizar_portal.py) los ejecuta en orden ([guía 2](02_actualizar_los_datos.md)). QGIS para preparar las capas.
- **Web:** módulos ES sin compilación, sin servidor ni base de datos. Bibliotecas en `docs/explorador/vendor/`: MapLibre GL JS, Turf.js, JSZip y shpjs. La publica Cloudflare Pages.
- **Excel base:** `data-fuentes/Base de datos, Plantas vasculares VE.xlsx` (no está en GitHub) es la transcripción del Nuevo Catálogo hecha por el autor. Sus correcciones, con página, están en `data-curacion/correcciones_catalogo.csv`, y el cotejo completo, en `data-curacion/revision_excel_vs_catalogo.csv`.

## Límites

- Los ejemplares dicen dónde se ha colectado, no dónde falta la planta.
- Los estudios regionales tienen alcance y calidad distintos. Si una obra abarca varios estados y no dice en cuál está cada especie, en un estado solo cuentan las que otra fuente confirma allí.
- Las especies del nivel 3 necesitan la revisión de un especialista.

## Licencias de los datos de terceros

- **GBIF:** la descarga es CC BY-NC 4.0, así que ningún archivo con sus coordenadas (`docs/data/ocurrencias_gps.json` y otros) puede usarse con fines comerciales.
- **UICN:** la Red List Unit permitió (diciembre de 2026) mostrar la categoría y el nombre común de cada especie. No se puede usar ningún logotipo de la Lista Roja.
- Las bibliotecas de `docs/explorador/vendor/` conservan sus licencias.
- Lista completa, comprobada en cada fuente: [licencias](https://flora-venezuela-explorer.pages.dev/explorador/#/fuentes?sec=licencias).

## Referencias

- Hokche, O., P. E. Berry & O. Huber (eds.). 2008. Nuevo catálogo de la flora vascular de Venezuela. Fundación Instituto Botánico de Venezuela Dr. Tobías Lasser, Caracas. 859 pp.
- Huérfano, A., I. Fedón & J. Mostacero (eds.). 2020. Libro rojo de la flora venezolana. Segunda edición. Instituto Experimental Jardín Botánico, Universidad Central de Venezuela, Caracas. Publicación electrónica. ISBN 978-980-18-1409-2.
- Llamozas, S., R. Duno de Stefano, W. Meier, R. Riina, F. Stauffer, G. Aymard, O. Huber & R. Ortiz. 2003. Libro rojo de la flora venezolana. Provita, Fundación Polar y Fundación Instituto Botánico de Venezuela Dr. Tobías Lasser, Caracas. ISBN 980-6355-03-2.
- Govaerts, R., E. Nic Lughadha, N. Black, R. Turner & A. Paton. 2021. The World Checklist of Vascular Plants, a continuously updated resource for exploring global plant diversity. Sci. Data 8: 215. https://doi.org/10.1038/s41597-021-00997-6
- Govaerts, R. (ed.). 2026. WCVP: World Checklist of Vascular Plants. Royal Botanic Gardens, Kew. https://doi.org/10.34885/egs6-cp24
- POWO. 2026. Plants of the World Online. Facilitated by the Royal Botanic Gardens, Kew. https://powo.science.kew.org/
- IUCN. 2026. The IUCN Red List of Threatened Species. Version 2026-1. https://www.iucnredlist.org
- GBIF.org. 2026. GBIF Occurrence Download, 22 de noviembre de 2026 (ejemplares de herbario de Venezuela). https://doi.org/10.15468/dl.ap459n
- PteridoPortal. 2026. Pteridological Collections Consortium: registros de Venezuela. Symbiota. https://pteridoportal.org/portal (consultado: 23 de noviembre de 2026).
- Rothfels, C. J., J. Lee, M. A. Sundue et al. 2025. The PteridoPortal: a publicly accessible collection of over three million records of extant and extinct pteridophytes. Appl. Plant Sci. 13(2): e70003. https://doi.org/10.1002/aps3.70003
- Provita & Botanic Gardens Conservation International (BGCI). 2022. Lista roja de los árboles endémicos de Venezuela (versión 1.17). Checklist dataset. Provita. https://doi.org/10.15468/vfkuxf
- Rodríguez, J. P., F. Rojas-Suárez & D. Giraldo Hernández (eds.). 2010. Libro rojo de los ecosistemas terrestres de Venezuela. Provita, Shell Venezuela y Lenovo (Venezuela), Caracas. 324 pp. ISBN 978-980-6774-05-6.
- Huber, O. & M. A. Oliveira-Miranda. 2010. Ambientes terrestres. Pp. 29-89. En: J. P. Rodríguez, F. Rojas-Suárez & D. Giraldo Hernández (eds.), Libro rojo de los ecosistemas terrestres de Venezuela. Provita, Shell Venezuela y Lenovo (Venezuela), Caracas.
- Oliveira-Miranda, M. A., O. Huber, J. P. Rodríguez, F. Rojas-Suárez, R. De Oliveira-Miranda, M. Hernández-Montilla & S. Zambrano-Martínez. 2010. Riesgo de eliminación de los ecosistemas terrestres de Venezuela. Pp. 109-235. En: J. P. Rodríguez, F. Rojas-Suárez & D. Giraldo Hernández (eds.), Libro rojo de los ecosistemas terrestres de Venezuela. Provita, Shell Venezuela y Lenovo (Venezuela), Caracas.
- Huber, O. 1988. Vegetación y flora de Pantepui, Región Guayana. Acta Bot. Brasil. 1(2, supl.): 41-52. https://doi.org/10.1590/S0102-33061987000300005
- Brummitt, R. K. 2001. World geographical scheme for recording plant distributions. 2nd ed. Hunt Institute for Botanical Documentation, Pittsburgh.
- Provita. s. f. Geoportal de Provita: límites estatales, áreas naturales protegidas y cuencas hidrográficas.
- U.S. Geological Survey (USGS). 2014. Shuttle Radar Topography Mission (SRTM) digital elevation model, February 2000, 1 arc-second (30 m). EROS Center. https://www.usgs.gov/centers/eros/science/usgs-eros-archive-digital-elevation-shuttle-radar-topography-mission-srtm-1-arc
- Obras regionales, protólogos y revisiones: `data-curacion/citas_obras.csv` y `data-curacion/citas_protologos.csv`, y en la página *Fuentes y método* de la web.
