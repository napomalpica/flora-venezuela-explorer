# Explorador · Flora Vascular de Venezuela

Aplicación web estática (HTML/CSS/JS con módulos ES, sin compilación) que vive en `docs/explorador/` y usa los datos de `docs/data/` y `docs/explorador/data/`. Procedimientos paso a paso: [`guias/`](README.md) (esta misma carpeta). Este documento estaba en `docs/explorador/README.md`; se movió aquí para que no se publique en la web (auditoría H1, 2026-12-12).

## Ejecutar en local

```bash
cd docs
python -m http.server 8000
# abrir http://localhost:8000/explorador/
```

Los módulos ES y `fetch` no funcionan con `file://`; hace falta un servidor. La versión publicada la sirve Cloudflare Pages desde `docs/` (guía 4).

## Regenerar datos propios del explorador

```bash
python scripts/descargar_arboles_endemicos.py    # lista roja de árboles endémicos (GBIF; ~6 min)
python scripts/build_explorador_data.py          # obligatorio tras cambiar los datos del portal
python scripts/build_explorador_data.py --pasos evidencia,obras   # solo algunos pasos
python scripts/indexar_pdfs_regionales.py        # páginas de cita en los PDF (pip install pymupdf)
python scripts/descargar_descripciones_gbif.py   # descripciones de GBIF; prueba antes con --limite 50
```

`data-curacion/obras_complemento.csv` es editable a mano: completa citas/URL y define qué PDF corresponde a cada obra.

Lee `docs/data/*`, `data-curacion/auditoria_taxonomia.csv` y `data-wcvp/wcvp*.zip`, y escribe en `docs/explorador/data/`:

