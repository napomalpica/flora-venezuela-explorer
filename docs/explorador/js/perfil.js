// =============================================================================
// perfil.js · Descripción breve del paisaje, la vegetación y la flora de un área
// -----------------------------------------------------------------------------
// Todo sale de los datos, sin texto escrito a mano por área:
//   · regiones y unidades de paisaje, formaciones vegetales y franjas de altitud: perfil
//     calculado sobre las celdas (analisis.js → perfilTerritorio / rep.perfil);
//   · riesgo de cada formación: Libro Rojo de los Ecosistemas (ecosistemas_flora.json);
// Las frases son fijas; solo cambian los números y los nombres, siempre con su fuente.
// =============================================================================
import { CONS, CITAS, GRUPOS_FORMACION, refIn } from "./config.js";
import { esc, fmt, articuloPlural } from "./ui.js";

const limpio = (s) => String(s || "").replace(/­/g, "").replace(" e Islas", " e islas");   // guiones blandos de la capa original
const pc = (p) => (p >= 0.5 ? `${fmt(Math.round(p))} %` : "menos del 1 %");
const lista = (arr, conj = "y") => (arr.length < 2 ? arr.join("") : `${arr.slice(0, -1).join(", ")} ${conj} ${arr[arr.length - 1]}`);
const minus = (s) => s.charAt(0).toLowerCase() + s.slice(1);

/** Extremos de la altitud de un área, en metros (analisis.js → altitudReal). Una cumbre medida se da con su
 *  cifra exacta; la cota del radar, redondeada a la decena. */
export function altitudExtremos(a) {
  const dec = (v) => Math.round(v / 10) * 10;
  return { lo: fmt(a.exacta ? dec(a.lo) : a.lo), hi: fmt(a.exacta && !a.cumbre ? dec(a.hi) : a.hi) };
}

/** Altitud por debajo de la cual queda la mitad de la superficie (límite superior de la franja). */
function mediana(bandas) {
  let acc = 0;
  for (const b of bandas) { acc += b.pct; if (acc >= 50) return b.a1; }
  return null;
}

/** Resumen en pocas frases: superficie, altitud y vegetación. El texto completo, con sus páginas, es perfilHTML. */
export function perfilBreve(perfil, { nombre, ecoInfo, formacion = false }) {
  if (!perfil || !perfil.areaM2) return "";
  const km2 = perfil.areaM2 / 1e6;
  const regs = perfil.regiones.filter((r) => r.pct >= 1).map((r) => ({ n: minus(limpio(r.name)), pct: r.pct }));
  let t = `<strong>${esc(nombre)}</strong> ocupa ${fmt(km2 >= 10 ? Math.round(km2) : Math.round(km2 * 10) / 10)} km²`;
  if (regs.length) t += regs[0].pct >= 90 ? `, casi todo ${esc(regs[0].n)}` : `: ${lista(regs.slice(0, 3).map((r) => `${esc(r.n)} (${pc(r.pct)})`))}`;
  t += ".";
  if (perfil.altitud) {
    const a = perfil.altitud, { lo, hi } = altitudExtremos(a);
    t += a.cumbre ? ` Va de los ${lo} m de altitud a los ${hi} m del ${esc(a.cumbre.nombre)}.` : ` Su altitud va de ${lo} a ${hi} m.`;
  }
  let html = `<p class="sentence">${t}</p>`;
  if (!formacion) {
    const gs = GRUPOS_FORMACION.map((g) => ({ g, pct: perfil.formaciones.filter((f) => g.test.test(f.name)).reduce((x, f) => x + f.pct, 0) })).filter((x) => x.pct >= 0.5).sort((a, b) => b.pct - a.pct);
    if (gs.length) {
      html += `<div class="stack">${gs.map((x) => `<span style="width:${x.pct}%;background:${x.g.color}" title="${esc(x.g.label)}: ${pc(x.pct)}"></span>`).join("")}</div>
        <ul class="stack-legend">${gs.map((x) => `<li><span class="sw" style="background:${x.g.color}"></span>${esc(x.g.label.charAt(0).toUpperCase() + x.g.label.slice(1))} <b>${pc(x.pct)}</b></li>`).join("")}</ul>`;
    }
    const am = perfil.formaciones.filter((f) => f.pct >= 1 && ["CR", "EN", "VU"].includes(ecoInfo(f.name)?.cat));
    if (am.length) html += `<p class="small">${am.length === 1 ? `Una de sus formaciones vegetales está amenazada en el país: ${esc(minus(am[0].name))}.` : `${fmt(am.length)} de sus formaciones vegetales están amenazadas en el país.`}</p>`;
  }
  return html;
}

/**
 * @param perfil   {areaM2, alt (franjas), altitud (real), regiones, ups, formaciones, bandas, outsideM2}
 * @param nombre   nombre del área
 * @param ecoInfo  (nombre de formación) → entrada de ecosistemas_flora.json o null
 * @param formacion el área es una formación vegetal: sin los párrafos de vegetación y riesgo,
 *                  que ya da su ficha en la cabecera
 */
