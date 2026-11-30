# -*- coding: utf-8 -*-
# Aplica las revisiones editoriales y funcionales solicitadas al portal web:
#   - docs/index.html
#   - docs/js/app.js
#   - docs/css/styles.css
# Crea respaldo automático previo en docs/_backup_pre_rev/ antes de modificar nada.

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
BACKUP_DIR = DOCS / "_backup_pre_rev"

INDEX_PATH = DOCS / "index.html"
APP_PATH = DOCS / "js" / "app.js"
CSS_PATH = DOCS / "css" / "styles.css"


def must_replace(text, old, new, label):
    if old not in text:
        raise RuntimeError(f"No se encontró el bloque esperado para: {label}")
    return text.replace(old, new, 1)


def backup_files():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    for src in (INDEX_PATH, APP_PATH, CSS_PATH):
        dst = BACKUP_DIR / src.name
        if not dst.exists():
            shutil.copy2(src, dst)
    print(f"Respaldo verificado en: {BACKUP_DIR}")


def update_index_html():
    html = INDEX_PATH.read_text(encoding="utf-8")

    # 1. Título de pestaña del navegador y versión CSS
    html = must_replace(
        html,
        "<title>Flora Vascular de Venezuela | Portal Botánico y Biogeográfico</title>",
        "<title>Catálogo Integrado de la Flora Vascular de Venezuela | Portal Botánico y Biogeográfico</title>",
        "title",
    )
    html = must_replace(
        html,
        '<link rel="stylesheet" href="css/styles.css" />',
        '<link rel="stylesheet" href="css/styles.css?v=11" />',
        "css link",
    )

    # 2. Buscador de taxón (quitar palabra Sinónimo)
    html = must_replace(
        html,
        """      <!-- 1. Buscador de Taxón (acepta Familias, Géneros, Especies Válidas y Sinónimos) -->
      <div class="filter-group">
        <label class="filter-label" for="filter-taxon-input">Taxón (Familia, Género, Especie o Sinónimo)</label>
        <div class="autocomplete-wrap">
          <input type="text" id="filter-taxon-input" class="text-input" placeholder="(Todo el Catálogo) — busca nombre válido o sinónimo..." autocomplete="off" />""",
        """      <!-- 1. Buscador de Taxón -->
      <div class="filter-group">
        <label class="filter-label" for="filter-taxon-input">Taxón (Familia, Género o Especie)</label>
        <div class="autocomplete-wrap">
          <input type="text" id="filter-taxon-input" class="text-input" placeholder="(Todo el Catálogo) — busca familia, género o especie..." autocomplete="off" />""",
        "taxon label",
    )

    # 3. Resumen desplegable de Bases de Datos / Fuentes
    html = must_replace(
        html,
        "<summary>Pros y contras de cada base</summary>",
        "<summary>Información de cada base de datos</summary>",
        "sources notes summary",
    )

    # 4. Estatus Biogeográfico con (i)
    html = must_replace(
        html,
        '<h3 class="filter-section-title">Estatus Biogeográfico</h3>',
        """<div class="section-title-with-info">
          <h3 class="filter-section-title">Estatus Biogeográfico</h3>
          <button type="button" class="source-info-dot info-popover-btn" data-info-key="biogeo" aria-label="Cómo se clasificó el estatus biogeográfico" title="Haz clic para ver el criterio metodológico">i</button>
        </div>""",
        "biogeo info dot",
    )

    # 5. Categorías de Protección (2 filtros, NT/LC/DD desmarcadas por defecto, bibliografía con i, Más información)
    html = must_replace(
        html,
        """      <!-- 5. Categorías de Protección en 2 niveles -->
      <div class="filter-group">
        <h3 class="filter-section-title">Categorías de Protección</h3>
        <div class="radio-stack" id="radio-threat">
          <label class="radio-item"><input type="radio" name="threat" value="all" checked /> Todas las especies válidas</label>
          <label class="radio-item"><input type="radio" name="threat" value="threatened" /> Especies Amenazadas</label>
          <label class="radio-item"><input type="radio" name="threat" value="evaluated" /> Todas las evaluadas (incluye NT, LC y DD)</label>
        </div>

        <div id="threat-sources-panel" class="sub-panel sub-panel-red hidden">
          <div id="threat-panel-title" class="sub-panel-title">Selecciona según qué fuente(s) considerar la amenaza (EX, EW, ER, CR, EN, VU):</div>
          <label class="check-item">
            <input type="checkbox" id="chk-th-lr" checked />
            <span>Libro Rojo de la Flora Venezolana, Segunda Edición (2020)</span>
          </label>
          <label class="check-item">
            <input type="checkbox" id="chk-th-iucn" checked />
            <span>IUCN Red List of Threatened Species (Evaluación Mundial)</span>
          </label>
          <div id="threat-mode-wrap" class="sub-radio-wrap">
            <div class="sub-panel-subtitle">Modo de combinación de fuentes:</div>
            <label class="radio-item"><input type="radio" name="th-mode" value="union" checked /> Unión (en cualquiera de las fuentes, sin duplicar)</label>
            <label class="radio-item"><input type="radio" name="th-mode" value="strict" /> Consenso estricto (simultáneamente en ambas fuentes)</label>
          </div>
          <div class="sub-panel-subtitle" style="margin-top:8px;">Filtrar por categoría específica (opcional):</div>
          <div id="threat-cat-pills" class="pill-toggle-group"></div>
        </div>
      </div>""",
        """      <!-- 5. Categorías de Protección -->
      <div class="filter-group">
        <h3 class="filter-section-title">Categorías de Protección</h3>
        <div class="radio-stack" id="radio-threat">
          <label class="radio-item"><input type="radio" name="threat" value="all" checked /> Todas las especies</label>
          <label class="radio-item"><input type="radio" name="threat" value="threatened" /> Especies amenazadas</label>
        </div>

        <div id="threat-sources-panel" class="sub-panel sub-panel-red hidden">
          <div id="threat-panel-title" class="sub-panel-title">Fuente bibliográfica de evaluación:</div>
          <div class="check-info-row">
            <label class="check-item">
              <input type="checkbox" id="chk-th-lr" checked />
              <span>Libro Rojo de Venezuela (2020)</span>
            </label>
            <button type="button" class="source-info-dot info-popover-btn" data-info-key="cons-lr" aria-label="Cita del Libro Rojo" title="Ver referencia completa">i</button>
          </div>
          <div class="check-info-row">
            <label class="check-item">
              <input type="checkbox" id="chk-th-iucn" checked />
              <span>IUCN Red List (Mundial)</span>
            </label>
            <button type="button" class="source-info-dot info-popover-btn" data-info-key="cons-iucn" aria-label="Cita de la IUCN Red List" title="Ver referencia completa">i</button>
          </div>
          <div id="threat-mode-wrap" class="sub-radio-wrap">
            <div class="sub-panel-subtitle">Modo de combinación de fuentes:</div>
            <label class="radio-item"><input type="radio" name="th-mode" value="union" checked /> Unión (en cualquiera de las fuentes, sin duplicar)</label>
            <label class="radio-item"><input type="radio" name="th-mode" value="strict" /> Consenso estricto (simultáneamente en ambas fuentes)</label>
          </div>
          <div class="sub-panel-subtitle" style="margin-top:8px;">Categorías activas (puedes añadir NT, LC o DD):</div>
          <div id="threat-cat-pills" class="pill-toggle-group"></div>
        </div>

        <details class="sources-notes-box" id="conservation-notes-panel">
          <summary>Más información sobre estas fuentes</summary>
          <div class="source-note-item">
            <strong>Libro Rojo de la Flora Venezolana (2020)</strong>
            <div>Evalúa el riesgo de extinción dentro del territorio venezolano a partir de especialistas y registros nacionales. Refleja con mayor cercanía la situación local del país, aunque aún no abarca la totalidad de las especies presentes.</div>
          </div>
          <div class="source-note-item">
            <strong>IUCN Red List (Lista Roja Mundial)</strong>
            <div>Evalúa el riesgo de extinción a escala global con un estándar internacional unificado y cubre un número mayor de especies. Como mide la situación planetaria, una planta puede aparecer fuera de peligro a nivel mundial aunque se encuentre amenazada en Venezuela.</div>
          </div>
        </details>
      </div>""",
        "protection block",
    )

    # 6. Geografía y Entidades Federales (corregir Biorregión + i en especies sin estado)
    html = must_replace(
        html,
        """      <!-- 6. Geografía y Límites Estadales -->
      <div class="filter-group">
        <h3 class="filter-section-title">Geografía y Límites Estadales</h3>
        <label class="filter-label" for="select-region">Filtro rápido por Biorregión</label>
        <select id="select-region" class="select-input">
          <option value="ALL">Todo el país (24 entidades)</option>
        </select>

        <div class="states-toolbar">
          <span id="states-count-label">24 estados seleccionados</span>
          <div>
            <button type="button" id="btn-states-all" class="link-btn">Todos</button> ·
            <button type="button" id="btn-states-none" class="link-btn">Ninguno</button>
          </div>
        </div>
        <div id="states-checklist" class="checklist-scroll"></div>

        <label class="check-item" style="margin-top:8px;">
          <input type="checkbox" id="chk-include-no-state" checked />
          <span id="lbl-include-no-state">Incluir especies sin distribución estadal registrada</span>
        </label>
      </div>""",
        """      <!-- 6. Geografía y Entidades Federales -->
      <div class="filter-group">
        <h3 class="filter-section-title">Entidades Federales (Estados)</h3>
        <label class="filter-label" for="select-region">Agrupación geográfica de entidades federales</label>
        <select id="select-region" class="select-input">
          <option value="ALL">Todo el país (24 entidades federales)</option>
        </select>

        <div class="states-toolbar">
          <span id="states-count-label">24 entidades federales seleccionadas</span>
          <div>
            <button type="button" id="btn-states-all" class="link-btn">Todas</button> ·
            <button type="button" id="btn-states-none" class="link-btn">Ninguna</button>
          </div>
        </div>
        <div id="states-checklist" class="checklist-scroll"></div>

        <div class="check-info-row" style="margin-top:8px;">
          <label class="check-item">
            <input type="checkbox" id="chk-include-no-state" checked />
            <span id="lbl-include-no-state">Incluir especies sin distribución estadal registrada</span>
          </label>
          <button type="button" class="source-info-dot info-popover-btn" data-info-key="no-state" aria-label="Información sobre especies sin distribución estadal" title="Haz clic para saber qué son estas especies">i</button>
        </div>
      </div>""",
        "states block",
    )

    # 7. Gradiente de Altitud (una sola barra con dos bolitas)
    html = must_replace(
        html,
        """      <!-- 7. Gradiente de Altitud -->
      <div class="filter-group">
        <h3 class="filter-section-title">Gradiente de Altitud</h3>
        <div class="alt-readout">
          Rango: <strong id="alt-min-val">0</strong> – <strong id="alt-max-val">5.000</strong> m s.n.m.
        </div>
        <div class="range-sliders">
          <label class="range-row"><span>Mínima:</span> <input type="range" id="range-alt-min" min="0" max="5000" step="50" value="0" /></label>
          <label class="range-row"><span>Máxima:</span> <input type="range" id="range-alt-max" min="0" max="5000" step="50" value="5000" /></label>
        </div>
        <label class="check-item" style="margin-top:6px;">
          <input type="checkbox" id="chk-include-no-alt" checked />
          <span id="lbl-include-no-alt">Incluir especies sin altitud registrada</span>
        </label>
      </div>""",
        """      <!-- 7. Gradiente de Altitud -->
      <div class="filter-group">
        <h3 class="filter-section-title">Gradiente de Altitud</h3>
        <div class="alt-readout">
          Rango: <strong id="alt-min-val">0</strong> – <strong id="alt-max-val">5.000</strong> m s.n.m.
        </div>
        <div class="dual-range-wrap" id="alt-dual-wrap">
          <div class="dual-range-track"></div>
          <div class="dual-range-fill" id="alt-range-fill"></div>
          <input type="range" id="range-alt-min" class="dual-range-input" min="0" max="5000" step="50" value="0" aria-label="Altitud mínima" />
          <input type="range" id="range-alt-max" class="dual-range-input" min="0" max="5000" step="50" value="5000" aria-label="Altitud máxima" />
        </div>
        <div class="dual-range-scale">
          <span id="alt-bound-min-lbl">0 m</span>
          <span id="alt-bound-max-lbl">5.000 m</span>
        </div>
        <div id="alt-state-auto-note" class="alt-auto-note hidden"></div>
        <label class="check-item" style="margin-top:6px;">
          <input type="checkbox" id="chk-include-no-alt" checked />
          <span id="lbl-include-no-alt">Incluir especies sin altitud registrada</span>
        </label>
      </div>""",
        "altitude block",
    )

    # 8. Título principal y subtítulo del Hero
    html = must_replace(
        html,
        """        <h1>Flora Vascular de Venezuela</h1>
        <p>
          Plataforma de consulta taxonómica de <strong>plantas vasculares</strong>, distribución geográfica por estados, gradiente de altitud y estado de conservación,
          con nombres estandarizados según <strong>Plants of the World Online / WCVP (Royal Botanic Gardens, Kew)</strong>,
          integrando el <em>Nuevo Catálogo de la Flora Vascular de Venezuela</em>, el <em>Libro Rojo de la Flora Venezolana</em>
          y la <strong>Lista Roja Mundial de Especies Amenazadas (IUCN Red List)</strong>.
        </p>""",
        """        <h1>Catálogo Integrado de la Flora Vascular de Venezuela</h1>
        <p>
          Base de datos consolidada de la flora vascular de Venezuela, construida a partir de la integración de múltiples fuentes nacionales e internacionales bajo el estándar taxonómico de <strong>Royal Botanic Gardens, Kew (POWO/WCVP)</strong>.
        </p>""",
        "hero title and subtitle",
    )

    # 9. Encabezado de tabla de estados (Entidad Federal / Región en vez de Biorregión)
    html = must_replace(
        html,
        """                  <tr>
                    <th>Estado</th>
                    <th>Biorregión</th>
                    <th>Especies Válidas</th>""",
        """                  <tr>
                    <th>Entidad Federal</th>
                    <th>Región</th>
                    <th>Especies Válidas</th>""",
        "states table header",
    )

    # 10. Popover flotante para los íconos (i) y versión de app.js
    html = must_replace(
        html,
        '  <script src="js/app.js?v=10"></script>',
        """  <div id="info-popover" class="info-popover hidden" role="dialog" aria-live="polite">
    <div class="info-popover-header">
      <strong id="info-popover-title"></strong>
      <button type="button" id="info-popover-close" class="info-popover-close" aria-label="Cerrar">×</button>
    </div>
    <div id="info-popover-body" class="info-popover-body"></div>
  </div>

  <script src="js/app.js?v=11"></script>""",
        "popover and app.js version",
    )

    INDEX_PATH.write_text(html, encoding="utf-8")
    print("[OK] docs/index.html actualizado")


