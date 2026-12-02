# CLAUDE.md · Flora Vascular de Venezuela

Instrucciones permanentes para Claude Code en este repositorio. Léelas antes de cualquier cambio.
Contexto general del proyecto: ver `README.md`.

## Comunicación

- Responde en español, con tono directo, analítico y práctico. Sin adulación ni relleno.
- Explicaciones breves y concretas. Indica siempre la fuente (archivo, línea, campo JSON u obra) de cada dato que afirmes.
- Antes de un cambio estructural o una refactorización, resume en pocas líneas la causa raíz y el enfoque elegido.
- Si detectas una inconsistencia lógica, metodológica, taxonómica, estadística o de arquitectura (en el código o en lo que te pido), dilo de forma frontal y fundamentada.

## 1. Rigor científico: cero invenciones

- No inventes nombres de campos, claves JSON, rutas de archivos, taxones, rangos altitudinales, categorías de conservación, citas bibliográficas ni reglas ecológicas. Si algo no está en el código o en los datos, **inspecciona el archivo real** o pregúntame antes de asumir.
- Nunca inventes distribuciones por estado, nombres comunes, usos ni ejemplares de herbario. Si un dato no está en las fuentes, se deja vacío o se oculta ese bloque en la ficha. Prefiero una ficha sobria y honesta a una con relleno.
- Respeta la reconciliación taxonómica vigente con WCVP / POWO. Las reglas de curación están documentadas al inicio de `scripts/build_web_data.py`. No las cambies sin avisar.
- Exactitud matemática en conteos, filtros, agregaciones y cruces espaciales. Cuando cambies un conteo, verifícalo contra los datos (por ejemplo, con un script o una consulta reproducible) y muéstrame la comprobación.

## 2. Trazabilidad de la evidencia (regla central)

- Cada fuente de evidencia se guarda, se cuenta y se muestra **por separado**. Nunca fusiones, ocultes ni reinterpretes una fuente.
- Un registro GPS (GBIF / PteridoPortal) ≠ una cita estatal del *Nuevo Catálogo* (Hokche et al., 2008) ≠ un ejemplar de herbario sin coordenada ≠ bibliografía regional/local ≠ distribución potencial.
- **"Potencial (Catálogo)" no es evidencia de presencia.** Nunca debe contarse ni presentarse como tal.
- **"Sin desglose"** se muestra para auditarlo, no para ocultarlo.
- Las categorías de evidencia se declaran en un único sitio: `docs/explorador/js/config.js`. Etiquetas, colores, filtros, leyendas y exportación CSV deben derivarse de esa configuración y de los datos reales, **no** de listas repetidas en otros módulos.

## 3. Arquitectura y código

- Código modular, limpio y extensible: debe poder crecer con nuevas capas geográficas, nuevas fuentes de evidencia y más registros sin reescribir la base.
- Nada de parches rápidos ni listas hardcodeadas. Usa configuración o estructuras derivadas de los datos.
- **Coherencia Python ↔ JS:** cualquier cambio en el esquema que genera el pipeline (`scripts/`, `actualizar_portal.py`) debe reflejarse en lo que consume la web (`docs/explorador/`), y viceversa. Si cambias un campo, busca todos sus usos en ambos lados.
- **Rendimiento en el navegador:** la web maneja ~19.500 taxones (flora.json) y miles de registros. Cuida el coste del filtrado, el renderizado del DOM (evita reconstruir tablas completas innecesariamente) y la memoria.
- La web es estática (módulos ES nativos, sin compilación, MapLibre GL + Turf). No introduzcas frameworks, bundlers ni dependencias nuevas sin consultarme.
- No modifiques los datos originales de terceros (`data-wcvp/`, `data-iucn/`, `data-fuentes/`). La curación manual va en `data-curacion/`.

## 4. Interfaz y experiencia de usuario

