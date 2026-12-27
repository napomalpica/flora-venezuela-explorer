# data-curacion/ · Curación del autor y auditorías

Aquí está todo lo que **el autor decide o comprueba** sobre las fuentes, y los **informes** que el pipeline escribe para poder auditarlo. Las fuentes originales nunca se modifican: cada corrección vive en esta carpeta, con su obra y su página, y el pipeline la aplica al regenerar los datos.

Cómo añadir una corrección: [guía 3](../guias/03_corregir_un_dato.md). Licencia del contenido: [CC BY 4.0](LICENSE).

Los archivos son de tres tipos:

- ✍️ **Se editan a mano:** decisiones y transcripciones del autor. Ningún script los sobrescribe.
- 🔁 **Generado + decisión del autor:** un script los genera, pero tienen una columna (`decision`) que rellena el autor y que se conserva al regenerar.
- 📄 **Informe generado:** los reescribe un script en cada ejecución. **No se editan**: un cambio a mano se pierde. Sirven para revisar qué hizo el pipeline.

## ✍️ Se editan a mano

| Archivo | Qué contiene | Lo lee |
|---|---|---|
| `correcciones_catalogo.csv` | Correcciones a la transcripción del *Nuevo Catálogo* (estados, altitud, endemismo, familia, nombre), cada una con su página del libro. Parte la propuso `auditar_excel_vs_catalogo.py --proponer`, pero desde entonces se mantiene como tabla del autor. | `build_web_data.py` |
| `equivalencias_manuales.csv` | Nombres de las fuentes que no cruzan solos con POWO/WCVP y su nombre aceptado, con la comprobación. | `build_web_data.py` |
| `familias_genero_manual.csv` | Familia de géneros que el Catálogo no acepta, comprobada en WCVP. | `build_web_data.py` |
| `libro_rojo_2020_lista_roja.csv` | Transcripción de la lista roja completa del *Libro Rojo de la Flora Venezolana* (2020, pp. 81–127), verificada entrada a entrada contra el PDF. **Fuente principal de categorías y endemismo del Libro Rojo.** | `lista_roja_2020.py` |
| `libro_rojo_2020_cambios_2003.csv` | Cambios de categoría entre 2003 y 2020 (pp. 129–131). | `lista_roja_2020.py`, `build_explorador_data.py` |
| `libro_rojo_2020_fichas_lara.csv` | Datos de las fichas del Libro Rojo (selección del estado Lara). | `build_explorador_data.py` |
| `formaciones_libro_rojo.csv` | Riesgo y descripción de las 20 formaciones vegetales (*Libro Rojo de los Ecosistemas Terrestres*, 2010), con página. | `procesar_ecosistemas.py` |
| `altitud_formaciones.csv` | Rango de altitud de cada formación según la bibliografía, con cita textual y página. | `altitud_formaciones.py` |
| `revision_obras_regionales.csv` | Estado de revisión de cada lista regional frente a su obra (origen, tamaño, PDF) y decisiones `altitud_filas` / `lista`. | `auditar_obras_regionales.py` |
| `transcripciones/<id_obra>.csv` | Transcripción manual, fila a fila, de tablas de especies que el PDF trae como imagen o que no se pueden leer del PDF, y de las especies que una obra nombra fuera de su tabla (página y taxón tal como se imprime; `*_adicionales.csv`, con la parte de la obra y la altitud en el área si la da). | `lista_desde_transcripcion.py`, `extraer_listas_regionales.py` (las leen) |
| `altitud_obras.csv` | Rango de altitud (área de estudio) de obras regionales que no lo dan, con su fuente; `sin_altitud` anula un rango sin fuente; con `articulo`, `cita` y `pagina` son obligatorias y el informe del analizador las muestra. Nunca se copia a las especies. | `altitud_obras.py` |
| `citas_obras.csv` | Cita completa verificada de cada obra regional. | `build_explorador_data.py` |
| `obras_complemento.csv` | Cita, enlace y PDF de cada obra regional. | `build_explorador_data.py`, `indexar_pdfs_regionales.py` |
| `ejemplares_etiqueta.csv` | Ejemplares de herbario sin coordenadas, con el estado que da su etiqueta y, si se puede situar la localidad, un punto aproximado. Un ejemplar por fila, revisado uno a uno. | `ejemplares_etiqueta.py`, `build_explorador_data.py` |
| `grupos_familias.csv` | Grupo de cada familia (eudicotiledóneas, magnólidas, helechos…) según APG IV (2016) y PPG I (2016), con el número de la familia en la obra. | `grupos_plantas.py`, `build_web_data.py` |
| `tdwg_es.csv` | Nombres en español de las áreas geográficas de WCVP (TDWG). | `traducir_wcvp.py`, `build_explorador_data.py` |

