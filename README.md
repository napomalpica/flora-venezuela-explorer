# Flora Vascular de Venezuela · Botanical and geospatial explorer

A static web application and data pipeline for answering three questions about the vascular plants of Venezuela: **which species occur in the country, where they have been recorded, and on what evidence**. It brings together the national catalogue, international checklists, herbarium specimens, conservation lists and regional floristic literature, and keeps every source separate and traceable.

**Status:** under active development · **Website:** https://flora-venezuela-explorer.pages.dev (public since 12 December 2026)

*Resumen en español: [más abajo](#resumen-en-español).*

![Explorer map: species richness by state and a summary of presence evidence by source](.github/capturas/mapa.webp)

---

## Overview

Information on the Venezuelan flora is scattered across a printed national catalogue, global databases, digitised herbarium collections and dozens of regional papers. Each source says something different, with a different degree of certainty.

This project:

1. **Compiles** those sources into a single list of accepted vascular plant species (19,399 species and 4,629 synonyms in the current build; `docs/explorador/data/respaldo.json → meta.especies_contadas`, `docs/data/flora.json → meta.total_synonyms`). Another 127 species whose presence in Venezuela is questioned by the literature keep their page but are left out of every total.
2. **Reconciles scientific names** against the World Checklist of Vascular Plants (WCVP / POWO, Royal Botanic Gardens, Kew), so that a species recorded under different names in different sources is treated as one taxon.
3. **Intersects records spatially** with states, protected areas, river basins, vegetation formations, landscape units and elevation.
4. **Publishes the result** as a map-based website for botanists, students and the general public, where the origin of every figure is shown.

## Context and scope

- **Taxonomic scope:** vascular plants (ferns and lycophytes, gymnosperms, angiosperms) recorded for Venezuela. Accepted names follow WCVP/POWO; *sp.*, *cf.* and *aff.* determinations are excluded from the species list.
- **Geographic scope:** the Venezuelan territory as defined in WCVP (TDWG areas VEN + VNA, the Venezuelan Antilles; single definition in [`scripts/territorio.py`](scripts/territorio.py)).
- **What it is:** an evidence-tracking compilation. It records *who says* a species occurs where, and lets users filter by source.
- **What it is not:** a new taxonomic treatment, a field survey, or a species distribution model. "Potential" distributions shown on the site are state-and-elevation projections from published sources, and are never counted as presence.
- **Where sources disagree,** documented rules decide (for example, POWO/WCVP prevails on accepted names and endemism; the printed catalogue prevails over the author's transcription of it). Each decision is recorded with its source and page in `data-curacion/`.

## Data sources and methodology

### Main sources

| Source | Role in the project |
|---|---|
| Hokche, Berry & Huber (eds.) 2008, *Nuevo catálogo de la flora vascular de Venezuela* | National checklist: distribution by state, elevation, endemism. Transcribed manually by the author (2015–2020) and checked row by row against the printed PDF. |
| WCVP / POWO (Govaerts et al. 2021; Govaerts 2026) | Taxonomic backbone, native/introduced status, world distribution, authorship. |
| GBIF occurrence download ([10.15468/dl.ap459n](https://doi.org/10.15468/dl.ap459n)) | Herbarium specimens of Venezuela (312,247 rows; 215,500 georeferenced records of accepted species pass the quality rules and become GPS points). |
| PteridoPortal (Rothfels et al. 2025) | Fern and lycophyte specimens (46,925 rows; 18,790 georeferenced records of accepted species after the quality rule). |
| Huérfano, Fedón & Mostacero (eds.) 2020, *Libro rojo de la flora venezolana*, 2nd ed. | National threat categories and endemism marks (primary conservation source; 6,120 entries verified against the book). |
| Llamozas et al. 2003, *Libro rojo de la flora venezolana* | Previous threat categories (2003 → 2020 history). |
| IUCN Red List (version 2026-1) | Global threat categories. |
| Provita & BGCI 2022 | Red list of endemic trees of Venezuela (CC BY 4.0). |
| Rodríguez, Rojas-Suárez & Giraldo Hernández (eds.) 2010, *Libro rojo de los ecosistemas terrestres de Venezuela* | Vegetation formations: description, elevation range, national risk category, species named per formation. |
| Regional floristic literature | 158 regional works (inventories, checklists, local floras) with their study areas; 190 protologues and taxonomic revisions citing 649 species (592 with a state). |
| USGS EROS | SRTM digital elevation model, February 2000, 1 arc-second (30 m). |
| Provita Geoportal | State boundaries, protected areas, river basins. |

Full references, in the citation style of *Acta Botanica Venezuelica* and *Ernstia*, are listed in the [References](#references) section, in [`scripts/citas.py`](scripts/citas.py), in `data-curacion/citas_obras.csv` and `data-curacion/citas_protologos.csv`, and on the website's *Fuentes y método* page.

### Core principle: evidence is never merged

"This plant occurs here" can mean very different things. Each kind of evidence is stored, counted and displayed **separately**, with its own label and colour:

| Evidence | Meaning |
|---|---|
| National catalogue | The state appears in the distribution published by Hokche et al. (2008). |
| GPS · GBIF / GPS · PteridoPortal | Georeferenced records fall inside the area (point-in-polygon). Filler coordinates (country or state centroids assigned to specimens without a precise locality) are excluded ([`scripts/coordenadas_relleno.py`](scripts/coordenadas_relleno.py)), and so are cultivated specimens, uncertainty > 20 km, label elevation > 800 m off the DEM, coordinates ≥ 10 km away from the state the record itself declares unless independent clues (Catálogo, the species' other specimens, label elevation, twin localities, typing errors) show the coordinate is right, and points whose elevation lies > 1,000 m beyond every other point of the species ([`scripts/calidad_gbif.py`](scripts/calidad_gbif.py), [`data-curacion/conflictos_estado_gbif.csv`](data-curacion/conflictos_estado_gbif.csv), [`data-curacion/altitud_fuera_de_nicho_gbif.csv`](data-curacion/altitud_fuera_de_nicho_gbif.csv)). Each correction is noted on the species page. |
| Herbarium GBIF / Herbarium Pterido | State of the specimen, from its coordinate (GBIF, after an uncertainty filter) or from its label (PteridoPortal; if the coordinate contradicts the label, the same quality rule as GBIF decides). |
| Regional literature | The species is listed in a floristic work whose study area overlaps the zone. |
| Protologues and revisions | State of the type locality or of the material examined, read in the original publication, with page. |
| Ecosystem Red Book | The species is named in the description of the vegetation formation. |
| Unbroken-down ("Sin desglose") | The record exists in the consolidated distribution but no disaggregated source explains it. **Shown so it can be audited, not hidden.** |
| Potential (Catalogue / regional literature) | **Not evidence of presence.** A projection by state and elevation, kept separate by source. |

Doubtful records (marked "?") and unbroken-down records do not count as presence in any default total. All evidence categories are declared in one place, [`docs/explorador/js/config.js`](docs/explorador/js/config.js); labels, filters, legends and CSV exports are derived from it.

### Presence support levels

Every species carries a support level for its presence in Venezuela ([`scripts/auditar_respaldo_especies.py`](scripts/auditar_respaldo_especies.py) → `docs/explorador/data/respaldo.json`). Current build:

| Level | Meaning | Species |
|---|---|---|
| 1 | Recognised for Venezuela by POWO/WCVP | 16,970 |
| 2 | Documented in Venezuela by a Venezuelan publication and/or by herbarium material (≥ 2 specimens, ≥ 1 valid coordinate, native in a neighbouring country), but not by POWO | 1,390 |
| 3 | Herbarium record not corroborated by any other source | 1,039 |
| 4 | Questioned by the literature: a revision or the national catalogue says the name is misapplied in Venezuela or excludes the species, and no later work documents it | 127 |

Levels 1 to 3 are included in totals; level 4 species keep their page but are left out of every total. Levels 3 and 4 carry a warning on the species page. A control level 5 (outside its known range: not native to the Neotropics according to WCVP) currently has no species and is not shown.

The support level is independent of the **biogeographic status** (endemic, native, introduced, cultivated), which says where the plant comes from. Invasive and naturalised plants are subcategories of *introduced*.

### Curation rules (summary)

- Only names accepted in WCVP are used as species; misapplied names are never used for automatic matching; names left "unplaced" by POWO are not forced onto another name.
- A name absent from WCVP is matched to a similar one only within the same family and at most two letters apart, always with a note on the species page.
- No value is filled in by assumption: if a datum is missing, it stays empty and the corresponding block is hidden.
- Manual corrections live in `data-curacion/` with their source and page; third-party raw data are never edited.
- The full rules are documented at the top of [`scripts/build_web_data.py`](scripts/build_web_data.py); author decisions on method are recorded in [`CLAUDE.md`](CLAUDE.md) (in Spanish).

### Verification

- `node scripts/verificar_analisis_areas.mjs` recomputes the area-analysis counts directly from the data (checks R1–R13) and checks that every derived file carries the same species-id stamp (`flora_hash`).
- `python scripts/verificar_curacion.py` checks the structure of the curation tables, elevation ranges of works, protologue records and citation style.
- Both run on every push via GitHub Actions ([`.github/workflows/verificar.yml`](.github/workflows/verificar.yml)). The full pipeline is not run in CI because raw third-party data are not in the repository.

## Key features and outputs

### Website

| Section | What it does |
|---|---|
| **Map** | Layers for species richness by state, GPS occurrences (172,635 points, 14,686 species), vegetation formations, landscape units, relief, protected areas, river basins and study areas of regional works. **Area analysis** for a state, formation, landscape unit, protected area, basin, elevation band, or a user-drawn or uploaded zone (KML, KMZ, GeoJSON, GPX, Shapefile), with optional elevation and formation filters. The report lists species with their evidence and generates a data-only description of landscape, vegetation and flora. |
| **Species** | Search and filter by name, synonym, genus, family, evidence source and support level; CSV export. |
| **Taxon page** | Nomenclature (WCVP author and catalogue author shown separately), conservation status (national and IUCN), distribution by state broken down by source, world distribution from WCVP, published morphological description when available from GBIF (with work and licence), and the works that cite the species. Permanent link `#/taxon/powo:<id>` and a ready-made citation. |
| **Families** | Browse the flora by family. |
| **Sources and method** | Full citations and a plain-language explanation of every evidence type. |

<table>
<tr>
<td width="50%"><img src=".github/capturas/analisis_merida.webp" alt="Report for Mérida state: GPS records on the map and a description of landscape, vegetation and flora with sources"></td>
<td width="50%"><img src=".github/capturas/ficha_espeletia.webp" alt="Taxon page for Espeletia trujillensis: accepted name in WCVP, endemism with sources, national Red Book and IUCN categories, distribution map"></td>
</tr>
<tr>
<td><b>Area analysis</b> (Mérida state): GPS records and a description of landscape, vegetation and flora written only from data, each statement with its source.</td>
<td><b>Taxon page</b> (<i>Espeletia trujillensis</i>): accepted name, endemism and conservation status, each backed by a cited work.</td>
</tr>
</table>

### Data products

- `docs/data/flora.json`: species list with synonyms, status, distribution and sources.
- `docs/explorador/data/`: evidence by state (`evidencia.json`), precomputed analysis cells (`celdas.json`), protologues, support levels, conservation, regional works and GIS layers.
- `data-curacion/`: corrections, name equivalences, audits and transcriptions, each with source and page (CC BY 4.0).

## Architecture and tech stack

```mermaid
flowchart LR
    A["Raw sources<br/>Catalogue 2008 · WCVP/POWO · GBIF<br/>PteridoPortal · IUCN · Red Books<br/>GIS layers · literature"] --> B["Python pipeline<br/>scripts/"]
    C["Manual curation<br/>data-curacion/"] --> B
    B --> D["Web-ready data<br/>JSON and GeoJSON in docs/"]
    D --> E["Static website<br/>HTML · CSS · JavaScript<br/>MapLibre GL · Turf"]
```

- **Data pipeline:** Python 3.13 · pandas · NumPy · SciPy · Shapely 2 · GeoPandas · PyMuPDF · openpyxl · rasterio · pyproj · Pillow (pinned in [`requirements.txt`](requirements.txt)). Orchestrated by [`actualizar_portal.py`](actualizar_portal.py).
- **GIS preparation:** QGIS for the elevation model and vector layers.
- **Website:** native ES modules, no build step, no framework, no backend or database. Bundled libraries in `docs/explorador/vendor/`: MapLibre GL JS, Turf.js, JSZip, shpjs.
- **Hosting:** Cloudflare Pages (static site, public).
- **Checks:** Node.js ≥ 22 for the analysis verification script; GitHub Actions.

## Setup and usage

### View the website locally

Requires Python 3 only (the processed data are in the repository).

```bash
python actualizar_portal.py servidor
# or: cd docs && python -m http.server 8000
# then open http://localhost:8000/explorador/
```

### Regenerate the data

Raw third-party files (WCVP, GBIF, PteridoPortal, IUCN downloads, GIS layers and PDFs) are **not** in the repository, because of their size and their own terms of use. Where to obtain and place them is described in [guide 2](guias/02_actualizar_los_datos.md).

```bash
pip install -r requirements.txt
python actualizar_portal.py base         # GBIF, PteridoPortal, catalogue, GPS records and species pages
python actualizar_portal.py gis          # vegetation formation layer
python actualizar_portal.py regionales   # regional literature
python scripts/build_explorador_data.py  # explorer data only
```

### Verify

```bash
node scripts/verificar_analisis_areas.mjs   # Node >= 22
python scripts/verificar_curacion.py
```

### Step-by-step guides (in Spanish)

| Guide | Purpose |
|---|---|
| [1 · View the website on your computer](guias/01_ver_la_web_en_tu_ordenador.md) | Run the explorer offline or test a change. |
| [2 · Update the data](guias/02_actualizar_los_datos.md) | Regenerate after a new download, a new work or a correction; check the counts. |
| [3 · Correct a record](guias/03_corregir_un_dato.md) | Fix a state, elevation, name or family, with its source. |
| [4 · Publish and share](guias/04_publicar_y_compartir.md) | Deploy and share the website. |
| [5 · Git and GitHub](guias/05_guardar_cambios_con_git.md) | Branches, commits, pull requests. |
| [6 · Automatic checks](guias/06_verificacion_automatica.md) | What CI checks and what to do if it fails. |

### Repository layout

```
├── actualizar_portal.py     Orchestrator: runs the scripts in the right order
├── scripts/                 Python data pipeline (map in scripts/README.md)
├── data-curacion/           Author's corrections, decisions and audits (map in data-curacion/README.md)
├── data-fuentes/regionales/ Species lists transcribed from regional literature
├── docs/                    Published website
│   ├── data/                Generated data (flora.json, ecosystems, regional works)
│   └── explorador/          Explorer (map, area analysis, taxon pages)
├── guias/                   Step-by-step guides
├── CLAUDE.md                Method decisions and instructions for the coding assistant
└── requirements.txt         Python dependencies
```

### Note on the base spreadsheet

`data-fuentes/Base de datos, Plantas vasculares VE.xlsx` (not in the repository) is the author's manual transcription of the *Nuevo Catálogo* (Hokche et al. 2008). Discrepancies found against the printed catalogue are corrected in `data-curacion/correcciones_catalogo.csv`, with the page of each correction; the full row-by-row comparison is in `data-curacion/revision_excel_vs_catalogo.csv`.

## Limitations

- Figures in this README describe the build of December 2026 and change whenever the data are regenerated; `meta` blocks in the JSON files hold the current values.
- Herbarium and GPS records reflect where specimens were collected, not a systematic survey: absence of records in an area is not evidence of absence.
- Regional works differ in scope and quality; works without a per-species breakdown only count for species confirmed in the same state by another source.
- Level-3 species (uncorroborated herbarium records) need expert review before being used as confirmed presences.

## References

- Hokche, O., P. E. Berry & O. Huber (eds.). 2008. Nuevo catálogo de la flora vascular de Venezuela. Fundación Instituto Botánico de Venezuela Dr. Tobías Lasser, Caracas. 859 pp.
- Huérfano, A., I. Fedón & J. Mostacero (eds.). 2020. Libro rojo de la flora venezolana. Segunda edición. Instituto Experimental Jardín Botánico, Universidad Central de Venezuela, Caracas. Publicación electrónica. ISBN 978-980-18-1409-2.
- Llamozas, S., R. Duno de Stefano, W. Meier, R. Riina, F. Stauffer, G. Aymard, O. Huber & R. Ortiz. 2003. Libro rojo de la flora venezolana. Provita, Fundación Polar y Fundación Instituto Botánico de Venezuela Dr. Tobías Lasser, Caracas. ISBN 980-6355-03-2.
- Govaerts, R., E. Nic Lughadha, N. Black, R. Turner & A. Paton. 2021. The World Checklist of Vascular Plants, a continuously updated resource for exploring global plant diversity. Sci. Data 8: 215. https://doi.org/10.1038/s41597-021-00997-6
- Govaerts, R. (ed.). 2026. WCVP: World Checklist of Vascular Plants. Royal Botanic Gardens, Kew. https://doi.org/10.34885/egs6-cp24
- POWO. 2026. Plants of the World Online. Facilitated by the Royal Botanic Gardens, Kew. https://powo.science.kew.org/
- IUCN. 2026. The IUCN Red List of Threatened Species. Version 2026-1. https://www.iucnredlist.org
- GBIF.org. 2026. GBIF Occurrence Download, 22 November 2026 (herbarium specimens of Venezuela). https://doi.org/10.15468/dl.ap459n
- PteridoPortal. 2026. Pteridological Collections Consortium: occurrence dataset for Venezuela. Symbiota. https://pteridoportal.org/portal (accessed 23 November 2026).
- Rothfels, C. J., J. Lee, M. A. Sundue et al. 2025. The PteridoPortal: a publicly accessible collection of over three million records of extant and extinct pteridophytes. Appl. Plant Sci. 13(2): e70003. https://doi.org/10.1002/aps3.70003
- Provita & Botanic Gardens Conservation International (BGCI). 2022. Lista roja de los árboles endémicos de Venezuela (version 1.17). Checklist dataset. Provita. https://doi.org/10.15468/vfkuxf
- Rodríguez, J. P., F. Rojas-Suárez & D. Giraldo Hernández (eds.). 2010. Libro rojo de los ecosistemas terrestres de Venezuela. Provita, Shell Venezuela y Lenovo (Venezuela), Caracas. 324 pp. ISBN 978-980-6774-05-6.
- Huber, O. & M. A. Oliveira-Miranda. 2010. Ambientes terrestres. Pp. 29-89. En: J. P. Rodríguez, F. Rojas-Suárez & D. Giraldo Hernández (eds.), Libro rojo de los ecosistemas terrestres de Venezuela. Provita, Shell Venezuela y Lenovo (Venezuela), Caracas.
- Oliveira-Miranda, M. A., O. Huber, J. P. Rodríguez, F. Rojas-Suárez, R. De Oliveira-Miranda, M. Hernández-Montilla & S. Zambrano-Martínez. 2010. Riesgo de eliminación de los ecosistemas terrestres de Venezuela. Pp. 109-235. En: J. P. Rodríguez, F. Rojas-Suárez & D. Giraldo Hernández (eds.), Libro rojo de los ecosistemas terrestres de Venezuela. Provita, Shell Venezuela y Lenovo (Venezuela), Caracas.
- Huber, O. 1988. Vegetación y flora de Pantepui, Región Guayana. Acta Bot. Brasil. 1(2, supl.): 41-52. https://doi.org/10.1590/S0102-33061987000300005
- Brummitt, R. K. 2001. World geographical scheme for recording plant distributions. 2nd ed. Hunt Institute for Botanical Documentation, Pittsburgh.
- Provita. s. f. Geoportal de Provita: state boundaries, protected natural areas and river basins.
- U.S. Geological Survey (USGS). 2014. Shuttle Radar Topography Mission (SRTM) digital elevation model, February 2000, 1 arc-second (30 m). EROS Center. https://www.usgs.gov/centers/eros/science/usgs-eros-archive-digital-elevation-shuttle-radar-topography-mission-srtm-1-arc
- Regional floristic literature, protologues and taxonomic revisions: `data-curacion/citas_obras.csv` and `data-curacion/citas_protologos.csv`, also shown on the website's *Fuentes y método* page.

## How to cite

> Malpica, N. H. 2026. Flora vascular de Venezuela: explorador botánico y geoespacial. Software and database. https://github.com/napomalpica/flora-venezuela-explorer (accessed: date).

Include the access date, because the data are updated. Each taxon page on the website provides its own citation with a permanent link. GitHub's *Cite this repository* button (from [`CITATION.cff`](CITATION.cff)) gives APA and BibTeX:

```bibtex
@software{malpica_flora_venezuela_2026,
  author = {Malpica, Napoleón Hely},
  title  = {Flora Vascular de Venezuela: explorador botánico y geoespacial},
  year   = {2026},
  url    = {https://github.com/napomalpica/flora-venezuela-explorer}
}
```

When you use a specific datum (a distribution, a threat category, a record), also cite the work or database it comes from; the website shows it on each taxon page.

## Licence

- **Code** (`scripts/`, `actualizar_portal.py`, the website in `docs/`): [MIT](LICENSE).
- **Author's curation** (`data-curacion/`): [CC BY 4.0](data-curacion/LICENSE).
- **Third-party data:** the website data files (`docs/data/`, `docs/explorador/data/`) include data derived from WCVP/POWO, GBIF, PteridoPortal, the IUCN Red List, Provita Geoportal layers and published works. Each source keeps its own licence and terms of use and must be cited as indicated on the *Fuentes y método* page.
- **GBIF specimens:** the download is CC BY-NC 4.0, so any file that includes its coordinates (`docs/data/ocurrencias_gps.json` and others) must not be used commercially. The licence of every source, as checked on 27 December 2026, is listed on the *Fuentes y método* page (`docs/explorador/js/config.js → LICENCIAS`).
- **IUCN Red List:** the IUCN Red List Unit allowed the project (December 2026) to show the Red List category and common name of each species. No IUCN Red List branding (logos) may be used; the list is cited as text and each species links to its assessment on iucnredlist.org.
- **Bundled libraries** in `docs/explorador/vendor/` keep their own licences.

## Author

**Napoleón H. Malpica** · [napomalpica@gmail.com](mailto:napomalpica@gmail.com)

Comments, corrections and new sources are welcome.

---

## Resumen en español

**Flora Vascular de Venezuela** es una web estática y un flujo de datos para consultar **qué plantas vasculares hay en Venezuela, dónde se han registrado y con qué evidencia**. Reúne el *Nuevo Catálogo de la Flora Vascular de Venezuela* (Hokche et al. 2008), la WCVP/POWO (Kew), ejemplares de herbario de GBIF y PteridoPortal, el *Libro Rojo de la Flora Venezolana* (2003 y 2020), la Lista Roja de la UICN, el *Libro Rojo de los Ecosistemas Terrestres* (2010) y 158 obras florísticas regionales, además de protólogos y revisiones taxonómicas.

- **Alcance:** 19.399 especies aceptadas y 4.629 sinónimos en la versión actual (`respaldo.json → meta.especies_contadas`, `flora.json → meta`), con nombres reconciliados contra WCVP/POWO. Territorio = áreas TDWG VEN + VNA.
- **Regla central:** cada fuente de evidencia se guarda, se cuenta y se muestra por separado. Un registro GPS no es una cita del Catálogo, ni un ejemplar sin coordenada, ni una cita bibliográfica. Lo «potencial» nunca cuenta como presencia, y lo «sin desglose» se muestra para poder auditarlo.
- **Respaldo de la presencia:** cada especie tiene un nivel (1: reconocida por POWO, 16.970; 2: documentada en Venezuela fuera de POWO, 1.390; 3: registro de herbario sin corroborar, 1.039; 4: cuestionada por la bibliografía, 127). Las del nivel 4 conservan su ficha, pero no cuentan en ningún total.
- **Funciones:** mapa con capas (riqueza, GPS, formaciones vegetales, paisaje, relieve, áreas protegidas, cuencas, municipios); análisis de cualquier zona (estado, municipio, formación, franja de altitud o polígono propio en KML/KMZ/GeoJSON/GPX/Shapefile); fichas de especie con cada dato citado; exportación CSV.
- **Tecnología:** pipeline en Python (pandas, Shapely, GeoPandas, PyMuPDF, rasterio); web en JavaScript sin compilación con MapLibre GL y Turf; publicada en Cloudflare Pages.
- **Uso local:** `python actualizar_portal.py servidor` y abrir http://localhost:8000/explorador/. Las guías paso a paso están en [`guias/`](guias/README.md), en español.
- **Licencias:** código MIT; curación del autor CC BY 4.0; los datos de terceros conservan sus propias licencias.

Comentarios, correcciones y nuevas fuentes son bienvenidos.
