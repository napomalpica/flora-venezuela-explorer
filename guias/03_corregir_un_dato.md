# 3 · Corregir un dato

**Cuándo:** encuentras un error en la web: un estado de más o de menos, una altitud, una familia, un nombre que no cruza, una categoría del Libro Rojo.
**Regla de oro:** **nunca se corrige la fuente original ni un archivo de `docs/`.** La corrección se escribe en una tabla de `data-curacion/`, con la obra y la página que la respaldan, y el pipeline la aplica cada vez que regenera los datos. Así cualquiera puede ver qué se cambió, por qué y con qué fuente.

## Paso 1 · Averiguar de dónde sale el dato

En la ficha de la especie, cada estado y cada dato lleva su fuente. Antes de corregir, decide cuál es el caso:

| El error está en… | Ejemplo | Dónde se corrige |
|---|---|---|
| La transcripción del *Nuevo Catálogo* (el Excel base) | El Excel dice «UTA» y el libro dice «TA» | `correcciones_catalogo.csv` |
| Un nombre que no cruza con POWO/WCVP | «Pachira quinata» no se une con su nombre aceptado | `equivalencias_manuales.csv` |
| Un nombre del Libro Rojo 2020 que no cruza | El libro usa un sinónimo | `equivalencias_lista_roja_2020.csv` (columna `decision`) |
| La familia de un género que el Catálogo no acepta | Género de una fuente adicional sin familia | `familias_genero_manual.csv` |
| La altitud de una formación vegetal | El libro da otro rango | `altitud_formaciones.csv` |
| La altitud de una obra regional | El artículo no la da | `altitud_obras.csv` |
| La categoría de riesgo o la descripción de una formación | | `formaciones_libro_rojo.csv` |
| Un error **del propio libro** (sigla inexistente, altitud imposible) | | **No se corrige solo.** Se anota en la revisión y decide el autor |

Si el dato viene de GBIF, PteridoPortal o WCVP, **no se corrige aquí**: es la fuente la que debe corregirse. Si el error es de una base externa, se reporta a esa base.

**POWO/WCVP manda** en nombres, familias y endemismo. Una obra nacional no puede imponer un nombre o un endemismo que POWO contradice (ver las reglas en [`CLAUDE.md`](../CLAUDE.md)).

## Paso 2 · Escribir la corrección

Abre el CSV con un editor de texto o con Excel, guardándolo siempre como **CSV UTF-8**. Añade **una fila al final**; no reordenes ni reformatees el resto.

### Caso más común: `correcciones_catalogo.csv`

| Columna | Qué poner |
|---|---|
| `id` | El siguiente número libre: `C2143`, `C2144`… |
| `accion` | `corregir` (estados, altitud o endemismo), `familia`, `renombrar` o `excluir` |
| `aplicar` | `si` (o `no` para dejarla escrita sin aplicar) |
| `tipo_error` | Qué pasó, en pocas palabras sin espacios: `estado_falta`, `altitud_distinta`, `sigla_no_valida`… |
| `fila_excel` | Número de fila del Excel (solo desempata nombres repetidos) |
| `especie_excel` | El nombre **tal como está en el Excel** |
| `estados_excel_actual` | Los estados **tal como están hoy en el Excel**, separados por espacios. Sirve de control: si el Excel cambia, la corrección deja de aplicarse en vez de aplicarse mal |
| `estados_corregidos` | **La lista completa** de estados correcta, no solo el que falta (con `corregir`, sustituye a la del Excel) |
| `estados_dudosos` | Estados que el libro marca con «?» |
| `alt_min_corregida`, `alt_max_corregida` | Números enteros; vacío = no cambia; `vacio` = el libro no da altitud |
| `endemica_corregida` | `1`, `0` o vacío (sin cambio) |
| `familia_corregida` | Solo con `accion` = `familia` |
| `nombre_corregido` | Solo con `accion` = `renombrar` |
| `pagina_catalogo` | **Obligatoria en la práctica:** la página impresa del Catálogo |
| `texto_catalogo` | La entrada del libro copiada tal cual |
| `nota` | Por qué se corrige, en una frase |
| `verificacion` | Cómo se comprobó (p. ej. «Cotejado con el PDF, p. 387») |

Las siglas de estado son las del Catálogo (AM, AN, AP, AR, BA, BO, CA, CO, DA, DE, DF, FA, GU, LA, ME, MI, MO, NE, PO, SU, TA, TR, YA, ZU). «DC» (Distrito Capital) se escribe **DF**.

### Otros archivos

- **`equivalencias_manuales.csv`:** `nombre_original` en minúsculas, tal como aparece en la fuente; `nombre_aceptado_powo`, el nombre aceptado exacto de POWO; `nota`, con la página o la comprobación.
- **`equivalencias_lista_roja_2020.csv`:** lo genera `scripts/resolver_nombres_lista_roja.py`, pero la columna **`decision`** es del autor (`aprobado` o `mantener…`) y se conserva al regenerar.
- **`revision_excel_vs_catalogo.csv`:** lo genera `scripts/auditar_excel_vs_catalogo.py`; el autor solo rellena `decision` (`corregir`, `mantener`, `revisar`) y `nota_autor`.

Qué archivo se edita a mano y cuál se genera solo: [`data-curacion/README.md`](../data-curacion/README.md).

## Paso 3 · Regenerar y comprobar

1. Ejecuta el flujo que corresponde (guía 2). Para `correcciones_catalogo.csv` y las equivalencias: `python actualizar_portal.py base`.
2. Si la fila tiene un error de formato (sigla que no existe, altitud con letras), el pipeline **se detiene** y dice qué `id` falló.
3. Comprueba que se aplicó: en `data-curacion/correcciones_catalogo_aplicadas.csv` tu `id` debe decir `aplicada`. Si dice `sin_coincidencia`, `especie_excel` o `estados_excel_actual` no coinciden exactamente con el Excel.
4. Ejecuta el verificador: `node scripts/verificar_analisis_areas.mjs`.
5. Abre la ficha de la especie en local (guía 1) y confirma el cambio.
6. Guarda el cambio (guía 5) con un mensaje que diga qué se corrigió y la página, p. ej. «Conyza bonariensis: «DC» del Catálogo = DF (p. 232)».
