// =============================================================================
// Vista Mapa (inspirada en Global Forest Watch):
//   carril de grupos | menú de capas/filtros | mapa | leyenda | panel de análisis
// =============================================================================
import { TECHO_ALTITUD_M, LAYERS, LAYER_GROUPS, ESFUERZO_VISTAS, BASEMAPS, DEFAULT_BASEMAP, STATES, CONS, CONS_ORDER, BIO_COLORS, EVIDENCE, EVIDENCE_BY_KEY, PAGE_SIZE, WORK_KEYS, EVIDENCE_GROUPS, NOMBRE_LLANO, VINCULOS_OBRA, DEFAULT_EV_KEYS, CHOR_DEFAULT_KEYS, COUNTED_KEYS, cuentaComoPresencia, REGIONES_PAISAJE, RESPALDO_NIVELES, INVASORAS, iucnDownloadDate, consLabel, consInk, refName, citaEnTexto, REFS, ESEQUIBO, POSIBLES_ESTADO_ENTERO, PROYECTO, fechaConsulta } from "../config.js";
import { DB, loadJSON, getZonas, getEvidence, getGpsPoints, getCultivadas, getEjemplaresEtiqueta, getEcoFlora, getObras, getRespaldo, getInvasoras, nivelesRespaldo, nivelLabel, respSinContar, estatusOpciones, estatusDe, estatusLabel, leerFiltros, applyFilters, facetPools, FILTER_DEFAULTS, filtersActive, norm, multi, toggleValue, matchOne, taxonHref, vernCoincide } from "../store.js";
import { resolveArea, countEvidence, evidenceDef, matchEvidence, orderedKeys, presenceClass } from "../evidence.js";
import { setQuery } from "../nav.js";
import { $, $$, esc, fmt, pct, h, sciName, sciAuth, consPills, evBadge, barList, stackBar, widget, fold, pager, downloadXLSX, slug, toast, ICONS, loadVendor, mqPhone, mapTouchOptions, MAP_LOCALE, respaldoAyuda, notaSinContar, estatusAyuda, errorCarga } from "../ui.js";
import { createAnalyzer } from "./mapa_analisis.js";
import { obraDocumentaEstado } from "../analisis.js";
import { perfilHTML, perfilBreve } from "../perfil.js";
import { createRelief } from "./mapa_relieve.js";
import { createEsfuerzo } from "./mapa_esfuerzo.js";
import { obraHeader, obraResumen, lineaObra, excelObra, cargarFichas, fichasListas } from "./mapa_obra.js";
import { createCalor } from "./mapa_calor.js";
import { createListaObras } from "./mapa_obras_lista.js";
import { dibujarEsequibo, bajarEsequibo } from "../esequibo.js";
import { hayWebGL } from "../mapa_estatico.js";

let AN = null;
let REL = null;
let ESF = null;
let LISTA = null;
let CALOR = null;

const RAMP = ["#eef5dc", "#cfe39a", "#a9cf5e", "#7fb135", "#57891d", "#36600f", "#1f3d07"];
const AREA_PRIORITY = ["esfuerzo", "zonas", "anp", "cuencas", "municipios", "ecosistemas", "paisajes", "estados", "calor"];
const ECO_EXTRA_COLOR = "#cfcfc6";
// Colores para «colorear por formación» (paleta cualitativa; se asignan por orden alfabético de
// los nombres de la capa). Agua e intervenidas llevan colores fijos para no confundirse.
const ECO_PALETTE = ["#1b9e77", "#d95f02", "#7570b3", "#e7298a", "#66a61e", "#e6ab02", "#a6761d", "#1f78b4", "#b2df8a", "#fb9a99",
  "#cab2d6", "#ff7f00", "#6a3d9a", "#b15928", "#33a02c", "#fdbf6f", "#8dd3c7", "#bc80bd", "#80b1d3", "#fccde5", "#b3de69", "#d9d9d9", "#ffed6f"];
const ECO_FIXED = { "Cuerpos de agua": "#4a90c2", "Áreas intervenidas": "#bdb8ad" };

const S = {
  map: null,
  filters: FILTER_DEFAULTS(),
  active: new Set(),
  opacity: {},
  basemap: DEFAULT_BASEMAP,
  menu: null,              // id de grupo abierto o "filtros"
  area: { type: "pais", id: "VE", name: "Venezuela" },
  evMap: null,             // Map sp -> record del área actual
  evSel: null,   // null = fuentes marcadas por defecto (selectArea; config.js → DEFAULT_EV_KEYS)
  ecoColor: "riesgo",   // capa de formaciones: «riesgo» (Libro Rojo) o «formacion» (un color por formación)
  ecoOff: new Set(),    // formaciones ocultas con el selector
  vistaPrev: null,      // capas y formaciones visibles antes de analizar una formación (vistaFormacion)
  ecoNames: [],         // nombres de la capa (los rellena enableLayer)
  evMode: "any",
  metric: "total",
  chorKeys: null,          // Set de evidencias usadas en coropleta (null = todas)
  tab: "resumen",
  page: 1,
  listQ: "",
  sort: "name",
  filtered: [],
  filteredIds: new Set(),
  geo: {},                 // datos geojson cargados por capa
  ecoFlora: null,
  obras: null,
  evidence: null,
  gpsFC: null,
  root: null,
  token: 0,
  includeNoAlt: false,
  drawing: false,
  folds: new Map(),        // secciones plegadas del panel que el lector abrió o cerró
  chartScope: "all",       // alcance de los gráficos en áreas analizadas
  altLo: "", altHi: "", altKeepNo: true, ecoSel: new Set(),   // filtros del listado
};

// Al imprimir, el panel sale completo: se abren las secciones plegadas y después se cierran
let abiertosAlImprimir = [];
window.addEventListener("beforeprint", () => { abiertosAlImprimir = $$("#data-panel details:not([open])"); abiertosAlImprimir.forEach((d) => { d.open = true; }); });
window.addEventListener("afterprint", () => { abiertosAlImprimir.forEach((d) => { d.open = false; }); abiertosAlImprimir = []; });

// ---------------------------------------------------------------------------
export async function render(root, { query }) {
  S.root = root;
  readQuery(query);
  root.innerHTML = `
  <h1 class="solo-lector">Mapa de la flora de Venezuela</h1>
  <div class="map-app">
    <nav class="map-rail" aria-label="Menú del mapa">
      ${LAYER_GROUPS.map((g) => `<button type="button" data-menu="${g.id}" title="${esc(g.label)}">${ICONS[g.icon]}<span>${esc(g.label)}</span></button>`).join("")}
      <button type="button" data-menu="filtros" class="rail-filter" title="Elegir qué plantas cuentan en el mapa y en el panel">${ICONS.filter}<span>Filtrar plantas</span><em id="rail-filter-n" hidden></em></button>
    </nav>
    <aside class="map-menu" id="map-menu" hidden></aside>
    <div class="map-wrap">
      <div id="map" aria-label="Mapa de Venezuela"></div>
      <div class="map-loading" id="map-loading"><div class="spinner"></div><span>Cargando capas…</span></div>
      <div class="legend" id="legend"></div>
      <div class="map-top">
        <div class="map-hint" id="map-hint">Haz clic en un estado o en un polígono de una capa activa para analizar el área</div>
        <div class="map-filter" id="map-filter" role="status" hidden></div>
      </div>
      <div class="rel-readout" id="rel-readout" hidden></div>
      <div class="basemap-box" id="basemap-box">
        <button type="button" class="basemap-btn" id="basemap-btn" aria-expanded="false" aria-controls="basemap-list">${ICONS.basemap}<span>Mapa base: <b id="basemap-cur">${esc(BASEMAPS[S.basemap].label)}</b></span></button>
        <div class="basemap-list" id="basemap-list" hidden role="radiogroup" aria-label="Mapa base">${Object.entries(BASEMAPS).map(([k, b]) => `<button type="button" role="radio" data-base="${k}" aria-checked="${k === S.basemap}" class="${k === S.basemap ? "on" : ""}">${esc(b.label)}</button>`).join("")}</div>
      </div>
    </div>
    <aside class="data-panel" id="data-panel"><div class="panel-loading"><div class="spinner"></div></div></aside>
  </div>`;

  bindChrome();
  const tok = ++S.token;
  // Datos y librerías se piden a la vez; el mapa se crea en cuanto llega MapLibre.
  // Turf (análisis de zonas) se descarga en paralelo y se espera junto con los datos.
  const datos = Promise.all([
    loadJSON("estados"), getEvidence(), getEcoFlora(), getObras(),
    loadJSON("formaciones_alt", "data/formaciones_alt.json").catch(() => null),
    loadVendor("turf"), getRespaldo(), getInvasoras(),
  ]);
  datos.catch(() => {});
  try { await loadVendor("maplibre"); } catch (err) {
    $("#map-loading").hidden = true;
    $("#data-panel").innerHTML = `<div class="panel-pad">${errorCarga(err)}</div>`;
    return;
  }
  if (tok !== S.token) return;
  try { initMap(); } catch (err) {
    S.map = null;
    if (hayWebGL()) throw err;   // otro fallo: lo explica main.js
    await sinWebGL(root, query, datos, tok);
    return;
  }
  AN = createAnalyzer({ S, selectArea, renderPanel, renderMenu, filterSentence });
  REL = createRelief({ S, writeQuery, renderLegend, renderMenu, disableLayer, analizarZona: (z) => AN.runZona(z) });
  REL.readQuery(query);
  LISTA = createListaObras({ S, abrirObra, fitObras });
  CALOR = createCalor({ S, onFiltersChanged });
  ESF = createEsfuerzo({ S, selectArea, renderLegend, renderMenu, writeQuery, analizar: (a) => AN.runFromLayerArea(a) });
  if (S.menu === "analizar" || S.menu === "relieve") renderMenu();   // menú abierto mientras cargaba el mapa
  try {
    const [estados, ev, eco, obras, formAlt] = await datos;
    if (tok !== S.token) return;
    S.geo.estados = estados; S.evidence = ev; S.ecoFlora = eco; S.obras = obras; S.formAlt = formAlt?.formaciones || {};
  } catch (err) {
    $("#map-loading").hidden = true;
    $("#data-panel").innerHTML = `<div class="panel-pad">${errorCarga(err)}</div>`;
    return;
  }
  recomputeFiltered();
  await whenMapReady();
  AN.ensureLayers();
  for (const id of S.active) await enableLayer(id, false);
  await REL.restore();
  $("#map-loading").hidden = true;
  // La zona del enlace se abre directamente: pasar antes por el país borraba las fuentes marcadas del enlace
  if (!S.zonaQ || !(await AN.runFromQuery(S.zonaQ))) await selectArea(S.area, { fly: S.area.type !== "pais", fromUrl: true });
  renderLegend();
}

// Sin WebGL no hay mapa interactivo: mapa por estados en SVG con las mismas cifras (mapa_sinwebgl.js)
async function sinWebGL(root, query, datos, tok) {
  const [estados, ev, eco, obras] = await datos;
  if (tok !== S.token) return;
  S.geo.estados = estados; S.evidence = ev; S.ecoFlora = eco; S.obras = obras;
  S.sinWebGL = true;
  recomputeFiltered();
  const { renderSinWebGL } = await import("./mapa_sinwebgl.js");
  if (tok !== S.token) return;
  await renderSinWebGL(root, query, { S, RAMP, stateValues, breaks, colorFor, filterSentence, exportExcel,
    async prepararZona(area) {   // deja la zona lista para exportExcel, con las fuentes marcadas por defecto
      S.area = area; S.listQ = ""; S.altLo = S.altHi = ""; S.ecoSel = new Set(); S.evMode = "any"; S.sort = "name";
      S.evMap = await resolveArea(area);
      S.evSel = defaultEvSel();
      return selectedSpecies(areaSpecies());
    } });
}

// Navegación externa dentro de la misma vista (p. ej. un enlace #/mapa?area=...)
export async function update({ query }) {
  if (S.sinWebGL) { S.token++; readQuery(query); await sinWebGL(S.root, query, Promise.resolve([S.geo.estados, S.evidence, S.ecoFlora, S.obras]), S.token); return; }
  if (!S.map || !S.evidence) return;
  const prevArea = S.area;
  readQuery(query);
  REL.readQuery(query);
  recomputeFiltered();
  for (const id of S.active) await enableLayer(id, false);
  for (const L of LAYERS) if (!S.active.has(L.id)) setLayerVisibility(L.id, false);
  await REL.restore();
  updateChoropleth();
  refreshPointLayers();
  CALOR.pintar();
  renderLegend();
  renderMenu();
  const zq = S.zonaQ, cur = prevArea.type === "custom" ? AN.zoneQuery(prevArea) : {};
  if (zq) {
    const same = zq.zona === cur.zona && zq.alt === (cur.alt || "") && zq.fv === (cur.fv || "");
    if (same) { S.area = prevArea; await selectArea(prevArea, { fromUrl: true, keepSel: true, fly: false }); }   // misma zona: no se recalcula
    else await AN.runFromQuery(zq);
    return;
  }
  await selectArea(S.area, { fromUrl: true });
}

export function destroy() {
  S.token++;
  S.sinWebGL = false;
  if (REL) REL.destroy();
  AN = null; REL = null; ESF = null; CALOR = null;   // se crean de nuevo con el mapa de la próxima visita
  if (S.offDocClick) S.offDocClick();
  if (S.map) { S.map.remove(); S.map = null; }
  S.mapReady = null;   // las acciones aplazadas hasta el estilo (mapa_analisis.js) no se repiten sobre un mapa cerrado
  S.geo = { estados: S.geo.estados };
  S.gpsFC = null;
}

// ---------------------------------------------------------------------------
// URL <-> estado
function readQuery(q) {
  S.filters = leerFiltros(q);
  S.active = new Set((q.capas || LAYERS.filter((l) => l.defaultOn).map((l) => l.id).join(",")).split(",").filter((id) => LAYERS.some((l) => l.id === id)));
  S.basemap = BASEMAPS[q.base] ? q.base : DEFAULT_BASEMAP;
  S.metric = q.metrica || "total";
  S.esfVista = ESFUERZO_VISTAS.some((v) => v.id === q.esf) ? q.esf : ESFUERZO_VISTAS[0].id;
  S.evMode = ["any", "all", "only"].includes(q.modo) ? q.modo : "any";
  // ev ausente = fuentes por defecto; «ninguna» = el lector las desactivó todas
  // Claves desconocidas en el enlace se ignoran; si no queda ninguna válida, valen las de por defecto
  // (auditoría H2, 2026-12-12). «ninguna» sigue siendo la elección explícita de no marcar ninguna.
  const evValidas = (s) => String(s).split(",").filter((k) => EVIDENCE_BY_KEY[k]);
  S.evSel = q.ev == null || q.ev === "" ? null : q.ev === "ninguna" ? new Set() : evValidas(q.ev).length ? new Set(evValidas(q.ev)) : null;
  S.chorKeys = q.coro && evValidas(q.coro).length ? new Set(evValidas(q.coro)) : null;
  S.tab = q.tab === "especies" ? "especies" : "resumen";
  // Zona analizada compartible por enlace (territorios + recortes; sin polígonos dibujados)
  S.zonaQ = q.zona ? { zona: q.zona, alt: q.alt || "", fv: q.fv || "" } : null;
  if (q.area) {
    const [type, ...rest] = q.area.split(":");
    S.area = { type, id: rest.join(":"), name: "" };
    if (type === "estado" && !STATES[S.area.id]) S.area = { type: "pais", id: "VE", name: "Venezuela" };   // sigla inexistente (H2)
  } else S.area = { type: "pais", id: "VE", name: "Venezuela" };
}

