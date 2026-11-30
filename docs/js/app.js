/* ==========================================================================
   Lógica Principal del Portal Web: Flora Vascular de Venezuela (v17)
   - KPIs, gráficos y mapa cuentan EXCLUSIVAMENTE especies válidas (POWO Accepted).
   - Paginación completa (50 / 100 / 250) y buscador interno en Tabla Completa y Sinónimos.
   - Clic en cualquier especie (Tarjetas, Tabla, Sinónimos, Conservación o punto GPS)
     abre directamente su Dossier Taxonómico.
   - Variable representada en el mapa:
     * richness     -> Riqueza de especies por estado (visible de inmediato).
     * alt-richness -> Riqueza de especies por franja altitudinal de 200 m.
     * endemic      -> Especies endémicas (estados + puntos GPS clicables).
     * threat       -> Especies amenazadas (estados + puntos GPS clicables).
     * elevation    -> Gradiente topográfico de altitud (0–4.600+ m s.n.m.).
   - Dossier Taxonómico con citas bibliográficas formales (APA 7.ª ed.), verificación
     limpia de endemismo (citando solo las obras que lo respaldan) y estimación de
     ecosistemas (Rodríguez et al., 2010) por estado, altitud y bibliografía.
   ========================================================================== */

const SOURCE_CATALOG_META = {
  "Nuevo Catálogo (2008)": {
    shortName: "Hokche et al. (2008)",
    fullName: "Nuevo Catálogo de la Flora Vascular de Venezuela",
    authors: "Omaira Hokche, Paul E. Berry y Otto Huber (eds.)",
    citation: "Hokche, O., Berry, P. E., & Huber, O. (eds.). (2008). Nuevo Catálogo de la Flora Vascular de Venezuela. Fundación Instituto Botánico de Venezuela Dr. Tobías Lasser, Caracas. 859 pp. ISBN: 978-980-6355-07-1.",
    info: "Obra de referencia nacional elaborada a partir de colecciones de herbarios venezolanos (VEN, MERF, PORT, MY). Aporta distribución revisada por entidad federal y rangos de altitud para las angiospermas registradas hasta 2008."
  },
  "WCVP / POWO (Kew)": {
    shortName: "Govaerts (2026) — WCVP/POWO",
    fullName: "WCVP: World Checklist of Vascular Plants / Plants of the World Online (POWO)",
    authors: "Rafaël Govaerts (ed.) — Royal Botanic Gardens, Kew",
    citation: "Govaerts, R. (ed.). (2026). WCVP: World Checklist of Vascular Plants. Royal Botanic Gardens, Kew. https://doi.org/10.34885/egs6-cp24",
    info: "Estándar taxonómico internacional mantenido por el Real Jardín Botánico de Kew. Unifica los nombres científicos aceptados e incorpora helechos, licófitas, gimnospermas y actualizaciones recientes a escala de país."
  },
  "GBIF (Herbario)": {
    shortName: "GBIF.org (2026)",
    fullName: "GBIF Occurrence Download (Tracheophyta — Preserved specimens, Venezuela)",
    authors: "Global Biodiversity Information Facility (GBIF)",
    citation: "GBIF.org. (2026). GBIF Occurrence Download (Tracheophyta — Preserved specimens, Venezuela). Global Biodiversity Information Facility. https://doi.org/10.15468/dl.ap459n",
    info: "Repositorio internacional que integra especímenes de herbario digitalizados y georreferenciados en instituciones de todo el mundo. Complementa los registros por entidad federal, los rangos de elevación y novedades recientes."
  },
  "PteridoPortal (Herbario)": {
    shortName: "PteridoPortal (2026)",
    fullName: "Pteridological Collections Consortium — Occurrence dataset for Venezuela",
    authors: "Pteridological Collections Consortium (Symbiota)",
    citation: "PteridoPortal. (2026). Pteridological Collections Consortium — Occurrence dataset for Venezuela. Symbiota. https://www.pteridoportal.org/",
    info: "Portal colaborativo de colecciones de herbario de helechos y licófitas (pteridófitas). Aporta registros documentados con distribución por entidad federal y cotas altitudinales para este grupo en Venezuela."
  }
};

let REGIONAL_SOURCE_META = {};
let ACTIVE_REGIONAL_WORKS_META = [];
let ACTIVE_REGIONAL_FOCUS = null;

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function escapeAttr(str) {
  return escapeHtml(str);
}

function getSourceMeta(fname) {
  if (SOURCE_CATALOG_META[fname]) return SOURCE_CATALOG_META[fname];
  if (REGIONAL_SOURCE_META[fname]) return REGIONAL_SOURCE_META[fname];
  const up = String(fname || "").toUpperCase();
  if (up.includes("PTERIDO")) return SOURCE_CATALOG_META["PteridoPortal (Herbario)"];
  if (up.includes("GBIF")) return SOURCE_CATALOG_META["GBIF (Herbario)"];
  if (up.includes("WCVP") || up.includes("POWO")) return SOURCE_CATALOG_META["WCVP / POWO (Kew)"];
  if (up.includes("CATÁLOGO") || up.includes("CATALOGO") || up.includes("HOKCHE")) return SOURCE_CATALOG_META["Nuevo Catálogo (2008)"];
  return {
    shortName: fname,
    fullName: fname,
    authors: "",
    citation: "Obra integrada desde la sección Otra bibliografía / Catálogos Regionales.",
    info: "Inventario regional o monografía integrada y estandarizada bajo WCVP / POWO (Govaerts, 2026)."
  };
}

function getSourceShortName(fname) {
  return getSourceMeta(fname).shortName;
}

const DEFAULT_THREAT_CATS = ["EX", "EW", "ER", "CR", "EN", "VU"];
const ALL_EVAL_CATS = ["EX", "EW", "ER", "CR", "EN", "VU", "NT", "LC", "DD"];

const ESTADOS_MIN_ALT = {
  AM: 50, AN: 0, AP: 50, AR: 0, BA: 50, BO: 0, CA: 0, CO: 50,
  DA: 0, DE: 0, DF: 0, FA: 0, GU: 50, LA: 200, ME: 0, MI: 0,
  MO: 0, NE: 0, PO: 50, SU: 0, TA: 50, TR: 0, YA: 0, ZU: 0
};

const STATIC_INFO_POPOVERS = {
  biogeo: {
    title: "Criterio del Estatus Biogeográfico",
    body: `
      <p>La clasificación biogeográfica toma como verificador oficial la distribución mundial de <strong>WCVP / POWO (Govaerts, 2026)</strong>, contrastada con el <em>Nuevo Catálogo de la Flora Vascular de Venezuela</em> (Hokche et al., 2008) y el <em>Libro Rojo de la Flora Venezolana</em> (Huérfano et al., 2020):</p>
      <p><strong>• Endémica de Venezuela:</strong> exclusiva de Venezuela según Govaerts (2026). Si una obra nacional la citó como endémica pero Kew documenta presencia nativa fuera del país, prevalece el criterio de Govaerts (2026) y se detalla la concordancia en la ficha.</p>
      <p><strong>• Nativa (No Endémica):</strong> originaria de Venezuela y presente de forma natural en otros países.</p>
      <p><strong>• Introducida / Naturalizada:</strong> especie foránea establecida de manera espontánea en el país.</p>
      <p><strong>• Cultivada:</strong> registrada únicamente bajo cultivo u ornato (desactivada por defecto).</p>
    `
  },
  "no-state": {
    title: "Especies sin distribución estadal registrada",
    body: `
      <p>Corresponden a plantas vasculares cuya presencia está confirmada para Venezuela a escala de país (principalmente a través de <strong>WCVP / POWO, Govaerts, 2026</strong>), pero que todavía no cuentan con registros de herbario o catálogos integrados que precisen en qué entidad federal específica se encuentran.</p>
      <p>Puedes desmarcar esta casilla si deseas visualizar únicamente las especies con entidad federal confirmada.</p>
    `
  },
  "cons-lr": {
    title: "Libro Rojo de la Flora Venezolana (2.ª ed.)",
    body: `
      <p><strong>Editores:</strong> Alejandra Huérfano, Irene Fedón y Julián Mostacero (eds.)</p>
      <div class="info-popover-cite"><strong>Cómo citar:</strong><br/>Huérfano, A., Fedón, I., &amp; Mostacero, J. (eds.). (2020). <em>Libro Rojo de la Flora Venezolana</em> (2.ª ed.). Instituto Experimental Jardín Botánico Dr. Tobías Lasser (UCV) y Ministerio del Poder Popular para el Ecosocialismo, Caracas. ISBN: 978-980-18-1409-2.</div>
    `
  },
  "cons-iucn": {
    title: "The IUCN Red List of Threatened Species",
    body: `
      <p><strong>Institución:</strong> Unión Internacional para la Conservación de la Naturaleza (UICN / IUCN)</p>
      <div class="info-popover-cite"><strong>Cómo citar:</strong><br/>IUCN. (2026). <em>The IUCN Red List of Threatened Species</em> [Dataset en GBIF]. Unión Internacional para la Conservación de la Naturaleza. https://doi.org/10.15468/0qnb58</div>
    `
  },
  "up-info": {
    title: "Unidades de Paisaje de Venezuela",
    body: `
      <p>Corresponden a las subunidades fisiográficas (<em>Llanos, Cordillera de la Costa, Andes, Macizo Guayanés</em>, entre otras) integradas en la capa cartográfica <code>Altura_UP_estados.geojson</code>.</p>
      <p>Al seleccionar una o varias unidades de paisaje, el portal marca automáticamente sus <strong>entidades federales</strong>, ajusta el <strong>gradiente de altitud</strong> a sus cotas reales del DEM y encuadra el mapa. Incluso si desmarcas los estados manualmente, la unidad de paisaje sigue operando sobre su ámbito territorial.</p>
    `
  }
};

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
          ${m.authors ? `<p><strong>Autor(es) / Institución:</strong> ${escapeHtml(m.authors)}</p>` : ""}
          <div class="info-popover-cite"><strong>Cómo citar:</strong><br/>${escapeHtml(m.citation)}</div>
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
}

const CATEGORIAS_INFO = {
  EX: { color: "#111827", label: "Extinta (EX)", desc: "No queda ningún individuo vivo conocido a escala mundial." },
  EW: { color: "#4c1d95", label: "Extinta en Estado Silvestre (EW)", desc: "Solo sobrevive en cultivo o fuera de su rango natural." },
  ER: { color: "#6d28d9", label: "Extinta a Nivel Regional (ER)", desc: "Desaparecida en Venezuela, aunque persiste en otros países." },
  CR: { color: "#b91c1c", label: "En Peligro Crítico (CR)", desc: "Riesgo extremadamente alto de extinción en estado silvestre." },
  EN: { color: "#e11d48", label: "En Peligro (EN)", desc: "Riesgo muy alto de extinción en estado silvestre." },
  VU: { color: "#d97706", label: "Vulnerable (VU)", desc: "Riesgo alto de extinción en estado silvestre a mediano plazo." },
  NT: { color: "#0f766e", label: "Casi Amenazada (NT)", desc: "Próxima a cumplir los umbrales de amenaza." },
  LC: { color: "#15803d", label: "Preocupación Menor (LC)", desc: "Evaluada formalmente; abundante o de amplia distribución, sin riesgo inmediato." },
  DD: { color: "#475569", label: "Datos Insuficientes (DD)", desc: "Evaluada; sin información suficiente para estimar riesgo." },
  NE: { color: "#64748b", label: "No Evaluada (NE)", desc: "Aún no evaluada bajo criterios de esta fuente." }
};

let RAW_META = null;
let ALL_SPECIES = [];
let SPECIES_BY_ID = new Map();
let ALL_SYNONYMS = [];
let SYNONYMS_BY_SPECIES = new Map();
let FILTERED_SPECIES = [];
let ALL_GENERA_SORTED = [];
let TOTAL_GENERA_ALL = 0;
let mapManager = null;
let UP_META_LIST = [];
let UP_BY_ID = new Map();

let GPS_BY_SPECIES = null;
let GPS_LOAD_PROMISE = null;
let FICHAS_DETALLE = null;
let FICHAS_LOAD_PROMISE = null;

let chartConservation = null;
let chartFamilies = null;
let chartHabits = null;
let altDebounceTimer = null;

const state = {
  taxonFilter: null,
  selectedSources: new Set(),
  selectedClades: new Set(),

  selectedBioStatuses: new Set([0, 1, 2]),
  endCat: true,
  endLr: true,
  endPowo: true,
  endCombine: "union",

  threatMode: "all",
  sourceGapMode: "all",
  thLr: true,
  thIucn: true,
  thCombine: "union",
  thSpecificCats: new Set(DEFAULT_THREAT_CATS),

  selectedStates: new Set(Object.keys(ESTADOS_META)),
  includeNoState: true,

  selectedLandscapeUnits: new Set(),

  altBoundMin: 0,
  altBoundMax: 5000,
  altMin: 0,
  altMax: 5000,
  includeNoAlt: true,

  selectedHabits: new Set(),

  currentPage: 1,
  pageSize: 12,
  tablePage: 1,
  tablePageSize: 50,
  tableSearch: "",
  synPage: 1,
  synPageSize: 50,
  catalogSubView: "cards",

  mapLayerMode: "hybrid",
  mapMetric: "richness",
  mapBasemap: "esri-satellite-labels",
  mapAutoFit: true,

  activeLetter: "A",
  activeFamily: null,
  activeGenus: null,
  activeSpeciesId: null,

  consTableView: "evaluated"
};

function fmtNum(n) {
  return Number(n || 0).toLocaleString("es-ES");
}

function getBaseSourcesCount() {
  if (BASE_FUENTES_SNAPSHOT) return BASE_FUENTES_SNAPSHOT.length;
  return RAW_META && RAW_META.fuentes ? RAW_META.fuentes.length : 0;
}

function getSelectedBaseSourcesCount() {
  const baseCount = getBaseSourcesCount();
  let count = 0;
  for (let i = 0; i < baseCount; i++) {
    if (state.selectedSources.has(i)) count++;
  }
  return count;
}

function getLandscapeUnitStatesSet() {
  const out = new Set();
  for (const upId of state.selectedLandscapeUnits) {
    const u = UP_BY_ID.get(upId);
    if (u && Array.isArray(u.states)) {
      for (const sig of u.states) {
        if (ESTADOS_META[sig]) out.add(sig);
      }
    }
  }
  return out;
}

function getEffectiveSelectedStates() {
  if (state.selectedStates.size > 0) return state.selectedStates;
  if (state.selectedLandscapeUnits.size > 0) return getLandscapeUnitStatesSet();
  return state.selectedStates;
}

function getZeroResultsReason() {
  if (state.selectedSources.size === 0) {
    return "No hay ninguna base de datos seleccionada en el panel izquierdo (Bases de Datos y Fuentes).";
  }
  if (state.selectedBioStatuses.size === 0) {
    return "No hay ninguna categoría activa en Estatus Biogeográfico.";
  }
  if (getEffectiveSelectedStates().size === 0) {
    return "No hay ninguna entidad federal ni unidad de paisaje seleccionada.";
  }
  if (state.threatMode === "threatened" && (state.thSpecificCats.size === 0 || (!state.thLr && !state.thIucn))) {
    return "Activa al menos una fuente (Huérfano et al., 2020 o IUCN, 2026) y una categoría de conservación.";
  }
  return "No hay especies válidas que coincidan con la combinación actual de filtros.";
}

function slugifyFilename(str) {
  return String(str || "venezuela")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-zA-Z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .toLowerCase();
}

function formatAltitudeText(sp, emptyText = "Sin altitud registrada") {
  if (sp.altMin !== null && sp.altMax !== null) {
    if (sp.altMin === sp.altMax) return `${fmtNum(sp.altMin)} m s.n.m.`;
    return `${fmtNum(sp.altMin)} – ${fmtNum(sp.altMax)} m s.n.m.`;
  }
  if (sp.altMax !== null) return `Hasta ${fmtNum(sp.altMax)} m s.n.m.`;
  if (sp.altMin !== null) return `Desde ${fmtNum(sp.altMin)} m s.n.m.`;
  return emptyText;
}

function formatAltitudeShort(sp) {
  if (sp.altMin !== null && sp.altMax !== null) {
    if (sp.altMin === sp.altMax) return `${fmtNum(sp.altMin)}`;
    return `${fmtNum(sp.altMin)}–${fmtNum(sp.altMax)}`;
  }
  if (sp.altMax !== null) return `≤ ${fmtNum(sp.altMax)}`;
  if (sp.altMin !== null) return `≥ ${fmtNum(sp.altMin)}`;
  return "Sin registro";
}

function formatAltPair(aMin, aMax) {
  const hasMin = aMin !== null && aMin !== undefined && !isNaN(aMin);
  const hasMax = aMax !== null && aMax !== undefined && !isNaN(aMax);
  if (hasMin && hasMax) {
    return Number(aMin) === Number(aMax) ? `${fmtNum(aMin)} m` : `${fmtNum(aMin)} – ${fmtNum(aMax)} m`;
  }
  if (hasMax) return `hasta ${fmtNum(aMax)} m`;
  if (hasMin) return `desde ${fmtNum(aMin)} m`;
  return "sin cota registrada";
}

function formatStatesFull(siglasArr) {
  if (!Array.isArray(siglasArr) || siglasArr.length === 0) return "";
  return siglasArr.map((s) => (ESTADOS_META[s] ? `${ESTADOS_META[s].nombre} (${s})` : s)).join(", ");
}

function getEndemicSourcesList(sp) {
  const list = [];
  if (sp.endCat) list.push("Nuevo Catálogo de la Flora Vascular de Venezuela (Hokche et al., 2008)");
  if (sp.endLr) list.push("Libro Rojo de la Flora Venezolana (Huérfano et al., 2020)");
  if (sp.endPowo) list.push("WCVP / POWO (Govaerts, 2026)");
  return list;
}

function getEndemicBadgeHTML(sp) {
  if (sp.bioStatus === 0) {
    const srcs = getEndemicSourcesList(sp);
    if (srcs.length >= 2) {
      return `<span class="status-pill pill-endemic-both">Endémica de Venezuela — Fuentes: ${srcs.join(" y ")}</span>`;
    }
    if (srcs.length === 1) {
      return `<span class="status-pill pill-endemic-powo">Endémica de Venezuela — Fuente: ${srcs[0]}</span>`;
    }
    return `<span class="status-pill pill-endemic-powo">Endémica de Venezuela</span>`;
  }
  if (sp.bioStatus === 2) {
    return `<span class="status-pill pill-intro">Introducida / Naturalizada en Venezuela (Govaerts, 2026)</span>`;
  }
  if (sp.bioStatus === 3) {
    return `<span class="status-pill pill-cult">Cultivada en Venezuela (Govaerts, 2026)</span>`;
  }
  if (sp.endCat || sp.endLr) {
    const hist = [];
    if (sp.endCat) hist.push("Hokche et al. (2008)");
    if (sp.endLr) hist.push("Huérfano et al. (2020)");
    return `<span class="status-pill pill-native">Nativa de Venezuela (Govaerts, 2026) · Citada como endémica en ${hist.join(" y ")}</span>`;
  }
  return `<span class="status-pill pill-native">Nativa de Venezuela (No Endémica)</span>`;
}

function getBiogeoText(sp) {
  if (sp.bioStatus === 0) {
    const srcs = getEndemicSourcesList(sp);
    return srcs.length > 0 ? `Endémica — ${srcs.join(" | ")}` : "Endémica de Venezuela";
  }
  if (sp.bioStatus === 2) return "Introducida / Naturalizada";
  if (sp.bioStatus === 3) return "Cultivada";
  return "Nativa de Venezuela (No Endémica)";
}

function getPowoUrl(spOrName) {
  if (spOrName && typeof spOrName === "object") {
    if (spOrName.powoId) {
      return `https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:${encodeURIComponent(spOrName.powoId)}`;
    }
    return `https://powo.science.kew.org/results?q=${encodeURIComponent(spOrName.name).replace(/%20/g, "+")}`;
  }
  return `https://powo.science.kew.org/results?q=${encodeURIComponent(String(spOrName || "")).replace(/%20/g, "+")}`;
}

