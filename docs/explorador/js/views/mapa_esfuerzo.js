// =============================================================================
// Capa «Esfuerzo de muestreo»: cuánto se ha estudiado la flora en cada cuadro de 50 km
// (data/esfuerzo.geojson, scripts/esfuerzo_muestreo.py). Las colectas de herbario y los estudios publicados
// se muestran siempre por separado; el «Resumen» dice qué nivel alcanza el cuadro con cualquiera de los dos.
// Vistas, cortes y colores: config.js → ESFUERZO_VISTAS y NIVELES_CONOCIMIENTO.
// =============================================================================
import { ESFUERZO_VISTAS, NIVELES_CONOCIMIENTO, NIVEL_POR_ESTUDIOS, STATES, refName, refIn } from "../config.js";
import { $, $$, esc, fmt, pct, safeUrl, widget, barList, ICONS } from "../ui.js";

const LINEA = "#8b8b7d";

// Rayado de los cuadros cuyo nivel se debe a los estudios (el mismo de la leyenda: .esf-trama)
function trama() {
  const n = 16, c = document.createElement("canvas");
  c.width = c.height = n;
  const x = c.getContext("2d");
  x.strokeStyle = "rgba(40,45,30,.55)"; x.lineWidth = 1.6;
  for (const d of [-n, 0, n]) { x.beginPath(); x.moveTo(d, 0); x.lineTo(d + n, n); x.stroke(); }
  return x.getImageData(0, 0, n, n);
}