function writeQuery() {
  setQuery({
    ...S.filters,
    capas: S.active.size ? [...S.active].join(",") : "ninguna",   // vacío explícito: si no, al recargar volverían las capas por defecto
    base: S.basemap === DEFAULT_BASEMAP ? "" : S.basemap,
    metrica: S.metric === "total" ? "" : S.metric,
    esf: S.active.has("esfuerzo") && S.esfVista !== ESFUERZO_VISTAS[0].id ? S.esfVista : "",
    area: S.area.type === "pais" || S.area.type === "custom" ? "" : `${S.area.type}:${S.area.id}${S.area.toda ? ":obra" : ""}`,
    // Con las fuentes por defecto el enlace no las lleva: queda corto y vale aunque se añada una fuente
    ev: S.evSel == null || (S.evMap && S.evMode !== "only" && esSeleccionDefecto()) ? "" : S.evSel.size ? [...S.evSel].join(",") : "ninguna",
    modo: S.evMode === "any" ? "" : S.evMode,
    coro: S.chorKeys ? [...S.chorKeys].join(",") : "",
    tab: S.tab === "resumen" ? "" : S.tab,
    ...(S.area.type === "custom" && AN ? AN.zoneQuery(S.area) : {}),
    ...(REL ? REL.query() : {}),
  });
}

function recomputeFiltered() {
  S.filtered = applyFilters(S.filters);
  S.filteredIds = new Set(S.filtered.map((s) => s.id));
  const n = Object.values(S.filters).filter((v) => v !== "" && v != null).length;
  const badge = $("#rail-filter-n");
  if (badge) { badge.hidden = !n; badge.textContent = n; }
}

// ---------------------------------------------------------------------------
// Mapa
function initMap() {
  const b = BASEMAPS[S.basemap];
  S.map = new maplibregl.Map({
    container: "map",
    locale: MAP_LOCALE,
    style: {
      version: 8,
      sources: { base: baseSource(b), ...(b.labels ? { labels: labelSource(b) } : {}) },
      layers: [
        { id: "bg", type: "background", paint: { "background-color": "#dfe3da" } },
        { id: "base", type: "raster", source: "base" },
        ...(b.labels ? [{ id: "labels", type: "raster", source: "labels" }] : []),
      ],
    },
    bounds: [[-73.5, 0.5], [-58, 12.4]],
    fitBoundsOptions: { padding: 20 },
    attributionControl: { compact: true, customAttribution: `<a href="#/fuentes?sec=licencias">Licencias de los datos</a>` },
    maxZoom: 15,
    ...mapTouchOptions(),
  });
  // Las capas propias solo necesitan el estilo; no se espera a las teselas del mapa base
  // (con conexión lenta o teselas bloqueadas el evento «load» puede tardar mucho).
  S.mapReady = new Promise((res) => {
    let done = false;
    const ok = () => { if (!done) { done = true; res(); } };
    S.map.once("load", ok);
    S.map.once("style.load", ok);
    const iv = setInterval(() => { if (!S.map) return clearInterval(iv); if (S.map.isStyleLoaded()) { clearInterval(iv); ok(); } }, 200);
  });
  S.mapReady.then(() => S.map && dibujarEsequibo(S.map, { antes: S.map.getStyle().layers.find((l) => !["bg", "base"].includes(l.id))?.id }));
  $("#map").dataset.dark = b.dark ? "1" : "";
  S.map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
  S.map.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-right");
  // La leyenda y el selector de mapa base se apoyan sobre los créditos, que cambian de alto según el ancho
  const creditos = $(".maplibregl-ctrl-attrib", $("#map"));
  if (creditos) new ResizeObserver(() => $(".map-wrap")?.style.setProperty("--creditos", `${creditos.offsetHeight}px`)).observe(creditos);
  S.map.on("error", (e) => { if (e?.error?.status !== 404) console.warn("Mapa:", e?.error?.message || e); });
  S.popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false, className: "hover-pop", offset: 8 });
  S.map.on("click", onMapClick);
  S.map.on("dblclick", (e) => AN && AN.onDrawDblClick(e));
  S.map.on("mousemove", onMapHover);
  S.map.on("mouseout", () => S.popup.remove());
}

function whenMapReady() {
  return S.mapReady;
}

const baseSource = (b) => ({ type: "raster", tiles: b.tiles, tileSize: 256, maxzoom: b.maxzoom || 18, attribution: b.attribution });
const labelSource = (b) => ({ type: "raster", tiles: b.labels, tileSize: 256, maxzoom: b.maxzoom || 18 });

// Cambio de mapa base: se reemplazan la fuente base (siempre la capa inferior) y,
// si existe, la de etiquetas (por encima de las capas temáticas). La atribución
// se actualiza porque cada servicio exige la suya.
function setBasemap(key) {
  const b = BASEMAPS[key];
  if (!b) return;
  S.basemap = key;
  const m = S.map;
  const ids = m.getStyle().layers.map((l) => l.id);
  const above = ids[ids.indexOf("base") + 1];
  if (m.getLayer("base")) m.removeLayer("base");
  if (m.getSource("base")) m.removeSource("base");
  m.addSource("base", baseSource(b));
  m.addLayer({ id: "base", type: "raster", source: "base" }, above && above !== "labels" ? above : undefined);
  if (m.getLayer("labels")) m.removeLayer("labels");
  if (m.getSource("labels")) m.removeSource("labels");
  if (b.labels) { m.addSource("labels", labelSource(b)); m.addLayer({ id: "labels", type: "raster", source: "labels" }); }
  orderLayers();
  $("#basemap-cur").textContent = b.label;
  $$("#basemap-list button").forEach((x) => { x.classList.toggle("on", x.dataset.base === key); x.setAttribute("aria-checked", x.dataset.base === key); });
  $("#map").dataset.dark = b.dark ? "1" : "";
  writeQuery();
}

const layerDef = (id) => LAYERS.find((l) => l.id === id);

async function loadLayerGeo(L) {
  if (S.geo[L.id]) return S.geo[L.id];
  const gj = L.id === "zonas" ? await getZonas() : await loadJSON(`layer_${L.id}`, L.path);
  // Índice de feature estable (coincide con la clave usada por el pipeline).
  gj.features.forEach((f, i) => { f.properties = { ...(f.properties || {}), _i: i }; });
  S.geo[L.id] = gj;
  return gj;
}

async function enableLayer(id, persist = true) {
  const L = layerDef(id);
  if (!L) return;
  S.active.add(id);
  if (!S.map) return;   // el mapa aún no existe: init activa después todas las capas de S.active
  await whenMapReady();   // MapLibre no admite capas nuevas hasta que el estilo termina de cargar
  const m = S.map;
  if (POINT_LAYERS[id]) {
    await ensurePointsLayer(id);
  } else if (id === "calor") {
    if (m.getSource("src-calor")) { setLayerVisibility(id, true); CALOR.pintar(); }
    else await CALOR.activar(["etiqueta-pts", "cultivadas-pts", "gps-pts"].find((l) => m.getLayer(l)));
    if (S.map !== m) return;   // se salió del mapa mientras cargaban los puntos
    if (!S.active.has(id)) setLayerVisibility(id, false);   // o se apagó la capa
  } else if (!m.getSource(`src-${id}`)) {
    const gj = id === "estados" ? S.geo.estados : await loadLayerGeo(L);
    m.addSource(`src-${id}`, { type: "geojson", data: gj, promoteId: id === "estados" ? "id" : "_i" });
    const before = ["etiqueta-pts", "cultivadas-pts", "gps-pts"].find((l) => m.getLayer(l));
    const op = S.opacity[id] ?? 1;
    if (id === "estados") {
      m.addLayer({ id: "estados-fill", type: "fill", source: "src-estados", paint: { "fill-color": ["coalesce", ["feature-state", "color"], "#f3f3ee"], "fill-opacity": 0.78 * op } }, before);
      m.addLayer({ id: "estados-line", type: "line", source: "src-estados", paint: { "line-color": "#ffffff", "line-width": 1 } }, before);
    } else if (id === "ecosistemas") {
      S.ecoNames = [...new Set(gj.features.map((f) => f.properties.ecosistema).filter(Boolean))].sort((x, y) => x.localeCompare(y, "es"));
      m.addLayer({ id: "ecosistemas-fill", type: "fill", source: "src-ecosistemas", paint: { "fill-color": ECO_EXTRA_COLOR, "fill-opacity": 0.55 * op } }, before);
      m.addLayer({ id: "ecosistemas-line", type: "line", source: "src-ecosistemas", paint: { "line-color": "#ffffff", "line-width": 0.5, "line-opacity": 0.7 } }, before);
      applyEcoStyle();
    } else if (id === "paisajes") {
      const expr = ["match", ["get", "region"]];
      for (const [r, , c] of REGIONES_PAISAJE) expr.push(r, c);
      expr.push(ECO_EXTRA_COLOR);
      m.addLayer({ id: "paisajes-fill", type: "fill", source: "src-paisajes", paint: { "fill-color": expr, "fill-opacity": 0.55 * op } }, before);
      m.addLayer({ id: "paisajes-line", type: "line", source: "src-paisajes", paint: { "line-color": "#ffffff", "line-width": 0.8, "line-opacity": 0.8 } }, before);
    } else if (id === "anp") {
      m.addLayer({ id: "anp-fill", type: "fill", source: "src-anp", paint: { "fill-color": "#3f7d20", "fill-opacity": 0.28 * op } }, before);
      m.addLayer({ id: "anp-line", type: "line", source: "src-anp", paint: { "line-color": "#2c5a14", "line-width": 1.1 } }, before);
    } else if (id === "cuencas") {
      m.addLayer({ id: "cuencas-fill", type: "fill", source: "src-cuencas", paint: { "fill-color": "#4a90c2", "fill-opacity": 0.12 * op } }, before);
      m.addLayer({ id: "cuencas-line", type: "line", source: "src-cuencas", paint: { "line-color": "#2b6f9e", "line-width": 0.9 } }, before);
    } else if (id === "municipios") {
      m.addLayer({ id: "municipios-fill", type: "fill", source: "src-municipios", paint: { "fill-color": "#b7791f", "fill-opacity": 0.06 * op } }, before);
      m.addLayer({ id: "municipios-line", type: "line", source: "src-municipios", paint: { "line-color": "#e0a030", "line-width": 1 } }, before);
    } else if (id === "esfuerzo") {
      ESF.addLayers(before);
    } else if (id === "zonas") {
      m.addLayer({ id: "zonas-fill", type: "fill", source: "src-zonas", filter: ["==", ["geometry-type"], "Polygon"], paint: { "fill-color": "#c8553d", "fill-opacity": 0.18 * op } }, before);
      m.addLayer({ id: "zonas-line", type: "line", source: "src-zonas", filter: ["==", ["geometry-type"], "Polygon"], paint: { "line-color": "#a33f2a", "line-width": 1.3, "line-dasharray": [2, 1.5] } }, before);
      m.addLayer({ id: "zonas-pt", type: "circle", source: "src-zonas", filter: ["==", ["geometry-type"], "Point"], paint: { "circle-color": "#c8553d", "circle-radius": 6, "circle-stroke-color": "#fff", "circle-stroke-width": 1.5 } }, before);
    }
    m.addLayer({ id: `${id}-hl`, type: "line", source: `src-${id}`, filter: ["==", ["id"], -999999], paint: { "line-color": "#111", "line-width": 2.6 } });
  } else {
    setLayerVisibility(id, true);
  }
  if (id === "zonas") LISTA?.aplicar();   // estudios ocultos en la lista del menú «Literatura»
  if (id === "esfuerzo") { ESF.pintar(); S.map.setPaintProperty("esfuerzo-fill", "fill-opacity", ESF.OPACIDAD * (S.opacity.esfuerzo ?? 1)); }
  if (id === "estados") updateChoropleth();
  orderLayers();
  if (persist) { writeQuery(); renderLegend(); renderMenu(); }
}

// Capa de formaciones: color (por riesgo o por formación) y formaciones visibles (selector)
function ecoColorOf(name) {
  if (S.ecoColor === "formacion") {
    if (ECO_FIXED[name]) return ECO_FIXED[name];
    const libres = S.ecoNames.filter((n) => !ECO_FIXED[n]);
    return ECO_PALETTE[libres.indexOf(name) % ECO_PALETTE.length] || ECO_EXTRA_COLOR;
  }
  const e = ecoInfo(name);
  return e ? CONS[e.cat]?.color || ECO_EXTRA_COLOR : ECO_EXTRA_COLOR;
}
function applyEcoStyle() {
  const m = S.map;
  if (!m?.getLayer("ecosistemas-fill") || !S.ecoNames.length) return;
  const expr = ["match", ["get", "ecosistema"]];
  for (const n of S.ecoNames) expr.push(n, ecoColorOf(n));
  expr.push(ECO_EXTRA_COLOR);
  m.setPaintProperty("ecosistemas-fill", "fill-color", expr);
  const filt = S.ecoOff.size ? ["!", ["in", ["get", "ecosistema"], ["literal", [...S.ecoOff]]]] : null;
  m.setFilter("ecosistemas-fill", filt);
  m.setFilter("ecosistemas-line", filt);
}

function sublayers(id) {
  const ids = { estados: ["estados-fill", "estados-line", "estados-hl"], ecosistemas: ["ecosistemas-fill", "ecosistemas-line", "ecosistemas-hl"], paisajes: ["paisajes-fill", "paisajes-line", "paisajes-hl"], anp: ["anp-fill", "anp-line", "anp-hl"], cuencas: ["cuencas-fill", "cuencas-line", "cuencas-hl"], municipios: ["municipios-fill", "municipios-line", "municipios-hl"], esfuerzo: ["esfuerzo-fill", "esfuerzo-trama", "esfuerzo-line", "esfuerzo-est", "esfuerzo-hl"], calor: ["calor-img", "calor-fill", "calor-line"], zonas: ["zonas-fill", "zonas-line", "zonas-pt", "zonas-hl"], gps: ["gps-pts"], cultivadas: ["cultivadas-pts"] }[id] || [];
  return ids.filter((l) => S.map && S.map.getLayer(l));
}

function setLayerVisibility(id, on) {
  for (const l of sublayers(id)) S.map.setLayoutProperty(l, "visibility", on ? "visible" : "none");
}

function disableLayer(id) {
  S.active.delete(id);
  setLayerVisibility(id, false);
  writeQuery(); renderLegend(); renderMenu();
}

function orderLayers() {
  // Orden de dibujo: estados < ecosistemas < cuencas < anp < zonas < gps < resaltes
  const order = ["estados", "calor", "esfuerzo", "paisajes", "ecosistemas", "municipios", "cuencas", "anp", "zonas"];
  for (const id of order) for (const l of sublayers(id)) if (!l.endsWith("-hl")) S.map.moveLayer(l);
  for (const id of Object.keys(POINT_LAYERS)) for (const l of sublayers(id)) S.map.moveLayer(l);
  for (const id of order) if (S.map.getLayer(`${id}-hl`)) S.map.moveLayer(`${id}-hl`);
  bajarEsequibo(S.map);
  if (REL) REL.raise();
  if (S.map.getLayer("labels")) S.map.moveLayer("labels");
  for (const l of ["ana-sel-fill", "ana-sel-line", "ana-hits", "ana-draw-fill", "ana-draw-line", "ana-draw-pt"]) if (S.map.getLayer(l)) S.map.moveLayer(l);
}

