# Informe — `lote_01/revisiones/`

Entrega de registros por especie y estado extraídos de cinco obras taxonómicas (revisiones y protólogos) en formato compatible con `data-curacion/protologos_ubicacion.csv` (15 columnas idénticas, con `nombre_aceptado` y `powo_id` vacíos y el nombre impreso anotado en `nota`).

Archivo producido:
- `data-curacion/propuestas_antigravity/lote_01/revisiones/filas_protologos.csv` (**74 filas** en total).

---

## 1. Resumen por obra

| # | Identificador | Archivo leído | Cita (verificada con `scripts/citas.py`) | Especies incluidas | Filas |
|---|---|---|---|---:|---:|
| 1 | `revision_loasaceae_noguera_2012` | `OA_2012_REVISIÓN TAXONÓMICA DE LOASACEAE EN VENEZUELA.pdf` | Noguera-Savelli, E. 2012. Revisión taxonómica de Loasaceae en Venezuela. Caldasia 34(1): 43-67. | 9 | 44 |
| 2 | `oyedaea_lapp_2003` | `Ernstia_13_3_4_2003_Oyedaea_niquitaensis.pdf` | Lapp, M., V. Badillo & T. Ruiz. 2003. El género Oyedaea DC. (Asteraceae: Heliantheae) para Venezuela. Ernstia 13(3-4): 117-156. | 8 *(excl. O. niquitaensis)* | 27 |
| 3 | `halenia_allen_1944` | `OA_1944_New Species of Halenia from Colombia and Venezuela.pdf` | Allen, C. K. 1944. New species of Halenia from Colombia and Venezuela. Caldasia 2(9): 363-366. | 1 | 1 |
| 4 | `epidendrum_foldatsii` | `Icon_Orchid_2_1993_Epidendrum_garcia_esquivelii.pdf` (PDF p. 4) | Hágsater, E. & G. Carnevali. 1993. Epidendrum foldatsii. Icon. Orchid. 2: t. 134. | 1 | 1 |
| 5 | `bursera_castro_2013` | `CastroLaportte_2013_PROPUESTA_NUEVO_SUBGENERO_GENERO_Bursera_JACQ_EX.pdf` | Castro-Laportte, M. 2013. Propuesta de un nuevo subgénero para el género Bursera Jacq. ex L. (Burseraceae), con comentarios sobre Bursera inversa Daly. Ernstia 23(1): 67-82. | 1 | 1 |
| **Total** | | | | **20** | **74** |

---

## 2. Detalle por obra y criterios aplicados

### 2.1 `revision_loasaceae_noguera_2012` (9 especies, 44 filas)

Se extrajeron todos los ejemplares venezolanos del apartado *Material adicional examinado* (y los tipos venezolanos cuando los hay) para las 9 especies de Loasaceae de Venezuela.

- **Unión de Vargas a `DF`:** en *Gronovia scandens* (p. 48: «Vargas: Los Castillitos, carretera vieja para La Guaira, H.C. 247 (VEN)») y en *Mentzelia aspera* (p. 63: «Vargas: Curucutí, cerca de Maiquetía, T. Lasser 10352 (VEN)»), los ejemplares impresos como «Vargas» se integraron en la fila `DF` correspondiente a cada especie (ambas tenían ya ejemplares de Distrito Capital / Distrito Federal) y se anotó «incluye ejemplar impreso Vargas» en `nota`.
- **Estados solo citados en «Distribución y hábitat» sin ejemplares examinados (no se crearon filas):**
  - *Gronovia scandens* (p. 47): menciona `DA` y `TA`, pero no cita ejemplares de esos estados en el material examinado (pp. 47–48).
  - *Klaprothia mentzelioides* (p. 52): menciona `DA` y `SU`, sin ejemplares citados.
  - *Nasa triphylla* subsp. *papaverifolia* (p. 60): menciona `CA` y `DA`, sin ejemplares citados.
  - *Mentzelia aspera* (p. 63): menciona `GU`, `MO`, `NE` y `PO`, sin ejemplares citados.
  - *Mentzelia scabra* subsp. *chilensis* (p. 66): menciona `AR` y `MI`, sin ejemplares citados.
- **Exclusión de material extranjero:** en *Nasa perijensis* (p. 58) se excluyó el ejemplar de Colombia, Cesar (*J. Cuatrecasas & R. Romero-Castañeda 25227*, COL).
- **Altitudes:** la obra casi nunca imprime la altitud junto a cada ejemplar; solo se rellenaron `alt_min` y `alt_max` en las 4 filas cuyos ejemplares la indican expresamente (*Nasa lindeniana* ME: 2520–3000 m; *Nasa perijensis* ZU: 3000–3150 m; *Nasa venezuelensis* ME: 2230–2745 m; *Mentzelia aspera* BO: 15 m). No se copiaron los rangos generales de «Distribución y hábitat».
- **Distritos con nombre de estado (verificados en su estado real):** `Distrito Sucre` en Portuguesa (*K. fasciculata*, p. 50) y en Mérida (*N. lindeniana*, p. 56); `Distrito Miranda` en Mérida (*K. mentzelioides*, p. 52); `Distrito Bolívar` en Zulia (*M. aspera*, p. 63) y en Falcón (*M. scabra* subsp. *chilensis*, p. 66).

