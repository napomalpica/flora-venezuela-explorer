# Informe — Tarea 7 (`duplicados_v2`): limpieza de coordenadas de duplicados

**Fecha:** 2026-12-19  
**Carpeta:** `data-curacion/propuestas_antigravity/duplicados_v2/`  
**Reglas respetadas:** Ningún archivo fuera de `duplicados_v2/` fue modificado; todos los registros se comprobaron contra `data-fuentes/gbif_venezuela.zip`, `data-fuentes/SymbOutput_2026-11-23_072818_DwC-A.zip`, `data-wcvp/wcvp (3).zip`, `docs/data/ocurrencias_gps.json` y las cachés/tablas de calidad (`calidad_gbif.json`, `calidad_pteridoportal.json`, `coordenadas_erroneas_gbif.csv`, `coordenadas_relleno.csv`, `conflictos_estado_gbif.csv`).

---

## 1. Hallazgo principal (explicación matemática y botánica)

Al aplicar el filtro de `README.md` sobre `D_localidades/duplicados.csv` (`11.821` filas `heredar_coordenada`), se reprodujeron exactamente las cifras indicadas:

- **10.626 filas** ya tienen un punto de esa misma especie a `≤ 1 km` en `docs/data/ocurrencias_gps.json` (descartadas por no aportar novedad).
- **1.195 filas restantes** (`872` puntos nuevos aparentes de `699` especies, `48` de ellas sin ningún punto hasta ahora), correspondientes a `2.068` identificadores únicos (`1.534` de GBIF + `534` de PteridoPortal; **100 % cargados desde los archivos zip originales**, `0` faltantes).

Al evaluar las **1.195 filas** contra las 4 reglas obligatorias de la tarea 7, **0 filas cumplen todas las reglas (`heredadas.csv` queda con 0 registros)**:

| Destino | Filas | % de 1.195 | Explicación exacta |
|---|---:|---:|---|
| [`heredadas.csv`](heredadas.csv) | **0** | 0,0 % | Ningún registro cumple simultáneamente las 4 reglas sin haber entrado ya en `ocurrencias_gps.json`. |
| [`identificacion_discrepante.csv`](identificacion_discrepante.csv) | **856** | **71,6 %** | Los dos duplicados están determinados como **especies aceptadas distintas** en `wcvp (3).zip` (**0 de 856** son sinónimos WCVP). Incluye el caso final `1424764444 ← 4850510397`: el ejemplar de `F` es *Weinmannia balbisiana* Kunth y el de `K` (`det. F. Fajardo Gutiérrez`) es *W. laurina* var. *pseudolaurina* (Woodson) Bernardi (`= W. laurina` en WCVP; el backbone de GBIF lo había fundido en `species = Weinmannia balbisana`). |
| [`descartadas.csv`](descartadas.csv) | **339** | **28,4 %** | **335 de 339** tienen su coordenada fuente **ya rechazada por `calidad_gbif` / `calidad_pteridoportal`** (principalmente `altitud_discordante` —coordenada aproximada a > 800 m del SRTM—, más `altitud_fuera_de_nicho` y `coordenada_erronea`; además 25 tenían discrepancia de fecha y 8 de número/sufijo). Las **4 restantes** sin marca en `calidad_gbif` son: 1 centroide urbano de Ciudad Bolívar (`8.13, -63.55` en localidad `"Bolivar"`, *Talisia retusa*), 2 con localidad fuente meramente estatal (`"Merida."`, *Ctenitis submarginalis*) y 1 en `coordenadas_erroneas_gbif.csv` (*Pagamea pauciflora*, `5130201692`). |
| **Total comprobado** | **1.195** | **100,0 %** | **100 % de las filas explicadas.** |

