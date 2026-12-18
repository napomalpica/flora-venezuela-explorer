# Informe general — Tarea 4 (`lote_02`)

Fecha: 2026-12-18

## 1. Resumen de lo realizado

De las **12 obras de acceso abierto autorizadas** en `README.md` (se excluyó el n.º 32, Fürderer et al. 2019, y todas las candidatas restringidas), se descargaron y verificaron **6 PDF** desde fuentes originales abiertas autorizadas (Zenodo, Internet Archive, Redalyc y SciELO), guardados exclusivamente en `data-fuentes/biblioteca_referencia/literatura_cientifica_ve/` sin sobrescribir ni borrar ningún archivo previo. Las otras **6 obras** resultaron **no accesibles** como PDF abierto desde la revista o repositorios institucionales autorizados (se respetó estrictamente la regla de no usar ResearchGate ni intentar sortear comprobaciones anti-robots).

Las **6 obras descargadas** fueron transcritas íntegramente en `data-curacion/propuestas_antigravity/lote_02/`:
- **4 inventarios por lugar** (cada uno con `<id>.csv` + `<id>_ficha.md`, columnas `pagina_pdf,taxon_impreso,estados,lugar,alt_min,alt_max,familia,nota`):
  - `isla_la_tortuga_veliz_2021/` (**67 filas**, 67 spp. en 35 familias)
  - `hato_el_frio_rial_2006/` (**69 filas**, 69 spp. en 29 familias)
  - `caparo_patios_rolas_lozada_2006/` (**73 filas**, 73 taxones en 32 familias)
  - `margarita_coche_johnston_1909/` (**873 filas**: 836 Margarita + 37 Coche; 632 binomios únicos en 103 + 21 familias)
- **2 revisiones con material examinado** (todas juntas en `revisiones/filas_protologos.csv` + `revisiones/INFORME.md`, con las 15 columnas exactas de `protologos_ubicacion.csv`, `nombre_aceptado` y `powo_id` vacíos, y `VARGAS` → `DF`):
  - Ferrer-Pereira et al. (2010), *Merremia* (**91 filas**, 12 spp.)
  - Rondón (2009), *Melochia* (**133 filas**, 17 spp.)
  - Total `revisiones/filas_protologos.csv`: **224 filas** (29 spp.).

> [!IMPORTANT]
> **Corrección de autoría en la obra n.º 1 (`Saber` 33: 261-279, 2021):** en `bibliografia_nueva/candidatas.csv` figuraba atribuida a «Cumaná & Cabeza (2021)» por metadatos web erróneos. Al inspeccionar el PDF original (Zenodo `10.5281/zenodo.6900820`, p. 261 / PDF p. 1), los autores reales impresos son **José Véliz, Víctor Franco-Salazar y Rosanna Valerio Caraballo** (2021). Por ello el PDF se guardó como `Veliz_2021_Formaciones_vegetales_isla_La_Tortuga.pdf` y la carpeta de transcripción como `isla_la_tortuga_veliz_2021/`.

---

## 2. Tabla de descargas (las 12 obras autorizadas)

