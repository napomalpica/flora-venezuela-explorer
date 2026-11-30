// Arranque y enrutador por hash: #/ruta/param?clave=valor
import { initCore } from "./store.js";
import { $, $$, esc, bindInfo } from "./ui.js";
import { parseHash, attachSuggest } from "./nav.js";
import * as home from "./views/home.js";
import * as mapa from "./views/mapa.js";
import * as especies from "./views/especies.js";
import * as taxon from "./views/taxon.js";
import * as familias from "./views/familias.js";
import * as fuentes from "./views/fuentes.js";

const ROUTES = { "": home, mapa, especies, taxon, familias, familia: familias, fuentes };
let current = null;

async function router() {
  const { route, args, query } = parseHash();
  const view = ROUTES[route] || home;
  const root = $("#view");
  $$(".mainnav a").forEach((a) => a.classList.toggle("active", a.dataset.nav === route || (route === "taxon" && a.dataset.nav === "especies") || (route === "familia" && a.dataset.nav === "familias")));

  if (current && current.view !== view && current.view.destroy) current.view.destroy();
  if (current && current.view === view && view.update) {
    view.update({ route, args, query });
  } else {
    root.innerHTML = "";
    root.className = `view-${route || "home"}`;
    document.body.dataset.route = route || "home";
    try {
      await view.render(root, { route, args, query });
    } catch (err) {
      console.error(err);
      root.innerHTML = `<div class="page"><div class="alert">Error al cargar la vista: ${esc(err.message)}</div></div>`;
    }
  }
  current = { view, route };
}

(async function boot() {
  try {
    await initCore((m) => { const el = $("#boot-msg"); if (el) el.textContent = m; });
  } catch (err) {
    $("#view").innerHTML = `<div class="page"><div class="alert"><strong>No se pudieron cargar los datos.</strong><br>${esc(err.message)}<br><br>Abre el explorador mediante un servidor web desde la carpeta <code>docs/</code> (por ejemplo <code>python -m http.server</code>) y visita <code>/explorador/</code>.</div></div>`;
    return;
  }
  attachSuggest($("#global-search"), $("#global-suggest"));
  bindInfo(document.body);
  window.addEventListener("hashchange", router);
  router();
})();
