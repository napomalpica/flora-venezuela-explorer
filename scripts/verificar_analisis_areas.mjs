// =============================================================================
// verificar_analisis_areas.mjs
// -----------------------------------------------------------------------------
// Verificación reproducible de los conteos de evidencia del analizador de áreas
// del Explorador (docs/explorador/). Ejecuta los MÓDULOS REALES del navegador
// (store.js, analisis.js, evidence.js, config.js) en Node, con los datos reales
// de docs/, y contrasta cada resultado con un recálculo INDEPENDIENTE hecho aquí
// directamente sobre los JSON (evidencia.json, flora.json).
//
// Reglas comprobadas:
//   R1  Estado completo (selección directa o ≥ 98 %) sin recorte altitudinal:
//       las claves estatales (cat, catQ, hg, hp, res) son exactamente las de
//       evidencia.json para ese estado y «pot» no se proyecta desde él.
//   R2  Polígono parcial o recorte altitudinal: «pot» = especies con «cat» en un
//       estado parcial, catAlt (o, si falta, la altitud de respaldo altRef) solapado
//       con el DEM del área y no cultivadas,
//       MENOS toda especie con alguna evidencia de presencia (config.presence).
//   ID  Coherencia de ids: cada derivado lleva el flora_hash de flora.json.
//   R6  Bibliografía regional sin localidad: estado de la especie en la obra + altitud de la especie;
//       presencia (regt) solo en estados cubiertos por completo, potencial (regp) en el resto.
//   R7  Aporte propio de la bibliografía: citada en un estado del área donde el Catálogo no la registra.
//   R8  Formaciones: altitud de la bibliografía (formaciones_alt.json) o, si no la hay, sin bordes < BORDE_FORMACION_PCT %.
//   R9  Superficie fuera de la capa de estados: solo la real (mar, otro país), no las rendijas de las celdas simplificadas.
//   R12 «Venezuela (todo el país)» con recorte de altitud (análisis desde el menú Relieve): su superficie
//       es la de las celdas cuya franja de 200 m está en el rango, y sin recorte la del país entero.
//   R11 Perfil del área (descripción de paisaje y vegetación): sus superficies por formación, unidad de
//       paisaje y franja de altitud suman la del área y coinciden con un recálculo directo de celdas.json.
//   R10 Libro Rojo de los Ecosistemas («lre»): en una formación, exactamente las especies que nombra
//       al describirla (ecosistemas_flora.json → libroRojo); fuera de las formaciones, ninguna.
//   ZO  celdas.json y areas_gps.json llevan el orden de zonas_regionales.geojson (zonas_ids).
//   R4  GPS: en polígonos dibujados/subidos, las especies con GPS son exactamente las que
//       tienen algún punto dentro del polígono (recálculo con Turf).
//   R5  Obras de varios estados sin desglose por especie: solo especies confirmadas en un
//       estado del área por otra fuente y con altitud compatible.
//   R13 Qué cuenta como presencia (auditoría 2026-12-12): «Sin desglose» (res), los dudosos y las
//       cultivadas nunca son presencia (config.cuentaComoPresencia, clase de evidence.presenceClass);
//       «Con ubicación» (store DB.locatedIds) = especies con alguna presencia firme en un estado;
//       dos polígonos iguales combinados miden lo mismo que uno solo (sin doble conteo).
//   R14 Municipios enteros: «mune» y «munb» salen solo de municipios_especies.json y son exactamente las
//       especies de ese municipio; fuera de los municipios (o con recorte) no aparecen.
//   R15 Obras que nombran las especies de varios lugares (lugares_obras.csv): en el área de un lugar solo
//       cuentan como presencia las especies que la obra nombra en un lugar que el área toca o cubre.
//   R18 Esfuerzo de muestreo (esfuerzo.geojson): ejemplares, especies y nivel de cada cuadro de 50 km, y
//       todas las obras repartidas en tres grupos (con lugar, de área amplia, sin lugar).
//   R20 Una obra no cuenta en un estado que no incluye aunque su área de estudio roce el límite.
//   R22 Un estudio solo cuenta como hecho en la zona (rega) si al menos ESTUDIO_EN_ZONA_PCT % de su área está
//       dentro (recálculo con Turf); si entra menos, son potenciales; si solo roza (ESTUDIO_ROCE_PCT), nada. Una obra que estudia otra
//       región (páramos) se dice como tal, y nunca es presencia en un estado cubierto en parte.
//   R27 Estado entero: los puntos GPS del panel son los de evidencia.json, también los que quedan a ≤ 0,5 km fuera del
//       borde dibujado (el mapa de riqueza y el panel daban una especie de diferencia en Sucre y en Falcón).
//   R21 Mapa de calor (js/calor.js): el número de cada lugar es el de especies distintas del filtro con un
//       punto GPS a menos del radio (recálculo directo, por distancia de círculo máximo con Turf).
//   R24 Formación como zona: solo cuentan los ejemplares con la formación clara en el mapa (gps_formacion);
//       ninguno se añade y los que faltan se declaran. En las demás zonas cuentan todos.
//   R25 Obras de varios estados sin desglose por especie, también las que tienen área de estudio: en un estado
//       completo solo son presencia las especies que otra fuente da allí (o de un lugar de ese único estado);
//       las demás, potenciales. El mapa de riqueza, el panel y el CSV del catálogo aplican la misma regla.
//   R3  Fuentes separadas: cada clave bibliográfica sale solo de sus obras;
//       los contadores de cada filtro (cualquiera / exclusivamente) coinciden
//       con las especies que devuelve el filtro; la partición por clase de
//       presencia suma el total.
//
// Uso (desde la raíz del repositorio; Node ≥ 22, sin dependencias):
//     node scripts/verificar_analisis_areas.mjs
// Los lugares de R15 y los puntos de R16 crecen con cada obra y son independientes entre sí: el script los
// reparte entre procesos auxiliares (él mismo con «--auxiliar») mientras hace el resto, y al final exige que
// se hayan comprobado todos. PARTES=1 en el entorno usa un solo auxiliar (equipos con poca memoria).
// Sale con código 1 si alguna comprobación falla.
// =============================================================================
import fs from "node:fs";
import os from "node:os";
import { fork } from "node:child_process";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath, pathToFileURL } from "node:url";

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const EXP = path.join(REPO, "docs", "explorador");

// --- Entorno mínimo de navegador: turf global y fetch sobre archivos locales ---
globalThis.window = globalThis;
vm.runInThisContext(fs.readFileSync(path.join(EXP, "vendor", "turf.min.js"), "utf8"));
globalThis.fetch = async (url) => {
  const p = path.resolve(EXP, decodeURI(url));
  if (!fs.existsSync(p)) return { ok: false, status: 404, json: async () => null };
  return { ok: true, status: 200, json: async () => JSON.parse(fs.readFileSync(p, "utf8")) };
};
const imp = (f) => import(pathToFileURL(path.join(EXP, "js", f)).href);
const cfg = await imp("config.js");
const store = await imp("store.js");
const ana = await imp("analisis.js");
const evm = await imp("evidence.js");
await store.initCore();
await store.getEvidence();

// --- Datos crudos para el recálculo independiente ---
const RAW = JSON.parse(fs.readFileSync(path.join(EXP, "data", "evidencia.json"), "utf8")).species;
const FLORA = new Map(JSON.parse(fs.readFileSync(path.join(REPO, "docs", "data", "flora.json"), "utf8")).species.map((a) => [a[0], a]));
const GPS = JSON.parse(fs.readFileSync(path.join(REPO, "docs", "data", "ocurrencias_gps.json"), "utf8")).points;
const ZONAS = JSON.parse(fs.readFileSync(path.join(REPO, "docs", "data", "zonas_regionales.geojson"), "utf8"));
const STATE_KEYS = cfg.STATE_LIST_KEYS;
const rawState = (st, k) => new Set(Object.entries(RAW).filter(([, e]) => (e[k] || []).includes(st)).map(([s]) => Number(s)));

let fails = 0;
const check = (ok, msg) => { if (!ok) fails++; console.log(`  ${ok ? "OK  " : "FALLA"} ${msg}`); };
const eqSet = (a, b) => a.size === b.size && [...a].every((x) => b.has(x));

