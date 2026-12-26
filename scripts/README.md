# scripts/ · Pipeline de datos

Programas en Python que leen las fuentes originales, aplican la curación de `data-curacion/` y escriben los datos que usa la web (`docs/data/` y `docs/explorador/data/`). **No hace falta ejecutarlos uno a uno:** [`actualizar_portal.py`](../actualizar_portal.py) los lanza en el orden correcto (ver la [guía 2](../guias/02_actualizar_los_datos.md)).

Todos se ejecutan desde la carpeta raíz del proyecto: `python scripts/<nombre>.py`. Cada uno explica al principio de su archivo qué lee, qué escribe y qué reglas aplica.

## Flujos de `actualizar_portal.py`

| Flujo | Scripts, en orden |
|---|---|
| `base` | `procesar_gbif` → `procesar_pteridoportal` → `build_web_data` → `generar_ocurrencias_gps` → `generar_detalle_fichas` → `procesar_ecosistemas` → `indexar_pdfs_regionales` → `build_explorador_data` |
| `gis` | `actualizar_capa_ecosistemas` → `generar_detalle_fichas` → `procesar_ecosistemas` → `build_explorador_data` |
| `regionales` | `asignar_poligonos_regionales` → `grafias_obras_regionales` → `compilar_regionales` → `enriquecer_resumenes_regionales` → `generar_detalle_fichas` → `indexar_pdfs_regionales` → `build_explorador_data` |

## Qué hace cada script

### 1. Fuentes de ocurrencias (GPS y herbario)

| Script | Qué hace |
|---|---|
| `procesar_gbif.py` | Lee la descarga de GBIF (`data-fuentes/gbif_venezuela.zip`), filtra la calidad de las coordenadas y asigna estado y franja de altitud a cada registro. |
| `procesar_pteridoportal.py` | Lo mismo con la descarga Darwin Core de PteridoPortal. |
| `generar_ocurrencias_gps.py` | Escribe `docs/data/ocurrencias_gps.json`: cada coordenada válida, unida a su especie aceptada. |
| `coordenadas_relleno.py` | Detecta las coordenadas de relleno de GBIF (centro del país o de un estado asignado a ejemplares sin localidad precisa). Lo usan los cuatro scripts que leen coordenadas de GBIF (`procesar_gbif`, `generar_ocurrencias_gps`, `build_web_data`, `procesar_ecosistemas`), para que el criterio sea uno solo. |
| `calidad_gbif.py` | Regla única de calidad de los registros de GBIF (2026-12-08): conflicto entre el estado declarado y el de la coordenada (≥ 10 km), cultivado, incertidumbre > 20 km y altitud de etiqueta a > 800 m del DEM. Evalúa la descarga una vez (caché en `data-fuentes/adicionales/calidad_gbif.json`) y escribe `data-curacion/conflictos_estado_gbif.csv`, agrupado por coordenada, institución y estado declarado, con las `pistas` de cada grupo, la `propuesta` automática y la `decision_aplicada` (`coordenada` / `estado_declarado` / `excluir` / pendiente: sin estado, pero sigue siendo un ejemplar en Venezuela); la columna `decision` del autor, si se rellena, manda. Topónimos extranjeros: `data-curacion/localidades_fuera_de_venezuela.csv`. Motivo `altitud_fuera_de_nicho` (punto a > 1.000 m de todos los demás de la especie y fuera del Catálogo ± 500 m) → `data-curacion/altitud_fuera_de_nicho_gbif.csv` (`decision` = `mantener` lo anula). `generar_ocurrencias_gps.py` exporta las correcciones por especie a `docs/explorador/data/correcciones_gbif.json` (sellado), que la ficha muestra como nota. Lo usan los cinco scripts que leen GBIF (los cuatro anteriores y `generar_detalle_fichas`). Sin argumentos (`python scripts/calidad_gbif.py`) reescribe las auditorías desde la caché. |

### 2. Catálogo principal (`flora.json`)

