// =============================================================================
// Motor del analizador de áreas (polígono dibujado, archivo subido o polígono
// de una capa). Replica la metodología del analizador del portal original
// (js/analizador.js), con una diferencia de trazabilidad: cada nivel conserva
// su fuente y una especie acumula todas sus evidencias.
//
//   Nivel 1 · GPS dentro del polígono          → gg (GBIF), gp (PteridoPortal)
//   Nivel 2 · Bibliografía regional aplicable  → rega (área de estudio intersecta),
//             regt (obra sin localidad, estado cubierto ≥ 98 %: presencia),
//             rev  (revisión taxonómica nacional, ídem)
//   Nivel 3 · Estado cubierto ≥ 98 %           → evidencias de lista estatal (STATE_LIST_KEYS)
//   Nivel 4 · Potencial (estado + altitud)     → pot (Catálogo), regp (obra regional sin
//             localidad) y revp (revisión) en estados cubiertos solo en parte; solo si la
//             especie no tiene NINGUNA evidencia de presencia (PRESENCE_KEYS, de config.js)
//
// El área es una SELECCIÓN de territorios combinables (estados, unidades de paisaje,
// formaciones vegetales, áreas protegidas, cuencas, polígonos dibujados o subidos),
// expresada en celdas de análisis (estado × unidad de paisaje × banda de 200 m ×
// formación vegetal; data/celdas.json). Recortes opcionales por altitud y por
// formación vegetal: los estados recortados cuentan como cobertura parcial.
//
// Requiere turf (vendor/turf.min.js, cargado bajo demanda: ui.js → loadVendor).
// =============================================================================
import { DB, loadJSON, getEvidence, getGpsPoints, getObras, getEcoFlora, getMunicipios, newRecord, addWork } from "./store.js";
import { PORTAL, STATE_LIST_KEYS, PRESENCE_KEYS, STATE_CONFIRM_KEYS, CHOR_DEFAULT_KEYS } from "./config.js";
import { loadVendor } from "./ui.js";

export const FULL_COVER_PCT = 98;
// Formaciones vegetales: franjas de altitud de borde que se omiten por defecto. Los polígonos de
// la capa de formaciones (escala nacional) se cruzan con el modelo de elevación y arrastran
// bordes imprecisos (p. ej. «Herbazales tepuyanos» llega a 0 m). En cada extremo se quitan las
// franjas de 200 m con menos de este % de la superficie de la formación (decisión del autor,
// 2026-12-02). Si el usuario fija la altitud en «Afinar», manda la suya.
export const BORDE_FORMACION_PCT = 2;
// Un estudio cuenta como hecho en la zona si al menos esta parte de su área de estudio cae dentro (decisión del
// autor, 2026-12-28). Si entra menos (la cuenca vecina que toca el límite, un parque mayor que la zona), no se sabe
// cuáles de sus plantas se vieron dentro: son potenciales, con altitud compatible.
export const ESTUDIO_EN_ZONA_PCT = 50;
// Y si solo roza el límite, no cuenta ni como potencial (decisión del autor, 2026-12-28): dentro cae menos de esta parte
// del área de estudio, y esa intersección es también menos de esta parte de la zona (un parque pequeño dentro de una
// cuenca muy estudiada no es un roce).
export const ESTUDIO_ROCE_PCT = 1;
export const BUFFER_KM = 1;
// Ancho de las bandas altitudinales de data/celdas.json (alt_min/alt_max).
export const ALT_BAND_M = 200;

const T = () => window.turf;

// ---------------------------------------------------------------------------
// Utilidades geométricas
export function bboxOverlap(a, b) { return !(a[2] < b[0] || a[0] > b[2] || a[3] < b[1] || a[1] > b[3]); }

function safe(fn, fallback = null) { try { return fn(); } catch (_) { return fallback; } }

/** Une una lista de features poligonales en un único Feature MultiPolygon (sin disolver). */
export function toMultiPolygon(features, props = {}) {
  const coords = [];
  for (const f of features) {
    const g = f.geometry || f;
    if (!g) continue;
    if (g.type === "Polygon") coords.push(g.coordinates);
    else if (g.type === "MultiPolygon") coords.push(...g.coordinates);
  }
  if (!coords.length) return null;
  return { type: "Feature", properties: props, geometry: coords.length === 1 ? { type: "Polygon", coordinates: coords[0] } : { type: "MultiPolygon", coordinates: coords } };
}

function polysOf(feature) {
  const g = feature.geometry;
  const list = g.type === "Polygon" ? [g.coordinates] : g.coordinates;
  return list.map((c) => { const p = T().polygon(c); return { p, bb: T().bbox(p) }; });
}

// Punto dentro del área. Se EXCLUYE el borde, igual que el pipeline en Python
// (shapely `contains`), para que los conteos coincidan exactamente.
function inside(parts, x, y) {
  for (const { p, bb } of parts) {
    if (x < bb[0] || x > bb[2] || y < bb[1] || y > bb[3]) continue;
    if (T().booleanPointInPolygon([x, y], p, { ignoreBoundary: true })) return true;
  }
  return false;
}

// Una celda puede tener más de mil trozos dispersos: solo se cruzan los que caen en el recuadro del área (los
// demás no aportan superficie). f._trozos guarda el recuadro de cada uno.
function trozosCerca(f, bb) {
  if (f.geometry.type !== "MultiPolygon") return f;
  f._trozos = f._trozos || f.geometry.coordinates.map((c) => ({ c, bb: T().bbox({ type: "Polygon", coordinates: c }) }));
  const cerca = f._trozos.filter((x) => bboxOverlap(bb, x.bb));
  if (!cerca.length) return null;
  return cerca.length === f._trozos.length ? f : { type: "Feature", properties: {}, geometry: { type: "MultiPolygon", coordinates: cerca.map((x) => x.c) } };
}

/** Superficie común (m²) de unos polígonos y los territorios del área, estimada con una rejilla de n × n puntos sobre
 *  el solape de sus recuadros. Más rápida que cortar los polígonos con Turf (segundos en los de muchos vértices),
 *  y no falla con geometrías que se cruzan consigo mismas. */
function areaComun(parts, bb, territorios, n = 40) {
  const tb = territorios.map((g) => g.bb);
  const x0 = Math.max(bb[0], Math.min(...tb.map((b) => b[0]))), x1 = Math.min(bb[2], Math.max(...tb.map((b) => b[2])));
  const y0 = Math.max(bb[1], Math.min(...tb.map((b) => b[1]))), y1 = Math.min(bb[3], Math.max(...tb.map((b) => b[3])));
  if (!(x1 > x0 && y1 > y0)) return 0;
  let k = 0;
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    const lon = x0 + ((i + 0.5) / n) * (x1 - x0), lat = y0 + ((j + 0.5) / n) * (y1 - y0);
    if (inside(parts, lon, lat) && territorios.some((g) => inside(g.parts, lon, lat))) k++;
  }
  return (k / (n * n)) * T().area(T().bboxPolygon([x0, y0, x1, y1]));
}

function interArea(parts, f, fbb) {
  let a = 0;
  for (const { p, bb } of parts) {
    if (!bboxOverlap(bb, fbb)) continue;
    const g = trozosCerca(f, bb);
    const inter = g && safe(() => T().intersect(p, g));
    if (inter) a += safe(() => T().area(inter), 0);
  }
  return a;
}

// ---------------------------------------------------------------------------
// Lectura de archivos del usuario
export async function readUploadedFile(file) {
  const name = file.name.toLowerCase();
  let gj = null;
  await loadVendor("turf").catch(() => null);   // normalizeUpload lo usa a continuación
  if (name.endsWith(".zip")) {
    await loadVendor("shp").catch(() => null);
    if (!window.shp) throw new Error("No se cargó el lector de shapefiles.");
    const buf = await file.arrayBuffer();
    const res = await window.shp(buf);
    const list = Array.isArray(res) ? res : [res];
    gj = { type: "FeatureCollection", features: list.flatMap((fc) => fc.features || []) };
  } else if (name.endsWith(".kmz")) {
    await loadVendor("jszip").catch(() => null);
    if (!window.JSZip) throw new Error("No se cargó el lector de KMZ.");
    const zip = await window.JSZip.loadAsync(await file.arrayBuffer());
    const kml = Object.values(zip.files).find((f) => /\.kml$/i.test(f.name));
    if (!kml) throw new Error("El KMZ no contiene ningún archivo .kml.");
    gj = parseKML(await kml.async("string"));
  } else if (name.endsWith(".kml")) {
    gj = parseKML(await file.text());
  } else if (name.endsWith(".gpx")) {
    gj = parseGPX(await file.text());
  } else if (name.endsWith(".geojson") || name.endsWith(".json")) {
    gj = JSON.parse(await file.text());
  } else {
    throw new Error("Formato no admitido. Use .kml, .kmz, .geojson, .json, .gpx o un shapefile comprimido (.zip).");
  }
  return normalizeUpload(gj);
}