async function runCase(name, items, recorte = {}, { enableRev = false } = {}) {
  await new Promise(setImmediate);   // cede el turno: así los procesos auxiliares reciben su siguiente tarea
  const t0 = performance.now();
  const rep = await ana.analyzeSelection({ items, recorte });
  const ms = performance.now() - t0;
  const disabled = enableRev ? new Set() : new Set(rep.works.filter((w) => w.type === "rev").map((w) => w.id));
  const m = await ana.evidenceFromReport(rep, { disabledWorks: disabled });
  const ids = [...m.keys()].filter((id) => m.get(id).keys.size);
  const c = evm.countEvidence(m, ids);
  console.log(`\n== ${name}  (${ms.toFixed(0)} ms)`);
  console.log(`   estados: ${rep.states.map((s) => `${s.s} ${s.cov.toFixed(1)} %`).join(", ")} · completos: ${rep.fullStates.join(",") || "—"} · DEM ${rep.demMin}–${rep.demMax} m · ${(rep.areaM2 / 1e6).toFixed(0)} km²${rep.crop ? ` · recorte ${rep.crop.lo ?? "—"}–${rep.crop.hi == null || !isFinite(rep.crop.hi) ? "∞" : rep.crop.hi} m${rep.crop.formaciones ? `, formaciones ${rep.crop.formaciones}` : ""}` : ""}`);
  console.log(`   especies: ${c.total} · por evidencia: ${c.present.map((k) => `${k}=${c.count[k]}`).join(" ")}`);

  // R1: claves estatales = evidencia.json en estados completos
  for (const k of STATE_KEYS) {
    const exp = new Set(); for (const st of rep.fullStates) for (const sp of rawState(st, k)) exp.add(sp);
    const got = new Set(ids.filter((id) => m.get(id).keys.has(k)));
    if (exp.size || got.size) check(eqSet(exp, got), `R1 ${k}: ${got.size} = evidencia.json (${exp.size})`);
  }
  if (rep.crop) check(rep.fullStates.length === 0, "R1 con recorte (altitud o formación) ningún estado cuenta como completo");
  if (rep.crop?.lo != null) check(rep.demMin >= rep.crop.lo && rep.demMax <= Math.min(rep.crop.hi ?? Infinity, 5000), `R2 DEM del área (${rep.demMin}–${rep.demMax}) dentro del recorte`);
  if (rep.crop?.formaciones) check(rep.ecos.list.every((e) => rep.crop.formaciones.includes(e.idx)), "R2 con recorte por formación solo quedan las formaciones elegidas");

  // R2: potencial recalculado de forma independiente
  const partial = rep.states.map((s) => s.s).filter((s) => !rep.fullStates.includes(s));
  const presence = new Set(cfg.EVIDENCE.filter((e) => e.presence).map((e) => e.key));
  const expPot = new Set();
  for (const st of partial) for (const [sid, e] of Object.entries(RAW)) {
    const id = Number(sid);
    const alt = e.catAlt || (e.altRef ? e.altRef.slice(0, 2) : null);
    if (!(e.cat || []).includes(st) || !alt || FLORA.get(id)?.[23] === 3) continue;
    if (!(alt[1] >= rep.demMin && alt[0] <= rep.demMax)) continue;
    const r = m.get(id);
    if (r && [...r.keys].some((k) => presence.has(k))) continue;
    expPot.add(id);
  }
  const gotPot = new Set(ids.filter((id) => m.get(id).keys.has("pot")));
  check(eqSet(expPot, gotPot), `R2 potencial: ${gotPot.size} = recálculo independiente (${expPot.size})`);
  const clash = ids.filter((id) => { const r = m.get(id); return r.keys.has("pot") && [...r.keys].some((k) => presence.has(k)); });
  check(clash.length === 0, `R2 ninguna especie con «pot» tiene otra evidencia de presencia (${clash.length})`);
  if (!partial.length) check(gotPot.size === 0, "R1 sin estados parciales, «pot» = 0");

  // R3: cada clave bibliográfica sale solo de sus obras activas
  for (const t of ["rega", "regt", "rev"]) {
    const exp = new Set(rep.works.filter((w) => w.type === t && !disabled.has(w.id)).flatMap((w) => w.ids));
    const got = new Set(ids.filter((id) => m.get(id).keys.has(t)));
    if (exp.size || got.size) check(eqSet(exp, got), `R3 ${t}: ${got.size} = especies de sus obras activas (${exp.size})`);
    const badWork = ids.filter((id) => (m.get(id).obrasBy[t] || []).some((o) => rep.works.find((w) => w.id === o)?.type !== t));
    if (got.size) check(badWork.length === 0, `R3 ${t}: obras asociadas solo de tipo ${t}`);
  }
  // R3: potenciales de la bibliografía sin localidad (regp ← regt, revp ← rev): potIds de sus
  // obras activas sin ninguna evidencia de presencia; nunca junto a una presencia.
  for (const [k, t] of [["regp", "regt"], ["revp", "rev"]]) {
    // una obra con lugares, o repartida entre estados (R25), puede ser a la vez presencia (rega) y potencial (regp)
    const exp = new Set(rep.works.filter((w) => (w.type === t || (t === "regt" && (w.meta.lugares || w.repartida))) && !disabled.has(w.id)).flatMap((w) => w.potIds)
      .filter((id) => !(m.get(id) && [...m.get(id).keys].some((x) => presence.has(x)))));
    const got = new Set(ids.filter((id) => m.get(id).keys.has(k)));
    if (exp.size || got.size) check(eqSet(exp, got), `R3 ${k}: ${got.size} = potenciales de sus obras sin otra presencia (${exp.size})`);
    const clashB = [...got].filter((id) => [...m.get(id).keys].some((x) => presence.has(x)));
    if (got.size) check(clashB.length === 0, `R3 ${k}: ninguna especie potencial tiene evidencia de presencia (${clashB.length})`);
  }
  // R7: aporte propio de la bibliografía = especies con regt/rev (o regp/revp) cuyo «cat» no
  // incluye ningún estado completo (o parcial) del área. Recálculo independiente desde RAW.
  {
    const parc = rep.states.map((x) => x.s).filter((x) => !rep.fullStates.includes(x));
    const catEn = (id, sts) => (RAW[String(id)]?.cat || []).some((x) => sts.includes(x));
    const has = (id, ks) => ks.some((k) => m.get(id).keys.has(k));
    const expA = new Set(ids.filter((id) => has(id, ["regt", "rev"]) && !catEn(id, rep.fullStates)));
    const expP = new Set(ids.filter((id) => has(id, ["regp", "revp"]) && !catEn(id, parc)));
    check(eqSet(expA, rep.soloBiblio.area) && eqSet(expP, rep.soloBiblio.pot),
      `R7 aporte propio de la bibliografía: ${rep.soloBiblio.area.size} documentadas + ${rep.soloBiblio.pot.size} potenciales = recálculo (${expA.size} + ${expP.size})`);
  }
  // R6: bibliografía regional sin localidad (regt, con desglose por especie): estado de la especie
  // en la obra ∩ estados del área permitidos, y altitud de la especie compatible con la del área.
  for (const w of rep.works.filter((x) => x.type === "regt" && !x.acotada && !x.parcial && !x.meta.lugares)) {
    const permitidos = new Set(w.meta.tiene_poligono ? (w.meta.estados_sin_poligono || []) : (w.meta.estados || []));
    const est = new Set(rep.states.map((x) => x.s).filter((x) => permitidos.has(x)));
    const full = new Set(rep.fullStates);
    const exp = new Set(), expPot = new Set();
    for (const [sid, e] of Object.entries(RAW)) {
      const rr = (e.reg || []).find((r) => r[0] === w.id);
      if (!rr) continue;
      const sts = rr[1];   // vacío = la obra no da el estado de esta especie
      if (!sts.some((x) => est.has(x))) continue;
      const alt = e.catAlt || (e.altRef ? e.altRef.slice(0, 2) : null);
      const f = FLORA.get(Number(sid));
      const altOk = alt ? alt[1] >= rep.demMin && alt[0] <= rep.demMax
        : (f?.[13] == null && f?.[14] == null) || ((f?.[14] ?? Infinity) >= rep.demMin && (f?.[13] ?? -Infinity) <= rep.demMax);
      if (!altOk) continue;
      (sts.some((x) => est.has(x) && full.has(x)) ? exp : expPot).add(Number(sid));
    }
    check(eqSet(exp, new Set(w.ids)) && eqSet(expPot, new Set(w.potIds)),
      `R6 ${w.id}: ${w.ids.length} en estado completo + ${w.potIds.length} potenciales = recálculo (estado de la obra + altitud de la especie) (${exp.size} + ${expPot.size})`);
  }
  // R5: obras de varios estados sin desglose por especie (p. ej. Flora de los Llanos): solo las
  // especies que otra fuente (config.STATE_CONFIRM_KEYS) sitúa en un estado del área, con
  // altitud compatible (catAlt o altRef; si no hay, la consolidada de flora.json).
  for (const w of rep.works.filter((x) => x.acotada)) {
    // obras con polígono: el criterio territorial solo vale en los estados que su polígono no cubre
    const permitidos = w.meta.tiene_poligono ? (w.meta.estados_sin_poligono || []) : (w.meta.estados || []);
    const est = new Set(rep.states.map((x) => x.s).filter((x) => permitidos.includes(x)));
    const exp = new Set(), expPot = new Set();
    for (const [sid, e] of Object.entries(RAW)) {
      if (!(e.reg || []).some((r) => r[0] === w.id)) continue;
      const conf = cfg.STATE_CONFIRM_KEYS.some((k) => e[k] && (Array.isArray(e[k]) ? e[k] : Object.keys(e[k])).some((x) => est.has(x)));
      const alt = e.catAlt || (e.altRef ? e.altRef.slice(0, 2) : null);
      const f = FLORA.get(Number(sid));
      const altOk = alt ? alt[1] >= rep.demMin && alt[0] <= rep.demMax
        : (f?.[13] == null && f?.[14] == null) || ((f?.[14] ?? Infinity) >= rep.demMin && (f?.[13] ?? -Infinity) <= rep.demMax);
      if (!(conf && altOk)) continue;
      const confFull = cfg.STATE_CONFIRM_KEYS.some((k) => e[k] && (Array.isArray(e[k]) ? e[k] : Object.keys(e[k])).some((x) => est.has(x) && rep.fullStates.includes(x)));
      (confFull ? exp : expPot).add(Number(sid));
    }
    check(eqSet(exp, new Set(w.ids)) && eqSet(expPot, new Set(w.potIds)),
      `R5 ${w.id}: ${w.ids.length} en estado completo + ${w.potIds.length} potenciales = recálculo (estado confirmado por otra fuente + altitud) (${exp.size} + ${expPot.size})`);
  }
  // R3: contadores = resultado de los filtros
  let okAny = true, okOnly = true;
  for (const k of c.present) {
    if (ids.filter((id) => evm.matchEvidence(m.get(id), new Set([k]), "any")).length !== c.count[k]) okAny = false;
    if (ids.filter((id) => evm.matchEvidence(m.get(id), new Set([k]), "only")).length !== (c.only[k] || 0)) okOnly = false;
  }
  check(okAny, "R3 contador de cada barra = especies del filtro «cualquiera»");
  check(okOnly, "R3 «solo esta» = especies del filtro «exclusivamente»");
  // R4: GPS recalculado de forma independiente (punto en polígono con Turf sobre
  // ocurrencias_gps.json) para zonas de polígonos dibujados o subidos, sin recortes.
  if (!rep.crop && items.every((it) => it.tipo === "poligono")) {
    const polys = items.map((it) => it.geom);
    const expG = new Set();
    for (const [sp, lat, lon] of GPS) {
      if (polys.some((g) => turf.booleanPointInPolygon([lon, lat], g, { ignoreBoundary: true }))) expG.add(sp);
    }
    const gotG = new Set(ids.filter((id) => m.get(id).keys.has("gg") || m.get(id).keys.has("gp")));
    const faltan = [...expG].filter((x) => !gotG.has(x)), sobran = [...gotG].filter((x) => !expG.has(x));
    check(faltan.length === 0 && sobran.length === 0, `R4 GPS: ${gotG.size} especies = recálculo punto-en-polígono (${expG.size}; faltan ${faltan.length}, sobran ${sobran.length})`);
  }
  const part = {}; for (const id of ids) { const k = evm.presenceClass(m.get(id)); part[k] = (part[k] || 0) + 1; }
  check(Object.values(part).reduce((a, b) => a + b, 0) === c.total, `R3 partición por clase suma el total: ${JSON.stringify(part)}`);
  return { rep, m, c, ms };
}

