import { DB, getObras, taxonHref, respSinContar } from "../store.js";
import { attachSuggest } from "../nav.js";
import { $, esc, fmt, pct, stackBar, sciName, barList, notaSinContar } from "../ui.js";
import { BIO_COLORS, REFS, refName, ESEQUIBO } from "../config.js";
import { tarjetaPortada } from "./muestreo.js";

let renderTok = 0;
export function destroy() { renderTok++; }

export async function render(root) {
  const tok = ++renderTok;
  const S = DB.species;
  const M = DB.meta;
  const bio = M.bio_statuses.map((label, i) => ({ label, value: S.filter((s) => s.bio === i).length, color: BIO_COLORS[i] }));
  const natives = bio[0].value + bio[1].value;
  // Nativas que solo constan por ejemplares de herbario (nivel 3 de respaldo): la cifra de nativas las incluye y lo dice
  const sinCorroborar = S.filter((s) => s.bio < 2 && s.resp === 3).length;
  const lrT = S.filter((s) => s.lrThreat).length;
  const iuT = S.filter((s) => s.iuThreat).length;
  const clades = M.clados.map((label, i) => ({ label, value: S.filter((s) => s.cladeIdx === i).length, color: ["#6c9a1f", "#2f6fb5", "#138a72", "#a8661c", "#8a4fa3", "#6b7280", "#4aa3a0"][i] || "#999" })).sort((a, b) => b.value - a.value);
  const famTop = [...DB.families.entries()].map(([f, l]) => ({ label: f, value: l.length, color: "#97bd3d" }))
    .sort((a, b) => b.value - a.value).slice(0, 10);
  const featured = pickFeatured();
  // Nº de obras regionales: de data/obras.json (no se escribe a mano)
  const nObras = await getObras().then((m) => m.size).catch(() => 0);
  if (tok !== renderTok) return;   // el lector ya cambió de página

  root.innerHTML = `
  <section class="hero">
    <div class="hero-inner">
      <p class="eyebrow">Explorador botánico y geoespacial</p>
      <h1>Plantas vasculares de Venezuela</h1>
      <p class="lead">${fmt(S.length)} especies, con los nombres de la lista mundial de Kew (WCVP y POWO). Reúne el <i>${REFS.catalogo.nombre}</i>${nObras ? `, ${fmt(nObras)} estudios florísticos regionales` : ""}, ejemplares de herbario (GBIF y PteridoPortal), el <i>${REFS.libroRojo.nombre}</i> y la Lista Roja de la UICN. <a class="lead-link" href="#/fuentes">Fuentes y método</a></p>
      <p class="hero-alcance">${esc(ESEQUIBO.nota)}</p>
      <div class="hero-search" role="search">
        <input id="hero-q" type="search" placeholder="Escribe un nombre científico, sinónimo, nombre común, género o familia" autocomplete="off" aria-label="Buscar en la flora" />
        <button id="hero-go" type="button">Buscar</button>
        <div id="hero-suggest" class="suggest" hidden></div>
      </div>
      <p class="hero-try">Prueba: ${featured.map((s) => `<a href="${taxonHref(s)}">${sciName(s.name)}</a>`).join(" · ")}</p>
    </div>
  </section>

  <section class="kpis page">
    <a class="kpi" href="#/especies"><b>${fmt(S.length)}</b><span>especies aceptadas</span></a>
    <a class="kpi" href="#/especies?bio=0"><b>${fmt(bio[0].value)}</b><span>endémicas de Venezuela</span></a>
    <a class="kpi" href="#/familias"><b>${fmt(DB.families.size)}</b><span>familias · ${fmt(DB.genera.size)} géneros</span></a>
    <a class="kpi" href="#/especies?threat=lr"><b>${fmt(lrT)}</b><span>amenazadas según el ${refName("libroRojo")}</span></a>
    <a class="kpi" href="#/especies?threat=iu"><b>${fmt(iuT)}</b><span>amenazadas según la Lista Roja de la UICN</span></a>
    <a class="kpi" href="#/sinonimos"><b>${fmt(DB.synonyms.length)}</b><span>sinónimos vinculados</span></a>
  </section>

  <section class="page exp-portada" id="exp-portada" hidden></section>

  <section class="page home-grid">
    <article class="card">
      <h2>Estatus biogeográfico</h2>
      <p class="muted">De las ${fmt(S.length)} especies, ${fmt(natives)} son nativas (${pct(natives, S.length)}) y ${fmt(bio[0].value)} son endémicas del país (${pct(bio[0].value, S.length)}).${sinCorroborar ? ` La cifra de nativas incluye <a href="#/especies?bio=0,1&resp=3">${fmt(sinCorroborar)} por confirmar</a>: solo constan por ejemplares de herbario que ninguna otra fuente corrobora.` : ""}</p>
      ${stackBar(bio)}
      ${DB.cuestionadas.length ? `<p class="small muted">${notaSinContar(DB.cuestionadas.length, `#/especies?resp=${respSinContar()}`)}</p>` : ""}
    </article>
    <article class="card">
      <h2>Grandes grupos</h2>
      ${barList(clades, { total: S.length })}
    </article>
    <article class="card">
      <h2>Familias más diversas</h2>
      ${barList(famTop.map((r) => ({ ...r, labelHtml: `<a href="#/familia/${encodeURIComponent(r.label)}">${esc(r.label)}</a>` })))}
    </article>
  </section>

  <section class="page entry-cards">
    <a class="entry" href="#/mapa">
      <span class="entry-kicker">Mapa interactivo</span>
      <h3>Analiza cualquier área</h3>
      <p>Estados, áreas protegidas, cuencas, formaciones vegetales o áreas de estudio. Cada fuente se cuenta por separado.</p>
      <span class="entry-cta">Abrir el mapa →</span>
    </a>
    <a class="entry" href="#/especies">
      <span class="entry-kicker">Catálogo</span>
      <h3>Busca y filtra especies</h3>
      <p>Por familia, forma de vida, grupo, estatus y amenaza. Exportable a CSV.</p>
      <span class="entry-cta">Ver especies →</span>
    </a>
    <a class="entry" href="#/fuentes">
      <span class="entry-kicker">Transparencia</span>
      <h3>Fuentes y método</h3>
      <p>Qué significa cada evidencia, de dónde sale cada dato y qué límites tiene.</p>
      <span class="entry-cta">Leer la metodología →</span>
    </a>
  </section>`;

  tarjetaPortada($("#exp-portada"));
  attachSuggest($("#hero-q"), $("#hero-suggest"));
  $("#hero-go").addEventListener("click", () => {
    const q = $("#hero-q").value.trim();
    location.hash = q ? `#/especies?q=${encodeURIComponent(q)}` : "#/especies";
  });
}

// Selección determinista (cambia cada día) de especies endémicas registradas en ≥3 fuentes nacionales.
function pickFeatured() {
  const pool = DB.species.filter((s) => s.bio === 0 && s.src.length >= 3);
  const day = Math.floor(Date.now() / 864e5);
  const out = [];
  for (let i = 0; i < 3 && pool.length; i++) out.push(pool[(day * 7919 + i * 104729) % pool.length]);
  return out;
}
