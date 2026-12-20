# Paquete de trabajo — Plantas Invasoras de Venezuela

**Fecha:** 2026-12-19  
**Carpeta de entrega:** `data-curacion/propuestas_antigravity/invasoras/`  
**Alcance acordado:** Exclusivamente **plantas invasoras** (y de alto riesgo de invasión) en Venezuela — sin incluir plantas ornamentales o cultivadas comunes para preservar el enfoque florístico del portal.  
**Regla respetada:** Ningún archivo del portal ni del pipeline fue modificado; todo el paquete queda aislado en `propuestas_antigravity/invasoras/` listo para revisión e integración por Claude Code.

---

## 1. Diagnóstico del estado actual en el portal

El portal **ya integra** `GRIIS Venezuela v1.2` (`Pagad 2022`, DOI `10.15468/8h3ryi`) como fuente independiente en `docs/data/flora.json` (`meta.griis.especies`, generado por `scripts/griis_venezuela.py`), mostrándolo en `taxon.js` como etiqueta (`Exótica` / `Exótica invasora`) y exportándolo en CSV (`especies.js`).

Sin embargo, al auditar `meta.griis` y contrastarlo con la literatura científica venezolana, `data-wcvp/wcvp (3).zip` y GBIF Venezuela, surgen **cuatro vacíos críticos** que este paquete resuelve:

1. **Subregistro severo de invasoras reales en Venezuela:** `meta.griis.especies` solo marca **12 especies** del portal como invasoras —y una de ellas (*Pontederia crassipes*) es **nativa** según POWO/WCVP, dejando apenas **11 exóticas invasoras**. En nuestra tabla curada de **47 especies**:
   - **20 especies** aparecen en `meta.griis` solo como `"Exótica"` (`invasora = 0`), pese a evidencia científica de invasión en Venezuela (*Melinis minutiflora*, *Hyparrhenia rufa*, *Megathyrsus maximus*, *Urochloa mutica*, *Kalanchoe daigremontiana*, *Stapelia gigantea*, *Poa annua*, *Leucaena leucocephala*, *Asystasia gangetica*, *Azadirachta indica*, *Cenchrus purpureus*, *Cynodon dactylon*, *Ischaemum rugosum*, *Spathodea campanulata*, *Pinus caribaea*, *Elaeis guineensis*, *Bambusa vulgaris*, *Ricinus communis*, *Momordica charantia*, *Polypogon elongatus*).
   - **11 especies** están en `flora.json` pero **ni siquiera figuran en GRIIS** (*Halophila stipulacea*, *Crotalaria lanceolata*, *Urochloa eminii*, *Urochloa brizantha*, *Rumex acetosella*, *Syzygium jambos*, *Hedychium coronarium*, *Dracaena trifasciata*, *Morus alba*, *Tithonia diversifolia*, *Trifolium repens*).
   - **4 especies** están **ausentes de `flora.json`**: **2 con respaldo sólido para añadir** (*Kalanchoe × houghtonii*, *Acacia mangium*) y **2 sin respaldo verificable en Venezuela para excluir** (*Albizia procera*, *Salsola kali*).
2. **Falsos «Alien» en GRIIS v1.2:** 57 especies de GRIIS emparejadas con `flora.json` son **nativas en POWO/WCVP** (`wcvp_ven = n`), incluida *Pontederia crassipes* (marcada `Invasive`). Se mantiene intacta la regla del portal: **nunca sobrescribir `bio` de especies nativas**.
3. **Especies invasoras / en reclutamiento espontáneo aún marcadas `Cultivada` (`bio = 3`):** *Persicaria capitata*, *Stapelia gigantea*, *Azadirachta indica*, *Kalanchoe daigremontiana* (con nota hacia *K. × houghtonii*) y *Elaeis guineensis*.
4. **Ausencia de citas por especie, ecosistemas invadidos y filtro dedicado** en `especies.js` y `taxon.js`.

---

## 2. Inventario de entregables en `invasoras/`

