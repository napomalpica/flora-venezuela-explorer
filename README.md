# Flora Vascular de Venezuela · Explorador botánico y geoespacial

> Una plataforma web para consultar **qué plantas vasculares hay en Venezuela, dónde se han registrado y con qué evidencia**. Reúne en un solo mapa catálogos nacionales, colecciones de herbario, coordenadas GPS, listas de conservación y bibliografía regional, sin mezclar ni ocultar ninguna fuente.

**Estado:** en desarrollo activo · **Versión de prueba:** https://flora-venezuela-explorer.pages.dev (con contraseña, se puede solicitar por mail caso quieran revisar)

![Mapa del explorador: riqueza de especies por estado y resumen de la evidencia de presencia por fuente](.github/capturas/mapa.webp)

---

## En pocas palabras

Mi país Venezuela es uno de los países con mayor diversidad de plantas del mundo, pero la información sobre su flora está dispersa: un catálogo nacional impreso, bases de datos internacionales, miles de ejemplares de herbario digitalizados y decenas de artículos regionales. Cada fuente dice algo distinto y con un grado de certeza distinto.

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

<table>
<tr>
<td width="50%"><img src=".github/capturas/analisis_merida.webp" alt="Informe del estado Mérida: registros GPS sobre el mapa y descripción del paisaje, la vegetación y la flora con sus fuentes"></td>
<td width="50%"><img src=".github/capturas/ficha_espeletia.webp" alt="Ficha de Espeletia trujillensis: nombre aceptado en WCVP, endemismo con sus fuentes, categorías del Libro Rojo y de la UICN y mapa de distribución"></td>
</tr>
<tr>
<td><b>Análisis de un área</b> (estado Mérida): registros GPS y una descripción del paisaje, la vegetación y la flora redactada solo con datos, cada frase con su fuente.</td>
<td><b>Ficha de especie</b> (<i>Espeletia trujillensis</i>, frailejón): nombre aceptado, endemismo y conservación, cada dato con la obra que lo respalda.</td>
</tr>
</table>

## La idea central: la evidencia nunca se mezcla

"Esta planta está en este lugar" puede significar cosas muy distintas. No es lo mismo que un catálogo lo afirme, que exista un ejemplar con coordenadas GPS o que solo sea *posible* por la altitud del terreno. Por eso cada tipo de evidencia se guarda, se cuenta y se muestra **por separado**, con su propio color y su propia explicación:

| Evidencia | Qué significa |
|---|---|
| Nuevo Catálogo | El estado figura en la distribución publicada por Hokche et al. (2008). |
| GPS · GBIF / GPS · PteridoPortal | Hay registros con coordenadas que caen dentro del área (cruce punto-en-polígono). No cuentan las coordenadas de relleno: el centro del país o de un estado asignado a ejemplares sin localidad precisa. |
| Herbario GBIF / Herbario Pterido | GBIF: el estado donde cae la coordenada del ejemplar, tras filtrar su incertidumbre. PteridoPortal: el estado escrito en la etiqueta. |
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
- **Web (JavaScript sin compilación).** Módulos ES nativos que se cargan bajo demanda. No necesita servidor de aplicaciones ni base de datos: se publica como sitio estático (Cloudflare Pages).
- **Comprobación de los conteos.** `node scripts/verificar_analisis_areas.mjs` (Node ≥ 22) recalcula los conteos del analizador de áreas directamente sobre los datos y comprueba que todos los archivos derivados llevan el mismo sello de ids (`flora_hash`).
- **Reglas de curación explícitas.** Por ejemplo: solo nombres aceptados en WCVP, exclusión de *sp.*, *cf.* y *aff.*, veto de POWO sobre el endemismo y ningún dato rellenado por suposición (si falta, queda vacío). Están documentadas al inicio de [`scripts/build_web_data.py`](scripts/build_web_data.py).

## Guías: cómo se hace cada cosa

Los procedimientos están escritos paso a paso, en lenguaje llano, en la carpeta [`guias/`](guias/README.md):

| Guía | Para… |
|---|---|
| [1 · Ver la web en tu ordenador](guias/01_ver_la_web_en_tu_ordenador.md) | Abrir el explorador sin internet o probar un cambio. |
| [2 · Actualizar los datos](guias/02_actualizar_los_datos.md) | Regenerar los datos tras una descarga nueva, una obra nueva o una corrección, y comprobar los conteos. |
| [3 · Corregir un dato](guias/03_corregir_un_dato.md) | Corregir un estado, una altitud, un nombre o una familia, con su fuente. |
| [4 · Publicar y compartir la web](guias/04_publicar_y_compartir.md) | Publicar los cambios, cambiar la contraseña, dar acceso. |
| [5 · Guardar los cambios con Git y GitHub](guias/05_guardar_cambios_con_git.md) | Ramas, commits, pull requests. |
| [6 · Verificación automática en GitHub](guias/06_verificacion_automatica.md) | Qué comprueba GitHub en cada cambio y qué hacer si falla. |

