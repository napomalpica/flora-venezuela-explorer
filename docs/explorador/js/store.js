// =============================================================================
// Carga perezosa y decodificación de datos. Cada recurso se pide una sola vez.
// El esquema posicional de flora.json está documentado en
// scripts/build_web_data.py (species_payload) y se decodifica aquí en un único
// lugar para mantener la coherencia Python ↔ JS.
// =============================================================================
import { PATHS, THREAT_LR, THREAT_IUCN, STATES, NATIONAL_SOURCES, STATE_LIST_KEYS, COUNTED_KEYS, EVIDENCE, cuentaComoPresencia, usarMetaEnCitas, RESPALDO_NIVELES, INVASORAS } from "./config.js";

const cache = new Map();

export function loadJSON(key, path = PATHS[key]) {
  if (!cache.has(key)) {
    cache.set(key, fetch(encodeURI(path)).then((r) => {
      if (!r.ok) throw new Error(`No se pudo cargar ${path} (${r.status})`);
      return r.json();
    }).catch((err) => { cache.delete(key); throw err; }));
  }
  return cache.get(key);
}

export const DB = {
  meta: null,
  species: [],          // especies que cuentan en los totales (decodificadas)
  todas: [],            // species + cuestionadas
  cuestionadas: [],     // cuestionadas por la bibliografía: con ficha y filtro propio, fuera de todo total
  byId: new Map(),
  byPowo: new Map(),    // powoId -> sp (dirección permanente de la ficha: #/taxon/powo:<powoId>)
  synonyms: [],
  genera: new Map(),    // genus -> [sp]
  families: new Map(),  // family -> [sp]
  searchIndex: [],      // [{k: texto normalizado, t: tipo, sp, label}]
  ready: false,
};

export const norm = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();

export async function initCore(onMsg = () => {}) {
  onMsg("Cargando catálogo taxonómico…");
  loadJSON("respaldo").catch(() => null);   // en paralelo: decide qué especies cuentan (getRespaldo)
  const json = await loadJSON("flora");
  const M = json.meta;
  // Etiquetas de fuentes nacionales: se conserva la original del pipeline
  // (fuentesRaw, clave estable) y se muestra la forma citada (config.NATIONAL_SOURCES).
  M.fuentesRaw = (M.fuentes || []).slice();
  M.fuentes = M.fuentesRaw.map((l) => NATIONAL_SOURCES[l]?.label || l);
  DB.meta = M;
  usarMetaEnCitas(M);   // versión de la Lista Roja de la UICN y demás valores de las citas
  DB.todas = json.species.map((a) => {
    const lr = a[7] || "NE";
    const iu = a[9] || "NE";
    const sp = {
      id: a[0],
      family: M.familias[a[1]],
      genus: a[2],
      name: a[3],
      habit: M.habitos[a[4]],
      habitIdx: a[4],
      endCat: a[5] === 1,
      endLr: a[6] === 1,
      lr, lrExtra: a[8] || "",
      iu, iuAcc: a[10] || "", iuTipo: a[11] || "", iuUrl: a[12] || "",
      altMin: a[13], altMax: a[14],
      states: Array.isArray(a[15]) ? a[15] : [],
      note: a[16] || "",
      cladeIdx: a[17] ?? 0,
      clade: M.clados[a[17] ?? 0],
      vern: a[18] || "",
      powoId: a[19] || "",
      src: Array.isArray(a[20]) ? a[20] : [],
      endPowo: a[21] === 1,
      synCount: a[22] || 0,
      bio: Number(a[23] ?? 1),
      lrTrace: a[24] || "",
      author: a[25] || "",   // autor del nombre aceptado según la WCVP (POWO manda)
      habitSrc: a[26] ?? 2,  // fuente de la forma de vida: 0 Nuevo Catálogo, 1 WCVP, 2 ninguna (familia o sin dato)
      synonyms: [],
    };
    sp.endemic = sp.bio === 0;
    // Publicada después de la copia de la WCVP (scripts/nombres_posteriores.py): datos de la obra que la describe
    sp.posterior = M.nombres_posteriores?.especies?.[sp.powoId] || null;
    sp.lrThreat = THREAT_LR.includes(lr);
    sp.iuThreat = THREAT_IUCN.includes(iu);
    return sp;
  });
  for (const sp of DB.todas) {
    DB.byId.set(sp.id, sp);
    if (sp.powoId) DB.byPowo.set(sp.powoId, sp);
  }
  // Las especies cuestionadas por la bibliografía no entran en ningún total (decisión del autor, 2026-12-20):
  // respaldo.json → meta.niveles_sin_contar. Todo conteo parte de DB.species, DB.families y DB.genera.
  const R = await getRespaldo();
  const fuera = new Set(R?.meta?.niveles_sin_contar || []);
  for (const sp of DB.todas) sp.cuenta = !fuera.has(sp.resp);
  DB.species = DB.todas.filter((s) => s.cuenta);
  DB.cuestionadas = DB.todas.filter((s) => !s.cuenta);
  for (const sp of DB.species) {
    if (!DB.genera.has(sp.genus)) DB.genera.set(sp.genus, []);
    DB.genera.get(sp.genus).push(sp);
    if (!DB.families.has(sp.family)) DB.families.set(sp.family, []);
    DB.families.get(sp.family).push(sp);
  }
  DB.synonyms = (json.synonyms || []).map((a) => ({
    name: a[0], accId: a[1], status: a[2] || "Sinónimo", src: a[3] || [], origFamily: a[4] || "",
    author: a[5] || "",    // autor según la WCVP, solo si el nombre es exactamente un nombre de la WCVP
  }));
  // Textos normalizados una sola vez para la búsqueda por texto (applyFilters); no son datos nuevos,
  // solo la misma normalización que antes se repetía en cada búsqueda.
  for (const sp of DB.todas) sp._q = { name: norm(sp.name), family: norm(sp.family), vern: sp.vern ? norm(sp.vern) : "" };
  for (const s of DB.synonyms) s._q = norm(s.name);
  for (const s of DB.synonyms) {
    const p = DB.byId.get(s.accId);
    if (p) p.synonyms.push(s);
  }
  buildSearchIndex();
  DB.ready = true;
  return DB;
}

