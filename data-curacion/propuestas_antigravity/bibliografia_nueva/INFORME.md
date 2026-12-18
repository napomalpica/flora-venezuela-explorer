# Informe — `bibliografia_nueva`

Búsqueda bibliográfica en la web (sin descargas ni formularios) de publicaciones con listas de plantas vasculares por lugar dentro de Venezuela y revisiones taxonómicas con material examinado por estado, priorizando las entidades subrepresentadas en `data-fuentes/regionales/catalogo_obras.csv`.

Archivo entregado:
- `data-curacion/propuestas_antigravity/bibliografia_nueva/candidatas.csv` (**32 candidatas**, ordenadas por prioridad `alta` → `media` → `baja`, todas verificadas contra `catalogo_obras.csv`, `inventario.csv`, `protologos_ubicacion.csv` y `scripts/citas.py`).

---

## 1. Diagnóstico inicial y método

Antes de seleccionar candidatas se construyó un índice de deduplicación con:
- las **134 obras** de `data-fuentes/regionales/catalogo_obras.csv`;
- los **290 PDF** de `data-curacion/propuestas_antigravity/inventario_bibliografia/inventario.csv`;
- las **155 citas únicas** de `data-curacion/protologos_ubicacion.csv`.

Esto permitió descartar de inmediato varias publicaciones relevantes que aparecieron en las búsquedas pero ya estaban integradas o presentes en la biblioteca local (p. ej. Bello Pulido et al. 2026 sobre Los Roques; Valerio et al. 2013 sobre Laguna El Morro; Varela et al. 2014 y 2015 sobre Carabobo y La Cumaca; Hernández Rincón & Varela Romero 2017 sobre Cerro El Café; Alvarado 2008 y Colonnello et al. 2015 sobre la cuenca del río Aroa; Montes et al. 2013 sobre Aguaro-Guariquito; Meier 2004 sobre El Ávila; Dorr 2014 y Cuello et al. 2009/2010 sobre Guaramacal; Rondón 2008 sobre *Waltheria*; Rondón & Cumana 2007 sobre *Helicteres*; Avendaño 2011 sobre *Crotalaria*; Avendaño & Castillo 2014 sobre *Erythrina*; Luján et al. 2015 sobre *Croton*; Silva & Tozzi 2017 sobre *Muellera*).

No se descargó ningún archivo ni se rellenó ningún formulario; todas las citas siguen el estilo de *Acta Botanica Venezuelica* y pasan `scripts/citas.py → revisar()` sin observaciones (`[]`). La sigla `VA` (Vargas / La Guaira) se normalizó a `DF` con indicación explícita en `nota`.

---

## 2. Resumen de las 32 candidatas

| Desglose | Categoría | Cantidad |
|---|---|---:|
| **Por prioridad** | `alta` | 16 |
| | `media` | 10 |
| | `baja` | 6 |
| **Por tipo** | `inventario_por_lugar` | 26 |
| | `revision_material_examinado` | 6 |
| **Por acceso** | `abierto` | 13 |
| | `pdf_directo` | 1 |
| | `restringido` | 18 |

