# Tarea 8 — `tipos_nivel2`: verificación de los 17 ejemplares tipo del nivel de respaldo 3

**Fecha:** 2026-12-19  
**Ámbito:** Los 17 ejemplares marcados como `ejemplar_tipo_venezuela` en `auditoria_2026-12-18/C_herbarios_identificaciones/propuestas.csv` (especies del nivel de respaldo 3).  
**Entregables:**
- `protologos_tipos.csv` — 13 filas en el formato exacto de `data-curacion/protologos_ubicacion.csv`, exclusivamente de protólogos **leídos** en acceso abierto (`4` tipos/síntipos venezolanos que pueden subir la especie a nivel 2 + `9` protólogos con tipo fuera de Venezuela en `fuera_de_venezuela`). **0 advertencias** en `scripts/citas.revisar()`.
- `evaluacion_17_tipos.csv` — evaluación completa de los 17 registros (incluyendo los 4 cuyos protólogos no están disponibles en abierto y el diagnóstico taxonómico exacto de cada error de herbario o de emparejamiento en GBIF).
- `pdfs_abiertos/` — los dos PDF de acceso abierto descargados del repositorio de Naturalis (*Blumea* 50(1): 33–40 y 41–60, 2005).

---

## 1. Resumen ejecutivo

De los **17 ejemplares tipo** señalados en la Fase C para especies del nivel de respaldo 3:

| Categoría | N | Especies |
|---|---:|---|
| **Suben a nivel 2** (protólogo leído en abierto, tipo o síntipo en Venezuela del nombre aceptado o de un sinónimo WCVP) | **4** | *Nectandra moritziana* (`AR`), *Huperzia affinis* (`DF?`), *Palicourea vagans* (sin estado), *Pteris lechleri* (sin estado; vía sinónimo *Pteris obscura* Mett.) |
| **No suben — tipo fuera de Venezuela** (protólogo leído en abierto; la localidad del tipo está en otro país) | **9** | *Acalypha membranacea* (Cuba), *Astrocasia jacobinensis* (Brasil), *Cremastosperma stenophyllum* (Ecuador), *Dioscorea monadelpha* / *D. friesii* (Bolivia), *Mendoncia orbicularis* (Ecuador), *Miconia inconspicua* (Brasil), *Polylepis ochreata* (Ecuador), *Terminalia corrugata* (Brasil), *Triolena spicata* (Colombia) |
| **No suben — error de curación o emparejamiento; protólogo cerrado o no disponible en abierto** (no se añaden a `protologos_tipos.csv` por no haberse leído) | **4** | *Anthodiscus klugii* (INPA 1995 vs. protólogo 1971), *Miconia ellsworthii* (ejemplar es síntipo de *Calophysa testiculata* = *Miconia neopilosa*, no de *Clidemia killipii*), *Passiflora pamplonensis* (WCVP: Colombia, Santander; tomo 17 Bot. 1873 no hallado en IA), *Philodendron meraense* (etiqueta MO 363720 dice *P. maraense*, nombre inédito de Zulia) |
| **Total** | **17** | |

---

## 2. Las 4 especies que pueden subir de nivel 3 a nivel 2

1. ***Nectandra moritziana* Klotzsch ex Nees (`466780-1`) — estado `AR`**  
   - **Protólogo leído:** Nees von Esenbeck (1848), *Linnaea* 21: 503–504 (Internet Archive `mobot31753002428503`, imagen de p. 504 verificada directamente).  
   - **Texto impreso (p. 504):** *«Colonie Tovar in Columbien. Moritz n. 908.— Quina incolis.»*  
   - **Hallazgo:** WCVP/POWO registra esta especie solo en Colombia debido al uso alemán decimonónico de *«in Columbien»*, pero Colonia Tovar pertenece al estado **Aragua (Venezuela)** (`AR`). Es un tipo legítimo venezolano del nombre aceptado.
2. ***Huperzia affinis* Trevis. (`77120504-1`) — estado `DF?`**  
   - **Protólogo leído:** Greville & Hooker (1831), *Bot. Misc.* 2: 364 (Internet Archive `mobot31753002221502`), protólogo del sinónimo reemplazado *Lycopodium affine* Hook. & Grev. (nom. illeg., non Bory 1804).  
   - **Texto impreso (p. 364):** *«Hab. Mountain of Pichincha, in Peru [Ecuador]. Professor W. Jameson. Caraccas. Mr. Parker.»*  
   - **Nota de estado:** La obra imprime únicamente *«Caraccas»* (que en 1828–1831 podía referirse a la ciudad o a la antigua provincia de Caracas); siguiendo la regla de dudas, se registra **`DF?`**.
