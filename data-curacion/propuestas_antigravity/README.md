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


### 5. `auditoria_2026-12-18`: auditoría profunda antes de publicar (pedida por el autor el 2026-12-18)

Objetivo del autor: **eliminar el máximo posible de errores** y llevar la calidad del portal a otro nivel, incluida la verificación de los ejemplares de herbario en los portales de los propios museos para corregir los datos de GBIF y mejorar las localidades.

**Lee primero** `CLAUDE.md` entero (reglas y decisiones del autor: lo decidido no es un error, salvo que los datos no lo cumplan) y estas reglas. Las auditorías del 2026-12-03 y del 2026-12-12 ya se corrigieron: no repitas sus hallazgos salvo que hayan vuelto.

#### Reglas de esta tarea

- **No corrijas nada.** Cada hallazgo es una propuesta con su prueba; la decide Claude Code con el autor y la aplica en los ficheros de curación. No edites nada fuera de `auditoria_2026-12-18/`, no ejecutes el pipeline (`actualizar_portal.py`, `build_*.py`, `compilar_regionales.py`, `calidad_gbif.py`) y no hagas commits.
- **Sí puedes ejecutar:** `python scripts/verificar_curacion.py`, `python scripts/flora_hash.py --comprobar`, `node scripts/verificar_analisis_areas.mjs`, el servidor local (`cd docs && python -m http.server 8000`) y tus propios scripts de solo lectura (guárdalos en tu carpeta, para poder repetir cada comprobación).
- **Consultas en línea autorizadas por el autor (2026-12-18), solo lectura y sin descargar ficheros:**
  - API pública de GBIF (`https://api.gbif.org/v1/occurrence/<gbifID>`, búsqueda de ocurrencias): como mucho 1 consulta por segundo.
  - Portales públicos de los herbarios, para ver la ficha y la imagen de la etiqueta de un ejemplar: Tropicos (MO), Smithsonian (US), C. V. Starr Virtual Herbarium (NY), Field Museum (F), Kew (K), MNHN (P), JACQ (W y otros), Naturalis (L, U, WAG), JSTOR Global Plants solo en sus páginas abiertas, y los portales de herbarios venezolanos que sean públicos.
  - OpenStreetMap Nominatim, a mano y como mucho 1 consulta por segundo, para situar un topónimo.
  - Nada que pida cuenta, formulario o CAPTCHA, nada de recorrer un portal entero con un programa y ninguna descarga de imágenes: guarda el **enlace** a la ficha o a la imagen.
- **Cada propuesta lleva su prueba:** enlace a la ficha del museo o a la imagen de la etiqueta, lo que dice la etiqueta (transcrito, tal cual), página de la obra o comando que la reproduce. Lo que no tenga prueba no es una propuesta, es una duda: va al informe como duda.
- **Fuentes separadas:** un ejemplar de herbario, una cita del Catálogo y una obra regional son evidencias distintas. Nunca propongas fusionarlas ni que una sustituya a otra; se proponen correcciones de **un** registro con **su** prueba.
- **POWO manda** en nombres y estatus. Una determinación que crees errónea no se cambia: se propone como «posible error de identificación» con la prueba (determinador, imagen, revisión publicada).
- **Entregas por fases:** al acabar cada fase, deja su carpeta y su `INFORME.md` completos, aunque las siguientes no hayan empezado; así se puede ir integrando. Si no da tiempo a todo, mejor pocas fases bien hechas que todas a medias.

#### Fase A. `A_portal/`: el portal contra sus fuentes