### 2.2 `oyedaea_lapp_2003` (8 especies, 27 filas)

El PDF es un escaneo sin capa de texto a partir de la p. 2; se leyeron visualmente todas las páginas del tratamiento taxonómico (pp. 120–145 impresas = PDF pp. 4–29). Se usó la cita textual ya existente en `protologos_ubicacion.csv` para *O. niquitaensis* y se omitió esta especie (pp. 132–134) por estar ya integrada.

- **Especies y número de filas:** *O. verbesinoides* (14 estados: AN, AR, BA, CA, DF, LA, ME, MI, MO, PO, SU, TA, TR, YA), *O. obovata* (2: LA, TR), *O. hypomalaca* (1: MO), *O. tepuiana* (1: BO), *O. wurdackii* (1: AM), *O. peracuminata* (2: TA, TR), *O. scaberrima* (2: AM, BO), *O. jahnii* (4: AN, SU, ME, TR).
- **Vargas en `DF`:** en *O. verbesinoides* (p. 126), «Dpto. Vargas): Antiguo Camino Caracas-La Guaira cerca de Los Castillitos» aparece bajo «DISTRITO FEDERAL»; se integró en `DF` y se dejó anotado en `nota`.
- **Tipos de sinónimos no vistos (`n.v.`):** para *O. verbesinoides* var. *glabrior* (AN, *Steyermark 61612*, F, n.v., p. 123) y *O. blakeana* (AM, *Steyermark 58047*, F, n.v.; fototipo VEN, p. 140) no se sumaron sus altitudes ni se añadieron a `ejemplares` por no aparecer en *Material examinado*, pero quedaron registrados en `nota`. En cambio, en *O. jahnii* (SU, p. 144), *G.H.H. Tate 232* (holotipo n.v. de *O. maculata*, 2975 m) sí aparece impreso dentro de *Material examinado*, por lo que se incluyó en `ejemplares` y se documentó en `nota` que los ejemplares vistos abarcan 2100–2500 m.
- **Estado sin ejemplares en la discusión:** en p. 145 la discusión menciona *O. jahnii* para «Mérida, Táchira y Trujillo», pero *Material examinado* (p. 144) no incluye ningún ejemplar de Táchira; por tanto no se creó fila `TA`.
- **Altitud ausente en ejemplares de *O. wurdackii*:** ninguno de los tres ejemplares de p. 137 indica altitud; se dejaron `alt_min` y `alt_max` vacíos y se anotó el rango general de p. 137 (100–1000 m) en `nota`.

### 2.3 `halenia_allen_1944` (1 especie, 1 fila)

Verificado visualmente sobre la imagen de la p. 366 (PDF p. 4) para evitar los errores de OCR del PDF:
- *Halenia venezuelensis*, sp. nov., «Venezuela: Táchira: Páramo de Tamá, 3100-3300 m., July 1939, F. Cardona 309 (USNH, type), 4000 m., in 1937, F. Cardona 147 (USNH)».
- Una fila (`TA`, 3100–4000 m, `tipo + material`).

### 2.4 `epidendrum_foldatsii` (1 especie, 1 fila)

Comprobado directamente en la lámina (PDF p. 4 de `Icon_Orchid_2_1993_Epidendrum_garcia_esquivelii.pdf`):
- Autores: **E. Hágsater & G. Carnevali** (editores: E. Hágsater & G. A. Salazar).
- Año y serie: **ICONES ORCHIDACEARUM 2. 1993**, **Plate 134** (`t. 134`).
- Cita exacta en el mismo formato que `t. 135` (*E. garcia-esquivelii*) ya integrado en `protologos_ubicacion.csv`: `Hágsater, E. & G. Carnevali. 1993. Epidendrum foldatsii. Icon. Orchid. 2: t. 134.`
- Tipo: «VENEZUELA: Distrito Federal, Cerro de Avila, 1800 m, 21 agosto 1966, B.J. Manara 90, VEN! (illustration voucher.) Isotype: AMO!» → una fila (`DF`, 1800–1800 m, `tipo`).

### 2.5 `bursera_castro_2013` (1 especie, 1 fila)

Revisadas las pp. 78–80 (PDF pp. 12–14) de Castro-Laportte (2013):
- En el apartado *DISTRIBUCIÓN GEOGRÁFICA* (p. 79) se menciona que en Venezuela se distribuye en los estados Mérida y Zulia, **pero** en *MATERIAL EXAMINADO* (p. 79) solo se citan **tres ejemplares de Zulia** (*Castro et al. 155*, 140 m; *Castro et al. 478*, 121 m; *Bunting 2785*, sin altitud; todos en MY) y **ningún ejemplar de Mérida** (además de tres ejemplares de Colombia que se excluyeron).
- Siguiendo la regla de la tarea, se creó **únicamente la fila de `ZU`** (121–140 m, `material examinado`) y **no se creó fila para Mérida**.

