// =============================================================================
// Interfaz del analizador de áreas dentro de la vista Mapa:
//   menú «Analizar» (dibujar, subir archivo, selección rápida), herramienta de
//   dibujo, capas de selección/hallazgos y widgets del informe territorial.
// =============================================================================
import { STATES, CONS, CITAS, AREA_SUMMARY, COUNTED_KEYS, refFull, refName, refCite, refIn, consLabel } from "../config.js";
import { DB } from "../store.js";
import { analyzeSelection, selectionSummary, territoryCatalog, municipioNombre, getCeldas, TERRITORY_TYPES, citaPagina, readUploadedFile, normalizeUpload, FULL_COVER_PCT, ALT_BAND_M, BORDE_FORMACION_PCT } from "../analisis.js";
import { evidenceDef, presenceClass } from "../evidence.js";
import { altitudExtremos } from "../perfil.js";
import { $, $$, esc, fmt, widget, toast, downloadCSV, slug, ICONS, articuloPlural } from "../ui.js";

export function createAnalyzer(ctx) {
  // ctx: { S, selectArea, renderPanel, renderMenu }
  const S = ctx.S;
  const draw = { active: false, pts: [] };

  // ---------------------------------------------------------------- capas
  // MapLibre no admite capas nuevas hasta que el estilo termina de cargar (S.mapReady). Si el lector
  // abre «Analizar», sube un polígono o empieza a dibujar antes, la acción se aplaza hasta entonces.
  let estiloListo = false;
  S.mapReady?.then(() => { estiloListo = true; });
  /** Crea las capas del analizador; false si el mapa aún no está listo (aplazar la acción). */
  function ensureLayers() {
    const m = S.map;
    if (!m || !estiloListo) return false;
    if (m.getSource("ana-sel")) return true;
    const empty = { type: "FeatureCollection", features: [] };
    m.addSource("ana-sel", { type: "geojson", data: empty });
    m.addSource("ana-hits", { type: "geojson", data: empty });
    m.addSource("ana-draw", { type: "geojson", data: empty });
    m.addSource("ana-zona", { type: "geojson", data: empty });   // zona en preparación (antes de analizar)
    m.addLayer({ id: "ana-zona-fill", type: "fill", source: "ana-zona", paint: { "fill-color": "#97bd3d", "fill-opacity": 0.22 } });
    m.addLayer({ id: "ana-zona-line", type: "line", source: "ana-zona", paint: { "line-color": "#3e5f12", "line-width": 2.6 } });
    m.addLayer({ id: "ana-sel-fill", type: "fill", source: "ana-sel", paint: { "fill-color": "#f2c94c", "fill-opacity": 0.12 } });
    m.addLayer({ id: "ana-sel-line", type: "line", source: "ana-sel", paint: { "line-color": "#111", "line-width": 2.4, "line-dasharray": [3, 1.5] } });
    m.addLayer({ id: "ana-hits", type: "circle", source: "ana-hits", paint: { "circle-radius": 3.6, "circle-color": ["match", ["get", "src"], "P", "#138a72", "#e8590c"], "circle-stroke-color": "#fff", "circle-stroke-width": 0.8 } });
    m.addLayer({ id: "ana-draw-fill", type: "fill", source: "ana-draw", filter: ["==", ["geometry-type"], "Polygon"], paint: { "fill-color": "#97bd3d", "fill-opacity": 0.2 } });
    m.addLayer({ id: "ana-draw-line", type: "line", source: "ana-draw", filter: ["!=", ["geometry-type"], "Point"], paint: { "line-color": "#3e5f12", "line-width": 2 } });
    m.addLayer({ id: "ana-draw-pt", type: "circle", source: "ana-draw", filter: ["==", ["geometry-type"], "Point"], paint: { "circle-radius": 5, "circle-color": "#fff", "circle-stroke-color": "#3e5f12", "circle-stroke-width": 2 } });
    return true;
  }

  function raise() {
    for (const id of ["ana-zona-fill", "ana-zona-line", "ana-sel-fill", "ana-sel-line", "ana-hits", "ana-draw-fill", "ana-draw-line", "ana-draw-pt"]) if (S.map.getLayer(id)) S.map.moveLayer(id);
  }

  function showSelection(area) {
    if (!ensureLayers()) { S.mapReady?.then(() => showSelection(S.area)); return; }
    const isCustom = area && area.type === "custom";
    S.map.getSource("ana-sel").setData({ type: "FeatureCollection", features: isCustom ? [area.geom] : [] });
    S.map.getSource("ana-hits").setData({ type: "FeatureCollection", features: isCustom ? area.report.hitFeatures : [] });
    raise();
  }

  // Zona en preparación: lo que se ha añadido (polígonos dibujados o subidos y estados) queda
  // marcado en el mapa hasta que se analiza o se quita, para que se vea qué se va a analizar.
  function showDraft() {
    if (!S.map) return;
    if (!ensureLayers()) { S.mapReady?.then(showDraft); return; }
    const feats = [];
    for (const it of S.zona?.items || []) {
      if (it.geom) feats.push(it.geom);
      else if (it.tipo === "estado") {
        const f = S.geo?.estados?.features?.find((x) => x.properties.id === it.id);
        if (f) feats.push(f);
      }
    }
    S.map.getSource("ana-zona").setData({ type: "FeatureCollection", features: feats });
    raise();
  }
  function clearDraft() { if (S.map?.getSource("ana-zona")) S.map.getSource("ana-zona").setData({ type: "FeatureCollection", features: [] }); }

  // Con la zona en preparación y el menú abierto, un clic en el mapa no cambia el panel (antes
  // seleccionaba el estado bajo el cursor y parecía que el análisis «marcaba un solo estado»).
  function onZoneClick() {
    if (draw.active || S.menu !== "analizar" || !S.zona?.items.length) return false;
    toast("La zona está marcada en el mapa. Pulsa «Analizar esta zona» (abajo en el menú) o añade más territorios.", 5000);
    return true;
  }

  // ---------------------------------------------------------------- dibujo
  function drawData() {
    const f = draw.pts.map((c) => ({ type: "Feature", properties: {}, geometry: { type: "Point", coordinates: c } }));
    if (draw.pts.length >= 2) f.push({ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: draw.pts } });
    if (draw.pts.length >= 3) f.push({ type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: [[...draw.pts, draw.pts[0]]] } });
    S.map.getSource("ana-draw").setData({ type: "FeatureCollection", features: f });
  }

  function startDraw() {
    if (!ensureLayers()) { toast("El mapa aún está cargando: podrás dibujar en cuanto termine."); S.mapReady?.then(startDraw); return; }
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
    const n = draft().items.filter((x) => x.tipo === "poligono").length + 1;
    addItem({ tipo: "poligono", id: `dib${Date.now()}`, nombre: `Polígono dibujado ${n}`, geom: feat });
  }

  // ---------------------------------------------------------------- selección
  // Borrador de la zona a analizar: territorios combinables + recortes opcionales.
  //   S.zona = { items: [{tipo, id, nombre, geom?}], alt: [lo, hi] | null, formaciones: [idx] | null }
  const draft = () => (S.zona ||= { items: [], alt: null, formaciones: null });
  const itemKey = (it) => `${it.tipo}:${it.id}`;
  let catalog = null, summaryCache = { key: "", val: null };

  function openMenu() { S.menu = "analizar"; ctx.renderMenu(); }
  function addItem(it) {
    const z = draft();
    if (z.items.some((x) => itemKey(x) === itemKey(it))) { openMenu(); return; }
    z.items.push(it); z.alt = null; z.formaciones = null;   // cambia la zona: se reinician los recortes
    openMenu();
  }
  function removeItem(key) {
    const z = draft();
    z.items = z.items.filter((x) => itemKey(x) !== key); z.alt = null; z.formaciones = null;
    openMenu();
  }
  async function summary() {
    const z = draft();
    const key = z.items.map(itemKey).join("|");
    if (summaryCache.key !== key) summaryCache = { key, val: z.items.length ? await selectionSummary(z.items) : null };
    return summaryCache.val;
  }
  const zoneName = (items) => (items.length === 1 ? items[0].nombre : `${items.slice(0, 2).map((x) => x.nombre).join(" + ")}${items.length > 2 ? ` y ${items.length - 2} más` : ""}`);

  // ---------------------------------------------------------------- ejecutar
  async function run(zona = draft()) {
    S.menu = null; ctx.renderMenu();
    clearDraft();   // el área analizada pasa a la capa de selección (contorno discontinuo)
    const panel = $("#data-panel");
    panel.innerHTML = `<div class="panel-loading"><div class="spinner"></div><p id="ana-progress">Preparando el análisis…</p></div>`;
    const tok = S.token;
    try {
      const sel = { items: zona.items.map((x) => ({ ...x })), recorte: { alt: zona.alt, formaciones: zona.formaciones } };
      const report = await analyzeSelection(sel, { onProgress: (m) => { const el = $("#ana-progress"); if (el) el.textContent = m; } });
      if (tok !== S.token) return;
      const revs = new Set(report.works.filter((w) => w.type === "rev").map((w) => w.id));
      const notes = [];
      if (report.outsideM2 > 1e6) notes.push(`${fmt(Math.round(report.outsideM2 / 1e6))} km² de la zona quedan fuera de la capa de estados de referencia (mar, otro país, Guayana Esequiba o límites que no coinciden entre las dos capas): allí solo se cuentan los GPS y las obras con polígono.`);
      if (zona.items.some((x) => x.tipo === "anp" && x.envolvente)) notes.push("Incluye un polígono envolvente de la capa de áreas protegidas: puede abarcar terreno fuera del límite legal, que sigue una cota.");
      for (const b of report.crop?.bordes || []) notes.push(`Altitud de la formación: ${bordeCorto(b)}.`);
      if (report.overlap) notes.push("Algunos territorios elegidos se solapan entre sí: en esa parte la superficie se calcula sin contarla dos veces, de forma aproximada.");
      // Resumen de la selección: se reutiliza el ya calculado para el menú si es la misma (auditoría H16)
      const selKey = sel.items.map(itemKey).join("|");
      const all = (summaryCache.key === selKey && summaryCache.val ? summaryCache.val : await selectionSummary(sel.items)).formaciones;
      const kept = zona.formaciones ? new Set(zona.formaciones) : null;
      const formFuera = kept ? all.filter((f) => !kept.has(f.idx)).map((f) => f.name) : [];
      // El nombre lleva el recorte de altitud, si lo hay («Venezuela · 2.000–3.000 m»)
      const altNom = zona.alt ? ` · ${fmt(zona.alt[0] ?? 0)}–${zona.alt[1] == null ? "más" : fmt(zona.alt[1])} m` : "";
      const area = { type: "custom", id: "custom", name: zoneName(zona.items) + altNom, formFuera, source: "zona", note: notes.join(" "), geom: report.feature, report, zona: { ...zona, items: [...zona.items] }, opts: { disabledWorks: revs, includeNoAlt: S.includeNoAlt || false } };
      await ctx.selectArea(area);
    } catch (err) {
      console.error(err);
      panel.innerHTML = `<div class="panel-pad"><div class="alert">No se pudo analizar la zona: ${esc(err.message)}</div><p><button type="button" class="btn-ghost" id="ana-back">Volver a elegir la zona</button></p></div>`;
      $("#ana-back", panel)?.addEventListener("click", openMenu);
    }
  }

  async function addFile(file) {
    try {
      const { feature, note } = await readUploadedFile(file);
      if (note) toast(note, 6000);
      addItem({ tipo: "poligono", id: `arch${Date.now()}`, nombre: file.name.replace(/\.[^.]+$/, ""), geom: feature });
    } catch (err) { toast(err.message, 6000); }
  }

  // Clic en un polígono de una capa → «Analizar en detalle»: zona = ese territorio.
  async function runFromLayerArea(area) {
    const C = (await getCeldas()).C;
    let it = null;
    if (area.type === "estado") it = { tipo: "estado", id: area.id, nombre: STATES[area.id] || area.name };
    else if (area.type === "anp") it = { tipo: "anp", id: String(area.id), nombre: area.name, envolvente: area.props?.poligonal === "area envolvente" };
    else if (area.type === "cuencas") it = { tipo: "cuencas", id: String(area.id), nombre: `Cuenca ${area.name}` };
    else if (area.type === "municipios") it = { tipo: "municipio", id: area.props.id, nombre: municipioNombre(area.props, STATES) };
    else if (area.type === "ecosistemas") { const k = C.formaciones.indexOf(area.name); if (k >= 0) it = { tipo: "formacion", id: String(k), nombre: area.name }; }
    else if (area.type === "paisajes") it = { tipo: "up", id: area.props?.unidad || area.name, nombre: (area.props?.unidad || area.name).replace(/\u00ad/g, "") };
    if (!it && area.geom) {
      try { it = { tipo: "poligono", id: `capa${area.type}${area.id}`, nombre: area.name, geom: normalizeUpload({ type: "Feature", properties: {}, geometry: area.geom }).feature }; } catch (err) { toast(err.message); return; }
    }
    if (!it) return;
    S.zona = { items: [it], alt: null, formaciones: null };
    run(S.zona);
  }

  // Zona desde el enlace de la página (#/mapa?zona=estado:LA|anp:62&alt=0-3000&fv=5,10)
  async function runFromQuery(q) {
    catalog = catalog || await territoryCatalog(STATES);
    const items = String(q.zona).split("|").map((k) => catalog.find((c) => `${c.tipo}:${c.id}` === k)).filter(Boolean).map((c) => ({ tipo: c.tipo, id: c.id, nombre: c.tipo === "cuencas" ? `Cuenca ${c.nombre}` : c.nombre }));
    if (!items.length) return;
    // alt = «mín-máx» en metros (cada lado puede faltar); fv = índices de formación. Un valor que no
    // tenga esa forma se ignora, en vez de analizar con NaN (auditoría H2, 2026-12-12).
    const mAlt = /^(\d*)-(\d*)$/.exec(String(q.alt || ""));
    const alt = mAlt && (mAlt[1] || mAlt[2]) ? [mAlt[1] === "" ? null : Number(mAlt[1]), mAlt[2] === "" ? null : Number(mAlt[2])] : null;
    const fv = String(q.fv || "").split(",").filter((v) => /^\d+$/.test(v)).map(Number);
    S.zona = { items, alt, formaciones: fv.length ? fv : null };
    run(S.zona);
  }
  // Parámetros del enlace para una zona sin polígonos dibujados (reproducible y compartible)
  function zoneQuery(area) {
    const z = area?.zona;
    if (!z || z.items.some((x) => x.tipo === "poligono")) return {};
    return { zona: z.items.map(itemKey).join("|"), alt: z.alt ? `${z.alt[0] ?? ""}-${z.alt[1] ?? ""}` : "", fv: z.formaciones ? z.formaciones.join(",") : "" };
  }

  // ---------------------------------------------------------------- menú
  const TIPO_ICON = { pais: "🇻🇪", estado: "🗺️", municipio: "📍", up: "⛰️", formacion: "🌿", anp: "🛡️", cuencas: "💧", poligono: "✏️" };
  async function menuHTML() {
    catalog = catalog || await territoryCatalog(STATES);
    const z = draft();
    const sum = await summary();
    const chips = z.items.map((it) => `<span class="ter-chip" title="${esc(TERRITORY_TYPES[it.tipo].label)}">${TIPO_ICON[it.tipo]} ${esc(it.nombre)}<button type="button" data-rm="${esc(itemKey(it))}" aria-label="Quitar ${esc(it.nombre)}">✕</button></span>`).join("");
    return `<header><h3>Analizar una zona</h3><button type="button" class="icon-btn" data-close aria-label="Cerrar el menú">${ICONS.close}</button></header>
      <div class="ana-menu">
        <section class="ana-step">
          <h4><span class="step-n">1</span> ¿Qué zona quieres analizar?</h4>
          <div class="ter-search"><input type="search" id="ter-q" placeholder="Busca un estado, municipio, parque, cuenca, formación…" autocomplete="off" aria-label="Buscar territorio"/><div class="ter-sug" id="ter-sug" hidden></div></div>
          ${z.items.length ? `<div class="ter-chips">${chips}</div><p class="small muted">Puedes añadir más: todo lo elegido se analiza junto, como una sola zona.</p>` : `<p class="small muted">Puedes elegir varios (por ejemplo, un estado y un parque nacional): se analizan juntos, como una sola zona.</p>`}
          <div class="ter-alt"><span class="small muted">o bien</span>
            <button type="button" class="btn-ghost" id="ana-draw">${ICONS.polygon} Dibujar en el mapa</button>
            <label class="btn-ghost" id="ana-drop">${ICONS.upload} Subir archivo<input type="file" id="ana-file" accept=".kml,.kmz,.geojson,.json,.gpx,.zip" hidden /></label></div>
          <p class="small muted">Archivos: .kml, .kmz, .geojson, .gpx o shapefile en .zip (coordenadas WGS84).</p>
        </section>
        ${sum ? refineHTML(z, sum) : ""}
        <div class="ana-go-bar">
          ${z.items.length ? `<p class="small">Zona: <b>${esc(zoneName(z.items))}</b>${sum ? ` · ${fmt(Math.round(sum.areaM2 / 1e6))} km²` : ""} <span class="muted">(marcada en el mapa)</span></p>` : ""}
          <button type="button" class="btn-primary block" id="ana-go" ${z.items.length ? "" : "disabled"}>Analizar esta zona</button>
        </div>
        <details class="method"><summary>Opciones avanzadas y método</summary>
          <label class="chk"><input type="checkbox" id="ana-noalt" ${S.includeNoAlt ? "checked" : ""}/> Incluir en «potencial» las especies sin altitud (ni del Catálogo ni de respaldo)</label>
          ${methodHTML()}</details>
      </div>`;
  }

  // Paso 2: recortes opcionales, adaptados a la zona elegida
  function refineHTML(z, sum) {
    const [d0, d1] = sum.alt || [0, 5000];
    const top = d1 >= 5000, maxV = top ? 4800 : d1;   // 4.800 = última franja: hasta la cumbre de la zona
    const real = altitudExtremos(sum.altitud);
    const lo = z.alt?.[0] ?? d0, hi = z.alt ? (z.alt[1] == null ? maxV : z.alt[1]) : maxV;
    const lab = (v) => (top && v >= 4800 ? `${real.hi} m` : `${fmt(v)} m`);
    const sel = z.formaciones ? new Set(z.formaciones) : null;
    const forms = sum.formaciones;
    return `<section class="ana-step">
      <h4><span class="step-n">2</span> Afinar <span class="muted small">(opcional)</span></h4>
      <p class="small">Zona elegida: <b>${fmt(Math.round(sum.areaM2 / 1e6))} km²</b>, de ${real.lo} a ${real.hi} m de altitud.</p>
      <div class="alt-range" data-min="${d0}" data-max="${maxV}" data-cumbre="${real.hi}">
        <p class="alt-range-val"><b>Altitud:</b> <span id="alt-txt">${lo <= d0 && hi >= maxV ? "toda la zona" : `de ${lab(lo)} a ${lab(hi)}`}</span></p>
        <div class="dual">
          <div class="dual-track"><div class="dual-fill" style="left:${((lo - d0) / (maxV - d0 || 1)) * 100}%;right:${100 - ((hi - d0) / (maxV - d0 || 1)) * 100}%"></div></div>
          <input type="range" id="alt-lo" min="${d0}" max="${maxV}" step="${ALT_BAND_M}" value="${lo}" aria-label="Altitud mínima"/>
          <input type="range" id="alt-hi" min="${d0}" max="${maxV}" step="${ALT_BAND_M}" value="${hi}" aria-label="Altitud máxima"/>
        </div>
        <div class="dual-ends"><span>${fmt(d0)} m</span><span>${top ? real.hi : fmt(d1)} m</span></div>
      </div>
      ${forms.length > 1 ? `<div class="form-pick">
        <p class="small"><b>Formaciones vegetales</b> de la zona <span class="muted">(desmarca las que no quieras incluir)</span> · <button type="button" class="link" data-fv="all">todas</button> · <button type="button" class="link" data-fv="none">ninguna</button></p>
        <ul class="form-list">${forms.map((f) => `<li><label><input type="checkbox" data-fv-i="${f.idx}" ${!sel || sel.has(f.idx) ? "checked" : ""}/> <span>${esc(f.name)}</span> <small class="muted">${fmt(Math.round(f.areaM2 / 1e6))} km² · ${fmt(Math.round(f.pct))} %</small></label></li>`).join("")}</ul>
      </div>` : forms.length === 1 ? `<p class="small">Formación vegetal: ${esc(forms[0].name)}.</p>` : ""}
      <p class="small muted">Si acotas la altitud o quitas formaciones, solo se analiza esa parte de la zona (${refCite("ecosistemas")}; altitud en bandas de ${ALT_BAND_M} m).</p>
    </section>`;
  }

  function bindMenu(menu) {
    const z = draft();
    showDraft();
    menu.querySelector("[data-close]").addEventListener("click", () => { S.menu = null; ctx.renderMenu(); });
    $("#ana-draw", menu).addEventListener("click", () => { S.menu = null; ctx.renderMenu(); startDraw(); });
    const fi = $("#ana-file", menu), dz = $("#ana-drop", menu);
    fi.addEventListener("change", () => { if (fi.files[0]) addFile(fi.files[0]); });
    dz.addEventListener("dragover", (e) => { e.preventDefault(); dz.classList.add("over"); });
    dz.addEventListener("dragleave", () => dz.classList.remove("over"));
    dz.addEventListener("drop", (e) => { e.preventDefault(); dz.classList.remove("over"); if (e.dataTransfer.files[0]) addFile(e.dataTransfer.files[0]); });
    $$("[data-rm]", menu).forEach((b) => b.addEventListener("click", () => removeItem(b.dataset.rm)));
    $("#ana-go", menu)?.addEventListener("click", () => z.items.length && run(z));
    $("#ana-noalt", menu).addEventListener("change", (e) => {
      S.includeNoAlt = e.target.checked;
      if (S.area.type === "custom") { S.area.opts.includeNoAlt = S.includeNoAlt; ctx.selectArea(S.area, { keepSel: true, fly: false }); }
    });
    // Buscador de territorios
    const q = $("#ter-q", menu), box = $("#ter-sug", menu);
    let hits = [], cur = -1;
    const nq = (t) => String(t).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
    const paint = () => {
      box.hidden = !hits.length;
      box.innerHTML = hits.map((c, i) => `<button type="button" class="${i === cur ? "sel" : ""}" data-i="${i}">${TIPO_ICON[c.tipo]} <span>${esc(c.nombre)}</span><small>${esc(TERRITORY_TYPES[c.tipo].label)}${c.sub ? ` · ${esc(c.sub)}` : ""}</small></button>`).join("");
    };
    const pick = (c) => addItem({ tipo: c.tipo, id: c.id, nombre: c.tipo === "cuencas" ? `Cuenca ${c.nombre}` : c.nombre, envolvente: /envolvente/.test(c.sub || "") });
    q.addEventListener("input", () => {
      const t = nq(q.value.trim()); cur = -1;
      if (t.length < 2) { hits = []; paint(); return; }
      const taken = new Set(z.items.map(itemKey));
      hits = catalog.filter((c) => !taken.has(`${c.tipo}:${c.id}`) && nq(c.nombre).includes(t))
        .sort((a, b) => (nq(a.nombre).startsWith(t) ? 0 : 1) - (nq(b.nombre).startsWith(t) ? 0 : 1) || a.nombre.localeCompare(b.nombre, "es")).slice(0, 12);
      paint();
    });
    q.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") { cur = Math.min(hits.length - 1, cur + 1); paint(); e.preventDefault(); }
      if (e.key === "ArrowUp") { cur = Math.max(0, cur - 1); paint(); e.preventDefault(); }
      if (e.key === "Enter" && hits[cur >= 0 ? cur : 0]) { pick(hits[cur >= 0 ? cur : 0]); e.preventDefault(); }
    });
    box.addEventListener("click", (e) => { const b = e.target.closest("[data-i]"); if (b) pick(hits[Number(b.dataset.i)]); });
    if (!z.items.length) setTimeout(() => q.focus(), 50);
    // Deslizante doble de altitud
    const ar = $(".alt-range", menu);
    if (ar) {
      const d0 = Number(ar.dataset.min), maxV = Number(ar.dataset.max), lo = $("#alt-lo", menu), hi = $("#alt-hi", menu);
      const lab = (v) => (maxV === 4800 && v >= 4800 ? `${ar.dataset.cumbre} m` : `${fmt(v)} m`);
      const upd = (e) => {
        let a = Number(lo.value), b = Number(hi.value);
        if (a >= b) { if (e?.target === lo) a = b - ALT_BAND_M; else b = a + ALT_BAND_M; lo.value = a; hi.value = b; }
        $(".dual-fill", ar).style.left = `${((a - d0) / (maxV - d0 || 1)) * 100}%`;
        $(".dual-fill", ar).style.right = `${100 - ((b - d0) / (maxV - d0 || 1)) * 100}%`;
        const whole = a <= d0 && b >= maxV;
        $("#alt-txt", menu).textContent = whole ? "toda la zona" : `de ${lab(a)} a ${lab(b)}`;
        z.alt = whole ? null : [a, b >= maxV && maxV === 4800 ? null : b];
      };
      lo.addEventListener("input", upd); hi.addEventListener("input", upd);
    }
    // Formaciones vegetales
    const boxes = $$("[data-fv-i]", menu);
    const syncF = () => { const on = boxes.filter((b) => b.checked).map((b) => Number(b.dataset.fvI)); z.formaciones = on.length === boxes.length ? null : on; $("#ana-go", menu).disabled = !on.length; };
    boxes.forEach((b) => b.addEventListener("change", syncF));
    $$("[data-fv]", menu).forEach((b) => b.addEventListener("click", () => { boxes.forEach((x) => { x.checked = b.dataset.fv === "all"; }); syncF(); }));
  }

  function methodHTML() {
    return `<ol class="method-list">
      <li><b>La zona.</b> Lo que elijas (estados, municipios, unidades de paisaje, formaciones vegetales, áreas protegidas, cuencas o polígonos propios) se une en una sola zona. Internamente se divide en celdas de estado × unidad de paisaje × banda de ${ALT_BAND_M} m de altitud × formación vegetal, con su superficie exacta.</li>
      <li><b>Recortes (opcionales).</b> Altitud y formación vegetal reducen la zona a las celdas elegidas. Con un recorte, ningún estado cuenta como cubierto por completo.</li>
      <li><b>GPS dentro de la zona.</b> Ocurrencias de GBIF y PteridoPortal cuyas coordenadas caen dentro.</li>
      <li><b>Bibliografía regional.</b> Obras cuya área de estudio se cruza con la zona; obras sin polígono que cubren un estado de la zona con altitud compatible; y revisiones taxonómicas nacionales, desactivadas por defecto.</li>
      <li><b>Estado completo.</b> Si la zona cubre ≥ ${FULL_COVER_PCT} % de un estado y no hay recorte, se incorporan sus registros estatales: los del ${refName("catalogo")} y los de especímenes de herbario con estado declarado (GBIF, PteridoPortal).</li>
      <li><b>Potencial.</b> Si la zona cubre solo parte de un estado, se proyectan las especies que el Catálogo registra en ese estado con un rango de altitud compatible. Lo mismo con la bibliografía regional sin localidad en la zona. Solo quedan como potenciales las que no tienen ninguna otra evidencia en la zona. <i>Su presencia no está confirmada: pueden estar o no.</i></li>
    </ol>
    <p class="small muted">Altitud: bandas de ${ALT_BAND_M} m del modelo SRTM (${refIn("srtm")}). Formaciones vegetales: ${refName("ecosistemas")}; las superficies por formación son exactas (cruce de capas), no un muestreo.</p>`;
  }

  // ---------------------------------------------------------------- widgets
  function reportWidgets() {
    const rep = S.area.report;
    const ha = rep.areaM2 / 1e4, km2 = rep.areaM2 / 1e6;
    const altTxt = `${altitudExtremos(rep.altitud).lo}–${altitudExtremos(rep.altitud).hi} m`;
    const ecoCat = new Map((S.ecoFlora?.ecosistemas || []).map((e) => [e.name, e]));
    for (const [alias, canon] of Object.entries(S.ecoFlora?.meta.alias || {})) if (ecoCat.has(canon)) ecoCat.set(alias, ecoCat.get(canon));
    let html = zoneWidget();
    html += widget("Informe territorial", `
      <div class="kpi-row">
        <div><b>${fmt(Math.round(km2 * 100) / 100)}</b><span>km² (${fmt(Math.round(ha))} ha)</span></div>
        <div><b>${rep.perimKm == null ? "—" : fmt(Math.round(rep.perimKm))}</b><span>${rep.perimKm == null ? "perímetro (no aplica a zonas combinadas)" : "km de perímetro"}</span></div>
        <div><b>${altTxt}</b><span>rango de altitud</span></div>
        <div><b>${fmt(rep.gpsLocalities)}</b><span>localidades GPS</span></div>
      </div>
      <h4>Estados</h4>
      ${rep.states.length ? `<ul class="ana-list">${rep.states.map((s) => `<li><span>${esc(STATES[s.s] || s.s)}</span><span>${fmt(Math.round(s.pct * 10) / 10)} % de la zona${rep.fullStates.includes(s.s) ? ` · <b class="tag-full">estado cubierto (${fmt(Math.round(s.cov))} %)</b>` : ` · cubre ${fmt(Math.round(s.cov * 10) / 10)} % del estado`}</span></li>`).join("")}</ul>` : `<p class="muted">La zona no se cruza con ningún estado de la capa de referencia.</p>`}
      ${rep.ups.length ? `<h4>Unidades de paisaje</h4><ul class="ana-list">${rep.ups.slice(0, 12).map((u) => `<li><span>${esc(u.name)}${u.region ? ` <small class="muted">(${esc(u.region)})</small>` : ""}</span><span>${fmt(Math.round(u.pct * 10) / 10)} %</span></li>`).join("")}</ul>` : ""}
      ${rep.ecos.list.length ? `<h4>Formaciones vegetales</h4><ul class="ana-list">${rep.ecos.list.map((e) => { const c = ecoCat.get(e.name); return `<li><span>${c ? `<span class="sw" style="background:${CONS[c.cat]?.color}"></span>` : `<span class="sw" style="background:#cfcfc6"></span>`}${esc(e.name)}${c ? ` <small class="muted" title="${esc(consLabel(c.cat))} (${esc(refIn("ecoFichas"))}, ${/[–,]/.test(c.catPagina) ? "pp." : "p."} ${esc(c.catPagina)})">${esc(c.cat)}</small>` : ""}</span><span>${fmt(Math.round(e.areaM2 / 1e6))} km² · ${fmt(Math.round(e.pct * 10) / 10)} %</span></li>`; }).join("")}</ul>` : ""}
    `, { info: "Superficies geodésicas exactas, calculadas por celdas (estado × unidad de paisaje × banda de 200 m × formación vegetal). En polígonos dibujados o subidos, el cruce con las celdas usa su geometría simplificada (~300 m)." });

    const works = rep.works;
    const dis = S.area.opts.disabledWorks;
    const tag = { rega: ["Área de estudio en la zona", "tag-rega"], regt: ["Sin localidad: por estado", "tag-regt"], rev: ["Revisión taxonómica (opcional)", "tag-rev"] };
    const nSpp = (w) => w.type === "rega" && !w.potIds.length ? `${fmt(w.ids.length)} spp.`
      : w.type === "rega" ? `${fmt(w.ids.length)} spp. en el área · ${fmt(w.potIds.length)} spp. potenciales`
      : [w.ids.length ? `${fmt(w.ids.length)} spp. en estado completo (presencia)` : "", w.potIds.length ? `${fmt(w.potIds.length)} spp. potenciales (estado cubierto en parte)` : ""].filter(Boolean).join(" · ");
    html += widget(`Bibliografía regional aplicable (${works.length - [...dis].filter((d) => works.some((w) => w.id === d)).length} de ${works.length} activas)`, works.length ? `
      <div class="ana-bib-tools"><button type="button" class="link" data-bib="all">Activar todas</button> · <button type="button" class="link" data-bib="none">Desactivar todas</button></div>
      <ul class="ana-bib">${works.map((w) => `<li class="${dis.has(w.id) ? "off" : ""}"><label>
        <input type="checkbox" data-work="${esc(w.id)}" ${dis.has(w.id) ? "" : "checked"}/>
        <div><p><span class="tag ${tag[w.type][1]}">${tag[w.type][0]}</span> <strong>${esc(w.meta.cita_corta)}</strong> · ${nSpp(w)}${w.fullyCovered ? ' · <b class="tag-full">área de estudio totalmente incluida</b>' : ""}</p>
        <p class="small">${esc(w.meta.cita_completa)}</p><p class="small muted">${esc(w.reason)}</p></div></label></li>`).join("")}</ul>` : `<p class="muted">Ninguna obra regional indexada se aplica a esta zona.</p>`);
    html += widget("Metodología", methodHTML());
    return html;
  }

  // Resumen de la zona analizada (lo elegido + recortes) con acceso para modificarla
  function cropText(rep) {
    const c = rep.crop;
    if (!c) return "";
    const C = [];
    if (c.lo != null || c.hi != null) C.push(`altitud de ${fmt(c.lo ?? 0)} a ${c.hi == null || !isFinite(c.hi) ? altitudExtremos(rep.altitud).hi : fmt(c.hi)} m`);
    if (c.formaciones) {
      const dentro = S.area.report.ecos.list.map((e) => e.name), fuera = S.area.formFuera || [];
      C.push(fuera.length && fuera.length <= dentro.length
        ? `sin ${fuera.length === 1 ? "la formación" : "las formaciones"} ${fuera.join(", ")}`
        : `solo ${dentro.length === 1 ? "la formación" : "las formaciones"} ${dentro.join(", ")}`);
    }
    for (const b of c.bordes || []) C.push(bordeCorto(b));
    return C.join(" · ");
  }
  // Altitud de una formación (analisis.js → bordesFormacion). Texto plano: se escapa al usarlo.
  const citaPag = (b) => citaPagina(b.cita, b.pagina);
  const rangoTxt = (b) => b.hi == null ? `por encima de ${fmt(b.lo)} m` : `entre ${fmt(b.lo)} y ${fmt(b.hi)} m`;   // hi = null: sin techo
  function bordeCorto(b) {
    return `${b.name} ${rangoTxt(b)} (${b.modo === "bibliografia" ? `según ${citaPag(b)}` : "sin los bordes del mapa"})`;
  }
  // Explicación en lenguaje llano de lo que se deja fuera
  function bordeExplica(b, rep) {
    const nombre = b.name.toLowerCase();
    const km2 = fmt(Math.max(1, Math.round(b.omitidoM2 / 1e6)));
    const art = articuloPlural(b.name);   // «las sabanas abiertas», «los bosques nublados»
    // Con rango de la bibliografía, los tramos omitidos se nombran por las franjas que quedan (keptLo/keptHi)
    const lo = b.keptLo ?? b.lo, hi = b.keptHi === undefined ? b.hi : (b.hi == null ? null : Math.min(b.keptHi, 5000));
    const tramos = [b.demLo < lo ? `por debajo de ${fmt(lo)} m` : "", hi != null && b.demHi > hi ? `por encima de ${fmt(hi)} m` : ""].filter(Boolean).join(" y ");
    const fuera = b.omitidoM2 > 0;
    if (b.modo === "bibliografia") {
      // Las celdas van en franjas de 200 m: si una franja cruza un límite del libro, entra entera.
      const sobra = rep && (rep.demMin < b.lo || (b.hi != null && rep.demMax > b.hi));
      const igual = rep && rep.demMin === b.lo && rep.demMax === b.hi;
      const terreno = !rep || igual ? ""
        : sobra ? ` Como el mapa de altitud va en franjas de ${fmt(ALT_BAND_M)} m, se analizan las que tocan ese rango: de ${fmt(rep.demMin)} a ${fmt(rep.demMax)} m.`
        : ` En esta zona, el terreno de la formación dentro de ese rango va de ${fmt(rep.demMin)} a ${fmt(rep.demMax)} m.`;
      return `Según ${citaPag(b)}, ${art} ${nombre} crecen ${rangoTxt(b)} de altitud.${terreno}${fuera ? ` El mapa de formaciones marca ${km2} km² de ${nombre} ${tramos}: se dejan fuera porque quedan fuera del rango que da la bibliografía. Si quieres incluirlos, cambia la altitud en «Afinar».` : ""}`;
    }
    return `Se dejan fuera ${km2} km² que el mapa marca como ${nombre} ${tramos}: son menos del ${BORDE_FORMACION_PCT} % de la formación y probablemente errores del mapa. Si quieres incluirlos, cambia la altitud en «Afinar».`;
  }
  function zoneWidget() {
    const z = S.area.zona, rep = S.area.report;
    if (!z) return "";
    const ct = cropText(rep);
    return widget("Zona analizada", `
      <div class="ter-chips">${z.items.map((it) => `<span class="ter-chip">${TIPO_ICON[it.tipo]} ${esc(it.nombre)}</span>`).join("")}</div>
      ${ct ? `<p class="small"><b>Recorte:</b> ${esc(ct)} · se analizan ${fmt(Math.round(rep.areaM2 / 1e6))} de ${fmt(Math.round(rep.crop.fullAreaM2 / 1e6))} km².</p>` : ""}
      <p><button type="button" class="btn-ghost" id="ana-edit">${ICONS.polygon} Modificar la zona o los recortes</button></p>`);
  }

  function bindReport(panel) {
    $("#ana-edit", panel)?.addEventListener("click", () => { S.zona = { ...S.area.zona, items: [...S.area.zona.items] }; openMenu(); });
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
    const altTxt = `entre ${altitudExtremos(rep.altitud).lo} y ${altitudExtremos(rep.altitud).hi} m`;
    const stL = rep.states.map((s) => `${stName(s.s)} (${fmt(Math.round(s.pct))} %)`);
    const statesTxt = stL.length > 1 ? `${stL.slice(0, -1).join(", ")} y ${stL[stL.length - 1]}` : stL[0] || "";
    const sup = (m2) => m2 >= 1e6 ? `${fmt(Math.round(m2 / 1e6))} km²` : `${fmt(Math.round(m2 / 1e4))} ha`;
    const soloBordes = rep.crop && rep.crop.lo == null && rep.crop.hi == null && !rep.crop.formaciones && rep.crop.bordes;
    const gps = withKeys(COUNTED_KEYS), bibLocal = withKeys(["rega"]), bibTerr = withKeys(["regt", "rev"]), bibPot = withKeys(["regp", "revp"]);
    const pj = rep.proj || { states: [], byState: {}, ids: new Set() };
    const projF = [...pj.ids].filter((id) => S.filteredIds.has(id));
    const projBy = (c) => projF.filter((id) => S.evMap.get(id) && presenceClass(S.evMap.get(id)) === c).length;
    const nPot = nKey("pot");

    // Subtítulos específicos de algunas tarjetas (el resto: desglose por clave)
    const extra = {
      gps: `${fmt(rep.gpsLocalities)} localidades con coordenadas`,
      catalogo: full.length ? `el área cubre todo ${full.join(", ")}` : rep.crop ? "no aplica: la zona tiene un recorte de altitud o de formación vegetal" : "el área no cubre ningún estado completo",
      potencial: pj.states.length ? `de ${fmt(projF.length)} que el Catálogo registra en el estado a esta altitud` : "no aplica",
    };
    const card = (c, v, l, sub) => `<div class="kpi-card" style="--c:${c}"><b>${fmt(v)}</b><span>${l}</span>${sub ? `<small>${sub}</small>` : ""}</div>`;
    const summary = AREA_SUMMARY.map((c) => {
      const l = withKeys(c.keys);
      if (!l.length && !["gps", "potencial"].includes(c.id)) return "";   // tarjeta sin datos: no se muestra
      const parts = c.keys.length > 1 ? c.keys.map((k) => [k, nKey(k)]).filter(([, n]) => n).map(([k, n]) => `${esc(evidenceDef(k).short)}: ${fmt(n)}`) : [];
      return card(c.color, l.length, esc(c.label), [extra[c.id], parts.join(" · ")].filter(Boolean).join(" · "));
    }).join("");
    const dirL = inCls(recs, ["area"]), weakL = inCls(recs, ["dudoso", "potencial"]), cultL = inCls(recs, ["cultivada"]);
    const split = (f) => [`${fmt(f(dirL))} con presencia confirmada en el área`, `${fmt(f(weakL))} potenciales o dudosas (sin confirmar)`,
      f(cultL) ? `${fmt(f(cultL))} solo cultivadas` : ""].filter(Boolean).join(" · ");
    const cards = `<div class="kpi-cards">${summary}
      ${card("#c8553d", nEnd(recs), "Especies endémicas de Venezuela", split(nEnd))}
      ${card("#d81e05", nThr(recs), `Especies amenazadas (${refName("libroRojo")}, o Lista Roja de la UICN)`, split(nThr))}
    </div>
    <p class="small muted">Todas las cifras son números de especies de plantas vasculares (helechos, gimnospermas y plantas con flor). Una misma especie puede aparecer en varias tarjetas; dentro de cada tarjeta se cuenta una sola vez.</p>`;

    // Lectura: un solo relato. Primero el resumen (presencia confirmada + potencial, con endémicas y
    // amenazadas de cada grupo); después el detalle de cada grupo y de la zona. Cifras sobre todas
    // las especies con evidencia (tras los filtros taxonómicos), igual que las barras de evidencia.
    const parts = [];
    const lre = withKeys(["lre"]);
    const pl = (n, uno, varios) => `${fmt(n)} ${n === 1 ? uno : varios}`;
    const grupo = (l) => `${pl(nEnd(l), "endémica", "endémicas")} de Venezuela y ${pl(nThr(l), "amenazada", "amenazadas")} (Libro Rojo o UICN)`;
    const entreEllas = (l) => (nEnd(l) || nThr(l) ? ` Entre ellas, ${grupo(l)}.` : "");
    // Cita dentro de un paréntesis: «Briceño & Morillo 2002», sin paréntesis anidados
    const citeIn = (w) => esc(w.meta.cita_corta.replace(/ \(([^()]*(?:\[[^\]]*\])?)\)$/, " $1"));
    const enumera = (arr) => (arr.length < 2 ? arr.join("") : `${arr.slice(0, -1).join(", ")} y ${arr[arr.length - 1]}`);
    // Estados de la zona: uno solo se nombra si no es la propia zona («Trujillo (8.339 km²)»); varios, con su parte
    const estadosPct = rep.states.length > 1 ? `; ${rep.states.map((x) => `${stName(x.s)} ${x.pct >= 0.5 ? `${fmt(Math.round(x.pct))} %` : "menos del 1 %"}`).join(", ")}`
      : rep.states.length === 1 && stName(rep.states[0].s) !== esc(S.area.name) ? `, en ${stName(rep.states[0].s)}` : "";
    const potL = inCls(recs, ["potencial"]), dudL = inCls(recs, ["dudoso"]);
    const nConf = dirL.length, nPotT = potL.length, nDud = dudL.length, nCult = cultL.length;
    const potBibAll = withKeys(["regp", "revp"]);
    const potAmbas = recs.filter(([, r]) => r.keys.has("pot") && (r.keys.has("regp") || r.keys.has("revp"))).length;
    const wPot = wTerr.filter((w) => w.potIds.length);
    const especies = (n) => `${fmt(n)} ${n === 1 ? "especie" : "especies"}`;
    const solo = rep.soloBiblio;
    const nSoloArea = solo ? [...solo.area].filter((id) => S.filteredIds.has(id)).length : 0;
    const nSoloPot = solo ? [...solo.pot].filter((id) => S.filteredIds.has(id)).length : 0;
    const fuentesPot = [nPot ? `el ${esc(CITAS.catalogoCorta)}` : "", potBibAll.length ? `la bibliografía regional sin localidad en el área (${wPot.map(citeIn).join("; ") || "revisiones taxonómicas"})` : ""].filter(Boolean);

    // 1. Resumen
    const lis = [];
    lis.push(`<li><strong>${especies(nConf)} con presencia confirmada</strong>.${entreEllas(dirL)}</li>`);
    if (nPotT) lis.push(`<li><strong>${especies(nPotT)} potenciales</strong> (presencia no confirmada), citadas por ${fuentesPot.join(" y ")}.${entreEllas(potL)}</li>`);
    if (nDud) lis.push(`<li><strong>${especies(nDud)}</strong> solo con un registro dudoso («?») o sin fuente desagregada, que no cuentan como presencia.${entreEllas(dudL)}</li>`);
    if (nCult) lis.push(`<li><strong>${especies(nCult)}</strong> solo con registros de planta cultivada, que documentan el cultivo y no la presencia silvestre.${entreEllas(cultL)}</li>`);
    parts.push(`<p><strong>En resumen.</strong> En ${esc(S.area.name)} (${sup(rep.areaM2)}${estadosPct}) hay <strong>${especies(recs.length)}</strong> de plantas vasculares${ctx.filterSentence()} con alguna fuente:</p><ul class="narr-list">${lis.join("")}</ul>`);

    // 2. Presencia confirmada, fuente por fuente
    const conf = [];
    conf.push(gps.length
      ? `${especies(gps.length)} tienen al menos un ejemplar de herbario u observación con coordenadas dentro del área (${esc(CITAS.gps)}), en ${fmt(rep.gpsLocalities)} localidades.`
      : "No hay ejemplares con coordenadas dentro del área en GBIF ni en PteridoPortal.");
    if (lre.length) conf.push(`Al describir ${S.area.zona?.items.length > 1 ? "estas formaciones" : "esta formación"}, el ${esc(refName("libroRojoEco"))} nombra ${especies(lre.length)} (${esc(refIn("ecosistemas"))}; ${esc(refIn("ecoFichas"))}).`);
    if (wLocal.length) conf.push(`${especies(bibLocal.length)} aparecen en ${wLocal.length === 1 ? "el inventario" : "los inventarios"} ${enumera(wLocal.map(cite))}, cuya zona de estudio se cruza con el área.`);
    const munE = withKeys(["mune"]), munB = withKeys(["munb"]);
    if (munE.length) conf.push(`En ${especies(munE.length)}, la etiqueta de un ejemplar nombra el municipio aunque su coordenada no baste para situarlo.`);
    if (munB.length) conf.push(`La bibliografía sitúa ${especies(munB.length)} en el municipio.`);
    if (full.length) {
      const nCat = nKey("cat"), nHerb = withKeys(["hg", "hp"]).length, nQ = nKey("catQ"), nRes = nKey("res");
      conf.push(`Como el área cubre todo ${full.join(", ")}, cuentan sus registros estatales: ${fmt(nCat)} especies según el ${esc(CITAS.catalogoCorta)} y ${fmt(nHerb)} con ejemplares de herbario en ese estado (GBIF, PteridoPortal)${bibTerr.length ? `; ${fmt(bibTerr.length)} citadas para ese estado en la bibliografía regional sin localidad (${wTerr.map(citeIn).join("; ")})` : ""}${nQ ? `; además, ${fmt(nQ)} con registro dudoso («?») en el Catálogo, que no cuenta como presencia` : ""}${nRes ? `; y ${fmt(nRes)} con el estado en la distribución consolidada sin fuente desagregada (auditoría)` : ""}.`);
    }
    if (nSoloArea) conf.push(`${especies(nSoloArea)} de la bibliografía regional están citadas en un estado del área donde el Nuevo Catálogo no las registra: es el aporte propio de esas obras.`);
    parts.push(`<p><strong>Presencia confirmada (${especies(nConf)}).</strong> ${conf.join(" ")}</p>`);

    // 3. Presencia potencial, fuente por fuente
    if (nPotT) {
      const pot = [];
      pot.push(`El área cubre solo una parte de ${pj.states.length ? enumera(pj.states.map(stName)) : "los estados de la bibliografía"}${rep.crop ? " (o tiene un recorte de altitud o de formación)" : ""}: no todo lo citado para ${pj.states.length > 1 ? "esos estados" : "ese estado"} tiene por qué estar aquí.`);
      if (pj.states.length) {
        const byS = pj.states.map((st) => `${stName(st)}: ${fmt([...pj.byState[st]].filter((id) => S.filteredIds.has(id)).length)}`).join("; ");
        pot.push(`Según el ${esc(CITAS.catalogoCorta)}, ${especies(projF.length)} están registradas en ${pj.states.length > 1 ? "esos estados" : "ese estado"} con un rango de altitud que incluye la del área (${byS}); de ellas, ${fmt(projBy("area"))} ya tienen presencia confirmada dentro del área y las otras <strong>${fmt(nPot)}</strong> quedan como potenciales.${pj.includeNoAlt ? " Se incluyen especies sin altitud en el Catálogo." : " No se cuentan las especies sin altitud en el Catálogo."}`);
      }
      if (wPot.length || bibPot.length) pot.push(`${wTerr.length === 1 ? "La obra" : "Las obras"} ${enumera(wTerr.map(cite))} ${wTerr.length === 1 ? "da" : "dan"} el estado de cada especie, no la localidad, y se ${wTerr.length === 1 ? "trata" : "tratan"} como el Catálogo: <strong>${fmt(bibPot.length)}</strong> especies citadas en estados que el área cubre solo en parte, con altitud compatible y sin otra evidencia, quedan como potenciales${potAmbas ? ` (${fmt(potAmbas)} de ellas también lo son según el Catálogo)` : ""}.`);
      if (nSoloPot) pot.push(`${especies(nSoloPot)} potenciales de la bibliografía regional están citadas en un estado del área donde el Nuevo Catálogo no las registra: es el aporte propio de esas obras.`);
      parts.push(`<p><strong>Presencia potencial, no confirmada (${especies(nPotT)}).</strong> ${pot.join(" ")}</p>`);
    }

    // 4. Recorte de la zona (altitud, formación o bordes del mapa de formaciones)
    if (rep.crop) {
      const altLit = soloBordes && rep.crop.bordes.every((b) => b.modo === "bibliografia");
      parts.push(`<p><strong>Zona analizada.</strong> ${soloBordes
        ? `${altLit ? "" : `El terreno está ${altTxt} de altitud (${esc(CITAS.dem)}).`}${rep.crop.bordes.map((b) => ` ${esc(bordeExplica(b, rep.crop.bordes.length === 1 ? rep : null))}`).join("")}`
        : `Se analiza solo una parte de la zona elegida: ${esc(cropText(rep))} (${sup(rep.crop.fullAreaM2)} sin recortar), ${altTxt} de altitud (${esc(CITAS.dem)}).`}</p>`);
    }

    parts.push(`<p class="disclaimer"><strong>Cómo leerlo.</strong> <b>Presencia confirmada</b>: un registro sitúa la especie dentro del área (una coordenada, un inventario de la zona o la cita para un estado que el área cubre entero). <b>Potencial</b>: una obra la cita en un estado que el área cubre en parte, con altitud compatible; puede estar o no, y sirve para verificar en campo. Una especie confirmada nunca cuenta como potencial.</p>`);
    // Referencias citadas en esta lectura (fuentes principales + obras activas)
    const refKeys = ["catalogo", "gbif", "pterido", "provitaEstados", "srtm", "libroRojo", "iucn"];
    const refList = [...refKeys.map((k) => refFull(k, DB.meta)), ...works.map((w) => w.meta.cita_completa)]
      .sort((a, b) => a.localeCompare(b, "es"));
    parts.push(`<h4 class="ref-h">Referencias</h4><ul class="ref-list">${refList.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>`);
    return widget("Lectura e interpretación", `<div class="narrative">${parts.join("")}</div>`) + widget("Indicadores del área", cards);
  }

  // Zona dada desde fuera (p. ej. el menú Relieve: estados o todo el país + rango de altitud)
  function runZona(zona) { S.zona = { items: zona.items, alt: zona.alt || null, formaciones: zona.formaciones || null }; return run(S.zona); }
  return { kpiNarrative, ensureLayers, showSelection, onDrawClick, onDrawDblClick, onZoneClick, menuHTML, bindMenu, reportWidgets, bindReport, runFromLayerArea, runFromQuery, runZona, zoneQuery, isDrawing: () => draw.active };
}