function setOpacity(id, v) {
  S.opacity[id] = v;
  const base = { "estados-fill": 0.78, "ecosistemas-fill": 0.55, "paisajes-fill": 0.55, "anp-fill": 0.28, "cuencas-fill": 0.12, "municipios-fill": 0.06, "zonas-fill": 0.18, "esfuerzo-fill": ESF?.OPACIDAD ?? 0.85 };
  for (const l of sublayers(id)) {
    if (base[l] != null) S.map.setPaintProperty(l, "fill-opacity", base[l] * v);
    if (l === "calor-img") S.map.setPaintProperty(l, "raster-opacity", v);
    if (l.endsWith("-pts")) S.map.setPaintProperty(l, "circle-opacity", 0.75 * v);
  }
}

// Capas de puntos: ocurrencias georreferenciadas (presencia, GBIF y PteridoPortal) y ejemplares cultivados de
// GBIF (evidencia «Cultivada (herbario)», que no es presencia). Cada una carga sus puntos como
// [id, lat, lon, fuente, n] y tiene su color.
const POINT_LAYERS = {
  gps: { load: async () => (await getGpsPoints()).points, color: ["match", ["get", "src"], "P", "#138a72", "#6c9a1f"] },
  cultivadas: {
    // [id, lat, lon, n, fuente G/P] → «CG» / «CP»: cada fuente con el color de su evidencia (hgc, hpc)
    load: async () => ((await getCultivadas())?.points || []).map(([sp, lat, lon, n, f]) => [sp, lat, lon, "C" + (f || "G"), n]),
    color: ["match", ["get", "src"], "CP", EVIDENCE_BY_KEY.hpc?.color || "#c9a36b", EVIDENCE_BY_KEY.hgc?.color || "#b08d57"],
  },
  // Punto aproximado, situado por la localidad de la etiqueta: anillo hueco, para no confundirlo con un GPS
  etiqueta: {
    load: async () => Object.entries((await getEjemplaresEtiqueta())?.species || {}).flatMap(([sp, l]) => l.filter((e) => e.pt).map((e) => [Number(sp), e.pt[0], e.pt[1], "E", 1])),
    color: "#fff", borde: EVIDENCE_BY_KEY.het?.color,
  },
};
S.ptsRaw = {};
S.ptsCount = {};

async function ensurePointsLayer(id) {
  if (!S.ptsRaw[id]) S.ptsRaw[id] = await POINT_LAYERS[id].load();
  const fc = buildPointsFC(id);
  if (!S.map.getSource(`src-${id}`)) {
    S.map.addSource(`src-${id}`, { type: "geojson", data: fc });
    S.map.addLayer({
      id: `${id}-pts`, type: "circle", source: `src-${id}`,
      paint: {
        "circle-color": POINT_LAYERS[id].color,
        "circle-radius": POINT_LAYERS[id].borde ? ["interpolate", ["linear"], ["zoom"], 4, 4, 9, 7] : ["interpolate", ["linear"], ["zoom"], 4, ["min", 4, ["+", 1.2, ["*", 0.25, ["get", "n"]]]], 9, ["min", 9, ["+", 3, ["*", 0.4, ["get", "n"]]]]],
        "circle-opacity": 0.75 * (S.opacity[id] ?? 1),
        "circle-stroke-color": POINT_LAYERS[id].borde || "#fff",
        "circle-stroke-width": POINT_LAYERS[id].borde ? 2.2 : ["interpolate", ["linear"], ["zoom"], 5, 0, 8, 0.6],
      },
    });
  } else {
    S.map.getSource(`src-${id}`).setData(fc);
    setLayerVisibility(id, true);
  }
}

function buildPointsFC(id) {
  const ids = S.filteredIds;
  const feats = [];
  for (const [sp, lat, lon, src, n] of S.ptsRaw[id] || []) {
    if (!ids.has(sp)) continue;
    feats.push({ type: "Feature", properties: { sp, src, n }, geometry: { type: "Point", coordinates: [lon, lat] } });
  }
  S.ptsCount[id] = feats.length;
  return { type: "FeatureCollection", features: feats };
}

function refreshPointLayers() {
  for (const id of Object.keys(POINT_LAYERS)) {
    if (S.active.has(id) && S.map.getSource(`src-${id}`)) S.map.getSource(`src-${id}`).setData(buildPointsFC(id));
  }
}

// ---------------------------------------------------------------------------
// Coropleta por estado (dirigida por las evidencias activas)
// Categorías de riesgo de las formaciones vegetales presentes en los datos (Libro Rojo de los Ecosistemas),
// en el orden de CONS_ORDER: la leyenda no repite una lista fija
function ecoCats() {
  const hay = new Set((S.ecoFlora?.ecosistemas || []).map((e) => e.cat).filter(Boolean));
  return CONS_ORDER.filter((c) => hay.has(c));
}

function chorKeysEffective() {
  return S.chorKeys || new Set(CHOR_DEFAULT_KEYS);
}

function stateValues() {
  const keys = chorKeysEffective();
  const vals = {};
  for (const st of Object.keys(STATES)) {
    const m = S.evidence.byState.get(st) || new Map();
    let v = 0;
    for (const [sp, r] of m) {
      if (!S.filteredIds.has(sp)) continue;
      let ok = false;
      for (const k of r.keys) {
        if (!keys.has(k)) continue;
        // Una obra que cubre varios estados sin decir en cuál está cada especie no basta por sí sola (misma regla que el panel)
        if (k === "reg" && !r.obrasBy.reg.some((o) => obraDocumentaEstado(o, S.obras.get(o), S.evidence, st, sp))) continue;
        ok = true; break;
      }
      if (!ok) continue;
      const s = DB.byId.get(sp);
      if (S.metric === "endemic" && s.bio !== 0) continue;
      if (S.metric === "lr" && !s.lrThreat) continue;
      if (S.metric === "iu" && !s.iuThreat) continue;
      v++;
    }
    vals[st] = v;
  }
  return vals;
}

function breaks(values) {
  const v = values.filter((x) => x > 0).sort((a, b) => a - b);
  if (!v.length) return [0];
  const k = Math.min(RAMP.length, new Set(v).size);
  const out = [];
  for (let i = 1; i < k; i++) out.push(v[Math.floor((i / k) * v.length)]);
  return [...new Set(out)];
}

function colorFor(v, br) {
  if (!v) return "#f3f3ee";
  let i = 0;
  while (i < br.length && v >= br[i]) i++;
  const step = RAMP.length / (br.length + 1);
  return RAMP[Math.min(RAMP.length - 1, Math.round(i * step + step / 2 - 0.5))];
}

function updateChoropleth() {
  if (!S.map || !S.map.getSource("src-estados") || !S.evidence) return;
  const vals = stateValues();
  const br = breaks(Object.values(vals));
  S.chor = { vals, br };
  for (const [st, v] of Object.entries(vals)) {
    S.map.setFeatureState({ source: "src-estados", id: st }, { v, color: colorFor(v, br) });
  }
}

// ---------------------------------------------------------------------------
// Interacción
function selectableLayersTop() {
  return AREA_PRIORITY.filter((id) => S.active.has(id)).flatMap((id) => {
    const l = id === "zonas" ? ["zonas-fill", "zonas-pt"] : [`${id}-fill`];
    return l.filter((x) => S.map.getLayer(x)).map((x) => ({ layer: x, id }));
  });
}

function featureAt(point) {
  for (const { layer, id } of selectableLayersTop()) {
    const f = S.map.queryRenderedFeatures(point, { layers: [layer] })[0];
    if (f) return { f, id };
  }
  return null;
}

function areaFromFeature(id, f) {
  const L = layerDef(id);
  const p = f.properties || {};
  if (id === "estados" || id === "calor") return { type: "estado", id: p.id, name: STATES[p.id] || p.name, props: p, layer: id };
  return { type: L.areaType, id: String(p._i), name: p[L.nameProp] || p.titulo || p.id_obra || `Polígono ${p._i}`, props: p, layer: id };
}

function onMapClick(e) {
  if (AN && AN.onDrawClick(e)) return;
  if (AN && AN.onZoneClick(e)) return;   // zona en preparación: no cambiar el panel
  if (REL && REL.onClick(e)) return;
  const hit = featureAt(e.point);
  if (!hit) return;
  selectArea(areaFromFeature(hit.id, hit.f));
}

function onMapHover(e) {
  if (REL) REL.onHover(e);
  if (S.drawing) { S.popup.remove(); return; }
  const hit = featureAt(e.point);
  S.map.getCanvas().style.cursor = hit ? "pointer" : "";
  if (!hit) { S.popup.remove(); return; }
  const a = areaFromFeature(hit.id, hit.f);
  let extra = "";
  if (hit.id === "estados" && S.chor) extra = `<b>${fmt(S.chor.vals[a.id])}</b> especies`;
  if (hit.id === "calor" && CALOR) extra = CALOR.resumen(e.lngLat);
  if (hit.id === "municipios") extra = esc([STATES[a.props.estado] || a.props.estado, a.props.nota].filter(Boolean).join(". "));
  if (hit.id === "esfuerzo") extra = ESF.resumenCuadro(Number(a.id));
  if (hit.id === "anp") extra = esc(a.props.categoria || "");
  if (hit.id === "paisajes") extra = `Región: ${esc(REGIONES_PAISAJE.find((r) => r[0] === a.props.region)?.[1] || a.props.region || "")}`;
  if (hit.id === "ecosistemas") { const e2 = ecoInfo(a.name); extra = e2 ? `Riesgo: ${esc(consLabel(e2.cat))}` : "Sin categoría de riesgo"; }
  S.popup.setLngLat(e.lngLat).setHTML(`<strong>${esc(a.name)}</strong>${extra ? `<br>${extra}` : ""}`).addTo(S.map);
}

function highlight(area) {
  for (const id of LAYERS.filter((l) => l.selectable).map((l) => l.id)) {
    if (!S.map.getLayer(`${id}-hl`)) continue;
    let flt = ["==", ["id"], -999999];
    if (area.layer === id || (id === "estados" && area.type === "estado")) flt = ["==", ["id"], id === "estados" ? area.id : Number(area.id)];
    if (area.layer === id && id === "zonas" && area.toda) flt = ["==", ["get", "id_obra"], area.props.id_obra];   // la obra entera: todos sus lugares
    S.map.setFilter(`${id}-hl`, flt);
  }
  // Estudios situados con un punto: el elegido, en negro; los de otras obras, atenuados
  if (S.map.getLayer("zonas-pt")) {
    const z = area.layer === "zonas" && !area.sinArea ? area : null;
    S.map.setPaintProperty("zonas-pt", "circle-color", !z ? "#c8553d" : ["case", z.toda ? ["==", ["get", "id_obra"], z.props.id_obra] : ["==", ["id"], Number(z.id)], "#111", "#c8553d"]);
    for (const p of ["circle-opacity", "circle-stroke-opacity"]) S.map.setPaintProperty("zonas-pt", p, z ? ["case", ["==", ["get", "id_obra"], z.props.id_obra], 1, 0.3] : 1);
  }
  LISTA?.marcar();   // y en la lista de estudios del menú «Literatura»
}

function bboxOf(geom) {
  let x0 = 180, y0 = 90, x1 = -180, y1 = -90;
  const walk = (c) => {
    if (typeof c[0] === "number") { x0 = Math.min(x0, c[0]); x1 = Math.max(x1, c[0]); y0 = Math.min(y0, c[1]); y1 = Math.max(y1, c[1]); }
    else c.forEach(walk);
  };
  walk(geom.coordinates);
  return [[x0, y0], [x1, y1]];
}

const bboxDe = (features) => bboxOf({ coordinates: features.map((f) => f.geometry.coordinates) });

async function resolveAreaMeta(area) {
  // Completa nombre/props si el área viene de la URL
  if (area.type === "pais" || area.type === "custom") return area;
  if (area.type === "estado") {
    const f = S.geo.estados.features.find((x) => x.properties.id === area.id);
    return { ...area, name: STATES[area.id] || area.id, props: f?.properties || {}, layer: S.active.has("calor") ? "calor" : "estados", geom: f?.geometry };
  }
  const L = LAYERS.find((l) => l.areaType === area.type);
  if (!L) return { type: "pais", id: "VE", name: "Venezuela" };
  // Estudio publicado: «zonas:N:obra» es la obra entera, no solo el lugar N (mapa_obra.js)
  if (area.type === "zonas" && /:obra$/.test(area.id)) area = { ...area, id: area.id.replace(/:obra$/, ""), toda: true };
  // Estudio sin área en el mapa: «zonas:<id_obra>». Se marcan los estados que abarca (decisión del autor, 2026-12-30)
  const sinArea = area.type === "zonas" && S.obras.get(area.id);
  if (sinArea && !sinArea.tiene_poligono) {
    const sts = sinArea.estados_estudio || sinArea.estados || [];
    return { ...area, layer: L.id, name: sinArea.cita_corta, props: { id_obra: sinArea.id_obra }, geom: null, toda: true,
      sinArea: S.geo.estados.features.filter((f) => sts.includes(f.properties.id)) };
  }
  const gj = await loadLayerGeo(L);
  const f = gj.features[Number(area.id)];
  if (!f) return { type: "pais", id: "VE", name: "Venezuela" };
  return { ...area, layer: L.id, name: f.properties[L.nameProp] || f.properties.id_obra || area.name, props: f.properties, geom: f.geometry };
}

async function selectArea(area, { fly = true, fromUrl = false, keepSel = false } = {}) {
  const tok = S.token;
  area = await resolveAreaMeta(area);
  if (area.layer && !S.active.has(area.layer)) await enableLayer(area.layer);
  // Una formación vegetal, una unidad de paisaje, un área protegida o una cuenca abren siempre el
  // informe completo, como «Analizar en detalle»: GPS, Catálogo por estado y altitud, herbario,
  // bibliografía regional y Libro Rojo, con los mismos criterios en toda consulta (petición del
  // autor, 2026-12-03). El panel rápido solo con GPS ya no se usa para estos polígonos.
  // Un estado, también (decisión del autor, 2026-12-20): antes daba otra cifra al seleccionarlo que al analizarlo.
  if (["estado", "ecosistemas", "paisajes", "anp", "cuencas", "municipios"].includes(area.type)) { await AN.runFromLayerArea(area, { fromUrl }); return; }
  // Cuadro de la capa «Esfuerzo de muestreo»: su propia ficha (cuánto se ha estudiado), no una lista de especies
  if (area.type === "esfuerzo") {
    S.area = area; S.evMap = null; S.perfil = null;
    highlight(area);
    AN.showSelection(area);
    if (fly && area.geom) S.map.fitBounds(bboxOf(area.geom), { padding: 90, maxZoom: 7.5, duration: 700 });
    $("#map-hint").hidden = true;
    writeQuery();
    renderPanel();
    return;
  }
  S.area = area;
  await vistaFormacion(area);
  if (!fromUrl && !keepSel) { S.evSel = null; S.page = 1; S.listQ = ""; S.altLo = ""; S.altHi = ""; S.ecoSel = new Set(); S.chartScope = "all"; }
  // Recalcular la misma área (keepSel: casillas de obras, especies sin altitud) deja el panel
  // visible mientras tanto, para que renderPanel conserve la posición y no salte arriba.
  if (!keepSel) $("#data-panel").innerHTML = `<div class="panel-loading"><div class="spinner"></div></div>`;
  S.evMap = await resolveArea(area);
  S.perfil = area.type === "custom" ? area.report?.perfil || null : null;   // paisaje y vegetación (perfil.js), tras los recortes
  if (tok !== S.token) return;
  // Fuentes activas: por defecto, config.js → DEFAULT_EV_KEYS (a escala nacional,
  // las fuentes nacionales srcN). Se quitan las que no tienen registros en esta área.
  const present = new Set([...S.evMap.values()].flatMap((r) => [...r.keys]));
  if (area.type === "zonas") { S.evSel = null; S.evMode = "any"; }   // solo la obra elegida: no hay fuentes que escoger
  if (S.evSel == null) S.evSel = defaultEvSel();
  S.evSel = new Set([...S.evSel].filter((k) => present.has(k)));
  highlight(area);
  AN.showSelection(area);
  if (fly && area.type === "custom") { const b = area.report.bbox; S.map.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: 50, maxZoom: 12, duration: 700 }); }
  else if (fly && area.sinArea?.length) S.map.fitBounds(bboxDe(area.sinArea), { padding: 40, maxZoom: 9, duration: 700 });
  else if (fly && area.toda) fitObras([area.props.id_obra]);
  else if (fly && area.geom) S.map.fitBounds(bboxOf(area.geom), { padding: { top: 40, bottom: 40, left: 40, right: 40 }, maxZoom: 9, duration: 700 });
  if (area.type === "pais" && fly) S.map.fitBounds([[-73.5, 0.5], [-58, 12.4]], { padding: 20, duration: 600 });
  $("#map-hint").hidden = area.type !== "pais";
  writeQuery();
  renderPanel();
}

