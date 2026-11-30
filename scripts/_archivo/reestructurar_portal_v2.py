# -*- coding: utf-8 -*-
"""
Reestructura la interfaz del portal (v2):
  1. Botones de navegación independientes: oculta sidebar y KPIs del catálogo al abrir
     Catálogos Regionales, Análisis de Área o Referencias.
  2. Elimina estadísticas de la antigua pestaña y la deja solo como «Referencias»
     al final, en formato APA 7.ª ed. homogéneo (incluyendo las obras regionales).
  3. Quita Unidades de Paisaje de la pestaña de inicio (se conserva en Análisis de Área).
  4. Sube «Descripción de las fuentes» arriba de «Otra bibliografía» con icono desplegable.
  5. Convierte «Catálogos Regionales» en una exposición/explorador con reseñas reales y mapa.
  6. Añade buscador + desplegable de Áreas Naturales Protegidas (ANP) en «Análisis de Área».
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML_PATH = ROOT / "docs" / "index.html"
CSS_PATH = ROOT / "docs" / "css" / "style.css"
APP_JS_PATH = ROOT / "docs" / "js" / "app.js"
ANA_JS_PATH = ROOT / "docs" / "js" / "analizador.js"
REG_JS_PATH = ROOT / "docs" / "js" / "regionales.js"


def patch_html():
    txt = HTML_PATH.read_text(encoding="utf-8")

    # 1. Reordenar «Descripción de las fuentes» arriba de «Otra bibliografía» + iconos desplegables
    old_bib_block = re.search(
        r'<details id="other-bib-details"[\s\S]*?</details>\s*<details class="source-notes-details"[\s\S]*?</details>',
        txt,
    )
    if old_bib_block:
        new_bib_block = """<details class="source-notes-details side-dropdown" style="margin-top:8px;">
          <summary class="side-dropdown-summary">
            <span>Descripción de las fuentes</span>
            <span class="dropdown-chevron" aria-hidden="true">▾</span>
          </summary>
          <div id="sources-notes-body" class="source-notes-body"></div>
        </details>

        <details id="other-bib-details" class="other-bib-details side-dropdown">
          <summary class="other-bib-summary side-dropdown-summary">
            <span style="display:inline-flex;align-items:center;gap:6px;">
              <span class="dropdown-chevron" aria-hidden="true">▾</span>
              <span>Otra bibliografía</span>
            </span>
            <span id="other-bib-badge" class="other-bib-badge">0 activas</span>
          </summary>
          <div class="other-bib-body">
            <div class="states-toolbar" style="margin-top:6px;">
              <span id="other-bib-count-label">0 de 0 obras activas</span>
              <div>
                <button type="button" id="btn-other-bib-all" class="link-btn">Todas</button> ·
                <button type="button" id="btn-other-bib-none" class="link-btn">Ninguna</button>
              </div>
            </div>
            <input type="text" id="other-bib-search" class="text-input other-bib-search" placeholder="Buscar obra, autor o estado..." autocomplete="off" />
            <div id="other-bib-checklist" class="checklist-scroll other-bib-checklist"></div>
            <div id="other-bib-status" class="other-bib-status hidden">Integrando obras seleccionadas...</div>
          </div>
        </details>"""
        txt = txt[: old_bib_block.start()] + new_bib_block + txt[old_bib_block.end() :]

    # 2. Eliminar bloque de Unidades de Paisaje de la barra lateral de inicio
    txt = re.sub(
        r'<!-- 7\. Unidades de Paisaje.*?</div>\s*\n\s*(?=<!-- 8\. Gradiente)',
        "",
        txt,
        flags=re.DOTALL,
    )

    # 3. Convertir pestañas en botones independientes arriba y aislar barra de KPIs del catálogo
    old_sticky = re.search(
        r'<!-- BARRA FIJA SUPERIOR DE MÉTRICAS Y PESTAÑAS -->[\s\S]*?</nav>\s*</div>',
        txt,
    )
    if old_sticky:
        new_nav_and_kpis = """<!-- NAVEGACIÓN PRINCIPAL POR BOTONES INDEPENDIENTES -->
      <nav class="main-nav-bar" role="navigation" aria-label="Secciones principales del portal">
        <button type="button" class="tab-btn active" data-tab="tab-catalogo">Explorador de Flora</button>
        <button type="button" class="tab-btn" data-tab="tab-dossier">Dossier Taxonómico</button>
        <button type="button" class="tab-btn" data-tab="tab-conservacion">Conservación y Endemismo</button>
        <button type="button" class="tab-btn" data-tab="tab-regionales">Catálogos Regionales</button>
        <button type="button" class="tab-btn tab-btn-featured" data-tab="tab-analizador">Análisis de Área</button>
        <button type="button" class="tab-btn" data-tab="tab-referencias">Referencias</button>
      </nav>

      <!-- MÉTRICAS DEL CATÁLOGO (SOLO VISIBLES EN VISTAS DEL CATÁLOGO PRINCIPAL) -->
      <div id="catalog-metrics-bar" class="sticky-top-shell">
        <section class="metrics-grid metrics-grid-compact">
          <div class="metric-card">
            <div class="metric-title">Especies Válidas</div>
            <div class="metric-value" id="metric-species">0</div>
            <div class="metric-sub" id="metric-species-sub">0% válidas</div>
          </div>
          <div class="metric-card">
            <div class="metric-title">Familias</div>
            <div class="metric-value" id="metric-families">0</div>
            <div class="metric-sub" id="metric-families-sub">de 0 totales</div>
          </div>
          <div class="metric-card">
            <div class="metric-title">Géneros</div>
            <div class="metric-value" id="metric-genera">0</div>
            <div class="metric-sub" id="metric-genera-sub">de 0 totales</div>
          </div>
          <div class="metric-card">
            <div class="metric-title">Endémicas</div>
            <div class="metric-value" id="metric-endemic">0</div>
            <div class="metric-sub" id="metric-endemic-sub">Cat: 0 · LR: 0 · POWO: 0</div>
          </div>
          <div class="metric-card">
            <div class="metric-title">Amenazadas</div>
            <div class="metric-value" id="metric-threat">0</div>
            <div class="metric-sub" id="metric-threat-sub">LR: 0 · IUCN: 0</div>
          </div>
        </section>
      </div>"""
        txt = txt[: old_sticky.start()] + new_nav_and_kpis + txt[old_sticky.end() :]

    # 4. Reemplazar #tab-stats por #tab-referencias (solo referencias APA 7.ª ed., sin estadísticas)
    old_stats = re.search(
        r'<!-- =+ -->\s*<!-- PESTAÑA 4: ESTADÍSTICAS[\s\S]*?</section>',
        txt,
    )
    if old_stats:
        new_refs = """<!-- ============================================================== -->
      <!-- PESTAÑA FINAL: REFERENCIAS BIBLIOGRÁFICAS Y CARTOGRÁFICAS      -->
      <!-- ============================================================== -->
      <section id="tab-referencias" class="tab-panel">
        <div class="section-header-row">
          <div>
            <h2>Referencias Bibliográficas y Fuentes Cartográficas</h2>
            <p class="muted-text">Listado consolidado y estandarizado en formato APA (7.ª edición) de todas las fuentes taxonómicas, de conservación, cartográficas y regionales integradas en este portal.</p>
          </div>
        </div>

        <div class="panel-card ref-section-card">
          <h3>1. Catálogos Nacionales, Estándares Taxonómicos y Conservación</h3>
          <ol class="ref-apa-list">
            <li>GBIF.org. (2026). <em>GBIF Occurrence Download (Tracheophyta — Preserved specimens, Venezuela)</em>. Global Biodiversity Information Facility. <a href="https://doi.org/10.15468/dl.ap459n" target="_blank" rel="noopener">https://doi.org/10.15468/dl.ap459n</a></li>
            <li>Govaerts, R. (Ed.). (2026). <em>WCVP: World Checklist of Vascular Plants</em>. Royal Botanic Gardens, Kew. <a href="https://doi.org/10.34885/egs6-cp24" target="_blank" rel="noopener">https://doi.org/10.34885/egs6-cp24</a></li>
            <li>Hokche, O., Berry, P. E., &amp; Huber, O. (Eds.). (2008). <em>Nuevo Catálogo de la Flora Vascular de Venezuela</em>. Fundación Instituto Botánico de Venezuela Dr. Tobías Lasser. ISBN: 978-980-6355-07-1.</li>
            <li>Huérfano, A., Fedón, I., &amp; Mostacero, J. (Eds.). (2020). <em>Libro Rojo de la Flora Venezolana</em> (2.ª ed.). Instituto Experimental Jardín Botánico Dr. Tobías Lasser (UCV) y Ministerio del Poder Popular para el Ecosocialismo. ISBN: 978-980-18-1409-2.</li>
            <li>IUCN. (2026). <em>The IUCN Red List of Threatened Species</em> [Dataset en GBIF]. International Union for Conservation of Nature. <a href="https://doi.org/10.15468/0qnb58" target="_blank" rel="noopener">https://doi.org/10.15468/0qnb58</a></li>
            <li>Llamozas, S., Duno de Stefano, R., Meier, W., Riina, R., Stauffer, F., Aymard, G., Huber, O., &amp; Ortiz, R. (Eds.). (2003). <em>Libro Rojo de la Flora Venezolana</em> (1.ª ed.). Provita, Fundación Polar, Fundación Instituto Botánico de Venezuela Dr. Tobías Lasser y Conservación Internacional.</li>
            <li>PteridoPortal. (2026). <em>Pteridological Collections Consortium — Occurrence dataset for Venezuela</em>. Symbiota. <a href="https://www.pteridoportal.org/" target="_blank" rel="noopener">https://www.pteridoportal.org/</a></li>
            <li>Rodríguez, J. P., Rojas-Suárez, F., &amp; Giraldo Hernández, D. (Eds.). (2010). <em>Libro Rojo de los Ecosistemas Terrestres de Venezuela</em>. Provita, Shell Venezuela y Lenovo (Venezuela). ISBN: 978-980-6774-01-8.</li>
          </ol>
        </div>

        <div class="panel-card ref-section-card">
          <h3>2. Obras de Síntesis y Bibliografía de Referencia</h3>
          <ol class="ref-apa-list">
            <li>Rull, V., Vegas-Vilarrúbia, T., Huber, O., &amp; Señaris, C. (Eds.). (2019). <em>Biodiversity of Pantepui: The Pristine "Lost World" of the Neotropical Guiana Highlands</em>. Academic Press / Elsevier. ISBN: 978-0-12-815591-2.</li>
            <li>Steyermark, J. A., Berry, P. E., Yatskievych, K., &amp; Holst, B. K. (Eds.). (1995–2005). <em>Flora of the Venezuelan Guayana</em> (Vols. 1–9). Missouri Botanical Garden Press.</li>
          </ol>
        </div>

        <div class="panel-card ref-section-card">
          <h3>3. Capas Cartográficas y Geográficas</h3>
          <ol class="ref-apa-list">
            <li>NASA / JPL / SRTM. (2000). <em>Shuttle Radar Topography Mission (SRTM) Digital Elevation Model</em> [Modelo Digital de Elevación procesado en franjas altitudinales de 200 m para Venezuela].</li>
            <li>Provita. (2017). <em>Áreas Naturales Protegidas de Venezuela (Parques Nacionales, Monumentos Naturales y otras figuras — ABRAE, WGS84)</em> [Capa vectorial GIS]. Provita, Caracas.</li>
            <li>Rodríguez, J. P., Rojas-Suárez, F., &amp; Giraldo Hernández, D. (Eds.). (2010). <em>Mapa de Unidades de Paisaje y Ecosistemas Terrestres de Venezuela</em> [Capas vectoriales del Libro Rojo de los Ecosistemas Terrestres de Venezuela]. Provita.</li>
            <li>Sistema Nacional de Cuencas Hidrográficas de Venezuela. (2024). <em>Cuencas Hidrográficas de Venezuela (WGS84)</em> [Capa vectorial GIS].</li>
          </ol>
        </div>

        <div class="panel-card ref-section-card">
          <div class="section-header-row" style="margin-bottom:8px;">
            <h3 style="margin:0;">4. Catálogos Regionales y Monografías Compiladas</h3>
            <span id="ref-regionales-count" class="gis-badge">0 obras</span>
          </div>
          <p class="muted-text" style="margin:0 0 10px;">Conjunto parcial de inventarios florísticos regionales y revisiones taxonómicas estandarizadas bajo WCVP / POWO (Govaerts, 2026).</p>
          <ol id="ref-regionales-list" class="ref-apa-list"></ol>
        </div>
      </section>"""
        txt = txt[: old_stats.start()] + new_refs + txt[old_stats.end() :]

    # 5. Actualizar encabezado de Catálogos Regionales como exposición/explorador
    txt = txt.replace(
        "<h2>Catálogos Regionales y Bibliografía Complementaria</h2>",
        "<h2>Exposición y Explorador de Catálogos Regionales</h2>",
    )
    txt = txt.replace(
        "Explora inventarios regionales y monografías incorporados en el portal por separado. Solo se suman al catálogo principal cuando activas su casilla.",
        "Recorre los inventarios florísticos regionales y monografías compiladas: consulta la introducción de cada obra, su referencia bibliográfica, el mapa del área donde se realizó el levantamiento y su listado de especies.",
    )

    # 6. Asegurar buscador + desplegable de Áreas Naturales Protegidas (ANP) y Cuencas en Análisis de Área
    anp_block_pattern = re.compile(
        r'<div class="ana-step-badge">3 · Selección rápida oficial</div>[\s\S]*?</div>\s*\n\s*<div class="ana-tool-block">',
        re.DOTALL,
    )
    m_anp = anp_block_pattern.search(txt)
    if m_anp:
        new_anp_block = """<div class="ana-step-badge">3 · Selección rápida oficial</div>
              <label class="filter-label" for="ana-select-state">Por Entidad Federal</label>
              <select id="ana-select-state" class="select-input" style="margin-bottom:8px;"></select>

              <label class="filter-label" for="ana-select-up">Por Unidad de Paisaje</label>
              <select id="ana-select-up" class="select-input" style="margin-bottom:8px;"></select>

              <label class="filter-label" for="ana-search-anp">Por Áreas Naturales Protegidas (ANP)</label>
              <input type="text" id="ana-search-anp" class="text-input" style="margin-bottom:5px;" placeholder="Buscar Parque Nacional, Monumento..." autocomplete="off" />
              <select id="ana-select-anp" class="select-input" style="margin-bottom:8px;"></select>

              <label class="filter-label" for="ana-select-cuenca">Por Cuenca Hidrográfica</label>
              <select id="ana-select-cuenca" class="select-input"></select>
            </div>

            <div class="ana-tool-block">"""
        txt = txt[: m_anp.start()] + new_anp_block + txt[m_anp.end() :]

    if 'id="ana-layer-anp-toggle"' not in txt:
        old_eco_chk = (
            '              <label class="check-item">\n'
            '                <input type="checkbox" id="ana-layer-eco-toggle" />\n'
            '                <span>Superponer capa de Ecosistemas (Rodríguez et al., 2010)</span>\n'
            '              </label>'
        )
        new_eco_chk = (
            old_eco_chk + "\n"
            '              <label class="check-item">\n'
            '                <input type="checkbox" id="ana-layer-anp-toggle" />\n'
            '                <span>Superponer Áreas Naturales Protegidas (ANP)</span>\n'
            '              </label>\n'
            '              <label class="check-item">\n'
            '                <input type="checkbox" id="ana-layer-cuenca-toggle" />\n'
            '                <span>Superponer Cuencas Hidrográficas</span>\n'
            '              </label>'
        )
        txt = txt.replace(old_eco_chk, new_eco_chk, 1)

    # Cache-busting en etiquetas script/css
    txt = re.sub(r'css/style\.css\?v=\d+', 'css/style.css?v=22', txt)
    txt = re.sub(r'js/app\.js\?v=\d+', 'js/app.js?v=22', txt)
    txt = re.sub(r'js/regionales\.js\?v=\d+', 'js/regionales.js?v=4', txt)
    txt = re.sub(r'js/analizador\.js\?v=\d+', 'js/analizador.js?v=3', txt)

    HTML_PATH.write_text(txt, encoding="utf-8")
    print("[OK] docs/index.html actualizado.")


def patch_css():
    txt = CSS_PATH.read_text(encoding="utf-8")
    marker = "/* === REESTRUCTURA PORTAL V2 === */"
    if marker in txt:
        txt = txt[: txt.index(marker)].rstrip()

    extra = f"""

