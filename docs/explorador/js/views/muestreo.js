// =============================================================================
// «¿Dónde se ha muestreado la flora?» (#/muestreo, #/muestreo?orden=mas&estado=AP): los cuadros con más y con menos
// colectas de la capa «Esfuerzo de muestreo» (data/esfuerzo.geojson) y la tarjeta de la portada. Solo muestra datos:
// no recomienda lugares ni da consejos de colecta (decisión del autor, 2026-12-19).
// =============================================================================
import { MUESTREO_MIN_TIERRA, NIVELES_CONOCIMIENTO, STATES } from "../config.js";
import { loadJSON, getObras } from "../store.js";
import { setQuery } from "../nav.js";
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

/** Mapa en miniatura (SVG) con el nivel de cada cuadro. `sel`: ids resaltados. */
function miniMapa(G, { sel = null, enlaces = false } = {}) {
  const kx = Math.cos((7 * Math.PI) / 180), W = 640;
  const polis = (g) => (g.type === "Polygon" ? [g.coordinates] : g.coordinates);
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const f of G.features) for (const p of polis(f.geometry)) for (const [x, y] of p[0]) {
    x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
  }
  const e = W / ((x1 - x0) * kx), H = Math.ceil((y1 - y0) * e);
  const camino = (g) => polis(g).flat().map((an) => {
    let d = "", previo = "";
    for (const [x, y] of an) {
      const pt = `${((x - x0) * kx * e).toFixed(1)} ${((y1 - y) * e).toFixed(1)}`;
      if (pt !== previo) { d += `${d ? "L" : "M"}${pt}`; previo = pt; }
    }
    return `${d}Z`;
  }).join("");
  const piezas = G.features.map(({ geometry, properties: p }) => {
    const marca = sel?.has(p.id);
    const path = `<path d="${camino(geometry)}" fill="${NIVELES_CONOCIMIENTO[p.k].color}"${marca ? ' class="pri"' : ""}/>`;
    // Los enlaces del mapa repiten los de la lista: se dejan fuera del tabulador
    return [marca, enlaces ? `<a href="${enlace(p)}" tabindex="-1">${path.replace("/>", `><title>${esc(estados(p))}: ${esc(NIVELES_CONOCIMIENTO[p.k].label)}, ${fmt(p.n)} ${p.n === 1 ? "colecta" : "colectas"}</title></path>`)}</a>` : path];
  });
  // Los resaltados se dibujan al final para que su borde no quede tapado
  const orden = [...piezas.filter(([m]) => !m), ...piezas.filter(([m]) => m)].map(([, s]) => s).join("");
  return `<svg class="exp-mapa" viewBox="-2 -2 ${W + 4} ${H + 4}" role="img" aria-label="Mapa de Venezuela en cuadros de ${G.meta.lado_km} km, más oscuros cuanto más explorados">${orden}</svg>`;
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

