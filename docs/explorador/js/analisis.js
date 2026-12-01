// =============================================================================
// Motor del analizador de áreas (polígono dibujado, archivo subido o polígono
// de una capa). Replica la metodología del analizador del portal original
// (js/analizador.js), con una diferencia de trazabilidad: cada nivel conserva
// su fuente y una especie acumula todas sus evidencias.
//
//   Nivel 1 · GPS dentro del polígono          → gg (GBIF), gp (PteridoPortal)
//   Nivel 2 · Bibliografía regional aplicable  → rega (área de estudio intersecta),
//             regt (obra sin polígono: estado + altitud compatibles),
//             rev  (revisión taxonómica nacional; desactivada por defecto)
//   Nivel 3 · Estado cubierto ≥ 98 %           → evidencias de lista estatal (STATE_LIST_KEYS)
//   Nivel 4 · Potencial (estado + altitud)     → pot, solo si la especie no tiene NINGUNA
//             evidencia de presencia en el área (PRESENCE_KEYS, derivadas de config.js)
//
// Recorte altitudinal opcional: el área se reduce a las bandas de 200 m del DEM
// dentro del rango; los estados así recortados cuentan como cobertura parcial.
//
// Requiere turf (vendor/turf.min.js).
// =============================================================================
import { DB, loadJSON, getEvidence, getGpsPoints, getObras, newRecord, addWork } from "./store.js";
import { PORTAL, STATE_LIST_KEYS, PRESENCE_KEYS } from "./config.js";

export const FULL_COVER_PCT = 98;
export const BUFFER_KM = 1;
// Ancho de las bandas altitudinales de data/altitud_up.geojson (propiedades a0/a1).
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

function interArea(parts, f, fbb) {
  let a = 0;
  for (const { p, bb } of parts) {
    if (!bboxOverlap(bb, fbb)) continue;
    const inter = safe(() => T().intersect(p, f));
    if (inter) a += safe(() => T().area(inter), 0);
  }
  return a;
}