3. ***Palicourea vagans* Wernham (`181253-2`) — sin estado**  
   - **Protólogo leído:** Wernham (1917), *J. Bot.* 55: 281–282 (Internet Archive `journalofbotanyb55trim`).  
   - **Texto impreso (p. 282):** *«Colombia: Mt. Quindio, 7800 ft., Triana 131 (1666)! Venezuela: Funck & Schlim 1296!»*  
   - **Nota:** No imprime estado (`estados` vacío). Queda pendiente revisar la imagen física de `BM000058157` (el servidor de medios de NHMUK devolvió HTTP 502 durante esta sesión) para verificar si la etiqueta de *Funck & Schlim 1296* indica una localidad más precisa (y descartar que fuera de Pamplona, Colombia).
4. ***Pteris lechleri* Mett. (`17213840-1`) — sin estado**  
   - **Protólogo leído:** Kuhn (1869), *Reliquiae Mettenianae*, *Linnaea* 36: 90–91 (Internet Archive `mobot31753002428644`, imagen de p. 91 verificada directamente), protólogo de ***Pteris obscura* Mett.**, sinónimo aceptado de *Pteris lechleri* Mett. en la WCVP.  
   - **Texto impreso (p. 91):** *«Venezuela (Funk et Schlim. n. 599.).»*  
   - **Nota:** El tipo de *Pteris lechleri* s. str. es peruano (*Lechler 2533*), pero el tipo de su sinónimo heterotípico *Pteris obscura* Mett. está impreso explícitamente en Venezuela (sin estado).

---

## 3. Diagnóstico de los 13 casos que NO suben de nivel (errores detectados)

La inspección de los registros verbatim de GBIF, las API de NHMUK y los protólogos originales reveló **cuatro patrones sistemáticos de falsos tipos venezolanos** en las bases de datos:

1. **Ejemplar tipo de OTRA especie venezolana aceptada, archivado o mal emparejado bajo la especie de nivel 3 (8 casos):**
   - ***Cremastosperma stenophyllum* (`4603433662`, `INBIO:PORT:46232`):** *Díaz & Niño 231* (Río Morón, Carabobo) es isotipo de ***Cremastosperma venezuelanum* Pirie** (*Blumea* 50: 34–36, 2005, `77065679-1`; la propia referencia en GBIF cita *Blumea* 50(1): 34–36). *C. stenophyllum* (pp. 56–58) es endémica de Ecuador (*Knapp & Mallet 6159*).
   - ***Astrocasia jacobinensis* (`1042660692`, `INPA 160345`):** *Steyermark & Luteyn 129816* (Cerro de la Neblina, Amazonas) es isotipo de ***Phyllanthus jablonskianus* Steyerm. & Luteyn** (*Ann. Missouri Bot. Gard.* 71: 317, 1984, `282767-2`), mal transcrito en INPA como *Phyllanthus jacobinensis* Müll.Arg. (especie de Bahia, Brasil, *Blanchet 3291*), además con el colector sustituido por «Mike Hopkins».
   - ***Mendoncia orbicularis* (`1056411355`, `NHMUK BM000992426`):** *Spruce 3285* (Casiquiare/Vasiva/Pacimoni) es tipo de ***Mendoncia obovata* Lindau** (*Bull. Herb. Boissier* 5: 646–647, 1897, `157182-2`), especie distinta y aceptada en WCVP (y mantenida aparte por el propio Turrill 1919 en p. 424). El tipo de *M. orbicularis* Turrill (p. 423) es de Ecuador (*Spruce 6213*, Chimborazo, 923 m).
   - ***Miconia ellsworthii* (`1057158387`, `NHMUK BM001008306`):** *Moritz 945* (Andes de Mérida) tiene nombre verbatim `Clidemia killipii var. testiculata (Triana) L.Uribe` y es síntipo de ***Calophysa testiculata* Triana** (*Trans. Linn. Soc. London* 28: 140, 1871 publ. 1872), sinónimo en WCVP de ***Miconia neopilosa* (`77207921-1`)**, no de *Miconia ellsworthii* (`77207777-1`, basiónimo *Clidemia killipii* Gleason, Colombia). GBIF descartó el rango varietal (`TAXON_MATCH_HIGHERRANK`).
   - ***Miconia inconspicua* (`1144572040`, `CJBG G00319557`):** *Spruce [3222]* (Esmeralda, Amazonas) está identificado como *Acanthella conferta* Cogn. (*Fl. Bras.* 14(4): 6–7, 1886; *Unplaced* en WCVP, basado en *Melastoma confertum* Vell. = ***Acanthella sprucei* Hook.f., `323188-2`**). GBIF lo confundió con *Miconia conferta* Cogn. (= *M. inconspicua* Miq., Minas Gerais, Brasil, *Regnell II. 110*).
   - ***Polylepis ochreata* (`1057469435`, `NHMUK BM000602017`):** *Moritz 1120* (Páramo de la Culata, Mérida) es isotipo de ***Polylepis hypargyrea* Bitter** (*Bot. Jahrb. Syst.* 45: 600–601, 1911), sinónimo en WCVP de ***Polylepis sericea* Wedd. (`310983-2`)**, no de *P. ochreata* (basiónimo *Acaena ochreata* Wedd., *Chlor. Andina* 2: 240, 1861: Ecuador, Pichincha, *Jameson 73*).
   - ***Terminalia corrugata* (`1144607169`, `CJBG G00177915`):** *Spruce 3453* (Casiquiare/Vasiva/Pacimoni) lleva en el verbatim de GBIF `typifiedName = Buchenavia reticulata Eichler` (*Flora* 49: 166, 1866), sinónimo en WCVP de ***Terminalia pulcherrima* (`77164580-1`)**. Tanto *Buchenavia corrugata* Ducke (Pará) como *B. tomentosa* Eichler (Bahia/Minas Gerais) son brasileñas.
   - ***Acalypha membranacea* (`1144570642`, `CJBG G00324464`):** *Fendler [1260]* (Colonia Tovar, Biscaina) es síntipo de ***Acalypha schiedeana* var. *latifolia* Müll.Arg.** (*Prodr.* 15(2): 832, 1866 = ***Acalypha schiedeana*, `1501-2`**), redeterminado por Levin (2005) como *A. membranacea* conservando `typeStatus = Syntype`. El tipo de *A. membranacea* A.Rich. (*Hist. Fis. Cuba* 11: 204–205, 1850) es de Cuba (*Ramón de la Sagra*).
2. **Etiqueta `typeStatus` heredada tras redeterminación (1 caso):**
   - ***Dioscorea monadelpha* (`1057615494`, `NHMUK BM000938038`):** *Dioscorea friesii* R.Knuth (*Repert. Spec. Nov. Regni Veg.* 21: 77, 1925) tiene como tipo *R. E. Fries 1543* (Tatarenda, Chaco, Bolivia), no *Spruce 3083* (San Carlos de Río Negro, Amazonas).
3. **Emparejamiento ortográfico erróneo en GBIF con nombre manuscrito inédito (1 caso):**
   - ***Philodendron meraense* (`1261061966`, `MO 363720`):** La imagen directa de `MO 3320666` (`imagenes_verificacion/MO363720_Philodendron.jpg`) muestra la anotación manuscrita *«Philodendron maraense Croat, det. Thomas Croat, 2019»* (Distrito Mara, Zulia), nombre inédito ausente en WCVP e IPNI que GBIF emparejó erróneamente con *P. meraense* Croat (*Webbia* 74: 221, 2019, Ecuador).
4. **Error de país en NHMUK o error cronológico/curatorial en INPA (3 casos):**
   - ***Triolena spicata* (`1056554272`, `NHMUK BM000953990`):** El protólogo de *Diolena spicata* Triana (*Trans. Linn. Soc. London* 28: 81, 1871) indica *«In montibus prov. Chocoensis Novo-Granatensium, ad alt. 600 ped. (Triana n. 3869)»* (Chocó, Colombia), pero NHMUK asignó `Venezuela`.
   - ***Passiflora pamplonensis* (`1056176104`, `NHMUK BM000601937`):** *Funck & Schlim 1385*; WCVP sitúa la especie en Colombia (Santander) y NHMUK usa el centroide genérico de Venezuela (`7,1224 / -66,1696`) sin localidad. El tomo 17 (Botanique, 1873) de *Ann. Sci. Nat.* no estaba disponible en abierto en IA, por lo que no se incluye fila en `protologos_tipos.csv`.
   - ***Anthodiscus klugii* (`1042545095`, `INPA 215495`):** Colectado en abril de **1995** en Boca Nichare (Bolívar), 24 años después de la publicación de *A. klugii* (*Brittonia* 23: 443, 1971; obra cerrada no leída). Además, INPA sustituyó el colector por «Mike Hopkins #397» (en MO, la colecta #397 de Boca Nichare es *Knab-Vispo & Rodríguez 397*).