---

## 3. Dudas abiertas

- **Noguera-Savelli (2012), pp. 56 y 65–66:** el ejemplar `S.S. Tillett & R. Hönig de T. 939-20 (MYF)` (Mérida, «en el zig-zag, camino hacia San José de Acequias que se inicia al sur de Ejido») aparece citado tanto en *Nasa lindeniana* (p. 56) como en *Mentzelia scabra* subsp. *chilensis* (p. 66 y pie de Fig. 9 en p. 65). Por la descripción del hábitat («Zona muy árida») y por ser el testigo ilustrado de la Fig. 9, es muy probable que corresponda a *M. scabra* subsp. *chilensis* y sea un error de copiado en *N. lindeniana*; se conservó tal como se imprime en ambas filas y se marcó en `nota`.
- **Noguera-Savelli (2012), p. 58:** el párrafo «Distribución y hábitat» de *Nasa perijensis* imprime erróneamente «Nasa venezuelensis se restringe a la Sierra de Perijá...»; el contexto, los ejemplares (Tillett 747-947, 747-1043, 747-1159) y el encabezado confirman que se trata de *Nasa perijensis*.
- **Lapp, Badillo & Ruiz (2003), pp. 125 y 144:** el número `Davidse 19306` de Anzoátegui (Distr. Bolívar, El Zamuro, Fila El Purgatorio, 1100 m) aparece citado como `G. Davidse 19306 (VEN, IRBR)` (24-XI-1981) bajo *Oyedaea verbesinoides* (p. 125) y como `A. Davidse 19306 (VEN)` (21-XI-1981) bajo *Oyedaea jahnii* (p. 144). Conviene que Claude Code revise si se trata de una duplicación de cita o determinación diferente de duplicados.
- **Lapp, Badillo & Ruiz (2003), pp. 127 y 130–131:** el número `J. Steyermark 62095` (Monagas, Cerro Negro arriba de Sabana de Piedra, 15-IV-1945) aparece citado bajo *Oyedaea verbesinoides* (`MY`, 1500–2800 m, p. 127) y a la vez es el tipo de *Oyedaea hypomalaca* (`F`, n.v.; `VEN`, isotipo; 1500–2180 m, pp. 130–131). Se transcribió fielmente en ambas filas con aviso en `nota`.
- **Lapp, Badillo & Ruiz (2003), p. 126:** en *O. verbesinoides* (DF), `G. Davidse 4039 (MY)` figura sin localidad propia inmediatamente después de `V.M. Badillo 3017 (MY)` (Dpto. Vargas, Los Castillitos); en Miranda, el colector `C. Dernd 5758 (MY)` parece errata tipográfica.
- **Lapp, Badillo & Ruiz (2003), pp. 127 y 129–130:** en *O. obovata* (TR), `C.E. Benítez de Rojas 4348 (MY)` se imprime dos veces con ligera variante en la localidad («La Travesía» vs «Las Travesías»); y el holotipo `Linden 1450 (P)` figura como «7000 pie, (2000 m s.n.m.)» en p. 127 y como «2135-2440 m s.n.m.» en p. 130.
- **Lapp, Badillo & Ruiz (2003), p. 135:** en *O. tepuiana* (BO), el texto de distribución dice «1050-1060 m s.n.m.», pero los ejemplares examinados en pp. 135–136 alcanzan 1350 m (*O. Huber 10843*) y 1360 m (*O. Huber 11168*).
- **Lapp, Badillo & Ruiz (2003), p. 144:** en *O. jahnii* (ME), `L. Ruiz Terán 6153 (MERF)` indica «600 m s.n.m.» (sector La Burrera entre Estanquez y Chiguará), por debajo del rango general declarado en el texto («1100-2700 m s.n.m.»). Además, la fecha de `A. Jahn 911` se imprime «21-I-1922» en p. 142 y «21-I-1992» (errata) en p. 144.

---

## 4. Lo que no se pudo leer

Nada quedó ilegible: las 40 páginas escaneadas de `Ernstia_13_3_4_2003_Oyedaea_niquitaensis.pdf`, la p. 366 de `OA_1944_New Species of Halenia from Colombia and Venezuela.pdf` y la lámina 134 de `Icon_Orchid_2_1993_Epidendrum_garcia_esquivelii.pdf` tuvieron resolución nítida y lectura completa; `OA_2012_REVISIÓN TAXONÓMICA DE LOASACEAE EN VENEZUELA.pdf` y `CastroLaportte_2013_...pdf` tienen capa de texto limpia.
