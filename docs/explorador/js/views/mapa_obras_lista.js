// =============================================================================
// Lista de estudios del menú «Literatura» (capa «Áreas de estudio de obras regionales»).
//
// Petición del autor (2026-12-20): ver todos los estudios a la izquierda, marcar cuáles se ven en el mapa y,
// al revés, que el estudio pulsado en el mapa quede marcado en la lista. Mismo patrón que el selector de
// formaciones vegetales: casilla = visible en el mapa, «solo» = solo ese, nombre = abre su ficha (mapa_obra.js).
// Un estudio sin área de estudio en el mapa se lista, pero no se puede mostrar ni abrir.
// =============================================================================
import { STATES } from "../config.js";
import { DB, norm } from "../store.js";
import { $, $$, esc, fmt } from "../ui.js";

// Filtros de dibujo de la capa (mapa.js → enableLayer); la lista solo añade qué obras se ven
const BASE = { "zonas-fill": ["==", ["geometry-type"], "Polygon"], "zonas-line": ["==", ["geometry-type"], "Polygon"], "zonas-pt": ["==", ["geometry-type"], "Point"] };

export function createListaObras({ S, abrirObra, fitObras }) {
  S.obrasOff = new Set();
  S.obrasQ = "";

  const obras = () => [...S.obras.values()].sort((a, b) => a.cita_corta.localeCompare(b.cita_corta, "es") || a.titulo.localeCompare(b.titulo, "es"));
  const visible = (o) => o.tiene_poligono && !S.obrasOff.has(o.id_obra);
  const textoDe = (o) => norm([o.cita_corta, o.titulo, o.area_geografica, ...(o.estados || []).map((s) => STATES[s] || s)].join(" "));
  const enFicha = () => (S.area.layer === "zonas" ? S.area.props?.id_obra : null);

  function aplicar() {
    const ocultas = ["literal", [...S.obrasOff]];
    for (const [l, f] of Object.entries(BASE)) if (S.map?.getLayer(l)) S.map.setFilter(l, S.obrasOff.size ? ["all", f, ["!", ["in", ["get", "id_obra"], ocultas]]] : f);
  }

  function html() {
    if (!S.obras) return "";
    const L = obras(), conArea = L.filter((o) => o.tiene_poligono);
    const nVis = conArea.filter(visible).length, actual = enFicha();
    return `<article class="eco-sel obras-sel">
      <h4>Estudios <small class="muted">(${fmt(nVis)} de ${fmt(conArea.length)} en el mapa)</small></h4>
      <input type="search" class="facet-filter" id="obras-q" placeholder="Buscar autor, título, lugar o estado" value="${esc(S.obrasQ)}"/>
      <p class="small"><button type="button" class="link" data-obras-todas>Mostrar todos</button> · <button type="button" class="link" data-obras-ninguna>Ocultar todos</button></p>
      <ul class="eco-list obras-list">${L.map((o) => {
        const n = [...(S.evidence?.byObra.get(o.id_obra)?.keys() || [])].filter((id) => DB.byId.get(id)?.cuenta).length;
        const cls = [visible(o) ? "" : "off", o.tiene_poligono ? "" : "sin-area", o.id_obra === actual ? "on" : ""].filter(Boolean).join(" ");
        const nombre = `${esc(o.cita_corta)}<small>${esc(o.area_geografica || o.titulo)}</small>`;
        return `<li class="${cls}" data-obra-row="${esc(o.id_obra)}" data-q="${esc(textoDe(o))}">
          <label title="${o.tiene_poligono ? "Mostrar u ocultar en el mapa" : "Este estudio no tiene área en el mapa"}"><input type="checkbox" data-obra-vis="${esc(o.id_obra)}" ${visible(o) ? "checked" : ""} ${o.tiene_poligono ? "" : "disabled"}/></label>
          ${o.tiene_poligono ? `<button type="button" class="link eco-go" data-obra-go="${esc(o.id_obra)}" title="${esc(o.titulo)}">${nombre}</button>` : `<span class="eco-go" title="${esc(o.titulo)}">${nombre}</span>`}
          <small class="muted" title="Plantas que cita">${fmt(n)}</small>
          ${o.tiene_poligono ? `<button type="button" class="link eco-only" data-obra-solo="${esc(o.id_obra)}" title="Ver solo este estudio en el mapa">solo</button>` : "<span></span>"}
        </li>`;
      }).join("")}</ul>
      <p class="small muted">Pulsa un nombre para ver el estudio y las plantas que cita; el número es el de plantas. En gris, los estudios que no tienen área en el mapa.</p>
    </article>`;
  }

  function filtrar(menu) {
    const q = norm(S.obrasQ.trim());
    $$("[data-obra-row]", menu).forEach((li) => { li.hidden = !!q && !li.dataset.q.includes(q); });
  }

  function bind(menu, redraw) {
    const q = $("#obras-q", menu);
    if (!q) return;
    filtrar(menu);
    q.addEventListener("input", () => { S.obrasQ = q.value; filtrar(menu); });
    const cambiar = (ids) => { aplicar(); redraw(); if (ids?.length) fitObras(ids); };
    $$("[data-obra-vis]", menu).forEach((i) => i.addEventListener("change", () => {
      const id = i.dataset.obraVis;
      if (i.checked) S.obrasOff.delete(id); else S.obrasOff.add(id);
      cambiar(i.checked ? [id] : null);
    }));
    $("[data-obras-todas]", menu).addEventListener("click", () => { S.obrasOff.clear(); cambiar(); });
    // «Ocultar todos» actúa sobre los estudios que deja ver la búsqueda
    $("[data-obras-ninguna]", menu).addEventListener("click", () => {
      for (const li of $$("[data-obra-row]", menu)) if (!li.hidden) S.obrasOff.add(li.dataset.obraRow);
      cambiar();
    });
    $$("[data-obra-solo]", menu).forEach((b) => b.addEventListener("click", () => {
      S.obrasOff = new Set([...S.obras.keys()].filter((id) => id !== b.dataset.obraSolo));
      cambiar([b.dataset.obraSolo]);
    }));
    $$("[data-obra-go]", menu).forEach((b) => b.addEventListener("click", () => {
      if (S.obrasOff.delete(b.dataset.obraGo)) { aplicar(); redraw(); }
      abrirObra(b.dataset.obraGo);
    }));
  }

  /** El estudio abierto en el panel queda marcado en la lista y a la vista. */
  function marcar() {
    const actual = enFicha();
    let fila = null;
    for (const li of $$("#map-menu [data-obra-row]")) {
      const on = li.dataset.obraRow === actual;
      li.classList.toggle("on", on);
      if (on) fila = li;
    }
    if (!fila) return;
    if (fila.hidden) {   // la búsqueda lo ocultaba: se borra para que se vea el estudio pulsado en el mapa
      S.obrasQ = "";
      const q = $("#obras-q");
      if (q) q.value = "";
      filtrar($("#map-menu"));
    }
    fila.scrollIntoView({ block: "nearest" });
  }

  return { html, bind, aplicar, marcar };
}
