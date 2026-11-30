// =============================================================================
// Teselas de elevación del proyecto (generadas por scripts/build_relieve.py).
//
// Codificación (WebP sin pérdida, 256 px, Web Mercator):
//   elevación (m) = R*256 + G - RELIEF.offset
//   B = código de estado (relieve_estados.json → meta.codigos); 0 = fuera de los
//       estados; RELIEF.bNoData = sin dato de elevación.
//
// Este módulo solo decodifica y pinta: no sabe nada de la interfaz. La vista le
// pasa una función `painter(elev, st, rgba)` que decide el color de cada píxel.
// Un protocolo propio («relieve://z/x/y») entrega a MapLibre las teselas ya
// coloreadas; al cambiar el rango basta con pedir de nuevo las teselas (las
// elevaciones decodificadas quedan en una caché LRU, no se vuelven a descargar).
// =============================================================================
import { RELIEF } from "./config.js";

export const PROTOCOL = "relieve";
const SIZE = 256;
const MAX_CACHE = 220;              // ≈ 220 × 192 KB ≈ 42 MB como máximo
const cache = new Map();            // "z/x/y" -> Promise<{elev, st} | null>
let painter = null;
let registered = false;
let emptyPng = null;

const demUrl = (z, x, y) => new URL(RELIEF.dem.replace("{z}", z).replace("{x}", x).replace("{y}", y), document.baseURI).href;

function touch(key, value) {
  cache.delete(key);
  cache.set(key, value);
  while (cache.size > MAX_CACHE) cache.delete(cache.keys().next().value);
}

function canvas2d() {
  const c = typeof OffscreenCanvas !== "undefined" ? new OffscreenCanvas(SIZE, SIZE) : Object.assign(document.createElement("canvas"), { width: SIZE, height: SIZE });
  return { c, ctx: c.getContext("2d", { willReadFrequently: true }) };
}

async function decode(z, x, y, signal) {
  const res = await fetch(demUrl(z, x, y), { signal });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`Tesela de elevación ${z}/${x}/${y}: ${res.status}`);
  const bmp = await createImageBitmap(await res.blob(), { premultiplyAlpha: "none", colorSpaceConversion: "none" });
  const { ctx } = canvas2d();
  ctx.drawImage(bmp, 0, 0);
  bmp.close?.();
  const px = ctx.getImageData(0, 0, SIZE, SIZE).data;
  const n = SIZE * SIZE;
  const elev = new Int16Array(n);
  const st = new Uint8Array(n);
  for (let i = 0, j = 0; i < n; i++, j += 4) {
    elev[i] = px[j] * 256 + px[j + 1] - RELIEF.offset;
    st[i] = px[j + 2];
  }
  return { elev, st };
}

/** Elevación y estado decodificados de una tesela (o null si no existe). */
export function getTile(z, x, y) {
  const key = `${z}/${x}/${y}`;
  let p = cache.get(key);
  if (!p) {
    p = decode(z, x, y).catch((err) => { cache.delete(key); throw err; });
    touch(key, p);
  } else touch(key, p);
  return p;
}

async function toPng(canvas) {
  if (canvas.convertToBlob) return (await canvas.convertToBlob({ type: "image/png" })).arrayBuffer();
  return new Promise((res) => canvas.toBlob((b) => b.arrayBuffer().then(res), "image/png"));
}

async function empty() {
  if (!emptyPng) { const { c } = canvas2d(); emptyPng = await toPng(c); }
  return emptyPng.slice(0);
}

/** Registra el protocolo una sola vez por página. */
export function registerProtocol(maplibre) {
  if (registered) return;
  registered = true;
  maplibre.addProtocol(PROTOCOL, async (params) => {
    const m = params.url.match(/^relieve:\/\/(\d+)\/(\d+)\/(\d+)/);
    if (!m) throw new Error(`URL de relieve no válida: ${params.url}`);
    const t = await getTile(+m[1], +m[2], +m[3]);
    if (!t || !painter) return { data: await empty() };
    const { c, ctx } = canvas2d();
    const img = ctx.createImageData(SIZE, SIZE);
    painter(t.elev, t.st, img.data);
    ctx.putImageData(img, 0, 0);
    return { data: await toPng(c) };
  });
}

export function setPainter(fn) { painter = fn; }

/** Elevación y código de estado en una coordenada, usando la tesela del zoom indicado. */
export async function sampleAt(lng, lat, zoom, { zmin, zmax }) {
  const z = Math.max(zmin, Math.min(zmax, Math.round(zoom)));
  const n = 2 ** z;
  const fx = ((lng + 180) / 360) * n;
  const r = (lat * Math.PI) / 180;
  const fy = ((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * n;
  const x = Math.floor(fx), y = Math.floor(fy);
  if (x < 0 || y < 0 || x >= n || y >= n) return null;
  const t = await getTile(z, x, y).catch(() => null);
  if (!t) return null;
  const i = Math.min(SIZE - 1, Math.floor((fy - y) * SIZE)) * SIZE + Math.min(SIZE - 1, Math.floor((fx - x) * SIZE));
  const st = t.st[i];
  if (st === RELIEF.bNoData) return { elev: null, st: null, z };
  return { elev: t.elev[i], st, z };
}

/** Tabla de colores precalculada (-500..6500 m) a partir de la rampa de config. */
export function buildLut(ramp, lo = -500, hi = 6500) {
  const n = hi - lo + 1;
  const lut = new Uint8Array(n * 3);
  const stops = ramp.map(([v, c]) => [v, parseInt(c.slice(1, 3), 16), parseInt(c.slice(3, 5), 16), parseInt(c.slice(5, 7), 16)]);
  for (let i = 0; i < n; i++) {
    const v = lo + i;
    let k = 0;
    while (k < stops.length - 1 && v > stops[k + 1][0]) k++;
    const a = stops[k], b = stops[Math.min(k + 1, stops.length - 1)];
    const t = b[0] === a[0] ? 0 : Math.max(0, Math.min(1, (v - a[0]) / (b[0] - a[0])));
    for (let c = 1; c <= 3; c++) lut[i * 3 + c - 1] = Math.round(a[c] + (b[c] - a[c]) * t);
  }
  return { lut, lo, hi };
}