// --- Dirección permanente de una ficha -------------------------------------------------------
// El id de flora.json es una posición y cambia cuando entran especies nuevas; el identificador de
// POWO/WCVP (powoId) no. Por eso los enlaces a una ficha usan #/taxon/powo:<powoId>. Un enlace
// antiguo con el id numérico se sigue abriendo (taxon.js lo reescribe a la dirección permanente),
// pero solo apunta a la misma especie si se generó con este mismo flora.json.
export const taxonHref = (sp) => (sp.powoId ? `#/taxon/powo:${sp.powoId}` : `#/taxon/${sp.id}`);

export function speciesFromArg(arg) {
  const a = String(arg ?? "").trim();
  if (a.startsWith("powo:")) return DB.byPowo.get(a.slice(5)) || null;
  if (/^\d+$/.test(a)) return DB.byId.get(Number(a)) || null;
  return null;
}

function buildSearchIndex() {
  const idx = [];
  // Familias y géneros primero: el recorrido de búsqueda se corta al llenar el cupo.
  for (const f of DB.families.keys()) idx.push({ k: norm(f), t: "fam", label: f });
  for (const g of DB.genera.keys()) idx.push({ k: norm(g), t: "gen", label: g });
  for (const sp of DB.todas) {
    idx.push({ k: norm(sp.name), t: "sp", sp, label: sp.name });
    if (sp.vern) {
      for (const v of sp.vern.split(/[,;]/)) {
        const vv = v.trim();
        if (vv) idx.push({ k: norm(vv), t: "vern", sp, label: vv });
      }
    }
  }
  for (const s of DB.synonyms) {
    const sp = DB.byId.get(s.accId);
    if (sp) idx.push({ k: norm(s.name), t: "syn", sp, label: s.name });
  }
  DB.searchIndex = idx;
}

export function search(q, limit = 12) {
  const nq = norm(q);
  if (nq.length < 2) return [];
  const starts = [], contains = [];
  for (const e of DB.searchIndex) {
    const i = e.k.indexOf(nq);
    if (i === 0) starts.push(e);
    else if (i > 0) contains.push(e);
    if (starts.length >= limit * 3) break;
  }
  const rank = { fam: 0, gen: 1, sp: 2, syn: 3, vern: 4 };
  starts.sort((a, b) => rank[a.t] - rank[b.t] || a.k.length - b.k.length);
  return starts.concat(contains).slice(0, limit);
}