| # | Obra (n.º en `candidatas.csv`) | Estado | Archivo en `literatura_cientifica_ve/` | URL de origen | Tamaño (bytes) | Páginas | Motivo / Observaciones |
| :-: | :--- | :--- | :--- | :--- | ---: | ---: | :--- |
| 1 | Véliz, Franco-Salazar & Valerio Caraballo (2021), Isla La Tortuga (*Saber* 33: 261-279) — listado como Cumaná & Cabeza (n.º 1) | **Descargado** | `Veliz_2021_Formaciones_vegetales_isla_La_Tortuga.pdf` | `https://zenodo.org/api/records/6900820/files/P26%20AGR%20CARACTERIZACION%20DE%20LAS%20FORMACIONES%20Veliz%20et%20al.pdf/content` | 1 502 547 | 19 | PDF verificado (Zenodo). Autoría corregida según p. 1 del PDF. |
| 2 | Castillo, Gómez & Moreno (1992), Litoral Central de Vargas (*Acta Biol. Venez.* 13(3-4): 94-115) (n.º 3) | **No accesible** | — | `https://saber.ucv.ve/ojs/index.php/revista_abv/index` | 0 | 0 | El portal OJS de Saber UCV devuelve solo el índice HTML y no aloja el PDF del vol. 13(3-4). |
| 3 | Johnston (1909), *Flora of the islands of Margarita and Coche* (n.º 5) | **Descargado** | `Johnston_1909_Flora_Margarita_Coche.pdf` | `https://dn720105.ca.archive.org/0/items/floraofislandsof00john/floraofislandsof00john.pdf` | 9 685 250 | 196 | PDF verificado (Internet Archive, escaneo con capa OCR en 161/196 pp.). |
| 4 | Steyermark (1975), Sierra de San Luis (*Acta Bot. Venez.* 10(1-4): 131-218) (n.º 7) | **No accesible** | — | `https://saber.ucv.ve/ojs/index.php/acta_botanica/index` | 0 | 0 | HTTP 404 en Saber UCV; volumen histórico impreso sin PDF abierto en fuentes autorizadas. |
| 5 | Vegas-Vilarrúbia et al. (2007), humedales del bajo delta del Orinoco (*Amazoniana* 19(3-4): 35-61) (n.º 15) | **No accesible** | — | — | 0 | 0 | Sin PDF abierto en la revista ni en repositorios institucionales (solo localizado en ResearchGate, excluido por regla). |
| 6 | Lozada et al. (2006), patios de rolas abandonados, Barinas (*Interciencia* 31(11): 828-835) (n.º 19) | **Descargado** | `Lozada_2006_Comunidades_secundarias_Caparo_Barinas.pdf` | `https://www.redalyc.org/pdf/339/33912212.pdf` | 378 204 | 9 | PDF verificado (Redalyc; p. 1 es portada Redalyc, `impresa = PDF + 826`). |
| 7 | Rial (2006), plantas acuáticas de un humedal de los Llanos (*Revista Biol. Trop.* 54(2): 403-413) (n.º 22) | **Descargado** | `Rial_2006_Plantas_acuaticas_humedal_Llanos_Apure.pdf` | `https://www.scielo.sa.cr/pdf/rbt/v54n2/3832.pdf` | 669 101 | 11 | PDF verificado (SciELO Costa Rica; `impresa = PDF + 402`). |
| 8 | Monsalve et al. (2007), PN Chorro El Indio, Táchira (*Rev. Ci. UNET* 19(2): 69-79) (n.º 29) | **No accesible** | — | `https://www.unet.edu.ve/` | 0 | 0 | Vol. 19(2) sin enlace PDF abierto verificable en el portal institucional de la UNET. |
| 9 | Ferrer-Pereira et al. (2010), *Merremia* (*Rodriguésia* 61(4): 639-660) (n.º 23) | **Descargado** | `FerrerPereira_2010_Genero_Merremia_Venezuela.pdf` | `http://www.scielo.br/j/rod/a/YNNzthNvsrDSHCRCKfS4Cpq/?format=pdf&lang=es&ilang=pt_BR` | 2 465 958 | 22 | PDF verificado (SciELO Brasil; `impresa = PDF + 638`). |
| 10 | Rondón (2009), *Melochia* (*Acta Bot. Venez.* 32(1): 1-61) (n.º 24) | **Descargado** | `Rondon_2009_Revision_Melochia_Venezuela.pdf` | `https://www.redalyc.org/pdf/862/86211776001.pdf` | 504 912 | 62 | PDF verificado (Redalyc; p. 1 es portada Redalyc, `impresa = PDF − 1`). |
| 11 | Cardiel (1999), *Acalypha* (*Acta Bot. Venez.* 22(2): 255-324) (n.º 26) | **No accesible** | — | `https://saber.ucv.ve/` | 0 | 0 | Vol. 22(2) sin PDF abierto en Saber UCV, SciELO ni Redalyc (solo localizado en ResearchGate, excluido por regla). |
| 12 | Giraldo-Cañas & Peterson (2009), *Sporobolus* (*Caldasia* 31(1): 41-76) (n.º 28) | **No accesible** | — | `https://revistas.unal.edu.co/index.php/cal/article/view/24584` | 0 | 0 | Portal de Revistas UNAL interpone comprobación anti-robots («Verificando su navegador») y SciELO Colombia dio tiempo de espera agotado (`WinError 10060`); no se intenta sortear por regla. |

---

## 3. Totales transcritos frente a lo declarado por cada obra

### Inventarios por lugar

