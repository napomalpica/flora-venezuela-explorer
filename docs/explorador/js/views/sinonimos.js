// Índice de sinónimos: nombres que usan las fuentes del proyecto (Nuevo Catálogo, GBIF,
// PteridoPortal) y que la WCVP lleva a otra especie aceptada (flora.json → synonyms).
// Solo se pintan PAGE_SIZE filas a la vez; el filtrado es sobre los textos ya normalizados.
import { DB, norm, taxonHref } from "../store.js";
import { setQuery } from "../nav.js";
import { PAGE_SIZE, refName, synStatus } from "../config.js";
import { $, esc, fmt, sciAuth, pager, downloadCSV, ICONS, debounce } from "../ui.js";

let root;
const st = { q: "", tipo: "", fuente: "", orden: "", page: 1 };

export async function render(r, { query }) { root = r; readQuery(query); draw(); }
export function update({ query }) { readQuery(query); draw(); }

function readQuery(q) {
  st.q = q.q || ""; st.tipo = q.tipo || ""; st.fuente = q.fuente || ""; st.orden = q.orden || "";
  st.page = Math.max(1, parseInt(q.p, 10) || 1);
}
const saveQuery = () => setQuery({ q: st.q, tipo: st.tipo, fuente: st.fuente, orden: st.orden, p: st.page > 1 ? st.page : "" });

// Fila con la especie aceptada ya resuelta (se calcula una vez por sesión)
let rows = null;
function allRows() {
  if (rows) return rows;
  rows = DB.synonyms.map((s) => ({ s, sp: DB.byId.get(s.accId) })).filter((r) => r.sp)
    .map((r) => ({ ...r, qa: r.sp._q?.name ?? norm(r.sp.name) }));
  return rows;
}

function filtered() {
  const nq = norm(st.q.trim());
  const fi = st.fuente === "" ? null : Number(st.fuente);
  const res = allRows().filter(({ s, qa }) =>
    (!nq || s._q.includes(nq) || qa.includes(nq))
    && (!st.tipo || s.status === st.tipo)
    && (fi === null || s.src.includes(fi)));
  const cmp = st.orden === "aceptado"
    ? (a, b) => a.sp.name.localeCompare(b.sp.name) || a.s.name.localeCompare(b.s.name)
    : st.orden === "familia"
      ? (a, b) => a.sp.family.localeCompare(b.sp.family) || a.s.name.localeCompare(b.s.name)
      : (a, b) => a.s.name.localeCompare(b.s.name);
  return res.sort(cmp);
}

function counts(key) {
  const c = new Map();
  for (const { s } of allRows()) for (const k of key(s)) c.set(k, (c.get(k) || 0) + 1);
  return c;
}

function draw() {
  const M = DB.meta;
  const all = allRows();
  const tipos = [...counts((s) => [s.status])].sort((a, b) => b[1] - a[1]);
  const fuentes = [...counts((s) => s.src)].sort((a, b) => a[0] - b[0]);
  const res = filtered();
  const pages = Math.max(1, Math.ceil(res.length / PAGE_SIZE));
  st.page = Math.min(st.page, pages);
  const slice = res.slice((st.page - 1) * PAGE_SIZE, st.page * PAGE_SIZE);
  const opt = (v, label, cur) => `<option value="${esc(v)}" ${String(cur) === String(v) ? "selected" : ""}>${esc(label)}</option>`;

  root.innerHTML = `<div class="page">
    <header class="page-head"><h1>Sinónimos</h1>
      <p class="muted">${fmt(all.length)} nombres que usan las fuentes del proyecto y que la ${esc(refName("wcvp"))} trata hoy como sinónimo, variante ortográfica u otro nombre no aceptado de una especie aceptada. Cada planta se cuenta bajo su nombre aceptado; el nombre antiguo se conserva aquí y en el buscador. El autor que se muestra es el de la WCVP.</p>
      <div class="results-tools">
        <input type="search" id="syn-q" placeholder="Buscar sinónimo o nombre aceptado" value="${esc(st.q)}" aria-label="Buscar sinónimo o nombre aceptado"/>
        <select id="syn-tipo" aria-label="Tipo de nombre">${opt("", "Todos los tipos", st.tipo)}${tipos.map(([t, n]) => opt(t, `${synStatus(t)} (${fmt(n)})`, st.tipo)).join("")}</select>
        <select id="syn-fuente" aria-label="Fuente que usa el nombre">${opt("", "Todas las fuentes", st.fuente)}${fuentes.map(([i, n]) => opt(i, `${M.fuentes[i]} (${fmt(n)})`, st.fuente)).join("")}</select>
        <select id="syn-orden" aria-label="Orden">${opt("", "Orden: sinónimo A–Z", st.orden)}${opt("aceptado", "Orden: nombre aceptado", st.orden)}${opt("familia", "Orden: familia", st.orden)}</select>
        <button type="button" class="btn-ghost" id="syn-csv">${ICONS.download} CSV</button>
      </div>
      <p class="muted">${res.length === all.length ? `${fmt(all.length)} sinónimos` : `${fmt(res.length)} de ${fmt(all.length)} sinónimos`}</p>
    </header>
    ${res.length ? `<div class="table-wrap"><table class="data-table syn-index">
      <thead><tr><th>Sinónimo</th><th>Tipo</th><th>Nombre aceptado</th><th>Familia</th><th>Fuente que usa el nombre</th></tr></thead>
      <tbody>${slice.map(({ s, sp }) => `<tr>
        <td>${sciAuth(s.name, s.author)}</td>
        <td>${esc(synStatus(s.status))}</td>
        <td><a href="${taxonHref(sp)}">${sciAuth(sp.name, sp.author)}</a></td>
        <td><a href="#/familia/${encodeURIComponent(sp.family)}">${esc(sp.family)}</a>${s.origFamily && s.origFamily !== sp.family ? `<br><small class="muted">en la fuente: ${esc(s.origFamily)}</small>` : ""}</td>
        <td>${s.src.map((i) => esc(M.fuentes[i])).join(", ") || "—"}</td></tr>`).join("")}</tbody></table></div>
      ${pager(st.page, pages)}` : `<p class="empty">No hay sinónimos con esta búsqueda.</p>`}
  </div>`;

  const qi = $("#syn-q", root);
  qi.addEventListener("input", debounce(() => {
    st.q = qi.value; st.page = 1; saveQuery(); draw();
    const n = $("#syn-q", root); if (n) { n.focus(); n.setSelectionRange(st.q.length, st.q.length); }
  }, 200));
  for (const [id, k] of [["#syn-tipo", "tipo"], ["#syn-fuente", "fuente"], ["#syn-orden", "orden"]])
    $(id, root).addEventListener("change", (e) => { st[k] = e.target.value; st.page = 1; saveQuery(); draw(); });
  root.querySelectorAll(".pager button").forEach((b) => b.addEventListener("click", () => {
    st.page = Number(b.dataset.page); saveQuery(); draw(); root.scrollIntoView({ block: "start" });
  }));
  $("#syn-csv", root).addEventListener("click", () => downloadCSV("flora_venezuela_sinonimos.csv",
    ["sinonimo", "autor_wcvp_sinonimo", "tipo", "estatus_original", "nombre_aceptado", "autor_wcvp", "powo_id", "familia", "familia_en_la_fuente", "fuentes"],
    filtered().map(({ s, sp }) => [s.name, s.author, synStatus(s.status), s.status, sp.name, sp.author, sp.powoId, sp.family, s.origFamily, s.src.map((i) => M.fuentes[i]).join(" | ")])));
}
