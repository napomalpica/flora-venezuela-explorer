# Guía de integración para Claude Code — Módulo de Plantas Invasoras de Venezuela

**Carpeta fuente:** `data-curacion/propuestas_antigravity/invasoras/propuesta_integracion/`  
**Objetivo:** Enriquecer la capa de especies invasoras que el portal ya tiene vía GRIIS (`scripts/griis_venezuela.py` → `docs/data/flora.json → meta.griis`) con evidencia científica venezolana trazable, **sin alterar el enfoque florístico del portal ni añadir plantas meramente cultivadas/ornamentales**.

---

## 1. Archivos listos en `propuesta_integracion/`

1. **`invasoras_venezuela_borrador.csv`** (47 filas, clave primaria `powo_id` verificada contra `data-wcvp/wcvp (3).zip`):
   - **43** especies ya presentes en `docs/data/flora.json` (`estado_en_catalogo = en_flora_json`).
   - **2** especies ausentes propuestas para inclusión con respaldo WCVP y/o IVIC/NY (`proponer_inclusion_flora_json`):
     - `Kalanchoe × houghtonii` (`powo_id = 60441904-2`, `VEN = introduced` en WCVP + `NY-02859233` + 86 obs. GBIF VE + Herrando-Moraira et al. 2020).
     - `Acacia mangium` (`powo_id = 470839-1`, 7 ejemplares `IVIC` en `AN, BO, MO` 2014–2022 + Rojas-Sandoval et al. 2022 + Koutika & Richardson 2019).
   - **2** especies de GRIIS marcadas `Invasive` que **NO** deben incluirse (`excluir_sin_respaldo_verificado_ve`): `Albizia procera` (`473360-1`, solo un Linden s.n. con localidad `"S.L."`) y `Salsola kali` (`303401-2`, 0 registros en GBIF VE y ausente en WCVP VEN).
   - **2** especies con `conflicto_nativa = si` (`Pontederia crassipes` y `Polypogon elongatus`): **regla estricta → NUNCA cambiar `bio = Nativa` (`1`)**; mostrarlas en la ficha como nativas con comportamiento invasor / exótico en biorregión frágil (Pantepui).
2. **`fuentes_invasoras_config.json`** (29 fuentes verificadas vía Crossref/DataCite/OpenAlex/PDFs locales): listo para fusionar en `docs/explorador/js/config.js` y listar en `docs/explorador/js/views/fuentes.js`.
3. **`propuestas_curacion_flora.csv`** (11 acciones puntuales sobre `flora.json` respaldadas por 10 publicaciones abiertas en `../pdfs_abiertos/` y ejemplares `VEN`, `MY`, `MERC`, `IRBR`, `LUC`, `IVIC`, `NY`, `MO`).

---

## 2. Pasos de integración recomendados

### Paso A — Promover tabla curada a `data-curacion/`
1. Revisar y copiar `invasoras_venezuela_borrador.csv` (filtrando `estado_en_catalogo != excluir_sin_respaldo_verificado_ve`, o conservando el filtro en el lector) a:
   `data-curacion/invasoras_venezuela.csv`
2. Aplicar en `data-curacion/` (según el mecanismo de curación vigente del proyecto: `especies_nuevas_bibliografia.csv`, `correcciones_catalogo.csv`, `obras_complemento.csv`) las filas aprobadas de `propuestas_curacion_flora.csv`:
   - **Altas:** `Kalanchoe × houghtonii` (`60441904-2`) y `Acacia mangium` (`470839-1`).
   - **Correcciones de distribución y altitud:**
     - `Halophila stipulacea` (`id=8413`): añadir `VA, CA, AR` y corregir altitud marina (`1–40 m` → `0–0 m`).
     - `Crotalaria lanceolata` (`id=7007`): añadir `SU` (PN Mochima, `IRBR`) y precisar `TA` `950–1050 m` (*Croat 38435*, `MO`).
     - `Asystasia gangetica` (`id=21`): añadir `FA` (*Meier & Forbes 12815*, `VEN`) y `VA` (*Veracierto 18*, `VEN`).
     - `Persicaria capitata` (`id=15647`): `bio = Introducida`, añadir `VA, MI`, bajar `alt_min` a `850 m`.
     - `Persicaria nepalensis` (`id=15652`): añadir `VA`, subir `alt_max` a `2900 m`.
   - **Cambios de `bio` (`Cultivada` → `Introducida`):** `Persicaria capitata`, `Stapelia gigantea`, `Azadirachta indica` (y nota cruzada en `Kalanchoe daigremontiana` hacia `K. × houghtonii`).