Lo más rápido, para ver la web en local:

```bash
python actualizar_portal.py servidor
# abrir http://localhost:8000/explorador/
```

## Estructura del repositorio

```
├── README.md                Este archivo
├── guias/                   Procedimientos paso a paso
├── actualizar_portal.py     Atajo: ejecuta los scripts en el orden correcto
├── scripts/                 Pipeline de datos en Python (mapa en scripts/README.md)
│   └── _archivo/            Scripts retirados (historial, no se ejecutan)
├── data-curacion/           Correcciones, decisiones y auditorías del autor (mapa en data-curacion/README.md)
├── data-fuentes/regionales/ Listas de especies transcritas de la bibliografía regional
├── docs/                    Sitio web publicado
│   ├── index.html           Portada: redirige al explorador
│   ├── data/                Datos generados (flora.json, ecosistemas, obras regionales)
│   └── explorador/          Explorador (mapa, análisis de áreas, fichas)
├── functions/               Contraseña de la versión de prueba (Cloudflare Pages)
├── CLAUDE.md                Decisiones de método del autor e instrucciones para el asistente de programación
└── requirements.txt         Librerías de Python necesarias
```

Los archivos originales de terceros (descargas de WCVP, GBIF, UICN, PteridoPortal, capas GIS y PDF) **no se incluyen** en el repositorio: pesan cientos de MB y cada fuente tiene sus propias condiciones de uso. La web sí publica los datos ya procesados que necesita (ver *Licencia*). Dónde colocarlos para regenerar los datos: [guía 2](guias/02_actualizar_los_datos.md).

### Sobre el Excel base

`data-fuentes/Base de datos, Plantas vasculares VE.xlsx` es la transcripción manual del *Nuevo Catálogo de la Flora Vascular de Venezuela* (Hokche et al., 2008), hecha por el autor del proyecto entre 2015 y 2020. Puede contener errores de transcripción: los hallados al cotejarla con el PDF del Catálogo se corrigen en `data-curacion/correcciones_catalogo.csv`, con la página de cada corrección. El cotejo completo, fila a fila (estados, altitud y endemismo contra el Catálogo; categorías del Libro Rojo y «Endemica LR» contra la lista publicada en Huérfano et al., 2020), está en `data-curacion/revision_excel_vs_catalogo.csv`.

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

- **SIG:** QGIS, para preparar el modelo de elevación (SRTM) y las capas vectoriales (estados, unidades de paisaje, formaciones vegetales, áreas protegidas y cuencas); rasterio y pyproj para el relieve en Python.
- **Datos:** Python · pandas · NumPy · SciPy · Shapely · GeoPandas · PyMuPDF · Pillow
- **Web:** JavaScript (módulos ES) · HTML · CSS · MapLibre GL JS · Turf.js · JSZip · shpjs
- **Publicación:** Cloudflare Pages (sitio estático)

## Autor

**Napoleón H. Malpica** · [napomalpica@gmail.com](mailto:napomalpica@gmail.com)

Comentarios, correcciones y nuevas fuentes son bienvenidos.

## Cómo citar

> Malpica, N. H. (2026). *Flora Vascular de Venezuela: explorador botánico y geoespacial* [Software y base de datos]. https://github.com/napomalpica/flora-venezuela-explorer

Añade la fecha de consulta, porque los datos se actualizan. En BibTeX:

```bibtex
@software{malpica_flora_venezuela_2026,
  author = {Malpica, Napoleón Hely},
  title  = {Flora Vascular de Venezuela: explorador botánico y geoespacial},
  year   = {2026},
  url    = {https://github.com/napomalpica/flora-venezuela-explorer}
}
```

GitHub ofrece la misma cita, en APA y en BibTeX, en el botón *Cite this repository* (sale de [`CITATION.cff`](CITATION.cff)).

Si usas un dato concreto (una distribución, una categoría de amenaza, un registro), cita además la obra o la base de datos de la que procede: la web la indica en cada ficha y en *Fuentes y método*.

## Licencia

- **Código** (`scripts/`, `actualizar_portal.py` y la web en `docs/`): licencia [MIT](LICENSE).
- **Curación del autor** (`data-curacion/`: correcciones, equivalencias, decisiones y auditorías): [CC BY 4.0](data-curacion/LICENSE). Se puede reutilizar citando al autor y este repositorio.
- **Datos de terceros:** los archivos de datos de la web (`docs/data/`, `docs/explorador/data/`) incluyen datos derivados de WCVP/POWO, GBIF, PteridoPortal, la Lista Roja de la UICN, las capas del Geoportal de Provita y obras publicadas (Nuevo Catálogo, Libro Rojo de la Flora Venezolana, Libro Rojo de los Ecosistemas Terrestres y bibliografía regional). Cada fuente conserva su licencia y sus condiciones de uso, y debe citarse según se indica en la sección *Fuentes y método* de la web.