// Al analizar una formación vegetal se ve solo esa formación: las demás quedan ocultas (mismo
// filtro que el selector de formaciones) y se apagan las capas de áreas que la tapan. Al salir de
// la formación se restaura lo que había antes (S.vistaPrev). Petición del autor, 2026-12-03.
const CAPAS_QUE_TAPAN = ["estados", "calor", "esfuerzo", "municipios", "anp", "cuencas", "zonas"];
// Unidad de paisaje analizada sola (clic en la capa o selector): su id en celdas.json
const upDeZona = (a) => (a.type === "custom" && a.zona?.items.length === 1 && a.zona.items[0].tipo === "up" && !a.zona.alt && !a.zona.formaciones ? a.zona.items[0].id : null);
async function vistaFormacion(area) {
  const fz = formacionDeZona(area), uz = upDeZona(area);
  if (fz || uz) {
    // Lo visible antes de entrar (se restaura al salir); la capa que no es la de la zona se apaga
    const apagar = [...CAPAS_QUE_TAPAN, fz ? "paisajes" : "ecosistemas"];
    if (!S.vistaPrev) S.vistaPrev = { ecoOff: new Set(S.ecoOff), capas: [...CAPAS_QUE_TAPAN, "ecosistemas", "paisajes"].filter((id) => S.active.has(id)) };
    if (fz) {
      if (!S.active.has("ecosistemas")) await enableLayer("ecosistemas", false);
      const canon = ecoInfo(fz)?.name || fz;
      const alias = S.ecoFlora?.meta.alias || {};
      S.ecoOff = new Set(S.ecoNames.filter((n) => n !== fz && (alias[n] || n) !== canon));
      applyEcoStyle();
      // Más opaca, para que destaque sobre el satélite aunque se vea el país entero
      if (S.map.getLayer("ecosistemas-fill")) S.map.setPaintProperty("ecosistemas-fill", "fill-opacity", 0.8 * (S.opacity.ecosistemas ?? 1));
    } else {
      if (!S.active.has("paisajes")) await enableLayer("paisajes", false);
      for (const l of ["paisajes-fill", "paisajes-line"]) if (S.map.getLayer(l)) S.map.setFilter(l, ["==", ["get", "unidad"], uz]);
      if (S.map.getLayer("paisajes-fill")) S.map.setPaintProperty("paisajes-fill", "fill-opacity", 0.8 * (S.opacity.paisajes ?? 1));
    }
    for (const id of apagar) if (S.active.has(id)) { S.active.delete(id); setLayerVisibility(id, false); }
  } else if (S.vistaPrev) {
    S.ecoOff = S.vistaPrev.ecoOff;
    applyEcoStyle();
    setOpacity("ecosistemas", S.opacity.ecosistemas ?? 1);   // vuelve a la opacidad normal
    if (S.map.getLayer("paisajes-fill")) { for (const l of ["paisajes-fill", "paisajes-line"]) S.map.setFilter(l, null); setOpacity("paisajes", S.opacity.paisajes ?? 1); }
    for (const id of [...CAPAS_QUE_TAPAN, "ecosistemas", "paisajes"]) if (S.active.has(id) && !S.vistaPrev.capas.includes(id)) { S.active.delete(id); setLayerVisibility(id, false); }
    for (const id of S.vistaPrev.capas) await enableLayer(id, false);
    S.vistaPrev = null;
  } else return;
  renderLegend();
  renderMenu();
}

// ---------------------------------------------------------------------------
// Panel de datos (widgets)
function areaSpecies() {
  // Especies del área tras filtros taxonómicos (base de todos los contadores de evidencia)
  const out = [];
  for (const [id, r] of S.evMap) if (r.keys.size && S.filteredIds.has(id)) out.push(id);
  return out;
}

// Fuentes marcadas por defecto presentes en el área (config.js → DEFAULT_EV_KEYS; en Venezuela, las fuentes nacionales srcN)
function presentKeys() { return new Set([...S.evMap.values()].flatMap((r) => [...r.keys])); }
function defaultEvSel() {
  const present = presentKeys();
  if (S.area.type === "zonas") return present;
  // País: las fuentes nacionales de flora.json y, como en un estado, la bibliografía marcada por defecto
  return new Set([...present].filter((k) => (S.area.type === "pais" && /^src\d+$/.test(k)) || DEFAULT_EV_KEYS.includes(k)));
}

// ¿La selección de fuentes es la de por defecto?
function esSeleccionDefecto() {
  const def = defaultEvSel();
  return S.evMode !== "only" && def.size === S.evSel.size && [...def].every((k) => S.evSel.has(k));
}
// «Todas las fuentes a la vez» solo tiene sentido al COMPARAR unas pocas fuentes elegidas por el
// lector (decisión del autor, 2026-12-02): selección distinta de la de por defecto y de 2 a 4
// fuentes. En cualquier otro caso la lista es la unión («alguna»).
const COMPARAR_MAX = 4;
function puedeComparar() { return !esSeleccionDefecto() && S.evSel.size >= 2 && S.evSel.size <= COMPARAR_MAX; }
function modoEfectivo() {
  if (S.evMode === "only") return "only";
  return S.evMode === "all" && puedeComparar() ? "all" : "any";
}

function selectedSpecies(base) {
  if (!S.evSel.size) return [];   // ninguna fuente marcada: lista vacía (el lector las desmarcó todas)
  return base.filter((id) => matchEvidence(S.evMap.get(id), S.evSel, modoEfectivo()));
}

// Formación del Libro Rojo para un nombre de la capa (con los alias de procesar_ecosistemas.py)
function ecoInfo(name) {
  const canon = S.ecoFlora?.meta.alias?.[name] || name;
  return S.ecoFlora?.ecosistemas.find((x) => x.name === canon) || null;
}

// Ficha de una formación vegetal: descripción, riesgo y altitud, cada uno con cita y página del
// Libro Rojo de los Ecosistemas Terrestres (2010): data-curacion/formaciones_libro_rojo.csv
// (riesgo y descripción) y altitud_formaciones.csv (altitud).
function formacionLines(name, { altitud = true } = {}) {
  const lines = [];
  const pag = (p) => `${/[–,-]/.test(p) ? "pp." : "p."} ${p}`;
  const paren = (cita, p) => `(${citaEnTexto(cita)}, ${pag(p)})`;   // «(Huber & Oliveira-Miranda 2010, p. 49)»
  const e = ecoInfo(name);
  if (!e) return ["Esta zona del mapa no es una formación vegetal natural, así que no tiene categoría de riesgo."];
  if (e.name !== name) lines.push(`<span class="muted">En el libro forma parte de «${esc(e.name)}».</span>`);
  if (e.desc) lines.push(`${esc(e.desc)} <span class="muted">${esc(paren(REFS.ecosistemas.corta, e.descPagina))}</span>`);
  lines.push(`<b>Riesgo de desaparecer en Venezuela:</b> <span class="pill" style="background:${CONS[e.cat]?.color};color:${consInk(e.cat)}">${esc(consLabel(e.cat))}</span> <span class="muted">${esc(paren(REFS.ecoFichas.corta, e.catPagina))}</span>
    <details class="small"><summary>Qué dice el libro</summary>${esc(e.catCita)}${e.criterio ? ` Criterio: ${esc(e.criterio)}.` : ""}</details>`);
  if (altitud) {
    const lit = S.formAlt?.[name] || S.formAlt?.[e.name];
    lines.push(lit
      ? `<b>Altitud:</b> ${lit.alt_max == null ? `por encima de ${fmt(lit.alt_min)} m` : `de ${fmt(lit.alt_min)} a ${fmt(lit.alt_max)} m`} <span class="muted">${esc(paren(lit.cita, lit.pagina))}</span>`
      : `<b>Altitud:</b> el libro no la indica. Se usa la del mapa, sin sus extremos más escasos.`);
  }
  return lines;
}

// Zona analizada que es exactamente una formación vegetal (clic en la capa o «Analizar en detalle»)
const formacionDeZona = (a) => (a.type === "custom" && a.zona?.items.length === 1 && a.zona.items[0].tipo === "formacion" && !a.zona.alt && !a.zona.formaciones ? a.zona.items[0].nombre : null);

// Obra de la ficha abierta (área de la capa «zonas»), o null
const obraDeArea = () => (S.area.type === "zonas" ? S.obras.get(S.area.props.id_obra) : null);

function areaHeader() {
  const a = S.area, o = obraDeArea();
  if (o) return obraHeader(a, o);
  const fz = formacionDeZona(a);
  const kick = a.type === "custom" ? AN.tipoZona(a) : { pais: "País" }[a.type];
  const lines = [];
  if (a.type === "custom") {
    // Formación vegetal: su ficha arriba (la altitud la explica el informe, con su cita)
    if (fz) lines.push(...formacionLines(fz, { altitud: false }));
    if (a.zona?.items.some((x) => x.tipo === "poligono")) lines.push(`<span class="small muted">El polígono dibujado o subido no se guarda en el enlace: descárgalo si quieres conservarlo.</span>`);
    // Menos del 5 %: diferencias de trazado entre capas en la frontera
    if (a.esequiba >= 0.05 && !soloEsequiba()) lines.push(`<span class="note-inline">El ${pct(a.esequiba, 1)} ${esc(ESEQUIBO.notaZona)}</span>`);
  } else if (a.type === "pais") {
    lines.push("Pulsa un estado, o usa «Analizar», para ver las plantas de una zona.", `<span class="small">${esc(ESEQUIBO.nota)}</span>`);
  }
  return `<div class="panel-head">
    ${a.type !== "pais" ? `<button type="button" class="back-link" id="area-reset">‹ Venezuela</button>` : ""}
    <span class="kicker">${esc(kick || "")}</span>
    <h2>${esc(a.name)}</h2>
    ${lines.map((l) => `<div class="sub">${l}</div>`).join("")}
    <div class="head-actions">
      ${a.type === "custom" ? `<button type="button" class="btn-ghost" id="ana-edit">${ICONS.polygon} Cambiar la zona</button><button type="button" class="btn-ghost" id="ana-dl-geo" title="Descargar el polígono en formato GeoJSON">${ICONS.download} Polígono</button><button type="button" class="btn-ghost" id="ana-print">Imprimir</button>` : ""}
      ${a.type !== "custom" && a.type !== "pais" ? `<button type="button" class="btn-ghost" id="ana-detail">${ICONS.polygon} Analizar en detalle</button>` : ""}
    </div>
  </div>`;
}

function renderPanel() {
  const panel = $("#data-panel");
  if (S.area.type === "esfuerzo") { S.panelClave = ""; ESF.panel(panel, S.area); return; }
  // Misma área y misma pestaña: se conserva la posición del panel (no salta arriba al marcar
  // una fuente o cambiar el orden). Otra área u otra pestaña: se empieza arriba.
  const clave = `${S.area.type}|${S.area.id}${S.area.toda ? ":obra" : ""}|${S.area.name}|${S.tab}`;
  const prevBody = $("#panel-body");
  const mantener = prevBody && S.panelClave === clave;
  const top = mantener ? prevBody.scrollTop : 0, winTop = window.scrollY;
  S.panelClave = clave;
  const base = areaSpecies();
  const sel = selectedSpecies(base);
  const ev = countEvidence(S.evMap, base);
  const tabs = `<div class="tabs" role="tablist">
    <button role="tab" data-tab="resumen" class="${S.tab === "resumen" ? "on" : ""}">Resumen</button>
    <button role="tab" data-tab="especies" class="${S.tab === "especies" ? "on" : ""}">Especies <small>${fmt(sel.length)}</small></button>
  </div>`;
  panel.innerHTML = areaHeader() + tabs + `<div class="panel-body" id="panel-body"></div>`;
  const body = $("#panel-body");
  const o = obraDeArea();
  body.innerHTML = o
    ? (S.tab === "especies" ? speciesList(sel)
      : obraResumen({ area: S.area, o, ids: sel, evMap: S.evMap, ev: S.evidence, obras: S.obras, filteredIds: S.filteredIds, filtro: filterSentence(), zonas: S.geo.zonas })
        + summaryWidgets(sel.filter((id) => S.evMap.get(id).keys.has("reg"))))
    : S.tab === "especies"
    ? fuentesWidget(ev, base, sel.length, { plegado: true }) + speciesList(sel)
    : (S.area.type === "pais" ? "" : cifrasWidget(base, sel.length)) + fuentesWidget(ev, base, sel.length) + paisajeWidget()
      + (soloEsequiba() ? "" : summaryWidgets(scoped(sel))) + (S.area.type === "custom" ? AN.reportWidgets() : "");
  $$("details[data-fold]", body).forEach((d) => {
    if (S.folds.has(d.dataset.fold)) d.open = S.folds.get(d.dataset.fold);
    $("summary", d).addEventListener("click", () => S.folds.set(d.dataset.fold, !d.open));
  });
  bindPanel(panel, sel);
  AN.bindReport(panel);
  if (mantener) { $("#panel-body").scrollTop = top; window.scrollTo(0, winTop); }
}

function filterSentence() {
  const f = S.filters, M = DB.meta;
  const list = (k, fn) => [...(multi(f[k]) || [])].map(fn).join(" o ");
  const bits = [];
  if (f.family) bits.push(`de ${list("family", (v) => esc(v))}`);
  if (f.genus) bits.push(`del género ${list("genus", (v) => `<i>${esc(v)}</i>`)}`);
  if (f.clade) bits.push(`del grupo ${list("clade", (v) => esc(M.clados[v]))}`);
  if (f.habit) bits.push(`con forma de vida ${list("habit", (v) => `«${esc(M.habitos[v])}»`)}`);
  if (f.bio) bits.push(`con estatus ${list("bio", (v) => `«${esc(estatusLabel(v))}»`)}`);
  if (f.lr) bits.push(`en ${list("lr", esc)} del Libro Rojo`);
  if (f.iu) bits.push(`en ${list("iu", esc)} de la UICN`);
  if (f.threat) bits.push(`amenazadas (${list("threat", (v) => ({ lr: "Libro Rojo", iu: "UICN", any: "cualquiera" }[v]))})`);
  if (f.src) bits.push(`registradas en ${list("src", (v) => esc(M.fuentes[v]))}`);
  if (f.ubic) bits.push(list("ubic", (v) => (v === "no" ? "sin ubicación precisa" : "con ubicación estatal o GPS")));
  if (f.resp) bits.push(`con respaldo ${list("resp", (v) => `«${esc(RESPALDO_NIVELES[v]?.label || v)}»`)}`);
  if (f.q) bits.push(`que coinciden con «${esc(f.q)}»`);
  return bits.length ? ` ${bits.join(", ")}` : "";
}

