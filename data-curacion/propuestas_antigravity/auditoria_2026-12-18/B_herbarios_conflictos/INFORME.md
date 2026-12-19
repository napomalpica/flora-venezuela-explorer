# Fase B — Auditoría de conflictos de estado y altitud fuera de nicho en GBIF

**Fecha:** 2026-12-19  
**Entregables:**
- [`propuestas_conflictos.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/B_herbarios_conflictos/propuestas_conflictos.csv) (**272 propuestas con prueba verificada** de los 380 grupos «pendiente»)
- [`propuestas_nicho.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/B_herbarios_conflictos/propuestas_nicho.csv) (**157 propuestas con prueba verificada** de los 178 puntos fuera de nicho)
- Scripts y cachés reproducibles en `B_herbarios_conflictos/scripts/` (`b0_inventory.py`, `b1_fetch_gbif_api.py`, `b2_local_evidence.py`, `b6_generate_phase_b.py`) y `b1_gbif_api_cache.json` (**617/617 registros consultados en vivo** en la API pública de GBIF a `≤ 1 req/s`, 0 errores, sin descarga de imágenes).

---

## 1. Resumen cuantitativo

| Bloque auditado | Universo | Resueltos con prueba | Dudas abiertas | Con URL museo / GBIF | Con URL de imagen |
|---|---:|---:|---:|---:|---:|
| **Conflictos «pendiente»** (`conflictos_estado_gbif.csv`) | 380 | **272** (71,6 %) | 108 (28,4 %) | 380/380 (100 %) | 220/380 (57,9 %) |
| **Muestra de reglas automáticas** (30 `estado_declarado`, 20 `coordenada`, 9 `excluir`) | 59 | 59 auditados | — | 59/59 (100 %) | — |
| **Altitud fuera de nicho** (`altitud_fuera_de_nicho_gbif.csv`) | 178 | **157** (88,2 %) | 21 (11,8 %) | 178/178 (100 %) | — |

### Desglose de propuestas en `propuestas_conflictos.csv` (272 filas)
- **`estado_declarado`: 127** (`109` confianza `alta`, `18` `media`)
- **`coordenada`: 121** (`95` confianza `alta`, `26` `media`)
- **`excluir`: 24** (`24` confianza `alta`):
  - **1 localidad extranjera:** `MPEG` (`Serra do Aracá`, Estado do Amazonas, Brasil, mal etiquetada en Amazonas/Bolívar de Venezuela).
  - **3 ejemplares cultivados / jardín botánico:** `MO` (`Cultivado en Jardín Botánico, Ciudad Universitaria, Caracas`), `USF` (`1503313735`, El Consejo — la API viva reveló `occurrenceRemarks="CULTIVATED."`, `habitat="Cultivated by side of street."`), `FTG` (`La Miel`).
  - **20 grupos cuya etiqueta señala un tercer estado venezolano** incompatible tanto con `estado_declarado` como con `estado_coordenada` (p. ej. 5 grupos de `MO` en **Los Roques** (`DE`) con `estado_declarado=DF` y coordenada en el mar; `FTG` en **Clarines / Río Unare** (`AN`) con `decl=PO, coord=AM`; `FTG` en **Los Teques** (`MI`) con `decl=LA, coord=ZU`; `INHS` en **Aroa** (`YA`) con `decl=FA, coord=SU`; `US` en **PN Dinira** (`LA`) con `decl=ME, coord=TR`; `MO` en **Edo. Anzoátegui** (`AN`) con `decl=MI/SU`; `MO` en **Edo. Yaracuy** (`YA`) con `decl=BO, coord=LA`; `UFVJM` en **Territorio Federal Amazonas** (`AM`) con `decl=AN, coord=CO`).

