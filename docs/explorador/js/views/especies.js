// Catálogo de especies con facetas (conteos exactos, excluyendo la propia faceta).
import { DB, applyFilters, facetPools, FILTER_DEFAULTS, getEvidence, getConservacion, getObras, getRespaldo, getInvasoras, nivelesRespaldo, nivelLabel, respSinContar, estatusOpciones, estatusDe, estatusLabel, leerFiltros, matchOne, multi, toggleValue, norm, taxonHref, coincidencia, parecidos, vernCoincide, vernPrincipal } from "../store.js";
import { setQuery } from "../nav.js";
import { evidenceDef } from "../evidence.js";
import { estadosConPresencia } from "../analisis.js";
import { CONS, CONS_ORDER, PAGE_SIZE, BIO_COLORS, STATE_LIST_KEYS, consLabel, csvCons, refName, RESPALDO_NIVELES, INVASORAS } from "../config.js";
import { $, $$, esc, fmt, nEspecies, sciName, sciAuth, consPills, evBadge, pager, downloadCSV, ICONS, debounce, mqCompact, respaldoAyuda, respaldoPill, notaSinContar, estatusAyuda } from "../ui.js";

let st = { f: FILTER_DEFAULTS(), page: 1, sort: "name", famQ: "", res: [], P: null };
let root;
let renderTok = 0;
let respaldoDB = null, invasorasDB = null;

const FACETS = [
  { key: "bio", label: "Estatus biogeográfico", values: estatusOpciones, test: (s, v) => matchOne("bio", v, s), color: (v) => BIO_COLORS[v], help: () => estatusAyuda(estatusOpciones()) },
  { key: "resp", label: "Respaldo de la presencia", values: () => nivelesRespaldo().map(([n]) => [n, nivelLabel(n)]), get: (s) => String(s.resp), help: () => respaldoAyuda(nivelesRespaldo()) },
  { key: "clade", label: "Grupo", values: () => DB.meta.clados.map((l, i) => [String(i), l]), get: (s) => String(s.cladeIdx) },
  { key: "habit", label: "Forma de vida", values: () => DB.meta.habitos.map((l, i) => [String(i), l]), get: (s) => String(s.habitIdx) },
  { key: "threat", label: "Amenaza", values: () => [["lr", `Amenazada · ${refName("libroRojo")}`], ["iu", "Amenazada · UICN"], ["any", "Amenazada · cualquiera"]], test: (s, v) => (v === "lr" ? s.lrThreat : v === "iu" ? s.iuThreat : s.lrThreat || s.iuThreat) },
  { key: "lr", label: `${refName("libroRojo")}`, values: () => CONS_ORDER.map((c) => [c, consLabel(c)]), get: (s) => s.lr, color: (v) => CONS[v]?.color },
  { key: "iu", label: "Lista Roja de la UICN", values: () => CONS_ORDER.map((c) => [c, consLabel(c)]), get: (s) => s.iu, color: (v) => CONS[v]?.color },
  { key: "ubic", label: "Ubicación en Venezuela", values: () => [["si", "Con estado o coordenadas"], ["no", "Sin ubicación precisa (solo registro nacional)"]], test: (s, v) => DB.locatedIds && (v === "si" ? DB.locatedIds.has(s.id) : !DB.locatedIds.has(s.id)) },
  { key: "src", label: "Fuente nacional", values: () => DB.meta.fuentes.map((l, i) => [String(i), l]), test: (s, v) => s.src.includes(Number(v)) },
];

export async function render(r, { query }) {
  root = r;
  root.innerHTML = `<div class="page"><div class="panel-loading"><div class="spinner"></div></div></div>`;
  const tok = ++renderTok;
  [, respaldoDB, invasorasDB] = await Promise.all([getEvidence().catch(() => null), getRespaldo(), getInvasoras()]);
  if (tok !== renderTok) return;   // el lector ya cambió de página
  readQuery(query);
  shell();
  refresh();
}
export function update({ query }) {
  readQuery(query);
  if (!$("#facets", root)) shell();
  refresh();
}
export function destroy() { renderTok++; document.body.classList.remove("filters-open"); }