---

## 4. Auditoría obligatoria de verificación en la fuente original (17 / 17 filas)

Al ser 17 filas (< 20), se reabrió la fuente original de **todas las 17 filas** (100 %) mediante `scripts/31_build_and_audit_tarea8.py` e inspección visual de las imágenes descargadas. **Resultado: 17 / 17 coinciden (0 fallos).**

| Fila | Especie | Fuente reabierta | Qué dice la fuente | ¿Coincide? |
|---|---|---|---|---|
| 1 | *Nectandra moritziana* | IA `mobot31753002428503` (OCR + imagen p. 504) | «Colonie Tovar in Columbien. Moritz n. 908.— Quina incolis.» | **Sí** |
| 2 | *Huperzia affinis* | IA `mobot31753002221502` (p. 364) | «2, L. affine. Hook. et Grev. ... Hab. Mountain of Pichincha, in Peru. Professor W. Jameson. Caraccas. Mr. Parker.» (autores del artículo: R. K. Greville & Wm. J. Hooker) | **Sí** |
| 3 | *Palicourea vagans* | IA `journalofbotanyb55trim` (pp. 281–282) | «Palicourea vagans, sp. nov. ... Colombia: Mt. Quindio, 7800 ft., Triana 131 (1666)! Venezuela: Funck & Schlim 1296!» | **Sí** |
| 4 | *Pteris lechleri* (*P. obscura*) | IA `mobot31753002428644` (OCR p. 90 + imagen p. 91) | «Pteris obscura Mett. ... Venezuela (Funk et Schlim. n. 599.).» (WCVP: sinónimo de *P. lechleri*) | **Sí** |
| 5 | *Acalypha membranacea* | IA `mobot31753000317229` (pp. 204–205) + `mobot31753003013312` (p. 832) | *A. membranacea*: «Crescit in insula Cuba. (Ramon de la Sagra.)»; *A. schiedeana* var. *latifolia*: «in Venezuela ad Biscayna altitud. 3200 ped. (Fendler n. 1260!)» | **Sí** |
| 6 | *Anthodiscus klugii* | GBIF verbatim `1042545095` | `eventDate = 1995-04`, `catalogNumber = 215495`, `typeStatus = Isótipo`, `recordedBy = Mike Hopkins` (24 años posterior a 1971) | **Sí** |
| 7 | *Astrocasia jacobinensis* | IA `linnaea32unse` (p. 6) + IA `mobot31753003566384` (p. 317) | *P. jacobinensis*: «In Brasiliae provincia Bahiensi prope "Jacobine" (Blanchet n. 3291!)»; *P. jablonskianus*: «Steyermark 129816» (Cerro de la Neblina, Amazonas) | **Sí** |
| 8 | *Cremastosperma stenophyllum* | PDF `Pirie_2005_Blumea_50_41_60_stenophyllum.pdf` (pp. 56–58) + `Pirie_2005_Blumea_50_33_40_venezuelanum.pdf` (pp. 34–36) | *C. stenophyllum*: Ecuador (Pichincha, *Knapp & Mallet 6159*, y Bolívar); *C. venezuelanum*: «Typus: Diaz & Niño 231 (holo U; iso NY), Venezuela, Carabobo, Autonomo Mora, Watershed of Morón river, 3 May 1991» | **Sí** |
| 9 | *Dioscorea monadelpha* (*D. friesii*) | IA `repertoriumspecbd21` (p. 77) | «2. Dioscorea Friesii R. Knuth, spec. nov. ... Bolivia: Chaco, Tatarenda (Fries a. 1902 no. 1543 ♂ — Typus in herb. Holm.!)» | **Sí** |
| 10 | *Mendoncia orbicularis* | IA `mobot31753002257217` (imágenes pp. 407, 423, 424) + IA `bulletindelherbi05herb` (pp. 646–647) | *M. orbicularis* (p. 423): «Ecuador. At the foot of Mt. Chimborazo, 923 m., fl. July, Spruce 6213.»; *M. obovata* (p. 424 y Lindau p. 647): «Ad flumina Casiquiari, Vasiva et Pacimoni (Spruce n. 3285).» | **Sí** |
| 11 | *Miconia ellsworthii* (*Calophysa testiculata*) | IA `mobot31753002271572` (p. 140) + NHMUK API `BM001008306` | *Calophysa testiculata* Triana: «Andibus Bogotensibus ... (Triana); pariter in ... Andium Meridensium (Moritz n. [945])» (= *Miconia neopilosa* en WCVP) | **Sí** |
| 12 | *Miconia inconspicua* | IA `mobot31753002548839` (pp. 542–543) + IA `mobot31753002771480` (pp. 6–7) | *M. inconspicua* Miq.: *Plantae Regnellianae* (Caldas, Minas Gerais, Brasil, *II. 110*); *Acanthella conferta* Cogn.: «prope Esmeralda ad flumen Orinoco: Spruce n. 3222» (= *Acanthella sprucei*) | **Sí** |
| 13 | *Passiflora pamplonensis* | WCVP `wcvp (3).zip` + GBIF verbatim `1056176104` | WCVP: `Colombia (Santander)`, `Ann. Sci. Nat., Bot., sér. 5, 17: 137 (1873)`; NHMUK sin localidad y con centroide genérico de Venezuela; protólogo no hallado en IA | **Sí** |
| 14 | *Philodendron meraense* | Imagen directa `MO 3320666` (`Tropicos 363720`) + GBIF verbatim `1261061966` | Etiqueta manuscrita: «Philodendron maraense Croat, det. Thomas Croat, 2019», «ESTADO ZULIA: Distrito Mara ... Steyermark, Davidse & Stoddart #122927» | **Sí** |
| 15 | *Polylepis ochreata* | IA `mobot31753002679485` (p. 240) + IA `mobot31753002221072` (pp. 600–601) | *Acaena ochreata*: «Équateur : sur le versant occidental du Pichincha, h. 3600 m. (Jameson, exsicc., ann. 1856, n. 73)»; *Polylepis hypargyrea*: «Venezuela occidentalis ... Sierra nevada, Páramo de la Culata ... Moritz n. 1120» (= *P. sericea*) | **Sí** |
| 16 | *Terminalia corrugata* | IA `archivosdojardim34jard` (p. 150) + IA `mobot31753002307137` (p. 166) + GBIF verbatim `1144607169` | *B. corrugata*: «Serra Pontada ... civitatis Pará»; *B. tomentosa*: «prov. Bahiae et Minarum Generalium»; `G00177915`: `typifiedName = Buchenavia reticulata Eichler` (*Spruce 3453*, = *Terminalia pulcherrima*) | **Sí** |
| 17 | *Triolena spicata* | IA `mobot31753002271572` (p. 81) | «2. D. SPICATA, sp. n. ... In montibus prov. Chocoensis Novo-Granatensium, ad alt. 600 ped. (Triana n. 3869).» | **Sí** |