// -- Registro de evidencias de una especie en un área -------------------------
// keys: claves de EVIDENCE presentes · n: nº de registros por clave (GPS) ·
// obrasBy: obras que sustentan cada clave bibliográfica · obras: unión de obrasBy.
export const newRecord = () => ({ keys: new Set(), n: {}, obras: [], obrasBy: {} });
export function addWork(r, key, obra) {
  r.keys.add(key);
  const l = r.obrasBy[key] || (r.obrasBy[key] = []);
  if (!l.includes(obra)) l.push(obra);
  if (!r.obras.includes(obra)) r.obras.push(obra);
}

// -- Recursos secundarios (perezosos) ----------------------------------------
let evidenceDB = null;
export async function getEvidence() {
  if (evidenceDB) return evidenceDB;
  const ev = await loadJSON("evidencia");
  // Índices: por estado -> Map(sp -> {keys:Set, gg, gp, reg:[obra]})
  const byState = new Map(Object.keys(STATES).map((s) => [s, new Map()]));
  const byObra = new Map(), cultByObra = new Map();
  const touch = (st, sp) => {
    if (!byState.has(st)) byState.set(st, new Map());
    const m = byState.get(st);
    if (!m.has(sp)) m.set(sp, newRecord());
    return m.get(sp);
  };
  for (const [sid, e] of Object.entries(ev.species)) {
    const sp = Number(sid);
    for (const k of STATE_LIST_KEYS) for (const st of e[k] || []) touch(st, sp).keys.add(k);
    for (const k of COUNTED_KEYS) for (const [st, n] of Object.entries(e[k] || {})) {
      const r = touch(st, sp); r.keys.add(k); r.n[k] = (r.n[k] || 0) + n;
    }
    for (const [obra, sts] of e.reg || []) {
      if (!byObra.has(obra)) byObra.set(obra, new Set());
      byObra.get(obra).add(sp);
      for (const st of sts) addWork(touch(st, sp), "reg", obra);
    }
    // Plantas cultivadas según una obra regional (clave «regc», lista de estados): qué obra lo dice
    for (const [obra, sts] of e.regcO || []) {
      if (!cultByObra.has(obra)) cultByObra.set(obra, new Set());
      cultByObra.get(obra).add(sp);
      for (const st of sts) addWork(touch(st, sp), "regc", obra);
    }
  }
  // Especies con alguna ubicación subnacional (estado o coordenada) confirmada en alguna fuente: un
  // registro dudoso («?»), «Sin desglose» o de planta cultivada solo no cuenta como ubicación
  // (auditorías H12 de 2026-12-03 y B2 de 2026-12-12; config.js → cuentaComoPresencia)
  DB.locatedIds = new Set();
  for (const [, m] of byState) for (const [sp, r] of m) if ([...r.keys].some(cuentaComoPresencia)) DB.locatedIds.add(sp);
  evidenceDB = { raw: ev, byState, byObra, cultByObra };
  return evidenceDB;
}

export async function getObras() {
  // data/obras.json = regionales_index.json + correcciones curadas (pipeline del explorador)
  const idx = await loadJSON("obras");
  const map = new Map();
  for (const o of idx.obras || []) {
    // cita_corta / cita_completa vienen verificadas de data-curacion/citas_obras.csv.
    // Si faltaran (índice antiguo), se construye una forma provisional y se marca.
    if (!o.cita_corta) { o.cita_corta = `${o.autores} (${o.anio})`; o.cita_provisional = true; }
    if (!o.cita_completa) o.cita_completa = `${o.autores}. ${o.anio}. ${o.titulo}.`;
    map.set(o.id_obra, o);
  }
  return map;
}

export async function getGpsPoints() {
  const g = await loadJSON("gps");
  return g;
}

