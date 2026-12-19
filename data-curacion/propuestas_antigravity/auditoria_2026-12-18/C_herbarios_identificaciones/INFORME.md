# Fase C — Auditoría de identificaciones de herbario (Respaldo nivel 3)

**Fecha:** 2026-12-19  
**Entregables:**
- [`propuestas.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/C_herbarios_identificaciones/propuestas.csv) (**306 propuestas con prueba verificada**; 306/306 con `url_museo` y **213/306 con `url_imagen`** directa al pliego de herbario)
- Scripts y cachés reproducibles en `C_herbarios_identificaciones/scripts/` (`c1_full_match_and_triage.py`, `c2_fetch_gbif_api.py`, `c3_generate_phase_c.py`) y `c2_gbif_api_cache.json` (**442/442 especies prioritarias verificadas en vivo** en la API pública de GBIF a `≤ 1 req/s`, 0 errores).

---

## 1. Universo auditado y priorización

El portal registra **1.030 especies con respaldo nivel 3** («Solo herbario en GBIF o PteridoPortal», sin POWO ni obras venezolanas). El cruce exacto con `generar_ocurrencias_gps.match_species_id` emparejó **1.030/1.030 especies (1.924 ejemplares)** entre GBIF y PteridoPortal:
- **373 especies «Por confirmar»** (`bio = 4`), **647 nativas** (`bio = 1`) y **10 cultivadas** (`bio = 3`, las 10 ya correctamente clasificadas como cultivadas por el portal, procedentes del Jardín Botánico de Caracas, Jardín Botánico del Orinoco, Arboreto UCV y jardín de Steyermark).
- **898 especies (87,2 %)** descansan en **1 o 2 ejemplares** en toda Venezuela.
- Se consultó en vivo la API pública de GBIF para las **442 especies prioritarias** (todas las «Por confirmar» con ejemplar GBIF, todas las que presentaron redeterminación en duplicados de la misma familia, todos los ejemplares tipo y todas las extraneotropicales).

---

## 2. Resumen de propuestas en `propuestas.csv` (306 filas)

| Hallazgo | Propuesta | Casos | Descripción y prueba |
|---|---|---:|---|
| `redeterminado_en_duplicado_especialista` | **`excluir`** | **61** | La especie solo tiene **1 ejemplar en Venezuela**, y un duplicado exacto (mismo colector, número limpio, año y familia) en otro herbario fue redeterminado por un especialista nombrado como otra especie aceptada. |
| `redeterminado_en_gbif_vivo` | **`excluir`** | **6** | La API viva de GBIF para el **mismo `gbifID`** (único ejemplar venezolano) ya lo muestra bajo otra especie aceptada tras actualización del museo posterior a la descarga del 2026-11-22 (`Cestrum tenuifolium`, `Croton argyrophyllus`, `Hymenophyllum lineare`, `Mouriri bahiensis`, `Opuntia grossieana`, `Phyllanthus niruri`). |
| `cultivada_en_etiqueta_viva` | **`marcar_cultivada`** | **1** | La etiqueta/hábitat en la API viva de GBIF indica planta cultivada en una especie que figura sin `bio=3`. |
| `redeterminado_en_duplicado_unico` | **`revisar_exclusion`** | **41** | Especie con **1 solo ejemplar en Venezuela** cuyo duplicado exacto en otro herbario figura archivado bajo otra especie aceptada (sin determinador explícito en el campo `identifiedBy` del duplicado). |
| `redeterminado_en_duplicado_parcial` | **`revisar_identificacion`** | **90** | Al menos 1 de los ejemplares de la especie tiene duplicado exacto en otro herbario determinado como otra especie (requiere revisar los demás pliegos antes de excluir la especie completa). |
| `redeterminado_en_gbif_vivo` | **`revisar_identificacion`** | **5** | El mismo `gbifID` fue actualizado en la API viva de GBIF a otra especie (`Adiantum tetraphyllum`, `Croton xanthochylus`, `Mabea caudata`, `Pecluma plumula`, `Smilax cumanensis`), pero existen otros ejemplares en el portal. |
| `por_confirmar_sin_determinador_ni_vecinos` | **`revisar_identificacion`** | **74** | Especies «Por confirmar» con 1–2 ejemplares, `identifiedBy` vacío en la API viva y ausentes en todos los países vecinos según WCVP (candidatas prioritarias a inspección visual del pliego). |
| `ejemplar_tipo_venezuela` | **`mantener_y_revisar_protologo`** | **17** | Especies nivel 3 con ejemplar tipo auténtico en Venezuela (`Holotype`, `Isotype`, `Syntype`, `Type Collection`) sin redeterminación contradictoria (p. ej. `Philodendron meraense` MO Holotype, `Cremastosperma stenophyllum` INBIO Isotype, `Anthodiscus klugii` INPA Isotype, `Astrocasia jacobinensis` INPA Isotype, `Elaphoglossum xanthoneuron` US Type). |
| `determinacion_reciente_con_vecinos` | **`mantener`** | **11** | Determinación reciente (≥ 1995) por especialista nombrado en la API viva, sin duplicados contradictorios y con presencia nativa confirmada por POWO en un país vecino. |

---

## 3. Ejemplos destacados de redeterminaciones por monógrafos (`excluir`)

Entre las **67 propuestas directas de exclusión** destacan determinaciones de los principales monógrafos neotropicales sobre duplicados exactos del único pliego venezolano:
- **`Cyperus floridanus`** (`IVIC`, `Á. Fernández 29846`) → duplicado en `NY` redeterminado por **G. C. Tucker (2022)** como `Cyperus fuligineus`.
- **`Calliandra fasciculata`** (`CM`, `Steyermark 122571`) → duplicado en `NY` redeterminado por **R. C. Barneby (1990)** como `Calliandra riparia`.
- **`Macrolobium brevense`** (`BRIT`, `Liesner 15764`) → duplicado en `MO` redeterminado por **A. M. Trujillo López (2025)** como `Macrolobium gracile`; y **`Macrolobium machaerioides`** (`NY`, `Morillo 8839`) → duplicado en `US` también redeterminado por **Trujillo**.
- **`Miconia andersonii`** (`NY`, `Nee 30665`), **`Miconia eriodonta`** (`NY`, `Liesner 21458`) y **`Miconia multinervia`** (`TCD`, `Fendler 415`) → duplicados en `US`/`ANSP` redeterminados por **John J. Wurdack**.
- **`Palicourea lasiantha`** (`MO`, `A. Castillo 1449`) y **`Palicourea ownbeyi`** (`K`, `Edwards 98`) → duplicados en `MO` redeterminados por **C. M. Taylor**.
- **`Passiflora hirtiflora`** (`UEFS`, `Dorr 7551`) → duplicado en `US` redeterminado por **J. M. MacDougal**.
- **`Sapium argutum`** (`F`, `Marcano-Berti 63`) → duplicado en `US` redeterminado por **R. Ch. Kruijt** como `Sapium jenmanii`.
- **`Blechnum guayanense`** (`NY`, `Maguire 53809`) → duplicado en `US` redeterminado por **D. B. Lellinger** como `Blechnum occidentale`; **`Blechnum ryanii`** (`F`, `Vogl 1094`) → redeterminado por **S. Molino** como `Blechnum cordatum`.
- **`Rhynchospora cephalotoides`** (`NY`, `R. Gonto 3906`) → duplicado en `IVIC` determinado por la propia colectora **Reina Gonto (2010)** como `Rhynchospora cephalotes` (error de transcripción del epíteto en `NY`).
- **`Dracontium prancei`** (`MO`, `Stergios & Delgado`) → duplicado en `PORT` redeterminado por **G. H. Zhu (1996)** como `Dracontium polyphyllum`.
- **`Piper obtusilimbum`** (`NY`, `W. W. Thomas 3007`) → duplicado en `US` redeterminado por **R. Callejas**; **`Pilocarpus pauciflorus`** (`F`, `Steyermark 87998`) → duplicado en `US` redeterminado por **Kaastra**; **`Myrcia eveae`** (`K`, `Stannard 424`) → duplicado en `JBRJ` redeterminado por **M. Sobral**; **`Adelobotrys rachidotrichus`** (`NY`, `Sanoja 3338`) → duplicado en `IVIC` redeterminado por **L. Schulman**.

*(Nota metodológica: el filtro exigió coincidencia exacta de apellido de colector, número limpio sin separadores `|` de INBIO ni discrepancia de sufijo literal `A/B`, año compatible `±1` y misma familia taxonómica, eliminando colisiones de numeración).*

---

## 4. Dudas abiertas

- **176 especies «Por confirmar» auditadas en la API viva** que no presentan redeterminaciones en duplicados, ni son ejemplares tipo, ni carecen de determinador/vecinos de forma concluyente: su confirmación o descarte definitivo exige la inspección taxonómica de las fotografías de los pliegos por un especialista de cada familia.
- **588 especies nivel 3 con `bio = 1` (Nativa)** que cuentan con presencia confirmada en países vecinos por POWO y sin redeterminaciones contradictorias en duplicados locales: quedan fuera de la lista prioritaria de riesgo pero se mantienen correctamente separadas en Nivel 3 en el explorador.