### Cobertura de los 14 estados prioritarios (conteo directo de filas en `candidatas.csv`)
- **Dependencias Federales (`DE`):** 2 obras nuevas de prioridad alta — Isla La Tortuga (Cumaná & Cabeza 2021, DOI abierto) y Los Roques / La Orchila (Aristeguieta 1956).
- **Distrito Capital y La Guaira (`DF`, incl. Vargas):** 4 obras — Litoral Central / Municipio Vargas (Castillo et al. 1992), obra base *Flora del Ávila* (Steyermark & Huber 1978, 1.892 especies), más revisiones de *Merremia* (Ferrer-Pereira et al. 2010) y *Monnina* (Aymard-Corredor 2023).
- **Nueva Esparta (`NE`):** 3 obras — Margarita y Coche (Johnston 1909, abierto en Internet Archive), *Flora de la Isla de Margarita* (Hoyos 1985) y *Merremia* (2010).
- **Falcón (`FA`):** 4 obras — Sierra de San Luis (Steyermark 1975), P.N. Morrocoy (Steyermark 1994), Médanos de Coro (Lasser & Vareschi 1957) y *Merremia* (2010).
- **Yaracuy (`YA`):** 2 obras — P.N. Yurubí (Delascio Chitty 1977) y *Merremia* (2010).
- **Carabobo (`CA`):** 1 obra con sigla explícita (*Merremia*, Ferrer-Pereira et al. 2010), más probable cobertura en las revisiones nacionales de *Melochia* (Rondón 2009), *Acalypha* (Cardiel 1999) y *Sporobolus* (Giraldo-Cañas & Peterson 2009). *(En la búsqueda no aparecieron inventarios florísticos locales arbitrados adicionales de Carabobo distintos de Cerro El Café y La Cumaca, ya integrados).*
- **Cojedes (`CO`):** 3 obras — Morichal de Hato Piñero (Delascio Chitty 1999), Sabanas de Cojedes (Ramia & Delascio 1982) y *Merremia* (2010).
- **Guárico (`GU`):** 3 obras — Estación Biológica de los Llanos (Aristeguieta 1966), Hato Masaguaral (Rondeau 1989) y *Merremia* (2010).
- **Delta Amacuro (`DA`):** 4 obras — Delta del Orinoco acuáticas (Colonnello 1995, 149 especies), humedales del Bajo Delta (Vegas-Vilarrúbia et al. 2007, 205 especies, abierto), Field Guide 1199 (Fürderer et al. 2019, PDF directo) y *Merremia* (2010).
- **Barinas (`BA`):** 3 obras — Estación Experimental Caparo (Lozada et al. 2006, 73 especies, SciELO abierto), Reserva Forestal de Caparo (Finol 1976) y *Merremia* (2010).
- **Portuguesa (`PO`):** 3 obras — Catálogo completo del P.N. Guaramacal (Dorr et al. 2000, 1.227 especies, abierto), cuenca media del Río Portuguesa (Cuello et al. 1989) y *Merremia* (2010).
- **Trujillo (`TR`):** 5 obras — P.N. Guaramacal completo (Dorr et al. 2000, 1.227 especies), páramo zonal de Guaramacal (Cuello & Cleef 2009, 91 vasculares), *Espeletia* (Mavárez 2019, 54 especies), *Monnina* (Aymard-Corredor 2023) y *Merremia* (2010).
- **Táchira (`TA`):** 5 obras — *Flora y vegetación del estado Táchira* (Bono 1996), P.N. Chorro El Indio (Monsalve et al. 2007), *Espeletia* (Mavárez 2019), *Monnina* (Aymard-Corredor 2023) y *Merremia* (2010).
- **Apure (`AP`):** 3 obras — Hato El Frío fitosociología (Castroviejo & López 1985), humedal de Apure acuáticas (Rial 2006, 69 especies, SciELO abierto) y *Merremia* (2010).

---

## 3. Dudas abiertas y puntos a comprobar antes de descargar

- **`especies_declaradas` vacías:** en 21 de las 32 candidatas la cifra exacta de especies vasculares no figura de forma inequívoca en los metadatos o resúmenes públicos (solo estimaciones en citas secundarias, que no se copiaron por la regla de cero invenciones); deben verificarse al abrir el PDF.
- **Estados en revisiones nacionales (`Rondón 2009`, `Cardiel 1999`, `Giraldo-Cañas & Peterson 2009`):** se dejó `estados` vacío en las tres revisiones cuyos resúmenes públicos no listan con certeza todas las entidades federales del material examinado, y en `Ferrer-Pereira et al. (2010)` conviene confirmar en el PDF la lista exacta de los 23 estados citados.
- **Posibles solapamientos parciales con obras ya integradas:**
  - `Rial (2006)` (69 especies acuáticas en Hato El Frío, Apure) puede solaparse parcialmente con el capítulo `acuaticas_apure_rial_2007` ya integrado en el portal.
  - `Cuello & Cleef (2009)` (*Phytocoenologia* 39(3), 91 vasculares) comparte localidad con `paramo_guaramacal_cuello_2010` (255 especies, ya integrado); por eso se clasificó con prioridad `baja`.
  - `Fürderer et al. (2019)` (Field Guide #1199) es una guía fotográfica parcial del Delta del Orinoco que comparte región con `delta_monagas_larez_2011`; prioridad `baja`.
- **Tipo de lista por verificar en PDF:** en `Monsalve et al. (2007)` (Chorro El Indio, Táchira), el resumen declara 92 familias de plantas superiores; confirmar si el artículo incluye tabla completa de especies. En `Aymard-Corredor (2023)` (*Monnina*, 6 pp.), confirmar si cita material examinado de las 16 especies o solo de los 2 nuevos registros.
- **Obras clásicas sin enlace directo en línea:** diez candidatas históricas (libros de Steyermark & Huber 1978, Hoyos 1985, Steyermark 1994, Bono 1996, y artículos clásicos en *Mem. Soc. Ci. Nat. La Salle* y *Bol. Soc. Venez. Ci. Nat.*) se listaron como `restringido` por carecer de PDF abierto verificado en línea; quedan a criterio del autor según disponibilidad en biblioteca o escaneos.

---

## 4. Lo que no se pudo leer

Por regla de la tarea no se descargó ningún PDF ni se abrieron páginas tras Cloudflare o formularios de registro; todos los metadatos se verificaron exclusivamente a partir de resultados indexados, resúmenes y registros bibliográficos públicos.
