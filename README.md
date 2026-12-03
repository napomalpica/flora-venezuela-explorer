# Flora Vascular de Venezuela · Explorador botánico y geoespacial

> Una plataforma web para consultar **qué plantas vasculares hay en Venezuela, dónde se han registrado y con qué evidencia**. Reúne en un solo mapa catálogos nacionales, colecciones de herbario, coordenadas GPS, listas de conservación y bibliografía regional, sin mezclar ni ocultar ninguna fuente.

**Estado:** en desarrollo activo · **Demo en línea:** _pendiente (se publicará con GitHub Pages)_

<!-- CAPTURA: cuando tengas la demo, añade aquí una imagen, por ejemplo:
![Vista del mapa del explorador](docs/assets/captura_mapa.png) -->

---

## En pocas palabras

Venezuela es uno de los países con mayor diversidad de plantas del mundo, pero la información sobre su flora está dispersa: un catálogo nacional impreso, bases de datos internacionales, miles de ejemplares de herbario digitalizados y decenas de artículos regionales. Cada fuente dice algo distinto y con un grado de certeza distinto.

Este proyecto:

1. **Reúne** esas fuentes para unas **19.500 especies aceptadas** de plantas vasculares (la cifra exacta de cada regeneración está en `docs/data/flora.json → meta.total`).
2. **Unifica los nombres científicos** contra el estándar mundial (WCVP / POWO, Royal Botanic Gardens, Kew). Así, una misma especie que aparece con nombres diferentes en distintas fuentes se reconoce como una sola.
3. **Cruza todo en el espacio**: estados, áreas protegidas, cuencas, formaciones vegetales y altitud.
4. **Lo muestra en una web** que cualquier persona puede usar, desde un botánico hasta un estudiante, y que siempre deja ver **de dónde sale cada dato**.

## Qué se puede hacer en la web

| Sección | Para qué sirve |
|---|---|
| **Mapa** | Explorar capas (riqueza por estado, ocurrencias GPS, formaciones vegetales, unidades de paisaje, relieve, áreas protegidas, cuencas, áreas de estudio de obras regionales) y **analizar un área**: un estado, una formación, una unidad de paisaje, una franja de altitud, o una zona dibujada o subida en KML, KMZ, GeoJSON, GPX o Shapefile. El informe da la lista de especies con su evidencia y una descripción del paisaje, la vegetación y la flora del área. |
| **Especies** | Buscar y filtrar el catálogo por nombre, sinónimo, género o familia. |
| **Ficha de taxón** | Ver la nomenclatura, el estado de conservación, la distribución por estado desglosada por fuente, la distribución mundial según WCVP, una descripción morfológica publicada (cuando GBIF la tiene, con su obra y licencia) y las obras que citan la especie. |
| **Familias** | Recorrer la flora por familia botánica. |
| **Fuentes y método** | Consultar las citas completas y la explicación de cada tipo de evidencia. |

## La idea central: la evidencia nunca se mezcla

"Esta planta está en este lugar" puede significar cosas muy distintas. No es lo mismo que un catálogo lo afirme, que exista un ejemplar con coordenadas GPS o que solo sea *posible* por la altitud del terreno. Por eso cada tipo de evidencia se guarda, se cuenta y se muestra **por separado**, con su propio color y su propia explicación:

| Evidencia | Qué significa |
|---|---|
| Nuevo Catálogo | El estado figura en la distribución publicada por Hokche et al. (2008). |
| GPS · GBIF / GPS · PteridoPortal | Hay registros con coordenadas que caen dentro del área (cruce punto-en-polígono). |
| Herbario GBIF / Herbario Pterido | El estado aparece escrito en la etiqueta del ejemplar, sin coordenada validada. |
| Bibliografía regional / local / territorial | La especie está citada en un inventario florístico cuya área de estudio coincide con la zona. |
| Libro Rojo de los Ecosistemas | La especie aparece nombrada al describir la formación vegetal analizada (Huber & Oliveira-Miranda 2010; Oliveira-Miranda et al. 2010). |
| Revisión taxonómica | Citada en una revisión nacional para un estado del área (desactivada por defecto). |
| Sin desglose | El dato existe en la distribución consolidada, pero ninguna fuente desagregada lo explica. **Se muestra para auditarlo, no para ocultarlo.** |
| Potencial (Catálogo) / Potencial (bibliografía regional) | **No es evidencia de presencia.** Es una proyección por estado y altitud, cada una por separado según su fuente. |

Todas estas categorías se declaran en un único archivo de configuración ([`docs/explorador/js/config.js`](docs/explorador/js/config.js)). Para añadir una fuente nueva basta con declararla ahí: las etiquetas, los filtros, las leyendas y la exportación CSV se generan solos.

