// =============================================================================
// «¿Dónde falta explorar?» (#/explorar, #/explorar?estado=AP): los cuadros prioritarios de la capa «Esfuerzo de
// muestreo» (data/esfuerzo.geojson) y la tarjeta de la portada. Todo sale de los datos de la capa; qué cuadro es
// prioritario se define en config.js → PRIORIDAD_EXPLORAR.
// =============================================================================
import { NIVELES_CONOCIMIENTO, PRIORIDAD_EXPLORAR, STATES } from "../config.js";
import { loadJSON } from "../store.js";
import { setQuery } from "../nav.js";
import { $, esc, fmt } from "../ui.js";

const PRIMEROS = 12;
let tok = 0;
export function destroy() { tok++; }

const cargar = () => loadJSON("layer_esfuerzo", "data/esfuerzo.geojson");
const enlace = (p) => `#/mapa?capas=esfuerzo&area=esfuerzo:${p.id}`;
const estados = (p) => p.est.map((s) => STATES[s] || s).join(", ");

/** Cuadros prioritarios: menos colectas por 100 km² primero; a igualdad, la última colecta más antigua. */
function prioritarios(G) {
  const minKm2 = PRIORIDAD_EXPLORAR.minTierra * G.meta.lado_km ** 2;
  return G.features.map((f) => f.properties).filter((p) => p.k <= PRIORIDAD_EXPLORAR.nivelMax && p.km2 >= minKm2)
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

const leyenda = () => `<ul class="stack-legend">${NIVELES_CONOCIMIENTO.map((n) => `<li><span class="sq esf-sq exp-sq" style="background:${n.color}"></span>${esc(n.label)}</li>`).join("")}</ul>`;

const faltan = (G) => G.meta.cuadros_por_nivel[0] + G.meta.cuadros_por_nivel[1];

/** Tarjeta de la portada. Se llena cuando llegan los datos; si no llegan, no aparece. */
export async function tarjetaPortada(el) {
  const G = await cargar().catch(() => null);
  if (!G || !el?.isConnected) return;
  el.innerHTML = `<a class="exp-tarjeta" href="#/explorar">
    <div><span class="entry-kicker">Exploración botánica</span>
      <h2>¿Dónde falta explorar?</h2>
      <p><b>${fmt(faltan(G))} de los ${fmt(G.features.length)}</b> cuadros de ${G.meta.lado_km} × ${G.meta.lado_km} km en que dividimos el país están poco explorados o casi sin explorar. Tu próxima salida de campo puede llenar uno.</p>
      <span class="entry-cta">Ver los lugares prioritarios →</span></div>
    ${miniMapa(G)}</a>`;
  el.hidden = false;
}

const tarjeta = (p) => `<li><a class="exp-cuadro" href="${enlace(p)}">
    <h3>${esc(estados(p))}</h3>
    ${p.mun.length ? `<p class="small">${esc(p.mun.join(", "))}</p>` : ""}
    <p class="exp-dato"><b>${fmt(p.n)}</b> ${p.n === 1 ? "colecta" : "colectas"} en ${fmt(p.km2)} km²</p>
    <p class="small muted">${p.y ? `Última colecta: ${p.y}` : "Sin colectas con coordenada fiable"}${p.b ? ` · ${fmt(p.b)} ${p.b === 1 ? "especie citada" : "especies citadas"} en estudios` : ""}</p>
  </a></li>`;

export async function render(root, { query }) {
  const t = ++tok;
  root.innerHTML = `<div class="page boot"><div class="spinner"></div></div>`;
  const G = await cargar();
  if (t !== tok) return;
  const M = G.meta, todos = prioritarios(G);
  const porEstado = new Map();
  for (const p of todos) for (const s of p.est) porEstado.set(s, (porEstado.get(s) || 0) + 1);
  const opciones = [...porEstado].sort(([a], [b]) => (STATES[a] || a).localeCompare(STATES[b] || b, "es"));
  let estado = porEstado.has(query.estado) ? query.estado : "", abierta = false;

  root.innerHTML = `<div class="page prose-page exp-page">
    <header><p class="entry-kicker">Exploración botánica</p>
      <h1>¿Dónde falta explorar?</h1>
      <p class="exp-lead">Dividimos Venezuela en ${fmt(G.features.length)} cuadros de ${M.lado_km} × ${M.lado_km} km. En <b>${fmt(faltan(G))}</b> la flora está poco explorada o casi sin explorar. Aquí están los lugares donde una colecta nueva aporta más.</p></header>
    <section class="exp-pais"><div id="exp-mapa"></div>
      <div><h2>El mapa de lo que falta</h2>
        <p>Cuanto más claro es el cuadro, menos se sabe de sus plantas. El borde rojo marca los prioritarios. Toca uno para ver sus colectas y sus estudios.</p>
        ${leyenda()}
        <p><a class="btn-ghost" href="#/mapa?capas=esfuerzo">Abrir el mapa completo</a></p></div></section>
    <section><h2>Lugares prioritarios</h2>
      <p>Son los <b>${fmt(todos.length)}</b> cuadros casi sin explorar, sin contar los trozos pequeños de costa y frontera. Primero van los que tienen menos colectas para su superficie.</p>
      <div class="list-tools exp-tools"><label>Estado <select id="exp-estado"><option value="">Todos (${fmt(todos.length)})</option>
        ${opciones.map(([s, n]) => `<option value="${esc(s)}"${s === estado ? " selected" : ""}>${esc(STATES[s] || s)} (${fmt(n)})</option>`).join("")}</select></label></div>
      <ul class="exp-lista" id="exp-lista" aria-live="polite"></ul>
      <button type="button" class="btn-ghost" id="exp-mas"></button></section>
    <section><h2>Cómo hacer que tu colecta cuente</h2>
      <p>Este mapa se llena con ejemplares de herbario publicados y con estudios de un lugar. Para que una colecta aparezca aquí necesita:</p>
      <ul>
        <li><b>Coordenada del sitio y su incertidumbre.</b> Sin ella, el ejemplar no se puede situar en un cuadro.</li>
        <li><b>Fecha, colector y número de colecta.</b> Permiten reconocer los duplicados de una misma planta repartidos entre herbarios.</li>
        <li><b>Localidad, estado y altitud en la etiqueta.</b> Con ellas se comprueba que la coordenada es correcta.</li>
        <li><b>Un herbario que publique sus datos</b> en GBIF o en PteridoPortal. Un ejemplar guardado y sin digitalizar no se ve.</li>
      </ul>
      <p>También ayuda publicar la lista de plantas de un lugar, o digitalizar colectas antiguas que ya están en un herbario.</p>
      <p>Antes de salir, infórmate de los permisos de colecta y pide autorización a las comunidades y a los dueños del terreno.</p></section>
    <section><h2>Qué significa y qué no</h2>
      <p>El mapa mide lo digitalizado y lo integrado en este explorador, no todo lo colectado. Un cuadro claro puede tener ejemplares en herbarios que aún no los han publicado. Tampoco dice que allí haya más especies, solo que se han registrado pocas plantas. <a href="#/fuentes?sec=esfuerzo">Cómo se calcula</a>.</p></section>
  </div>`;

  const pintar = () => {
    const L = estado ? todos.filter((p) => p.est.includes(estado)) : todos;
    $("#exp-mapa", root).innerHTML = miniMapa(G, { sel: new Set(L.map((p) => p.id)), enlaces: true });
    $("#exp-lista", root).innerHTML = (abierta ? L : L.slice(0, PRIMEROS)).map((p) => tarjeta(p)).join("");
    const mas = $("#exp-mas", root);
    mas.hidden = abierta || L.length <= PRIMEROS;
    mas.textContent = `Ver los ${fmt(L.length)} lugares`;
  };
  $("#exp-estado", root).addEventListener("change", (e) => { estado = e.target.value; abierta = false; setQuery({ estado }); pintar(); });
  $("#exp-mas", root).addEventListener("click", () => { abierta = true; pintar(); });
  pintar();
}