function getIucnUrl(sp) {
  if (sp.iuUrl) return `https://www.iucnredlist.org/species/${sp.iuUrl}`;
  return `https://www.iucnredlist.org/search?query=${encodeURIComponent(sp.name)}&searchType=species`;
}

function renderSourceTagsHTML(srcIdxs) {
  if (!RAW_META || !RAW_META.fuentes || !srcIdxs || !srcIdxs.length) return "—";
  return srcIdxs
    .map((idx) => `<span class="source-tag">${escapeHtml(getSourceShortName(RAW_META.fuentes[idx] || ""))}</span>`)
    .join("");
}

function getSourceNamesText(srcIdxs) {
  if (!RAW_META || !RAW_META.fuentes || !srcIdxs || !srcIdxs.length) return "";
  return srcIdxs.map((idx) => getSourceShortName(RAW_META.fuentes[idx] || "")).filter(Boolean).join(" | ");
}




function isBaseSourceIdx(si) {
  const u = String((RAW_META && RAW_META.fuentes && RAW_META.fuentes[si]) || "")
    .normalize("NFD").replace(/[\u0300-\u036f]/g, "").toUpperCase();
  return (
    u.includes("HOKCHE") ||
    u.includes("NUEVO CATALOGO") ||
    u.includes("CATALOGO DE LA FLORA") ||
    u.includes("WCVP") ||
    u.includes("POWO") ||
    u.includes("GOVAERTS") ||
    u.includes("GBIF") ||
    u.includes("PTERIDO")
  );
}

function speciesHasBaseSourceKeyword(sp, keywordUpper) {
  if (!RAW_META || !RAW_META.fuentes) return false;
  return (sp.srcIdxs || []).some((i) => String(RAW_META.fuentes[i] || "").toUpperCase().includes(keywordUpper));
}

function getStateElevationBounds(sig) {
  const min = ESTADOS_MIN_ALT[sig] ?? 0;
  const max = ESTADOS_META[sig]?.max_alt ?? 5000;
  return { min, max };
}

function getAltitudeStateDiscrepancy(sp) {
  if (sp.altMin === null && sp.altMax === null) return null;
  if (!sp.states || sp.states.length === 0) return null;

  const effStates = getEffectiveSelectedStates();
  const isFilteredByState = effStates.size > 0 && effStates.size < 24;
  const targetStates = isFilteredByState
    ? sp.states.filter((s) => effStates.has(s))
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

  if (!totallyOutside) return null;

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

  return `El registro de altura (${altTxt}) corresponde a lo reportado en ${refTxt}, pero queda fuera del rango altitudinal ${statePhrase} (${fmtNum(stMin)}–${fmtNum(stMax)} m s.n.m.).`;
}

// ==========================================================================
// CARGA BAJO DEMANDA DE OCURRENCIAS GPS Y DETALLE DE FICHAS
// ==========================================================================
function ensureGpsLoaded() {
  if (GPS_BY_SPECIES) return Promise.resolve(GPS_BY_SPECIES);
  if (GPS_LOAD_PROMISE) return GPS_LOAD_PROMISE;

  GPS_LOAD_PROMISE = fetch("data/ocurrencias_gps.json")
    .then((res) => (res.ok ? res.json() : null))
    .then((json) => {
      const idxMap = new Map();
      if (json && Array.isArray(json.points)) {
        for (const pt of json.points) {
          const spId = pt[0];
          let arr = idxMap.get(spId);
          if (!arr) {
            arr = [];
            idxMap.set(spId, arr);
          }
          arr.push({ lat: pt[1], lon: pt[2], src: pt[3] || "G", cnt: pt[4] || 1 });
        }
      }
      GPS_BY_SPECIES = idxMap;
      return GPS_BY_SPECIES;
    })
    .catch(() => {
      GPS_BY_SPECIES = new Map();
      return GPS_BY_SPECIES;
    });

  return GPS_LOAD_PROMISE;
}

function ensureFichasDetalleLoaded() {
  if (FICHAS_DETALLE !== null) return Promise.resolve(FICHAS_DETALLE);
  if (FICHAS_LOAD_PROMISE) return FICHAS_LOAD_PROMISE;

  FICHAS_LOAD_PROMISE = fetch("data/fichas_detalle.json")
    .then((res) => (res.ok ? res.json() : false))
    .then((json) => {
      FICHAS_DETALLE = json && json.species ? json : false;
      return FICHAS_DETALLE;
    })
    .catch(() => {
      FICHAS_DETALLE = false;
      return false;
    });

  return FICHAS_LOAD_PROMISE;
}

// ==========================================================================
// SINCRONIZACIÓN DE DISTRIBUCIONES POR FUENTE ACTIVA Y ÁMBITO REGIONAL
// ==========================================================================
function syncEffectiveSpeciesDistributions() {
  const baseCount = getBaseSourcesCount();

  for (const sp of ALL_SPECIES) {
    const hasReg = sp.regStatesMap && sp.regStatesMap.size > 0;
    if (!hasReg) {
      if (sp.baseStates) {
        sp.states = sp.baseStates;
        sp.altMin = sp.baseAltMin;
        sp.altMax = sp.baseAltMax;
      }
      continue;
    }

    const baseSrcs = sp.baseSrcIdxs || [];
    const hasActiveBase = baseSrcs.some((idx) => idx < baseCount && state.selectedSources.has(idx));
    const activeRegIdxs = [];
    for (const rIdx of sp.regStatesMap.keys()) {
      if (state.selectedSources.has(rIdx)) activeRegIdxs.push(rIdx);
    }

    const stSet = new Set();
    let minA = Infinity;
    let maxA = -Infinity;
    let hasAlt = false;

    const addAlt = (aMin, aMax) => {
      if (aMin !== null && aMin !== undefined && !isNaN(aMin)) {
        minA = Math.min(minA, Number(aMin));
        hasAlt = true;
      }
      if (aMax !== null && aMax !== undefined && !isNaN(aMax)) {
        maxA = Math.max(maxA, Number(aMax));
        hasAlt = true;
      }
    };

    if (hasActiveBase || activeRegIdxs.length === 0) {
      for (const s of (sp.baseStates || [])) stSet.add(s);
      addAlt(sp.baseAltMin, sp.baseAltMax);
    }

    for (const rIdx of activeRegIdxs) {
      for (const s of (sp.regStatesMap.get(rIdx) || [])) stSet.add(s);
      const rAlt = sp.regAltMap ? sp.regAltMap.get(rIdx) : null;
      if (rAlt) addAlt(rAlt.min, rAlt.max);
    }

    sp.states = [...stSet].sort();
    sp.altMin = (hasAlt && isFinite(minA)) ? minA : null;
    sp.altMax = (hasAlt && isFinite(maxA)) ? maxA : null;
  }
}

function buildRegionalFocusSpec() {
  const works = ACTIVE_REGIONAL_WORKS_META;
  if (!works || works.length === 0) return null;

  const selectedBaseCount = getSelectedBaseSourcesCount();
  const ids = works.map((m) => m.id_obra).filter(Boolean);
  const statesSet = new Set();
  for (const m of works) {
    for (const s of (m.estados || [])) {
      if (ESTADOS_META[s]) statesSet.add(s);
    }
  }

  let allHaveAlt = true;
  let fMin = Infinity;
  let fMax = -Infinity;
  for (const m of works) {
    const hasMin = m.alt_min !== null && m.alt_min !== undefined && !isNaN(m.alt_min);
    const hasMax = m.alt_max !== null && m.alt_max !== undefined && !isNaN(m.alt_max);
    if (!hasMin && !hasMax) {
      allHaveAlt = false;
      break;
    }
    if (hasMin) fMin = Math.min(fMin, Number(m.alt_min));
    if (hasMax) fMax = Math.max(fMax, Number(m.alt_max));
  }

  const altMin = (allHaveAlt && isFinite(fMin)) ? fMin : null;
  const altMax = (allHaveAlt && isFinite(fMax)) ? fMax : null;

  if (works.length > 5 && selectedBaseCount > 0 && statesSet.size >= 20) {
    return null;
  }

  let rawLabel = "";
  if (works.length === 1) {
    const title = String(works[0].titulo || works[0].id_obra || "");
    rawLabel = title.length > 62 ? `${title.slice(0, 59)}…` : title;
  } else {
    rawLabel = `${works.length} obras bibliográficas activas`;
  }

  return {
    ids,
    states: [...statesSet].sort(),
    altMin,
    altMax,
    label: escapeHtml(rawLabel)
  };
}

// ==========================================================================
// INICIALIZACIÓN
// ==========================================================================
document.addEventListener("DOMContentLoaded", async () => {
  try {
    const resp = await fetch("data/flora.json");
    if (!resp.ok) throw new Error("No se pudo cargar data/flora.json");
    const json = await resp.json();

    RAW_META = json.meta;
    if (!RAW_META.fuentes || RAW_META.fuentes.length === 0) {
      RAW_META.fuentes = ["Nuevo Catálogo (2008)"];
    }

    SPECIES_BY_ID = new Map();
    ALL_SPECIES = json.species.map((arr) => {
      const lrCode = arr[7];
      const iuCode = arr[9];
      const cladoId = arr[17] ?? 0;
      const baseStates = Array.isArray(arr[15]) ? [...arr[15]] : [];
      const baseSrcIdxs = Array.isArray(arr[20]) ? [...arr[20]] : [0];
      const sp = {
        id: arr[0],
        family: RAW_META.familias[arr[1]],
        genus: arr[2],
        name: arr[3],
        habit: RAW_META.habitos[arr[4]],
        endCat: arr[5] === 1,
        endLr: arr[6] === 1,
        endPowo: arr[21] === 1,
        lrCode,
        lrExtra: arr[8] || "",
        lrTrace: arr[24] || "",
        iuCode,
        iuAcc: arr[10] || "",
        iuTipo: arr[11] || "",
        iuUrl: arr[12] || "",
        altMin: arr[13],
        altMax: arr[14],
        states: baseStates,
        baseStates: [...baseStates],
        baseAltMin: arr[13],
        baseAltMax: arr[14],
        baseSrcIdxs: [...baseSrcIdxs],
        regStatesMap: new Map(),
        regAltMap: new Map(),
        regNotesMap: new Map(),
        note: arr[16] || "",
        cladoId,
        clade: RAW_META.clados[cladoId] || "Plantas Vasculares",
        vernEs: arr[18] || "",
        powoId: arr[19] || "",
        srcIdxs: baseSrcIdxs,
        synCount: arr[22] || 0,
        bioStatus: (arr[23] !== undefined && arr[23] !== null)
          ? Number(arr[23])
          : ((arr[5] === 1 || arr[6] === 1 || arr[21] === 1) ? 0 : 1),
        synonyms: [],
        lrThreatened: ["EX", "ER", "CR", "EN", "VU"].includes(lrCode),
        lrEvaluated: lrCode !== "NE",
        iuThreatened: ["EX", "EW", "CR", "EN", "VU"].includes(iuCode),
        iuEvaluated: iuCode !== "NE"
      };
      SPECIES_BY_ID.set(sp.id, sp);
      return sp;
    });

    ALL_GENERA_SORTED = [...new Set(ALL_SPECIES.map((s) => s.genus))].sort();
    TOTAL_GENERA_ALL = ALL_GENERA_SORTED.length;

    SYNONYMS_BY_SPECIES = new Map();
    ALL_SYNONYMS = (json.synonyms || []).map((arr) => {
      const syn = {
        synName: arr[0],
        accId: arr[1],
        statusLabel: arr[2] || "Sinónimo",
        srcIdxs: Array.isArray(arr[3]) ? arr[3] : [],
        origFamily: arr[4] || ""
      };
      const parentSp = SPECIES_BY_ID.get(syn.accId);
      if (parentSp) {
        parentSp.synonyms.push(syn);
        if (!SYNONYMS_BY_SPECIES.has(parentSp.id)) {
          SYNONYMS_BY_SPECIES.set(parentSp.id, []);
        }
        SYNONYMS_BY_SPECIES.get(parentSp.id).push(syn);
      }
      return syn;
    });

    RAW_META.fuentes.forEach((_, idx) => state.selectedSources.add(idx));

    const captionEl = document.getElementById("conservation-version-caption");
    if (captionEl) {
      captionEl.textContent = RAW_META.iucn_cargada
        ? `Cruce activo sobre ${fmtNum(ALL_SPECIES.length)} especies vasculares válidas (Govaerts, 2026) con IUCN Red List (IUCN, 2026; versión ${RAW_META.iucn_version}) y el Libro Rojo de la Flora Venezolana (Huérfano et al., 2020) como capas de conservación. Los ${fmtNum(ALL_SYNONYMS.length)} sinónimos vinculados no duplican conteos.`
        : `Datos reconciliados bajo WCVP / POWO (Govaerts, 2026; ${fmtNum(ALL_SPECIES.length)} especies válidas) y el Libro Rojo de la Flora Venezolana (Huérfano et al., 2020).`;
    }

    if (window.FloraPortalAPI) window.FloraPortalAPI.captureBaseSnapshot();
    initSidebarUI();
    initTabsAndEvents();

    const basemapSel = document.getElementById("map-basemap");
    if (basemapSel) state.mapBasemap = basemapSel.value;

    mapManager = new FloraMapManager();
    mapManager.currentBasemap = state.mapBasemap;
    mapManager.onGpsPointClick = (spId) => openSpeciesDossier(spId);
    const layerStatus = await mapManager.loadLayers();

    const rawUnits = mapManager.getLandscapeUnitsMeta() || [];
    const nameFreq = new Map();
    for (const u of rawUnits) {
      nameFreq.set(u.name, (nameFreq.get(u.name) || 0) + 1);
    }
    UP_META_LIST = rawUnits
      .map((u) => ({
        ...u,
        displayName: nameFreq.get(u.name) > 1 ? `${u.name} (${u.region})` : u.name
      }))
      .sort((a, b) => a.displayName.localeCompare(b.displayName, "es"));

    UP_BY_ID = new Map();
    for (const u of UP_META_LIST) UP_BY_ID.set(u.id, u);
    renderLandscapeUnitsChecklist();

    const badgeEl = document.getElementById("gis-layer-status");
    if (badgeEl) {
      if (layerStatus.qgisLandscapeUnits && layerStatus.qgisAltitude) {
        badgeEl.textContent = "Capas QGIS activas: Estados y DEM (200 m)";
      } else if (layerStatus.qgisStates && layerStatus.qgisAltitude) {
        badgeEl.textContent = "Capas QGIS activas: Estados y DEM (200 m)";
      } else if (layerStatus.qgisStates) {
        badgeEl.textContent = "Capa QGIS activa: Estados (DEM pendiente)";
      } else {
        badgeEl.textContent = "Vista vectorial base";
      }
    }

    mapManager.initMainMap("main-map", () => {
      applyFiltersAndRender();
    });

    applyFiltersAndRender();
    if (window.RegionalesModule) window.RegionalesModule.init();
  } catch (err) {
    console.error(err);
    alert("Error cargando los datos del portal: " + err.message);
  } finally {
    document.getElementById("loading-overlay").classList.add("hidden");
  }
});

// ==========================================================================
// NAVEGACIÓN DIRECTA A LA FICHA DE UNA ESPECIE
// ==========================================================================
function switchToMainTab(tabId) {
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
}

function openSpeciesDossier(speciesId) {
  const sp = SPECIES_BY_ID.get(Number(speciesId));
  if (!sp) return;

  state.activeLetter = sp.family ? sp.family[0] : "A";
  state.activeFamily = sp.family;
  state.activeGenus = sp.genus;
  state.activeSpeciesId = sp.id;

  const autoInp = document.getElementById("dossier-auto-input");
  if (autoInp) autoInp.value = sp.name;

  switchToMainTab("tab-dossier");
  renderDossierAlphabetAndFamilies();
  renderSpeciesDossierCard(sp);

  setTimeout(() => {
    const target = document.getElementById("dossier-card-container");
    if (target) {
      const y = target.getBoundingClientRect().top + window.scrollY - 125;
      window.scrollTo({ top: Math.max(0, y), behavior: "smooth" });
    }
  }, 60);
}

// ==========================================================================
// CONSTRUCCIÓN Y ACTUALIZACIÓN DE CONTROLES DE BARRA LATERAL
// ==========================================================================
function updateNoStateAndNoAltLabels() {
  let totalNoState = 0;
  let totalNoAlt = 0;
  for (const sp of ALL_SPECIES) {
    if (sp.states.length === 0) totalNoState++;
    if (sp.altMin === null && sp.altMax === null) totalNoAlt++;
  }
  const elNoState = document.getElementById("lbl-include-no-state");
  if (elNoState) elNoState.textContent = `Incluir especies sin distribución estadal registrada (${fmtNum(totalNoState)} especies)`;
  const elNoAlt = document.getElementById("lbl-include-no-alt");
  if (elNoAlt) elNoAlt.textContent = `Incluir especies sin altitud registrada (${fmtNum(totalNoAlt)} especies)`;
}

function renderLandscapeUnitsChecklist() {
  const upGroup = document.getElementById("up-filter-group");
  const upContainer = document.getElementById("up-checklist");
  if (!upContainer) return;

  if (UP_META_LIST.length === 0) {
    if (upGroup) upGroup.classList.add("hidden");
    return;
  }

  if (upGroup) upGroup.classList.remove("hidden");
  upContainer.innerHTML = UP_META_LIST.map((u) => {
    const chk = state.selectedLandscapeUnits.has(u.id) ? "checked" : "";
    const altTxt = `${fmtNum(u.altMinDem)}–${u.altMaxDem >= 4600 ? "4.600+" : fmtNum(u.altMaxDem)} m`;
    const stNames = u.states.map((s) => ESTADOS_META[s]?.nombre || s).join(", ");
    const tip = escapeAttr(`${u.displayName} · Altitud DEM: ${altTxt} · Estados (${u.states.length}): ${stNames}`);
    return `
      <label class="check-item" title="${tip}">
        <input type="checkbox" class="chk-up" value="${escapeAttr(u.id)}" ${chk} />
        <span>${escapeHtml(u.displayName)} <span style="color:#64748b;font-size:11px;">(${altTxt})</span></span>
      </label>
    `;
  }).join("");
}