export function createEsfuerzo(ctx) {
  const { S } = ctx;
  const vista = () => ESFUERZO_VISTAS.find((v) => v.id === S.esfVista) || ESFUERZO_VISTAS[0];
  const datos = () => S.geo.esfuerzo;
  const cuadro = (i) => datos().features[i]?.properties;
  const enEstados = (p) => p.est.map((s) => STATES[s] || s).join(", ");

  function clase(v, x) {   // índice de la clase de un valor; -1 = sin dato
    if (x == null) return -1;
    let i = 0;
    while (i < v.cortes.length && x >= v.cortes[i]) i++;
    return i;
  }

  function addLayers(before) {
    const m = S.map;
    for (const f of datos().features) f.properties.nombre = `Cuadro en ${enEstados(f.properties)}`;
    m.getSource("src-esfuerzo").setData(datos());
    m.addLayer({ id: "esfuerzo-fill", type: "fill", source: "src-esfuerzo", paint: { "fill-color": "#eee" } }, before);
    if (!m.hasImage("esfuerzo-trama")) m.addImage("esfuerzo-trama", trama(), { pixelRatio: 2 });
    m.addLayer({ id: "esfuerzo-trama", type: "fill", source: "src-esfuerzo", paint: { "fill-pattern": "esfuerzo-trama" } }, before);
    m.addLayer({ id: "esfuerzo-line", type: "line", source: "src-esfuerzo", paint: { "line-color": LINEA, "line-width": 0.4 } }, before);
    // Límites estatales sobre los cuadros, para orientarse (la capa de riqueza por estado se apaga)
    if (!m.getSource("src-esfuerzo-est")) m.addSource("src-esfuerzo-est", { type: "geojson", data: S.geo.estados });
    m.addLayer({ id: "esfuerzo-est", type: "line", source: "src-esfuerzo-est", paint: { "line-color": "#33352c", "line-width": 0.9 } }, before);
  }

  function pintar() {
    if (!S.map?.getLayer("esfuerzo-fill")) return;
    const v = vista();
    const paso = ["step", ["get", v.prop], v.colores[0], ...v.cortes.flatMap((c, i) => [c, v.colores[i + 1]])];
    S.map.setPaintProperty("esfuerzo-fill", "fill-color", v.nulo ? ["case", ["==", ["typeof", ["get", v.prop]], "number"], paso, v.nulo.color] : paso);
    S.map.setFilter("esfuerzo-trama", ["==", ["get", "kb"], v.id === "nivel" ? 1 : -1]);   // solo en el «Resumen»
  }

  // ---------------------------------------------------------------- vistas (leyenda y menú)
  const selector = () => `<div class="seg esf-vistas" role="radiogroup" aria-label="Qué muestra el mapa">
    ${ESFUERZO_VISTAS.map((v) => `<button type="button" role="radio" data-esf="${v.id}" aria-checked="${v === vista()}" class="${v === vista() ? "on" : ""}">${esc(v.label)}</button>`).join("")}</div>`;

  function leyendaHTML() {
    const v = vista();
    return `${selector()}<p class="lg-note">${esc(v.nota)}</p>
      <ul class="lg-items">${v.clases.map((l, i) => `<li><span class="sq esf-sq" style="background:${v.colores[i]}"></span>${esc(l)}</li>`).join("")}
      ${v.nulo ? `<li><span class="sq esf-sq" style="background:${v.nulo.color}"></span>${esc(v.nulo.label)}</li>` : ""}
      ${v.id === "nivel" ? `<li><span class="sq esf-sq esf-trama"></span><span>${esc(NIVEL_POR_ESTUDIOS.label)}. ${esc(NIVEL_POR_ESTUDIOS.nota)}</span></li>` : ""}</ul>`;
  }

  function bindVistas(root) {
    $$("[data-esf]", root).forEach((b) => b.addEventListener("click", () => {
      S.esfVista = b.dataset.esf;
      pintar(); ctx.writeQuery(); ctx.renderLegend();
      if (S.menu === "exploracion") ctx.renderMenu();
    }));
  }

  const decadas = (dec) => {
    const L = Object.entries(dec).map(([a, n]) => [Number(a), n]);
    if (!L.length) return "";
    const antes = L.filter(([a]) => a < 1940).reduce((s, [, n]) => s + n, 0);
    const rows = antes ? [{ label: "Antes de 1940", value: antes }] : [];
    // La última década acaba en el año de la descarga de los ejemplares (config.js → REFS.gbif): 2020–2026
    const fin = Number(refIn("gbif").match(/\d{4}/)[0]);
    for (let a = 1940; a <= fin; a += 10) rows.push({ label: `${a}–${Math.min(a + 9, fin)}`, value: dec[a] || 0 });
    return barList(rows.map((r) => ({ ...r, color: "#e67f2b" })));
  };

  function menuHTML() {
    const M = datos()?.meta;
    if (!M) return "";
    const total = datos().features.length, conAnio = Object.values(M.decadas).reduce((a, b) => a + b, 0);
    const desde2010 = Object.entries(M.decadas).filter(([a]) => a >= 2010).reduce((s, [, n]) => s + n, 0);
    return `<article class="eco-sel esf-menu">
      <h4>Qué muestra el mapa</h4>${selector()}<p class="small muted">${esc(vista().nota)}</p>
      <h4>El país en cifras</h4>
      ${barList(NIVELES_CONOCIMIENTO.map((n, i) => ({ label: n.label, value: M.cuadros_por_nivel[i], color: n.color })), { total })}
      <p class="small">De los ${fmt(total)} cuadros, <b>${fmt(M.cuadros_por_nivel[0] + M.cuadros_por_nivel[1])}</b> están poco explorados o casi sin explorar. <a href="#/muestreo">Ver los cuadros con más y con menos colectas</a></p>
      <h4>Ejemplares por década</h4>${decadas(M.decadas)}
      <p class="small">Solo el ${pct(desde2010, conAnio)} de los ejemplares con fecha se colectó de 2010 en adelante.</p>
      <details class="method"><summary>Cómo se calcula</summary>${metodoHTML(M, total)}</details>
    </article>`;
  }
  const bindMenu = (menu) => bindVistas(menu);

  // ---------------------------------------------------------------- un cuadro
  function resumenCuadro(i) {
    const p = cuadro(i);
    const v = vista(), k = clase(v, p[v.prop]);
    return `${esc(k < 0 ? v.nulo.label : v.id === "nivel" ? `${v.clases[k]}${p.kb ? ` (${NIVEL_POR_ESTUDIOS.corto})` : ""}` : `${v.label}: ${v.clases[k]}`)}<br>${fmt(p.n)} colectas · ${estudios(p)}`;
  }

  // Estudios del cuadro: los de un lugar suyo y los de un área mayor que lo incluye (p. ej. la cuenca del Caura)
  const soloAmplias = (p) => p.am.filter(([id]) => !p.ob.some(([o]) => o === id));
  function estudios(p) {
    const a = soloAmplias(p).length, n = p.ob.length + a;
    if (!n) return "ningún estudio en el explorador";
    return `${fmt(n)} ${n === 1 ? "estudio" : "estudios"}${!a ? "" : p.ob.length ? ` (${fmt(a)} de un área mayor)` : " de un área mayor"}`;
  }
  // «1.250 especies · Cerro Duida, Río Cunucunuma»: lo que cita la obra y los lugares que nombra
  const detalleObra = ([id, k, lug]) => {
    const L = (lug || []).map((l) => S.obras.get(id)?.lugares?.[l]?.nombre || l).sort((a, b) => a.localeCompare(b, "es"));
    return ` <b>${fmt(k)} ${k === 1 ? "especie" : "especies"}</b>${L.length ? `<br><span class="muted">${L.length === 1 ? "Lugar" : "Lugares"}: ${esc(L.slice(0, 8).join(", "))}${L.length > 8 ? ` y ${fmt(L.length - 8)} más` : ""}</span>` : ""}`;
  };

  const obraLi = (id, extra = "") => {
    const o = S.obras.get(id);
    if (!o) return "";
    const u = safeUrl(o.url);
    return `<li>${esc(o.cita_completa)}${u && !/https?:/.test(o.cita_completa) ? ` <a href="${esc(u)}" target="_blank" rel="noopener">Enlace</a>` : ""}${extra}</li>`;
  };

  function panel(root, area) {
    const p = cuadro(Number(area.id)), M = datos().meta, n = NIVELES_CONOCIMIENTO[p.k];
    const sinSitio = M.obras_sin_sitio.filter((id) => (S.obras.get(id)?.estados || []).some((s) => p.est.includes(s)));
    const nPro = p.est.map((s) => [STATES[s] || s, M.protologos_por_estado[s] || 0]).filter(([, x]) => x);
    const claro = p.k < 2;
    root.innerHTML = `<div class="panel-head">
        <button type="button" class="back-link" id="esf-volver">‹ Venezuela</button>
        <span class="kicker">Cuadro de ${M.lado_km} × ${M.lado_km} km</span>
        <h2>${esc(enEstados(p))}</h2>
        ${p.mun.length ? `<div class="sub">${p.mun.length === 1 ? "Municipio" : "Municipios"}: ${esc(p.mun.join(", "))}</div>` : ""}
        <div class="sub">${fmt(p.km2)} km² de superficie terrestre</div>
        <div class="head-actions"><button type="button" class="btn-ghost" id="esf-plantas">${ICONS.leaf} Ver las plantas de este cuadro</button></div>
      </div>
      <div class="panel-body" id="panel-body">
        <section class="widget"><div class="w-body">
          <p class="esf-nivel" style="background:${n.color};color:${claro ? "#1d2a14" : "#fff"}">${esc(n.label)}</p>
          <p class="sentence">${esc(n.frase)}${p.kb ? ` Alcanza este nivel ${NIVEL_POR_ESTUDIOS.corto}. ${NIVEL_POR_ESTUDIOS.nota}` : ""}</p>
        </div></section>
        ${widget("Colectas de herbario", p.n ? `
          <div class="kpi-row"><div><b>${fmt(p.n)}</b><span>colectas</span></div><div><b>${fmt(p.s)}</b><span>especies</span></div>
            <div><b>${p.c == null ? "—" : `${p.c} %`}</b><span>completitud</span></div><div><b>${p.y ?? "—"}</b><span>última colecta</span></div></div>
          <p class="small">${p.c == null ? `Con menos de ${M.min_colectas} colectas no se puede calcular qué parte de la flora está registrada.` : `Se ha registrado cerca del ${p.c} % de las especies que se esperaría encontrar con este método.`}</p>
          <h4 class="small">Ejemplares por década</h4>${decadas(p.dec)}`
          : `<p class="sentence">Ningún ejemplar de GBIF ni de PteridoPortal tiene aquí una coordenada fiable.</p>`,
          { info: "Ejemplares de GBIF y PteridoPortal con coordenada fiable. Los duplicados de una misma colecta repartidos entre herbarios cuentan una sola vez; en el gráfico por década se cuentan todos los ejemplares." })}
        ${widget("Estudios publicados del lugar", p.ob.length ? `
          <p class="sentence"><strong>${fmt(p.ob.length)}</strong> ${p.ob.length === 1 ? "obra cita" : "obras citan"} <strong>${fmt(p.b)}</strong> especies en lugares que están en este cuadro o lo tocan.</p>
          <ul class="plain-list esf-obras">${p.ob.map((x) => obraLi(x[0], detalleObra(x))).join("")}</ul>`
          : `<p class="sentence">Ninguna obra regional del explorador estudia un lugar concreto de este cuadro.</p>`,
          { info: "Obras cuyo lugar de estudio (o el municipio que dan) no es mayor que un cuadro. Si el lugar queda entre dos cuadros, cuenta en ambos cuando cada uno tiene al menos la cuarta parte." })}
        ${p.am.length ? widget("Estudios de un área mayor", `
          <p class="sentence"><strong>${fmt(p.am.length)}</strong> ${p.am.length === 1 ? "obra estudia" : "obras estudian"} un área que incluye este cuadro y ${p.am.length === 1 ? "cita" : "citan"} <strong>${fmt(p.ba)}</strong> especies en ella.</p>
          <ul class="plain-list esf-obras">${p.am.map((x) => obraLi(x[0], detalleObra(x))).join("")}</ul>`,
          { info: "Estudian una cuenca, una sierra o una región mayor que un cuadro. Cuentan como estudios de la zona, pero no dicen en qué cuadro se vio cada planta: por sí solas llevan el cuadro como mucho a «Poco explorado»." }) : ""}
        ${p.pr.length ? widget("Protólogos y revisiones", `<p class="small">Citan plantas en un municipio que toca este cuadro:</p><ul class="plain-list esf-obras">${p.pr.map(([c, k]) => `<li>${esc(M.citas[c])} <b>${fmt(k)} ${k === 1 ? "especie" : "especies"}</b></li>`).join("")}</ul>`) : ""}
        ${p.n && p.b ? `<p class="small esf-union">Entre ejemplares y estudios hay <b>${fmt(p.st)}</b> especies distintas registradas.</p>` : ""}
        ${widget("Obras que solo dan el estado", `
          <p class="small">Citan plantas de ${esc(enEstados(p))} sin un lugar que se pueda situar en el mapa, así que no cambian el nivel del cuadro. El ${esc(refName("catalogo"))} también cita las plantas por estado.</p>
          ${sinSitio.length ? `<details class="method"><summary>Ver ${fmt(sinSitio.length)} ${sinSitio.length === 1 ? "obra" : "obras"}</summary><ul class="plain-list esf-obras">${sinSitio.map((id) => obraLi(id)).join("")}</ul></details>` : ""}
          ${nPro.length ? `<p class="small">Protólogos y revisiones que citan plantas por estado: ${nPro.map(([s, x]) => `${esc(s)}, ${fmt(x)}`).join("; ")}.</p>` : ""}`)}
        <p class="small muted esf-union">Solo se ve lo que está digitalizado o integrado en el explorador. Un cuadro claro puede tener colectas guardadas en herbarios que aún no las han publicado.</p>
      </div>`;
    $("#esf-volver", root).addEventListener("click", () => ctx.selectArea({ type: "pais", id: "VE", name: "Venezuela" }));
    $("#esf-plantas", root).addEventListener("click", () => ctx.analizar(area));
    root.scrollTop = 0;
  }

  return { OPACIDAD: 0.85, addLayers, pintar, leyendaHTML, bindVistas, menuHTML, bindMenu, resumenCuadro, panel };
}