// --- Comprobaciones repartidas entre procesos: lugares de R15 y puntos de R16 ---
const OBRAS_CON_LUGARES = [
  ["vegetacion_guayana_huber_1995", "Huber (1995)", ["duida", "guaiquinima", "yapacana", "neblina", "auyan", "chimanta", "jaua", "sarisarinama", "aracamuni", "huachamacari", "yavi", "guanay", "marahuaka", "paru", "yutaje"]],
  ["pantepui_huber_rull_2019", "Huber & Rull (2019)", ["marahuaka", "aracamuni", "huachamacari", "yavi", "guanay", "chimanta"]],
  ["flora_guayana_vol2_1995", "Berry et al. (1995)", ["auyan_tepui", "macizo_del_chimanta", "cerro_duida", "cerro_yapacana", "cerro_guaiquinima", "cerro_autana", "rio_caura"]],
  ["flora_guayana_vol3_1997", "Berry et al. (1997)", ["auyan_tepui", "macizo_del_chimanta", "cerro_duida", "cerro_sipapo", "cerro_guaiquinima"]],
  ["flora_guayana_vol4_1998", "Berry et al. (1998)", ["cerro_duida", "cerro_sipapo", "cerro_guaiquinima", "sierra_de_la_neblina"]],
  ["flora_guayana_vol5_1999", "Berry et al. (1999)", ["auyan_tepui", "macizo_del_chimanta", "cerro_duida", "sierra_de_la_neblina", "cerro_guaiquinima"]],
  ["flora_guayana_vol6_2001", "Berry et al. (2001)", ["auyan_tepui", "macizo_del_chimanta", "cerro_duida", "sierra_de_la_neblina", "cerro_guaiquinima"]],
  ["flora_guayana_vol7_2003", "Berry et al. (2003)", ["auyan_tepui", "macizo_del_chimanta", "cerro_duida", "sierra_de_la_neblina", "cerro_guaiquinima"]],
  ["margarita_gonzalez_2007", "González (2007)", ["copey", "matasiete", "restinga", "marites"]],
  ["vegetacion_herbacea_guayana_huber_2006", "Huber (2006)", ["chimanta", "duida", "yavi", "guaiquinima", "autana"]],
  ["flora_llanos_duno_2007", "Duno de Stefano et al. (2007)", ["caparo", "ticoporo", "cinaruco_capanaparo", "aguaro_guariquito", "guarapiche"]],
  ["adiciones_llanos_aymard_2017", "Aymard (2017)", ["caparo", "ticoporo", "cinaruco_capanaparo", "aguaro_guariquito", "guarapiche"]],
  ["caura_ven_rodriguez_2008", "Rodríguez et al. (2008)", ["cerro_jaua", "cerro_sarisarinama", "sierra_maigualida", "rio_cusimi"]],
  ["manglares_sucre_cumana_2010", "Cumana et al. (2010)", ["pn_mochima"]],
];
const especiesDeLugar = (OID, ks) => new Set(Object.entries(RAW).filter(([, e]) => ((e.reg || []).find((r) => r[0] === OID)?.[2] || []).some((k) => ks.includes(k))).map(([s]) => Number(s)));

// R15: cada polígono, en sus propias cotas: solo los lugares cuyo polígono se cruza con él en esas cotas. El
// informe depende solo del polígono: el mismo cerro en varias obras se analiza una vez y se comprueba en cada una.
async function r15Poligono({ f, usos }) {
  const r = await runCase(`Lugar de ${usos.map((u) => u.CORTA).join(", ")}: ${f.properties.nombre}`, [{ tipo: "poligono", id: usos[0].k, nombre: usos[0].k, geom: { type: "Feature", properties: {}, geometry: f.geometry } }]);
  for (const { OID, CORTA, k } of usos) {
    const deLugar = (ks) => especiesDeLugar(OID, ks);
    const w = r.rep.works.find((x) => x.id === OID);
    // más las de otro lugar cuyo polígono se solapa con este (la cuenca del Caura entra en el monumento Guaiquinima)
    const otros = ZONAS.features.filter((x) => x.properties.id_obra === OID && turf.booleanIntersects(x, f)).map((x) => x.properties.lugar);
    const todos = deLugar(otros);
    check(w && [...deLugar([k])].every((id) => w.ids.includes(id)) && w.ids.every((id) => todos.has(id)), `R15 ${CORTA}, ${k}: ${w?.ids.length} especies = las que la obra nombra allí (${deLugar([k]).size}) o en un lugar que se solapa (${otros.filter((x) => x !== k).join(", ") || "ninguno"})`);
    check(w && w.potIds.every((id) => !deLugar([k]).has(id)), `R15 ${CORTA}, ${k}: ninguna de ellas figura además como potencial`);
  }
}

// R16: una obra situada por un punto cuenta en el área que contiene el punto, aunque la franja de altitud de su
// celda no coincida con la cota de la obra. Muchas obras (y volúmenes de una misma flora) comparten sitio: el
// informe de un recuadro no depende de la obra, así que se analiza una vez por coordenada y se mira cada obra.
function puntosR16(obras) {
  const citados = new Set();   // obra#lugar con alguna especie como presencia silvestre
  for (const e of Object.values(RAW)) for (const r of e.reg || []) for (const l of r[2] || []) citados.add(`${r[0]}#${l}`);
  const sitios = new Map();
  for (const f of ZONAS.features) {
    const { id_obra: oid, lugar } = f.properties;
    if (f.geometry.type !== "Point" || !obras.has(oid)) continue;
    // un lugar del que la obra solo cita plantas cultivadas no tiene presencia silvestre que contar
    if (lugar && !citados.has(`${oid}#${lugar}`)) continue;
    const c = f.geometry.coordinates, key = c.join(",");
    if (!sitios.has(key)) sitios.set(key, { c, obras: [] });
    sitios.get(key).obras.push([oid, lugar]);
  }
  return [...sitios.values()];
}
async function r16Sitio({ c: [x, y], obras }) {
  const d = 0.02;
  const geom = { type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: [[[x - d, y - d], [x + d, y - d], [x + d, y + d], [x - d, y + d], [x - d, y - d]]] } };
  const rep = await ana.analyzeSelection({ items: [{ tipo: "poligono", id: "punto", nombre: "punto", geom }], recorte: {} });
  return obras.filter(([oid]) => !rep.works.some((w) => w.id === oid && w.ids.length)).map(([oid, lugar]) => `${oid}${lugar ? `#${lugar}` : ""}`);
}

const POLIGONOS_R15 = new Map();
for (const [OID, CORTA, ks] of OBRAS_CON_LUGARES) for (const k of ks) {
  const f = ZONAS.features.find((x) => x.properties.id_obra === OID && x.properties.lugar === k), key = JSON.stringify(f.geometry);
  if (!POLIGONOS_R15.has(key)) POLIGONOS_R15.set(key, { f, usos: [] });
  POLIGONOS_R15.get(key).usos.push({ OID, CORTA, k });
}
const SITIOS_R16 = puntosR16(await store.getObras());
// Cola de tareas, la misma en todos los procesos: primero los polígonos con más vértices (los más lentos)
const TAREAS = [...[...POLIGONOS_R15].sort((a, b) => b[0].length - a[0].length).map(([, x]) => ({ r15: x })), ...SITIOS_R16.map((x) => ({ r16: x }))];
if (process.argv[2] === "--auxiliar") {   // hace las tareas que le da el proceso principal y le devuelve cada resultado
  process.on("message", async (n) => {
    if (n === null) process.exit(0);
    const lineas = [], log = console.log;
    console.log = (x) => lineas.push(x);
    fails = 0;
    const { r15, r16 } = TAREAS[n];
    const malas = r15 ? (await r15Poligono(r15), []) : await r16Sitio(r16);
    console.log = log;
    process.send({ n, fails, malas, texto: lineas.join("\n") });
  });
  process.send({ listo: true });
  await new Promise(() => {});
}
const N_PARTES = Math.max(1, Number(process.env.PARTES) || Math.min(3, os.availableParallelism() - 1));
const RESULTADOS = new Map();
let siguiente = 0;
const partes = Array.from({ length: N_PARTES }, () => new Promise((fin) => {
  const h = fork(fileURLToPath(import.meta.url), ["--auxiliar"]);
  h.on("message", (m) => {
    if (m.n !== undefined) RESULTADOS.set(m.n, m);
    h.send(siguiente < TAREAS.length ? siguiente++ : null);
  });
  h.on("error", (e) => fin(String(e)));
  h.on("close", fin);
}));
async function volcarPartes() {
  const codigos = await Promise.all(partes);
  const rs = [...RESULTADOS.values()].sort((a, b) => a.n - b.n), malas = rs.flatMap((r) => r.malas);
  for (const r of rs) { if (r.texto) console.log(r.texto); fails += r.fails; }
  console.log("\n== R15 y R16, comprobaciones repartidas");
  check(codigos.every((c) => c === 0) && RESULTADOS.size === TAREAS.length, `${RESULTADOS.size} de ${TAREAS.length} tareas hechas en ${N_PARTES} procesos auxiliares (códigos de salida: ${codigos.join(", ")})`);
  const usos = (l, k) => l.reduce((x, y) => x + y[k].length, 0);
  console.log(`   R15: ${usos([...POLIGONOS_R15.values()], "usos")} lugares en ${POLIGONOS_R15.size} polígonos distintos`);
  check(!malas.length, `R16 cada obra de localidad puntual cuenta en su propio punto: ${usos(SITIOS_R16, "obras")} en ${SITIOS_R16.length} coordenadas distintas${malas.length ? `; no cuentan: ${malas.join(", ")}` : ""}`);
}


// --- Coherencia de ids: flora_hash de flora.json = el de cada derivado ------------
// Los ids de flora.json cambian si entran especies; un derivado generado con otro flora.json
// apunta a especies equivocadas sin fallar. La lista de derivados vive en scripts/flora_hash.py.
{
  console.log("\n== Coherencia de ids (flora_hash)");
  const fh = JSON.parse(fs.readFileSync(path.join(REPO, "docs", "data", "flora.json"), "utf8")).meta?.flora_hash;
  check(Boolean(fh), `flora.json trae meta.flora_hash (${fh})`);
  const py = fs.readFileSync(path.join(REPO, "scripts", "flora_hash.py"), "utf8");
  const lista = [...py.match(/DERIVADOS = \[([\s\S]*?)\]/)[1].matchAll(/"([^"]+)"/g)].map((m) => m[1]);
  check(lista.length > 0, `derivados declarados en scripts/flora_hash.py: ${lista.length}`);
  for (const rel of lista) {
    const p = path.join(REPO, rel);
    if (!fs.existsSync(p)) { check(false, `${rel} no existe`); continue; }
    const h = JSON.parse(fs.readFileSync(p, "utf8")).meta?.flora_hash;
    check(h === fh, `${rel}: flora_hash ${h ?? "(sin sello)"}${h === fh ? "" : " ≠ flora.json → regenerar"}`);
  }
}
// --- Orden de las zonas de obras: celdas.json y areas_gps.json las indexan por posición -----
{
  console.log("\n== Orden de zonas_regionales.geojson (sello zonas_ids)");
  const ids = JSON.stringify(ZONAS.features.map(({ properties: p }) => p.lugar ? `${p.id_obra}#${p.lugar}` : p.id_obra));
  for (const rel of ["docs/explorador/data/celdas.json", "docs/explorador/data/areas_gps.json"]) {
    const z = JSON.parse(fs.readFileSync(path.join(REPO, rel), "utf8")).zonas_ids;
    check(JSON.stringify(z) === ids, `${rel}: zonas_ids ${z ? (JSON.stringify(z) === ids ? "= capa" : "≠ capa → python scripts/build_explorador_data.py --pasos areas,celdas") : "(sin sello)"}`);
  }
}

// --- Casos ---------------------------------------------------------------------
const box = (x0, y0, x1, y1) => ({ tipo: "poligono", id: "caja", nombre: "caja", geom: { type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]] } } });
const zona = (id) => ({ tipo: "poligono", id, nombre: id, geom: { type: "Feature", properties: {}, geometry: ZONAS.features.find((f) => f.properties.id_obra === id).geometry } });
const { C } = await ana.getCeldas();
const PARAMO = C.formaciones.findIndex((n) => /param/i.test(n));

