# Informe de la tarea 11: `llanos_cuadros`

Fecha: 2026-12-20  
Carpeta de entrega: `data-curacion/propuestas_antigravity/llanos_cuadros/`  
Reglas respetadas: no se tocó ningún archivo fuera de esta carpeta, no se ejecutó `git` ni el pipeline del portal, no se eludieron muros de pago, inicios de sesión ni bloqueos de descarga, y las citas pasan `scripts/citas.py` (`citas.revisar`) sin advertencias.

---

## 1. Resumen de qué se hizo y con qué archivos

- **Parte A (`A_busqueda/`):**
  - [`A_busqueda/candidatas.csv`](A_busqueda/candidatas.csv): **57 obras candidatas** (24 abiertas descargadas en `pdfs_abiertos/`, 17 restringidas/inaccesibles y 16 no disponibles en línea), comprobadas contra `docs/explorador/data/obras.json` y las exclusiones de `CLAUDE.md`.
  - [`A_busqueda/cuadros_revisados.csv`](A_busqueda/cuadros_revisados.csv): los **84 cuadros** de `cuadros.csv` revisados por municipio, topónimo, ríos, hatos, áreas protegidas y repositorios (16 cuadros con al menos una obra abierta con lista verificada, 9 solo con obras restringidas/no en línea y 59 con resultado «no encontré nada»).
  - `pdfs_abiertos/`: **24 PDFs** de acceso abierto descargados de fuentes institucionales/revistas (Saber UCV, SciELO, LUZ, UCR, UMA).
- **Parte B (`B_transcripciones/`):**
  - **18 obras transcritas** (18 subcarpetas `<id_obra>/`, cada una con `<id_obra>.csv` y `<id_obra>_ficha.md`, 36 archivos en total): **1.753 filas** transcritas (**1.302** taxones sumados por obra; **1.148** nombres distintos globales).
  - Esquema verificado en los 18 CSV: 8 columnas exactas (`pagina_pdf,taxon_impreso,estados,lugar,alt_min,alt_max,familia,nota`), `estados` vacío en todas (todas las obras son de área concreta; ninguna asigna estado por especie), `alt_min`/`alt_max` rellenados solo cuando la fila da altitud individual (`adiciones_cojedes_delascio_2019`), `lugar` en minúsculas ASCII cuando la obra separa sitios, nombres/familias verbatim con erratas anotadas en `nota`, cultivadas marcadas con «cultivada según la obra» y excluidas las entradas sin nombre científico (`NI`, `NIB`, solo familia o solo nombre común).
- **Parte C (`C_lugares/`):**
  - [`C_lugares/propuestas.csv`](C_lugares/propuestas.csv): los **30 lugares** de `lugares_sin_situar.csv` (27 de `bosques_llanos_aymard_2007` y 3 de `morichales_llanos_fernandez_2007`), contrastados con el texto original de `data-fuentes/regionales/pdfs/Flora_Llanos_VE_02_2catllanos_parte_01_vegetacion.pdf`, las capas `docs/explorador/data/estados.geojson`, `docs/data/parques_nacionales.geojson`, `docs/data/cuencas_hidrograficas.geojson` y la API pública de GBIF. Resultado: **12 `punto`**, **1 `poligono`** (`anp:Santos Luzardo`) y **17 `no_se_puede`**.

---

## 2. Parte A: búsqueda y descargas

### 2.1 Totales de búsqueda

| Archivo | Categoría | Cantidad |
|---|---|---:|
| `A_busqueda/candidatas.csv` | Total de obras candidatas | **57** |
| | `acceso = abierto` (todas descargadas en `pdfs_abiertos/` y leídas) | 24 |
| | `acceso = restringido` (pago, login, HTML/403 o timeout de servidor) | 17 |
| | `acceso = no_en_linea` (impresas o enlace roto HTTP 404) | 16 |
| | `publica_lista = si` / `no` / `sin_comprobar` | 22 / 2 / 33 |
| | Prioridad `alta` / `media` / `baja` | 22 / 19 / 16 |
| `A_busqueda/cuadros_revisados.csv` | Total de cuadros revisados | **84** |
| | Con obra abierta y lista verificada | 16 |
| | Solo con obras restringidas o no en línea | 9 |
| | Resultado «no encontré nada» | 59 |

### 2.2 Resolución de los puntos de partida de Claude Code

1. **Miliani et al. (2008), *Zootecnia Trop.* 26(3): 211-214 (San José de Guaribe, GU):** descargada (`Miliani_2008_Guaribe_GU.pdf`) y transcrita (`guaribe_bosque_seco_miliani_2008`). Coordenada impresa (`09°40'44" N, 66°00'54" O`, p. 212) cae en cuadro **84** (nivel 0).
2. **Rengifo et al. (2008), *Zootecnia Trop.* 26(3): 207-210 (San José de Guaribe, GU):** descargada (`Rengifo_2008_Guaribe_GU.pdf`) y transcrita (`guaribe_dos_fincas_rengifo_2008`). **Año impreso confirmado: 2008** (cabecera p. 207: «Zootecnia Trop., 26(3): 207-210. 2008»; no 2013). Ambas fincas caen en cuadro **61** (nivel 1).
3. **Peña-Colmenarez & Gordon-Colón (2019 [2020]), *Acta Biol. Venez.* 39(2): 137-228 (alto río Tigre, AN):** descargada (`Pena_Gordon_2019_Rio_Tigre_AN.pdf`) y transcrita (`rio_tigre_morichal_pena_2019`). **Sí publica lista completa** en Anexo 1 (pp. 224-228 / PDF pp. 88-92). **Año:** cabecera dice «Julio-Diciembre, 2019», mientras que la portada imprime «Recibido: marzo 2020 / Aceptado: septiembre 2020» (citada como `2019 [2020]`). Estaciones I-II caen en cuadro **114** (nivel 1).
4. **Zoppi de Roa et al. (2009), *Acta Biol. Venez.* 29(1-2): 69-83 (Hato La Iguana, Mantecal, AP):** descargada (`Zoppi_2009_La_Iguana_Mantecal_AP.pdf`) y transcrita (`la_iguana_mantecal_zoppi_2009`). **Año impreso en el pie de p. 1: 2009** («Enero-Diciembre, 2009»; el registro OJS de Saber UCV data la carga en 2012). Sitio exacto: Módulo Experimental Los Militares, Hato La Iguana. Fuera de los 84 cuadros (inmediatamente al E del cuadro 186), transcrita por ser punto de partida.
5. **Galán de Mera et al. (2006), *Acta Bot. Malacitana* 31: 97-129 (Hato El Frío y Llanos Occidentales, AP):** descargada (`Galan_de_Mera_2006_Llanos_Occidentales.pdf`) y transcrita (`hato_el_frio_llanos_galan_2006`) filtrando estrictamente los inventarios propios de los autores en Venezuela (Tablas 2-12, 15 localidades venezolanas) y excluyendo todos los inventarios de Castroviejo & López (1985), Susach Campalans (1989), Cuba, Paraguay, Perú y Antillas.
6. **Díaz-P. (2009), tercer puente sobre el Orinoco:** confirmada como ya integrada (`tercer_puente_orinoco_diaz_2009`); no descargada ni transcrita.

