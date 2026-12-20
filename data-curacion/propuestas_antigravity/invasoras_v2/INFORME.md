# Informe — Tarea 6 (`invasoras_v2`): paquete corregido de plantas invasoras

**Fecha:** 2026-12-19  
**Carpeta:** `data-curacion/propuestas_antigravity/invasoras_v2/`  
**Reglas respetadas:** No se modificó `invasoras/` ni ningún archivo fuera de `invasoras_v2/`; no se ejecutó el pipeline ni se hicieron commits; solo se descargaron PDF de acceso abierto en `invasoras_v2/pdfs_abiertos/`.

---

## 1. Corrección punto por punto de los 7 errores detectados por Claude Code

1. **`rojas_sandoval_2022` (DOI `10.3389/fenvs.2022.687723`):** eliminada por completo. Corresponde a **Salgado-Negret, Urbina-Cardona, Noguera-Urbano, Cruz-Rodríguez & Baptiste (2022)** y estudia la Orinoquia **colombiana** (no Venezuela). Sus especies pasaron a `pendientes.csv` a la espera de obras venezolanas leídas.
2. **Obras no leídas usadas como prueba:** eliminadas de `invasoras.csv`. Ninguna fila de `invasoras.csv` cita Ojasti (2001), el *Manual* de Herrera et al. (2016) ni artículos cerrados; todas pasan a `pendientes.csv` y figuran con `leida = no` en `obras.csv`.
3. **Autores verificados en Crossref / DataCite / cabecera del PDF (nunca de memoria):**
   - `herrando_moraira_2020`: verificada directamente vía `scripts/citas.py → desde_crossref` (DOI `10.1038/s41598-020-60079-2`; 14 autores, incluidos **P. Cachón-Ferrero**, **P. A. González-Gutiérrez** y **A. Stinca**; formateada con `et al.` por superar `AUTORES_MAX = 10`).
   - `lopes_et_al_2023`: los **8 autores completos** copiados de Crossref (`Lopes, A., L. O. Demarchi, M. T. F. Piedade, J. Schöngart, F. Wittmann, C. B. R. Munhoz, C. S. Ferreira & A. C. Franco`), sin `et al.`.
   - `safont_et_al_2014`: corregido a **Y. Vivas** (Crossref: `Yuribia Vivas`).
   - **Validación automática:** las 33 citas de `obras.csv` pasan `scripts/citas.revisar()` con **0 problemas de estilo**.
4. ***Salsola kali* / *Salsola tragus*:** comprobado en el volcado local (`data-fuentes/gbif_venezuela.zip`) y en la API de GBIF: hay **3 ejemplares** de la misma colecta de *Ángel Fernández 11959* (noviembre de 1997, alrededores de Quíbor, municipio Jiménez, Lara, «en campos cultivados o tierras preparadas para cultivo»: `IVIC 10263`, `MA-01-00827900` y `MO 100730391`), determinados como *Salsola kali* var. *tenuifolia* Tausch, sinónimo en `wcvp (3).zip` de ***Salsola tragus* L.** (`powo_id = 307757-2`, ausente de `flora.json`). Incorporados en `altas.csv` como `silvestre` (maleza arvense).
5. ***Acacia mangium*:** inspeccionados los 7 ejemplares `IVIC` de GBIF Venezuela (5 en la descarga local + 2 en la API). **4 son explícitamente cultivados** (`IVIC 23581` y `23524`: «Sembradío de acacias… en Uverito»; `IVIC 46896`: «Jardín Botánico del Orinoco»; `IVIC 60637`: «Sembrado en un jardín de una casa») y **3 no indican condición** (`no lo dice`). *Koutika & Richardson (2019)* solo mencionan plantaciones en Venezuela en los años 80, por lo que no se usa como prueba de invasión y la especie queda en `altas.csv` (con cada etiqueta) y `pendientes.csv`.
6. ***Kalanchoe daigremontiana*:** retirada de `invasoras.csv` porque *Herrando-Moraira et al. (2020)* (leída en PDF) corrigen que las poblaciones invasoras del PN Cerro Saroche son ***Kalanchoe × houghtonii*** (`powo_id = 60441904-2`, `VEN = introduced` en WCVP). *K. × houghtonii* figura en `invasoras.csv` (p. 12) y en `altas.csv`; *K. daigremontiana* pasa a `pendientes.csv`.
7. **Sigla `VA` y obras ya integradas:** no aparece `VA` en ningún archivo (siempre `DF`). Se comprobó en `data-curacion/protologos_ubicacion.csv` que *Meier (2006)*, *Delascio Chitty & Nozawa (2010)*, *Grande & Nozawa (2010)* y *Nozawa & Grande (2010)* ya están integradas allí, por lo que sus estados y altitudes no se presentan como novedades de distribución; solo aportan la evidencia textual de carácter invasor, naturalizado o de riesgo.

