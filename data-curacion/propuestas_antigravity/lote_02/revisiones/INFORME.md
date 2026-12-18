# Informe de revisiones con material examinado (`lote_02/revisiones/`)

- **Archivo de entrega:** `data-curacion/propuestas_antigravity/lote_02/revisiones/filas_protologos.csv`
- **Formato:** 15 columnas exactas de `data-curacion/protologos_ubicacion.csv`, con `nombre_aceptado` y `powo_id` vacíos (los completa Claude Code contra WCVP) y el nombre impreso por la obra en `nota`. Toda mención impresa de `VARGAS` se unifica en `DF` (y se fusiona en una única fila `DF` cuando la misma especie también cita `DISTRITO CAPITAL` o `DISTRITO FEDERAL`), dejando aviso explícito en `nota`.
- **Total de filas:** **224 filas** (especie × estado) correspondientes a **29 especies** en 2 revisiones accesibles de las 4 autorizadas en el lote 02.

## 1. Obras incluidas y totales

| Obra | PDF (`literatura_cientifica_ve/`) | Especies declaradas | Especies transcritas | Filas (especie × estado) | Cita verificada (`scripts/citas.py`) |
| :--- | :--- | ---: | ---: | ---: | :--- |
| Ferrer-Pereira et al. (2010), *Merremia* | `FerrerPereira_2010_Genero_Merremia_Venezuela.pdf` (22 pp.) | 12 | 12 | 91 | OK (`[]`) |
| Rondón (2009), *Melochia* | `Rondon_2009_Revision_Melochia_Venezuela.pdf` (62 pp.) | 17 | 17 | 133 | OK (`[]`) |
| **Total** | **2 obras** | **29** | **29** | **224** | — |

### Obras de revisión del lote 02 no accesibles (no incluidas)

- **Cardiel (1999), *Acalypha*** (*Acta Bot. Venez.* 22(2): 255-324): **no accesible** como PDF abierto en la revista ni en repositorios abiertos autorizados (Saber UCV / SciELO / Redalyc no alojan el PDF del vol. 22; solo aparece en ResearchGate, excluido por regla).
- **Giraldo-Cañas & Peterson (2009), *Sporobolus*** (*Caldasia* 31(1): 41-76): **no accesible** en la fuente original (`revistas.unal.edu.co/index.php/cal/article/view/24584` devuelve una pantalla de comprobación anti-robots «Verificando su navegador - Portal de Revistas UNAL», que no se intenta eludir por regla).

## 2. Detalle por obra

### a) Ferrer-Pereira et al. (2010) — *Merremia* (91 filas, 12 especies)

- **Cita:** `Ferrer-Pereira, H., Y. Vivas-Arroyo, O. Hokche, S. Nozawa, S. Pérez-Cortéz, L. Rodríguez, J. Mostacero & J. Estrada-Sánchez. 2010. El género Merremia (Convolvulaceae) en Venezuela. Rodriguésia 61(4): 639-660. https://doi.org/10.1590/2175-7860201061406`
- **Relación de páginas:** `impresa = PDF + 638` (columna `pagina` en páginas impresas: pp. 647-659).
- **Altitudes:** `alt_min` y `alt_max` se dejan vacíos en las 91 filas porque la sección *Material seleccionado* no imprime cotas por ejemplar (solo hay rangos altitudinales generales en el texto de discusión).
- **Unificación `VARGAS` → `DF`:**
  - Fusionadas con `DISTRITO CAPITAL` en una sola fila `DF` (con aviso `incluye ejemplar impreso Vargas` en `nota`): *M. aegyptia* (pp. 647-648), *M. macrocalyx* (pp. 652-653), *M. tuberosa* (p. 657) y *M. umbellata* (p. 658).
  - Solo `VARGAS` (anotadas `DF` con `impreso Vargas` en `nota`): *M. dissecta* (p. 652) y *M. quinquefolia* (p. 655).
- **Evidencia de tipo:**
  - *M. nervosa* `LA` (p. 654): `tipo + material` (incluye holótipo de *M. nervosa*, `J. Saer 294 (VEN)`, y holótipo del sinónimo *M. asterotricha*, `J. Saer 248 (VEN)`).
  - *M. ternifoliola* `GU` (p. 656): `tipo + material` (incluye holótipo `H. Pittier 14728 (VEN)`).
  - *M. ternifoliola* `BO` (p. 656): `material examinado` (incluye parátipo `L. Williams 12862 (VEN)`, anotado en `nota`).
  - *M. cissoides* `BO` (p. 651): `material examinado` (incluye tipo del sinónimo *M. parviflora*, `Ll. Williams 12670 (VEN)`, anotado en `nota`).
  - *M. wurdackii* `BO` (p. 658): `material examinado` (`J.J. Wurdack & J.V. Monachino 39865 (NY, imagen digital vista)`).

