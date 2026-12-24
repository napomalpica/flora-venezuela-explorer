# Informe — FVG Vol. 7, Lote 1: Orchidaceae (pp. 200–333)

**Obra:** Berry, P. E., Yatskievych, K. & Holst, B. K. (eds.). 2003. *Flora of the Venezuelan Guayana*, Vol. 7: Myrtaceae–Plumbaginaceae. Missouri Botanical Garden Press, St. Louis.  
**Archivo procesado:** `FVG_t7_parte01_p333.pdf` (126 imágenes; páginas impresas **200–333**).

## Páginas leídas, excluidas y faltantes
- **Introducción histórica y clave de géneros (pp. 200–229):** leídas para inventario, **0 especies extraídas** (según regla de la tarea).
- **Tratamientos procesados (pp. 229–333):** los **50 géneros** completos del tramo (`1. Acacallis` a `49. Encyclia`) más el inicio de `50. Epidendrum` (clave completa pp. 326–333 y las 2 fichas completas de p. 333: *E. agathosmicum* y *E. alsum*; *E. althausenii* inicia al pie de p. 333 y sigue en p. 334 del Lote 2).
- **Saltos internos del PDF (5 huecos, 8 páginas impresas):** p. 252, pp. 266–268, p. 286, p. 314 y pp. 322–323. Todos corresponden exclusivamente a láminas de ilustraciones sin texto taxonómico (**0 especies perdidas**).

## Totales del lote
- **Filas en `flora_guayana_vol7_2003.csv`:** **536** (AM: 222 | BO: 287 | DA: 27; familia `Orchidaceae`).
- **Taxones únicos:** **171** (especies, híbridos naturales y 2 táxones infraespecíficos sin fila redundante de especie: *Cryptocentrum peruvianum subsp. peruvianum* y *Dichaea latifolia var. longa*), distribuidos en **50** géneros (`control_generos.csv`, 0 especies perdidas).
- **Exclusiones documentadas:** 1 especie tratada solo de Brasil (*Elleanthus malpighiiflorus*, p. 315), 1 especie cortada al final del PDF (*Epidendrum althausenii*, p. 333–334), 5 especies «expected» (*Brachionidium renzii*, *Bulbophyllum kegelii/aristatum/bracteolatum*, *Cattleya eldorado*), 1 mención estéril sin nombre (*Cyclopogon* p. 291) y todos los sinónimos/`auct. non`/`sensu`.
- **Lugares:** **135** códigos reutilizados de `data-curacion/lugares_obras.csv` (con coincidencia estricta de nombre y estado) y **30** lugares nuevos en `lugares_nuevos.csv` (**9** con punto propuesto respaldado por múltiples etiquetas de GBIF y **21** `sin situar`, incluidos corredores y Distrito Cedeño; **0 centroides**).
- **WCVP:** 3 homónimos con autor añadido (*Cattleya violacea (H.B.K.) Rolfe*, *Coryanthes macrantha (Hook.) Hook.*, *Cyclopogon cranichoides (Griseb.) Schltr.*); **7** nombres no encontrados literalmente en WCVP (conservados con su ortografía impresa): *Brachionidium julianii*, *Campylocentrum nataliae*, *Catasetum ×roseo-album*, *Clowesia warczewiczii*, *Cryptocentrum peruvianum subsp. peruvianum*, *Cycnoches thurstonorum*, *Encyclia ivonae*.

## Comprobación visual de 40 especies al azar contra imágenes reales
- **Muestra:** 40 especies distintas elegidas al azar (`scripts/06_muestra_visual_40.py`, semilla `20261224`), verificadas directamente contra las **28 imágenes JPG** de sus páginas reales en `work_ocr/vol7_p200_333/pages/` (nombre, estados, lugares y altitud).
- **Resultado:** **40/40 coincidencias exactas (0 fallos)**. Validación automática (`scripts/comprobar.py`): **0 errores, 0 avisos**.

## Dudas abiertas (23 registros en `dudas.csv`)
- **Sin altitud impresa (2):** *Catasetum bicallosum* (p. 262, solo tipo del alto Orinoco) y *Cycnoches lusiae* (p. 295, solo Distrito Cedeño).
- **Reservas taxonómicas del propio libro (9):** *Aganisia pulchella* (posible planta en Caño Ucata, AM, no incluida), *Baskervilla colombiana*, *Bulbophyllum geraense*, *Cleistes lepida*, *Cycnoches chlorochilon* (solo polinarios en abejas en AM, no incluido), *Cycnoches thurstonorum*, *Dichaea tachirensis*, *Elleanthus gracilis* (registro de San Carlos de Río Negro a 100 m) y *Encyclia diurna*.
- **Resto:** 7 variantes ortográficas/WCVP conservadas literalmente, 5 especies esperadas/estériles excluidas, *Elleanthus malpighiiflorus* (solo Brasil) y *Epidendrum althausenii* (pasa a Lote 2).