const tarjeta = (p) => `<li><a class="exp-cuadro" href="${enlace(p)}">
    <h3>${esc(estados(p))}</h3>
    ${p.mun.length ? `<p class="small">${esc(p.mun.join(", "))}</p>` : ""}
    <p class="exp-dato"><b>${fmt(p.n)}</b> ${p.n === 1 ? "colecta" : "colectas"} en ${fmt(p.km2)} km²</p>
    <p class="small muted">${p.y ? `Última colecta: ${p.y}` : "Sin colectas con coordenada fiable"}${p.b ? ` · ${fmt(p.b)} ${p.b === 1 ? "especie citada" : "especies citadas"} en estudios del lugar` : ""}</p>
    <p class="small"><span class="sq esf-sq exp-sq" style="background:${NIVELES_CONOCIMIENTO[p.k].color}"></span>${esc(NIVELES_CONOCIMIENTO[p.k].label)}</p>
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
  // Obras de área amplia: dan la planta por estado o región, no por lugar
  const amplias = M.obras_solo_amplias.map((id) => obras.get(id)).filter(Boolean).sort((a, b) => b.n_en_base - a.n_en_base);
  const cuadrosDe = (id) => G.features.filter((f) => f.properties.am.includes(id)).length;
  // Obras que sitúan solo una parte de sus especies en un lugar (p. ej. la Flora de los Llanos, en sus reservas forestales)
  const mixtas = M.obras_localizadas.filter((id) => obras.has(id) && cuadrosDe(id)).map((id) => obras.get(id)).sort((a, b) => cuadrosDe(b.id_obra) - cuadrosDe(a.id_obra));

  root.innerHTML = `<div class="page prose-page exp-page">
    <header><p class="entry-kicker">Esfuerzo de muestreo</p>
      <h1>¿Dónde se ha muestreado la flora?</h1>
      <p class="exp-lead">El país dividido en ${fmt(G.features.length)} cuadros de ${M.lado_km} × ${M.lado_km} km, según las colectas de herbario y los estudios publicados de cada lugar.</p></header>
    <section class="exp-pais"><div id="exp-mapa"></div>
      <div><h2>El mapa</h2>
        <p>Cuanto más oscuro es el cuadro, más muestreado está. Toca uno para ver sus colectas y sus estudios. El borde rojo marca los de la lista de abajo.</p>
        ${barras(G)}
        <p><a class="btn-ghost" href="#/mapa?capas=esfuerzo">Abrir el mapa completo</a></p></div></section>
    <section><h2>Cuadros con más y con menos colectas</h2>
      <p>Ordenados por colectas de herbario para su superficie. No entran los trozos pequeños de costa y frontera.</p>
      <div class="list-tools exp-tools">
        <div class="seg esf-vistas" role="radiogroup" aria-label="Orden de la lista">${ORDENES.map(([id, l]) => `<button type="button" role="radio" data-orden="${id}">${l}</button>`).join("")}</div>
        <label>Estado <select id="exp-estado"><option value="">Todos (${fmt(todos.length)})</option>
        ${opciones.map(([s, n]) => `<option value="${esc(s)}"${s === estado ? " selected" : ""}>${esc(STATES[s] || s)} (${fmt(n)})</option>`).join("")}</select></label></div>
      <ul class="exp-lista" id="exp-lista"></ul>
      <button type="button" class="btn-ghost" id="exp-mas"></button></section>
    <section><h2>Obras que no dan el lugar exacto</h2>
      <p>${fmt(amplias.length)} obras estudian áreas más grandes que un cuadro. ${amplias[0] ? `La que más especies cita es ${esc(amplias[0].cita_corta)}: ${fmt(amplias[0].n_en_base)} especies, en un área que abarca ${fmt(cuadrosDe(amplias[0].id_obra))} cuadros.` : ""}</p>
      <p>Estas obras dicen en qué estado o región está cada planta, pero no en qué cuadro. Por eso aparecen en la ficha de los cuadros que abarcan, pero no cambian su color. Un cuadro claro dentro de esas áreas puede estar más estudiado de lo que se ve.</p>
      ${mixtas[0] ? `<p>Otras ${fmt(mixtas.length)} obras dan el lugar de algunas plantas y de las demás solo un área grande. La más extensa es ${esc(mixtas[0].cita_corta)}: ${fmt(mixtas[0].n_en_base)} especies en ${fmt(cuadrosDe(mixtas[0].id_obra))} cuadros. Solo cambian el color las plantas con un lugar que cabe en un cuadro.</p>` : ""}
      <details class="method"><summary>Ver las ${fmt(amplias.length)} obras</summary><ul class="plain-list esf-obras">${amplias.map((o) => `<li>${esc(o.cita_completa)} <b>${fmt(o.n_en_base)} especies, ${fmt(cuadrosDe(o.id_obra))} cuadros</b></li>`).join("")}</ul></details></section>
    <section><h2>Qué mide</h2>
      <p>Mide lo digitalizado y lo integrado en este explorador, no todo lo colectado. Un cuadro claro puede tener ejemplares en herbarios que no los han publicado. Tampoco indica cuántas especies viven allí. <a href="#/fuentes?sec=esfuerzo">Cómo se calcula</a>.</p></section>
  </div>`;

  const pintar = () => {
    const L = estado ? todos.filter((p) => p.est.includes(estado)) : todos;
    const O = orden === "mas" ? [...L].reverse() : L, visibles = abierta ? O : O.slice(0, PRIMEROS);
    $("#exp-mapa", root).innerHTML = miniMapa(G, { sel: new Set(abierta && !estado ? [] : visibles.map((p) => p.id)), enlaces: true });
    $("#exp-lista", root).innerHTML = visibles.map((p) => tarjeta(p)).join("");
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