function readQuery(q) {
  st.f = leerFiltros(q);
  st.page = Math.max(1, Math.trunc(Number(q.p)) || 1);   // nunca una página negativa (auditoría H2)
  st.sort = q.orden || "name";
}

function sync() {
  setQuery({ ...st.f, p: st.page > 1 ? st.page : "", orden: st.sort === "name" ? "" : st.sort });
}

function facetCounts(facet, list) {
  const out = {};
  for (const [v] of facet.values()) out[v] = 0;
  for (const s of list) {
    if (facet.test) { for (const [v] of facet.values()) if (facet.test(s, v)) out[v]++; }
    else { const v = facet.get(s); if (v in out) out[v]++; }
  }
  return out;
}

const CMP = {
  name: (a, b) => a.name.localeCompare(b.name),
  family: (a, b) => a.family.localeCompare(b.family) || a.name.localeCompare(b.name),
  src: (a, b) => b.src.length - a.src.length || a.name.localeCompare(b.name),
};
// Con un texto de búsqueda y sin otro orden elegido, primero lo que mejor coincide: el nombre igual, luego el que
// empieza por él; entre nombres comunes iguales, el que dan más fuentes.
const porCoincidencia = () => st.f.q && st.sort === "name";
function ordena() {
  if (!porCoincidencia()) { st.res.sort(CMP[st.sort] || CMP.name); return; }
  const c = new Map(st.res.map((s) => [s, coincidencia(s, st.f.q)]));
  st.res.sort((a, b) => { const x = c.get(a), y = c.get(b); return x[0] - y[0] || b.cuenta - a.cuenta || x[1] - y[1] || CMP.name(a, b); });
}

// Esqueleto fijo de la vista: se pinta una vez. Los cambios de filtro repintan solo las facetas y
// la lista (el campo de texto conserva el foco); el orden y la página repintan solo la lista.
// En teléfono y tablet (≤ 1024 px, css/explorador.css) las facetas son un cajón deslizable.
function shell() {
  root.innerHTML = `
  <div class="page catalog">
    <div class="facets-backdrop" data-close-filters></div>
    <aside class="facets" id="facets" aria-label="Filtros">
      <div class="drawer-head">
        <h2>${ICONS.filter} Filtrar</h2>
        <button type="button" class="link drawer-clear" id="drawer-clear">Limpiar</button>
        <button type="button" class="icon-btn drawer-close" data-close-filters aria-label="Cerrar los filtros">${ICONS.close}</button>
      </div>
      <div class="facets-body" id="facets-body">
        <label class="facet-search">Texto<input id="fq" type="search" value="${esc(st.f.q)}" placeholder="Nombre, sinónimo o nombre común"/></label>
        <p class="small muted">Para ver las plantas de un estado, un parque o una cuenca, <a href="#/mapa">elígelo en el mapa</a>.</p>
        <div id="facet-groups"></div>
      </div>
      <div class="drawer-foot"><button type="button" class="btn-primary block" id="drawer-go" data-close-filters></button></div>
    </aside>
    <section class="results" id="results"></section>
  </div>`;
  bind();
}

// Recalcula con los filtros actuales y repinta facetas y lista
function refresh() {
  const P = facetPools(st.f, ["family", ...FACETS.map((fc) => fc.key)]);
  st.P = P;
  st.res = P.res;
  ordena();
  const fq = $("#fq", root);
  if (fq && document.activeElement !== fq && fq.value !== st.f.q) fq.value = st.f.q;
  drawFacets();
  drawResults();
}