{marker}
/* Botones de navegación independientes y modo pantalla completa para módulos autónomos */
.app-layout.full-width-mode {{
  grid-template-columns: 1fr;
}}
.app-layout.full-width-mode > .sidebar {{
  display: none !important;
}}
.app-layout.full-width-mode .main-content {{
  max-width: 1460px;
  margin: 0 auto;
  width: 100%;
}}
#catalog-metrics-bar.hidden-metrics {{
  display: none !important;
}}

.main-nav-bar {{
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 10px 12px;
  margin-bottom: 12px;
  background: #ffffff;
  border: 1px solid var(--border);
  border-radius: 10px;
  box-shadow: var(--shadow-sm);
}}
.main-nav-bar .tab-btn {{
  padding: 8px 15px;
  border: 1px solid #cbd5e1;
  border-bottom: 1px solid #cbd5e1;
  border-radius: 8px;
  background: #f8fafc;
  color: #334155;
  font-size: 13px;
  font-weight: 600;
  transition: all 0.15s ease;
}}
.main-nav-bar .tab-btn:hover {{
  background: #ecfdf5;
  border-color: #6ee7b7;
  color: var(--primary);
}}
.main-nav-bar .tab-btn.active {{
  background: var(--primary);
  color: #ffffff;
  border-color: var(--primary);
  box-shadow: 0 2px 8px rgba(11, 59, 36, 0.22);
}}
.main-nav-bar .tab-btn-featured:not(.active) {{
  background: #f0fdf4;
  border-color: #86efac;
  color: #0b3b24;
}}