### 2.3 Inventario de PDFs descargados (`pdfs_abiertos/`, 24 archivos)

| Archivo | Tamaño | Págs. | Uso en Parte B |
|---|---:|---:|---|
| `Camacaro_2013_Bosque_Deciduo_I_CO.pdf` | 704 KB | 10 | Transcrita (`bosque_deciduo_arboreo_cojedes_camacaro_2013a`) |
| `Camacaro_2013_Bosque_Deciduo_II_CO.pdf` | 1.142 KB | 13 | Transcrita (`bosque_deciduo_herbaceo_cojedes_camacaro_2013b`) |
| `Delascio_2020_Adiciones_Cojedes_VI.pdf` | 543 KB | 3 | Transcrita (`adiciones_cojedes_delascio_2019`) |
| `DeMartino_2002_Nicolasito_GU.pdf` | 7.559 KB | 30 | Transcrita (`nicolasito_santa_rita_demartino_2002`) |
| `Galan_de_Mera_2006_Llanos_Occidentales.pdf` | 246 KB | 34 | Transcrita (`hato_el_frio_llanos_galan_2006`) |
| `Galan_de_Mera_2008_Humedales_Llanos.pdf` | 842 KB | 18 | No transcrita: tablas propias son de Bolivia; datos de Venezuela son sintéticos de 2006 |
| `Gamez_2011_Arvenses_Maiz_GU.pdf` | 288 KB | 7 | Transcrita (`valle_pascua_arvenses_gamez_2011`) |
| `Gamez_2014_Ceiba_Mocha_Infante_GU.pdf` | 43 KB | 6 | Transcrita (`ceiba_mocha_infante_gamez_2014`) |
| `Gordon_2000_Laguna_Grande_MO.pdf` | 1.785 KB | 18 | No transcrita: Laguna Grande (`9°45' N, 63°02'30" O`) queda al N del cuadro 91 (fuera de los 84 cuadros) |
| `Gordon_2022_Paria_SU.pdf` | 3.302 KB | 57 | Transcrita (`paria_humedales_sucre_gordon_2021`) |
| `Gordon_Pardo_2012_Promisorias_Junin.pdf` | 1.355 KB | 82 | Transcrita (`bloque_junin_llanos_gordon_2012`) |
| `Miliani_2008_Guaribe_GU.pdf` | 310 KB | 4 | Transcrita (`guaribe_bosque_seco_miliani_2008`) |
| `Pena_Gordon_2019_Rio_Tigre_AN.pdf` | 1.712 KB | 92 | Transcrita (`rio_tigre_morichal_pena_2019`) |
| `Prada_Larez_2007_Delta_Monagas.pdf` | 96 KB | 8 | No transcrita: delta de Monagas (al E de −62,81°, fuera de los 84 cuadros y cubierto por Lárez 2011/2025) |
| `Ramirez_2003_EBL_Calabozo_GU.pdf` | 10.481 KB | 29 | No transcrita: EBLL Calabozo (`8°56' N, 67°25' O`) queda ~5 km al O del cuadro 108 (fuera de los 84 cuadros) |
| `Rengifo_2008_Guaribe_GU.pdf` | 292 KB | 4 | Transcrita (`guaribe_dos_fincas_rengifo_2008`) |
| `Romero_2023_Etnobot_Mapirito_MO.pdf` | 591 KB | 5 | Transcrita (`mapirito_morichal_maturin_romero_2023`) |
| `Romero_2025_Epifitas_Morichal_Maturin_MO.pdf` | 336 KB | 6 | Transcrita (`epifitas_morichal_maturin_romero_2025`) |
| `SanchezMercado_2022_Acuaticas_Las_Delicias_MO.pdf` | 879 KB | 8 | Transcrita (`las_delicias_morichal_maturin_sanchez_2022`) |
| `SanchezMercado_2025_Dos_Morichales_Maturin_MO.pdf` | 303 KB | 6 | No transcrita: estudio socioambiental por entrevistas, sin inventario florístico |
| `Soler_2015_Llanos_Centrales_GU.pdf` | 777 KB | 7 | Transcrita (`llanos_altos_centrales_soler_2014`) |
| `Suarez_2024_Estrato_Inferior_Morichal_AN.pdf` | 186 KB | 8 | No transcrita: Tabla 1 solo lista las 33 spp. con IVI > 5 % del mismo muestreo de Peña-Colmenarez & Gordon-Colón (2019 [2020]) |
| `Vivas_2010_Arroz_Calabozo_GU.pdf` | 69 KB | 5 | Transcrita (`calabozo_arroz_vivas_2010`) |
| `Zoppi_2009_La_Iguana_Mantecal_AP.pdf` | 527 KB | 15 | Transcrita (`la_iguana_mantecal_zoppi_2009`) |

### 2.4 Obras prioritarias sin acceso abierto (para que el autor las consiga)