## 🔁 Generados, con decisión del autor

| Archivo | Lo genera | Columna del autor |
|---|---|---|
| `revision_excel_vs_catalogo.csv` | `auditar_excel_vs_catalogo.py` (cotejo fila a fila del Excel con el Catálogo y con la lista roja) | `decision` (`corregir` / `mantener` / `revisar`), `nota_autor` |
| `equivalencias_lista_roja_2020.csv` | `resolver_nombres_lista_roja.py` (nombres del Libro Rojo que no cruzan) | `decision` (`aprobado` o `mantener…`) |
| `guiana_shield_revision.csv` | `extraer_guiana_shield.py` (páginas del libro con la columna de estados desalineada) | `decision`, `nota_revision` |
| `autores_catalogo_vs_wcvp.csv` | `auditar_autores_catalogo.py` (autor de cada nombre en el Catálogo frente a la WCVP; `posible_cruce_distinto` = el autor del Catálogo lleva a otra especie que la del proyecto; `homonimo_sin_resolver` = la WCVP tiene el nombre para varias especies y el autor no decide cuál) | `decision`, `nota_autor` |
| `catalogo_2008_endemicas.csv`, `catalogo_2008_generos.csv`, `catalogo_2008_autores.csv` | `leer_catalogo_pdf.py` (endémicas, géneros y autor y publicación de cada nombre, leídos del PDF del Catálogo) | — (se regeneran del PDF; no se editan) |

## 📄 Informes generados (no editar)

| Archivo | Lo genera | Para qué sirve |
|---|---|---|
| `correcciones_catalogo_aplicadas.csv` | `build_web_data.py` | Si cada corrección se aplicó (`aplicada`) o por qué no (`sin_coincidencia`, `ambigua`, `conflicto…`). |
| `auditoria_taxonomia.csv` | `build_web_data.py` | Cómo se resolvió cada nombre de cada fuente contra WCVP. |
| `homonimos_desempatados.csv` | `build_web_data.py` | Nombres del Catálogo que la WCVP tiene para varias especies y que se asignaron por el autor impreso (regla 8), con la especie a la que habrían ido sin él. |
| `auditoria_libro_rojo.csv` | `build_web_data.py` | Cruce del Libro Rojo con el catálogo. |
| `auditoria_estados_gps.csv` | `build_web_data.py` | Estados nuevos confirmados por coordenadas GPS. |
| `mega_flora_venezuela_valida.csv`, `mega_flora_sinonimos.csv` | `build_web_data.py` | Lista completa de especies válidas y de sinónimos, en tabla. |
| `familias_fuentes_adicionales_corregidas.csv` | `build_web_data.py` | Familias de fuentes adicionales corregidas con la del Catálogo. |
| `gbif_excluidas_filtro_biogeo.csv` | `build_web_data.py` | Especies de GBIF excluidas por el filtro biogeográfico de WCVP. |
| `siglas_estados_normalizadas.csv` | `build_web_data.py` | Cada sigla de estado que el pipeline reescribió (p. ej. pegadas o con letra repetida). |
| `auditoria_lista_roja_2020.csv` | `lista_roja_2020.py` | Cruce de cada entrada de la lista roja con el catálogo. |
| `auditoria_gbif.csv` | `procesar_gbif.py` | Control de calidad de las coordenadas de GBIF. |
| `coordenadas_relleno.csv` | `procesar_gbif.py` (con `coordenadas_relleno.py`) | Coordenadas de GBIF que son el centro del país o de un estado, y cuántos registros se excluyeron por cada motivo. |
| `auditoria_fuentes_conservacion.csv` | `build_explorador_data.py` | Nombres de fuentes de conservación que no cruzan con el catálogo. |
| `auditoria_solapes_formaciones.csv` | `build_explorador_data.py` | Solapes entre polígonos de formaciones vegetales. |
| `auditoria_catalogo_pdf.csv` | `auditar_catalogo_pdf.py` | Auditoría anterior de la distribución por estado contra el PDF. |
