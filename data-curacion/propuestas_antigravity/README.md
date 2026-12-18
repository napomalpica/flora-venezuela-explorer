# Propuestas de Antigravity

Carpeta de entrega para el trabajo de preparación de datos que hace **Antigravity** como asistente.
**Claude Code** revisa cada entrega, toma las decisiones, la integra en el portal, corre el pipeline y hace el commit.
El traspaso es solo por archivos: Antigravity escribe aquí y el autor avisa a Claude Code cuando una tarea termina.

Cada tarea va en su propia subcarpeta: `data-curacion/propuestas_antigravity/<nombre_de_tarea>/`.

## Antes de empezar

Lee `CLAUDE.md` en la raíz del repositorio. Tiene las reglas de rigor del proyecto:

- cero invenciones;
- cada dato con su fuente y su página;
- POWO/WCVP manda en la taxonomía;
- cada fuente de evidencia se guarda por separado.

## Reglas fijas

1. **Escribe solo dentro de tu subcarpeta de tarea.** No modifiques ningún otro archivo del repositorio: ni `scripts/`, ni `data-curacion/*.csv`, ni `docs/`, ni `CLAUDE.md`.
2. **Sin git ni pipeline.** No hagas `git commit` ni `git push`, ni cambies de rama. No ejecutes `actualizar_portal.py`, `build_explorador_data.py` ni `lista_desde_transcripcion.py`. Puedes leer cualquier archivo y ejecutar scripts tuyos que solo lean, siempre que guarden su salida en tu subcarpeta.
3. **No toques `data-fuentes/`.** Ahí están los datos de terceros y los PDF del autor: solo se leen.
4. **Página en cada fila.** Cada fila transcrita lleva la página. En `pagina_pdf` va la del PDF; si la página impresa es distinta, anota la relación una vez en la ficha de la obra (p. ej. «impresa = PDF − 46»).
5. **Nombres tal como se imprimen**, con el autor si la obra lo trae. No corrijas grafías ni unas sinónimos: si sospechas una errata o un sinónimo, déjalo dicho en la columna `nota`.
6. **Copia todas las filas de la lista de la obra**, también las «sp.», «cf.» y «aff.» (el script de integración las filtra). Marca en `nota` las que la obra da como cultivadas, con el texto exacto «cultivada según la obra».
7. **No tomes:**
   - las especies que la obra solo espera encontrar («expected», «probablemente», «posiblemente»);
   - las que cita de otros estudios o de otras regiones;
   - las que aparecen solo en los usos o en la discusión general.
8. **Si algo no se lee o no está claro, no lo rellenes.** Déjalo vacío y explícalo en el informe.
9. **No descargues nada** sin que el autor lo pida, y nunca reproduzcas en el informe párrafos largos de una obra: basta la cita breve y la página.

## Formato de una transcripción

Una obra = un archivo `<id_obra>.csv` (UTF-8). El `id_obra` va en minúsculas, sin tildes, con el formato `tema_lugar_autor_año` (p. ej. `terepaima_lara_diaz_2009`).

Columnas (las mismas de `data-curacion/transcripciones/`; mira dos o tres de ejemplo):

```
pagina_pdf,taxon_impreso,estados,lugar,alt_min,alt_max,familia,nota
```

- `estados`: siglas de estado (AM, BO, DA, ZU, …) **solo si la obra da el estado por especie**. Si todas las especies son del área de la obra, déjalo vacío.
- `lugar`: identificador corto del sitio dentro de la obra (p. ej. `el_laurel`), solo si la obra separa sitios. Describe cada lugar en la ficha de la obra.
- `alt_min` y `alt_max`: altitud de la especie **en la fila de la obra**, nunca el rango del área de estudio.
- `familia`: la familia impresa en la obra para esa fila.

Junto al CSV va `<id_obra>_ficha.md` con:

- **Cita completa** en el estilo de *Acta Botanica Venezuelica* (ver `scripts/citas.py`), con la fuente de cada dato: cabecera del PDF, Crossref, SciELO…
- **Estados** de la obra.
- **Altitud del área de estudio**, con la frase textual y la página. Si la obra no la da, escribe «la obra no da altitud».
- **Coordenadas impresas**, con su página. Si no las hay, escribe «no imprime coordenadas».
- **Lugares** de la columna `lugar`, si existen, con su descripción y página.
- **Total de especies declarado** por la obra, con su página.

## Informe de cada tarea

Cada tarea termina con `INFORME.md` en su subcarpeta:

- qué se hizo y con qué archivos;
- los totales: filas leídas frente al total que declara la obra, con la diferencia explicada;
- las dudas abiertas, una por línea, con la página;
- lo que no se pudo leer.

## Tareas

### 1. `inventario_bibliografia`

Recorre los PDF de estas carpetas:

- `data-fuentes/biblioteca_referencia/` (todas sus subcarpetas, salvo `flora_venezuelan_guayana/`);
- `data-fuentes/regionales/pdfs/`;
- `data-fuentes/regionales/pdfs_flora_venezuela/`.

Compáralos con lo que ya está integrado:

- `data-fuentes/regionales/catalogo_obras.csv` (columna de PDF y títulos);
- `data-curacion/protologos_ubicacion.csv` (columna de cita);
- las líneas «No se usan» de `CLAUDE.md`.

Produce `inventario.csv` con estas columnas:

```
archivo,cita_breve,tipo,integrada,motivo,estados,lista_con_pagina,altitud,coordenadas,especies_declaradas,prioridad,nota
```

- `tipo`: inventario_por_lugar / revision_material_examinado / protologo / sin_lista / otro.
- `integrada`: si / no / descartada. Para «descartada», `motivo` copia la razón que da `CLAUDE.md`.
- `prioridad`: alta (plantas por lugar en estados con pocas obras, o lista completa con página), media, baja.

En esta tarea no transcribas nada.