await runCase("Mérida completo (selección directa del estado)", [{ tipo: "estado", id: "ME" }]);
await runCase("Mérida completo con recorte altitudinal 2.000–3.000 m", [{ tipo: "estado", id: "ME" }], { alt: [2000, 3000] });
await runCase("Nueva Esparta por polígono dibujado (≥ 98 %)", [box(-64.5, 10.68, -63.7, 11.25)]);
{ const r = await runCase("Polígono dentro de Guárico (sin mar ni frontera)", [box(-67.5, 8.5, -65.5, 9.5)]);
  check(r.rep.outsideM2 < 1e6, `R9 superficie «fuera de la capa de estados» de un polígono interior: ${(r.rep.outsideM2 / 1e6).toFixed(2)} km² (< 1 km²; se mide contra estados.geojson, no contra las celdas simplificadas)`);
  const m = await runCase("Polígono en la costa de Falcón (incluye mar)", [box(-69.8, 11.3, -69.0, 11.8)]);
  check(m.rep.outsideM2 > 1000e6, `R9 el mar sí cuenta como fuera: ${(m.rep.outsideM2 / 1e6).toFixed(0)} km²`); }
{ const LIT = JSON.parse(fs.readFileSync(path.join(EXP, "data", "formaciones_alt.json"), "utf8")).formaciones;
  const banda = (fi) => { const m = new Map(); for (const c of C.celdas) if (c[4] === fi) m.set(c[2], { a0: c[2], a1: c[3], area: (m.get(c[2])?.area || 0) + c[5] }); return [...m.values()].sort((x, y) => x.a0 - y.a0); };
  // R8a: cada formación con rango de la bibliografía (formaciones_alt.json): quedan las franjas que lo tocan (alt_max null = sin techo)
  for (const nombre of Object.keys(LIT)) {
    const fi = C.formaciones.indexOf(nombre), lit = LIT[nombre];
    const r = await runCase(`Formación «${nombre}» (altitud de la bibliografía)`, [{ tipo: "formacion", id: String(fi), nombre }]);
    const bs = banda(fi).filter((b) => b.a1 > lit.alt_min && (lit.alt_max == null || b.a0 < lit.alt_max));
    const area = bs.reduce((x, b) => x + b.area, 0);
    const techo = Math.min(bs[bs.length - 1].a1, 5000);   // la franja superior del DEM (9999) se informa como 5.000 m
    check(r.rep.demMin === bs[0].a0 && r.rep.demMax === techo && Math.abs(r.rep.areaM2 - area) < 1e6,
      `R8 ${nombre}: ${r.rep.demMin}–${r.rep.demMax} m y ${(r.rep.areaM2 / 1e6).toFixed(0)} km² = recálculo con ${lit.alt_min}–${lit.alt_max ?? "sin techo"} m (${ana.citaPagina(lit.cita, lit.pagina)}): ${bs[0].a0}–${techo} m, ${(area / 1e6).toFixed(0)} km²`);
    if (nombre === "Herbazales tepuyanos") check(!r.rep.works.some((w) => w.id === "sipapo_camaripano_2003"), "R8 un inventario de 80–150 m (río Sipapo) no se aplica a los herbazales tepuyanos");
  }
  // R8b: formación sin rango de la bibliografía: regla de bordes (< BORDE_FORMACION_PCT %)
  const sinLit = C.formaciones.find((n) => !LIT[n] && n === "Bosques nublados") || C.formaciones.find((n) => !LIT[n]);
  { const fi = C.formaciones.indexOf(sinLit);
    const r = await runCase(`Formación «${sinLit}» (sin rango de la bibliografía: bordes < 2 %)`, [{ tipo: "formacion", id: String(fi), nombre: sinLit }]);
    const bs = banda(fi), tot = bs.reduce((x, b) => x + b.area, 0);
    let i = 0, j = bs.length - 1;
    while (i < j && bs[i].area / tot * 100 < ana.BORDE_FORMACION_PCT) i++;
    while (j > i && bs[j].area / tot * 100 < ana.BORDE_FORMACION_PCT) j--;
    check(r.rep.demMin === bs[i].a0 && r.rep.demMax === bs[j].a1, `R8 ${sinLit}: ${r.rep.demMin}–${r.rep.demMax} m = recálculo ${bs[i].a0}–${bs[j].a1} m`); }
  // R12: todo el país, con y sin recorte de altitud
  { const total = C.celdas.reduce((x, c) => x + c[5], 0);
    const pf = await ana.perfilTerritorio([{ tipo: "pais", id: "VE", nombre: "Venezuela" }]);
    check(Math.abs(pf.areaM2 - total) < 1e6, `R12 Venezuela entera: ${(pf.areaM2 / 1e6).toFixed(0)} km² = todas las celdas (${(total / 1e6).toFixed(0)} km²)`);
    const r = await runCase("Venezuela entera entre 2.000 y 3.000 m", [{ tipo: "pais", id: "VE", nombre: "Venezuela" }], { alt: [2000, 3000] });
    const exp = C.celdas.filter((c) => c[2] >= 2000 && c[2] < 3000).reduce((x, c) => x + c[5], 0);
    check(Math.abs(r.rep.areaM2 - exp) < 1e6 && r.rep.demMin >= 2000 && r.rep.demMax <= 3000,
      `R12 Venezuela 2.000–3.000 m: ${(r.rep.areaM2 / 1e6).toFixed(0)} km² = celdas en esas franjas (${(exp / 1e6).toFixed(0)} km²), DEM ${r.rep.demMin}–${r.rep.demMax} m`); }
  // R17: la altitud que se muestra es la real de la zona (altitud_zonas.json), no la de sus franjas de 200 m, y
  // concuerda con ellas: el máximo cae en la franja más alta con terreno o por encima (cumbre medida o estrecha)
  { const Z = JSON.parse(fs.readFileSync(path.join(EXP, "data", "altitud_zonas.json"), "utf8"));
    const me = await ana.perfilTerritorio([{ tipo: "estado", id: "ME" }]);
    check(me.altitud.exacta && me.altitud.hi === 4978 && me.altitud.cumbre?.nombre === "Pico Bolívar", `R17 Mérida: ${me.altitud.lo}–${me.altitud.hi} m (${me.altitud.cumbre?.nombre})`);
    const r = await ana.analyzeSelection({ items: [{ tipo: "estado", id: "ME", nombre: "Mérida" }], recorte: { alt: [2000, 3000] } });
    check(r.altitud.lo === 2000 && r.altitud.hi === 3000 && !r.altitud.cumbre, `R17 Mérida 2.000–3.000 m: el recorte acota la altitud mostrada (${r.altitud.lo}–${r.altitud.hi} m)`);
    const malas = [];
    for (const tipo of ["estado", "municipio", "anp", "cuencas", "up"]) for (const [id, z] of Object.entries(Z[tipo])) {
      const pz = tipo === "estado" ? C.celdas.filter((c) => c[0] === id) : tipo === "up" ? C.celdas.filter((c) => c[1] === id) : (C[tipo][id] || []).map(([i]) => C.celdas[i]);
      if (!pz.length) continue;
      const lo = Math.min(...pz.map((c) => c[2])), hi = Math.max(...pz.map((c) => (c[3] >= 9999 ? 4800 : c[3])));
      if (z[0] > z[1] || z[1] > z[2] || z[1] < lo - 200 || z[1] > hi + 200 || z[2] < hi - 400) malas.push(`${tipo}:${id} ${z.slice(0, 3)} / franjas ${lo}–${hi}`);
    }
    check(!malas.length, `R17 altitud real de cada zona coherente con sus franjas${malas.length ? `: ${malas.length} no → ${malas.slice(0, 6).join("; ")}` : ""}`); }
  // R11: perfil del área = recálculo directo sobre celdas.json (estado entero: todas sus celdas)
  for (const st of ["GU", "ME"]) {
    const pf = await ana.perfilTerritorio([{ tipo: "estado", id: st }]);
    const celdas = C.celdas.filter((c) => c[0] === st);
    const tot = celdas.reduce((x, c) => x + c[5], 0);
    const porForm = new Map(); for (const c of celdas) porForm.set(c[4], (porForm.get(c[4]) || 0) + c[5]);
    const porUp = new Map(); for (const c of celdas) if (c[1]) porUp.set(c[1], (porUp.get(c[1]) || 0) + c[5]);
    const suma = (l) => l.reduce((x, y) => x + y.m2, 0);
    check(Math.abs(pf.areaM2 - tot) < 1e6 && Math.abs(suma(pf.formaciones) - tot) < 1e6 && Math.abs(suma(pf.bandas) - tot) < 1e6,
      `R11 ${st}: perfil ${(pf.areaM2 / 1e6).toFixed(0)} km² = celdas ${(tot / 1e6).toFixed(0)} km² (formaciones y franjas suman lo mismo)`);
    check(pf.formaciones.every((f) => Math.abs(f.m2 - (porForm.get(f.idx) || 0)) < 1e5) && pf.ups.every((u) => Math.abs(u.m2 - (porUp.get(u.name) || 0)) < 1e5),
      `R11 ${st}: superficie de cada formación y unidad de paisaje = recálculo directo (${pf.formaciones.length} formaciones, ${pf.ups.length} unidades)`);
  }
  { const r = await runCase("Formación «Bosques deciduos» (perfil del informe)", [{ tipo: "formacion", id: String(C.formaciones.indexOf("Bosques deciduos")), nombre: "Bosques deciduos" }]);
    check(Math.abs(r.rep.perfil.areaM2 - r.rep.areaM2) < 1e6, `R11 el perfil de una zona analizada usa la superficie del informe tras el recorte (${(r.rep.perfil.areaM2 / 1e6).toFixed(0)} km²)`); }
  // R24: ejemplares de una formación. El araguaney (aviso del autor, 2026-12-29) no sale en los manglares
  { const suma = (g) => [...g.values()].reduce((x, y) => x + y.G + y.P, 0);
    const pts = JSON.parse(fs.readFileSync(path.join(REPO, "docs", "data", "ocurrencias_gps.json"), "utf8")).points;
    check(C.gps_formacion.length === pts.length && C.gps_formacion.every((n, i) => n >= 0 && n <= pts[i][4]), "R24 gps_formacion va en paralelo a los puntos y nunca los supera");
    const fi = C.formaciones.indexOf("Bosques de manglares");
    const r = await runCase("Formación «Bosques de manglares» (ejemplares con la formación clara)", [{ tipo: "formacion", id: String(fi), nombre: "Bosques de manglares" }]);
    let claros = 0, todos = 0;
    pts.forEach((p, i) => { const c = C.celdas[C.gps_celda[i]]; if (c?.[4] === fi && c[2] >= r.rep.demMin && c[3] <= r.rep.demMax) { claros += C.gps_formacion[i]; todos += p[4]; } });
    check(suma(r.rep.gps) === claros && r.rep.porFormacion.fuera === todos - claros && claros < todos, `R24 manglares: ${suma(r.rep.gps)} ejemplares = recálculo (${claros} de ${todos}); ${r.rep.porFormacion.fuera} fuera, declarados`);
    const ara = [...FLORA.values()].find((s) => s[3] === "Handroanthus chrysanthus")[0];
    check(!r.rep.gps.has(ara), "R24 el araguaney no cuenta como registrado en los manglares");
    const ne = await runCase("Nueva Esparta (sin filtro de formación)", [{ tipo: "estado", id: "NE" }]);
    check(ne.rep.porFormacion === null, "R24 en un estado cuentan todos los ejemplares"); }
  // R10: Libro Rojo de los Ecosistemas («lre») por formación
  { const ECO = JSON.parse(fs.readFileSync(path.join(REPO, "docs", "data", "ecosistemas_flora.json"), "utf8"));
    for (const nombre of ["Bosques deciduos", "Arbustales y herbazales parameros"]) {
      const fi = C.formaciones.indexOf(nombre);
      const r = await runCase(`Formación «${nombre}» (Libro Rojo de los Ecosistemas)`, [{ tipo: "formacion", id: String(fi), nombre }]);
      const exp = new Set(ECO.libroRojo[nombre] || []);
      const got = new Set([...r.m.keys()].filter((id) => r.m.get(id).keys.has("lre")));
      check(exp.size > 0 && eqSet(exp, got), `R10 ${nombre}: ${got.size} especies «lre» = libroRojo (${exp.size})`);
      check([...got].every((id) => !r.m.get(id).keys.has("pot")), `R10 ${nombre}: ninguna especie del Libro Rojo queda como potencial`);
    }
    const est = await runCase("Mérida (no es formación: sin «lre»)", [{ tipo: "estado", id: "ME" }]);
    check(![...est.m.values()].some((x) => x.keys.has("lre")), "R10 un estado no recibe «lre»"); }
  // R8c: si el usuario fija la altitud, manda la suya
  const fh = C.formaciones.indexOf("Herbazales tepuyanos");
  const r2 = await runCase("Herbazales tepuyanos con altitud fijada por el usuario (0–3.000 m)", [{ tipo: "formacion", id: String(fh), nombre: "Herbazales tepuyanos" }], { alt: [0, 3000] });
  check(r2.rep.demMin === banda(fh)[0].a0 && !r2.rep.crop?.bordes, "R8 si el usuario fija la altitud, no se aplica la de la bibliografía ni los bordes"); }
{ const r = await runCase("Polígono de tierras bajas en Bolívar (Guiana Shield con altitud por especie)", [box(-64.6, 7.4, -63.6, 8.0)]);
  const w = r.rep.works.find((x) => x.id === "guiana_shield_venezuela_funk_2007");
  check(w && w.fueraAlt > 0, `el Guiana Shield omite especies fuera de la altitud del área (${w?.fueraAlt ?? 0}) y cuenta ${(w?.ids.length ?? 0) + (w?.potIds.length ?? 0)}`);
  check(w && w.ids.length === 0 && w.potIds.length > 0, `con Bolívar cubierto solo en parte, el Guiana Shield aporta solo potenciales (${w?.potIds.length ?? 0}), ninguna presencia`); }
