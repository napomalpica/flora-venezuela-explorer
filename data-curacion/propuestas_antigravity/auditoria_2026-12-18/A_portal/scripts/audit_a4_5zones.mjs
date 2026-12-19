import fs from "fs";
import path from "path";

const ROOT = "C:\\proyectos\\portal_web_flora_venezuela";
const OUT = path.join(ROOT, "data-curacion", "propuestas_antigravity", "auditoria_2026-12-18", "A_portal");

const flora = JSON.parse(fs.readFileSync(path.join(ROOT, "docs", "data", "flora.json"), "utf8"));
const ev = JSON.parse(fs.readFileSync(path.join(ROOT, "docs", "explorador", "data", "evidencia.json"), "utf8"));
const muni = JSON.parse(fs.readFileSync(path.join(ROOT, "docs", "explorador", "data", "municipios_especies.json"), "utf8"));
const areas = JSON.parse(fs.readFileSync(path.join(ROOT, "docs", "explorador", "data", "areas_protegidas.json"), "utf8"));
const cuencas = JSON.parse(fs.readFileSync(path.join(ROOT, "docs", "explorador", "data", "cuencas_especies.json"), "utf8"));

console.log("Loaded data:");
console.log("  flora species:", flora.species.length);
console.log("  areas_protegidas keys:", Object.keys(areas));
console.log("  cuencas_especies keys:", Object.keys(cuencas));

// Check structure of areas_protegidas.json & cuencas_especies.json
for (const [label, obj] of [["areas", areas], ["cuencas", cuencas]]) {
  const k = Object.keys(obj).find(x => x !== "meta");
  const sampleK = Array.isArray(obj[k]) ? 0 : Object.keys(obj[k])[0];
  console.log(`  ${label}[${k}] sample:`, sampleK, JSON.stringify(obj[k][sampleK]).slice(0, 220));
}

// Check 5 distinct zones programmatically (matching analisis_areas.js logic):
// 1. State: Nueva Esparta (NE)
// 2. Protected area: PN Canaima (or first large PN)
// 3. Cuenca: Río Caura (or first major cuenca)
// 4. Altitude band: 2000-3000 m
// 5. Municipality: 0705 (Gran Sabana, BO) or 1903 (Arismendi, SU)
const spById = new Map(flora.species.map(s => [String(s[0]), s]));

// Zone 1: State NE
let neConfirmed = 0, neCult = 0, neDoubt = 0;
for (const s of flora.species) {
  const id = String(s[0]);
  const e = ev.species[id] || {};
  const bio = s[23]; // 0=end, 1=nat, 2=int, 3=cult, 4=por confirmar
  const hasNE = (e.cat || []).includes("NE") || (e.hg || []).includes("NE") ||
    (e.reg || []).some(r => (r[1] || []).includes("NE")) ||
    (e.pro || []).some(r => (r[1] || []).includes("NE"));
  const hasNEc = (e.regc || []).some(r => (r[1] || []).includes("NE")) || (e.c || []).includes("NE");
  const hasNEd = (e.cat || []).includes("NE?") || (e.pro || []).some(r => (r[1] || []).includes("NE?"));
  if (hasNE) {
    if (bio === 3) neCult++;
    else neConfirmed++;
  } else if (hasNEc) neCult++;
  if (hasNEd) neDoubt++;
}
console.log(`\nZone 1 (State NE): confirmed_non_cult=${neConfirmed}, cult=${neCult}, doubt=${neDoubt}`);

// Zone 4: Altitude band 2000-3000 m (species whose altMin..altMax overlaps [2000, 3000])
let altOverlap = 0, altNoData = 0, altCult = 0;
for (const s of flora.species) {
  const amin = s[13], amax = s[14];
  if (amin == null && amax == null) { altNoData++; continue; }
  const lo = amin ?? amax, hi = amax ?? amin;
  if (lo <= 3000 && hi >= 2000) {
    if (s[23] === 3) altCult++;
    else altOverlap++;
  }
}
console.log(`Zone 4 (Altitude 2000-3000 m): overlap_non_cult=${altOverlap}, overlap_cult=${altCult}, sin_dato_altitud=${altNoData}`);

// Zone 5: Municipality 1903 (Arismendi, SU) - check Egletes florida (2398) specifically!
let m1903Total = 0, m1903WithoutState = 0;
for (const [spId, mdict] of Object.entries(muni.species)) {
  if (mdict["1903"]) {
    m1903Total++;
    const e = ev.species[spId] || {};
    const txt = JSON.stringify(e);
    if (!txt.includes('"SU"')) m1903WithoutState++;
  }
}
console.log(`Zone 5 (Municipality 1903 Arismendi, SU): total=${m1903Total}, sin_SU_en_evidencia=${m1903WithoutState}`);

// Check potential vs presence separation in analisis_areas.js / areas_protegidas.json
const aList = areas.areas || areas.zonas || areas.features || [];
console.log("\nAreas sample names:", Object.entries(areas.areas || {}).slice(0, 8).map(([k, v]) => [k, v.n || v.nombre || v[0]]));
console.log("Cuencas sample names:", Object.entries(cuencas.cuencas || {}).slice(0, 8).map(([k, v]) => [k, v.n || v.nombre || v[0]]));