- Base estrictamente científica, pero comprensible para botánicos, estudiantes y público general. Traduce la complejidad metodológica a lenguaje claro sin perder precisión.
- Referencia visual: estilo similar a Global Forest Watch (mapa protagonista, paneles laterales limpios, capas y leyendas claras).
- Idea editorial a futuro: "Colecciones Destacadas" en las fichas (p. ej. flora de suelos petroleros de los Llanos, nombres indígenas Piaroa / Ye'kwana / Warao, chaguaramales y humedales, árboles urbanos de Maracaibo, malezas de yuca, turberas andinas de *Sphagnum*). Solo con información respaldada por las fuentes del proyecto, siempre citada.

## 5. Comandos

```bash
# Ver la web en local
cd docs && python -m http.server 8000      # abrir http://localhost:8000/explorador/

# Regenerar datos
pip install -r requirements.txt
python actualizar_portal.py base           # GBIF, PteridoPortal, catálogo, GPS y fichas
python actualizar_portal.py gis            # capa de ecosistemas
python actualizar_portal.py regionales     # bibliografía regional
python scripts/build_explorador_data.py    # datos del explorador

# Verificar los conteos del analizador de áreas contra los datos reales (Node ≥ 22)
node scripts/verificar_analisis_areas.mjs
```

## 6. Flujo de trabajo

- Trabaja solo sobre el código y los esquemas reales del repositorio. Lee antes de editar.
- Entrega cambios listos para integrar y comprueba que no rompen funciones existentes (ejecuta el pipeline afectado y abre la web en local cuando aplique).
- Puedes hacer commits sin que te lo pida, con mensajes descriptivos en español.

## Estado del proyecto

- **Fase 1 (hecha):** el análisis de áreas vive solo en el Explorador (`docs/explorador/`); evidencias completas, separadas y dirigidas por `config.js` (campo `presence`); conteos verificados con `node scripts/verificar_analisis_areas.mjs`.
- **Fuentes de conservación (hecho):** categoría del Libro Rojo desde la lista completa publicada (`scripts/lista_roja_2020.py`), historia 2003 → 2020 y árboles endémicos (Provita & BGCI 2022).
- **Libro Rojo: siempre la fuente principal.** Categoría y endemismo (asterisco «*») salen de `data-curacion/libro_rojo_2020_lista_roja.csv`, verificada entrada a entrada contra el PDF del libro con `scripts/verificar_lista_roja_pdf.py` (6.120 entradas idénticas; 472 vasculares amenazadas = p. 74). Las columnas del Libro Rojo del Excel (EX–NT, «Endemica LR») no se usan para ningún dato publicado: el autor no las verificó dos veces y tienen filas desplazadas. El «*» de una variedad no hace endémica a la especie.
- **Territorio venezolano en WCVP = VEN + VNA** (`scripts/territorio.py`, única definición). VNA (Antillas Venezolanas) son solo islas venezolanas: en la WCVP Aruba es ARU y Bonaire/Curaçao NLA. Endémica según WCVP ⇔ áreas nativas no vacías ⊆ {VEN, VNA} y sin marca dudosa.
- **Endemismo: POWO manda (decisión del autor).** Si POWO/WCVP registra la especie como nativa fuera de Venezuela, no es endémica, aunque una obra nacional lo diga. La ficha lo explica con una nota (`scripts/notas_endemismo.py`) que cita la obra y la página (Catálogo: `data-curacion/catalogo_2008_endemicas.csv`, leído del PDF; Libro Rojo: «*» de la lista) y las áreas WCVP; si la obra solo da como endémica una variedad, la nota lo dice así.
- **Fase 2 (hecha):** zonas combinables, recortes por altitud y formación vegetal sobre celdas precalculadas (`celdas.json`), menú «Analizar» en tres pasos, filtro por fuente en lenguaje llano.
- **Equivalencias de la lista roja (revisadas por el autor, 2026-12-01):** decisiones en la columna `decision` de `data-curacion/equivalencias_lista_roja_2020.csv` (55 aprobadas; el resto, sin unir según POWO/WCVP o porque el Libro Rojo no introduce especies). `scripts/resolver_nombres_lista_roja.py` conserva esas decisiones al regenerar el archivo.
- **WCVP se cita por separado:** artículo (Govaerts et al., 2021) y base de datos de Kew (Govaerts, 2026; DOI 10.34885/egs6-cp24); la consulta programática usa el volcado en GBIF (DOI 10.15468/6h8ucr).
- **Varias evaluaciones del Libro Rojo:** si el libro evaluó una especie bajo varios nombres (sinónimos en POWO o variedades/subespecies) con categorías distintas, se usa la de mayor amenaza y la ficha lo explica (`meta.libro_rojo_lista.varias_evaluaciones` en flora.json).
- **Excel base** (`data-fuentes/Base de datos, Plantas vasculares VE.xlsx`): transcripción manual del Nuevo Catálogo (Hokche et al., 2008) hecha por el autor entre 2015 y 2020. La fuente principal es el Catálogo impreso: ante una discrepancia manda el PDF, y la corrección se documenta en `data-curacion/correcciones_catalogo.csv` con su página. Cotejo completo, fila a fila, del Excel con el PDF del Catálogo (estados, altitud, endemismo) y con la lista roja publicada (categorías y «Endemica LR», que el autor transcribió del Libro Rojo 2020): `data-curacion/revision_excel_vs_catalogo.csv`, generado por `scripts/auditar_excel_vs_catalogo.py` con el lector estructural `scripts/leer_catalogo_pdf.py`; las decisiones del autor van en su columna `decision`. **Decisión del autor (2026-12-01):** lo claro se corrige con el Catálogo (`--proponer` escribe 1.167 correcciones en `correcciones_catalogo.csv`, que ahora admite `endemica_corregida`); en la revisión solo queda lo dudoso, con su `motivo_revision`. Erratas del propio libro (siglas inexistentes, «DC», altitudes imposibles) nunca se corrigen solas. **Familia:** POWO manda; si la familia del Excel no es la del Catálogo y POWO respalda al Catálogo (o la reclasifica), `familia_corregida` la corrige antes del cruce con WCVP (acción `familia`). **Sin parches silenciosos:** `build_web_data.py` ya no reinterpreta valores imposibles del Excel; tras las correcciones, `_validar_fila_excel` detiene el pipeline si queda Endemica ≠ 0/1, texto en una altitud, altitud fuera de 0–5.000 m o mínimo > máximo. **Altitud de respaldo para «Potencial» (decisión del autor, 2026-12-01):** `catAlt` es solo del Catálogo; si falta, `evidencia.json` guarda `altRef` = [mín, máx, «gbif»] (rango GBIF validado con el DEM) o [mín, máx, «reg», obras] (bibliografía regional), y la ficha dice de dónde sale. GBIF nunca recorta rangos del Catálogo. **Correcciones manuales del autor** (sin la marca automática en `verificacion`): `--proponer` nunca las reescribe; solo les añade la familia clara, y si el Catálogo leído discrepa, la fila va a revisión. Erratas del libro decididas por el autor: *Digomphia densicoma* 560–2100 m (C1296), *Peyritschia conferta* 1600–3700 m con Briceño & Morillo 2006 (C2140).
- **Ids de especie inestables:** el id de `flora.json` cambia si entran especies nuevas. Nada debe cruzarse por un id guardado en otro archivo sin comprobarlo: las obras regionales se cruzan por `powoId` y nombre (`generar_detalle_fichas.py`, `docs/js/regionales.js`), y el `baseId` solo se acepta si coincide el nombre. Si el pipeline avisa de `baseId` desfasados, ejecutar `python actualizar_portal.py regionales`. Las equivalencias de la lista roja se cruzan por `nombre_aceptado_catalogo` (su `id` es informativo). **Sello `flora_hash`** (`scripts/flora_hash.py`): `flora.json → meta.flora_hash` resume `[(id, powo_id)]` y cada derivado con ids de especie lo copia; `node scripts/verificar_analisis_areas.mjs` falla si alguno difiere. `procesar_ecosistemas.py` e `indexar_pdfs_regionales.py` se regeneran en el flujo `base`; para reparar un derivado antiguo sin sus fuentes: `scripts/reindexar_ids.py`. **Familia de las fuentes adicionales del Catálogo** (p. ej. cultivadas): se corrige con la familia del género en el Catálogo (`data-curacion/catalogo_2008_generos.csv`, leído del PDF; `familias_genero_manual.csv` para géneros que el Catálogo no acepta). **Altitud única:** una sola cota en el Excel = `[X, X]` (nunca «hasta X»). **Respaldo GBIF con al menos 2 ejemplares** (`MIN_EJEMPLARES_GBIF`, decisión del autor). **Cultivada según el Catálogo pero introducida solo en VNA según WCVP:** figura como Introducida / Naturalizada (POWO manda) con nota en la ficha.
- **Obras regionales sin desglose por especie** (varios estados y todas sus especies con los mismos estados de la obra, p. ej. *Flora de los Llanos*, Duno de Stefano et al. 2007; decisión del autor, 2026-12-02): por criterio territorial solo cuentan las especies que otra fuente (`config.STATE_CONFIRM_KEYS`: Catálogo, herbario, GPS, fichas LR, árboles endémicos) registra en el estado del área, con altitud compatible; nunca la obra completa (`analisis.js → applicableWorks`; verificado con R5). Si se extrae del PDF la distribución por estado de la obra, se usará directamente. **Bibliografía regional sin localidad en el área = mismo tipo de dato que el Catálogo** (decisión del autor, 2026-12-02): en un estado cubierto por completo (≥ 98 %, sin recorte) es presencia (`regt`, `rev`); en un estado cubierto solo en parte es **potencial** (`regp`, `revp`, por separado de «Potencial (Catálogo)» = `pot`), solo si la especie no tiene otra presencia. Exige además que la altitud de cada especie (Catálogo o respaldo; si no, la consolidada) sea compatible con la del área: no basta el rango de la obra entera. Ya no existe la clase «territorio» (verificado con R3, R5 y R6). El resumen muestra aparte el **aporte propio de la bibliografía regional**: especies citadas en un estado del área donde el Catálogo (`cat`) no las registra, separadas en documentadas y potenciales (`rep.soloBiblio`; verificado con R7).
- **Formaciones vegetales: bordes de altitud (decisión del autor, 2026-12-02, opción A):** si la zona son solo formaciones y no se fija la altitud, en cada extremo se omiten las franjas de 200 m con menos del `BORDE_FORMACION_PCT` = 2 % de la superficie de esa formación (imprecisiones de la capa nacional; p. ej. Herbazales tepuyanos 0–2.600 m → 800–2.400 m). El informe dice qué se omitió; fijar la altitud en «Afinar» lo anula (`analisis.js → bordesFormacion`; verificado con R8).
- **Polígonos de obras (2026-12-02):** el área de estudio de una obra con polígono es el polígono dentro de su rango de altitud (`alt_min`/`alt_max` de `catalogo_obras.csv`): en `analisis.js` solo cuentan las celdas cuya franja de 200 m toca ese rango. Solo se asignan a mano (`MAPEO_MANUAL` en `scripts/asignar_poligonos_regionales.py`); las coincidencias por nombre son propuestas. `celdas.json` y `areas_gps.json` indexan las zonas por posición y llevan el sello `zonas_ids`: si se toca `zonas_regionales.geojson`, regenerar con `python scripts/build_explorador_data.py --pasos areas,celdas`. **Listas extraídas de PDF:** Guiana Shield (Funk et al. 2007) con estado por especie desde las columnas AM/BO/DA del libro (`scripts/extraer_guiana_shield.py`). Páginas con la columna desalineada en el libro (código en una línea vacía, de continuación o de sinónimo): 62, 75, 78, 84, 85 y 318; todos sus nombres aceptados van a `data-curacion/guiana_shield_revision.csv`, que solo cuenta con `decision` = `aceptar` / `estados: AM BO` / `excluir` y `nota_revision` (verificadas en la imagen, 2026-12-02; p. 84 Cannaceae decidida por el autor: se suben 2 filas). Pendientes de WCVP del Guiana Shield (*Attalea microcarpa*, *Thrasya paspaloides*, *Irlbachia pratensis*, *Clidemia minutiflora*: «Unplaced» en el `wcvp (3).zip` local; *Bougainvillea* ×*buttiana*: «Artificial Hybrid»), según la comprobación del autor: no se fuerzan.; Cuyagua (Alvarado & Ponce 2002) por OCR (`scripts/extraer_cuyagua_ocr.py`, 92 + 7 «sp.» = 99 del artículo). Gran Sabana (Ramírez et al. 2012: 356 especies, con control por familia) e Imataca (Díaz et al. 2010: el anexo tiene 76 filas aunque el texto dice 77) desde su Anexo 1 (`scripts/extraer_anexos_bolivar.py`). Huber (1988), *Vegetación y flora de Pantepui*, es una revisión sin lista completa: no se usa como fuente de especies. **Altitud curada de obras** (`data-curacion/altitud_obras.csv`, `scripts/altitud_obras.py`; la lee `compilar_regionales.py`): si el artículo no da altitud, el rango se calcula del modelo de elevación sobre el polígono de la obra sin bordes < 2 % (fuente `dem_poligono`); Gran Sabana 800–1.600 m (el 800–1.450 anterior no tenía fuente; decisión del autor, 2026-12-02).
- **Regla taxonómica:** POWO/WCVP manda. Un nombre de una fuente que no está en POWO solo se asume igual a uno parecido que sí está (misma familia, ≤ 2 letras de diferencia), y siempre con nota; si POWO los trata como taxones distintos, son distintos. Un nombre que sí está en POWO nunca se fuerza a otro: si POWO lo deja sin ubicar (DOUBTFUL/«Unplaced»), no se une; los nombres mal aplicados (MISAPPLIED) no se usan para cruzar. POWO bloquea consultas automáticas: se consulta la WCVP publicada en GBIF (DOI 10.15468/6h8ucr).
