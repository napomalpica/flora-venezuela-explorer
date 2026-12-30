// =============================================================================
// Ficha de un estudio publicado (capa «Áreas de estudio de obras regionales»).
//
// Habla solo de la obra elegida (decisión del autor, 2026-12-20): qué plantas cita, en qué lugares, qué aporta
// y los datos de la publicación. Ni GBIF, ni el Catálogo, ni otras obras entran en sus cifras ni en su lista;
// para eso está «Ver todas las plantas de esta área» (el informe de cualquier zona).
//
// El área es un polígono de zonas_regionales.geojson (id_obra y, si la obra nombra varios, lugar).
// area.sinArea: estudio sin sitio en el mapa («zonas:<id_obra>»); son los estados que abarca, que se marcan.
// area.toda = true: la obra entera, no solo el lugar pulsado («zonas:N:obra» en la dirección).
// =============================================================================
import { STATES, cuentaComoPresencia, precisionArea, citaEnTexto, csvCons } from "../config.js";
import { DB, estatusDe, getFichas } from "../store.js";
import { obraDocumentaEstado } from "../analisis.js";
import { esc, fmt, safeUrl, widget, downloadCSV, slug, toast, ICONS } from "../ui.js";

const plural = (n, uno, varios) => (n === 1 ? uno : varios);
const nombres = (sts) => sts.map((s) => STATES[s] || s).join(", ");
const MAX_ESTADOS_INFORME = 5;   // un estudio de medio país no ofrece el informe de todos sus estados juntos
const MAX_LUGARES = 8;   // los demás lugares, plegados

/** Especies que cita cada lugar de la obra y las que cita en total (evidencia.json → reg). */
function conteoLugares(oid, ev, cuenta) {
  const n = new Map();
  let total = 0;
  for (const sp of ev.byObra.get(oid) || []) {
    if (!cuenta(sp)) continue;
    total++;
    for (const l of ev.raw.species[String(sp)].reg.find((r) => r[0] === oid)?.[2] || []) n.set(l, (n.get(l) || 0) + 1);
  }
  return { n, total };
}

/** Especies para las que esta obra es la única fuente del explorador que las sitúa en alguno de sus estados. */
function soloEstaObra(oid, ids, ev, obras) {
  const documenta = (o, st, sp) => obraDocumentaEstado(o, obras.get(o), ev, st, sp);
  return ids.filter((sp) => (ev.raw.species[String(sp)].reg?.find((r) => r[0] === oid)?.[1] || []).some((st) => {
    if (!documenta(oid, st, sp)) return false;
    const r = ev.byState.get(st).get(sp);
    return ![...r.keys].some((k) => (k === "reg" ? r.obrasBy.reg.some((o) => o !== oid && documenta(o, st, sp)) : cuentaComoPresencia(k)));
  }));
}

export function obraHeader(area, o) {
  const lugar = area.props.lugar && !area.toda ? area.name : "";
  const url = safeUrl(o.url);
  return `<div class="panel-head">
    <button type="button" class="back-link" id="area-reset">‹ Venezuela</button>
    <span class="kicker">Estudio publicado</span>
    <h2 class="obra-tit">${esc(o.titulo)}</h2>
    <div class="sub">${esc(citaEnTexto(o.cita_corta))}${lugar ? ` · Lugar elegido: <b>${esc(lugar)}</b>` : ""}</div>
    ${area.sinArea ? `<div class="sub">Este estudio no tiene un sitio concreto en el mapa${area.sinArea.length ? `: se ${area.sinArea.length === 1 ? "marca el estado que abarca" : "marcan los estados que abarca"}` : ""}.</div>` : ""}
    <div class="head-actions">
      ${url ? `<a class="btn-ghost" href="${esc(url)}" target="_blank" rel="noopener">Abrir la publicación ↗</a>` : ""}
      ${area.sinArea && area.sinArea.length > MAX_ESTADOS_INFORME ? "" : `<button type="button" class="btn-ghost" id="ana-detail" title="Informe del área con todas las fuentes: herbarios, Hokche et al. (2008) y los demás estudios">${ICONS.polygon} Ver todas las plantas de ${area.sinArea ? (area.sinArea.length === 1 ? "ese estado" : "esos estados") : "esta área"}</button>`}
    </div>
  </div>`;
}

