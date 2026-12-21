// =============================================================================
// Capa «Mapa de calor»: dónde se concentran las plantas elegidas en el filtro (endémicas, amenazadas…).
// Cuenta especies distintas con ejemplares cerca de cada lugar (calor.js), solo con los puntos GPS publicados.
// Radio, colores y accesos rápidos: config.js → CALOR.
// =============================================================================
import { CALOR } from "../config.js";
import { getGpsPoints } from "../store.js";
import { $$, esc, fmt } from "../ui.js";
import { crearRejilla, contarEspecies } from "../calor.js";

const ESCALA = 5;   // píxeles de la imagen por celda (recorte por la línea de los estados)
const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const PARADAS = CALOR.rampa.map(rgb);

function color(t) {   // t en 0-1
  const x = Math.min(1, t) * (PARADAS.length - 1), i = Math.min(PARADAS.length - 2, Math.floor(x)), f = x - i;
  return PARADAS[i].map((c, k) => Math.round(c + (PARADAS[i + 1][k] - c) * f));
}

export function createCalor(ctx) {
  const { S } = ctx;
  let G = null, porEspecie = null, R = null;   // rejilla, puntos por especie y último resultado

  const poligonos = () => S.geo.estados.features.flatMap(({ geometry: g }) => (g.type === "Polygon" ? [g.coordinates] : g.coordinates));

  async function preparar() {
    if (porEspecie) return;
    const { points } = await getGpsPoints();
    const m = new Map();
    for (const p of points) { const l = m.get(p[0]); if (l) l.push(p); else m.set(p[0], [p]); }
    let b = [180, 90, -180, -90];
    for (const pol of poligonos()) for (const [x, y] of pol[0]) b = [Math.min(b[0], x), Math.min(b[1], y), Math.max(b[2], x), Math.max(b[3], y)];
    G = crearRejilla(b, CALOR.paso);
    // Máscara: la capa de estados. Un color en el mar o en otro país no tendría sentido
    G.mascara = document.createElement("canvas");
    G.mascara.width = G.nx * ESCALA; G.mascara.height = G.ny * ESCALA;
    const x = G.mascara.getContext("2d"), k = ESCALA / G.paso;
    const yM = (lat) => Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360)) * (180 / Math.PI);
    for (const pol of poligonos()) {
      x.beginPath();
      for (const anillo of pol) { anillo.forEach(([lon, lat], i) => x[i ? "lineTo" : "moveTo"]((lon - G.x0) * k, (G.y1 - yM(lat)) * k)); x.closePath(); }
      x.fill("evenodd");
    }
    // Celdas cuyo centro está en el territorio: solo ellas fijan el máximo de la escala
    const px = x.getImageData(0, 0, G.mascara.width, G.mascara.height).data, h = ESCALA >> 1;
    G.dentro = Uint8Array.from({ length: G.nx * G.ny }, (_, c) => (px[((Math.floor(c / G.nx) * ESCALA + h) * G.mascara.width + (c % G.nx) * ESCALA + h) * 4 + 3] ? 1 : 0));
    porEspecie = m;
  }

  function imagen() {
    const { valores, especies } = contarEspecies(G, porEspecie, S.filteredIds, CALOR.radioKm);
    const max = valores.reduce((a, v, c) => (G.dentro[c] && v > a ? v : a), 0);
    R = { valores, especies, max };
    const peq = document.createElement("canvas");
    peq.width = G.nx; peq.height = G.ny;
    const px = peq.getContext("2d"), im = px.createImageData(G.nx, G.ny);
    valores.forEach((v, c) => {
      if (!v) return;
      const t = Math.sqrt(v / (max || 1));
      im.data.set([...color(t), Math.round(255 * (0.55 + 0.4 * Math.min(1, t)))], c * 4);
    });
    px.putImageData(im, 0, 0);
    const c = document.createElement("canvas");
    c.width = G.mascara.width; c.height = G.mascara.height;
    const x = c.getContext("2d");
    x.imageSmoothingQuality = "high";
    x.filter = `blur(${ESCALA * 1.5}px)`;   // solo suaviza el dibujo; el número al pasar el ratón es el exacto
    x.drawImage(peq, 0, 0, c.width, c.height);
    x.filter = "none";
    x.globalCompositeOperation = "destination-in";
    x.drawImage(G.mascara, 0, 0);
    return c.toDataURL();
  }

  async function activar(before) {
    await preparar();
    const m = S.map;
    if (!m || m.getSource("src-calor")) return;
    m.addSource("src-calor", { type: "image", url: imagen(), coordinates: G.esquinas });
    m.addSource("src-calor-est", { type: "geojson", data: S.geo.estados, promoteId: "id" });
    m.addLayer({ id: "calor-img", type: "raster", source: "src-calor", paint: { "raster-opacity": S.opacity.calor ?? 1, "raster-fade-duration": 0 } }, before);
    // Los estados siguen respondiendo al clic, como en la riqueza por estado
    m.addLayer({ id: "calor-fill", type: "fill", source: "src-calor-est", paint: { "fill-opacity": 0 } }, before);
    m.addLayer({ id: "calor-line", type: "line", source: "src-calor-est", paint: { "line-color": "#ffffff", "line-width": 1 } }, before);
  }

  function pintar() {   // el filtro cambió
    if (S.active.has("calor")) S.map?.getSource("src-calor")?.updateImage({ url: imagen(), coordinates: G.esquinas });
  }

  function resumen({ lng, lat }) {
    if (!R) return "";
    const n = R.valores[G.fila(lat) * G.nx + G.columna(lng)] || 0;
    return n ? `<b>${fmt(n)}</b> ${n === 1 ? "especie" : "especies"} con ejemplares a menos de ${CALOR.radioKm} km` : `Ningún ejemplar con coordenadas a menos de ${CALOR.radioKm} km`;
  }

  // Accesos rápidos: ponen el mismo filtro que «Filtrar plantas» (estatus y amenaza)
  const puesto = (a) => S.filters.bio === a.bio && S.filters.threat === a.threat;

  function leyendaHTML() {
    if (!R) return "";
    const medio = Math.round(R.max / 4);   // la escala es la raíz cuadrada: la mitad de la barra es un cuarto del máximo
    return `<div class="seg esf-vistas" role="group" aria-label="Qué plantas muestra">
        ${CALOR.accesos.map((a, i) => `<button type="button" data-calor="${i}" aria-pressed="${puesto(a)}" class="${puesto(a) ? "on" : ""}">${esc(a.label)}</button>`).join("")}</div>
      ${R.max ? `<div class="ramp" style="background:linear-gradient(90deg,${CALOR.rampa.join(",")})"></div>
      <div class="ramp-l"><span>1</span>${R.max >= 8 ? `<span>${fmt(medio)}</span>` : ""}<span>${fmt(R.max)} especies</span></div>` : ""}
      <p class="lg-note">Especies distintas con ejemplares a menos de ${CALOR.radioKm} km de cada lugar. ${fmt(R.especies)} de las ${fmt(S.filteredIds.size)} elegidas tienen coordenadas.</p>
      <p class="lg-note">Un lugar claro o sin color puede ser un lugar poco muestreado, no sin plantas.</p>`;
  }

  function bind(root) {
    $$("[data-calor]", root).forEach((b) => b.addEventListener("click", () => {
      const { bio, threat } = CALOR.accesos[b.dataset.calor];
      Object.assign(S.filters, { bio, threat });
      ctx.onFiltersChanged();
    }));
  }

  return { activar, pintar, resumen, leyendaHTML, bind };
}