/* Menús desplegables con icono chevron en barra lateral */
.side-dropdown > summary {{
  list-style: none;
  cursor: pointer;
}}
.side-dropdown > summary::-webkit-details-marker {{
  display: none;
}}
.side-dropdown-summary {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 5px 8px;
  border-radius: 6px;
  background: #f1f5f9;
  color: var(--primary);
  font-size: 12px;
  font-weight: 700;
}}
.side-dropdown-summary:hover {{
  background: #e2e8f0;
}}
.dropdown-chevron {{
  display: inline-block;
  font-size: 12px;
  transition: transform 0.18s ease;
}}
.side-dropdown[open] > summary .dropdown-chevron {{
  transform: rotate(180deg);
}}

/* Exposición de Catálogos Regionales */
.reg-expo-card {{
  background: #f8faf9;
  border: 1px solid var(--border);
  border-left: 4px solid var(--primary-light);
  border-radius: 8px;
  padding: 13px 15px;
}}
.reg-expo-title {{
  margin: 0 0 4px;
  font-size: 15.5px;
  color: var(--primary);
}}
.reg-expo-intro {{
  margin: 8px 0;
  font-size: 13px;
  line-height: 1.55;
  color: #1e293b;
}}
.reg-expo-cite {{
  margin-top: 8px;
  padding: 8px 10px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  font-size: 11.8px;
  color: #475569;
}}

