// =============================================================================
// «¿Dónde se ha muestreado la flora?» (#/muestreo, #/muestreo?orden=mas&estado=AP): los cuadros con más y con menos
// colectas de la capa «Esfuerzo de muestreo» (data/esfuerzo.geojson) y la tarjeta de la portada. Solo muestra datos:
// no recomienda lugares ni da consejos de colecta (decisión del autor, 2026-12-19).
// =============================================================================
import { MUESTREO_MIN_TIERRA, NIVELES_CONOCIMIENTO, NIVEL_POR_ESTUDIOS, STATES } from "../config.js";
import { loadJSON, getObras } from "../store.js";
import { setQuery } from "../nav.js";
import { proyectar } from "../mapa_estatico.js";
import { $, $$, esc, fmt, barList } from "../ui.js";

const PRIMEROS = 12;
let tok = 0;
export function destroy() { tok++; }

const cargar = () => loadJSON("layer_esfuerzo", "data/esfuerzo.geojson");
const enlace = (p) => `#/mapa?capas=esfuerzo&area=esfuerzo:${p.id}`;
const estados = (p) => p.est.map((s) => STATES[s] || s).join(", ");

/** Cuadros con tierra suficiente, de menos a más colectas por superficie (a igualdad, la última más antigua). */
function ordenados(G) {
  const minKm2 = MUESTREO_MIN_TIERRA * G.meta.lado_km ** 2;
  return G.features.map((f) => f.properties).filter((p) => p.km2 >= minKm2)
    .sort((a, b) => a.n / a.km2 - b.n / b.km2 || (a.y ?? 0) - (b.y ?? 0) || a.id - b.id);
}

/** Mapa en miniatura (SVG) con el nivel de cada cuadro. `sel`: ids resaltados; `trama`: raya los que deben su nivel a los estudios. */
function miniMapa(G, { sel = null, enlaces = false, trama = false } = {}) {
  const W = 640, { H, camino } = proyectar(G.features.map((f) => f.geometry), W);
  const piezas = G.features.map(({ geometry, properties: p }) => {
    const marca = sel?.has(p.id);
    const path = `<path d="${camino(geometry)}" fill="${NIVELES_CONOCIMIENTO[p.k].color}"${marca ? ' class="pri"' : ""}/>`;
    // Los enlaces del mapa repiten los de la lista: se dejan fuera del tabulador
    return [marca, enlaces ? `<a href="${enlace(p)}" tabindex="-1">${path.replace("/>", `><title>${esc(estados(p))}: ${esc(NIVELES_CONOCIMIENTO[p.k].label)}, ${fmt(p.n)} ${p.n === 1 ? "colecta" : "colectas"}</title></path>`)}</a>` : path];
  });
  const rayados = trama ? `<path class="trama" d="${G.features.filter((f) => f.properties.kb).map((f) => camino(f.geometry)).join("")}" fill="url(#esf-raya)"/>` : "";
  const def = trama ? `<defs><pattern id="esf-raya" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)"><path d="M1 0V6" style="stroke:#282d1e;stroke-opacity:.55;stroke-width:1"/></pattern></defs>` : "";
  // Los resaltados se dibujan al final para que su borde no quede tapado
  const orden = [...piezas.filter(([m]) => !m), ...piezas.filter(([m]) => m)].map(([, s]) => s).join("") + rayados;
  return `<svg class="exp-mapa" viewBox="-2 -2 ${W + 4} ${H + 4}" role="img" aria-label="Mapa de Venezuela en cuadros de ${G.meta.lado_km} km, más oscuros cuanto más explorados">${def}${orden}</svg>`;
}

const barras = (G) => barList(NIVELES_CONOCIMIENTO.map((n, i) => ({ label: n.label, value: G.meta.cuadros_por_nivel[i], color: n.color })), { total: G.features.length });

/** Tarjeta de la portada. Se llena cuando llegan los datos; si no llegan, no aparece. */
export async function tarjetaPortada(el) {
  const G = await cargar().catch(() => null);
  if (!G || !el?.isConnected) return;
  const N = G.meta.cuadros_por_nivel;
  el.innerHTML = `<a class="exp-tarjeta" href="#/muestreo">
    <div><span class="entry-kicker">Esfuerzo de muestreo</span>
      <h2>¿Dónde se ha muestreado la flora?</h2>
      <p>De los ${fmt(G.features.length)} cuadros de ${G.meta.lado_km} × ${G.meta.lado_km} km del país, <b>${fmt(N[2] + N[3])}</b> tienen una base de colectas o estudios y <b>${fmt(N[0] + N[1])}</b> están poco explorados o casi sin explorar.</p>
      <span class="entry-cta">Ver dónde hay más y menos muestreo →</span></div>
    ${miniMapa(G)}</a>`;
  el.hidden = false;
}