### Desglose de propuestas en `propuestas_nicho.csv` (157 filas)
- **`excluir`: 100** — agrupados en 4 causas probadas:
  1. **Desfase altitudinal etiqueta vs. relieve SRTM ≥ 500 m (41 puntos):** p. ej. `Abuta steyermarkii` (`MO`, Neblina Camp 5: etiqueta `1.250 m`, coordenada cae en escarpe de `2.300 m`); `Aetheolaena longepenicillata` (`INBIO`, Páramo Zumbador: etiqueta `2.851 m`, coordenada cae a `1.300 m`); `Ascogrammitis clavigera` (`AU`, Guaramacal: etiqueta `2.750 m`, coordenada cae a `1.500 m`); `Besleria connata` (`IVIC`, Mérida–El Morro: etiqueta `2.025 m`, coordenada cae a `3.700 m`).
  2. **Coordenadas vagas / centroides erróneos sin altitud impresa (~45 puntos):** p. ej. 4 especies de tierras bajas con `"near Barinitas"` / `"Barinitas"` (real ~500 m) georreferenciadas a `2.500 m` (`Aristolochia odoratissima`, `Dichapetalum rugosum`, `Gonzalagunia cornifolia`, `Guazuma ulmifolia`); 2 colectas de Spruce en el Casiquiare/Guainía (`CJBG`, ~100 m) georreferenciadas a `1.700 m` (`Discocarpus spruceanus`, `Henriettea martiusii`); `Espeletia schultzii` (`US`) en `"Maracaibo"` (`100 m`, puerto histórico); `Geranium stoloniferum` (`MA`) con etiqueta de Guaramacal (Trujillo) pero coordenada en Zulia a `100 m`; `"No locality information available"` (`LD`, `Cystopteris fragilis`, `Elaphoglossum lindenii`).
  3. **Localidad extranjera / cultivada:** p. ej. `Cortaderia roraimensis` (`MPEG`, `"Parque Nacional do Pico da Neblina"`, lado brasileño a `100 m`).
  4. **Disyunción ecológica extrema incompatible (posible mala determinación):** p. ej. `Andinocleome moritziana` (`INBIO`, especie andina de `1.600–3.600 m` citada en selva inundable de Misión Río Mavaca a `202 m`); `Axonopus chimantensis` (`K`, endémica tepuyana de `1.900–2.200 m` citada en sabana del bajo Río Siapa a `125 m`).
- **`mantener`: 57** — registros cuya **altitud impresa en etiqueta coincide con el relieve SRTM (< 500 m de diferencia)**, en localidades precisas y ecológicamente plausibles (p. ej. ruderales/arvense como `Alternanthera paronychioides` a `1.497 m` en Altos de Pipe, `Erigeron bonariensis` a `3.828 m` entre Mucuchíes y Pico El Águila, `Brassica juncea` a `2.730 m` en Tuñame; colectas legítimas en bosques nublados y cumbres como `Acianthera ciliata` a `2.350 m` en San Eusebio–La Carbonera, `Eleocharis mutata` a `1.856 m` en Laguna Negra de Guaramacal, `Hymenophyllum trichomanoides` a `3.600 m` en Laguna Negra de Santo Domingo, `Ouratea steyermarkii` y `Palicourea maguireorum` en la cumbre de Meseta de Jaua).

---

## 2. Evaluación de precisión de las reglas automáticas (`conflictos_estado_gbif.csv`, muestra n = 59)

Se sorteó una muestra estratificada (semilla `20261218`) de **59 grupos ya decididos automáticamente**: 30 `estado_declarado`, 20 `coordenada` y los **9 `excluir`** existentes en el archivo.

| Decisión automática | Revisados | Errores detectados | Tasa de error medida | Precisión |
|---|---:|---:|---:|---:|
| `excluir` | 9 | **0** | **0,0 %** | **100,0 %** |
| `coordenada` | 20 | **1** | **5,0 %** | **95,0 %** |
| `estado_declarado` | 30 | **3 claros (+ 1 dudoso/fronterizo)** | **10,0 % (13,3 % estricto)** | **86,7–90,0 %** |
| **Total muestra** | **59** | **4 claros (+ 1 fronterizo)** | **6,8 % (8,5 % estricto)** | **91,5–93,2 %** |