/* Pestaña Referencias (formato APA con sangría francesa) */
.ref-section-card h3 {{
  font-size: 15.5px;
  border-bottom: 1px solid #e2e8f0;
  padding-bottom: 6px;
  margin-bottom: 10px;
}}
.ref-apa-list {{
  margin: 0;
  padding-left: 24px;
  font-size: 13px;
  line-height: 1.65;
  color: #1e293b;
}}
.ref-apa-list li {{
  margin-bottom: 8px;
  padding-left: 4px;
}}
"""
    CSS_PATH.write_text(txt + extra, encoding="utf-8")
    print("[OK] docs/css/style.css actualizado.")


def patch_app_js():
    txt = APP_JS_PATH.read_text(encoding="utf-8")

    # 1. Actualizar badge GIS (sin mencionar Unidades de Paisaje en portada)
    txt = txt.replace(
        'badgeEl.textContent = "Capas QGIS activas: Estados, Unidades de Paisaje y DEM (200 m)";',
        'badgeEl.textContent = "Capas QGIS activas: Estados y DEM (200 m)";',
    )

    # 2. Actualizar switchToMainTab para separar completamente vistas del catálogo vs vistas autónomas
    old_switch = re.search(
        r'function switchToMainTab\(tabId\)\s*\{[\s\S]*?\n\}',
        txt,
    )
    if old_switch:
        new_switch = """function switchToMainTab(tabId) {
  document.querySelectorAll(".tab-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tabId);
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("active", p.id === tabId);
  });

  const standaloneTabs = new Set(["tab-regionales", "tab-analizador", "tab-referencias"]);
  const isStandalone = standaloneTabs.has(tabId);
  const layoutEl = document.querySelector(".app-layout");
  const metricsBar = document.getElementById("catalog-metrics-bar");
  if (layoutEl) layoutEl.classList.toggle("full-width-mode", isStandalone);
  if (metricsBar) metricsBar.classList.toggle("hidden-metrics", isStandalone);

  window.scrollTo({ top: 0, behavior: "instant" });

  if (tabId === "tab-catalogo" && mapManager && mapManager.map) {
    setTimeout(() => mapManager.map.resize(), 60);
  } else if (tabId === "tab-conservacion") {
    renderConservationTab();
  } else if (tabId === "tab-referencias") {
    renderReferencesTab();
  } else if (tabId === "tab-regionales" && window.RegionalesModule) {
    window.RegionalesModule.onTabShown();
  } else if (tabId === "tab-analizador" && window.AnalizadorModule) {
    window.AnalizadorModule.onTabShown();
  }
}"""
        txt = txt[: old_switch.start()] + new_switch + txt[old_switch.end() :]

    # 3. Quitar llamada a #tab-stats en applyFiltersAndRender
    txt = txt.replace(
        '  if (document.getElementById("tab-stats").classList.contains("active")) {\n    renderStatsTab();\n  }',
        '  if (document.getElementById("tab-referencias")?.classList.contains("active")) {\n    renderReferencesTab();\n  }',
    )

    # 4. Añadir renderReferencesTab() si no existe
    if "function renderReferencesTab()" not in txt:
        ref_fn = """
