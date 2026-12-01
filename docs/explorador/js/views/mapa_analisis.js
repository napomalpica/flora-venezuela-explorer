// =============================================================================
// Interfaz del analizador de áreas dentro de la vista Mapa:
//   menú «Analizar» (dibujar, subir archivo, selección rápida), herramienta de
//   dibujo, capas de selección/hallazgos y widgets del informe territorial.
// =============================================================================
import { STATES, CONS, LAYERS, CITAS, AREA_SUMMARY, refFull, refName } from "../config.js";
import { loadJSON, DB } from "../store.js";
import { analyzeGeometry, readUploadedFile, normalizeUpload, getAltitudeLayer, toMultiPolygon, FULL_COVER_PCT, ALT_BAND_M } from "../analisis.js";
import { evidenceDef, presenceClass } from "../evidence.js";
import { $, $$, esc, fmt, widget, toast, downloadCSV, slug, ICONS } from "../ui.js";

export function createAnalyzer(ctx) {
  // ctx: { S, selectArea, renderPanel, renderMenu }
  const S = ctx.S;
  const draw = { active: false, pts: [] };
  let anpGeo = null, cuencaGeo = null;

  // ---------------------------------------------------------------- capas
  function ensureLayers() {
    const m = S.map;
    if (!m || m.getSource("ana-sel")) return;
    const empty = { type: "FeatureCollection", features: [] };
    m.addSource("ana-sel", { type: "geojson", data: empty });
    m.addSource("ana-hits", { type: "geojson", data: empty });
    m.addSource("ana-draw", { type: "geojson", data: empty });
    m.addLayer({ id: "ana-sel-fill", type: "fill", source: "ana-sel", paint: { "fill-color": "#f2c94c", "fill-opacity": 0.12 } });
    m.addLayer({ id: "ana-sel-line", type: "line", source: "ana-sel", paint: { "line-color": "#111", "line-width": 2.4, "line-dasharray": [3, 1.5] } });
    m.addLayer({ id: "ana-hits", type: "circle", source: "ana-hits", paint: { "circle-radius": 3.6, "circle-color": ["match", ["get", "src"], "P", "#138a72", "#e8590c"], "circle-stroke-color": "#fff", "circle-stroke-width": 0.8 } });
    m.addLayer({ id: "ana-draw-fill", type: "fill", source: "ana-draw", filter: ["==", ["geometry-type"], "Polygon"], paint: { "fill-color": "#97bd3d", "fill-opacity": 0.2 } });
    m.addLayer({ id: "ana-draw-line", type: "line", source: "ana-draw", filter: ["!=", ["geometry-type"], "Point"], paint: { "line-color": "#3e5f12", "line-width": 2 } });
    m.addLayer({ id: "ana-draw-pt", type: "circle", source: "ana-draw", filter: ["==", ["geometry-type"], "Point"], paint: { "circle-radius": 5, "circle-color": "#fff", "circle-stroke-color": "#3e5f12", "circle-stroke-width": 2 } });
  }

  function raise() {
    for (const id of ["ana-sel-fill", "ana-sel-line", "ana-hits", "ana-draw-fill", "ana-draw-line", "ana-draw-pt"]) if (S.map.getLayer(id)) S.map.moveLayer(id);
  }

  function showSelection(area) {
    ensureLayers();
    const isCustom = area && area.type === "custom";
    S.map.getSource("ana-sel").setData({ type: "FeatureCollection", features: isCustom ? [area.geom] : [] });
    S.map.getSource("ana-hits").setData({ type: "FeatureCollection", features: isCustom ? area.report.hitFeatures : [] });
    raise();
  }

  // ---------------------------------------------------------------- dibujo
  function drawData() {
    const f = draw.pts.map((c) => ({ type: "Feature", properties: {}, geometry: { type: "Point", coordinates: c } }));
    if (draw.pts.length >= 2) f.push({ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: draw.pts } });
    if (draw.pts.length >= 3) f.push({ type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: [[...draw.pts, draw.pts[0]]] } });
    S.map.getSource("ana-draw").setData({ type: "FeatureCollection", features: f });
  }

  function startDraw() {
    ensureLayers();
    draw.active = true; draw.pts = [];
    S.drawing = true;
    S.map.doubleClickZoom.disable();
    S.map.getCanvas().style.cursor = "crosshair";
    const bar = document.createElement("div");
    bar.className = "draw-bar"; bar.id = "draw-bar";
    bar.innerHTML = `<span>Haz clic para añadir vértices · doble clic o clic en el primer vértice para cerrar</span>
      <button type="button" data-a="undo">Deshacer</button><button type="button" data-a="done" class="primary">Terminar</button><button type="button" data-a="cancel">Cancelar</button>`;
    $(".map-wrap").appendChild(bar);
    bar.addEventListener("click", (e) => {
      const a = e.target.closest("button")?.dataset.a;
      if (a === "undo") { draw.pts.pop(); drawData(); }
      if (a === "done") finishDraw();
      if (a === "cancel") stopDraw();
    });
    drawData();
  }

  function stopDraw() {
    draw.active = false; draw.pts = [];
    S.drawing = false;
    S.map.doubleClickZoom.enable();
    S.map.getCanvas().style.cursor = "";
    $("#draw-bar")?.remove();
    if (S.map.getSource("ana-draw")) drawData();
  }

  function onDrawClick(e) {
    if (!draw.active) return false;
    const c = [e.lngLat.lng, e.lngLat.lat];
    if (draw.pts.length >= 3) {
      const p0 = S.map.project(draw.pts[0]);
      if (Math.hypot(p0.x - e.point.x, p0.y - e.point.y) < 10) { finishDraw(); return true; }
    }
    draw.pts.push(c);
    drawData();
    return true;
  }

  function onDrawDblClick(e) {
    if (!draw.active) return false;
    e.preventDefault();
    finishDraw();
    return true;
  }

  function finishDraw() {
    // El doble clic añade dos vértices casi idénticos: se depuran.
    const pts = draw.pts.filter((c, i, a) => i === 0 || Math.hypot(c[0] - a[i - 1][0], c[1] - a[i - 1][1]) > 1e-7);
    if (pts.length < 3) { toast("Un polígono necesita al menos 3 vértices."); return; }
    const feat = { type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: [[...pts, pts[0]]] } };
    stopDraw();
    run(feat, { name: "Polígono dibujado", source: "dibujo" });
  }

  // ---------------------------------------------------------------- ejecutar
  // input: geometría y parámetros SIN recorte, para poder recortar o quitar el recorte después.
  async function run(feature, { name, source, note = "", fixedState = null, components = null, altRange = null, input = null }) {
    S.menu = null; ctx.renderMenu();
    const panel = $("#data-panel");
    panel.innerHTML = `<div class="panel-loading"><div class="spinner"></div><p id="ana-progress">Preparando el análisis…</p></div>`;
    const tok = S.token;
    try {
      const report = await analyzeGeometry(feature, { fixedState, components, altRange, onProgress: (m) => { const el = $("#ana-progress"); if (el) el.textContent = m; } });
      if (tok !== S.token) return;
      const revs = new Set(report.works.filter((w) => w.type === "rev").map((w) => w.id));
      const notes = [note];
      if (!report.states.length) notes.push("El área no se cruza con la capa de estados de referencia (por ejemplo, zona marina o fuera del territorio cubierto por la capa): solo se evalúan ocurrencias GPS y obras con polígono.");
      input = input || { feature, name, source, note, fixedState, components, dem: [report.demMin, report.demMax] };
      const area = { type: "custom", id: "custom", name, source, note: notes.filter(Boolean).join(" "), geom: report.feature, report, input, opts: { disabledWorks: revs, includeNoAlt: S.includeNoAlt || false } };
      await ctx.selectArea(area);
    } catch (err) {
      console.error(err);
      panel.innerHTML = `<div class="panel-pad"><div class="alert">No se pudo analizar el área: ${esc(err.message)}</div></div>`;
    }
  }

  async function runFromFile(file) {
    try {
      const { feature, note } = await readUploadedFile(file);
      run(feature, { name: file.name.replace(/\.[^.]+$/, ""), source: "archivo", note });
    } catch (err) { toast(err.message, 6000); }
  }

  async function runFromState(st) {
    const alt = await getAltitudeLayer();
    const comps = alt.gj.features.filter((x) => x.properties.s === st);
    run(toMultiPolygon(comps), { name: STATES[st] || st, source: "estado", fixedState: st, components: comps });
  }

  async function runFromUp(u) {
    const alt = await getAltitudeLayer();
    const comps = alt.gj.features.filter((x) => x.properties.u === u);
    run(toMultiPolygon(comps), { name: `Unidad de paisaje: ${u}`, source: "up", components: comps });
  }

  async function runFromLayerArea(area) {
    if (area.type === "estado") return runFromState(area.id);
    if (!area.geom) return;
    let norm;
    try { norm = normalizeUpload({ type: "Feature", properties: {}, geometry: area.geom }); } catch (err) { toast(err.message); return; }
    const notes = [norm.note];
    if (area.type === "ecosistemas") notes.push("Las formaciones vegetales son polígonos muy extensos: el análisis puede tardar varios segundos.");
    if (area.props?.poligonal === "area envolvente") notes.push("Polígono envolvente de la capa ANP: puede incluir terreno fuera del límite legal.");
    run(norm.feature, { name: area.name, source: area.type, note: notes.filter(Boolean).join(" ") });
  }

  // ---------------------------------------------------------------- menú
  async function menuHTML() {
    const alt = await getAltitudeLayer();
    anpGeo = anpGeo || await loadJSON("layer_anp", LAYERS.find((l) => l.id === "anp").path);
    cuencaGeo = cuencaGeo || await loadJSON("layer_cuencas", LAYERS.find((l) => l.id === "cuencas").path);
    const anpOpts = anpGeo.features.map((f, i) => [i, `${f.properties.nombre} · ${f.properties.acronimo || f.properties.categoria}${f.properties.poligonal === "area envolvente" ? " (envolvente)" : ""}`]).sort((a, b) => a[1].localeCompare(b[1], "es"));
    const cuOpts = cuencaGeo.features.map((f, i) => [i, f.properties.Nombre]).sort((a, b) => String(a[1]).localeCompare(String(b[1]), "es"));
    return `<header><h3>Analizar un área</h3><button type="button" class="icon-btn" data-close>${ICONS.close}</button></header>
      <div class="ana-menu">
        <button type="button" class="btn-primary block" id="ana-draw">${ICONS.polygon} Dibujar un polígono</button>
        <label class="dropzone" id="ana-drop">
          ${ICONS.upload}<strong>Subir un archivo</strong>
          <span>.kml · .kmz · .geojson · .gpx · shapefile en .zip (WGS84)</span>
          <input type="file" id="ana-file" accept=".kml,.kmz,.geojson,.json,.gpx,.zip" hidden />
        </label>
        <p class="small muted">También puedes hacer clic en un polígono de cualquier capa activa y pulsar <b>Analizar en detalle</b>.</p>
        <h4>Selección rápida</h4>
        <label>Estado<select id="ana-st"><option value="">—</option>${Object.entries(STATES).sort((a, b) => a[1].localeCompare(b[1], "es")).map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join("")}</select></label>
        <label>Unidad de paisaje<select id="ana-up"><option value="">—</option>${alt.ups.map((u) => `<option>${esc(u)}</option>`).join("")}</select></label>
        <label>Área protegida<input type="search" id="ana-anp-q" placeholder="Filtrar por nombre"/><select id="ana-anp" size="5">${anpOpts.map(([i, l]) => `<option value="${i}">${esc(l)}</option>`).join("")}</select></label>
        <label>Cuenca hidrográfica<select id="ana-cu"><option value="">—</option>${cuOpts.map(([i, l]) => `<option value="${i}">${esc(l)}</option>`).join("")}</select></label>
        <h4>Opciones</h4>
        <label class="chk"><input type="checkbox" id="ana-noalt" ${S.includeNoAlt ? "checked" : ""}/> Incluir en «potencial» las especies sin altitud en el Catálogo</label>
        <details class="method"><summary>¿Cómo se analiza un área?</summary>${methodHTML()}</details>
      </div>`;
  }

  function bindMenu(menu) {
    menu.querySelector("[data-close]").addEventListener("click", () => { S.menu = null; ctx.renderMenu(); });
    $("#ana-draw", menu).addEventListener("click", () => { S.menu = null; ctx.renderMenu(); startDraw(); });
    const fi = $("#ana-file", menu), dz = $("#ana-drop", menu);
    fi.addEventListener("change", () => { if (fi.files[0]) runFromFile(fi.files[0]); });
    dz.addEventListener("dragover", (e) => { e.preventDefault(); dz.classList.add("over"); });
    dz.addEventListener("dragleave", () => dz.classList.remove("over"));
    dz.addEventListener("drop", (e) => { e.preventDefault(); dz.classList.remove("over"); if (e.dataTransfer.files[0]) runFromFile(e.dataTransfer.files[0]); });
    $("#ana-st", menu).addEventListener("change", (e) => e.target.value && runFromState(e.target.value));
    $("#ana-up", menu).addEventListener("change", (e) => e.target.value && runFromUp(e.target.value));
    $("#ana-cu", menu).addEventListener("change", (e) => {
      const f = cuencaGeo.features[Number(e.target.value)];
      if (f) run({ type: "Feature", properties: {}, geometry: f.geometry }, { name: `Cuenca ${f.properties.Nombre}`, source: "cuencas" });
    });
    $("#ana-anp", menu).addEventListener("change", (e) => {
      const f = anpGeo.features[Number(e.target.value)];
      if (f) run({ type: "Feature", properties: {}, geometry: f.geometry }, { name: f.properties.nombre, source: "anp", note: f.properties.poligonal === "area envolvente" ? "Polígono envolvente de la capa ANP: puede incluir terreno fuera del límite legal (que sigue una cota)." : "" });
    });
    $("#ana-anp-q", menu).addEventListener("input", (e) => {
      const q = e.target.value.toLowerCase();
      $$("#ana-anp option", menu).forEach((o) => { o.hidden = q && !o.textContent.toLowerCase().includes(q); });
    });
    $("#ana-noalt", menu).addEventListener("change", (e) => {
      S.includeNoAlt = e.target.checked;
      if (S.area.type === "custom") { S.area.opts.includeNoAlt = S.includeNoAlt; ctx.selectArea(S.area, { keepSel: true, fly: false }); }
    });
  }

  function methodHTML() {
    return `<ol class="method-list">
      <li><b>GPS dentro del polígono.</b> Ocurrencias de GBIF y PteridoPortal cuyas coordenadas caen dentro del área.</li>
      <li><b>Bibliografía regional.</b> Obras cuya área de estudio se cruza con el polígono; obras sin polígono que cubren un estado del área con altitud compatible; y revisiones taxonómicas nacionales, que vienen desactivadas por defecto.</li>
      <li><b>Estado completo.</b> Si el área cubre ≥ ${FULL_COVER_PCT} % de un estado y no tiene recorte altitudinal, se incorporan sus registros estatales: los del ${refName("catalogo")} y los de especímenes de herbario con estado declarado (GBIF, PteridoPortal).</li>
      <li><b>Potencial según el Nuevo Catálogo de la Flora Vascular de Venezuela.</b> Si el área cubre solo parte de un estado, se proyectan las especies que el ${refName("catalogo")} registra en ese estado y cuyo rango de altitud en el Catálogo se solapa con el del área. Solo quedan como potenciales las que no tienen ninguna otra evidencia en el área (GPS, bibliografía regional aplicable, incluidas las obras de todo el estado, o registros de un estado completo). <i>No equivale a presencia verificada.</i></li>
      <li><b>Recorte altitudinal (opcional).</b> Reduce el área a las bandas de ${ALT_BAND_M} m del modelo digital de elevación dentro del rango elegido. Con recorte, ningún estado cuenta como cubierto por completo.</li>
    </ol>
    <p class="small muted">El rango altitudinal del área proviene de las bandas de 200 m del modelo digital de elevación del Geoportal de Provita. Las formaciones vegetales se estiman con una rejilla regular de puntos dentro del área.</p>`;
  }

  // ---------------------------------------------------------------- widgets
  function reportWidgets() {
    const rep = S.area.report;
    const ha = rep.areaM2 / 1e4, km2 = rep.areaM2 / 1e6;
    const altTxt = `${fmt(rep.demMin)}–${rep.demMax >= 4600 ? "4.600+" : fmt(rep.demMax)} m`;
    const ecoCat = new Map((S.ecoFlora?.ecosistemas || []).map((e) => [e.name, e]));
    let html = widget("Informe territorial", `
      <div class="kpi-row">
        <div><b>${fmt(Math.round(km2 * 100) / 100)}</b><span>km² (${fmt(Math.round(ha))} ha)</span></div>
        <div><b>${rep.perimKm == null ? "—" : fmt(Math.round(rep.perimKm))}</b><span>${rep.perimKm == null ? "perímetro (no aplica: unión de bandas)" : "km de perímetro"}</span></div>
        <div><b>${altTxt}</b><span>gradiente DEM</span></div>
        <div><b>${fmt(rep.gpsLocalities)}</b><span>localidades GPS</span></div>
      </div>
      <h4>Estados</h4>
      ${rep.states.length ? `<ul class="ana-list">${rep.states.map((s) => `<li><span>${esc(STATES[s.s] || s.s)}</span><span>${fmt(Math.round(s.pct * 10) / 10)} % del área${rep.fullStates.includes(s.s) ? ` · <b class="tag-full">estado cubierto (${fmt(Math.round(s.cov))} %)</b>` : ` · cubre ${fmt(Math.round(s.cov * 10) / 10)} % del estado`}</span></li>`).join("")}</ul>` : `<p class="muted">El área no se cruza con ningún estado de la capa de referencia.</p>`}
      ${rep.ups.length ? `<h4>Unidades de paisaje</h4><ul class="ana-list">${rep.ups.slice(0, 12).map((u) => `<li><span>${esc(u.name)}${u.region ? ` <small class="muted">(${esc(u.region)})</small>` : ""}</span><span>${fmt(Math.round(u.pct * 10) / 10)} %</span></li>`).join("")}</ul>` : ""}
      ${rep.ecos.list.length ? `<h4>Formaciones vegetales <small class="muted">(estimación con ${fmt(rep.ecos.n)} puntos de muestreo)</small></h4><ul class="ana-list">${rep.ecos.list.map((e) => { const c = ecoCat.get(e.name); return `<li><span>${c ? `<span class="sw" style="background:${CONS[c.cat]?.color}"></span>` : `<span class="sw" style="background:#cfcfc6"></span>`}${esc(e.name)}${c ? ` <small class="muted">${esc(c.cat)}</small>` : ""}</span><span>${fmt(Math.round(e.pct * 10) / 10)} %</span></li>`; }).join("")}</ul>` : ""}
    `, { info: "Superficie y perímetro geodésicos (turf). Estados y unidades de paisaje por intersección exacta con las bandas altitudinales; formaciones vegetales por muestreo regular." });

    html += cropWidget();

    const works = rep.works;
    const dis = S.area.opts.disabledWorks;
    const tag = { rega: ["Área de estudio en el polígono", "tag-rega"], regt: ["Obra territorial", "tag-regt"], rev: ["Revisión taxonómica (opcional)", "tag-rev"] };
    html += widget(`Bibliografía regional aplicable (${works.length - [...dis].filter((d) => works.some((w) => w.id === d)).length} de ${works.length} activas)`, works.length ? `
      <div class="ana-bib-tools"><button type="button" class="link" data-bib="all">Activar todas</button> · <button type="button" class="link" data-bib="none">Desactivar todas</button></div>
      <ul class="ana-bib">${works.map((w) => `<li class="${dis.has(w.id) ? "off" : ""}"><label>
        <input type="checkbox" data-work="${esc(w.id)}" ${dis.has(w.id) ? "" : "checked"}/>
        <div><p><span class="tag ${tag[w.type][1]}">${tag[w.type][0]}</span> <strong>${esc(w.meta.cita_corta)}</strong> · ${fmt(w.ids.length)} spp.${w.fullyCovered ? ' · <b class="tag-full">área de estudio totalmente incluida</b>' : ""}</p>
        <p class="small">${esc(w.meta.cita_completa)}</p><p class="small muted">${esc(w.reason)}</p></div></label></li>`).join("")}</ul>` : `<p class="muted">Ninguna obra regional indexada se aplica a esta área.</p>`);
    html += widget("Metodología", methodHTML());
    return html;
  }

  // Recorte altitudinal del área (bandas de 200 m del DEM). Las opciones se limitan
  // al rango altitudinal real del área SIN recortar.
  function cropWidget() {
    const inp = S.area.input, crop = S.area.report.crop;
    if (!inp) return "";
    const [d0, d1] = inp.dem;
    const edges = [];
    for (let v = Math.floor(d0 / ALT_BAND_M) * ALT_BAND_M; v <= Math.min(d1, 4600); v += ALT_BAND_M) edges.push(v);
    const top = d1 >= 5000;   // banda superior abierta (4.600 m o más)
    const lo = crop ? crop.lo : d0, hi = crop ? crop.hi : (top ? Infinity : d1);
    const loOpts = edges.filter((v) => v < (top ? Infinity : d1)).map((v) => `<option value="${v}" ${v === lo ? "selected" : ""}>${fmt(v)}</option>`).join("");
    const hiOpts = edges.filter((v) => v > d0).map((v) => `<option value="${v}" ${v === hi ? "selected" : ""}>${fmt(v)}</option>`).join("")
      + (top ? `<option value="" ${!isFinite(hi) ? "selected" : ""}>sin límite (4.600+)</option>` : "");
    return widget("Recorte altitudinal", `
      <div class="crop-row"><label>Desde <select id="crop-lo">${loOpts}</select></label> <label>hasta <select id="crop-hi">${hiOpts}</select> m</label>
        <button type="button" class="btn-ghost" id="crop-apply">Aplicar</button>${crop ? ` <button type="button" class="link" id="crop-clear">Quitar recorte</button>` : ""}</div>
      ${crop ? `<p class="small"><b>Recorte activo:</b> ${fmt(crop.lo)}–${isFinite(crop.hi) ? fmt(crop.hi) : "4.600+"} m · ${fmt(Math.round(S.area.report.areaM2 / 1e4))} ha de ${fmt(Math.round(crop.fullAreaM2 / 1e4))} ha.</p>` : ""}
      <p class="small muted">El área se reduce a las bandas de ${ALT_BAND_M} m del modelo digital de elevación dentro del rango; los GPS, las obras y las formaciones se recalculan sobre esa superficie. Con recorte, ningún estado cuenta como cubierto por completo: las especies del Nuevo Catálogo de la Flora Vascular de Venezuela de esos estados se evalúan como potenciales, salvo que tengan otra evidencia en el área.</p>`);
  }

  function rerunCrop(altRange) {
    const i = S.area.input;
    run(i.feature, { name: i.name, source: i.source, note: i.note, fixedState: i.fixedState, components: i.components, altRange, input: i });
  }

  function bindReport(panel) {
    $("#crop-apply", panel)?.addEventListener("click", () => {
      const lo = Number($("#crop-lo", panel).value), hiV = $("#crop-hi", panel).value;
      const hi = hiV === "" ? null : Number(hiV);
      if (hi != null && hi <= lo) { toast("El límite superior debe ser mayor que el inferior."); return; }
      const [d0, d1] = S.area.input.dem;
      const whole = lo <= d0 && (hi == null || hi >= d1);
      rerunCrop(whole ? null : [lo, hi]);
    });
    $("#crop-clear", panel)?.addEventListener("click", () => rerunCrop(null));
    $$("[data-work]", panel).forEach((c) => c.addEventListener("change", () => {
      if (c.checked) S.area.opts.disabledWorks.delete(c.dataset.work); else S.area.opts.disabledWorks.add(c.dataset.work);
      ctx.selectArea(S.area, { keepSel: true, fly: false });
    }));
    $$("[data-bib]", panel).forEach((b) => b.addEventListener("click", () => {
      S.area.opts.disabledWorks = b.dataset.bib === "all" ? new Set() : new Set(S.area.report.works.map((w) => w.id));
      ctx.selectArea(S.area, { keepSel: true, fly: false });
    }));
    $("#ana-dl-geo", panel)?.addEventListener("click", () => {
      const blob = new Blob([JSON.stringify({ type: "FeatureCollection", features: [{ ...S.area.geom, properties: { nombre: S.area.name } }] })], { type: "application/geo+json" });
      const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `${slug(S.area.name)}.geojson`; a.click();
    });
    $("#ana-print", panel)?.addEventListener("click", () => window.print());
    $("#ana-detail", panel)?.addEventListener("click", () => runFromLayerArea(S.area));
  }

  // Indicadores y lectura del informe, en lenguaje llano y citando cada fuente.
  // Todo se cuenta sobre S.evMap restringido a las especies filtradas: las cifras
  // coinciden con las barras de evidencia, los filtros del listado y el CSV.
  function kpiNarrative() {
    const rep = S.area.report;
    const recs = [...S.evMap].filter(([id, r]) => r.keys.size && S.filteredIds.has(id));
    const withKeys = (ks) => recs.filter(([, r]) => ks.some((k) => r.keys.has(k)));
    const nKey = (k) => recs.reduce((a, [, r]) => a + (r.keys.has(k) ? 1 : 0), 0);
    const cls = new Map(recs.map(([id, r]) => [id, presenceClass(r)]));
    const inCls = (l, cs) => l.filter(([id]) => cs.includes(cls.get(id)));
    const sp = (id) => DB.byId.get(id);
    const nEnd = (l) => l.filter(([id]) => sp(id).bio === 0).length;
    const nThr = (l) => l.filter(([id]) => sp(id).lrThreat || sp(id).iuThreat).length;
    const works = rep.works.filter((w) => !S.area.opts.disabledWorks.has(w.id));
    const wLocal = works.filter((w) => w.type === "rega"), wTerr = works.filter((w) => w.type !== "rega");
    const cite = (w) => esc(w.meta.cita_corta);
    const stName = (s) => esc(STATES[s] || s);
    const full = rep.fullStates.map(stName);
    const altTxt = `entre ${fmt(rep.demMin)} y ${rep.demMax >= 4600 ? "más de 4.600" : fmt(rep.demMax)} m`;
    const statesTxt = rep.states.map((s) => `${stName(s.s)} (${fmt(Math.round(s.pct))} % del área)`).join(", ");
    const gps = withKeys(["gg", "gp"]), bibLocal = withKeys(["rega"]), bibTerr = withKeys(["regt", "rev"]);
    const pj = rep.proj || { states: [], byState: {}, ids: new Set() };
    const projF = [...pj.ids].filter((id) => S.filteredIds.has(id));
    const projBy = (c) => projF.filter((id) => S.evMap.get(id) && presenceClass(S.evMap.get(id)) === c).length;
    const nPot = nKey("pot");

    // Subtítulos específicos de algunas tarjetas (el resto: desglose por clave)
    const extra = {
      gps: `${fmt(rep.gpsLocalities)} localidades con coordenadas`,
      catalogo: full.length ? `el área cubre todo ${full.join(", ")}` : rep.crop ? "no aplica: el área tiene recorte altitudinal" : "el área no cubre ningún estado completo",
      potencial: pj.states.length ? `de ${fmt(projF.length)} que el Catálogo registra en el estado a esta altitud` : "no aplica",
    };
    const card = (c, v, l, sub) => `<div class="kpi-card" style="--c:${c}"><b>${fmt(v)}</b><span>${l}</span>${sub ? `<small>${sub}</small>` : ""}</div>`;
    const summary = AREA_SUMMARY.map((c) => {
      const l = withKeys(c.keys);
      if (!l.length && !["gps", "catalogo", "potencial"].includes(c.id)) return "";
      const parts = c.keys.length > 1 ? c.keys.map((k) => [k, nKey(k)]).filter(([, n]) => n).map(([k, n]) => `${esc(evidenceDef(k).short)}: ${fmt(n)}`) : [];
      return card(c.color, l.length, esc(c.label), [extra[c.id], parts.join(" · ")].filter(Boolean).join(" · "));
    }).join("");
    const dirL = inCls(recs, ["area"]), terL = inCls(recs, ["territorio"]), weakL = inCls(recs, ["dudoso", "potencial"]);
    const split = (f) => `${fmt(f(dirL))} documentadas en el área · ${fmt(f(terL))} solo en obras del estado · ${fmt(f(weakL))} solo potenciales o dudosas`;
    const cards = `<div class="kpi-cards">${summary}
      ${card("#c8553d", nEnd(recs), "Especies endémicas de Venezuela", split(nEnd))}
      ${card("#d81e05", nThr(recs), `Especies amenazadas (${refName("libroRojo")}, o Lista Roja de la UICN)`, split(nThr))}
    </div>
    <p class="small muted">Todas las cifras son números de especies de plantas vasculares (helechos, gimnospermas y plantas con flor). Una misma especie puede aparecer en varias tarjetas; dentro de cada tarjeta se cuenta una sola vez.</p>`;

    const parts = [];
    parts.push(`<p><strong>Dónde está el área.</strong> Ocupa ${fmt(Math.round(rep.areaM2 / 1e4))} ha en ${statesTxt || "una zona sin estado asignado"}${rep.ups[0] ? `, sobre todo en la unidad de paisaje ${esc(rep.ups[0].name)}` : ""}. Su altitud está ${altTxt} (${esc(CITAS.dem)}).${rep.crop ? ` El área se ha recortado a ${fmt(rep.crop.lo)}–${isFinite(rep.crop.hi) ? fmt(rep.crop.hi) : "4.600+"} m (${fmt(Math.round(rep.crop.fullAreaM2 / 1e4))} ha sin recortar).` : ""}</p>`);
    parts.push(`<p><strong>Plantas registradas dentro del área.</strong> ${gps.length ? `${fmt(gps.length)} especies tienen al menos un espécimen de herbario u observación con coordenadas que caen dentro del área (${esc(CITAS.gps)}). Es la evidencia más directa de presencia.` : "No hay especímenes con coordenadas dentro del área en GBIF ni en PteridoPortal."}</p>`);
    if (wLocal.length) parts.push(`<p><strong>Plantas citadas en estudios de esta zona.</strong> ${fmt(bibLocal.length)} especies aparecen en ${wLocal.length === 1 ? "el inventario" : "los inventarios"} ${wLocal.map(cite).join("; ")}, cuya zona de estudio se cruza con el área.</p>`);
    if (wTerr.length) parts.push(`<p><strong>Plantas citadas en obras de todo el estado.</strong> ${fmt(bibTerr.length)} especies aparecen en ${wTerr.map(cite).join("; ")}. Estas obras no tienen un polígono de estudio en nuestros datos: documentan la especie en el estado o la región, no necesariamente en esta área. Por eso no se cuentan como presencia dentro del área, pero tampoco como potenciales.</p>`);
    if (full.length) {
      const nCat = nKey("cat"), nHerb = withKeys(["hg", "hp"]).length, nQ = nKey("catQ"), nRes = nKey("res");
      parts.push(`<p><strong>Estados completos.</strong> Como el área cubre todo ${full.join(", ")}, se incorporan sus registros estatales, cada uno por separado: ${fmt(nCat)} especies según el ${esc(CITAS.catalogoCorta)} y ${fmt(nHerb)} con especímenes de herbario en ese estado (GBIF, PteridoPortal)${nQ ? `; además, ${fmt(nQ)} con registro dudoso («?») en el Catálogo, que no se cuenta como presencia` : ""}${nRes ? `; y ${fmt(nRes)} con el estado en la distribución consolidada sin fuente desagregada (auditoría)` : ""}.</p>`);
    }
    if (pj.states.length) {
      const byS = pj.states.map((s) => `${stName(s)}: ${fmt([...pj.byState[s]].filter((id) => S.filteredIds.has(id)).length)}`).join("; ");
      parts.push(`<p><strong>Proyección según el Nuevo Catálogo de la Flora Vascular de Venezuela.</strong> El área cubre solo una parte de ${pj.states.map(stName).join(", ")}${rep.crop ? " (o está recortada por altitud)" : ""}, así que no podemos afirmar que todas las plantas de ese estado estén aquí. Según el ${esc(CITAS.catalogoCorta)}, <strong>${fmt(projF.length)} especies</strong> están registradas en ese estado con un rango de altitud que incluye la del área (${byS}). De ellas, <strong>${fmt(projBy("area"))}</strong> ya están documentadas dentro del área y <strong>${fmt(projBy("territorio"))}</strong> están citadas en obras del estado; las otras <strong>${fmt(nPot)} son potenciales</strong>: podrían estar aquí por estado y altitud, pero ninguna fuente las registra en el área.${pj.includeNoAlt ? " Se incluyen especies sin altitud en el Catálogo." : " No se cuentan las especies sin altitud en el Catálogo."}</p>`);
    }
    parts.push(`<p class="disclaimer"><strong>Cómo leerlo.</strong> «Registrada con GPS», «citada en estudios de esta zona» y los registros de un estado cubierto por completo indican presencia documentada en el área. «Obras de todo el estado» documentan la especie en el estado, no en el polígono. «Potenciales» no son presencia: sirven como lista de referencia para verificar en campo.</p>`);
    // Referencias citadas en esta lectura (fuentes principales + obras activas)
    const refKeys = ["catalogo", "gbif", "pterido", "provitaEstados", "libroRojo", "iucn"];
    const refList = [...refKeys.map((k) => refFull(k, DB.meta)), ...works.map((w) => w.meta.cita_completa)]
      .sort((a, b) => a.localeCompare(b, "es"));
    parts.push(`<h4 class="ref-h">Referencias</h4><ul class="ref-list">${refList.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>`);
    return widget("Indicadores del área", cards) + widget("Lectura e interpretación", `<div class="narrative">${parts.join("")}</div>`);
  }

  return { kpiNarrative, ensureLayers, showSelection, onDrawClick, onDrawDblClick, menuHTML, bindMenu, reportWidgets, bindReport, runFromLayerArea, isDrawing: () => draw.active };
}