await runCase("Polígono parcial en Mérida", [box(-71.3, 8.5, -71.0, 8.7)]);
{ const r = await runCase("Polígono dibujado que cruza varios estados (Apure, Bolívar, Amazonas…)", [box(-68.6, 5.6, -64.0, 8.3)]);
  check(r.rep.states.length >= 4 && r.rep.fullStates.length === 0, `el polígono reconoce todos los estados que cruza (${r.rep.states.map((s) => s.s).join(", ")}), ninguno completo`);
  const proj = new Set(r.rep.proj.states);
  check(r.rep.states.every((s) => proj.has(s.s)), "el «Potencial» se proyecta desde TODOS los estados que cruza el polígono, no desde uno"); }
await runCase("Polígono parcial en Mérida con revisiones taxonómicas activadas", [box(-71.3, 8.5, -71.0, 8.7)], {}, { enableRev: true });
await runCase("Polígono parcial en Mérida con recorte 2.400–3.400 m", [box(-71.3, 8.5, -71.0, 8.7)], { alt: [2400, 3400] });
await runCase("Zona de estudio de Vera (2010), cienaga_la_palmita_vera_2010", [zona("cienaga_la_palmita_vera_2010")]);
{ const r = await runCase("Parque Nacional Guaramacal (área protegida)", [{ tipo: "anp", id: "62" }]);
  const w = r.rep.works.find((x) => x.id === "guaramacal_monocot_dorr_2014");
  check(w?.type === "rega", `Dorr (2014) se aplica como bibliografía local (rega) en su parque: ${w?.type || "no aplicada"}, ${w?.ids.length ?? 0} especies`); }
// Fase 2: territorios combinados y recorte por formación vegetal
{ const r = await runCase("Lara + PN Guaramacal (territorios combinados)", [{ tipo: "estado", id: "LA" }, { tipo: "anp", id: "62" }]);
  check(r.rep.fullStates.includes("LA") && !r.rep.fullStates.includes("TR"), "Lara completo; Trujillo (solo el parque) parcial"); }
await runCase("Mérida, solo páramo, 3.000–4.600 m (recorte por formación y altitud)", [{ tipo: "estado", id: "ME" }], { alt: [3000, null], formaciones: [PARAMO] });
{ const r = await runCase("Formación vegetal completa (antes ~21 s)", [{ tipo: "formacion", id: "0" }]);
  check(r.ms < 3000, `se analiza en menos de 3 s (${r.ms.toFixed(0)} ms)`); }

// --- R13: qué cuenta como presencia y solapes de zonas combinadas -----------------
{
  console.log("\n== R13 qué cuenta como presencia; zonas combinadas que se solapan");
  const noPres = cfg.EVIDENCE.filter((e) => e.doubtful || e.audit || e.cultivated || e.inferred).map((e) => e.key);
  check(noPres.length > 0 && noPres.every((k) => !cfg.cuentaComoPresencia(k)), `ninguna clave dudosa, de auditoría, cultivada o inferida cuenta como presencia (${noPres.join(", ")})`);
  check(!cfg.cuentaComoPresencia("res") && !cfg.CHOR_DEFAULT_KEYS.includes("res"), "«Sin desglose» (res) no es presencia ni entra en la coropleta por defecto");
  const clase = (keys) => evm.presenceClass({ keys: new Set(keys) });
  check(clase(["res"]) !== "area" && clase(["hgc"]) === "cultivada" && clase(["hpc"]) === "cultivada" && clase(["proC"]) === "cultivada" && clase(["catQ"]) === "dudoso",
    `clase de presencia: res → ${clase(["res"])}, hgc → ${clase(["hgc"])}, hpc → ${clase(["hpc"])}, proC → ${clase(["proC"])}, catQ → ${clase(["catQ"])}`);
  // «Con ubicación»: recálculo independiente sobre evidencia.json (una obra que cita la especie sin decir el estado no la ubica)
  const exp = new Set();
  for (const [sid, e] of Object.entries(RAW)) {
    if (Object.entries(e).some(([k, v]) => cfg.cuentaComoPresencia(k) && (k === "reg" ? v.some((r) => r[1].length) : Array.isArray(v) ? v.length : v && typeof v === "object" && Object.keys(v).length))) exp.add(Number(sid));
  }
  const got = store.DB.locatedIds;
  check(eqSet(exp, got), `«Con ubicación»: ${got.size} = especies con alguna presencia firme en evidencia.json (${exp.size})`);
  const cultKeys = cfg.EVIDENCE.filter((d) => d.cultivated).map((d) => d.key);
  const soloCult = Object.entries(RAW).filter(([, e]) => cultKeys.some((k) => e[k]) && !Object.keys(e).some((k) => cfg.cuentaComoPresencia(k))).map(([s]) => Number(s));
  check(soloCult.every((id) => !got.has(id)), `las ${soloCult.length} especies solo cultivadas no figuran «con ubicación»`);
  // Dos polígonos iguales: la superficie de la unión, no la suma
  const a = await ana.analyzeSelection({ items: [box(-71.3, 8.5, -71.0, 8.7)], recorte: {} });
  const b = await ana.analyzeSelection({ items: [box(-71.3, 8.5, -71.0, 8.7), { ...box(-71.3, 8.5, -71.0, 8.7), id: "caja2" }], recorte: {} });
  check(Math.abs(a.areaM2 - b.areaM2) < 1e6, `dos polígonos iguales combinados: ${(b.areaM2 / 1e6).toFixed(1)} km² = uno solo (${(a.areaM2 / 1e6).toFixed(1)} km²)`);
}

// --- R14: municipios ---------------------------------------------------------------
{
  const D = JSON.parse(fs.readFileSync(path.join(EXP, "data", "municipios_especies.json"), "utf8"));
  const solo = (ids, k) => new Set(Object.entries(D.species).filter(([, d]) => ids.some((m) => d[m] && (k === "mune" ? d[m].Ge || d[m].Pe || d[m].Gd || d[m].Pd : d[m].r || d[m].z || d[m].p))).map(([s]) => Number(s)));
  for (const [nombre, id] of [["Municipio Río Negro (Amazonas)", "0207"], ["Municipio Caripe (Monagas)", "1604"]]) {
    const r = await runCase(nombre, [{ tipo: "municipio", id }], {}, { enableRev: true });
    for (const k of ["mune", "munb"]) {
      const got = new Set([...r.m].filter(([, x]) => x.keys.has(k)).map(([s]) => s));
      check(eqSet(got, solo([id], k)), `R14 ${k}: ${got.size} = municipios_especies.json (${solo([id], k).size})`);
    }
  }
  const c = await runCase("Municipio Río Negro sobre 1.000 m (recorte)", [{ tipo: "municipio", id: "0207" }], { alt: [1000, null] });
  check(![...c.m.values()].some((x) => x.keys.has("mune") || x.keys.has("munb")), "R14 con recorte de altitud no se usan la etiqueta ni la obra, que no dan el punto");
}

