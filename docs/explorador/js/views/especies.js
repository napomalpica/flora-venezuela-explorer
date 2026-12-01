// Catálogo de especies con facetas (conteos exactos, excluyendo la propia faceta).
import { DB, applyFilters, FILTER_DEFAULTS, getEvidence, getConservacion, multi, toggleValue, norm } from "../store.js";
import { setQuery } from "../nav.js";
import { evidenceDef } from "../evidence.js";
import { CONS, CONS_ORDER, PAGE_SIZE, BIO_COLORS, STATE_LIST_KEYS, consLabel, csvCons } from "../config.js";
import { $, $$, esc, fmt, sciName, consBadge, evBadge, pager, downloadCSV, ICONS } from "../ui.js";

let st = { f: FILTER_DEFAULTS(), page: 1, sort: "name" };
let root;

const FACETS = [
  { key: "bio", label: "Estatus biogeográfico", values: () => DB.meta.bio_statuses.map((l, i) => [String(i), l]), get: (s) => String(s.bio), color: (v) => BIO_COLORS[v] },
  { key: "clade", label: "Grupo", values: () => DB.meta.clados.map((l, i) => [String(i), l]), get: (s) => String(s.cladeIdx) },
  { key: "habit", label: "Forma de vida", values: () => DB.meta.habitos.map((l, i) => [String(i), l]), get: (s) => String(s.habitIdx) },
  { key: "threat", label: "Amenaza", values: () => [["lr", "Amenazada · Libro Rojo (Huérfano et al. 2020)"], ["iu", "Amenazada · UICN"], ["any", "Amenazada · cualquiera"]], test: (s, v) => (v === "lr" ? s.lrThreat : v === "iu" ? s.iuThreat : s.lrThreat || s.iuThreat) },
  { key: "lr", label: "Libro Rojo de la Flora Venezolana (Huérfano et al. 2020)", values: () => CONS_ORDER.map((c) => [c, consLabel(c)]), get: (s) => s.lr, color: (v) => CONS[v]?.color },
  { key: "iu", label: "Lista Roja de la UICN", values: () => CONS_ORDER.map((c) => [c, consLabel(c)]), get: (s) => s.iu, color: (v) => CONS[v]?.color },
  { key: "ubic", label: "Ubicación en Venezuela", values: () => [["si", "Con estado o coordenadas"], ["no", "Sin ubicación precisa (solo registro nacional)"]], test: (s, v) => DB.locatedIds && (v === "si" ? DB.locatedIds.has(s.id) : !DB.locatedIds.has(s.id)) },
  { key: "src", label: "Fuente nacional", values: () => DB.meta.fuentes.map((l, i) => [String(i), l]), test: (s, v) => s.src.includes(Number(v)) },
];

export async function render(r, { query }) {
  root = r;
  root.innerHTML = `<div class="page"><div class="panel-loading"><div class="spinner"></div></div></div>`;
  await getEvidence().catch(() => null);
  readQuery(query);
  draw();
}
export function update({ query }) { readQuery(query); draw(); }

function readQuery(q) {
  st.f = FILTER_DEFAULTS();
  for (const k of Object.keys(st.f)) if (q[k] != null) st.f[k] = q[k];
  st.page = Number(q.p) || 1;
  st.sort = q.orden || "name";
}

function sync() {
  setQuery({ ...st.f, p: st.page > 1 ? st.page : "", orden: st.sort === "name" ? "" : st.sort });
}

function facetCounts(facet) {
  const f2 = { ...st.f, [facet.key]: "" };
  const list = applyFilters(f2);
  const out = {};
  for (const [v] of facet.values()) out[v] = 0;
  for (const s of list) {
    if (facet.test) { for (const [v] of facet.values()) if (facet.test(s, v)) out[v]++; }
    else { const v = facet.get(s); if (v in out) out[v]++; }
  }
  return out;
}

