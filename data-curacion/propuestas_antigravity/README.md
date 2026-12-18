# Propuestas de Antigravity

Carpeta de entrega para el trabajo de preparación de datos que hace **Antigravity** como asistente.
**Claude Code** revisa cada entrega, toma las decisiones, la integra en el portal, corre el pipeline y hace el commit.
El traspaso es solo por archivos: Antigravity escribe aquí y el autor avisa a Claude Code cuando una tarea termina.

Cada tarea va en su propia subcarpeta: `data-curacion/propuestas_antigravity/<nombre_de_tarea>/`.

## Antes de empezar

Lee `CLAUDE.md` en la raíz del repositorio. Tiene las reglas de rigor del proyecto:

- cero invenciones;
- cada dato con su fuente y su página;
- POWO/WCVP manda en la taxonomía;
- cada fuente de evidencia se guarda por separado.

## Reglas fijas

1. **Escribe solo dentro de tu subcarpeta de tarea.** No modifiques ningún otro archivo del repositorio: ni `scripts/`, ni `data-curacion/*.csv`, ni `docs/`, ni `CLAUDE.md`.
2. **Sin git ni pipeline.** No hagas `git commit` ni `git push`, ni cambies de rama. No ejecutes `actualizar_portal.py`, `build_explorador_data.py` ni `lista_desde_transcripcion.py`. Puedes leer cualquier archivo y ejecutar scripts tuyos que solo lean, siempre que guarden su salida en tu subcarpeta.
3. **No toques `data-fuentes/`.** Ahí están los datos de terceros y los PDF del autor: solo se leen.
4. **Página en cada fila.** Cada fila transcrita lleva la página. En `pagina_pdf` va la del PDF; si la página impresa es distinta, anota la relación una vez en la ficha de la obra (p. ej. «impresa = PDF − 46»).
5. **Nombres tal como se imprimen**, con el autor si la obra lo trae. No corrijas grafías ni unas sinónimos: si sospechas una errata o un sinónimo, déjalo dicho en la columna `nota`.
6. **Copia todas las filas de la lista de la obra**, también las «sp.», «cf.» y «aff.» (el script de integración las filtra). Marca en `nota` las que la obra da como cultivadas, con el texto exacto «cultivada según la obra».
7. **No tomes:**
   - las especies que la obra solo espera encontrar («expected», «probablemente», «posiblemente»);
   - las que cita de otros estudios o de otras regiones;
   - las que aparecen solo en los usos o en la discusión general.
8. **Si algo no se lee o no está claro, no lo rellenes.** Déjalo vacío y explícalo en el informe.
9. **No descargues nada** sin que el autor lo pida, y nunca reproduzcas en el informe párrafos largos de una obra: basta la cita breve y la página.

## Formato de una transcripción

Una obra = un archivo `<id_obra>.csv` (UTF-8). El `id_obra` va en minúsculas, sin tildes, con el formato `tema_lugar_autor_año` (p. ej. `terepaima_lara_diaz_2009`).

Columnas (las mismas de `data-curacion/transcripciones/`; mira dos o tres de ejemplo):

```
pagina_pdf,taxon_impreso,estados,lugar,alt_min,alt_max,familia,nota
```

- `estados`: siglas de estado (AM, BO, DA, ZU, …) **solo si la obra da el estado por especie**. Si todas las especies son del área de la obra, déjalo vacío.
- `lugar`: identificador corto del sitio dentro de la obra (p. ej. `el_laurel`), solo si la obra separa sitios. Describe cada lugar en la ficha de la obra.
- `alt_min` y `alt_max`: altitud de la especie **en la fila de la obra**, nunca el rango del área de estudio.
- `familia`: la familia impresa en la obra para esa fila.

Junto al CSV va `<id_obra>_ficha.md` con:

- **Cita completa** en el estilo de *Acta Botanica Venezuelica* (ver `scripts/citas.py`), con la fuente de cada dato: cabecera del PDF, Crossref, SciELO…
- **Estados** de la obra.
- **Altitud del área de estudio**, con la frase textual y la página. Si la obra no la da, escribe «la obra no da altitud».
- **Coordenadas impresas**, con su página. Si no las hay, escribe «no imprime coordenadas».
- **Lugares** de la columna `lugar`, si existen, con su descripción y página.
- **Total de especies declarado** por la obra, con su página.

## Informe de cada tarea

Cada tarea termina con `INFORME.md` en su subcarpeta:

- qué se hizo y con qué archivos;
- los totales: filas leídas frente al total que declara la obra, con la diferencia explicada;
- las dudas abiertas, una por línea, con la página;
- lo que no se pudo leer.

## Tareas

### 1. `inventario_bibliografia`

Recorre los PDF de estas carpetas:

- `data-fuentes/biblioteca_referencia/` (todas sus subcarpetas, salvo `flora_venezuelan_guayana/`);
- `data-fuentes/regionales/pdfs/`;
- `data-fuentes/regionales/pdfs_flora_venezuela/`.

Compáralos con lo que ya está integrado:

