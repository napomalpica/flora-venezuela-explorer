# Informe · Tarea 1: `inventario_bibliografia`

## 1. Qué se hizo y con qué archivos

Se recorrieron de forma recursiva todos los archivos PDF de las tres carpetas indicadas en `data-curacion/propuestas_antigravity/README.md`, excluyendo `data-fuentes/biblioteca_referencia/flora_venezuelan_guayana/`:

- `data-fuentes/biblioteca_referencia/` (raíz + `literatura_cientifica_ve/` + `protologos/`);
- `data-fuentes/regionales/pdfs/`;
- `data-fuentes/regionales/pdfs_flora_venezuela/`.

Para cada PDF se verificó su lectura con PyMuPDF (`pymupdf` 2.1), su hash MD5 (para detectar copias idénticas entre carpetas), el número de páginas, la presencia de capa de texto y los metadatos/cabecera. Los 290 PDF hallados se cruzaron contra:

- `data-fuentes/regionales/catalogo_obras.csv` (134 filas: 133 activas y 1 inactiva, `guiana_shield_funk_2007`);
- `data-curacion/obras_complemento.csv`, `data-curacion/citas_obras.csv`, `data-curacion/altitud_obras.csv`, `data-curacion/ubicacion_obras.csv`, `data-curacion/lugares_obras.csv` y `data-curacion/revision_obras_regionales.csv`;
- `data-curacion/protologos_ubicacion.csv` (1.495 filas, 155 citas distintas);
- `CLAUDE.md` (secciones y líneas «No se usan» / exclusiones documentadas).

Los PDF no integrados o ambiguos se inspeccionaron directamente en su capa de texto o renderizando páginas clave en imagen cuando eran escaneos sin OCR. No se transcribió ninguna lista de especies, no se modificó ningún archivo fuera de `data-curacion/propuestas_antigravity/inventario_bibliografia/`, no se ejecutó el pipeline del portal ni comandos de git.

Entrega generada: `data-curacion/propuestas_antigravity/inventario_bibliografia/inventario.csv` (290 filas + cabecera, UTF-8).

---

## 2. Totales

### Resumen general (`inventario.csv`)

| Categoría (`integrada`) | PDFs | Porcentaje |
|---|---:|---:|
| `si` (integradas, duplicados exactos/alternativos y partes de obras integradas) | 254 | 87,6 % |
| `descartada` (excluidas explícitamente en `CLAUDE.md` o páginas equivocadas) | 23 | 7,9 % |
| `no` (no integradas y no descartadas en `CLAUDE.md`) | 13 | 4,5 % |
| **Total de PDFs inventariados** | **290** | **100,0 %** |

- **Archivos únicos por MD5:** 273 (15 grupos de copias idénticas entre carpetas, mayoritariamente entre `regionales/pdfs/` y `regionales/pdfs_flora_venezuela/`; además existen copias alternativas de la misma obra con distinto MD5, p. ej. versión Redalyc vs. versión maquetada o HTML).
- **Cobertura de `catalogo_obras.csv`:** las 129 obras activas fuera de *Flora of the Venezuelan Guayana* vols. 2–5 tienen su PDF localizado entre los 290 archivos; las únicas 4 obras activas sin PDF en estas carpetas son `flora_guayana_vol2_1995`, `flora_guayana_vol3_1997`, `flora_guayana_vol4_1998` y `flora_guayana_vol5_1999` (cuya carpeta quedó excluida de esta tarea).

### Desglose por carpeta

| Carpeta | Total | `si` | `descartada` | `no` |
|---|---:|---:|---:|---:|
| `data-fuentes/biblioteca_referencia/` (raíz) | 1 | 1 | 0 | 0 |
| `data-fuentes/biblioteca_referencia/literatura_cientifica_ve/` | 103 | 86 | 8 | 9 |
| `data-fuentes/biblioteca_referencia/protologos/` | 63 | 50 | 13 | 0 |
| `data-fuentes/regionales/pdfs/` | 85 | 82 | 1 | 2 |
| `data-fuentes/regionales/pdfs_flora_venezuela/` | 38 | 35 | 1 | 2 |
| **Total** | **290** | **254** | **23** | **13** |

### Desglose por `tipo`

| `tipo` | PDFs |
|---|---:|
| `inventario_por_lugar` | 165 |
| `protologo` | 48 |
| `revision_material_examinado` | 40 |
| `sin_lista` | 20 |
| `otro` | 17 |
| **Total** | **290** |

### Obras no integradas (`integrada = no`, 13 PDFs) por `prioridad`