1. **Fichas, dato a dato.** 100 especies de `docs/data/flora.json`, estratificadas: 20 endémicas, 15 amenazadas (Libro Rojo), 15 del nivel de respaldo 3, 10 del nivel 5 (`docs/explorador/data/respaldo.json`), 10 «Por confirmar», 10 cultivadas o introducidas, 10 con nombres comunes de obras (`nombres_comunes.json`) y 10 al azar. Para cada una, comprueba cada dato de la ficha (estatus y su nota, endemismo y su nota, categoría de amenaza, estados y su fuente, altitud y su fuente, obras, lugares, municipios, nombres comunes) contra el fichero de `data-curacion/`, la lista de la obra o la página del PDF citada.
2. **Obras integradas desde el 2026-12-16, fila a fila contra la imagen de la página:** 15 filas al azar de cada transcripción (FVG vols. 2, 3, 4 y 5; lotes 1 y 2 de Antigravity; Huber 2006; Huber & Rull 2019) y 40 filas de `data-curacion/pittier_1926_nombres.csv` (nombre común, sinónimos, página y si el binomio cruzado es el que imprime la obra). Si el error de una muestra se repite, estima su frecuencia con una segunda muestra.
3. **Conteos reproducibles.** Recalcula desde los JSON de `docs/` todos los números que afirman `CLAUDE.md` y la página «Fuentes y método» (especies, estatus, niveles de respaldo, especies por estado, obras, citas especie-lugar). Cada diferencia, con el comando y el resultado.
4. **Trazabilidad.** En el explorador, analiza cinco zonas (un estado entero, un área protegida, una cuenca, una franja de altitud y un municipio) y comprueba que lo potencial nunca cuenta como presencia, que «Sin desglose», dudosos (`?`) y cultivadas van aparte y que las barras cuadran con la lista y con la descarga CSV.
5. **Citas.** Todas las de `data-curacion/citas_obras.csv` y `citas_protologos.csv` contra el estilo de `scripts/citas.py` y contra la cabecera de su PDF (autores, año, revista, volumen, páginas, DOI); 30 DOI comprobados a mano.
6. **Qué se publica.** Todo `docs/` es público: busca rutas o nombres de PDF, texto copiado de las obras más allá de citas breves, correos, rutas locales (`C:\`), claves y ficheros grandes sin uso.
7. **La web.** Consola sin errores, enlaces, fichas que no cargan, textos en inglés sin marcar, móvil, modo oscuro y tiempos de carga del catálogo y del mapa.

Entrega: `A_portal/hallazgos.csv` con `id,area,gravedad,archivo_o_url,linea_o_pagina,que_dice_el_portal,que_dice_la_fuente,como_se_comprobo,propuesta` (`gravedad`: `alta` = dato falso publicado, conteo erróneo o algo que no debe publicarse; `media` = dato incompleto o mal citado; `baja` = estilo o texto).

#### Fase B. `B_herbarios_conflictos/`: ejemplares de GBIF dudosos, contra el museo

Usa los ficheros de auditoría que ya genera el portal (son de solo lectura para ti):

1. **Los 380 grupos «pendiente» de `data-curacion/conflictos_estado_gbif.csv`** (columna `decision_aplicada`; 938 registros; MO 138, US 47, FTG 30, NY 26, IVIC 13…). Cada grupo es una coordenada de una institución con un estado declarado que no es el de la coordenada. Para cada grupo, abre la ficha de 1 a 3 de sus `gbif_ids` en GBIF y en el portal del museo y mira la etiqueta: ¿la localidad está en el estado declarado o en el de la coordenada? ¿Es un error de tecleo, una coordenada del centro de un municipio, una localidad fronteriza? Propón `coordenada`, `estado_declarado` o `excluir`, con la prueba.
2. **Los 178 puntos de `data-curacion/altitud_fuera_de_nicho_gbif.csv`:** ¿la etiqueta confirma la localidad y la altitud (entonces `mantener`), o el ejemplar está mal situado o mal identificado?
3. **Una muestra de 60 grupos ya decididos automáticamente** (30 `estado_declarado`, 20 `coordenada`, 10 `excluir`), para medir cuántas veces acierta la regla automática. Si falla más de 1 de cada 10, dilo en el informe con los casos.

Entrega: `B_herbarios_conflictos/propuestas_conflictos.csv` con `lat,lon,institucion,estado_declarado` (la clave del grupo, tal cual), `gbif_ids_revisados,etiqueta_transcrita,url_museo,url_imagen,propuesta,confianza,motivo`; y `propuestas_nicho.csv` con `especie,lat,lon` (clave tal cual), `gbif_ids_revisados,etiqueta_transcrita,url_museo,propuesta,motivo`. `confianza`: `alta` (la etiqueta lo dice sin duda) o `media`.

#### Fase C. `C_herbarios_identificaciones/`: especies que solo sostiene el herbario

Las especies del **nivel de respaldo 3** (`respaldo.json`, unas 1.036) están en Venezuela solo por ejemplares que ninguna otra fuente corrobora; muchas pueden ser identificaciones antiguas o erróneas. Empieza por las «Por confirmar» y las que tienen 1 o 2 ejemplares. Para cada una, en GBIF y en el museo: quién la determinó y cuándo, si hay una redeterminación posterior (anotaciones en la imagen), si es un tipo, si el ejemplar es un duplicado de otro herbario con otra determinación, y si una revisión publicada del género la cita o la excluye de Venezuela.

Entrega: `C_herbarios_identificaciones/propuestas.csv` con `especie,powo_id,gbif_id,institucion,catalogo,determinador,fecha_det,redeterminaciones,url_museo,url_imagen,hallazgo,propuesta,prueba`. `hallazgo`: `confirmada` (determinada por un especialista del grupo o citada en una revisión), `redeterminada` (la imagen o el museo dan otro nombre: escríbelo), `duplicado_discrepante`, `sin_datos`. Si encuentras una revisión publicada que la cita con estado, apúntala con su cita y página: sería una fila nueva de `protologos_ubicacion.csv`.

#### Fase D. `D_localidades/`: mejorar las localidades

1. **Duplicados entre herbarios.** Un mismo colector y número suele estar en varios herbarios. Busca en GBIF los ejemplares de Venezuela con colector y número iguales (`recordedBy` + `recordNumber`) y localidad compatible donde uno tiene coordenada válida y otro no, o donde sus coordenadas o estados no coinciden. Propón la coordenada del duplicado (con ambos `gbifID`) o señala la discrepancia.
2. **Itinerarios imposibles.** Un colector no puede estar el mismo día en dos sitios a más de 150 km (salvo en avión, que debe decirlo la etiqueta). Busca, por colector y fecha, los ejemplares cuyas coordenadas se separan más de 150 km: casi siempre uno está mal situado. Propón cuál, con la prueba.
3. **Georreferenciación de ejemplares sin coordenada**, empezando por las especies con menos puntos en el mapa (endémicas, amenazadas y del nivel 3). Solo cuando la etiqueta dé una localidad que se pueda situar sin ambigüedad. Método del punto-radio (Chapman & Wieczorek 2020, *Georeferencing Best Practices*): coordenada del centro de la localidad, radio que cubre la incertidumbre (extensión del lugar, distancia y dirección «a 5 km al N de…», precisión del mapa). Fuentes del topónimo, por este orden: los lugares que ya usa el portal (`data-curacion/lugares_obras.csv`, `lugares_mapa.csv`), ejemplares de GBIF con coordenada fiable que nombran esa localidad, el mapa del libro y Nominatim. Nunca sitúes una localidad que pueda estar en dos sitios.

Entrega: `D_localidades/duplicados.csv` (`gbif_id_sin_coord,gbif_id_con_coord,colector,numero,lat,lon,incertidumbre_m,prueba`), `itinerarios.csv` (`colector,fecha,gbif_ids,distancia_km,cual_esta_mal,prueba`) y `georreferencias.csv` (`gbif_id,institucion,catalogo,especie,localidad_etiqueta,estado_etiqueta,lat,lon,incertidumbre_m,metodo,fuente_toponimo,url_fuente,nota`). Ojo: el portal hoy no usa coordenadas añadidas por el proyecto. Integrarlas sería una evidencia nueva, «georreferenciada por el proyecto», siempre aparte de las coordenadas del museo, y lo decide el autor con Claude Code. Por eso esta parte va al final.

#### Informe general

`auditoria_2026-12-18/INFORME.md`: qué se revisó en cada fase y con qué muestra, el resultado en números (p. ej. «de 380 grupos pendientes, 210 con propuesta de confianza alta»), la tasa de error encontrada en cada tipo de dato, lo que no se pudo revisar y por qué, y las dudas que necesitan al autor.

### 6. `invasoras_v2`: corregir el paquete de invasoras (revisado por Claude Code el 2026-12-19)

El paquete `invasoras/` **no se integra todavía**. Entrega la versión corregida en `invasoras_v2/`, sin tocar `invasoras/`. Errores encontrados, comprobados en la fuente:

1. **Cita con autores falsos.** `rojas_sandoval_2022` (DOI 10.3389/fenvs.2022.687723) es de **Salgado-Negret, Urbina-Cardona, Noguera-Urbano, Cruz-Rodríguez & Baptiste**. Además estudia la Orinoquia **colombiana**: no sirve de prueba para Venezuela. Respalda 12 filas. En el texto descargado no aparece *Acacia mangium*, y *Trifolium repens* solo sale en un título de la bibliografía.
2. **Obras no leídas usadas como prueba.** Ojasti (2001), el *Manual* de Herrera et al. (2016) y las obras cerradas se citan sin haberlas leído.
3. **Cita de Herrando-Moraira et al. (2020):** según Crossref son «P. Cachón-Ferrero», «P. A. González-Gutiérrez» y «A. Stinca», no «N.», «R.» y «D.». Lopes et al. (2023) lleva «et al.» en vez de sus autores.
4. ***Salsola kali*: no es cierto que haya 0 registros.** Hay 3 ejemplares de una colecta en Quíbor, Lara (A. Fernández, noviembre de 1997; IVIC 10263, MA, MO 100730391), determinados como var. *tenuifolia*, que en la WCVP es ***Salsola tragus***. *S. tragus* no está en el portal.
5. ***Acacia mangium*:** de los 5 ejemplares de la descarga local, 2 son de un «Sembradío de acacias» y 1 del Jardín Botánico del Orinoco: son cultivados. Koutika & Richardson solo mencionan a Venezuela como país donde se plantó en los años 80.
6. ***Kalanchoe daigremontiana*** no puede ser «invasora documentada»: la propia obra citada dice que esas poblaciones son *K.* × *houghtonii*.
7. **«VA» no existe en el portal:** se une a DF (tarea 2). Meier (2006) ya está integrada en `protologos_ubicacion.csv` (filas de *Persicaria*), así que sus estados y altitudes no son novedades.

Qué entregar: `invasoras_v2/invasoras.csv`, una fila por **especie y obra**, con `powo_id,especie,nombre_impreso,categoria,obra_id,pagina,frase_textual,lugar,estados,ecosistema_impreso,leida` y estas reglas:

- **Una obra solo cuenta si la has leído** y dice de la especie **en Venezuela** que es invasora, que se ha naturalizado o que se reproduce sola. `frase_textual`: menos de 25 palabras, literal, con su página. Sin frase no hay fila.
- `categoria` sale de la frase: `invasora` (la obra la llama invasora en Venezuela y la documenta fuera de cultivo), `riesgo` (evaluación de riesgo o potencial) o `naturalizada` (se reproduce sola, sin que la obra la llame invasora). Lo que solo dice GRIIS no lleva fila: ya está en el portal.
- `ecosistema_impreso`: el que da la obra para Venezuela. Si no lo da, vacío. Nada de ecosistemas deducidos.
- Nativa según POWO (*Pontederia crassipes*, *Polypogon elongatus*): se marca igual, con la frase de la obra; el estatus no cambia.
- `invasoras_v2/obras.csv`: `obra_id,cita,doi,fuente_de_la_cita,leida,url_abierta`, cita en el estilo de `scripts/citas.py` y **autores copiados de Crossref, DataCite o la cabecera del PDF, nunca de memoria**.
- `invasoras_v2/altas.csv` para especies que no están en `docs/data/flora.json` (*K.* × *houghtonii*, *Salsola tragus*, *Vachellia nilotica*, *Acacia mangium*…): cada ejemplar con su enlace, la etiqueta textual y `silvestre` / `cultivado` / `no lo dice`. Las observaciones ciudadanas, aparte.
- `invasoras_v2/pendientes.csv`: las especies que se quedan sin prueba y la obra que haría falta conseguir.

Descargas: solo si el autor las autoriza en su mensaje, y solo PDF de acceso abierto.

### 7. `duplicados_v2`: coordenadas de duplicados, limpias

El autor ha aprobado usarlas como **evidencia aparte**. De las 11.821 de `D_localidades/duplicados.csv`, 10.626 ya están en el mapa, porque el duplicado es de la misma especie (a ≤ 1 km en `docs/data/ocurrencias_gps.json`): no aportan nada. Quedan **1.195 registros, unos 872 puntos nuevos de 699 especies, 48 de ellas sin ningún punto hasta ahora**. Trabaja solo con esos.

Comprueba cada uno y acepta solo si se cumple todo:

1. **Es la misma colecta:** mismo colector completo, mismo número con su sufijo (`118449` ≠ `118449-A`) y misma fecha. Antes de 1900 los colectores reutilizaban números: acepta solo si además coincide la localidad.
2. **Las localidades escritas son compatibles.** Si el destino no tiene localidad, dilo en `nota`.
3. **La coordenada de la fuente es buena:** no es el centro de una ciudad, un estado o el país (p. ej. 10,4806 / −66,9036 para un Linden de 1842), no está en `coordenadas_erroneas_gbif.csv`, `coordenadas_relleno.csv` ni en un grupo pendiente de `conflictos_estado_gbif.csv`, y su incertidumbre es ≤ 20 km.
4. **Si los duplicados están determinados como especies distintas,** no heredes nada: va a `identificacion_discrepante.csv`, con el determinador y la fecha de cada uno.

Entrega `duplicados_v2/heredadas.csv`: `gbif_id_destino,institucion_destino,especie,powo_id,gbif_id_fuente,institucion_fuente,colector,numero,fecha,estado,lat,lon,incertidumbre_m,localidad_destino,localidad_fuente,primer_punto,nota`. Y `descartadas.csv`, con el motivo.

### 8. `tipos_nivel2`: protólogos que pueden subir especies de nivel

En la Fase C señalaste 17 ejemplares tipo de especies del nivel de respaldo 3. Para cada uno, busca la publicación original en abierto (BHL a través de Internet Archive, Plazi, la revista) y copia la localidad del tipo. Formato: las columnas de `data-curacion/protologos_ubicacion.csv`. Estado solo si la obra lo imprime; si es dudoso, con `?`. Comprueba antes que el nombre del tipo es el aceptado en la WCVP, o di de cuál es sinónimo.

### 9. `conflictos_2`: los grupos que siguen pendientes

Los 120 grupos con `decision_aplicada` = `pendiente` de `data-curacion/conflictos_estado_gbif.csv` (los números de la Fase B ya no valen: vuelve a leer el archivo). Mismo formato que la Fase B, más la propuesta nueva `estado:XX`, para una localidad que está en un tercer estado. Error que no debe repetirse: «cerca de los límites del Estado Bolívar» **no** es Bolívar. Copia el topónimo exacto que decide y la fuente que lo sitúa. Si no hay topónimo que decida, déjalo pendiente.

#### Regla para las tareas 6 a 9

Antes de entregar, elige 20 filas al azar, vuelve a abrir la fuente de cada una y anota el resultado en `INFORME.md` (fila, qué dice la fuente, si coincide). Si falla más de una, revisa la tabla entera. Orden: 6, 7, 8 y 9, cada una con su `INFORME.md`.

### 11. `llanos_cuadros`: estudios que faltan en los Llanos (pedida por el autor el 2026-12-20)

La capa «Esfuerzo de muestreo» tiene 84 cuadros de 50 × 50 km en los Llanos sin ningún estudio integrado de un lugar concreto. Eso no significa que no existan estudios: hay que buscarlos. Material de partida, ya en `llanos_cuadros/`:

- `cuadros.csv`: los 84 cuadros, con estados, municipios, límites en grados, colectas y nivel (0 = casi sin explorar).
- `lugares_sin_situar.csv`: lugares de dos obras ya integradas (bosques, Aymard & González 2007; morichales, Fernández 2007) que no tienen posición en el mapa.

Haz las tres partes en orden, sin esperar respuesta entre ellas, cada una en su subcarpeta de `llanos_cuadros/`.

**Parte A. Búsqueda (`A_busqueda/candidatas.csv`).** Por cada cuadro, busca por municipio, pueblos, ríos, hatos, parques y reservas, en español y en inglés. Temas: inventario florístico, composición florística o botánica, bosque, sabana, morichal, estero, banco-bajío-estero, malezas, pastizales, árboles, plantas acuáticas, palmas, helechos, plantas medicinales recolectadas en el sitio, fitosociología. Dónde: Saber UCV (*Acta Botanica Venezuelica*, *Ernstia*, *Acta Biologica Venezuelica*, tesis), Saber UDO, SciELO, Redalyc, Zenodo, Saber ULA, UNELLEZ (*BioLlania*), LUZ, *Zootecnia Tropical*, *Agronomía Tropical*, *Revista Forestal Venezolana*, *Mem. Fund. La Salle*, *Bol. Soc. Venez. Ci. Nat.*, *Caldasia*. Revisa también la bibliografía citada por las obras que encuentres.

```
cita,doi_o_url,acceso,estados,municipio,lugar,coordenadas_impresas,cuadros,tipo,especies_declaradas,publica_lista,leida,prioridad,nota
```

- `publica_lista`: `si` solo si has visto la tabla o el anexo, con su página en `nota`; `no`, o `sin_comprobar` si solo leíste el resumen.
- `acceso`: abierto / restringido / no_en_linea. Anota también las obras sin acceso: el autor puede conseguirlas.
- `cuadros`: ids de `cuadros.csv`, solo si el lugar cae en ellos por coordenadas o topónimo. Si la obra solo da el municipio o el estado, déjalo vacío y dilo.
- Comprueba antes que la obra no esté ya en `docs/explorador/data/obras.json` ni entre las «No se usan» de `CLAUDE.md`.
- Entrega además `cuadros_revisados.csv`: `cuadro,busquedas_hechas,candidatas,resultado`, con los 84 cuadros. «No encontré nada» es un resultado válido; «no hay estudios» no lo es.

Punto de partida, ya localizado por Claude Code:

- Miliani et al. (2008), *Zootecnia Trop.* 26(3): 211-214, San José de Guaribe, GU. Cuadro 1 con las especies leñosas de dos bosques: https://ve.scielo.org/pdf/zt/v26n3/art10.pdf
- Rengifo et al., *Zootecnia Trop.* 26(3): 207-210, San José de Guaribe, GU. Dos fincas, 26 especies en cada una; comprobar el año impreso (el registro dice 2013 y el archivo, 2008): https://saber.ucv.ve/jspui/handle/10872/3070
- Peña-Colmenarez & Gordon-Colón, *Acta Biol. Venez.* 39(2): 137-228, morichal del alto río Tigre, AN. 218 especies; comprobar si publica la lista y el año (2019 o 2021): https://saber.ucv.ve/ojs/index.php/revista_abv/article/view/21519
- Zoppi de Roa et al. (2012), *Acta Biol. Venez.* 29(1-2): 69-83, hato La Iguana, Mantecal, AP. 11 especies: https://saber.ucv.ve/ojs/index.php/revista_abv/article/view/1531
- Galán de Mera et al. (2006), *Acta Bot. Malacitana* 31: 97-129, sobre todo Hato El Frío, AP. Solo valen los inventarios propios de los autores en Venezuela: sus tablas mezclan inventarios de Castroviejo & López (1985) y de Cuba, Paraguay, Perú y las Antillas.
- No la transcribas: Díaz-P. (2009), tercer puente sobre el Orinoco, ya está integrada.

**Parte B. Transcripción (`B_transcripciones/<id_obra>/`).** Las candidatas abiertas con `publica_lista` = `si`, empezando por las de cuadros con nivel 0 y más especies. CSV y ficha con el formato de este README. Además:

- Solo especies vistas en el lugar por los autores. No las citadas de otros estudios ni las que la obra da para «los Llanos» en general.
- `sp.`, `cf.` y `aff.` se transcriben tal cual. Las cultivadas, con `cultivada según la obra` en `nota`.
- Si la obra separa sitios, una fila por especie y sitio, con `lugar`.
- Nombre común sin nombre científico: no hay fila.

**Parte C. Situar los lugares (`C_lugares/propuestas.csv`).** Para cada fila de `lugares_sin_situar.csv`: `id_obra,lugar,nombre,propuesta,lat,lon,fuente,prueba,confianza,nota`.

- `propuesta`: `punto`, `poligono` (nombre exacto en las capas de áreas protegidas, cuencas o municipios) o `no_se_puede`.
- La `prueba` es una coordenada impresa en una obra, con página, o al menos dos ejemplares de GBIF **de colectas distintas** cuya etiqueta nombre esa localidad (enlaces). Comprueba que caen en el estado que da la obra.
- Un lugar amplio («Entre los ríos Guárico y Orituco», «Bosques secos de los Llanos Orientales») no se reduce a un punto: `no_se_puede`, con el motivo.

**Descargas.** El autor autoriza descargar los PDF de acceso abierto que necesites, en `llanos_cuadros/pdfs_abiertos/` (no se sube a GitHub). Si un sitio pide contraseña, pago o CAPTCHA, o bloquea la descarga, no lo rodees: anótalo como restringido. No recorras un repositorio entero con un script.

**Antes de entregar:** abre de nuevo la fuente de 20 filas al azar de la parte B y de 10 citas de la parte A, y anota el resultado en `llanos_cuadros/INFORME.md` (fila, qué dice la fuente, si coincide). Si falla más de una, revisa la tabla entera.

### 12. `localidades_herbarios`: localidades desde la fuente de origen (pedida por el autor el 2026-12-20)

Objetivo (precisado por el autor el 2026-12-24), leyendo los registros de los herbarios: **(A)** encontrar plantas registradas en Venezuela que el portal no tiene; **(B)** dar ubicación a las que no la tienen; **(C)** dar ubicaciones nuevas a las demás. De paso, corregir las localidades erróneas. **Regla del autor: si la etiqueta solo permite llegar al estado, se dice «presencia en el estado» y no se pone punto.** Un punto es una referencia para el lector: nunca el centro de un estado, de un municipio ni del país.

**Por qué hace falta.** La descarga de GBIF del portal (`data-fuentes/gbif_venezuela.zip`, 312.247 ejemplares) se pidió solo con coordenadas. GBIF tiene además unos 310.500 ejemplares de plantas vasculares de Venezuela **sin** coordenadas (consulta del 2026-12-20), que el portal no usa. Muchos dan el estado y la localidad. Los que más tienen: Smithsonian (US) 61.820, Tropicos/Missouri (MO) 43.781, Nueva York (NY) 26.888, Kew (K) 26.245, Naturalis (L, U, WAG) 25.052, IVIC 24.147, otros herbarios en Tropicos (entre ellos VEN) 18.305, Berkeley (UC) 12.771, París (P) 6.674 y 4.065 en REFLORA, Harvard (GH, A) 5.782, Meise/Bruselas (BR) 4.151.

**Tamaño del trabajo:** 4.938 especies del portal no tienen ningún punto válido.

| Prioridad | Especies | Endémicas | Con ejemplares en GBIF sin coordenada | Ejemplares que leer |
|---|---:|---:|---:|---:|
| 1. Sin estado | 1.244 | 174 | 458 (75 endémicas) | 1.136 |
| 2. Con estado, sin punto | 3.694 | 987 | 2.396 (701 endémicas) | 10.586 |

Son 11.722 ejemplares: se pueden leer ficha por ficha. Las otras 2.084 especies no tienen ejemplares sin coordenada en GBIF, al menos con un nombre que el portal reconozca: hay que buscarlas en los herbarios.

#### Material de partida (en `localidades_herbarios/`)

- `especies_objetivo.csv`: las especies del portal sin ningún punto válido. `prioridad` 1 = no tienen ni estado; 2 = tienen estado, pero ningún punto. Dentro de cada una, primero las endémicas. `ejemplares_gbif_sin_coordenada` y `gbif_species_keys` dicen qué hay en GBIF; un 0 significa que hay que buscar directamente en los herbarios. Las claves son numéricas, las de la API; las de `gbif_venezuela.zip` son de otra taxonomía (p. ej. `3ZFLC`): entre ambos, cruza por `gbifID` o por nombre, nunca por clave.
- `nombres_fuera_del_portal.csv`: 2.932 nombres (7.759 ejemplares) con ejemplares venezolanos sin coordenadas que no están en el portal. Son pistas, no especies nuevas: muchos son sinónimos, grafías (*Miconia theizans* = *M. theaezans*), errores de identificación o plantas excluidas a propósito.
- `data-fuentes/gbif_venezuela_completa.zip`: Darwin Core Archive con 631.059 ejemplares, con y sin coordenadas (DOI 10.15468/dl.q4n35m). `occurrence.txt` trae estado, municipio y localidad literal; `multimedia.txt`, los enlaces a las imágenes; `verbatim/identification.txt`, las redeterminaciones; se unen por `gbifID`. TSV sin comillas: léelo con `scripts/leer_gbif.py` (`lector`).

Antes de empezar lee `CLAUDE.md`, `scripts/calidad_gbif.py` y los informes de las tareas 5 (fases B y D), 7 y 9. No repitas lo ya resuelto en `conflictos_estado_gbif.csv`, `coordenadas_erroneas_gbif.csv` y `redeterminaciones_gbif.csv`.

#### Dónde mirar

1. **El registro completo de GBIF**, no solo `stateProvince`: también `verbatimLocality`, `county`, `municipality`, `habitat`, `occurrenceRemarks`. París suele poner el estado solo en `verbatimLocality`.
2. **La ficha del museo y la imagen de la etiqueta** (enlaces en `occurrenceID`, `references` y `media`): París (science.mnhn.fr), Meise (botanicalcollections.be), Smithsonian (collections.nmnh.si.edu), Missouri (Tropicos), Nueva York (sweetgum.nybg.org), Kew, Naturalis (bioportal.naturalis.nl), Harvard, Ginebra, Berlín, Field Museum, Berkeley, Florida, Estocolmo, Madrid y JACQ (Viena y otros). Herbarios venezolanos (VEN, MER, MERF, MY, PORT, IVIC, TFAV, GUYN, CORO, IRBR, UOJ), si tienen portal público.
3. **Ejemplares que no están en GBIF.** Busca la especie por su nombre aceptado y sus sinónimos en los portales anteriores y en JSTOR Global Plants (solo páginas abiertas). Antes de darlo por ausente de GBIF, búscalo por código de barras y por colector y número.

#### Cuatro niveles de localización

| `nivel` | Cuándo | `lat`, `lon` |
|---|---|---|
| `punto` | La etiqueta da coordenadas, o una localidad que se sitúa sin ambigüedad con una incertidumbre de 10 km o menos | Sí, con `incertidumbre_m` |
| `municipio` | Solo se llega al municipio actual. «Distrito» y «departamento» no son municipios: ver `data-curacion/distritos_municipios.csv` | Vacío |
| `estado` | Solo se llega al estado | Vacío |
| `pais` | Solo «Venezuela», o una localidad que puede estar en dos estados | Vacío |

- **Estado**: el impreso en la etiqueta, o el de un topónimo inequívoco, con la fuente que lo sitúa. Estados antiguos: «Distrito Federal» = DF; «Territorio Federal Amazonas» = AM; el «Estado Bolívar», «Los Andes» o «Zamora» del siglo XIX no tienen los límites actuales. «Caracas», «Maracaibo», «La Guaira» o «Angostura» en etiquetas antiguas pueden ser el puerto de envío, no el lugar de colecta: si la etiqueta antigua no dice nada más, `nivel` = `pais`, sin estado, con nota (revisión del piloto, 2026-12-24).
- **Punto-radio** (Chapman & Wieczorek 2020, *Georeferencing Best Practices*): centro de la localidad y radio que cubra su extensión, la distancia y la dirección. Topónimo, por este orden: `lugares_obras.csv` y `lugares_mapa.csv`; ejemplares de GBIF con coordenada fiable que nombren esa localidad; Nominatim. Comprueba que el punto cae en el estado de la etiqueta y que el terreno concuerda con su altitud; una diferencia de más de 200 m con el SRTM se anota y baja la confianza a `media`. Una etiqueta «A-B» sin la palabra «entre» no se sitúa en el punto medio: queda en el estado.
- **Coordenada que ya trae el museo**: comprueba que no sea el centro del país, del estado o del municipio, ni una coordenada repetida en localidades distintas. Si lo es, el ejemplar baja a `municipio` o `estado`.
- **Un duplicado** (mismo colector, número y fecha) puede prestar su localidad solo si está determinado como la misma especie según la WCVP.
- **Cultivadas**: `si` en `cultivada`. No son presencia silvestre.
- **Homónimos de otros países**: «Amazonas» también es de Brasil, Colombia y Perú; «Bolívar», «Sucre» y «Miranda», de Colombia. Confirma el país en la etiqueta.

#### Control de centroides (obligatorio en toda coordenada, también en las del museo)

Una coordenada **no es un punto** si cumple una sola de estas condiciones; la fila baja a `municipio`, `estado` o `pais`, con `lat` y `lon` vacías y la coordenada descartada en `nota`:

1. La localidad de la etiqueta está vacía o solo nombra el país, un estado, un municipio, un distrito o una región amplia («Gran Sabana», «Llanos», «Andes», «Alto Orinoco»), aunque la coordenada tenga muchos decimales.
2. Es la misma coordenada de localidades claramente distintas.
3. Su incertidumbre declarada o estimada supera los 10 km.
4. Está redondeada al grado o al medio grado **y la etiqueta no nombra un lugar concreto**. Si lo nombra («17 km E of El Paují by road»), no es un centroide: sitúa el lugar con la etiqueta (`origen_coordenada` = `georreferenciada`) y anota en `nota` la coordenada redondeada; si no se puede situar a 10 km o menos, sin punto (decisión del autor, 2026-12-20).
5. Cae fuera del estado de la etiqueta, en el mar o a una altitud incompatible con la etiqueta.

Si está a menos de 2 km del centro geométrico del país, de un estado (`docs/explorador/data/estados.geojson`) o de un municipio (`municipios.geojson`), es **sospechosa**: solo se acepta si la etiqueta nombra un lugar concreto que está ahí, con su prueba. En la duda, sin punto.

#### Datos que no entran

- Ejemplares sin determinar a especie, «cf.», «aff.» o «sp.».
- Filas sin enlace al ejemplar o sin etiqueta transcrita.
- Duplicados del mismo colector y número: una sola fila, con los demás `gbif_id` en `nota`.
- Localidades supuestas por la distribución de la especie o por el itinerario del colector.
- Puntos que repiten, a menos de 1 km, otro que la especie ya tiene.

#### Fases

**Fase 0. Piloto (`0_piloto/`): 30 especies** de prioridad 1: 10 con ejemplares en París o Meise, 10 en el Smithsonian y 10 en otros herbarios; **y 20 puntos actuales del portal** sospechosos de ser centroides, comparados con su etiqueta (van a `correcciones.csv`; los que resulten buenos, al informe). Los tres archivos de abajo, con su `INFORME.md`. **Para aquí y avisa al autor:** Claude Code revisa el piloto antes de seguir, para no repetir un error en miles de filas.

**Piloto revisado por Claude Code el 2026-12-24: aprobado con correcciones** (en el prompt del autor). El orden de las fases cambia así; cada una se entrega por lotes y se para al final del primero.

**Fase 1. Plantas que el portal no tiene** (`1_candidatas/`):

1. Depurar `nombres_fuera_del_portal.csv` con un programa: nombre aceptado en la WCVP (nunca unir nombres solo parecidos; la grafía dudosa va a las dudas); fuera los que ya están en el portal con otro nombre. Mira si el *Nuevo Catálogo* los excluye (`catalogo_2008_nombres_cuestionados.csv`) y si ya se descartaron (`especies_nuevas_bibliografia.csv`).
2. Buscar **en los portales de los museos** por país = Venezuela, no solo por especie, los ejemplares que no están en GBIF.
3. De cada candidata que quede, leer la etiqueta: que sea de Venezuela, silvestre o cultivada, quién la determinó y cuándo. Es una candidata, no una especie nueva: la decide el autor.

**Lote 1 de la fase 1, revisado por Claude Code el 2026-12-24.** Datos, puntos y formato correctos, pero no está listo para decidir:

- **28 de las 100 candidatas ya las excluye el portal a propósito** (`data-curacion/gbif_excluidas_filtro_biogeo.csv`): Kew solo las da nativas lejos de Venezuela (p. ej. *Satyria warszewiczii*, *Piper arieianum*). Van aparte, en `excluidas_a_revisar.csv`, y solo cuentan si una publicación o un especialista del grupo las confirma en Venezuela. Aplica ese filtro antes de elegir candidatas.
- `publicacion_que_la_cita` está vacía en las 100. Busca cada nombre, sus sinónimos y sus variedades en `data-fuentes/regionales/compilado/` (sin unir), `protologos_ubicacion.csv` e `infraespecificos_obras_regionales.csv`. Ya aparecen allí, por ejemplo, *Frangula polymorpha* (Meier 2004; Cuello & Cleef 2009; Cardozo 2012), *Aa leucantha*, *Euphorbia ophthalmica*, *Crepinella eximia* y *Vismia latifolia*. Un hallazgo así vale más que otro ejemplar.
- 246 de 286 filas no se leyeron fuera de GBIF y ninguna en la foto. En las candidatas que queden, lee al menos la foto o la ficha de un ejemplar de cada una. Las filas de nivel `pais` no sostienen una candidata.

**Fase 1b. Ejemplares escondidos bajo otro nombre** (`1b_nombre_antiguo/`; pedida por el autor el 2026-12-24). GBIF une a veces un nombre a una especie distinta de la que acepta la WCVP, y su ejemplar no llega a la ficha correcta. Caso modelo: *Bletia cobra* no tenía ningún ejemplar, pero su holotipo (Dunsterville 572, AMES, «El Hatillo (Oripoto)») estaba en GBIF como *Bletia wageneri* var. *cobra*, unido a *B. campanulata*. Ya está integrado.

1. Para cada especie de `especies_objetivo.csv`, reúne sus sinónimos y su basónimo de la WCVP (`data-wcvp/wcvp (3).zip`: `accepted_plant_name_id`, `basionym_plant_name_id`), **variedades y subespecies incluidas**.
2. Búscalos por nombre exacto y autor en `gbif_venezuela_completa.zip`: `scientificName`, el nombre literal de `verbatim/` y las identificaciones. No uses la columna `species` de GBIF para cruzar: es la que falla.
3. Quédate con los que GBIF asigna a otra especie. Primero las endémicas y los tipos (`typeStatus`). Un homónimo sin autor va a las dudas.
4. Entrega `ejemplares.csv` (mismo formato) y `nombre_antiguo.csv`: `powo_id,nombre_portal,nombre_en_ejemplar,especie_segun_gbif,ejemplares,tipos,estados_nuevos,nota`.
5. Lista aparte, `endemismo_a_revisar.csv`: endémicas cuyo único respaldo es la WCVP y cuyo basónimo el *Nuevo Catálogo* trata como sinónimo de una especie que no es endémica (como *B. cobra*; mira también *Duckeella linearilabia*). Columnas: `powo_id,nombre,basonimo,tratado_como,obra,pagina,fuera_de_venezuela_prueba,url,nota`. Solo pruebas: el endemismo lo decide POWO.

**Fase 1b, revisada por Claude Code el 2026-12-24.** Integrado: *Baccharis wurdackeana*, *Monnina duidae* y *Duckeella linearilabia* (AM, por el tipo). El resto espera estas correcciones:

- **Un nombre antiguo no vale si el ejemplar se redeterminó después como otra especie, ni si es el tipo de otra especie aceptada.** Manda la última determinación. Fuera: *Elleanthus virgatus* y *E. kermesinus* de BO (son *E. confusus*; Steyermark 92507 es su holotipo), *Maxillaria gracillima* (isotipo de *Cryptocentrum dunstervilleorum*), *Utricularia hirtella* de AR (tipo de *U. buntingiana*) y *Solanum asperrimum* de BO (isotipo de *S. nuricum*). Revisa así las 80 especies.
- **Compara también el autor.** *Ternstroemia meridionalis* Mutis ex L.f. es una especie aceptada; solo *T. meridionalis* Sw. es sinónimo de *T. peduncularis*: fuera sus 10 filas. *Jasminum humile* Gueldenst. es *Chrysojasminum fruticans*, y además es cultivado.
- **Lee la localidad entera, no solo `stateProvince`.** *Baccharis wurdackeana* decía «Territorio de Amazonas» y quedó en `pais`. *Piper funckii* no es de Bolívar: ese estado lo pone el relleno de Ginebra y la etiqueta dice «prov. de Caracas-Galisian» (¿Galipán?; mira la foto). *Blechnum ryanii* figura en Lara con «Trujillo: Páramo de los Nepes», y *Parinari brachystachya* (de Bruijn 1696) en Bolívar con «Territorio Delta Amacuro»: los contradictorios van a las dudas.
- *Cryptocarya moschata* no está citada en las obras: citan *Ocotea cymbarum* Kunth, un árbol del Orinoco. Comprueba autor y especie antes de darla por publicada.
- `comprobar.py` debe avisar de todo lo anterior: autor distinto, tipo de otro nombre, determinación posterior y estado que contradice la localidad.

**Fase 2. Plantas sin ubicación** (`2_sin_ubicacion/`): primero las de prioridad 1 (sin estado), luego las de prioridad 2 (con estado, sin punto), con las endémicas delante, en lotes de 100 especies. Hasta 10 ejemplares por especie, primero los tipos y los de estados distintos.

**Fase 3. Ubicaciones nuevas para las demás** (`3_ubicaciones_nuevas/`): ejemplares sin coordenadas y con localidad escrita en `gbif_venezuela_completa.zip`. Un programa los agrupa por localidad, para situar cada lugar una sola vez, y deja solo los que dan a la especie un estado que no tiene en `docs/explorador/data/evidencia.json`; después, los que dan un punto lejos (> 25 km) de los que ya tiene. Se leen las etiquetas de los estados nuevos, no todas.

**Fase 4. Errores de los puntos actuales** (`4_errores/`): en `docs/data/ocurrencias_gps.json` y `gbif_venezuela.zip`, las coordenadas con 5 o más localidades distintas en la misma institución, las que coinciden con el centro de un municipio o un estado (a menos de 1 km) y las especies con un solo punto. Compara cada una con la etiqueta.

**Kew, Nueva York, Río de Janeiro y Ginebra:** sus portales bloquean o fallan con los programas; no se rodean. Usa sus registros de `gbif_venezuela_completa.zip` (Nueva York, 27.677 ejemplares sin coordenadas y con localidad; Kew, 24.318) y los duplicados del mismo colector y número en otros herbarios. Si solo la foto decide, ponlo en `para_abrir_a_mano.csv` (`gbif_id,especie,enlace,que_hay_que_mirar`), que abrirá el autor: solo los casos que cambian un resultado.

#### Entrega (en cada fase)

`ejemplares.csv`, una fila por ejemplar leído:

```
gbif_id,institucion,codigo_barras,nombre_en_ejemplar,nombre_portal,powo_id,colector,numero,fecha,etiqueta_transcrita,leido_en,estado,municipio,nivel,lat,lon,incertidumbre_m,origen_coordenada,fuente_toponimo,altitud_m,cultivada,tipo,determinador,anio_det,url_museo,url_imagen,confianza,nota
```

- `gbif_id` vacío = el ejemplar no está en GBIF (di en `nota` cómo lo comprobaste).
- `etiqueta_transcrita`: la localidad tal cual, en su idioma. Lo ilegible, `[ilegible]`.
- `leido_en`: `imagen`, `ficha_museo` o `registro_gbif`. No escribas `imagen` si no la has abierto.
- `origen_coordenada`: `etiqueta`, `museo`, `duplicado` o `georreferenciada`. Nunca mezclados: el portal los guardará por separado.
- `confianza`: `alta` (la etiqueta lo dice sin duda), `media` (con el motivo en `nota`). Lo que no llegue a `media` va a las dudas del informe.

`correcciones.csv`, solo para ejemplares que el portal ya usa mal: `gbif_id,especie,powo_id,dato,valor_actual,valor_correcto,prueba,url_museo,confianza`. `dato` = `coordenada`, `estado`, `altitud`, `identificacion`, `cultivada` o `pais`. Propón la corrección; no borres nada. Un cambio de identificación necesita una anotación posterior en la lámina o una revisión publicada.

`especies_revisadas.csv`: `powo_id,nombre,herbarios_consultados,ejemplares_leidos,resultado,nota`, con **todas** las especies de la fase. `resultado` = `punto`, `municipio`, `estado`, `sin_localidad` o `sin_ejemplares`. «No encontré nada» es un resultado válido.

La fase 1 entrega además `candidatas.csv`: `nombre_gbif,nombre_aceptado_wcvp,powo_id,area_nativa_wcvp,ejemplares,estados,determinador,excluida_por_el_catalogo,publicacion_que_la_cita,url_museo,nota`.

#### Reglas

- **No inventes** coordenadas, municipios ni códigos de barras. Cada fila lleva un enlace que abre ese ejemplar. Un programa puede preparar las filas, pero `confianza` = `alta` exige haber leído la localidad.
- **Consultas autorizadas:** la API de GBIF y los portales públicos de los herbarios, como mucho 1 consulta por segundo en cada sitio; Nominatim, igual y a mano. Puedes abrir las imágenes para leerlas; guarda el enlace, no la imagen. Si un sitio pide cuenta, pago o CAPTCHA, o bloquea, no lo rodees: anótalo.
- **Localidades protegidas:** si el museo oculta la localidad por ser una especie amenazada, no la reconstruyas: solo el estado, con nota.
- Guarda el avance en tu carpeta para poder retomar sin repetir consultas.
- **Antes de entregar cada lote**, abre de nuevo la **foto o la ficha del museo** (no el zip de GBIF) de 20 filas al azar y de todos los puntos, y anota en `INFORME.md` qué dice la fuente y si coincide. Si falla más de una, revisa la tabla entera. El informe da también los totales por nivel y por herbario, las especies que ganan estado o punto, y las dudas.
- Si no puedes reabrir una fuente, escribe «no reabierta», nunca «Sí». Si se agota la cuota, para y entrega lo que tengas, diciendo hasta dónde llegaste.
- **La revisión la haces tú; Claude Code solo comprueba una muestra.** Cada lote lleva `scripts/comprobar.py`, que valida sin red: columnas y valores permitidos; `lat`, `lon` e `incertidumbre_m` solo con `nivel` = `punto`; cada `gbif_id`, su colector y su número contra el zip; punto dentro de su estado y su municipio; centroides; altitud contra el SRTM; duplicados; y que los totales del informe salgan de las tablas. Se entrega con 0 fallos. El `INFORME.md` cabe en una página: totales, dudas que decide el autor y las 10 filas que ves más débiles.

### 13. `fvg_volumenes`: capítulos nuevos de la *Flora of the Venezuelan Guayana* (pedida por el autor el 2026-12-24)

**Objetivo:** pasar los escaneos nuevos del autor a filas de especie, estado, lugar y altitud, listas para integrar sin volver a leerlos. Están integrados los vols. 2, 3 y 5 y las Clusiaceae del 4: no los repitas. **Empieza por las Orchidaceae.**

**Escaneos:** `data-fuentes/biblioteca_referencia/flora_venezuelan_guayana/` (`FVG_t<vol>_parteNN.pdf`). Para leerlos, usa `herramientas_fvg/preparar_fvg.py`, que ya existe. Solo en esta tarea puede escribir en `preparado_claude/` y `work_ocr/`; no sobrescribas los lotes anteriores (`--job` nuevo). Los PDF, el texto leído y las imágenes nunca van a `data-curacion/`: el libro tiene derechos de autor.

**Lo que hay (copiado del Drive del autor el 2026-12-24; páginas impresas leídas en la primera y la última imagen de cada parte):**

| Archivo | Páginas impresas | Imágenes | Contenido |
|---|---|---|---|
| `FVG_t7_parte01_p333.pdf` | 200-333 | 126 | Orchidaceae, del comienzo de la familia a *Epidendrum* |
| `FVG_t7_parte02_p454.pdf` | 334-445 (el nombre dice 454: es una errata) | 101 | Orchidaceae, de *Epidendrum* a *Maxillaria* |
| `FVG_t6_parte01_p219.pdf` | 1-219 | 175 | Liliaceae a Malvaceae; empieza Marantaceae |
| `FVG_t6_parte02_p432.pdf` | 220-432 | 160 | Marantaceae a Melastomataceae |
| `FVG_t6_parte03_p628.pdf` | 468-628 | 120 | Melastomataceae a Mimosaceae |
| `FVG_t6_parte04_p776.pdf` | 641-776 | 114 | Mimosaceae al apéndice (fin del volumen) |

Hay menos imágenes que páginas: el autor suele saltarse las láminas. Compruébalo en cada salto (números de figura y texto que continúa) y lista los que puedan llevar texto, sobre todo las pp. 433-467 y 629-640 del vol. 6. Del vol. 7 faltan las pp. 1-199 y las posteriores a la 445: las Orchidaceae quedan incompletas, así que sus totales de familia no cuadrarán; contrasta por género.

**Orden de los lotes:** (1) vol. 7, pp. 200-333; (2) vol. 7, pp. 334-445; (3 a 6) las cuatro partes del vol. 6.

**Tamaño:** de 100 a 150 páginas, por géneros o familias completos; si uno queda cortado entre dos partes, dilo. Entrega uno, PARA y espera la revisión antes de seguir.

#### Cómo se lee
1. **Inventario primero.** Volumen, primera y última página impresas, familias, páginas que faltan o no se leen, y relación entre página impresa y página del PDF. Saca la cita de la portada escaneada (editores, título del volumen y año); si no está, dilo.
2. **Ninguna especie perdida.** El libro tiene dos columnas y la lectura óptica se come cabeceras. Para cada género, compara tres listas: las especies de la **clave**, las **numeradas** en el texto y el **total** que imprime la familia o el género. Deben cuadrar; cada diferencia se explica con su página.
3. **Una fila por especie, estado y lugar.** Solo de la frase de distribución de esa especie en la Guayana venezolana. Todo lo que sigue a un estado pertenece a ese estado hasta que aparece el siguiente. La distribución en otros países no se toma.
4. **Cuidado con los sinónimos.** Los nombres impresos bajo la especie aceptada no son especies. Si la lectura deja la distribución bajo un sinónimo, es de la aceptada: míralo en la imagen.
5. **Altitud:** los extremos impresos para la especie en el área de la obra. Si no se lee, vacío y a las dudas.
6. **Fuera:** las especies «expected», las «sp. A», y los «aff.» y «cf.». Un estado con «?» va a las dudas. Las cultivadas, con «cultivada según la obra».
7. **Si la especie se reparte en variedades** con distribución propia, una fila por variedad y ninguna para la especie.

#### Lugares
- Usa el código que ya tiene cada lugar en `data-curacion/lugares_obras.csv` (columna `lugar` de las obras `flora_guayana_vol*`). **Solo si es el mismo nombre y el mismo estado:** antes se confundieron Maipures con Atures y Caño Mánamo con Caño Manamito. Hay tres ríos parecidos y distintos: Manapiare (AM), Maniapure (BO) y Manapire (GU).
- Los lugares nuevos van en `lugares_nuevos.csv` (`codigo,nombre_impreso,estado,pagina,especies,propuesta,fuente,nota`). Propón un punto solo si varias etiquetas de herbario nombran esa localidad o si está en el mapa del libro (`mapas_fotos/`). **Nunca un centroide**: sin prueba, se queda sin situar.
- «Widespread in Bolívar» y frases parecidas dan el estado, con el lugar vacío.

#### Comprobación, antes de entregar
- `comprobar.py`: totales por género y familia, estados solo AM, BO o DA, altitudes entre 0 y 3.100 m y mínimo ≤ máximo, sin filas repetidas, cada código de lugar con su estado, y cada nombre buscado en la WCVP (los que no estén, listados: no los corrijas).
- **Muestra a ojo:** 40 especies al azar contra la **imagen** de la página, no contra el texto leído: nombre, estados, lugares y altitud. Si fallan más de 2, revisa el lote entero y repite con otras 40.
- Todas las dudas de la herramienta se resuelven mirando la imagen. Lo ilegible se declara.

#### Entrega (en `fvg_volumenes/<volumen>_<familia o páginas>/`)
- `<id_obra>.csv`, con las columnas de una transcripción. `id_obra` = `flora_guayana_vol<N>_<año>`. En `pagina_pdf` va la **página impresa**, como en los volúmenes anteriores. El autor solo se escribe en los nombres que la WCVP tiene para varias especies.
- `lugares_nuevos.csv`, `dudas.csv` (`pagina,taxon,que_pasa,que_se_hizo`), `control_generos.csv` (`familia,genero,en_clave,numeradas,total_impreso,filas,diferencia`) y `scripts/`.
- `INFORME.md`, de una página: cita, páginas leídas y faltantes, totales, resultado de la muestra y lo que queda sin resolver.
- **Orquídeas:** la localidad exacta de una especie muy buscada por coleccionistas no se afina más de lo que imprime el libro.

#### Revisión del lote 1 (Claude Code, 2026-12-24): aceptado
- **Cotejo propio con la imagen:** pp. 257, 263, 264 y 279, elegidas al azar; 23 especies, todas correctas (nombre, estados, lugares y altitud). Los códigos de lugar existen y son del mismo estado.
- **Se integrará junto con el lote 2.** No cambies ya `flora_guayana_vol7_2003.csv` del lote 1.

**Para el lote 2 (`FVG_t7_parte02_p454.pdf`, pp. 334-445):**
1. Mismo método, en `vol7_orchidaceae_p334_445/`. *Epidendrum* se controla con la clave de las pp. 326-333. Incluye *E. althausenii* (pp. 333-334).
2. Reutiliza también los códigos de `lugares_nuevos.csv` del lote 1, sin repetirlos.
3. «Salto de Chalimano» y los «rápidos Chalimana» del río Paragua parecen el mismo sitio con dos grafías. Mira las dos páginas y las etiquetas, y propón unirlos o no, con la prueba.
4. Un macizo formado por lugares que ya tienen código (Jaua-Sarisariñama) no queda «sin situar»: di qué códigos lo componen. Un tramo de carretera o de río, sí.
5. En cada punto propuesto, escribe el `gbifID` de al menos dos etiquetas, la distancia entre ellas y la altitud. Hazlo también con los nueve puntos del lote 1, en `puntos_lote1.csv`.

#### Revisión del lote 2 (Claude Code, 2026-12-24): aceptado con correcciones, integrado con el lote 1
- **Cotejo propio:** seis páginas al azar contra la imagen y las altitudes de los 414 taxones de los dos lotes contra el texto leído; las 60 que no coincidían, en la imagen. **Un error:** *Lepanthopsis vinacea* (p. 408), 1.300-2.000 m; el libro imprime «ca. 2000 m» (era la altitud de otra especie).
- **Estados deducidos, no impresos:** *Maxillaria meridensis* y *M. quelchii* («flora area»). Si el libro no nombra ningún estado, `estados` = `-`.
- **Puntos no usados:** Raudal Rabipelado (la coordenada de sus etiquetas, 6,42° N, cae fuera de Amazonas; se usa la cuenca del Cataniapo), Cerro Arimagua (las dos etiquetas distan 26 km) y río Aonda (las etiquetas son de la cumbre, a 1.650 m, y el libro da 50-600 m).
- *Epidendrum leucochilum* y *Lockhartia acuta* quedan sin estado: la propia obra duda de su procedencia.

**Lote 3, vol. 6 completo** (`flora_guayana_vol6_2001`; comprueba el año y las familias en la portada, si está en el escaneo, o en mobot.org): `FVG_t6_parte01_p219.pdf`, `parte02_p432`, `parte03_p628` y `parte04_p776`, cada uno en su carpeta `vol6_p<inicio>_<fin>/`. **Las cuatro partes seguidas, sin parar entre ellas**; si se acaba el crédito, entrega las que estén completas.
1. Mismo método y mismo formato que el lote 2. Reutiliza los códigos de `lugares_obras.csv`, que ya incluye los del vol. 7.
2. **Cotejo automático de todas las filas, no solo de la muestra:** `comprobar.py` busca cada altitud y cada lugar en el texto leído de su especie; lo que no aparezca se mira en la imagen y va a `cotejo.csv` (`pagina,taxon,campo,entregado,leido,visto_en_imagen`). La muestra de 40 no detectó el error de *Lepanthopsis*.
3. Un punto solo vale si cae dentro del estado, sus dos etiquetas distan menos de 10 km y su altitud es compatible con la que da el libro.
4. Familia por familia, el número de especies que da el libro frente a las filas entregadas; cada diferencia, explicada.
5. Las pp. 433-467 y 629-640 no están escaneadas: di si son láminas o si se pierde texto (una especie cortada, un salto en la clave).

#### Revisión del lote 3, vol. 6 (Claude Code, 2026-12-24): devuelto, no se integra
Las listas de especies y el control por familias son útiles y se conservan. **Los lugares no valen:** salieron de un programa sobre la lectura óptica sin corregir, aunque los informes digan «0 errores».
- **1.055 «lugares nuevos»** (299 + 396 + 189 + 171) en cuatro partes. De ellos, unos 147 son erratas de un lugar que ya tiene código («Puerto *Wacucho», «Cerro Duidn», «Cerro Mara. huaka», «Río Cagiquiare», «Serranid de los Pijiguuos»), 21 tienen exactamente el nombre de uno existente (Auyán-tepui, La Esmeralda, Río Caura; si el estado no coincide, el estado está mal leído) y otros no son lugares: «1700–2000 m», «C016n», «ana», «base obtuse or rounded-trun- blina», «El Miconia 403 paujf», «between Inga 62.3 LR Esmeralda and Mnvnca», «leaf shapes of Mouriri nervosa and M. sideroxylon overlap».
- **Casi todas las notas están vacías** (4.598 de 4.636 filas): no queda constancia de lo que se corrigió.

**Qué hay que hacer (las cuatro partes, en sus mismas carpetas):**
1. Revisa **todas** las filas cuyo lugar está en `lugares_nuevos.csv` mirando la imagen de la página. Escribe el nombre como lo imprime el libro, no como lo leyó el programa.
2. Si el lugar ya tiene código en `lugares_obras.csv`, usa ese código. Las erratas de lectura nunca son lugares nuevos. **Cuidado con los parecidos que son distintos:** Cerro Parima y Akurimá, Río Asita y Asisa, Cuyubini y Cuyuní, Manapiare y Maniapure, «between Upata and San Félix» y «between El Pao and San Félix». Solo la imagen decide.
3. «Lower», «upper», «middle», «near», «base of», «summit of», «slopes of» delante de un lugar con código: usa el código y escribe la frase impresa en `nota` («impreso lower Río Ventuari»). Solo son lugares nuevos los tramos entre dos sitios y las distancias («35 km southeast of…»), sin situar.
4. Una frase con varios lugares («Cerro Huachamacari, slopes of Cerro Marahuaka»; «Puerto Ayacucho and Samariapo») son varias filas.
5. Un texto que no sea un lugar indica que la frase de distribución se leyó mal: rehaz **toda** la especie desde la imagen, con sus estados, lugares y altitud.
6. Un solo `lugares_nuevos.csv` para el volumen, en `fvg_volumenes/vol6_lugares_nuevos.csv`, ordenado por nombre y sin repetidos entre partes. Léelo entero antes de entregar: ningún nombre puede llevar cifras sueltas, asteriscos, puntos en medio ni palabras de la descripción. Como referencia, el vol. 7 tuvo 59 lugares nuevos en 414 taxones.
7. Muestra final: 60 especies al azar, 15 por parte, contra la imagen, con la tabla de lo impreso y lo entregado en `muestra.csv`.

#### Segunda revisión del lote 3, vol. 6 (Claude Code, 2026-12-26): lugares aceptados, faltan datos en algunas especies
Los lugares ya valen: 344 nuevos, con nombres reales y códigos que existen. **No hay que volver a tocarlos.** El cotejo con el texto y la imagen encontró otro fallo: especies que pierden parte de su distribución cuando el libro la parte en dos líneas o la lectura óptica estropea el nombre del estado.
- Rango partido en dos líneas («1600-/2000 m») entregado solo con la cota mayor: *Diacidia stipularis*, *Comolia montana*, *Mouriri angulicosta*.
- Estado perdido entero: *Mayaca sellowiana* (Amazonas), *Miconia trinervia* (Amazonas), *Ficus schumacheri* (Bolívar y Amazonas), *Mimosa myriadenia* (Delta Amacuro y Amazonas; además, altitud de otra especie).
- Lugares impresos y entregados sin lugar: *Ficus tepuiensis*, *Comolia prostrata*.

**Qué hacer:** `fvg_volumenes/vol6_revisar.csv` (340 de 1.242 taxones). Para cada fila, leer la distribución completa **en la imagen** (columna `imagen`, y la página siguiente si el párrafo continúa) y comprobar estados, lugares y altitud. Corregir el CSV de su parte y rellenar en `vol6_revisar.csv` las columnas nuevas `impreso_libro` (la frase literal) y `resultado` (`correcto` / `corregido`). El `texto_optico` es solo una pista y a veces es de otra especie.
- Un estado del que el libro solo dice «widespread», «scattered» o una parte («northern Bolívar») va sin lugar: eso está bien.
- «Bolívar?» y «expected» no se entregan, como hasta ahora.
- Ocho lugares nuevos repiten el código de un lugar homónimo de otro estado (`cano_colorado`, `cerro_el_sol`, `cerro_impacto`, `coromoto`, `el_carmen`, `el_palmar`, `san_antonio`, `santa_barbara`): añadir el estado al código nuevo (`coromoto_bolivar`), en las filas y en `vol6_lugares_nuevos.csv`. Antes, comprobar en la imagen que el estado es el impreso.

**Resultado (2026-12-26): aceptado e integrado.** Tercera entrega: 340 filas releídas, 51 taxones corregidos; una muestra de ocho páginas coincide palabra por palabra. Desde ahora, cada volumen se entrega con la frase literal del libro por taxón (columna `impreso_libro` de `cotejo.csv`) y con estados, lugares y cotas ya comprobados contra ella.

### 14. `sin_ubicacion_profunda`: búsqueda profunda de ubicaciones (pedida por el autor el 2026-12-26)

Objetivo: dar estado a las especies del portal que no tienen ninguno, con las endémicas delante. Sustituye a la fase 2 de la tarea 12 para las de prioridad 1 (sin estado). **Es un trabajo científico: «no se encontró» es un resultado válido, y vale más que un estado supuesto.**

**Punto de partida (medido por Claude Code el 2026-12-26):** 1.245 especies sin estado, 170 de ellas endémicas. Claude Code ya resolvió 10 endémicas con su publicación (4 *Cephalocarpus*, *Cnidoscolus fimbriatus*, *Lepanthes dubbeldamii*, *Myoxanthus mejiae*, *Passiflora azulitensis*, *Callitriche hegelmaieriana* y *Croton lagunillae*). Quedan 1.235, en `sin_ubicacion_profunda/lista_trabajo.csv`, con las endémicas primero y una vía por especie:

| `via` | Qué hay | Endémicas | Nativas | Introducidas | Cultivadas |
|---|---|---:|---:|---:|---:|
| A | Ejemplar en `gbif_venezuela_completa.zip` con un estado en la etiqueta | 46 | 203 | 18 | – |
| B | IPNI transcribe el tipo con el estado: falta leer la publicación | 40 | – | – | – |
| C | Ejemplar con localidad, sin estado reconocido por el programa | 20 | 99 | 1 | – |
| D | Sin pista: buscar en revisiones y herbarios | 45 | 534 | 19 | – |
| E | Ya leída en una obra que no da un estado firme (`ya_leido`): solo si aparece otra obra | 9 | 6 | – | – |
| F | Cultivada: no se busca | – | – | – | 175 |
| G | Cuestionada por la bibliografía: no se busca | – | 20 | – | – |

Las columnas `estados_etiqueta`, `pista_ipni` y `estados_pista_ipni` las sacó un programa: **son pistas para buscar, nunca el resultado.** `gbif_ids` da hasta 8 ejemplares por especie, primero los tipos.

#### Orden de trabajo (parar al final de cada fase y avisar al autor)

1. **Fase 1. Endémicas, vías A y B (86).** Busca primero la **publicación** y después la etiqueta. Entrega las dos si existen: van en archivos distintos.
2. **Fase 2. Endémicas, vías C y D (65).** Los nombres del siglo XIX (Schott, Kunth, Reichenbach, Linden) dan a menudo solo «Venezuela» o «Caracas»: busca la revisión moderna del género, que suele citar el tipo y más ejemplares.
3. **Fase 3. Nativas e introducidas, vía A (221).** Su tipo suele ser de otro país: aquí manda la etiqueta del ejemplar venezolano y las revisiones con material examinado.
4. **Fase 4. Nativas e introducidas, vías C y D (653),** en lotes de 100: consulta Plazi por programa y lee solo los tratamientos que citen Venezuela con un estado.

#### Dónde buscar

- **Plazi:** `https://tb.plazi.org/GgServer/search?taxonomicName.exactMatch=true&taxonomicName.isNomenclature=true&resultFormat=xml&taxonomicName.taxonomicName=<nombre>` y el tratamiento en `https://tb.plazi.org/GgServer/xml/<docId>`. Encuentra tratamientos que la API de GBIF no devuelve. Claude Code ya consultó las 170 endémicas por su nombre aceptado; faltan sus sinónimos y, en las nativas, 921 de 1.075 especies.
- **Abiertas y comprobadas:** Internet Archive (texto completo de BHL), J. Bromeliad Soc. (bsi.org), SciELO, Redalyc.
- **Intentadas sin éxito el 2026-12-26:** Pittieria (`erevistas.saber.ula.ve` no respondió; prueba otro día); la revisión de *Rhodospatha* (PalmArbor 2024-12, en `ucanr.edu`, devuelve 403); Croat & Hanson (2021), Novon 29(1): 287-304, DOI 10.3417/2021645 (la página abre, pero no el PDF). No se rodean: van a la lista para el autor.
- **Los PDF de *Icones Orchidacearum* de la biblioteca (láminas 1359, 1366 y 1961) no contienen la lámina de su especie,** solo el índice y otras láminas. *Epidendrum morilloi*, *E. paniculovenezolanum* y *E. tamborense* siguen sin leer.

#### Qué vale y qué no

- **Vale una publicación** que imprima el estado, o una localidad que esté sin duda en un solo estado, para el tipo o para un ejemplar citado. Da la frase y la página.
- **No vale como evidencia:** IPNI, POWO, Wikipedia, una lista de internet, la distribución «Venezuela» de una revisión, la localidad de otra especie del mismo colector ni el itinerario del colector.
- **Plantas de vivero o cultivo.** Muchas orquídeas de Luer dicen «without collection data»: sin estado. Si la obra da el lugar donde se colectó la planta que luego floreció en cultivo, vale, y se dice en `nota`. Un lugar de compra no vale (*Lepanthes lymphosa*: «purchased by J. Hermans»; cópialo entero y márcalo como duda).
- **Contradicciones ya vistas, para las dudas:** *Cypholoron convexum* figura en Barinas con «14 km south of San Cristóbal, near Santa Ana» (Táchira); *Gonolobus scaber* figura en Bolívar con «Caracas, cultivated in Berlin»; *Elleanthus galipanensis* figura en Miranda, La Guaira y Caracas (Galipán); *Masdevallia* × *wubbenii*, «30 km east of Colonia Tovar»; *Oncidium heinzelii* dice «Estado Amazonas: Auyan Tepui», que está en Bolívar.
- **Relleno:** las coordenadas y el estado «Bolivar State» de Ginebra, 7,0758 / −65,9119 (Field Museum) y 7,1224 / −66,1696 (NHMUK) no dicen nada de la localidad.
- Una identificación posterior manda sobre la anterior. Compara siempre el autor del nombre.
- Si la publicación da la especie también en otro país, anótalo en `nota`: el endemismo lo decide POWO.

#### Entrega (en `sin_ubicacion_profunda/fase_<n>/`)

- `protologos.csv`, una fila por especie y estado, con las columnas de `data-curacion/protologos_ubicacion.csv`: `nombre_aceptado,powo_id,estados,localidad,alt_min,alt_max,evidencia,ejemplares,cita,pagina,url,leido_en,nota,fuera_de_venezuela,cultivada`. Añade al final `frase`: el texto literal de la localidad (máximo 30 palabras). Estado dudoso, con «?» (`BO?`). La cita, comprobada en Crossref o en la cabecera de la obra.
- `ejemplares.csv`, con el formato de la tarea 12, para lo que solo sostiene la etiqueta. **No lo mezcles con `protologos.csv`:** es una fuente aparte. **Decisión del autor (2026-12-26): estos ejemplares cuentan como presencia en el estado de su etiqueta,** una vez leída. Si la etiqueta nombra una localidad concreta, **sitúala con un punto** según los cuatro niveles y el control de centroides de la tarea 12: `nivel` = `punto` solo con 10 km o menos de incertidumbre, con `incertidumbre_m`, `origen_coordenada` y `fuente_toponimo`. Si no se puede, `municipio` o `estado`, sin coordenadas. Una etiqueta contradictoria va a las dudas.
- `especies_revisadas.csv`: **todas** las especies de la fase, `powo_id,nombre,via,obras_consultadas,herbarios_consultados,resultado,nota`. `resultado` = `publicacion`, `etiqueta`, `solo_pais`, `sin_acceso` o `no_encontrada`.
- `para_el_autor.csv`: lo que solo está en obras de pago o impresas, `powo_id,nombre,cita,pagina,doi_o_url,especies_que_resuelve`, ordenado por el número de especies que resuelve cada obra. *Orchids of Venezuela* (ed. 2, 2000; Carnevali & Romero) es la primera candidata.
- `scripts/comprobar.py`, con 0 fallos: columnas, `powo_id` y nombre contra `flora.json`, siglas, altitudes, página no vacía, estado presente en `frase` o explicado en `nota`, y totales del informe sacados de las tablas.
- `INFORME.md`, de una página: totales por fase y vía, dudas para el autor y las 10 filas más débiles.

**Antes de entregar,** vuelve a abrir la fuente de 20 filas al azar y anota si coincide. Claude Code comprueba después una muestra contra la obra y decide qué se integra.

**Fase 1, revisada e integrada por Claude Code el 2026-12-27.** 49 de las 86 especies tienen ya estado. Los estados de las publicaciones coinciden todos con la obra. Corregido al integrar, para que no se repita en las fases siguientes:

- **Títulos que no son los de la obra (3 de 12).** Luer 1998 es el volumen XVI, no el XVII; el trabajo de *Psilochilus* (PeerJ 4: e2600) es de Kolanowska, Naczk y Jaskuła y se titula «Herbarium-based studies on taxonomy, biogeography and ecology of Psilochilus»; el título de *Kefersteinia carolorum* llevaba palabras de más. Copia el título, los autores y las páginas de Crossref o de la portada, nunca de memoria, y sin «…».
- **Texto cortado del OCR.** Cuando el OCR no deja leer un número o una altitud, abre la imagen de la página: *Pleurothallis tenebrosa* (p. 26, 1500 m) y *Aulonemia notata* (Steyermark 57165, 2130-2285 m) se leían bien.
- **Identificación tentativa.** Si la obra duda de la identificación, el ejemplar no va en `ejemplares.csv` como firme (*Amalophyllon roezlii*).
- **Municipio.** Escríbelo solo si el círculo de incertidumbre del punto cabe entero en él; fallaba en 13 filas.
- **Incertidumbre.** Tiene que abarcar las colectas que llevan ese topónimo (La Carbonera: 8 km, no 4).
- **Etiqueta contra base de datos.** Si la localidad contradice el estado de GBIF, abre la imagen antes de mandarla a dudas: la de *Cypholoron convexum* dice Táchira. Mira también los duplicados de otros herbarios: dan la fecha o la altitud que falta.
- `fuera_de_venezuela` es el **país donde la obra sitúa el tipo** cuando está fuera; no se rellena con «si» porque la obra cite además otro país.

Siguen como dudas, sin integrar: *Gonolobus scaber*, *Anthurium chamberlainii*, *Lepanthes lymphosa*, *Masdevallia* × *wubbenii*, *Oncidium heinzelii* y *Ouratea chepelii*. Puedes empezar la fase 2.