function coordList(str) {
  return String(str || "").trim().split(/\s+/).map((t) => t.split(",").map(Number)).filter((p) => p.length >= 2 && !isNaN(p[0]) && !isNaN(p[1])).map((p) => [p[0], p[1]]);
}
function closeRing(r) {
  if (r.length < 3) return null;
  const a = r[0], b = r[r.length - 1];
  if (a[0] !== b[0] || a[1] !== b[1]) r.push([a[0], a[1]]);
  return r.length >= 4 ? r : null;
}
function parseKML(xml) {
  const doc = new DOMParser().parseFromString(xml, "text/xml");
  const feats = [];
  for (const poly of doc.getElementsByTagNameNS("*", "Polygon")) {
    const rings = [];
    const outer = poly.getElementsByTagNameNS("*", "outerBoundaryIs")[0];
    const oc = outer && outer.getElementsByTagNameNS("*", "coordinates")[0];
    const o = oc && closeRing(coordList(oc.textContent));
    if (o) rings.push(o);
    for (const inn of poly.getElementsByTagNameNS("*", "innerBoundaryIs")) {
      const c = inn.getElementsByTagNameNS("*", "coordinates")[0];
      const r = c && closeRing(coordList(c.textContent));
      if (r) rings.push(r);
    }
    if (rings.length) feats.push({ type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: rings } });
  }
  if (!feats.length) {
    for (const ln of doc.getElementsByTagNameNS("*", "LineString")) {
      const c = ln.getElementsByTagNameNS("*", "coordinates")[0];
      const pts = c ? coordList(c.textContent) : [];
      if (pts.length >= 2) feats.push({ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: pts } });
    }
  }
  if (!feats.length) {
    for (const pt of doc.getElementsByTagNameNS("*", "Point")) {
      const c = pt.getElementsByTagNameNS("*", "coordinates")[0];
      const pts = c ? coordList(c.textContent) : [];
      if (pts.length) feats.push({ type: "Feature", properties: {}, geometry: { type: "Point", coordinates: pts[0] } });
    }
  }
  return { type: "FeatureCollection", features: feats };
}
function parseGPX(xml) {
  const doc = new DOMParser().parseFromString(xml, "text/xml");
  const feats = [];
  const ll = (p) => [Number(p.getAttribute("lon")), Number(p.getAttribute("lat"))];
  for (const seg of doc.getElementsByTagNameNS("*", "trkseg")) {
    const pts = [...seg.getElementsByTagNameNS("*", "trkpt")].map(ll).filter((p) => !isNaN(p[0]) && !isNaN(p[1]));
    if (pts.length >= 2) feats.push({ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: pts } });
  }
  if (!feats.length) {
    for (const w of doc.getElementsByTagNameNS("*", "wpt")) feats.push({ type: "Feature", properties: {}, geometry: { type: "Point", coordinates: ll(w) } });
  }
  return { type: "FeatureCollection", features: feats };
}

/** Devuelve {feature: MultiPolygon, note} o lanza un error explicativo. */
export function normalizeUpload(gj) {
  let feats = [];
  if (!gj) feats = [];
  else if (gj.type === "FeatureCollection") feats = gj.features || [];
  else if (gj.type === "Feature") feats = [gj];
  else if (gj.type) feats = [{ type: "Feature", properties: {}, geometry: gj }];
  const flat = [];
  for (const f of feats) {
    if (!f || !f.geometry) continue;
    if (f.geometry.type === "GeometryCollection") for (const g of f.geometry.geometries || []) flat.push({ type: "Feature", properties: f.properties || {}, geometry: g });
    else flat.push(f);
  }
  if (!flat.length) throw new Error("El archivo no contiene geometrías.");
  // Comprobación de coordenadas geográficas (WGS84)
  const bb = safe(() => T().bbox({ type: "FeatureCollection", features: flat }));
  if (!bb || bb[0] < -180 || bb[2] > 180 || bb[1] < -90 || bb[3] > 90) {
    throw new Error("Las coordenadas no parecen estar en grados (WGS84). Reproyecte el archivo a EPSG:4326 antes de subirlo.");
  }
  const polys = flat.filter((f) => /Polygon$/.test(f.geometry.type));
  if (polys.length) return { feature: toMultiPolygon(polys), note: "" };
  const buffered = flat.map((f) => safe(() => T().buffer(f, BUFFER_KM, { units: "kilometers" }))).filter(Boolean);
  if (!buffered.length) throw new Error("No se pudo construir un área a partir del archivo.");
  return { feature: toMultiPolygon(buffered), note: `El archivo contenía puntos o líneas sin polígono cerrado: se generó un área de influencia de ${BUFFER_KM} km alrededor.` };
}

// ---------------------------------------------------------------------------
// Capas de referencia (perezosas)
let paisajesCache = null;
async function getPaisajes() {   // unidades de paisaje: un polígono por unidad, con su región
  if (!paisajesCache) paisajesCache = (await loadJSON("layer_paisajes", "data/paisajes.geojson")).features;
  return paisajesCache;
}

let zonesCache = null;
async function getZones() {
  if (zonesCache) return zonesCache;
  await loadVendor("turf");
  const gj = await loadJSON("layer_zonas", PORTAL + "zonas_regionales.geojson");
  for (const f of gj.features) { f._bbox = T().bbox(f); f._area = /Polygon/.test(f.geometry.type) ? safe(() => T().area(f), 0) : 0; }
  zonesCache = gj;
  return gj;
}

// ---------------------------------------------------------------------------
// Celdas de análisis (scripts/build_explorador_data.py → build_celdas):
// estado × unidad de paisaje × banda de 200 m × formación vegetal, con superficie
// geodésica exacta. Todo análisis es un conjunto de celdas (enteras o en parte).
let cellsCache = null;
export async function getCeldas() {
  if (cellsCache) return cellsCache;
  const C = await loadJSON("celdas", "data/celdas.json");
  const by = (f) => { const m = new Map(); C.celdas.forEach((c, i) => { const k = f(c); if (!m.has(k)) m.set(k, []); m.get(k).push(i); }); return m; };
  const stateArea = new Map();
  for (const c of C.celdas) stateArea.set(c[0], (stateArea.get(c[0]) || 0) + c[5]);
  cellsCache = { C, byState: by((c) => c[0]), byUp: by((c) => c[1]), byForm: by((c) => c[4]), stateArea };
  return cellsCache;
}
let cellsGeo = null;
async function getCeldasGeo() {   // solo para polígonos dibujados o subidos, y para dibujar un recorte
  if (cellsGeo) return cellsGeo;
  await loadVendor("turf");
  const gj = await loadJSON("celdas_geo", "data/celdas_geo.json");
  for (const f of gj.features) f._bbox = T().bbox(f);
  cellsGeo = gj;
  return gj;
}
const layerCache = new Map();
async function layerGeo(tipo) {
  if (layerCache.has(tipo)) return layerCache.get(tipo);
  const path = { anp: PORTAL + "parques_nacionales.geojson", cuencas: PORTAL + "cuencas_hidrograficas.geojson", formacion: PORTAL + "Altura_ecosistemas_estados_web.geojson", estado: "data/estados.geojson", municipio: "data/municipios.geojson" }[tipo];
  const gj = await loadJSON(`layer_${tipo}`, path);
  layerCache.set(tipo, gj);
  return gj;
}

// Tipos de territorio que se pueden elegir (y combinar) en el analizador.
export const TERRITORY_TYPES = {
  pais: { label: "País", plural: "País" },
  estado: { label: "Estado", plural: "Estados" },
  municipio: { label: "Municipio", plural: "Municipios" },
  up: { label: "Unidad de paisaje", plural: "Unidades de paisaje" },
  formacion: { label: "Formación vegetal", plural: "Formaciones vegetales" },
  anp: { label: "Área protegida", plural: "Áreas protegidas" },
  cuencas: { label: "Cuenca hidrográfica", plural: "Cuencas hidrográficas" },
  poligono: { label: "Polígono", plural: "Polígonos" },
};

export const municipioNombre = (p, STATES) => `Municipio ${p.name} (${STATES[p.estado] || p.estado})`;

/** Catálogo buscable: [{tipo, id, nombre, sub}] (sin polígonos dibujados). */
export async function territoryCatalog(STATES) {
  const { C, byUp } = await getCeldas();
  const [anp, cu, mu] = await Promise.all([layerGeo("anp"), layerGeo("cuencas"), layerGeo("municipio")]);
  const km2 = (ids) => ids.reduce((a, i) => a + C.celdas[i][5], 0) / 1e6;
  const out = [];
  out.push({ tipo: "pais", id: "VE", nombre: "Venezuela (todo el país)", sub: "útil con un recorte de altitud o de formación" });
  for (const [s, nm] of Object.entries(STATES)) out.push({ tipo: "estado", id: s, nombre: nm });
  // Nombres repetidos entre estados (Sucre, Libertador…): el nombre lleva siempre el estado
  for (const { properties: p } of mu.features) if (C.municipio?.[p.id]) out.push({ tipo: "municipio", id: p.id, nombre: municipioNombre(p, STATES) });
  for (const [u, ids] of byUp) if (u) out.push({ tipo: "up", id: u, nombre: u, sub: `${Math.round(km2(ids)).toLocaleString("es-VE")} km²` });
  C.formaciones.forEach((n, i) => out.push({ tipo: "formacion", id: String(i), nombre: n }));
  anp.features.forEach((f, i) => { if (C.anp[String(i)]) out.push({ tipo: "anp", id: String(i), nombre: f.properties.nombre, sub: [f.properties.categoria, f.properties.poligonal === "area envolvente" ? "envolvente" : ""].filter(Boolean).join(" · ") }); });
  cu.features.forEach((f, i) => { if (C.cuencas[String(i)]) out.push({ tipo: "cuencas", id: String(i), nombre: f.properties.Nombre }); });
  return out;
}

// ---------------------------------------------------------------------------
// Recorte altitudinal
/** Ajusta [lo, hi] a los bordes de banda del DEM. hi = null → sin límite superior. */
export function snapAltRange([lo, hi]) {
  const l = lo == null || lo === "" ? 0 : Math.max(0, Math.floor(Number(lo) / ALT_BAND_M) * ALT_BAND_M);
  const h = hi == null || hi === "" ? Infinity : Math.ceil(Number(hi) / ALT_BAND_M) * ALT_BAND_M;
  return [l, Math.max(h, l + ALT_BAND_M)];
}
// Una banda entra en el recorte si empieza dentro del rango (bordes ya ajustados).
const bandInRange = (a0, lo, hi) => a0 >= lo && a0 < hi;

// ---------------------------------------------------------------------------
export const isRevision = (m) => {
  const cat = String(m.categoria || "").toLowerCase();
  const tit = String(m.titulo || "").toLowerCase();
  if (/revisi[oó]n|monograf|taxonom|novedad/.test(cat)) return true;
  return /^(revisi[oó]n|taxonom[ií]a|la familia|el g[eé]nero|contribuciones al estudio sistem[aá]tico|primer reporte|novedades taxon[oó]micas|notas sobre la naturalizaci[oó]n|sinopsis|especies venezolanas del g[eé]nero)/.test(tit);
};

/** Rango de altitud para el «Potencial»: el del Catálogo (catAlt) o, si falta, el de
 *  respaldo (altRef = [mín, máx, «gbif»|«reg», obras?]). null si no hay ninguno. */