function draw() {
  const res = applyFilters(st.f);
  const cmp = {
    name: (a, b) => a.name.localeCompare(b.name),
    family: (a, b) => a.family.localeCompare(b.family) || a.name.localeCompare(b.name),
    src: (a, b) => b.src.length - a.src.length || a.name.localeCompare(b.name),
  }[st.sort] || ((a, b) => a.name.localeCompare(b.name));
  res.sort(cmp);
  const pages = Math.max(1, Math.ceil(res.length / PAGE_SIZE));
  st.page = Math.min(st.page, pages);
  const slice = res.slice((st.page - 1) * PAGE_SIZE, st.page * PAGE_SIZE);
  const active = Object.entries(st.f).filter(([, v]) => v !== "");

  const famCounts = new Map();
  for (const s of applyFilters({ ...st.f, family: "" })) famCounts.set(s.family, (famCounts.get(s.family) || 0) + 1);
  const famSel = multi(st.f.family) || new Set();
  const famList = [...new Set([...famCounts.keys(), ...famSel])].sort((a, b) => (famSel.has(b) - famSel.has(a)) || a.localeCompare(b));

  root.innerHTML = `
  <div class="page catalog">
    <aside class="facets" aria-label="Filtros">
      <h2>${ICONS.filter} Filtrar</h2>
      <label class="facet-search">Texto<input id="fq" type="search" value="${esc(st.f.q)}" placeholder="Nombre, sinónimo o nombre común"/></label>
      <fieldset class="facet facet-fam"><legend>Familia${famSel.size ? ` · ${fmt(famSel.size)} seleccionada${famSel.size > 1 ? "s" : ""}` : ""}</legend>
        <input type="search" id="ffam-q" class="facet-filter" placeholder="Buscar familia"/>
        <div class="facet-scroll">${famList.map((f) => `<label class="${famSel.has(f) ? "on" : ""}" data-fam="${esc(norm(f))}"><input type="checkbox" data-key="family" value="${esc(f)}" ${famSel.has(f) ? "checked" : ""}/><span class="fl">${esc(f)}</span><b>${fmt(famCounts.get(f) || 0)}</b></label>`).join("")}</div>
        ${famSel.size ? `<button type="button" class="link" data-clear="family">Quitar</button>` : ""}
      </fieldset>
      ${FACETS.map((fc) => {
        const counts = facetCounts(fc);
        const cur = multi(st.f[fc.key]) || new Set();
        const items = fc.values().filter(([v]) => counts[v] > 0 || cur.has(v));
        if (!items.length) return "";
        return `<fieldset class="facet"><legend>${esc(fc.label)}</legend>${items.map(([v, l]) => `
          <label class="${cur.has(v) ? "on" : ""}"><input type="checkbox" data-key="${fc.key}" value="${esc(v)}" ${cur.has(v) ? "checked" : ""}/>
          ${fc.color ? `<span class="sw" style="background:${fc.color(v)}"></span>` : ""}<span class="fl">${esc(l)}</span><b>${fmt(counts[v])}</b></label>`).join("")}
          ${cur.size ? `<button type="button" class="link" data-clear="${fc.key}">Quitar</button>` : ""}</fieldset>`;
      }).join("")}
      <p class="small muted">Dentro de un grupo, las opciones marcadas se suman («o»); entre grupos distintos, se combinan («y»).</p>
    </aside>
    <section class="results">
      <header class="results-head">
        <div>
          <h1>${fmt(res.length)} especies</h1>
          <p class="muted">${active.length ? active.flatMap(([k, v]) => (k === "q" ? [v] : String(v).split(",")).map((one) => `<span class="chip">${chipLabel(k, one)} <button type="button" data-unset="${k}" data-val="${esc(one)}" aria-label="Quitar">×</button></span>`)).join(" ") + ' <button type="button" class="link" id="clear-all">Limpiar todo</button>' : "Sin filtros: catálogo completo."}</p>
        </div>
        <div class="results-tools">
          <select id="sort" aria-label="Ordenar">${[["name", "Nombre"], ["family", "Familia"], ["src", "Nº de fuentes"]].map(([v, l]) => `<option value="${v}" ${st.sort === v ? "selected" : ""}>Ordenar: ${l}</option>`).join("")}</select>
          <a class="btn-ghost" href="#/mapa?${new URLSearchParams(Object.fromEntries(active)).toString()}">Ver en el mapa</a>
          <button type="button" class="btn-ghost" id="csv">${ICONS.download} CSV</button>
        </div>
      </header>
      <ol class="result-list">${slice.map(row).join("")}</ol>
      ${res.length ? pager(st.page, pages) : `<p class="empty">No hay especies con esta combinación de filtros.</p>`}
    </section>
  </div>`;
  bind(res);
}

function chipLabel(k, v) {
  const M = DB.meta;
  const map = {
    q: `«${esc(v)}»`, family: esc(v), genus: `<i>${esc(v)}</i>`, clade: esc(M.clados[v]), habit: esc(M.habitos[v]),
    bio: esc(M.bio_statuses[v]), lr: `Libro Rojo: ${esc(consLabel(v))}`, iu: `UICN: ${esc(consLabel(v))}`, src: esc(M.fuentes[v]),
    threat: { lr: "Amenazada (Libro Rojo)", iu: "Amenazada (UICN)", any: "Amenazada" }[v],
    ubic: v === "no" ? "Sin ubicación precisa" : "Con ubicación",
  };
  return map[k] || esc(v);
}