### 2.1. Paquete listo para Claude Code (`propuesta_integracion/`)
| Archivo | Propósito | Registros |
|---|---|---:|
| [`propuesta_integracion/GUIA_CLAUDE_CODE.md`](propuesta_integracion/GUIA_CLAUDE_CODE.md) | Guía paso a paso alineada con `griis_venezuela.py`, `flora.json`, `config.js`, `taxon.js`, `especies.js` y `fuentes.js`. | — |
| [`propuesta_integracion/invasoras_venezuela_borrador.csv`](propuesta_integracion/invasoras_venezuela_borrador.csv) | Borrador normalizado listo para promover a `data-curacion/invasoras_venezuela.csv`, con `powo_id` verificado, categorías y ecosistemas controlados, `fuentes_ids` y notas en español. | 47 (45 activables) |
| [`propuesta_integracion/fuentes_invasoras_config.json`](propuesta_integracion/fuentes_invasoras_config.json) | Diccionario bibliográfico verificado listo para fusionar en `docs/explorador/js/config.js` y `fuentes.js`. | 29 fuentes |
| [`propuesta_integracion/propuestas_curacion_flora.csv`](propuesta_integracion/propuestas_curacion_flora.csv) | 11 propuestas puntuales y trazables de altas, estados, altitudes y cambios de `bio` para `flora.json`. | 11 acciones |

### 2.2. Tablas maestras de auditoría y respaldo
| Archivo | Contenido | Registros |
|---|---|---:|
| [`especies_invasoras_curadas.csv`](especies_invasoras_curadas.csv) | Tabla maestra completa con cruces contra `flora.json`, `meta.griis`, `wcvp (3).zip` y novedades de PDFs abiertos. | 47 |
| [`bibliografia_invasoras.csv`](bibliografia_invasoras.csv) | Bibliografía científica verificada (Crossref, DataCite, OpenAlex, SciELO y PDFs leídos). | 31 |
| [`transcripciones_abiertas_invasoras.csv`](transcripciones_abiertas_invasoras.csv) | Transcripciones verbatim (localidad, coordenadas, altitud, ejemplares de herbario, página exacta e impacto en el portal). | 16 |
| [`griis_venezuela_plantas.csv`](griis_venezuela_plantas.csv) | Las 225 `Tracheophyta` de GRIIS Venezuela v1.2 cruzadas con `flora.json`, `wcvp.json` y `respaldo.json`. | 225 |
| [`griis_26_ausentes_evaluacion.csv`](griis_26_ausentes_evaluacion.csv) | Auditoría completa en `wcvp (3).zip` y GBIF VE de las 26 filas no emparejadas en el cruce inicial. | 26 |
| `pdfs_abiertos/` | 7 PDFs + 3 HTML de artículos científicos abiertos descargados y leídos íntegramente. | 10 obras |
| `scripts/` | Scripts reproducibles (`01` a `15`) de descarga, verificación y consolidación. | 15 scripts |

---

## 3. Hallazgos prioritarios verificados

### 3.1. Dos altas sólidas propuestas para `flora.json` (verificadas en WCVP + herbarios)
1. ***Kalanchoe × houghtonii* D.B.Ward** (`CRASSULACEAE`, `powo_id = 60441904-2`):
   - **Ya reconocida en `wcvp (3).zip` como `introduced` en `VEN`**; respaldada por ejemplar `NY-02859233` (1980, `gbif.org/occurrence/6191574815`), 86 observaciones en GBIF Venezuela y **Herrando-Moraira et al. (2020, *Sci. Rep.* 10: 3143, coautora Ileana Herrera)**, quienes corrigen que la invasora estudiada en el PN Cerro Saroche (*Herrera & Nassar 2009*; *Herrera et al. 2012, 2016a, 2018*) corresponde a este híbrido y no a *K. daigremontiana*.
2. ***Acacia mangium* Willd.** (`FABACEAE`, `powo_id = 470839-1`):
   - Respaldada por **7 ejemplares preservados en el Herbario `IVIC`** en 3 estados (`MO` *Gonto et al. 8696*, `IVIC 62025`, 2022; `AN` *Á. Fernández 34520*, `IVIC 31824`, 2014; `BO` *D. García 113*, `IVIC 46896`, 2014), además de Rojas-Sandoval et al. (2022) y Koutika & Richardson (2019).