// ---------------------------------------------------------------------------
// Lectura de archivos del usuario
export async function readUploadedFile(file) {
  const name = file.name.toLowerCase();
  let gj = null;
  if (name.endsWith(".zip")) {
    if (!window.shp) throw new Error("No se cargó el lector de shapefiles.");
    const buf = await file.arrayBuffer();
    const res = await window.shp(buf);
    const list = Array.isArray(res) ? res : [res];
    gj = { type: "FeatureCollection", features: list.flatMap((fc) => fc.features || []) };
  } else if (name.endsWith(".kmz")) {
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
  return { feature: toMultiPolygon(buffered), note: `El archivo contenía puntos o líneas sin polígono cerrado: se generó un área de influencia de ${BUFFER_KM} km alrededor (mismo criterio que el portal original).` };
}

// ---------------------------------------------------------------------------
// Capas de referencia (perezosas)
let altCache = null;
export async function getAltitudeLayer() {
  if (altCache) return altCache;
  const gj = await loadJSON("altitud", "data/altitud_up.geojson");
  const stateArea = new Map();
  for (const f of gj.features) {
    f._bbox = T().bbox(f);
    f._area = safe(() => T().area(f), 0);
    stateArea.set(f.properties.s, (stateArea.get(f.properties.s) || 0) + f._area);
  }
  const ups = [...new Set(gj.features.map((f) => f.properties.u).filter(Boolean))].sort((a, b) => a.localeCompare(b, "es"));
  altCache = { gj, stateArea, ups };
  return altCache;
}

let ecoCache = null;
async function getEcoLayer() {
  if (ecoCache) return ecoCache;
  const gj = await loadJSON("layer_ecosistemas", PORTAL + "Altura_ecosistemas_estados_web.geojson");
  for (const f of gj.features) f._bbox = T().bbox(f);
  ecoCache = gj;
  return gj;
}

let zonesCache = null;
async function getZones() {
  if (zonesCache) return zonesCache;
  const gj = await loadJSON("layer_zonas", PORTAL + "zonas_regionales.geojson");
  for (const f of gj.features) { f._bbox = T().bbox(f); f._area = /Polygon/.test(f.geometry.type) ? safe(() => T().area(f), 0) : 0; }
  zonesCache = gj;
  return gj;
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
const bandInRange = (pr, lo, hi) => pr.a0 >= lo && pr.a0 < hi;

/** Intersección del área con las bandas del DEM: una pieza por banda tocada. */
function clipToBands(parts, bbox, bands) {
  const out = [];
  for (const f of bands) {
    if (!bboxOverlap(bbox, f._bbox)) continue;
    for (const { p, bb } of parts) {
      if (!bboxOverlap(bb, f._bbox)) continue;
      const inter = safe(() => T().intersect(p, f));
      if (!inter) continue;
      const a = safe(() => T().area(inter), 0);
      if (a <= 1) continue;
      out.push({ type: "Feature", properties: f.properties, geometry: inter.geometry, _area: a, _bbox: T().bbox(inter) });
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
const isRevision = (m) => {
  const cat = String(m.categoria || "").toLowerCase();
  const tit = String(m.titulo || "").toLowerCase();
  if (/revisi[oó]n|monograf|taxonom|novedad/.test(cat)) return true;
  return /^(revisi[oó]n|taxonom[ií]a|la familia|el g[eé]nero|contribuciones al estudio sistem[aá]tico|primer reporte|novedades taxon[oó]micas|notas sobre la naturalizaci[oó]n|sinopsis|especies venezolanas del g[eé]nero)/.test(tit);
};

export function altCompatible(sp, demMin, demMax, includeNoAlt) {
  const hasMin = sp.altMin != null, hasMax = sp.altMax != null;
  if (!hasMin && !hasMax) return includeNoAlt;
  if (hasMin && hasMax) return sp.altMax >= demMin && sp.altMin <= demMax;
  const v = hasMax ? sp.altMax : sp.altMin;
  return v >= demMin && v <= demMax;
}

/**
 * Análisis territorial completo de un Feature (Polygon/MultiPolygon).
 * onProgress(msg) informa de la etapa en curso.
 */
export async function analyzeGeometry(feature, { fixedState = null, components = null, altRange = null, onProgress = () => {} } = {}) {
  const t = T();
  if (!t) throw new Error("No se cargó la librería geométrica (turf).");
  // 0. Recorte altitudinal (opcional): el área pasa a ser la unión de las bandas en rango.
  let crop = null;
  if (altRange) {
    onProgress("Recortando el área por altitud…");
    const altL = await getAltitudeLayer();
    const [lo, hi] = snapAltRange(altRange);
    const base = components || clipToBands(polysOf(feature), t.bbox(feature), altL.gj.features);
    const sel = base.filter((f) => bandInRange(f.properties, lo, hi));
    if (!sel.length) throw new Error(`El área no tiene terreno entre ${lo} y ${isFinite(hi) ? hi : "la cota máxima"} m según las bandas de ${ALT_BAND_M} m del modelo digital de elevación.`);
    crop = { lo, hi, fullAreaM2: base.reduce((a, f) => a + (f._area || 0), 0) };
    components = sel;
    feature = toMultiPolygon(sel, feature.properties || {});
  }
  const bbox = t.bbox(feature);
  const parts = polysOf(feature);
  const areaM2 = parts.reduce((a, { p }) => a + safe(() => t.area(p), 0), 0);
  const perimKm = components ? null : parts.reduce((a, { p }) => a + safe(() => t.length(t.polygonToLine(p), { units: "kilometers" }), 0), 0);

  // 1. Estados, unidades de paisaje y rango DEM
  onProgress("Cruzando con estados, unidades de paisaje y bandas de altitud…");
  const alt = await getAltitudeLayer();
  const stAreas = new Map(), upAreas = new Map();
  let demMin = Infinity, demMax = -Infinity;
  // Si el área se compone de bandas de la propia capa (estado o unidad de paisaje),
  // no hace falta intersecar: se usan directamente sus propiedades.
  const altFeats = components || alt.gj.features;
  for (const f of altFeats) {
    if (!components && !bboxOverlap(bbox, f._bbox)) continue;
    const hit = components ? f._area : interArea(parts, f, f._bbox);
    if (hit <= 1) continue;
    const pr = f.properties;
    stAreas.set(pr.s, (stAreas.get(pr.s) || 0) + hit);
    if (pr.u) upAreas.set(pr.u, { name: pr.u, region: pr.r, areaM2: (upAreas.get(pr.u)?.areaM2 || 0) + hit });
    demMin = Math.min(demMin, pr.a0);
    demMax = Math.max(demMax, pr.a1 >= 9999 ? 5000 : pr.a1);
  }
  if (!isFinite(demMin)) { demMin = 0; demMax = 5000; }
  const states = [...stAreas].map(([s, a]) => ({
    s, areaM2: a, pct: areaM2 ? Math.min(100, (a / areaM2) * 100) : 0,
    // Un recorte altitudinal nunca puede dar un estado «completo» por definición.
    cov: s === fixedState && !crop ? 100 : Math.min(100, (a / (alt.stateArea.get(s) || Infinity)) * 100),
  })).sort((a, b) => b.areaM2 - a.areaM2);
  const ups = [...upAreas.values()].map((u) => ({ ...u, pct: areaM2 ? Math.min(100, (u.areaM2 / areaM2) * 100) : 0 })).sort((a, b) => b.areaM2 - a.areaM2);
  const fullStates = new Set(states.filter((s) => s.cov >= FULL_COVER_PCT).map((s) => s.s));

  // 2. Formaciones vegetales (muestreo regular de puntos dentro del polígono)
  onProgress("Estimando formaciones vegetales…");
  const ecos = await sampleEcosystems(feature, bbox, parts);

  // 3. GPS dentro del polígono
  onProgress("Buscando ocurrencias georreferenciadas dentro del área…");
  const g = await getGpsPoints();
  const gps = new Map();
  const hitFeatures = [];
  const cache = new Map();
  let localities = 0;
  for (const [sp, lat, lon, src, n] of g.points) {
    if (lon < bbox[0] || lon > bbox[2] || lat < bbox[1] || lat > bbox[3]) continue;
    const k = `${lat}|${lon}`;
    let isIn = cache.get(k);
    if (isIn === undefined) { isIn = inside(parts, lon, lat); cache.set(k, isIn); }
    if (!isIn) continue;
    localities++;
    const e = gps.get(sp) || { G: 0, P: 0 };
    e[src === "P" ? "P" : "G"] += n || 1;
    gps.set(sp, e);
    if (hitFeatures.length < 5000) hitFeatures.push({ type: "Feature", properties: { sp, src, n }, geometry: { type: "Point", coordinates: [lon, lat] } });
  }

  // 4. Bibliografía regional
  onProgress("Seleccionando bibliografía regional aplicable…");
  const [ev, obras, zones] = await Promise.all([getEvidence(), getObras(), getZones()]);
  const stSet = new Set(states.map((s) => s.s));
  const withGeom = new Set(), spatialHit = new Set(), fullCover = new Set();
  const hitArea = new Map();
  for (const z of zones.features) {
    const oid = z.properties.id_obra;
    if (!oid) continue;
    withGeom.add(oid);
    if (!bboxOverlap(bbox, z._bbox)) continue;
    if (z.geometry.type === "Point" || z.geometry.type === "MultiPoint") {
      const pts = z.geometry.type === "Point" ? [z.geometry.coordinates] : z.geometry.coordinates;
      if (pts.some((c) => inside(parts, c[0], c[1]))) { spatialHit.add(oid); fullCover.add(oid); }
    } else {
      const a = interArea(parts, z, z._bbox);
      if (a > 1) { spatialHit.add(oid); hitArea.set(oid, (hitArea.get(oid) || 0) + a); }
    }
  }
  for (const z of zones.features) {
    const oid = z.properties.id_obra;
    if (z._area > 0 && (hitArea.get(oid) || 0) / z._area >= FULL_COVER_PCT / 100) fullCover.add(oid);
  }
  const fmtAlt = (v) => (v >= 4600 ? "4.600+" : v.toLocaleString("es-VE"));
  const works = [];
  for (const [oid, meta] of obras) {
    let type = null, reason = "";
    if (spatialHit.has(oid)) {
      type = "rega";
      reason = "El polígono o la localidad de estudio de la obra se cruza con el área analizada.";
    } else if (stSet.size && (!withGeom.has(oid) || (meta.estados_sin_poligono || []).length)) {
      // Obras sin polígono, u obras cuyo polígono no cubre algunos de los estados que declaran
      // (estados_sin_poligono, calculado en el pipeline): criterio territorial en esos estados.
      const partialGeom = withGeom.has(oid);
      const allowed = partialGeom ? meta.estados_sin_poligono : (meta.estados || []);
      const shared = allowed.filter((s) => stSet.has(s));
      const oMin = meta.alt_min != null && !isNaN(meta.alt_min) ? Number(meta.alt_min) : null;
      const oMax = meta.alt_max != null && !isNaN(meta.alt_max) ? Number(meta.alt_max) : null;
      const altOk = (oMin === null && oMax === null) || ((oMax === null || oMax >= demMin) && (oMin === null || oMin <= demMax));
      if (shared.length && altOk) {
        type = isRevision(meta) ? "rev" : "regt";
        reason = type === "rev"
          ? `Revisión taxonómica de alcance nacional que cita especímenes en ${shared.join(", ")}. Desactivada por defecto para no inflar el listado local.`
          : partialGeom
            ? `La obra declara ${shared.join(", ")}, pero su polígono en zonas_regionales.geojson no cubre ese estado; se aplica el criterio territorial (estado + altitud compatible, ${fmtAlt(demMin)}–${fmtAlt(demMax)} m).`
            : `Obra sin polígono delimitado que cubre ${shared.join(", ")} en un rango altitudinal compatible con el área (${fmtAlt(demMin)}–${fmtAlt(demMax)} m).`;
        if (type === "rev" && partialGeom) reason = `Revisión taxonómica que declara ${shared.join(", ")} (no cubierto por su polígono). Desactivada por defecto para no inflar el listado local.`;
      }
    }
    if (!type) continue;
    // Especies de la obra aplicables al área
    const ids = [];
    for (const sp of ev.byObra.get(oid) || []) {
      if (type === "rega") { ids.push(sp); continue; }
      const regRec = (ev.raw.species[String(sp)]?.reg || []).find((r) => r[0] === oid);
      const spStates = regRec && regRec[1].length ? regRec[1] : (meta.estados || []);
      const allowedSt = withGeom.has(oid) ? new Set(meta.estados_sin_poligono || []) : null;
      if (!spStates.some((s) => stSet.has(s) && (!allowedSt || allowedSt.has(s)))) continue;
      if (type === "rev") {
        const s = DB.byId.get(sp);
        if (s && !altCompatible(s, demMin, demMax, true)) continue;
      }
      ids.push(sp);
    }
    if (!ids.length) continue;
    works.push({ id: oid, meta, type, reason, ids, fullyCovered: fullCover.has(oid) });
  }
  const rank = { rega: 0, regt: 1, rev: 2 };
  works.sort((a, b) => rank[a.type] - rank[b.type] || b.ids.length - a.ids.length);

  return { feature, bbox, areaM2, perimKm, demMin, demMax, states, ups, ecos, fullStates: [...fullStates], gps, gpsLocalities: localities, hitFeatures, works, crop };
}

async function sampleEcosystems(feature, bbox, parts) {
  const t = T();
  const eco = await getEcoLayer();
  const cand = eco.features.filter((f) => bboxOverlap(bbox, f._bbox));
  if (!cand.length) return { list: [], n: 0 };
  // Rejilla regular: ~1.500 celdas sobre el bbox; se cuentan las que caen dentro del área.
  const target = 1500;
  const w = bbox[2] - bbox[0], hgt = bbox[3] - bbox[1];
  const step = Math.max(Math.sqrt((w * hgt) / target), 1e-5);
  const counts = new Map();
  let n = 0;
  for (let x = bbox[0] + step / 2; x < bbox[2]; x += step) {
    for (let y = bbox[1] + step / 2; y < bbox[3]; y += step) {
      if (!inside(parts, x, y)) continue;
      n++;
      for (const f of cand) {
        if (x < f._bbox[0] || x > f._bbox[2] || y < f._bbox[1] || y > f._bbox[3]) continue;
        if (safe(() => t.booleanPointInPolygon([x, y], f), false)) { const k = f.properties.ecosistema || f.properties.FV_VE; counts.set(k, (counts.get(k) || 0) + 1); break; }
      }
    }
  }
  return { list: [...counts].map(([name, c]) => ({ name, pct: n ? (c / n) * 100 : 0 })).sort((a, b) => b.pct - a.pct), n };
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
  // del área. Solo reciben «pot» las que no tienen ninguna evidencia de presencia
  // en el área (PRESENCE_KEYS: GPS, bibliografía aplicable, estado completo).
  const partial = rep.states.map((s) => s.s).filter((s) => !rep.fullStates.includes(s));
  const projected = new Set(), byState = {};
  for (const st of partial) {
    byState[st] = new Set();
    for (const [sp, r0] of ev.byState.get(st) || []) {
      if (!r0.keys.has("cat")) continue;
      const s = DB.byId.get(sp);
      if (!s || s.bio === 3) continue;   // cultivadas: no se proyectan
      const ca = ev.raw.species[String(sp)]?.catAlt;
      const altOk = ca ? ca[1] >= rep.demMin && ca[0] <= rep.demMax : includeNoAlt;
      if (!altOk) continue;
      byState[st].add(sp);
      projected.add(sp);
    }
  }
  for (const sp of projected) {
    const r = out.get(sp);
    if (r && PRESENCE_KEYS.some((k) => r.keys.has(k))) continue;
    rec(sp).keys.add("pot");
  }
  rep.proj = { states: partial, byState, ids: projected, includeNoAlt };
  return out;
}