1. **Farreras & Aymard (2011)**, *Revista Unellez Cienc. Tecnol.* 29: 12-22 — **559 especies**, bosques secos del SE de Barinas (**cuadros 157, 158, 159 y 160**, todos nivel 0). Enlace oficial UNELLEZ da HTTP 404.
2. **Cuello, Aymard & Stergios (1989)**, *BioLlania* 6: 163-193 — cuenca media del río Portuguesa (**cuadros 130 y 131**, nivel 0). Sin PDF en línea.
3. **León Hernández (2015)**, *Pittieria* 39: 107-169 — **87 especies** de la Reserva Forestal Ticoporo, BA (**cuadro 155**, nivel 0). Servidor Saber ULA caído por timeout.
4. **Delascio-Chitty (1999)**, *Acta Bot. Venez.* 22(1): 185-194 — morichal antrópico de Hato Piñero (Morichito), CO (**cuadro 132**, nivel 0; base del lugar `morichal_cojedes`). Restringido en JSTOR.
5. **Colonnello et al. (2009 [2010])**, *Mem. Fund. La Salle Ci. Nat.* 69(172): 5-35 — PN Turuépano, SU (**cuadro 45**, nivel 0). Sin PDF en línea.
6. **Aymard-Corredor & Rangel-Ch. (2024)**, *Harvard Pap. Bot.* 29(2): 205-243 — 68 parcelas boscosas en 6 estados llaneros (AN, BA, GU, MO, PO, TA). Restringido en BioOne.
7. **Susach Campalans (1989)**, *Acta Biol. Venez.* 12(3-4): 1-54 — sabanas del sector oriental de los Llanos Centrales Bajos (Guárico; probable cobertura de cuadros nivel 0 del sur-centro de GU). Tomo 12 no digitalizado en Saber UCV.
8. **Ramia & Delascio (1982)**, *Mem. Soc. Ci. Nat. La Salle* 42(117): 61-134 — sabanas de Cojedes (74 pp.). Sin PDF en línea.
9. **Rondeau (1989)**, *Bol. Soc. Venez. Ci. Nat.* 43(146): 29-156 — flora herbácea de Hato Masaguaral, GU (**cuadro 134**). Sin PDF en línea.
10. **Álvarez Gubinelli & Leite de Souza (2016)**, *Pittieria* 40: 106-121 — Finca San Carlos (DEFORSA), CO (**cuadro 55**). Servidor Saber ULA caído por timeout.
11. **Soler et al. (2012)**, *Agronomía Trop.* 62(1-4): 25-38 — IVI y diversidad de leñosas en Llanos Altos Centrales, GU (**cuadros 82 y 108**, nivel 0). PDF da HTTP 404 en SciELO/Dialnet.

---

## 3. Parte B: transcripciones y cuadre de totales

Se transcribieron **18 obras** (**1.753 filas**, **1.302** taxones sumados por obra, **1.148** nombres impresos distintos en conjunto).

| `id_obra` | Cuadros (nivel) | Filas CSV | Taxones únicos | Total declarado (pág.) | Diferencia explicada |
|---|---|---:|---:|---:|---|
| `adiciones_cojedes_delascio_2019` | 55, 79, 80, 132 (0/1) | 20 | 20 | 20 (p. 123 / PDF p. 1) | 0 (exacto; 17 localidades en `lugar` y altitudes por fila). |
| `bloque_junin_llanos_gordon_2012` | 139, 166 (0) | 172 | 172 | 171 (p. 107 / PDF p. 9) | +1: Anexo 1 imprime `Borreria capitata` bajo Scrophulariaceae (p. 133) además de `Spermacoce capitata` (sin. `Borreria capitata`) bajo Rubiaceae. |
| `bosque_deciduo_arboreo_cojedes_camacaro_2013a` | 79 (1) | 73 | 73 | 80 (p. 1 / PDF p. 1) | −7: Cuadro 1 (p. 4) solo imprime 76 filas (72 nombradas + 4 `NI` omitidas); se añade `P. laevis` de Cuadro 2 (p. 5); 3 especies declaradas faltan en la maquetación impresa. |
| `bosque_deciduo_herbaceo_cojedes_camacaro_2013b` | 79 (1) | 104 | 97 | 98 (p. 121 / PDF p. 1) | −1 taxón (1 `NI` omitida en Cuadro 2 p. 125); 104 filas porque 7 especies aparecen en `bosque` y `sabana`. |
| `calabozo_arroz_vivas_2010` | 134 (1) | 15 | 15 | 11 hospederas / 15 en cuadro (p. 371 / PDF p. 3) | 0 respecto al cuadro (11 gramíneas hospederas + 4 no hospederas; 2 cultivos marcados «cultivada según la obra»). |
| `ceiba_mocha_infante_gamez_2014` | 84 (0) | 24 | 24 | 24 (p. 179 / PDF p. 3) | 0 (exacto; Cuadro 2, p. 180 / PDF p. 4). |
| `epifitas_morichal_maturin_romero_2025` | 91 (1) | 23 | 23 | No declara total en texto; 23 en Tabla 1 (p. 109 / PDF p. 3) | 0 respecto a Tabla 1. |
| `guaribe_bosque_seco_miliani_2008` | 84 (0) | 35 | 21 | 21 (p. 213 / PDF p. 3) | 0 en taxones (35 filas porque 14 especies aparecen en `bosque_1` y `bosque_2`). |
| `guaribe_dos_fincas_rengifo_2008` | 61 (1) | 50 | 26 | 26 por finca (p. 208 / PDF p. 2) | −1 por finca: se omite la entrada `Morrocoycito / NIB` (sin nombre científico) presente en ambas fincas; 25 filas en `finca_a` + 25 en `finca_b` = 50 filas (26 taxones distintos entre ambas fincas). |
| `hato_el_frio_llanos_galan_2006` | Fuera (p. partida) | 572 | 226 | No declara total propio (Tablas 2-12) | Solo inventarios propios de los autores en 15 localidades venezolanas; excluidos Castroviejo & López (1985), Susach Campalans (1989), Cuba, Paraguay, Perú, Antillas, familias sin género, `Nitella sp.` (alga) y `Ricciocarpus natans` (briófita). |
| `la_iguana_mantecal_zoppi_2009` | Fuera (p. partida) | 11 | 11 | 11 vasculares (p. 72 / PDF p. 4) | 0 (exacto; Tabla 1 p. 72; excluida Tabla 3 de algas del perifiton). |
| `las_delicias_morichal_maturin_sanchez_2022` | 91 (1) | 10 | 10 | 10 (p. 37 / PDF p. 3) | 0 (exacto; Tabla 1 imagen p. 38 / PDF p. 4). |
| `llanos_altos_centrales_soler_2014` | 82, 108 (0) | 28 | 18 | 18 con VP en Cuadro 1 (p. 54 / PDF p. 4) | 0 en taxones (28 filas repartidas en `bosque`, `arbustal` y `sabana`; el resumen declara 34 leñosas totales en el inventario general, pero solo publica las 18 con VP). |
| `mapirito_morichal_maturin_romero_2023` | 91 (1) | 22 | 22 | 22 (p. 75 / PDF p. 3) | 0 (exacto; Tabla 1 imagen p. 76 / PDF p. 4). |
| `nicolasito_santa_rita_demartino_2002` | 164 (2) | 228 | 228 | 231 (p. 5 / PDF p. 5) | −3 respecto al total declarado: Cuadro 5 escaneado (pp. 24-30) imprime realmente **232** filas, de las cuales se omiten 4 sin nombre científico (`Cyperaceae (del congrial)`, `No deter.`, `Asta Blanca`, `Ciruelo de galería`). |
| `paria_humedales_sucre_gordon_2021` | 45 (0) | 131 | 81 | 99 gamma (p. 242 / PDF p. 36) / 81 en Tabla 10 (pp. 247-248) | −18 taxones respecto a la riqueza gamma porque el «Anexo 1» citado en p. 242 **no fue publicado en el PDF**; Tabla 10 (pp. 41-42 del PDF) imprime 81 taxones (131 presencias especie-humedal en 8 sitios). |
| `rio_tigre_morichal_pena_2019` | 114 (1) | 206 | 206 | 218 (p. 137 / PDF p. 1) | −12 respecto al total declarado: Anexo 1 (pp. 224-228 / PDF pp. 88-92) imprime **222** filas, de las cuales se omiten 16 indeterminadas/solo familia. |
| `valle_pascua_arvenses_gamez_2011` | 110 (1) | 29 | 29 | 29 (p. 135 / PDF p. 3) | 0 (exacto; Cuadro 1 p. 135 / PDF p. 3). |
| **TOTAL (18 obras)** | **16 cuadros cubiertos** | **1.753** | **1.302** (1.148 glob.) | — | Todos los desvíos documentados por obra y página. |