### 3.2. Dos especies `Invasive` de GRIIS que NO deben añadirse
- ***Salsola kali* L.** (`303401-2`): 0 registros en GBIF Venezuela y ausente en WCVP `VEN`.
- ***Albizia procera* (Roxb.) Benth.** (`473360-1`): ausente en WCVP `VEN`; el único ejemplar en GBIF Venezuela (`MeiseBG BR0000029371617`, *J. J. Linden s.n.*) tiene localidad `"S.L."` sin localidad venezolana verificable.

### 3.3. Novedades de estados, altitudes y estatus (`bio`) extraídas de las 10 obras abiertas
| Especie (`portal_id`) | Estado actual en `flora.json` | Aporte verificado en publicaciones abiertas (`pdfs_abiertos/`) | Ejemplar / página |
|---|---|---|---|
| ***Halophila stipulacea*** (`8413`) | Solo `DE`; `alt = 1–40 m`; sin marca GRIIS | Añade **`VA`**, **`CA`** y **`AR`** (confirma `DE` Los Roques); corregir altitud a marina (`0 m`, submareal 1.5–12 m). | *A. Rodríguez LUC 1370* (Rodríguez-Guia et al. 2018, p. 112); Vera et al. (2014); Bello-Pulido et al. (2024); Barrios-Montilla & Fernández-Trómpiz (2026, pp. 22–23) |
| ***Crotalaria lanceolata*** (`7007`) | Solo `TA`, `alt = 1000–1000 m`; sin marca GRIIS | Añade **`SU`** (Barbacoas y Nurucual, linderos PN Mochima, 2020) y precisa `TA` a **950–1050 m**. | `IRBR` (Bello-Pulido et al. 2022, *Mem. FLASA* 80(189): 5–9, pp. 6–7); *T. Croat 38435* (`MO`, p. 6) |
| ***Asystasia gangetica*** (`21`) | 17 estados (sin `FA` ni `VA`); `GRIIS = exotica` | Añade **`FA`** y **`VA`**; documenta primer reporte nacional de **`subsp. micrantha`** en `ME` (200 m). | *W. Meier & G. Forbes 12815* (`VEN`), *R. Veracierto 18* (`VEN`), *M. Luján 396* (`MERC`) — Luján et al. (2011, *Ernstia* 21(2): 131–137, pp. 134–135) |
| ***Persicaria capitata*** (`15647`) | `bio = Cultivada`; `AR, DF`; `alt = 1570–2777 m` | Cambiar `bio` a **`Introducida`**; añade **`VA`** y **`MI`**; baja `alt_min` a **`850 m`**. | *W. Meier 6414* (`VEN`), *W. Meier & G. Forbes 9520, 9546, 9577* (`VEN, US, MY, K, MO`) — Meier (2006) |
| ***Persicaria nepalensis*** (`15652`) | `AR, BA, DF, LA, TA`; `alt = 1000–2700 m` | Añade **`VA`** y sube `alt_max` a **`2900 m`**. | *W. Meier 9284, 9475* (`VEN`); *V. M. Badillo et al. 7873* (`MY`) — Meier (2006) |
| ***Poa annua*** (`15294`) y ***Polypogon elongatus*** (`15307`) | Ya tienen `BO`; *P. elongatus* es `Nativa` | Ejemplares exactos de introducción turística en cumbre de Roraima-tepui (2700 m); *P. elongatus* es nativa en Andes/Costa pero exótica a la Guayana (**mantener `bio = Nativa`**). | *F. Delascio Chitty 20705* y *20717* (`VEN`) — Delascio Chitty & Nozawa (2010, *Acta Bot. Venez.* 33(2): 357–361, pp. 359–360) |
| ***Azadirachta indica*** (`11003`) | `bio = Cultivada`; 8 estados (`AN..ZU`) | Cambiar `bio` a **`Introducida`**: reclutamiento espontáneo demostrado bajo 9 árboles nodriza en bosque muy seco de Maracaibo (`ZU`). | Finol, Cardozo & Ocando (2019, *Bol. Centro Invest. Biol.* LUZ 53(2): 151–160, pp. 151–153) |
| ***Stapelia gigantea*** (`1039`) | `bio = Cultivada`; `LA` | Cambiar `bio` a **`Introducida`**: invasora demostrada en matorrales xerófilos del PN Cerro Saroche. | Herrera & Nassar (2009); Herrera et al. (2016a) |

