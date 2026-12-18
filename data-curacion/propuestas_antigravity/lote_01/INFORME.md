# Informe — `lote_01`

Entrega completa de la tarea 2 (`lote_01`), correspondiente a las obras utilizables pendientes del inventario de la tarea 1 (descartando Pittier 1926 y los PDF `sin_lista`).

---

## 1. Archivos entregados

### a) Transcripción de inventario florístico (`la_trilla_leython_2002`)
- `lote_01/la_trilla_leython_2002/la_trilla_leython_2002.csv`: **129 filas** de la Tabla I (pp. 98–101 impresas = PDF pp. 8–11) de Leython & Ruiz Zapata (2002), leídas visualmente de los escaneos a 220 DPI.
- `lote_01/la_trilla_leython_2002/la_trilla_leython_2002_ficha.md`: ficha completa con cita, altitud, coordenadas, verificación exacta contra las Tablas II y III de la obra y comparación detallada con `la_trilla_pittier_leython_2006`.

### b) Revisiones y protólogos (`revisiones`)
- `lote_01/revisiones/filas_protologos.csv`: **74 filas** (formato exacto de 15 columnas de `data-curacion/protologos_ubicacion.csv`, con `nombre_aceptado` y `powo_id` vacíos y el nombre impreso en `nota`) correspondientes a las 5 obras pedidas:
  1. `revision_loasaceae_noguera_2012`: 9 especies, **44 filas** (con ejemplares de «Vargas» integrados en `DF`).
  2. `oyedaea_lapp_2003`: 8 especies (excluyendo *O. niquitaensis*), **27 filas** (con «Dpto. Vargas» integrado en `DF`).
  3. `halenia_allen_1944`: *Halenia venezuelensis*, **1 fila** (`TA`).
  4. `epidendrum_foldatsii`: *Epidendrum foldatsii* (`Icon. Orchid. 2: t. 134`), **1 fila** (`DF`).
  5. `bursera_castro_2013`: *Bursera inversa*, **1 fila** (`ZU`; sin fila para Mérida por carecer de ejemplares examinados).
- `lote_01/revisiones/INFORME.md`: informe detallado de las 5 obras, exclusiones y dudas abiertas.

---

## 2. Totales verificados frente a lo declarado por las obras

- **`la_trilla_leython_2002`:** 129 filas transcritas = 129 especies declaradas en la obra (113 Dicotiledóneas en 46 familias + 16 Monocotiledóneas en 8 familias = 54 familias; coincidencia exacta 100 % con Tabla II y con los 8 tipos de hábito de Tabla III). Frente a `la_trilla_pittier_leython_2006` (88 especies determinadas), las 88 especies de 2006 están contenidas en 2002 (85 directas + 3 variantes ortográficas/sinonímicas) y 2002 aporta **36 especies determinadas exclusivas** (34 sin `aff.` y 2 con `aff.`) más 5 registros `sp.`/`indet.` (41 filas adicionales).
- **`revisiones/filas_protologos.csv`:** 74 filas en total, todas las citas validadas con `scripts/citas.py` (`revisar()` sin observaciones), cero filas con `VA`, cero filas de *O. niquitaensis* y cero filas de ejemplares extranjeros o de estados sin material examinado.

---

## 3. Dudas abiertas y lectura

- **En `la_trilla_leython_2002`:** 14 grafías atípicas o probables erratas tipográficas de la Tabla I (p. ej. *Spondias monbin*, *Tabeuia chrysea*, *Machaerium robiniaefolium*, *Xylopia carminiﬂora*, *Chamissoa altissima* impresa «Chanissoa», *Philodendron* con autor/epíteto, etc.) se transcribieron fielmente tal como figuran en el escaneo y se marcaron en `nota` y en la ficha. Ninguna fila quedó ilegible.
- **En `revisiones`:** todas las dudas abiertas (duplicación de `Tillett & Hönig 939-20` en *Nasa lindeniana* y *Mentzelia scabra* subsp. *chilensis*; `Davidse 19306` en *Oyedaea verbesinoides* y *O. jahnii*; `Steyermark 62095` en *O. verbesinoides* y *O. hypomalaca*; discrepancias de altitud en *O. tepuiana* y *O. jahnii*; errata de nombre en p. 58 de Noguera-Savelli 2012) están listadas línea por línea con su página en `lote_01/revisiones/INFORME.md`. Ningún tramo quedó ilegible.