### Casos erróneos concretos detectados en la muestra automática
1. **Error en `estado_declarado` — `#13` (`Davidse & González 14632`, `decl=BO`, `coord=AP`, 26,6 km):** La etiqueta literal dice `apure distriti pedro camejo northern end of the galeras de cinaurco ca 62 airline km nne of puerto paez` (confirmado por 54 colectas del mismo día en `AP` y 2 duplicados en `AP`). La regla decidió `estado_declarado` (`BO`) basándose únicamente en `catalogo_apoya_declarado`; debe ser **`coordenada` (`AP`)**.
2. **Error en `estado_declarado` — `#20` (`NY`, `Gentry & Berry 14714`, `decl=BO`, `coord=AM`, 22,6 km):** Etiqueta: `Ca. 30 km N of Puerto Ayacucho; laja outcrop beside road` (Amazonas `AM`). La regla decidió `estado_declarado` (`BO`) solo por `catalogo_apoya_declarado`, **contradiciéndose a sí misma** con el grupo `#41` (`VEN`, `Gentry & Berry 14717`, la **misma colecta, fecha y localidad exacta**), al que asignó `coordenada` (`AM`) solo por `catalogo_apoya_coordenada`.
3. **Error en `estado_declarado` — `#3` (`IVIC 25507/25508`, `gbifID 4905652552/4905652554`, `decl=TR`, `coord=BA`, 49,4 km):** La etiqueta dice `ESTADO TRUJILLO. En la carretera de Ejido a Jají, entrada al sector Portachuelo`. **Ejido–Jají está en Mérida (`ME`)**, ni en Trujillo ni en Barinas (la longitud `-70.32275` tiene un error de 1° respecto a `-71.32275`, que cae justo en la carretera Ejido–Jají). Debe ser **`excluir`**.
4. **Error en `coordenada` — `#42` (`FTG`, `D. McJunkin 1306`, `gbifID 216060405`, `decl=AR`, `coord=MI`, 11,3 km):** Etiqueta: `Collected 3 km S of Ocumare.` (`stateProvince=Aragua`). Error clásico de homónimo al georreferenciar «Ocumare» (Ocumare de la Costa, `AR`) a **Ocumare del Tuy** (`MI`, `10.1182, -66.7751`). Debe ser **`estado_declarado` (`AR`)**.
5. **Caso fronterizo en `estado_declarado` — `#0` (`FTG`, `R. Wingfield 7251`, `gbifID 122972154`, `decl=FA`, `coord=YA`, 33,6 km):** `near the Rio yaracuy at the edge of the newly cleared land of the projected railway ground` — zona limítrofe Falcón/Yaracuy (boca del río Yaracuy / vía férrea Palma Sola–Tucacas); la coordenada `10.3333, -68.75` es el centroide genérico de San Felipe (`YA`).

**Lección metodológica para `calidad_gbif.py`:** Las decisiones automáticas basadas exclusivamente en **`catalogo_apoya_declarado` / `catalogo_apoya_coordenada`** (sin apoyo de localidad ni duplicados) concentran la mayoría de los errores en `estado_declarado`, pues una especie de distribución amplia puede figurar en el Catálogo en uno o ambos estados vecinos por azar de muestreo. Conviene exigir al menos una pista geográfica directa (topónimo, duplicado o itinerario) o degradar los casos con pista única del Catálogo a `pendiente`.

---

## 3. Dudas abiertas (no incluidas como propuesta en los CSV)

- **108 grupos «pendiente» de `conflictos_estado_gbif.csv`** (listados completos en `b6_audit_summary.json` → `pendientes_dudas_list`): incluyen 19 grupos con localidad completamente vacía `(vacía)`, colectas en zonas limítrofes genuinas sin topónimo decisivo (p. ej. `Sierra de Maigualida` entre AM/BO, `Cerro San Borja` en el límite Orinoco BO/AM, `Hato Viejo`, `14 km SW La Encrucijada`) o casos donde la localidad y el itinerario requieren lectura directa de la etiqueta manuscrita en la foto del pliego.
- **21 puntos de `altitud_fuera_de_nicho_gbif.csv`** (listados en `b6_audit_summary.json` → `nicho_dudas_list`): ejemplares con localidad específica pero **sin altitud impresa en la etiqueta**, donde no es posible probar sin ver la fotografía del pliego o la determinación del especialista si se trata de una ampliación altitudinal real o de una georreferenciación imprecisa.