### 3.4. Auditoría de las 26 ausentes de GRIIS (`griis_26_ausentes_evaluacion.csv`)
- **1 ya está en el portal** bajo su nombre aceptado en WCVP: *Tarenaya hassleriana* → **`Cleome houtteana`** (`id=4567`, `powo_id = 147105-1`).
- **18 tienen 0 registros en GBIF VE** y están ausentes en WCVP `VEN` (excluir).
- **1 figura `introduced` en WCVP `VEN`** pero sin ejemplar de herbario en GBIF VE: *Amaranthus retroflexus* (`10698-2`, 1 obs.).
- **6 tienen ejemplares preservados en GBIF VE**, de las cuales destaca como candidata secundaria ***Vachellia nilotica*** (`77089275-1`, 2 ejemplares recientes en `IVIC`, Archipiélago Los Testigos, 2014); las otras 5 (*Albizia procera* `"S.L."`, *Solanum nigrum* [posible *S. americanum*], *Typha latifolia* / *T. angustifolia* [posible *T. domingensis*], *Psidium cattleianum* [Caracas 1913/1921, probable cultivada]) requieren revisión taxonómica de etiqueta/imagen antes de considerarlas.

---

## 4. Publicaciones abiertas descargadas y leídas (`pdfs_abiertos/`)

1. `meier_2006_scielo.html` — Meier (2006), *Acta Bot. Venez.* 29(1): 1–16.
2. `Poa_annua_Polypogon_elongatus_Guayana_2010.pdf` — Delascio Chitty & Nozawa (2010), *Acta Bot. Venez.* 33(2): 357–361.
3. `TorresLujan_2011_Asystasia_gangetica_Venezuela.pdf` — Luján, Gutiérrez & Gaviria (2011), *Ernstia* 21(2): 131–137.
4. `RodriguezGuia_2018_Halophila_stipulacea_Yapascua.pdf` — Rodríguez-Guia, Rodríguez & Rodríguez-Quintal (2018), *Acta Bot. Venez.* 41(1): 109–121.
5. `Azadirachta_indica_dosel_LUZ_2020.pdf` — Finol, Cardozo & Ocando (2019), *Bol. Centro Invest. Biol.* (LUZ) 53(2): 151–160.
6. `Koutika_Richardson_2019_Acacia_mangium.pdf` — Koutika & Richardson (2019), *Forest Ecosyst.* 6(1): 2.
7. `herrando_moraira_2020.html` — Herrando-Moraira et al. (2020), *Sci. Rep.* 10: 3143.
8. `BelloPulido_2022_Crotalaria_lanceolata_Sucre.pdf` — Bello-Pulido et al. (2022), *Mem. Fund. La Salle Ci. Nat.* 80(189): 5–9.
9. `rojas_sandoval_2022.html` — Rojas-Sandoval et al. (2022), *Front. Environ. Sci.* 10: 687723.
10. `Barrios_2026_Halophila_stipulacea_Cata.pdf` — Barrios-Montilla & Fernández-Trómpiz (2026), *Bol. Inst. Oceanogr. Venezuela* 65(2): 22–27.

---

## 5. Obras cerradas/institucionales recomendadas si el autor consigue PDF más adelante
- **Grande Allende, J. R. (2021).** *Invasive Alien Biota of Venezuela*, pp. 212–256 en *Invasive Alien Species*, Vol. 4 (Wiley), DOI `10.1002/9781119607045.ch44`.
- **Herrera, I., E. Goncalves, A. Pauchard & R. O. Bustamante (eds.) (2016).** *Manual de plantas invasoras de Sudamérica* (IEB Chile, ISBN `978-956-362-998-9`).
- **Ojasti, J. (2001).** *Informe sobre las especies exóticas en Venezuela* (MARN–ONDB / CAN).
- **Bello-Pulido et al. (2024).** *Halophila stipulacea* en Los Roques, *Mem. Fund. La Salle Ci. Nat.* 82(192): 71–80.
