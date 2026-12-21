// Guayana Esequiba: territorio en reclamación por Venezuela que el estudio no incluye (decisión del autor,
// 2026-12-21). Se dibuja en todos los mapas con un rayado y su rótulo, sin datos ni conteos, y no se puede analizar.
import { ESEQUIBO } from "./config.js";
import { loadJSON } from "./store.js";

const CAPAS = ["esequibo-fill", "esequibo-line"];

function rayado() {
  const n = 16, c = document.createElement("canvas");
  c.width = c.height = n;
  const x = c.getContext("2d");
  x.fillStyle = "rgba(245,245,240,.45)"; x.fillRect(0, 0, n, n);
  x.strokeStyle = "rgba(70,70,70,.6)"; x.lineWidth = 1.5;
  for (const d of [-n, 0, n]) { x.beginPath(); x.moveTo(d, n); x.lineTo(d + n, 0); x.stroke(); }
  return x.getImageData(0, 0, n, n);
}

// `antes`: capa sobre la que no debe quedar (las de datos van siempre encima)
export async function dibujarEsequibo(map, { antes } = {}) {
  const gj = await loadJSON("esequibo").catch(() => null);
  if (!gj || !map.style || map.getSource("esequibo")) return;
  map.addImage("esequibo-rayado", rayado(), { pixelRatio: 2 });
  map.addSource("esequibo", { type: "geojson", data: gj });
  const sobre = antes && map.getLayer(antes) ? antes : undefined;
  map.addLayer({ id: CAPAS[0], type: "fill", source: "esequibo", paint: { "fill-pattern": "esequibo-rayado" } }, sobre);
  map.addLayer({ id: CAPAS[1], type: "line", source: "esequibo", paint: { "line-color": "#444", "line-width": 1.4, "line-dasharray": [3, 2] } }, sobre);
  const el = document.createElement("div");
  el.className = "esequibo-rotulo";
  el.innerHTML = `<b>${ESEQUIBO.nombre}</b>${ESEQUIBO.rotulo.map((t) => `<span>${t}</span>`).join("")}`;
  new window.maplibregl.Marker({ element: el }).setLngLat(gj.features[0].properties.rotulo).addTo(map);
}

/** Parte (0-1) de una zona analizada que cae en la Guayana Esequiba. */
export async function parteEnEsequiba(feature) {
  const t = window.turf, gj = await loadJSON("esequibo").catch(() => null);
  if (!t || !gj || !feature?.geometry) return 0;
  let dentro = 0;
  for (const p of t.flatten(feature).features) {
    try { const x = t.intersect(p, gj.features[0]); if (x) dentro += t.area(x); } catch { /* geometría no válida: no suma */ }
  }
  return dentro / (t.area(feature) || 1);
}

export function bajarEsequibo(map) {   // justo encima del mapa base
  if (!map.getLayer(CAPAS[1])) return;
  const ids = map.getStyle().layers.map((l) => l.id).filter((id) => !CAPAS.includes(id));
  const sig = ids[ids.indexOf("base") + 1];
  for (const c of CAPAS) map.moveLayer(c, sig);
}
