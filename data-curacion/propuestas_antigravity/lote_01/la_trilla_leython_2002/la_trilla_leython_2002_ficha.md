# Ficha de obra · `la_trilla_leython_2002`

- **Cita completa:** Leython, S. & T. Ruiz Zapata. 2002. Inventario florístico de un bosque estacional en el sector La Trilla, Parque Nacional «Henri Pittier», estado Aragua, Venezuela. Ernstia 12(3-4): 91-112.
  - *Fuente de cada dato:* autores, título y p. 91 en la portada del artículo (PDF p. 1); revista, volumen, número, año y paginación en el encabezado de las páginas pares e impares del escaneo (`ERNSTIA Vol 12(3-4) 2002:91-112`, PDF pp. 2–22). El archivo local lleva el nombre `OA_2018_INVENTARIO FLORÍSTICO DE UN BOSQUE ESTACIONAL EN EL SECTOR LA TRILLA, PARQU.pdf` (`data-fuentes/regionales/pdfs/`), donde `2018` es fecha de carga/descarga, no de publicación.
- **Relación de paginación:** `impresa = PDF + 90` (Tabla I en PDF pp. 8–11 = pp. 98–101 impresas).
- **Estados:** `AR` (estado Aragua, Parque Nacional Henri Pittier, sector La Trilla).
- **Altitud del área de estudio:** `200-400 m` — «El área muestreada comprende una transecta de 10.000 m² (500 m largo x 20 m ancho) ubicada entre 200 y 400 m de altitud» (Compendio, p. 91 / PDF p. 1); «Se delimitó una parcela de 1 ha (500 m largo x 20 m ancho) a lo largo de un gradiente altitudinal que va desde los 200 hasta los 400 m de altitud» (Área de estudio, p. 93 / PDF p. 3). Tabla I no da altitud por especie.
- **Coordenadas impresas:** La obra imprime únicamente las coordenadas generales del Parque Nacional Henri Pittier: «10° 14'25"- 10°32'40" de Latitud Norte y los 67° 24'36"- 67°52'54" de Longitud Oeste» (Área de estudio, p. 93 / PDF p. 3). No imprime coordenadas específicas de la transecta (solo «entre los kilómetros 28 y 30 de la carretera Maracay-Ocumare, en el sector La Trilla», p. 93).
- **Lugares:** Sitio único (una transecta de 1 ha en el sector La Trilla); columna `lugar` vacía.
- **Total de especies declarado:** **129 especies** de Angiospermae en 111 géneros y 54 familias (Compendio, p. 91 / PDF p. 1; Tabla II, p. 101 / PDF p. 11: 113 Dicotyledoneae en 46 familias + 16 Monocotyledoneae en 8 familias = 129). Nota: el Compendio y el Abstract (p. 91) imprimen erróneamente «93,79% Dicotyledoneae y 6,21% Monocotyledoneae», pero la Tabla II (p. 101) da los porcentajes reales (87,59 % y 12,40 %, exactos para 113 y 16 de 129).

## Control de transcripción

- **Filas en `la_trilla_leython_2002.csv`:** 129 filas (124 determinadas hasta especie o con `aff.`, 3 a género con `sp.` —*Phoradendron sp.*, *Smilax sp.*, *Olyra sp.*— y 2 morfoespecies `Sp. A` en Myrtaceae y Orchidaceae).
- **Control contra Tabla II (p. 101):** 113 Dicotyledoneae en 46 familias + 16 Monocotyledoneae en 8 familias = 129 especies en 54 familias (coincidencia exacta).
- **Control contra Tabla III (hábitos, p. 101):** 59 árboles (59+0), 20 arbustos (20+0), 33 trepadoras (28+5), 8 hierbas (1+7), 4 epífitas (0+4), 3 sufrútices (3+0), 1 hemiparásita (1+0) y 1 parásita (1+0) = 129 (coincidencia exacta).