- `data-fuentes/regionales/catalogo_obras.csv` (columna de PDF y títulos);
- `data-curacion/protologos_ubicacion.csv` (columna de cita);
- las líneas «No se usan» de `CLAUDE.md`.

Produce `inventario.csv` con estas columnas:

```
archivo,cita_breve,tipo,integrada,motivo,estados,lista_con_pagina,altitud,coordenadas,especies_declaradas,prioridad,nota
```

- `tipo`: inventario_por_lugar / revision_material_examinado / protologo / sin_lista / otro.
- `integrada`: si / no / descartada. Para «descartada», `motivo` copia la razón que da `CLAUDE.md`.
- `prioridad`: alta (plantas por lugar en estados con pocas obras, o lista completa con página), media, baja.

En esta tarea no transcribas nada.

### 2. `lote_01` (revisado por Claude Code el 2026-12-18)

Resultado de la tarea 1, comprobado: de los 290 PDF solo quedan 13 sin usar, y de ellos valen los que siguen. Una corrección al inventario: en el portal la sigla «VA» (Vargas, hoy La Guaira) se une a «DF» (`scripts/build_web_data.py`, línea 170). Escribe siempre DF en lugar de VA, y anota en `nota` «impreso VA» o «impreso Vargas».

Cada obra va en su propia subcarpeta: `lote_01/<id>/`.

**a) `la_trilla_leython_2002`.** Leython & Ruiz Zapata (2002), *Ernstia* 12(3-4): 91-112. Archivo: `data-fuentes/regionales/pdfs/OA_2018_INVENTARIO FLORÍSTICO DE UN BOSQUE ESTACIONAL EN EL SECTOR LA TRILLA, PARQU.pdf`.
- Es otra obra, distinta de `la_trilla_pittier_leython_2006`, que ya está integrada.
- Transcribe la Tabla I completa (pp. 98-101 impresas): transcripción normal (CSV + ficha).
- Es un escaneo sin capa de texto: lee las páginas en la imagen. En `nota` marca cada nombre que leas con duda.
- En la ficha, compara su lista con la de 2006: cuántas especies comparten y cuántas solo están en 2002. La lista de 2006 está en `data-curacion/transcripciones/` o en `data-fuentes/regionales/csv/`.

**b) Revisiones y protólogos.** Estos no se transcriben con el formato de obra, sino con las columnas de `data-curacion/protologos_ubicacion.csv`:

```
nombre_aceptado,powo_id,estados,localidad,alt_min,alt_max,evidencia,ejemplares,cita,pagina,url,leido_en,nota,fuera_de_venezuela,cultivada
```

- Una fila por especie y estado del material examinado.
- `localidad`: las localidades impresas de ese estado, separadas por «; ».
- `alt_min` / `alt_max`: los extremos de las altitudes de esos ejemplares.
- `evidencia`: «tipo», «tipo + material» o «material examinado».
- `ejemplares`: colector, número y herbario, como se imprimen.
- `pagina`: la página impresa.
- `leido_en`: «PDF aportado por el autor (<nombre del archivo>)».
- `nombre_aceptado` y `powo_id`: déjalos **vacíos**; los pone Claude Code con la WCVP. En `nota` escribe el nombre tal como lo imprime la obra.
- Un municipio o distrito con nombre de estado («Distr. Miranda» en Mérida) no es ese estado.
- No tomes los ejemplares de otros países ni lo que la obra solo presume.

Archivo de entrega: `lote_01/revisiones/filas_protologos.csv`, con todas las obras juntas, y un `INFORME.md` con lo que sigue:

1. `revision_loasaceae_noguera_2012`: Noguera-Savelli (2012), *Caldasia* 34(1): 43-67, `data-fuentes/regionales/pdfs_flora_venezuela/OA_2012_REVISIÓN TAXONÓMICA DE LOASACEAE EN VENEZUELA.pdf`. Las 9 especies, con todo su material examinado. Ya está integrada la obra de 2006 (Tabla III); esta se añade aparte.
2. `oyedaea_lapp_2003`: Lapp, Badillo & Ruiz-Zapata (2003), *Ernstia* 13(3-4): 117-156, `Ernstia_13_3_4_2003_Oyedaea_niquitaensis.pdf`. Las especies de *Oyedaea* que la obra trata **salvo** *O. niquitaensis*, que ya está integrada (no la repitas).
3. `halenia_allen_1944`: Allen (1944), *Caldasia* 2(9): 363-366. Solo *Halenia venezuelensis* (tipo y paratipos venezolanos).
4. `epidendrum_foldatsii`: el protólogo de *Epidendrum foldatsii* en `Icon_Orchid_2_1993_Epidendrum_garcia_esquivelii.pdf` (PDF p. 4). Comprueba en la propia lámina la cita exacta (autor, año, número de lámina).
5. `bursera_castro_2013`: Castro-Laportte (2013), *Ernstia* 23(1): 67-82. Toma *Bursera inversa* solo si la obra cita **ejemplares** de Mérida o de Zulia. Si solo menciona el estado en la distribución general, no hagas fila y explícalo en el informe.