function drawFacets() {
  const P = st.P;
  const body = $("#facets-body", root), box = $("#facet-groups", root);
  const keep = { body: body.scrollTop, fam: $(".facet-fam .facet-scroll", root)?.scrollTop || 0 };
  const famCounts = new Map();
  for (const s of P.pool("family")) famCounts.set(s.family, (famCounts.get(s.family) || 0) + 1);
  const famSel = multi(st.f.family) || new Set();
  const famList = [...new Set([...famCounts.keys(), ...famSel])].sort((a, b) => (famSel.has(b) - famSel.has(a)) || a.localeCompare(b));
  const famQ = norm(st.famQ || "");
  box.innerHTML = `
      <fieldset class="facet facet-fam"><legend>Familia${famSel.size ? ` · ${fmt(famSel.size)} seleccionada${famSel.size > 1 ? "s" : ""}` : ""}</legend>
        <input type="search" id="ffam-q" class="facet-filter" placeholder="Buscar familia" value="${esc(st.famQ || "")}"/>
        <div class="facet-scroll">${famList.map((f) => `<label class="${famSel.has(f) ? "on" : ""}" data-fam="${esc(norm(f))}"${famQ && !norm(f).includes(famQ) ? " hidden" : ""}><input type="checkbox" data-key="family" value="${esc(f)}" ${famSel.has(f) ? "checked" : ""}/><span class="fl">${esc(f)}</span><b>${fmt(famCounts.get(f) || 0)}</b></label>`).join("")}</div>
        ${famSel.size ? `<button type="button" class="link" data-clear="family">Quitar</button>` : ""}
      </fieldset>
      ${FACETS.map((fc) => {
        const counts = facetCounts(fc, P.pool(fc.key));
        const cur = multi(st.f[fc.key]) || new Set();
        const items = fc.values().filter(([v]) => counts[v] > 0 || cur.has(v));
        if (!items.length) return "";
        return `<fieldset class="facet"><legend>${esc(fc.label)}</legend>${items.map(([v, l, sub]) => `
          <label class="${cur.has(v) ? "on" : ""}${sub ? " sub" : ""}"><input type="checkbox" data-key="${fc.key}" value="${esc(v)}" ${cur.has(v) ? "checked" : ""}/>
          ${fc.color?.(v) ? `<span class="sw" style="background:${fc.color(v)}"></span>` : ""}<span class="fl">${esc(l)}</span><b>${fmt(counts[v])}</b></label>`).join("")}
          ${cur.size ? `<button type="button" class="link" data-clear="${fc.key}">Quitar</button>` : ""}${fc.help ? fc.help() : ""}</fieldset>`;
      }).join("")}
      <p class="small muted">Dentro de un grupo, las opciones marcadas se suman («o»); entre grupos distintos, se combinan («y»).</p>`;
  body.scrollTop = keep.body;
  const fs = $(".facet-fam .facet-scroll", root);
  if (fs) fs.scrollTop = keep.fam;
  const n = activeValues().length;
  $("#drawer-go", root).textContent = `Ver ${nEspecies(st.res.length)}`;
  $("#drawer-clear", root).hidden = !n;
}

// Valores de filtro activos (uno por chip)
function activeValues() {
  return Object.entries(st.f).filter(([, v]) => v !== "").flatMap(([k, v]) => (k === "q" ? [[k, v]] : String(v).split(",").map((one) => [k, one])));
}