export async function getPdfCitas() { return loadJSON("pdfCitas").catch(() => null); }
// Historia y fuentes de la categoría de amenaza (scripts/build_explorador_data.py → conservacion.json)
export async function getConservacion() { return loadJSON("conservacion").catch(() => null); }
// Protólogos y literatura taxonómica: detalle de la evidencia «pro» (build_explorador_data.py → protologos.json)
export async function getProtologos() { return loadJSON("protologos").catch(() => null); }
// Respaldo de la presencia en Venezuela (scripts/auditar_respaldo_especies.py → respaldo.json). El archivo
// solo lista las especies de nivel distinto de meta.nivel_por_defecto; al cargarlo, cada especie recibe su
// nivel en sp.resp (filtro «resp»). Sin el archivo, sp.resp queda indefinido y el filtro no se aplica.
export async function getRespaldo() {
  const R = await loadJSON("respaldo").catch(() => null);
  if (R && !R._aplicado) {
    if (R.meta?.flora_hash && DB.meta?.flora_hash && R.meta.flora_hash !== DB.meta.flora_hash) {
      console.warn("respaldo.json no corresponde a flora.json (flora_hash distinto): no se usa.");
      return null;
    }
    const def = R.meta?.nivel_por_defecto ?? 1;
    for (const sp of DB.todas) sp.resp = R.species[String(sp.id)]?.n ?? def;
    DB.respConteos = R.meta?.conteos || null;
    R._aplicado = true;
  }
  return R;
}
// Plantas citadas como invasoras (scripts/invasoras.py → invasoras.json): al cargarlo, cada especie citada
// recibe su clase en sp.inv (config.js → INVASORAS), subcategoría del filtro «bio». Sin el archivo no se ofrecen.
export async function getInvasoras() {
  const I = await loadJSON("invasoras").catch(() => null);
  if (I && !DB.invLoaded) {
    if (I.meta?.flora_hash && DB.meta?.flora_hash && I.meta.flora_hash !== DB.meta.flora_hash) {
      console.warn("invasoras.json no corresponde a flora.json (flora_hash distinto): no se usa.");
      return null;
    }
    for (const sp of DB.todas) sp.inv = I.species[String(sp.id)]?.c || "";
    DB.invLoaded = true;
  }
  return I;
}
// Municipios de cada especie (municipios_especies.py): species[id][municipio] = {G, P, Ge, Pe, Gd, Pd, r, z, p}
export async function getMunicipios() {
  const C = await loadJSON("municipios").catch(() => null);
  if (C?.meta?.flora_hash && DB.meta?.flora_hash && C.meta.flora_hash !== DB.meta.flora_hash) {
    console.warn("municipios_especies.json no corresponde a flora.json (flora_hash distinto): no se usa.");
    return null;
  }
  return C;
}
// Ejemplares cultivados de GBIF con coordenada (generar_ocurrencias_gps.py → ocurrencias_cultivadas.json):
// evidencia «Cultivada (herbario)», nunca presencia. Puntos [id, lat, lon, n]; una ficha los recibe en getFicha.
export async function getCultivadas() {
  const C = await loadJSON("cultivadas").catch(() => null);
  if (C?.meta?.flora_hash && DB.meta?.flora_hash && C.meta.flora_hash !== DB.meta.flora_hash) {
    console.warn("ocurrencias_cultivadas.json no corresponde a flora.json (flora_hash distinto): no se usa.");
    return null;
  }
  return C;
}
// Ejemplares sin coordenadas con el estado de su etiqueta (ejemplares_etiqueta.json); «pt» = punto aproximado
export async function getEjemplaresEtiqueta() {
  const C = await loadJSON("ejemplaresEtiqueta").catch(() => null);
  if (C?.meta?.flora_hash && DB.meta?.flora_hash && C.meta.flora_hash !== DB.meta.flora_hash) {
    console.warn("ejemplares_etiqueta.json no corresponde a flora.json (flora_hash distinto): no se usa.");
    return null;
  }
  return C;
}
/**
 * Datos de la ficha de una especie (scripts/fichas_bloques.py → data/ficha/): solo su bloque, no los archivos
 * completos. Devuelve cada fuente con la forma de su archivo ({ meta…, species: { id: entrada } }; en wcvp, taxa),
 * con la entrada de esta especie, y sus puntos: gps [id, lat, lon, fuente, n] y cultivadas [id, lat, lon, n, fuente].
 */