**No hagas:** Pittier (1926) ni los PDF «sin_lista» del inventario.

### 3. `bibliografia_nueva` (búsqueda, sin descargas)

La biblioteca local ya está casi agotada: para ganar granularidad hacen falta obras nuevas. Busca en la web publicaciones con **lista de plantas vasculares por lugar dentro de Venezuela** que no estén ya en el inventario de la tarea 1 ni en `catalogo_obras.csv`.

Qué buscar:
- inventarios florísticos, listas de un parque, cerro, cuenca, finca o isla;
- revisiones de géneros con material examinado por estado.

Dónde buscar: *Acta Botanica Venezuelica*, *Ernstia*, *Pittieria*, *Saber*, *Memoria de la Fundación La Salle*, *Acta Biológica Venezuelica*, *BioLlania*, *Rodriguésia*, *Caldasia*, *Phytotaxa*, *Harvard Papers in Botany*, SciELO y Redalyc.

Prioridad a estados con pocas obras: Delta Amacuro, Nueva Esparta y Dependencias Federales, Distrito Capital y La Guaira, Falcón, Barinas, Carabobo, Cojedes, Guárico, Táchira, Yaracuy, Trujillo, Apure y Portuguesa.

**No descargues nada** y no rellenes formularios: solo lista. Para revistas que sirven las páginas con Cloudflare o piden acceso, deja el enlace y sigue.

Entrega `bibliografia_nueva/candidatas.csv` con estas columnas:

```
cita,doi_o_url,acceso,estados,lugar,tipo,especies_declaradas,tiene_lista_por_lugar,prioridad,nota
```

- `acceso`: abierto, pdf_directo o restringido.
- Mínimo 20 candidatas, ordenadas por prioridad.

El autor decide cuáles se descargan.

### 4. `lote_02`: candidatas abiertas (autorizado por el autor el 2026-12-18)

El autor autoriza descargar **solo** las candidatas de acceso abierto de `bibliografia_nueva/candidatas.csv` que se listan abajo (numeradas por su orden en el archivo). Las restringidas no se piden.

**Descarga:**
- Guarda cada PDF en `data-fuentes/biblioteca_referencia/literatura_cientifica_ve/`, carpeta que git no sigue. Es la única excepción a la regla 3 y solo para añadir archivos nuevos: nunca sobrescribas ni borres uno existente.
- Nombre del archivo: `Autor_Año_titulo_corto.pdf`.
- Solo desde la revista, el repositorio de la institución, SciELO, Redalyc, Zenodo o Internet Archive.
- Si una página pide iniciar sesión, rellenar un formulario o pasar una comprobación anti-robots (Cloudflare, CAPTCHA), **no lo intentes**: anótala como «no accesible» y sigue con la siguiente.
- No descargues desde ResearchGate ni desde sitios que no sean la fuente original.
- En el informe, por cada obra: archivo, URL de origen, tamaño y número de páginas.

**Obras (12):**

Inventarios por lugar (formato de transcripción de obra, cada una en `lote_02/<id>/`):
1. Cumaná & Cabeza (2021), isla La Tortuga, *Saber* 33: 261-279 (n.º 1).
2. Castillo, Gómez & Moreno (1992), Litoral Central de Vargas (n.º 3).
3. Johnston (1909), *Flora of the islands of Margarita and Coche* (n.º 5). Es un libro largo: transcribe solo las especies con localidad en Margarita o en Coche, con la localidad en `lugar` y la página. Usa NE en `estados`.
4. Steyermark (1975), Sierra de San Luis, *Acta Bot. Venez.* 10(1-4): 131-218 (n.º 7).
5. Vegas-Vilarrúbia et al. (2007), humedales del bajo delta del Orinoco (n.º 15).
6. Lozada et al. (2006), patios de rolas abandonados, Barinas (n.º 19).
7. Rial (2006), plantas acuáticas de un humedal de los Llanos (n.º 22).
8. Monsalve et al. (2007), PN Chorro El Indio, Táchira (n.º 29).

Revisiones con material examinado (formato de `protologos_ubicacion.csv`, como en la tarea 2, todas juntas en `lote_02/revisiones/filas_protologos.csv`):

9. Ferrer-Pereira et al. (2010), *Merremia* (n.º 23).
10. Rondón (2009), *Melochia* (n.º 24).
11. Cardiel (1999), *Acalypha* (n.º 26).
12. Giraldo-Cañas & Peterson (2009), *Sporobolus* (n.º 28): solo el material de Venezuela.

**No hagas** el n.º 32 (Fürderer et al. 2019): es una guía de fotos sin lista por lugar.

Si una obra resulta no tener lista de especies por lugar ni material examinado con estado, no la transcribas: explícalo en el informe.

**Entrega:** un `INFORME.md` general en `lote_02/` con las descargas, los totales de cada obra frente a lo que declara y las dudas. Las mismas reglas de siempre: no se hacen commits, no se ejecuta el pipeline y no se toca nada fuera de `propuestas_antigravity/` (salvo los PDF nuevos de arriba).