// ---------------------------------------------------------------------------
// Panel de un área, en este orden (decisión del autor, 2026-12-20): cuántas plantas hay, de dónde salen los
// datos (cuatro grupos de fuentes que se abren), el paisaje, los gráficos y, plegado, el detalle del análisis.
const joinNames = (arr, conj) => (arr.length < 2 ? arr.join("") : `${arr.slice(0, -1).join(", ")} ${conj} ${arr[arr.length - 1]}`);
const plural = (n, uno, varios) => (n === 1 ? uno : varios);
const plantas = (n) => `${fmt(n)} ${plural(n, "planta", "plantas")}`;

/** Las cifras del área. Tres grupos que no se mezclan: georreferenciadas dentro del polígono, citadas sin
 *  coordenadas y, aparte, posibles. Solo las dos primeras suman «plantas registradas». */
const soloEsequiba = () => S.area.esequiba >= 0.05 && !S.area.report?.states.length;
function cifrasWidget(base, nLista) {
  if (soloEsequiba()) return widget("Guayana Esequiba", `<p>${esc(ESEQUIBO.notaZonaEntera)}</p>`);
  const c = { geo: [], cita: [], potencial: [], dudoso: [], cultivada: [] };
  for (const id of base) {
    const r = S.evMap.get(id), k = presenceClass(r);
    if (k !== "area") { if (c[k]) c[k].push(id); continue; }
    c[COUNTED_KEYS.some((x) => r.keys.has(x)) ? "geo" : "cita"].push(id);
  }
  const n = c.geo.length + c.cita.length;
  const sps = [...c.geo, ...c.cita].map((id) => DB.byId.get(id));
  const end = sps.filter((s) => s.bio === 0).length, ame = sps.filter((s) => s.lrThreat || s.iuThreat).length;
  const rep = S.area.type === "custom" ? S.area.report : null;
  const deEstado = rep?.states.length === 1 ? `para ${STATES[rep.states[0].s]}` : "para los estados de la zona";
  const estadosEnteros = rep?.states.length > 0 && rep.states.every((s) => rep.fullStates.includes(s.s));
  const fila = (clase, num, titulo, texto) => `<li><span class="sw ${clase}"></span><div><b>${fmt(num)}</b> ${titulo}<small>${esc(texto)}</small></div></li>`;
  const otras = [c.dudoso.length ? `${fmt(c.dudoso.length)} solo con un registro dudoso` : "", c.cultivada.length ? `${fmt(c.cultivada.length)} solo como ${plural(c.cultivada.length, "planta cultivada", "plantas cultivadas")}` : ""].filter(Boolean);
  return widget("Las plantas de esta zona", `
    ${rep ? AN.recorteHTML() : ""}
    <p class="cifra"><b>${fmt(n)}</b> ${plural(n, "planta registrada", "plantas registradas")}${filterSentence()}</p>
    ${n ? `<div class="stack cifra-barra" aria-hidden="true"><span class="c-geo" style="width:${(c.geo.length / n) * 100}%"></span><span class="c-cita" style="width:${(c.cita.length / n) * 100}%"></span></div>` : ""}
    <ul class="cifra-lista">
      ${fila("c-geo", c.geo.length, plural(c.geo.length, "georreferenciada dentro del polígono", "georreferenciadas dentro del polígono"), "Hay al menos un ejemplar de herbario con coordenadas aquí.")}
      ${c.cita.length ? fila("c-cita", c.cita.length, plural(c.cita.length, "citada sin coordenadas", "citadas sin coordenadas"), rep?.fullStates.length ? `El ${refName("catalogo")}, la etiqueta de un ejemplar o un estudio dice que se encuentran aquí.`
        : base.some((id) => S.evMap.get(id).keys.has("mune")) ? "Un estudio o la etiqueta de un ejemplar dice que se encuentran aquí." : "Un estudio dice que se encuentran aquí.") : ""}
    </ul>
    ${c.potencial.length ? `<ul class="cifra-lista aparte">${fila("c-pot", c.potencial.length, plural(c.potencial.length, "posible, aparte", "posibles, aparte"), estadosEnteros ? POSIBLES_ESTADO_ENTERO : `Se citan ${deEstado} y viven a esta altitud, pero ninguna fuente las sitúa en esta zona.`)}</ul>` : ""}
    ${n ? `<p class="small cifra-de">Entre las ${fmt(n)} registradas hay:</p>` : ""}
    <div class="cifra-dos"><div><b>${fmt(end)}</b><span>${plural(end, "endémica: solo vive en Venezuela", "endémicas: solo viven en Venezuela")}</span></div><div><b>${fmt(ame)}</b><span>${plural(ame, "amenazada", "amenazadas")}, según el Libro Rojo o la UICN</span></div></div>
    ${otras.length ? `<p class="small muted">Además hay ${otras.join(" y ")}. No se suman.</p>` : ""}
    <p class="filter-actions"><button type="button" class="btn-primary" data-tab-go="especies">Ver la lista de plantas (${fmt(nLista)})</button></p>`,
    { info: "«Planta» quiere decir especie de planta vascular: helechos, gimnospermas y plantas con flores. Cada especie se cuenta una sola vez. Las endémicas y las amenazadas se cuentan entre las plantas registradas. La lista incluye también las posibles, con su etiqueta." });
}

/** El paisaje en dos frases; el texto completo, con sus citas, al abrirlo. */
function paisajeWidget() {
  if (!S.perfil) return "";
  const fz = formacionDeZona(S.area), o = { nombre: fz || S.area.name, formacion: !!fz, ecoInfo };
  const breve = perfilBreve(S.perfil, o);
  return breve ? widget("Paisaje y vegetación", `${breve}<details class="mas" data-fold="paisaje"><summary>Leer más, con las fuentes</summary>${perfilHTML(S.perfil, o)}</details>`) : "";
}

/** Qué muestra la lista: solo se dice cuando el lector ha cambiado las fuentes. */
function filterPanel(base) {
  if (esSeleccionDefecto()) return "";
  const keys = orderedKeys(S.evSel);
  const volver = `<p class="filter-actions"><button type="button" class="link" id="ev-base">Volver a las fuentes del principio</button> <button type="button" class="link" id="ev-all">Marcar todas</button></p>`;
  if (!keys.length) return `<div class="filter-box"><p class="filter-now">No hay ninguna fuente marcada: la lista está vacía.</p>${volver}</div>`;
  const count = (m) => base.filter((id) => matchEvidence(S.evMap.get(id), S.evSel, m)).length;
  const names = keys.map((k) => `<b>${esc(NOMBRE_LLANO[k] || evidenceDef(k).short)}</b>`);
  const mode = modoEfectivo();
  const what = mode === "only" ? `que solo aparecen en ${joinNames(names, "y")}` : mode === "all" ? `que aparecen a la vez en ${joinNames(names, "y")}` : keys.length === 1 ? `de ${names[0]}` : `de las ${fmt(keys.length)} fuentes marcadas`;
  // Comparar: solo con 2–4 fuentes elegidas a mano (puedeComparar)
  const choice = puedeComparar() && mode !== "only" ? `
    <div class="filter-opts" role="radiogroup">
      ${[["any", "Plantas de <b>cualquiera</b> de ellas"], ["all", "Solo las que están en <b>todas a la vez</b>"]].map(([m, l]) =>
        `<button type="button" role="radio" data-mode="${m}" aria-checked="${mode === m}" class="${mode === m ? "on" : ""}"><span class="dot"></span><span>${l}</span><b>${fmt(count(m))}</b></button>`).join("")}
    </div>` : "";
  return `<div class="filter-box"><p class="filter-now">Ahora ves <strong>${plantas(count(mode))}</strong> ${what}.</p>${choice}${volver}</div>`;
}

/** Cuántas obras sustentan una clave en el área (record.obrasBy) */
function nObras(k, base) {
  const ids = new Set();
  for (const id of base) for (const o of S.evMap.get(id)?.obrasBy?.[k] || []) ids.add(o);
  return ids.size;
}

/** Qué estudios hay detrás de una fuente bibliográfica, con sus plantas en el área; cada uno abre su ficha
 *  (mapa_obra.js). En las plantas posibles, los
 *  estudios van separados según por qué no cuentan como hechos en la zona (config.js → VINCULOS_OBRA). */
function obrasDeFuente(k, base) {
  const n = new Map();
  for (const id of base) for (const o of S.evMap.get(id)?.obrasBy?.[k] || []) n.set(o, (n.get(o) || 0) + 1);
  const rows = [...n].map(([id, v]) => ({ id, v, o: S.obras.get(id) })).sort((a, b) => b.v - a.v || (a.o?.cita_corta || a.id).localeCompare(b.o?.cita_corta || b.id, "es"));
  const li = ({ id, v, o }) => `<li><div>${o
    ? `<button type="button" class="link" data-obra="${esc(id)}" title="Ver la ficha del estudio">${esc(o.cita_corta)}</button>`
    : `<b>${esc(o?.cita_corta || id)}</b>`} <small>${esc(o?.titulo || "")}</small></div><span>${plantas(v)}</span></li>`;
  const vinculo = new Map((EVIDENCE_BY_KEY[k]?.inferred && S.area.report?.works || []).map((w) => [w.id, w.vinculo]));
  const ul = (rs) => `<ul class="obras-lista">${rs.map(li).join("")}</ul>`;
  const listas = vinculo.size
    ? VINCULOS_OBRA.map(([v, titulo]) => { const rs = rows.filter((r) => vinculo.get(r.id) === v); return rs.length ? `<h5 class="obras-grupo">${esc(titulo)}</h5>${ul(rs)}` : ""; }).join("")
    : ul(rows);
  return `<details class="mas obras-de" data-fold="obras-${esc(k)}"><summary>${rows.length === 1 ? "Ver el estudio" : `Ver los ${fmt(rows.length)} estudios`}</summary>
    ${listas}</details>`;
}

/** Abre la ficha de un estudio (su área de estudio; si nombra varios lugares, la obra entera). */
async function abrirObra(id) {
  const gj = await loadLayerGeo(layerDef("zonas"));
  const i = gj.features.findIndex((f) => f.properties.id_obra === id);
  if (i < 0) { if (S.obras.has(id)) await selectArea({ type: "zonas", id, layer: "zonas" }); return; }   // sin área: resolveAreaMeta
  await selectArea({ type: "zonas", id: `${i}${S.obras.get(id)?.lugares ? ":obra" : ""}`, layer: "zonas" });
}

/** Encuadra todos los lugares de unas obras (lista de estudios, obra entera). */
function fitObras(ids) {
  const set = new Set(ids);
  const fs = (S.geo.zonas?.features || []).filter((f) => set.has(f.properties.id_obra));
  if (fs.length) S.map.fitBounds(bboxDe(fs), { padding: 60, maxZoom: 10, duration: 700 });
}

/** «N solo están en esta fuente»: al pulsarlo, la lista muestra solo esas plantas. */
function soloLink(k, n, texto = plural(n, "solo está en esta fuente", "solo están en esta fuente")) {
  const on = S.evMode === "only" && S.evSel.size === 1 && S.evSel.has(k);
  return n ? `<button type="button" class="link only-link${on ? " on" : ""}" data-only="${esc(k)}" title="Ver solo esas plantas">${fmt(n)} ${texto}</button>` : "";
}

/** De dónde salen los datos: grupos de fuentes (config.js → EVIDENCE_GROUPS). A escala nacional, las fuentes nacionales. */
// País: primero las fuentes nacionales de flora.json, en su orden; después la bibliografía, de más a menos especies
const ordenPais = (ev) => [...ev.present.filter((k) => /^src\d+$/.test(k)), ...ev.present.filter((k) => !/^src\d+$/.test(k)).sort((a, b) => ev.count[b] - ev.count[a])];
function fuentesWidget(ev, base, selN, { plegado = false } = {}) {
  const titulo = "¿De dónde salen estos datos?";
  if (soloEsequiba()) return "";
  if (!ev.present.length) return widget(titulo, `<p class="muted">No hay plantas${filterSentence()} en esta zona.</p>`);
  const filas = (keys) => barList(keys.map((k) => {
    const d = evidenceDef(k), obras = d.works ? nObras(k, base) : 0;
    return { key: k, value: ev.count[k], color: d.color, sub: soloLink(k, ev.only[k] || 0), extra: obras ? obrasDeFuente(k, base) : "",
      labelHtml: `<span title="${esc(d.desc)}">${esc(NOMBRE_LLANO[k] || d.label)}</span>${obras ? ` <small class="muted">· ${fmt(obras)} ${plural(obras, "obra", "obras")}</small>` : ""}${d.nota ? ` <small class="muted">· ${esc(d.nota)}</small>` : ""}` };
  }), { clickable: true, active: S.evSel, max: base.length, check: true });
  const grupo = (g) => {
    const keys = ev.present.filter((k) => g.nombres[k]);
    if (!keys.length) return "";
    const on = keys.filter((k) => S.evSel.has(k)).length, estado = on === keys.length ? "true" : on ? "mixed" : "false";
    let n = 0, solo = 0;   // unión de las especies del grupo, y las que no tienen fuente en otro grupo
    for (const id of base) {
      const r = S.evMap.get(id);
      if (!keys.some((k) => r.keys.has(k))) continue;
      n++;
      if ([...r.keys].every((k) => g.nombres[k])) solo++;
    }
    const txtSolo = plural(solo, "solo aparece aquí", "solo aparecen aquí");
    const unica = keys.length === 1;
    return `<section class="ev-g" data-estado="${estado}">
      <button type="button" class="ev-g-head" role="checkbox" aria-checked="${estado}" data-grupo="${g.id}"><span class="chk-box" aria-hidden="true">${estado === "true" ? "✓" : estado === "mixed" ? "–" : ""}</span><span class="ev-g-nom">${esc(g.nombre)}</span><b>${fmt(n)}</b></button>
      <div class="bar-track"><div class="bar-fill" style="width:${(n / base.length) * 100}%;background:${g.color}"></div></div>
      <p class="ev-g-desc">${esc(g.desc)}${solo && g.id !== "aparte" ? ` ${unica ? soloLink(keys[0], solo, txtSolo) : `${fmt(solo)} ${txtSolo}`}.` : ""}</p>
      ${unica && g.id === "catalogo" ? "" : `<details class="mas" data-fold="g-${g.id}"><summary>${unica ? "Ver la fuente" : `Ver las ${fmt(keys.length)} fuentes`}</summary>${filas(keys)}</details>`}
    </section>`;
  };
  const body = `<p class="small">Marca o desmarca para cambiar la lista y los gráficos. Una planta puede estar en varias fuentes; por eso estos números no se suman.${!ev.present.includes("cat") && ev.present.includes("pot") ? ` El ${refName("catalogo")} solo dice el estado: aquí sus plantas van entre las posibles.` : ""}</p>
    ${filterPanel(base)}<div class="ev-src">${S.area.type === "pais" ? filas(ordenPais(ev)) : EVIDENCE_GROUPS.map(grupo).join("")}</div>`;
  return plegado ? fold("fuentes", "Elegir las fuentes", body, { sub: esSeleccionDefecto() ? "" : plantas(selN) }) : widget(titulo, body);
}

// Alcance de los gráficos (solo áreas analizadas): todas / georreferenciadas / registradas / posibles
const SCOPES = [["all", "todas las plantas de la lista"], ["gps", "las georreferenciadas"], ["verif", "las registradas"], ["pot", "las posibles"]];
function scoped(sel) {
  if (S.area.type !== "custom" || S.chartScope === "all") return sel;
  return sel.filter((id) => {
    const r = S.evMap.get(id);
    if (S.chartScope === "gps") return COUNTED_KEYS.some((k) => r.keys.has(k));
    // Potenciales: del Catálogo o de la bibliografía regional (todas las claves «inferred»)
    if (S.chartScope === "pot") return [...r.keys].some((k) => evidenceDef(k).inferred);
    // Evidencia directa: presencia en el área (sin registros dudosos «?», «Sin desglose» ni cultivadas)
    return [...r.keys].some(cuentaComoPresencia);
  });
}