export function altitudPotencial(E) {
  if (E?.catAlt) return E.catAlt;
  if (E?.altRef) return [E.altRef[0], E.altRef[1]];
  return null;
}

export function altCompatible(sp, demMin, demMax, includeNoAlt) {
  const hasMin = sp.altMin != null, hasMax = sp.altMax != null;
  if (!hasMin && !hasMax) return includeNoAlt;
  if (hasMin && hasMax) return sp.altMax >= demMin && sp.altMin <= demMax;
  const v = hasMax ? sp.altMax : sp.altMin;
  return v >= demMin && v <= demMax;
}

/**
 * Análisis de una SELECCIÓN de territorios (combinables) con recortes opcionales.
 *   sel = { items: [{ tipo, id, nombre, geom? }], recorte: { alt: [lo, hi] | null, formaciones: [índice] | null } }
 * Tipos: estado, up, formacion (celdas enteras), anp, cuencas (piezas precalculadas),
 * poligono (dibujado o subido: se cruza con celdas_geo.json en el navegador).
 * Devuelve el informe que usan evidenceFromReport y la interfaz.
 */
async function collectCells(items, onProgress = () => {}) {
  await loadVendor("turf");
  const t = T();
  if (!t) throw new Error("No se cargó la librería geométrica (turf).");
  const { C, byState, byUp, byForm } = await getCeldas();
  const cellArea = (i) => C.celdas[i][5];
  onProgress("Reuniendo los territorios elegidos…");

  // 1. Celdas de cada territorio. sel.cells: celda → { whole, area, parts:[índice de ítem] }
  const cells = new Map();
  const partialGeoms = [];   // [{ idx, parts:[{p, bb}] }] de ítems que cubren celdas en parte
  const addWhole = (i) => cells.set(i, { whole: true, area: cellArea(i), parts: [] });
  // Una celda cubierta al >= 99,5 % se da por entera para la SUPERFICIE (redondeos entre la
  // geometría simplificada y el área geodésica), pero no para los puntos: queda marcada «aprox»
  // y sus GPS se comprueban uno a uno contra el territorio (una celda puede ser un multipolígono
  // con un trozo pequeño fuera, donde caiga un ejemplar).
  const addPiece = (i, a, k) => {
    const cur = cells.get(i);
    if (cur?.whole) { if (cur.aprox && !cur.parts.includes(k)) cur.parts.push(k); return; }
    if (a >= 0.995 * cellArea(i)) { cells.set(i, { whole: true, aprox: true, area: cellArea(i), parts: [...(cur?.parts || []), k] }); return; }
    if (!cur) cells.set(i, { whole: false, area: a, parts: [k], pieces: [a] });
    else { cur.parts.push(k); cur.pieces.push(a); cur.area = Math.min(cellArea(i), cur.area + a); cur.overlap = true; }
  };
  const display = [];
  let perimKm = null, outsideM2 = 0;   // superficie de territorios parciales fuera de la capa de estados
  for (const [k, it] of items.entries()) {
    if (it.tipo === "pais") {   // todo el país: todas las celdas, dibujado con los estados
      C.celdas.forEach((_, i) => addWhole(i));
      for (const f of (await layerGeo("estado")).features) display.push(f);
    } else if (it.tipo === "estado") {
      (byState.get(it.id) || []).forEach(addWhole);
      const f = (await layerGeo("estado")).features.find((x) => x.properties.id === it.id);
      if (f) display.push(f);
    } else if (it.tipo === "up") {
      (byUp.get(it.id) || []).forEach(addWhole);
      const f = (await getPaisajes()).find((x) => x.properties.unidad === it.id);
      if (f) display.push(f);
    } else if (it.tipo === "formacion") {
      (byForm.get(Number(it.id)) || []).forEach(addWhole);
      const gj = await layerGeo("formacion");
      const m = toMultiPolygon(gj.features.filter((f) => (f.properties.ecosistema || f.properties.FV_VE) === C.formaciones[Number(it.id)]));
      if (m) display.push(m);
    } else if (it.tipo === "anp" || it.tipo === "cuencas" || it.tipo === "municipio") {
      const fs = (await layerGeo(it.tipo)).features;   // el municipio se identifica por su código, no por la posición
      const f = it.tipo === "municipio" ? fs.find((x) => x.properties.id === it.id) : fs[Number(it.id)];
      let inCells = 0;
      for (const [i, a] of C[it.tipo]?.[String(it.id)] || []) { addPiece(i, a, k); inCells += a; }
      if (f) {
        const feat = { type: "Feature", properties: {}, geometry: f.geometry };
        display.push(feat); partialGeoms.push({ idx: k, parts: polysOf(feat), bb: t.bbox(feat) });
        outsideM2 += Math.max(0, safe(() => t.area(feat), 0) - inCells);
      }
    } else if (it.tipo === "poligono") {
      onProgress("Cruzando el polígono con las celdas de análisis…");
      const geo = await getCeldasGeo();
      const parts = polysOf(it.geom);
      const bb = t.bbox(it.geom);
      for (const f of geo.features) {
        if (!bboxOverlap(bb, f._bbox)) continue;
        const a = interArea(parts, f, f._bbox);
        if (a > 1) addPiece(f.properties.c, a, k);
      }
      display.push(it.geom);
      partialGeoms.push({ idx: k, parts, bb });
      // Superficie fuera de la capa de estados: se mide contra estados.geojson, NO contra las celdas
      // simplificadas (celdas_geo.json, ~300 m), cuyas rendijas entre celdas sumaban falsos «fuera»
      // (p. ej. 134 km² en un polígono de Guárico sin mar ni frontera).
      const est = await layerGeo("estado");
      let enEstados = 0;
      for (const f of est.features) {
        f._bbox = f._bbox || t.bbox(f);
        if (bboxOverlap(bb, f._bbox)) enEstados += interArea(parts, f, f._bbox);
      }
      outsideM2 += Math.max(0, parts.reduce((a, { p }) => a + safe(() => t.area(p), 0), 0) - enEstados);
      if (items.length === 1) perimKm = parts.reduce((a, { p }) => a + safe(() => t.length(t.polygonToLine(p), { units: "kilometers" }), 0), 0);
    }
  }
  if (!cells.size && !partialGeoms.length) throw new Error("Los territorios elegidos no se cruzan con la capa de estados de referencia (por ejemplo, zona marina o fuera del territorio cubierto).");
  // Celdas cubiertas en parte por dos o más territorios: la superficie es la de la UNIÓN de sus
  // trozos (celda ∩ territorio), calculada con Turf, nunca la suma (que contaba dos veces lo que se
  // solapa; auditoría F1, 2026-12-12). Si la geometría falla, se usa el trozo mayor (cota inferior).
  const solapadas = [...cells].filter(([, c]) => c.overlap);
  if (solapadas.length) {
    const geo = await getCeldasGeo();
    geo._byC = geo._byC || new Map(geo.features.map((f) => [f.properties.c, f]));
    const geomOf = new Map(partialGeoms.map((g) => [g.idx, g.parts]));
    for (const [i, c] of solapadas) {
      const cel = geo._byC.get(i);
      const trozos = cel ? c.parts.flatMap((k) => (geomOf.get(k) || [])
        .filter(({ bb }) => bboxOverlap(bb, cel._bbox))
        .map(({ p }) => safe(() => t.intersect(p, cel)))).filter(Boolean) : [];
      const u = trozos.length ? safe(() => trozos.reduce((acc, g) => (acc ? t.union(acc, g) : g), null)) : null;
      const a = u ? safe(() => t.area(u), 0) : 0;
      c.area = Math.min(cellArea(i), a > 0 ? a : Math.max(...c.pieces));
    }
  }
  return { cells, partialGeoms, display, perimKm, outsideM2 };
}

/** Altitud real de los territorios elegidos (altitud_zonas.json: SRTM píxel a píxel y cumbres medidas,
 *  scripts/altitud_zonas.py). Las franjas de 200 m de las celdas reparten superficies y deciden qué especies
 *  son compatibles; lo que la web DICE de la altitud de una zona sale de aquí.
 *   franjas   [mín, máx] de las celdas del área (máx = 5.000 en la última franja, sin techo)
 *   recortada el área no es la zona entera: el rango se acota a sus franjas y no hay mediana
 *  Un polígono dibujado no está precalculado: se devuelve el rango de sus franjas (exacta = false). */
async function altitudReal(items, franjas, recortada = false) {
  if (!franjas) return null;
  const { C } = await getCeldas();
  const Z = await loadJSON("altitud_zonas", "data/altitud_zonas.json").catch(() => null);
  const rs = items.map((it) => Z?.[it.tipo]?.[it.tipo === "formacion" ? C.formaciones[Number(it.id)] : String(it.id)]);
  if (!rs.length || rs.some((r) => !r)) return { lo: franjas[0], hi: franjas[1], exacta: false };
  const alto = rs.reduce((x, r) => (r[2] > x[2] ? r : x));
  let lo = Math.min(...rs.map((r) => r[0])), hi = alto[2], cumbre = alto[3] == null ? null : Z.meta.cumbres[alto[3]];
  if (recortada) {
    lo = Math.max(lo, franjas[0]);
    if (franjas[1] < 5000 && franjas[1] < hi) { hi = franjas[1]; cumbre = null; }
  }
  return { lo, hi, cumbre, med: rs.length === 1 && !recortada ? rs[0][1] : null, exacta: true };
}

/** Resumen rápido de una selección, sin analizar: superficie, rango de altitud y
 *  formaciones vegetales presentes (para el paso «Afinar» del menú). */
export async function selectionSummary(items) {
  const { C } = await getCeldas();
  const { cells, outsideM2 } = await collectCells(items);
  const fo = new Map();
  let a = 0, lo = Infinity, hi = -Infinity;
  for (const [i, c] of cells) {
    const [, , a0, a1, e] = C.celdas[i];
    a += c.area; lo = Math.min(lo, a0); hi = Math.max(hi, a1 >= 9999 ? 5000 : a1);
    fo.set(e, (fo.get(e) || 0) + c.area);
  }
  return {
    areaM2: a, outsideM2, alt: isFinite(lo) ? [lo, hi] : null,
    altitud: await altitudReal(items, isFinite(lo) ? [lo, hi] : null),
    formaciones: [...fo].map(([e, m2]) => ({ idx: e, name: e >= 0 ? C.formaciones[e] : "Sin formación asignada", areaM2: m2, pct: a ? (m2 / a) * 100 : 0 })).sort((x, y) => y.areaM2 - x.areaM2),
  };
}