En `inventario.csv`, la columna `prioridad` se asignó solo a las 13 filas con `integrada = no` (2 `alta`, 1 `media`, 10 `baja`) y se dejó vacía para las obras ya integradas (`si`) y descartadas (`descartada`). Para valorar «estados con pocas obras» se contó el número de obras activas por estado en `catalogo_obras.csv` (menor cobertura: `VA` 1, `DE` 2, `DC` 3, `DF` 4, `FA` 6, `NE` 6, `BA` 7, `CA` 7, `MI` 7, `CO` 8, `GU` 8, `LA` 8, `TA` 8, `YA` 8).

#### Prioridad `alta` (2)

1. **`data-fuentes/regionales/pdfs/OA_2018_INVENTARIO FLORÍSTICO DE UN BOSQUE ESTACIONAL EN EL SECTOR LA TRILLA, PARQU.pdf`** — Leython & Ruiz Zapata (2002), *Ernstia* 12(3-4): 91-112 (`inventario_por_lugar`, `AR`, 200–400 m, 129 spp. declaradas en Tabla I, pp. 98-101 / PDF pp. 8-11). **Hallazgo:** es una obra distinta y anterior a `la_trilla_pittier_leython_2006` (*Acta Bot. Venez.* 29(2): 303-314, 91 spp.); pasó inadvertida porque el archivo empieza por `OA_2018_` y solo la p. 1 tiene capa de texto.
2. **`data-fuentes/regionales/pdfs_flora_venezuela/OA_2012_REVISIÓN TAXONÓMICA DE LOASACEAE EN VENEZUELA.pdf`** — Noguera-Savelli (2012), *Caldasia* 34(1): 43-67 (`revision_material_examinado`, 9 spp., 102 especímenes, pp. 47-66 / PDF pp. 5-24). **Hallazgo:** en `protologos_ubicacion.csv` solo está integrada la publicación previa Noguera-Savelli & Ruiz-Zapata (2006, *Ernstia* 16(2): 95-111, Tabla III); esta revisión de 2012 aporta material examinado, altitudes y citas en `VA` (La Guaira, estado con solo 1 obra en `catalogo_obras.csv`) para *Gronovia scandens* (p. 47) y *Mentzelia aspera* (p. 63), además de `TR` para *Mentzelia scabra* (p. 66).

#### Prioridad `media` (1)

3. **`data-fuentes/regionales/pdfs_flora_venezuela/OA_1944_New Species of Halenia from Colombia and Venezuela.pdf`** — Allen (1944), *Caldasia* 2(9): 363-366 (`protologo`, `TA`, 3.100–3.300 m y 4.000 m). Describe *Halenia venezuelensis* (p. 366 / PDF p. 4, Páramo de Tamá, Cardona 309 y 147), especie presente en `mega_flora_venezuela_valida.csv` y aún ausente de `protologos_ubicacion.csv`.

#### Prioridad `baja` (10)

- **`CastroLaportte_2013_PROPUESTA_NUEVO_SUBGENERO_GENERO_Bursera_JACQ_EX.pdf`** — Castro-Laportte (2013), *Ernstia* 23(1): 67-82 (`protologo`, `ZU ME`): *Bursera inversa* ya está en `protologos_ubicacion.csv` para `ZU` (121–140 m) vía la revisión posterior de la misma autora (*Ernstia* 23(2): 125-169); este artículo añade coordenadas en `ZU` y mención de `ME` en distribución geográfica (p. 79 / PDF p. 13).
- **`Pittier_1926_Manual_plantas_usuales_Venezuela.pdf`** — Pittier (1926), 578 pp. (`otro`): cruce preliminar de nombres comunes no integrado (`CLAUDE.md`, l. 106).
- **8 PDFs `sin_lista`** que no contienen una lista botánica utilizable para Venezuela: `BFG_2018_Brazilian_Flora_2020_Rodriguesia.pdf` (Brasil), `E_2018_Environmental_drivers_forest_structure_stem_turnover_across.pdf` (Vilanova et al. 2018, dinámica forestal sin lista), `Ulloa_Ulloa_2017_vascular_plant_species_Americas_Science.pdf` (síntesis continental), `V_2017_Potential_Responses_Vascular_Plants_Pristine_Lost_World.pdf` (Rull & Vegas-Vilarrúbia 2017, revisión climática), `Zent_2003_Autodemarcando_Tierra_arboles_caminos_Hoti_Amazonas.pdf` (antropología), `Zent_2013_Joti_ecogony_Venezuelan_Amazon_ERL.pdf` (ecología humana), `Zent_2022_Trekking_Amazon_Love_Care_Joti_Venezuela.pdf` (etnobiología) y `Pico_Periquito_Fila_Paraiso_Henri_Pittier_Aragua.pdf` (ficha CDCH-UCV de 1 página sin inventario).