/** Cifras, lugares y datos de la publicación. «ids»: especies de la obra (o del lugar) tras los filtros. */
export function obraResumen({ area, o, ids, evMap, ev, obras, filteredIds, filtro, zonas }) {
  const oid = o.id_obra, lugar = area.toda ? "" : area.props.lugar || "";
  const silv = ids.filter((id) => evMap.get(id).keys.has("reg"));
  const cult = ids.length - silv.length;
  const sps = silv.map((id) => DB.byId.get(id));
  const end = sps.filter((s) => s.bio === 0).length, ame = sps.filter((s) => s.lrThreat || s.iuThreat).length;
  const solo = soloEstaObra(oid, silv, ev, obras).length;
  const fuera = [...evMap.keys()].filter((id) => !DB.byId.get(id).cuenta && !filteredIds.has(id)).length;
  const cifras = widget(lugar ? "Las plantas que cita en este lugar" : "Las plantas que cita este estudio", `
    <p class="cifra"><b>${fmt(silv.length)}</b> ${plural(silv.length, "planta citada", "plantas citadas")}${filtro}</p>
    <div class="cifra-dos"><div><b>${fmt(end)}</b><span>${plural(end, "endémica: solo vive en Venezuela", "endémicas: solo viven en Venezuela")}</span></div><div><b>${fmt(ame)}</b><span>${plural(ame, "amenazada", "amenazadas")}, según el Libro Rojo o la UICN</span></div></div>
    ${solo ? `<p class="sentence"><b>${fmt(solo)}</b> ${plural(solo, "planta está citada", "plantas están citadas")} en algún estado donde ninguna otra fuente del explorador ${plural(solo, "la", "las")} registra: es lo que aporta este estudio.</p>` : ""}
    ${cult ? `<p class="small muted">Cita además ${fmt(cult)} solo como ${plural(cult, "planta cultivada", "plantas cultivadas")}. ${plural(cult, "No entra en esta cifra, pero sí", "No entran en esta cifra, pero sí")} en la lista, con su etiqueta.</p>` : ""}
    ${fuera ? `<p class="small muted">No se ${plural(fuera, "cuenta una especie", `cuentan ${fmt(fuera)} especies`)} que otras obras ponen en duda para Venezuela.</p>` : ""}
    <p class="filter-actions"><button type="button" class="btn-primary" data-tab-go="especies">Ver la lista de plantas (${fmt(ids.length)})</button></p>`,
    { info: "Solo cuenta las plantas que nombra este estudio, unidas a su nombre aceptado en POWO. Los registros de herbario y los demás estudios de la zona no entran aquí." });
  return cifras + lugaresWidget(area, o, ev, filteredIds, zonas) + datosWidget(area, o);
}

function lugaresWidget(area, o, ev, filteredIds, zonas) {
  if (!o.lugares) return "";
  const { n, total } = conteoLugares(o.id_obra, ev, (sp) => filteredIds.has(sp));
  const pos = new Map(zonas.features.filter((f) => f.properties.id_obra === o.id_obra).map((f) => [f.properties.lugar, f.properties._i]));
  const rows = Object.entries(o.lugares).map(([id, l]) => ({ id, nombre: l.nombre, n: n.get(id) || 0, i: pos.get(id) })).filter((r) => r.n || r.i != null)
    .sort((a, b) => b.n - a.n || a.nombre.localeCompare(b.nombre, "es"));
  const li = (r) => {
    const on = r.toda ? area.toda : !area.toda && r.id === area.props.lugar;
    const txt = `<span>${esc(r.nombre)}${r.i == null ? ` <small class="muted">(sin situar en el mapa)</small>` : ""}</span><b>${fmt(r.n)}</b>`;
    return `<li>${r.i == null ? `<span class="lugar">${txt}</span>` : `<button type="button" class="lugar${on ? " on" : ""}" aria-pressed="${on}" data-zona="${r.i}${r.toda ? ":obra" : ""}">${txt}</button>`}</li>`;
  };
  const resto = rows.slice(MAX_LUGARES);
  return widget("Los lugares del estudio", `
    <p class="small">Pulsa un lugar para ver las plantas que el estudio cita en él. Una planta puede estar en varios.</p>
    <ul class="lugares">${li({ toda: true, nombre: "Todo el estudio", n: total, i: area.id })}${rows.slice(0, MAX_LUGARES).map(li).join("")}</ul>
    ${resto.length ? `<details class="mas" data-fold="lugares"><summary>${resto.length === 1 ? "Ver otro lugar" : `Ver los otros ${fmt(resto.length)} lugares`}</summary><ul class="lugares">${resto.map(li).join("")}</ul></details>` : ""}`);
}

function altitudArea(o) {
  if (o.alt_min == null && o.alt_max == null) return "";
  const rango = o.alt_max == null ? `desde ${fmt(o.alt_min)} m` : o.alt_min == null ? `hasta ${fmt(o.alt_max)} m` : o.alt_min === o.alt_max ? `${fmt(o.alt_min)} m` : `de ${fmt(o.alt_min)} a ${fmt(o.alt_max)} m`;
  if (o.alt_fuente === "dem_poligono") return `${rango} <span class="muted">(el estudio no la da: es la del modelo de elevación en su área)</span>`;
  // Sin cita no se muestra: no consta de qué página sale
  if (!o.alt_cita) return "";
  // «Aymard (2017); límite inferior de …»: la página es de la primera obra
  const [obra, ...resto] = o.alt_cita.replace(/\s*\((\d{4}[a-z]?)\)/g, " $1").split(";");
  return `${rango} <span class="muted">(${esc([`${obra}, p. ${o.alt_pagina}`, ...resto].join(";"))})</span>`;
}