export async function getFicha(sp) {
  const comun = await loadJSON("fichaComun");
  const clave = sp.powoId || `id:${sp.id}`;   // la misma regla que clave_y_bloque en fichas_bloques.py
  const b = (sp.powoId ? parseInt(sp.powoId, 10) : sp.id) % comun.meta.n_bloques;
  const d = (await loadJSON(`ficha_b${b}`, `data/ficha/b${String(b).padStart(3, "0")}.json`))[clave] || {};
  const r = {};
  for (const [fuente, tablas] of Object.entries(comun)) if (fuente !== "meta") {
    r[fuente] = { ...tablas, [fuente === "wcvp" ? "taxa" : "species"]: d[fuente] ? { [sp.id]: d[fuente] } : {} };
  }
  for (const k of ["gps", "cultivadas"]) r[k] = (d[k] || []).map((p) => [sp.id, ...p]);
  return r;
}
export async function getFichas() { return loadJSON("fichas"); }
export async function getAreasGps() { return loadJSON("areasGps"); }
export async function getEcoFlora() {
  const e = await loadJSON("ecoFlora");
  if (!e._bySp) {
    e._bySp = new Map(e.speciesEco.map(([sp, g, b]) => [sp, { g, b }]));
  }
  return e;
}

// -- Filtros taxonómicos globales --------------------------------------------
export const FILTER_DEFAULTS = () => ({
  q: "", family: "", genus: "", clade: "", habit: "", bio: "", lr: "", iu: "", src: "", threat: "", ubic: "", resp: "",
});

// Los filtros admiten VARIOS valores separados por comas (selección múltiple):
// dentro de un mismo filtro se combinan con «o»; entre filtros distintos, con «y».
export const multi = (v) => (v === "" || v == null ? null : new Set(String(v).split(",").filter((x) => x !== "")));
export const toggleValue = (cur, val) => {
  const s = multi(cur) || new Set();
  if (s.has(val)) s.delete(val);
  else {
    // Subcategorías («2.natural»): marcar una quita su categoría («2»), y al revés; si no, la suma las taparía
    for (const x of [...s]) if (x.startsWith(`${val}.`) || val.startsWith(`${x}.`)) s.delete(x);
    s.add(val);
  }
  return [...s].join(",");
};

/** Niveles de respaldo con alguna especie, [n, definición]: un nivel vacío no se muestra en la web. */
export const nivelesRespaldo = () => Object.entries(RESPALDO_NIVELES).filter(([n]) => !DB.respConteos || DB.respConteos[n] > 0);

/** Nivel cuyas especies no cuentan en los totales (respaldo.json → meta.niveles_sin_contar). */
const sinContar = (v) => DB.cuestionadas.some((s) => String(s.resp) === String(v));
export const nivelLabel = (n) => `${n}. ${RESPALDO_NIVELES[n].label}${sinContar(n) ? " (no cuenta en el total)" : ""}`;
/** Valor del filtro «resp» que muestra las especies fuera del total. */
export const respSinContar = () => [...new Set(DB.cuestionadas.map((s) => s.resp))].join(",");

/** Estatus biogeográfico y sus subcategorías de invasoras: [valor del filtro, nombre, es subcategoría]. */
export const estatusOpciones = () => DB.meta.bio_statuses.flatMap((l, i) => [
  [String(i), l, false],
  ...(DB.invLoaded ? Object.entries(INVASORAS).filter(([, d]) => d.bio === i).map(([k, d]) => [`${i}.${k}`, d.label, true]) : []),
]);
export const estatusLabel = (v) => {
  const [b, c] = String(v).split(".");
  return INVASORAS[c]?.label || DB.meta.bio_statuses[b] || v;
};

/** Filtros de la dirección. Descarta estatus y niveles que no existen y traduce el filtro «inv» de enlaces antiguos. */
export function leerFiltros(q) {
  const f = FILTER_DEFAULTS();
  for (const k of Object.keys(f)) if (q[k] != null) f[k] = q[k];
  const validos = (v, ok) => String(v).split(",").filter(ok).join(",");
  f.bio = validos(f.bio, (v) => { const [b, c] = v.split("."); return DB.meta.bio_statuses[b] && (c == null || INVASORAS[c]?.bio === Number(b)); });
  f.resp = validos(f.resp, (v) => RESPALDO_NIVELES[v]);
  for (const c of multi(q.inv) || []) if (INVASORAS[c]) { const v = `${INVASORAS[c].bio}.${c}`; if (!multi(f.bio)?.has(v)) f.bio = toggleValue(f.bio, v); }
  return f;
}