function refreshSidebarDynamicCounts() {
  if (!RAW_META) return;

  const baseCount = getBaseSourcesCount();
  const srcCounts = new Array(baseCount).fill(0);
  const cladeCounts = new Array(RAW_META.clados.length).fill(0);
  const bioCounts = [0, 0, 0, 0];
  let totalEndCat = 0, totalEndLr = 0, totalEndPowo = 0;

  for (const sp of ALL_SPECIES) {
    for (const si of sp.srcIdxs) {
      if (si < baseCount && srcCounts[si] !== undefined) srcCounts[si]++;
    }
    if (cladeCounts[sp.cladoId] !== undefined) cladeCounts[sp.cladoId]++;
    if (bioCounts[sp.bioStatus] !== undefined) bioCounts[sp.bioStatus]++;
    if (sp.endCat) totalEndCat++;
    if (sp.endLr) totalEndLr++;
    if (sp.endPowo) totalEndPowo++;
  }

  const bioLabels = [
    `Endémica de Venezuela (${fmtNum(bioCounts[0])})`,
    `Nativa de Venezuela (No Endémica) (${fmtNum(bioCounts[1])})`,
    `Introducida / Naturalizada (${fmtNum(bioCounts[2])})`,
    `Cultivada (${fmtNum(bioCounts[3])})`
  ];
  bioLabels.forEach((txt, idx) => {
    const el = document.getElementById(`lbl-bio-${idx}`);
    if (el) el.textContent = txt;
  });

  const srcContainer = document.getElementById("sources-checklist");
  if (srcContainer) {
    const baseFuentes = RAW_META.fuentes.slice(0, baseCount);
    srcContainer.innerHTML = baseFuentes.map((fname, idx) => {
      const m = getSourceMeta(fname);
      const tip = escapeAttr(`${m.fullName} — Haz clic para ver autoría y cita`);
      const chk = state.selectedSources.has(idx) ? "checked" : "";
      return `
      <div class="check-info-row">
        <label class="check-item">
          <input type="checkbox" class="chk-source" value="${idx}" ${chk} />
          <span>${escapeHtml(m.shortName)} (${fmtNum(srcCounts[idx])})</span>
        </label>
        <button type="button" class="source-info-dot info-popover-btn" data-info-key="src-${idx}" aria-label="Referencia de ${escapeAttr(m.shortName)}" title="${tip}">i</button>
      </div>
    `;
    }).join("");
  }

  const srcNotesBody = document.getElementById("sources-notes-body");
  if (srcNotesBody) {
    const baseFuentes = RAW_META.fuentes.slice(0, baseCount);
    srcNotesBody.innerHTML = baseFuentes.map((fname) => {
      const m = getSourceMeta(fname);
      return `
        <div class="source-note-item">
          <strong>${escapeHtml(m.shortName)} — ${escapeHtml(m.fullName)}</strong>
          <div>${escapeHtml(m.info)}</div>
        </div>
      `;
    }).join("");
  }

  const cladesContainer = document.getElementById("clades-checklist");
  if (cladesContainer) {
    cladesContainer.innerHTML = RAW_META.clados.map((cname, idx) => {
      const chk = state.selectedClades.has(idx) ? "checked" : "";
      return `
      <label class="check-item">
        <input type="checkbox" class="chk-clade" value="${idx}" ${chk} />
        <span>${escapeHtml(cname)} (${fmtNum(cladeCounts[idx])})</span>
      </label>
    `;
    }).join("");
  }

  const elEndCat = document.getElementById("lbl-end-cat");
  const elEndLr = document.getElementById("lbl-end-lr");
  const elEndPowo = document.getElementById("lbl-end-powo");
  if (elEndCat) elEndCat.textContent = `Nuevo Catálogo (Hokche et al., 2008) — [${fmtNum(totalEndCat)} especies]`;
  if (elEndLr) elEndLr.textContent = `Libro Rojo de la Flora (Huérfano et al., 2020) — [${fmtNum(totalEndLr)} especies]`;
  if (elEndPowo) elEndPowo.textContent = `WCVP / POWO (Govaerts, 2026) — [${fmtNum(totalEndPowo)} especies]`;

  updateNoStateAndNoAltLabels();
  updateSourcesCountLabel();
}

function initSidebarUI() {
  const btnSrcVeEl = document.getElementById("btn-sources-ve");
  if (btnSrcVeEl) btnSrcVeEl.textContent = "Con detalle estadal";

  refreshSidebarDynamicCounts();

  const statesContainer = document.getElementById("states-checklist");
  statesContainer.innerHTML = "";
  const sortedStates = Object.entries(ESTADOS_META).sort((a, b) => a[1].nombre.localeCompare(b[1].nombre, "es"));
  sortedStates.forEach(([sig, info]) => {
    const lbl = document.createElement("label");
    lbl.className = "check-item";
    lbl.innerHTML = `<input type="checkbox" class="chk-state" value="${sig}" checked /> <span>${escapeHtml(info.nombre)} (${sig})</span>`;
    statesContainer.appendChild(lbl);
  });
  updateStatesCountLabel();

  const habitsContainer = document.getElementById("habits-checklist");
  habitsContainer.innerHTML = "";
  RAW_META.habitos.forEach((h) => {
    const lbl = document.createElement("label");
    lbl.className = "check-item";
    lbl.innerHTML = `<input type="checkbox" class="chk-habit" value="${escapeAttr(h)}" /> <span>${escapeHtml(h)}</span>`;
    habitsContainer.appendChild(lbl);
  });

  renderThreatCategoryPills();
}

function updateSourcesCountLabel() {
  const el = document.getElementById("sources-count-label");
  if (!el || !RAW_META) return;
  const baseCount = getBaseSourcesCount();
  const selectedBase = getSelectedBaseSourcesCount();
  if (selectedBase === baseCount) {
    el.textContent = `Todas las fuentes (${baseCount})`;
  } else if (selectedBase === 0) {
    el.textContent = "Ninguna fuente base seleccionada";
  } else {
    el.textContent = `${selectedBase} de ${baseCount} fuentes activas`;
  }
}

function syncSourcesCheckboxes() {
  document.querySelectorAll(".chk-source").forEach((chk) => {
    chk.checked = state.selectedSources.has(Number(chk.value));
  });
  updateSourcesCountLabel();
}

function updateEndemicModeVisibility() {
  const activeCount = (state.endCat ? 1 : 0) + (state.endLr ? 1 : 0) + (state.endPowo ? 1 : 0);
  document.getElementById("endemic-mode-wrap").classList.toggle("hidden", activeCount < 2);
}

function updateBiogeoUI() {
  document.querySelectorAll(".chk-biogeo").forEach((chk) => {
    chk.checked = state.selectedBioStatuses.has(Number(chk.value));
  });
  const s = state.selectedBioStatuses;
  const lbl = document.getElementById("biogeo-count-label");
  if (lbl) {
    if (s.size === 4) lbl.textContent = "Las 4 categorías (incl. Cultivadas)";
    else if (s.size === 3 && s.has(0) && s.has(1) && s.has(2)) lbl.textContent = "Silvestres (sin cultivadas)";
    else if (s.size === 1 && s.has(0)) lbl.textContent = "Solo Endémicas de Venezuela";
    else if (s.size === 1 && s.has(3)) lbl.textContent = "Solo Cultivadas";
    else if (s.size === 0) lbl.textContent = "Ninguna categoría seleccionada";
    else lbl.textContent = `${s.size} categorías activas`;
  }
  const onlyEndemic = s.size === 1 && s.has(0);
  document.getElementById("endemic-sources-panel").classList.toggle("hidden", !onlyEndemic);
}

function renderThreatCategoryPills() {
  const container = document.getElementById("threat-cat-pills");
  if (!container) return;

  container.innerHTML = ALL_EVAL_CATS.map((c) => {
    const active = state.thSpecificCats.has(c) ? "active" : "";
    const info = CATEGORIAS_INFO[c];
    const tip = info ? escapeAttr(`${info.label}: ${info.desc}`) : c;
    return `<button type="button" class="cat-toggle-btn ${active}" data-cat="${c}" title="${tip}">${c}</button>`;
  }).join("");

  container.querySelectorAll(".cat-toggle-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const cat = btn.dataset.cat;
      if (state.thSpecificCats.has(cat)) state.thSpecificCats.delete(cat);
      else state.thSpecificCats.add(cat);
      renderThreatCategoryPills();
      resetResultPages();
      applyFiltersAndRender();
    });
  });
}

function applyLandscapeUnitSelectionToStates() {
  if (state.selectedLandscapeUnits.size === 0) {
    state.selectedStates = new Set(Object.keys(ESTADOS_META));
    syncStatesCheckboxes();
    return;
  }

  const unitStates = getLandscapeUnitStatesSet();
  if (unitStates.size > 0) {
    state.selectedStates = unitStates;
    syncStatesCheckboxes();
  }
}

function setCatalogSubView(viewKey) {
  state.catalogSubView = viewKey;
  document.querySelectorAll(".cat-subtab-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.catview === viewKey);
  });
  document.querySelectorAll(".cat-subview-panel").forEach((p) => {
    p.classList.toggle("active", p.id === `catview-${viewKey}`);
  });
}

function resetResultPages() {
  state.currentPage = 1;
  state.tablePage = 1;
  state.synPage = 1;
}

function initTabsAndEvents() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchToMainTab(btn.dataset.tab));
  });

  document.querySelectorAll(".cat-subtab-btn").forEach((btn) => {
    btn.addEventListener("click", () => setCatalogSubView(btn.dataset.catview));
  });

  document.addEventListener("click", (e) => {
    const spTrigger = e.target.closest("[data-open-species-id]");
    if (spTrigger) {
      e.preventDefault();
      openSpeciesDossier(Number(spTrigger.dataset.openSpeciesId));
      return;
    }

    const infoBtn = e.target.closest(".info-popover-btn");
    if (infoBtn) {
      e.preventDefault();
      e.stopPropagation();
      showInfoPopover(infoBtn, infoBtn.dataset.infoKey);
      return;
    }

    const pop = document.getElementById("info-popover");
    if (pop && !pop.classList.contains("hidden")) {
      if (e.target.closest("#info-popover-close") || !e.target.closest("#info-popover")) {
        pop.classList.add("hidden");
        pop.dataset.activeKey = "";
      }
    }

    if (!e.target.closest(".autocomplete-wrap")) {
      const dd1 = document.getElementById("filter-taxon-dropdown");
      const dd2 = document.getElementById("dossier-auto-dropdown");
      if (dd1) dd1.classList.add("hidden");
      if (dd2) dd2.classList.add("hidden");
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

  window.addEventListener("resize", () => {
    if (chartConservation) chartConservation.resize();
    if (chartFamilies) chartFamilies.resize();
    if (chartHabits) chartHabits.resize();
  });

  setupGlobalTaxonAutocomplete();

  const srcList = document.getElementById("sources-checklist");
  if (srcList) {
    srcList.addEventListener("change", (e) => {
      if (e.target.classList.contains("chk-source")) {
        const idx = Number(e.target.value);
        if (e.target.checked) state.selectedSources.add(idx);
        else state.selectedSources.delete(idx);
        updateSourcesCountLabel();
        resetResultPages();
        applyFiltersAndRender();
      }
    });
  }

  document.getElementById("btn-sources-all")?.addEventListener("click", () => {
    const baseCount = getBaseSourcesCount();
    for (let idx = 0; idx < baseCount; idx++) state.selectedSources.add(idx);
    syncSourcesCheckboxes();
    resetResultPages();
    applyFiltersAndRender();
  });

  document.getElementById("btn-sources-ve")?.addEventListener("click", () => {
    const baseCount = getBaseSourcesCount();
    for (let idx = 0; idx < baseCount; idx++) {
      const name = RAW_META.fuentes[idx] || "";
      if (!name.toUpperCase().includes("WCVP")) state.selectedSources.add(idx);
      else state.selectedSources.delete(idx);
    }
    syncSourcesCheckboxes();
    resetResultPages();
    applyFiltersAndRender();
  });

  document.getElementById("clades-checklist")?.addEventListener("change", (e) => {
    if (e.target.classList.contains("chk-clade")) {
      const idx = Number(e.target.value);
      if (e.target.checked) state.selectedClades.add(idx);
      else state.selectedClades.delete(idx);
      document.getElementById("clades-count-label").textContent =
        state.selectedClades.size === 0 ? "Todos los grupos vasculares" : `${state.selectedClades.size} grupo(s) activo(s)`;
      resetResultPages();
      applyFiltersAndRender();
    }
  });

  document.getElementById("btn-clades-clear")?.addEventListener("click", () => {
    state.selectedClades.clear();
    document.querySelectorAll(".chk-clade").forEach((c) => (c.checked = false));
    document.getElementById("clades-count-label").textContent = "Todos los grupos vasculares";
    resetResultPages();
    applyFiltersAndRender();
  });

  document.getElementById("biogeo-checklist")?.addEventListener("change", (e) => {
    if (e.target.classList.contains("chk-biogeo")) {
      const val = Number(e.target.value);
      if (e.target.checked) state.selectedBioStatuses.add(val);
      else state.selectedBioStatuses.delete(val);
      updateBiogeoUI();
      resetResultPages();
      applyFiltersAndRender();
    }
  });

  document.getElementById("btn-biogeo-wild")?.addEventListener("click", () => {
    state.selectedBioStatuses = new Set([0, 1, 2]);
    updateBiogeoUI();
    resetResultPages();
    applyFiltersAndRender();
  });

  document.getElementById("btn-biogeo-all")?.addEventListener("click", () => {
    state.selectedBioStatuses = new Set([0, 1, 2, 3]);
    updateBiogeoUI();
    resetResultPages();
    applyFiltersAndRender();
  });

  document.getElementById("btn-biogeo-end")?.addEventListener("click", () => {
    state.selectedBioStatuses = new Set([0]);
    updateBiogeoUI();
    resetResultPages();
    applyFiltersAndRender();
  });

  updateBiogeoUI();

  document.getElementById("chk-end-cat").addEventListener("change", (e) => {
    state.endCat = e.target.checked;
    updateEndemicModeVisibility();
    resetResultPages();
    applyFiltersAndRender();
  });

  document.getElementById("chk-end-lr").addEventListener("change", (e) => {
    state.endLr = e.target.checked;
    updateEndemicModeVisibility();
    resetResultPages();
    applyFiltersAndRender();
  });

  document.getElementById("chk-end-powo").addEventListener("change", (e) => {
    state.endPowo = e.target.checked;
    updateEndemicModeVisibility();
    resetResultPages();
    applyFiltersAndRender();
  });

  document.querySelectorAll("input[name='end-mode']").forEach((r) => {
    r.addEventListener("change", (e) => {
      state.endCombine = e.target.value;
      resetResultPages();
      applyFiltersAndRender();
    });
  });

  document.querySelectorAll("input[name='threat']").forEach((r) => {
    r.addEventListener("change", (e) => {
      state.threatMode = e.target.value;
      document.getElementById("threat-sources-panel").classList.toggle("hidden", state.threatMode === "all");
      if (state.threatMode === "threatened") {
        state.thSpecificCats = new Set(DEFAULT_THREAT_CATS);
        renderThreatCategoryPills();
      }
      resetResultPages();
      applyFiltersAndRender();
    });
  });

  document.getElementById("chk-th-lr").addEventListener("change", (e) => {
    state.thLr = e.target.checked;
    document.getElementById("threat-mode-wrap").classList.toggle("hidden", !(state.thLr && state.thIucn));
    resetResultPages();
    applyFiltersAndRender();
  });

  document.getElementById("chk-th-iucn").addEventListener("change", (e) => {
    state.thIucn = e.target.checked;
    document.getElementById("threat-mode-wrap").classList.toggle("hidden", !(state.thLr && state.thIucn));
    resetResultPages();
    applyFiltersAndRender();
  });

  document.querySelectorAll("input[name='th-mode']").forEach((r) => {
    r.addEventListener("change", (e) => {
      state.thCombine = e.target.value;
      resetResultPages();
      applyFiltersAndRender();
    });
  });

  document.getElementById("btn-states-all").addEventListener("click", () => {
    Object.keys(ESTADOS_META).forEach((s) => state.selectedStates.add(s));
    syncStatesCheckboxes();
    syncAltitudeSliderToStatesAndUp();
    resetResultPages();
    applyFiltersAndRender();
  });

  document.getElementById("btn-states-none").addEventListener("click", () => {
    state.selectedStates.clear();
    syncStatesCheckboxes();
    syncAltitudeSliderToStatesAndUp();
    resetResultPages();
    applyFiltersAndRender();
  });

  document.getElementById("states-checklist").addEventListener("change", (e) => {
    if (e.target.classList.contains("chk-state")) {
      const sig = e.target.value;
      if (e.target.checked) state.selectedStates.add(sig);
      else state.selectedStates.delete(sig);
      updateStatesCountLabel();
      syncAltitudeSliderToStatesAndUp();
      resetResultPages();
      applyFiltersAndRender();
    }
  });

  document.getElementById("chk-include-no-state").addEventListener("change", (e) => {
    state.includeNoState = e.target.checked;
    resetResultPages();
    applyFiltersAndRender();
  });

  document.getElementById("up-checklist")?.addEventListener("change", (e) => {
    if (e.target.classList.contains("chk-up")) {
      const upId = e.target.value;
      if (e.target.checked) state.selectedLandscapeUnits.add(upId);
      else state.selectedLandscapeUnits.delete(upId);
      applyLandscapeUnitSelectionToStates();
      syncAltitudeSliderToStatesAndUp();
      resetResultPages();
      applyFiltersAndRender();
    }
  });

  document.getElementById("btn-up-clear")?.addEventListener("click", () => {
    if (state.selectedLandscapeUnits.size === 0) return;
    state.selectedLandscapeUnits.clear();
    document.querySelectorAll(".chk-up").forEach((c) => (c.checked = false));
    applyLandscapeUnitSelectionToStates();
    syncAltitudeSliderToStatesAndUp();
    resetResultPages();
    applyFiltersAndRender();
  });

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
      let fastSiglas = Array.from(getEffectiveSelectedStates());
      if (ACTIVE_REGIONAL_FOCUS && ACTIVE_REGIONAL_FOCUS.states.length > 0 && ACTIVE_REGIONAL_FOCUS.states.length < 24) {
        const focusSet = new Set(ACTIVE_REGIONAL_FOCUS.states);
        fastSiglas = fastSiglas.filter((s) => focusSet.has(s));
      }
      mapManager.updateAltitudeFilterFast(state.altMin, state.altMax, fastSiglas, state.mapLayerMode);
    }
    clearTimeout(altDebounceTimer);
    altDebounceTimer = setTimeout(() => {
      resetResultPages();
      applyFiltersAndRender({ skipCamera: true });
    }, 100);
  };

  const onAltChange = (e) => {
    clearTimeout(altDebounceTimer);
    applyAltitudeSliderValues(e.target.id);
    resetResultPages();
    applyFiltersAndRender({ skipCamera: false });
  };

  rMin.addEventListener("input", onAltInput);
  rMax.addEventListener("input", onAltInput);
  rMin.addEventListener("change", onAltChange);
  rMax.addEventListener("change", onAltChange);
  updateDualRangeTrackVisual();

  document.getElementById("chk-include-no-alt").addEventListener("change", (e) => {
    state.includeNoAlt = e.target.checked;
    resetResultPages();
    applyFiltersAndRender();
  });

  document.getElementById("habits-checklist").addEventListener("change", (e) => {
    if (e.target.classList.contains("chk-habit")) {
      const h = e.target.value;
      if (e.target.checked) state.selectedHabits.add(h);
      else state.selectedHabits.delete(h);
      document.getElementById("habits-count-label").textContent =
        state.selectedHabits.size === 0 ? "Todas las formas de vida" : `${state.selectedHabits.size} seleccionada(s)`;
      resetResultPages();
      applyFiltersAndRender();
    }
  });

  document.getElementById("btn-habits-clear").addEventListener("click", () => {
    state.selectedHabits.clear();
    document.querySelectorAll(".chk-habit").forEach((c) => (c.checked = false));
    document.getElementById("habits-count-label").textContent = "Todas las formas de vida";
    resetResultPages();
    applyFiltersAndRender();
  });

  document.getElementById("map-layer-mode").addEventListener("change", (e) => {
    state.mapLayerMode = e.target.value === "states" ? "states" : "hybrid";
    updateMapFromState();
  });
  document.getElementById("map-metric").addEventListener("change", (e) => {
    state.mapMetric = e.target.value;
    if ((state.mapMetric === "alt-richness" || state.mapMetric === "elevation") && state.mapLayerMode === "states") {
      state.mapLayerMode = "hybrid";
      const layerSel = document.getElementById("map-layer-mode");
      if (layerSel) layerSel.value = "hybrid";
    }
    updateMapFromState();
  });
  document.getElementById("map-basemap").addEventListener("change", (e) => {
    state.mapBasemap = e.target.value;
    if (mapManager) {
      mapManager.setBasemap(state.mapBasemap, () => updateMapFromState({ skipCamera: true }));
    }
  });
  document.getElementById("chk-map-autofit").addEventListener("change", (e) => {
    state.mapAutoFit = e.target.checked;
    updateMapFromState();
  });

  document.getElementById("btn-download-map-png")?.addEventListener("click", () => {
    if (!mapManager) return;
    const { altMin, altMax } = computeEffectiveMapAltRange();
    const effStates = getEffectiveSelectedStates();
    const taxonTxt = state.taxonFilter ? state.taxonFilter.label : "Catálogo de Plantas Vasculares";
    const altTxt = `${fmtNum(altMin)}–${altMax >= 4600 ? "4.600+" : fmtNum(altMax)} m`;
    const slug = state.taxonFilter ? slugifyFilename(state.taxonFilter.value) : `alt_${altMin}_${altMax}`;
    mapManager.exportMapAsPNG({
      isMiniMap: false,
      title: `Catálogo Integrado de la Flora Vascular de Venezuela — ${taxonTxt}`,
      subtitle: `${fmtNum(FILTERED_SPECIES.length)} especies válidas (Govaerts, 2026) · ${effStates.size} estado(s) · Altitud: ${altTxt}`,
      altMin,
      altMax,
      filename: `mapa_flora_${slug}.png`
    });
  });

  document.getElementById("btn-download-map-geojson")?.addEventListener("click", () => {
    if (!mapManager) return;
    const { altMin, altMax } = computeEffectiveMapAltRange();
    const slug = state.taxonFilter ? slugifyFilename(state.taxonFilter.value) : `alt_${altMin}_${altMax}`;
    mapManager.exportFilteredGeoJSON({
      isMiniMap: false,
      filename: `mapa_flora_${slug}.geojson`
    });
  });

  document.getElementById("btn-prev-page").addEventListener("click", () => {
    if (state.currentPage > 1) {
      state.currentPage--;
      renderSpeciesCards();
    }
  });
  document.getElementById("btn-next-page").addEventListener("click", () => {
    const totalPages = Math.max(1, Math.ceil(FILTERED_SPECIES.length / state.pageSize));
    if (state.currentPage < totalPages) {
      state.currentPage++;
      renderSpeciesCards();
    }
  });

  document.getElementById("table-species-search")?.addEventListener("input", (e) => {
    state.tableSearch = e.target.value.trim().toLowerCase();
    state.tablePage = 1;
    renderSpeciesTablePaginated();
  });
  document.getElementById("table-page-size")?.addEventListener("change", (e) => {
    state.tablePageSize = Math.max(25, Number(e.target.value) || 50);
    state.tablePage = 1;
    renderSpeciesTablePaginated();
  });
  document.getElementById("btn-table-prev")?.addEventListener("click", () => {
    if (state.tablePage > 1) {
      state.tablePage--;
      renderSpeciesTablePaginated();
    }
  });
  document.getElementById("btn-table-next")?.addEventListener("click", () => {
    state.tablePage++;
    renderSpeciesTablePaginated();
  });

  document.getElementById("btn-syn-prev")?.addEventListener("click", () => {
    if (state.synPage > 1) {
      state.synPage--;
      renderSynonymsTablePaginated();
    }
  });
  document.getElementById("btn-syn-next")?.addEventListener("click", () => {
    state.synPage++;
    renderSynonymsTablePaginated();
  });

  setupDossierAutocomplete();
  document.getElementById("filter-genera-input").addEventListener("input", () => renderDossierGenera());
  document.getElementById("filter-species-input").addEventListener("input", () => renderDossierSpecies());

  document.querySelectorAll("input[name='cons-table-view']").forEach((r) => {
    r.addEventListener("change", (e) => {
      state.consTableView = e.target.value;
      renderConservationTab();
    });
  });

  document.getElementById("btn-export-csv").addEventListener("click", exportFilteredCSV);

  document.getElementById("btn-reset-filters").addEventListener("click", () => {
    state.taxonFilter = null;
    document.getElementById("filter-taxon-input").value = "";
    document.getElementById("active-taxon-chip").classList.add("hidden");
    document.getElementById("btn-clear-taxon").classList.add("hidden");

    const baseCount = getBaseSourcesCount();
    state.selectedSources.clear();
    for (let idx = 0; idx < baseCount; idx++) state.selectedSources.add(idx);
    syncSourcesCheckboxes();

    const hadRegionalMerged = RAW_META.fuentes.length > baseCount;
    if (window.RegionalesModule && typeof window.RegionalesModule.clearAll === "function") {
      window.RegionalesModule.clearAll({ skipSync: true });
    }
    const otherBibDetails = document.getElementById("other-bib-details");
    if (otherBibDetails) otherBibDetails.open = false;

    state.selectedClades.clear();
    document.querySelectorAll(".chk-clade").forEach((c) => (c.checked = false));
    document.getElementById("clades-count-label").textContent = "Todos los grupos vasculares";

    state.selectedBioStatuses = new Set([0, 1, 2]);
    state.endCat = true;
    state.endLr = true;
    state.endPowo = true;
    state.endCombine = "union";
    document.getElementById("chk-end-cat").checked = true;
    document.getElementById("chk-end-lr").checked = true;
    document.getElementById("chk-end-powo").checked = true;
    const endUnionRadio = document.querySelector("input[name='end-mode'][value='union']");
    if (endUnionRadio) endUnionRadio.checked = true;
    updateEndemicModeVisibility();
    updateBiogeoUI();

    state.threatMode = "all";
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

    state.selectedLandscapeUnits.clear();
    document.querySelectorAll(".chk-up").forEach((c) => (c.checked = false));

    Object.keys(ESTADOS_META).forEach((s) => state.selectedStates.add(s));
    syncStatesCheckboxes();
    state.includeNoState = true;
    document.getElementById("chk-include-no-state").checked = true;

    syncAltitudeSliderToStatesAndUp();
    state.includeNoAlt = true;
    document.getElementById("chk-include-no-alt").checked = true;

    state.selectedHabits.clear();
    document.querySelectorAll(".chk-habit").forEach((c) => (c.checked = false));
    document.getElementById("habits-count-label").textContent = "Todas las formas de vida";

    state.mapMetric = "richness";
    const metricSel = document.getElementById("map-metric");
    if (metricSel) metricSel.value = "richness";

    state.tableSearch = "";
    const tblSearch = document.getElementById("table-species-search");
    if (tblSearch) tblSearch.value = "";
    resetResultPages();

    if (hadRegionalMerged && window.FloraPortalAPI) {
      window.FloraPortalAPI.applyRegionalMerge([]);
    } else {
      applyFiltersAndRender();
    }
  });
}