| Carpeta / CSV | Obra | Declarado por la obra | Transcrito en CSV | Diferencia explicada | Cita (`scripts/citas.py`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `isla_la_tortuga_veliz_2021/` | Véliz et al. (2021) | 67 especies en 35 familias (pp. 261, 265-266); 16 nuevos registros (`*`); biotipos: 31 H, 19 Ab, 14 A, 3 T | **67 filas** (67 spp. con epíteto en 35 familias) | **0** (coincidencia exacta 100 % en especies, familias, nuevos registros y biotipos) | OK (`[]`) |
| `hato_el_frio_rial_2006/` | Rial (2006) | 69 especies en 29 familias (Resumen p. 403, Resultados p. 405, Anexo 1 p. 413) | **69 filas** (68 con epíteto + `Utricularia sp.` en 29 familias) | **0** (coincidencia exacta 100 % con Anexo 1) | OK (`[]`) |
| `caparo_patios_rolas_lozada_2006/` | Lozada et al. (2006) | 73 especies (Resumen p. 828, Resultados p. 831, Tabla II p. 831) | **73 filas** (62 con epíteto + 11 `sp.` en 32 familias) | **0** (coincidencia exacta 100 % con Tabla II; 6 taxones adicionales del sotobosque citados solo en texto/figuras de p. 833 se documentan en la ficha sin añadirse a la tabla) | OK (`[]`) |
| `margarita_coche_johnston_1909/` | Johnston (1909) | Margarita: 644 spp. en 398 géneros y 98 familias (pp. 286-287) o 634 plantas de Margarita y Coche (p. 284). Coche: 37 spp., 33 géneros, 21 familias (p. 291) | **873 filas** (especie × lugar): 836 del catálogo de Margarita (629 asientos en 103 familias) + 37 exactas del catálogo de Coche (37 asientos en 21 familias) = **632 binomios únicos** | En Coche la coincidencia es exacta (37/37). En Margarita los 629 asientos + 9 exclusivos de Coche se corresponden con los 634 de la p. 284; las 103 familias equivalen a 5 de Pteridophyta + 98 de Spermatophyta (las 98 de la p. 287). Se omitió únicamente la nota vernácula *Palma Carana* (p. 193 / PDF p. 37) por carecer de nombre científico aceptado. La diferencia respecto a 644 (p. 286) es inconsistencia aritmética interna de la propia obra. | OK (`[]`) |

### Revisiones con material examinado (`revisiones/filas_protologos.csv`)

| Obra | Especies declaradas | Especies transcritas | Filas (especie × estado) | Cita (`scripts/citas.py`) |
| :--- | ---: | ---: | ---: | :--- |
| Ferrer-Pereira et al. (2010), *Merremia* | 12 | 12 | 91 | OK (`[]`) |
| Rondón (2009), *Melochia* | 17 | 17 | 133 | OK (`[]`) |
| **Total revisiones** | **29** | **29** | **224** | — |

---

## 4. Dudas abiertas (una por línea, con página)

- **Véliz et al. (2021), p. 261 (PDF p. 1):** la obra corresponde a Véliz, Franco-Salazar & Valerio Caraballo (2021), no a Cumaná & Cabeza como figuraba en `bibliografia_nueva/candidatas.csv`.
- **Véliz et al. (2021), p. 262 (PDF p. 2):** las coordenadas impresas dicen `10º53’-10º60’ N y 65º12’-65º26’ O` (`10º60’` es errata tipográfica de la obra por `11º00’`).
- **Véliz et al. (2021), p. 268 (PDF p. 8):** la discusión menciona 5 especies introducidas presentes en la isla (*Aloe vera*, *Cocos nucifera*, *Casuarina equisetifolia*, *Tamarindus indica* y *Terminalia catappa*), pero la Tabla 1 no las marca como cultivadas; se anotan en `nota` sin usar el literal «cultivada según la obra» salvo que Claude Code decida marcarlas.
- **Rial (2006), p. 413 (PDF p. 11):** el Anexo 1 imprime grafías particulares (`Echinodorus tenellus`, `Eleocharis acutangula`, `Hydrocleis nymphoides`, `Limnobium spongia`, `Nymphaea rudgeana`, `Sacciolepis striata`, `Utricularia sp.`, entre otras); se conservan literales tal como las imprime la obra y se anotan los casos dudosos en `nota`.
- **Lozada et al. (2006), p. 831 (PDF p. 5):** la Tabla II incluye 11 entradas solo a género (`sp.`) y grafías impresas como `Inga punctata`, `Miconia sp.`, `Protium sp.`, `Zanthoxylum sp.`, `Pouteria sp.`, etc.; además, 6 taxones del sotobosque aparecen solo en texto/figuras (p. 833) y no en la Tabla II (documentados en la ficha).
- **Johnston (1909), pp. 183-184 (PDF pp. 27-28):** *Dryopteris tetragona* y *Nephrolepis exaltata* aparecen impresas entre corchetes `[...]` (citas de Urban basadas en material de Margarita); se incluyen con advertencia en `nota`.
- **Johnston (1909), p. 193 (PDF p. 37):** *Palma Carana* (cita vernácula de Ernst en alemán, sin binomio aceptado, más un ejemplar indeterminado `Johnston, no. 347`) se omitió del CSV y se documenta en la ficha.
- **Johnston (1909), p. 220 (PDF p. 64):** `"M. fastigiata W." acc. to Ernst` es señalada por el propio Johnston como combinación oscura / probable error clerical; se transcribe con nota expresa.
- **Johnston (1909), p. 224 (PDF p. 68):** *Stigmatophyllum* sp. (Santa Ana, Ernst) está impresa bajo `ERYTHROXYLACEAE.` (verificado en imagen del escaneo); se mantiene la familia impresa.
- **Johnston (1909), p. 231 (PDF p. 75):** bajo *Genera Euphorbiacearum adhuc indeterminata* figuran dos entradas (`Euphorbiacea Actinostemoni affinis` y `Euphorbiacea Argithamniae affinis`), transcritas como `Euphorbiacea aff. Actinostemon` y `Euphorbiacea aff. Argithamnia` con el texto impreso en `nota`.
- **Johnston (1909), pp. 283-284 (PDF pp. 127-128):** la obra enumera 40 plantas cultivadas en la discusión comparativa advirtiendo que no todas son cultivadas en Margarita; en el CSV solo se marcaron con «cultivada según la obra» las **25 especies** que el catálogo señala explícitamente como cultivadas o en jardín.
- **Ferrer-Pereira et al. (2010), p. 655:** `H. Ferrer-Pereira et al. 770` (*Merremia quinquefolia*, AN) está impreso sin sigla de herbario.
- **Ferrer-Pereira et al. (2010), pp. 657-658:** `DISTRITO CAPITAL: Puerto La Cruz, E. Holt 170, 207 / 159 (VEN)` (*M. tuberosa*, *M. umbellata*) corresponde al litoral del antiguo Distrito Federal, no a Anzoátegui (anotado en `nota`).
- **Rondón (2009), p. 26:** *Melochia nodiflora* (FA) imprime `distrito Cólera` (probable errata por Colina).
- **Rondón (2009), p. 29:** *Melochia pilosa* (TR) incluye `Guanare, L. Schnee 1406 (MY)` bajo Trujillo (junto a material genuino de Boconó).
- **Rondón (2009), p. 37:** *Melochia villosa* (BO) imprime `25-350 m snm` en `W. Díaz & E. Sanoja 5721 (GUYN)` (probable errata por `250-350 m snm`).
- **Rondón (2009), p. 42:** *Melochia caracasana* (CO) tiene como único ejemplar `distrito Colina, Palmarito, T. Ruiz et al. 0852 (VEN)`, localidad que geográficamente pertenece a Falcón; se conserva `CO` con advertencia para decisión de Claude Code.
- **Rondón (2009), p. 42:** *Melochia caracasana* (LA) imprime `100 m snm` en PN Terepaima y Loma de León (probable errata por `1000 m snm`).
- **Rondón (2009), pp. 41 y 52:** *Melochia caracasana* y *M. pyramidata* listan localidades de Miranda (`Colinas de Bello Monte`, `Chacao, plaza La Castellana`) bajo `DISTRITO FEDERAL`.
- **Rondón (2009), p. 56:** *Melochia tomentosa* (FA) incluye `Perijá, R. F. Smith V1183 (VEN)` bajo Falcón.
- **Rondón (2009), p. 58:** *Melochia tomentosa* (ZU) imprime `G. Sthormes et al. 2840` sin sigla de herbario.

---

## 5. Lo que no se pudo leer ni descargar

- **6 obras no accesibles en acceso abierto original:** Castillo et al. (1992), Steyermark (1975), Vegas-Vilarrúbia et al. (2007), Monsalve et al. (2007), Cardiel (1999) y Giraldo-Cañas & Peterson (2009). Los motivos exactos constan en la tabla de la sección 2.
- En las 6 obras descargadas no quedó ninguna página ni tabla ilegible (en `Johnston_1909`, las corrupciones de la capa OCR de 1909 fueron auditadas sistemáticamente y verificadas contra el escaneo).