function stackedBars(rows, parts) {
  const mx = Math.max(1, ...rows.map((r) => r.total));
  return `<ul class="bars stacked clickable fam-bars">${rows.map((r) => `<li data-key="${esc(r.key)}" role="button" tabindex="0">
    <div class="bar-label">${esc(r.label)}</div>
    <div class="bar-track">${parts.map((p) => `<div class="bar-fill" style="width:${(r[p.k] / mx) * 100}%;background:${p.c}" title="${esc(p.l)}: ${fmt(r[p.k])}"></div>`).join("")}</div>
    <div class="bar-val">${fmt(r.total)}<small>${fmt(r.end)} end.</small></div></li>`).join("")}</ul>
    <div class="mini-legend">${parts.map((p) => `<span><span class="sw" style="background:${p.c}"></span>${esc(p.l)}</span>`).join("")}</div>`;
}

function summaryWidgets(sel) {
  const sp = sel.map((id) => DB.byId.get(id));
  const n = sp.length;
  const M = DB.meta;
  const bio = M.bio_statuses.map((label, i) => ({ label, value: sp.filter((s) => s.bio === i).length, color: BIO_COLORS[i] }));
  const consRows = (field) => CONS_ORDER.map((c) => ({ label: consLabel(c), value: sp.filter((s) => s[field] === c).length, color: CONS[c].color })).filter((r) => r.value);
  const fam = new Map();
  for (const s of sp) fam.set(s.family, (fam.get(s.family) || 0) + 1);
  const famEnd = new Map();
  for (const s of sp) if (s.bio === 0) famEnd.set(s.family, (famEnd.get(s.family) || 0) + 1);
  const famRows = [...fam].sort((a, b) => b[1] - a[1]).slice(0, 10).map(([f, v]) => ({ key: f, label: f, total: v, end: famEnd.get(f) || 0, other: v - (famEnd.get(f) || 0) }));
  const hab = M.habitos.map((label, i) => ({ label, value: sp.filter((s) => s.habitIdx === i).length, color: "#7fb135" })).filter((r) => r.value).sort((a, b) => b.value - a.value);
  const lrT = sp.filter((s) => s.lrThreat).length;
  const iuT = sp.filter((s) => s.iuThreat).length;

  let html = S.area.type === "custom" ? `<div class="scope-row"><label>Gráficos con <select class="scope-sel" id="scope-sel">${SCOPES.map(([v, l]) => `<option value="${v}" ${S.chartScope === v ? "selected" : ""}>${l}</option>`).join("")}</select></label> <span class="muted">${plantas(n)}</span></div>` : "";
  if (S.area.type === "pais") html += `<div class="kpi-row">
      <div><b>${fmt(n)}</b><span>especies</span></div>
      <div><b>${fmt(fam.size)}</b><span>familias</span></div>
      <div><b>${fmt(bio[0].value)}</b><span>endémicas</span></div>
      <div><b>${fmt(lrT)}</b><span>amenazadas (Libro Rojo)</span></div>
    </div>`;
  if (S.area.type === "pais" && !S.filters.resp && DB.cuestionadas.length) html += `<p class="small muted nota-conteo">${notaSinContar(DB.cuestionadas.length, `#/especies?resp=${respSinContar()}`)}</p>`;
  html += widget("¿Nativas o introducidas?", n ? `<p class="sentence">${pct(bio[0].value, n)} de las plantas son endémicas de Venezuela y ${pct(bio[2].value + bio[3].value, n)} son introducidas o cultivadas.</p>${stackBar(bio)}` : `<p class="muted">Sin especies.</p>`);
  html += widget("Plantas amenazadas", n ? `
      <h4>${refName("libroRojo")}</h4>${stackBar(consRows("lr"))}
      <h4>Lista Roja de la UICN (datos descargados el ${esc(iucnDownloadDate(M))})</h4>${stackBar(consRows("iu"))}
      <p class="muted small">${fmt(lrT)} amenazadas según el Libro Rojo · ${fmt(iuT)} según la UICN. Son dos evaluaciones distintas y no se suman.</p>` : "", { info: "Amenazada = EX, ER, CR, EN o VU (Libro Rojo) y EX, EW, CR, EN o VU (UICN)." });
  html += widget("Familias con más especies", famRows.length ? stackedBars(famRows, [{ k: "end", l: "Endémicas", c: "#c8553d" }, { k: "other", l: "Nativas, introducidas o cultivadas", c: "#6c9a1f" }]) : "", { info: "Pulsa una familia para añadirla (o quitarla) del filtro taxonómico." });
  html += widget("Formas de vida", hab.length ? barList(hab, { total: n }) : "");
  if (S.area.type === "pais" && DB.locatedIds) {
    const noLoc = sp.filter((s) => !DB.locatedIds.has(s.id));
    const bySrc = DB.meta.fuentes.map((f, i) => ({ key: String(i), label: f, value: noLoc.filter((s) => s.src.includes(i)).length, color: evidenceDef(`src${i}`).color })).filter((r) => r.value);
    html += widget("Especies sin ubicación precisa", noLoc.length ? `
      <p class="sentence"><strong>${fmt(noLoc.length)}</strong> especies${filterSentence()} están registradas para Venezuela pero no tienen estado ni coordenadas en ninguna fuente cargada (${pct(noLoc.length, n)}). ${fmt(noLoc.filter((s) => s.bio === 0).length)} son endémicas.</p>
      <h4>Fuentes nacionales que las registran</h4>${barList(bySrc, { total: noLoc.length })}
      <p><a class="btn-ghost" href="#/especies?ubic=no">Ver el listado</a></p>` : `<p class="muted">Todas las especies del filtro tienen ubicación.</p>`,
      { info: "No aparecen en el mapa por estado. Para las especies que no están en Hokche et al. (2008) se usan GBIF (coordenadas o estado declarado) y la bibliografía regional; si ninguna aporta ubicación, la especie queda en este grupo." });
  }
  if (S.area.type === "pais" && S.chor) {
    const rows = Object.entries(S.chor.vals).sort((a, b) => b[1] - a[1]).map(([st, v]) => ({ key: st, label: STATES[st], value: v, color: colorFor(v, S.chor.br) }));
    html += widget("Riqueza por estado", barList(rows, { clickable: true }).replace('class="bars clickable"', 'class="bars clickable state-bars"'), { info: "Mismo cálculo que la coropleta: especies con al menos una de las evidencias activas en la leyenda, tras los filtros." });
  }
  return html;
}

function ecoNamesOf(id) {
  return (S.ecoFlora?._bySp.get(id) || []).map((i) => S.ecoFlora.ecosistemas[i]?.name).filter(Boolean);
}

function speciesRows(sel) {
  const q = norm(S.listQ);
  let rows = sel.map((id) => ({ sp: DB.byId.get(id), r: S.evMap.get(id) }));
  if (q) rows = rows.filter(({ sp }) => sp._q.name.includes(q) || sp._q.family.includes(q) || vernCoincide(sp, q));
  // Filtro altitudinal (solapamiento del rango de la especie con el intervalo elegido)
  const lo = S.altLo === "" ? null : Number(S.altLo), hi = S.altHi === "" ? null : Number(S.altHi);
  if (lo != null || hi != null) {
    rows = rows.filter(({ sp }) => {
      if (sp.altMin == null && sp.altMax == null) return S.altKeepNo;
      const a = sp.altMin ?? sp.altMax, b = sp.altMax ?? sp.altMin;
      return (hi == null || a <= hi) && (lo == null || b >= lo);
    });
  }
  // Filtro por formación vegetal (la bibliografía de ecosistemas_flora.json, no el mapa), selección múltiple
  if (S.ecoSel.size) rows = rows.filter(({ sp }) => ecoNamesOf(sp.id).some((n) => S.ecoSel.has(n)));
  const recs = (r) => (r.n.gg || 0) + (r.n.gp || 0);
  const cmp = {
    name: (a, b) => a.sp.name.localeCompare(b.sp.name),
    family: (a, b) => a.sp.family.localeCompare(b.sp.family) || a.sp.name.localeCompare(b.sp.name),
    ev: (a, b) => b.r.keys.size - a.r.keys.size || a.sp.name.localeCompare(b.sp.name),
    rec: (a, b) => recs(b.r) - recs(a.r) || a.sp.name.localeCompare(b.sp.name),
  }[S.sort];
  return rows.sort(cmp);
}

function evBadges(r) {
  return orderedKeys(r.keys).map((k) => {
    const d = evidenceDef(k);
    let extra = "", title = "";
    if (r.n[k]) extra = fmt(r.n[k]);
    const obras = WORK_KEYS.includes(k) ? r.obrasBy?.[k] || [] : [];
    if (obras.length) {
      extra = String(obras.length);
      title = `${d.label}: ` + obras.map((o) => { const ob = S.obras.get(o); return ob ? ob.cita_corta : o; }).join("; ");
    }
    return evBadge(d, extra, title);
  }).join("");
}

function speciesList(sel) {
  const o = obraDeArea();
  if (o && !fichasListas()) {   // lo que dice la obra de cada planta se carga al abrir su lista
    const tok = S.token;
    cargarFichas().then(() => { if (tok === S.token && S.tab === "especies") renderPanel(); });
    return `<div class="panel-loading"><div class="spinner"></div></div>`;
  }
  const rows = speciesRows(sel);
  const pages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  S.page = Math.min(S.page, pages);
  const slice = rows.slice((S.page - 1) * PAGE_SIZE, S.page * PAGE_SIZE);
  const body = `
    <div class="list-tools">
      <input type="search" id="list-q" placeholder="Filtrar por nombre, nombre común o familia" value="${esc(S.listQ)}" />
      <label class="sort-lbl">Ordenar por
      <select id="list-sort" aria-label="Ordenar la lista por">
        ${[["name", "Nombre científico (A–Z)"], ["family", "Familia (A–Z)"], ["ev", "Registrada por más fuentes"], ["rec", "Más registros con coordenadas"]].slice(0, o ? 2 : 4).map(([v, l]) => `<option value="${v}" ${S.sort === v ? "selected" : ""}>${l}</option>`).join("")}
      </select></label>
      <button type="button" class="btn-ghost" id="excel">${ICONS.download} Descargar Excel</button>
    </div>
    ${o ? "" : listFilters()}
    <p class="muted small">${fmt(rows.length)} especies${S.listQ || S.altLo !== "" || S.altHi !== "" || S.ecoSel.size ? " (con filtros del listado)" : ""}.</p>
    <ol class="sp-list">${slice.map(({ sp, r }) => `
      <li>
        <div class="sp-main"><a href="${taxonHref(sp)}">${sciAuth(sp.name, sp.author)}</a> <span class="fam">${esc(sp.family)}</span></div>
        <div class="sp-meta">${sp.bio === 0 ? '<span class="pill pill-end">Endémica</span>' : sp.bio >= 2 || !sp.cuenta ? `<span class="pill pill-intro">${esc(estatusDe(sp).split(" /")[0])}</span>` : ""}${consPills(sp)}</div>
        ${o ? lineaObra(o, sp, r) : `<div class="sp-ev">${evBadges(r)}</div>
        <div class="sp-extra">Altitud: ${sp.altMin == null && sp.altMax == null ? "sin datos" : `${fmt(sp.altMin ?? sp.altMax)}–${fmt(sp.altMax ?? sp.altMin)} m`} · Fuentes: ${sp.src.map((i) => esc(DB.meta.fuentes[i])).join(", ")}</div>`}
      </li>`).join("")}</ol>
    ${pager(S.page, pages)}`;
  return widget(o ? "Plantas que cita el estudio" : "Lista de plantas", body);
}

function listFilters() {
  const isCustom = S.area.type === "custom";
  const names = isCustom ? S.area.report.ecos.list.map((e) => e.name).filter((n) => S.ecoFlora?.ecosistemas.some((x) => x.name === n))
    : (S.ecoFlora?.ecosistemas || []).map((e) => e.name);
  const ph = isCustom ? [S.area.report.demMin, Math.min(TECHO_ALTITUD_M, S.area.report.demMax)] : [0, TECHO_ALTITUD_M];
  return `<div class="list-filters">
    <label title="Filtra el listado por el rango de altitud de cada especie. No recorta el área: para eso, usa el paso «Afinar» (altitud) del menú «Analizar».">Altitud de la especie (m)<span class="alt-in"><input type="number" id="alt-lo" placeholder="${ph[0]}" value="${esc(S.altLo)}" step="50" min="0"/>–<input type="number" id="alt-hi" placeholder="${ph[1]}" value="${esc(S.altHi)}" step="50" min="0"/></span></label>
    <label class="chk"><input type="checkbox" id="alt-keep" ${S.altKeepNo ? "checked" : ""}/> Conservar especies sin datos de altitud</label>
    ${names.length ? `<div class="eco-box"><label title="Plantas que el Libro Rojo de los Ecosistemas o un inventario citan en la formación. Pocas plantas tienen este dato.">Formación vegetal según la bibliografía${S.ecoSel.size ? ` · ${S.ecoSel.size}` : ""}</label><div class="facet-scroll">${names.map((n) => `<label class="${S.ecoSel.has(n) ? "on" : ""}"><input type="checkbox" data-eco="${esc(n)}" ${S.ecoSel.has(n) ? "checked" : ""}/><span class="fl">${esc(n)}</span></label>`).join("")}</div></div>` : ""}
  </div>`;
}

// Excel de la lista: las mismas plantas que se ven, con una hoja que explica cada columna (excel_zona.js)
async function exportExcel(sel, boton) {
  const filas = speciesRows(sel), o = obraDeArea();
  boton.disabled = true;
  try {
    if (o) await excelObra(S.area, o, filas);
    else {
      const { hojasZona } = await import("../excel_zona.js");
      const texto = (h) => { const d = document.createElement("div"); d.innerHTML = h; return d.textContent.trim(); };
      const a = S.area, filtro = texto(filterSentence()), modo = modoEfectivo();
      const listado = [S.listQ && `nombre o familia con «${S.listQ}»`, (S.altLo !== "" || S.altHi !== "") && `altitud de la especie entre ${S.altLo || 0} y ${S.altHi || TECHO_ALTITUD_M} m`, S.ecoSel.size && `formación vegetal: ${[...S.ecoSel].join(", ")}`].filter(Boolean).join("; ");
      const datos = [
        ["Zona", a.name, location.href],
        ...(a.report?.areaM2 ? [["Superficie", `${fmt(Math.round(a.report.areaM2 / 1e6))} km²`]] : []),
        ["Fuentes elegidas", esSeleccionDefecto() ? "Las que vienen marcadas en la web." : `${[...S.evSel].map((k) => NOMBRE_LLANO[k] || evidenceDef(k).label).join("; ") || "ninguna"}${modo === "all" ? " (solo plantas que están en todas ellas)" : modo === "only" ? " (solo plantas que no tienen otra fuente)" : ""}`],
        ["Filtros", [filtro && `Plantas ${filtro}`, listado].filter(Boolean).join("; ") || "Ninguno."],
        ["Fecha de descarga", fechaConsulta()],
      ];
      await downloadXLSX(`flora_${slug(a.name)}.xlsx`, hojasZona({ area: { nombre: a.name, tipo: a.type }, filas, obras: S.obras, datos }), { titulo: `Plantas de ${a.name}`, autor: PROYECTO.nombre });
    }
    toast(`Excel descargado: ${fmt(filas.length)} ${plural(filas.length, "especie", "especies")}, las mismas de la lista. La hoja «Cómo leer» explica cada columna.`);
  } catch (err) {
    console.error(err);
    toast("No se pudo crear el Excel. Comprueba tu conexión y vuelve a intentarlo.");
  } finally { boton.disabled = false; }
}