function syncStatesCheckboxes() {
  document.querySelectorAll(".chk-state").forEach((chk) => {
    chk.checked = state.selectedStates.has(chk.value);
  });
  updateStatesCountLabel();
}

function updateStatesCountLabel() {
  const n = state.selectedStates.size;
  const el = document.getElementById("states-count-label");
  if (!el) return;
  if (n === 0 && state.selectedLandscapeUnits.size > 0) {
    const eff = getEffectiveSelectedStates();
    el.textContent = `0 manuales (usando ${eff.size} de la unidad de paisaje)`;
  } else {
    el.textContent = n === 1 ? "1 entidad federal seleccionada" : `${n} entidades federales seleccionadas`;
  }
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

function syncAltitudeSliderToStatesAndUp() {
  const rMin = document.getElementById("range-alt-min");
  const rMax = document.getElementById("range-alt-max");
  const noteEl = document.getElementById("alt-state-auto-note");
  const upNoteEl = document.getElementById("up-alt-coherence-note");
  const upLblEl = document.getElementById("up-count-label");
  if (!rMin || !rMax) return;

  const selStates = Array.from(getEffectiveSelectedStates());
  const selUps = Array.from(state.selectedLandscapeUnits).map((id) => UP_BY_ID.get(id)).filter(Boolean);

  if (upLblEl) {
    upLblEl.textContent = selUps.length === 0
      ? "Todas las unidades de paisaje"
      : selUps.length === 1
        ? `1 unidad: ${selUps[0].displayName}`
        : `${selUps.length} unidades seleccionadas`;
  }

  let boundMin = 0;
  let boundMax = 5000;
  let targetMin = 0;
  let targetMax = 5000;
  const infoParts = [];

  if (selStates.length > 0 && selStates.length < 24) {
    const stMin = Math.min(...selStates.map((s) => getStateElevationBounds(s).min));
    const stMax = Math.max(...selStates.map((s) => getStateElevationBounds(s).max));
    boundMin = stMin;
    boundMax = stMax;
    targetMin = stMin;
    targetMax = stMax;
    infoParts.push(
      selStates.length === 1
        ? `relieve de ${ESTADOS_META[selStates[0]]?.nombre || selStates[0]} (~${fmtNum(stMin)}–${fmtNum(stMax)} m)`
        : `${selStates.length} estados (~${fmtNum(stMin)}–${fmtNum(stMax)} m)`
    );
  }

  if (selUps.length > 0) {
    const upMin = Math.min(...selUps.map((u) => u.altMinDem));
    const upMax = Math.max(...selUps.map((u) => u.altMaxDem));
    boundMin = Math.min(boundMin, upMin);
    boundMax = Math.max(boundMax, upMax);
    targetMin = upMin;
    targetMax = upMax;
    infoParts.length = 0;
    infoParts.push(
      selUps.length === 1
        ? `${selUps[0].displayName} (${fmtNum(upMin)}–${upMax >= 4600 ? "4.600+" : fmtNum(upMax)} m DEM)`
        : `${selUps.length} unidades de paisaje (${fmtNum(upMin)}–${upMax >= 4600 ? "4.600+" : fmtNum(upMax)} m DEM)`
    );
  }

  boundMin = Math.max(0, Math.floor(boundMin / 50) * 50);
  boundMax = Math.min(5000, Math.ceil(boundMax / 50) * 50);
  if (boundMax <= boundMin) boundMax = Math.min(5000, boundMin + 50);

  targetMin = Math.max(boundMin, Math.floor(targetMin / 50) * 50);
  targetMax = Math.min(boundMax, Math.ceil(targetMax / 50) * 50);
  if (targetMax <= targetMin) targetMax = Math.min(boundMax, targetMin + 50);

  state.altBoundMin = boundMin;
  state.altBoundMax = boundMax;
  state.altMin = targetMin;
  state.altMax = targetMax;

  rMin.min = String(boundMin);
  rMin.max = String(boundMax);
  rMin.value = String(targetMin);
  rMax.min = String(boundMin);
  rMax.max = String(boundMax);
  rMax.value = String(targetMax);

  document.getElementById("alt-min-val").textContent = fmtNum(targetMin);
  document.getElementById("alt-max-val").textContent = fmtNum(targetMax);
  const bMinLbl = document.getElementById("alt-bound-min-lbl");
  const bMaxLbl = document.getElementById("alt-bound-max-lbl");
  if (bMinLbl) bMinLbl.textContent = `${fmtNum(boundMin)} m`;
  if (bMaxLbl) bMaxLbl.textContent = `${fmtNum(boundMax)} m`;

  if (noteEl) {
    if (infoParts.length > 0) {
      noteEl.textContent = `Rango ajustado a ${infoParts.join(" + ")}.`;
      noteEl.classList.remove("hidden");
    } else {
      noteEl.textContent = "";
      noteEl.classList.add("hidden");
    }
  }

  if (upNoteEl) {
    if (selUps.length === 1) {
      const u0 = selUps[0];
      const stTxt = u0.states.join(", ");
      const maxTxt = u0.altMaxDem >= 4600 ? "4.600+" : fmtNum(u0.altMaxDem);
      upNoteEl.textContent = `${u0.displayName} · Estados (${u0.states.length}): ${stTxt} · Altitud DEM: ${fmtNum(u0.altMinDem)}–${maxTxt} m`;
      upNoteEl.classList.remove("hidden");
    } else if (selUps.length > 1) {
      const maxTxt = targetMax >= 4600 ? "4.600+" : fmtNum(targetMax);
      upNoteEl.textContent = `${selUps.length} unidades activas · ${selStates.length} estado(s) · Altitud DEM: ${fmtNum(targetMin)}–${maxTxt} m`;
      upNoteEl.classList.remove("hidden");
    } else {
      upNoteEl.textContent = "";
      upNoteEl.classList.add("hidden");
    }
  }

  if (selUps.length > 0 && state.mapLayerMode === "states") {
    state.mapLayerMode = "hybrid";
    const layerSel = document.getElementById("map-layer-mode");
    if (layerSel) layerSel.value = "hybrid";
  }

  updateStatesCountLabel();
  updateDualRangeTrackVisual();
}

// ==========================================================================
// AUTOCOMPLETADO GLOBAL
// ==========================================================================
function setupGlobalTaxonAutocomplete() {
  const input = document.getElementById("filter-taxon-input");
  const dropdown = document.getElementById("filter-taxon-dropdown");
  const clearBtn = document.getElementById("btn-clear-taxon");
  const chip = document.getElementById("active-taxon-chip");

  input.addEventListener("input", () => {
    const q = input.value.trim().toLowerCase();
    clearBtn.classList.toggle("hidden", q.length === 0);
    if (q.length < 2) {
      dropdown.classList.add("hidden");
      return;
    }

    const matches = [];
    for (const f of RAW_META.familias) {
      if (f.toLowerCase().includes(q)) {
        matches.push({ type: "family", value: f, label: `Familia: ${f}` });
        if (matches.length >= 25) break;
      }
    }
    if (matches.length < 25) {
      for (const g of ALL_GENERA_SORTED) {
        if (g.toLowerCase().includes(q)) {
          matches.push({ type: "genus", value: g, label: `Género: ${g}` });
          if (matches.length >= 25) break;
        }
      }
    }
    if (matches.length < 25) {
      for (const sp of ALL_SPECIES) {
        if (sp.name.toLowerCase().includes(q)) {
          matches.push({ type: "species", value: sp.name, label: `Especie válida: ${sp.name}` });
          if (matches.length >= 25) break;
        }
      }
    }
    if (matches.length < 25) {
      for (const syn of ALL_SYNONYMS) {
        if (syn.synName.toLowerCase().includes(q)) {
          const acc = SPECIES_BY_ID.get(syn.accId);
          if (acc) {
            matches.push({
              type: "species",
              value: acc.name,
              label: `${syn.statusLabel}: ${syn.synName} → ${acc.name}`
            });
            if (matches.length >= 25) break;
          }
        }
      }
    }

    if (matches.length === 0) {
      dropdown.classList.add("hidden");
      return;
    }

    dropdown.innerHTML = matches
      .map((m, idx) => `<div class="autocomplete-item" data-idx="${idx}">${escapeHtml(m.label)}</div>`)
      .join("");
    dropdown.classList.remove("hidden");

    dropdown.querySelectorAll(".autocomplete-item").forEach((el) => {
      el.addEventListener("click", () => {
        const chosen = matches[Number(el.dataset.idx)];
        state.taxonFilter = chosen;
        input.value = chosen.value;
        dropdown.classList.add("hidden");
        chip.innerHTML = `<span>${escapeHtml(chosen.label)}</span> <button type="button" id="chip-rm" style="background:none;border:none;color:white;font-weight:bold;cursor:pointer;">×</button>`;
        chip.classList.remove("hidden");
        document.getElementById("chip-rm").addEventListener("click", clearGlobalTaxon);
        resetResultPages();
        applyFiltersAndRender();
      });
    });
  });

  const clearGlobalTaxon = () => {
    state.taxonFilter = null;
    input.value = "";
    clearBtn.classList.add("hidden");
    dropdown.classList.add("hidden");
    chip.classList.add("hidden");
    resetResultPages();
    applyFiltersAndRender();
  };

  clearBtn.addEventListener("click", clearGlobalTaxon);
}

// ==========================================================================
// MOTOR DE FILTRADO (SOLO ESPECIES VÁLIDAS POWO)
// ==========================================================================
function isEndemicUnderActiveSource(sp) {
  const checks = [];
  if (state.endCat) checks.push(sp.endCat);
  if (state.endLr) checks.push(sp.endLr);
  if (state.endPowo) checks.push(sp.endPowo);
  if (checks.length === 0) return false;
  return state.endCombine === "strict" ? checks.every(Boolean) : checks.some(Boolean);
}

function isThreatenedUnderActiveSource(sp) {
  if (state.thLr && state.thIucn) {
    return state.thCombine === "strict" ? (sp.lrThreatened && sp.iuThreatened) : (sp.lrThreatened || sp.iuThreatened);
  }
  if (state.thLr) return sp.lrThreatened;
  if (state.thIucn) return sp.iuThreatened;
  return false;
}

function applyFiltersAndRender(options = {}) {
  syncEffectiveSpeciesDistributions();
  updateNoStateAndNoAltLabels();

  ACTIVE_REGIONAL_FOCUS = buildRegionalFocusSpec();
  if (mapManager) {
    mapManager.regionalFocusArea = ACTIVE_REGIONAL_FOCUS;
  }

  const effStates = getEffectiveSelectedStates();
  const allStatesSelected = effStates.size === 24;
  const altAtStateBounds = state.altMin === state.altBoundMin && state.altMax === state.altBoundMax;
  const enforceAltFilter = !altAtStateBounds || state.selectedLandscapeUnits.size > 0;
  const allSourcesSelected = state.selectedSources.size === RAW_META.fuentes.length;

  FILTERED_SPECIES = ALL_SPECIES.filter((sp) => {
    if (state.selectedSources.size === 0) return false;
    if (!allSourcesSelected) {
      const hasSource = sp.srcIdxs.some((si) => state.selectedSources.has(si));
      if (!hasSource) return false;
    }
    if (state.sourceGapMode === "no_base") {
      const hasAnyActiveReg = [...state.selectedSources].some((si) => !isBaseSourceIdx(si));
      if (hasAnyActiveReg) {
        const inActiveReg = sp.srcIdxs.some((si) => state.selectedSources.has(si) && !isBaseSourceIdx(si));
        const inAnyBase = sp.srcIdxs.some((si) => isBaseSourceIdx(si));
        if (!inActiveReg || inAnyBase) return false;
      }
    }
    if (state.sourceGapMode && state.sourceGapMode !== "all") {
      const hasActiveReg = sp.srcIdxs.some((si) => state.selectedSources.has(si) && !isBaseSourceIdx(si));
      if (!hasActiveReg) return false;
      if (state.sourceGapMode === "reg_no_any_base") {
        if (sp.srcIdxs.some((si) => isBaseSourceIdx(si))) return false;
      } else if (state.sourceGapMode === "reg_no_selected_base") {
        const hasSelectedBase = [...state.selectedSources].some((si) => isBaseSourceIdx(si));
        if (hasSelectedBase) {
          if (sp.srcIdxs.some((si) => state.selectedSources.has(si) && isBaseSourceIdx(si))) return false;
        } else {
          if (sp.srcIdxs.some((si) => isBaseSourceIdx(si))) return false;
        }
      }
    }

    if (state.selectedClades.size > 0 && !state.selectedClades.has(sp.cladoId)) {
      return false;
    }

    if (state.taxonFilter) {
      if (state.taxonFilter.type === "family" && sp.family !== state.taxonFilter.value) return false;
      if (state.taxonFilter.type === "genus" && sp.genus !== state.taxonFilter.value) return false;
      if (state.taxonFilter.type === "species" && sp.name !== state.taxonFilter.value) return false;
    }

    if (state.selectedBioStatuses.size === 0) return false;
    if (!state.selectedBioStatuses.has(sp.bioStatus)) return false;
    if (sp.bioStatus === 0 && state.selectedBioStatuses.size === 1) {
      if (!isEndemicUnderActiveSource(sp)) return false;
    }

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
    }

    if (effStates.size === 0) return false;
    if (!(allStatesSelected && state.includeNoState)) {
      if (sp.states.length === 0) {
        if (!state.includeNoState) return false;
      } else {
        const hasState = sp.states.some((s) => effStates.has(s));
        if (!hasState) return false;
      }
    }

    if (enforceAltFilter) {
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
    }

    if (state.selectedHabits.size > 0 && !state.selectedHabits.has(sp.habit)) {
      return false;
    }

    return true;
  });

  updateTopMetrics();
  if (mapManager) {
    const selUpIds = Array.from(state.selectedLandscapeUnits);
    mapManager.setLandscapeUnitFilter(selUpIds, selUpIds.length > 0);
  }
  updateMapFromState(options);
  renderExplorerPanels();
  renderDossierAlphabetAndFamilies();

  if (document.getElementById("tab-conservacion").classList.contains("active")) {
    renderConservationTab();
  }
  if (document.getElementById("tab-referencias")?.classList.contains("active")) {
    renderReferencesTab();
  }
}