## Cómo funciona (arquitectura)

```mermaid
flowchart LR
    A["Fuentes originales<br/>Catálogo 2008 · WCVP/POWO · GBIF<br/>PteridoPortal · UICN · Libro Rojo<br/>capas GIS · bibliografía"] --> B["Pipeline en Python<br/>scripts/"]
    C["Curación manual<br/>data-curacion/"] --> B
    B --> D["Datos listos para la web<br/>JSON y GeoJSON en docs/"]
    D --> E["Web estática<br/>HTML · CSS · JavaScript<br/>MapLibre GL · Turf"]
```

- **Pipeline de datos (Python).** Lee las fuentes originales, reconcilia la taxonomía con WCVP, filtra la calidad de las coordenadas, hace los cruces espaciales (Shapely) y escribe archivos JSON/GeoJSON optimizados. Lo orquesta [`actualizar_portal.py`](actualizar_portal.py).
- **Web (JavaScript sin compilación).** Módulos ES nativos que se cargan bajo demanda. No necesita servidor de aplicaciones ni base de datos: se publica como sitio estático (GitHub Pages).
- **Comprobación de los conteos.** `node scripts/verificar_analisis_areas.mjs` (Node ≥ 22) recalcula los conteos del analizador de áreas directamente sobre los datos y comprueba que todos los archivos derivados llevan el mismo sello de ids (`flora_hash`).
- **Reglas de curación explícitas.** Por ejemplo: solo nombres aceptados en WCVP, exclusión de *sp.*, *cf.* y *aff.*, veto de POWO sobre el endemismo y ningún dato rellenado por suposición (si falta, queda vacío). Están documentadas al inicio de [`scripts/build_web_data.py`](scripts/build_web_data.py).

## Estructura del repositorio

```
├── actualizar_portal.py     Orquestador: ejecuta el pipeline por bloques
├── scripts/                 Pipeline de datos en Python
│   └── _archivo/            Scripts de migraciones anteriores (histórico)
├── data-curacion/           Curación manual y tablas de auditoría
├── data-fuentes/regionales/ Listas de especies transcritas de la bibliografía regional
├── functions/               Contraseña de acceso de la versión de prueba (Cloudflare Pages)
├── docs/                    Sitio web publicado
│   ├── index.html           Portada: redirige al explorador
│   ├── data/                Datos generados (flora.json, ecosistemas, obras regionales)
│   └── explorador/          Explorador (mapa, análisis de áreas, fichas)
└── requirements.txt         Librerías de Python necesarias
```

Los archivos originales de terceros (descargas de WCVP, GBIF, UICN, PteridoPortal, capas GIS y PDF) **no se incluyen** en el repositorio: pesan cientos de MB y cada fuente tiene sus propios términos de uso. La web sí publica los datos ya procesados que necesita (ver *Licencia*). La sección siguiente explica cómo obtener los originales.

## Cómo ejecutarlo

### Solo ver la web (no hace falta Python ni descargar nada)

```bash
cd docs
python -m http.server 8000
# abrir http://localhost:8000/explorador/
```

Hace falta un servidor local porque los navegadores bloquean la carga de datos desde `file://`.

### Versión de prueba publicada (Cloudflare Pages)

La carpeta `docs/` se publica en Cloudflare Pages desde la rama `main` (salida `docs`, sin comando de compilación). Mientras el repositorio sea privado, el sitio pide una contraseña única: `functions/_middleware.js` la compara con la variable secreta `CLAVE_SITIO` del proyecto (Settings → Variables and secrets, entorno Production). Sin esa variable, el sitio no se sirve. En local no se pide contraseña.

### Regenerar los datos desde cero