function bindPanel(panel, sel) {
  $("#area-reset", panel)?.addEventListener("click", () => selectArea({ type: "pais", id: "VE", name: "Venezuela" }));
  $$(".tabs button", panel).forEach((b) => b.addEventListener("click", () => { S.tab = b.dataset.tab; S.page = 1; writeQuery(); renderPanel(); }));
  $$("[data-zona]", panel).forEach((b) => b.addEventListener("click", () => selectArea({ type: "zonas", id: b.dataset.zona, layer: "zonas" })));
  const evBars = $(".ev-src", panel);
  evBars?.addEventListener("click", (e) => {
    const ob = e.target.closest("[data-obra]");
    if (ob) { e.stopPropagation(); abrirObra(ob.dataset.obra); return; }
    if (e.target.closest(".bar-extra")) return;   // la lista de estudios de una fuente no marca ni desmarca la fuente
    const g = e.target.closest("[data-grupo]");
    if (g) {   // casilla de un grupo: marca o desmarca todas sus fuentes
      const nombres = EVIDENCE_GROUPS.find((x) => x.id === g.dataset.grupo).nombres;
      const keys = [...presentKeys()].filter((k) => nombres[k]);
      if (S.evMode === "only") S.evSel = defaultEvSel();
      S.evMode = "any";
      const quitar = keys.every((k) => S.evSel.has(k));
      for (const k of keys) if (quitar) S.evSel.delete(k); else S.evSel.add(k);
      S.page = 1; writeQuery(); renderPanel(); return;
    }
    const only = e.target.closest(".only-link");
    if (only) {   // «N solo tienen esta fuente»: plantas que únicamente registra esa fuente
      e.stopPropagation();
      const k = only.dataset.only, on = S.evMode === "only" && S.evSel.size === 1 && S.evSel.has(k);
      S.evSel = on ? defaultEvSel() : new Set([k]); S.evMode = on ? "any" : "only";
      S.page = 1; writeQuery(); renderPanel(); return;
    }
    const li = e.target.closest("li[data-key]");
    if (!li) return;
    const k = li.dataset.key;
    if (S.evMode === "only") S.evSel = defaultEvSel();   // salir de «solo esta fuente»
    S.evMode = "any";   // al cambiar las fuentes, «todas a la vez» se elige de nuevo a propósito
    if (S.evSel.has(k)) S.evSel.delete(k); else S.evSel.add(k);
    S.page = 1; writeQuery(); renderPanel();
  });
  evBars?.addEventListener("keydown", (e) => { if ((e.key === "Enter" || e.key === " ") && e.target.matches("li[data-key]")) { e.preventDefault(); e.target.click(); } });
  $$(".filter-opts button", panel).forEach((b) => b.addEventListener("click", () => { S.evMode = b.dataset.mode; S.page = 1; writeQuery(); renderPanel(); }));
  $("[data-tab-go]", panel)?.addEventListener("click", (e) => { S.tab = e.currentTarget.dataset.tabGo; S.page = 1; writeQuery(); renderPanel(); $("#panel-body", panel)?.scrollIntoView({ block: "start" }); });
  $("#ev-base", panel)?.addEventListener("click", () => { S.evSel = defaultEvSel(); S.evMode = "any"; S.page = 1; writeQuery(); renderPanel(); });
  $("#ev-all", panel)?.addEventListener("click", () => { S.evSel = presentKeys(); S.evMode = "any"; S.page = 1; writeQuery(); renderPanel(); });
  $(".fam-bars", panel)?.addEventListener("click", (e) => {
    const li = e.target.closest("li[data-key]"); if (!li) return;
    S.filters.family = toggleValue(S.filters.family, li.dataset.key); onFiltersChanged();
  });
  $(".state-bars", panel)?.addEventListener("click", (e) => {
    const li = e.target.closest("li[data-key]"); if (!li) return;
    selectArea({ type: "estado", id: li.dataset.key, name: STATES[li.dataset.key] });
  });
  const lq = $("#list-q", panel);
  // Se redibuja tras una pausa breve al escribir, no en cada tecla (listas de miles de especies)
  lq?.addEventListener("input", () => {
    S.listQ = lq.value; S.page = 1;
    clearTimeout(S.listQTimer);
    S.listQTimer = setTimeout(() => {
      const pos = $("#list-q")?.selectionStart ?? S.listQ.length;
      renderPanel();
      const n = $("#list-q"); if (n) { n.focus(); n.setSelectionRange(pos, pos); }
    }, 200);
  });
  $("#list-sort", panel)?.addEventListener("change", (e) => { S.sort = e.target.value; renderPanel(); });
  $("#scope-sel", panel)?.addEventListener("change", (e) => { S.chartScope = e.target.value; renderPanel(); });
  for (const [id, k] of [["#alt-lo", "altLo"], ["#alt-hi", "altHi"]]) $(id, panel)?.addEventListener("change", (e) => { S[k] = e.target.value; S.page = 1; renderPanel(); });
  $("#alt-keep", panel)?.addEventListener("change", (e) => { S.altKeepNo = e.target.checked; S.page = 1; renderPanel(); });
  $$("[data-eco]", panel).forEach((c) => c.addEventListener("change", () => { if (c.checked) S.ecoSel.add(c.dataset.eco); else S.ecoSel.delete(c.dataset.eco); S.page = 1; renderPanel(); }));
  $("#excel", panel)?.addEventListener("click", (e) => exportExcel(sel, e.currentTarget));
  $$(".pager button", panel).forEach((b) => b.addEventListener("click", () => { S.page = Number(b.dataset.page); renderPanel(); $("#panel-body").scrollTop = 0; }));
}

// ---------------------------------------------------------------------------
// Menú lateral, filtros y leyenda
function bindChrome() {
  $$(".map-rail button").forEach((b) => b.addEventListener("click", () => {
    S.menu = S.menu === b.dataset.menu ? null : b.dataset.menu;
    renderMenu();
  }));
  const bl = $("#basemap-list"), bb = $("#basemap-btn");
  const openList = (on) => { bl.hidden = !on; bb.setAttribute("aria-expanded", on); };
  bb.addEventListener("click", (e) => { e.stopPropagation(); openList(bl.hidden); });
  bl.addEventListener("click", (e) => { const b = e.target.closest("button[data-base]"); if (b) { setBasemap(b.dataset.base); openList(false); } });
  // Un solo cierre por documento: se quita al salir de la vista (destroy), para no acumular uno por visita
  if (S.offDocClick) S.offDocClick();
  const docClick = (e) => { if (!e.target.closest("#basemap-box")) openList(false); };
  document.addEventListener("click", docClick);
  S.offDocClick = () => { document.removeEventListener("click", docClick); S.offDocClick = null; };
}

function renderMenu() {
  const menu = $("#map-menu");
  $$(".map-rail button").forEach((b) => b.classList.toggle("on", b.dataset.menu === S.menu));
  if (!S.menu) { menu.hidden = true; return; }
  menu.hidden = false;
  if (S.menu === "filtros") { menu.innerHTML = filtersMenu(); bindFilters(menu); return; }
  if (S.menu === "relieve") {
    menu.innerHTML = `<div class="panel-loading"><div class="spinner"></div></div>`;
    if (!REL) return;   // el mapa aún carga: se vuelve a pintar al crear el módulo (init)
    REL.menuHTML().then((html) => { if (S.menu !== "relieve") return; menu.innerHTML = html; REL.bindMenu(menu); });
    return;
  }
  if (S.menu === "analizar") {
    menu.innerHTML = `<div class="panel-loading"><div class="spinner"></div></div>`;
    if (!AN) return;   // el mapa aún carga: se vuelve a pintar al crear el módulo (init)
    AN.menuHTML().then((html) => { if (S.menu !== "analizar") return; menu.innerHTML = html; AN.bindMenu(menu); });
    return;
  }
  const g = LAYER_GROUPS.find((x) => x.id === S.menu);
  const ls = LAYERS.filter((l) => l.group === S.menu);
  menu.innerHTML = `<header><h3>${esc(g.label)}</h3><button type="button" class="icon-btn" data-close aria-label="Cerrar el menú">${ICONS.close}</button></header>
    ${ls.map((l) => `<article class="layer-card">
      <label class="switch"><input type="checkbox" data-layer="${l.id}" ${S.active.has(l.id) ? "checked" : ""}/><span></span></label>
      <div><h4>${esc(l.label)}</h4><p>${esc(l.info)}</p><p class="cite">${esc(l.citation)}</p></div>
    </article>`).join("")}
    ${S.menu === "ecosistemas" && S.active.has("ecosistemas") && S.ecoNames.length ? ecoSelectorHTML() : ""}
    ${S.menu === "exploracion" && S.active.has("esfuerzo") && ESF ? ESF.menuHTML() : ""}
    ${S.menu === "literatura" && S.active.has("zonas") && LISTA ? LISTA.html() : ""}`;
  if (S.menu === "exploracion" && ESF) ESF.bindMenu(menu);
  menu.querySelector("[data-close]").addEventListener("click", () => { S.menu = null; renderMenu(); });
  bindEcoSelector(menu);
  if (S.menu === "literatura" && LISTA) { LISTA.bind(menu, renderMenu); LISTA.marcar(); }
  $$("input[data-layer]", menu).forEach((i) => i.addEventListener("change", async () => {
    if (i.checked) { i.disabled = true; await enableLayer(i.dataset.layer); i.disabled = false; if (i.dataset.layer === "esfuerzo" && S.active.has("estados")) disableLayer("estados"); unSoloFondo(i.dataset.layer); } else disableLayer(i.dataset.layer);
  }));
}

// El mapa de calor cubre el país entero: no convive con la riqueza por estado ni con el esfuerzo de muestreo
function unSoloFondo(id) {
  const fuera = id === "calor" ? ["estados", "esfuerzo"] : ["estados", "esfuerzo"].includes(id) ? ["calor"] : [];
  for (const x of fuera) if (S.active.has(x)) disableLayer(x);
}

// Selector de formaciones vegetales (capa «Formaciones vegetales» activa): color por riesgo o por
// formación, mostrar u ocultar cada una, y clic en el nombre para abrir su informe.
function ecoSelectorHTML() {
  const vis = S.ecoNames.filter((n) => !S.ecoOff.has(n)).length;
  return `<article class="eco-sel">
    <h4>Formaciones en el mapa <small class="muted">(${fmt(vis)} de ${fmt(S.ecoNames.length)} visibles)</small></h4>
    <div class="seg" role="radiogroup" aria-label="Colorear por">
      <span class="small">Colorear por:</span>
      ${[["riesgo", "Riesgo (Libro Rojo)"], ["formacion", "Formación"]].map(([v, l]) => `<button type="button" role="radio" data-eco-color="${v}" aria-checked="${S.ecoColor === v}" class="${S.ecoColor === v ? "on" : ""}">${l}</button>`).join("")}
    </div>
    <p class="small"><button type="button" class="link" data-eco-all>Mostrar todas</button> · <button type="button" class="link" data-eco-none>Ocultar todas</button></p>
    <ul class="eco-list">${S.ecoNames.map((n) => {
      const e = ecoInfo(n);
      return `<li class="${S.ecoOff.has(n) ? "off" : ""}">
        <label title="Mostrar u ocultar en el mapa"><input type="checkbox" data-eco="${esc(n)}" ${S.ecoOff.has(n) ? "" : "checked"}/><span class="sq" style="background:${ecoColorOf(n)}"></span></label>
        <button type="button" class="link eco-go" data-eco-go="${esc(n)}" title="Ver el informe de esta formación">${esc(n)}</button>
        ${e ? `<small class="eco-cat" style="background:${CONS[e.cat]?.color};color:${consInk(e.cat)}" title="${esc(consLabel(e.cat))}">${esc(e.cat)}</small>` : `<small class="muted">—</small>`}
        <button type="button" class="link eco-only" data-eco-only="${esc(n)}" title="Ver solo esta formación en el mapa">solo</button>
      </li>`;
    }).join("")}</ul>
    <p class="small muted">Haz clic en un nombre para abrir el informe de la formación. La categoría de riesgo es la del ${esc(refName("libroRojoEco"))}.</p>
  </article>`;
}
function bindEcoSelector(menu) {
  const redraw = () => { applyEcoStyle(); renderMenu(); renderLegend(); };
  $$("[data-eco-color]", menu).forEach((b) => b.addEventListener("click", () => { S.ecoColor = b.dataset.ecoColor; redraw(); }));
  $$("input[data-eco]", menu).forEach((i) => i.addEventListener("change", () => { if (i.checked) S.ecoOff.delete(i.dataset.eco); else S.ecoOff.add(i.dataset.eco); redraw(); }));
  $("[data-eco-all]", menu)?.addEventListener("click", () => { S.ecoOff.clear(); redraw(); });
  $("[data-eco-none]", menu)?.addEventListener("click", () => { S.ecoOff = new Set(S.ecoNames); redraw(); });
  $$("[data-eco-only]", menu).forEach((b) => b.addEventListener("click", () => { S.ecoOff = new Set(S.ecoNames.filter((n) => n !== b.dataset.ecoOnly)); redraw(); }));
  $$("[data-eco-go]", menu).forEach((b) => b.addEventListener("click", () => AN.runFromLayerArea({ type: "ecosistemas", name: b.dataset.ecoGo })));
}

// Grupos de filtros de selección múltiple (dirigidos por meta de flora.json)
function filterGroups() {
  const M = DB.meta;
  return [
    { key: "bio", label: "Estatus biogeográfico", items: estatusOpciones().map(([v, l, sub]) => [v, l, BIO_COLORS[v], sub]), help: () => estatusAyuda(estatusOpciones()) },
    { key: "resp", label: "Respaldo de la presencia", items: nivelesRespaldo().map(([n]) => [n, nivelLabel(n)]), help: () => respaldoAyuda(nivelesRespaldo()) },
    { key: "clade", label: "Grupo", items: M.clados.map((l, i) => [String(i), l]) },
    { key: "habit", label: "Forma de vida", items: M.habitos.map((l, i) => [String(i), l]) },
    { key: "threat", label: "Amenaza", items: [["lr", `Amenazada · ${refName("libroRojo")}`], ["iu", "Amenazada · UICN"]] },
    { key: "lr", label: `${refName("libroRojo")}`, items: CONS_ORDER.map((c) => [c, consLabel(c), CONS[c].color]) },
    { key: "iu", label: "Lista Roja de la UICN", items: CONS_ORDER.map((c) => [c, consLabel(c), CONS[c].color]) },
    { key: "src", label: "Fuente nacional", items: M.fuentes.map((l, i) => [String(i), l, evidenceDef(`src${i}`).color]) },
    { key: "ubic", label: "Ubicación en Venezuela", items: [["si", "Con estado o coordenadas"], ["no", "Sin ubicación precisa"]] },
  ];
}

function groupCounts(key, items, list) {
  const out = Object.fromEntries(items.map(([v]) => [v, 0]));
  for (const sp of list) for (const [v] of items) if (matchOne(key, v, sp)) out[v]++;
  return out;
}