// ==========================================================================
// MÉTRICAS SUPERIORES
// ==========================================================================
function updateTopMetrics() {
  const total = FILTERED_SPECIES.length;
  const pct = ALL_SPECIES.length ? ((total / ALL_SPECIES.length) * 100).toFixed(1) : "0.0";
  const fams = new Set();
  const gens = new Set();
  let endActive = 0, endCat = 0, endLr = 0, endPowo = 0;
  let thActive = 0, thLr = 0, thIu = 0;

  for (const sp of FILTERED_SPECIES) {
    fams.add(sp.family);
    gens.add(sp.genus);
    if (isEndemicUnderActiveSource(sp)) endActive++;
    if (sp.endCat) endCat++;
    if (sp.endLr) endLr++;
    if (sp.endPowo) endPowo++;
    if (isThreatenedUnderActiveSource(sp)) thActive++;
    if (sp.lrThreatened) thLr++;
    if (sp.iuThreatened) thIu++;
  }

  document.getElementById("metric-species").textContent = fmtNum(total);
  document.getElementById("metric-species-sub").textContent = `${pct}% de ${fmtNum(ALL_SPECIES.length)} válidas`;
  document.getElementById("metric-families").textContent = fmtNum(fams.size);
  document.getElementById("metric-families-sub").textContent = `de ${fmtNum(RAW_META.familias.length)} totales`;
  document.getElementById("metric-genera").textContent = fmtNum(gens.size);
  document.getElementById("metric-genera-sub").textContent = `de ${fmtNum(TOTAL_GENERA_ALL)} totales`;
  document.getElementById("metric-endemic").textContent = fmtNum(endActive);
  document.getElementById("metric-endemic-sub").textContent = `Cat: ${fmtNum(endCat)} · LR: ${fmtNum(endLr)} · POWO: ${fmtNum(endPowo)}`;
  document.getElementById("metric-threat").textContent = fmtNum(thActive);
  document.getElementById("metric-threat-sub").textContent = `LR: ${fmtNum(thLr)} · IUCN: ${fmtNum(thIu)}`;
}

// ==========================================================================
// ACTUALIZACIÓN DEL MAPA PRINCIPAL (ESTADOS + ALTITUD + GPS)
// ==========================================================================
function computeStateStats() {
  const stats = {};
  for (const sig of Object.keys(ESTADOS_META)) {
    stats[sig] = { richness: 0, endemic: 0, threat: 0 };
  }
  for (const sp of FILTERED_SPECIES) {
    const isEnd = isEndemicUnderActiveSource(sp);
    const isTh = isThreatenedUnderActiveSource(sp);
    for (const sig of sp.states) {
      if (stats[sig]) {
        stats[sig].richness++;
        if (isEnd) stats[sig].endemic++;
        if (isTh) stats[sig].threat++;
      }
    }
  }
  return stats;
}

function computeAltRichnessData(effStatesSet, altMinFilter, altMaxFilter) {
  const stateBandCounts = {};
  const bandTotals = {};
  let maxStateBand = 0;

  for (let i = 0; i < FILTERED_SPECIES.length; i++) {
    const sp = FILTERED_SPECIES[i];
    const hasMin = sp.altMin !== null && sp.altMin !== undefined;
    const hasMax = sp.altMax !== null && sp.altMax !== undefined;
    if (!hasMin && !hasMax) continue;

    const sMin = hasMin ? Number(sp.altMin) : 0;
    const sMax = hasMax ? Number(sp.altMax) : 5000;
    const effMin = Math.max(sMin, altMinFilter);
    const effMax = Math.min(sMax, altMaxFilter);
    if (effMin > effMax) continue;

    const bStart = effMin >= 4600 ? 4600 : Math.floor(effMin / 200) * 200;
    const bEnd = effMax >= 4600 ? 4600 : Math.floor(effMax / 200) * 200;

    for (let b = bStart; b <= bEnd; b += 200) {
      bandTotals[b] = (bandTotals[b] || 0) + 1;
      for (let j = 0; j < sp.states.length; j++) {
        const sig = sp.states[j];
        if (!effStatesSet.has(sig)) continue;
        const key = `${sig}|${b}`;
        const nextVal = (stateBandCounts[key] || 0) + 1;
        stateBandCounts[key] = nextVal;
        if (nextVal > maxStateBand) maxStateBand = nextVal;
      }
    }
  }

  let peakBand = null;
  let peakCount = 0;
  for (const [bStr, cnt] of Object.entries(bandTotals)) {
    if (cnt > peakCount) {
      peakCount = cnt;
      peakBand = Number(bStr);
    }
  }

  const peakBandLabel = peakBand !== null
    ? `${peakBand >= 4600 ? "4.600+" : `${fmtNum(peakBand)}–${fmtNum(peakBand + 200)}`} m (${fmtNum(peakCount)} spp.)`
    : "";

  return { stateBandCounts, bandTotals, maxStateBand, peakBandLabel };
}

function getMetricFocusedSpecies() {
  if (state.mapMetric === "endemic") {
    return FILTERED_SPECIES.filter((sp) => isEndemicUnderActiveSource(sp));
  }
  if (state.mapMetric === "threat") {
    return FILTERED_SPECIES.filter((sp) => isThreatenedUnderActiveSource(sp));
  }
  return FILTERED_SPECIES;
}

function computeEffectiveMapAltRange() {
  const targetList = getMetricFocusedSpecies();
  let minAlt = Infinity;
  let maxAlt = -Infinity;
  let found = false;

  for (const sp of targetList) {
    const hasMin = sp.altMin !== null && sp.altMin !== undefined && !isNaN(sp.altMin);
    const hasMax = sp.altMax !== null && sp.altMax !== undefined && !isNaN(sp.altMax);
    if (hasMin || hasMax) {
      found = true;
      const spMin = hasMin ? Number(sp.altMin) : 0;
      const spMax = hasMax ? Number(sp.altMax) : 5000;
      if (spMin < minAlt) minAlt = spMin;
      if (spMax > maxAlt) maxAlt = spMax;
    }
  }

  let effMin = state.altMin;
  let effMax = state.altMax;

  if (found) {
    const candMin = Math.max(state.altMin, minAlt);
    const candMax = Math.min(state.altMax, maxAlt);
    if (candMin <= candMax) {
      effMin = candMin;
      effMax = candMax;
    }
  }

  if (ACTIVE_REGIONAL_FOCUS && (ACTIVE_REGIONAL_FOCUS.altMin !== null || ACTIVE_REGIONAL_FOCUS.altMax !== null)) {
    const fMin = ACTIVE_REGIONAL_FOCUS.altMin !== null ? ACTIVE_REGIONAL_FOCUS.altMin : 0;
    const fMax = ACTIVE_REGIONAL_FOCUS.altMax !== null ? ACTIVE_REGIONAL_FOCUS.altMax : 5000;
    const iMin = Math.max(effMin, fMin);
    const iMax = Math.min(effMax, fMax);
    if (iMin <= iMax) {
      effMin = iMin;
      effMax = iMax;
    }
  }

  return { altMin: effMin, altMax: effMax };
}

function updateMainMapGpsPoints() {
  if (!mapManager) return;
  const shouldShowGps =
    state.mapMetric === "endemic" ||
    state.mapMetric === "threat" ||
    Boolean(state.taxonFilter);

  if (!shouldShowGps) {
    mapManager.setMainGpsPoints([], state.mapMetric);
    return;
  }

  const metricAtCall = state.mapMetric;
  ensureGpsLoaded().then((gpsIdx) => {
    if (!mapManager || state.mapMetric !== metricAtCall) return;
    if (!gpsIdx || gpsIdx.size === 0) {
      mapManager.setMainGpsPoints([], metricAtCall);
      return;
    }

    const targetSpecies = getMetricFocusedSpecies();
    const features = [];
    const maxTotalPts = 3200;
    const maxPerSpecies = targetSpecies.length > 400 ? 4 : targetSpecies.length > 80 ? 15 : 150;

    for (const sp of targetSpecies) {
      const pts = gpsIdx.get(sp.id);
      if (!pts || pts.length === 0) continue;
      const statusTxt =
        metricAtCall === "threat"
          ? `LR: ${sp.lrCode} / IUCN: ${sp.iuCode}`
          : metricAtCall === "endemic"
            ? "Endémica de Venezuela"
            : getBiogeoText(sp);

      const step = pts.length > maxPerSpecies ? Math.ceil(pts.length / maxPerSpecies) : 1;
      for (let i = 0; i < pts.length; i += step) {
        const pt = pts[i];
        features.push({
          type: "Feature",
          properties: {
            spId: sp.id,
            name: sp.name,
            family: sp.family,
            src: pt.src,
            cnt: pt.cnt,
            status: statusTxt
          },
          geometry: { type: "Point", coordinates: [pt.lon, pt.lat] }
        });
        if (features.length >= maxTotalPts) break;
      }
      if (features.length >= maxTotalPts) break;
    }

    mapManager.setMainGpsPoints(features, metricAtCall);
    if (mapManager.lastMainRenderParams) {
      const p = mapManager.lastMainRenderParams;
      const stateField = (p.metric === "endemic" || p.metric === "threat") ? p.metric : "richness";
      let maxVal = 0;
      for (const sig of p.activeSiglasSet) {
        const v = (p.stateStatsMap[sig] && p.stateStatsMap[sig][stateField]) || 0;
        if (v > maxVal) maxVal = v;
      }
      mapManager._renderLegend(p.metric, maxVal, p.layerMode, p.altMin, p.altMax, p.altRichnessData);
    }
  });
}

function updateMapFromState(options = {}) {
  if (!mapManager) return;
  const statsMap = computeStateStats();
  const effStates = getEffectiveSelectedStates();
  const { altMin, altMax } = computeEffectiveMapAltRange();
  const altRichnessData = computeAltRichnessData(effStates, altMin, altMax);
  const isStateMetric = state.mapMetric === "richness" || state.mapMetric === "endemic" || state.mapMetric === "threat";
  const isAltitudeFocused =
    state.altMin > state.altBoundMin ||
    state.altMax < state.altBoundMax ||
    state.selectedLandscapeUnits.size > 0 ||
    state.mapMetric === "endemic" ||
    state.mapMetric === "threat" ||
    Boolean(state.taxonFilter) ||
    Boolean(ACTIVE_REGIONAL_FOCUS);
  const allowEmptyFallback =
    !state.taxonFilter &&
    isStateMetric &&
    (state.altMin > state.altBoundMin || state.altMax < state.altBoundMax || state.selectedLandscapeUnits.size > 0);

  mapManager.updateMainMap({
    stateStatsMap: statsMap,
    altRichnessData,
    activeSiglasSet: effStates,
    altMin,
    altMax,
    layerMode: state.mapLayerMode,
    metric: state.mapMetric,
    autoFit: state.mapAutoFit,
    isAltitudeFocused,
    allowEmptyFallback,
    skipCamera: Boolean(options.skipCamera)
  });

  updateMainMapGpsPoints();
}

// ==========================================================================
// PANEL UNIFICADO DEL EXPLORADOR
// ==========================================================================
function renderExplorerPanels() {
  renderSpeciesCards();
  renderStatesSummaryTable();
  renderSpeciesTablePaginated();
  renderSynonymsTablePaginated();
}

function renderStatesSummaryTable() {
  const statsMap = computeStateStats();
  const effStates = getEffectiveSelectedStates();
  const emptyReason = getZeroResultsReason();

  const statesWithPresence = Object.entries(ESTADOS_META)
    .filter(([sig]) => effStates.has(sig) && statsMap[sig].richness > 0)
    .map(([sig, info]) => ({
      sig,
      nombre: info.nombre,
      region: info.region,
      maxAlt: info.max_alt,
      ...statsMap[sig]
    }))
    .sort((a, b) => b.richness - a.richness);

  const titleStEl = document.getElementById("title-filtered-states");
  if (titleStEl) {
    titleStEl.textContent = `Entidades Federales con Presencia en el Filtro (${statesWithPresence.length})`;
  }
  const badgeStates = document.getElementById("badge-catview-states");
  if (badgeStates) badgeStates.textContent = fmtNum(statesWithPresence.length);

  const tbodySt = document.querySelector("#table-map-states tbody");
  if (!tbodySt) return;

  if (statesWithPresence.length === 0) {
    tbodySt.innerHTML = `<tr><td colspan="6">${FILTERED_SPECIES.length === 0 ? emptyReason : "Las especies del filtro actual no tienen distribución estadal detallada registrada."}</td></tr>`;
    return;
  }

  const maxRich = Math.max(1, statesWithPresence[0].richness);
  tbodySt.innerHTML = statesWithPresence.map((st) => {
    const barPct = Math.max(2, Math.round((st.richness / maxRich) * 100));
    return `
      <tr>
        <td><strong>${escapeHtml(st.nombre)}</strong> <span class="muted-text">(${st.sig})</span></td>
        <td>
          <div class="state-bar-cell">
            <strong>${fmtNum(st.richness)}</strong>
            <div class="state-bar-track"><div class="state-bar-fill" style="width:${barPct}%"></div></div>
          </div>
        </td>
        <td>${fmtNum(st.endemic)}</td>
        <td>${fmtNum(st.threat)}</td>
        <td>${fmtNum(st.maxAlt)} m</td>
        <td class="muted-text">${escapeHtml(st.region)}</td>
      </tr>
    `;
  }).join("");
}

function renderSpeciesTablePaginated() {
  const badgeCards = document.getElementById("badge-catview-cards");
  const badgeTable = document.getElementById("badge-catview-table");
  if (badgeCards) badgeCards.textContent = fmtNum(FILTERED_SPECIES.length);
  if (badgeTable) badgeTable.textContent = fmtNum(FILTERED_SPECIES.length);

  const q = state.tableSearch;
  const rowsList = q
    ? FILTERED_SPECIES.filter((sp) => {
        const hay = `${sp.family} ${sp.name} ${sp.states.join(" ")} ${sp.lrCode} ${sp.iuCode}`.toLowerCase();
        return hay.includes(q);
      })
    : FILTERED_SPECIES;

  const total = rowsList.length;
  const totalPages = Math.max(1, Math.ceil(total / state.tablePageSize));
  if (state.tablePage > totalPages) state.tablePage = totalPages;
  if (state.tablePage < 1) state.tablePage = 1;

  const start = (state.tablePage - 1) * state.tablePageSize;
  const pageRows = rowsList.slice(start, start + state.tablePageSize);

  const pageSel = document.getElementById("table-page-size");
  if (pageSel && pageSel.parentElement && !document.getElementById("table-source-gap-filter")) {
    const sel = document.createElement("select");
    sel.id = "table-source-gap-filter";
    sel.title = "Mostrar solo especies de la bibliografía regional seleccionada que no figuran en las bases generales";
    sel.style.cssText = "margin-left:8px;padding:4px 8px;border-radius:6px;border:1px solid var(--border,#cbd5e1);background:var(--card-bg,#fff);font-size:0.85rem;";
    sel.innerHTML = '<option value="all">Todas</option><option value="no_base">No citadas en bases generales</option>';
    sel.addEventListener("change", (e) => {
      state.sourceGapMode = e.target.value;
      state.tablePage = 1;
      applyFiltersAndRender();
    });
    pageSel.parentElement.appendChild(sel);
  }
  const gapEl = document.getElementById("table-source-gap-filter");
  if (gapEl) {
    const hasActiveReg = [...state.selectedSources].some((si) => !isBaseSourceIdx(si));
    gapEl.style.display = hasActiveReg ? "" : "none";
    if (!hasActiveReg) state.sourceGapMode = "all";
    gapEl.value = state.sourceGapMode || "all";
  }

  const titleEl = document.getElementById("title-filtered-plants");
  if (titleEl) {
    titleEl.textContent = q
      ? `Especies Válidas (${fmtNum(total)} coincidencias de ${fmtNum(FILTERED_SPECIES.length)})`
      : `Especies Válidas dentro del Filtro (${fmtNum(total)})`;
  }
  const indEl = document.getElementById("table-page-indicator");
  if (indEl) indEl.textContent = `Página ${state.tablePage} de ${fmtNum(totalPages)}`;

  const btnPrev = document.getElementById("btn-table-prev");
  const btnNext = document.getElementById("btn-table-next");
  if (btnPrev) btnPrev.disabled = state.tablePage <= 1;
  if (btnNext) btnNext.disabled = state.tablePage >= totalPages;

  const tbodySp = document.querySelector("#table-map-species tbody");
  if (!tbodySp) return;

  if (pageRows.length === 0) {
    tbodySp.innerHTML = `<tr><td colspan="7">${q ? "Ninguna especie coincide con tu búsqueda en la tabla." : getZeroResultsReason()}</td></tr>`;
    return;
  }

  tbodySp.innerHTML = pageRows.map((sp) => {
    const estTxt = sp.states.length ? sp.states.join(" ") : "Sin registro";
    const protTxt = `LR: ${sp.lrCode} / IUCN: ${sp.iuCode}`;
    const altWarn = getAltitudeStateDiscrepancy(sp);
    const altCell = altWarn
      ? `${formatAltitudeShort(sp)} <span class="alt-warn-badge" title="${escapeAttr(altWarn)}">!</span>`
      : formatAltitudeShort(sp);
    const endChip = sp.bioStatus === 0 ? ` <span class="mini-end-dot" title="Endémica de Venezuela">E</span>` : "";

    return `
      <tr>
        <td>${escapeHtml(sp.family)}</td>
        <td>
          <button type="button" class="species-link-btn" data-open-species-id="${sp.id}" title="Abrir ficha completa de ${escapeAttr(sp.name)}">
            <em>${escapeHtml(sp.name)}</em>
          </button>${endChip}
        </td>
        <td>${renderSourceTagsHTML(sp.srcIdxs)}</td>
        <td>${altCell}</td>
        <td>${estTxt}</td>
        <td>${protTxt}</td>
        <td style="white-space:nowrap;">
          <button type="button" class="link-btn" data-open-species-id="${sp.id}">Ficha</button> ·
          <a href="${getPowoUrl(sp)}" target="_blank" rel="noopener">POWO</a>
        </td>
      </tr>
    `;
  }).join("");
}

function renderSynonymsTablePaginated() {
  const allSyns = [];
  for (const sp of FILTERED_SPECIES) {
    if (sp.synonyms.length === 0) continue;
    for (const syn of sp.synonyms) {
      allSyns.push({ syn, sp });
    }
  }

  const total = allSyns.length;
  const totalPages = Math.max(1, Math.ceil(total / state.synPageSize));
  if (state.synPage > totalPages) state.synPage = totalPages;
  if (state.synPage < 1) state.synPage = 1;

  const start = (state.synPage - 1) * state.synPageSize;
  const pageSyns = allSyns.slice(start, start + state.synPageSize);

  const synTitle = document.getElementById("synonyms-compact-title");
  const badgeSyn = document.getElementById("badge-catview-synonyms");
  const indEl = document.getElementById("syn-page-indicator");
  if (synTitle) synTitle.textContent = `Registro histórico de sinónimos vinculados (${fmtNum(total)} nombres)`;
  if (badgeSyn) badgeSyn.textContent = fmtNum(total);
  if (indEl) indEl.textContent = `Página ${state.synPage} de ${fmtNum(totalPages)}`;

  const btnPrev = document.getElementById("btn-syn-prev");
  const btnNext = document.getElementById("btn-syn-next");
  if (btnPrev) btnPrev.disabled = state.synPage <= 1;
  if (btnNext) btnNext.disabled = state.synPage >= totalPages;

  const tbodySyn = document.querySelector("#table-synonyms-compact tbody");
  if (!tbodySyn) return;

  if (pageSyns.length === 0) {
    tbodySyn.innerHTML = `<tr><td colspan="4">No hay sinónimos vinculados para el filtro actual.</td></tr>`;
    return;
  }

  tbodySyn.innerHTML = pageSyns.map(({ syn, sp }) => `
    <tr>
      <td><em>${escapeHtml(syn.synName)}</em></td>
      <td>
        <button type="button" class="species-link-btn" data-open-species-id="${sp.id}">
          <em>${escapeHtml(sp.name)}</em>
        </button>
        <span style="color:#64748b;font-size:10.5px;">(${escapeHtml(sp.family)})</span>
      </td>
      <td><span class="tax-badge tax-badge-syn">${escapeHtml(syn.statusLabel)}</span></td>
      <td>${renderSourceTagsHTML(syn.srcIdxs)}</td>
    </tr>
  `).join("");
}