### Obras descartadas (`integrada = descartada`, 23 PDFs)

- **10 obras descartadas por `CLAUDE.md`** (motivo copiado en `inventario.csv`): `AVENDANO_2022` (l. 98), `Fedon_2017` [= Fedón & Castillo 2004] (ll. 98, 119), `Hernndez_2014` (ll. 102, 107), `Larez_2012` [= Lárez & Prada 2011] (l. 98), `Larez_2015` (l. 101), `Lrez_2015` [= Lárez & Prada 2014 sin Anexo 1] (l. 105), `R_2017_NUEVA_SECCION...` [= Rodríguez 2003] (l. 98), `Varela_2010` (l. 102), `Vegetacion_y_flora_de_Pantepui_Region_Guayana.pdf` [= Huber 1988] (l. 91) y `OA_2014_...Montrichardia arborescens...` [= Gordon Colón et al. 2013] (l. 107).
- **1 protólogo descartado por `CLAUDE.md` (ll. 97 y 131):** `luer2012.pdf` (Luer & Thoerle 2012, *Harvard Pap. Bot.* 17(2): 333-368; única especie venezolana en p. 352 / PDF p. 31: *Lepanthes uncinata*, «TYPE: VENEZUELA. Without collection data»).
- **11 protólogos históricos que resultaron ser otras páginas (`CLAUDE.md`, l. 119):** `Bot_Mag_76_t_4552_1850_1850_Paradrymonia_glabra.pdf`, `Edwards_s_Bot_Reg_33_1847_Brassavola_retusa.pdf`, `Fl_Neotrop_Monogr_no_30_1982_Bronwenia_llanensis.pdf`, `Fontqueria_55_57_2008_Cnidoscolus_fimbriatus.pdf`, `Gard_Chron_ser_3_1888_Anthurium_chamberlainii.pdf`, `Monogr_Phan_9_1896_Pitcairnia_caulescens.pdf`, `Nov_Gen_Sp_2_1818_Salvia_glabrata.pdf`, `Nov_Gen_Sp_iii_366_1819_Palicourea_costata.pdf`, `Pl_Aequinoct_1_3_1806_Peperomia_pyrifolia.pdf`, `Prodr_16_1_1869_Piper_funckii.pdf` y `Vargas_Consider_Como_Bot_23_24_1877_1877_Ruyschia_viridiflora.pdf`.
- **1 archivo adicional de láminas equivocadas:** `Icon_Orchid_19_2_t_1961_2022_2022_Epidendrum_tamborense.pdf` (contiene las láminas 1950 y 1951b de Ecuador, no la t. 1961; PDF p. 7 vacía).

---

## 3. Dudas abiertas y hallazgos en obras parcialmente integradas

- `data-fuentes/biblioteca_referencia/protologos/Ernstia_13_3_4_2003_Oyedaea_niquitaensis.pdf` (Lapp, Badillo & Ruiz-Zapata 2003, *Ernstia* 13(3-4): 117-156, PDF pp. 1–40): figura como `integrada = si` porque *Oyedaea niquitaensis* (p. 132 / PDF p. 16) está en `protologos_ubicacion.csv`, pero el PDF es la revisión completa de las **9 especies de *Oyedaea* en Venezuela** con material examinado y las otras 8 especies no han sido volcadas a `protologos_ubicacion.csv`.
- `data-fuentes/biblioteca_referencia/protologos/Icon_Orchid_2_1993_Epidendrum_garcia_esquivelii.pdf` (Hágsater & Sánchez 1993, PDF p. 4): además de *Epidendrum garcia-esquivelii* (t. 135, ya integrada), la p. 4 contiene el texto de *Epidendrum foldatsii* Hágsater & Carnevali, sp. nov. (t. 134, Holotipo: Venezuela, Distrito Federal, Cerro de Ávila, 1.800 m, B. J. Manara 90, VEN), que no aparece en `protologos_ubicacion.csv`.
- `data-fuentes/biblioteca_referencia/protologos/Icon_Orchid_13_t_1359_2010_2010_Epidendrum_morilloi.pdf` (PDF pp. 1–9) y `Icon_Orchid_13_t_1366_2010_2010_Epidendrum_paniculovenezolanum.pdf` (PDF pp. 1–9): ambos se marcaron como `integrada = si` porque sus láminas efectivas (t. 1314, t. 1343 y t. 1347) sí se integraron en `protologos_ubicacion.csv` (lote 28), pero ninguno contiene las láminas que anuncia su nombre de archivo (t. 1359 *E. morilloi* y t. 1366 *E. paniculovenezolanum*).
- `data-fuentes/biblioteca_referencia/literatura_cientifica_ve/Larez_2015_DIVERSIDAD_FLORA_VASCULAR_ESTADO_MONAGAS_VENEZUELA.pdf` (p. 35 / PDF p. 17): el texto menciona una «Tabla VI» con 34 especies endémicas de Venezuela en Monagas, pero esa tabla no aparece impresa en el PDF (y el trabajo quedó superado por Lárez Rivas et al. 2025, `catalogo_monagas_larez_2025`).
- `data-fuentes/biblioteca_referencia/literatura_cientifica_ve/Lrez_2015_DIVERSIDAD_FLOR_STICA_EN_HUMEDALES_DE_LAS_PLANICIES_DELT_ICA.pdf` (pp. 66 y 69 / PDF pp. 6 y 9): el texto remite al Anexo 1 (411 especies), que falta en el PDF (`CLAUDE.md`, l. 105).
- `data-fuentes/regionales/pdfs/OA_2018_INVENTARIO FLORÍSTICO DE UN BOSQUE ESTACIONAL EN EL SECTOR LA TRILLA, PARQU.pdf` (Leython & Ruiz Zapata 2002, p. 93 / PDF p. 3): el área de estudio se sitúa en km 28–30 de la carretera Maracay–Ocumare (200–400 m), pero las únicas coordenadas impresas son las de todo el PN Henri Pittier; conviene confirmar con Claude Code si comparte ubicación con `la_trilla_pittier_leython_2006` antes de transcribirla.