---

## 5. Dudas / notas para el autor y Claude Code

1. **Integración de `protologos_tipos.csv`:** Las primeras **4 filas** (*Nectandra moritziana*, *Huperzia affinis*, *Palicourea vagans*, *Pteris lechleri*) pueden integrarse para respaldar la presencia en Venezuela (nivel 2). Las otras **9 filas** llevan `fuera_de_venezuela` lleno (mismo formato que las filas análogas de `data-curacion/protologos_ubicacion.csv`) como documentación negativa verificada.
2. **Especies candidatas a revisión de nivel 3 / exclusión:** Los hallazgos muestran que *Cremastosperma stenophyllum*, *Astrocasia jacobinensis*, *Philodendron meraense*, *Triolena spicata* y *Miconia inconspicua* entraron a la lista de tipos venezolanos por errores de transcripción, emparejamiento o país en GBIF/INPA/INBIO/NHMUK; conviene revisar si tienen otros ejemplares legítimos en Venezuela.
3. **Verificación pendiente cuando el servidor de medios de NHMUK se recupere:** La etiqueta física de `BM000058157` (*Palicourea vagans*, *Funck & Schlim 1296*) no pudo descargarse hoy (HTTP 502 en `data.nhm.ac.uk/media/`). El protólogo (Wernham 1917, p. 282) sí imprime explícitamente *«Venezuela: Funck & Schlim 1296!»*.