def update_styles_css():
    css = CSS_PATH.read_text(encoding="utf-8")
    marker = "/* === UI Revisions v11 === */"
    if marker in css:
        css = css[: css.index(marker)].rstrip() + "\n"

    extra_css = f"""
{marker}
.section-title-with-info {{
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
}}
.section-title-with-info .filter-section-title {{
  margin: 0;
}}
.check-info-row {{
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 6px;
}}
.check-info-row .check-item {{
  flex: 1;
}}
.source-info-dot {{
  border: none;
  padding: 0;
  font-family: var(--font-sans);
  cursor: pointer;
}}

/* Dual-thumb single bar altitude slider */
.dual-range-wrap {{
  position: relative;
  height: 28px;
  margin: 4px 0 2px 0;
}}
.dual-range-track {{
  position: absolute;
  top: 50%;
  left: 0;
  right: 0;
  height: 6px;
  transform: translateY(-50%);
  background: #cbd5e1;
  border-radius: 999px;
}}
.dual-range-fill {{
  position: absolute;
  top: 50%;
  height: 6px;
  transform: translateY(-50%);
  background: var(--green-primary);
  border-radius: 999px;
  pointer-events: none;
}}
.dual-range-input {{
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 28px;
  margin: 0;
  background: transparent;
  pointer-events: none;
  -webkit-appearance: none;
  appearance: none;
}}
.dual-range-input:focus {{
  outline: none;
}}
.dual-range-input::-webkit-slider-thumb {{
  pointer-events: auto;
  -webkit-appearance: none;
  appearance: none;
  width: 17px;
  height: 17px;
  border-radius: 50%;
  background: var(--green-primary);
  border: 2px solid #ffffff;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.32);
  cursor: pointer;
  transition: transform 0.1s ease, background-color 0.15s ease;
}}
.dual-range-input::-webkit-slider-thumb:hover {{
  background: var(--green-dark);
  transform: scale(1.1);
}}
.dual-range-input::-moz-range-thumb {{
  pointer-events: auto;
  width: 17px;
  height: 17px;
  border-radius: 50%;
  background: var(--green-primary);
  border: 2px solid #ffffff;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.32);
  cursor: pointer;
}}
.dual-range-scale {{
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: var(--text-muted);
  margin-bottom: 4px;
}}
.alt-auto-note {{
  font-size: 11px;
  color: #065f46;
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
  border-radius: 5px;
  padding: 4px 7px;
  margin: 4px 0 6px 0;
  line-height: 1.35;
}}
.alt-mismatch-note {{
  margin-top: 7px;
  padding: 6px 8px;
  background: #fffbeb;
  border: 1px solid #fde68a;
  border-left: 3px solid #d97706;
  border-radius: 5px;
  font-size: 11.5px;
  color: #92400e;
  line-height: 1.38;
}}
.alt-warn-badge {{
  display: inline-block;
  margin-left: 4px;
  padding: 0 5px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 700;
  background: #fef3c7;
  color: #92400e;
  border: 1px solid #fcd34d;
  cursor: help;
}}

/* Floating Info Popover */
.info-popover {{
  position: fixed;
  z-index: 10050;
  width: 330px;
  max-width: calc(100vw - 24px);
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-top: 3px solid var(--green-primary);
  border-radius: 8px;
  box-shadow: 0 12px 30px rgba(15, 23, 42, 0.18);
  padding: 11px 13px;
  font-size: 12.2px;
  color: var(--text-main);
  line-height: 1.45;
}}
.info-popover-header {{
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
  color: var(--green-dark);
  font-size: 12.8px;
}}
.info-popover-close {{
  border: none;
  background: transparent;
  color: #64748b;
  font-size: 17px;
  line-height: 1;
  cursor: pointer;
  padding: 0 2px;
}}
.info-popover-close:hover {{
  color: #0f172a;
}}
.info-popover-body p {{
  margin: 0 0 6px 0;
}}
.info-popover-body p:last-child {{
  margin-bottom: 0;
}}
.info-popover-cite {{
  margin-top: 6px;
  padding: 6px 8px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 5px;
  font-size: 11.4px;
  color: #334155;
}}
"""
    CSS_PATH.write_text(css + extra_css, encoding="utf-8")
    print("[OK] docs/css/styles.css actualizado")


