// =============================================================================
// Motor de evidencias por área.
//
// Contrato: resolveArea(area) -> Promise<Map<spId, Record>>
//   Record = { keys: Set<evidenceKey>, n: {key: nº registros}, obras: [id_obra],
//              obrasBy: {key: [id_obra]} }   (ver newRecord en store.js)
// Cada resolver solo declara las evidencias que realmente existen en los datos.
// Ninguna evidencia excluye a otra: una especie acumula todas las suyas.
//
// Para añadir un nuevo tipo de área: registrar un resolver en RESOLVERS.
// Para añadir un nuevo tipo de evidencia: añadirlo a EVIDENCE (config.js) y
// poblar su clave en el resolver correspondiente.
// =============================================================================
import { EVIDENCE, EVIDENCE_BY_KEY, NATIONAL_SOURCE_COLORS, NATIONAL_SOURCES, refFull, FALLBACK_PALETTE } from "./config.js";
import { DB, getEvidence, getAreasGps, getObras, getInvasoras, newRecord, addWork } from "./store.js";
import { evidenceFromReport, isRevision } from "./analisis.js";

const rec = newRecord;
// Publicaciones con lista de estados en evidencia.json que cuentan como presencia en el país
const PAIS_KEYS = ["pro", "lrf", "arb"];

function addGps(out, layerData) {
  if (!layerData) return;
  for (const [src, key] of [["G", "gg"], ["P", "gp"]]) {
    for (const [sp, n] of layerData[src] || []) {
      if (!out.has(sp)) out.set(sp, rec());
      const r = out.get(sp);
      r.keys.add(key);
      r.n[key] = (r.n[key] || 0) + n;
    }
  }
}

const RESOLVERS = {
  // Escala nacional: las "evidencias" son las fuentes declaradas en flora.json
  // (meta.fuentes). Se generan dinámicamente: si el pipeline añade una fuente,
  // aparece aquí sin tocar código.
  // Además, las publicaciones que documentan la especie en el país (evidencia.json), aunque no la hayan
  // creado en el catálogo: toda obra regional o revisión, protólogo o lista roja con la especie en Venezuela
  // (antes el país solo mostraba las especies añadidas por una obra; petición del autor, 2026-12-20).
  async pais() {
    const [ev, obras, inv] = await Promise.all([getEvidence(), getObras(), getInvasoras()]);
    const porObra = new Set((DB.meta.fuentesRaw || []).flatMap((n, i) => (NATIONAL_SOURCES[n]?.porObra ? [i] : [])));
    const out = new Map();
    for (const sp of DB.todas) {   // las cuestionadas solo se ven con su filtro (store.js → applyFilters)
      const r = rec();
      for (const i of sp.src) if (!porObra.has(i)) r.keys.add(`src${i}`);
      if (inv?.species[String(sp.id)]) r.keys.add("exo");
      const e = ev.raw.species[sp.id];
      if (e) {
        for (const [obra] of e.reg || []) addWork(r, obras.get(obra) && isRevision(obras.get(obra)) ? "rev" : "reg", obra);
        for (const k of PAIS_KEYS) if ((e[k] || []).length) r.keys.add(k);
      }
      out.set(sp.id, r);
    }
    return out;
  },

  async estado(area) {
    const ev = await getEvidence();
    const m = ev.byState.get(area.id) || new Map();
    const out = new Map();
    for (const [sp, r] of m) {
      const obrasBy = Object.fromEntries(Object.entries(r.obrasBy).map(([k, l]) => [k, [...l]]));
      out.set(sp, { keys: new Set(r.keys), n: { ...r.n }, obras: [...r.obras], obrasBy });
    }
    return out;
  },

  async anp(area) { const g = await getAreasGps(); const out = new Map(); addGps(out, g.anp?.[area.id]); return out; },
  async cuencas(area) { const g = await getAreasGps(); const out = new Map(); addGps(out, g.cuencas?.[area.id]); return out; },

  // Formaciones vegetales y unidades de paisaje no tienen resolver: abren siempre el informe completo
  // (tipo custom; mapa.js → selectArea → runFromLayerArea), donde analisis.js asigna también «lre».

  // Estudio publicado: solo lo que cita la propia obra (decisión del autor, 2026-12-20); los registros con
  // coordenadas y las demás fuentes del área están en el informe (analisis.js).
  async zonas(area) {
    const ev = await getEvidence();
    const out = new Map();
    const obra = area.props?.id_obra;
    const lugar = area.toda ? "" : area.props?.lugar;   // obra con lugares: solo las especies de este (lugares_obras.csv)
    for (const sp of ev.byObra.get(obra) || []) {
      if (lugar && !(ev.raw.species[String(sp)].reg.find((r) => r[0] === obra)?.[2] || []).includes(lugar)) continue;
      if (!out.has(sp)) out.set(sp, rec());
      addWork(out.get(sp), "reg", obra);
    }
    // Cultivadas según la obra: no dice en qué lugar, así que solo salen con la obra entera
    if (!lugar) for (const sp of ev.cultByObra.get(obra) || []) if (!out.has(sp)) { out.set(sp, rec()); addWork(out.get(sp), "regc", obra); }
    return out;
  },
};

