# Tarea 10 (`listo_para_integrar`): Resumen, validación y dudas

**Validación automática (`validar.py`, solo lectura):** **0 errores**, **0 avisos** de `scripts/citas.py`, **614 frases verificadas** en sus PDF (Grande Allende 2021 contra `grande_allende_2021_fuente.txt`, transcrito del PDF subido por el autor; los demás contra los PDF en disco), 100 % de `powo_id`↔`especie` válidos en la WCVP local, sin `VA` y sin filas repetidas.

## 1. Totales por entregable y categoría

| Archivo | Filas | Especies / claves | Desglose por categoría o decisión |
|---|---:|---:|---|
| `grande_allende_2021.csv` | 302 | 302 | `invasora` 294, `naturalizada` 1 (*Salsola kali*, p. 246), `exotica` 3, `cultivada` 4. En `flora.json`: 274 sí / 28 no. (Excluye 3 algas y 1 hepática de Tabla 11.1 y 4 nativas del texto.) |
| `invasoras_venezuela.csv` | 297 | 274 | `invasora` 293, `naturalizada` 2, `riesgo` 2 (273 en `flora.json` + *Kalanchoe × houghtonii* `60441904-2`). Por obra: `grande_allende_2021` 269, `griis` 12, `invasoras_v2` 16 (solo *Pontederia crassipes* de `duno_de_stefano_2007`). |
| `candidatas_nuevas.csv` | 29 | 27 | `invasora` 27, `naturalizada` 2 (`grande_allende_2021` 26, `griis` 2 [*Albizia procera*, *Salsola kali*], `lujan_2011` 1 [*Asystasia intrusa*]). |
| `obras_invasoras.csv` | 16 | 16 obras | 100 % usadas (`grande_allende_2021`, `griis` y 14 obras leídas de `invasoras_v2`). |
| `conflictos_decisiones.csv` | 101 | 101 grupos | `estado_declarado` 57 (incluye *Brownea grandiceps* `10.0667,-66.1333,MO,DF`), `coordenada` 39, `estado:XX` 5 (`DA`, `ZU`, `AN`, `AR`, `DF`). Excluidos 19 pendientes (16 previos + El Venado, Río Yabo, Caño La Pica). |
| `protologos_nuevos.csv` | 13 | 13 especies | 4 tipos en Venezuela + 9 con `fuera_de_venezuela`; columnas idénticas a `protologos_ubicacion.csv`, sin «nivel 2» en `nota`. |

## 2. Contradicciones entre obras y dudas para el autor

- **Contradicciones conservadas (ambas filas incluidas):** *Poa annua* (`delascio_nozawa_2010` = `riesgo` vs. `grande_allende_2021` = `invasora` 4); *Scaevola taccada* (`grande_nozawa_2010` = `naturalizada` vs. `grande_allende_2021` = `invasora` 4); *Eragrostis paniciformis* (`nozawa_grande_2010` = `naturalizada` vs. `grande_allende_2021` = `invasora` 2.5); en `candidatas_nuevas.csv`: *Asystasia intrusa* (`lujan_2011` = `naturalizada` vs. `grande_allende_2021` = `invasora` 2.5) y *Salsola kali* (`grande_allende_2021` = `naturalizada` p. 246 vs. `griis` = `invasora`). Además, `griis` marca *Psidium guajava* como `invasora`, mientras Grande Allende (p. 217) excluye todas las Myrtaceae salvo *Syzygium jambos*.
- **Uniones WCVP en Grande Allende (2021):** 307 entradas vasculares (300 de Tabla 11.1 + 7 del texto) colapsan a 302 especies WCVP: *Polygonum capitatum* Korth. ex Meisn. → *Persicaria nepalensis* (`60433514-2`); *Eragrostis amabilis* → *E. viscosa* (`401703-1`); *Megathyrsus maximus* vars. *maximus* + *pubiglumis* → `60426565-2`; *Sorghum arundinaceum* + *S. bicolor* + *S. × drummondii* → *S. bicolor* (`422090-1`).
- **Dudas taxonómicas para el autor:** (1) *Luffa cylindrica* (L.) M. Roem. (p. 221) resuelve en WCVP a *Cucumis melo* (`292238-1`), aunque en uso común suele aplicarse a *Luffa aegyptiaca* (se siguió WCVP); (2) *Asystasia gangetica* subsp. *micrantha* (`lujan_2011` y Grande Allende p. 219) resuelve en WCVP a *Asystasia intrusa* (`45747-1`, fuera de `flora.json`), por lo que pasa a `candidatas_nuevas.csv`; (3) *Euphorbia cf. candelabrum* (p. 221) lleva «cf.» en la obra (`77216595-1`, en `candidatas_nuevas.csv`); (4) copiar `Grande_Allende_2021_Invasive_Alien_Biota_Venezuela.pdf` a `data-fuentes/biblioteca_referencia/literatura_cientifica_ve/` cuando se integre para que `validar.py` lea directamente el PDF.