/** Método en lenguaje llano, con los umbrales de los datos (menú del mapa y «Fuentes y método»). */
export function metodoHTML(M, total) {
  const u = M.umbrales;
  return `<ul class="plain-list">
    <li><b>Cuadros.</b> El país se divide en ${fmt(total)} cuadros de ${M.lado_km} × ${M.lado_km} km. Los trozos pequeños de costa o frontera se unen al cuadro vecino.</li>
    <li><b>Colectas.</b> ${fmt(M.ejemplares_en_cuadros)} ejemplares de GBIF y PteridoPortal con coordenada fiable, que equivalen a ${fmt(M.colectas)} colectas: los duplicados del mismo colector, número y especie cuentan una vez.</li>
    <li><b>Completitud.</b> Especies registradas entre las esperadas, según el estimador Chao1 (${esc(refIn("chao1"))}). Es una estimación prudente: la flora real puede ser mayor. Medir así el esfuerzo de muestreo sigue la idea de ${esc(refName("knowbr"))}.</li>
    <li><b>Estudios.</b> ${fmt(M.obras_localizadas.length)} obras regionales estudian un lugar que cabe en un cuadro. Otras ${fmt(M.obras_solo_amplias.length)} estudian un área mayor: cuentan como estudio en todos los cuadros que incluye, pero por sí solas los llevan como mucho a «${esc(NIVELES_CONOCIMIENTO[1].label)}», porque no dicen en qué cuadro se vio cada planta. Las ${fmt(M.obras_sin_sitio.length)} restantes solo dan el estado, o un lugar sin situar, y no cambian el nivel.</li>
    <li><b>Resumen.</b> <i>${esc(NIVELES_CONOCIMIENTO[3].label)}</i>: al menos ${u.dens_alta} colectas por 100 km² y completitud de ${u.comp_alta} % o más. <i>${esc(NIVELES_CONOCIMIENTO[2].label)}</i>: las mismas colectas y completitud de ${u.comp_media} % o más, o estudios con ${u.biblio_media} especies o más. <i>${esc(NIVELES_CONOCIMIENTO[1].label)}</i>: al menos ${u.dens_baja} colectas por 100 km², o estudios con ${u.biblio_baja} especies o más, también los de un área mayor. <i>${esc(NIVELES_CONOCIMIENTO[0].label)}</i>: el resto. Estos límites son una decisión de este proyecto.</li>
    <li><b>Límites.</b> Mide lo digitalizado y lo integrado en el explorador, no todo lo colectado. Los filtros de especies no cambian esta capa.</li>
  </ul>`;
}