| Script | Qué hace |
|---|---|
| `build_web_data.py` | **El script central.** Une el Excel del *Nuevo Catálogo*, WCVP/POWO, GBIF, PteridoPortal, el Libro Rojo y la UICN; aplica las correcciones de `data-curacion/`; escribe `docs/data/flora.json` y los informes de auditoría. **Las reglas de curación están escritas al principio del archivo.** |
| `lista_roja_2020.py` | Categorías y endemismo del Libro Rojo de la Flora Venezolana 2020, desde su lista publicada (la usa `build_web_data.py`). |
| `notas_endemismo.py` | Nota de la ficha cuando una obra nacional da una especie como endémica y POWO la registra fuera de Venezuela. |
| `autores.py` | Comparación de autores de nombres científicos (única definición): la usan `build_web_data.py` (regla 8, homónimos) y `auditar_autores_catalogo.py`. |
| `territorio.py` | Definición única de «Venezuela» en las áreas de WCVP (VEN + VNA) y regla de endemismo según WCVP. |
| `flora_hash.py` | Sello `flora_hash`: garantiza que todos los archivos derivados corresponden al mismo `flora.json`. |
| `reindexar_ids.py` | Repara un archivo derivado antiguo cuyos ids de especie quedaron desfasados. |

### 3. Datos del explorador

| Script | Qué hace |
|---|---|
| `build_explorador_data.py` | Genera los datos del explorador (`docs/explorador/data/`): estados, evidencia por especie y estado, especies por área, WCVP, capa de unidades de paisaje, celdas del analizador y obras. Se puede ejecutar por pasos: `--pasos estados,evidencia,areas,wcvp,altitud,celdas,obras`. |
| `generar_detalle_fichas.py` | Cruza las coordenadas con estados, unidades de paisaje y formaciones para las fichas (`docs/data/fichas_detalle.json`). |
| `fichas_bloques.py` | Reparte los datos de las fichas en bloques (`docs/explorador/data/ficha/`): siempre el último paso. |
| `paginas_buscadores.mjs` | Páginas sencillas por género y por especie endémica o amenazada, `sitemap.xml` y `robots.txt`, para que los buscadores encuentren las plantas (Node). |
| `exportar_version.mjs` | Tablas CSV de una versión citable de los datos (p. ej. para Zenodo) en `publicacion/version_<n>/`, solo en local. No publica nada (Node). |
| `verificar_version.py` | Comprueba esas tablas contra los datos de la web, sin usar el código que las genera. |
| `traducir_wcvp.py` | Traducción al español de forma de vida y bioma de WCVP. |
| `altitud_formaciones.py` | Rango de altitud de cada formación vegetal según la bibliografía (`data-curacion/altitud_formaciones.csv`). |
| `build_relieve.py` | Teselas y estadísticas del relieve a partir del modelo de elevación (SRTM). |
| `descargar_descripciones_gbif.py` | Descripciones morfológicas publicadas, desde GBIF, con obra y licencia (opcional). |
| `descargar_arboles_endemicos.py` | Lista roja de árboles endémicos (Provita & BGCI 2022) desde GBIF. |

### 4. Capas geográficas y formaciones vegetales

| Script | Qué hace |
|---|---|
| `actualizar_capa_ecosistemas.py` | Convierte el shapefile de formaciones vegetales a GeoJSON para la web. |
| `procesar_ecosistemas.py` | Especies por formación vegetal (GPS y Libro Rojo de los Ecosistemas) y riesgo de cada formación (`data-curacion/formaciones_libro_rojo.csv`). |
| `convertir_gis_web.py` | Convierte áreas protegidas y cuencas a GeoJSON ligeros (se usa al cambiar esas capas). |

### 5. Bibliografía regional

| Script | Qué hace |
|---|---|
| `asignar_poligonos_regionales.py` | Asocia cada obra a su polígono (área protegida, cuenca). Solo escribe los enlaces revisados a mano (`MAPEO_MANUAL`). |
| `grafias_obras_regionales.py` | Grafías de las listas regionales que no están en la WCVP: propone el nombre POWO a ≤ 2 letras si es de la familia que imprime la obra (o equivalente, `data-curacion/familias_equivalentes.csv`) → `data-curacion/grafias_obras_regionales.csv` (columna `decision` del autor). |
| `compilar_regionales.py` | Une las listas de especies de las obras con `flora.json`; cruza las grafías asumidas con nota. |
| `auditar_obras_regionales.py` | Revisión de las listas regionales frente a su obra (`data-curacion/revision_obras_regionales.csv`); la lee `compilar_regionales.py`. |
| `altitud_obras.py` | Rango de altitud curado de las obras que no lo dan (`data-curacion/altitud_obras.csv`). |
| `enriquecer_resumenes_regionales.py` | Revisa los resúmenes de las obras y avisa de incoherencias geográficas. |
| `indexar_pdfs_regionales.py` | Página del PDF donde cada obra cita cada especie. |
| `extraer_pdf_regional.py` | Extrae la lista de especies de un PDF regional (se usa al añadir una obra). |
| `extraer_guiana_shield.py`, `extraer_anexos_bolivar.py`, `extraer_cuyagua_ocr.py`, `extraer_guaramacal_dorr.py` | Extracción específica de cuatro obras (Guiana Shield; Gran Sabana e Imataca; Cuyagua; Guaramacal, con altitud por taxón). |
| `extraer_listas_regionales.py` | Lista de una obra regional leída de sus entradas de catálogo o de su tabla de especies (por letra, párrafo o fila), con página, altitud por entrada (o en columnas propias) si la da y control contra el total de la obra; admite tablas giradas, llamadas pegadas al nombre, erratas de composición documentadas y especies de la obra fuera de la tabla (`adicionales`, transcritas en `data-curacion/transcripciones/`), obras repartidas en varios PDF (`partes`) y texto con el código de la fuente desplazado (`decodificar`, helechos de *Flora de los Llanos*). |
| `lista_desde_transcripcion.py` | Lista de una obra cuya tabla está escaneada, cuyas filas no se pueden leer del PDF o que no publica lista, desde su transcripción manual en `data-curacion/transcripciones/`. |
| `descargar_bibliografia.py` | Descarga PDF de acceso abierto de la bibliografía regional. |

