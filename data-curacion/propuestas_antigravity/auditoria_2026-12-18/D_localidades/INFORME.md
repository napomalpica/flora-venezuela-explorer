# Fase D — Duplicados entre herbarios, itinerarios imposibles y georreferenciación punto-radio

**Fecha:** 2026-12-19  
**Entregables:**
- [`duplicados.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/D_localidades/duplicados.csv) (**12.190 filas**: `369` conflictos > 25 km entre duplicados válidos + `11.821` herencias de coordenadas válidas hacia duplicados sin coordenadas o descartados)
- [`itinerarios.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/D_localidades/itinerarios.csv) (**529 eventos** de colector + misma fecha exacta separados > 150 km; **266 outliers claros** `n_grupo_mayor ≥ 3` vs `n_grupo_menor = 1`, con los 20 casos principales verificados en la API viva de GBIF en `d4_d2_top20_verified.json`)
- [`georreferencias.csv`](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/auditoria_2026-12-18/D_localidades/georreferencias.csv) (**278 propuestas punto-radio ≤ 20 km** según Chapman & Wieczorek 2020 para **251 especies prioritarias** — endémicas, amenazadas Libro Rojo o Nivel 3 — incluyendo **111 registros** que dan el primer punto GPS válido a **105 especies con 0 puntos GPS**)
- Scripts reproducibles de solo lectura en `D_localidades/scripts/` (`d1_d2_d3_local_mine.py`, `d4_verify_top_d2_and_nominatim.py`).

---

## 1. Universo analizado

Se analizaron en solo lectura los **312.247 registros de `gbif_venezuela.zip`** y los **46.925 registros de `pteridoportal.zip`**:
- Un hallazgo estructural relevante: `gbif_venezuela.zip` fue descargado con `hasCoordinate=true` (`0` filas sin latitud), mientras que `pteridoportal.zip` contiene **24.790 ejemplares sin coordenadas**.
- Sin embargo, entre GBIF y PteridoPortal existen **116.074 registros** que actualmente carecen de punto GPS válido en el portal (sin coordenadas en PteridoPortal, coordenadas de relleno/centroide, incertidumbre > 20 km, conflicto de estado o fuera de tierra), de los cuales **3.875** pertenecen a especies prioritarias (endémicas, amenazadas del Libro Rojo o nivel 3) con localidad textual detallada y estado declarado.

---

## 2. Resultados por subsección (D1–D3)

### D1. Duplicados entre herbarios (`duplicados.csv`)
Emparejamiento estricto por colector normalizado (apellido + inicial), número limpio de ≥ 3 dígitos (sin `|` de INBIO ni discrepancias de sufijo), misma familia taxonómica, año compatible (`±2` años) y ≥ 2 instituciones distintas:
- **`heredar_coordenada`: 11.821 registros** sin coordenada válida (PteridoPortal sin lat/lon, o GBIF con coordenada de relleno/conflicto/> 20 km) cuyo duplicado en otro herbario aporta una coordenada válida concordante (dispersión ≤ 15 km entre todos los duplicados válidos, sin contradecir el estado declarado). **59 especies** que actualmente tienen **0 puntos GPS válidos** ganarían su primer punto cartográfico mediante herencia directa de duplicados.
- **`conflicto_duplicados`: 369 pares** de duplicados en distintas instituciones donde ambos tienen coordenadas aparentemente válidas dentro de Venezuela, pero discrepan **más de 25 km** entre sí (candidatos directos a auditoría de georreferenciación divergente).