/** Perfil del territorio a partir de sus celdas (estado × unidad de paisaje × franja de 200 m ×
 *  formación, superficies exactas): regiones y unidades de paisaje (Huber & Oliveira-Miranda 2010),
 *  formaciones vegetales y franjas de altitud. Lo usan la descripción del área (perfil.js) y el
 *  informe de las zonas analizadas (rep.perfil). Mismo cálculo en ambos: R11 lo comprueba. */
async function perfilDeCeldas(cells, C) {
  const upRegion = new Map();
  (await getPaisajes()).forEach((f) => upRegion.set(f.properties.unidad, f.properties.region));
  const up = new Map(), reg = new Map(), fo = new Map(), ban = new Map();
  let a = 0, lo = Infinity, hi = -Infinity;
  for (const [i, c] of cells) {
    const [, u, a0, a1, e] = C.celdas[i];
    const m2 = c.area;
    a += m2;
    lo = Math.min(lo, a0); hi = Math.max(hi, a1 >= 9999 ? 5000 : a1);
    if (u) { up.set(u, (up.get(u) || 0) + m2); const r = upRegion.get(u); if (r) reg.set(r, (reg.get(r) || 0) + m2); }
    fo.set(e, (fo.get(e) || 0) + m2);
    const kb = `${a0}|${a1}`;
    ban.set(kb, { a0, a1: a1 >= 9999 ? 5000 : a1, m2: (ban.get(kb)?.m2 || 0) + m2 });
  }
  const pct = (m2) => (a ? (m2 / a) * 100 : 0);
  const lista = (m, extra = () => ({})) => [...m].map(([name, m2]) => ({ name, m2, pct: pct(m2), ...extra(name) })).sort((x, y) => y.m2 - x.m2);
  return {
    areaM2: a,
    alt: isFinite(lo) ? [lo, hi] : null,
    regiones: lista(reg),
    ups: lista(up, (n) => ({ region: upRegion.get(n) || "" })),
    formaciones: [...fo].map(([e, m2]) => ({ idx: e, name: e >= 0 ? C.formaciones[e] : "Sin formación asignada", m2, pct: pct(m2) })).sort((x, y) => y.m2 - x.m2),
    bandas: [...ban.values()].sort((x, y) => x.a0 - y.a0).map((b) => ({ ...b, pct: pct(b.m2) })),
  };
}

/** Perfil de uno o varios territorios de la capa (estado, área protegida, cuenca, formación…). */
export async function perfilTerritorio(items) {
  const { C } = await getCeldas();
  const { cells, outsideM2 } = await collectCells(items);
  const p = await perfilDeCeldas(cells, C);
  return { ...p, altitud: await altitudReal(items, p.alt), outsideM2 };
}

/** «Huber (1988, p. 45)», «Oliveira-Miranda et al. (2010, pp. 131–132)»: cita con su página. */
export function citaPagina(cita, pagina) {
  const p = /[–,-]/.test(pagina) ? `pp. ${pagina}` : `p. ${pagina}`;
  return /\)$/.test(cita) ? cita.replace(/\)$/, `, ${p})`) : `${cita}, ${p}`;
}

/** Por formación: rango de altitud que se analiza y superficie que se deja fuera.
 *  - Si la bibliografía da el rango de la formación (data/formaciones_alt.json, con cita y
 *    página), se usa ese: quedan las franjas de 200 m que lo tocan (modo «bibliografia»).
 *  - Si no, se quitan en cada extremo las franjas con menos de BORDE_FORMACION_PCT % de su
 *    superficie (modo «bordes»). */
function bordesFormacion(cells, C, altLit = {}) {
  const porForm = new Map();
  for (const [i, c] of cells) {
    const [, , a0, a1, e] = C.celdas[i];
    if (!porForm.has(e)) porForm.set(e, new Map());
    const m = porForm.get(e), k = `${a0}|${a1}`;
    m.set(k, { a0, a1, area: (m.get(k)?.area || 0) + c.area });
  }
  const out = new Map();
  for (const [e, m] of porForm) {
    if (e < 0) continue;
    const bandas = [...m.values()].sort((x, y) => x.a0 - y.a0);
    const total = bandas.reduce((x, b) => x + b.area, 0);
    let i = 0, j = bandas.length - 1;
    while (i < j && (bandas[i].area / total) * 100 < BORDE_FORMACION_PCT) i++;
    while (j > i && (bandas[j].area / total) * 100 < BORDE_FORMACION_PCT) j--;
    const demLo = bandas[0].a0, demHi = bandas[bandas.length - 1].a1;
    const lit = altLit[C.formaciones[e]];
    if (lit) {
      // alt_max = null: el libro solo da el límite inferior (sin techo)
      const dentro = (a0, a1) => a1 > lit.alt_min && (lit.alt_max == null || a0 < lit.alt_max);
      const omitidoM2 = bandas.filter((b) => !dentro(b.a0, b.a1)).reduce((x, b) => x + b.area, 0);
      // Límites de las franjas de 200 m que quedan (una franja que cruza el límite del libro entra entera)
      const kept = bandas.filter((b) => dentro(b.a0, b.a1));
      const keptLo = kept.length ? kept[0].a0 : null, keptHi = kept.length ? kept[kept.length - 1].a1 : null;
      out.set(e, { modo: "bibliografia", lo: lit.alt_min, hi: lit.alt_max, cita: lit.cita, pagina: lit.pagina, dentro, omitidoM2, totalM2: total, demLo, demHi, keptLo, keptHi });
      continue;
    }
    const lo = bandas[i].a0, hi = bandas[j].a1;
    const omitidoM2 = bandas.filter((b, k) => k < i || k > j).reduce((x, b) => x + b.area, 0);
    out.set(e, { modo: "bordes", lo, hi, dentro: (a0, a1) => a0 >= lo && a1 <= hi, omitidoM2, totalM2: total, demLo, demHi });
  }
  return out;
}