// --- R15: obras con lugares --------------------------------------------------------
await volcarPartes();
for (const [OID, CORTA] of OBRAS_CON_LUGARES) {
  const L = (await store.getObras()).get(OID).lugares;
  const deLugar = (ks) => especiesDeLugar(OID, ks);
  const sinCat = Object.entries(RAW).filter(([, e]) => ((e.reg || []).find((r) => r[0] === OID)?.[2] || []).some((k) => !L[k])).length;
  check(sinCat === 0, `R15 todos los lugares de evidencia.json están en obras.json (${sinCat} sin catalogar)`);
  if (!Object.values(L).some((x) => x.estados.includes("DA"))) continue;
  const e = await runCase("Delta Amacuro completo", [{ tipo: "estado", id: "DA" }]);
  const w = e.rep.works.find((x) => x.id === OID);
  // estado completo: las especies de sus lugares y las que la obra da para el estado sin nombrar un lugar
  const ks = Object.keys(L).filter((k) => L[k].estados.every((s) => s === "DA"));
  const esp = deLugar(ks);
  for (const [s, x] of Object.entries(RAW)) if ((x.reg || []).find((r) => r[0] === OID)?.[1]?.includes("DA")) esp.add(Number(s));
  check(w && eqSet(new Set(w.ids), esp), `R15 Delta Amacuro: ${w?.ids.length} especies de sus ${ks.length} lugares o del estado (${esp.size})`);
}
// R20: un área de estudio que solo roza el límite de un estado que la obra no incluye no cuenta en él
// (la cuenca del Caura, en Bolívar, tocaba Guárico y Anzoátegui y les sumaba toda su lista)
for (const [st, nombre] of [["GU", "Guárico"], ["AN", "Anzoátegui"]]) {
  const obras = await store.getObras();
  const r = await runCase(`${nombre} completo`, [{ tipo: "estado", id: st }]);
  const ajenas = r.rep.works.filter((w) => w.type === "rega" && w.ids.length && (obras.get(w.id)?.estados || []).length && !obras.get(w.id).estados.includes(st) && !r.rep.fullStates.some((x) => obras.get(w.id).estados.includes(x)));
  check(!ajenas.length, `R20 ${nombre}: ninguna obra de otro estado cuenta en él (${ajenas.map((w) => w.id).join(", ") || "0"})`);
}
// Lugar «extenso» (la cuenca de un río entero) que el área solo toca: sus especies son potenciales, no presencia
{
  const OID = "flora_guayana_vol2_1995", L = (await store.getObras()).get(OID).lugares;
  const reg = (id) => (RAW[String(id)]?.reg || []).find((r) => r[0] === OID);
  const r = await runCase("Recuadro dentro de la cuenca del Caura", [box(-64.9, 6.9, -64.6, 7.2)]);
  const w = r.rep.works.find((x) => x.id === OID);
  const ext = (id) => (reg(id)?.[2] || []).some((k) => L[k].extenso && L[k].estados.includes("BO"));
  check(L.rio_caura?.extenso && w && w.potIds.some(ext), `R15 cuenca del Caura en parte: ${w?.potIds.filter(ext).length} especies de un río extenso, como potenciales`);
  check(w && w.ids.every((id) => (reg(id)[2] || []).some((k) => !L[k].extenso)), `R15 cuenca del Caura en parte: ninguna especie citada solo en el río cuenta como presencia (${w?.ids.length} por otro lugar)`);
  check(w && w.potIds.every((id) => { const E = RAW[String(id)], a = ana.altitudPotencial(E); return !a || (a[1] >= r.rep.demMin && a[0] <= r.rep.demMax); }), "R15 cuenca del Caura en parte: toda potencial tiene altitud compatible con el área");
}

// Flora de los Llanos y sus adiciones: el catálogo da el estado de cada especie y, en algunas, el parque o la reserva. Estado completo =
// todas las del estado; en parte de él, presencia solo las del parque o la reserva que toca y potenciales las del estado
for (const [OID, CORTA] of [["flora_llanos_duno_2007", "Flora de los Llanos"], ["adiciones_llanos_aymard_2017", "Aymard (2017)"]]) {
  const reg = (id) => (RAW[String(id)]?.reg || []).find((r) => r[0] === OID);
  const deBA = new Set(Object.keys(RAW).map(Number).filter((id) => reg(id)?.[1]?.includes("BA")));
  const b = await runCase("Barinas completo", [{ tipo: "estado", id: "BA" }]);
  const w = b.rep.works.find((x) => x.id === OID);
  check(w && eqSet(new Set(w.ids), deBA), `R15 ${CORTA}, Barinas completo: ${w?.ids.length} especies = las que la obra da en Barinas (${deBA.size})`);
  const p = await runCase("Recuadro de los Llanos de Barinas, fuera de las reservas", [box(-69.6, 8.2, -69.3, 8.5)]);
  const v = p.rep.works.find((x) => x.id === OID);
  check(v && !v.ids.length && v.potIds.length && v.potIds.every((id) => deBA.has(id)), `R15 ${CORTA}, parte de Barinas: ${v?.potIds.length} especies del estado, todas como potenciales (${v?.ids.length} como presencia)`);
}

// «Gran Sabana» = municipio entero: presencia en el municipio completo y solo potencial en una parte de él
{
  const OID = "flora_guayana_vol2_1995";
  const solo = new Set(Object.entries(RAW).filter(([, e]) => { const r = (e.reg || []).find((x) => x[0] === OID); return r?.[2]?.length === 1 && r[2][0] === "gran_sabana"; }).map(([s]) => Number(s)));
  const m = await runCase("Municipio Gran Sabana completo", [{ tipo: "municipio", id: "0704" }]);
  const w = m.rep.works.find((x) => x.id === OID);
  check(solo.size && [...solo].every((id) => w.ids.includes(id)), `R15 municipio Gran Sabana: sus ${solo.size} especies citadas solo en «Gran Sabana» cuentan como presencia`);
  const p = await runCase("Recuadro al sur de Luepa, Gran Sabana", [box(-61.6, 5.4, -61.3, 5.7)]);
  const v = p.rep.works.find((x) => x.id === OID);
  check(v && ![...solo].some((id) => v.ids.includes(id)) && [...solo].some((id) => v.potIds.includes(id)), `R15 parte de la Gran Sabana: ${[...solo].filter((id) => v?.potIds.includes(id)).length} de ellas, como potenciales`);
  // un río trazado: lejos de su franja no da nada
  const q = await runCase("Recuadro del cerro Yaví, lejos del Orinoco", [box(-66.0, 5.5, -65.7, 5.8)]);
  const u = q.rep.works.find((x) => x.id === OID);
  const rio = new Set(Object.entries(RAW).filter(([, e]) => { const r = (e.reg || []).find((x) => x[0] === OID); return r?.[2]?.length === 1 && r[2][0] === "rio_orinoco_amazonas" && r[1].length === 1; }).map(([s]) => Number(s)));
  check(rio.size && ![...rio].some((id) => u?.ids.includes(id) || u?.potIds.includes(id)), `R15 lejos del Orinoco: ninguna de las ${rio.size} especies citadas solo en el río (Amazonas) sale en el área`);
}

// --- R19: las especies cuestionadas por la bibliografía (respaldo.json, nivel 4) no cuentan en ningún total y
// solo aparecen al marcar su nivel. Recálculo independiente desde respaldo.json y flora.json.
{
  const resp = JSON.parse(fs.readFileSync(path.join(EXP, "data", "respaldo.json"), "utf8")).species;
  const q = new Set([...FLORA.keys()].filter((id) => resp[String(id)]?.n === 4));
  const { DB, applyFilters, facetPools, FILTER_DEFAULTS } = store;
  const F = (o) => ({ ...FILTER_DEFAULTS(), ...o });
  const ids = (l) => new Set(l.map((s) => s.id)), limpia = (l) => l.every((s) => !q.has(s.id));
  check(DB.species.length === FLORA.size - q.size && limpia(DB.species) && DB.byId.size === FLORA.size, `R19 total: ${DB.species.length} = ${FLORA.size} − ${q.size} cuestionadas, que conservan su ficha`);
  const enFam = [...DB.families.values()].flat(), enGen = [...DB.genera.values()].flat();
  check(enFam.length === DB.species.length && enGen.length === DB.species.length && limpia(enFam) && limpia(enGen), "R19 familias y géneros suman el total, sin cuestionadas");
  check(limpia(applyFilters(F({}))) && limpia(applyFilters(F({ bio: "1" }))) && eqSet(ids(applyFilters(F({ resp: "4" }))), q), "R19 sin marcar el nivel 4 no aparece ninguna; al marcarlo, todas");
  check(DB.cuestionadas.every((s) => store.estatusDe(s) === cfg.ESTATUS_SIN_CONFIRMAR.label) && DB.species.every((s) => store.estatusDe(s) === DB.meta.bio_statuses[s.bio])
    && ["0", "1", "2", "3"].every((b) => !applyFilters(F({ resp: "4", bio: b })).length), "R19 las cuestionadas figuran con «Estatus sin confirmar» y ningún estatus las trae; las demás, con el suyo");
  const claves = ["family", "bio", "resp", "clade", "src"];
  const P = facetPools(F({}), claves), P4 = facetPools(F({ resp: "4", bio: "1" }), claves);
  check(limpia(P.res) && limpia(P.pool("bio")) && P.pool("resp").length === FLORA.size && P4.res.length === applyFilters(F({ resp: "4", bio: "1" })).length, "R19 conteos de los filtros coherentes con la lista");
}

// --- R18: esfuerzo de muestreo (esfuerzo.geojson). Recálculo independiente: ejemplares desde
// ocurrencias_gps.json, especies por obra desde evidencia.json y nivel desde los umbrales del meta.
{
  const leer = (p) => JSON.parse(fs.readFileSync(path.join(REPO, "docs", p), "utf8"));
  const G = leer("explorador/data/esfuerzo.geojson"), oc = leer("data/ocurrencias_gps.json").points;
  const ev = leer("explorador/data/evidencia.json").species, M = G.meta, u = M.umbrales;
  const T = globalThis.turf;
  for (const f of G.features) { f._b = T.bbox(f); f._ej = 0; f._sp = new Set(); }
  let dentro = 0;
  // Un punto a <= 0,5 km de la costa o la frontera cuenta en el cuadro más próximo (territorio.TOLERANCIA_FRONTERA_KM)
  const TOL_KM = 0.5, cerca = (x, lon, lat, m) => lon >= x._b[0] - m && lon <= x._b[2] + m && lat >= x._b[1] - m && lat <= x._b[3] + m;
  // Distancia plana en km al borde (a 0,5 km la curvatura no cuenta)
  const kmBorde = (x, lon, lat) => {
    const ky = 110.57, kx = 111.32 * Math.cos(lat * Math.PI / 180);
    let m = Infinity;
    for (const pol of x.geometry.type === "Polygon" ? [x.geometry.coordinates] : x.geometry.coordinates) for (const an of pol)
      for (let i = 1; i < an.length; i++) {
        const ax = (an[i - 1][0] - lon) * kx, ay = (an[i - 1][1] - lat) * ky;
        const dx = (an[i][0] - lon) * kx - ax, dy = (an[i][1] - lat) * ky - ay, l2 = dx * dx + dy * dy;
        const s = l2 ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / l2)) : 0;
        m = Math.min(m, Math.hypot(ax + s * dx, ay + s * dy));
      }
    return m;
  };
  const masProximo = (lon, lat) => {
    let mejor = null, dm = TOL_KM;
    for (const x of G.features) if (cerca(x, lon, lat, 0.005)) {
      const d = kmBorde(x, lon, lat);
      if (d <= dm) { dm = d; mejor = x; }
    }
    return mejor;
  };
  const cuenta = (sp) => store.DB.byId.get(sp)?.cuenta;
  for (const [sp, lat, lon, , n] of oc) {
    const f = G.features.find((x) => cerca(x, lon, lat, 0) && T.booleanPointInPolygon([lon, lat], x)) || masProximo(lon, lat);
    if (f) { f._ej += n; if (cuenta(sp)) f._sp.add(sp); dentro += n; }
  }
  // Las coordenadas publicadas están redondeadas: un punto del borde entre dos cuadros puede cambiar de cuadro
  const tot = G.features.reduce((s, f) => s + f.properties.ej, 0);
  check(tot === M.ejemplares_en_cuadros && Math.abs(tot - dentro) / tot < 0.002, `R18 ejemplares en los cuadros: ${tot} (recálculo con puntos redondeados: ${dentro})`);
  const dif = G.features.filter((f) => Math.abs(f.properties.s - f._sp.size) > Math.max(5, 0.05 * f.properties.s));
  check(dif.length <= 0.02 * G.features.length, `R18 especies por cuadro: ${G.features.length - dif.length} de ${G.features.length} coinciden con el recálculo (±5 %)`);
  const citadas = new Map();
  for (const r of Object.values(ev)) for (const x of r.reg || []) citadas.set(x[0], (citadas.get(x[0]) || 0) + 1);
  let mal = 0;
  for (const { properties: p } of G.features) {
    const d = p.d, c = p.c || 0;
    const e = d >= u.dens_alta && c >= u.comp_alta ? 3 : d >= u.dens_alta && c >= u.comp_media ? 2 : d >= u.dens_baja ? 1 : 0;
    const b = p.b >= u.biblio_media ? 2 : Math.max(p.b, p.ba) >= u.biblio_baja ? 1 : 0;
    const deArea = [...M.obras_localizadas, ...M.obras_solo_amplias];
    const sumaOb = p.ob.reduce((s, [, n]) => s + n, 0);
    if (p.k !== Math.max(e, b) || p.kb !== (b > e ? 1 : 0)) mal++;
    else if (p.n > p.ej || p.s > p.n || p.b > sumaOb || p.st < Math.max(p.s, p.b) || p.st > p.s + p.b) mal++;
    else if (p.ob.some(([o, n]) => !M.obras_localizadas.includes(o) || n > citadas.get(o))) mal++;
    else if (p.am.some(([o, n]) => !deArea.includes(o) || n > citadas.get(o)) || p.e !== (p.ob.length ? p.ob.length + 1 : p.am.length ? 1 : 0)) mal++;
    else if ((p.c == null) !== (p.n < M.min_colectas)) mal++;
  }
  check(!mal, `R18 nivel, completitud y estudios de cada cuadro coherentes con sus datos${mal ? `; ${mal} no` : ""}`);
  const obrasTodas = new Set(leer("explorador/data/obras.json").obras.map((o) => o.id_obra));
  const rep = [...M.obras_localizadas, ...M.obras_solo_amplias, ...M.obras_sin_sitio];
  check(rep.length === obrasTodas.size && rep.every((o) => obrasTodas.has(o)), `R18 todas las obras (${obrasTodas.size}) están en la capa: ${M.obras_localizadas.length} con lugar, ${M.obras_solo_amplias.length} de área amplia y ${M.obras_sin_sitio.length} sin lugar`);
}