export function perfilHTML(perfil, { nombre, ecoInfo, formacion = false }) {
  if (!perfil || !perfil.areaM2) return "";
  const P = [];
  const paisaje = `(${refIn("ecosistemas")}, pp. 54–85)`;

  // 1. Paisaje: regiones (llanuras bajas, colinas, montañas, costas e islas) y unidades de paisaje
  const regs = perfil.regiones.filter((r) => r.pct >= 1);
  const ups = perfil.ups.filter((u) => u.pct >= 1).slice(0, 4);
  let p1 = formacion
    ? `${articuloPlural(nombre) === "las" ? "Las" : "Los"} ${esc(minus(nombre))} ocupan <strong>${fmt(Math.round(perfil.areaM2 / 1e6))} km²</strong>`
    : `<strong>${esc(nombre)}</strong> ocupa ${fmt(Math.round(perfil.areaM2 / 1e6))} km²`;
  // Regiones del mapa de paisajes: «casi todo» solo si una pasa del 95 %
  if (regs.length) {
    p1 += regs[0].pct >= 95
      ? `, casi todo en ${esc(minus(limpio(regs[0].name)))}`
      : `: ${lista(regs.map((r) => `${esc(minus(limpio(r.name)))} (${pc(r.pct)})`))}`;
  }
  p1 += ".";
  if (ups.length) p1 += ` ${ups.length === 1 ? "Unidad de paisaje" : "Unidades de paisaje"}: ${lista(ups.map((u) => `${esc(limpio(u.name))} (${pc(u.pct)})`))} <span class="muted">${esc(paisaje)}</span>.`;
  if (perfil.altitud) {
    const a = perfil.altitud, { lo, hi } = altitudExtremos(a);
    const med = a.med != null ? Math.round(a.med / 10) * 10 : mediana(perfil.bandas);
    const cumbre = a.cumbre ? ` (${esc(a.cumbre.nombre)}; <span title="${esc(a.cumbre.referencia)}">${esc(a.cumbre.cita)}</span>)` : "";
    p1 += ` La altitud va de ${lo} a ${a.exacta && !a.cumbre ? "unos " : ""}${hi} m${cumbre}${med != null && med > a.lo && med < a.hi ? `; la mitad del territorio está por debajo de ${fmt(med)} m` : ""} <span class="muted">(${esc(CITAS.dem)})</span>.`;
  }
  P.push(p1);

  // 2. Vegetación: grandes tipos (config.js → GRUPOS_FORMACION) y su formación principal
  const grupos = GRUPOS_FORMACION.map((g) => {
    const fs = perfil.formaciones.filter((f) => g.test.test(f.name));
    return { g, fs, pct: fs.reduce((x, f) => x + f.pct, 0) };
  }).filter((x) => x.pct >= 0.5).sort((a, b) => b.pct - a.pct);
  if (grupos.length && !formacion) {
    // «el 48 % son áreas intervenidas; las sabanas y otros herbazales cubren el 33 % (sobre todo…)»
    const frases = grupos.map(({ g, fs, pct }, i) => {
      // Grupo con una sola formación: se nombra la formación («bosques siempreverdes per se»)
      if (fs.length === 1 && !g.nota) return i === 0 ? `el ${pc(pct)} son ${esc(minus(fs[0].name))}` : `${esc(minus(fs[0].name))}, el ${pc(pct)}`;
      const top = fs.filter((f) => f.pct >= 1);
      const det = fs.length > 1 && top.length ? `, sobre todo ${lista(top.slice(0, 2).map((f) => `${esc(minus(f.name))} (${pc(f.pct)})`))}` : "";
      const verbo = g.nota ? "son" : "cubren";
      return i === 0 ? `el ${pc(pct)} ${g.nota ? `son ${esc(g.label)}` : `está cubierto por ${esc(g.art)} ${esc(g.label)}`}${det}` : `${esc(g.art)} ${esc(g.label)} ${verbo} el ${pc(pct)}${det}`;
    });
    let p2 = `<strong>Vegetación.</strong> Según el mapa de formaciones vegetales de 2010, ${frases.join("; ")} <span class="muted">(${esc(refIn("ecosistemas"))}, pp. 44–53)</span>.`;
    const interv = grupos.find((x) => x.g.nota);
    if (interv && interv.pct >= 5) p2 += ` Las ${esc(interv.g.label)} son ${esc(interv.g.nota)} <span class="muted">(${esc(refIn("ecosistemas"))}, p. ${esc(interv.g.pagina)})</span>.`;
    P.push(p2);
  }

  // 3. Formaciones amenazadas presentes (Libro Rojo de los Ecosistemas)
  const amen = [];
  for (const f of perfil.formaciones) {
    if (f.pct < 1) continue;
    const e = ecoInfo(f.name);
    if (e && ["CR", "EN", "VU"].includes(e.cat)) amen.push({ f, e });
  }
  if (amen.length && !formacion) {
    const orden = { CR: 0, EN: 1, VU: 2 };
    amen.sort((a, b) => orden[a.e.cat] - orden[b.e.cat] || b.f.pct - a.f.pct);
    P.push(`<strong>Ecosistemas amenazados.</strong> Según el Libro Rojo de los Ecosistemas, aquí están ${lista(amen.slice(0, 5).map(({ f, e }) => `${esc(minus(f.name))} (${esc(CONS[e.cat].label.toLowerCase())}; ${pc(f.pct)} del área)`))}${amen.length > 5 ? ` y ${amen.length - 5} más` : ""} <span class="muted">(${esc(refIn("ecoFichas"))})</span>.`);
  }

  const fuera = perfil.outsideM2 > 1e6 ? `<p class="small muted">Los porcentajes se refieren a los ${fmt(Math.round(perfil.areaM2 / 1e6))} km² cubiertos por la capa de estados (sin mar ni territorio fuera de ella).</p>` : "";
  return P.map((t) => `<p>${t}</p>`).join("") + fuera;
}
