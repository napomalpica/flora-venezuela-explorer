// Navegación compartida: lectura/escritura del hash y autocompletado.
import { search, parecidos, taxonHref } from "./store.js";
import { esc, sciName, sciAuth, debounce } from "./ui.js";

// Un enlace truncado («%» suelto) no debe detener la aplicación: se deja el trozo tal cual (auditoría H2)
const decodeSafe = (s) => { try { return decodeURIComponent(s); } catch (_) { return s; } };

export function parseHash() {
  const raw = location.hash.replace(/^#\/?/, "");
  const [path, qs = ""] = raw.split("?");
  const parts = path.split("/").filter(Boolean).map(decodeSafe);
  return { route: parts[0] || "", args: parts.slice(1), query: Object.fromEntries(new URLSearchParams(qs)) };
}

export function setQuery(query, { replace = true } = {}) {
  const { route, args } = parseHash();
  const qs = new URLSearchParams(Object.entries(query).filter(([, v]) => v !== "" && v != null)).toString();
  const url = `#/${[route, ...args].map(encodeURIComponent).join("/")}${qs ? `?${qs}` : ""}`;
  if (replace) history.replaceState(history.state, "", url);   // conserva la clave de scroll (main.js)
  else location.hash = url;
}

// Autocompletado compartido (cabecera y portada)
export function attachSuggest(input, box, { onPick } = {}) {
  let items = [], sel = -1, parecido = false;
  const TYPE = { sp: "Especie", syn: "Sinónimo", imp: "Nombre usado en una publicación", vern: "Nombre común", gen: "Género", fam: "Familia", dym: "Nombre parecido" };
  const go = (it) => {
    box.hidden = true;
    if (onPick) onPick(it);
    if (it.t === "fam") location.hash = `#/familia/${encodeURIComponent(it.label)}`;
    else if (it.t === "dym" || (it.t === "vern" && !it.sp)) location.hash = `#/especies?q=${encodeURIComponent(it.label)}`;   // lo llevan varias plantas
    else if (it.t === "gen") location.hash = `#/especies?genus=${encodeURIComponent(it.label)}`;
    else location.hash = taxonHref(it.sp);
    input.blur();
  };
  // Un nombre común suele ser de varias plantas: el grupo dice cuántas y lleva a la lista; cada planta, a su ficha
  const nombre = (it) => (it.de ? sciAuth(it.sp.name, it.sp.author) : it.t === "sp" ? sciAuth(it.label, it.sp.author) : it.t === "syn" || it.t === "imp" ? sciName(it.label) : esc(it.label));
  const detalle = (it) => {
    if (it.de) return `${esc(it.label)} · ${esc(it.sp.family)}`;
    if (it.t === "vern" && !it.sp) return `Nombre común de ${it.sps.length} plantas: ${it.sps.slice(0, 2).map((s) => sciName(s.name)).join(", ")}${it.sps.length > 2 ? "…" : ""}`;
    return `${TYPE[it.t]}${it.sp && it.t !== "sp" ? ` → ${sciName(it.sp.name)}` : ""}${it.sp ? ` · ${esc(it.sp.family)}` : ""}`;
  };
  const draw = () => {
    if (!items.length) { box.hidden = true; return; }
    box.innerHTML = (parecido ? `<p class="sg-aviso">Ningún nombre igual. ¿Quisiste decir…?</p>` : "") + items.map((it, i) => `<button type="button" class="sg${i === sel ? " sel" : ""}${it.de ? " sg-de" : ""}" data-i="${i}">
      <span class="sg-name">${nombre(it)}</span>
      <span class="sg-meta">${detalle(it)}${it.sp && !it.sp.cuenta ? " · cuestionada, no se cuenta" : ""}</span></button>`).join("")
      + (parecido ? "" : `<button type="button" class="sg sg-all" data-all="1">Ver todos los resultados para «${esc(input.value)}»</button>`);
    box.hidden = false;
  };
  // 150 ms sin teclear antes de buscar: no se recorre el índice en cada pulsación
  const run = () => { items = search(input.value, 10); parecido = !items.length; if (parecido) items = parecidos(input.value); sel = -1; draw(); };
  const runLater = debounce(run, 150);
  input.addEventListener("input", runLater);
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") { sel = Math.min(items.length - 1, sel + 1); draw(); e.preventDefault(); }
    else if (e.key === "ArrowUp") { sel = Math.max(-1, sel - 1); draw(); e.preventDefault(); }
    else if (e.key === "Enter") {
      if (sel >= 0 && items[sel]) go(items[sel]);
      else if (input.value.trim()) { box.hidden = true; location.hash = `#/especies?q=${encodeURIComponent(input.value.trim())}`; input.blur(); }
    } else if (e.key === "Escape") box.hidden = true;
  });
  box.addEventListener("mousedown", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    e.preventDefault();
    if (b.dataset.all) { box.hidden = true; location.hash = `#/especies?q=${encodeURIComponent(input.value.trim())}`; return; }
    go(items[Number(b.dataset.i)]);
  });
  input.addEventListener("blur", () => setTimeout(() => (box.hidden = true), 150));
}