1. Instalar las dependencias: `pip install -r requirements.txt`
2. Colocar las fuentes originales en estas rutas (son las que esperan los scripts):

   | Archivo esperado | Fuente |
   |---|---|
   | `data-wcvp/wcvp.zip` | World Checklist of Vascular Plants (Kew) |
   | `data-iucn/iucn-latest.zip` | Descarga de la Lista Roja de la UICN |
   | `data-fuentes/gbif_venezuela.zip` | Descarga de GBIF en formato *Simple occurrence data* |
   | `.zip` Darwin Core de PteridoPortal (se pasa con `--zip`) | PteridoPortal |
   | `data-fuentes/Base de datos, Plantas vasculares VE.xlsx` | Transcripción manual del *Nuevo Catálogo de la Flora Vascular de Venezuela* (Hokche et al., 2008), hecha por el autor del proyecto entre 2015 y 2020. Puede contener errores de transcripción: los hallados al cotejarla con el PDF del Catálogo se corrigen en `data-curacion/correcciones_catalogo.csv`, con la página de cada corrección. El cotejo completo, fila a fila (estados, altitud y endemismo contra el Catálogo; categorías del Libro Rojo y «Endemica LR» contra la lista publicada en Huérfano et al., 2020), está en `data-curacion/revision_excel_vs_catalogo.csv` (columna `decision` para el autor); se regenera con `python scripts/auditar_excel_vs_catalogo.py <catalogo.pdf> [excel.xlsx]`, que lee el PDF por su maquetación (`scripts/leer_catalogo_pdf.py`). |
   | `data-fuentes/gis/` | Capas de formaciones vegetales, áreas protegidas y cuencas (Geoportal de Provita) |

3. Ejecutar el orquestador:

   ```bash
   python actualizar_portal.py base         # GBIF, PteridoPortal, catálogo, GPS y fichas
   python actualizar_portal.py gis          # capa de ecosistemas
   python actualizar_portal.py regionales   # bibliografía regional
   python scripts/build_explorador_data.py  # datos del explorador (incluye la capa de unidades de paisaje)
   python scripts/build_relieve.py --dem RUTA/AL/DEM.tif   # teselas y estadísticas del relieve (SRTM 1″)
   python scripts/descargar_descripciones_gbif.py          # descripciones morfológicas desde GBIF (opcional)
   node scripts/verificar_analisis_areas.mjs               # comprobar los conteos
   ```

## Fuentes de datos

- Hokche, O., P. E. Berry & O. Huber (eds.). 2008. *Nuevo Catálogo de la Flora Vascular de Venezuela*. Fundación Instituto Botánico de Venezuela Dr. Tobías Lasser, Caracas.
- Huérfano, A., I. Fedón & J. Mostacero (eds.). 2020. *Libro Rojo de la Flora Venezolana*. 2.ª ed. Instituto Experimental Jardín Botánico Dr. Tobías Lasser, UCV, Caracas.
- Govaerts, R. et al. 2021. The World Checklist of Vascular Plants. *Scientific Data* 8: 215. https://doi.org/10.1038/s41597-021-00997-6
- POWO. 2026. *Plants of the World Online*. Royal Botanic Gardens, Kew. https://powo.science.kew.org/
- IUCN. 2026. *The IUCN Red List of Threatened Species*. https://www.iucnredlist.org
- GBIF.org. 2026. GBIF Occurrence Download. https://www.gbif.org
- PteridoPortal. https://pteridoportal.org/portal (consultado el 2026-11-23).
- Huber, O. & M. A. Oliveira-Miranda. 2010. Ambientes terrestres. En: Rodríguez, J. P., F. Rojas-Suárez & D. Giraldo Hernández (eds.). *Libro Rojo de los Ecosistemas Terrestres de Venezuela*. Provita, Caracas.
- Provita. Geoportal de Provita: límites estatales, modelo digital de elevación, áreas naturales protegidas y cuencas hidrográficas.
- Bibliografía florística regional: las citas completas de cada obra están en `data-curacion/citas_obras.csv` y en la sección *Fuentes y método* de la web.

## Tecnologías

**Datos:** Python · pandas · NumPy · Shapely · GeoPandas · PyMuPDF
**Web:** JavaScript (módulos ES) · HTML · CSS · MapLibre GL JS · Turf.js · JSZip · shpjs
**Publicación:** GitHub Pages (sitio estático)

## Autor

**Napoleón Hely Malpica Salazar**
<!-- Añade aquí tu enlace de contacto (LinkedIn, correo o web personal). -->

## Licencia

- **Código** (`scripts/`, `actualizar_portal.py` y la web en `docs/`): licencia [MIT](LICENSE).
- **Curación del autor** (`data-curacion/`: correcciones, equivalencias, decisiones y auditorías): [CC BY 4.0](data-curacion/LICENSE). Se puede reutilizar citando al autor y este repositorio.
- **Datos de terceros:** los archivos de datos de la web (`docs/data/`, `docs/explorador/data/`) incluyen datos derivados de WCVP/POWO, GBIF, PteridoPortal, la Lista Roja de la UICN, las capas del Geoportal de Provita y obras publicadas (Nuevo Catálogo, Libro Rojo de la Flora Venezolana, Libro Rojo de los Ecosistemas Terrestres y bibliografía regional). Cada fuente conserva su licencia y sus condiciones de uso, y debe citarse según se indica en la sección *Fuentes y método* de la web.
