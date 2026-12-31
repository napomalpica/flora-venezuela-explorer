// =============================================================================
// Mapa de Venezuela por estados dibujado en SVG, para los navegadores que no pueden mostrar el mapa interactivo
// (MapLibre necesita WebGL): vista «Mapa» (views/mapa_sinwebgl.js) y ficha de especie (views/taxon.js).
// La proyección la usa también el mapa en miniatura del muestreo (views/muestreo.js).
// =============================================================================
import { ESEQUIBO, STATES } from "./config.js";
import { loadJSON } from "./store.js";
import { esc } from "./ui.js";

/** ¿Puede este navegador dibujar el mapa interactivo? */
export function hayWebGL() {
  try {
    const c = document.createElement("canvas"), g = c.getContext("webgl2") || c.getContext("webgl");
    g?.getExtension("WEBGL_lose_context")?.loseContext();   // el navegador admite pocos contextos a la vez
    return !!g;
  } catch { return false; }
}

const polis = (g) => (g.type === "Polygon" ? [g.coordinates] : g.coordinates);
/** Proyección simple (grados, corregidos a 7° N) de unas geometrías en un ancho de W: { H, camino(geom), punto([lon, lat]) } */
export function proyectar(geoms, W) {
  const kx = Math.cos((7 * Math.PI) / 180);
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const g of geoms) for (const p of polis(g)) for (const [x, y] of p[0]) {
    x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
  }
  const e = W / ((x1 - x0) * kx);
  const punto = ([x, y]) => [((x - x0) * kx * e).toFixed(1), ((y1 - y) * e).toFixed(1)];
  const camino = (g) => polis(g).flat().map((an) => {
    let d = "", previo = "";
    for (const c of an) {
      const pt = punto(c).join(" ");
      if (pt !== previo) { d += `${d ? "L" : "M"}${pt}`; previo = pt; }
    }
    return `${d}Z`;
  }).join("");
  return { H: Math.ceil((y1 - y0) * e), camino, punto };
}

/**
 * SVG de los estados y la Guayana Esequiba rayada. `estilo(id)` → { color, borde, titulo }; `botones`: cada estado
 * se puede pulsar (data-estado); `puntos` = [[lon, lat, color]].
 */
export async function svgEstados({ estilo, etiqueta, botones = false, puntos = [], sel = "" }) {
  const [E, Q] = await Promise.all([loadJSON("estados"), loadJSON("esequibo").catch(() => null)]);
  const W = 640, zona = Q?.features[0];
  const P = proyectar([...E.features, ...(zona ? [zona] : [])].map((f) => f.geometry), W);
  const estados = E.features.map((f) => {
    const id = f.properties.id, s = estilo(id);
    return [id === sel, `<path d="${P.camino(f.geometry)}" fill="${s.color}"${s.borde ? ` style="stroke:${s.borde};stroke-width:2;stroke-dasharray:4 2"` : ""}${id === sel ? ' class="sel"' : ""}${botones ? ` data-estado="${esc(id)}"` : ""}><title>${esc(STATES[id] || f.properties.name)}: ${esc(s.titulo)}</title></path>`];
  }).sort((a, b) => a[0] - b[0]).map((x) => x[1]).join("");   // el elegido, encima
  const rotulo = zona ? P.punto(zona.properties.rotulo) : null;
  const guayana = zona ? `<path d="${P.camino(zona.geometry)}" fill="url(#est-raya)" class="esequibo"/><text x="${rotulo[0]}" y="${rotulo[1]}" text-anchor="middle">${[ESEQUIBO.nombre, ...ESEQUIBO.rotulo].flatMap((t) => t.split(/ (?=en |Esequiba)/)).map((t, i) => `<tspan x="${rotulo[0]}" dy="${i ? 13 : -13}">${esc(t)}</tspan>`).join("")}</text>` : "";
  const pts = puntos.map(([lon, lat, c]) => { const [x, y] = P.punto([lon, lat]); return `<circle cx="${x}" cy="${y}" r="3.4" fill="${c}"/>`; }).join("");
  return `<svg class="mapa-estatico" viewBox="-3 -3 ${W + 6} ${P.H + 6}" role="img" aria-label="${esc(etiqueta)}">
    <defs><pattern id="est-raya" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M1 0V7" style="stroke:#6b6b62;stroke-width:1"/></pattern></defs>${guayana}${estados}${pts}</svg>`;
}

const PASOS = `<details class="method"><summary>Cómo activarlo</summary><ol>
  <li>En los ajustes del navegador, busca «aceleración», activa la aceleración gráfica o por hardware y reinícialo.</li>
  <li>Actualiza el navegador, o prueba con otro.</li>
  <li>Si el equipo es prestado o de una sala de computación, puede que esté desactivado por quien lo administra.</li></ol></details>`;
/** Por qué no se ve el mapa interactivo y qué hacer. */
export const avisoSinWebGL = () => `<div class="aviso-webgl" role="status"><strong>Este navegador no puede mostrar el mapa interactivo.</strong>
  <p>El mapa necesita WebGL, una función gráfica que aquí está desactivada o no existe. En su lugar se muestra un mapa sencillo por estados.</p>${PASOS}</div>`;