function drawResults() {
  const res = st.res;
  const pages = Math.max(1, Math.ceil(res.length / PAGE_SIZE));
  st.page = Math.min(st.page, pages);
  const slice = res.slice((st.page - 1) * PAGE_SIZE, st.page * PAGE_SIZE);
  const active = Object.entries(st.f).filter(([, v]) => v !== "");
  const chips = activeValues();
  $("#results", root).innerHTML = `
      <header class="results-head">
        <div>
          <h1>${nEspecies(res.length)}</h1>
          <p class="muted">${active.length ? chips.map(([k, one]) => `<span class="chip">${chipLabel(k, one)} <button type="button" data-unset="${k}" data-val="${esc(one)}" aria-label="Quitar">×</button></span>`).join(" ") + ' <button type="button" class="link" id="clear-all">Limpiar todo</button>' : "Sin filtros: catálogo completo."}</p>
          ${notaNombreComun(res)}
          ${notaConteo(res)}
        </div>
        <div class="results-tools">
          <button type="button" class="btn-ghost filters-toggle" id="filters-open" aria-controls="facets" aria-expanded="${document.body.classList.contains("filters-open")}">${ICONS.filter} Filtros${chips.length ? ` <b class="n-active">(${fmt(chips.length)} activo${chips.length > 1 ? "s" : ""})</b>` : ""}</button>
          <select id="sort" aria-label="Ordenar">${[["name", porCoincidencia() ? "Coincidencia" : "Nombre"], ["family", "Familia"], ["src", "Nº de fuentes"]].map(([v, l]) => `<option value="${v}" ${st.sort === v ? "selected" : ""}>Ordenar: ${l}</option>`).join("")}</select>
          <a class="btn-ghost" href="#/mapa?${new URLSearchParams(Object.fromEntries(active)).toString()}">Ver en el mapa</a>
          <button type="button" class="btn-ghost" id="csv">${ICONS.download} CSV</button>
        </div>
      </header>
      <ol class="result-list">${slice.map(row).join("")}</ol>
      ${res.length ? pager(st.page, pages) : `<p class="empty">No hay especies con esta combinación de filtros.</p>${sugerencias()}`}`;
}

// Texto sin ningún resultado, ni quitando los demás filtros: nombres parecidos que sí los dan
function sugerencias() {
  if (!st.f.q || applyFilters({ ...FILTER_DEFAULTS(), q: st.f.q }, DB.todas).length) return "";
  const con = (q) => ({ ...st.f, q });
  const L = parecidos(st.f.q).filter((e) => applyFilters(con(e.label)).length);
  const href = (e) => (e.sp && e.t !== "vern" ? taxonHref(e.sp) : `#/especies?${new URLSearchParams(Object.entries(con(e.label)).filter(([, v]) => v !== ""))}`);
  return L.length ? `<p class="dym">¿Quisiste decir ${L.map((e) => `<a href="${href(e)}">${e.sp && e.t !== "vern" ? sciName(e.label) : esc(e.label)}</a>`).join(" o ")}?</p>` : "";
}

// Un nombre común no identifica una planta: se dice cuántas lo llevan
function notaNombreComun(res) {
  if (!st.f.q) return "";
  const iguales = res.map((s) => vernCoincide(s, st.f.q)).filter((v) => v?.n === 0);
  if (!iguales.length) return "";
  return `<p class="small muted nota-conteo">${iguales.length === 1 ? "Una planta se conoce" : `${fmt(iguales.length)} plantas distintas se conocen`} como «${esc(iguales[0].label)}»; van primero${iguales.length > 1 ? ", empezando por las que tienen ese nombre en más fuentes" : ""}.</p>`;
}

// Qué especies quedan fuera del total (o, si el lector marcó su nivel, cuáles de la lista no cuentan)
function notaConteo(res) {
  const dentro = res.filter((s) => !s.cuenta).length;
  const fuera = st.f.resp ? 0 : st.P.pool("resp").filter((s) => !s.cuenta).length;
  const href = `#/especies?${new URLSearchParams(Object.entries({ ...st.f, resp: respSinContar() }).filter(([, v]) => v !== ""))}`;
  const txt = dentro
    ? `${dentro === res.length ? "Estas especies no cuentan" : `${fmt(dentro)} de ellas no cuenta${dentro === 1 ? "" : "n"}`} en el total de ${fmt(DB.species.length)} especies de Venezuela: la bibliografía cuestiona su presencia en el país.`
    : notaSinContar(fuera, href);
  return txt ? `<p class="small muted nota-conteo">${txt}</p>` : "";
}