function row(s) {
  const bio = DB.meta.bio_statuses[s.bio];
  return `<li class="result">
    <div class="r-name"><a href="#/taxon/${s.id}">${sciName(s.name)}</a>${s.vern ? ` <span class="vern">${esc(s.vern.split(/[,;]/)[0])}</span>` : ""}</div>
    <div class="r-meta"><a href="#/familia/${encodeURIComponent(s.family)}">${esc(s.family)}</a> · ${esc(s.habit)} · <span class="bio bio-${s.bio}">${esc(bio)}</span>${s.synCount ? ` · ${fmt(s.synCount)} sinónimo${s.synCount > 1 ? "s" : ""}` : ""}</div>
    <div class="r-badges">${s.lr !== "NE" ? consBadge(s.lr, "Libro Rojo (Huérfano et al. 2020)") : ""}${s.iu !== "NE" ? consBadge(s.iu, "UICN") : ""}${s.src.map((i) => evBadge(evidenceDef(`src${i}`))).join("")}</div>
  </li>`;
}

function bind(res) {
  let tm;
  $("#fq", root).addEventListener("input", (e) => {
    clearTimeout(tm);
    tm = setTimeout(() => { st.f.q = e.target.value.trim(); st.page = 1; sync(); draw(); const i = $("#fq"); i.focus(); i.setSelectionRange(i.value.length, i.value.length); }, 250);
  });
  $$(".facet input[type=checkbox]", root).forEach((i) => i.addEventListener("change", () => {
    st.f[i.dataset.key] = toggleValue(st.f[i.dataset.key], i.value); st.page = 1;
    const y = window.scrollY; sync(); draw(); window.scrollTo(0, y);
  }));
  $("#ffam-q", root).addEventListener("input", (e) => {
    const q = norm(e.target.value);
    $$(".facet-fam label", root).forEach((l) => { l.hidden = q && !l.dataset.fam.includes(q); });
  });
  $$("[data-unset]", root).forEach((b) => b.addEventListener("click", () => {
    const k = b.dataset.unset;
    st.f[k] = k === "q" ? "" : toggleValue(st.f[k], b.dataset.val); st.page = 1; sync(); draw();
  }));
  $$("[data-clear]", root).forEach((b) => b.addEventListener("click", () => { st.f[b.dataset.clear] = ""; st.page = 1; sync(); draw(); }));
  $("#clear-all", root)?.addEventListener("click", () => { st.f = FILTER_DEFAULTS(); st.page = 1; sync(); draw(); });
  $("#sort", root).addEventListener("change", (e) => { st.sort = e.target.value; sync(); draw(); });
  $$(".pager button", root).forEach((b) => b.addEventListener("click", () => { st.page = Number(b.dataset.page); sync(); draw(); window.scrollTo(0, 0); }));
  // CSV para análisis cruzados: una fila por especie; estados y categorías de cada
  // fuente en columnas separadas (nunca fusionadas). Las columnas de estados salen
  // de las evidencias de lista estatal declaradas en config.js.
  $("#csv", root).addEventListener("click", async () => {
    const M = DB.meta;
    const [ev, cons] = await Promise.all([getEvidence(), getConservacion()]);
    const E = (s) => ev.raw.species[String(s.id)] || {};
    const C = (s) => cons?.species[String(s.id)] || {};
    const gpsSt = (o) => Object.keys(o || {}).sort().join(" ");
    downloadCSV("flora_venezuela_especies.csv",
      ["id", "nombre_aceptado", "familia", "genero", "grupo", "forma_de_vida", "estatus_biogeografico", "libro_rojo_2020", "uicn", "alt_min_m", "alt_max_m", "estados_consolidados", "fuentes", "powo_id", "n_sinonimos",
        ...STATE_LIST_KEYS.map((k) => `estados_${k}`), "estados_gps_gbif", "estados_gps_pterido",
        "lr2020_ficha_categoria", "lr2020_ficha_criterios", "lr2020_ficha_pagina",
        "lr2003_situacion", "lr2003_categoria", "lr2020_categoria_tabla_cambios", "lr2003_nombre", "lr_cambio_motivo", "lr_cambio_pagina",
        "arboles_endemicos_2022_categoria", "arboles_endemicos_2022_gbif_key"],
      res.map((s) => {
        const e = E(s), c = C(s), f = c.lrf || {}, h = c.lr03 || {}, a = c.arb || {};
        return [s.id, s.name, s.family, s.genus, s.clade, s.habit, M.bio_statuses[s.bio], csvCons(s.lr), csvCons(s.iu), s.altMin ?? "", s.altMax ?? "", s.states.join(" "), s.src.map((i) => M.fuentes[i]).join(" | "), s.powoId, s.synCount,
          ...STATE_LIST_KEYS.map((k) => (e[k] || []).join(" ")), gpsSt(e.gg), gpsSt(e.gp),
          f.c || "", f.cr || "", f.p || "",
          h.t || "", h.c03 || "", h.c20 || "", h.n03 || "", h.arg || "", h.p || "",
          a.c || "", a.k || ""];
      }));
  });
}