// «2 estudios de un área mayor lo incluyen: Duno de Stefano et al. (2007), Aymard (2017)»
function estudiosDe(p, obras) {
  const cita = (L) => L.slice(0, 3).map(([id]) => obras.get(id)?.cita_corta || id).join(", ") + (L.length > 3 ? ` y ${fmt(L.length - 3)} más` : "");
  const am = p.am.filter(([id]) => !p.ob.some(([o]) => o === id)), una = (L, a, b) => `${fmt(L.length)} ${L.length === 1 ? a : b}`;
  return [p.ob.length ? `${una(p.ob, "estudio del lugar", "estudios del lugar")}: ${cita(p.ob)}` : "", am.length ? `${una(am, "estudio de un área mayor", "estudios de un área mayor")}: ${cita(am)}` : ""]
    .filter(Boolean).join(". ") || "Ningún estudio en el explorador";
}

const tarjeta = (p, obras) => `<li><a class="exp-cuadro" href="${enlace(p)}">
    <h3>${esc(estados(p))}</h3>
    ${p.mun.length ? `<p class="small">${esc(p.mun.join(", "))}</p>` : ""}
    <p class="exp-dato"><b>${fmt(p.n)}</b> ${p.n === 1 ? "colecta" : "colectas"} en ${fmt(p.km2)} km²</p>
    <p class="small muted">${p.y ? `Última colecta: ${p.y}` : "Sin colectas con coordenada fiable"}</p>
    <p class="small muted">${esc(estudiosDe(p, obras))}</p>
    <p class="small"><span class="sq esf-sq exp-sq${p.kb ? " esf-trama" : ""}" style="background-color:${NIVELES_CONOCIMIENTO[p.k].color}"></span>${esc(NIVELES_CONOCIMIENTO[p.k].label)}${p.kb ? ` (${esc(NIVEL_POR_ESTUDIOS.corto)})` : ""}</p>
  </a></li>`;

const ORDENES = [["menos", "Menos muestreados"], ["mas", "Más muestreados"]];