// --- R22: estudios hechos en la zona, medidos con Turf sobre los polígonos originales
{
  const cuencas = JSON.parse(fs.readFileSync(path.join(REPO, "docs", "data", "cuencas_hidrograficas.geojson"), "utf8"));
  const obras = await store.getObras();
  const caroni = cuencas.features[83];
  const piezas = (g) => (g.type === "Polygon" ? [g.coordinates] : g.coordinates).map((c) => turf.polygon(c));
  const parte = (z, zona) => {   // % del área de estudio dentro de la zona
    let d = 0, a = 0;
    for (const p of piezas(z.geometry)) { a += turf.area(p); for (const q of piezas(zona.geometry)) { const x = turf.intersect(p, q); if (x) d += turf.area(x); } }
    return (d / a) * 100;
  };
  const r = await runCase("Cuenca del Caroní", [{ tipo: "cuencas", id: "83" }], {}, { enableRev: true });
  let n = 0;
  for (const w of r.rep.works.filter((x) => x.meta.tiene_poligono && !x.meta.lugares && (x.type === "rega" || x.parcial))) {
    const z = ZONAS.features.find((f) => f.properties.id_obra === w.id);
    if (!/Polygon/.test(z.geometry.type)) continue;
    const pc = parte(z, caroni);
    n++;
    check((w.type === "rega") === (pc >= ana.ESTUDIO_EN_ZONA_PCT), `R22 ${w.id}: ${pc.toFixed(1)} % de su área en el Caroní → ${w.type === "rega" ? "hecho en la zona" : "potencial"}`);
  }
  check(n > 0, `R22 estudios con polígono comprobados: ${n}`);
  check(!r.rep.works.some((w) => w.id === "caura_ven_rodriguez_2008"), "R22 el estudio del Caura, que solo toca el límite del Caroní, no cuenta ni como potencial");
  // Los estudios y lugares que solo rozan el límite (< ESTUDIO_ROCE_PCT % suyo y de la zona) no aportan nada
  const v2 = r.rep.works.find((w) => w.id === "flora_guayana_vol2_1995");
  const soloCaura = [...especiesDeLugar(v2.id, ["rio_caura"])].filter((id) => { const x = RAW[String(id)].reg.find((y) => y[0] === v2.id); return x[2].length === 1; });
  check(soloCaura.length > 0 && soloCaura.every((id) => !v2.ids.includes(id) && !v2.potIds.includes(id)), `R22 las ${soloCaura.length} especies que el vol. 2 solo cita en el río Caura no cuentan en el Caroní`);
  const varz = r.rep.works.find((w) => w.id === "varzeas_bajo_orinoco_diaz_2006");
  check(varz?.vinculo === "parte" && !varz.ids.length && varz.potIds.length > 0, `R22 un estudio que entra en parte (várzeas del bajo Orinoco, 11 %) sigue como potencial (${varz?.potIds.length})`);
  // Una zona pequeña dentro de un estudio mucho mayor no es un roce
  const peq = await ana.analyzeSelection({ items: [box(-64.9, 6.9, -64.6, 7.2)], recorte: {} });
  check(peq.works.find((w) => w.id === "caura_ven_rodriguez_2008")?.potIds.length > 0, "R22 en un recuadro dentro de la cuenca del Caura, su estudio da potenciales");
  const paramo = r.rep.works.find((w) => w.id === "paramos_monocot_briceno_2006");
  check(paramo?.vinculo === "otra" && !paramo.ids.length, `R22 el catálogo de páramos estudia otra región en el Caroní (${paramo?.vinculo}): solo posibles (${paramo?.potIds.length})`);
  const andes = await ana.analyzeSelection({ items: [{ tipo: "anp", id: "62" }], recorte: {} });
  check(andes.works.find((w) => w.id === "paramos_monocot_briceno_2006")?.vinculo === "estado", "R22 en Guaramacal (Trujillo) no es una obra de otra región");
  const bo = await ana.analyzeSelection({ items: [{ tipo: "estado", id: "BO" }], recorte: {} });
  check(bo.works.find((w) => w.id === "caura_ven_rodriguez_2008")?.type === "rega", "R22 en Bolívar entero, el estudio del Caura está en la zona");
  const vinc = new Set(cfg.VINCULOS_OBRA.map(([v]) => v));
  check([r.rep, andes, bo].every((x) => x.works.every((w) => !w.potIds.length || vinc.has(w.vinculo))), "R22 toda obra con potenciales tiene su motivo en config.VINCULOS_OBRA");
}

// --- R27: puntos junto al borde de un estado entero
for (const st of ["SU", "FA"]) {
  const m = await ana.evidenceFromReport(await ana.analyzeSelection({ items: [{ tipo: "estado", id: st }], recorte: {} }));
  const faltan = Object.entries(RAW).flatMap(([id, e]) => ["gg", "gp"].filter((k) => e[k]?.[st] && !m.get(Number(id))?.keys.has(k)).map((k) => `${FLORA.get(Number(id))?.[3]} ${k}`));
  check(!faltan.length, `R27 ${st}: el panel tiene todos los puntos GPS del estado (${faltan.length}${faltan.length ? `, p. ej. ${faltan[0]}` : ""})`);
}

// --- R25: obras de varios estados sin desglose por especie (auditoría 2026-12-29)
{
  const obras = await store.getObras(), ev = await store.getEvidence();
  const reg = (id, o) => (RAW[String(id)]?.reg || []).find((r) => r[0] === o);
  const otra = (id, st) => ["cat", "hg", "hp", "het", "pro", "lrf", "arb"].some((k) => (RAW[String(id)][k] || []).includes(st)) || ["gg", "gp"].some((k) => RAW[String(id)][k]?.[st]);
  const sinDes = [...obras].filter(([o, m]) => {
    const est = new Set(m.estados || []), rs = Object.values(RAW).flatMap((e) => (e.reg || []).filter((r) => r[0] === o && r[1].length));
    return est.size > 1 && rs.length && rs.every((r) => r[1].length === est.size && r[1].every((s) => est.has(s)));
  }).map(([o]) => o);
  check(["avila_meier_2004", "guaramacal_monocot_dorr_2014", "pn_mochima_cumana_2008", "terepaima_lara_diaz_2009"].every((o) => sinDes.includes(o)), `R25 obras de varios estados sin desglose por especie: ${sinDes.length}`);
  check(sinDes.length === [...obras.values()].filter((m) => m.sin_desglose && Object.values(RAW).some((e) => (e.reg || []).some((r) => r[0] === m.id_obra && r[1].length))).length && sinDes.every((o) => obras.get(o).sin_desglose), "R25 obras.json marca las mismas obras con sin_desglose");
  const lugares = (id, o) => (reg(id, o)[2] || []).map((k) => obras.get(o).lugares?.[k]?.estados || []);
  const unArea = (o, st) => { const m = obras.get(o), c = m.tiene_poligono && !m.lugares ? m.estados.filter((s) => !(m.estados_sin_poligono || []).includes(s)) : []; return c.length === 1 && c[0] === st; };
  const vale = (id, o, st) => otra(id, st) || unArea(o, st) || lugares(id, o).some((e) => e.length === 1 && e[0] === st);
  for (const st of [...new Set(sinDes.flatMap((o) => obras.get(o).estados))].sort()) {
    const rep = await ana.analyzeSelection({ items: [{ tipo: "estado", id: st }], recorte: {} });
    const ws = rep.works.filter((w) => sinDes.includes(w.id));
    const mal = ws.flatMap((w) => w.ids.filter((id) => !vale(id, w.id, st)).map((id) => `${w.id} ${FLORA.get(id)?.[3]}`));
    check(!mal.length, `R25 ${st}: ninguna especie registrada solo por una obra sin desglose (${ws.length} obras; ${mal.length}${mal.length ? `, p. ej. ${mal[0]}` : ""})`);
    const mapa = Object.keys(RAW).map(Number).filter((id) => sinDes.some((o) => reg(id, o)?.[1].includes(st) && ana.obraDocumentaEstado(o, obras.get(o), ev, st, id) && !vale(id, o, st)));
    check(!mapa.length, `R25 ${st}: el mapa de riqueza sigue la misma regla (${mapa.length})`);
  }
  // Las especies no se pierden: la zona del propio estudio las sigue dando todas
  const pn = await ana.analyzeSelection({ items: [{ tipo: "estado", id: "LA" }, { tipo: "estado", id: "PO" }], recorte: {} });
  check(pn.works.find((w) => w.id === "terepaima_lara_diaz_2009")?.ids.length === ev.byObra.get("terepaima_lara_diaz_2009").length || pn.works.find((w) => w.id === "terepaima_lara_diaz_2009")?.ids.length === ev.byObra.get("terepaima_lara_diaz_2009").size, "R25 Lara y Portuguesa juntas: cuentan todas las especies de Terepaima");
  // CSV del catálogo: estados_consolidados = presencia de evidencia.json; «Sin desglose» (res) no entra
  const porNombre = (n) => [...FLORA.values()].find((a) => a[3] === n)[0];
  for (const [n, st] of [["Prosthechea tigrina", "DF"]]) check(!ana.estadosConPresencia(porNombre(n), ev, obras).includes(st), `R25 CSV: ${n} no lleva ${st} («Sin desglose»)`);
  const conPro = Object.entries(RAW).filter(([, e]) => ["pro", "het"].some((k) => e[k]?.length));
  check(conPro.every(([id, e]) => { const s = new Set(ana.estadosConPresencia(id, ev, obras)); return ["pro", "het"].every((k) => (e[k] || []).every((x) => s.has(x))); }), `R25 CSV: incluye los estados de protólogos y etiquetas (${conPro.length} especies)`);
}