---

## 4. Lo que no se pudo leer

Ninguno de los 290 PDF dio error de apertura con PyMuPDF (0 archivos corruptos).

Los siguientes archivos carecen de capa de texto (escaneos) o presentan codificación cifrada en la capa de texto, lo cual se verificó visualmente en imagen o decodificación cuando fue necesario para clasificarlos:

- **12 PDFs sin capa de texto en ninguna página muestreada (`text_pages = 0`):**
  - Integrados previamente por transcripción/OCR o lectura visual: `Noguera_2017_CARACTERIZACION_FLORISTICA_FISONOMICA_TRES_PARCELAS_UBICADAS_CERRO.pdf`, `ComposicinflorsticapreliminardeunaselvaestacionaldelosalrededoresdeCuyaguaPNHenriPittierestadoAraguaVenezuela.pdf`, `Vista de Inventario Florístico de Especies Asociadas al Cultivo de la Yuca (Manihot Esculenta) en Tres Municipios del Estado Zulia, Venezuela.pdf`, `Fl_Serres_Jard_Eur_Ser_I_viii_1852_53_145_1852_Centropogon_tovarensis.pdf`, `Revis_Gen_Pl_2_1891_Asplundia_hookeri.pdf`.
  - Descartados (verificados en imagen o `CLAUDE.md`): `Fedon_2017_COMPARACION_FLORISTICA_TREPADORAS_DICOTILEDONEAS_BOSQUES_RIBERENOS_SECCION.pdf`, `Bot_Mag_76_t_4552_1850_1850_Paradrymonia_glabra.pdf`, `Edwards_s_Bot_Reg_33_1847_Brassavola_retusa.pdf`, `Fl_Neotrop_Monogr_no_30_1982_Bronwenia_llanensis.pdf`, `Gard_Chron_ser_3_1888_Anthurium_chamberlainii.pdf`, `Prodr_16_1_1869_Piper_funckii.pdf`, `Vargas_Consider_Como_Bot_23_24_1877_1877_Ruyschia_viridiflora.pdf`.
- **Escaneos con OCR solo en la página 1 (sin capa de texto desde la p. 2 en adelante):**
  - `OA_2018_INVENTARIO FLORÍSTICO DE UN BOSQUE ESTACIONAL EN EL SECTOR LA TRILLA, PARQU.pdf` (22 pp.; Tabla I en pp. 8–11 del PDF es imagen nítida, verificada visualmente);
  - `Ernstia_13_3_4_2003_Oyedaea_niquitaensis.pdf` (40 pp.; tratamiento taxonómico en pp. 2–40 es imagen nítida, verificada visualmente);
  - `R_2017_NUEVA_SECCION_GENERO_PASPALUM_L_POACEAE_SECCION.pdf` (4 pp.) y `R_2017_SECCION_ORBICULATA_NASH_RODRIGUEZ_R_GENERO_PASPALUM.pdf` (11 pp., ya leída en imagen).
- **PDF con fuente cifrada (desplazamiento de caracteres en la capa de texto):**
  - `luer2012.pdf` (47 pp.; mayúsculas desplazadas −29 y minúsculas +3; se decodificó el texto completo y se verificó visualmente la p. 31 del PDF / p. 352 impresa).