export async function render(root, { query }) {
  const t = ++tok;
  root.innerHTML = `<div class="page boot"><div class="spinner"></div></div>`;
  const [G, obras] = await Promise.all([cargar(), getObras()]);
  if (t !== tok) return;
  const M = G.meta, todos = ordenados(G);
  const porEstado = new Map();
  for (const p of todos) for (const s of p.est) porEstado.set(s, (porEstado.get(s) || 0) + 1);
  const opciones = [...porEstado].sort(([a], [b]) => (STATES[a] || a).localeCompare(STATES[b] || b, "es"));
  let estado = porEstado.has(query.estado) ? query.estado : "", orden = query.orden === "mas" ? "mas" : "menos", abierta = false;
  // Obras que estudian un área mayor que un cuadro
  const amplias = M.obras_solo_amplias.map((id) => obras.get(id)).filter(Boolean).sort((a, b) => b.n_en_base - a.n_en_base);
  const cuadrosDe = (id) => G.features.filter((f) => f.properties.am.some(([o]) => o === id)).length;
  const conSitio = (id) => G.features.filter((f) => f.properties.ob.some(([o]) => o === id)).length;
  const enCuadros = (n) => `${fmt(n)} ${n === 1 ? "cuadro" : "cuadros"}`;
  // Obras con lugares de distinto tamaño: un cerro cabe en un cuadro; la Gran Sabana o los Llanos, no
  const mixtas = Object.keys(M.especies_situadas).filter((id) => obras.has(id)).map((id) => obras.get(id)).sort((a, b) => M.especies_situadas[b.id_obra][0] - M.especies_situadas[a.id_obra][0]);

  root.innerHTML = `<div class="page prose-page exp-page">
    <header><p class="entry-kicker">Esfuerzo de muestreo</p>
      <h1>¿Dónde se ha muestreado la flora?</h1>
      <p class="exp-lead">El país dividido en ${fmt(G.features.length)} cuadros de ${M.lado_km} × ${M.lado_km} km, según las colectas de herbario y los estudios publicados de cada lugar.</p></header>
    <section class="exp-pais"><div id="exp-mapa"></div>
      <div><h2>El mapa</h2>
        <p>Cuanto más oscuro es el cuadro, más muestreado está. Toca uno para ver sus colectas y sus estudios. El borde rojo marca los de la lista de abajo.</p>
        ${barras(G)}
        <p class="small"><span class="sq esf-sq exp-sq esf-trama"></span>${esc(NIVEL_POR_ESTUDIOS.label)} (${fmt(G.features.filter((f) => f.properties.kb).length)} cuadros). ${esc(NIVEL_POR_ESTUDIOS.nota)} Por eso un cuadro sin colectas puede tener un nivel más alto que otro con algunas.</p>
        <p><a class="btn-ghost" href="#/mapa?capas=esfuerzo">Abrir el mapa completo</a></p></div></section>
    <section><h2>Cuadros con más y con menos colectas</h2>
      <p>Ordenados por colectas de herbario para su superficie. No entran los trozos pequeños de costa y frontera.</p>
      <div class="list-tools exp-tools">
        <div class="seg esf-vistas" role="radiogroup" aria-label="Orden de la lista">${ORDENES.map(([id, l]) => `<button type="button" role="radio" data-orden="${id}">${l}</button>`).join("")}</div>
        <label>Estado <select id="exp-estado"><option value="">Todos (${fmt(todos.length)})</option>
        ${opciones.map(([s, n]) => `<option value="${esc(s)}"${s === estado ? " selected" : ""}>${esc(STATES[s] || s)} (${fmt(n)})</option>`).join("")}</select></label></div>
      <ul class="exp-lista" id="exp-lista"></ul>
      <button type="button" class="btn-ghost" id="exp-mas"></button></section>
    <section><h2>Estudios de áreas grandes</h2>
      <p>Hay estudios publicados en <b>${fmt(G.features.filter((f) => f.properties.e).length)}</b> de los ${fmt(G.features.length)} cuadros. En ${fmt(G.features.filter((f) => f.properties.e === 1).length)} de ellos, los estudios son solo de un área mayor que el cuadro, como una cuenca o una región.</p>
      <p>Esos estudios cuentan en todos los cuadros que incluye su área. Como no dicen en qué cuadro se vio cada planta, por sí solos llevan el cuadro como mucho a «${esc(NIVELES_CONOCIMIENTO[1].label)}».</p>
      ${mixtas.length ? `<details class="method"><summary>${fmt(mixtas.length)} obras nombran lugares de distinto tamaño</summary>
        <p class="small">Los lugares pequeños, como un cerro o un pueblo, se sitúan en su cuadro. Los grandes, como la Gran Sabana, cuentan como área mayor.</p>
        <ul class="plain-list esf-obras">${mixtas.map((o) => { const [a, n] = M.especies_situadas[o.id_obra]; return `<li>${esc(o.cita_completa)} <b>${fmt(a)} de ${fmt(n)} especies con un lugar situado, en ${enCuadros(conSitio(o.id_obra))}</b></li>`; }).join("")}</ul></details>` : ""}
      <details class="method"><summary>${fmt(amplias.length)} obras estudian solo un área mayor que un cuadro</summary><ul class="plain-list esf-obras">${amplias.map((o) => `<li>${esc(o.cita_completa)} <b>${fmt(o.n_en_base)} especies, ${enCuadros(cuadrosDe(o.id_obra))}</b></li>`).join("")}</ul></details></section>
    <section><h2>Qué mide</h2>
      <p>Mide lo digitalizado y lo integrado en este explorador, no todo lo colectado. Un cuadro claro puede tener ejemplares en herbarios que no los han publicado. Tampoco indica cuántas especies viven allí. <a href="#/fuentes?sec=esfuerzo">Cómo se calcula</a>.</p></section>
  </div>`;

  const pintar = () => {
    const L = estado ? todos.filter((p) => p.est.includes(estado)) : todos;
    const O = orden === "mas" ? [...L].reverse() : L, visibles = abierta ? O : O.slice(0, PRIMEROS);
    $("#exp-mapa", root).innerHTML = miniMapa(G, { sel: new Set(abierta && !estado ? [] : visibles.map((p) => p.id)), enlaces: true, trama: true });
    $("#exp-lista", root).innerHTML = visibles.map((p) => tarjeta(p, obras)).join("");
    $$("[data-orden]", root).forEach((b) => { const on = b.dataset.orden === orden; b.classList.toggle("on", on); b.setAttribute("aria-checked", String(on)); });
    const mas = $("#exp-mas", root);
    mas.hidden = abierta || O.length <= PRIMEROS;
    mas.textContent = `Ver los ${fmt(O.length)} cuadros`;
  };
  const cambiar = () => { abierta = false; setQuery({ orden: orden === "mas" ? orden : "", estado }); pintar(); };
  $("#exp-estado", root).addEventListener("change", (e) => { estado = e.target.value; cambiar(); });
  $$("[data-orden]", root).forEach((b) => b.addEventListener("click", () => { orden = b.dataset.orden; cambiar(); }));
  $("#exp-mas", root).addEventListener("click", () => { abierta = true; pintar(); });
  pintar();
}
