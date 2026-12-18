# Ficha de obra: `margarita_coche_johnston_1909`

- **Archivo PDF:** `data-fuentes/biblioteca_referencia/literatura_cientifica_ve/Johnston_1909_Flora_Margarita_Coche.pdf` (196 páginas; descargado de Internet Archive).
- **Relación de páginas:** `impresa = PDF + 156` (la portada de texto «p. 163» corresponde a PDF p. 7; el catálogo de Margarita cubre pp. 177-269 impresas = PDF pp. 21-113; el catálogo de Coche cubre pp. 291-293 impresas = PDF pp. 135-137).

## Cita completa (estilo *Acta Botanica Venezuelica*)

> Johnston, J.R. 1909. Flora of the islands of Margarita and Coche, Venezuela. *Proc. Boston Soc. Nat. Hist.* 34(7): 163-312.

- **Fuente de los datos bibliográficos:** portada original y primera página del artículo en el PDF (PDF pp. 5 y 7: *Proceedings of the Boston Society of Natural History, Vol. 34, No. 7, p. 163-312, pl. 23-30. Contributions from the Gray Herbarium of Harvard University. New Series.—No. XXXVII. By John Robert Johnston, M.S. June, 1909*). Cita verificada con `scripts/citas.py` (`revisar() == []`).

## Estados

- **NE** (Nueva Esparta: islas de Margarita y Coche). Todas las filas llevan `NE` en la columna `estados`.

## Altitud del área de estudio

- **Margarita (sector oriental, macizo de San Juan / actual cerro Copey):** «The mountains of the eastern end rise to an altitude of 795 meters» (p. 168, PDF p. 12). Para el sector occidental (Macanao), el autor recoge referencia enciclopédica: «According to encyclopedias, the mountain peak of this end is 60 meters higher than that of the eastern end» (p. 173, PDF p. 17).
- **Coche:** «gravel and stony cliffs rise abruptly to the height of twenty-five or thirty meters. From the top of the cliffs the inland surface does not rise over thirty meters higher» (p. 289, PDF p. 133; es decir, 0-60 m aprox.).
- En el CSV, `alt_min` y `alt_max` solo se rellenan cuando el asiento de la especie imprime una cota explícita para esa localidad (203 filas con cota impresa, p. ej. `San Juan Mt., alt. 600 m.`, `Juan Griego trail, alt. 450 m.`, `alt. 300-600 m.`).

## Coordenadas impresas

- «Located about eleven degrees north, and sixty-four degrees west, Margarita is sixty-seven kilometers long and thirty-two wide» (p. 168, PDF p. 12). La obra no imprime coordenadas con minutos ni segundos; incluye mapas al final del volumen (láminas 23-30).

## Lugares de la columna `lugar`

Cada fila representa una combinación `(especie, lugar)` tomada del catálogo de Margarita (PDF pp. 21-113) o del catálogo de Coche (PDF pp. 135-137). No se transcriben las localidades de tierra firme venezolana («Venezuela: ...») ni de Puerto Rico que Johnston cita solo como distribución adicional.

| `lugar` | Descripción en la obra | Página (impresa / PDF) | Filas |
| :--- | :--- | :--- | ---: |
| `el_valle` | El Valle (valle principal al sur del macizo de San Juan, incl. *El Valle, River trail* y jardines del poblado; reservorio a 50 m) | pp. 169-171 / PDF pp. 13-15 | 305 |
| `santa_ana` | Santa Ana (localidad de las colecciones de A. Ernst en mayo de 1873) | p. 175 / PDF p. 19 | 153 |
| `san_juan_mt` | San Juan Mountain (macizo central oriental, actual cerro Copey; bosques densos >400 m y cima expuesta a 650-795 m) | pp. 168-170 / PDF pp. 12-14 | 91 |
| `juan_griego_trail` | Sendero de montaña hacia Juan Griego (*Juan Griego trail*, principalmente 300-500 m) | pp. 178-269 / PDF pp. 22-113 | 76 |
| `juan_griego` | Juan Griego (poblado costero, llanura y laguna salobre a una milla tierra adentro; colectas de Ernst y Johnston) | pp. 172, 175 / PDF pp. 16, 19 | 66 |
| `coche` | Isla de Coche (isla desértica 11 km al sur de Margarita; colectas de Johnston y Blakeslee el 5 de agosto de 1903 en San Pedro y alrededores) | pp. 288-293 / PDF pp. 132-137 | 37 |
| `margarita` | Isla de Margarita sin localidad interna especificada (p. ej. citas generales de Ernst o Urban, especies cultivadas sin aldea concreta o ejemplares de Margarita sin sitio) | pp. 177-269 / PDF pp. 21-113 | 24 |
| `asuncion` | Valle de La Asunción (valle abierto al NE del macizo; colectas de Ernst y Johnston) | pp. 169, 171 / PDF pp. 13, 15 | 23 |
| `south_hill` | South Hill (estribación meridional entre San Antonio y El Valle) | pp. 169, 171 / PDF pp. 13, 15 | 20 |
| `rio_asuncion` | Río Asunción (cabecera húmeda del valle de La Asunción, 450-500 m, con seis quebradas permanentes) | pp. 169-170 / PDF pp. 13-14 | 15 |
| `punta_moreno` | Punta Moreno (costa oriental cerca de Porlamar, con pequeña laguna costera) | p. 172 / PDF p. 16 | 12 |
| `punta_mosquito` | Punta Mosquito (costa sur, manglares y llanura arenosa) | p. 172 / PDF p. 16 | 10 |
| `north_hill` | North Hill (estribación septentrional que encierra parcialmente El Valle) | pp. 169, 171 / PDF pp. 13, 15 | 7 |
| `tacarigua` | Valle de Tacarigua (al NO de La Asunción, con el río Blanco) | pp. 169-170 / PDF pp. 13-14 | 7 |
| `porlamar` | Porlamar (costa SE, camino entre El Valle y Porlamar) | pp. 169, 171 / PDF pp. 13, 15 | 6 |
| `laguna_chica` | Laguna Chica (laguna bordeada de manglar en Punta Mosquito, ~6 km de largo) | p. 172 / PDF p. 16 | 5 |
| `san_juan` | Valle / poblado de San Juan (vertiente norte opuesta a El Valle, cauce seco; distinto de `san_juan_mt`) | pp. 169-170 / PDF pp. 13-14 | 5 |
| `bat_cave` | Bat Cave Peak / Bat Cave (cerro árido con cavernas de murciélagos) | pp. 171-172 / PDF pp. 15-16 | 4 |
| `san_antonio` | Valle / llanura de San Antonio (al sur de South Hill) | pp. 169, 172 / PDF pp. 13, 16 | 4 |
| `punta_piedras` | Punta Piedras (laguna costera y manglar en el extremo sur-occidental del sector oriental) | p. 172 / PDF p. 16 | 2 |
| `peilar` | Peilar [El Pilar / Los Robles] (excursión de 1903 citada en p. 175) | p. 175 / PDF p. 19 | 1 |

