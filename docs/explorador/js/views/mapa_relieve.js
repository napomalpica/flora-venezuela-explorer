// =============================================================================
// Relieve y altitud dentro de la vista Mapa (menú «Relieve»).
//
//  - Capa de relieve: sombreado + tintas hipsométricas del DEM del proyecto.
//  - Selección de uno o varios estados (menú o clic en el mapa).
//  - Rango altitudinal cuyos límites son SIEMPRE el mínimo y el máximo del DEM
//    dentro de los estados elegidos (relieve_estados.json, build_relieve.py).
//  - Superficie dentro del rango, por estado y en total, calculada con el
//    histograma de 10 m del DEM completo (no con las teselas del mapa).
//
// Convención de intervalo (igual en el mapa y en las cifras): se incluye la cota
// inferior y se excluye la superior, salvo cuando la superior es el máximo de la
// selección, que se incluye. Las elevaciones del DEM son enteras.
// =============================================================================
import { RELIEF, STATES, REFS } from "../config.js";
import { altitudExtremos } from "../perfil.js";
import { loadJSON } from "../store.js";
import { PROTOCOL, registerProtocol, setPainter, sampleAt, buildLut } from "../dem.js";
import { $, $$, esc, fmt, pct, toast, ICONS } from "../ui.js";

export function createRelief(ctx) {
  // ctx: { S, writeQuery, renderLegend, renderMenu, disableLayer }
  const S = ctx.S;
  const R = {
    on: false, shade: true, opacity: 1,
    sel: new Set(),           // siglas elegidas (vacío = todos los estados)
    lo: null, hi: null,       // null = límite de la selección
    data: null, info: null, codeToSt: null, stToCode: null, error: null,
    version: 0, refreshTm: null, hoverTok: 0,
  };
  const LUT = buildLut(RELIEF.ramp);
  const CITE = REFS.srtm?.completa || "";
  const selCodes = new Uint8Array(256);
  let painterRange = { lo: -Infinity, hi: Infinity, top: Infinity, all: true };

  // ---------------------------------------------------------------- datos
  async function load() {
    if (R.data || R.error) return R.data;
    try {
      // Las estadísticas bastan para el selector de altitud y las superficies; las teselas del DEM
      // (data/dem, data/sombreado) solo dibujan el relieve. Si faltan, el mapa de relieve se
      // desactiva y lo demás funciona.
      const [data, info, zonas] = await Promise.all([loadJSON("relieve_stats", RELIEF.stats), loadJSON("relieve_info", RELIEF.tileInfo).catch(() => null), loadJSON("altitud_zonas", "data/altitud_zonas.json")]);
      const m = data.meta;
      if (m.bin_m !== RELIEF.step) throw new Error(`relieve_estados.json usa intervalos de ${m.bin_m} m y la interfaz espera ${RELIEF.step} m (config.js → RELIEF.step).`);
      const same = !info || JSON.stringify(m.codigos) === JSON.stringify(info.codigos);
      if (!same) throw new Error("Las teselas del DEM y relieve_estados.json proceden de ejecuciones distintas de build_relieve.py (códigos de estado diferentes). Vuelve a ejecutar el script completo.");
      nivelDelMar(data);
      R.data = data; R.info = info; R.alt = zonas;
      R.stToCode = m.codigos;
      R.codeToSt = Object.fromEntries(Object.entries(m.codigos).map(([s, c]) => [c, s]));
      // Selecciones que vengan de la URL pero no existan en los datos se descartan
      R.sel = new Set([...R.sel].filter((s) => data.estados[s]));
      clampRange();
    } catch (err) {
      R.error = err.message;
      console.error(err);
    }
    return R.data;
  }

  // Las cotas negativas del SRTM no son terreno bajo el nivel del mar: son ruido del radar sobre
  // agua, manglares y costas (alturas sobre el geoide EGM96). Se muestran como 0 m: la superficie de
  // los intervalos negativos se suma al primero (0–10 m) y no se pierde. Se guarda la cota original.
  function nivelDelMar(data) {
    for (const e of Object.values(data.estados)) {
      if (e.min >= 0 || e.h0 >= 0) continue;
      const k = Math.round((0 - e.h0) / RELIEF.step);
      const bajo = e.h.slice(0, k).reduce((a, b) => a + b, 0);
      e.h = e.h.slice(k); e.h[0] = (e.h[0] || 0) + bajo; e.h0 = 0;
      e.min_dem = e.min; e.min = 0;
    }
  }

  const statesInScope = () => (R.sel.size ? [...R.sel] : Object.keys(R.data.estados)).filter((s) => R.data.estados[s]);

  function bounds() {
    const ss = statesInScope().map((s) => R.data.estados[s]);
    return { min: Math.min(...ss.map((e) => e.min)), max: Math.max(...ss.map((e) => e.max)) };
  }

  // Valores válidos del selector: el mínimo exacto, múltiplos de 10 y el máximo exacto.
  function snap(v, b) {
    if (v == null || Number.isNaN(v)) return null;
    if (v <= b.min) return b.min;
    if (v >= b.max) return b.max;
    return Math.round(v / RELIEF.step) * RELIEF.step;
  }

  function clampRange() {
    if (!R.data) return;
    const b = bounds();
    let lo = snap(R.lo ?? b.min, b), hi = snap(R.hi ?? b.max, b);
    if (lo > hi) [lo, hi] = [hi, lo];
    if (lo === hi) { if (hi < b.max) hi = Math.min(b.max, lo + RELIEF.step); else lo = Math.max(b.min, hi - RELIEF.step); }
    R.lo = lo === b.min ? null : lo;
    R.hi = hi === b.max ? null : hi;
  }

  function range() {
    const b = bounds();
    const lo = R.lo ?? b.min, hi = R.hi ?? b.max;
    return { lo, hi, top: hi === b.max, b, full: lo === b.min && hi === b.max };
  }

  const inRange = (v, r) => v >= r.lo && (v < r.hi || (r.top && v <= r.hi));

  // Superficie (km²) de un estado dentro del rango, con el histograma de 10 m.
  // Exacta porque lo y hi son múltiplos de 10 o los extremos de la selección.
  function areaIn(e, r) {
    let a = 0;
    for (let i = 0; i < e.h.length; i++) {
      const v0 = e.h0 + i * RELIEF.step;            // [v0, v0+10)
      const ok = v0 + RELIEF.step - 1 >= r.lo && (r.top ? v0 <= r.hi : v0 < r.hi);
      if (ok) a += e.h[i];
    }
    return a;
  }

  // ---------------------------------------------------------------- mapa
  function painter(elev, st, out) {
    const r = painterRange;
    const [or, og, ob, oa] = RELIEF.outColor;
    const L = LUT.lut, l0 = LUT.lo, l1 = LUT.hi;
    const ia = Math.round(RELIEF.inAlpha * R.opacity), oa2 = Math.round(oa * R.opacity);
    for (let i = 0, j = 0; i < elev.length; i++, j += 4) {
      const s = st[i];
      if (s === 0 || s === RELIEF.bNoData || !(r.all || selCodes[s])) { out[j + 3] = 0; continue; }
      const v = elev[i];
      if (v >= r.lo && (v < r.hi || (r.top && v <= r.hi))) {
        const k = (Math.max(l0, Math.min(l1, v)) - l0) * 3;
        out[j] = L[k]; out[j + 1] = L[k + 1]; out[j + 2] = L[k + 2]; out[j + 3] = ia;
      } else if (!r.full) {
        out[j] = or; out[j + 1] = og; out[j + 2] = ob; out[j + 3] = oa2;
      } else out[j + 3] = 0;
    }
  }

  function updatePainter() {
    selCodes.fill(0);
    if (R.data) for (const s of R.sel) selCodes[R.stToCode[s]] = 1;
    const r = R.data ? range() : { lo: -Infinity, hi: Infinity, top: true, full: true };
    painterRange = { lo: r.lo, hi: r.hi, top: r.top, full: r.full, all: R.sel.size === 0 };
  }

  function firstThematicLayer() {
    const ids = S.map.getStyle().layers.map((l) => l.id);
    return ids.find((id) => !["bg", "base", "rel-shade", "rel-color"].includes(id));
  }

  function ensureLayers() {
    const m = S.map;
    if (!m || !R.info || m.getSource("rel-color")) return;
    registerProtocol(maplibregl);
    setPainter(painter);
    const before = firstThematicLayer();
    const common = { type: "raster", tileSize: 256, minzoom: R.info.zmin, maxzoom: R.info.zmax, ...(R.info.bounds ? { bounds: R.info.bounds } : {}) };
    // Las llaves {z}/{x}/{y} no pasan por URL(): las codificaría y ninguna tesela cargaría
    m.addSource("rel-shade", { ...common, tiles: [new URL("./", document.baseURI).href + RELIEF.shade], attribution: "Relieve: SRTM (USGS)" });
    m.addSource("rel-color", { ...common, tiles: [`${PROTOCOL}://{z}/{x}/{y}?v=${R.version}`] });
    m.addLayer({ id: "rel-shade", type: "raster", source: "rel-shade", layout: { visibility: "none" }, paint: { "raster-opacity": 0.55, "raster-fade-duration": 0 } }, before);
    m.addLayer({ id: "rel-color", type: "raster", source: "rel-color", layout: { visibility: "none" }, paint: { "raster-opacity": 1, "raster-fade-duration": 0, "raster-resampling": "linear" } }, before);
    m.addSource("rel-sel", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
    m.addLayer({ id: "rel-sel-line", type: "line", source: "rel-sel", layout: { visibility: "none" }, paint: { "line-color": "#111", "line-width": 1.8 } });
    m.addLayer({ id: "rel-sel-halo", type: "line", source: "rel-sel", layout: { visibility: "none" }, paint: { "line-color": "#fff", "line-width": 4, "line-opacity": 0.7 } }, "rel-sel-line");
  }

  function refreshTiles(now = false) {
    clearTimeout(R.refreshTm);
    const go = () => {
      updatePainter();
      const src = S.map?.getSource("rel-color");
      if (src) src.setTiles([`${PROTOCOL}://{z}/{x}/{y}?v=${++R.version}`]);
    };
    if (now) go(); else R.refreshTm = setTimeout(go, 90);
  }

  function updateSelectionOutline() {
    const src = S.map?.getSource("rel-sel");
    if (!src) return;
    const feats = R.sel.size ? (S.geo.estados?.features || []).filter((f) => R.sel.has(f.properties.id)) : [];
    src.setData({ type: "FeatureCollection", features: feats });
  }

  function applyVisibility() {
    if (!S.map?.getLayer("rel-color")) return;
    const v = (on) => (on ? "visible" : "none");
    S.map.setLayoutProperty("rel-color", "visibility", v(R.on));
    S.map.setLayoutProperty("rel-shade", "visibility", v(R.on && R.shade));
    S.map.setLayoutProperty("rel-sel-line", "visibility", v(R.on && R.sel.size > 0));
    S.map.setLayoutProperty("rel-sel-halo", "visibility", v(R.on && R.sel.size > 0));
    S.map.setPaintProperty("rel-shade", "raster-opacity", 0.55 * R.opacity);
    const ro = $("#rel-readout");
    if (ro && !R.on) ro.hidden = true;
  }

  function raise() {
    // Contornos de la selección por encima de las capas temáticas
    for (const id of ["rel-sel-halo", "rel-sel-line"]) if (S.map.getLayer(id)) S.map.moveLayer(id);
  }

  async function setOn(on, { persist = true, fromUrl = false } = {}) {
    if (on) {
      await load();
      if (R.error) { toast(`Relieve no disponible: ${R.error}`, 8000); return; }
      // Sin teselas del DEM no hay nada que dibujar (las cifras y el análisis siguen disponibles)
      if (!R.info) { R.on = false; if (!fromUrl) toast("El mapa de relieve aún no está disponible: faltan sus teselas.", 6000); return; }
      await S.mapReady;   // MapLibre no admite capas nuevas hasta que el estilo termina de cargar
      ensureLayers();
      // Solo al activarlo el usuario: al restaurar desde la URL se respeta lo que diga «capas».
      if (!fromUrl && S.active.has("estados")) {
        ctx.disableLayer("estados");
        toast("Se ocultó la coropleta de riqueza por estado para ver el relieve. Puedes reactivarla en «Distribución».", 5000);
      }
    }
    R.on = on;
    updateSelectionOutline();
    refreshTiles(true);
    applyVisibility();
    if (persist) { ctx.writeQuery(); ctx.renderLegend(); if (S.menu === "relieve") ctx.renderMenu(); }
  }

  function fitSelection() {
    const feats = (S.geo.estados?.features || []).filter((f) => !R.sel.size || R.sel.has(f.properties.id));
    if (!feats.length) return;
    let x0 = 180, y0 = 90, x1 = -180, y1 = -90;
    const walk = (c) => { if (typeof c[0] === "number") { x0 = Math.min(x0, c[0]); x1 = Math.max(x1, c[0]); y0 = Math.min(y0, c[1]); y1 = Math.max(y1, c[1]); } else c.forEach(walk); };
    feats.forEach((f) => walk(f.geometry.coordinates));
    S.map.fitBounds([[x0, y0], [x1, y1]], { padding: 40, maxZoom: 9, duration: 700 });
  }

  function onSelectionChanged({ fit = false } = {}) {
    R.lo = null; R.hi = null;            // al cambiar estados, el rango vuelve a sus límites reales
    clampRange();
    updateSelectionOutline();
    applyVisibility();
    refreshTiles(true);
    if (fit) fitSelection();
    ctx.writeQuery(); ctx.renderLegend();
    if (S.menu === "relieve") ctx.renderMenu();
  }

  // ---------------------------------------------------------------- interacción en el mapa
  async function onHover(e) {
    const ro = $("#rel-readout");
    if (!ro || !R.on || !R.info) return;
    const tok = ++R.hoverTok;
    const s = await sampleAt(e.lngLat.lng, e.lngLat.lat, S.map.getZoom(), R.info);
    if (tok !== R.hoverTok) return;
    if (!s || s.elev == null || !s.st) { ro.hidden = true; return; }
    const st = R.codeToSt[s.st];
    ro.hidden = false;
    ro.innerHTML = `<b>≈ ${fmt(s.elev)} m</b> · ${esc(STATES[st] || st)}<small>Teselas z${s.z} (promedio de ~${fmt(Math.round(156543 * Math.cos(e.lngLat.lat * Math.PI / 180) / 2 ** s.z))} m)</small>`;
  }

  // Clic en el mapa con el menú de relieve abierto: añade/quita el estado.
  // El estado se lee del canal B de la tesela: la misma asignación de píxeles que las cifras.
  function onClick(e) {
    if (!R.on || S.menu !== "relieve" || !R.info) return false;
    sampleAt(e.lngLat.lng, e.lngLat.lat, S.map.getZoom(), R.info).then((s) => {
      const st = s && s.st ? R.codeToSt[s.st] : null;
      if (!st) return;
      if (R.sel.has(st)) R.sel.delete(st); else R.sel.add(st);
      onSelectionChanged();
    });
    return true;
  }

  // ---------------------------------------------------------------- menú
  function histogramSVG(r) {
    const scope = statesInScope().map((s) => R.data.estados[s]);
    const B = RELIEF.chartBin;
    const base = Math.floor(r.b.min / B) * B, top = Math.floor(r.b.max / B) * B;
    const n = (top - base) / B + 1;
    const agg = new Float64Array(n);
    for (const e of scope) e.h.forEach((a, i) => { agg[Math.floor((e.h0 + i * RELIEF.step - base) / B)] += a; });
    const W = 288, H = 92, pad = 18;
    const mx = Math.max(...agg, 1e-9);
    const bw = W / n;
    const bars = [...agg].map((a, i) => {
      const v0 = base + i * B, mid = v0 + B / 2;
      const on = v0 + B - 1 >= r.lo && (r.top ? v0 <= r.hi : v0 < r.hi);
      const k = (Math.max(LUT.lo, Math.min(LUT.hi, Math.round(mid))) - LUT.lo) * 3;
      const col = on ? `rgb(${LUT.lut[k]},${LUT.lut[k + 1]},${LUT.lut[k + 2]})` : "#dcdcd4";
      const hh = Math.max(a > 0 ? 1 : 0, (a / mx) * (H - 4));
      return `<rect x="${(i * bw).toFixed(2)}" y="${(H - hh).toFixed(2)}" width="${Math.max(0.6, bw - 0.4).toFixed(2)}" height="${hh.toFixed(2)}" fill="${col}"><title>${fmt(v0)}–${fmt(v0 + B)} m: ${fmt(Math.round(a))} km²</title></rect>`;
    }).join("");
    const ticks = [r.b.min, ...[0, 1000, 2000, 3000, 4000].filter((t) => t > r.b.min + (r.b.max - r.b.min) * 0.08 && t < r.b.max - (r.b.max - r.b.min) * 0.08), r.b.max];
    const xOf = (v) => ((v - base) / (B * n)) * W;
    return `<svg class="rel-hist" viewBox="0 0 ${W} ${H + pad}" role="img" aria-label="Superficie por altitud en intervalos de ${B} m">
      ${bars}
      <line x1="0" x2="${W}" y1="${H + 0.5}" y2="${H + 0.5}" stroke="#bbb"/>
      ${ticks.map((t) => `<text x="${Math.min(W - 2, Math.max(2, xOf(t))).toFixed(1)}" y="${H + 13}" text-anchor="${t === r.b.min ? "start" : t === r.b.max ? "end" : "middle"}">${fmt(t)}</text>`).join("")}
    </svg>`;
  }

  function menuBody() {
    const D = R.data, M = D.meta;
    const r = range();
    const scope = statesInScope();
    const rows = scope.map((s) => { const e = D.estados[s]; const a = areaIn(e, r); return { s, e, a }; }).sort((x, y) => STATES[x.s].localeCompare(STATES[y.s], "es"));
    const totKm2 = rows.reduce((t, x) => t + x.e.km2, 0);
    const inKm2 = rows.reduce((t, x) => t + x.a, 0);
    const noData = rows.reduce((t, x) => t + x.e.km2_sin_dato, 0);
    const hiE = rows.reduce((m, x) => (x.e.max > m.e.max ? x : m), rows[0]);
    // Cumbre medida en el terreno dentro de la selección (más alta que la cota del DEM)
    // (altitud_zonas.json: mínimo sin el ruido del radar y cumbres medidas, con su obra)
    const altDe = (l) => {
      const alto = l.reduce((m, s) => (R.alt.estado[s][2] > R.alt.estado[m][2] ? s : m), l[0]), [, , hi, c] = R.alt.estado[alto];
      return { lo: Math.min(...l.map((s) => R.alt.estado[s][0])), hi, estado: alto, cumbre: c == null ? null : R.alt.meta.cumbres[c], exacta: true };
    };
    const txt = (s) => { const x = altitudExtremos(altDe([s])); return `${x.lo}–${x.hi}`; };
    const alt = altDe(scope), ext = altitudExtremos(alt), cumbre = alt.cumbre;
    const scopeName = R.sel.size === 0 ? "Venezuela (los 24 estados)" : R.sel.size === 1 ? STATES[scope[0]] : `${R.sel.size} estados`;
    const allSt = Object.keys(D.estados).sort((a, b) => STATES[a].localeCompare(STATES[b], "es"));
    return `
      ${M.exacta ? "" : `<div class="rel-warn"><b>Cifras provisionales.</b> ${esc(M.lectura)}.</div>`}
      <article class="layer-card">
        <label class="switch"><input type="checkbox" id="rel-on" ${R.on ? "checked" : ""} ${R.info ? "" : "disabled"}/><span></span></label>
        <div><h4>Mostrar relieve</h4><p>${R.info ? "Colores por altitud y sombreado del terreno." : "El mapa de relieve no está disponible todavía: falta generar sus teselas a partir del modelo de elevación. El selector de altitud, las superficies y el análisis de abajo sí funcionan."}</p><p class="cite">${esc(CITE)}</p></div>
      </article>
      <section class="rel-sec">
        <div class="rel-h"><h4>1. Estados <small>${R.sel.size ? `${R.sel.size} seleccionados` : "todos"}</small></h4>
          <span><button type="button" class="link" data-rsel="none">Todos</button>${R.sel.size ? ` · <button type="button" class="link" data-rsel="fit">Centrar</button>` : ""}</span></div>
        <p class="small muted">Sin selección se usa todo el país. ${R.on ? "Con este menú abierto también puedes hacer clic en el mapa para añadir o quitar estados." : ""}</p>
        <div class="rel-chips">${allSt.map((s) => `<button type="button" class="chip${R.sel.has(s) ? " on" : ""}" data-st="${s}" title="${esc(STATES[s])}: ${txt(s)} m">${esc(STATES[s].replace(/ \(.*\)$/, "").replace("Distrito Capital y La Guaira", "D. Capital y La Guaira"))}</button>`).join("")}</div>
      </section>
      <section class="rel-sec">
        <div class="rel-h"><h4>2. Rango altitudinal</h4>${r.full ? "" : `<button type="button" class="link" id="rel-reset">Restablecer</button>`}</div>
        <p class="rel-bounds">Altitud en ${esc(scopeName)}: <b>${ext.lo}</b> a <b>${ext.hi}</b> m</p>
        <div class="dual" id="rel-dual">
          <div class="dual-track"></div><div class="dual-fill" id="rel-fill"></div>
          <input type="range" id="rel-lo" min="${r.b.min}" max="${r.b.max}" step="1" value="${r.lo}" aria-label="Altitud mínima"/>
          <input type="range" id="rel-hi" min="${r.b.min}" max="${r.b.max}" step="1" value="${r.hi}" aria-label="Altitud máxima"/>
        </div>
        <div class="rel-inputs">
          <label>Desde<input type="number" id="rel-lo-n" value="${r.lo}" min="${r.b.min}" max="${r.b.max}" step="${RELIEF.step}"/> m</label>
          <label>hasta<input type="number" id="rel-hi-n" value="${r.hi}" min="${r.b.min}" max="${r.b.max}" step="${RELIEF.step}"/> m</label>
        </div>
        <p class="small muted">Pasos de ${RELIEF.step} m. Se incluye la cota inferior y se excluye la superior, salvo el máximo, que se incluye.</p>
      </section>
      <section class="rel-sec">
        <h4>3. Superficie en el rango</h4>
        <p class="sentence"><strong>${fmt(Math.round(inKm2))} km²</strong> (${pct(inKm2, totKm2)}) de ${esc(scopeName)} están entre ${r.lo <= r.b.min ? ext.lo : fmt(r.lo)} y ${r.hi >= r.b.max ? ext.hi : fmt(r.hi)} m.</p>
        ${histogramSVG(r)}
        <p class="small muted">Superficie por intervalos de ${RELIEF.chartBin} m; en color, la parte dentro del rango.</p>
        <p class="small">Punto más alto: ${cumbre
          ? `<b>${esc(cumbre.nombre)}, ${fmt(cumbre.altura)} m</b> (${esc(STATES[alt.estado])}) <button type="button" class="link" data-fly="${cumbre.lon},${cumbre.lat}" data-lab="${esc(cumbre.nombre)}: ${fmt(cumbre.altura)} m">ver</button>`
          : `<b>${fmt(hiE.e.max)} m</b> (${esc(STATES[hiE.s])}) <button type="button" class="link" data-fly="${hiE.e.max_xy.join(",")}" data-lab="Cota máxima del modelo en ${esc(STATES[hiE.s])}: ${fmt(hiE.e.max)} m">ver</button>`} · Punto más bajo: <b>${alt.lo < 5 ? "nivel del mar (0 m)" : `unos ${ext.lo} m`}</b></p>
        ${cumbre ? `<p class="small muted">${esc(cumbre.nombre)}: ${fmt(cumbre.altura)} m según ${esc(cumbre.cita)} (${esc(cumbre.referencia.replace(/\.$/, ""))}). El modelo de elevación, con píxeles de 30 m, recorta las cumbres estrechas; las superficies se calculan con el modelo.</p>` : ""}
        <details class="rel-table" ${rows.length <= 6 ? "open" : ""}><summary>Detalle por estado (${rows.length})</summary>
          <table><thead><tr><th>Estado</th><th>Altitud (m)</th><th>km² en rango</th><th>% del estado</th></tr></thead><tbody>
          ${rows.map((x) => `<tr><td>${esc(STATES[x.s])}</td><td>${txt(x.s)}</td><td>${fmt(Math.round(x.a))}</td><td>${pct(x.a, x.e.km2)}</td></tr>`).join("")}
          </tbody></table></details>
        ${noData > 0.5 ? `<p class="small muted">${fmt(Math.round(noData))} km² de la selección no tienen dato en el DEM (cuerpos de agua o vacíos del radar) y no se cuentan.</p>` : ""}
      </section>
      <section class="rel-sec">
        <h4>4. Analizar las plantas de esta franja</h4>
        <p class="small">Abre el informe completo (plantas, fuentes, especies endémicas y amenazadas) de ${esc(scopeName)} entre ${fmt(r.lo)} y ${fmt(r.hi)} m. El análisis usa franjas de altitud de 200 m, así que el rango se ajusta a ellas.</p>
        <p><button type="button" class="btn-ghost" id="rel-analizar">${ICONS.polygon} Analizar esta franja de altitud</button></p>
      </section>
      <details class="method"><summary>¿De dónde salen estas cifras?</summary>
        <ul class="method-list">
          <li><b>Fuente.</b> ${esc(M.fuente)}</li>
          <li><b>Resolución usada.</b> ${esc(M.lectura)} (origen: ${fmt(M.resolucion_origen_arcsec)}″).</li>
          <li><b>Estado de cada píxel.</b> ${esc(M.regla_pixel)}; polígonos estatales del explorador (${esc(M.capa_estados)}).</li>
          <li><b>Superficie.</b> Área ${esc(M.area)}; histograma en intervalos de ${fmt(M.bin_m)} m.</li>
          <li><b>Nivel del mar.</b> El SRTM da alturas sobre el geoide EGM96 y tiene ruido de varios metros en costas, manglares y agua, con algunos valores bajo 0 m. Se muestran como 0 m (nivel del mar) y su superficie se suma al primer intervalo. El punto más bajo de cada estado descarta el último km² por la misma razón.</li>
          <li><b>Cumbres.</b> Con píxeles de 30 m, el modelo suaviza las cumbres estrechas: la cota más alta del modelo es algo menor que la real. Si una obra da la altura medida de la cumbre, se muestra esa, con su cita; si no, la del modelo, redondeada a la decena.</li>
          ${R.info ? `<li><b>El mapa es una representación.</b> Los colores salen de teselas remuestreadas por promedio (≈ ${fmt(Math.round(156543 / 2 ** R.info.zmax))} m por píxel al máximo detalle). Las cifras de este panel no se calculan con las teselas sino con el DEM.</li>` : ""}
          <li><b>Generado.</b> ${esc(M.generado)} con <code>scripts/build_relieve.py</code>.</li>
        </ul>
      </details>`;
  }

  async function menuHTML() {
    await load();
    const head = `<header><h3>Relieve y altitud</h3><button type="button" class="icon-btn" data-close aria-label="Cerrar el menú">${ICONS.close}</button></header>`;
    if (R.error) return `${head}<div class="panel-pad"><div class="alert">Relieve no disponible: ${esc(R.error)}<br><br>Genera los datos con <code>python scripts/build_relieve.py --dem RUTA_DEL_DEM</code>.</div></div>`;
    return `${head}<div class="rel-menu">${menuBody()}</div>`;
  }

  function paintDual(menu) {
    const lo = $("#rel-lo", menu), hi = $("#rel-hi", menu), fill = $("#rel-fill", menu);
    if (!lo) return;
    const a = Number(lo.min), b = Number(lo.max), span = Math.max(1, b - a);
    fill.style.left = `${((Number(lo.value) - a) / span) * 100}%`;
    fill.style.width = `${((Number(hi.value) - Number(lo.value)) / span) * 100}%`;
    lo.style.zIndex = Number(lo.value) > b - span * 0.05 ? 5 : 3;
  }

  function bindMenu(menu) {
    menu.querySelector("[data-close]")?.addEventListener("click", () => { S.menu = null; ctx.renderMenu(); });
    if (R.error) return;
    $("#rel-on", menu).addEventListener("change", (e) => setOn(e.target.checked));
    // Analizar la franja: los estados elegidos (o todo el país) con el rango de altitud
    $("#rel-analizar", menu)?.addEventListener("click", () => {
      const r = range();
      const items = R.sel.size ? [...R.sel].map((s) => ({ tipo: "estado", id: s, nombre: STATES[s] })) : [{ tipo: "pais", id: "VE", nombre: "Venezuela" }];
      S.menu = null; ctx.renderMenu();
      ctx.analizarZona({ items, alt: [r.lo, r.hi], formaciones: null });
    });
    $$("[data-st]", menu).forEach((b) => b.addEventListener("click", async () => {
      const s = b.dataset.st;
      if (R.sel.has(s)) R.sel.delete(s); else R.sel.add(s);
      if (!R.on) await setOn(true, { persist: false });
      onSelectionChanged({ fit: true });
    }));
    $$("[data-rsel]", menu).forEach((b) => b.addEventListener("click", () => {
      if (b.dataset.rsel === "fit") { fitSelection(); return; }
      R.sel.clear(); onSelectionChanged({ fit: true });
    }));
    $("#rel-reset", menu)?.addEventListener("click", () => { R.lo = null; R.hi = null; afterRange(menu, true); });
    const lo = $("#rel-lo", menu), hi = $("#rel-hi", menu);
    const onSlide = (which) => {
      const b = bounds();
      let a = snap(Number(lo.value), b), c = snap(Number(hi.value), b);
      if (a >= c) { if (which === "lo") a = Math.max(b.min, snap(c - RELIEF.step, b)); else c = Math.min(b.max, snap(a + RELIEF.step, b)); }
      lo.value = a; hi.value = c;
      R.lo = a === b.min ? null : a; R.hi = c === b.max ? null : c;
      $("#rel-lo-n", menu).value = a; $("#rel-hi-n", menu).value = c;
      paintDual(menu);
      if (!R.on) setOn(true, { persist: false });
      refreshTiles();
    };
    lo.addEventListener("input", () => onSlide("lo"));
    hi.addEventListener("input", () => onSlide("hi"));
    // Al soltar el control se recalculan las cifras (redibujar el menú durante el arrastre lo interrumpiría)
    lo.addEventListener("change", () => afterRange(menu));
    hi.addEventListener("change", () => afterRange(menu));
    for (const [id, k] of [["#rel-lo-n", "lo"], ["#rel-hi-n", "hi"]]) {
      $(id, menu).addEventListener("change", (e) => {
        R[k] = e.target.value === "" ? null : Number(e.target.value);
        clampRange();
        if (!R.on) setOn(true, { persist: false });
        afterRange(menu, true);
      });
    }
    $$("[data-fly]", menu).forEach((b) => b.addEventListener("click", () => {
      const [x, y] = b.dataset.fly.split(",").map(Number);
      S.map.flyTo({ center: [x, y], zoom: 11, duration: 1200 });
      new maplibregl.Popup({ closeButton: true, className: "hover-pop" }).setLngLat([x, y]).setHTML(esc(b.dataset.lab)).addTo(S.map);
    }));
    paintDual(menu);
  }

  function afterRange(menu, rerenderTiles = false) {
    clampRange();
    if (rerenderTiles) refreshTiles(true); else refreshTiles();
    ctx.writeQuery(); ctx.renderLegend();
    const sc = menu.scrollTop;
    ctx.renderMenu();
    const m2 = $("#map-menu"); if (m2) m2.scrollTop = sc;
  }

  // ---------------------------------------------------------------- leyenda
  function legendCard() {
    if (!R.on || !R.data) return "";
    const r = range();
    const stops = RELIEF.ramp.filter(([v]) => v >= 0);
    const top = stops[stops.length - 1][0];
    const grad = stops.map(([v, c]) => `${c} ${(v / top) * 100}%`).join(",");
    const mark = (v) => Math.max(0, Math.min(100, (v / top) * 100));
    return `<article class="lg-card" data-id="relieve">
      <header><h4>Relieve (DEM SRTM)</h4>
        <div class="lg-tools"><button type="button" class="info-btn" data-info="${esc(`Colores por altitud y sombreado del terreno. ${CITE} Los límites y superficies del menú «Relieve» se calculan con el DEM, no con los colores del mapa.`)}">i</button><button type="button" class="icon-btn sm" data-rel-off title="Quitar capa">${ICONS.close}</button></div></header>
      <div class="rel-ramp" style="background:linear-gradient(90deg,${grad})">${r.full ? "" : `<span class="rel-win" style="left:${mark(r.lo)}%;width:${Math.max(0.8, mark(r.hi) - mark(r.lo))}%"></span>`}</div>
      <div class="ramp-l"><span>0</span><span>1.000</span><span>2.000</span><span>3.000</span><span>${fmt(top)}+ m</span></div>
      <p class="lg-note">${r.full ? "Todo el rango" : `Resaltado: ${fmt(r.lo)}–${fmt(r.hi)} m (en gris, fuera del rango)`} · ${R.sel.size ? `${R.sel.size} estado(s)` : "toda Venezuela"}</p>
      <label class="chk small"><input type="checkbox" id="rel-shade" ${R.shade ? "checked" : ""}/> Sombreado del terreno</label>
      <label class="opacity">Opacidad<input type="range" min="0" max="1" step="0.05" value="${R.opacity}" id="rel-op"/></label>
    </article>`;
  }

  function bindLegend(lg) {
    $("[data-rel-off]", lg)?.addEventListener("click", () => setOn(false));
    $("#rel-shade", lg)?.addEventListener("change", (e) => { R.shade = e.target.checked; applyVisibility(); });
    let tm;
    $("#rel-op", lg)?.addEventListener("input", (e) => {
      R.opacity = Number(e.target.value);
      S.map.setPaintProperty("rel-shade", "raster-opacity", 0.55 * R.opacity);
      clearTimeout(tm); tm = setTimeout(() => refreshTiles(true), 120);
    });
  }

  // ---------------------------------------------------------------- URL
  function query() {
    return {
      rel: R.on ? "1" : "",
      rst: R.sel.size ? [...R.sel].sort().join(",") : "",
      ralt: R.lo != null || R.hi != null ? `${R.lo ?? ""}_${R.hi ?? ""}` : "",
    };
  }

  function readQuery(q) {
    R.on = q.rel === "1";
    R.sel = new Set((q.rst || "").split(",").filter((s) => STATES[s]));
    const [a, b] = (q.ralt || "").split("_");
    R.lo = a === "" || a == null ? null : Number(a);
    R.hi = b === "" || b == null ? null : Number(b);
    if (R.data) clampRange();
  }

  async function restore() {
    if (!R.on) return;
    await setOn(true, { persist: false, fromUrl: true });
    ctx.renderLegend();
  }

  function afterStyleChange() {
    // Tras cambiar el mapa base, las capas de relieve siguen en el estilo; solo se reordenan.
    if (S.map?.getLayer("rel-sel-line")) raise();
  }

  function destroy() { clearTimeout(R.refreshTm); }

  return { menuHTML, bindMenu, legendCard, bindLegend, onHover, onClick, query, readQuery, restore, raise, afterStyleChange, destroy, isOn: () => R.on };
}
