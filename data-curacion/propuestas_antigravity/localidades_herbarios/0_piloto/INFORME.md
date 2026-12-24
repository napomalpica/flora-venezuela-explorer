# Fase 0 (Piloto) — `localidades_herbarios`

**Fecha:** 2026-12-24 (corregido tras revisión de Claude Code)  
**Carpeta de entrega:** `data-curacion/propuestas_antigravity/localidades_herbarios/0_piloto/`  
**Entregables:**
- [`ejemplares.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/localidades_herbarios/0_piloto/ejemplares.csv) — **45 ejemplares** deduplicados (de 93 registros GBIF) de las 30 especies de prioridad 1.
- [`correcciones.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/localidades_herbarios/0_piloto/correcciones.csv) — **14 correcciones** confirmadas de los 20 puntos actuales del portal auditados (los otros 6 resultaron localidades concretas válidas, detalladas en la sección 4).
- [`especies_revisadas.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/localidades_herbarios/0_piloto/especies_revisadas.csv) — las **30 especies** de prioridad 1 auditadas.
- Scripts reproducibles de solo lectura y cachés en `0_piloto/scripts/` y `0_piloto/cache/` (ningún archivo fuera de `localidades_herbarios/` fue modificado; `gbif_venezuela_completa.zip` no se descomprimió; no se descargó ninguna imagen; no se ejecutó git ni el pipeline).

---

## 1. Resumen cuantitativo del piloto

### 1.1. Especies revisadas (30 de prioridad 1: 10 P/BR, 10 US, 10 otros herbarios)

De las 30 especies de prioridad 1 (que no tenían ni estado ni punto válido en el portal; 24 endémicas de Venezuela y 6 nativas):
- **21 especies (70,0 %)** ganan al menos **estado** confirmado.
- **11 especies (36,7 %)** llegan al menos a **municipio** (3 en nivel `municipio` + 8 en nivel `punto`).
- **8 especies (26,7 %)** ganan su **primer punto válido** (`≤ 10 km`, sin centroides y concordante con estado y SRTM DEM): *Besleria ardens*, *Chamaecrista cultrifolia*, *Callitriche hegelmaieriana*, *Pitcairnia olivaestevae* (3 puntos), *Zanthoxylum magnifasciculatum*, *Elleanthus galipanensis*, *Croton lagunillae* y *Cypholoron convexum*.
- **8 especies** quedan en `sin_localidad` (solo nivel `pais`: 3 cultivadas en Europa —*Encyclia hermentiana*, *Begonia wageneriana*, *Gonolobus scaber*—, 3 etiquetas antiguas con solo «Caracas» o «Maracaibo» —*Cyrtochilum examinans*, *Diplazium cultrifolium*, *Brassavola retusa*—, más *Anthurium angustatum* y *Peperomia pyrifolia*).
- **1 especie** queda en `sin_ejemplares`: *Amalophyllon roezlii* — su único ejemplar venezolano (`US 2908716`) resultó estar determinado como **`Amalophyllon cf. roezlii`** al abrir la imagen (GBIF había omitido el `cf.`), por lo que se excluye de `ejemplares.csv`.

| Resultado en `especies_revisadas.csv` | Especies | % |
|---|---:|---:|
| `punto` | 8 | 26,7 % |
| `municipio` | 3 | 10,0 % |
| `estado` | 10 | 33,3 % |
| `sin_localidad` | 8 | 26,7 % |
| `sin_ejemplares` | 1 | 3,3 % |
| **Total** | **30** | **100,0 %** |

### 1.2. Ejemplares en `ejemplares.csv` (45 filas) por nivel, fuente de lectura y herbario

| Nivel | Filas | % | `lat`/`lon` |
|---|---:|---:|---|
| `punto` | **10** | 22,2 % | Sí (`2` `etiqueta`, `1` `museo`, `7` `georreferenciada`; todas `≤ 6.000 m`) |
| `municipio` | **9** | 20,0 % | Vacío |
| `estado` | **14** | 31,1 % | Vacío |
| `pais` | **12** | 26,7 % | Vacío (incluye las `3` filas con `cultivada=si`) |
| **Total** | **45** | **100,0 %** | |

- **Por `leido_en`:** `imagen` = **23** (51,1 %), `ficha_museo` = **5** (11,1 %), `registro_gbif` = **17** (37,8 %). Ninguna fila lleva `imagen` sin haberse abierto visualmente la foto del pliego.
- **Por herbario (`institucion`):** `US` (9), `P` (5), `BR` (5), `MO` (5), `L` (4), `IVIC` (4), `AMES` (3), `U` (2), `NY` (2), `B` (1), `K` (1), `MER` (1), `MICH` (1), `RB` (1), `WU` (1).

### 1.3. Hallazgos críticos al contrastar GBIF contra las etiquetas en imagen
1. **Coordenadas GPS impresas en etiqueta y omitidas en GBIF (2 puntos `etiqueta`):** en *Pitcairnia olivaestevae*, el holotipo `US 3503514` (`09° 19' 730" N, 070° 08' 850" W` = `9.328833, -70.147500`, Boconó, TR; SRTM `1590 m` vs. `1586 m` etiqueta) y el paratipo `US 3503510` (`09° 23' 488" N, 070° 01' 654" W` = `9.391467, -70.027567`, PO) tenían GPS Garmin completo en la etiqueta física, pero GBIF los publicaba sin coordenadas.
2. **Estado erróneo en GBIF/Naturalis:** el holotipo de *Cypholoron convexum* (`L 0281450`) dice en GBIF/Naturalis `stateProvince="Barinas"`, pero la imagen de la etiqueta imprime literalmente **`Estado Tachira, ca 14 km south of San Cristobal, near Santa Ana`** (Mun. Córdoba, TA).
3. **Calificador `cf.` perdido en GBIF:** `US 2908716` (*Amalophyllon roezlii*) imprime `Amalophyllon ^cf. roezlii` (det. Boggan & Skog 2008), omitido en GBIF.
4. **Unidades de altitud mal convertidas en MNHN/GBIF:** `P00606341` (*Besleria ardens*, Funck & Schlim 116) imprime `3500 pds.` (y `BR0000005108329` `5000 pds`, *pieds* franceses ≈ 1.137–1.624 m) y `P00449411` (*Anguloa × ruckeri*, Funck & Schlim 1493) imprime `Hauteur 6000 -` (*pieds* ≈ 1.949 m); GBIF los publicaba como `3500 m` y `6000 m`.
5. **Transcripciones erróneas de colector y cultivo:** `BR0000032813418` (*Cyrtochilum examinans*) es del `HERBIER ALFRED COGNIAUX` (no colectado por Cogniaux); `L.1284615` (*Cyathea axillaris*) dice `Hb. Smith` (no `L. B. Smith`); `B 10 0243041` (*Begonia wageneriana*, mal transcrito `Wildpark bei Vatidam ?`) dice literalmente **`Augustin, Wildpark bei Potsdam`** (cultivada en Alemania); `P00410680` (*Encyclia hermentiana*) es cultivada en `Hort. Bot. PARISIENSIS`.
6. **Localidades truncadas recuperadas en imagen:** `US 2591546A` (*Callitriche hegelmaieriana*), `US 2541219` (*Piper canovillosum*) y `MO 366907` (*Anthurium alfcardozoi*, `Alrededor de El Refugio`).

---

## 2. Coordenadas descartadas por centroide o regla de calidad (y por cuál condición)

En total se descartaron **18 coordenadas** (14 en la auditoría de los 20 puntos actuales del portal → `correcciones.csv`, y 4 en los ejemplares de las 30 especies piloto → anotadas en `ejemplares.csv`):

| Bloque | Coordenadas descartadas | Desglose por condición (una coordenada puede incumplir varias) |
|---|---:|---|
| **20 puntos actuales del portal (`correcciones.csv`)** | **14** | **Condición a** (vacía / país / municipio / área amplia): `8` (`1144570629`, `1144570835`, `4153065933`, `4153068996`, `1563339113`, `4035439604`, `4533909948`, `2651335096`)<br>**Condición b** (misma coord. para localidades distintas): `6` (`1144570629`, `1144570835`, `4153065933`, `4153068996`, `2268778905`, `1257508395`)<br>**Condición c** (incertidumbre / error > 10 km): `4` (`2284213786`, `1260438160`, `4533909948`, `2651335096`)<br>**Condición d** (redondeada a 1° / 0,5°): `3` (`2452767909`, `1087632085`, `4035439604`)<br>**Condición e** (fuera de estado o altitud incompatible): `8` (`1144570629`, `1144570835`, `4153065933`, `2268778905`, `1260438160`, `2452767909`, `1087632085`, `4035439604`)<br>**Sospechosa `< 2 km` de centroide (confirmada mala):** `8` (`4` centroide país: CJBG×2, FSU×2; `1` estado: US Yurubí; `3` municipio: US Maracaibo, USF Caracas, MO Valdez) |
| **Ejemplares de las 30 especies piloto** | **4** | - `1265791886` (`F V0360980F`, *Piptadenia voronoffii*): `7.0758, -65.9119` — **condición a + centroide país** (localidad `'Venezuela'`).<br>- `1576158832` (`USF 50999`, *Elleanthus galipanensis*): `9.358, -62.518` — **condición e** (cae en Monagas, >480 km al ESE de Galipán, DF).<br>- `2250648751` (BOLD/GenBank `Riina 1274`, *Croton lagunillae*): `7.148325, -66.36492` — **condición a + e** (centroide país para Aragua).<br>- `1322834229` (`US 2583571`, *Cnidoscolus fimbriatus*): `09°08'14"N, 70°42'10"W` (en etiqueta de revisión 2008) — **condición c** (es el pueblo de La Puerta, a 15 km de la localidad real Salto La Nevera). |
| **Total descartadas** | **18** | |

*(Nota metodológica destacada: `CJBG` en `7.1225, -66.16944` con 94 registros y `FSU` en `7.120874, -66.178047` con 19 registros escaparon al umbral `MIN_REGISTROS = 100` de `scripts/coordenadas_relleno.py` y hoy figuran activos en `ocurrencias_gps.json` atribuyendo especies de Aragua y Monagas al estado Bolívar.)*

---

## 3. Puntos actuales del portal auditados que resultaron BUENOS (6 de 20)

Estos 6 puntos estaban a `< 2 km` del centroide geométrico de un estado o municipio, pero al comparar contra la etiqueta (imagen o duplicado exacto) corresponden a lugares concretos válidos:

1. **`1936316289` (`MA-01-00908118`, *Rhipsalis baccifera*, `10.23925, -66.374978`, MI):** a `0,495 km` del centroide de Miranda, pero la etiqueta dice `Estado miranda. Municipio Acevedo: Cacaotal 4,7 km al Sur de Caucagua, 1,3 km al Norte del río Tuy, sector Boca de Mendoza` (`26 m`, SRTM `41–102 m`), que cae justo allí. *(Imagen MA reseteó conexión mid-stream, ver sección 4.)*
2. **`4905648367` (`IVIC 32216`, *Ruellia simplex*, `10.523611, -66.93`, DF):** a `0,885 km` del centroide de DF, pero la etiqueta dice `Caracas. Lídice. Alrededores del Hospital Dr. Jesús Yerena` (`1043 m`, SRTM mediana `1022 m`), sitio exacto del hospital.
3. **`2284187956` (`US 2797826`, *Galphimia gracilis*, `10.2953, -67.7177`, CA):** a `1,942 km` del centroide del Mun. Diego Ibarra; imagen US leída confirma `Mariara` (Mocquerys 1893–94), pueblo concreto (~4 km de diámetro, ≤ 10 km; Nominatim `10.289, -67.709`, SRTM `436–921 m`). *(Se deja anotado como localidad urbana histórica en la frontera del umbral de 2 km.)*
4. **`1314805873` (`MPEG MG113130`, *Stachys fendleri*, `10.416667, -67.333333`, DF):** a `1,519 km` del centroide del Mun. Tovar (AR) y con localidad truncada a `Libertador` en MPEG, pero sus duplicados exactos `MO 1260281812` y `CAS 6546652412` (*Steyermark & Davidse 127899*) confirman `Departamento Libertador: selva nublada con Ceroxylon interruptum, a lo largo del camino Costa de Maya, noroeste de la Colonia Tovar`, que coincide con `10°25'N, 67°20'W` (Vargas, DF).
5. **`2517338371` (`Naturalis U.1124562`, *Attalea butyracea*, `9.83333, -68.41667`, CO):** a `1,642 km` del centroide del Mun. Lima Blanco y con localidad vacía y `0.0 m` en GBIF; al abrir la imagen de Naturalis, la etiqueta imprime literalmente `Estado Cojedes, along road from Tinaco to Valencia near sideroad to Macapo ... (aprox. 68°25' W; 9°50' N) altitude about 500 m`, concordante con el duplicado NY `1931318704` y con `lugares_obras.csv` (`Vallecito, al norte de Macapo`).
6. **`4905624181` (`IVIC 34`, *Distimake dissectus*, `11.108333, -63.866667`, NE):** a `0,208 km` del centroide del Mun. Antolín del Campo, pero la etiqueta dice `Alrededores de El Tirano y Cerro Tragaplata` (`200 m`), cuya ubicación verificada en `lugares_obras.csv` es `11.11, -63.87` (SRTM `22–266 m`).

---

## 4. Herbarios consultados y herbarios con bloqueos o limitaciones

| Herbario / Portal | Estado | Observación técnica |
|---|---|---|
| **París — MNHN (`P`)** (`science.mnhn.fr`, `mediaphoto.mnhn.fr`) | **Consultado (fichas + imágenes)** | `HTTP 200`, HTML abierto y fotos de alta resolución directas. |
| **Meise — Bélgica (`BR`)** (`botanicalcollections.be`) | **Consultado (fichas + imágenes)** | SPA Angular (`HTTP 200`); fichas e imágenes legibles en navegador. |
| **Smithsonian (`US`)** (`collections.nmnh.si.edu`, `ids.si.edu`) | **Consultado (API GBIF + imágenes)** | Los ARK (`n2t.net/ark:/65665/...`) redirigen a `collections.nmnh.si.edu/search/botany/` (`HTTP 200`, requiere JS y tarda ~40 s); las imágenes en `collections.nmnh.si.edu/media/?i=...` cargan rápido y en alta resolución. |
| **Naturalis (`L`, `U`, `WAG`)** (`data.biodiversitydata.nl`, `medialib.naturalis.nl`) | **Consultado (API JSON + imágenes)** | `HTTP 200`, API v2 abierta (también permite buscar ejemplares no presentes en el zip) e imágenes directas. |
| **JACQ — Viena (`WU`) y Berlín (`B`)** (`wu.jacq.org`, `herbarium.bgbm.org`, `image.bgbm.org`) | **Consultado (fichas + imágenes)** | `HTTP 200` abierto; excepción: los negativos antiguos de Berlín `ww2.bgbm.org/herbarium/images/FieldMuseum/4100.jpg` devolvieron `HTTP 404`. |
| **Missouri / Tropicos (`MO`)** (`tropicos.org`, `images.mobot.org`) | **Consultado parcial (imágenes)** | La ficha web es SPA JS (`HTTP 200`); `images.mobot.org` sirvió imágenes abiertas (`366907`, `306039` legibles; `100147507` en baja resolución `480×640`). |
| **Harvard (`AMES`, `A`, `GH`)** (`data.huh.harvard.edu`) | **Consultado (fichas)** | `HTTP 200`, HTML abierto. (Imágenes del lote 6 no abiertas por límite de cuota del navegador.) |
| **Symbiota (`ANSP/PH`, `CM`, `DEK`, `MIN`, `SD`)** | **Consultado (JSON + imágenes)** | `HTTP 200` abierto (`midatlanticherbaria.org`, `midwestherbaria.org`, `bellatlas.umn.edu`, `cch2.org`) e imágenes directas legibles. |
| **Múnich (`M`)**, **speciesLink (`USP-IB`, `UFMG`)**, **Florencia (`FI-GEN`)**, **USF**, **HIFP** | **Consultado (fichas / imágenes)** | `HTTP 200` abierto; `HIFP_021689.JPG` en baja resolución (`534×800 px`, texto pequeño ilegible). |
| **Kew (`K`)** (`specimens.kew.org`, `images.data.kew.org`) | **No accesible (bloqueado)** | `HTTP 403` + desafío **Cloudflare Turnstile** («Verifique que es un ser humano»); no se rodeó. |
| **Nueva York (`NY`)** (`sweetgum.nybg.org`) | **No accesible (bloqueado)** | `HTTP 403` (`NYBG security check`); no se rodeó. |
| **Río de Janeiro — JBRJ / REFLORA (`RB`)** (`reflora.jbrj.gov.br`) | **No accesible (bloqueado)** | Protegido por desafío **Anubis Proof-of-Work** anti-bot; no se rodeó. |
| **Ginebra (`G` / `CJBG`)** (`collections.geneve.ch`, `data.gbif.ch`) | **No accesible (SSL / DNS)** | `data.gbif.ch` sin DNS (`Errno 11001`); `collections.geneve.ch` falla verificación SSL (`self-signed certificate in certificate chain`). |
| **Madrid (`MA`)** (`assets.rjb.csic.es`) | **Fallo parcial de imagen** | `MA-01-00908118` sufrió `net::ERR_CONNECTION_RESET` en 3 intentos antes de cargar la zona inferior de la etiqueta. |
| **Herbarios venezolanos (`IVIC`, `VEN`, `MER`, `MY`, `PORT`)** | **Sin portal público directo** | `IVIC` solo aporta registros vía GBIF sin enlace web ni imagen; `MER` aparece solo vía duplicados en Tropicos. |
| **Lote 6 de imágenes (8 pliegos: `BR`×2, `P`×1, `U`×1, `USF`×1, `AMES`×3)** | **No abiertas en imagen** | Los subagentes de navegador agotaron cuota (`429 RESOURCE_EXHAUSTED`); esas filas quedaron en `ficha_museo` o `registro_gbif`, sin punto (o en `municipio` para *Cyathea axillaris*), y con aviso explícito en `nota`. |

---

## 5. Dudas abiertas (una por línea)

- `Amalophyllon roezlii` (`60452312-2`, `US 2908716`): único ejemplar venezolano en GBIF resultó ser `Amalophyllon cf. roezlii` en la imagen (Boggan & Skog 2008); excluido de `ejemplares.csv` — revisar si la especie tiene respaldo real en Venezuela o debe revisarse su presencia.
- `Croton lagunillae` (`77221317-1`, `FI-HCI-00247592`, Bernardi 500, Estanques, ME, 600 m): excluido de `ejemplares.csv` porque la etiqueta manuscrita leída en imagen imprime `Croton marcuzzianus Croizat.?` (determinación con interrogación y sin anotación de especialista); decidir si se incorpora con confianza media o queda fuera.
- `Croton lagunillae` (`77221317-1`, `F V0360235F` y `V0360236F`, Marcuzzi s.n., 1949): hallados en GBIF sin `countryCode=VE` y con localidad vacía en GBIF; requieren ver la imagen en Field Museum para confirmar si son los tipos de Lagunillas (ME).
- `Chamaecrista cultrifolia` (`54434-2`, `Davidse 4433` en MO `1259093388` y `Steyermark 88335` en U `2517410881`): los duplicados de ambas colectas en US/NY/F están determinados como *Chamaecrista diphylla*; además `RB00145061` cita `Steyermark 88355` (cuando `US 88355` es *Crotalaria stipularia*, probable errata de número por `88335`).
- `Steiractinia tachirensis` (`243700-2`, `US 2597198`, Aristeguieta 2542): el isótipo lleva una anotación posterior de revisión (`Steiractinia schlimii S.F.Blake`, Det. S. Díaz & C. Vélez 1989), mientras POWO mantiene *S. tachirensis* como aceptada.
- `Microchilus hyphaematicus` (`77235015-1`, `Fendler 2139` en `K001782236` y `AMES 00083223`/`00103130`): sin localidad en GBIF y portal de Kew bloqueado por Cloudflare (`403`); además `K001782237` registra `Pittier 5455` (probable errata por `Pittier 5955`).
- `Piptadenia voronoffii` (`514462-1`, `IVIC 35966` y `35995`, Laguna de Caparú, ME): GBIF declara altitud `1840 m` frente a ~`825 m` SRTM de Laguna de Caparú (probable errata de transcripción por `840 m`); quedaron en nivel `municipio` sin punto al no poder abrir la imagen.
- `Anthurium angustatum` (`84554-1`, `P00129680`/`P00129681`, Humboldt & Bonpland): la etiqueta cita `inter Rio Mataveni et rupem Aricagua (Prov. de la Nueva Guayana)`; Río Mataveni está en margen colombiana del Orinoco (Vichada) y no se puede confirmar estado actual venezolano sin revisar la ubicación histórica de «rupem Aricagua».
- `Peperomia pyrifolia` (`679589-1`, `P00669284`): la etiqueta física solo dice `AMÉRIQUE ÉQUATORIALE. no. 391.`; la localidad `prope coenobium Caripense` (Caripe, MO) solo consta en el protólogo (evidencia `pro`, no etiqueta).
- `Elaphoglossum scolopendrifolium` (`17105370-1`, `BR0000032272604`, Funck & Schlim 1590): el pliego físico lleva pegado `Acrostichum hybridum Bory` (sello H. Christ), pero el portal de Meise lo archiva como *E. scolopendrifolium* sin indicar determinador ni fecha.
- `US 2797826` (`2284187956`, *Galphimia gracilis*, Mocquerys 1893–94, `Mariara`): clasificado como bueno en el piloto porque Mariara es un pueblo concreto (≤ 10 km), pero está a `1,942 km` del centroide municipal de Diego Ibarra y US asigna esa misma coordenada a 76 ejemplares históricos de Mocquerys; confirmar con Claude Code si se mantiene o se baja a municipio.

---

## 6. Comprobación obligatoria previa a la entrega (reapertura de fuentes)

Ejecutada mediante `0_piloto/scripts/comprobar.py` (0 fallos sin red) y `0_piloto/scripts/15_reaudit_sources.py` (semilla `20261221`). **Resultado: 20/20 filas al azar coinciden (0 fallos) y 10/10 filas con nivel `punto` coinciden (0 fallos).**

### 6.1. Muestra de 20 filas al azar (`ejemplares.csv` + `correcciones.csv`)

| # | Archivo y fila | `gbif_id` | Especie | Nivel / tipo | Qué dice la fuente reabierta | ¿Coincide? |
|---:|---|---|---|---|---|---|
| 1 | `ejemplares.csv` #5 | `438682381` | *Peperomia pyrifolia* | `pais` (`imagen`) | `MNHN P00669284`, Bonpland & Humboldt; `loc='s.loc. [Nov. gen. sp. ...]'`, imagen física `AMÉRIQUE ÉQUATORIALE. no. 391.` (`HTTP 200`). | Sí |
| 2 | `ejemplares.csv` #45 | `2268947370` | *Epidendrum morilloi* | `estado` (`registro_gbif`) | `MER 101050368`, Morillo `#13854`, `st='Mérida'`, `loc='Margen de la carretera Mérida–Barinitas...'` (`HTTP 200`). | Sí |
| 3 | `ejemplares.csv` #6 | `437486979` | *Anguloa × ruckeri* | `estado` (`imagen`) | `MNHN P00449411`, Funck & Schlim `#1493`, `vloc='prov. de Merida'`, imagen `Hauteur 6000 -` (`HTTP 200`). | Sí |
| 4 | `correcciones.csv` #14 | `2651335096` | *Ruehssia macrophylla* | `correccion` | `MIN 174331`, `coord=10.997072, -63.91133`, `unc=14179.0`, `st='Nueva Esparta'`, `loc='Island of Margarita'` (`HTTP 200`). | Sí |
| 5 | `ejemplares.csv` #30 | `3342723312` | *Pitcairnia olivaestevae* | `pais` (`registro_gbif`) | `JBRJ RB01443698`, Esteva & Leme 7670, `st=''`, `loc='Sem local exato.'`. | Sí |
| 6 | `ejemplares.csv` #37 | `1261065251` | *Anthurium alfcardozoi* | `estado` (`imagen`) | `MO 366907`, Cardozo & Hidalgo `#1792`, `st='Aragua'`, imagen recupera `Alrededor de El Refugio` (`HTTP 200`). | Sí |
| 7 | `correcciones.csv` #13 | `4533909948` | *Diplazium expansum* | `correccion` | `DEK DEK000091211`, `coord=10.384666, -67.616901`, `unc=16429.0`, `st='Aragua'`, `loc='Henri Pittier National Park'` (`HTTP 200`). | Sí |
| 8 | `ejemplares.csv` #16 | `2514843202` | *Diplazium cultrifolium* | `pais` (`imagen`) | `Naturalis L.3540036`, `loc=''` en GBIF; imagen física `Venezuela / dupl.` (`HTTP 200`). | Sí |
| 9 | `ejemplares.csv` #17 | `4073096997` | *Elaphoglossum scolopendrifolium* | `estado` (`imagen`) | `MeiseBG BR0000032272604`, Funck & Schlim `#1590`, `loc='prov. de Mérida; Sr: Nevada'`, imagen `9000 pds` (`HTTP 200`). | Sí |
| 10 | `ejemplares.csv` #10 | `2515475044` | *Chamaecrista cultrifolia* | `punto` (`imagen`) | `Naturalis U.1300959`, Schulz & Rodríguez Poveda `#223`, `loc='Edo. Guarico, ±5km S. de Calabozo...'`; `st_pt=GU`, `mu_pt=Francisco de Miranda`, `cent2km=0`, `SRTM=81-130m`. | Sí |
| 11 | `correcciones.csv` #4 | `4153065933` | *Sporobolus cubensis* | `correccion` | `FSU 000075886`, `coord=7.120874, -66.178047`, `st=''`, `loc=''` (duplicados US/PAC confirman Monagas, Jusepín). | Sí |
| 12 | `correcciones.csv` #15 | `1257508395` | *Gnetum paniculatum* | `correccion` | `MO 100147507`, `coord=4.9, -67.566667`, `st='Amazonas'`, `loc='Río Sipapo, entre Raudal Caldero y Sta. Teresita. Municipio Autana.'` (`HTTP 200`). | Sí |
| 13 | `ejemplares.csv` #14 | `4073224868` | *Cyrtochilum examinans* | `pais` (`imagen`) | `MeiseBG BR0000032813418`, `loc='Caracas'`, imagen confirma `HERBIER ALFRED COGNIAUX` sin colector (`HTTP 200`). | Sí |
| 14 | `ejemplares.csv` #18 | `1317809778` | *Callitriche hegelmaieriana* | `punto` (`imagen`) | `US 2591546A`, Steyermark et al. `#103550`, `st='Lara'`; `st_pt=LA`, `mu_pt=Andrés Eloy Blanco`, `cent2km=0`, `SRTM=1498-2074m`. | Sí |
| 15 | `ejemplares.csv` #43 | `2423522168` | *Croton lagunillae* | `punto` (`registro_gbif`) | `MICH 1664749`, Laura Barreto `#100`, `st='Aragua-Miranda'`, `loc='Loma de Hierro'`; `st_pt=AR`, `mu_pt=Santos Michelena`, `cent2km=0`, `SRTM=765-1359m`. | Sí |
| 16 | `ejemplares.csv` #44 | `2513191876` | *Cypholoron convexum* | `punto` (`imagen`) | `Naturalis L 0281450`, Vogel `78 032`, GBIF `st='Barinas'` pero imagen imprime `Estado Tachira, ca 14 km south of San Cristobal, near Santa Ana`; `st_pt=TA`, `mu_pt=Córdoba`, `cent2km=0`, `SRTM=695-938m`. | Sí |
| 17 | `ejemplares.csv` #34 | `2273849842` | *Elleanthus galipanensis* | `municipio` (`registro_gbif`) | `NY 4070606`, Pittier `#9911`, `st='La Guaira'`, `loc='Boca de Tigre, Altos de Galipan'` (NYBG `HTTP 403`). | Sí |
| 18 | `ejemplares.csv` #35 | `2273849613` | *Elleanthus galipanensis* | `municipio` (`registro_gbif`) | `NY 4070607`, Allart `#100`, `loc='Los Venados, near Caracas'` (NYBG `HTTP 403`). | Sí |
| 19 | `ejemplares.csv` #15 | `4073111564` | *Diplazium cultrifolium* | `pais` (`registro_gbif`) | `MeiseBG BR0000032317831`, Martens `#221`, `loc='caracas'` (`HTTP 200`). | Sí |
| 20 | `ejemplares.csv` #41 | `1830991706` | *Cipuropsis asmussii* | `estado` (`imagen`) | `WU 0017182`, Speckmaier `s.n.`, `loc='Estado Aragua, Cerro Paujíl.'`, imagen `1200 m` (`HTTP 200`). | Sí |

### 6.2. Verificación exhaustiva de TODAS las filas con nivel `punto` (10/10)

| # | Fila `ejemplares.csv` | `gbif_id` | Especie | Origen coord. | Coord. (`±m`) | Validación fuente + polígonos + centroides + SRTM | ¿Coincide? |
|---:|---|---|---|---|---|---|---|
| 1 | #3 | `1839374243` | *Besleria ardens* | `georreferenciada` | `10.560469, -66.875796` (`±4000`) | `BR0000005108329` (imagen: `Galipan`, `5000 pds` ≈ 1624 m); `st=DF`, `mu=Vargas`, `cent2km=0`, `SRTM=1105-2139m`. | Sí |
| 2 | #10 | `2515475044` | *Chamaecrista cultrifolia* | `georreferenciada` | `8.933333, -67.416667` (`±5000`) | `U.1300959` (imagen: `±5 km S. de Calabozo, cerca Estac. Biol. de los Llanos`); `lugares_obras.csv`, `st=GU`, `mu=Francisco de Miranda`, `cent2km=0`, `SRTM=81-130m`. | Sí |
| 3 | #18 | `1317809778` | *Callitriche hegelmaieriana* | `georreferenciada` | `9.7072, -69.5956` (`±6000`) | `US 2591546A` (imagen: `El Blanquito, PN Yacambú, 1750-1800 m`); clúster GBIF (22 regs.), `st=LA`, `mu=Andrés Eloy Blanco`, `cent2km=0`, `SRTM=1498-2074m`. | Sí |
| 4 | #27 | `1322624747` | *Pitcairnia olivaestevae* | `etiqueta` | `9.328833, -70.1475` (`±500`) | `US 3503514` (imagen imprime `09° 19' 730" N, 070° 08' 850" W, 1586 m`); `st=TR`, `mu=Boconó`, `cent2km=0`, `SRTM=1359-1883m` (mediana `1590 m`). | Sí |
| 5 | #28 | `2625842593` | *Pitcairnia olivaestevae* | `etiqueta` | `9.391467, -70.027567` (`±500`) | `US 3503510` (imagen imprime `09° 23' 488" N, 070° 01' 654" W, 429 m`); `st=PO`, `mu=''`, `cent2km=0`, `SRTM≈800m` (confianza `media`). | Sí |
| 6 | #29 | `2625878711` | *Pitcairnia olivaestevae* | `georreferenciada` | `9.356334, -69.985611` (`±6000`) | `US 3503512` (imagen: `near Biscucuy, Portuguesa State`); Nominatim, `st=PO`, `mu=Sucre`, `cent2km=0`, `SRTM=485-742m`. | Sí |
| 7 | #32 | `2268960847` | *Zanthoxylum magnifasciculatum* | `georreferenciada` | `10.365, -67.66694` (`±3000`) | `L/Tropicos 101067341` (`por debajo del Pico Guacamayo, 1680 m`); `ubicacion_obras.csv`, `st=AR`, `mu=Ocumare de La Costa de Oro`, `cent2km=0`, `SRTM=1094-1905m`. | Sí |
| 8 | #36 | `1998523060` | *Elleanthus galipanensis* | `georreferenciada` | `10.560469, -66.875796` (`±4000`) | `AMES 00099032` (ficha HUH: `Around Galipán, near the crest of Cerro de Avila, 2100 m`); Nominatim, `st=DF`, `mu=Vargas`, `cent2km=0`, `SRTM=1105-2139m`. | Sí |
| 9 | #43 | `2423522168` | *Croton lagunillae* | `museo` | `10.147222, -67.149167` (`±3000`) | `MICH 1664749` (`Loma de Hierro`, det. P. E. Berry 2019); `st=AR`, `mu=Santos Michelena`, `cent2km=0`, `SRTM=765-1359m`. | Sí |
| 10 | #44 | `2513191876` | *Cypholoron convexum* | `georreferenciada` | `7.63878, -72.282149` (`±5000`) | `L 0281450` (imagen: `Estado Tachira, ca 14 km south of San Cristobal, near Santa Ana`); Nominatim, `st=TA`, `mu=Córdoba`, `cent2km=0`, `SRTM=695-938m`. | Sí |

---

*Piloto detenido aquí a la espera de la revisión de Claude Code antes de iniciar la Fase 1.*
