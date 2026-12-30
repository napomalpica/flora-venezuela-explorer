// Índice de familias y página de familia (géneros y especies).
import { DB, norm, taxonHref } from "../store.js";
import { BIO_COLORS, refName } from "../config.js";
import { $, $$, esc, fmt, pct, stackBar, sciName, sciAuth, barList } from "../ui.js";

let root, sort = "n", q = "";

export async function render(r, ctx) { root = r; draw(ctx); }
export function update(ctx) { draw(ctx); }

function draw({ route, args }) {
  if (route === "familia" && args[0]) return drawFamily(args[0]);
  drawIndex();
}

function famStats(list) {
  return {
    n: list.length,
    end: list.filter((s) => s.bio === 0).length,
    thr: list.filter((s) => s.lrThreat || s.iuThreat).length,
    gen: new Set(list.map((s) => s.genus)).size,
    clade: list[0]?.clade || "",
  };
}

function drawIndex() {
  const rows = [...DB.families].map(([f, l]) => ({ f, ...famStats(l) }));
  const nq = norm(q);
  const vis = rows.filter((r) => !nq || norm(r.f).includes(nq))
    .sort(sort === "az" ? (a, b) => a.f.localeCompare(b.f) : sort === "end" ? (a, b) => b.end - a.end || a.f.localeCompare(b.f) : (a, b) => b.n - a.n || a.f.localeCompare(b.f));
  root.innerHTML = `<div class="page">
    <header class="page-head"><h1>Familias</h1><p class="muted">${fmt(DB.families.size)} familias y ${fmt(DB.genera.size)} géneros con especies aceptadas en Venezuela según la ${refName("wcvp")}.</p>
      <div class="results-tools">
        <input type="search" id="fam-q" placeholder="Buscar familia" value="${esc(q)}"/>
        <select id="fam-sort" aria-label="Orden de las familias"><option value="n" ${sort === "n" ? "selected" : ""}>Más especies</option><option value="end" ${sort === "end" ? "selected" : ""}>Más endémicas</option><option value="az" ${sort === "az" ? "selected" : ""}>A–Z</option></select>
      </div></header>
    <div class="fam-grid">${vis.map((r) => `<a class="fam-card" href="#/familia/${encodeURIComponent(r.f)}">
      <h3>${esc(r.f)}</h3><p class="muted">${esc(r.clade)}</p>
      <div class="fam-nums"><span><b>${fmt(r.n)}</b> spp.</span><span><b>${fmt(r.gen)}</b> gén.</span><span><b>${fmt(r.end)}</b> end.</span><span><b>${fmt(r.thr)}</b> amen.</span></div>
      <div class="mini-bar"><span style="width:${(r.end / r.n) * 100}%"></span></div></a>`).join("")}</div>
  </div>`;
  const qi = $("#fam-q", root);
  let qTimer = null;   // redibuja tras una pausa breve al escribir, no en cada tecla
  qi.addEventListener("input", () => { q = qi.value; clearTimeout(qTimer); qTimer = setTimeout(() => { drawIndex(); const n = $("#fam-q"); if (n) { n.focus(); n.setSelectionRange(q.length, q.length); } }, 200); });
  $("#fam-sort", root).addEventListener("change", (e) => { sort = e.target.value; drawIndex(); });
}

function drawFamily(fam) {
  const list = DB.families.get(fam) || [];
  const cuest = DB.cuestionadas.filter((s) => s.family === fam).sort((a, b) => a.name.localeCompare(b.name));
  if (!list.length && !cuest.length) { root.innerHTML = `<div class="page"><div class="alert">Familia no encontrada: ${esc(fam)}</div></div>`; return; }
  const st = famStats(list);
  const M = DB.meta;
  const bio = M.bio_statuses.map((label, i) => ({ label, value: list.filter((s) => s.bio === i).length, color: BIO_COLORS[i] }));
  const genera = new Map();
  for (const s of list) { if (!genera.has(s.genus)) genera.set(s.genus, []); genera.get(s.genus).push(s); }
  const gRows = [...genera].sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0]));
  const hab = M.habitos.map((label, i) => ({ label, value: list.filter((s) => s.habitIdx === i).length, color: "#7fb135" })).filter((r) => r.value).sort((a, b) => b.value - a.value);
  root.innerHTML = `<div class="page">
    <nav class="crumbs"><a href="#/familias">Familias</a> › ${esc(fam)}</nav>
    <header class="page-head"><h1>${esc(fam)}</h1>
      <p class="sentence">${esc(st.clade)}. En Venezuela se registran <strong>${fmt(st.n)}</strong> especies en <strong>${fmt(st.gen)}</strong> géneros; <strong>${fmt(st.end)}</strong> son endémicas (${pct(st.end, st.n)}) y <strong>${fmt(st.thr)}</strong> están amenazadas según el ${refName("libroRojo")} o la Lista Roja de la UICN.</p>
      <div class="results-tools"><a class="btn-ghost" href="#/especies?family=${encodeURIComponent(fam)}">Ver especies con filtros</a><a class="btn-primary" href="#/mapa?family=${encodeURIComponent(fam)}">Ver en el mapa</a></div>
    </header>
    <div class="home-grid two">
      <article class="card"><h2>Estatus biogeográfico</h2>${stackBar(bio)}</article>
      <article class="card"><h2>Formas de vida</h2>${barList(hab, { total: st.n })}</article>
    </div>
    <h2 class="sec-title">Géneros (${fmt(genera.size)})</h2>
    <div class="genera">${gRows.map(([g, sps]) => `<details class="genus"${gRows.length <= 3 ? " open" : ""}>
      <summary><i>${esc(g)}</i> <span class="muted">${fmt(sps.length)} especie${sps.length > 1 ? "s" : ""}${sps.some((s) => s.bio === 0) ? ` · ${fmt(sps.filter((s) => s.bio === 0).length)} endémica(s)` : ""}</span></summary>
      <ul>${sps.sort((a, b) => a.name.localeCompare(b.name)).map((s) => `<li><a href="${taxonHref(s)}">${sciAuth(s.name, s.author)}</a>${s.bio === 0 ? ' <span class="pill pill-end">Endémica</span>' : ""}</li>`).join("")}</ul>
    </details>`).join("")}</div>
    ${cuest.length ? `<h2 class="sec-title">Cuestionadas por la bibliografía, fuera de los totales (${fmt(cuest.length)})</h2>
    <p class="small muted">Hay ejemplares con ${cuest.length === 1 ? "este nombre" : "estos nombres"}, pero la bibliografía cuestiona su presencia en Venezuela. La ficha cita la obra.</p>
    <ul class="plain-list">${cuest.map((s) => `<li><a href="${taxonHref(s)}">${sciAuth(s.name, s.author)}</a></li>`).join("")}</ul>` : ""}
  </div>`;
}