### 6. Auditorías contra los libros impresos

No forman parte de los flujos: se ejecutan a mano cuando se revisa una fuente.

| Script | Qué hace |
|---|---|
| `auditar_excel_vs_catalogo.py` | Coteja el Excel base, fila a fila, con el PDF del *Nuevo Catálogo* y con la lista roja publicada → `data-curacion/revision_excel_vs_catalogo.csv`. Con `--proponer` escribe las correcciones claras. |
| `leer_catalogo_pdf.py` | Lector del PDF del *Nuevo Catálogo* por su maquetación (lo usa la auditoría). Con `--autores` escribe el autor y la publicación de cada nombre (`data-curacion/catalogo_2008_autores.csv`). |
| `auditar_autores_catalogo.py` | Coteja el autor de cada nombre del Catálogo con el de la WCVP y marca los posibles homónimos mal unidos → `data-curacion/autores_catalogo_vs_wcvp.csv` (conserva la columna `decision`). |
| `auditar_catalogo_pdf.py`, `_parse_catalogo_pdf.py` | Auditoría anterior de la distribución por estado contra el PDF. |
| `verificar_lista_roja_pdf.py` | Segunda lectura independiente de la lista roja del Libro Rojo 2020 y comparación entrada a entrada. |
| `resolver_nombres_lista_roja.py` | Propone, con POWO/WCVP, a qué especie corresponde cada nombre del Libro Rojo que no cruza (`equivalencias_lista_roja_2020.csv`; conserva la columna `decision` del autor). |

### 7. Verificación

| Script | Qué hace |
|---|---|
| `verificar_analisis_areas.mjs` | **Se ejecuta siempre tras regenerar datos** (`node scripts/verificar_analisis_areas.mjs`, Node ≥ 22). Recalcula los conteos del analizador de áreas con el mismo código de la web y comprueba los sellos `flora_hash`. |
| `citas.py` | Única definición del estilo de cita del proyecto (botánico, como *Acta Botanica Venezuelica* y *Ernstia*): autores, año sin paréntesis, revista abreviada según `data-curacion/abreviaturas_revistas.csv` (BPH-2 de IPNI, NLM o la propia revista, con su fuente) y `revisar()`, que detecta lo que no cumple el estilo. |
| `citas_protologos.py` | Aplica a `protologos_ubicacion.csv` la cita de cada obra de `data-curacion/citas_protologos.csv` (cita anterior → cita nueva, completa o incompleta, y dónde se comprobó cada dato). `--comprobar` solo verifica. Después: `build_explorador_data.py --pasos evidencia`. |
| `verificar_curacion.py` | Comprueba la curación manual sin datos de terceros: estructura de todos los CSV de `data-curacion/`, reglas de `altitud_obras.csv` y que `protologos.json` y la evidencia `pro`/`proQ` sean las de `protologos_ubicacion.csv` (reutiliza los lectores del pipeline), y el estilo de las citas (C4). Lo ejecuta GitHub Actions en cada push (`.github/workflows/verificar.yml`, guía 6). |

## `_archivo/`

Scripts de migraciones y arreglos puntuales ya aplicados. Se guardan como historial; **no se ejecutan** (ver [`_archivo/README.md`](_archivo/README.md)).
