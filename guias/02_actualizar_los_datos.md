# 2 · Actualizar los datos

**Cuándo:** hay una descarga nueva de una fuente, una obra regional nueva, una capa GIS nueva o cambiaste algo en `data-curacion/` (guía 3).
**Necesitas:** Python con las librerías del proyecto y las fuentes originales en su sitio (ver abajo). Para el último paso, **Node.js 22 o superior** (https://nodejs.org, versión «LTS»).

La web no lee las fuentes originales: lee archivos ya preparados en `docs/`. Los **scripts** (carpeta `scripts/`) leen las fuentes, aplican la curación y escriben esos archivos. Actualizar los datos es **volver a ejecutar los scripts**.

## Paso 0 · Preparar el ordenador (solo la primera vez)

```powershell
pip install -r requirements.txt
```

## Paso 1 · Colocar las fuentes originales

Las fuentes de terceros no están en GitHub (pesan mucho y tienen sus propias licencias). Cada script las busca en una ruta fija:

| Fuente | Dónde ponerla | De dónde sale |
|---|---|---|
| WCVP (Kew) | `data-wcvp/wcvp.zip` | Descarga de la World Checklist of Vascular Plants |
| Lista Roja de la UICN | `data-iucn/iucn-latest.zip` | Descarga de https://www.iucnredlist.org |
| GBIF | `data-fuentes/gbif_venezuela.zip` | Descarga de GBIF en formato *Simple occurrence data* |
| PteridoPortal | cualquier `.zip` con `occurrences.csv` en `data-fuentes/` | Descarga Darwin Core de PteridoPortal |
| Excel base (transcripción del *Nuevo Catálogo*) | `data-fuentes/Base de datos, Plantas vasculares VE.xlsx` | Trabajo del autor (2015–2020) |
| Capas GIS (formaciones, estados, áreas protegidas, cuencas) | `data-fuentes/gis/` | Geoportal de Provita |
| Municipios | `data-fuentes/gis/municipios/` | IGVSB (2016) |
| Modelo de elevación (solo para el relieve) | `data-fuentes/gis/dem/` | SRTM de 1″ (Geoportal de Provita) |

**Reemplaza el archivo con el mismo nombre; no cambies el archivo viejo por dentro.** Guarda en algún sitio la fecha de la descarga: se cita en la web.

## Paso 2 · Elegir qué regenerar

Cada caso ejecuta solo lo necesario. Si dudas, ejecuta `base`: rehace casi todo y nunca deja datos desfasados.

| Qué cambió | Comando |
|---|---|
| Descarga nueva de GBIF, PteridoPortal, WCVP o UICN; el Excel base; o cualquier archivo de curación de nombres, estados, altitudes, familias o Libro Rojo (`correcciones_catalogo.csv`, `equivalencias_manuales.csv`, `equivalencias_lista_roja_2020.csv`, `libro_rojo_2020_lista_roja.csv`…) | `python actualizar_portal.py base` |
| La capa de formaciones vegetales (shapefile) o `formaciones_libro_rojo.csv` | `python actualizar_portal.py gis` |
| Una obra regional nueva, su lista de especies (`data-fuentes/regionales/csv/`), su ficha en `catalogo_obras.csv` o su polígono | `python actualizar_portal.py regionales` |
| Solo citas de obras, `altitud_formaciones.csv` o `obras_complemento.csv` | `python scripts/build_explorador_data.py --pasos obras` |
| Solo los polígonos de `docs/data/zonas_regionales.geojson` | `python scripts/build_explorador_data.py --pasos areas,celdas` (rehace también `zonas_web.json`, la copia que descarga la web) |
| La capa de municipios o `municipios_nombres.csv` | `python scripts/municipios.py`, `python scripts/municipios_especies.py` y `python scripts/build_explorador_data.py --pasos areas,celdas` |
| Solo los nombres en español de WCVP (`tdwg_es.csv`) | `python scripts/build_explorador_data.py --pasos wcvp` |
| El modelo de elevación (relieve del mapa) | `python scripts/build_relieve.py` |
| Descripciones morfológicas de GBIF (opcional, tarda) | `python scripts/descargar_descripciones_gbif.py` (prueba antes con `--limite 50`) |
| Lista roja de árboles endémicos (Provita & BGCI 2022) | `python scripts/descargar_arboles_endemicos.py` y después `python scripts/build_explorador_data.py` |

`base` tarda varios minutos. Cada script escribe en pantalla lo que hace y un resumen con conteos (especies, sinónimos, endémicas, amenazadas…). **Si un script se detiene con un error, el proceso para ahí y no se publica nada roto**: lee el mensaje, que dice qué archivo y qué fila fallaron.

### Avisos que hay que atender

- **Páginas para buscadores que no coinciden con los datos:** ejecuta `node scripts/paginas_buscadores.mjs`. Los flujos lo hacen solos si Node está instalado.
- **C16, bloques de las fichas que no coinciden:** ejecuta `python scripts/fichas_bloques.py`. Los flujos lo hacen solos; hace falta si ejecutaste un script suelto.
- **`baseId` desfasados:** ejecuta `python actualizar_portal.py regionales`.
- **Término de WCVP sin traducir:** añade la traducción en `data-curacion/tdwg_es.csv` o en `scripts/traducir_wcvp.py` y repite.
- **`_validar_fila_excel` detiene el pipeline:** el Excel tiene un valor imposible (altitud con texto, fuera de 0–5.000 m, mínimo mayor que máximo, endémica distinta de 0/1). Corrígelo en `data-curacion/correcciones_catalogo.csv` con la página del Catálogo (guía 3).

## Paso 3 · Comprobar los conteos (obligatorio)

```powershell
node scripts/verificar_analisis_areas.mjs
```

Recalcula los conteos del analizador de áreas con el mismo código que usa la web y comprueba que todos los archivos derivados corresponden al mismo `flora.json` (sello `flora_hash`). Debe terminar con:

```
Todas las comprobaciones correctas
```

Si falla por el sello `flora_hash`, algún archivo derivado quedó de una versión anterior: ejecuta `python actualizar_portal.py base` completo y repite.

## Paso 4 · Mirarlo y guardarlo

1. Abre la web en local (guía 1) y revisa una especie y un área que conozcas.
2. Revisa qué archivos cambiaron y guarda el cambio (guía 5). En el mensaje, di qué fuente se actualizó y con qué fecha.
3. Al fusionar en `main`, la web publicada se actualiza sola (guía 4).
