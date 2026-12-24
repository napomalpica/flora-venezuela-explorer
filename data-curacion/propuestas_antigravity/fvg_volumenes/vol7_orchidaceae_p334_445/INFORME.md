# Informe — FVG Vol. 7, Lote 2: Orchidaceae (pp. 334–445)

**Obra:** Berry, P. E., Yatskievych, K. & Holst, B. K. (eds.). 2003. *Flora of the Venezuelan Guayana*, Vol. 7: Myrtaceae–Plumbaginaceae. Missouri Botanical Garden Press, St. Louis (portada no escaneada).  
**Archivo procesado:** `FVG_t7_parte02_p454.pdf` (101 imágenes; páginas impresas **334–445**; el nombre «p454» es errata del archivo).

## Páginas leídas, continuidad de géneros y saltos internos
- **Géneros cubiertos:** **38 géneros** (`50. Epidendrum` continuación hasta `87. Maxillaria`).
  - ***Epidendrum* (50):** controlado contra la clave completa de pp. 326–333 (65 especies + 1 híbrido = 66). Incluye *E. althausenii* (pp. 333–334) y las 63 fichas restantes de pp. 334–345 (2 del Lote 1 + 64 del Lote 2 = 66; 0 especies perdidas). Excluidas del CSV: *E. commelinispathum* (p. 336, solo Brasil/expected) y *E. sp. A* (p. 345) → **62 taxones** en el Lote 2.
  - ***Maxillaria* (87):** **NO queda cortado**; termina completo en p. 445 con *M. xylobiiflora* (60/60 taxones: 59 especies + 1 híbrido *M. ×dunstervillei*; solo faltan láminas posteriores y géneros 88+ en pp. 446+). Excluida del CSV *M. scorpioidea* (p. 443, planta cultivada y estado incierto «probably Bolívar»).
- **Saltos internos del PDF (5 huecos, 11 páginas impresas):** pp. 346–352 (7 láminas de *Epidendrum* entre *Epidendrum sp. A* en p. 345 y `51. Epistephium` en p. 353), p. 356, p. 366, p. 384 y p. 391. Todos son láminas de figuras sin texto (**0 especies perdidas**).

## Totales del lote
- **Filas en `flora_guayana_vol7_2003.csv`:** **849** (`AM`: 348 | `BO`: 461 | `DA`: 40; familia `Orchidaceae`).
- **Taxones únicos:** **243** en **38 géneros** (`control_generos.csv`, 0 especies perdidas).
- **Exclusiones documentadas:** 3 esperadas/fuera de Venezuela (*Epidendrum commelinispathum*, *Habenaria amambayensis*, *H. ayangannensis*), 4 innominadas (*Epidendrum sp. A*, *Habenaria sp. A/B*, *Liparis nervosa subsp. A*), 1 cultivada de estado incierto (*Maxillaria scorpioidea*), más todos los sinónimos/`auct. non`/`sensu`.
- **Lugares:** **143** códigos reutilizados de `lugares_obras.csv` + **5** reutilizados del Lote 1 sin repetirlos (`rio_cuntinamo`, `jaua_sarisarinama`, `la_escalera_cerro_venamo`, `rio_aonda_auyan_tepui`, `rio_churun_guarimba`) + **29** lugares nuevos en `lugares_nuevos.csv` (**11** con punto propuesto respaldado por ≥2 `gbifID`, distancia km y altitud m; **18** `sin situar`; **0 centroides**).
- **WCVP:** 8 homónimos con autor impreso (*Epidendrum anceps Jacq.*, *E. leucochilum Klotzsch*, *E. prostratum (Lindl.) Cogn.*, *E. ramosum Jacq.*, *E. rigidum Jacq.*, *E. schlimii Rchb. f.*, *Maxillaria acutifolia Lindl.*, *M. stenophylla Rchb. f.*); **5** nombres no encontrados literalmente en WCVP (conservados sin alterar): *Epidendrum ibaguense × Epidendrum secundum*, *Galeandra stylomisantha*, *Habenaria leprieuri*, *Habenaria setacea var. setacea*, *Ligeophila juruensis*.

## Aplicación de los 5 puntos de la «Revisión del lote 1»
- **Puntos del Lote 1 auditados (`puntos_lote1.csv`):** los 9 puntos del Lote 1 documentados con ≥2 `gbifID`, distancia y altitud. Se mantienen **6** puntos; se advierte que `cano_pasa` proviene de 2 duplicados de una misma colecta (`Campbell #596`); y se degradan a `sin situar` **`cerro_arimagua`** (discrepancia de 26–47 km entre colectores) y **`rio_aonda_auyan_tepui`** (registros georreferenciados a 1650 m en cumbre vs 300–900 m en el libro).
- **Salto de Chalimano vs rápidos Chalimana:** **propuesta = SÍ unirlos** en `salto_chalimano` (`4.03, -62.97`, 625 m, `gbifID=1930499700` y `4061455133`, dist. 0.52 km). Prueba: 0 registros GBIF de «Chalimana» frente a 98 de «Chalimano», cuyas etiquetas de Steyermark (p. ej. `gbifID=5072795037`) dicen literalmente *«Alto Paragua; Río Paramichi ... Salto de Chalimano»*.
- **Macizos compuestos:** `jaua_sarisarinama` (reutilizado en 14 especies del Lote 2) **no** queda sin situar: corresponde a la composición **`cerro_jaua` + `cerro_sarisarinama`** (ambos ya en `lugares_obras.csv`). Los tramos de carretera/río permanecen `sin situar`.

## Comprobación visual (40 especies) y dudas abiertas (31 en `dudas.csv`)
- **Muestra visual:** 40 especies distintas al azar (`scripts/03_muestra_visual_40.py`, semilla `20261224`) cotejadas contra **34 imágenes JPG reales** → **40/40 coincidencias exactas (0 fallos)**. **`comprobar.py`: 0 errores, 0 avisos.**
- **Dudas principales:** 7 taxones sin altitud impresa (*Epidendrum microphyllum*, *E. purpurascens*, *Habenaria pratensis var. parviflora*, *Koellensteinia roraimae*, *Lyroglossa grisebachii*, *Masdevallia guayanensis*, *Maxillaria eburnea*); 2 erratas geográficas del libro citando *Sierra Parima* dentro de Bolívar (*Habenaria ernestii* p. 378, *Maxillaria guadalupensis* p. 438, omitidas en BO); y 2 especies de tierras altas sin estados explícitos (*Maxillaria meridensis*, *M. quelchii*, asignadas a BO y AM, excluyendo DA por altitud).