function openFilters(open) {
  document.body.classList.toggle("filters-open", open);
  $("#filters-open", root)?.setAttribute("aria-expanded", String(open));
  if (open) $(".drawer-close", root)?.focus();
  else if (mqCompact.matches) $("#filters-open", root)?.focus();
}

// Cambio de filtros: URL, recálculo y repintado (la página vuelve a la 1)
function changed() { st.page = 1; sync(); refresh(); }

function chipLabel(k, v) {
  const M = DB.meta;
  const map = {
    q: `«${esc(v)}»`, family: esc(v), genus: `<i>${esc(v)}</i>`, clade: esc(M.clados[v]), habit: esc(M.habitos[v]),
    bio: esc(estatusLabel(v)), lr: `Libro Rojo: ${esc(consLabel(v))}`, iu: `UICN: ${esc(consLabel(v))}`, src: esc(M.fuentes[v]),
    threat: { lr: "Amenazada (Libro Rojo)", iu: "Amenazada (UICN)", any: "Amenazada" }[v],
    ubic: v === "no" ? "Sin ubicación precisa" : "Con ubicación",
    resp: RESPALDO_NIVELES[v] ? esc(RESPALDO_NIVELES[v].label) : esc(v),
  };
  return map[k] || esc(v);
}

function row(s) {
  const bio = estatusDe(s);
  const v = st.f.q ? vernCoincide(s, st.f.q) : null;     // el nombre común que coincide con lo buscado, no otro
  const vern = v ? `<b>${esc(v.label)}</b>` : esc(vernPrincipal(s));
  return `<li class="result">
    <div class="r-name"><a href="${taxonHref(s)}">${sciAuth(s.name, s.author)}</a>${vern ? ` <span class="vern">${vern}</span>` : ""}</div>
    <div class="r-meta"><a href="#/familia/${encodeURIComponent(s.family)}">${esc(s.family)}</a> · ${esc(s.habit)} · <span class="bio ${s.cuenta ? `bio-${s.bio}` : ""}">${esc(bio)}${s.cuenta && INVASORAS[s.inv] ? ` › ${esc(estatusLabel(`${s.bio}.${s.inv}`))}` : ""}</span>${s.synCount ? ` · ${fmt(s.synCount)} sinónimo${s.synCount > 1 ? "s" : ""}` : ""}</div>
    <div class="r-badges">${consPills(s)}${s.src.map((i) => evBadge(evidenceDef(`src${i}`))).join("")}${respaldoPill(s.resp)}</div>
  </li>`;
}

// Eventos por delegación: se enlazan una vez sobre el esqueleto, no en cada repintado
function bind() {
  const el = $(".catalog", root);   // se crea en cada visita: sus eventos no sobreviven a la vista
  const fq = $("#fq", root);
  fq.addEventListener("input", debounce(() => { st.f.q = fq.value.trim(); changed(); }, 200));
  el.addEventListener("input", (e) => {
    if (e.target.id !== "ffam-q") return;
    st.famQ = e.target.value;
    const q = norm(e.target.value);
    $$(".facet-fam label", root).forEach((l) => { l.hidden = q && !l.dataset.fam.includes(q); });
  });
  el.addEventListener("change", (e) => {
    const i = e.target;
    if (i.matches(".facet input[type=checkbox]")) { st.f[i.dataset.key] = toggleValue(st.f[i.dataset.key], i.value); changed(); }
    else if (i.id === "sort") { st.sort = i.value; ordena(); sync(); drawResults(); }
  });
  el.addEventListener("click", (e) => {
    const b = e.target.closest("button, [data-close-filters]");
    if (!b) return;
    if (b.matches("[data-close-filters]")) { openFilters(false); return; }
    if (b.id === "filters-open") { openFilters(true); return; }
    if (b.dataset.unset) {
      const k = b.dataset.unset;
      st.f[k] = k === "q" ? "" : toggleValue(st.f[k], b.dataset.val); changed(); return;
    }
    if (b.dataset.clear) { st.f[b.dataset.clear] = ""; changed(); return; }
    if (b.id === "clear-all" || b.id === "drawer-clear") { st.f = FILTER_DEFAULTS(); fq.value = ""; changed(); return; }
    if (b.closest(".pager") && b.dataset.page) {
      st.page = Number(b.dataset.page); sync(); drawResults();
      $("#results", root).scrollIntoView({ block: "start" });
      return;
    }
    if (b.id === "csv") exportCSV();
  });
  el.addEventListener("keydown", (e) => { if (e.key === "Escape" && document.body.classList.contains("filters-open")) openFilters(false); });
}