function renderSpeciesCards() {
  const total = FILTERED_SPECIES.length;
  const totalPages = Math.max(1, Math.ceil(total / state.pageSize));
  if (state.currentPage > totalPages) state.currentPage = totalPages;

  const start = (state.currentPage - 1) * state.pageSize;
  const pageItems = FILTERED_SPECIES.slice(start, start + state.pageSize);

  document.getElementById("cards-subtitle").textContent =
    `Mostrando ${fmtNum(pageItems.length)} de ${fmtNum(total)} especies válidas (Govaerts, 2026).`;
  document.getElementById("page-indicator").textContent = `Página ${state.currentPage} de ${fmtNum(totalPages)}`;

  const grid = document.getElementById("species-cards-grid");
  if (pageItems.length === 0) {
    grid.innerHTML = `<div class="empty-filter-notice">${getZeroResultsReason()}</div>`;
    return;
  }

  grid.innerHTML = pageItems.map((sp) => {
    const altTxt = formatAltitudeText(sp, "Sin altitud registrada");
    const estTxt = sp.states.length ? sp.states.join(" ") : "Sin distribución estadal registrada";
    const lrLabel = CATEGORIAS_INFO[sp.lrCode]?.label || sp.lrCode;
    const iuLabel = CATEGORIAS_INFO[sp.iuCode]?.label || sp.iuCode;
    const synLine = sp.synonyms.length
      ? `<br/><strong>Sinónimos vinculados (${sp.synonyms.length}):</strong> <em>${escapeHtml(sp.synonyms.slice(0, 2).map((s) => s.synName).join("; "))}${sp.synonyms.length > 2 ? "…" : ""}</em>`
      : "";
    const altDiscrepancy = getAltitudeStateDiscrepancy(sp);
    const altDiscrepancyHTML = altDiscrepancy
      ? `<div class="alt-mismatch-note"><strong>Nota altitudinal:</strong> ${escapeHtml(altDiscrepancy)}</div>`
      : "";

    return `
      <article class="powo-card">
        <div>
          <span class="badge-family">${escapeHtml(sp.family)}</span>
          <button type="button" class="powo-binomial powo-binomial-btn" data-open-species-id="${sp.id}" title="Abrir ficha completa en el Dossier">${escapeHtml(sp.name)}</button>
          ${getEndemicBadgeHTML(sp)}
          <div class="card-meta">
            <strong>Forma de vida:</strong> ${escapeHtml(sp.habit)}<br/>
            <strong>Altitud:</strong> ${altTxt}<br/>
            <strong>Entidades federales:</strong> ${estTxt}<br/>
            <strong>Libro Rojo (Huérfano et al., 2020):</strong> ${lrLabel}<br/>
            <strong>IUCN Red List (IUCN, 2026):</strong> ${iuLabel}<br/>
            <strong>Fuentes:</strong> ${escapeHtml(getSourceNamesText(sp.srcIdxs))}${synLine}
            ${altDiscrepancyHTML}
          </div>
        </div>
        <div class="card-actions">
          <button type="button" class="ext-link-btn" data-open-species-id="${sp.id}">Ver Ficha Completa</button>
          <a class="ext-link-secondary" href="${getPowoUrl(sp)}" target="_blank" rel="noopener">POWO</a>
          <a class="ext-link-secondary" href="${getIucnUrl(sp)}" target="_blank" rel="noopener">IUCN</a>
        </div>
      </article>
    `;
  }).join("");
}

// ==========================================================================
// PESTAÑA 2: DOSSIER TAXONÓMICO (CON CITAS FORMALES Y ECOSISTEMAS ESTIMADOS)
// ==========================================================================
function setupDossierAutocomplete() {
  const input = document.getElementById("dossier-auto-input");
  const dropdown = document.getElementById("dossier-auto-dropdown");

  input.addEventListener("input", () => {
    const q = input.value.trim().toLowerCase();
    if (q.length < 2) {
      dropdown.classList.add("hidden");
      return;
    }

    const filteredIds = new Set(FILTERED_SPECIES.map((s) => s.id));
    const fams = [...new Set(FILTERED_SPECIES.map((s) => s.family))].sort();
    const gens = [];
    const seenGen = new Set();
    for (const sp of FILTERED_SPECIES) {
      const k = `${sp.family}|${sp.genus}`;
      if (!seenGen.has(k)) {
        seenGen.add(k);
        gens.push({ family: sp.family, genus: sp.genus });
      }
    }

    const matches = [];
    for (const f of fams) {
      if (f.toLowerCase().includes(q)) {
        matches.push({ type: "family", family: f, label: `Familia: ${f}` });
        if (matches.length >= 25) break;
      }
    }
    if (matches.length < 25) {
      for (const g of gens) {
        if (g.genus.toLowerCase().includes(q)) {
          matches.push({ type: "genus", family: g.family, genus: g.genus, label: `Género: ${g.genus} (${g.family})` });
          if (matches.length >= 25) break;
        }
      }
    }
    if (matches.length < 25) {
      for (const sp of FILTERED_SPECIES) {
        if (sp.name.toLowerCase().includes(q)) {
          matches.push({ type: "species", family: sp.family, genus: sp.genus, speciesId: sp.id, label: `Especie válida: ${sp.name} [${sp.family}]` });
          if (matches.length >= 25) break;
        }
      }
    }
    if (matches.length < 25) {
      for (const syn of ALL_SYNONYMS) {
        if (!filteredIds.has(syn.accId)) continue;
        if (syn.synName.toLowerCase().includes(q)) {
          const sp = SPECIES_BY_ID.get(syn.accId);
          if (sp) {
            matches.push({
              type: "species",
              family: sp.family,
              genus: sp.genus,
              speciesId: sp.id,
              label: `${syn.statusLabel}: ${syn.synName} → ${sp.name} [${sp.family}]`
            });
            if (matches.length >= 25) break;
          }
        }
      }
    }

    if (matches.length === 0) {
      dropdown.classList.add("hidden");
      return;
    }

    dropdown.innerHTML = matches.map((m, i) => `<div class="autocomplete-item" data-idx="${i}">${escapeHtml(m.label)}</div>`).join("");
    dropdown.classList.remove("hidden");

    dropdown.querySelectorAll(".autocomplete-item").forEach((el) => {
      el.addEventListener("click", () => {
        const m = matches[Number(el.dataset.idx)];
        input.value = m.label;
        dropdown.classList.add("hidden");
        state.activeLetter = m.family[0];
        state.activeFamily = m.family;
        state.activeGenus = m.genus || null;
        state.activeSpeciesId = m.speciesId ?? null;
        renderDossierAlphabetAndFamilies();
      });
    });
  });
}

function renderDossierAlphabetAndFamilies() {
  const famsMap = new Map();
  for (const sp of FILTERED_SPECIES) {
    famsMap.set(sp.family, (famsMap.get(sp.family) || 0) + 1);
  }
  const famsList = [...famsMap.keys()].sort();
  const letters = [...new Set(famsList.map((f) => f[0]))].sort();

  if (!letters.includes(state.activeLetter)) {
    state.activeLetter = letters[0] || "A";
  }
  if (state.activeFamily && !famsMap.has(state.activeFamily)) {
    state.activeFamily = null;
    state.activeGenus = null;
    state.activeSpeciesId = null;
  }

  const alphaBar = document.getElementById("alphabet-bar");
  alphaBar.innerHTML = letters.map((l) => `
    <button type="button" class="alpha-btn ${l === state.activeLetter ? "active" : ""}" data-letter="${l}">${l}</button>
  `).join("");

  alphaBar.querySelectorAll(".alpha-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeLetter = btn.dataset.letter;
      state.activeFamily = null;
      state.activeGenus = null;
      state.activeSpeciesId = null;
      renderDossierAlphabetAndFamilies();
    });
  });

  const famsForLetter = famsList.filter((f) => f.startsWith(state.activeLetter));
  document.getElementById("families-letter-label").textContent =
    `Familias que comienzan por «${state.activeLetter}» (${famsForLetter.length}):`;

  const famsGrid = document.getElementById("families-btn-grid");
  famsGrid.innerHTML = famsForLetter.map((f) => `
    <button type="button" class="tax-btn ${f === state.activeFamily ? "active" : ""}" data-fam="${escapeAttr(f)}">
      ${escapeHtml(f)} (${famsMap.get(f)} spp.)
    </button>
  `).join("");

  famsGrid.querySelectorAll(".tax-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeFamily = btn.dataset.fam;
      state.activeGenus = null;
      state.activeSpeciesId = null;
      document.getElementById("filter-genera-input").value = "";
      renderDossierAlphabetAndFamilies();
    });
  });

  renderDossierGenera();
}

function renderDossierGenera() {
  const genSec = document.getElementById("genera-section");
  const spSec = document.getElementById("species-section");
  const cardContainer = document.getElementById("dossier-card-container");

  if (!state.activeFamily) {
    genSec.classList.add("hidden");
    spSec.classList.add("hidden");
    cardContainer.innerHTML = "";
    return;
  }

  genSec.classList.remove("hidden");
  const famSpecies = FILTERED_SPECIES.filter((s) => s.family === state.activeFamily);
  const gensMap = new Map();
  for (const sp of famSpecies) {
    gensMap.set(sp.genus, (gensMap.get(sp.genus) || 0) + 1);
  }
  const gensList = [...gensMap.keys()].sort();
  if (gensList.length === 1 && !state.activeGenus) {
    state.activeGenus = gensList[0];
  }

  document.getElementById("genera-section-title").textContent =
    `Géneros de ${state.activeFamily} (${gensList.length})`;

  const qGen = document.getElementById("filter-genera-input").value.trim().toLowerCase();
  const gensFiltered = qGen ? gensList.filter((g) => g.toLowerCase().includes(qGen)) : gensList;

  const genGrid = document.getElementById("genera-btn-grid");
  genGrid.innerHTML = gensFiltered.map((g) => `
    <button type="button" class="tax-btn tax-btn-italic ${g === state.activeGenus ? "active" : ""}" data-gen="${escapeAttr(g)}">
      ${escapeHtml(g)} (${gensMap.get(g)} spp.)
    </button>
  `).join("");

  genGrid.querySelectorAll(".tax-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeGenus = btn.dataset.gen;
      state.activeSpeciesId = null;
      document.getElementById("filter-species-input").value = "";
      renderDossierGenera();
    });
  });

  renderDossierSpecies();
}

function renderDossierSpecies() {
  const spSec = document.getElementById("species-section");
  const cardContainer = document.getElementById("dossier-card-container");

  if (!state.activeFamily || !state.activeGenus) {
    spSec.classList.add("hidden");
    cardContainer.innerHTML = "";
    return;
  }

  spSec.classList.remove("hidden");
  const genSpecies = FILTERED_SPECIES
    .filter((s) => s.family === state.activeFamily && s.genus === state.activeGenus)
    .sort((a, b) => a.name.localeCompare(b.name, "es"));

  if (genSpecies.length === 1 && state.activeSpeciesId === null) {
    state.activeSpeciesId = genSpecies[0].id;
  }

  document.getElementById("species-section-title").innerHTML =
    `Especies válidas de <em>${escapeHtml(state.activeGenus)}</em> (${genSpecies.length})`;

  const qSp = document.getElementById("filter-species-input").value.trim().toLowerCase();
  const spFiltered = qSp ? genSpecies.filter((s) => s.name.toLowerCase().includes(qSp)) : genSpecies;

  const spGrid = document.getElementById("species-btn-grid");
  spGrid.innerHTML = spFiltered.map((sp) => `
    <button type="button" class="tax-btn tax-btn-italic ${sp.id === state.activeSpeciesId ? "active" : ""}" data-id="${sp.id}">
      ${escapeHtml(sp.name)}
    </button>
  `).join("");

  spGrid.querySelectorAll(".tax-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeSpeciesId = Number(btn.dataset.id);
      renderDossierSpecies();
    });
  });

  const selectedSp = genSpecies.find((s) => s.id === state.activeSpeciesId);
  if (!selectedSp) {
    cardContainer.innerHTML = "";
    return;
  }

  renderSpeciesDossierCard(selectedSp);
}

function computeCompatibleLandscapeUnits(sp) {
  if (!sp.states || sp.states.length === 0 || UP_META_LIST.length === 0) return [];
  const spStSet = new Set(sp.states);
  const hasMin = sp.altMin !== null && sp.altMin !== undefined;
  const hasMax = sp.altMax !== null && sp.altMax !== undefined;
  const aMin = hasMin ? Number(sp.altMin) : 0;
  const aMax = hasMax ? Number(sp.altMax) : 5000;

  return UP_META_LIST.filter((u) => {
    const sharesState = u.states.some((s) => spStSet.has(s));
    if (!sharesState) return false;
    if (hasMin || hasMax) {
      return u.altMaxDem >= aMin && u.altMinDem <= aMax;
    }
    return true;
  }).map((u) => u.displayName);
}

// Infiere palabras clave de ecosistemas de Rodríguez et al. (2010) a partir de los títulos/notas regionales
function inferEcosystemsFromRegionalWorks(regWorksList) {
  if (!Array.isArray(regWorksList) || regWorksList.length === 0) return [];
  const rules = [
    { rx: /\bmanglar/i, name: "Bosques de manglares" },
    { rx: /\bp[aá]ramo/i, name: "Arbustales y herbazales parameros" },
    { rx: /\btepuy|\bpantepui|\bsipapo|\bcuao/i, name: "Arbustales y herbazales tepuyanos" },
    { rx: /\bllanos\b/i, name: "Sabanas arbustivas y/o arboladas" },
    { rx: /\bbosque[s]?\s+seco|\bchama\b|\baraya\b|\bparaguan[aá]/i, name: "Bosques deciduos / Arbustales espinosos" },
    { rx: /\bribere[nñ]|v[aá]rzea/i, name: "Bosques ribereños" },
    { rx: /\bdelta|planicie\s+deltaica/i, name: "Bosques de pantano / Herbazales de pantano" },
    { rx: /\bnublado|pittier|guaramacal|platill[oó]n/i, name: "Bosques nublados" }
  ];
  const found = new Set();
  for (const rw of regWorksList) {
    const txt = `${rw.titulo || ""} ${rw.area || ""} ${rw.notas || ""}`;
    for (const rule of rules) {
      if (rule.rx.test(txt)) found.add(rule.name);
    }
  }
  return [...found];
}