### Por qué es inevitable este resultado
Si un ejemplar destino `D` (sin coordenada) y su duplicado fuente `F` (con coordenada) son de la **misma especie aceptada en WCVP** (regla 4) y la coordenada de `F` **pasa todos los controles de calidad del portal** (regla 3), entonces esa coordenada **ya figura en `docs/data/ocurrencias_gps.json`** (los 10.626 casos descartados al principio). Los únicos 1.195 casos que sobrevivían al filtro de 1 km lo hacían precisamente porque: (a) `D` y `F` pertenecen a **especies distintas** (`856`), o (b) la coordenada de `F` había sido **filtrada por `calidad_gbif`** (`335`), o (c) era centroide/errónea/sin localidad (`4`).

### Qué ocurrió con las 48 especies «sin ningún punto hasta ahora» (`68` filas)
- **47 de las 48 especies (`66` filas):** todas son **`identificacion_discrepante`** (el duplicado georreferenciado está determinado como otra especie, p. ej. *Elaphoglossum pachyphyllum* vs. *E. sporadolepis*, *Cuphea ciliata* vs. *C. gracilis*, *Byrsonima perseifolia* vs. *B. japurensis*, *Swartzia leiocalycina* vs. *S. aymardii*). Heredar esas coordenadas habría introducido 47 especies falsamente georreferenciadas en el mapa.
- **1 de las 48 especies (`2` filas):** la coordenada fuente ya había sido descartada por `calidad_gbif` como `altitud_discordante`.

---

## 2. Desglose de motivos en `descartadas.csv` (`339` filas)

| Motivo principal registrado | Filas |
|---|---:|
| `fuente_rechazada_por_calidad_gbif:altitud_discordante` | 292 |
| `dia_distinto` (todos con fuente también marcada `altitud_discordante` en `calidad_gbif`) | 21 |
| `fuente_rechazada_por_calidad_gbif:altitud_fuera_de_nicho` | 9 |
| `numero_o_sufijo_distinto` (`75515` vs `75515-A`, `17586-a` vs `17586`, `752-312` vs `752-313`, etc.; también con fuente `altitud_discordante`) | 8 |
| `mes_distinto` | 3 |
| `fuente_en_coordenadas_erroneas_gbif` | 2 |
| `fuente_sin_localidad_escrita` (`"Merida."`) | 2 |
| `anio_distinto` (`1958-11-08` vs `1957-11-08`) | 1 |
| `fuente_centroide:centroide Ciudad Bolívar_localidad_generica` (`8.1300, -63.5500`) | 1 |

---

## 3. Comprobación obligatoria de 20 filas al azar (reabriendo los zip originales)

Se reabrieron directamente `data-fuentes/gbif_venezuela.zip`, `data-fuentes/SymbOutput_2026-11-23_072818_DwC-A.zip`, `calidad_gbif.json` y `wcvp (3).zip` para 20 filas al azar (`scripts/05_audit_first_points_and_20_sample.py` → `auditoria_20_aleatorias.json`). **Resultado: 20/20 coinciden (0 fallos).**

