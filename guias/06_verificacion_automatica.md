# 6 · Verificación automática en GitHub

**Qué es:** cada vez que subes cambios a GitHub (o abres un pull request), GitHub ejecuta solo una serie de comprobaciones sobre los datos. Está definida en [`.github/workflows/verificar.yml`](../.github/workflows/verificar.yml).

**Dónde se ve:** en el repositorio, pestaña **Actions**, o junto a cada commit y pull request: marca verde = todo bien; cruz roja = algo falla. GitHub te avisa por correo cuando falla.

## Qué comprueba

GitHub no tiene los datos de terceros (GBIF, WCVP, UICN, PDF, capas GIS), así que **no regenera el portal**: comprueba que lo que está en el repositorio es coherente.

| Paso | Qué mira | Si falla, significa que… |
|---|---|---|
| Lo regenerado coincide con lo publicado | Rehace `formaciones_alt.json` (de `altitud_formaciones.csv`) y `catalogo_nombres.json` (de `catalogo_2008_autores.csv`) y los compara con los del repositorio. | Cambiaste uno de esos CSV y no regeneraste. |
| Curación manual (`scripts/verificar_curacion.py`) | C1: cada fila de cada CSV de `data-curacion/` tiene tantas columnas como la cabecera (una coma sin comillas en una nota parte la fila). C2: reglas de `altitud_obras.csv` (fuente válida, cita y página). C3: siglas y altitudes de `protologos_ubicacion.csv`, y que `protologos.json` y la evidencia «pro» / «pro?» de `evidencia.json` sean las del CSV. C4: estilo de cita botánico (`scripts/citas.py`) en las referencias de la web (`config.js → REFS`), en `citas_obras.csv` (y que `obras.json` las lleve) y en `citas_protologos.csv`, y que cada cita de `protologos_ubicacion.csv` esté en esa tabla. | El mensaje dice el archivo y la línea, o que falta regenerar. |
| Analizador de áreas (`scripts/verificar_analisis_areas.mjs`) | Los conteos R1–R12 del analizador y el sello `flora_hash` de cada archivo derivado. | Un archivo de datos quedó desfasado respecto a `flora.json`, o un cambio en el código de la web alteró un conteo. |

## Qué hacer si sale en rojo

1. Abre el fallo en **Actions** → el paso en rojo → lee las líneas que empiezan por `FALLA` o `::error::`.
2. Reprodúcelo en tu ordenador con el mismo comando (en PowerShell, desde la carpeta del proyecto):

   ```powershell
   python scripts/verificar_curacion.py
   ```

   ```powershell
   node scripts/verificar_analisis_areas.mjs
   ```

3. Si dice que falta regenerar, ejecuta el comando que indica el mensaje (o la guía 2), revisa el cambio y haz commit.
4. Si es una fila mal formada, corrígela en el CSV (pon entre comillas el texto que lleva comas) y haz commit.

La web publicada **no se detiene** por un fallo aquí (Cloudflare publica igualmente), así que conviene arreglarlo antes de seguir.

## Lo que no puede comprobar

Todo lo que necesita las fuentes de terceros: el Excel base, GBIF, la WCVP, las capas GIS y los PDF. Tras regenerar esas partes, el verificador de la guía 2 se sigue ejecutando en tu ordenador.
