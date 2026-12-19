# Informe General — Auditoría Pre-Publicación (`auditoria_2026-12-18`)

**Proyecto:** Portal Web de la Flora Vascular de Venezuela (`C:\proyectos\portal_web_flora_venezuela`)  
**Versión auditada (`flora_hash`):** `2ccb5d9ce219e6ca` (19.494 especies aceptadas, 4.626 sinónimos)  
**Fechas de ejecución:** 2026-12-18 a 2026-12-19  
**Integridad del repositorio:** **Solo lectura** fuera de `data-curacion/propuestas_antigravity/auditoria_2026-12-18/`; ningún archivo del portal, scripts, pipeline ni historial de git fue modificado. Todas las consultas en línea (API pública de GBIF, Crossref, DataCite, `doi.org`) respetaron `≤ 1 req/s`, sin descargas de imágenes ni evasión de accesos.

---

## 1. Mapa de entregables por fase

| Fase | Carpeta | Archivos entregados | Volumen auditado / hallazgos |
|---|---|---|---|
| **Fase A — Portal, transcripciones, citas y web** | [`A_portal/`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/A_portal/INFORME.md) | [`hallazgos.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/A_portal/hallazgos.csv), [`INFORME.md`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/A_portal/INFORME.md) | **16 hallazgos** (`7` alta, `6` media, `3` baja); 100 especies estratificadas + barrido 19.494; 13 obras/archivos A2; 30 DOIs; 5 zonas en vivo; 0 errores de consola/HTTP. |
| **Fase B — Conflictos y nicho GBIF en herbarios** | [`B_herbarios_conflictos/`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/B_herbarios_conflictos/INFORME.md) | [`propuestas_conflictos.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/B_herbarios_conflictos/propuestas_conflictos.csv), [`propuestas_nicho.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/B_herbarios_conflictos/propuestas_nicho.csv), [`INFORME.md`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/B_herbarios_conflictos/INFORME.md) | **617/617 registros verificados en API viva GBIF** (0 errores): **272/380** conflictos «pendiente» resueltos (220 con URL imagen), **157/178** puntos nicho resueltos (`100` excluir, `57` mantener), auditoría de **59 reglas automáticas**. |
| **Fase C — Identificaciones nivel 3 en herbarios** | [`C_herbarios_identificaciones/`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/C_herbarios_identificaciones/INFORME.md) | [`propuestas.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/C_herbarios_identificaciones/propuestas.csv), [`INFORME.md`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/C_herbarios_identificaciones/INFORME.md) | **1.030/1.030 especies nivel 3** emparejadas; **442/442 prioritarias verificadas en API viva GBIF** (0 errores): **306 propuestas** (213 con URL imagen), incluyendo **67 exclusiones** por redeterminaciones de monógrafos/GBIF vivo y **17 ejemplares tipo**. |
| **Fase D — Duplicados, itinerarios y georreferencias** | [`D_localidades/`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/D_localidades/INFORME.md) | [`duplicados.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/D_localidades/duplicados.csv), [`itinerarios.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/D_localidades/itinerarios.csv), [`georreferencias.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/D_localidades/georreferencias.csv), [`INFORME.md`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/D_localidades/INFORME.md) | **359.172 ejemplares** barridos (GBIF + PteridoPortal): **11.821** herencias de coordenadas + **369** conflictos > 25 km (`D1`), **529** itinerarios imposibles (`266` outliers claros, `D2`), **278** georreferencias punto-radio (`105` especies prioritarias pasan de 0 a ≥1 punto GPS, `D3`). |

---

## 2. Prioridades recomendadas antes de publicar

### Prioridad 1 — Bloqueantes de publicación e higiene pública (`docs/` y datos visibles)
1. **Eliminar fugas de archivos `.pdf` locales y backups en `docs/` (`A-001`, `A-002`, `A-003`):**
   - Retirar nombres de `.pdf` locales de `docs/explorador/data/protologos.json` (73/161 obras visibles en la columna «Leída en» de `#/fuentes`) y el campo `pdf_verificado` de `docs/explorador/data/obras.json` (93/138 obras).
   - Eliminar de `docs/` el respaldo no referenciado `docs/data/Altura_ecosistemas_estados_web.geojson.bak` (19,31 MB) y las carpetas obsoletas `docs/_backup_pre_eco/` y `docs/_backup_pre_rev/` (379 KB).
2. **Limpiar las fugas de prosa y OCR de Pittier (1926) en `nombres_comunes.json` (`A-004`, `A-008`, `A-011`):**
   - 70 cadenas publicadas contienen párrafos morfológicos completos, 47 conservan guiones de salto de línea (`Ca- rabobo`, `ara- bone`), decenas arrastran errores OCR (`Yagiiero`, `175üm.`, `HOOm.`), 60 filas de `pittier_1926_nombres.csv` quedaron `sin_cruce` (~10 falsos binomios en español como «Bejuco trepador» y ~40 especies reales perdidas por OCR), y `taxon.js:752` imprime «en la Manual».
3. **Corregir el bug sistemático de altitudes `"near sea level to X(-Y) m"` en FVG (`A-005`):**
   - En `flora_guayana_vol5_1999.csv` (≥ 56 especies, 75 filas en Delta Amacuro con `alt_min ≥ 200`, 74 con `alt_min == alt_max`, p. ej. `Gustavia augusta` `400-1000` en vez de `0-1000`, `Croton hirtus` `200-200` en vez de `0-200`) y saltos de línea `0–\n700 m` en `flora_guayana_vol3_1997.csv` (`Cordia collococca`, `Cordia dentata` en p. 532).
4. **Resolver las dos contradicciones en fichas (`A-006`, `A-007`):**
   - `Epidendrum blepharistes` y `Podocarpus guatemalensis` (`wcvp.json` / `taxon.js`): muestran simultáneamente «fuera de POWO» y «Según WCVP, es nativa en Venezuela» (WCVP las marca `location_doubtful`).
   - `Egletes florida` (`municipios_especies.json` vs `evidencia.json`): único caso entre 68.047 pares con municipio asignado (`Arismendi, Sucre`) cuyo estado (`SU`) falta en `evidencia.json`.

### Prioridad 2 — Limpieza masiva de registros de herbario (Fases B, C y D)
5. **Integrar las 272 resoluciones de conflictos «pendiente» y las 157 de altitud fuera de nicho (Fase B):**
   - Incluye **24 exclusiones** confirmadas (localidad brasileña `Serra do Aracá`, 3 cultivados — uno descubierto en la API viva de GBIF — y 20 terceros estados como Los Roques bajo DF) y **100 exclusiones** de coordenadas erróneas/imprecisas en relieve abrupto (y **57 mantenimientos** verificados).
   - **Endurecer `calidad_gbif.py`:** la auditoría de 59 reglas automáticas midió **0 % de error en `excluir`**, **5 % en `coordenada`** (homónimo *Ocumare*) y **10–13 % en `estado_declarado`**, concentrado casi siempre cuando `catalogo_apoya_declarado` actúa como pista única sin apoyo geográfico directo.
6. **Depurar las 67 exclusiones con prueba directa en Nivel 3 (Fase C):**
   - **61 especies** cuyo único pliego en Venezuela ya fue redeterminado en un duplicado por un monógrafo reconocido (Wurdack, Barneby, Tucker, C. M. Taylor, Pruski, Robinson, Morales, Lellinger, Kruijt, Callejas, Sobral, MacDougal, Trujillo López, etc.) + **6 especies** ya redeterminadas en la API viva de GBIF desde noviembre de 2026.
   - Revisar los **17 ejemplares tipo en Venezuela** (`Holotype`/`Isotype`/`Syntype`) actualmente en Nivel 3 para evaluar si sus protólogos permiten subirlas a Nivel 2.
7. **Corregir los 266 outliers de itinerarios imposibles (`D2`) y aprovechar herencia/punto-radio (`D1`, `D3`):**
   - `D2` destapa errores de > 200–600 km **incluso dentro del mismo estado** (Steyermark Chimantá, Davidse Guayaraca, Liesner Aracamuni) invisibles al filtro de estado.
   - `D1` y `D3` permiten recuperar el primer punto GPS válido para **59 + 105 especies** (incluidas endémicas amenazadas como `Pachira mawarinumae` CR y `Symplocos yapacanensis` NT).

### Prioridad 3 — Citas e interfaz web (`A-009`, `A-010`, `A-012` a `A-016`)
8. **Citas (`A-009`, `A-010`):** añadir `margarita_gonzalez_2007` a `citas_obras.csv` (hoy muestra «cita sin verificar ↗» en `#/fuentes`), depurar la fila huérfana `guiana_shield_funk_2007`, y sustituir el DOI roto 404 `10.15304/rr.id10128` (`san_eusebio_rangel_2024`).
9. **Interfaz móvil y escritorio (`A-012` a `A-016`):** corregir solapamientos y barra recortada en móvil (`390×844`) en `#/mapa`, restablecer `document.title` al salir de fichas, corregir la redacción `456` vs `CR/EN/VU` en `fuentes.js:190`, la errata de `config.js:348`, el ancho del buscador del listado de área y las etiquetas en inglés de MapLibre GL.