function buildDossierRichSectionsHTML(sp, detail, gpsPts) {
  const hasCat = speciesHasBaseSourceKeyword(sp, "CATÁLOGO") || speciesHasBaseSourceKeyword(sp, "CATALOGO") || speciesHasBaseSourceKeyword(sp, "HOKCHE");
  const hasPowo = speciesHasBaseSourceKeyword(sp, "WCVP") || speciesHasBaseSourceKeyword(sp, "POWO");
  const hasGbif = speciesHasBaseSourceKeyword(sp, "GBIF");
  const hasPter = speciesHasBaseSourceKeyword(sp, "PTERIDO");

  const gbifGpsCount = (gpsPts || []).filter((p) => p.src !== "P").reduce((acc, p) => acc + (p.cnt || 1), 0);
  const pterGpsCount = (gpsPts || []).filter((p) => p.src === "P").reduce((acc, p) => acc + (p.cnt || 1), 0);

  // 1. Verificación del Endemismo y Respaldo en Fuentes (solo menciona las obras que respaldan)
  const powoStatusLabel =
    sp.bioStatus === 0 ? "Confirmada como endémica de Venezuela"
      : sp.bioStatus === 1 ? "Nativa de Venezuela (presente también en otros países)"
      : sp.bioStatus === 2 ? "Introducida / Naturalizada en Venezuela"
      : "Registrada como cultivada";

  const endemismPills = [];
  if (sp.bioStatus === 0) {
    if (sp.endPowo) {
      endemismPills.push(`
        <div class="dossier-src-pill src-pill-yes">
          <strong>WCVP / POWO (Govaerts, 2026)</strong>
          <span>Confirmada como endémica de Venezuela (verificador taxonómico oficial).</span>
        </div>
      `);
    }
    if (sp.endCat) {
      endemismPills.push(`
        <div class="dossier-src-pill src-pill-yes">
          <strong>Nuevo Catálogo (Hokche et al., 2008)</strong>
          <span>Reportada como endémica de Venezuela.</span>
        </div>
      `);
    }
    if (sp.endLr) {
      endemismPills.push(`
        <div class="dossier-src-pill src-pill-yes">
          <strong>Libro Rojo de la Flora (Huérfano et al., 2020)</strong>
          <span>Reportada como endémica de Venezuela.</span>
        </div>
      `);
    }
  } else {
    endemismPills.push(`
      <div class="dossier-src-pill src-pill-neutral">
        <strong>WCVP / POWO (Govaerts, 2026)</strong>
        <span>${powoStatusLabel} (verificador taxonómico oficial).</span>
      </div>
    `);
    if (sp.endCat) {
      endemismPills.push(`
        <div class="dossier-src-pill src-pill-yes">
          <strong>Nuevo Catálogo (Hokche et al., 2008)</strong>
          <span>Citada originalmente como endémica de Venezuela.</span>
        </div>
      `);
    }
    if (sp.endLr) {
      endemismPills.push(`
        <div class="dossier-src-pill src-pill-yes">
          <strong>Libro Rojo de la Flora (Huérfano et al., 2020)</strong>
          <span>Citada originalmente como endémica de Venezuela.</span>
        </div>
      `);
    }
  }

  if (hasGbif || gbifGpsCount > 0) {
    endemismPills.push(`
      <div class="dossier-src-pill src-pill-ok">
        <strong>GBIF.org (2026)</strong>
        <span>${gbifGpsCount > 0 ? `Respaldada con ${fmtNum(gbifGpsCount)} colectas de herbario georreferenciadas en Venezuela.` : "Registrada en colecciones de herbario para Venezuela."}</span>
      </div>
    `);
  }
  if (hasPter || pterGpsCount > 0) {
    endemismPills.push(`
      <div class="dossier-src-pill src-pill-ok">
        <strong>PteridoPortal (2026)</strong>
        <span>${pterGpsCount > 0 ? `Respaldada con ${fmtNum(pterGpsCount)} colectas pteridológicas georreferenciadas en Venezuela.` : "Registrada en colecciones pteridológicas de Venezuela."}</span>
      </div>
    `);
  }

  let concordanceNote = "";
  if (sp.bioStatus === 0) {
    const confirmedWorks = [];
    if (sp.endPowo) confirmedWorks.push("<em>WCVP / POWO</em> (Govaerts, 2026)");
    if (sp.endCat) confirmedWorks.push("<em>Nuevo Catálogo de la Flora Vascular de Venezuela</em> (Hokche et al., 2008)");
    if (sp.endLr) confirmedWorks.push("<em>Libro Rojo de la Flora Venezolana</em> (Huérfano et al., 2020)");
    if (confirmedWorks.length > 1) {
      concordanceNote = `<p class="dossier-note-ok"><strong>Concordancia bibliográfica:</strong> Condición endémica respaldada conjuntamente por ${confirmedWorks.join(", ")}.</p>`;
    } else if (confirmedWorks.length === 1) {
      concordanceNote = `<p class="dossier-note-info"><strong>Fuente del endemismo:</strong> Condición endémica documentada en ${confirmedWorks[0]}.</p>`;
    }
  } else if (sp.endCat || sp.endLr) {
    const hist = [];
    if (sp.endCat) hist.push("<em>Nuevo Catálogo de la Flora Vascular de Venezuela</em> (Hokche et al., 2008)");
    if (sp.endLr) hist.push("<em>Libro Rojo de la Flora Venezolana</em> (Huérfano et al., 2020)");
    concordanceNote = `<p class="dossier-note-warn"><strong>Actualización biogeográfica:</strong> Aunque fue tratada como endémica en ${hist.join(" y ")}, el verificador taxonómico oficial <em>WCVP / POWO</em> (Govaerts, 2026) registra actualmente presencia nativa fuera de Venezuela.</p>`;
  }

  const endemismSectionHTML = `
    <div class="dossier-subbox">
      <div class="dossier-subbox-title">Verificación del Endemismo y Respaldo Documental</div>
      <div class="dossier-source-grid">
        ${endemismPills.join("")}
      </div>
      ${concordanceNote}
    </div>
  `;

  // 2. Inventarios Regionales (recolectamos antes para usarlos también en la estimación de ecosistemas)
  const regMap = new Map();
  if (detail && Array.isArray(detail.regionales) && FICHAS_DETALLE && FICHAS_DETALLE.obras) {
    for (const r of detail.regionales) {
      const obraMeta = FICHAS_DETALLE.obras[r.id] || {};
      regMap.set(r.id, {
        titulo: obraMeta.titulo || r.id,
        cita: obraMeta.cita || `${obraMeta.autores || ""} (${obraMeta.anio || "s/f"}). ${obraMeta.titulo || r.id}`,
        area: obraMeta.area || "",
        states: r.states || [],
        altMin: r.alt_min,
        altMax: r.alt_max,
        notas: r.notas || "",
        nombreObra: r.nombre_obra || ""
      });
    }
  }

  if (sp.regStatesMap && sp.regStatesMap.size > 0 && RAW_META && RAW_META.fuentes) {
    for (const [rIdx, rStates] of sp.regStatesMap.entries()) {
      const fname = RAW_META.fuentes[rIdx] || "";
      const matchId = fname.match(/\[([^\]]+)\]$/);
      const oid = matchId ? matchId[1] : fname;
      if (!regMap.has(oid)) {
        const m = getSourceMeta(fname);
        const rAlt = sp.regAltMap ? sp.regAltMap.get(rIdx) : null;
        regMap.set(oid, {
          titulo: m.fullName,
          cita: m.citation,
          area: "",
          states: rStates || [],
          altMin: rAlt ? rAlt.min : null,
          altMax: rAlt ? rAlt.max : null,
          notas: (sp.regNotesMap && sp.regNotesMap.get(rIdx)) || "",
          nombreObra: ""
        });
      }
    }
  }

  // 3. Ecología, Unidades de Paisaje y Ecosistemas (Rodríguez et al., 2010)
  const confirmedUps = (detail && Array.isArray(detail.ups_gps) && detail.ups_gps.length > 0) ? detail.ups_gps : [];
  const confirmedEcos = (detail && Array.isArray(detail.ecos_gps) && detail.ecos_gps.length > 0) ? detail.ecos_gps : [];
  const estimatedEcosGis = (detail && Array.isArray(detail.ecos_est) && detail.ecos_est.length > 0) ? detail.ecos_est : [];
  const compatibleUps = computeCompatibleLandscapeUnits(sp);

  let habitatSentence = "";
  if (confirmedUps.length > 0) {
    habitatSentence = `<p>Según los especímenes georreferenciados en Venezuela, esta especie se encuentra documentada en ${confirmedUps.length === 1 ? "la unidad de paisaje" : "las unidades de paisaje"} <strong>${confirmedUps.map((u) => escapeHtml(u)).join(", ")}</strong>${sp.altMin !== null || sp.altMax !== null ? `, dentro de un gradiente altitudinal de <strong>${formatAltitudeText(sp)}</strong>` : ""}.</p>`;
  } else if (compatibleUps.length > 0) {
    const sample = compatibleUps.slice(0, 6).map((u) => escapeHtml(u)).join(", ");
    const extra = compatibleUps.length > 6 ? ` y ${compatibleUps.length - 6} más` : "";
    habitatSentence = `<p>De acuerdo con las entidades federales y el rango altitudinal reportados (${formatAltitudeText(sp)}), su ámbito potencial abarca áreas compatibles con <strong>${sample}${extra}</strong> <em>(sin colectas GPS cruzadas todavía para confirmar hábitat puntual)</em>.</p>`;
  } else {
    habitatSentence = `<p>Actualmente solo se cuenta con registro a escala de país para Venezuela, sin localidades georreferenciadas ni estados detallados para precisar su unidad de paisaje.</p>`;
  }

  const upChipsHTML = confirmedUps.length > 0
    ? confirmedUps.map((u) => `<span class="ana-chip ana-chip-up" title="Confirmada mediante colectas GPS">${escapeHtml(u)}</span>`).join("")
    : compatibleUps.length > 0
      ? compatibleUps.map((u) => `<span class="ana-chip" title="Compatible por estado y altitud">${escapeHtml(u)}</span>`).join("")
      : `<span class="muted-text">Sin datos suficientes</span>`;

  let ecoBlockHTML = "";
  if (confirmedEcos.length > 0) {
    ecoBlockHTML = confirmedEcos.map((e) => {
      const name = typeof e === "string" ? e : e.name;
      const cat = typeof e === "object" && e.cat ? ` <strong class="ana-eco-cat">[${escapeHtml(e.cat)}]</strong>` : "";
      return `<span class="ana-chip ana-chip-eco" title="Confirmado mediante colectas GPS">${escapeHtml(name)}${cat}</span>`;
    }).join("");
  } else {
    const bibInferred = inferEcosystemsFromRegionalWorks([...regMap.values()]);
    const estCombined = [];
    const seenEst = new Set();
    for (const item of bibInferred) {
      if (!seenEst.has(item)) {
        seenEst.add(item);
        estCombined.push({ name: item, cat: "", source: "bibliografía regional" });
      }
    }
    for (const e of estimatedEcosGis) {
      const name = typeof e === "string" ? e : e.name;
      const cat = typeof e === "object" && e.cat ? e.cat : "";
      if (name && !seenEst.has(name)) {
        seenEst.add(name);
        estCombined.push({ name, cat, source: "estado y altitud" });
      }
    }

    const estChips = estCombined.length > 0
      ? `<div style="margin-top:6px;">
           <div class="dossier-mini-label" style="color:#475569;">Ecosistemas potenciales estimados (por entidad federal, altitud y bibliografía):</div>
           <div class="ana-chips-wrap">
             ${estCombined.slice(0, 8).map((e) => {
               const cat = e.cat ? ` <strong class="ana-eco-cat">[${escapeHtml(e.cat)}]</strong>` : "";
               return `<span class="ana-chip" title="Estimación basada en ${escapeAttr(e.source)}">${escapeHtml(e.name)}${cat}</span>`;
             }).join("")}
           </div>
         </div>`
      : "";

    ecoBlockHTML = `
      <div class="muted-text">Sin registros GPS georreferenciados que intersecten la capa del <em>Libro Rojo de los Ecosistemas Terrestres de Venezuela</em> (Rodríguez et al., 2010).</div>
      ${estChips}
    `;
  }

  const ecologyHTML = `
    <div class="dossier-subbox">
      <div class="dossier-subbox-title">Paisaje Típico, Hábitat y Ecosistemas (Rodríguez et al., 2010)</div>
      ${habitatSentence}
      <div class="dossier-eco-cols">
        <div>
          <div class="dossier-mini-label">${confirmedUps.length > 0 ? "Unidades de Paisaje confirmadas (GPS):" : "Unidades de Paisaje compatibles (Estado + Altitud):"}</div>
          <div class="ana-chips-wrap">${upChipsHTML}</div>
        </div>
        <div>
          <div class="dossier-mini-label">Ecosistemas — Libro Rojo de los Ecosistemas Terrestres (Rodríguez et al., 2010):</div>
          <div>${ecoBlockHTML}</div>
        </div>
      </div>
    </div>
  `;

  // 4. Desglose de Distribución por Fuente Bibliográfica (formato APA uniforme)
  const sourceItems = [];
  const srcDetail = detail && detail.fuentes ? detail.fuentes : null;

  if (srcDetail) {
    const groupsBySig = new Map();
    const order = [
      { key: "cat2008", label: "<em>Nuevo Catálogo de la Flora Vascular de Venezuela</em> (Hokche et al., 2008)" },
      { key: "gbif", label: "GBIF.org (2026) — Especímenes de herbario de Venezuela (DOI: 10.15468/dl.ap459n)" },
      { key: "pterido", label: "PteridoPortal (2026) — Consorcio de Colecciones Pteridológicas" }
    ];

    for (const o of order) {
      const d = srcDetail[o.key];
      if (!d) continue;
      const stList = Array.isArray(d.states) ? [...d.states].sort() : [];
      const altTxt = formatAltPair(d.alt_min, d.alt_max);
      const sigKey = `${stList.join(",")}|${altTxt}`;
      if (!groupsBySig.has(sigKey)) {
        groupsBySig.set(sigKey, { labels: [], states: stList, altTxt, gps: 0 });
      }
      const g = groupsBySig.get(sigKey);
      g.labels.push(o.label);
      if (d.gps_count) g.gps += d.gps_count;
    }

    for (const g of groupsBySig.values()) {
      const stTxt = g.states.length ? formatStatesFull(g.states) : "citada para Venezuela sin detalle estadal";
      const gpsNote = g.gps > 0 ? ` (${fmtNum(g.gps)} registros GPS)` : "";
      sourceItems.push(`
        <li>
          <strong>${g.labels.join(" y ")}:</strong> registrada en ${escapeHtml(stTxt)}; altitud reportada: <strong>${g.altTxt}</strong>${gpsNote}.
        </li>
      `);
    }
  } else {
    const activeBaseNames = [];
    if (hasCat) activeBaseNames.push("<em>Nuevo Catálogo de la Flora Vascular de Venezuela</em> (Hokche et al., 2008)");
    if (hasGbif) activeBaseNames.push(`GBIF.org (2026)${gbifGpsCount > 0 ? ` (${fmtNum(gbifGpsCount)} colectas GPS)` : ""}`);
    if (hasPter) activeBaseNames.push(`PteridoPortal (2026)${pterGpsCount > 0 ? ` (${fmtNum(pterGpsCount)} colectas GPS)` : ""}`);
    if (activeBaseNames.length > 0) {
      const stTxt = sp.states.length ? formatStatesFull(sp.states) : "citada para Venezuela sin entidad federal detallada";
      sourceItems.push(`
        <li>
          <strong>Fuentes con distribución integrada (${activeBaseNames.join("; ")}):</strong> reportan presencia consolidada en ${escapeHtml(stTxt)} (${formatAltitudeText(sp)}).
        </li>
      `);
    }
  }

  if (hasPowo) {
    sourceItems.push(`
      <li>
        <strong><em>WCVP: World Checklist of Vascular Plants</em> (Govaerts, 2026):</strong> valida el nombre aceptado <em>${escapeHtml(sp.name)}</em> y confirma su estatus para Venezuela (${powoStatusLabel.toLowerCase()}).
      </li>
    `);
  }

  let regionalListHTML = "";
  if (regMap.size > 0) {
    const items = [...regMap.values()].map((rw) => {
      const stTxt = rw.states.length ? formatStatesFull(rw.states) : (rw.area || "área de estudio de la obra");
      const altStr = (rw.altMin !== null || rw.altMax !== null) ? ` · Altitud: ${formatAltPair(rw.altMin, rw.altMax)}` : "";
      const nomStr = rw.nombreObra && rw.nombreObra.toLowerCase() !== sp.name.toLowerCase()
        ? ` · Citada como <em>${escapeHtml(rw.nombreObra)}</em>`
        : "";
      const notaStr = rw.notas ? `<div class="dossier-reg-note">Nota en la obra: ${escapeHtml(rw.notas)}</div>` : "";
      return `
        <li class="dossier-reg-item">
          <div><strong>${escapeHtml(rw.titulo)}</strong> — ${escapeHtml(stTxt)}${altStr}${nomStr}</div>
          <div class="dossier-reg-cite">Cita: ${escapeHtml(rw.cita)}</div>
          ${notaStr}
        </li>
      `;
    }).join("");

    regionalListHTML = `
      <div style="margin-top:10px;">
        <div class="dossier-mini-label">Inventarios regionales y monografías compiladas que citan esta especie (${regMap.size}):</div>
        <ul class="dossier-bib-list">${items}</ul>
      </div>
    `;
  } else if (FICHAS_DETALLE) {
    regionalListHTML = `<p class="muted-text" style="margin:8px 0 0;">No aparece registrada en el conjunto parcial de inventarios regionales compilados hasta ahora en este portal (esta selección reúne una muestra de la literatura regional y no abarca la totalidad de los estudios florísticos publicados para Venezuela).</p>`;
  }

  const bibHTML = `
    <div class="dossier-subbox">
      <div class="dossier-subbox-title">Distribución Verificable por Fuente Bibliográfica</div>
      <ul class="dossier-bib-list">
        ${sourceItems.length ? sourceItems.join("") : "<li>Sin fuentes detalladas registradas.</li>"}
      </ul>
      ${regionalListHTML}
    </div>
  `;

  return endemismSectionHTML + ecologyHTML + bibHTML;
}

function renderSpeciesDossierCard(sp) {
  const lrInfo = CATEGORIAS_INFO[sp.lrCode] || CATEGORIAS_INFO.NE;
  const iuInfo = CATEGORIAS_INFO[sp.iuCode] || CATEGORIAS_INFO.NE;

  const stateNames = sp.states.map((s) => ESTADOS_META[s]?.nombre || s);
  const altTxt = formatAltitudeText(sp, "Sin altitud registrada en las fuentes actuales");

  const lrTaxonNote = sp.lrTrace
    ? `<div style="margin-top:6px;font-size:12px;color:#334155;"><strong>Trazabilidad taxonómica:</strong> ${escapeHtml(sp.lrTrace)}</div>`
    : "";

  const iucnTaxonNote = sp.iuAcc
    ? `<div style="margin-top:6px;font-size:12px;color:#334155;"><strong>Taxón en IUCN:</strong> <em>${escapeHtml(sp.iuAcc)}</em> (${escapeHtml(sp.iuTipo)})</div>`
    : "";

  const vernNote = sp.vernEs
    ? `<div><strong>Nombres comunes (IUCN, 2026):</strong> ${escapeHtml(sp.vernEs)}</div>`
    : "";

  const synNote = sp.note
    ? `<div style="margin-top:8px;padding:8px 12px;background:#fffbeb;border-left:4px solid #f59e0b;font-size:12.5px;color:#92400e;"><strong>Nota nomenclatural:</strong> ${escapeHtml(sp.note)}</div>`
    : "";

  const synListBlock = sp.synonyms.length > 0
    ? `<div class="syn-list-box">
        <strong style="color:#92400e;">Sinónimos y nombres históricos vinculados en las fuentes (${sp.synonyms.length})</strong>
        <div style="margin-top:4px;">
          ${sp.synonyms.map((s) => {
            const srcTxt = getSourceNamesText(s.srcIdxs);
            return `
            <div style="margin-top:3px;">
              • <em>${escapeHtml(s.synName)}</em> <span class="tax-badge tax-badge-syn">${escapeHtml(s.statusLabel)}</span>
              ${srcTxt ? `<span style="color:#64748b;font-size:11.5px;">(${escapeHtml(srcTxt)})</span>` : ""}
            </div>
          `;
          }).join("")}
        </div>
      </div>`
    : "";

  const activeMiniStyle = (mapManager && mapManager.currentMiniBasemap) || state.mapBasemap || "esri-satellite-labels";
  const altDiscrepancy = getAltitudeStateDiscrepancy(sp);

  const container = document.getElementById("dossier-card-container");
  container.innerHTML = `
    <div class="hierarchy-banner">
      <strong>Taxón Válido (Govaerts, 2026):</strong> Familia <strong>${escapeHtml(sp.family)}</strong> &rarr;
      Género <strong><em>${escapeHtml(sp.genus)}</em></strong> &rarr; Especie <strong><em>${escapeHtml(sp.name)}</em></strong>
    </div>
    <article class="powo-dossier">
      <span class="badge-family">FAMILIA: ${escapeHtml(sp.family)} · ${escapeHtml(sp.clade)}</span>
      <h2 class="dossier-title">${escapeHtml(sp.name)}</h2>
      <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
        <span class="tax-badge tax-badge-acc">Nombre Aceptado (WCVP / POWO — Govaerts, 2026)</span>
        ${sp.powoId ? `<span style="font-size:11.5px;color:#64748b;">IPNI/POWO ID: <code>${escapeHtml(sp.powoId)}</code></span>` : ""}
      </div>
      ${getEndemicBadgeHTML(sp)}
      ${synNote}

      <div class="dossier-grid">
        <div>
          <p style="margin-top:0;">
            <strong style="color:#0b3b24;">Síntesis Botánica y Distribución General</strong><br/>
            <strong>Catálogos integrados:</strong> ${renderSourceTagsHTML(sp.srcIdxs)}<br/>
            <strong>Forma de Vida:</strong> ${escapeHtml(sp.habit)}<br/>
            <strong>Rango de Altitud Reportado:</strong> ${altTxt}
            ${altDiscrepancy ? `<div class="alt-mismatch-note"><strong>Nota altitudinal:</strong> ${escapeHtml(altDiscrepancy)}</div>` : ""}
            ${vernNote}
          </p>
          <p>
            <strong style="color:#0b3b24;">Entidades Federales con Registro (${stateNames.length}):</strong>
            ${stateNames.length ? escapeHtml(stateNames.join(", ")) : "Sin distribución estadal detallada registrada"}
          </p>
        </div>
        <div>
          <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;margin-bottom:5px;">
            <span style="font-size:12px;font-weight:700;color:#0b3b24;">Distribución Estadal, Altitud y Localidades GPS</span>
            <div style="display:flex;align-items:center;gap:4px;">
              <select id="mini-map-basemap" style="font-size:11px;padding:2px 6px;border:1px solid #cbd5e1;border-radius:4px;background:#fff;">
                <option value="esri-satellite-labels" ${activeMiniStyle === "esri-satellite-labels" ? "selected" : ""}>Satélite</option>
                <option value="esri-topo" ${activeMiniStyle === "esri-topo" ? "selected" : ""}>Topográfico</option>
                <option value="carto-light" ${activeMiniStyle === "carto-light" ? "selected" : ""}>Claro</option>
              </select>
              <button type="button" id="btn-mini-png" class="btn-outline-sm" style="padding:2px 7px;font-size:11px;" title="Descargar imagen PNG de esta especie">PNG</button>
              <button type="button" id="btn-mini-geojson" class="btn-outline-sm" style="padding:2px 7px;font-size:11px;" title="Descargar GeoJSON de esta especie">GeoJSON</button>
            </div>
          </div>
          <div id="dossier-mini-map" class="dossier-mini-map"></div>
        </div>
      </div>

      <div id="dossier-rich-sections">
        ${buildDossierRichSectionsHTML(sp, FICHAS_DETALLE && FICHAS_DETALLE.species ? FICHAS_DETALLE.species[String(sp.id)] : null, GPS_BY_SPECIES ? GPS_BY_SPECIES.get(sp.id) : [])}
      </div>

      ${synListBlock}

      <div class="conservation-box">
        <strong style="color:#0b3b24;font-size:14px;">Categorías de Protección Oficial y Riesgo de Extinción</strong>
        <div class="conservation-cols">
          <div>
            <strong>1. Libro Rojo de la Flora Venezolana (Huérfano et al., 2020):</strong><br/>
            <span class="cat-badge-lg" style="background:${lrInfo.color};">${lrInfo.label}${sp.lrExtra ? ` [También en: ${escapeHtml(sp.lrExtra)}]` : ""}</span><br/>
            <span style="font-size:12px;color:#475569;">${lrInfo.desc}</span>
            ${lrTaxonNote}
          </div>
          <div>
            <strong>2. The IUCN Red List of Threatened Species (IUCN, 2026):</strong><br/>
            <span class="cat-badge-lg" style="background:${iuInfo.color};">${iuInfo.label}</span><br/>
            <span style="font-size:12px;color:#475569;">${iuInfo.desc}</span>
            ${iucnTaxonNote}
          </div>
        </div>
      </div>

      <div style="margin-top:16px;display:flex;flex-wrap:wrap;gap:8px;">
        <a class="ext-link-btn" href="${getPowoUrl(sp)}" target="_blank" rel="noopener">Consultar ficha directa en POWO (Kew)</a>
        <a class="ext-link-btn ext-link-red" href="${getIucnUrl(sp)}" target="_blank" rel="noopener">Ficha oficial en IUCN Red List</a>
        <a class="ext-link-secondary" href="https://www.ipni.org/?q=${encodeURIComponent(sp.name).replace(/%20/g, "+")}" target="_blank" rel="noopener">IPNI</a>
        <a class="ext-link-secondary" href="https://www.gbif.org/species/search?q=${encodeURIComponent(sp.name).replace(/%20/g, "+")}" target="_blank" rel="noopener">GBIF</a>
        <a class="ext-link-secondary" href="https://www.tropicos.org/name/Search?name=${encodeURIComponent(sp.name).replace(/%20/g, "+")}" target="_blank" rel="noopener">Tropicos</a>
      </div>
    </article>
  `;

  const renderMiniMapWithGps = (gpsPts, basemapStyle) => {
    if (!mapManager) return;
    let miniMin = sp.altMin;
    let miniMax = sp.altMax;
    const sliderNarrowed = state.altMin > state.altBoundMin || state.altMax < state.altBoundMax || state.selectedLandscapeUnits.size > 0;
    if (sliderNarrowed) {
      const baseMin = (miniMin !== null && miniMin !== undefined) ? Number(miniMin) : 0;
      const baseMax = (miniMax !== null && miniMax !== undefined) ? Number(miniMax) : 5000;
      const interMin = Math.max(baseMin, state.altMin);
      const interMax = Math.min(baseMax, state.altMax);
      if (interMin <= interMax) {
        miniMin = interMin;
        miniMax = interMax;
      }
    }

    const gpsFeats = (gpsPts || []).map((pt) => ({
      type: "Feature",
      properties: { src: pt.src, cnt: pt.cnt },
      geometry: { type: "Point", coordinates: [pt.lon, pt.lat] }
    }));

    mapManager.renderSpeciesMiniMap("dossier-mini-map", sp.states, miniMin, miniMax, basemapStyle, gpsFeats);
    return { miniMin, miniMax };
  };

  let lastMiniBounds = renderMiniMapWithGps(GPS_BY_SPECIES ? GPS_BY_SPECIES.get(sp.id) : [], activeMiniStyle);

  const targetSpId = sp.id;
  Promise.all([ensureGpsLoaded(), ensureFichasDetalleLoaded()]).then(([gpsIdx, fichasObj]) => {
    if (state.activeSpeciesId !== targetSpId) return;
    const pts = gpsIdx ? gpsIdx.get(targetSpId) || [] : [];
    const det = fichasObj && fichasObj.species ? fichasObj.species[String(targetSpId)] || null : null;

    const richWrap = document.getElementById("dossier-rich-sections");
    if (richWrap) {
      richWrap.innerHTML = buildDossierRichSectionsHTML(sp, det, pts);
    }
    if (pts.length > 0) {
      const curSel = document.getElementById("mini-map-basemap");
      lastMiniBounds = renderMiniMapWithGps(pts, curSel ? curSel.value : activeMiniStyle);
    }
  });

  document.getElementById("mini-map-basemap")?.addEventListener("change", (e) => {
    const pts = GPS_BY_SPECIES ? GPS_BY_SPECIES.get(sp.id) || [] : [];
    lastMiniBounds = renderMiniMapWithGps(pts, e.target.value);
  });

  document.getElementById("btn-mini-png")?.addEventListener("click", () => {
    const slug = slugifyFilename(sp.name);
    mapManager.exportMapAsPNG({
      isMiniMap: true,
      title: `${sp.name} (${sp.family})`,
      subtitle: `Estados: ${stateNames.join(", ") || "Sin registro estadal"} · Altitud: ${altTxt}`,
      altMin: (lastMiniBounds && lastMiniBounds.miniMin) ?? 0,
      altMax: (lastMiniBounds && lastMiniBounds.miniMax) ?? 5000,
      filename: `mapa_${slug}.png`
    });
  });

  document.getElementById("btn-mini-geojson")?.addEventListener("click", () => {
    const slug = slugifyFilename(sp.name);
    mapManager.exportFilteredGeoJSON({
      isMiniMap: true,
      speciesMeta: sp,
      filename: `mapa_${slug}.geojson`
    });
  });
}