---

## 2. Archivos entregados y totales

| Archivo | Contenido | Filas |
|---|---|---:|
| [`invasoras.csv`](invasoras.csv) | Una fila por **especie × obra leída**, con `frase_textual` literal (< 25 palabras), página exacta, lugar, estados (sin `VA`) y `ecosistema_impreso` solo cuando lo imprime la obra. Desglose por `categoria`: **19 `invasora`**, **4 `naturalizada`**, **2 `riesgo`**. | 25 (21 especies, 14 obras leídas) |
| [`obras.csv`](obras.csv) | 14 obras leídas (`leida = si`) + 19 obras no leídas (`leida = no`) citadas solo en `pendientes.csv`. Todas en estilo `scripts/citas.py` (`0` avisos en `citas.revisar()`). | 33 |
| [`altas.csv`](altas.csv) | Todos los ejemplares preservados en GBIF Venezuela de 9 taxones ausentes de `flora.json` (*Kalanchoe × houghtonii*, *Salsola tragus*, *Acacia mangium*, *Vachellia nilotica*, *Albizia procera*, *Psidium cattleyanum*, *Solanum nigrum*, *Typha latifolia*, *Typha angustifolia*), con etiqueta textual, `condicion_etiqueta` (`9 silvestre`, `4 cultivado`, `19 no lo dice`) y conteo aparte de observaciones ciudadanas. | 32 |
| [`pendientes.csv`](pendientes.csv) | Especies invasoras o de riesgo sin obra venezolana leída en `invasoras.csv` y las obras concretas que haría falta conseguir. | 35 |
| `pdfs_abiertos/` | 10 PDF de acceso abierto descargados y leídos localmente (más 4 obras leídas directamente de `data-fuentes/`: *Duno de Stefano et al. 2007*, *Grande & Nozawa 2010*, *Nozawa & Grande 2010* y *Vera 2022*). | 10 PDF |

---

## 3. Comprobación obligatoria de 20 filas al azar (reabriendo la fuente)

Se seleccionaron 20 filas al azar de `invasoras.csv` (`random.Random(20261219)`), se reabrió el PDF de origen en la página indicada y se contrastó la frase literal (`scripts/05_build_invasoras_v2.py` → `auditoria_20_aleatorias.json`). **Resultado: 20/20 coinciden (0 fallos).**