---

## 4. Parte C: lugares sin situar (`C_lugares/propuestas.csv`)

Se evaluaron los **30 lugares** de `lugares_sin_situar.csv`: **12 `punto`** (6 confianza alta, 6 media), **1 `poligono`** (confianza alta) y **17 `no_se_puede`**. Todos los puntos fueron comprobados geométricamente dentro de su polígono estatal en `docs/explorador/data/estados.geojson`, y `anp:Santos Luzardo` fue verificado en `docs/data/parques_nacionales.geojson`.

### 4.1 Lugares situados (13 de 30)

| `id_obra` | `lugar` | Propuesta | Coordenada / polígono | Estado | Confianza | Prueba principal |
|---|---|---|---|---|---|---|
| `bosques_llanos_aymard_2007` | `tucupido` | `punto` | `9.0167, -69.9500` | PO | alta | 32 colectas GBIF en embalse/selva río Tucupido (Davidse et al. 1982; Liesner et al. 1982). |
| `bosques_llanos_aymard_2007` | `la_yuca` | `punto` | `8.7833, -70.2333` | BA | media | 36 colectas GBIF en valle medio-alto río La Yuca (Liesner & Guariglia 1981). |
| `bosques_llanos_aymard_2007` | `las_caldas` | `punto` | `9.0833, -69.9167` | PO | alta | 24 colectas GBIF del propio **G. A. Aymard & E. Flores (1991)** en «Quebrada Los Baños (aguas termales), vía Las Panelas» (la obra cita «Quebrada Las Caldas de Los Baños», p. 16). |
| `bosques_llanos_aymard_2007` | `rio_caicara` | `punto` | `7.5667, -69.2500` | AP | alta | 36 colectas GBIF en Caño Caicara, 11 km O de Mantecal (Davidse & González 1978). |
| `bosques_llanos_aymard_2007` | `capanaparo_cinaruco` | `poligono` | `anp:Santos Luzardo` | AP | alta | Parque Nacional Santos Luzardo (Cinaruco-Capanaparo, 5.843,68 km², 100 % en AP). |
| `bosques_llanos_aymard_2007` | `el_sombrero` | `punto` | `9.2167, -67.0333` | GU | media | Colectas GBIF 10-30 km al S de El Sombrero (Agostini 1974; Keller-Grein 1984; Zuloaga et al. 1989). |
| `bosques_llanos_aymard_2007` | `el_baul` | `punto` | `9.4333, -68.1667` | CO | media | Colectas GBIF en Río Pao / Paraima al N de El Baúl (Trujillo 1962; Ramia & Ortiz 1990; Fernández & Gonto 2009). **Advertencia:** NO usar `cuenca:Pao`, que corresponde al río Pao en Anzoátegui. |
| `bosques_llanos_aymard_2007` | `norte_maturin` | `punto` | `9.8253, -63.1467` | MO | media | Colectas GBIF 8-14 km al N-NO de Maturín (Gonto et al. 2019-2020; Johnson 1983). |
| `bosques_llanos_aymard_2007` | `jusepin` | `punto` | `9.8300, -63.5000` | MO | alta | Colectas directas de **G. A. Aymard (1990)** a 20 km al N de Jusepín (Dtto. Piar). |
| `bosques_llanos_aymard_2007` | `guanipa` | `punto` | `9.6700, -62.8300` | MO | alta | Colectas directas de **Aymard & González (1990)** en «Río Guanipa, 40 km al SSE de Maturín». |
| `morichales_llanos_fernandez_2007` | `oritupano` | `punto` | `9.0700, -63.4200` | MO | media | Colectas directas de **Á. Fernández (1998-2003)** en morichales de Oritupano / Aguasay. |
| `morichales_llanos_fernandez_2007` | `tigre` | `punto` | `8.8833, -64.2667` | AN | media | Colectas GBIF (Agostini 1979; Huber 1996; Delascio et al. 1987) + coordenadas impresas de Peña-Colmenarez & Gordon-Colón (2019 [2020], Tabla 1, p. 147). |
| `morichales_llanos_fernandez_2007` | `morichal_cojedes` | `punto` | `8.9368, -68.0869` | CO | alta | Colectas GBIF en «Hato Piñero, Municipio Girardot, El Morichito» (Milano & Michelangeli #2138 y #2141, 2002), exactamente el morichal antrópico de Delascio (1999) citado en Fernández (2007, p. 51 y p. 94). |

### 4.2 Lugares descartados (`no_se_puede`, 17 de 30)

- **Regiones, franjas o ríos demasiado amplios (15):** `norte_guanare`, `rio_guanare`, `rio_portuguesa` (su polígono `cuenca:Portuguesa` abarca 8 estados; si se quisiera un punto representativo en PO, existen 34 colectas de Aymard et al. en `9.0800, -69.5800`), `maporales`, `dolores_arismendi` (>100 km entre Libertad y Arismendi), `cunaviche` (>150 km), `apure_meridional`, `palmar_camaguan` (~150 km, excede `anp:Esteros de Camaguán`), `guarico_orituco`, `morichal_calabozo` (>110 km), `caramacatales`, `mesas_orientales`, `secos_orientales`, `noroeste_monagas` y `orinoco_mesa`.
- **Sin ≥ 2 colectas fiables en el topónimo exacto (2):**
  - `santa_barbara` («Al ESE de Santa Bárbara de Barinas»): las colectas GBIF de Liesner & González (1980) rotuladas «31 km ESE of Santa Barbara» (`7.6833, -71.4667`) caen en realidad al **OSO** de Santa Bárbara de Barinas (presa del río Caparo, límite con Mérida), y las de Río Yaure (`7.7014, -71.2853`) al **SO**.
  - `saman_apure` («Alrededores de Samán de Apure»): los ejemplares GBIF que mencionan «El Samán» corresponden a Hato El Frío (entre El Samán y Mantecal), ya incluido como lugar independiente (`hato_el_frio`) en la misma obra.

---

## 5. Dudas abiertas (una por línea, con su página)

- `Miliani et al. (2008)`, Cuadro 1 (p. 213 / PDF p. 3): `Bromelia pinguin` aparece sin familia impresa (columna `familia` dejada vacía); se conservan grafías impresas como `Phitecellobium`, `Caseareia` y `Anacardicaceae`.
- `Rengifo et al. (2008)`, Cuadro 1 (p. 209 / PDF p. 3): `Arabidaea brachypoda` está impresa bajo la familia `Leguminosae` (posible errata de maquetación por Bignoniaceae); `Borreria lavéis grises` es probable errata de *Borreria laevis* (Lam.) Griseb.; la fila `Morrocoycito` aparece como `NIB` (no identificada) y se omitió en ambas fincas.
- `Gámez López et al. (2011)`, Materiales y Métodos (p. 134 / PDF p. 2): las coordenadas UTM impresas (`4315427 N y 1257908 E`) son anómalas para Valle de la Pascua (Guárico); además Cuadro 1 (p. 135 / PDF p. 3) desplaza la columna `Familia` en 4 filas (`Eleusine indica` bajo `Cyperaceae`, `Rottboellia cochinchinesis` y `Sorghum verticilliflorum` bajo `Malvaceae`, `Sida Sp.(ASDI)` bajo `Poaceae`), todas conservadas verbatim con aviso en `nota`.
- `Camacaro et al. (2013a)`, Resumen y Cuadro 1-2 (pp. 1, 4-5 / PDF pp. 1, 4-5): el resumen declara 80 especies y 34 familias, pero Cuadro 1 solo imprime 76 filas (72 nombradas + 4 `NI`) en 30 familias; `P. laevis` aparece en Cuadro 2 (p. 5) y se identifica como *Pseudolmedia laevis* en la Parte II (p. 124), faltando otras 3 especies en la tabla impresa; `Astronium graveolens` imprime familia `Anarcadiaceae` (p. 4).
- `Camacaro et al. (2013b)`, Cuadro 2 (p. 125 / PDF p. 5): 1 especie figura como `NI` y se omite; grafías impresas conservadas verbatim (`Hyptis suavolens`, `Desmoduim`, `Bracharia`, `Eragrostis maypurencis`, etc.).
- `Gordon & Pardo (2012)`, Anexo 1 (pp. 129-133 / PDF pp. 31-35): el texto declara 171 especies promisorias (p. 107), pero el Anexo 1 imprime 172 filas porque `Borreria capitata (Ruiz y Pav.) DC.` está duplicada bajo `Scrophulariaceae` (p. 133 / PDF p. 35) junto a `Spermacoce capitata Ruiz y Pav., sin. Borreria capitata` bajo `Rubiaceae`; varios epítetos y familias llevan erratas tipográficas (`Amarantaceae`, `Malpiguiaceae`, `Copernicia tectorum (Kunth) Mart.)`, p. 129).
- `Peña-Colmenarez & Gordon-Colón (2019 [2020])`, portada y Anexo 1 (pp. 137, 224-228 / PDF pp. 1, 88-92): conflicto de fechas editoriales (cabecera «Julio-Diciembre, 2019» vs «Recibido: marzo 2020 / Aceptado: septiembre 2020»); el resumen declara 218 especies pero Anexo 1 tiene 222 filas (16 indeterminadas/solo familia omitidas → 206 transcritas); `Hypenia salzmannii` aparece bajo `Sterculaiaceae` (p. 227), `Microchilus sp.` tiene género impreso `Erutrosdes` (p. 228) y dos filas llevan doble `cf.` (`Coccoloba`, `Cupania`, p. 227).
- `Gordon Colón et al. (2021)`, texto y Tabla 10 (pp. 242, 247-250 / PDF pp. 36, 41-44): el texto declara 99 especies y remite a un «Anexo 1» (p. 242) que no aparece en el PDF publicado; en Tabla 10 (p. 248 / PDF p. 42) `Salicornia perennis` tiene `x` en `LB` mientras que el texto (p. 250) la menciona en `M2`; `Spirodela intermedia` (`Frec = 2`, 1 `x`) y `Wolffia brasiliensis` (`Frec = 3`, 2 `x`) muestran desajuste entre marcas `x` y la columna `Frec` (p. 248).
- `Romero Castrillo & Sánchez-Mercado (2023)`, Tabla 1 (p. 76 / PDF p. 4): `Strelitzia reginae` figura bajo `HELICONIACEAE` con nombre común «Riquiriqui o Platanillo» (probable error de identificación por *Heliconia* o ejemplar ornamental, pero los autores no la marcan como cultivada).
- `Sánchez-Mercado et al. (2022)`, Área de estudio (p. 36 / PDF p. 2): la coordenada UTM impresa (`443348/1070171`) en zona 20N cae ~35 km al O de Maturín (probable error de huso/eje frente a la descripción textual «2,5 km al sur de Maturín»).
- `Vivas C. & Astudillo (2010)`, texto y Cuadro (p. 371 / PDF p. 3): el texto menciona al sorgo como `Sorghum vulgare Roem and Schult`, mientras que el Cuadro imprime `*Sorghum arundinaceum Roem and Schult.`.
- `Galán de Mera et al. (2006)`, Tablas 3 y 10 (pp. 105, 119 / PDF pp. 9, 23): en Tabla 3 (p. 105) la nota `Localidades:` solapa el inventario 8 entre `estación biológica` (5-10) y `Matagorda` (8; asignado a `matagorda` con nota); en Tabla 10 (p. 119) la línea `Cabomba piauhyensis 3; Maranta arundinacea + en 13` usa punto y coma en lugar de coma (ambas especies asignadas a inv. 13).
- `De Martino et al. (2002)`, Cuadro 5 (pp. 24-30 / PDF pp. 24-30): declara 231 especies (p. 5) pero imprime 232 filas (4 sin nombre científico omitidas → 228 transcritas); en p. 26 `Bowdichia virgilioides` y `Centrosema venosum` comparten celda sin línea horizontal; utiliza siglas Weber (1982) de 3 letras para `familia`.
- `Delascio-Chitty (2019)`, texto (p. 124 / PDF p. 2): `Echinodorus grandiflorus subsp. aurrus` imprime fecha de colecta `-/06/1892` (probable errata por `1982`).
- `C_lugares/propuestas.csv`: `el_baul` (`bosques_llanos_aymard_2007`) advierte que `cuenca:Pao` en `cuencas_hidrograficas.geojson` pertenece al río Pao de Anzoátegui y no al de Cojedes; `santa_barbara` requiere revisar la localidad original de Steyermark/Liesner porque el rótulo «31 km ESE of Santa Barbara» en GBIF tiene coordenada al OSO de Santa Bárbara de Barinas.

---

## 6. Lo que no se pudo leer o descargar

- **Anexo 1 ausente en el PDF publicado:** `Gordon Colón et al. (2021)` (*Acta Biol. Venez.* 41(2): 207-263, p. 242) cita un «Anexo 1» con 99 especies que no está incluido en las 57 páginas publicadas; solo se pudo transcribir la Tabla 10 (81 especies, pp. 247-248 / PDF pp. 41-42).
- **Servidores institucionales inaccesibles por timeout (2026-12-20):** `saber.ula.ve` y `erevistas.saber.ula.ve` (`León Hernández 2015`, `Álvarez Gubinelli & Leite de Souza 2016`, `Herrera Godoy & Núñez Ravelo 2024`, `Bevilacqua & González 1994`, `Kochaniewicz & Plonczak 2004`).
- **Enlaces oficiales rotos (HTTP 404):** `revistas.unellez.edu.ve` (`Farreras & Aymard 2011`) y `ve.scielo.org`/Dialnet (`Soler et al. 2012`).
- **Repositorios que devolvieron HTML/verificación, HTTP 403 o login (no se eludieron):** `utoronto.scholaris.ca` (`Fariñas et al. 2011`, `Casado et al. 2001`), `oaktrust.library.tamu.edu` (`Frómeta Bello 1977`), `uchile.cl` (`Pino Suárez et al. 2021`), `saber.ucv.ve/ojs/index.php/rev_saber` (`Bello P. et al. 2009`), `saber.ucv.ve/ojs/index.php/rev_terr` (`Núñez Ravelo & Ugas Pérez 2018`).
- **Revistas/editoriales de pago:** BioOne (`Aymard-Corredor & Rangel-Ch. 2024`), JSTOR (`Delascio-Chitty 1999`), Cambridge Core (`Sarmiento et al. 2004`), CABI (`Berroterán et al. 1998`) y Elsevier (`Baruch 2005`).
- **Obras impresas no digitalizadas en abierto (15):** `Rondeau (1989)`, `Troth (1979)`, `Aristeguieta (1966, 1968)`, `Susach Campalans (1989)`, `Rosales (1990)`, `Castroviejo & López (1985)`, `Rial (1998)`, `Cuello et al. (1989)`, `Ramia & Delascio (1982)`, `Colonnello et al. (2009 [2010])`, `Bono (1996)`, `Velásquez (1965)`, `Blydenstein (1962)`; además `Dezzeo et al. (2008)` (*Interciencia* 33(10): 733-740), identificada y corregida durante la auditoría bibliográfica final de Parte A, queda pendiente de consulta/descarga.

---

## 7. Control de filas al azar (semilla reproducible `20261220`)

### 7.1 Parte B: 20 filas al azar comprobadas contra el PDF/imagen original

| # | Archivo y fila (pág. PDF) | Qué dice el CSV | Qué dice la fuente (PDF / PNG) | ¿Coincide? |
|---|---|---|---|---|
| B01 | `nicolasito_santa_rita_demartino_2002.csv` L87 (p. 26) | `Eriosema simplicifolium (HBK) G. Don` \| fam `FAB` \| `Comunidades: MOR` | Escaneo p. 26: `FAB \| Eriosema simplicifolium (HBK) G. Don \| MOR` | **Sí** |
| B02 | `bloque_junin_llanos_gordon_2012.csv` L165 (p. 35) | `Helicteres guazumaefolia Kunth.` \| fam `Sterculiaceae` \| `Hábitat: BR` | PDF p. 35: `Helicteres guazumaefolia Kunth. ... Ar BR` (bajo `Sterculiaceae`) | **Sí** |
| B03 | `la_iguana_mantecal_zoppi_2009.csv` L10 (p. 4) | `Salvinia auriculata` \| `Flotante libre; estrato E1` | PDF p. 4 Tabla 1: `Salvinia auriculata Flotante libre 1 - -` | **Sí** |
| B04 | `bosque_deciduo_arboreo_cojedes_camacaro_2013a.csv` L4 (p. 4) | `Astronium graveolens Jacq.` \| fam `Anarcadiaceae` \| `TFP 14; familia impresa «Anarcadiaceae»` | PDF p. 4 Cuadro 1: `Astronium graveolens Jacq. Anarcadiaceae 14` | **Sí** |
| B05 | `hato_el_frio_llanos_galan_2006.csv` L79 (p. 7) | `Psychotria microdon` \| `la_carmera` \| `Tabla 2 inv. 1, Tabla 2 inv. 3, Tabla 2 inv. 4` | PDF p. 7 Tabla 2: `Psychotria microdon 4 . 4 3 . ...` (invs. 1, 3, 4 = La Carmera) | **Sí** |
| B06 | `hato_el_frio_llanos_galan_2006.csv` L278 (p. 12) | `Euphorbia hirta` \| `estacion_biologica` \| `Tabla 5 inv. 1` | PDF p. 12-13 Tabla 5: `Euphorbia hirta + . . . . 4 . III` (inv. 1 = estación biológica; inv. 6 excluido por ser Castroviejo & López 1985) | **Sí** |
| B07 | `mapirito_morichal_maturin_romero_2023.csv` L4 (p. 4) | `Attalea butyracea` \| fam `ARECACEAE` \| `Yagua` | Imagen Tabla 1 p. 76 (PDF p. 4): `ARECACEAE \| Attalea butyracea \| Yagua` | **Sí** |
| B08 | `hato_el_frio_llanos_galan_2006.csv` L87 (p. 7) | `Spondias mombin` \| `la_carmera` \| `Tabla 2 inv. 1, Tabla 2 inv. 4` | PDF p. 7 Tabla 2: `Spondias mombin 2 . . 2 . ...` (invs. 1 y 4) | **Sí** |
| B09 | `guaribe_bosque_seco_miliani_2008.csv` L34 (p. 3) | `Ruellia tuberosa` \| `bosque_2` \| fam `Acanthaceae` \| `Yuquilla` | PDF p. 3 Cuadro 1: `Yuquilla Ruellia tuberosa Acanthaceae 0 4,2 2,1c` | **Sí** |
| B10 | `mapirito_morichal_maturin_romero_2023.csv` L19 (p. 4) | `Acrostichum danaeifolium` \| fam `PTERIDACEAE` \| `Helecho` | Imagen Tabla 1 p. 76 (PDF p. 4): `PTERIDACEAE \| Acrostichum danaeifolium \| Helecho` | **Sí** |
| B11 | `hato_el_frio_llanos_galan_2006.csv` L210 (p. 9) | `Sarcostemma clausum` \| `estacion_biologica` \| `Tabla 3 (Otras plantas) inv. 5` | PDF p. 9 Tabla 3 pie: `Sarcostemma clausum 1 en 5;` (inv. 5 = estación biológica) | **Sí** |
| B12 | `nicolasito_santa_rita_demartino_2002.csv` L83 (p. 26) | `Clitoria guianensis (Aubl.) Benth.` \| fam `FAB` \| `Comunidades: STAP, STIR, STIP` | Escaneo p. 26: `FAB \| Clitoria guianensis (Aubl.) Benth. \| STAP, STIR, STIP` | **Sí** |
| B13 | `bloque_junin_llanos_gordon_2012.csv` L13 (p. 31) | `Copernicia tectorum (Kunth) Mart.)` \| fam `Arecaceae` \| `Hábitat: STa, BD` | PDF p. 31 Anexo 1: `Copernicia tectorum (Kunth) Mart.) ... A STa, BD` | **Sí** |
| B14 | `nicolasito_santa_rita_demartino_2002.csv` L77 (p. 26) | `Sebastiana corniculata (Vahl) Pax` \| fam `EUP` \| `Comunidades: MOR; grafía impresa «Sebastiana»` | Escaneo p. 26: `EUP \| Sebastiana corniculata (Vahl) Pax \| MOR` | **Sí** |
| B15 | `bosque_deciduo_herbaceo_cojedes_camacaro_2013b.csv` L71 (p. 6) | `Cyperus haspan L.` \| `sabana` \| fam `Cyperaceae` \| `TFP 44; Cuadro 3` | PDF p. 6 Cuadro 3: `Cyperus haspan L. 44 S,B` (con fila aparte para `bosque`) | **Sí** |
| B16 | `llanos_altos_centrales_soler_2014.csv` L3 (p. 4) | `Acacia macracantha` \| `bosque` \| `Cují hediondo` | PDF p. 4 Cuadro 1: `Acacia macracantha 1,8 3,5 - - 6,3 - -` (solo en Bosque); nombre común «Cují hediondo» en p. 5 | **Sí** |
| B17 | `bloque_junin_llanos_gordon_2012.csv` L31 (p. 31) | `Pfaffia iresinoides (Kunth) Spreng` \| fam `Amarantaceae` \| `Hábitat: STa` | PDF p. 31 Anexo 1: `Amarantaceae Pfaffia iresinoides (Kunth) Spreng ... H STa` | **Sí** |
| B18 | `paria_humedales_sucre_gordon_2021.csv` L105 (p. 42) | `Rhizophora mangle` \| `manglar_yaguaraparo` | Imagen Tabla 10 p. 248 (PDF p. 42): `Rhizophora mangle \| Rman \| M2=x \| Frec=1` | **Sí** |
| B19 | `hato_el_frio_llanos_galan_2006.csv` L117 (p. 8) | `Phthrirusa stelis` \| `la_carmera` \| `Tabla 2 inv. 1, 2, 4, Tabla 4 inv. 2, 4, 5; grafía impresa conservada verbatim` | PDF p. 8 Tabla 2 (`Phthrirusa stelis 1 + . 1 . ...`) y p. 11 Tabla 4 (`Localidades: 1-6- La Carmera`) | **Sí** |
| B20 | `guaribe_dos_fincas_rengifo_2008.csv` L17 (p. 3) | `Cordia thaisiana` \| `finca_b` \| fam `Boraginaceae` \| `Pardillo` | PDF p. 3 Cuadro 1: `Pardillo Cordia thaisiana Boraginaceae M/F 1,69 + 1,62 9,45 + 3,63` | **Sí** |

**Resultado Parte B:** **20/20 filas coinciden (0 errores).**

### 7.2 Parte A: 10 citas al azar comprobadas contra la fuente (y revisión completa posterior)

| # | Línea `candidatas.csv` | Acceso | Cita revisada | Qué dice la fuente | ¿Coincidía en 1.ª pasada? |
|---|---|---|---|---|---|
| A01 | L13 | `abierto` | Gámez López et al. (2011), *Agronomía Trop.* 61(2): 133-139 | PDF p. 1 (SciELO VE): coincide título, autores, año, revista, páginas y localidad Valle de la Pascua | **Sí** |
| A02 | L49 | `restringido` | Delascio-Chitty (1999), *Acta Bot. Venez.* 22(1): 185-194 | Referencia verificada en web/JSTOR: autor, año, título, volumen, páginas 185-194 | **Sí** |
| A03 | L32 | `restringido` | Núñez Ravelo & Ugas Pérez (2018), *Terra Nueva Etapa* 34(55) | Registro UCV/Google Scholar: las páginas reales son **193-218** (en la tabla inicial figuraba `1-16`) | **No (corregida)** |
| A04 | L37 | `no_en_linea` | Rondeau (1989), *Bol. Soc. Venez. Ci. Nat.* 43(146): 29-156 | Citas bibliográficas SciELO/catálogos: coincide autor, año, título, vol. 43(146), pp. 29-156 | **Sí** |
| A05 | L52 | `no_en_linea` | Colonnello et al. (2009 [2010]), *Mem. Fund. La Salle Ci. Nat.* | Registro bibliográfico: el número real es **69(172)** (fechado 2009, publicado 2010), pp. 5-35 (figuraba `69(171)`) | **No (corregida)** |
| A06 | L18 | `abierto` | Galán de Mera et al. (2006), *Acta Bot. Malacitana* 31: 97-129 | PDF p. 1 (DOI 10.24310/abm.v31i31.7124): coincide literalmente | **Sí** |
| A07 | L16 | `abierto` | Sánchez-Mercado et al. (2022), *Acta Biol. Venez.* 42(1): 35-42 | PDF p. 1 (Saber UCV): coincide literalmente | **Sí** |
| A08 | L12 | `abierto` | Rengifo et al. (2008), *Zootecnia Trop.* 26(3): 207-210 | PDF p. 1 (SciELO VE): coincide literalmente (año impreso 2008 confirmado) | **Sí** |
| A09 | L33 | `restringido` | Bevilacqua & González (1994), *Ecotrópicos* 7(2): 23-34 | Registro Saber ULA / Dialnet: título exacto dice «y acción del fuego» sin «la» (autores, revista, vol. y pp. coincidían) | **Parcial (corregida)** |
| A10 | L6 | `abierto` | Soler et al. (2014), *Rev. Fac. Agron. (UCV)* 40(2): 51-57 | PDF p. 1 (Saber UCV): coincide literalmente (año impreso 2014 confirmado) | **Sí** |

**Acción correctiva aplicada tras el control de Parte A:** al detectarse más de una discrepancia en citas no descargadas (`A03` y `A05`, más la partícula «la» en `A09`), y conforme a la regla del README («Si falla más de una, revisa la tabla entera»), se revisaron **las 33 citas no descargadas** (`restringido` y `no_en_linea`) de `A_busqueda/candidatas.csv` contra registros bibliográficos en línea y se corrigieron **15 registros** (`Farreras & Aymard 2011` pp. 12-22; `Soler et al. 2012` pp. 25-38; `Álvarez Gubinelli & Leite de Souza 2016` *Pittieria* 40: 106-121; `Herrera Godoy & Núñez Ravelo 2024` pp. 186-200; `Núñez Ravelo & Ugas Pérez 2018` pp. 193-218; `Bevilacqua & González 1994` título; `Fariñas et al. 2011` 7 autores y pp. 22-33; `Bello P. et al. 2009` autores y pp. 118-125; `Dezzeo et al. 2008` *Interciencia (Caracas)* 33(10): 733-740 en lugar de «Chacón et al. 2007»; `Rial 1998` 58(150): 59-68; `Kochaniewicz & Plonczak 2004` 48(2): 55-67; `Pino Suárez et al. 2021` 5 autores y pp. 99-115; `Colonnello et al. 2009 [2010]` 69(172): 5-35; `Frómeta Bello 1977` tesis doctoral; `Velásquez 1965` 26(109): 59-101), actualizando también los rótulos abreviados en `A_busqueda/cuadros_revisados.csv` y volviendo a validar `scripts/citas.py` con **0 advertencias** en los 57 registros y en las 18 fichas de Parte B.