/** ¿La especie cumple un valor concreto de un filtro? (para contar opciones) */
export function matchOne(key, v, sp) {
  switch (key) {
    case "family": return sp.family === v;
    case "genus": return sp.genus === v;
    case "clade": return String(sp.cladeIdx) === v;
    case "habit": return String(sp.habitIdx) === v;
    case "bio": { const [b, c] = v.split("."); return String(sp.bio) === b && (c == null || sp.inv === c); }
    case "lr": return sp.lr === v;
    case "iu": return sp.iu === v;
    case "src": return sp.src.includes(Number(v));
    case "threat": return v === "lr" ? sp.lrThreat : v === "iu" ? sp.iuThreat : sp.lrThreat || sp.iuThreat;
    case "ubic": return DB.locatedIds ? (v === "si") === DB.locatedIds.has(sp.id) : true;
    case "resp": return sp.resp == null ? true : String(sp.resp) === v;
    default: return false;
  }
}

// Las especies cuestionadas solo entran si el lector marca su nivel de respaldo
const listaBase = (f) => ([...(multi(f.resp) || [])].some(sinContar) ? DB.todas : DB.species);

export function applyFilters(f, list = listaBase(f)) {
  const q = norm(f.q);
  const synHit = q ? new Set(DB.synonyms.filter((s) => (s._q ?? norm(s.name)).includes(q)).map((s) => s.accId)) : null;
  const fam = multi(f.family), gen = multi(f.genus), cla = multi(f.clade), hab = multi(f.habit), bio = multi(f.bio);
  const lr = multi(f.lr), iu = multi(f.iu), src = multi(f.src), thr = multi(f.threat), ubic = multi(f.ubic), resp = multi(f.resp);
  return list.filter((sp) => {
    if (fam && !fam.has(sp.family)) return false;
    if (gen && !gen.has(sp.genus)) return false;
    if (cla && !cla.has(String(sp.cladeIdx))) return false;
    if (hab && !hab.has(String(sp.habitIdx))) return false;
    if (bio && ![...bio].some((v) => matchOne("bio", v, sp))) return false;
    if (lr && !lr.has(sp.lr)) return false;
    if (iu && !iu.has(sp.iu)) return false;
    if (src && !sp.src.some((i) => src.has(String(i)))) return false;
    if (thr && !((thr.has("lr") && sp.lrThreat) || (thr.has("iu") && sp.iuThreat) || (thr.has("any") && (sp.lrThreat || sp.iuThreat)))) return false;
    if (ubic && DB.locatedIds) {
      const loc = DB.locatedIds.has(sp.id);
      if (!((ubic.has("si") && loc) || (ubic.has("no") && !loc))) return false;
    }
    if (resp && sp.resp != null && !resp.has(String(sp.resp))) return false;
    if (q) {
      const n = sp._q || { name: norm(sp.name), family: norm(sp.family), vern: sp.vern ? norm(sp.vern) : "" };
      const hit = n.name.includes(q) || n.family.includes(q) || (n.vern && n.vern.includes(q)) || synHit.has(sp.id);
      if (!hit) return false;
    }
    return true;
  });
}

// Conteos de facetas en un solo pase (auditoría H16): en vez de filtrar las ~19.500 especies una vez por
// grupo de filtros, se filtra una vez sin las facetas y se mira qué facetas activas falla cada especie.
// pool(k) = especies que cumplen todos los filtros salvo el de la faceta k (lo que cuenta esa faceta);
// res = las que cumplen todos (igual que applyFilters(f)).
export function facetPools(f, facetKeys) {
  const base = applyFilters({ ...f, ...Object.fromEntries(facetKeys.map((k) => [k, ""])) }, DB.todas);
  const active = facetKeys.map((k) => [k, multi(f[k])]).filter(([, sel]) => sel);
  const conResp = !!multi(f.resp);
  const res = [], pools = new Map(active.map(([k]) => [k, []]));
  if (!conResp) pools.set("resp", []);   // sin filtro de respaldo, las cuestionadas solo cuentan en su propia faceta
  for (const sp of base) {
    let fallo = null, nFallos = 0;
    if (!sp.cuenta && !conResp) { fallo = "resp"; nFallos = 1; }
    for (const [k, sel] of active) {
      let ok = false;
      for (const v of sel) if (matchOne(k, v, sp)) { ok = true; break; }
      if (!ok) { fallo = k; if (++nFallos > 1) break; }
    }
    if (nFallos === 0) { res.push(sp); for (const l of pools.values()) l.push(sp); }
    else if (nFallos === 1) pools.get(fallo).push(sp);
  }
  return { res, pool: (k) => pools.get(k) || res };
}

export function filtersActive(f) {
  return Object.entries(f).some(([k, v]) => v !== "" && v != null);
}