// --- R26: libro de Excel de una zona (excel_zona.js, xlsx.js): las mismas plantas de la lista, cada una con su
// clase recalculada desde el papel de cada fuente en config.js, y todas las columnas y valores explicados.
// XLSX_SALIDA=<carpeta> guarda los libros para abrirlos con Excel.
{
  const ex = await imp("excel_zona.js"), xl = await imp("xlsx.js");
  const { createRequire } = await import("node:module");
  const JSZip = createRequire(import.meta.url)(path.join(EXP, "vendor", "jszip.min.js"));
  const obras = await store.getObras();
  await store.getRespaldo();
  const nivel = (keys) => { const E = [...keys].map((k) => cfg.EVIDENCE_BY_KEY[k]).filter(Boolean); return E.some((e) => e.presence) ? "Registrada" : E.some((e) => e.inferred) ? "Posible" : E.length && E.every((e) => e.cultivated) ? "Cultivada" : "Dudosa"; };
  const v = (c) => (c && typeof c === "object" ? c.v : c);
  const celdas = (f) => (Array.isArray(f) ? f : f.celdas);
  const casos = [];
  const estado = await evm.resolveArea({ type: "estado", id: "ME" });
  casos.push(["Mérida", "estado", estado]);
  const rep = await ana.analyzeSelection({ items: [{ tipo: "anp", id: "62" }], recorte: {} });
  casos.push(["Parque Nacional Guaramacal", "custom", await ana.evidenceFromReport(rep)]);
  casos.push(["Venezuela", "pais", await evm.resolveArea({ type: "pais", id: "VE" })]);
  for (const [nombre, tipo, m] of casos) {
    const filas = [...m.keys()].map((id) => ({ sp: store.DB.byId.get(id), r: m.get(id) })).filter(({ sp, r }) => sp?.cuenta && r.keys.size).sort((a, b) => a.sp.name.localeCompare(b.sp.name));
    const hojas = ex.hojasZona({ area: { nombre, tipo }, filas, obras, datos: [["Zona", nombre]] });
    const P = hojas[0].filas.map(celdas), cab = P[0].map(v), iC = cab.findIndex((t) => t.startsWith("¿Está en")), iF = cab.indexOf("Número de fuentes");
    const porNombre = new Map(P.slice(1).map((f) => [`${v(f[0])}|${v(f[cab.indexOf("Código POWO")])}`, f]));
    let mal = 0;
    for (const { sp, r } of filas) {
      const f = porNombre.get(`${sp.name}|${sp.powoId || ""}`) || porNombre.get(`${sp.name}|${sp.powoId}`);
      const esp = tipo === "pais" ? (sp.bio === 3 ? "Cultivada" : "Registrada") : nivel(r.keys);
      const azules = f && cab.filter((_, i) => hojas[0].filas[0].celdas[i].estilo.fondo === "#2b5580" && v(f[i]) !== "").length;
      if (!f || v(f[iC]) !== esp || v(f[iF]) !== r.keys.size || azules !== r.keys.size) mal++;
    }
    const n = new Map(); for (const f of P.slice(1)) n.set(v(f[iC]), (n.get(v(f[iC])) || 0) + 1);
    check(P.length - 1 === filas.length && !mal, `R26 Excel de ${nombre}: ${P.length - 1} plantas = lista, cada una con su clase y sus fuentes (${[...n].map(([k, x]) => `${k} ${x}`).join(", ")})`);
    const L = hojas[1].filas.map(celdas), izq = new Set(L.map((f) => v(f?.[0])));
    const usados = new Set([...cab, ...n.keys(), ...P.slice(1).flatMap((f) => ["¿Nativa o introducida?", "Respaldo en Venezuela"].map((c) => v(f[cab.indexOf(c)])))]);
    check(hojas[1].nombre === "Cómo leer" && [...usados].every((t) => izq.has(t)) && L.every((f) => !f?.length || f.length === 1 || v(f[1]) || v(f[0]) === ""), `R26 «Cómo leer» de ${nombre} explica las ${cab.length} columnas y todos los valores`);
    const zip = await xl.comprimirLibro(JSZip, hojas, { titulo: nombre, autor: "x" }, "nodebuffer");
    if (process.env.XLSX_SALIDA) fs.writeFileSync(path.join(process.env.XLSX_SALIDA, `${nombre}.xlsx`), zip);
    check(zip.length > 1000 && zip.length < 12e6, `R26 archivo de ${nombre}: ${(zip.length / 1e6).toFixed(2)} MB`);
  }
}

// --- R21: mapa de calor, recálculo directo en lugares repartidos por la rejilla
{
  const cal = await imp("calor.js"), R = cfg.CALOR.radioKm;
  const pts = GPS, porSp = new Map();
  for (const p of pts) { if (!porSp.has(p[0])) porSp.set(p[0], []); porSp.get(p[0]).push(p); }
  const G = cal.crearRejilla([-73.3657, 0.6493, -59.7958, 12.1951], cfg.CALOR.paso);
  for (const a of cfg.CALOR.accesos) {
    const sel = new Set(store.applyFilters({ ...store.FILTER_DEFAULTS(), bio: a.bio, threat: a.threat }).map((s) => s.id));
    const { valores, especies } = cal.contarEspecies(G, porSp, sel, R);
    let mal = 0, n = 0, suma = 0;
    for (let c = 137; c < valores.length; c += 397) {
      const lon = G.lon(c % G.nx), lat = G.lats[Math.floor(c / G.nx)], S1 = new Set(), S2 = new Set();
      for (const p of pts) {
        if (!sel.has(p[0]) || Math.abs(p[1] - lat) > 0.3 || Math.abs(p[2] - lon) > 0.3) continue;
        const d = turf.distance([lon, lat], [p[2], p[1]]);
        if (d <= R - 0.05) S1.add(p[0]);
        if (d <= R + 0.05) S2.add(p[0]);
      }
      n++; suma += valores[c];
      if (valores[c] < S1.size || valores[c] > S2.size) mal++;   // 50 m de margen: distancia plana frente a esférica
    }
    const conGps = [...sel].filter((id) => porSp.has(id)).length;
    check(!mal && suma > 0 && especies === conGps, `R21 mapa de calor «${a.label}»: ${n - mal} de ${n} lugares coinciden; ${especies} de ${sel.size} especies con coordenadas`);
  }
}

// --- R23: buscador por nombre común
{
  const { search, parecidos, applyFilters, FILTER_DEFAULTS, coincidencia, DB } = store;
  const lista = (q) => applyFilters({ ...FILTER_DEFAULTS(), q }).map((s) => [coincidencia(s, q), s]).sort((a, b) => a[0][0] - b[0][0] || a[0][1] - b[0][1]).map((x) => x[1].name);
  for (const [q, sp] of [["Manaca", "Euterpe oleracea"], ["barehua", "Theobroma grandiflorum"], ["Manacas", "Euterpe oleracea"], ["moriche", "Mauritia flexuosa"], ["merey", "Anacardium occidentale"], ["guasimo", "Guazuma ulmifolia"]]) {
    const s = search(q, 10);
    check(s.slice(0, 2).some((x) => x.sp?.name === sp) && lista(q)[0] === sp, `R23 «${q}» → ${sp}, la primera en las sugerencias y en la lista`);
  }
  // «Manaka» es, tal cual, el nombre yanomami de Socratea exorrhiza (Gertsch et al. 2002); le sigue la manaca, que suena igual
  check(lista("manaka").slice(0, 2).join() === "Socratea exorrhiza,Euterpe oleracea", `R23 «manaka» → Socratea exorrhiza (yanomami) y Euterpe oleracea: ${lista("manaka").slice(0, 3).join(", ")}`);
  // Ninguna planta que cuenta queda fuera al buscar un nombre común suyo
  let mal = 0, n = 0;
  for (let i = 0; i < DB.vernIndex.length; i += 37) {
    const e = DB.vernIndex[i], res = new Set(applyFilters({ ...FILTER_DEFAULTS(), q: e.label }));
    n++; if (e.sps.some(([sp]) => sp.cuenta && !res.has(sp)) || !search(e.label, 10).some((x) => x.t === "vern" && x.k === e.k)) mal++;
  }
  check(!mal, `R23 ${n - mal} de ${n} nombres comunes encuentran todas sus plantas`);
  check(search("Euterpe oleracea", 10)[0]?.sp?.name === "Euterpe oleracea" && search("arecaceae", 10)[0]?.t === "fam", "R23 un nombre científico o una familia siguen saliendo primero");
  // Auditoría E-004 y E-011: plurales en «-es», nombres que solo imprime una obra y erratas de una letra
  for (const [uno, varios] of [["frailejon", "frailejones"], ["araguaney", "araguaneyes"], ["roble", "robles"], ["tigre", "tigres"]]) {
    const a = new Set(lista(uno)), b = lista(varios);
    check(b.length > 0 && b.every((x) => a.has(x)), `R23 «${varios}» encuentra ${b.length} plantas, todas de «${uno}»`);
  }
  for (const [q, sp] of [["Mediocactus megalanthus", "Selenicereus megalanthus"], ["Pyrenoglyphis major", "Bactris major"]]) check(lista(q).join() === sp && search(q, 5)[0]?.sp?.name === sp, `R23 «${q}», nombre impreso en una obra → ${sp}`);
  for (const [q, sp] of [["Cattleya mossie", "Cattleya mossiae"], ["Espeletia shultzii", "Espeletia schultzii"]]) check(!search(q, 5).length && parecidos(q)[0]?.sp?.name === sp, `R23 «${q}» → sugiere ${sp}`);
}

console.log(`\n${fails ? `${fails} comprobación(es) FALLIDA(S)` : "Todas las comprobaciones correctas"}.`);
process.exit(fails ? 1 : 0);