// Área dibujada, subida o convertida desde una capa (analizador de 4 niveles)
RESOLVERS.custom = async (area) => evidenceFromReport(area.report, area.opts || {});

export async function resolveArea(area) {
  const fn = RESOLVERS[area.type];
  if (!fn) throw new Error(`Tipo de área sin resolver: ${area.type}`);
  return fn(area);
}

// Descriptor de un tipo de evidencia (incluye las fuentes nacionales dinámicas).
export function evidenceDef(key) {
  if (EVIDENCE_BY_KEY[key]) return EVIDENCE_BY_KEY[key];
  if (key.startsWith("src")) {
    const i = Number(key.slice(3));
    const name = DB.meta.fuentes[i] || key;
    const raw = (DB.meta.fuentesRaw || [])[i] || name;
    const ref = NATIONAL_SOURCES[raw]?.ref;
    return {
      key, short: NATIONAL_SOURCES[raw]?.short || name, label: name, nota: NATIONAL_SOURCES[raw]?.nota,
      color: NATIONAL_SOURCE_COLORS[raw] || FALLBACK_PALETTE[i % FALLBACK_PALETTE.length],
      method: "Fuente con registro del taxón para Venezuela",
      desc: `El taxón figura para Venezuela en: ${name}.${ref ? " Referencia: " + refFull(ref, DB.meta) : ""}`,
    };
  }
  return { key, short: key, label: key, color: "#999", desc: "" };
}

// Orden estable: primero el orden de config, luego las dinámicas.
export function orderedKeys(keys) {
  const order = new Map(EVIDENCE.map((e, i) => [e.key, i]));
  return [...keys].sort((a, b) => {
    const oa = order.has(a) ? order.get(a) : 100 + Number(a.replace(/\D/g, "") || 0);
    const ob = order.has(b) ? order.get(b) : 100 + Number(b.replace(/\D/g, "") || 0);
    return oa - ob;
  });
}

/**
 * Contadores exactos sobre un conjunto de especies (ya filtrado taxonómicamente).
 * - present: tipos que existen en los datos del área (dirigido por datos).
 * - count[k]: especies con la evidencia k (no excluyentes entre sí).
 * - only[k]: especies cuya ÚNICA evidencia es k.
 * - records[k]: suma de registros (solo tipos con conteo).
 */
export function countEvidence(evMap, speciesIds) {
  const count = {}, only = {}, records = {};
  let total = 0, multi = 0;
  for (const id of speciesIds) {
    const r = evMap.get(id);
    if (!r || r.keys.size === 0) continue;
    total++;
    if (r.keys.size > 1) multi++;
    for (const k of r.keys) {
      count[k] = (count[k] || 0) + 1;
      if (r.n[k]) records[k] = (records[k] || 0) + r.n[k];
    }
    if (r.keys.size === 1) { const k = [...r.keys][0]; only[k] = (only[k] || 0) + 1; }
  }
  return { present: orderedKeys(Object.keys(count)), count, only, records, total, multi };
}

/**
 * Clase de presencia de un registro, derivada de config.js (campo presence y
 * marcas doubtful / audit / cultivated / inferred), de la más fuerte a la más débil
 * («dudoso» reúne los registros dudosos «?» y «Sin desglose»):
 *   "area" > "potencial" > "dudoso" > "cultivada" > "otra".
 * «Potencial» va antes que «dudoso» y «cultivada» porque la lista de la zona trae las posibles: así la suma de
 * registradas y posibles es el número de la lista (auditoría E-003, 2026-12-30).
 * Cada especie cae en exactamente una clase: los totales por clase suman el total.
 */
export const PRESENCE_CLASSES = ["area", "potencial", "dudoso", "cultivada", "otra"];
export function presenceClass(r) {
  let best = PRESENCE_CLASSES.length - 1;
  for (const k of r.keys) {
    const d = EVIDENCE_BY_KEY[k];
    if (!d) continue;
    const c = d.presence ? 0 : d.inferred ? 1 : d.doubtful || d.audit ? 2 : d.cultivated ? 3 : 4;
    if (c < best) best = c;
  }
  return PRESENCE_CLASSES[best];
}

/** Filtro por evidencias: mode "any" (al menos una) | "all" (todas) | "only" (exclusivamente esas). */
export function matchEvidence(r, selected, mode) {
  if (!selected || selected.size === 0) return true;
  if (!r) return false;
  if (mode === "all") { for (const k of selected) if (!r.keys.has(k)) return false; return true; }
  if (mode === "only") { for (const k of r.keys) if (!selected.has(k)) return false; return [...selected].some((k) => r.keys.has(k)); }
  for (const k of selected) if (r.keys.has(k)) return true;
  return false;
}