| Archivo | Contenido |
|---|---|
| `estados.geojson` | Límites estatales (disolución de `Altura_UP_estados.geojson`). |
| `evidencia.json` | Evidencia por especie y estado, separada por fuente: `cat`, `catQ`, `hg`, `hp`, `lrf`, `arb`, `gg`, `gp`, `reg`, `res` (y `catAlt`). |
| `areas_gps.json` | Especies con GPS dentro de cada polígono (ANP, cuencas, municipios, formaciones, zonas de obras). |
| `municipios.geojson`, `municipios_especies.json` | Límites municipales (IGVSB 2016) y municipios donde está registrada cada especie, con la vía de cada uno (`scripts/municipios.py`, `scripts/municipios_especies.py`). |
| `wcvp.json` | Autoría, publicación, forma de vida, clima y distribución TDWG del WCVP. |
| `paisajes.geojson` | Unidades de paisaje y su región (Huber & Oliveira-Miranda 2010). |
| `celdas.json` | Base del analizador: celdas estado × unidad de paisaje × franja de 200 m del SRTM (`scripts/franjas_srtm.py`) × formación vegetal con superficie geodésica exacta; piezas de cada área protegida, cuenca y zona de obra por celda; celda de cada punto de `ocurrencias_gps.json` (misma posición) y cuántos de sus ejemplares tienen la formación clara en el mapa (`gps_formacion`, de `scripts/formaciones_gps.py`). |
| `celdas_geo.json` | Geometría simplificada (~400 m, sin manchas menores de 0,2 km²) de las celdas. Solo se descarga al dibujar o subir un polígono, o para dibujar un recorte. |
| `altitud_zonas.json` | Altitud mínima, mediana y máxima que se muestra de cada zona (SRTM y cumbres medidas de `data-curacion/cumbres.csv`; `scripts/altitud_zonas.py`). |
| `relieve_estados.json` | Altitud mínima/máxima (con coordenada), media, percentiles e histograma de superficie (10 m) por estado, calculados con el DEM (`build_relieve.py`). |
| `dem/`, `sombreado/` | Teselas WebP del DEM (elevación + código de estado, sin pérdida) y del sombreado, z4–z10 (`build_relieve.py`). |
| `obras.json` | Índice de obras con citas corregidas y `estados_sin_poligono`. |
| `conservacion.json` | Por especie: ficha del Libro Rojo 2020 (`lrf`: categoría, criterios, altitud, página), historia desde 2003 (`lr03`: cambio de categoría con su motivo, eliminación o nombre anterior) y lista de árboles endémicos 2022 (`arb`). Fuentes: `data-curacion/libro_rojo_2020_cambios_2003.csv`, `data-curacion/libro_rojo_2020_fichas_lara.csv`, `data-fuentes/listas_rojas/arboles_endemicos_provita_bgci_2022.csv`. Los nombres que no cruzan con el catálogo quedan en `data-curacion/auditoria_fuentes_conservacion.csv`. |
| `pdf_citas.json` | Página del PDF donde cada obra cita cada especie (indexar_pdfs_regionales.py). |
| `ficha/` | Los datos de cada ficha en 200 bloques por identificador POWO, más las tablas comunes (`scripts/fichas_bloques.py`). Copia exacta de los archivos anteriores, para que abrir una especie no los descargue enteros. |
| `gbif_claves.json` | Clave de cada especie en GBIF, para enlazar a su página (descargar_descripciones_gbif.py) |
| `descripciones/` | Descripciones morfológicas publicadas, desde GBIF, con su obra, licencia e idioma (descargar_descripciones_gbif.py; POWO bloquea las descargas automáticas). |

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
js/ui.js         Utilidades de interfaz (barras, insignias, descargas, popovers)
js/excel_zona.js Excel de una zona o de un estudio: hojas «Plantas», «Cómo leer» y «Estudios» (textos en config.js: CLASES_EXCEL y FUENTE_EXPLICADA)
js/xlsx.js       Escritor mínimo de .xlsx sobre JSZip
js/mapa_estatico.js Mapa por estados en SVG para navegadores sin WebGL (vista: views/mapa_sinwebgl.js; también en la ficha)
js/nav.js        Hash ↔ estado y autocompletado
js/analisis.js   Motor del analizador de áreas (4 niveles, recorte altitudinal por bandas DEM, lectura KML/KMZ/GeoJSON/GPX/Shapefile)
js/views/*.js    Portada, mapa (+ mapa_analisis.js, mapa_relieve.js, mapa_esfuerzo.js, mapa_obra.js, mapa_obras_lista.js), catálogo, ficha de taxón, familias, fuentes
```

## Añadir una nueva fuente de evidencia

1. Generarla en el pipeline con una clave nueva (p. ej. `herb_local`) dentro de `evidencia.json` o `areas_gps.json`.
2. Declararla en `EVIDENCE` (`js/config.js`): etiqueta, color, método, descripción, `scopes` y `presence` (`"area"` si documenta la presencia dentro del área, `"territorio"` si la documenta en el estado o región sin localizarla en el polígono, ausente si no es evidencia de presencia). `presence` decide qué evidencias excluyen la etiqueta «Potencial (Catálogo)» y cómo se reparte cada especie en el resumen. Si enlaza obras, `works: true`.
3. Explicarla en una frase sencilla en `FUENTE_EXPLICADA` (`js/config.js`), para la hoja «Cómo leer» del Excel. Si falta, la web se detiene.
4. Si es de ámbito estatal, añadir su clave al bucle de `getEvidence()` en `store.js`; si es de polígono, poblarla en el resolver correspondiente de `evidence.js`.

Insignias, barras, filtros, leyendas, matriz de la ficha y descargas se generan automáticamente. Un tipo sin registros en un área no se muestra.

## Reglas del analizador de áreas y verificación

- **Estado completo** (selección directa o polígono que cubre ≥ 98 % del estado, sin recorte altitudinal): se incorporan las evidencias estatales de `evidencia.json` (`cat`, `catQ`, `hg`, `hp`, `res`), cada una por separado; ese estado no aporta «Potencial».
- **Polígono parcial o recorte altitudinal**: «Potencial (Catálogo)» = especies con `cat` en el estado y `catAlt` solapado con el rango DEM del área, excluidas las cultivadas y cualquier especie con una evidencia con `presence` (GPS, bibliografía regional aplicable —incluidas las obras sin polígono—, registros de un estado completo).
- **Zona**: uno o varios territorios combinables (estados, municipios, unidades de paisaje, formaciones vegetales, áreas protegidas, cuencas, polígonos dibujados o subidos), expresados en celdas de `celdas.json`. Las zonas sin polígonos propios se guardan en el enlace (`#/mapa?zona=estado:LA|anp:62&alt=1000-3600&fv=5,10`).
- **Recortes** (opcionales): por altitud (bandas de 200 m) y por formación vegetal; GPS, obras y formaciones se recalculan sobre las celdas que quedan. Con recorte, ningún estado cuenta como completo.

Comprobación reproducible con los datos reales (Node ≥ 22, sin dependencias):

```bash
node scripts/verificar_analisis_areas.mjs
```

Ejecuta los módulos reales del explorador y contrasta cada conteo con un recálculo independiente sobre los JSON.

## Añadir una nueva capa de análisis

1. Añadir la capa en `LAYERS` (`config.js`) con `areaType` y `path`.
2. Añadir la capa a `LAYERS` en `scripts/build_explorador_data.py` para precalcular sus GPS.
3. Registrar un resolver con el mismo `areaType` en `evidence.js` y su estilo en `enableLayer()` de `views/mapa.js`.