## 3. Auditoría aleatoria de 20 filas (`seed=2026121910`) — 20/20 coinciden (0 fallos)

| # | Archivo:fila | Fuente reabierta | Ok | # | Archivo:fila | Fuente reabierta | Ok |
|---:|---|---|---|---:|---|---|---|
| 1 | `invasoras_venezuela:13` | GA p. 225 *Anthoxanthum odoratum* (3) | Sí | 11 | `candidatas_nuevas:16` | GA p. 223 *Anagallis filiformis*→*Lysimachia f.* (2) | Sí |
| 2 | `invasoras_venezuela:18` | GA p. 219 *Asystasia gangetica* ssp. *g.* (2.5) | Sí | 12 | `candidatas_nuevas:20` | GA p. 227 *Podagrostis aequivalvis* (3) | Sí |
| 3 | `invasoras_venezuela:33` | GA pp. 219, 234 *Calotropis gigantea* (4) | Sí | 13 | `candidatas_nuevas:23` | GA p. 223 *Rubus niveus* (3) | Sí |
| 4 | `invasoras_venezuela:37` | GA pp. 215, 224 *Capsicum annuum* (2) | Sí | 14 | `conflictos_decisiones:23` | GBIF `10.2833,-64.4,MO,AN`→`coordenada` (SU) | Sí |
| 5 | `invasoras_venezuela:72` | GA p. 224 *Cyperus iria* (3.5) | Sí | 15 | `conflictos_decisiones:27` | GBIF `10.4486,-66.7494,MO,ME`→`coordenada` (MI) | Sí |
| 6 | `invasoras_venezuela:108` | GA p. 228 *Vulpia myuros*→*Festuca myuros* (3) | Sí | 16 | `conflictos_decisiones:63` | GBIF `6.0002,-65.0009,,AM`→`estado_declarado` | Sí |
| 7 | `invasoras_venezuela:112` | GA pp. 218, 222 *Ficus microcarpa* (2) | Sí | 17 | `conflictos_decisiones:80` | GBIF `8.3,-71.4333,MO,SU`→`coordenada` (ME) | Sí |
| 8 | `invasoras_venezuela:119` | Barrios-M. 2026 PDF p. 22 *H. stipulacea* | Sí | 18 | `conflictos_decisiones:87` | GBIF `8.8333,-70.42,INPA,ME`→`estado_declarado` | Sí |
| 9 | `invasoras_venezuela:137` | GA p. 221 *Ipomoea batatas* cv. (2.5) | Sí | 19 | `protologos_nuevos:4` | *Palicourea vagans* `181253-2`, J. Bot. p. 281-282 | Sí |
| 10 | `invasoras_venezuela:286` | GA p. 228 *Urochlo*→*Urochloa plantaginea* (3) | Sí | 20 | `protologos_nuevos:6` | *Acalypha membranacea* `337599-1`, Cuba p. 204-205 | Sí |