export async function analyzeSelection(sel, { onProgress = () => {} } = {}) {
  await loadVendor("turf");
  const t = T();
  const { C, stateArea } = await getCeldas();
  const { cells, partialGeoms, display, perimKm, outsideM2 } = await collectCells(sel.items, onProgress);

  // 2. Recortes (altitud y formación vegetal)
  const rc = sel.recorte || {};
  const altR = rc.alt ? snapAltRange(rc.alt) : null;
  const formR = rc.formaciones?.length ? new Set(rc.formaciones.map(Number)) : null;
  const fullAreaM2 = [...cells.values()].reduce((a, c) => a + c.area, 0);
  // Bordes de altitud de las formaciones (solo si la zona son formaciones y no hay altitud fijada)
  const soloFormaciones = !altR && sel.items.length && sel.items.every((it) => it.tipo === "formacion");
  const altLit = soloFormaciones ? (await loadJSON("formaciones_alt", "data/formaciones_alt.json").catch(() => null))?.formaciones || {} : {};
  const bordes = soloFormaciones ? bordesFormacion(cells, C, altLit) : null;
  const keep = (i) => {
    const c = C.celdas[i];
    if (bordes) { const b = bordes.get(c[4]); if (b && !b.dentro(c[2], c[3])) return false; }
    return (!altR || bandInRange(c[2], altR[0], altR[1])) && (!formR || formR.has(c[4]));
  };
  for (const i of [...cells.keys()]) if (!keep(i)) cells.delete(i);
  const anyCrop = !!(altR || formR);
  if (!cells.size && anyCrop) throw new Error("Con esos recortes no queda superficie: el área no tiene terreno en esa altitud o formación vegetal.");
  const areaM2 = [...cells.values()].reduce((a, c) => a + c.area, 0);
  const cropped = areaM2 < fullAreaM2 - 1;
  const bordesInf = bordes ? [...bordes].filter(([, b]) => b.omitidoM2 > 0).map(([idx, b]) => ({ idx, name: C.formaciones[idx], ...b })) : [];
  const crop = cropped ? { lo: altR?.[0] ?? null, hi: altR?.[1] ?? null, formaciones: formR ? [...formR] : null, fullAreaM2, bordes: bordesInf.length ? bordesInf : null } : null;

  // 3. Estados, unidades de paisaje, formaciones y rango DEM (superficies exactas)
  const stA = new Map(), upA = new Map(), foA = new Map();
  let demMin = Infinity, demMax = -Infinity, overlap = false;
  for (const [i, c] of cells) {
    const [s, u, a0, a1, e] = C.celdas[i];
    stA.set(s, (stA.get(s) || 0) + c.area);
    if (u) upA.set(u, (upA.get(u) || 0) + c.area);
    foA.set(e, (foA.get(e) || 0) + c.area);
    demMin = Math.min(demMin, a0); demMax = Math.max(demMax, a1 >= 9999 ? 5000 : a1);
    if (c.overlap) overlap = true;
  }
  if (!isFinite(demMin)) { demMin = 0; demMax = 5000; }
  const pct = (a) => (areaM2 ? Math.min(100, (a / areaM2) * 100) : 0);
  const upRegion = new Map(); (await getPaisajes()).forEach((f) => upRegion.set(f.properties.unidad, f.properties.region));
  const states = [...stA].map(([s, a]) => ({ s, areaM2: a, pct: pct(a), cov: Math.min(100, (a / stateArea.get(s)) * 100) })).sort((a, b) => b.areaM2 - a.areaM2);
  // Un recorte nunca da un estado «completo»: el estado ya no está entero en el análisis.
  const fullStates = cropped ? [] : states.filter((s) => s.cov >= FULL_COVER_PCT).map((s) => s.s);
  const ups = [...upA].map(([name, a]) => ({ name, region: upRegion.get(name), areaM2: a, pct: pct(a) })).sort((a, b) => b.areaM2 - a.areaM2);
  const ecos = { exact: true, n: null, list: [...foA].map(([e, a]) => ({ idx: e, name: e >= 0 ? C.formaciones[e] : "Sin formación asignada", areaM2: a, pct: pct(a) })).sort((a, b) => b.areaM2 - a.areaM2) };

  // 4. GPS: la celda de cada punto viene precalculada; en celdas parciales se comprueba
  // además que el punto caiga dentro del territorio (punto en polígono, sin el borde).
  onProgress("Buscando ocurrencias georreferenciadas dentro del área…");
  const g = await getGpsPoints();
  if (C.gps_celda.length !== g.points.length) throw new Error("celdas.json no corresponde a ocurrencias_gps.json: ejecuta scripts/build_explorador_data.py --pasos celdas.");
  const pg = new Map(partialGeoms.map((x) => [x.idx, x.parts]));
  const gps = new Map(), hitFeatures = [], cache = new Map();
  let localities = 0;
  // Zona definida por la formación vegetal: solo cuentan los ejemplares cuya formación está clara en el mapa
  // (C.gps_formacion; scripts/formaciones_gps.py). Los demás se cuentan aparte para decirlo en el informe.
  const porFormacion = Boolean(formR) || (sel.items.length > 0 && sel.items.every((it) => it.tipo === "formacion"));
  if (porFormacion && C.gps_formacion?.length !== g.points.length) throw new Error("celdas.json no trae gps_formacion: ejecuta scripts/formaciones_gps.py y scripts/build_explorador_data.py --pasos celdas.");
  let sinFormacionClara = 0;
  // Puntos fuera de toda celda (mar, frontera): solo cuentan si caen dentro de un
  // territorio parcial (área protegida, cuenca, polígono) y no hay recorte, como antes.
  // Lo mismo vale para un punto cuya celda solo toca el territorio en una mancha que el dibujo ligero de las
  // celdas no conserva (celdas_geo.json): cuenta si cae dentro y su celda pasa los recortes.
  const enParcial = (lon, lat) => partialGeoms.some((x) => lon >= x.bb[0] && lon <= x.bb[2] && lat >= x.bb[1] && lat <= x.bb[3] && inside(x.parts, lon, lat));
  for (let n = 0; n < g.points.length; n++) {
    const ci = C.gps_celda[n];
    const [sp, lat, lon, src, total] = g.points[n];
    const cnt = porFormacion ? C.gps_formacion[n] : total || 1;
    const c = (ci >= 0 && cells.get(ci)) || ((ci >= 0 ? keep(ci) : !anyCrop) && enParcial(lon, lat) ? { whole: true } : null);
    if (!c) continue;
    if (!c.whole || c.aprox) {
      const key = `${lat}|${lon}|${c.parts.join(",")}`;
      let ok = cache.get(key);
      if (ok === undefined) { ok = c.parts.some((k) => inside(pg.get(k), lon, lat)); cache.set(key, ok); }
      if (!ok) continue;
    }
    if (porFormacion) sinFormacionClara += (total || 1) - cnt;
    if (!cnt) continue;
    localities++;
    const e = gps.get(sp) || { G: 0, P: 0 };
    e[src === "P" ? "P" : "G"] += cnt || 1;
    gps.set(sp, e);
    if (hitFeatures.length < 5000) hitFeatures.push({ type: "Feature", properties: { sp, src, n: cnt }, geometry: { type: "Point", coordinates: [lon, lat] } });
  }

  // 5. Bibliografía regional: zonas de estudio de las obras cruzadas por celdas
  onProgress("Seleccionando bibliografía regional aplicable…");
  const [ev, obras, zones] = await Promise.all([getEvidence(), getObras(), getZones()]);
  const withGeom = new Set(), spatialHit = new Set(), fullCover = new Set(), hitArea = new Map(), zoneArea = new Map();
  // Parte del área de estudio que cae dentro de la zona: cota inferior (el cruce de una celda parcial no se conoce;
  // hitArea es la superior) y polígonos de cada obra, para medirla con Turf si las cotas no bastan
  const hitMin = new Map(), polis = new Map(), puntosDentro = new Map();
  // Obras de localidad puntual (Point o MultiPoint) en celdas que el territorio no cubre del todo (o solo
  // «aprox»): cuenta un punto que esté en ESA celda y dentro del territorio, no un punto de otra celda de
  // la obra (auditoría F1, 2026-12-12). Geometría de las celdas solo si hace falta.
  const geoC = [...cells.values()].some((c) => !c.whole || c.aprox) ? await getCeldasGeo() : null;
  if (geoC) geoC._byC = geoC._byC || new Map(geoC.features.map((f) => [f.properties.c, f]));
  const enCelda = (ci, q) => { const f = geoC?._byC.get(ci); return Boolean(f) && safe(() => t.booleanPointInPolygon(q, f), false); };
  zones.features.forEach((z, zi) => {
    const oid = z.properties.id_obra;
    if (!oid) return;
    // Obra con varios lugares (data-curacion/lugares_obras.csv): cada lugar se cruza por separado, con las
    // cotas que la obra da para él
    const lugar = z.properties.lugar, key = lugar ? claveLugar(oid, lugar) : oid;
    withGeom.add(oid);
    // celdas.json indexa las zonas por posición: si su sello no coincide con la capa, no se usa
    // (scripts/verificar_analisis_areas.mjs lo detecta; hay que regenerar celdas.json).
    if (C.zonas_ids && C.zonas_ids[zi] !== key) { console.warn(`celdas.json desfasado respecto a zonas_regionales.geojson (posición ${zi}: ${oid})`); return; }
    const Z = C.zonas[String(zi)];
    if (!Z) return;
    // El área de estudio de una obra es su polígono DENTRO de su rango de altitud declarado
    // (catalogo_obras.csv → alt_min/alt_max): solo cuentan las celdas cuya franja de 200 m lo
    // toca. Un inventario de bosque inundable a 80–150 m no documenta herbazales tepuyanos
    // aunque su polígono aproximado incluya una montaña (decisión del autor, 2026-12-02).
    const meta = lugar ? z.properties : obras.get(oid) || {};
    const zMin = meta.alt_min != null && meta.alt_min !== "" && !isNaN(meta.alt_min) ? Number(meta.alt_min) : null;
    const zMax = meta.alt_max != null && meta.alt_max !== "" && !isNaN(meta.alt_max) ? Number(meta.alt_max) : null;
    // La franja [c[2], c[3]) toca el rango si empieza por debajo del techo (una obra con techo en 1.000 m no
    // incluye la franja 1.000–1.200 m); con una sola cota (mín. = máx.) cuenta la franja que la contiene.
    let enRango = (ci) => { const c = C.celdas[ci]; return (zMin === null || c[3] > zMin) && (zMax === null || c[2] < zMax || (zMin === zMax && c[2] === zMax)); };
    if (Z.puntos) {   // localidad puntual: dentro si su celda está y, en celda parcial, si el punto cae en el territorio
      // El punto ya sitúa la obra: no se descarta porque la franja de su celda no toque la cota que da la obra
      // (coordenada aproximada o relieve que la capa de franjas no recoge, p. ej. el Pico Guacamaya). Solo si
      // el lector recorta por altitud se exige que la cota de la obra caiga en el recorte.
      if (altR && zMin !== null && zMax !== null && (zMax < altR[0] || zMin > altR[1])) return;
      const pts = z.geometry.type === "Point" ? [z.geometry.coordinates] : z.geometry.coordinates;
      const hit = Z.puntos.some((ci) => {
        const c = cells.get(ci);
        if (!c) return false;
        if (c.whole && !c.aprox) return true;
        // con un solo punto no hace falta comprobar la celda (su geometría está simplificada y el punto
        // puede quedar justo al otro lado del borde)
        return pts.some((q) => (pts.length === 1 || enCelda(ci, q)) && c.parts.some((k) => pg.get(k) && inside(pg.get(k), q[0], q[1])));
      });
      // Como los puntos GPS: fuera de toda celda (isla o costa que la capa de estados no dibuja) o en una celda que
      // el dibujo ligero no conserva, cuenta si el punto cae dentro del territorio y pasa los recortes.
      const suelto = !hit && (Z.puntos.length ? !Z.puntos.some((ci) => cells.has(ci)) && Z.puntos.some(keep) : !anyCrop)
        && pts.some((q) => enParcial(q[0], q[1]));
      if (hit || suelto) {
        spatialHit.add(key);
        // varios puntos (parcelas): qué parte de ellos cae en la zona
        const parte = pts.length === 1 || Z.puntos.every((ci) => cells.get(ci)?.whole && !cells.get(ci).aprox) ? 1
          : geoC ? pts.filter((q) => enParcial(q[0], q[1]) || Z.puntos.some((ci) => cells.get(ci)?.whole && !cells.get(ci).aprox && enCelda(ci, q))).length / pts.length
          : Z.puntos.filter((ci) => cells.has(ci)).length / Z.puntos.length;
        puntosDentro.set(key, parte);
        if (parte === 1) fullCover.add(key);
      }
      return;
    }
    // Cumbre pequeña que la capa de franjas no recoge (p. ej. Aracamuni, Huachamacari): si todas las franjas del
    // lugar quedan por debajo de la cota de la obra, vale la más alta que haya dentro de su polígono.
    if (lugar && zMin !== null && Z.celdas.length && Z.celdas.every(([ci]) => C.celdas[ci][3] <= zMin)) {
      if (altR && ((zMax ?? Infinity) < altR[0] || zMin > altR[1])) return;
      const techo = Math.max(...Z.celdas.map(([ci]) => C.celdas[ci][2]));
      enRango = (ci) => C.celdas[ci][2] === techo;
    }
    zoneArea.set(key, (zoneArea.get(key) || 0) + Z.celdas.reduce((x, [ci, a]) => x + (enRango(ci) ? a : 0), 0));
    // ¿La zona toca el territorio k? No depende de la celda: se calcula una vez por zona
    const tocaZ = new Map();
    const toca = (k) => {
      if (!tocaZ.has(k)) tocaZ.set(k, pg.get(k).some(({ p, bb }) => bboxOverlap(bb, z._bbox) && safe(() => t.booleanIntersects(p, z), false)));
      return tocaZ.get(k);
    };
    for (const [ci, a] of Z.celdas) {
      const c = cells.get(ci);
      if (!c || !enRango(ci)) continue;
      // Celda entera: superficie exacta zona∩celda. Celda parcial: hay cruce si la zona toca
      // el territorio; la superficie se acota por la de la pieza (aproximación conservadora).
      let s = 0;
      if (c.whole && !c.aprox) s = a;
      else if (c.parts.some(toca)) s = Math.min(a, c.area);
      if (s > 1) {
        spatialHit.add(key);
        hitArea.set(key, (hitArea.get(key) || 0) + s);
        hitMin.set(key, (hitMin.get(key) || 0) + (c.whole ? s : Math.max(0, a + c.area - C.celdas[ci][5])));
      }
    }
    if (hitArea.has(key)) polis.set(key, [...(polis.get(key) || []), z]);
  });
  // ¿El estudio se hizo en la zona? Sí, si al menos la mitad de su área de estudio (o de sus puntos) está dentro.
  const partePct = new Map([...puntosDentro].map(([k, x]) => [k, x * 100]));
  const MITAD = ESTUDIO_EN_ZONA_PCT / 100, ROCE = ESTUDIO_ROCE_PCT / 100;
  for (const [key, sup] of hitArea) {
    const tot = zoneArea.get(key) || 0, inf = hitMin.get(key) || 0;
    const roza = (a) => a < ROCE * tot && a < ROCE * areaM2;
    let x = sup;
    // Las cotas no deciden si es la mitad, o si solo roza: se mide el solape con una rejilla de puntos
    if ((inf < MITAD * tot && sup >= MITAD * tot) || (roza(inf) && !roza(sup))) {
      const comun = polis.get(key).reduce((a, z) => a + areaComun(polysOf(z), z._bbox, partialGeoms), 0);
      const area = polis.get(key).reduce((a, z) => a + safe(() => t.area(z), 0), 0);
      if (area > 0) x = Math.min(sup, Math.max(inf, (comun / area) * tot));
    }
    partePct.set(key, tot > 0 ? Math.min(100, (x / tot) * 100) : 0);
    // Un estado completo que la obra declara cuenta aunque su polígono apenas entre en él
    const [oid, lugar] = key.split("#"), est = (lugar ? obras.get(oid)?.lugares?.[lugar]?.estados : obras.get(oid)?.estados) || [];
    if (roza(x) && !est.some((e) => fullStates.includes(e))) spatialHit.delete(key);
  }
  const enZona = new Set([...partePct].filter(([, x]) => x >= ESTUDIO_EN_ZONA_PCT).map(([k]) => k));
  for (const [oid, a] of hitArea) if (zoneArea.get(oid) > 0 && a / zoneArea.get(oid) >= FULL_COVER_PCT / 100) fullCover.add(oid);
  const altitud = await altitudReal(sel.items, [demMin, demMax], cropped);
  const works = applicableWorks({ obras, ev, withGeom, spatialHit, fullCover, enZona, partePct, stSet: new Set(states.map((s) => s.s)), fullSet: new Set(fullStates), demMin, demMax, altitud });

  // 6. Geometría para el mapa: territorios elegidos (y, con recorte, celdas que quedan)
  let feature = toMultiPolygon(display);
  if (cropped) {
    onProgress("Dibujando el recorte…");
    const geo = await getCeldasGeo();
    const kept = [];
    for (const [i, c] of cells) {
      const f = geo.features[i];
      if (c.whole) kept.push(f);
      else for (const k of c.parts) for (const { p, bb } of pg.get(k)) if (bboxOverlap(bb, f._bbox)) { const x = safe(() => t.intersect(p, f)); if (x) kept.push(x); }
    }
    feature = toMultiPolygon(kept) || feature;
  }
  const bbox = t.bbox(feature);
  const perfil = { ...(await perfilDeCeldas(cells, C)), altitud, outsideM2: anyCrop ? 0 : outsideM2 };
  return { sel, feature, bbox, perfil, areaM2, outsideM2: anyCrop ? 0 : outsideM2, perimKm, demMin, demMax, altitud, states, ups, ecos, fullStates, gps, gpsLocalities: localities, porFormacion: porFormacion ? { fuera: sinFormacionClara, contraste: C.meta.formacion_contraste, margenKm: C.meta.formacion_margen_km } : null, hitFeatures, works, crop, overlap, nCells: cells.size };
}