### Paso B — Pipeline (`scripts/build_web_data.py` o `scripts/build_explorador_data.py`)
Dos opciones limpias (elegir según tamaño de `flora.json`):
- **Opción 1 (recomendada, archivo separado sellado con `flora_hash`):** generar `docs/explorador/data/invasoras.json` con estructura compacta:
  ```json
  {
    "flora_hash": "<mismo hash de flora.json>",
    "ecosistemas_labels": {
      "sabanas": "Sabanas y Llanos",
      "matorral_xerofilo": "Matorral xerófilo / zonas áridas",
      "bosque_seco": "Bosque seco / muy seco tropical",
      "bosque_nublado": "Bosque nublado y montano",
      "bosque_humedo": "Bosque húmedo / ribereño",
      "paramo": "Páramo andino",
      "cumbre_tepuyana": "Cumbre tepuyana (Pantepui)",
      "pradera_marina": "Pradera marina costera",
      "humedal": "Humedales, esteros y riberas",
      "agroecosistema": "Agroecosistemas y cultivos",
      "area_perturbada": "Áreas perturbadas / bordes viales"
    },
    "especies": {
      "<powo_id>": {
        "cat": "invasora_documentada",
        "eco": ["matorral_xerofilo"],
        "ref": ["herrera_nassar_2009", "herrera_et_al_2016"],
        "nat": 0,
        "nota": "..."
      }
    }
  }
  ```
- **Opción 2 (ligera, dentro de `flora.json → meta.invasoras`):** si son solo ~45 especies (~10 KB sin comprimir), cabe directamente en `flora.json → meta.invasoras` igual que `meta.griis`, evitando una petición HTTP adicional.
- **Regla de validación en build:** abortar con error claro si algún `powo_id` activo de `invasoras_venezuela.csv` no existe en `flora.json` o si algún `fuente_id` no existe en `config.js`.

### Paso C — Interfaz del explorador (`docs/explorador/js/`)
1. **`config.js` y `views/fuentes.js`:** añadir las entradas de `fuentes_invasoras_config.json` bajo la sección existente `"Especies exóticas e invasoras"` (junto a `griis`).
2. **`views/taxon.js`:**
   - Leer `INV = M.invasoras?.especies?.[sp.powoId]` junto con `G = M.griis?.especies?.[sp.powoId]`.
   - Jerarquía de pastillas (pills) en cabecera:
     - Si `INV && INV.nat === 1`: pastilla neutra/informativa `Comportamiento invasor local (nativa)` (sin llamarla «Exótica»!).
     - Si `INV && INV.cat === "invasora_documentada"`: pastilla `Invasora documentada en VE`.
     - Si `INV && INV.cat === "invasora_potencial_o_local"`: pastilla `Invasora potencial / local`.
     - Si `INV && INV.cat === "evaluada_alto_riesgo_i3n"`: pastilla `Alto riesgo de invasión (I3N)`.
     - En caso contrario, mantener el comportamiento actual de `G` (`Exótica invasora` / `Exótica` según GRIIS).
   - En el bloque `Estatus en Venezuela`, cuando exista `INV`, mostrar la `nota`, los ecosistemas afectados y las citas cortas con enlace a `fuentes.js` / DOI.
3. **`views/especies.js`:**
   - Añadir un filtro simple `Invasoras` (`Todas` / `Invasoras documentadas en VE` / `Invasoras o alto riesgo (curadas + GRIIS)` / `Exóticas en GRIIS`).
   - En la exportación CSV (`griisCsv`), añadir columnas `invasora_venezuela_categoria`, `invasora_ecosistemas` y `invasora_fuentes`.

---

## 3. Verificaciones antes de publicar
- Confirmar que **`Pontederia crassipes`** (`310928-2`) y **`Polypogon elongatus`** (`418676-1`) conservan `bio = Nativa` (`1`) y NO muestran la etiqueta «Exótica».
- Confirmar que **`Kalanchoe × houghtonii`** (`60441904-2`) y **`Acacia mangium`** (`470839-1`) pasan el resolutor WCVP y el chequeo de respaldo sin alertas falsas.
- Confirmar que **`Halophila stipulacea`** (`8413`) muestra `AR, CA, DE, VA` y altitud `0 m` (sin `1–40 m`).
- Confirmar que todas las URL/DOI en `fuentes.js` corresponden exactamente a `fuentes_invasoras_config.json` (cero DOIs inventados o 404).
- Ejecutar el flujo completo de build + smoke tests del explorador y verificar que `flora_hash` coincide en todos los archivos JSON generados.
