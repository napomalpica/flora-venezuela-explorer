# Fase A — Auditoría del portal, transcripciones, citas y web en vivo

**Fecha:** 2026-12-18 / 2026-12-19  
**Versión auditada (`flora_hash`):** `2ccb5d9ce219e6ca`  
**Hallazgos tabulados:** [`hallazgos.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/A_portal/hallazgos.csv) (**16 hallazgos**: 7 de gravedad `alta`, 6 `media`, 3 `baja`)

---

## 1. Resumen ejecutivo

Los controles automáticos oficiales del proyecto pasan sin errores:
- `python scripts/verificar_curacion.py` → **OK (C1–C10 completos)**: 168 CSVs de obras, 91 filas en `altitud_obras.csv`, 615 especies / 161 obras en `protologos_ubicacion.csv`, 138 filas en `citas_obras.csv`, 163 filas en `citas_protologos.csv`, 1.539 grupos en `conflictos_estado_gbif.csv`, 178 puntos en `altitud_fuera_de_nicho_gbif.csv`, 127 especies nivel 5, 13.960 especies en 312/337 municipios.
- `python scripts/flora_hash.py --comprobar` → **OK**: los 17 JSON derivados coinciden con `2ccb5d9ce219e6ca`.
- `node scripts/verificar_analisis_areas.mjs` → **OK (R1–R17 completos)**.
- Web en vivo (`http://localhost:8000/explorador/`): **0 errores de consola**, **0 peticiones HTTP fallidas (4xx/5xx)**, tiempos de carga rápidos (Portada `990 ms`, Catálogo `784 ms`, Mapa `3.406 ms`).

Sin embargo, la auditoría profunda detectó **7 hallazgos de gravedad alta** que conviene corregir antes de publicar:
1. **Fuga de nombres de archivos PDF locales en `docs/` (A-001, A-002):** `protologos.json` expone nombres de `.pdf` locales en **73 de 161 obras** visibles directamente en la columna «Leída en» de `#/fuentes` (1.311 apariciones de `.pdf` en el JSON), y `obras.json` expone `pdf_verificado` con el nombre del archivo local en **93 de 138 obras**, en contradicción con la regla del 2026-12-12 en `CLAUDE.md` (*«la web cita las obras y nunca nombra ni enlaza sus archivos»*).
2. **Archivos de respaldo obsoletos en `docs/` (A-003):** `docs/data/Altura_ecosistemas_estados_web.geojson.bak` (**19,31 MB**) y 7 archivos en `docs/_backup_pre_eco/` y `docs/_backup_pre_rev/` (379 KB), sin ninguna referencia en el portal.
3. **Corrupción de nombres comunes de Pittier (1926) en producción (A-004, A-008):** En las 698 entradas de `pittier_1926` publicadas en `nombres_comunes.json`, **70 cadenas** contienen párrafos enteros de descripción morfológica filtrados al campo de nombres comunes (p. ej. `Combretum decandrum`, `Serjania paniculata`, `Conocarpus erectus`), **47 cadenas** conservan guiones de salto de línea sin unir (`Ca- rabobo`, `ara- bone`, `ama- rillo`) y decenas arrastran artefactos OCR (`Yagiiero`, `175üm.`, `HOOm.`, `nigiiita`, `{hierba)`). Además, en `pittier_1926_nombres.csv` (792 filas), 60 filas quedaron `sin_cruce` (~10 falsos binomios extraídos de prosa española como «Bejuco trepador» y ~40 especies reales perdidas por errores OCR en el epíteto).
4. **Error sistemático del extractor de altitudes en *Flora of the Venezuelan Guayana* (A-005):** En `flora_guayana_vol5_1999.csv`, el parser descartó sistemáticamente `near sea level to` (`0 m`) y registró el tope o rango superior como `alt_min` (p. ej. `Gustavia augusta` p. 772: impreso `near sea level to 400(-1000) m` → CSV `400-1000`; `Croton hirtus` p. 119: impreso `near sea level to 200 m` → CSV `200-200` en Delta Amacuro; **56 menciones OCR** de `near sea level to` en vol. 5 y **75 filas en Delta Amacuro con `alt_min ≥ 200`**, de las cuales **74 tienen `alt_min == alt_max`**). En `flora_guayana_vol3_1997.csv` p. 532, los rangos partidos por salto de línea (`0–\n700 m` en `Cordia collococca`, `0–\n600 m` en `Cordia dentata`) perdieron el `0–` y quedaron como `700-700` y `600-600` en Pedernales y Manoa (Delta Amacuro).
5. **Contradicción WCVP `location_doubtful` en fichas (A-006):** En `Epidendrum blepharistes` (id `12369`) y `Podocarpus guatemalensis` (id `15445`), el recuadro de Respaldo dice «Documentada en Venezuela, fuera de POWO — POWO no la registra en Venezuela» y a pocos centímetros Distribución global afirma «Según WCVP, es nativa en Venezuela» (pese a figurar como `Venezuela (dudosa)` en el desglose).
6. **Inconsistencia estado vs. municipio en `Egletes florida` (A-007):** Es el **único caso** entre los 68.047 pares de `municipios_especies.json` cuyo estado (`SU`, municipio Arismendi `1903`, `Ge: 2`) está ausente de `evidencia.json` (`Presente en 13 de 24 entidades federales`, sin Sucre).

---

## 2. Resultados detallados por subsección (A1–A7)

### A1. Coherencia de fichas (100 especies estratificadas + barrido total de 19.494)
- **Script reproducible:** `A_portal/scripts/audit_a1_sample100.py` (semilla `20261218`) y `A_portal/scripts/audit_a1_full_db.py`; salidas en `a1_sample100_results.json`, `a1_full_db_sweep.json` y `a1_muni_without_state.json`.
- **Estratos revisados (100 especies):** 20 endémicas, 15 amenazadas del Libro Rojo, 15 respaldo nivel 3, 10 respaldo nivel 5, 10 «Por confirmar», 10 cultivadas/introducidas, 10 con nombres comunes de obras, 10 al azar.
- **Hallazgos verificados:**
  - `A-006`: Contradicción en `wcvp.json` (`'ven': {'VEN': 'n'}` cuando `nat` lleva flag `[0, 2]` = `location_doubtful`) → afecta a `Epidendrum blepharistes` (`631431-1`) y `Podocarpus guatemalensis` (`204582-2`).
  - `A-007`: `Egletes florida` (`88864-2`, id `2398`) — único par entre 68.047 con municipio (`1903`, Arismendi, Sucre, `Ge: 2` por ejemplares IVIC `4905612540` y `4905623223`, San Juan de Las Galdonas `10.711111, -62.847222`) sin `SU` en `evidencia.json`.
  - Coherencia de `respaldo.json`, `conservacion.json`, `protologos.json`, `flora.json` y `evidencia.json` en el resto de las 100 especies: sin anomalías de integridad estructural.

### A2. Cotejo de transcripciones posteriores al 2026-12-16, Pittier (1926) y Lotes 1–2
- **Scripts reproducibles:** `audit_a2_sample.py`, `audit_a2_verify_text_and_pittier.py`, `audit_a2_pittier_and_trilla.py`, `audit_a2_pittier_deep.py`, `audit_a2_fvg_and_prot.py`, `audit_a2_fvg_ocr_verify.py`, `audit_a2_fvg_sealevel_and_vol2.py`, `audit_a2_fvg_v4_v2.py`.

| Obra / archivo auditado | Muestra | Verificación contra fuente | Errores / tasa estimada |
|---|---:|---|---|
| `isla_la_tortuga_veliz_2021.csv` | 15 | 15/15 texto digital PDF | 0/15 (0 %) |
| `hato_el_frio_rial_2006.csv` | 15 | 15/15 texto digital PDF | 0/15 (0 %) |
| `caparo_patios_rolas_lozada_2006.csv` | 15 | 15/15 texto digital PDF | 0/15 (0 %) |
| `margarita_coche_johnston_1909.csv` | 15 | 15/15 texto digital PDF | 0/15 (0 %) |
| `pantepui_huber_rull_2019.csv` | 15 | 15/15 texto digital PDF | 0/15 (0 %) |
| `vegetacion_herbacea_guayana_huber_2006.csv` | 15 | 15/15 texto PDF (`Cephalostemon afﬁnis` con ligadura `ﬁ` en p. 10) | 0/15 (0 %) |
| `la_trilla_leython_2002.csv` | 15 | 15/15 verificación visual sobre escaneo PDF pp. 8–11 (imp. 98–101) | 0/15 (0 %) |
| `protologos_ubicacion.csv` (Lotes 1–2) | 15 | 15/15 contra PDFs locales (incl. Loasaceae 2012) | 0/15 (0 %) |
| `flora_guayana_vol4_1998.csv` (Clusiaceae) | 15 | 15/15 contra `clusiaceae_ent.csv` | 0/15 (0 %) |
| `flora_guayana_vol2_1995.csv` | 15 (muestra) + barrido | Spot-check visual pp. 27, 260 OK; barrido DA≥200 halla 14 filas (4 `alt_min==alt_max`, p. ej. `Iresine diffusa` `500-500`) | Bajo en muestra; posible bug puntual de rango en DA |
| `flora_guayana_vol3_1997.csv` | 15 (muestra) + barrido | 9/9 OCR ≥p.273 + 2/2 Bignoniaceae OK; barrido detectó bug de salto `0–\nX m` confirmado visualmente en p. 532 (`Cordia collococca` `700-700`, `Cordia dentata` `600-600`) | Patrón puntual (~3–8 filas en DA; revisar 139 filas `alt_min==alt_max`) |
| `flora_guayana_vol5_1999.csv` | 15 (muestra) + barrido completo | **3/15 (20 %)** de la muestra tenían `alt_min` erróneo (`Gustavia augusta` `400-1000`, `Croton hirtus` `200-200`, `Sesbania exasperata` `200-200`). **Ampliación:** 56 menciones OCR de `near sea level to X(-Y) m` y 75 filas en DA con `alt_min ≥ 200` (74 con `alt_min == alt_max`). | **~15–20 %** de las especies de tierras bajas / **≥56 especies** (~150–250 filas) con `alt_min` truncado (`A-005`) |
| `pittier_1926_nombres.csv` → `nombres_comunes.json` | 40 (muestra) + **barrido 100 % (792 filas / 698 publicadas)** | 10/40 (25 %) marcadas en muestra inicial (5 `sin_cruce` por OCR/grafía, 1 guion `ama- rillo`, 1 página desplazada `Tabacote` p. 375→376). **Ampliación al 100 %:** 70 cadenas largas/párrafos (10,0 % de las 698 entradas publicadas), 47 cadenas con guion `- ` (6,7 %), 60 filas `sin_cruce` (7,6 % del CSV). | **~15–20 %** de entradas afectadas por fugas de prosa, guiones o OCR (`A-004`, `A-008`) |

### A3. Cifras del portal frente a `CLAUDE.md` y «Fuentes y método»
- **Script reproducible:** `A_portal/scripts/audit_a3_a5_a6.py` → `a3_a5_a6_summary.json`.
- **Cifras verificadas en `docs/` (`2ccb5d9ce219e6ca`):**
  - Especies aceptadas: **19.494**; sinónimos: **4.626**.
  - Origen (`bio`): Endémica **3.586**, Nativa **14.413**, Introducida **640**, Cultivada **355**, Por confirmar **500**.
  - Libro Rojo (Huérfano et al. 2020): `CR 93`, `EN 113`, `VU 246`, `EX 3`, `ER 1` (**456** en `THREAT_LR`, **452** solo CR/EN/VU — contradicción de redacción en `fuentes.js:190`, `A-013`), `NT 337`, `LC 686`, `DD 3.329`, `NE 14.686`.
  - UICN: `CR 99`, `EN 257`, `VU 374`, `EW 4` (**734** en `THREAT_IUCN`, **730** solo CR/EN/VU), `NT 150`, `LC 5.196`, `DD 429`, `NE 12.985`.
  - Respaldo: Nivel 1 **16.964**, Nivel 2 **1.373**, Nivel 3 **1.030**, Nivel 4 **0**, Nivel 5 **127** (POWO cuestionadas: **173**).
  - Obras regionales: **138**; protólogos: **615** spp. / **161** obras / **570** con estado; pares `reg` **44.366**, `pro` **1.597**, `regc` **162**, `res` **3**; citas especie-lugar **13.837** (4.451 spp.); municipios: **337** en capa, **13.960** spp., **68.047** pares; GPS **172.686** puntos; cultivadas GPS **758** puntos; `nombres_comunes.json` **1.573** spp.; descripciones GBIF **806** spp.

### A4. Trazabilidad en 5 zonas del explorador (prueba en vivo en `#/mapa`)
Probadas las 5 tipologías de zona en `http://localhost:8000/explorador/#/mapa`:
1. **Estado completo (`estado:NE`, Nueva Esparta):** `1.234` confirmadas, `0` potenciales; `?` (8, 1 exclusiva) y `Cultivada` (25, 3 exclusivas) desmarcadas por defecto; CSV exportado `flora_nueva_esparta.csv` = **1.234 filas** exactas. *(Nota: clic rápido `area=estado:NE` muestra `1.235` vs `1.234` en análisis detallado por 2 revisiones desmarcadas por defecto → `A-014`).*
2. **Área protegida (`anp:78`, PN Henri Pittier):** `923` directas + `2.993` potenciales (`3.916` combinadas).
3. **Cuenca (`cuencas:84`, Cuenca Caura):** `3.180` directas + `7.585` potenciales (`10.765` combinadas).
4. **Franja altitudinal (`pais:VE&alt=2000-3000`):** `5.545` directas + `1.716` potenciales (`7.261` combinadas).
5. **Municipio (`municipio:1903`, Arismendi, Sucre):** `584` directas + `1.775` potenciales (`2.359` combinadas); CSV exportado `flora_municipio_arismendi_sucre_.csv` = **2.359 filas** exactas.

En las 5 zonas los totales de barras, pestaña «Especies», gráficos y CSV coinciden exactamente y nunca mezclan `?`, cultivadas ni sin desglose en la presencia confirmada. Solo queda la decisión de diseño (`A-014`) sobre tener las dos barras de «Potencial» activadas por defecto en la lista y exportación CSV.

### A5. Citas bibliográficas (`citas_obras.csv` y `citas_protologos.csv` + 30 DOIs)
- **Scripts reproducibles:** `audit_a3_a5_a6.py`, `audit_a5_dois.py`, `audit_a5_doi_recheck.py` → `a5_doi_results.json`.
- **Resultados:**
  - **29 de 30 DOIs** verificados en Crossref/DataCite/`doi.org` resuelven con HTTP 200 y metadatos concordantes (incluido `10.1590/1981.81222016000300007` y `10.3100/1043-4534(2008)13[55:songo]2.0.co;2`).
  - **1 de 30 DOIs está roto (HTTP 404):** `10.15304/rr.id10128` (`san_eusebio_rangel_2024`, `A-010`), impreso en el PDF pero nunca depositado por *Recursos Rurais*.
  - `10.15304/rr.id7491` (`el_caimital_barinas_rangel_2021`): verificado visualmente en `Rangel_2021_El_Caimital_Barinas.pdf` p. 1 → **imprime `55-63`** (la cita del portal es correcta; el error `5-17` es de Crossref).
  - `10.1023/b:bioc.0000048447.40238.f2` (Zent & Zent 2004, `2453-2484` vs `2453-2483`): ya resuelto por decisión del autor en `CLAUDE.md` l. 114 (no es error).
  - Desajuste `citas_obras.csv` vs `obras.json` (`A-009`): falta `margarita_gonzalez_2007` (sale como «cita sin verificar ↗» en `#/fuentes`) y sobra la fila huérfana `guiana_shield_funk_2007`.

### A6. Higiene pública de `docs/`
- Hallazgos `A-001` (`protologos.json` / `#/fuentes`), `A-002` (`obras.json` `pdf_verificado`) y `A-003` (`Altura_ecosistemas_estados_web.geojson.bak` 19,31 MB + `_backup_pre_eco/` + `_backup_pre_rev/`).
- Sin claves privadas, rutas absolutas de usuario (`C:\Users\...`), ni comentarios internos expuestos en HTML/JS/CSS públicos.

### A7. La web en vivo (`http://localhost:8000/explorador/`)
- **Salud técnica:** 0 errores en consola, 0 respuestas 4xx/5xx en todas las rutas probadas.
- **Hallazgos en vivo:** `A-011` («en la Manual» en `taxon.js:752`), `A-012` (solapamientos y barra recortada en móvil 390×844 en `#/mapa`), `A-015` (`document.title` no se reinicia tras salir de una ficha), `A-016` (errata `config.js:348`, caja de búsqueda comprimida en listado de área a 1280×800, controles MapLibre GL en inglés, ausencia de modo oscuro).

---

## 3. Dudas abiertas (sin propuesta cerrada)

1. **Leyenda GPS en `Combretum decandrum` (`#/taxon/powo:170030-1`):** En la prueba en vivo el bloque de mapa mostró «4 registros GPS» junto a «5 coordenadas únicas». Conviene comprobar si una coordenada procede de una fuente adicional (p. ej. cultivada o lugar de obra) o si hay un desajuste en el conteo de registros vs. coordenadas únicas.
2. **Modo oscuro:** La interfaz actual no implementa tema oscuro ni `@media (prefers-color-scheme: dark)`. Queda a criterio del autor si desea mantener solo el tema claro o añadir modo oscuro antes de publicar.
3. **Barras de «Potencial» activadas por defecto en zonas sub-estatales (`A-014`):** Funcionalmente coherente con la leyenda y filtros, pero puede llevar a usuarios desprevenidos a descargar el CSV con potenciales incluidos si no las desmarcan.
