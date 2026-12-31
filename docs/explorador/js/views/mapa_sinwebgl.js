// =============================================================================
// Vista «Mapa» cuando el navegador no tiene WebGL: mapa por estados en SVG, con las mismas cifras que el mapa y el
// panel de siempre. Al elegir un estado se ven sus plantas registradas y posibles, y se descarga su lista en Excel.
// Los cálculos son los de mapa.js, que llegan en `ctx`.
// =============================================================================
import { ESEQUIBO, POSIBLES_ESTADO_ENTERO, STATES } from "../config.js";
import { analyzeSelection } from "../analisis.js";
import { presenceClass } from "../evidence.js";
import { setQuery } from "../nav.js";
import { svgEstados, avisoSinWebGL } from "../mapa_estatico.js";
import { $, $$, esc, fmt, ICONS } from "../ui.js";

export async function renderSinWebGL(root, query, ctx) {
  const { S } = ctx, tok = S.token, V = ctx.stateValues(), br = ctx.breaks(Object.values(V)), n = Object.values(V);
  const filtro = ctx.filterSentence();
  root.innerHTML = `<div class="page prose-page sinwebgl">
    <header><h1>Mapa de la flora de Venezuela</h1></header>
    ${avisoSinWebGL()}
    <section><h2>Especies por estado</h2>
      <p>Plantas registradas${filtro} en cada estado. Elige uno en el mapa o en la lista para ver sus cifras y descargar sus plantas.</p>
      ${filtro ? `<p><button type="button" class="btn-ghost" id="sg-sinfiltro">Quitar el filtro</button></p>` : ""}
      <div class="exp-pais"><div id="sg-mapa"></div><div>
        <label>Estado <select id="sg-estado"><option value="">Elige un estado</option>${Object.keys(V).sort((a, b) => STATES[a].localeCompare(STATES[b], "es")).map((s) => `<option value="${s}">${esc(STATES[s])}</option>`).join("")}</select></label>
        <div id="sg-ficha" aria-live="polite"></div></div></div>
      <div class="ramp sg-ramp">${ctx.RAMP.slice(0, br.length + 1).map((c) => `<span style="background:${c}"></span>`).join("")}</div>
      <div class="ramp-l sg-ramp"><span>${fmt(Math.min(...n))} especies</span><span>${fmt(Math.max(...n))}</span></div>
      <p class="small muted">${esc(ESEQUIBO.nota)}</p></section>
    <section><h2>Otras formas de explorar</h2><ul class="plain-list">
      <li><a href="#/especies">Buscar plantas y filtrarlas</a></li><li><a href="#/familias">Ver las familias</a></li><li><a href="#/muestreo">Dónde se ha muestreado la flora</a></li></ul></section></div>`;

  let actual = "", turno = 0;
  const pintar = async () => {
    const svg = await svgEstados({ sel: actual, botones: true, etiqueta: "Mapa de Venezuela por estados, más oscuros cuantas más especies registradas",
      estilo: (id) => ({ color: V[id] ? ctx.colorFor(V[id], br) : "#eee", titulo: `${fmt(V[id] || 0)} especies` }) });
    if (tok !== S.token) return;
    $("#sg-mapa", root).innerHTML = svg;
    $$("[data-estado]", root).forEach((p) => p.addEventListener("click", () => elegir(p.dataset.estado)));
  };
  async function elegir(st) {
    if (!STATES[st]) st = "";
    actual = st;
    const t = ++turno, ficha = $("#sg-ficha", root);
    $("#sg-estado", root).value = st;
    setQuery({ ...S.filters, area: st ? `estado:${st}` : "" });
    pintar();
    if (!st) { ficha.innerHTML = ""; return; }
    ficha.innerHTML = `<div class="panel-loading"><div class="spinner"></div></div>`;
    try {
      const report = await analyzeSelection({ items: [{ tipo: "estado", id: st }], recorte: {} });
      const sel = await ctx.prepararZona({ type: "custom", id: "custom", name: STATES[st], report, opts: { disabledWorks: new Set(), includeNoAlt: false } });
      if (t !== turno || tok !== S.token) return;
      const c = { area: 0, potencial: 0 };
      for (const id of sel) { const k = presenceClass(S.evMap.get(id)); if (k in c) c[k]++; }
      ficha.innerHTML = `<h3>${esc(STATES[st])}</h3>
        <p class="cifra"><b>${fmt(c.area)}</b> ${c.area === 1 ? "planta registrada" : "plantas registradas"}</p>
        ${c.potencial ? `<p><b>${fmt(c.potencial)}</b> posibles, sin confirmar. ${POSIBLES_ESTADO_ENTERO}</p>` : ""}
        <p><button type="button" class="btn-primary" id="sg-excel">${ICONS.download} Descargar Excel</button></p>
        <p class="small muted">El Excel trae todas las plantas del estado y una hoja que explica cada columna.</p>`;
      $("#sg-excel", ficha).addEventListener("click", (e) => ctx.exportExcel(sel, e.currentTarget));
    } catch (err) {
      console.error(err);
      if (t === turno) ficha.innerHTML = `<p>No se pudieron cargar las plantas de este estado. Comprueba tu conexión y vuelve a intentarlo.</p>`;
    }
  }
  $("#sg-estado", root).addEventListener("change", (e) => elegir(e.target.value));
  $("#sg-sinfiltro", root)?.addEventListener("click", () => { location.hash = "#/mapa"; });
  const pedido = /^estado:/.test(query.area || "") ? query.area.slice(7) : /^estado:\w+$/.test(query.zona || "") ? query.zona.slice(7) : "";
  await elegir(pedido);
}