async function exportCSV() {
  const res = st.res;
  // CSV para análisis cruzados: una fila por especie; estados y categorías de cada
  // fuente en columnas separadas (nunca fusionadas). Las columnas de estados salen
  // de las evidencias de lista estatal declaradas en config.js.
  {
    const M = DB.meta;
    const [ev, cons, obras] = await Promise.all([getEvidence(), getConservacion(), getObras()]);
    const E = (s) => ev.raw.species[String(s.id)] || {};
    const C = (s) => cons?.species[String(s.id)] || {};
    const gpsSt = (o) => Object.keys(o || {}).sort().join(" ");
    downloadCSV("flora_venezuela_especies.csv",
      ["id", "nombre_aceptado", "autor_wcvp", "familia", "genero", "grupo", "forma_de_vida", "estatus_biogeografico", "libro_rojo_2020", "uicn", "alt_min_m", "alt_max_m", "estados_consolidados", "fuentes", "powo_id", "n_sinonimos", "respaldo_presencia", "griis_venezuela", "invasora", "invasora_grado", "invasora_obras",
        ...STATE_LIST_KEYS.map((k) => `estados_${k}`), "estados_gps_gbif", "estados_gps_pterido",
        "lr2020_ficha_categoria", "lr2020_ficha_criterios", "lr2020_ficha_pagina",
        "lr2003_situacion", "lr2003_categoria", "lr2020_categoria_tabla_cambios", "lr2003_nombre", "lr_cambio_motivo", "lr_cambio_pagina",
        "arboles_endemicos_2022_categoria", "arboles_endemicos_2022_gbif_key"],
      res.map((s) => {
        const e = E(s), c = C(s), f = c.lrf || {}, h = c.lr03 || {}, a = c.arb || {};
        return [s.id, s.name, s.author, s.family, s.genus, s.clade, s.habit, estatusDe(s), csvCons(s.lr), csvCons(s.iu), s.altMin ?? "", s.altMax ?? "", estadosConPresencia(s.id, ev, obras).join(" "), s.src.map((i) => M.fuentes[i]).join(" | "), s.powoId, s.synCount, RESPALDO_NIVELES[s.resp]?.label || "", griisCsv(M, s), ...invasoraCsv(s),
          ...STATE_LIST_KEYS.map((k) => (e[k] || []).join(" ")), gpsSt(e.gg), gpsSt(e.gp),
          f.c || "", f.cr || "", f.p || "",
          h.t || "", h.c03 || "", h.c20 || "", h.n03 || "", h.arg || "", h.p || "",
          a.c || "", a.k || ""];
      }));
  }
}

// Citada como invasora (invasoras.json): clase, grado y obras con su página
function invasoraCsv(s) {
  const e = invasorasDB?.species[String(s.id)];
  if (!e) return ["", "", ""];
  return [INVASORAS[e.c]?.label || "", e.g ?? "", (e.o || []).map(([id, p]) => `${invasorasDB.meta.obras[id]?.cita || id} (p. ${p})`).join(" | ")];
}

// GRIIS Venezuela (flora.json → meta.griis.especies[powoId] = [binomio en GRIIS, 1 si invasora]): fuente aparte
function griisCsv(M, s) {
  const g = M.griis?.especies?.[s.powoId];
  return g ? (g[1] ? "exótica invasora" : "exótica") : "";
}
