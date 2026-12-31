# Flora Vascular de Venezuela

**Which plants grow in Venezuela, where they have been recorded, and who says so.**

### 🌿 [Open the explorer](https://flora-venezuela-explorer.pages.dev) (in Spanish)

Version 1.0 · [Español](README.md) · English

![Explorer map: number of species by state and a summary of the sources](.github/capturas/mapa.webp)

Information on the plants of Venezuela is scattered across a printed catalogue, international databases, herbaria and many local studies. This project brings it together in one place, with maps and species pages, and always says which source each fact comes from.

It is a free website for botanists, students and anyone who is curious. There is nothing to install and no account to create.

## What you can do

- **Look up a plant** by scientific or common name, and see the states where it has been recorded, its elevation, and whether it is endemic or threatened.
- **Explore a place:** a state, a municipality, a national park, a river basin or an area you draw, and see which plants have been recorded there.
- **View maps** of vegetation, relief, protected areas and places that remain under-explored.
- **Download the plants of a place** as an Excel file. It shows which ones are recorded there and which are only possible, and one sheet explains every column (in Spanish).

## In figures

| | |
|---|---|
| Species | **19,409** |
| Synonyms | 4,633 |
| Points on the map, from herbarium specimens | 172,707, of 14,704 species |
| Studies of places and regions | 190 |
| Species descriptions and revisions of plant groups | 232 |

Only vascular plants are included: ferns, lycophytes, conifers and other gymnosperms, and flowering plants. The study does not cover the Guayana Esequiba, a territory claimed by Venezuela.

## Where the data come from

- ***Nuevo Catálogo de la Flora Vascular de Venezuela*** (Hokche et al. 2008): the national reference list.
- **WCVP / POWO** (Kew): accepted names and world distribution.
- **GBIF and PteridoPortal:** specimens kept in herbaria.
- ***Libro Rojo de la Flora Venezolana*** (Huérfano et al. 2020) and the **IUCN Red List:** threatened species.
- **Published studies:** inventories, local floras and species descriptions.

Sources are never merged: a catalogue citing a plant for a state is not the same as a specimen with coordinates, and the website shows them separately. [Method and full references](guias/metodo_y_fuentes.md) (in Spanish).

## Please keep in mind

- **If a plant is not listed for a place, it does not mean it is absent.** Perhaps nobody has looked for it.
- 1,042 species are known only from herbarium specimens that no other source confirms. They are counted, and their pages say so.
- Another 133 species are not counted, because the literature questions their presence in Venezuela. They keep their page, with the explanation.
- This is a compilation of sources. It does not replace the opinion of a specialist.

## How to cite

> Malpica, N. 2026. Flora vascular de Venezuela: explorador botánico y geoespacial. Versión 1.0. Software y base de datos. https://doi.org/10.5281/zenodo.25799282

Each species page has its own citation. If you use a specific fact, please also cite the work it comes from.

## Found a mistake?

Report it from the species page, [on GitHub](https://github.com/napomalpica/flora-venezuela-explorer/issues) or by e-mail to [napomalpica@gmail.com](mailto:napomalpica@gmail.com). Suggestions of missing works are welcome too.

## Using the data or the code

- **Data tables:** in [Releases](https://github.com/napomalpica/flora-venezuela-explorer/releases), as CSV.
- **Run the website on your computer:** you only need Python. Download the project, run `python actualizar_portal.py servidor` and open http://localhost:8000/explorador/.
- **Update or correct the data:** [step-by-step guides](guias/README.md) (in Spanish).

## Licences

- **Code:** [MIT](LICENSE).
- **The author's corrections and texts** (`data-curacion/`): [CC BY 4.0](data-curacion/LICENSE).
- **Data from other sources:** each keeps its own licence. Data that include GBIF coordinates **may not be used commercially**. [All licences](https://flora-venezuela-explorer.pages.dev/explorador/#/fuentes?sec=licencias) (in Spanish).

---

**Napoleon Malpica** · [ORCID 0009-0003-0355-5570](https://orcid.org/0009-0003-0355-5570) · [napomalpica@gmail.com](mailto:napomalpica@gmail.com)