| Fila CSV | Especie | Obra (`pagina`) | Extracto verificado en el PDF original | ¿Coincide? |
|---:|---|---|---|---|
| 3 | *Persicaria nepalensis* | `meier_2006` (p. 1 del PDF) | «p. nepalensis es una maleza agresiva de los cultivos (especialmente en cultivos de fresa) y a lo largo de los…» | SI |
| 4 | *Poa annua* | `delascio_nozawa_2010` (p. 357) | «estos taxa son exóticos a la biorregión, y dada su posible amenaza a la biodiversidad nativa como especie inva…» | SI |
| 6 | *Scaevola taccada* | `grande_nozawa_2010` (p. 33) | «en el presente artículo se reporta por primera vez la naturalización de scaevola taccada (goodeniaceae) en ven…» | SI |
| 7 | *Eragrostis paniciformis* | `nozawa_grande_2010` (p. 81) | «la especie muestra comportamiento arvense, creciendo en lugares intervenidos expuestos al sol.» | SI |
| 8 | *Asystasia gangetica* | `lujan_2011` (p. 131) | «la naturalización de esta especie exótica representa una amenaza potencial para varios cultivos y para la vege…» | SI |
| 9 | *Halophila stipulacea* | `rodriguez_guia_2018` (p. 109) | «la especie halophila stipulacea, considerada invasora en las costas del caribe, fue reportada por primera vez…» | SI |
| 10 | *Azadirachta indica* | `finol_2019` (p. 153) | «su alto grado de diseminación ha empezado a desplazar la vegetación autóctona de la localidad… considerándola así una planta invasora» | SI |
| 11 | *Kalanchoe × houghtonii* | `herrando_moraira_2020` (p. 12) | «in cerro saroche, venezuela, a semiarid site with a typical xeric environment composed of spiny scrubs and tho…» | SI |
| 12 | *Halophila stipulacea* | `figueroa_brante_2020` (p. 7) | Tabla 1 p. 7: «Tracheophyta · Halophila stipulacea · Invasora · IV, V» | SI |
| 13 | *Crotalaria lanceolata* | `bello_pulido_2022` (p. 5) | «se presenta el primer registro de la especie invasora crotalaria lanceolata para el estado sucre.» | SI |
| 15 | *Cenchrus ciliaris* | `vera_2022` (p. 276) | «azadirachta indica y cenchrus ciliaris mostraron conjuntamente los valores más elevados… lo cual se relaciona con su capacidad invasora y de especies naturalizadas» | SI |
| 16 | *Halophila stipulacea* | `barrios_montilla_2026` (p. 22) | «una pradera extensa y de crecimiento denso de este pasto marino exótico… esta especie invasora se caracteriza por su alta resiliencia» | SI |
| 18 | *Eleusine indica* | `duno_de_stefano_2007` (p. 299) | «nativa de la india, a veces invasora.» | SI |
| 19 | *Pontederia crassipes* | `duno_de_stefano_2007` (p. 323) | «frecuentemente escapada de cultivo, siendo una de las plantas acuáticas con mayor capacidad invasora de los tr…» | SI |
| 20 | *Cucumis melo* | `duno_de_stefano_2007` (p. 453) | «introducida y ampliamente cultivada por sus frutos comestibles; ocasionalmente invasora.» | SI |
| 21 | *Momordica charantia* | `duno_de_stefano_2007` (p. 455) | «nativa de áfrica y ampliamente distribuida en los trópicos de todo el mundo; cultivada por sus frutos dulces y… invasora.» | SI |
| 22 | *Phyllanthus urinaria* | `duno_de_stefano_2007` (p. 476) | «invasora nativa de asia tropical, ampliamente distribuida en el neotrópico.» | SI |
| 23 | *Ricinus communis* | `duno_de_stefano_2007` (p. 477) | «nativa de áfrica o india tropical; ampliamente naturalizada en los trópicos y subtrópicos; invasora.» | SI |
| 25 | *Portulaca grandiflora* | `duno_de_stefano_2007` (p. 632) | «introducida y cultivada como ornamental por sus hermosas flores, a veces escapada de cultivo y naturalizada.» | SI |
| 26 | *Portulaca oleracea* | `duno_de_stefano_2007` (p. 632) | «nativa del viejo mundo e introducida en el nuevo mundo… ocasionalmente invasora.» | SI |

---

## 4. Dudas abiertas y observaciones para Claude Code

1. **`rodriguez_guia_2026` (cita incompleta):** el PDF descargado (`Macrofauna_Yapascua_Halophila_2026.pdf`, aceptado febrero 2026, pp. 125–136) no imprime volumen ni número de *Bol. Inst. Oceanogr. Venez.*; se dejó incompleta sin inventar el dato.
2. **Nativas según POWO en `invasoras.csv`:** *Pontederia crassipes* (`310928-2`, *Duno de Stefano et al. 2007*, p. 323) y *Polypogon elongatus* (`418676-1`, *Delascio Chitty & Nozawa 2010*, p. 357) conservan su estatus `Nativa` en el portal.
3. **Candidatas de `altas.csv` para `flora.json`:**
   - **Con respaldo firme:** ***Kalanchoe × houghtonii*** (`60441904-2`: `VEN = introduced` en WCVP + *Herrando-Moraira et al. 2020*, p. 12 + `NY-02859233` + 86 obs. GBIF VE) y ***Salsola tragus*** (`307757-2`: 3 duplicados de herbario `IVIC`/`MA`/`MO` en campos cultivados de Quíbor, Lara, *A. Fernández 11959*).
   - **Para decisión editorial:** ***Vachellia nilotica*** (`77089275-1`, 2 ejemplares `IVIC` de 2014 en Los Testigos, condición no indicada) y ***Acacia mangium*** (`470839-1`, 4 de 7 ejemplares explícitamente cultivados y 3 sin indicar condición).
   - **No incluir sin verificación de imagen/determinación:** *Albizia procera* (solo un *Linden s.n.* con localidad «S.L.»), *Psidium cattleyanum* (2 colectas históricas de Caracas 1913–1921), *Solanum nigrum* (posible confusión con *S. americanum*), *Typha latifolia* y *Typha angustifolia* (posible confusión con *T. domingensis*).
4. **Obras abiertas no accesibles en esta ronda:** el PDF del *Manual de plantas invasoras de Sudamérica* (*Herrera et al. 2016*, `lib2.udec.cl`) dio *timeout* y su registro en CIREN solo devolvió la portada JPG; *Ojasti (2001)* y *Bello-Pulido et al. (2024)* no tuvieron PDF abierto descargable sin cuenta. Todas quedan en `pendientes.csv`.