// «N de total»; con las cuestionadas a la vista, N no es una parte del total y se dice aparte
function filterCount() {
  const fuera = S.filtered.filter((s) => !s.cuenta).length;
  const n = S.filtered.length - fuera;
  return `<b>${fmt(n)}</b> de ${fmt(DB.species.length)} especies${fuera ? ` y <b>${fmt(fuera)}</b> cuestionada${fuera === 1 ? "" : "s"}, que no se cuenta${fuera === 1 ? "" : "n"}` : ""}`;
}

function filtersMenu() {
  const M = DB.meta;
  const f = S.filters;
  const n = S.filtered.length;
  const famSel = multi(f.family) || new Set();
  const famCounts = new Map();
  const groups = filterGroups();
  const P = facetPools(f, ["family", ...groups.map((g) => g.key)]);   // un solo pase para todos los conteos
  for (const sp of P.pool("family")) famCounts.set(sp.family, (famCounts.get(sp.family) || 0) + 1);
  const famList = [...new Set([...famCounts.keys(), ...famSel])].sort((a, b) => (famSel.has(b) - famSel.has(a)) || a.localeCompare(b));
  return `<header><h3>Filtrar plantas</h3><button type="button" class="icon-btn" data-close aria-label="Cerrar el menú">${ICONS.close}</button></header>
    <p class="small muted" id="filter-scope">${esc(alcanceFiltro())}</p>
    <p class="filter-count">${filterCount()}</p>
    ${DB.cuestionadas.length ? `<p class="small muted" id="filter-nota">El total no incluye ${fmt(DB.cuestionadas.length)} especies cuestionadas por la bibliografía. Para verlas, marca su nivel en «Respaldo de la presencia».</p>` : ""}
    <div class="filters" id="filters">
      <label>Texto<input name="q" type="search" value="${esc(f.q)}" placeholder="Nombre, sinónimo, nombre común"/></label>
      <details class="fgroup" ${famSel.size ? "open" : ""}><summary>Familia${famSel.size ? ` <em>${fmt(famSel.size)}</em>` : ""}</summary>
        <input type="search" class="facet-filter" id="mf-fam-q" placeholder="Buscar familia"/>
        <div class="facet-scroll">${famList.map((fam) => `<label class="${famSel.has(fam) ? "on" : ""}" data-fam="${esc(norm(fam))}"><input type="checkbox" data-key="family" value="${esc(fam)}" ${famSel.has(fam) ? "checked" : ""}/><span class="fl">${esc(fam)}</span><b>${fmt(famCounts.get(fam) || 0)}</b></label>`).join("")}</div>
      </details>
      ${groups.map((g) => {
        const cur = multi(f[g.key]) || new Set();
        const counts = groupCounts(g.key, g.items, P.pool(g.key));
        const items = g.items.filter(([v]) => counts[v] > 0 || cur.has(v));
        return `<details class="fgroup" ${cur.size ? "open" : ""}><summary>${esc(g.label)}${cur.size ? ` <em>${fmt(cur.size)}</em>` : ""}</summary>
          ${items.map(([v, l, c, sub]) => `<label class="${cur.has(v) ? "on" : ""}${sub ? " sub" : ""}"><input type="checkbox" data-key="${g.key}" value="${esc(v)}" ${cur.has(v) ? "checked" : ""}/>${c ? `<span class="sw" style="background:${c}"></span>` : ""}<span class="fl">${esc(l)}</span><b>${fmt(counts[v])}</b></label>`).join("")}
          ${g.help ? g.help() : ""}
        </details>`;
      }).join("")}
      ${f.genus ? `<p class="small">Género: <i>${esc(f.genus.split(",").join(", "))}</i> <button type="button" class="link" data-clear="genus">quitar</button></p>` : ""}
      <p class="small muted">Dentro de un grupo las opciones se suman («o»); entre grupos se combinan («y»).</p>
      <button type="button" class="btn-ghost" id="filters-reset">Restablecer filtros</button>
    </div>`;
}

function bindFilters(menu) {
  menu.querySelector("[data-close]").addEventListener("click", () => { S.menu = null; renderMenu(); });
  let tm;
  const q = $("input[name=q]", menu);
  q.addEventListener("input", () => { clearTimeout(tm); tm = setTimeout(() => { S.filters.q = q.value; onFiltersChanged(true); }, 250); });
  $$("input[type=checkbox][data-key]", menu).forEach((c) => c.addEventListener("change", () => {
    S.filters[c.dataset.key] = toggleValue(S.filters[c.dataset.key], c.value);
    const sc = menu.scrollTop;
    onFiltersChanged();
    $("#map-menu").scrollTop = sc;
  }));
  $("#mf-fam-q", menu)?.addEventListener("input", (e) => {
    const v = norm(e.target.value);
    $$("[data-fam]", menu).forEach((l) => { l.hidden = v && !l.dataset.fam.includes(v); });
  });
  $("#filters-reset", menu).addEventListener("click", () => { S.filters = FILTER_DEFAULTS(); onFiltersChanged(); });
  $$("[data-clear]", menu).forEach((b) => b.addEventListener("click", () => { S.filters[b.dataset.clear] = ""; onFiltersChanged(); }));
}

function onFiltersChanged(keepMenu = false) {
  recomputeFiltered();
  S.page = 1;
  updateChoropleth();
  refreshPointLayers();
  CALOR?.pintar();
  writeQuery();
  renderPanel();
  renderLegend();
  if (S.menu === "filtros") {
    if (keepMenu) { const c = $(".filter-count"); if (c) c.innerHTML = filterCount(); }
    else renderMenu();
  }
}

// Capas cuyo dibujo cambia al filtrar plantas: la riqueza por estado, el mapa de calor y los puntos de ejemplares
const capaDePlantas = () => S.active.has("estados") || S.active.has("calor") || Object.keys(POINT_LAYERS).some((id) => S.active.has(id));
// El esfuerzo de muestreo cuenta todas las plantas: solo, el filtro no tiene nada que cambiar en el mapa
const soloEsfuerzo = () => S.active.has("esfuerzo") && !capaDePlantas() && ["pais", "esfuerzo"].includes(S.area.type);

function alcanceFiltro() {
  if (soloEsfuerzo()) return "La capa «Esfuerzo de muestreo» cuenta todas las plantas y no usa este filtro.";
  return capaDePlantas() ? "Cambia el mapa y las plantas del panel."
    : "Cambia las plantas del panel, no el dibujo del mapa. Para verlo en el mapa, activa en «Distribución» la riqueza por estado, el mapa de calor o los ejemplares.";
}

// Botón del filtro y aviso sobre el mapa con el filtro puesto
function renderFiltroActivo() {
  const btn = $(".map-rail .rail-filter"), box = $("#map-filter");
  if (!btn || !box) return;
  btn.hidden = soloEsfuerzo();
  if (btn.hidden && S.menu === "filtros") { S.menu = null; renderMenu(); }
  const scope = $("#filter-scope");
  if (scope) scope.textContent = alcanceFiltro();
  box.hidden = !filtersActive(S.filters);
  if (box.hidden) { box.innerHTML = ""; return; }
  const n = S.filtered.length;
  box.innerHTML = `<div><b>${fmt(n)}</b> ${n === 1 ? "especie" : "especies"}${filterSentence()}${capaDePlantas() ? "" : `<small>${esc(alcanceFiltro())}</small>`}</div>
    ${["estados", "calor"].some((id) => S.active.has(id)) ? `<div class="seg map-modo" role="group" aria-label="Cómo verlas en el mapa">${[["estados", "Por estado"], ["calor", "Mapa de calor"]].map(([id, l]) => `<button type="button" data-modo="${id}" aria-pressed="${S.active.has(id)}" class="${S.active.has(id) ? "on" : ""}">${l}</button>`).join("")}</div>` : ""}
    <button type="button" id="map-filter-off">Quitar filtro</button>`;
  $$("[data-modo]", box).forEach((b) => b.addEventListener("click", async () => {
    if (S.active.has(b.dataset.modo)) return;
    b.disabled = true;
    await enableLayer(b.dataset.modo);
    unSoloFondo(b.dataset.modo);
  }));
  $("#map-filter-off", box).addEventListener("click", () => { S.filters = FILTER_DEFAULTS(); onFiltersChanged(); });
}

function renderLegend() {
  renderFiltroActivo();
  const lg = $("#legend");
  if (!lg) return;
  const cards = [];
  for (const id of LAYERS.map((l) => l.id)) {   // leyenda en el orden de config.js → LAYERS
    if (!S.active.has(id)) continue;
    const L = layerDef(id);
    let body = "";
    if (id === "estados" && S.chor) {
      const br = S.chor.br;
      const lo = [0, ...br];
      body = `<div class="lg-metric"><select id="lg-metric" aria-label="Qué muestra el color de cada estado">
          ${[["total", "Todas las especies"], ["endemic", "Endémicas"], ["lr", "Amenazadas (Libro Rojo)"], ["iu", "Amenazadas (UICN)"]].map(([v, l]) => `<option value="${v}" ${S.metric === v ? "selected" : ""}>${l}</option>`).join("")}
        </select></div>
        <div class="ramp">${lo.map((b, i) => `<span style="background:${colorFor(b + (i ? 0 : 1), br)}" title="≥ ${fmt(b)}"></span>`).join("")}</div>
        <div class="ramp-l"><span>${fmt(Math.min(...Object.values(S.chor.vals)))}</span><span>${fmt(Math.max(...Object.values(S.chor.vals)))}</span></div>
        <details class="lg-ev"><summary>Evidencias consideradas (${chorKeysEffective().size})</summary>
          ${EVIDENCE.filter((e) => e.scopes.includes("estado")).map((e) => `<label><input type="checkbox" data-chor="${e.key}" ${chorKeysEffective().has(e.key) ? "checked" : ""}/> <span class="sw" style="background:${e.color}"></span>${esc(e.label)}</label>`).join("")}
        </details>`;
    } else if (id === "gps") {
      body = `<ul class="lg-items"><li><span class="dot" style="background:#6c9a1f"></span>GBIF</li><li><span class="dot" style="background:#138a72"></span>PteridoPortal</li></ul><p class="lg-note">${fmt(S.ptsCount.gps || 0)} coordenadas únicas visibles</p>`;
    } else if (id === "cultivadas") {
      body = `<ul class="lg-items"><li><span class="dot" style="background:${EVIDENCE_BY_KEY.hgc?.color}"></span>Ejemplar cultivado (GBIF)</li><li><span class="dot" style="background:${EVIDENCE_BY_KEY.hpc?.color}"></span>Ejemplar cultivado (PteridoPortal)</li></ul><p class="lg-note">${fmt(S.ptsCount.cultivadas || 0)} coordenadas únicas visibles. Planta cultivada: no cuenta como presencia silvestre.</p>`;
    } else if (id === "etiqueta") {
      body = `<ul class="lg-items"><li><span class="dot" style="background:#fff;border:2px solid ${EVIDENCE_BY_KEY.het?.color}"></span>Punto aproximado</li></ul><p class="lg-note">${fmt(S.ptsCount.etiqueta || 0)} ejemplares sin coordenadas, situados por la localidad de su etiqueta (margen de hasta 10 km). No son registros GPS.</p>`;
    } else if (id === "ecosistemas") {
      const vis = S.ecoNames.filter((n) => !S.ecoOff.has(n));
      body = S.ecoColor === "formacion"
        ? `<ul class="lg-items lg-eco">${vis.map((n) => `<li><span class="sq" style="background:${ecoColorOf(n)}"></span>${esc(n)}</li>`).join("")}</ul>`
        : `<ul class="lg-items">${ecoCats().map((c) => `<li><span class="sq" style="background:${CONS[c].color}"></span>${CONS[c].label}</li>`).join("")}<li><span class="sq" style="background:${ECO_EXTRA_COLOR}"></span>Sin categoría</li></ul>`;
      body += `${S.ecoOff.size ? `<p class="lg-note">${fmt(vis.length)} de ${fmt(S.ecoNames.length)} formaciones visibles.</p>` : ""}<p class="lg-note"><button type="button" class="link" data-eco-menu>Elegir formaciones y colores</button></p>`;
    } else if (id === "paisajes") body = `<ul class="lg-items">${REGIONES_PAISAJE.map(([, l, c]) => `<li><span class="sq" style="background:${c}"></span>${esc(l)}</li>`).join("")}</ul>`;
    else if (id === "anp") body = `<ul class="lg-items"><li><span class="sq" style="background:#3f7d20;opacity:.6"></span>Área protegida</li></ul>`;
    else if (id === "cuencas") body = `<ul class="lg-items"><li><span class="sq line" style="border-color:#2b6f9e"></span>Límite de cuenca</li></ul>`;
    else if (id === "municipios") body = `<ul class="lg-items"><li><span class="sq line" style="border-color:#e0a030"></span>Límite de municipio</li></ul>`;
    else if (id === "calor") body = CALOR ? CALOR.leyendaHTML() : "";
    else if (id === "esfuerzo") body = ESF ? ESF.leyendaHTML() : "";
    else if (id === "zonas") body = `<ul class="lg-items"><li><span class="sq line dash" style="border-color:#a33f2a"></span>Área de estudio</li></ul>`;
    cards.push(`<article class="lg-card" data-id="${id}">
      <header><h4>${esc(L.label)}</h4>
        <div class="lg-tools"><button type="button" class="info-btn" data-info="${esc(L.info + " · " + L.citation)}">i</button><button type="button" class="icon-btn sm" data-off="${id}" title="Quitar capa">${ICONS.close}</button></div></header>
      ${body}
      <label class="opacity">Opacidad<input type="range" min="0" max="1" step="0.05" value="${S.opacity[id] ?? 1}" data-op="${id}"/></label>
    </article>`);
  }
  const relCard = REL ? REL.legendCard() : "";
  if (relCard) cards.unshift(relCard);
  // En teléfono la leyenda empieza plegada (no tapa el mapa); el título la despliega
  if (S.lgOpen == null) S.lgOpen = !mqPhone.matches;
  lg.classList.toggle("collapsed", !S.lgOpen);
  lg.innerHTML = cards.length ? `<button type="button" class="lg-title" id="lg-toggle" aria-expanded="${S.lgOpen}">${ICONS.layers} Leyenda<span class="lg-caret" aria-hidden="true"></span></button>${cards.join("")}` : "";
  $("#lg-toggle", lg)?.addEventListener("click", () => { S.lgOpen = !S.lgOpen; lg.classList.toggle("collapsed", !S.lgOpen); $("#lg-toggle", lg).setAttribute("aria-expanded", String(S.lgOpen)); });
  lg.hidden = !cards.length;
  if (relCard) REL.bindLegend(lg);
  if (ESF) ESF.bindVistas(lg);
  if (CALOR) CALOR.bind(lg);
  $$("[data-off]", lg).forEach((b) => b.addEventListener("click", () => disableLayer(b.dataset.off)));
  $("[data-eco-menu]", lg)?.addEventListener("click", () => { S.menu = "ecosistemas"; renderMenu(); });
  $$("[data-op]", lg).forEach((r) => r.addEventListener("input", () => setOpacity(r.dataset.op, Number(r.value))));
  $("#lg-metric", lg)?.addEventListener("change", (e) => { S.metric = e.target.value; updateChoropleth(); writeQuery(); renderLegend(); if (S.area.type === "pais") renderPanel(); });
  $$("[data-chor]", lg).forEach((c) => c.addEventListener("change", () => {
    const keys = new Set(chorKeysEffective());
    if (c.checked) keys.add(c.dataset.chor); else keys.delete(c.dataset.chor);
    if (!keys.size) { c.checked = true; toast("Debe quedar al menos una evidencia activa."); return; }
    S.chorKeys = keys;
    updateChoropleth(); writeQuery(); renderLegend();
    if (S.area.type === "pais") renderPanel();
    $("#legend .lg-ev")?.setAttribute("open", "");
  }));
}