// Obras de varios estados que NO desglosan por especie (todas sus especies llevan los mismos
// estados que la obra): no sabemos en cuál de esos estados está cada especie.
const _sinDesglose = new Map();
function sinDesglosePorEspecie(oid, meta, ev) {
  if (_sinDesglose.has(oid)) return _sinDesglose.get(oid);
  const est = new Set(meta.estados || []);
  let r = est.size > 1;
  if (r) for (const sp of ev.byObra.get(oid) || []) {
    const rec = (ev.raw.species[String(sp)]?.reg || []).find((x) => x[0] === oid);
    const sts = rec ? rec[1] : [];
    if (sts.length && (sts.length !== est.size || sts.some((x) => !est.has(x)))) { r = false; break; }
  }
  _sinDesglose.set(oid, r);
  return r;
}

/**
 * ¿La obra documenta por sí sola la especie en el estado? No, si cubre varios estados sin decir en cuál está cada
 * especie: entonces la especie solo cuenta en el estado si otra fuente la da allí (decisión del autor, 2026-12-02).
 * Que la obra tenga área de estudio en el mapa no lo resuelve si el área pasa de un estado a otro: Meier (2004)
 * sumaba toda su lista a Distrito Capital y a Miranda, y Dorr (2014) a Portuguesa con el 5 % de su área (auditoría
 * del 2026-12-29). Sí lo resuelve si el área o el lugar donde cita la especie está en un solo estado.
 * Regla única del mapa, el panel, la ficha del estudio y el CSV (verificada con R25).
 */
export function obraDocumentaEstado(oid, meta, ev, st, sp) {
  if (!meta || !sinDesglosePorEspecie(oid, meta, ev)) return true;
  if (meta.lugares) {
    const lug = (ev.raw.species[String(sp)]?.reg || []).find((r) => r[0] === oid)?.[2] || [];
    return lug.some((k) => { const e = meta.lugares[k]?.estados || []; return e.length === 1 && e[0] === st; });
  }
  const conArea = meta.tiene_poligono ? (meta.estados || []).filter((s) => !(meta.estados_sin_poligono || []).includes(s)) : [];
  return conArea.length === 1 && conArea[0] === st;
}

/** Estados donde alguna fuente documenta la especie (config.cuentaComoPresencia), con la regla anterior para las obras. */
export function estadosConPresencia(sp, ev, obras) {
  const E = ev.raw.species[String(sp)] || {}, out = new Set();
  for (const k of CHOR_DEFAULT_KEYS) {
    if (k === "reg") for (const [o, sts] of E.reg || []) { for (const st of sts) if (obraDocumentaEstado(o, obras.get(o), ev, st, sp)) out.add(st); }
    else for (const st of Array.isArray(E[k]) ? E[k] : Object.keys(E[k] || {})) out.add(st);
  }
  return [...out].sort();
}

// ¿Otra fuente sitúa la especie en alguno de esos estados? (config.STATE_CONFIRM_KEYS)
function confirmadaEnEstados(E, estados) {
  if (!E) return false;
  for (const k of STATE_CONFIRM_KEYS) {
    const v = E[k];
    if (!v) continue;
    const sts = Array.isArray(v) ? v : Object.keys(v);
    if (sts.some((s) => estados.has(s))) return true;
  }
  return false;
}

/** Clave de un lugar dentro de una obra (la misma que el sello zonas_ids de celdas.json). */
const claveLugar = (oid, lugar) => `${oid}#${lugar}`;

/**
 * Obra que nombra las especies de varios lugares (obras.json → lugares). Se aplica lugar por lugar:
 *  - presencia: al menos la mitad del lugar (ESTUDIO_EN_ZONA_PCT) está en el área, o esta cubre por completo los
 *    estados del lugar o un estado que la obra da para la especie;
 *  - potencial: el lugar entra en el área solo en parte; no tiene polígono (o es `extenso`, la cuenca de un río entero
 *    que el área no cubre) y el área cubre en parte su estado; o la obra da el estado de la especie sin ningún lugar en él.
 * En todo potencial, la altitud de la especie debe ser compatible con la del área.
 */