### D2. Itinerarios imposibles en un mismo día (`itinerarios.csv`)
Agrupación de registros GPS válidos de GBIF por colector estricto y fecha exacta `YYYY-MM-DD` (descartando fechas genéricas `-01-01`):
- **529 eventos** con colectas del mismo colector en el mismo día separadas **> 150 km**.
- **266 eventos con outlier individual claro** (`n_grupo_mayor ≥ 3` frente a `n_grupo_menor = 1`).
- **Hallazgo crítico:** Este método detecta **errores severos de coordenadas DENTRO DEL MISMO ESTADO** que ninguna regla de conflicto de estado puede atrapar, como verificó la API viva de GBIF sobre los 20 casos principales:
  - `1983-02-07`, **J. A. Steyermark** (`MO 1260141693`): 197 colectas en el Macizo del Chimantá (`BO`) frente a 1 punto **333,6 km** desplazado *también en Bolívar* cuya etiqueta dice `Macizo del Chimantá`.
  - `1982-11-25`, **G. Davidse** (`MNCR 45895915`): 189 colectas en Guayaraca (`BO`) frente a 1 punto **331,9 km** desplazado *también en Bolívar* cuya etiqueta dice `Guayaraca`.
  - `1984-07-09`, **G. Davidse & J. S. Miller** (`INBIO 4603434613`): 216 colectas en Cerro de la Neblina (`AM`) frente a 1 punto en `BO` a **612,1 km** cuya etiqueta dice `Neblina Massif, Canyon grande, along the Río Mawarinuma`.
  - `1982-11-13`, **G. Davidse & A. C. González** (`INBIO 4603424793`): 258 colectas en Cerro San Isidro (`TA`) frente a 1 punto en `BA` a **220,5 km** cuya etiqueta dice `Southern slope of Cerro San Isidro`.
  - `1978-04-16`, **G. Davidse & O. Huber** (`K 4602077036`): 134 colectas cerca de Puerto Ayacucho (`AM`) frente a 1 punto en `GU` a **328,0 km** cuya etiqueta dice `Atures, 22 km S of Puerto Ayacucho`.
  - `1988-10-16`, **R. L. Liesner** (`NY 2235432079`): 152 colectas en Cerro Aracamuni (`AM`) frente a 4 puntos a **256,5 km** *también en Amazonas*.

### D3. Georreferenciación punto-radio (`georreferencias.csv`)
Siguiendo **Chapman & Wieczorek (2020)** sobre especies prioritarias (`Endémica`, `Libro Rojo`, `Nivel 3`) con ≤ 5 puntos GPS válidos actuales, usando exclusivamente fuentes verificadas del propio proyecto y clústeres GBIF muy compactos (≥ 3 ejemplares válidos con radio ≤ 5 km) y descartando toda incertidumbre > 20 km:
- **278 propuestas inequívocas** para **251 especies prioritarias** (`186` desde polígonos/centroides curados de `zonas_regionales.geojson`, `79` desde clústeres compactos GBIF `n ≥ 3` y `13` desde `lugares_mapa.csv`).
- **111 de esas propuestas** otorgan el **primer punto GPS en el mapa a 105 especies prioritarias que actualmente tienen 0 puntos GPS**, entre ellas endémicas amenazadas como **`Pachira mawarinumae`** (`Endémica; LR: CR`, rescatada de coordenada de relleno hacia `Río Mawarinuma`, `0.83, -66.11 ± 2.000 m`), **`Symplocos yapacanensis`** (`Endémica; LR: NT`, `Cerro Yapacana`, `3.69069, -66.79431 ± 12.395 m`), **`Ruellia pterocaulon`** (`Endémica; LR: NT`, `6.91667, -66.5 ± 7.001 m`), **`Hymenopus hispidus`** (`Endémica`, `Cerro Aracamuni`), **`Neea liesneri`** y **`Clusia donramonii`**.

---

## 3. Dudas abiertas y alcance futuro

- **Ejemplares de GBIF sin coordenadas (`hasCoordinate=false`):** No figuran en la descarga local `gbif_venezuela.zip`. Si el autor decide incorporar en una futura iteración los ejemplares sin coordenadas de GBIF para especies endémicas/amenazadas sin mapa, el mismo flujo punto-radio (`D3`) y herencia de duplicados (`D1`) puede aplicarse directamente sobre ellos.
- **Eventos D2 con `n_grupo_mayor < 3` o dos bloques comparables (263 de 529):** Pueden corresponder a dos expediciones de co-colectores distintos con mismo apellido/inicial o fechas de colecta con día de inicio de campaña repetido; se dejan marcados como `revisar_ambos_puntos` y no como exclusión directa.