let REF_REGIONALES_LOADED = false;
function renderReferencesTab() {
  if (REF_REGIONALES_LOADED) return;
  const listEl = document.getElementById("ref-regionales-list");
  const countEl = document.getElementById("ref-regionales-count");
  if (!listEl) return;

  fetch("data/regionales_index.json")
    .then((r) => (r.ok ? r.json() : null))
    .then((json) => {
      const obras = Array.isArray(json) ? json : (json && (json.obras || json.catalogos)) || [];
      const sorted = [...obras].sort((a, b) =>
        String(a.cita_completa || a.autores || a.titulo || "").localeCompare(
          String(b.cita_completa || b.autores || b.titulo || ""),
          "es"
        )
      );
      if (countEl) countEl.textContent = `${sorted.length} obras`;
      listEl.innerHTML = sorted
        .map((o) => {
          const cite = o.cita_completa || `${o.autores || "Autor s/d"} (${o.anio || "s/f"}). ${o.titulo || o.id_obra}.`;
          return `<li>${escapeHtml(cite)}</li>`;
        })
        .join("");
      REF_REGIONALES_LOADED = true;
    })
    .catch(() => {
      listEl.innerHTML = "<li>No se pudo cargar el índice de catálogos regionales.</li>";
    });
}
"""
        txt = txt + "\n" + ref_fn

    APP_JS_PATH.write_text(txt, encoding="utf-8")
    print("[OK] docs/js/app.js actualizado.")


def patch_analizador_js():
    txt = ANA_JS_PATH.read_text(encoding="utf-8")

    # Asegurar soporte ANP + Cuencas (por si no se había corrido conectar_anp_cuencas.py)
    if "anpGeoJSON" not in txt:
        txt = txt.replace(
            "    ecoLoaded: false,\n",
            "    ecoLoaded: false,\n    anpGeoJSON: null,\n    anpLoaded: false,\n    cuencaGeoJSON: null,\n    cuencaLoaded: false,\n",
            1,
        )
        txt = txt.replace(
            "    showEcoOverlay: false,\n",
            "    showEcoOverlay: false,\n    showAnpOverlay: false,\n    showCuencaOverlay: false,\n",
            1,
        )

        old_ev = (
            '      upSel?.addEventListener("change", (e) => {\n'
            '        const upId = e.target.value;\n'
            '        if (!upId) return;\n'
            '        if (stSel) stSel.value = "";\n'
            '        this.selectLandscapeUnitArea(upId);\n'
            '      });'
        )
        new_ev = (
            '      const anpSel = document.getElementById("ana-select-anp");\n'
            '      const cuencaSel = document.getElementById("ana-select-cuenca");\n\n'
            '      upSel?.addEventListener("change", (e) => {\n'
            '        const upId = e.target.value;\n'
            '        if (!upId) return;\n'
            '        if (stSel) stSel.value = "";\n'
            '        if (anpSel) anpSel.value = "";\n'
            '        if (cuencaSel) cuencaSel.value = "";\n'
            '        this.selectLandscapeUnitArea(upId);\n'
            '      });\n\n'
            '      anpSel?.addEventListener("change", (e) => {\n'
            '        const idx = e.target.value;\n'
            '        if (idx === "") return;\n'
            '        if (stSel) stSel.value = "";\n'
            '        if (upSel) upSel.value = "";\n'
            '        if (cuencaSel) cuencaSel.value = "";\n'
            '        this.selectAnpArea(Number(idx));\n'
            '      });\n\n'
            '      cuencaSel?.addEventListener("change", (e) => {\n'
            '        const idx = e.target.value;\n'
            '        if (idx === "") return;\n'
            '        if (stSel) stSel.value = "";\n'
            '        if (upSel) upSel.value = "";\n'
            '        if (anpSel) anpSel.value = "";\n'
            '        this.selectCuencaArea(Number(idx));\n'
            '      });'
        )
        txt = txt.replace(old_ev, new_ev, 1)

        old_toggle = (
            '      document.getElementById("ana-layer-eco-toggle")?.addEventListener("change", async (e) => {\n'
            '        this.showEcoOverlay = e.target.checked;\n'
            '        await this._ensureAuxiliaryDataLoaded();\n'
            '        this._syncMapOverlays();\n'
            '      });'
        )
        new_toggle = (
            old_toggle + "\n\n"
            '      document.getElementById("ana-layer-anp-toggle")?.addEventListener("change", async (e) => {\n'
            '        this.showAnpOverlay = e.target.checked;\n'
            '        await this._ensureAuxiliaryDataLoaded();\n'
            '        this._syncMapOverlays();\n'
            '      });\n\n'
            '      document.getElementById("ana-layer-cuenca-toggle")?.addEventListener("change", async (e) => {\n'
            '        this.showCuencaOverlay = e.target.checked;\n'
            '        await this._ensureAuxiliaryDataLoaded();\n'
            '        this._syncMapOverlays();\n'
            '      });'
        )
        txt = txt.replace(old_toggle, new_toggle, 1)

        txt = txt.replace(
            "      if (tasks.length > 0) {",
            '      if (!this.anpLoaded) {\n'
            '        tasks.push(\n'
            '          fetch("data/parques_nacionales.geojson")\n'
            '            .then((r) => (r.ok ? r.json() : null))\n'
            '            .then((gj) => {\n'
            '              if (gj && Array.isArray(gj.features)) this.anpGeoJSON = gj;\n'
            '              this.anpLoaded = true;\n'
            '              this._populateAnpAndCuencaSelectors();\n'
            '            })\n'
            '            .catch(() => { this.anpLoaded = true; })\n'
            '        );\n'
            '      }\n\n'
            '      if (!this.cuencaLoaded) {\n'
            '        tasks.push(\n'
            '          fetch("data/cuencas_hidrograficas.geojson")\n'
            '            .then((r) => (r.ok ? r.json() : null))\n'
            '            .then((gj) => {\n'
            '              if (gj && Array.isArray(gj.features)) this.cuencaGeoJSON = gj;\n'
            '              this.cuencaLoaded = true;\n'
            '              this._populateAnpAndCuencaSelectors();\n'
            '            })\n'
            '            .catch(() => { this.cuencaLoaded = true; })\n'
            '        );\n'
            '      }\n\n'
            '      if (tasks.length > 0) {',
            1,
        )

        txt = txt.replace(
            '      m.addSource("ana-selection", { type: "geojson", data: emptyFC });',
            '      m.addSource("ana-anp-overlay", { type: "geojson", data: emptyFC });\n'
            '      m.addLayer({ id: "ana-anp-fill", type: "fill", source: "ana-anp-overlay", layout: { visibility: "none" }, paint: { "fill-color": "#22c55e", "fill-opacity": 0.16 } });\n'
            '      m.addLayer({ id: "ana-anp-line", type: "line", source: "ana-anp-overlay", layout: { visibility: "none" }, paint: { "line-color": "#4ade80", "line-width": 1.3, "line-opacity": 0.85 } });\n\n'
            '      m.addSource("ana-cuenca-overlay", { type: "geojson", data: emptyFC });\n'
            '      m.addLayer({ id: "ana-cuenca-line", type: "line", source: "ana-cuenca-overlay", layout: { visibility: "none" }, paint: { "line-color": "#38bdf8", "line-width": 1.2, "line-dasharray": [3, 2], "line-opacity": 0.85 } });\n\n'
            '      m.addSource("ana-selection", { type: "geojson", data: emptyFC });',
            1,
        )

        txt = txt.replace(
            '      if (this.map.getLayer("ana-gps-pts")) {',
            '      if (this.map.getSource("ana-anp-overlay")) {\n'
            '        if (this.showAnpOverlay && this.anpGeoJSON) {\n'
            '          this.map.getSource("ana-anp-overlay").setData(this.anpGeoJSON);\n'
            '          this.map.setLayoutProperty("ana-anp-fill", "visibility", "visible");\n'
            '          this.map.setLayoutProperty("ana-anp-line", "visibility", "visible");\n'
            '        } else {\n'
            '          this.map.setLayoutProperty("ana-anp-fill", "visibility", "none");\n'
            '          this.map.setLayoutProperty("ana-anp-line", "visibility", "none");\n'
            '        }\n'
            '      }\n'
            '      if (this.map.getSource("ana-cuenca-overlay")) {\n'
            '        if (this.showCuencaOverlay && this.cuencaGeoJSON) {\n'
            '          this.map.getSource("ana-cuenca-overlay").setData(this.cuencaGeoJSON);\n'
            '          this.map.setLayoutProperty("ana-cuenca-line", "visibility", "visible");\n'
            '        } else {\n'
            '          this.map.setLayoutProperty("ana-cuenca-line", "visibility", "none");\n'
            '        }\n'
            '      }\n\n'
            '      if (this.map.getLayer("ana-gps-pts")) {',
            1,
        )

        txt = txt.replace(
            "    selectStateArea(sigla) {",
            '    _populateAnpAndCuencaSelectors(filterQuery = "") {\n'
            '      const anpSel = document.getElementById("ana-select-anp");\n'
            '      if (anpSel && this.anpGeoJSON) {\n'
            '        const q = String(filterQuery || "").trim().toLowerCase();\n'
            '        const items = this.anpGeoJSON.features\n'
            '          .map((f, idx) => {\n'
            '            const p = f.properties || {};\n'
            '            const cat = p.categoria || p.acronimo || "ANP";\n'
            '            const nom = p.nombre || `Área ${idx + 1}`;\n'
            '            return { idx, label: `${cat} — ${nom}` };\n'
            '          })\n'
            '          .filter((it) => !q || it.label.toLowerCase().includes(q))\n'
            '          .sort((a, b) => a.label.localeCompare(b.label, "es"));\n'
            '        anpSel.innerHTML =\n'
            '          `<option value="">— Seleccionar ANP (${items.length}) —</option>` +\n'
            '          items.map((it) => `<option value="${it.idx}">${escHtml(it.label)}</option>`).join("");\n'
            '      }\n'
            '      const cuencaSel = document.getElementById("ana-select-cuenca");\n'
            '      if (cuencaSel && this.cuencaGeoJSON && !filterQuery) {\n'
            '        const items = this.cuencaGeoJSON.features\n'
            '          .map((f, idx) => ({ idx, label: (f.properties && (f.properties.Nombre || f.properties.nombre)) || `Cuenca ${idx + 1}` }))\n'
            '          .sort((a, b) => a.label.localeCompare(b.label, "es"));\n'
            '        cuencaSel.innerHTML =\n'
            '          `<option value="">— Seleccionar Cuenca Hidrográfica (${items.length}) —</option>` +\n'
            '          items.map((it) => `<option value="${it.idx}">${escHtml(it.label)}</option>`).join("");\n'
            '      }\n'
            '    },\n\n'
            '    selectAnpArea(idx) {\n'
            '      const feat = this.anpGeoJSON && this.anpGeoJSON.features && this.anpGeoJSON.features[idx];\n'
            '      if (!feat) return;\n'
            '      const p = feat.properties || {};\n'
            '      const cat = p.categoria || p.acronimo || "Área Protegida";\n'
            '      const nom = p.nombre || `#${idx + 1}`;\n'
            '      this.runAnalysis({ mode: "custom", label: `${cat}: ${nom}`, features: [feat], displayFeatures: [feat], fastBoundary: feat, multiPoly: feat, bbox: safeFeatureBbox(feat), note: "" });\n'
            '    },\n\n'
            '    selectCuencaArea(idx) {\n'
            '      const feat = this.cuencaGeoJSON && this.cuencaGeoJSON.features && this.cuencaGeoJSON.features[idx];\n'
            '      if (!feat) return;\n'
            '      const nom = (feat.properties && (feat.properties.Nombre || feat.properties.nombre)) || `#${idx + 1}`;\n'
            '      this.runAnalysis({ mode: "custom", label: `Cuenca Hidrográfica: ${nom}`, features: [feat], displayFeatures: [feat], fastBoundary: feat, multiPoly: feat, bbox: safeFeatureBbox(feat), note: "" });\n'
            '    },\n\n'
            '    selectStateArea(sigla) {',
            1,
        )

    # Vincular buscador de ANP (#ana-search-anp)
    if 'id="ana-search-anp"' not in txt and "ana-search-anp" not in txt:
        txt = txt.replace(
            '      const anpSel = document.getElementById("ana-select-anp");',
            '      const anpSel = document.getElementById("ana-select-anp");\n'
            '      const anpSearch = document.getElementById("ana-search-anp");\n'
            '      anpSearch?.addEventListener("input", (e) => {\n'
            '        this._populateAnpAndCuencaSelectors(e.target.value);\n'
            '      });',
            1,
        )
        # Asegurar que _populateAnpAndCuencaSelectors acepte filterQuery si venía de conectar_anp_cuencas.py
        txt = txt.replace(
            "    _populateAnpAndCuencaSelectors() {",
            '    _populateAnpAndCuencaSelectors(filterQuery = "") {',
            1,
        )
        txt = txt.replace(
            "          .sort((a, b) => a.label.localeCompare(b.label, \"es\"));\n        anpSel.innerHTML =",
            '          .filter((it) => !filterQuery || it.label.toLowerCase().includes(String(filterQuery).trim().toLowerCase()))\n'
            '          .sort((a, b) => a.label.localeCompare(b.label, "es"));\n        anpSel.innerHTML =',
            1,
        )

    ANA_JS_PATH.write_text(txt, encoding="utf-8")
    print("[OK] docs/js/analizador.js actualizado.")


def write_regionales_js():
    code = r'''/* ==========================================================================
   Módulo «Exposición y Explorador de Catálogos Regionales» (v4)
   - Expone cada catálogo regional con su introducción real (extraída del PDF o
     metadatos propios), cita APA 7.ª ed., mapa del área de levantamiento y tabla
     de especies clicables hacia el Dossier Taxonómico.
   - Mantiene la integración opcional con «Otra bibliografía» en el catálogo principal.
   ========================================================================== */

(function () {
  function esc(s) {
    return String(s ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function fmt(n) {
    return Number(n || 0).toLocaleString("es-ES");
  }

  const RegionalesModule = {
    obras: [],
    cacheById: new Map(),
    summedIds: new Set(),
    selectedId: null,
    detailFilter: "all",
    detailSearch: "",
    basemapKey: "esri-satellite-labels",
    initialized: false,

    async init() {
      if (this.initialized) return;
      this.initialized = true;
      try {
        const resp = await fetch("data/regionales_index.json");
        if (!resp.ok) return;
        const json = await resp.json();
        const list = Array.isArray(json) ? json : (json.obras || json.catalogos || []);
        this.obras = list.sort((a, b) => Number(b.anio || 0) - Number(a.anio || 0));
        this._populateFilters();
        this._bindEvents();
        this._renderSidebarChecklist();
        this._renderObrasList();
        if (this.obras.length > 0) {
          this.selectObra(this.obras[0].id_obra, { skipMap: true });
        }
      } catch (err) {
        console.error("Error cargando regionales_index.json:", err);
      }
    },

    onTabShown() {
      const mm = window.FloraPortalAPI && window.FloraPortalAPI.mapManager;
      const sel = this.obras.find((o) => o.id_obra === this.selectedId) || this.obras[0];
      if (sel) {
        this._renderMapForObra(sel);
      }
      if (mm && mm.regionalMap) {
        setTimeout(() => mm.regionalMap.resize(), 80);
      }
    },

    async loadWork(idObra) {
      if (this.cacheById.has(idObra)) return this.cacheById.get(idObra);
      const resp = await fetch(`data/regionales/${encodeURIComponent(idObra)}.json`);
      if (!resp.ok) throw new Error(`No se pudo cargar data/regionales/${idObra}.json`);
      const data = await resp.json();
      const species = Array.isArray(data) ? data : (data.species || data.especies || []);
      const meta = this.obras.find((o) => o.id_obra === idObra) || data.meta || {};
      const obj = { meta, species };
      this.cacheById.set(idObra, obj);
      return obj;
    },

    clearAll(opts = {}) {
      this.summedIds.clear();
      this._renderSidebarChecklist();
      this._renderObrasList();
      this._updateSumBanner();
      if (!opts.skipSync) this._syncWithMainCatalog();
    },

    _populateFilters() {
      const stSel = document.getElementById("reg-filter-state");
      if (stSel && window.ESTADOS_META) {
        const sorted = Object.entries(window.ESTADOS_META).sort((a, b) =>
          a[1].nombre.localeCompare(b[1].nombre, "es")
        );
        stSel.innerHTML =
          `<option value="">Todos los estados</option>` +
          sorted.map(([sig, m]) => `<option value="${sig}">${esc(m.nombre)} (${sig})</option>`).join("");
      }

      const catSel = document.getElementById("reg-filter-cat");
      if (catSel) {
        const cats = [...new Set(this.obras.map((o) => o.categoria).filter(Boolean))].sort();
        catSel.innerHTML =
          `<option value="">Todas las categorías</option>` +
          cats.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("");
      }
    },

    _bindEvents() {
      document.getElementById("reg-filter-state")?.addEventListener("change", () => this._renderObrasList());
      document.getElementById("reg-filter-cat")?.addEventListener("change", () => this._renderObrasList());
      document.getElementById("reg-filter-search")?.addEventListener("input", () => this._renderObrasList());

      document.getElementById("reg-map-basemap")?.addEventListener("change", (e) => {
        this.basemapKey = e.target.value;
        const sel = this.obras.find((o) => o.id_obra === this.selectedId);
        if (sel) this._renderMapForObra(sel);
      });

      document.getElementById("btn-reg-clear-sum")?.addEventListener("click", () => this.clearAll());

      document.getElementById("reg-species-search")?.addEventListener("input", (e) => {
        this.detailSearch = e.target.value.trim().toLowerCase();
        this._renderSelectedTable();
      });

      document.getElementById("btn-reg-export-csv")?.addEventListener("click", () => this._exportSelectedCSV());

      // Sidebar «Otra bibliografía»
      document.getElementById("other-bib-search")?.addEventListener("input", () => this._renderSidebarChecklist());
      document.getElementById("btn-other-bib-all")?.addEventListener("click", () => {
        this.obras.forEach((o) => this.summedIds.add(o.id_obra));
        this._renderSidebarChecklist();
        this._renderObrasList();
        this._syncWithMainCatalog();
      });
      document.getElementById("btn-other-bib-none")?.addEventListener("click", () => this.clearAll());
    },

    _renderSidebarChecklist() {
      const container = document.getElementById("other-bib-checklist");
      const badge = document.getElementById("other-bib-badge");
      const countLbl = document.getElementById("other-bib-count-label");
      const q = (document.getElementById("other-bib-search")?.value || "").trim().toLowerCase();

      if (badge) {
        badge.textContent = `${this.summedIds.size} activas`;
        badge.classList.toggle("active", this.summedIds.size > 0);
      }
      if (countLbl) {
        countLbl.textContent = `${this.summedIds.size} de ${this.obras.length} obras activas`;
      }
      if (!container) return;

      const filtered = this.obras.filter((o) => {
        if (!q) return true;
        const hay = `${o.titulo} ${o.autores} ${o.anio} ${(o.estados || []).join(" ")} ${o.area_geografica || ""}`.toLowerCase();
        return hay.includes(q);
      });

      container.innerHTML = filtered.map((o) => {
        const chk = this.summedIds.has(o.id_obra) ? "checked" : "";
        const nSpp = o.n_especies || o.total_especies || o.especies_powo || 0;
        return `
          <label class="other-bib-item">
            <input type="checkbox" class="chk-other-bib" value="${esc(o.id_obra)}" ${chk} />
            <span>
              <strong>${esc(o.titulo)}</strong>
              <span class="other-bib-meta">${esc(o.autores || "")} (${esc(o.anio || "s/f")}) · ${fmt(nSpp)} spp. · ${(o.estados || []).join(", ")}</span>
            </span>
          </label>
        `;
      }).join("");

      container.querySelectorAll(".chk-other-bib").forEach((el) => {
        el.addEventListener("change", (e) => {
          const oid = e.target.value;
          if (e.target.checked) this.summedIds.add(oid);
          else this.summedIds.delete(oid);
          this._renderSidebarChecklist();
          this._renderObrasList();
          this._syncWithMainCatalog();
        });
      });
    },

    async _syncWithMainCatalog() {
      const stEl = document.getElementById("other-bib-status");
      if (stEl) stEl.classList.remove("hidden");
      this._updateSumBanner();

      try {
        const works = [];
        for (const oid of this.summedIds) {
          works.push(await this.loadWork(oid));
        }
        if (window.FloraPortalAPI && typeof window.FloraPortalAPI.applyRegionalMerge === "function") {
          window.FloraPortalAPI.applyRegionalMerge(works);
        }
      } catch (err) {
        console.error(err);
      } finally {
        if (stEl) stEl.classList.add("hidden");
      }
    },

    _updateSumBanner() {
      const b = document.getElementById("reg-active-sum-badge");
      const btn = document.getElementById("btn-reg-clear-sum");
      if (!b) return;
      if (this.summedIds.size === 0) {
        b.innerHTML = "0 catálogos sumados al catálogo principal (catálogo base intacto)";
        btn?.classList.add("hidden");
      } else {
        b.innerHTML = `<span class="reg-sum-on">${this.summedIds.size} catálogo(s) regional(es) sumado(s) al catálogo principal</span>`;
        btn?.classList.remove("hidden");
      }
    },

    _renderObrasList() {
      const st = document.getElementById("reg-filter-state")?.value || "";
      const cat = document.getElementById("reg-filter-cat")?.value || "";
      const q = (document.getElementById("reg-filter-search")?.value || "").trim().toLowerCase();

      const filtered = this.obras.filter((o) => {
        if (st && !(o.estados || []).includes(st)) return false;
        if (cat && o.categoria !== cat) return false;
        if (q) {
          const hay = `${o.titulo} ${o.autores} ${o.anio} ${o.area_geografica || ""} ${(o.estados || []).join(" ")}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      const cntEl = document.getElementById("reg-list-count");
      if (cntEl) cntEl.textContent = `${filtered.length} de ${this.obras.length} obras`;

      const listEl = document.getElementById("reg-obras-list");
      if (!listEl) return;

      listEl.innerHTML = filtered.map((o) => {
        const isSel = o.id_obra === this.selectedId;
        const isSum = this.summedIds.has(o.id_obra);
        const nSpp = o.n_especies || o.total_especies || o.especies_powo || 0;
        const nNew = o.nuevas_para_portal || o.n_nuevas || 0;
        const nSt = o.aportan_estado || o.n_aportan_estado || 0;

        return `
          <article class="reg-obra-card ${isSel ? "selected" : ""} ${isSum ? "summed" : ""}" data-oid="${esc(o.id_obra)}">
            <div class="reg-card-top">
              <span class="reg-cat-pill">${esc(o.categoria || "Inventario regional")}</span>
              <span class="reg-year">${esc(o.anio || "s/f")}</span>
            </div>
            <h4 class="reg-card-title">${esc(o.titulo)}</h4>
            <div class="reg-card-authors">${esc(o.autores || "")}</div>
            <div class="reg-card-meta">
              ${(o.estados || []).map((s) => `<span class="reg-state-tag">${esc(s)}</span>`).join("")}
              ${o.tiene_poligono ? `<span class="reg-geo-pill">Área mapeada</span>` : ""}
            </div>
            <div class="reg-card-stats">
              <strong>${fmt(nSpp)}</strong> spp. POWO
              ${nNew ? ` · <span class="reg-stat-new">+${fmt(nNew)} nuevas</span>` : ""}
              ${nSt ? ` · <span class="reg-stat-st">+${fmt(nSt)} estado</span>` : ""}
            </div>
            <div class="reg-card-actions">
              <label class="reg-sum-toggle" onclick="event.stopPropagation()">
                <input type="checkbox" class="chk-reg-sum" value="${esc(o.id_obra)}" ${isSum ? "checked" : ""} />
                <span>Sumar al catálogo</span>
              </label>
              <span class="link-btn">Ver exposición →</span>
            </div>
          </article>
        `;
      }).join("");

      listEl.querySelectorAll(".reg-obra-card").forEach((card) => {
        card.addEventListener("click", () => this.selectObra(card.dataset.oid));
      });
      listEl.querySelectorAll(".chk-reg-sum").forEach((chk) => {
        chk.addEventListener("change", (e) => {
          const oid = e.target.value;
          if (e.target.checked) this.summedIds.add(oid);
          else this.summedIds.delete(oid);
          this._renderSidebarChecklist();
          this._renderObrasList();
          this._syncWithMainCatalog();
        });
      });
    },

    async selectObra(idObra, opts = {}) {
      this.selectedId = idObra;
      this.detailFilter = "all";
      this._renderObrasList();

      const obra = this.obras.find((o) => o.id_obra === idObra);
      if (!obra) return;

      this._renderSelectedInfoCard(obra);
      if (!opts.skipMap) this._renderMapForObra(obra);

      try {
        await this.loadWork(idObra);
        document.getElementById("reg-detail-panel")?.classList.remove("hidden");
        this._renderSelectedTable();
      } catch (err) {
        console.error(err);
      }
    },

    _renderSelectedInfoCard(o) {
      const box = document.getElementById("reg-selected-info");
      if (!box) return;

      const statesTxt = (o.estados || [])
        .map((s) => (window.ESTADOS_META && window.ESTADOS_META[s] ? `${window.ESTADOS_META[s].nombre} (${s})` : s))
        .join(", ");
      const altTxt =
        o.alt_min !== null && o.alt_min !== undefined && o.alt_max !== null && o.alt_max !== undefined
          ? `${fmt(o.alt_min)} – ${fmt(o.alt_max)} m s.n.m.`
          : "No especificado en la obra";
      const intro = o.resumen_obra || `Levantamiento florístico en ${o.area_geografica || statesTxt || "Venezuela"}.`;
      const cite = o.cita_completa || `${o.autores || ""} (${o.anio || "s/f"}). ${o.titulo || o.id_obra}.`;
      const geoMsg = o.tiene_poligono
        ? "Área delimitada mediante polígono/localidad geográfica exacta del levantamiento."
        : "Representación cartográfica por entidad(es) federal(es) donde se efectuó el estudio.";

      box.innerHTML = `
        <div class="reg-expo-card">
          <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:4px;">
            <span class="reg-cat-pill">${esc(o.categoria || "Catálogo regional")}</span>
            <span class="muted-text">${esc(o.anio || "s/f")}</span>
          </div>
          <h4 class="reg-expo-title">${esc(o.titulo)}</h4>
          <div class="muted-text" style="margin-bottom:6px;">
            <strong>Área de levantamiento:</strong> ${esc(o.area_geografica || statesTxt || "Venezuela")} ·
            <strong>Entidades:</strong> ${esc(statesTxt || "—")} ·
            <strong>Altitud:</strong> ${altTxt}
          </div>
          <p class="reg-expo-intro">${esc(intro)}</p>
          <div class="reg-geo-hint">${geoMsg}</div>
          <div class="reg-expo-cite"><strong>Cita bibliográfica (APA):</strong> ${esc(cite)}</div>
        </div>
      `;
    },

    _renderMapForObra(obra) {
      const mm = window.FloraPortalAPI && window.FloraPortalAPI.mapManager;
      if (!mm) return;
      mm.renderRegionalCatalogMap(
        "regional-map",
        this.obras,
        obra,
        (clickedId) => this.selectObra(clickedId),
        this.basemapKey
      );
    },

    _renderSelectedTable() {
      const work = this.cacheById.get(this.selectedId);
      if (!work) return;
      const { meta, species } = work;

      const titleEl = document.getElementById("reg-detail-title");
      if (titleEl) titleEl.textContent = `Especies registradas en «${meta.titulo || meta.id_obra}» (${fmt(species.length)})`;

      const nNew = species.filter((s) => s.baseId === null || s.baseId === undefined).length;
      const nSt = species.filter((s) => s.aportaEstado).length;

      const pillsWrap = document.getElementById("reg-detail-pills");
      if (pillsWrap) {
        const pills = [
          { id: "all", lbl: `Todas (${fmt(species.length)})` },
          { id: "new", lbl: `Nuevas para el portal (${fmt(nNew)})` },
          { id: "state", lbl: `Aportan nuevo estado (${fmt(nSt)})` },
        ];
        pillsWrap.innerHTML = pills
          .map((p) => `<button type="button" class="ana-pill-btn ${this.detailFilter === p.id ? "active" : ""}" data-f="${p.id}">${p.lbl}</button>`)
          .join("");
        pillsWrap.querySelectorAll(".ana-pill-btn").forEach((b) => {
          b.addEventListener("click", () => {
            this.detailFilter = b.dataset.f;
            this._renderSelectedTable();
          });
        });
      }

      const q = this.detailSearch;
      const rows = species.filter((s) => {
        if (this.detailFilter === "new" && s.baseId !== null && s.baseId !== undefined) return false;
        if (this.detailFilter === "state" && !s.aportaEstado) return false;
        if (q) {
          const orig = Array.isArray(s.origNames) ? s.origNames.join(" ") : (s.origName || "");
          const hay = `${s.family || ""} ${s.name || ""} ${orig} ${s.notas || ""}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      const tbody = document.querySelector("#table-regional-species tbody");
      if (!tbody) return;
      if (rows.length === 0) {
        tbody.innerHTML = `<tr><td colspan="8">No hay especies que coincidan con este filtro.</td></tr>`;
        return;
      }

      const api = window.FloraPortalAPI;
      tbody.innerHTML = rows.slice(0, 600).map((s) => {
        const orig = Array.isArray(s.origNames) ? s.origNames.join("; ") : (s.origName || s.name || "");
        const alt =
          s.altMin !== null && s.altMin !== undefined && s.altMax !== null && s.altMax !== undefined
            ? `${fmt(s.altMin)}–${fmt(s.altMax)}`
            : s.altMin !== null && s.altMin !== undefined
              ? `≥ ${fmt(s.altMin)}`
              : s.altMax !== null && s.altMax !== undefined
                ? `≤ ${fmt(s.altMax)}`
                : "—";
        const aporte =
          s.baseId === null || s.baseId === undefined
            ? `<span class="reg-badge-new">Nueva especie</span>`
            : s.aportaEstado
              ? `<span class="reg-badge-st">Nuevo estado</span>`
              : `<span class="muted-text">Confirmada</span>`;
        const nameCell =
          s.baseId !== null && s.baseId !== undefined
            ? `<button type="button" class="species-link-btn" data-open-species-id="${s.baseId}"><em>${esc(s.name)}</em></button>`
            : `<em>${esc(s.name)}</em>`;
        const powoUrl = api ? api.getPowoUrl({ name: s.name, powoId: s.powoId }) : "#";

        return `
          <tr>
            <td>${esc(s.family || "—")}</td>
            <td>${nameCell}</td>
            <td><em>${esc(orig)}</em></td>
            <td>${esc((s.states || []).join(" "))}</td>
            <td>${alt}</td>
            <td>${aporte}</td>
            <td style="font-size:11.5px;">${esc(s.notas || "")}</td>
            <td><a href="${powoUrl}" target="_blank" rel="noopener">POWO</a></td>
          </tr>
        `;
      }).join("");
    },

    _exportSelectedCSV() {
      const work = this.cacheById.get(this.selectedId);
      if (!work) return;
      const { meta, species } = work;
      const escCsv = (arr) => arr.map((v) => `"${String(v ?? "").replace(/"/g, '""')}"`).join(",");
      const lines = ["Familia,Especie_Aceptada_POWO,Nombre_en_Obra,Estados,Altitud_Min,Altitud_Max,Notas,Cita_Obra"];
      for (const s of species) {
        const orig = Array.isArray(s.origNames) ? s.origNames.join("; ") : (s.origName || "");
        lines.push(escCsv([
          s.family, s.name, orig, (s.states || []).join(" "), s.altMin ?? "", s.altMax ?? "", s.notas || "", meta.cita_completa || meta.titulo
        ]));
      }
      const blob = new Blob(["\uFEFF" + lines.join("\n")], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${meta.id_obra || "catalogo_regional"}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    }
  };

  window.RegionalesModule = RegionalesModule;
})();
'''
    REG_JS_PATH.write_text(code, encoding="utf-8")
    print("[OK] docs/js/regionales.js actualizado.")


if __name__ == "__main__":
    patch_html()
    patch_css()
    patch_app_js()
    patch_analizador_js()
    write_regionales_js()
    print("\nReestructura v2 aplicada correctamente.")