function obraConLugares(oid, meta, { ev, spatialHit, fullCover, enZona, stSet, fullSet, demMin, demMax }) {
  const sinDesglose = sinDesglosePorEspecie(oid, meta, ev);
  const clase = new Map();   // lugar → "todo" (presencia) | "toca" (entra solo en parte) | "posible" (sin sitio preciso)
  for (const [k, L] of Object.entries(meta.lugares)) {
    // un lugar de otro estado cuyo polígono solo comparte el límite con el área no cuenta en ella
    if (L.estados.length && !L.estados.some((s) => stSet.has(s))) continue;
    const key = claveLugar(oid, k);
    if (L.estados.every((s) => fullSet.has(s))) clase.set(k, "todo");
    else if (spatialHit.has(key) && (!L.extenso || fullCover.has(key))) {
      // Un lugar que pasa de un estado a otro no sitúa sus especies en uno de ellos, aunque la mayor parte caiga en él
      const partido = L.estados.length > 1 && L.estados.some((s) => fullSet.has(s)) && !fullCover.has(key);
      clase.set(k, enZona.has(key) && !partido ? "todo" : "toca");
    }
    else if (L.poligono ? L.extenso && spatialHit.has(key) : L.estados.some((s) => stSet.has(s))) clase.set(k, "posible");
  }
  const ids = [], potIds = [], usados = new Set(), posibles = new Set(), enParte = new Set();
  let fueraAlt = 0, sinLugar = 0, nParte = 0;
  for (const sp of ev.byObra.get(oid) || []) {
    const E = ev.raw.species[String(sp)];
    const [, stsObra = [], lug = []] = E.reg.find((r) => r[0] === oid) || [];
    // Obra sin desglose: sus estados son los de toda la obra; valen los de los lugares donde cita la especie
    const sts = sinDesglose && lug.length ? stsObra.filter((s) => lug.some((k) => meta.lugares[k]?.estados.includes(s))) : stsObra;
    const documentada = (s) => !sinDesglose || obraDocumentaEstado(oid, meta, ev, s, sp) || confirmadaEnEstados(E, new Set([s]));
    // estados del lugar que la obra da para esta especie (sin estados propios, los del lugar)
    const suyos = (k) => meta.lugares[k] ? (sts.length ? meta.lugares[k].estados.filter((s) => sts.includes(s)) : meta.lugares[k].estados) : [];
    const todo = lug.filter((k) => clase.get(k) === "todo");
    if (todo.length || sts.some((s) => fullSet.has(s) && documentada(s))) { ids.push(sp); todo.forEach((k) => usados.add(k)); continue; }
    const toca = lug.filter((k) => clase.get(k) === "toca");
    const pos = lug.filter((k) => clase.get(k) === "posible" && suyos(k).some((s) => stSet.has(s)));
    const soloEstado = sts.some((s) => stSet.has(s) && !lug.some((k) => suyos(k).includes(s)));
    if (!toca.length && !pos.length && !soloEstado) continue;
    const alt = altitudPotencial(E);
    const altOk = alt ? alt[1] >= demMin && alt[0] <= demMax : altCompatible(DB.byId.get(sp) || {}, demMin, demMax, true);
    if (!altOk) { fueraAlt++; continue; }
    potIds.push(sp);
    if (toca.length) { toca.forEach((k) => enParte.add(k)); nParte++; continue; }
    if (pos.length) pos.forEach((k) => posibles.add(k)); else sinLugar++;
  }
  if (!ids.length && !potIds.length) return null;
  const MAX = 12;
  const nombres = (ks) => { const n = [...ks].map((k) => meta.lugares[k].nombre); return n.length > MAX ? `${n.slice(0, MAX).join("; ")} y ${n.length - MAX} más` : n.join("; "); };
  const reason = [
    "La obra nombra las especies de cada lugar que describe; solo se usan las de los lugares de esta área.",
    usados.size ? `Dentro del área: ${nombres(usados)}.` : "",
    potIds.length ? `${potIds.length.toLocaleString("es-VE")} especies cuentan como potenciales: ${[enParte.size ? `de lugares que entran en la zona solo en parte (${nombres(enParte)})` : "", posibles.size ? `de lugares sin límite preciso (${nombres(posibles)})` : "", sinLugar ? `${sinLugar.toLocaleString("es-VE")} de las que la obra solo da el estado` : ""].filter(Boolean).join("; ")}.` : "",
    fueraAlt ? `Se omiten ${fueraAlt.toLocaleString("es-VE")} cuya altitud no coincide con la del área.` : "",
  ].filter(Boolean).join(" ");
  return { id: oid, meta, type: ids.length ? "rega" : "regt", vinculo: nParte > potIds.length / 2 ? "parte" : "estado", reason, ids, potIds, acotada: false, descartadas: 0, fueraAlt,
    fullyCovered: Object.entries(meta.lugares).every(([k, L]) => clase.get(k) === "todo" && (!L.poligono || fullCover.has(claveLugar(oid, k)))) };
}

function applicableWorks({ obras, ev, withGeom, spatialHit, fullCover, enZona, partePct, stSet, fullSet = new Set(), demMin, demMax, altitud }) {
  const fmtAlt = (v) => v.toLocaleString("es-VE");
  const works = [];
  for (const [oid, meta] of obras) {
    if (meta.lugares) {
      const w = obraConLugares(oid, meta, { ev, spatialHit, fullCover, enZona, stSet, fullSet, demMin, demMax });
      if (w) works.push(w);
      continue;
    }
    let type = null, reason = "", parcial = false;
    // Un área de estudio que solo roza el límite de un estado que la obra no incluye no cuenta en él: la cuenca
    // del Caura (Bolívar) tocaba Guárico y Anzoátegui y les sumaba toda su lista (2026-12-20). Si el área
    // contiene el sitio entero (p. ej. un islote fuera de la capa de estados), sí cuenta.
    const ajena = stSet.size > 0 && (meta.estados || []).length > 0 && !meta.estados.some((s) => stSet.has(s)) && !fullCover.has(oid);
    // Obra que estudia otra región (los páramos), pero da los estados de cada especie en todo el país
    const ajenaPais = Boolean(meta.distribucion_pais) && !(meta.estados_estudio || []).some((s) => stSet.has(s));
    if (spatialHit.has(oid) && !ajena) {
      if (enZona.has(oid)) {
        type = "rega";
        reason = "El área o la localidad de estudio de la obra está en la zona analizada, entera o en su mayor parte.";
      } else {
        // Entra menos de la mitad: potencial, salvo las plantas de un estado que el área cubre por completo
        parcial = true;
        type = "regt";
        const pc = partePct.get(oid);
        reason = `Solo ${pc < 1 ? "menos del 1" : `el ${fmtAlt(Math.round(pc))}`} % del área de estudio de la obra está en la zona analizada: no se sabe cuáles de sus plantas se vieron dentro.`;
      }
    } else if (stSet.size && (!withGeom.has(oid) || (meta.estados_sin_poligono || []).length)) {
      // Obras sin polígono, u obras cuyo polígono no cubre algunos de los estados que declaran
      // (estados_sin_poligono, calculado en el pipeline): criterio territorial en esos estados.
      const partialGeom = withGeom.has(oid);
      const allowed = partialGeom ? meta.estados_sin_poligono : (meta.estados || []);
      const shared = allowed.filter((s) => stSet.has(s));
      const oMin = meta.alt_min != null && !isNaN(meta.alt_min) ? Number(meta.alt_min) : null;
      const oMax = meta.alt_max != null && !isNaN(meta.alt_max) ? Number(meta.alt_max) : null;
      // Una obra que da la distribución de cada especie en todo el país (páramos, Briceño & Morillo 2002 y 2006)
      // no queda limitada a la altitud de su área de estudio: decide la altitud de cada especie, más abajo.
      const altOk = meta.distribucion_pais || (oMin === null && oMax === null) || ((oMax === null || oMax >= demMin) && (oMin === null || oMin <= demMax));
      if (shared.length && altOk) {
        type = isRevision(meta) ? "rev" : "regt";
        reason = type === "rev"
          ? `Revisión taxonómica de alcance nacional que cita especímenes en ${shared.join(", ")}.`
          : partialGeom
            ? `La obra declara ${shared.join(", ")}, pero su polígono en zonas_regionales.geojson no cubre ese estado; se aplica el criterio por estado y altitud (estado + altitud compatible, ${fmtAlt(demMin)}–${fmtAlt(demMax)} m).`
            : meta.distribucion_pais ? `La obra estudia ${ajenaPais ? "otra región" : "una región"} (${meta.area_geografica}) y da los estados de cada especie en todo el país; aquí se usan las que cita en ${shared.join(", ")}, con altitud compatible.`
            : `Obra sin polígono delimitado que cubre ${shared.join(", ")} en un rango altitudinal compatible con el área (${fmtAlt(altitud.lo)}–${fmtAlt(altitud.hi)} m).`;
        if (type === "rev" && partialGeom) reason = `Revisión taxonómica que declara ${shared.join(", ")} (no cubierto por su polígono).`;
      }
    }
    if (!type) continue;
    // ids: presencia (rega; o regt/rev en un estado cubierto por completo).
    // potIds: regt/rev solo en estados cubiertos en parte → potencial (regp/revp).
    const ids = [], potIds = [];
    const completos = (sts) => sts.some((s) => fullSet.has(s));
    // Obra sin desglose por especie (criterio territorial): solo las especies que otra fuente
    // registra en el estado del área, y con altitud compatible (Catálogo o respaldo; si no, la
    // consolidada). Decisión del autor (2026-12-02): no se lista la obra completa.
    const acotar = !parcial && type !== "rega" && sinDesglosePorEspecie(oid, meta, ev);
    const estadosArea = acotar ? new Set([...(withGeom.has(oid) ? meta.estados_sin_poligono || [] : meta.estados || [])].filter((s) => stSet.has(s))) : null;
    // Obra sin desglose cuya área de estudio está en varios estados y la zona solo cubre alguno: en él cuentan las
    // especies que otra fuente registra allí; las demás son potenciales (obraDocumentaEstado).
    const completosObra = (meta.estados || []).filter((s) => fullSet.has(s));
    const repartir = (type === "rega" || parcial) && !fullCover.has(oid) && completosObra.length > 0
      && completosObra.length < meta.estados.length && sinDesglosePorEspecie(oid, meta, ev);
    let descartadas = 0, fueraAlt = 0;
    for (const sp of ev.byObra.get(oid) || []) {
      if (repartir) {
        const E = ev.raw.species[String(sp)], alt = altitudPotencial(E);
        if (confirmadaEnEstados(E, new Set(completosObra)) || completosObra.some((s) => obraDocumentaEstado(oid, meta, ev, s, sp))) ids.push(sp);
        else if (alt ? alt[1] >= demMin && alt[0] <= demMax : altCompatible(DB.byId.get(sp) || {}, demMin, demMax, true)) potIds.push(sp);
        else fueraAlt++;
        continue;
      }
      if (type === "rega") { ids.push(sp); continue; }
      if (acotar) {
        const E = ev.raw.species[String(sp)];
        const alt = altitudPotencial(E);
        const altOk = alt ? alt[1] >= demMin && alt[0] <= demMax : altCompatible(DB.byId.get(sp) || {}, demMin, demMax, true);
        if (!confirmadaEnEstados(E, estadosArea) || !altOk) { descartadas++; continue; }
        const enCompleto = confirmadaEnEstados(E, new Set([...estadosArea].filter((s) => fullSet.has(s))));
        (enCompleto ? ids : potIds).push(sp);
        continue;
      }
      const regRec = (ev.raw.species[String(sp)]?.reg || []).find((r) => r[0] === oid);
      // Registro sin estados = la obra da el estado de cada especie y el de esta no («-» en su lista)
      const spStates = regRec ? regRec[1] : (meta.estados || []);
      const allowedSt = withGeom.has(oid) && !parcial ? new Set(meta.estados_sin_poligono || []) : null;
      const enArea = spStates.filter((s) => stSet.has(s) && (!allowedSt || allowedSt.has(s)));
      if (parcial && completos(enArea)) { ids.push(sp); continue; }
      if (!enArea.length && !(parcial && !spStates.length)) continue;
      if (type === "rev") {
        const s = DB.byId.get(sp);
        if (s && !altCompatible(s, demMin, demMax, true)) continue;
      } else {
        // Bibliografía regional sin localidad en el área: además del estado, la ALTITUD DE LA
        // ESPECIE debe ser compatible con la del área (Catálogo o respaldo; si no, la
        // consolidada; sin ningún dato, se mantiene). El rango de la obra entera no basta: el
        // Guiana Shield (0–2.994 m) metería plantas de tepuy en un polígono de tierras bajas.
        const E = ev.raw.species[String(sp)];
        const alt = altitudPotencial(E);
        const altOk = alt ? alt[1] >= demMin && alt[0] <= demMax : altCompatible(DB.byId.get(sp) || {}, demMin, demMax, true);
        if (!altOk) { fueraAlt++; continue; }
      }
      (completos(enArea) ? ids : potIds).push(sp);
    }
    if (!ids.length && !potIds.length) continue;
    if (meta.alt_fuente === "dem_poligono" && meta.alt_min != null) reason += ` El artículo no da altitud: su rango (${fmtAlt(Number(meta.alt_min))}–${fmtAlt(Number(meta.alt_max))} m) se calculó del modelo de elevación sobre su área de estudio (data-curacion/altitud_obras.csv).`;
    else if (!meta.distribucion_pais && (meta.alt_fuente === "articulo" || meta.alt_fuente === "bibliografia") && meta.alt_cita && meta.alt_min != null) {
      // alt_max = null: la fuente solo da el límite inferior (sin techo; data-curacion/altitud_obras.csv)
      // (no se dice en una obra de alcance nacional: aquí decide la altitud de cada especie, no la de su área)
      const rango = meta.alt_max == null ? `por encima de ${fmtAlt(Number(meta.alt_min))} m` : `${fmtAlt(Number(meta.alt_min))}–${fmtAlt(Number(meta.alt_max))} m`;
      reason += meta.alt_fuente === "articulo"
        ? ` Rango de altitud del área de estudio según la obra: ${rango} (${meta.alt_cita}, p. ${meta.alt_pagina}).`
        : ` La obra no da el rango de altitud de su área de estudio; se toma de la bibliografía: ${rango} (${meta.alt_cita}, p. ${meta.alt_pagina}).`;
    }
    if (type !== "rega" && potIds.length && !repartir) reason += ` ${potIds.length.toLocaleString("es-VE")} especies ${parcial ? "" : "citadas en estados que el área cubre solo en parte "}cuentan como potenciales (estado + altitud, como en Hokche et al. 2008), no como presencia.`;
    if (fueraAlt) reason += ` Se omiten ${fueraAlt.toLocaleString("es-VE")} especies de la obra cuya altitud (Catálogo o respaldo) no coincide con la del área.`;
    if (repartir) reason += ` La obra estudia ${meta.estados.join(", ")} y no indica en qué estado está cada especie: ${ids.length.toLocaleString("es-VE")} cuentan como registradas porque otra fuente las sitúa en ${completosObra.join(", ")}, y ${potIds.length.toLocaleString("es-VE")} quedan como potenciales.`;
    if (acotar) reason += ` La obra no indica en qué estado está cada especie: solo se cuentan las ${(ids.length + potIds.length).toLocaleString("es-VE")} que otra fuente (Catálogo, herbario o GPS) registra en ${[...estadosArea].join(", ")} con altitud compatible; quedan fuera ${descartadas.toLocaleString("es-VE")}.`;
    works.push({ id: oid, meta, type, parcial, vinculo: parcial || repartir ? "parte" : ajenaPais ? "otra" : "estado", reason, ids, potIds, fullyCovered: fullCover.has(oid), acotada: acotar, repartida: repartir, descartadas, fueraAlt });
  }
  const rank = { rega: 0, regt: 1, rev: 2 };
  works.sort((a, b) => rank[a.type] - rank[b.type] || (b.ids.length + b.potIds.length) - (a.ids.length + a.potIds.length));
  return works;
}

