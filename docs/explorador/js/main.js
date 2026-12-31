// Arranque y enrutador por hash: #/ruta/param?clave=valor
import { initCore } from "./store.js";
import { $, $$, bindInfo, loadVendor, errorCarga } from "./ui.js";
import { parseHash, attachSuggest } from "./nav.js";
import * as home from "./views/home.js";
import * as mapa from "./views/mapa.js";
import * as especies from "./views/especies.js";
import * as taxon from "./views/taxon.js";
import * as familias from "./views/familias.js";
import * as fuentes from "./views/fuentes.js";
import * as sinonimos from "./views/sinonimos.js";
import * as muestreo from "./views/muestreo.js";
import { PROYECTO, pieLicencias, pieCita } from "./config.js";

const ROUTES = { "": home, mapa, especies, taxon, familias, familia: familias, fuentes, sinonimos, muestreo };
const noExiste = { render(root) { root.innerHTML = `<div class="page"><h1>Página no encontrada</h1><p>Esta dirección no existe en el explorador. <a href="#/">Ir a la portada</a> o <a href="#/especies">buscar una planta</a>.</p></div>`; } };
let current = null;
const TITULO = document.title;

// --- Posición de lectura con Atrás/Adelante ----------------------------------
// Cada entrada del historial lleva una clave (history.state.k). Al salir de una página se guarda
// su scroll con esa clave; al volver a ella (Atrás/Adelante) se restaura tras pintar la vista.
// Una página nueva empieza arriba.
history.scrollRestoration = "manual";
const scrollPos = new Map();
let shownKey = null;   // clave de la entrada que se está mostrando
let seq = 0;
const keyOf = () => history.state?.k;
const stamp = () => { if (!keyOf()) history.replaceState({ ...(history.state || {}), k: `${Date.now()}-${++seq}` }, "", location.href); };

// Pie con las licencias, en toda página salvo el mapa (ocupa la pantalla: allí van en su atribución)
function pintarPie(route) {
  const pie = $("#pie");
  if (!pie) return;
  if (!pie.innerHTML) pie.innerHTML = pieCita() + pieLicencias() + `<p><a href="../plantas/">Todas las plantas por familia y género</a> · Versión ${PROYECTO.version}.</p>`;
  pie.hidden = route === "mapa";
}

async function router() {
  const { route, args, query } = parseHash();
  const view = ROUTES[route] || noExiste;
  const root = $("#view");
  document.body.classList.remove("nav-open", "search-open");
  $("#nav-toggle")?.setAttribute("aria-expanded", "false");
  $("#search-toggle")?.setAttribute("aria-expanded", "false");
  $$(".mainnav a").forEach((a) => a.classList.toggle("active", a.dataset.nav === route || (route === "taxon" && a.dataset.nav === "especies") || (route === "familia" && a.dataset.nav === "familias") || (route === "sinonimos" && a.dataset.nav === "especies")));

  // Posición de la página que se deja (su contenido todavía no ha cambiado)
  if (shownKey && shownKey !== keyOf()) scrollPos.set(shownKey, window.scrollY);
  // ¿Volvemos a una entrada ya visitada? (su clave ya existe y tenemos su posición)
  const back = keyOf() && scrollPos.has(keyOf()) ? scrollPos.get(keyOf()) : null;
  stamp();
  shownKey = keyOf();

  const prev = current;
  // La vista activa se fija antes de esperar a que pinte: si el lector cambia de página mientras
  // una vista aún carga (p. ej. Atrás en una ficha), esa vista se destruye y no pinta encima.
  // Una vista que no ha terminado de pintar no se actualiza: se vuelve a pintar entera.
  const actualizar = !!(prev && prev.view === view && view.update && prev.done);
  const cur = (current = { view, route, done: actualizar });
  if (prev && !actualizar && prev.view.destroy) prev.view.destroy();
  if (actualizar) {
    await view.update({ route, args, query });
  } else {
    root.innerHTML = "";
    root.className = `view-${route || "home"}`;
    document.body.dataset.route = route || "home";
    window.scrollTo(0, 0);
    document.title = TITULO;   // la ficha pone el suyo (taxon.js)
    try {
      await view.render(root, { route, args, query });
    } catch (err) {
      root.innerHTML = `<div class="page">${errorCarga(err)}</div>`;
    }
  }
  if (current !== cur) return;   // otra navegación empezó mientras esta pintaba
  cur.done = true;
  pintarPie(route);
  if (back != null) window.scrollTo(0, back);
}


// --- Cabecera en teléfono y tablet: menú de secciones y buscador desplegable --
function bindTopbar() {
  const navBtn = $("#nav-toggle"), searchBtn = $("#search-toggle"), input = $("#global-search");
  navBtn.addEventListener("click", () => {
    const open = !document.body.classList.contains("nav-open");
    document.body.classList.toggle("nav-open", open);
    document.body.classList.remove("search-open");
    navBtn.setAttribute("aria-expanded", String(open));
    searchBtn.setAttribute("aria-expanded", "false");
  });
  searchBtn.addEventListener("click", () => {
    document.body.classList.add("search-open");
    document.body.classList.remove("nav-open");
    navBtn.setAttribute("aria-expanded", "false");
    searchBtn.setAttribute("aria-expanded", "true");
    input.focus();
  });
  $("#search-close").addEventListener("click", () => {
    document.body.classList.remove("search-open");
    searchBtn.setAttribute("aria-expanded", "false");
    searchBtn.focus();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    if (document.body.classList.contains("nav-open")) { document.body.classList.remove("nav-open"); navBtn.setAttribute("aria-expanded", "false"); navBtn.focus(); }
  });
  document.addEventListener("click", (e) => {
    if (document.body.classList.contains("nav-open") && !e.target.closest(".mainnav, #nav-toggle")) {
      document.body.classList.remove("nav-open");
      navBtn.setAttribute("aria-expanded", "false");
    }
  });
}

(async function boot() {
  bindTopbar();
  // «#view» no es una ruta: el enlace para saltar al contenido solo mueve el foco
  $("#saltar").addEventListener("click", (e) => { e.preventDefault(); $("#view").focus(); });
  // El mapa y la ficha necesitan MapLibre: si se entra directo a ellos, se descarga junto con el catálogo
  if (/^#\/(mapa|taxon)\b/.test(location.hash)) loadVendor("maplibre").catch(() => null);
  try {
    await initCore((m) => { const el = $("#boot-msg"); if (el) el.textContent = m; });
  } catch (err) {
    $("#view").innerHTML = `<div class="page">${errorCarga(err)}</div>`;
    return;
  }
  attachSuggest($("#global-search"), $("#global-suggest"));
  bindInfo(document.body);
  window.addEventListener("hashchange", router);
  router();
})();