## Total de especies declarado vs. transcrito

- **Total declarado por la obra:**
  - **Margarita + Coche / Margarita:** en la p. 286 (PDF p. 130) Johnston resume la flora de Margarita en **644 especies** (40 cultivadas + 66 cosmopolitas + 419 de América tropical + 37 limitadas a las Antillas + 82 limitadas a Sudamérica) en **398 géneros y 98 familias** (p. 287, PDF p. 131). En la p. 284 (PDF p. 128), sin embargo, el propio autor habla de **634 plantas** de Margarita y Coche (590 silvestres + 40 cultivadas —aritmética interna inconsistente de la obra—).
  - **Coche:** en la p. 291 (PDF p. 135) declara **37 especies**, **33 géneros**, **21 familias** y **2 especies endémicas** (*Argithamnia cochensis* y *Pavonia cochensis*).
- **Total transcrito en `margarita_coche_johnston_1909.csv`:**
  - **873 filas** en total: **836 filas** procedentes del catálogo de Margarita (PDF pp. 21-113) + **37 filas** procedentes del catálogo de Coche (PDF pp. 135-137).
  - **Catálogo de Margarita:** **629 asientos taxonómicos** en **103 familias** (5 familias de Pteridophyta + 98 familias de Spermatophyta, lo que explica el «98 families» de la p. 287). Incluyen 605 taxones con epíteto y 24 asientos determinados solo a género (`sp.`) o familia (`Euphorbiacea aff. Actinostemon`, `Euphorbiacea aff. Argithamnia`, PDF p. 75). Se omitió únicamente la nota vernácula *Palma Carana* (p. 193, PDF p. 37), donde Ernst cita una palma estéril sin nombre científico aceptado que Johnston sugiere podría ser *Acrocomia sclerocarpa* (ya listada en esa página) y menciona un ejemplar indeterminado (*Johnston, no. 347*).
  - **Catálogo de Coche:** **37 filas exactas** (36 con epíteto + `Capparis sp.`), en 33 géneros y 21 familias —coincidencia 100 % con la p. 291—. De ellas, 28 indican «On Margarita also» / «On Margarita» y **9** se citan solo de Coche (8 con epíteto: *Phoradendron rubrum*, *Cassia hispidula*, *Zornia bracteata*, *Argithamnia cochensis*, *Pavonia cochensis*, *Gomphia pyrifolia*, *Jacquinia berterii* y *Solanum polyacanthos*, más `Capparis sp.`).
  - **Combinado:** **632 binomios únicos** (casi exacto frente a los «634 plants of Margarita and Coche» de la p. 284; la diferencia de ~10-12 respecto a «644» de la p. 286 proviene de la aritmética interna del propio Johnston y de las dos subespecies listadas juntas bajo *Musa paradisiaca*).

## Notas sobre OCR y casos particulares

- El PDF es un escaneo de 1909 con capa OCR de Internet Archive (que sistemáticamente confunde la `N` en versalitas con `X` y la `I` con `l`). Todos los nombres de familias, géneros, epítetos y autores fueron auditados contra diccionarios botánicos y corregidos a la grafía impresa original (respetando grafías históricas impresas por Johnston como *Borraginaceae*, *Melastomaceae*, *Cocoloba*, *Pithecolobium*, *Vriesia*, *Thecophyllum johnstonei*, *Rauvolfia lamarkii*, *Metastelma schlectendahlii*, *Stachytarpheta cajanensis*, *Rhipsalis cassutha*, *Trixis radiale*).
- **25 especies** que Johnston indica explícitamente como cultivadas o en jardín dentro de su asiento del catálogo llevan `cultivada según la obra` en `nota`.
- Dos helechos impresos entre corchetes por Maxon/Johnston (`[Dryopteris tetragona]` en PDF p. 27 y `[Nephrolepis exaltata]` en PDF p. 28), basados en determinaciones de Urban de material margariteño, se conservan con aviso explícito en `nota`.
- En p. 224 (PDF p. 68, verificado en imagen), Johnston imprime `Stigmatophyllum Juss.` (`S. sp.— Santa Ana, Ernst`) bajo `ERYTHROXYLACEAE.` (se conserva tal como la obra lo imprime).
- En p. 220 (PDF p. 64), `"M. fastigiata W." acc. to Ernst` se conserva con la advertencia textual de Johnston en `nota`.
