# Ficha de obra — Flora of the Venezuelan Guayana, Vol. 7 (Lote 1: Orchidaceae pp. 200–333)

- **id_obra:** `flora_guayana_vol7_2003` (tramo Lote 1: Orchidaceae, géneros 1–50)
- **Cita completa:** Berry, P. E., Yatskievych, K. & Holst, B. K. (eds.). 2003. *Flora of the Venezuelan Guayana*, Vol. 7: Myrtaceae–Plumbaginaceae. Missouri Botanical Garden Press, St. Louis. (Familia Orchidaceae, pp. 200–619; autores principales G. Carnevali, I. M. Ramírez-Morillo, G. A. Romero-González, C. A. Vargas y E. Foldats).
- **Archivo fuente procesado:** `data-fuentes/biblioteca_referencia/flora_venezuelan_guayana/FVG_t7_parte01_p333.pdf` (126 imágenes, páginas impresas 200–333).
- **Cobertura geográfica:** Guayana venezolana exclusivamente — estados Amazonas (`AM`), Bolívar (`BO`) y Delta Amacuro (`DA`). Se ignoran los estados venezolanos fuera del área de la flora y los demás países.
- **Páginas no presentes en el PDF (5 saltos internos, todos láminas de figuras sin texto):** p. 252, pp. 266–268, p. 286, p. 314 y pp. 322–323.
- **Secciones excluidas:** Introducción histórica de Orchidaceae, morfología y clave de géneros (pp. 200–229); sinónimos heterotípicos, citas `auct. non` / `sensu`; especies esperadas (`expected`) o solo de fuera de Venezuela (*Elleanthus malpighiiflorus*, p. 315, lado brasileño de Sierra de la Neblina); tratamiento cortado de *Epidendrum althausenii* (inicia en p. 333, distribución en p. 334 del Lote 2).
- **Criterios de transcripción:**
  - `pagina_pdf` almacena el número de página impresa del volumen (230–333), siguiendo `flora_guayana_vol5_1999.csv`.
  - Una fila por especie, estado y lugar; cuando el libro indica «widespread» o un cuadrante amplio del estado sin localidad concreta, `lugar` queda vacío.
  - Los códigos de `lugar` reutilizan `data-curacion/lugares_obras.csv` (`flora_guayana_vol*`) únicamente cuando coinciden nombre y estado; los lugares no existentes se declaran en `lugares_nuevos.csv` sin centroides y sin afinar localidades de orquídeas más allá de lo impreso.
  - Se conserva la ortografía literal impresa en la obra; solo se añade autor a los 3 homónimos confirmados en WCVP (*Cattleya violacea*, *Coryanthes macrantha*, *Cyclopogon cranichoides*).