| Tabla | Fila CSV | Destino ← Fuente | Qué dice la fuente original | ¿Coincide? |
|---|---:|---|---|---|
| `identificacion_discrepante.csv` | 857 | `1424764444` ← `4850510397` | Dest = *Weinmannia balbisiana* (F); Src = *W. laurina* var. *pseudolaurina* (K, det. F. Fajardo Gutiérrez; WCVP = *W. laurina*) | SI |
| `identificacion_discrepante.csv` | 708 | `PP1320918` ← `1456346042` | Dest = *Cochlidium connellii*; Src = *C. attenuatum* (det. L. E. Bishop) | SI |
| `descartadas.csv` | 226 | `PP34935` ← `1456107381` | Src `1456107381` en `calidad_gbif`: `['altitud_discordante']` (*Pterozonium terrestre* #74908) | SI |
| `descartadas.csv` | 193 | `PP530529` ← `1456247173` | Src `1456247173` en `calidad_gbif`: `['altitud_discordante']` (*Melpomene xiphopteroides* #59910) | SI |
| `identificacion_discrepante.csv` | 652 | `PP36866` ← `1456483067` | Dest = *Adiantum obliquum* (det. Maxon); Src = *A. petiolatum* | SI |
| `descartadas.csv` | 255 | `PP1327174` ← `1456257592` | Src `1456257592` en `calidad_gbif`: `['altitud_discordante']` (*Cyathea demissa* #31126) | SI |
| `identificacion_discrepante.csv` | 322 | `1990705928` ← `5887421638` | Dest = *Myriopteris microphylla* (det. M. Ponce); Src = *M. moritziana* | SI |
| `identificacion_discrepante.csv` | 364 | `2592223354` ← `1260821621` | Dest = *Oxandra espintana*; Src = *O. asbeckii* (det. G. E. Schatz) | SI |
| `identificacion_discrepante.csv` | 421 | `PP1550989` ← `1321743787` | Dest = *Eupodium laeve*; Src = *E. pittieri* (det. L. J. Dorr) | SI |
| `identificacion_discrepante.csv` | 765 | `1981500470` ← `1260771572` | Dest = *Actinostachys pennula*; Src = *A. subtrijuga* (det. Mickel) | SI |
| `descartadas.csv` | 119 | `1228238371` ← `5068164582` | Dest #21317 (`1987-02-02`) vs Src #21317 (`1987-02-22`, además `altitud_discordante`) | SI |
| `descartadas.csv` | 82 | `PP3705194` ← `1258507189` | Src `1258507189` en `calidad_gbif`: `['altitud_discordante']` (*Diplazium pedatum* #5482) | SI |
| `descartadas.csv` | 169 | `1500186652` ← `1456345262` | Src `1456345262` en `calidad_gbif`: `['altitud_discordante']` (*Jamesonia paucifolia* #59607) | SI |
| `descartadas.csv` | 294 | `PP1327686` ← `1456290233` | Src `1456290233` en `calidad_gbif`: `['altitud_discordante']` (*Cyathea platylepis* #74905) | SI |
| `identificacion_discrepante.csv` | 227 | `PP1508320` ← `4514283537` | Dest = *Danaea geniculata*; Src = *D. trinitatensis* (det. H. Tuomisto & J. Keskiniva) | SI |
| `identificacion_discrepante.csv` | 673 | `PP693142` ← `1320072811` | Dest = *Selaginella scalariformis*; Src = *S. roraimensis* | SI |
| `identificacion_discrepante.csv` | 382 | `PP2219233` ← `2235403803` | Dest = *Cyathea conjugata*; Src = *C. tryonorum* | SI |
| `identificacion_discrepante.csv` | 795 | `1228422969` ← `1928590660` | Dest = *Ficus americana*; Src = *F. mathewsii* (det. C. C. Berg) | SI |
| `identificacion_discrepante.csv` | 565 | `PP43062` ← `1456221678` | Dest = *Pleopeltis desvauxii* (det. S. K. Morris); Src = *P. furcata* | SI |
| `identificacion_discrepante.csv` | 474 | `1500165255` ← `1456270333` | Dest = *Elaphoglossum andicola*; Src = *E. sporadolepis* (det. D. B. Lellinger) | SI |

---

## 4. Recomendación para Claude Code

- **No integrar ninguna coordenada heredada** de este lote (`heredadas.csv` = 0 filas): habría duplicado el mapa, eludido los filtros de `calidad_gbif` o contaminado especies con coordenadas de determinaciones discrepantes.
- **Subproducto útil:** [`identificacion_discrepante.csv`](identificacion_discrepante.csv) (`856` filas con determinador y fecha de ambos herbarios) aporta candidatos limpios para futuras ampliaciones de `data-curacion/redeterminaciones_gbif.csv` (incluidas determinaciones de especialistas como C. C. Berg, H. Tuomisto, D. B. Lellinger, L. E. Bishop, G. E. Schatz, J. Mickel y L. J. Dorr).