// ==========================================================================
// PESTAÑA 3: ESTADO DE CONSERVACIÓN Y ENDEMISMO
// ==========================================================================
function renderConservationTab() {
  let thUnion = 0, thLr = 0, thIu = 0, thBoth = 0, evalIu = 0, lcIu = 0, neIu = 0;
  const catsOrden = ["EX", "EW", "ER", "CR", "EN", "VU", "NT", "LC", "DD"];
  const countLr = Object.fromEntries(catsOrden.map((c) => [c, 0]));
  const countIu = Object.fromEntries(catsOrden.map((c) => [c, 0]));

  for (const sp of FILTERED_SPECIES) {
    if (sp.lrThreatened || sp.iuThreatened) thUnion++;
    if (sp.lrThreatened) thLr++;
    if (sp.iuThreatened) thIu++;
    if (sp.lrThreatened && sp.iuThreatened) thBoth++;
    if (sp.iuEvaluated) evalIu++;
    if (sp.iuCode === "LC") lcIu++;
    if (sp.iuCode === "NE") neIu++;

    if (countLr[sp.lrCode] !== undefined) countLr[sp.lrCode]++;
    if (countIu[sp.iuCode] !== undefined) countIu[sp.iuCode]++;
  }

  document.getElementById("cons-m-union").textContent = fmtNum(thUnion);
  document.getElementById("cons-m-lr").textContent = fmtNum(thLr);
  document.getElementById("cons-m-iucn").textContent = fmtNum(thIu);
  document.getElementById("cons-m-both").textContent = fmtNum(thBoth);
  document.getElementById("cons-m-eval").textContent = fmtNum(evalIu);
  document.getElementById("cons-m-eval-sub").textContent = `LC: ${fmtNum(lcIu)} | NE: ${fmtNum(neIu)}`;

  const chartEl = document.getElementById("chart-conservation");
  if (!chartConservation) chartConservation = echarts.init(chartEl);
  chartConservation.setOption({
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
    legend: { bottom: 0, data: ["Libro Rojo (Huérfano et al., 2020)", "IUCN Red List (IUCN, 2026)"] },
    grid: { top: 24, left: 45, right: 16, bottom: 42 },
    xAxis: { type: "category", data: catsOrden },
    yAxis: { type: "value" },
    series: [
      { name: "Libro Rojo (Huérfano et al., 2020)", type: "bar", itemStyle: { color: "#1b4332" }, data: catsOrden.map((c) => countLr[c]) },
      { name: "IUCN Red List (IUCN, 2026)", type: "bar", itemStyle: { color: "#b91c1c" }, data: catsOrden.map((c) => countIu[c]) }
    ]
  });
  chartConservation.resize();

  let rows = FILTERED_SPECIES;
  if (state.consTableView === "evaluated") {
    rows = FILTERED_SPECIES.filter((s) => s.lrEvaluated || s.iuEvaluated);
  } else if (state.consTableView === "threatened") {
    rows = FILTERED_SPECIES.filter((s) => s.lrThreatened || s.iuThreatened);
  }

  document.getElementById("cons-table-title").textContent =
    `Matriz Comparativa de Conservación (${fmtNum(rows.length)} especies válidas)`;

  const tbody = document.querySelector("#table-conservation tbody");
  const htmlRows = [];
  const maxRows = 500;

  for (const sp of rows) {
    if (htmlRows.length >= maxRows) break;
    const estTxt = sp.states.length ? sp.states.join(" ") : "Sin registro";
    const lrLbl = CATEGORIAS_INFO[sp.lrCode]?.label || sp.lrCode;
    const iuLbl = CATEGORIAS_INFO[sp.iuCode]?.label || sp.iuCode;
    const lrSub = sp.lrTrace ? `<span class="syn-arrow-hint">${escapeHtml(sp.lrTrace)}</span>` : "";

    htmlRows.push(`
      <tr>
        <td>${escapeHtml(sp.family)}</td>
        <td>
          <button type="button" class="species-link-btn" data-open-species-id="${sp.id}">
            <em>${escapeHtml(sp.name)}</em>
          </button>
        </td>
        <td>${escapeHtml(getBiogeoText(sp))}</td>
        <td><strong>${lrLbl}</strong>${lrSub}</td>
        <td><strong>${iuLbl}</strong></td>
        <td>${sp.iuAcc ? `<em>${escapeHtml(sp.iuAcc)}</em>` : "—"}</td>
        <td>${estTxt}</td>
        <td><a href="${getIucnUrl(sp)}" target="_blank" rel="noopener">Abrir IUCN</a></td>
        <td><a href="${getPowoUrl(sp)}" target="_blank" rel="noopener">Abrir POWO</a></td>
      </tr>
    `);
  }

  tbody.innerHTML = htmlRows.length
    ? htmlRows.join("")
    : `<tr><td colspan="9">No hay registros que coincidan con el filtro actual.</td></tr>`;
}

// ==========================================================================
// PESTAÑA 4: ESTADÍSTICAS
// ==========================================================================
function renderStatsTab() {
  const famStats = new Map();
  for (const sp of FILTERED_SPECIES) {
    if (!famStats.has(sp.family)) famStats.set(sp.family, { end: 0, nat: 0 });
    const entry = famStats.get(sp.family);
    if (isEndemicUnderActiveSource(sp)) entry.end++;
    else entry.nat++;
  }
  const top12 = [...famStats.entries()]
    .map(([fam, v]) => ({ fam, total: v.end + v.nat, end: v.end, nat: v.nat }))
    .sort((a, b) => b.total - a.total)
    .slice(0, 12)
    .reverse();

  const elFam = document.getElementById("chart-families");
  if (!chartFamilies) chartFamilies = echarts.init(elFam);
  chartFamilies.setOption({
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
    legend: { bottom: 0, data: ["Endémicas de Venezuela", "Nativas / Introducidas / Cultivadas"] },
    grid: { top: 15, left: 130, right: 20, bottom: 40 },
    xAxis: { type: "value" },
    yAxis: { type: "category", data: top12.map((d) => d.fam), axisLabel: { fontSize: 11 } },
    series: [
      { name: "Endémicas de Venezuela", type: "bar", stack: "tot", itemStyle: { color: "#d97706" }, data: top12.map((d) => d.end) },
      { name: "Nativas / Introducidas / Cultivadas", type: "bar", stack: "tot", itemStyle: { color: "#2d6a4f" }, data: top12.map((d) => d.nat) }
    ]
  });
  chartFamilies.resize();

  const habMap = new Map();
  for (const sp of FILTERED_SPECIES) {
    habMap.set(sp.habit, (habMap.get(sp.habit) || 0) + 1);
  }
  const habData = [...habMap.entries()]
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value);

  const elHab = document.getElementById("chart-habits");
  if (!chartHabits) chartHabits = echarts.init(elHab);
  chartHabits.setOption({
    tooltip: { trigger: "item", formatter: "{b}: {c} ({d}%)" },
    series: [{ type: "pie", radius: ["42%", "70%"], data: habData, label: { fontSize: 11 } }]
  });
  chartHabits.resize();
}

// ==========================================================================
// EXPORTAR CSV FILTRADO
// ==========================================================================
function exportFilteredCSV() {
  const headers = [
    "Estatus_Taxonomico", "Familia", "Genero", "Nombre_Cientifico",
    "Nombre_Aceptado_POWO", "POWO_ID", "Grupo_Vascular", "Bases_de_Datos",
    "Estatus_Biogeografico", "Libro_Rojo_VE_2020", "Trazabilidad_Libro_Rojo",
    "IUCN_Red_List_Global", "Nombre_Aceptado_IUCN", "Forma_de_Vida",
    "Altitud_Min_m", "Altitud_Max_m", "Estados", "Sinonimos_Vinculados",
    "URL_POWO", "URL_IUCN"
  ];
  const lines = [headers.join(",")];
  const escRow = (arr) => arr.map((v) => `"${String(v ?? "").replace(/"/g, '""')}"`).join(",");

  for (const sp of FILTERED_SPECIES) {
    const lrLbl = CATEGORIAS_INFO[sp.lrCode]?.label || sp.lrCode;
    const iuLbl = CATEGORIAS_INFO[sp.iuCode]?.label || sp.iuCode;
    const synListTxt = sp.synonyms.map((s) => s.synName).join("; ");

    lines.push(escRow([
      "Aceptado (POWO)", sp.family, sp.genus, sp.name, sp.name, sp.powoId,
      sp.clade, getSourceNamesText(sp.srcIdxs), getBiogeoText(sp), lrLbl,
      sp.lrTrace || "", iuLbl, sp.iuAcc, sp.habit, sp.altMin ?? "", sp.altMax ?? "",
      sp.states.join(" "), synListTxt, getPowoUrl(sp), getIucnUrl(sp)
    ]));
  }

  const blob = new Blob(["\uFEFF" + lines.join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "flora_vascular_venezuela_powo.csv";
  a.click();
  URL.revokeObjectURL(url);
}

// ==========================================================================
// PUENTE REVERSIBLE PARA OTRA BIBLIOGRAFÍA / CATÁLOGOS REGIONALES
// ==========================================================================
let BASE_SPECIES_SNAPSHOT = null;
let BASE_FUENTES_SNAPSHOT = null;
let BASE_FAMILIAS_SNAPSHOT = null;

window.FloraPortalAPI = {
  get mapManager() { return mapManager; },
  get allSpecies() { return ALL_SPECIES; },
  get speciesById() { return SPECIES_BY_ID; },
  get meta() { return RAW_META; },
  get landscapeUnits() { return UP_META_LIST; },
  getSourceNamesText,
  formatAltitudeShort,
  getPowoUrl,
  getBiogeoText,
  openSpeciesDossier,
  captureBaseSnapshot() {
    if (BASE_SPECIES_SNAPSHOT) return;
    BASE_FUENTES_SNAPSHOT = [...RAW_META.fuentes];
    BASE_FAMILIAS_SNAPSHOT = [...RAW_META.familias];
    BASE_SPECIES_SNAPSHOT = ALL_SPECIES.map((sp) => ({
      sp,
      states: [...sp.states],
      altMin: sp.altMin,
      altMax: sp.altMax,
      srcIdxs: [...sp.srcIdxs]
    }));
  },
  applyRegionalMerge(activeWorks) {
    if (!BASE_SPECIES_SNAPSHOT) this.captureBaseSnapshot();

    const hadFocusBefore = Boolean(ACTIVE_REGIONAL_FOCUS);

    const baseCount = BASE_FUENTES_SNAPSHOT.length;
    const prevBaseSelected = new Set([...state.selectedSources].filter((idx) => idx < baseCount));
    RAW_META.fuentes = [...BASE_FUENTES_SNAPSHOT];
    RAW_META.familias = [...BASE_FAMILIAS_SNAPSHOT];
    REGIONAL_SOURCE_META = {};
    ACTIVE_REGIONAL_WORKS_META = [];
    ALL_SPECIES = [];
    SPECIES_BY_ID = new Map();
    const byPowoId = new Map();
    const byName = new Map();

    for (const snap of BASE_SPECIES_SNAPSHOT) {
      snap.sp.states = [...snap.states];
      snap.sp.baseStates = [...snap.states];
      snap.sp.altMin = snap.altMin;
      snap.sp.altMax = snap.altMax;
      snap.sp.baseAltMin = snap.altMin;
      snap.sp.baseAltMax = snap.altMax;
      snap.sp.srcIdxs = [...snap.srcIdxs];
      snap.sp.baseSrcIdxs = [...snap.srcIdxs];
      snap.sp.regStatesMap = new Map();
      snap.sp.regAltMap = new Map();
      snap.sp.regNotesMap = new Map();
      ALL_SPECIES.push(snap.sp);
      SPECIES_BY_ID.set(snap.sp.id, snap.sp);
      if (snap.sp.powoId) byPowoId.set(snap.sp.powoId, snap.sp);
      byName.set(snap.sp.name.toLowerCase(), snap.sp);
    }

    state.selectedSources = new Set(prevBaseSelected);
    const famSet = new Set(RAW_META.familias);
    let nextExtraId = 100000;
    const activeIds = [];

    for (const work of activeWorks || []) {
      const m = work.meta;
      if (!m || !m.id_obra) continue;
      activeIds.push(m.id_obra);
      ACTIVE_REGIONAL_WORKS_META.push(m);

      const firstAuthor = String(m.autores || "Obra regional").split(/[,&;]/)[0].trim();
      const shortLabel = `${firstAuthor} (${m.anio || "s/f"})`;
      const srcLabel = `Regional: ${shortLabel} [${m.id_obra}]`;

      REGIONAL_SOURCE_META[srcLabel] = {
        shortName: shortLabel,
        fullName: m.titulo || shortLabel,
        authors: m.autores || "",
        citation: m.cita_completa || `${m.autores || ""} (${m.anio || ""}). ${m.titulo || ""}`,
        info: `Inventario regional o monografía (${m.area_geografica || (m.estados || []).join(", ")}) integrada desde «Otra bibliografía».`
      };

      const srcIdx = RAW_META.fuentes.length;
      RAW_META.fuentes.push(srcLabel);
      state.selectedSources.add(srcIdx);

      for (const r of work.species || []) {
        const cleanStates = [...new Set((r.states || []).filter((s) => Boolean(ESTADOS_META[s])))].sort();
        const rAlt = {
          min: (r.altMin !== null && r.altMin !== undefined && !isNaN(r.altMin)) ? Number(r.altMin) : null,
          max: (r.altMax !== null && r.altMax !== undefined && !isNaN(r.altMax)) ? Number(r.altMax) : null
        };

        let target = (r.powoId && byPowoId.get(r.powoId)) || byName.get(String(r.name || "").toLowerCase());
        if (!target && r.baseId !== null && r.baseId !== undefined) {
          const cand = SPECIES_BY_ID.get(r.baseId);
          if (cand && cand.name.toLowerCase() === String(r.name || "").toLowerCase()) {
            target = cand;
          }
        }

        if (target) {
          if (!target.srcIdxs.includes(srcIdx)) target.srcIdxs.push(srcIdx);
          target.regStatesMap.set(srcIdx, cleanStates);
          target.regAltMap.set(srcIdx, rAlt);
          if (r.notas) target.regNotesMap.set(srcIdx, r.notas);
        } else {
          const newSp = {
            id: nextExtraId++,
            family: r.family,
            genus: r.genus,
            name: r.name,
            habit: r.habit || "No especificado",
            endCat: false,
            endLr: false,
            endPowo: r.endPowo === 1,
            lrCode: "NE",
            lrExtra: "",
            lrTrace: "",
            iuCode: "NE",
            iuAcc: "",
            iuTipo: "",
            iuUrl: "",
            altMin: rAlt.min,
            altMax: rAlt.max,
            states: cleanStates,
            baseStates: [],
            baseAltMin: null,
            baseAltMax: null,
            baseSrcIdxs: [],
            regStatesMap: new Map([[srcIdx, cleanStates]]),
            regAltMap: new Map([[srcIdx, rAlt]]),
            regNotesMap: new Map(r.notas ? [[srcIdx, r.notas]] : []),
            note: r.notas || "",
            cladoId: r.cladoId ?? 0,
            clade: RAW_META.clados[r.cladoId ?? 0] || "Plantas Vasculares",
            vernEs: "",
            powoId: r.powoId || "",
            srcIdxs: [srcIdx],
            synCount: 0,
            bioStatus: r.bioStatus ?? 1,
            synonyms: [],
            lrThreatened: false,
            lrEvaluated: false,
            iuThreatened: false,
            iuEvaluated: false
          };
          famSet.add(newSp.family);
          ALL_SPECIES.push(newSp);
          SPECIES_BY_ID.set(newSp.id, newSp);
          if (newSp.powoId) byPowoId.set(newSp.powoId, newSp);
          byName.set(newSp.name.toLowerCase(), newSp);
        }
      }
    }

    RAW_META.familias = [...famSet].sort();
    ALL_GENERA_SORTED = [...new Set(ALL_SPECIES.map((s) => s.genus))].sort();
    TOTAL_GENERA_ALL = ALL_GENERA_SORTED.length;

    syncEffectiveSpeciesDistributions();
    ACTIVE_REGIONAL_FOCUS = buildRegionalFocusSpec();

    refreshSidebarDynamicCounts();

    resetResultPages();
    const shouldZoomBackOut = hadFocusBefore && !ACTIVE_REGIONAL_FOCUS;
    applyFiltersAndRender({ skipCamera: !shouldZoomBackOut });

    if (mapManager) {
      mapManager.setMainRegionalOverlay(activeIds, ACTIVE_REGIONAL_FOCUS);
    }
  }
};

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