## Comparación con `la_trilla_pittier_leython_2006`

Comparación entre `la_trilla_leython_2002.csv` (129 filas; 124 taxones con epíteto) y `data-fuentes/regionales/csv/la_trilla_pittier_leython_2006.csv` (88 filas determinadas; la obra de 2006 declara 91 especies en *Acta Bot. Venez.* 29(2): 303-314):

- **Compartidas (equivalencia exacta + grafías + sinónimos):** **88 especies** — el 100 % de las 88 filas de `la_trilla_pittier_leython_2006.csv` está contenido en la Tabla I de 2002:
  - 85 coinciden directamente por binomio (incluyendo 4 variantes ortográficas de 2002 —*Spondias mombim*, *Macgfadyena unguis-cati*, *Simira erythroxylom*, *Zanthoxylum caribaea*— y 3 nombres con `aff.` en 2002 que en 2006 aparecen sin `aff.`: *Memora cladotricha*, *Pouteria reticulata* y *Setaria tenax*);
  - 3 corresponden a una variante ortográfica y dos cambios nomenclaturales entre 2002 y 2006: *Machaerium robiniaefolium* → *M. robiniifolium*, *Piptadenia pittieri* → *Pseudopiptadenia pittieri* y *Oncidium carthagenense* → *Trichocentrum carthagenense*.
- **Exclusivas de 2002 (no están en 2006):** **36 especies determinadas** (34 sin `aff.` y 2 con `aff.`: *Wissadula aff. periplocifolia* y *Ardisia aff. foetida*), más las 5 filas indeterminadas (`sp.` / `Sp. A`) = **41 filas adicionales**:
  - *Acanthaceae* / *Amaranthaceae*: *Iresine angustifolia*, *Pfaffia aurata*
  - *Apocynaceae* / *Asclepiadaceae*: *Prestonia acutifolia*, *Blepharodon mucronatum*
  - *Asteraceae*: *Chromolaena farinosa*, *Lycoseris triplinervia*, *Wedelia ambigens*
  - *Boraginaceae*: *Cordia globosa*
  - *Euphorbiaceae*: *Dalechampia scandens*
  - *Leguminosae*: *Dalbergia frutescens*, *Senna oxyphylla*
  - *Malpighiaceae*: *Tetrapteris crispa*
  - *Malvaceae*: *Wissadula aff. periplocifolia*
  - *Melastomataceae*: *Miconia virescens*
  - *Moraceae*: *Ficus guianensis*, *Ficus tovarensis*
  - *Myrsinaceae*: *Ardisia aff. foetida*
  - *Nyctaginaceae*: *Guapira pacurero*
  - *Phytolaccaceae*: *Seguieria americana*
  - *Piperaceae*: *Piper marginatum* var. *marginatum*
  - *Polygalaceae*: *Securidaca diversifolia*
  - *Polygonaceae*: *Ruprechtia coriacea*
  - *Rhamnaceae*: *Gouania lupuloides*
  - *Rubiaceae*: *Guettarda roupalaefolia*
  - *Sapindaceae*: *Melicoccus bijugatus*
  - *Sapotaceae*: *Pouteria amygdalicarpa*
  - *Simaroubaceae*: *Picramnia antidesmoides*
  - *Solanaceae*: *Solanum brachyacanthum*
  - *Ulmaceae*: *Celtis iguanaea*
  - *Verbenaceae*: *Lantana camara*
  - *Violaceae*: *Rinorea lindeniana*
  - *Araceae*: *Philodendron acutatum*
  - *Dioscoreaceae*: *Dioscorea trifoliata*
  - *Marantaceae*: *Calathea capitata*, *Maranta arundinacea*
  - *Poaceae*: *Panicum pilosum* var. *pilosum*
- **Exclusivas de 2006:** **0** (las 3 diferencias de nombre son 1 grafía y 2 sinónimos indicados arriba).