def update_app_js():
    js = APP_PATH.read_text(encoding="utf-8")

    # 1. Reemplazar SOURCE_NOTES / getSourceNote por metadatos completos, nombres resumidos aceptados y notas neutras
    js = must_replace(
        js,
        """const SOURCE_NOTES = {
  "Nuevo Catálogo (2008)": {
    pro: "Curado por especialistas sobre herbarios nacionales (VEN, MERF, PORT, MY); distribución por estados y altitudes revisada.",
    con: "Corte en 2008 (sin novedades posteriores) y cubre Angiospermas (sin helechos ni gimnospermas)."
  },
  "WCVP / POWO (Kew)": {
    pro: "Estándar taxonómico mundial actualizado; incorpora helechos, licófitas, gimnospermas y novedades nativas en Venezuela.",
    con: "Distribución a escala de país (VEN), sin desglose propio por estados ni cotas altitudinales."
  },
  "GBIF (Herbario)": {
    pro: "Especímenes de herbario georreferenciados recientes; completa estados/alturas, aporta novedades de Sudamérica/Caribe y registros cultivados.",
    con: "Agregador global sin curación nacional centralizada; puede incluir determinaciones no revisadas o ejemplares cultivados."
  }
};

function getSourceNote(fname) {
  if (SOURCE_NOTES[fname]) return SOURCE_NOTES[fname];
  const up = String(fname || "").toUpperCase();
  if (up.includes("GBIF")) {
    return {
      pro: "Registros georreferenciados recientes que amplían la cobertura espacial y altitudinal.",
      con: "Fuente agregada sin curación nacional uniforme; conviene verificar registros atípicos."
    };
  }
  return {
    pro: "Fuente complementaria reconciliada automáticamente contra POWO/WCVP.",
    con: "Cobertura geográfica y taxonómica dependiente del alcance original de la obra."
  };
}""",
        """const SOURCE_CATALOG_META = {
  "Nuevo Catálogo (2008)": {
    shortName: "Hokche et al. (2008)",
    fullName: "Nuevo Catálogo de la Flora Vascular de Venezuela",
    authors: "Omaira Hokche, Paul E. Berry y Otto Huber (eds.)",
    citation: "Hokche, O., Berry, P. E. & Huber, O. (eds.). (2008). Nuevo Catálogo de la Flora Vascular de Venezuela. Fundación Instituto Botánico de Venezuela Dr. Tobías Lasser, Caracas. 859 pp.",
    info: "Obra de referencia nacional elaborada por especialistas a partir de colecciones de herbarios venezolanos (VEN, MERF, PORT, MY). Aporta distribución revisada por entidad federal y rangos de altitud para las angiospermas registradas hasta 2008."
  },
  "WCVP / POWO (Kew)": {
    shortName: "POWO / WCVP (Kew)",
    fullName: "Plants of the World Online / World Checklist of Vascular Plants (WCVP)",
    authors: "Rafaël Govaerts (ed.) — Royal Botanic Gardens, Kew",
    citation: "Govaerts, R. (ed.). (2026). WCVP: World Checklist of Vascular Plants. Facilitated by the Royal Botanic Gardens, Kew. DOI: 10.34885/egs6-cp24. Disponible en: https://powo.science.kew.org/",
    info: "Estándar taxonómico internacional mantenido por el Real Jardín Botánico de Kew. Unifica los nombres científicos aceptados e incorpora helechos, licófitas, gimnospermas y actualizaciones recientes a escala de país."
  },
  "GBIF (Herbario)": {
    shortName: "GBIF",
    fullName: "Global Biodiversity Information Facility (Especímenes de herbario de Venezuela)",
    authors: "Global Biodiversity Information Facility (GBIF)",
    citation: "GBIF.org (22 November 2026). GBIF Occurrence Download (Tracheophyta — Preserved specimens, Venezuela). DOI: 10.15468/dl.ap459n.",
    info: "Repositorio internacional que integra especímenes de herbario digitalizados y georreferenciados en instituciones de todo el mundo. Complementa los registros por entidad federal, los rangos de elevación y novedades recientes."
  },
  "PteridoPortal (Herbario)": {
    shortName: "PteridoPortal",
    fullName: "PteridoPortal — Consorcio de Colecciones Pteridológicas",
    authors: "Pteridological Collections Consortium (Symbiota)",
    citation: "PteridoPortal (2026). Pteridological Collections Consortium — Occurrence dataset for Venezuela. Disponible en: https://www.pteridoportal.org/",
    info: "Portal colaborativo especializado en colecciones de herbario de helechos y licófitas (pteridófitas). Aporta registros documentados con distribución por entidad federal y cotas altitudinales para este grupo en Venezuela."
  }
};

function getSourceMeta(fname) {
  if (SOURCE_CATALOG_META[fname]) return SOURCE_CATALOG_META[fname];
  const up = String(fname || "").toUpperCase();
  if (up.includes("PTERIDO")) return SOURCE_CATALOG_META["PteridoPortal (Herbario)"];
  if (up.includes("GBIF")) return SOURCE_CATALOG_META["GBIF (Herbario)"];
  if (up.includes("WCVP") || up.includes("POWO")) return SOURCE_CATALOG_META["WCVP / POWO (Kew)"];
  if (up.includes("CATÁLOGO") || up.includes("CATALOGO") || up.includes("HOKCHE")) return SOURCE_CATALOG_META["Nuevo Catálogo (2008)"];
  return {
    shortName: fname,
    fullName: fname,
    authors: "",
    citation: "Obra integrada desde la pestaña Catálogos Regionales (ver referencia completa en esa sección).",
    info: "Inventario regional o monografía especializada integrada desde la pestaña Catálogos Regionales y estandarizada con POWO/WCVP."
  };
}

function getSourceShortName(fname) {
  return getSourceMeta(fname).shortName;
}

const DEFAULT_THREAT_CATS = ["EX", "EW", "ER", "CR", "EN", "VU"];
const ALL_EVAL_CATS = ["EX", "EW", "ER", "CR", "EN", "VU", "NT", "LC", "DD"];

// Altitud mínima aproximada por entidad federal (m s.n.m.) para acotar el gradiente
const ESTADOS_MIN_ALT = {
  AM: 50, AN: 0, AP: 50, AR: 0, BA: 50, BO: 0, CA: 0, CO: 50,
  DA: 0, DE: 0, DF: 0, FA: 0, GU: 50, LA: 200, ME: 0, MI: 0,
  MO: 0, NE: 0, PO: 50, SU: 0, TA: 50, TR: 0, YA: 0, ZU: 0
};

const STATIC_INFO_POPOVERS = {
  biogeo: {
    title: "Criterio del Estatus Biogeográfico",
    body: `
      <p>La clasificación biogeográfica se construyó tomando como referencia principal la distribución mundial oficial de <strong>Royal Botanic Gardens, Kew (POWO / WCVP)</strong>, contrastada con el <em>Nuevo Catálogo de la Flora Vascular de Venezuela (2008)</em> y el <em>Libro Rojo de la Flora Venezolana (2020)</em>:</p>
      <p><strong>• Endémica de Venezuela:</strong> registrada exclusivamente en Venezuela. Si POWO/WCVP documenta presencia nativa fuera del país, prevalece el criterio de Kew y pasa a nativa no endémica.</p>
      <p><strong>• Nativa (No Endémica):</strong> originaria de Venezuela y presente de forma natural en otros países según POWO/WCVP.</p>
      <p><strong>• Introducida / Naturalizada:</strong> especie foránea establecida de manera espontánea en el país según POWO/WCVP.</p>
      <p><strong>• Cultivada:</strong> registrada únicamente bajo cultivo u ornato (desactivada por defecto en la vista de flora silvestre).</p>
    `
  },
  "no-state": {
    title: "Especies sin distribución estadal registrada",
    body: `
      <p>Corresponden a plantas vasculares cuya presencia está confirmada para Venezuela a escala de país (principalmente a través de <strong>POWO / WCVP de Kew</strong>), pero que todavía no cuentan con registros de herbario o catálogos integrados que precisen en qué entidad federal (estado) específico se encuentran.</p>
      <p>Puedes desmarcar esta casilla si deseas visualizar únicamente las especies con entidad federal confirmada.</p>
    `
  },
  "cons-lr": {
    title: "Libro Rojo de la Flora Venezolana (2.ª edición)",
    body: `
      <p><strong>Editores:</strong> Alejandra Huérfano, Irene Fedón y Julián Mostacero (eds.)</p>
      <div class="info-popover-cite"><strong>Cómo citar:</strong><br/>Huérfano, A., Fedón, I. &amp; Mostacero, J. (eds.). (2020). <em>Libro Rojo de la Flora Venezolana. Segunda edición</em>. Instituto Experimental Jardín Botánico Dr. Tobías Lasser (UCV) y Ministerio del Poder Popular para el Ecosocialismo, Caracas. ISBN: 978-980-18-1409-2.</div>
    `
  },
  "cons-iucn": {
    title: "The IUCN Red List of Threatened Species",
    body: `
      <p><strong>Institución:</strong> Unión Internacional para la Conservación de la Naturaleza (UICN / IUCN)</p>
      <div class="info-popover-cite"><strong>Cómo citar:</strong><br/>IUCN. (2026). <em>The IUCN Red List of Threatened Species</em>. Dataset oficial en GBIF (DOI: 10.15468/0qnb58). Disponible en: https://www.iucnredlist.org/</div>
    `
  }
};

function escapeAttr(str) {
  return String(str || "")
    .replaceAll("&", "&amp;")
    .replaceAll('"', "&quot;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function getInfoPopoverContent(key) {
  if (STATIC_INFO_POPOVERS[key]) return STATIC_INFO_POPOVERS[key];
  if (key && key.startsWith("src-") && RAW_META && RAW_META.fuentes) {
    const idx = Number(key.slice(4));
    const fname = RAW_META.fuentes[idx];
    if (fname) {
      const m = getSourceMeta(fname);
      return {
        title: m.fullName,
        body: `
          ${m.authors ? `<p><strong>Autor(es) / Institución:</strong> ${m.authors}</p>` : ""}
          <div class="info-popover-cite"><strong>Cómo citar:</strong><br/>${m.citation}</div>
        `
      };
    }
  }
  return null;
}

function showInfoPopover(anchorBtn, key) {
  const pop = document.getElementById("info-popover");
  const titleEl = document.getElementById("info-popover-title");
  const bodyEl = document.getElementById("info-popover-body");
  if (!pop || !titleEl || !bodyEl) return;

  if (!pop.classList.contains("hidden") && pop.dataset.activeKey === key) {
    pop.classList.add("hidden");
    pop.dataset.activeKey = "";
    return;
  }

  const content = getInfoPopoverContent(key);
  if (!content) return;

  titleEl.textContent = content.title;
  bodyEl.innerHTML = content.body;
  pop.dataset.activeKey = key;
  pop.classList.remove("hidden");

  const rect = anchorBtn.getBoundingClientRect();
  const popW = pop.offsetWidth || 330;
  const popH = pop.offsetHeight || 160;
  let left = rect.right + 10;
  if (left + popW > window.innerWidth - 12) {
    left = Math.max(12, rect.left - popW - 10);
  }
  let top = rect.top - 8;
  if (top + popH > window.innerHeight - 12) {
    top = Math.max(12, window.innerHeight - popH - 12);
  }
  pop.style.left = `${Math.round(left)}px`;
  pop.style.top = `${Math.round(top)}px`;
}""",
        "SOURCE_CATALOG_META and popovers",
    )

    # 2. Actualizar state inicial (thSpecificCats y altBoundMin/altBoundMax)
    js = must_replace(
        js,
        """  threatMode: "all", // 'all' | 'threatened' | 'evaluated'
  thLr: true,
  thIucn: true,
  thCombine: "union",
  thSpecificCats: new Set(),

  selectedStates: new Set(Object.keys(ESTADOS_META)),
  includeNoState: true,

  altMin: 0,
  altMax: 5000,
  includeNoAlt: true,""",
        """  threatMode: "all", // 'all' | 'threatened'
  thLr: true,
  thIucn: true,
  thCombine: "union",
  thSpecificCats: new Set(DEFAULT_THREAT_CATS),

  selectedStates: new Set(Object.keys(ESTADOS_META)),
  includeNoState: true,

  altBoundMin: 0,
  altBoundMax: 5000,
  altMin: 0,
  altMax: 5000,
  includeNoAlt: true,""",
        "state init",
    )

    # 3. Nombres resumidos en etiquetas de fuentes + helpers de altitud por estado / discrepancias
    js = must_replace(
        js,
        """function renderSourceTagsHTML(srcIdxs) {
  if (!RAW_META || !RAW_META.fuentes || !srcIdxs || !srcIdxs.length) return "—";
  return srcIdxs.map((idx) => `<span class="source-tag">${RAW_META.fuentes[idx] || ""}</span>`).join("");
}

function getSourceNamesText(srcIdxs) {
  if (!RAW_META || !RAW_META.fuentes || !srcIdxs || !srcIdxs.length) return "";
  return srcIdxs.map((idx) => RAW_META.fuentes[idx] || "").filter(Boolean).join(" | ");
}""",
        """function renderSourceTagsHTML(srcIdxs) {
  if (!RAW_META || !RAW_META.fuentes || !srcIdxs || !srcIdxs.length) return "—";
  return srcIdxs.map((idx) => `<span class="source-tag">${getSourceShortName(RAW_META.fuentes[idx] || "")}</span>`).join("");
}

function getSourceNamesText(srcIdxs) {
  if (!RAW_META || !RAW_META.fuentes || !srcIdxs || !srcIdxs.length) return "";
  return srcIdxs.map((idx) => getSourceShortName(RAW_META.fuentes[idx] || "")).filter(Boolean).join(" | ");
}

function getStateElevationBounds(sig) {
  const min = ESTADOS_MIN_ALT[sig] ?? 0;
  const max = ESTADOS_META[sig]?.max_alt ?? 5000;
  return { min, max };
}

function getAltitudeStateDiscrepancy(sp) {
  if (sp.altMin === null && sp.altMax === null) return null;
  if (!sp.states || sp.states.length === 0) return null;

  const isFilteredByState = state.selectedStates.size > 0 && state.selectedStates.size < 24;
  const targetStates = isFilteredByState
    ? sp.states.filter((s) => state.selectedStates.has(s))
    : sp.states;
  if (targetStates.length === 0) return null;

  let stMin = Infinity;
  let stMax = -Infinity;
  for (const sig of targetStates) {
    const b = getStateElevationBounds(sig);
    if (b.min < stMin) stMin = b.min;
    if (b.max > stMax) stMax = b.max;
  }
  if (!isFinite(stMin) || !isFinite(stMax)) return null;

  const totallyOutside =
    (sp.altMin !== null && sp.altMin > stMax) ||
    (sp.altMax !== null && sp.altMax < stMin);
  const exceedsRange =
    (sp.altMax !== null && sp.altMax > stMax) ||
    (sp.altMin !== null && sp.altMin < stMin);

  if (!totallyOutside && !(isFilteredByState && exceedsRange)) return null;

  const altSrcs = (sp.srcIdxs || [])
    .map((idx) => RAW_META?.fuentes?.[idx] || "")
    .filter((n) => n && !n.toUpperCase().includes("WCVP"))
    .map((n) => getSourceShortName(n));
  const refTxt = altSrcs.length ? [...new Set(altSrcs)].join(" / ") : getSourceNamesText(sp.srcIdxs);
  const altTxt = formatAltitudeText(sp);
  const stNames = targetStates.map((s) => ESTADOS_META[s]?.nombre || s);
  const statePhrase =
    stNames.length === 1
      ? `del estado ${stNames[0]}`
      : `de las entidades seleccionadas (${stNames.join(", ")})`;

  if (totallyOutside) {
    return `El registro de altura (${altTxt}) corresponde a lo reportado en ${refTxt}, pero no corresponde al rango de alturas ${statePhrase} (${fmtNum(stMin)}–${fmtNum(stMax)} m s.n.m.).`;
  }
  return `El registro de altura (${altTxt}) corresponde al rango reportado en ${refTxt}, pero excede el rango de alturas ${statePhrase} (${fmtNum(stMin)}–${fmtNum(stMax)} m s.n.m.).`;
}""",
        "source tags and altitude discrepancy helper",
    )

    # 4. Lista de fuentes y bloque informativo neutro en initSidebarUI()
    js = must_replace(
        js,
        """  const srcContainer = document.getElementById("sources-checklist");
  if (srcContainer) {
    srcContainer.innerHTML = RAW_META.fuentes.map((fname, idx) => {
      const n = getSourceNote(fname);
      const tip = `Pro: ${n.pro} | Contra: ${n.con}`.replaceAll('"', "&quot;");
      return `
      <label class="check-item">
        <input type="checkbox" class="chk-source" value="${idx}" checked />
        <span>${fname} (${fmtNum(srcCounts[idx])})</span>
        <i class="source-info-dot" title="${tip}">i</i>
      </label>
    `;
    }).join("");
  }

  const srcNotesBody = document.getElementById("sources-notes-body");
  if (srcNotesBody) {
    const notesHTML = RAW_META.fuentes.map((fname) => {
      const n = getSourceNote(fname);
      return `
        <div class="source-note-item">
          <strong>${fname}</strong>
          <div><span class="source-pro"><strong>+ Pro:</strong></span> ${n.pro}</div>
          <div><span class="source-con"><strong>− Contra:</strong></span> ${n.con}</div>
        </div>
      `;
    }).join("");
    const extraNote = `<div class="source-note-item" style="color:#64748b;font-size:10.5px;">El Libro Rojo de la Flora Venezolana (2020) y la IUCN Red List operan como capas de conservación sobre las especies respaldadas por estos catálogos.${RAW_META.gbif_neotropical_filter ? " Las especies silvestres exclusivas de GBIF pasan por filtro biogeográfico Neotropical (Sudamérica/Caribe en WCVP, sin Galápagos)." : ""}</div>`;
    srcNotesBody.innerHTML = notesHTML + extraNote;
  }""",
        """  const srcContainer = document.getElementById("sources-checklist");
  if (srcContainer) {
    srcContainer.innerHTML = RAW_META.fuentes.map((fname, idx) => {
      const m = getSourceMeta(fname);
      const tip = escapeAttr(`${m.fullName} — Haz clic para ver autoría y cita`);
      return `
      <div class="check-info-row">
        <label class="check-item">
          <input type="checkbox" class="chk-source" value="${idx}" checked />
          <span>${m.shortName} (${fmtNum(srcCounts[idx])})</span>
        </label>
        <button type="button" class="source-info-dot info-popover-btn" data-info-key="src-${idx}" aria-label="Referencia de ${escapeAttr(m.shortName)}" title="${tip}">i</button>
      </div>
    `;
    }).join("");
  }

  const srcNotesBody = document.getElementById("sources-notes-body");
  if (srcNotesBody) {
    srcNotesBody.innerHTML = RAW_META.fuentes.map((fname) => {
      const m = getSourceMeta(fname);
      return `
        <div class="source-note-item">
          <strong>${m.shortName} — ${m.fullName}</strong>
          <div>${m.info}</div>
        </div>
      `;
    }).join("");
  }""",
        "sidebar sources list and neutral info notes",
    )

    # 5. renderThreatCategoryPills: siempre 9 categorías, NT/LC/DD desmarcadas por defecto
    js = must_replace(
        js,
        """function renderThreatCategoryPills() {
  const container = document.getElementById("threat-cat-pills");
  if (!container) return;
  const cats = state.threatMode === "evaluated"
    ? ["EX", "EW", "ER", "CR", "EN", "VU", "NT", "LC", "DD"]
    : ["EX", "EW", "ER", "CR", "EN", "VU"];

  container.innerHTML = cats.map((c) => {
    const active = state.thSpecificCats.has(c) ? "active" : "";
    return `<button type="button" class="cat-toggle-btn ${active}" data-cat="${c}">${c}</button>`;
  }).join("");""",
        """function renderThreatCategoryPills() {
  const container = document.getElementById("threat-cat-pills");
  if (!container) return;
  const cats = ALL_EVAL_CATS;

  container.innerHTML = cats.map((c) => {
    const active = state.thSpecificCats.has(c) ? "active" : "";
    const info = CATEGORIAS_INFO[c];
    const tip = info ? escapeAttr(`${info.label}: ${info.desc}`) : c;
    return `<button type="button" class="cat-toggle-btn ${active}" data-cat="${c}" title="${tip}">${c}</button>`;
  }).join("");""",
        "renderThreatCategoryPills",
    )

    # 6. Eventos de Categorías de Protección (2 opciones) y Popovers (i)
    js = must_replace(
        js,
        """  // Categorías de protección
  document.querySelectorAll("input[name='threat']").forEach((r) => {
    r.addEventListener("change", (e) => {
      state.threatMode = e.target.value;
      state.thSpecificCats.clear();
      const panel = document.getElementById("threat-sources-panel");
      panel.classList.toggle("hidden", state.threatMode === "all");
      const titleEl = document.getElementById("threat-panel-title");
      titleEl.textContent = state.threatMode === "threatened"
        ? "Selecciona según qué fuente(s) considerar la amenaza (EX, EW, ER, CR, EN, VU):"
        : "Selecciona según qué fuente(s) considerar la evaluación:";
      renderThreatCategoryPills();
      state.currentPage = 1;
      applyFiltersAndRender();
    });
  });""",
        """  // Popovers de información (i)
  document.addEventListener("click", (e) => {
    const btn = e.target.closest(".info-popover-btn");
    if (btn) {
      e.preventDefault();
      e.stopPropagation();
      showInfoPopover(btn, btn.dataset.infoKey);
      return;
    }
    const pop = document.getElementById("info-popover");
    if (pop && !pop.classList.contains("hidden")) {
      if (e.target.closest("#info-popover-close") || !e.target.closest("#info-popover")) {
        pop.classList.add("hidden");
        pop.dataset.activeKey = "";
      }
    }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      const pop = document.getElementById("info-popover");
      if (pop) {
        pop.classList.add("hidden");
        pop.dataset.activeKey = "";
      }
    }
  });

  // Categorías de protección (2 niveles: Todas las especies / Especies amenazadas + categorías opcionales)
  document.querySelectorAll("input[name='threat']").forEach((r) => {
    r.addEventListener("change", (e) => {
      state.threatMode = e.target.value;
      const panel = document.getElementById("threat-sources-panel");
      panel.classList.toggle("hidden", state.threatMode === "all");
      if (state.threatMode === "threatened") {
        state.thSpecificCats = new Set(DEFAULT_THREAT_CATS);
        renderThreatCategoryPills();
      }
      state.currentPage = 1;
      applyFiltersAndRender();
    });
  });""",
        "threat events and popover listeners",
    )

    # 7. Geografía + sincronización automática del slider dual de altitud
    js = must_replace(
        js,
        """  // Geografía y estados
  document.getElementById("select-region").addEventListener("change", (e) => {
    const reg = e.target.value;
    state.selectedStates.clear();
    Object.entries(ESTADOS_META).forEach(([sig, info]) => {
      if (reg === "ALL" || info.region === reg) {
        state.selectedStates.add(sig);
      }
    });
    syncStatesCheckboxes();
    state.currentPage = 1;
    applyFiltersAndRender();
  });

  document.getElementById("btn-states-all").addEventListener("click", () => {
    Object.keys(ESTADOS_META).forEach((s) => state.selectedStates.add(s));
    syncStatesCheckboxes();
    state.currentPage = 1;
    applyFiltersAndRender();
  });

  document.getElementById("btn-states-none").addEventListener("click", () => {
    state.selectedStates.clear();
    syncStatesCheckboxes();
    state.currentPage = 1;
    applyFiltersAndRender();
  });

  document.getElementById("states-checklist").addEventListener("change", (e) => {
    if (e.target.classList.contains("chk-state")) {
      const sig = e.target.value;
      if (e.target.checked) state.selectedStates.add(sig);
      else state.selectedStates.delete(sig);
      updateStatesCountLabel();
      state.currentPage = 1;
      applyFiltersAndRender();
    }
  });

  document.getElementById("chk-include-no-state").addEventListener("change", (e) => {
    state.includeNoState = e.target.checked;
    state.currentPage = 1;
    applyFiltersAndRender();
  });

  // Altitud
  const rMin = document.getElementById("range-alt-min");
  const rMax = document.getElementById("range-alt-max");

  const applyAltitudeSliderValues = () => {
    let v1 = Number(rMin.value);
    let v2 = Number(rMax.value);
    if (v1 > v2) [v1, v2] = [v2, v1];
    state.altMin = v1;
    state.altMax = v2;
    document.getElementById("alt-min-val").textContent = fmtNum(v1);
    document.getElementById("alt-max-val").textContent = fmtNum(v2);

    if (state.mapLayerMode === "states" && (v1 > 0 || v2 < 5000)) {
      state.mapLayerMode = "hybrid";
      const layerSel = document.getElementById("map-layer-mode");
      if (layerSel) layerSel.value = "hybrid";
    }
  };

  const onAltInput = () => {
    applyAltitudeSliderValues();
    if (mapManager) {
      mapManager.updateAltitudeFilterFast(
        state.altMin,
        state.altMax,
        Array.from(state.selectedStates),
        state.mapLayerMode
      );
    }
    clearTimeout(altDebounceTimer);
    altDebounceTimer = setTimeout(() => {
      state.currentPage = 1;
      applyFiltersAndRender({ skipCamera: true });
    }, 100);
  };

  const onAltChange = () => {
    clearTimeout(altDebounceTimer);
    applyAltitudeSliderValues();
    state.currentPage = 1;
    applyFiltersAndRender({ skipCamera: false });
  };

  rMin.addEventListener("input", onAltInput);
  rMax.addEventListener("input", onAltInput);
  rMin.addEventListener("change", onAltChange);
  rMax.addEventListener("change", onAltChange);""",
        """  // Geografía y entidades federales
  document.getElementById("select-region").addEventListener("change", (e) => {
    const reg = e.target.value;
    state.selectedStates.clear();
    Object.entries(ESTADOS_META).forEach(([sig, info]) => {
      if (reg === "ALL" || info.region === reg) {
        state.selectedStates.add(sig);
      }
    });
    syncStatesCheckboxes();
    syncAltitudeSliderToStates();
    state.currentPage = 1;
    applyFiltersAndRender();
  });

  document.getElementById("btn-states-all").addEventListener("click", () => {
    document.getElementById("select-region").value = "ALL";
    Object.keys(ESTADOS_META).forEach((s) => state.selectedStates.add(s));
    syncStatesCheckboxes();
    syncAltitudeSliderToStates();
    state.currentPage = 1;
    applyFiltersAndRender();
  });

  document.getElementById("btn-states-none").addEventListener("click", () => {
    state.selectedStates.clear();
    syncStatesCheckboxes();
    syncAltitudeSliderToStates();
    state.currentPage = 1;
    applyFiltersAndRender();
  });

  document.getElementById("states-checklist").addEventListener("change", (e) => {
    if (e.target.classList.contains("chk-state")) {
      const sig = e.target.value;
      if (e.target.checked) state.selectedStates.add(sig);
      else state.selectedStates.delete(sig);
      updateStatesCountLabel();
      syncAltitudeSliderToStates();
      state.currentPage = 1;
      applyFiltersAndRender();
    }
  });

  document.getElementById("chk-include-no-state").addEventListener("change", (e) => {
    state.includeNoState = e.target.checked;
    state.currentPage = 1;
    applyFiltersAndRender();
  });

  // Altitud (barra única con dos controles)
  const rMin = document.getElementById("range-alt-min");
  const rMax = document.getElementById("range-alt-max");

  const applyAltitudeSliderValues = (movedId = null) => {
    let v1 = Number(rMin.value);
    let v2 = Number(rMax.value);
    if (v1 > v2) {
      if (movedId === "range-alt-min") {
        v1 = v2;
        rMin.value = v1;
      } else {
        v2 = v1;
        rMax.value = v2;
      }
    }
    state.altMin = v1;
    state.altMax = v2;
    document.getElementById("alt-min-val").textContent = fmtNum(v1);
    document.getElementById("alt-max-val").textContent = fmtNum(v2);
    updateDualRangeTrackVisual();

    if (state.mapLayerMode === "states" && (v1 > state.altBoundMin || v2 < state.altBoundMax)) {
      state.mapLayerMode = "hybrid";
      const layerSel = document.getElementById("map-layer-mode");
      if (layerSel) layerSel.value = "hybrid";
    }
  };

  const onAltInput = (e) => {
    applyAltitudeSliderValues(e.target.id);
    if (mapManager) {
      mapManager.updateAltitudeFilterFast(
        state.altMin,
        state.altMax,
        Array.from(state.selectedStates),
        state.mapLayerMode
      );
    }
    clearTimeout(altDebounceTimer);
    altDebounceTimer = setTimeout(() => {
      state.currentPage = 1;
      applyFiltersAndRender({ skipCamera: true });
    }, 100);
  };

  const onAltChange = (e) => {
    clearTimeout(altDebounceTimer);
    applyAltitudeSliderValues(e.target.id);
    state.currentPage = 1;
    applyFiltersAndRender({ skipCamera: false });
  };

  rMin.addEventListener("input", onAltInput);
  rMax.addEventListener("input", onAltInput);
  rMin.addEventListener("change", onAltChange);
  rMax.addEventListener("change", onAltChange);
  updateDualRangeTrackVisual();""",
        "states and dual altitude slider",
    )

    # 8. Actualizar título de PNG exportado, btn-reset-filters y helpers del slider dual
    js = must_replace(
        js,
        '        title: `Flora Vascular de Venezuela — ${taxonTxt}`,',
        '        title: `Catálogo Integrado de la Flora Vascular de Venezuela — ${taxonTxt}`,',
        "png title",
    )

    js = must_replace(
        js,
        """    state.threatMode = "all";
    state.thSpecificCats.clear();
    document.querySelector("input[name='threat'][value='all']").checked = true;
    document.getElementById("threat-sources-panel").classList.add("hidden");

    document.getElementById("select-region").value = "ALL";
    Object.keys(ESTADOS_META).forEach((s) => state.selectedStates.add(s));
    syncStatesCheckboxes();
    state.includeNoState = true;
    document.getElementById("chk-include-no-state").checked = true;

    state.altMin = 0;
    state.altMax = 5000;
    rMin.value = 0;
    rMax.value = 5000;
    document.getElementById("alt-min-val").textContent = "0";
    document.getElementById("alt-max-val").textContent = "5.000";
    state.includeNoAlt = true;
    document.getElementById("chk-include-no-alt").checked = true;""",
        """    state.threatMode = "all";
    state.thLr = true;
    state.thIucn = true;
    state.thCombine = "union";
    state.thSpecificCats = new Set(DEFAULT_THREAT_CATS);
    document.querySelector("input[name='threat'][value='all']").checked = true;
    document.getElementById("chk-th-lr").checked = true;
    document.getElementById("chk-th-iucn").checked = true;
    const thUnionRadio = document.querySelector("input[name='th-mode'][value='union']");
    if (thUnionRadio) thUnionRadio.checked = true;
    document.getElementById("threat-mode-wrap").classList.remove("hidden");
    document.getElementById("threat-sources-panel").classList.add("hidden");
    renderThreatCategoryPills();

    document.getElementById("select-region").value = "ALL";
    Object.keys(ESTADOS_META).forEach((s) => state.selectedStates.add(s));
    syncStatesCheckboxes();
    state.includeNoState = true;
    document.getElementById("chk-include-no-state").checked = true;

    syncAltitudeSliderToStates();
    state.includeNoAlt = true;
    document.getElementById("chk-include-no-alt").checked = true;""",
        "reset filters",
    )

    js = must_replace(
        js,
        """function updateStatesCountLabel() {
  document.getElementById("states-count-label").textContent = `${state.selectedStates.size} estados seleccionados`;
}""",
        """function updateStatesCountLabel() {
  const n = state.selectedStates.size;
  document.getElementById("states-count-label").textContent =
    n === 1 ? "1 entidad federal seleccionada" : `${n} entidades federales seleccionadas`;
}

function updateDualRangeTrackVisual() {
  const rMin = document.getElementById("range-alt-min");
  const rMax = document.getElementById("range-alt-max");
  const fill = document.getElementById("alt-range-fill");
  if (!rMin || !rMax || !fill) return;
  const bMin = Number(rMin.min);
  const bMax = Number(rMin.max);
  const span = Math.max(1, bMax - bMin);
  const leftPct = ((Number(rMin.value) - bMin) / span) * 100;
  const rightPct = ((Number(rMax.value) - bMin) / span) * 100;
  fill.style.left = `${Math.max(0, Math.min(100, leftPct))}%`;
  fill.style.width = `${Math.max(0, Math.min(100, rightPct - leftPct))}%`;
  rMin.style.zIndex = Number(rMin.value) >= bMax - Number(rMin.step || 50) ? "4" : "3";
  rMax.style.zIndex = "3";
}

function syncAltitudeSliderToStates() {
  const rMin = document.getElementById("range-alt-min");
  const rMax = document.getElementById("range-alt-max");
  const noteEl = document.getElementById("alt-state-auto-note");
  if (!rMin || !rMax) return;

  const sel = Array.from(state.selectedStates);
  let sliderMin = 0;
  let sliderMax = 5000;
  let realMin = 0;
  let realMax = 5000;

  if (sel.length > 0 && sel.length < 24) {
    realMin = Math.min(...sel.map((s) => getStateElevationBounds(s).min));
    realMax = Math.max(...sel.map((s) => getStateElevationBounds(s).max));
    sliderMin = Math.floor(realMin / 50) * 50;
    sliderMax = Math.min(5000, Math.ceil(realMax / 50) * 50);
    if (sliderMax <= sliderMin) sliderMax = Math.min(5000, sliderMin + 50);
  }

  state.altBoundMin = sliderMin;
  state.altBoundMax = sliderMax;
  state.altMin = sliderMin;
  state.altMax = sliderMax;

  rMin.min = String(sliderMin);
  rMin.max = String(sliderMax);
  rMin.value = String(sliderMin);
  rMax.min = String(sliderMin);
  rMax.max = String(sliderMax);
  rMax.value = String(sliderMax);

  document.getElementById("alt-min-val").textContent = fmtNum(sliderMin);
  document.getElementById("alt-max-val").textContent = fmtNum(sliderMax);
  const bMinLbl = document.getElementById("alt-bound-min-lbl");
  const bMaxLbl = document.getElementById("alt-bound-max-lbl");
  if (bMinLbl) bMinLbl.textContent = `${fmtNum(sliderMin)} m`;
  if (bMaxLbl) bMaxLbl.textContent = `${fmtNum(sliderMax)} m`;

  if (noteEl) {
    if (sel.length === 1) {
      const stName = ESTADOS_META[sel[0]]?.nombre || sel[0];
      noteEl.textContent = `Rango ajustado al relieve de ${stName} (${fmtNum(realMin)}–${fmtNum(realMax)} m s.n.m.).`;
      noteEl.classList.remove("hidden");
    } else if (sel.length > 1 && sel.length < 24) {
      noteEl.textContent = `Rango ajustado a las ${sel.length} entidades seleccionadas (${fmtNum(realMin)}–${fmtNum(realMax)} m s.n.m.).`;
      noteEl.classList.remove("hidden");
    } else {
      noteEl.textContent = "";
      noteEl.classList.add("hidden");
    }
  }
  updateDualRangeTrackVisual();
}""",
        "state count label and dual slider helpers",
    )

    # 9. Motor de filtrado: Categorías de Protección (2 modos) y Altitud
    js = must_replace(
        js,
        """  const allStatesSelected = state.selectedStates.size === 24;
  const fullAltRange = state.altMin === 0 && state.altMax === 5000 && state.includeNoAlt;
  const allSourcesSelected = state.selectedSources.size === RAW_META.fuentes.length;""",
        """  const allStatesSelected = state.selectedStates.size === 24;
  const altAtStateBounds = state.altMin === state.altBoundMin && state.altMax === state.altBoundMax;
  const allSourcesSelected = state.selectedSources.size === RAW_META.fuentes.length;""",
        "filter range flags",
    )

    js = must_replace(
        js,
        """    // 3. Conservación / Amenazas
    if (state.threatMode === "threatened") {
      if (!isThreatenedUnderActiveSource(sp)) return false;
      if (state.thSpecificCats.size > 0) {
        const matchLr = state.thLr && state.thSpecificCats.has(sp.lrCode);
        const matchIu = state.thIucn && state.thSpecificCats.has(sp.iuCode);
        if (!matchLr && !matchIu) return false;
      }
    } else if (state.threatMode === "evaluated") {
      const evLr = state.thLr && sp.lrEvaluated;
      const evIu = state.thIucn && sp.iuEvaluated;
      if (!evLr && !evIu) return false;
      if (state.thSpecificCats.size > 0) {
        const matchLr = state.thLr && state.thSpecificCats.has(sp.lrCode);
        const matchIu = state.thIucn && state.thSpecificCats.has(sp.iuCode);
        if (!matchLr && !matchIu) return false;
      }
    }""",
        """    // 3. Conservación / Amenazas (EX, EW, ER, CR, EN, VU activas por defecto; NT, LC, DD opcionales)
    if (state.threatMode === "threatened") {
      if (state.thSpecificCats.size === 0) return false;
      const matchLr = state.thLr && state.thSpecificCats.has(sp.lrCode);
      const matchIu = state.thIucn && state.thSpecificCats.has(sp.iuCode);
      if (state.thLr && state.thIucn) {
        if (state.thCombine === "strict") {
          if (!(matchLr && matchIu)) return false;
        } else {
          if (!(matchLr || matchIu)) return false;
        }
      } else if (state.thLr) {
        if (!matchLr) return false;
      } else if (state.thIucn) {
        if (!matchIu) return false;
      } else {
        return false;
      }
    }""",
        "protection filter logic",
    )

    js = must_replace(
        js,
        """    // 5. Altitud (sin inventar datos para especies sin cota altitudinal)
    if (!fullAltRange) {
      const hasMin = sp.altMin !== null;
      const hasMax = sp.altMax !== null;
      if (!hasMin && !hasMax) {
        if (!state.includeNoAlt) return false;
      } else if (hasMin && hasMax) {
        if (sp.altMax < state.altMin || sp.altMin > state.altMax) return false;
      } else if (hasMax) {
        if (sp.altMax < state.altMin || sp.altMax > state.altMax) return false;
      } else if (hasMin) {
        if (sp.altMin < state.altMin || sp.altMin > state.altMax) return false;
      }
    }""",
        """    // 5. Altitud (si el slider está en el rango completo automático del estado, conserva especies con discrepancia para mostrar la nota)
    if (!altAtStateBounds) {
      const hasMin = sp.altMin !== null;
      const hasMax = sp.altMax !== null;
      if (!hasMin && !hasMax) {
        if (!state.includeNoAlt) return false;
      } else if (hasMin && hasMax) {
        if (sp.altMax < state.altMin || sp.altMin > state.altMax) return false;
      } else if (hasMax) {
        if (sp.altMax < state.altMin || sp.altMax > state.altMax) return false;
      } else if (hasMin) {
        if (sp.altMin < state.altMin || sp.altMin > state.altMax) return false;
      }
    } else if (!state.includeNoAlt) {
      if (sp.altMin === null && sp.altMax === null) return false;
    }""",
        "altitude filter logic",
    )

    js = must_replace(
        js,
        """  const isAltitudeFocused = state.altMin > 0 || state.altMax < 5000 || Boolean(state.taxonFilter);
  const allowEmptyFallback = !state.taxonFilter && (state.altMin > 0 || state.altMax < 5000);""",
        """  const isAltitudeFocused = state.altMin > state.altBoundMin || state.altMax < state.altBoundMax || Boolean(state.taxonFilter);
  const allowEmptyFallback = !state.taxonFilter && (state.altMin > state.altBoundMin || state.altMax < state.altBoundMax);""",
        "updateMapFromState bounds",
    )

    # 10. Nota de discrepancia altitudinal en tabla, tarjetas y Dossier + Entidades Federales
    js = must_replace(
        js,
        """  for (const sp of FILTERED_SPECIES) {
    if (rowsHTML.length >= maxRows) break;
    const estTxt = sp.states.length ? sp.states.join(" ") : "Sin registro";
    const protTxt = `LR: ${sp.lrCode} / IUCN: ${sp.iuCode}`;
    rowsHTML.push(`
      <tr>
        <td>${sp.family}</td>
        <td><strong><em>${sp.name}</em></strong></td>
        <td>${renderSourceTagsHTML(sp.srcIdxs)}</td>
        <td>${formatAltitudeShort(sp)}</td>
        <td>${estTxt}</td>
        <td>${protTxt}</td>
        <td><a href="${getPowoUrl(sp)}" target="_blank" rel="noopener">Ver en POWO</a></td>
      </tr>
    `);
  }""",
        """  for (const sp of FILTERED_SPECIES) {
    if (rowsHTML.length >= maxRows) break;
    const estTxt = sp.states.length ? sp.states.join(" ") : "Sin registro";
    const protTxt = `LR: ${sp.lrCode} / IUCN: ${sp.iuCode}`;
    const altWarn = getAltitudeStateDiscrepancy(sp);
    const altCell = altWarn
      ? `${formatAltitudeShort(sp)} <span class="alt-warn-badge" title="${escapeAttr(altWarn)}">!</span>`
      : formatAltitudeShort(sp);
    rowsHTML.push(`
      <tr>
        <td>${sp.family}</td>
        <td><strong><em>${sp.name}</em></strong></td>
        <td>${renderSourceTagsHTML(sp.srcIdxs)}</td>
        <td>${altCell}</td>
        <td>${estTxt}</td>
        <td>${protTxt}</td>
        <td><a href="${getPowoUrl(sp)}" target="_blank" rel="noopener">Ver en POWO</a></td>
      </tr>
    `);
  }""",
        "table altitude warning badge",
    )

    js = must_replace(
        js,
        """  document.getElementById("title-filtered-states").textContent =
    `Estados con Presencia en el Filtro (${statesWithPresence.length} estados)`;""",
        """  document.getElementById("title-filtered-states").textContent =
    `Entidades Federales con Presencia en el Filtro (${statesWithPresence.length})`;""",
        "states table title",
    )

    js = must_replace(
        js,
        """    const synLine = sp.synonyms.length
      ? `<br/><strong>Sinónimos vinculados (${sp.synonyms.length}):</strong> <em>${sp.synonyms.slice(0, 2).map((s) => s.synName).join("; ")}${sp.synonyms.length > 2 ? "…" : ""}</em>`
      : "";

    return `
      <article class="powo-card">
        <div>
          <span class="badge-family">${sp.family}</span>
          <span class="powo-binomial">${sp.name}</span>
          ${getEndemicBadgeHTML(sp)}
          <div class="card-meta">
            <strong>Forma de vida:</strong> ${sp.habit}<br/>
            <strong>Altitud:</strong> ${altTxt}<br/>
            <strong>Estados:</strong> ${estTxt}<br/>
            <strong>Libro Rojo (2020):</strong> ${lrLabel}<br/>
            <strong>IUCN Red List:</strong> ${iuLabel}<br/>
            <strong>Fuentes:</strong> ${getSourceNamesText(sp.srcIdxs)}${synLine}
          </div>
        </div>""",
        """    const synLine = sp.synonyms.length
      ? `<br/><strong>Sinónimos vinculados (${sp.synonyms.length}):</strong> <em>${sp.synonyms.slice(0, 2).map((s) => s.synName).join("; ")}${sp.synonyms.length > 2 ? "…" : ""}</em>`
      : "";
    const altDiscrepancy = getAltitudeStateDiscrepancy(sp);
    const altDiscrepancyHTML = altDiscrepancy
      ? `<div class="alt-mismatch-note"><strong>Nota altitudinal:</strong> ${altDiscrepancy}</div>`
      : "";

    return `
      <article class="powo-card">
        <div>
          <span class="badge-family">${sp.family}</span>
          <span class="powo-binomial">${sp.name}</span>
          ${getEndemicBadgeHTML(sp)}
          <div class="card-meta">
            <strong>Forma de vida:</strong> ${sp.habit}<br/>
            <strong>Altitud:</strong> ${altTxt}<br/>
            <strong>Entidades federales:</strong> ${estTxt}<br/>
            <strong>Libro Rojo (2020):</strong> ${lrLabel}<br/>
            <strong>IUCN Red List:</strong> ${iuLabel}<br/>
            <strong>Fuentes:</strong> ${getSourceNamesText(sp.srcIdxs)}${synLine}
            ${altDiscrepancyHTML}
          </div>
        </div>""",
        "species card altitude discrepancy note",
    )

    js = must_replace(
        js,
        """            <strong>Forma de Vida:</strong> ${sp.habit}<br/>
            <strong>Rango de Altitud Reportado:</strong> ${altTxt}
            ${vernNote}
          </p>
          <p>
            <strong style="color:#0b3b24;">Distribución por Estados en Venezuela (${stateNames.length}):</strong>
            ${stateNames.length ? stateNames.join(", ") : "Sin distribución estadal detallada registrada"}<br/>
            <strong style="color:#0b3b24;">Regiones Fisiográficas:</strong>
            ${regions.length ? regions.join(", ") : "Sin detalle estadal (escala nacional)"}
          </p>""",
        """            <strong>Forma de Vida:</strong> ${sp.habit}<br/>
            <strong>Rango de Altitud Reportado:</strong> ${altTxt}
            ${getAltitudeStateDiscrepancy(sp) ? `<div class="alt-mismatch-note"><strong>Nota altitudinal:</strong> ${getAltitudeStateDiscrepancy(sp)}</div>` : ""}
            ${vernNote}
          </p>
          <p>
            <strong style="color:#0b3b24;">Distribución por Entidades Federales (${stateNames.length}):</strong>
            ${stateNames.length ? stateNames.join(", ") : "Sin distribución estadal detallada registrada"}<br/>
            <strong style="color:#0b3b24;">Regiones Geográficas (según entidad federal):</strong>
            ${regions.length ? regions.join(", ") : "Sin detalle estadal (escala nacional)"}
          </p>""",
        "dossier altitude discrepancy note and federal entities",
    )

    js = must_replace(
        js,
        """    const sliderNarrowed = state.altMin > 0 || state.altMax < 5000;""",
        """    const sliderNarrowed = state.altMin > state.altBoundMin || state.altMax < state.altBoundMax;""",
        "dossier mini map sliderNarrowed",
    )

    # 11. Actualizar renderizado de fuentes dentro de FloraPortalAPI.applyRegionalMerge
    js = must_replace(
        js,
        """    const srcContainer = document.getElementById("sources-checklist");
    if (srcContainer) {
      srcContainer.innerHTML = RAW_META.fuentes
        .map((fname, idx) => {
          const n = getSourceNote(fname);
          const tip = `Pro: ${n.pro} | Contra: ${n.con}`.replaceAll('"', "&quot;");
          const chk = state.selectedSources.has(idx) ? "checked" : "";
          return `
            <label class="check-item">
              <input type="checkbox" class="chk-source" value="${idx}" ${chk} />
              <span>${fname} (${fmtNum(srcCounts[idx])})</span>
              <i class="source-info-dot" title="${tip}">i</i>
            </label>
          `;
        })
        .join("");
    }""",
        """    const srcContainer = document.getElementById("sources-checklist");
    if (srcContainer) {
      srcContainer.innerHTML = RAW_META.fuentes
        .map((fname, idx) => {
          const m = getSourceMeta(fname);
          const tip = escapeAttr(`${m.fullName} — Haz clic para ver autoría y cita`);
          const chk = state.selectedSources.has(idx) ? "checked" : "";
          return `
            <div class="check-info-row">
              <label class="check-item">
                <input type="checkbox" class="chk-source" value="${idx}" ${chk} />
                <span>${m.shortName} (${fmtNum(srcCounts[idx])})</span>
              </label>
              <button type="button" class="source-info-dot info-popover-btn" data-info-key="src-${idx}" aria-label="Referencia de ${escapeAttr(m.shortName)}" title="${tip}">i</button>
            </div>
          `;
        })
        .join("");
    }
    const srcNotesBody = document.getElementById("sources-notes-body");
    if (srcNotesBody) {
      srcNotesBody.innerHTML = RAW_META.fuentes
        .map((fname) => {
          const m = getSourceMeta(fname);
          return `
            <div class="source-note-item">
              <strong>${m.shortName} — ${m.fullName}</strong>
              <div>${m.info}</div>
            </div>
          `;
        })
        .join("");
    }""",
        "regional merge source checklist and notes",
    )

    APP_PATH.write_text(js, encoding="utf-8")
    print("[OK] docs/js/app.js actualizado")


def main():
    backup_files()
    update_index_html()
    update_styles_css()
    update_app_js()
    print("\nTodas las revisiones se aplicaron correctamente.")
    print("Recarga http://localhost:8000 con Ctrl + Shift + R para ver los cambios.")


if __name__ == "__main__":
    main()