function datosWidget(area, o) {
  const filas = [
    ["Cita", `${esc(o.cita_completa)}${/Cita incompleta/.test(o.cita_verificacion || "") ? ` <span class="note-inline">Cita incompleta: falta un dato que no se ha podido comprobar.</span>` : ""}`],
    ["Tipo", esc(o.categoria)],
    ["Área", esc(o.area_geografica)],
    ["Estados", esc(nombres(o.estados || []))],
    ["Altitud del área", altitudArea(o)],
    ["Especies según el estudio", o.especies_reportadas ? fmt(o.especies_reportadas) : ""],
    ["Nombres sin unir", o.n_sin_match ? `${fmt(o.n_sin_match)} <span class="muted">(no corresponden con seguridad a ninguna especie de POWO y no se cuentan)</span>` : ""],
    ["Dibujo en el mapa", area.toda ? "" : esc(precisionArea(area.props))],
  ];
  return widget("La publicación", `<dl class="desc-dl obra-dl">${filas.filter(([, v]) => v).map(([t, v]) => `<dt>${t}</dt><dd>${v}</dd>`).join("")}</dl>`);
}

// Lo que dice la obra de cada especie (fichas_detalle.json → regionales): se carga al abrir la lista o el CSV
let fichas = null;
export const fichasListas = () => fichas !== null;
export async function cargarFichas() { if (!fichas) fichas = (await getFichas().catch(() => null)) || { species: {} }; }
const filaDe = (oid, id) => fichas?.species[String(id)]?.regionales?.find((r) => r.id === oid) || null;
const altTxt = (r) => (r.alt_min == null && r.alt_max == null ? "" : r.alt_min === r.alt_max ? `${fmt(r.alt_min)} m` : `${fmt(r.alt_min ?? r.alt_max)}–${fmt(r.alt_max ?? r.alt_min)} m`);

/** Línea de la lista: estados, lugares, altitud, nombre impreso y página, tal como los da la obra. */
export function lineaObra(o, sp, rec) {
  const r = filaDe(o.id_obra, sp.id);
  if (!r) return "";
  const sts = [...new Set([...(r.states || []), ...(r.states_cult || [])])];
  const lugares = (r.lugares || []).map((l) => o.lugares?.[l]?.nombre || l);
  const otro = r.nombre_obra && !r.nombre_obra.startsWith(sp.name) ? `Como «<i>${esc(r.nombre_obra)}</i>»` : "";
  const partes = [rec.keys.has("reg") ? "" : "<b>Cultivada</b>", otro, esc(nombres(sts)), altTxt(r), lugares.length ? esc(lugares.join(", ")) : ""].filter(Boolean);
  return `<div class="sp-extra">${partes.join(" · ")}</div>${r.notas ? `<details class="mas sp-nota"><summary>Página y notas</summary><p>${esc(r.notas)}</p></details>` : ""}`;
}

export async function csvObra(area, o, rows) {
  await cargarFichas();
  const header = ["id", "nombre_aceptado", "autor_wcvp", "familia", "estatus_biogeografico", "libro_rojo_2020", "uicn", "powo_id", "nombre_en_la_obra", "cultivada_segun_la_obra", "estados_segun_la_obra", "lugares_segun_la_obra", "alt_min_m_en_la_obra", "alt_max_m_en_la_obra", "pagina_y_notas", "obra"];
  const out = rows.map(({ sp, r: rec }) => {
    const r = filaDe(o.id_obra, sp.id) || {};
    return [sp.id, sp.name, sp.author, sp.family, estatusDe(sp), csvCons(sp.lr), csvCons(sp.iu), sp.powoId, r.nombre_obra || "", rec.keys.has("reg") ? "no" : "si",
      [...new Set([...(r.states || []), ...(r.states_cult || [])])].join(" "), (r.lugares || []).map((l) => o.lugares?.[l]?.nombre || l).join(" | "), r.alt_min ?? "", r.alt_max ?? "", r.notas || "", o.cita_completa];
  });
  downloadCSV(`flora_${slug(o.id_obra)}${area.toda || !area.props.lugar ? "" : `_${slug(area.name)}`}.csv`, header, out);
  toast(`CSV exportado: ${fmt(out.length)} especies.`);
}