/**
 * Convierte el informe en evidencias por especie (Map sp -> record) según las
 * obras activas y las opciones. Determinista: mismos datos → mismos conteos.
 * Deja en rep.proj el conjunto proyectado del Nivel 4 (ids por estado) para que
 * la interfaz lo cuente sobre las especies filtradas.
 */
export async function evidenceFromReport(rep, { disabledWorks = new Set(), includeNoAlt = false } = {}) {
  const ev = await getEvidence();
  const out = new Map();
  const rec = (sp) => { if (!out.has(sp)) out.set(sp, newRecord()); return out.get(sp); };
  // Nivel 1: GPS dentro del área
  for (const [sp, e] of rep.gps) {
    const r = rec(sp);
    if (e.G) { r.keys.add("gg"); r.n.gg = e.G; }
    if (e.P) { r.keys.add("gp"); r.n.gp = e.P; }
  }
  // Nivel 2: bibliografía regional activa (cada obra con su propia clave)
  for (const w of rep.works) {
    if (disabledWorks.has(w.id)) continue;
    for (const sp of w.ids) addWork(rec(sp), w.type, w.id);
  }
  // Nivel 2b: si la zona son formaciones vegetales, las especies que el Libro Rojo de los
  // Ecosistemas nombra al describirlas (config.js → «lre»; ecosistemas_flora.json → libroRojo).
  const items = rep.sel?.items || [];
  if (items.length && items.every((it) => it.tipo === "formacion")) {
    const eco = await getEcoFlora();
    for (const it of items) {
      const canon = eco.meta.alias?.[it.nombre] || it.nombre;
      for (const sp of eco.libroRojo?.[canon] || []) rec(sp).keys.add("lre");
    }
  }
  // Nivel 2c: si la zona son municipios enteros, los ejemplares cuya etiqueta nombra el municipio y la
  // bibliografía que sitúa la especie en él (config.js → «mune», «munb»; municipios_especies.json).
  if (items.length && items.every((it) => it.tipo === "municipio") && !rep.crop) {
    const M = await getMunicipios();
    const ids = new Set(items.map((it) => it.id));
    for (const [sp, d] of Object.entries(M?.species || {})) {
      for (const [m, x] of Object.entries(d)) {
        if (!ids.has(m)) continue;
        const n = (x.Ge || 0) + (x.Pe || 0) + (x.Gd || 0) + (x.Pd || 0);
        if (n) { const r = rec(Number(sp)); r.keys.add("mune"); r.n.mune = (r.n.mune || 0) + n; }
        for (const o of [...(x.r || []), ...(x.z || [])]) if (!disabledWorks.has(o)) addWork(rec(Number(sp)), "munb", o);
        if (x.p) rec(Number(sp)).keys.add("munb");
      }
    }
  }
  // Nivel 3: estados cubiertos ≥ 98 % (sin recorte altitudinal)
  for (const st of rep.fullStates) {
    for (const [sp, r0] of ev.byState.get(st) || []) {
      const r = rec(sp);
      for (const k of r0.keys) if (STATE_LIST_KEYS.includes(k)) r.keys.add(k);
    }
  }
  // Nivel 4: proyección según el NUEVO CATÁLOGO (2008). Especies que el Catálogo
  // registra (clave «cat», no la distribución consolidada) en un estado cubierto
  // solo en parte y cuyo rango de altitud EN EL CATÁLOGO (catAlt) se solapa con el
  // del área. Si el Catálogo no da altitud, se usa la de RESPALDO (altRef: GBIF o
  // bibliografía regional, con su fuente; decisión del autor, 2026-12-01).
  // Solo reciben «pot» las que no tienen ninguna evidencia de presencia
  // en el área (PRESENCE_KEYS: GPS, bibliografía aplicable, estado completo).
  const partial = rep.states.map((s) => s.s).filter((s) => !rep.fullStates.includes(s));
  const projected = new Set(), byState = {}, conRespaldo = new Set();
  for (const st of partial) {
    byState[st] = new Set();
    for (const [sp, r0] of ev.byState.get(st) || []) {
      if (!r0.keys.has("cat")) continue;
      const s = DB.byId.get(sp);
      if (!s || s.bio === 3) continue;   // cultivadas: no se proyectan
      const E = ev.raw.species[String(sp)];
      const ca = altitudPotencial(E);
      const altOk = ca ? ca[1] >= rep.demMin && ca[0] <= rep.demMax : includeNoAlt;
      if (!altOk) continue;
      if (!E?.catAlt && E?.altRef) conRespaldo.add(sp);
      byState[st].add(sp);
      projected.add(sp);
    }
  }
  for (const sp of projected) {
    const r = out.get(sp);
    if (r && PRESENCE_KEYS.some((k) => r.keys.has(k))) continue;
    rec(sp).keys.add("pot");
  }
  // Potencial según bibliografía sin localidad (estado cubierto en parte): mismo criterio
  // que «pot», cada fuente con su clave (regp: obra regional; revp: revisión taxonómica).
  for (const w of rep.works) {
    if (disabledWorks.has(w.id) || !w.potIds?.length) continue;
    const k = w.type === "rev" ? "revp" : "regp";
    for (const sp of w.potIds) {
      const r = out.get(sp);
      if (r && PRESENCE_KEYS.some((p) => r.keys.has(p))) continue;
      addWork(rec(sp), k, w.id);
    }
  }
  rep.proj = { states: partial, byState, ids: projected, includeNoAlt, conRespaldo };
  // Aporte propio de la bibliografía: especies que una obra sin localidad sitúa en un estado del
  // área donde el Nuevo Catálogo NO las registra («cat» de evidencia.json). Se separan las que son
  // presencia (estado cubierto por completo: regt/rev) de las potenciales (regp/revp).
  const catEn = (sp, sts) => (ev.raw.species[String(sp)]?.cat || []).some((s) => sts.includes(s));
  const soloBiblio = { area: new Set(), pot: new Set() };
  for (const [sp, r] of out) {
    if ((r.keys.has("regt") || r.keys.has("rev")) && !catEn(sp, rep.fullStates)) soloBiblio.area.add(sp);
    if ((r.keys.has("regp") || r.keys.has("revp")) && !catEn(sp, partial)) soloBiblio.pot.add(sp);
  }
  rep.soloBiblio = soloBiblio;
  return out;
}
