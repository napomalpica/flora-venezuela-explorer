# Explorador · Flora Vascular de Venezuela

Aplicación web estática (HTML/CSS/JS con módulos ES, sin compilación) que vive en `docs/explorador/` y reutiliza los datos de `docs/data/` del portal existente. No modifica el portal anterior.

## Ejecutar en local

```bash
cd docs
python -m http.server 8000
# abrir http://localhost:8000/explorador/
```

Los módulos ES y `fetch` no funcionan con `file://`; hace falta un servidor (también sirve GitHub Pages desde `docs/`).

## Regenerar datos propios del explorador

```bash
python scripts/build_explorador_data.py          # obligatorio tras cambiar los datos del portal
python scripts/indexar_pdfs_regionales.py        # páginas de cita en los PDF (pip install pymupdf)
python scripts/descargar_descripciones_powo.py   # descripciones POWO; prueba antes con --limite 50
```

`data-curacion/obras_complemento.csv` es editable a mano: completa citas/URL y define qué PDF corresponde a cada obra.

Lee `docs/data/*`, `data-curacion/auditoria_taxonomia.csv` y `data-wcvp/wcvp*.zip`, y escribe en `docs/explorador/data/`:

| Archivo | Contenido |
|---|---|
| `estados.geojson` | Límites estatales (disolución de `Altura_UP_estados.geojson`). |
| `evidencia.json` | Evidencia por especie y estado, separada por fuente: `cat`, `hg`, `hp`, `gg`, `gp`, `reg`, `res`. |
| `areas_gps.json` | Especies con GPS dentro de cada polígono (ANP, cuencas, formaciones, zonas de obras). |
| `wcvp.json` | Autoría, publicación, forma de vida, clima y distribución TDWG del WCVP. |
| `altitud_up.geojson` | Bandas de 200 m del DEM × estado × unidad de paisaje (base del analizador). |
| `relieve_estados.json` | Altitud mínima/máxima (con coordenada), media, percentiles e histograma de superficie (10 m) por estado, calculados con el DEM (`build_relieve.py`). |
| `dem/`, `sombreado/` | Teselas WebP del DEM (elevación + código de estado, sin pérdida) y del sombreado, z4–z10 (`build_relieve.py`). |
| `obras.json` | Índice de obras con citas corregidas y `estados_sin_poligono`. |
| `pdf_citas.json` | Página del PDF donde cada obra cita cada especie (indexar_pdfs_regionales.py). |
| `descripciones/` | Descripciones de POWO con su fuente, en lotes de 500 especies (descargar_descripciones_powo.py). |

Ejecutarlo cada vez que cambien `flora.json`, `ocurrencias_gps.json`, `fichas_detalle.json` o las capas.

## Relieve (DEM)

```bash
pip install rasterio pyproj scipy pillow
python scripts/build_relieve.py --dem "C:/Users/.../SIG/ModelodeElevacion_SRTM_WGS84/ModelodeElevacion_SRTM_WGS84/ModelodeElevacion_SRTM_WGS84.tif"
```

- Lee el SRTM de 1″ a resolución completa para las estadísticas (exactas) y la pirámide ×2 (`.ovr`) para las teselas.
- Un píxel pertenece a un estado si su centro cae en el polígono de `dissolve_states()` (la misma definición de estado que el resto del explorador). Área elipsoidal por celda. El NoData no se rellena.
- `relieve_estados.json → meta.exacta` es `false` si las cifras salieron de una versión remuestreada; la web lo avisa.
- El menú «Relieve» del mapa: selección de uno o más estados, rango altitudinal acotado al mínimo y máximo del DEM en esos estados, superficie dentro del rango y resaltado en el mapa. Las cifras salen del histograma, no de las teselas.

## Estructura

```
js/config.js     Registro de evidencias, capas y categorías (único lugar a editar para crecer)
js/config_mapa.js Mapas base (satélite con etiquetas por defecto) y configuración del relieve
js/dem.js        Decodificación de las teselas de elevación y protocolo «relieve://» para MapLibre
js/store.js      Carga perezosa, decodificación de flora.json, índices y filtros taxonómicos
js/evidence.js   Resolvers por tipo de área + contadores exactos (count / only / records)
js/ui.js         Utilidades de interfaz (barras, insignias, CSV, popovers)
js/nav.js        Hash ↔ estado y autocompletado
js/analisis.js   Motor del analizador de áreas (4 niveles, lectura KML/KMZ/GeoJSON/GPX/Shapefile)
js/views/*.js    Portada, mapa (+ mapa_analisis.js, mapa_relieve.js), catálogo, ficha de taxón, familias, fuentes
```

## Añadir una nueva fuente de evidencia

1. Generarla en el pipeline con una clave nueva (p. ej. `herb_local`) dentro de `evidencia.json` o `areas_gps.json`.
2. Declararla en `EVIDENCE` (`js/config.js`): etiqueta, color, método, descripción y `scopes`.
3. Si es de ámbito estatal, añadir su clave al bucle de `getEvidence()` en `store.js`; si es de polígono, poblarla en el resolver correspondiente de `evidence.js`.

Insignias, barras, filtros, leyendas, matriz de la ficha y exportación CSV se generan automáticamente. Un tipo sin registros en un área no se muestra.

## Añadir una nueva capa de análisis

1. Añadir la capa en `LAYERS` (`config.js`) con `areaType` y `path`.
2. Añadir la capa a `LAYERS` en `scripts/build_explorador_data.py` para precalcular sus GPS.
3. Registrar un resolver con el mismo `areaType` en `evidence.js` y su estilo en `enableLayer()` de `views/mapa.js`.