### b) Rondón (2009) — *Melochia* (133 filas, 17 especies)

- **Cita:** `Rondón, J.B. 2009. Revisión taxonómica del género Melochia L. (Sterculiaceae) en Venezuela. Acta Bot. Venez. 32(1): 1-61.`
- **Relación de páginas:** `impresa = PDF − 1` (PDF p. 1 es la portada de Redalyc; columna `pagina` en páginas impresas: pp. 9-58).
- **Material extranjero excluido:** se excluyeron todos los ejemplares de Guyana, Perú, Surinam, Brasil, Nicaragua, México, Colombia y Curazao.
- **Unificación `VARGAS` → `DF`:** en *M. tomentosa* se unió `VARGAS: Macuto, H.E. Box 5, 6 (VEN)` (p. 58) con `DISTRITO FEDERAL` (p. 55) en una sola fila `DF` (`pagina = 55, 58`), con aviso en `nota`.
- **Evidencia de tipo:** en *M. trujilloi* `LA` (p. 32), el único ejemplar citado (`B. Trujillo 6809 (MY)`) corresponde al tipo citado en la p. 29 (`evidencia = tipo`).
- **Altitudes:** extraídas estrictamente de las cotas `m snm` impresas en los ejemplares de cada estado (extremos `alt_min` / `alt_max` redondeados al entero más cercano cuando aparecen decimales como `0,5-1,5 m snm` en *M. crenata* Falcón).

## 3. Dudas abiertas y erratas de origen detectadas

- **Ferrer-Pereira et al. (2010), p. 655 (*M. quinquefolia*, AN):** el ejemplar `H. Ferrer-Pereira et al. 770` aparece impreso sin sigla de herbario; se transcribe literal y se anota en `nota`.
- **Ferrer-Pereira et al. (2010), pp. 657 y 658 (*M. tuberosa* y *M. umbellata*, DF):** `DISTRITO CAPITAL: Puerto La Cruz, E. Holt 170, 207 / 159 (VEN)` corresponde al antiguo Puerto La Cruz del litoral central (Distrito Federal / Vargas), no a Anzoátegui; se mantiene en `DF` con aclaración en `nota`.
- **Ferrer-Pereira et al. (2010), p. 648 (*M. aegyptia*, ZU):** la localidad dice `Distrito Perijá, carretera Maracaibo - La Fría (TÁCHIRA), en km 16 al S de Machiques`; corresponde al estado `ZU` (no `TA`).
- **Rondón (2009), p. 26 (*M. nodiflora*, FA):** se imprime `distrito Cólera` (probable errata de la obra por distrito Colina); se conserva literal y se anota.
- **Rondón (2009), p. 29 (*M. pilosa*, TR):** bajo `TRUJILLO` la obra lista `distrito Boconó...` junto con `Guanare, 15/10/1953, L. Schnee 1406 (MY)` (localidad de Portuguesa); se mantiene la fila `TR` (respaldada por el ejemplar de Boconó) y se señala en `nota`.
- **Rondón (2009), p. 37 (*M. villosa*, BO):** se imprime `a unos 5 km al sur de Upata, 25-350 m snm` (`W. Díaz & E. Sanoja 5721 (GUYN)`), probable errata por `250-350 m snm`; se conserva `alt_min=25` tal como está impreso y se advierte en `nota`.
- **Rondón (2009), p. 42 (*M. caracasana*, CO):** el único ejemplar listado bajo `COJEDES` es `distrito Colina, Palmarito, T. Ruiz et al. 0852 (VEN)`, que geográficamente corresponde al estado Falcón (distrito Colina); se conserva `CO` tal como lo imprime la obra con advertencia expresa para revisión de Claude Code.
- **Rondón (2009), p. 42 (*M. caracasana*, LA):** imprime `100 m snm` en Parque Nacional Terepaima y Loma de León (posible errata de la obra por `1000 m snm`); se conserva `100` y se advierte en `nota`.
- **Rondón (2009), pp. 41 y 52 (*M. caracasana* y *M. pyramidata*, DF):** la obra incluye localidades de Miranda (`Colinas de Bello Monte`, `Chacao, plaza La Castellana`) bajo el encabezado `DISTRITO FEDERAL` (además de ejemplares genuinos de Caracas); se conservan en `DF` con nota.
- **Rondón (2009), p. 56 (*M. tomentosa*, FA):** entre 19 ejemplares de Falcón, la obra lista `Perijá, 07/02/1967, R. F. Smith V1183 (VEN)` bajo `FALCÓN`; se anota en `nota`.
- **Rondón (2009), p. 58 (*M. tomentosa*, ZU):** `G. Sthormes et al. 2840` aparece impreso sin sigla de herbario; se transcribe literal y se anota.
