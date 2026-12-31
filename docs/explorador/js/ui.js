// Utilidades de interfaz (sin dependencias).
import { CONS, consInk, RESPALDO_NIVELES, INVASORAS, BIO_ESTATUS, refName } from "./config.js";

const NF = new Intl.NumberFormat("es-VE");
export const fmt = (n) => (n == null || Number.isNaN(n) ? "—" : NF.format(n));
// «1 especie», «2 especies»
export const nEspecies = (n) => `${fmt(n)} ${n === 1 ? "especie" : "especies"}`;
// Artículo plural de un nombre de formación vegetal o tipo de vegetación: «las sabanas», «las áreas»,
// «los bosques», «los herbazales» (los nombres de la capa empiezan por un sustantivo en plural)
export const articuloPlural = (nombre) => (/as$/i.test(String(nombre).trim().split(/\s+/)[0]) ? "las" : "los");
export const pct = (a, b) => (b ? `${((a / b) * 100).toLocaleString("es-VE", { maximumFractionDigits: 1 })} %` : "—");

export function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// Enlace externo seguro: solo http(s). Una URL de terceros (API de GBIF, CSV curados) con otro
// esquema (javascript:, data:…) se descarta (auditoría H1, 2026-12-12).
export function safeUrl(u) {
  const s = String(u ?? "").trim();
  return /^https?:\/\//i.test(s) ? s : "";
}

export function h(html) {
  const t = document.createElement("template");
  t.innerHTML = html.trim();
  return t.content.firstElementChild;
}

// Librerías de terceros (vendor/) cargadas solo cuando una vista las necesita: la portada, el
// catálogo y las familias no descargan MapLibre ni Turf. Cada una se pide una sola vez.
const VENDOR = {
  maplibre: { src: "vendor/maplibre-gl.js", global: "maplibregl" },
  turf: { src: "vendor/turf.min.js", global: "turf" },
  shp: { src: "vendor/shp.min.js", global: "shp" },
  jszip: { src: "vendor/jszip.min.js", global: "JSZip" },
};
const vendorCache = new Map();
export function loadVendor(name) {
  const v = VENDOR[name];
  if (window[v.global]) return Promise.resolve(window[v.global]);
  if (!vendorCache.has(name)) {
    vendorCache.set(name, new Promise((res, rej) => {
      const s = document.createElement("script");
      s.src = v.src;
      s.async = true;
      s.onload = () => res(window[v.global]);
      s.onerror = () => { vendorCache.delete(name); s.remove(); rej(new Error(`No se pudo cargar ${v.src}`)); };
      document.head.appendChild(s);
    }));
  }
  return vendorCache.get(name);
}

export function debounce(fn, ms) {
  let tm;
  return (...a) => { clearTimeout(tm); tm = setTimeout(() => fn(...a), ms); };
}

// ¿Pantalla de teléfono o tablet? (mismo corte que el CSS: 1024 px)
// (en Node, scripts/verificar_analisis_areas.mjs importa este módulo sin matchMedia)
const mq = (q) => (typeof window !== "undefined" && window.matchMedia ? window.matchMedia(q) : { matches: false, addEventListener() {}, removeEventListener() {} });
export const mqCompact = mq("(max-width: 1024px)");
export const mqPhone = mq("(max-width: 639.98px)");

// Textos de MapLibre en español (botones, ventanas y ayuda de gestos)
export const MAP_LOCALE = {
  "Map.Title": "Mapa",
  "Marker.Title": "Marcador",
  "Popup.Close": "Cerrar",
  "NavigationControl.ZoomIn": "Acercar",
  "NavigationControl.ZoomOut": "Alejar",
  "NavigationControl.ResetBearing": "Orientar al norte",
  "AttributionControl.ToggleAttribution": "Mostrar u ocultar los créditos",
  "FullscreenControl.Enter": "Pantalla completa",
  "FullscreenControl.Exit": "Salir de pantalla completa",
  "CooperativeGesturesHandler.WindowsHelpText": "Usa Ctrl + rueda para acercar el mapa",
  "CooperativeGesturesHandler.MacHelpText": "Usa ⌘ + rueda para acercar el mapa",
  "CooperativeGesturesHandler.MobileHelpText": "Usa dos dedos para mover el mapa",
};

// Mapas en teléfono: un dedo desplaza la página y el mapa se mueve con dos (gestos cooperativos de MapLibre)
export const mapTouchOptions = () => (mqPhone.matches ? { cooperativeGestures: true } : {});

export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

export function toast(msg, ms = 3200) {
  const t = $("#toast");
  t.textContent = msg;
  t.hidden = false;
  clearTimeout(t._tm);
  t._tm = setTimeout(() => (t.hidden = true), ms);
}

// Nombre científico: binomio en cursiva; marcadores infraespecíficos en redonda. El signo «×»
// (híbrido, Código Internacional de Nomenclatura) lleva una nota: delante del género = híbrido
// entre dos géneros (notogénero); delante del epíteto = híbrido entre dos especies (notoespecie).
export const HIBRIDO_TXT = {
  g: "Híbrido entre dos géneros: el signo «×» delante del género indica un notogénero.",
  s: "Híbrido entre dos especies: el signo «×» delante del epíteto indica una notoespecie.",
};
// Nombre científico con su autor (autor según la WCVP; vacío si no lo hay)
export const sciAuth = (name, author) => `${sciName(name)}${author ? ` <span class="auth">${esc(author)}</span>` : ""}`;

export function sciName(name) {
  const parts = String(name).split(" ");
  return parts.map((p, i) => {
    if (p === "×") return `<abbr class="hib" title="${esc(i === 0 ? HIBRIDO_TXT.g : HIBRIDO_TXT.s)}">×</abbr>`;
    return /^(subsp\.|var\.|f\.|x)$/.test(p) ? esc(p) : `<i>${esc(p)}</i>`;
  }).join(" ");
}

/** Aviso cuando algo no se pudo cargar: casi siempre es la conexión. Abierta como archivo local, dice cómo servirla. */
export function errorCarga(err) {
  console.error(err);
  const local = location.protocol === "file:";
  const red = !navigator.onLine || /fetch|No se pudo cargar|NetworkError|Load failed/i.test(err?.message || "");   // los demás son fallos del programa
  return `<div class="alert" role="alert"><strong>${local || red ? "No se pudieron cargar los datos." : "Esta página no se pudo mostrar."}</strong><p>${local ? "Abre el explorador desde un servidor web, no como un archivo suelto." : red ? "Comprueba tu conexión a internet y vuelve a intentarlo." : "Algo ha fallado al mostrar esta página. Prueba a cargarla otra vez."}</p>${local ? "" : `<button type="button" class="btn-primary" onclick="location.reload()">Reintentar</button>`}</div>`;
}

export function consBadge(code, scheme) {
  const c = CONS[code] || CONS.NE;
  return `<span class="cons-badge" style="background:${c.color};color:${consInk(code)}" title="${esc(scheme)}: ${esc(c.label)}">${esc(code)}</span>`;
}

// Categorías de una especie, cada una con el nombre de su lista: una sigla sola no dice de cuál es
export const consPills = (sp) => [[sp.lr, "Libro Rojo", refName("libroRojo")], [sp.iu, "UICN", refName("iucn")]]
  .filter(([c]) => c !== "NE").map(([c, l, lista]) => `<span class="pill-c">${l} ${consBadge(c, lista)}</span>`).join("");

// Respaldo de la presencia en Venezuela (config.js → RESPALDO_NIVELES): explicación desplegable de los
// niveles para los selectores del catálogo y del mapa, y distintivo de los niveles con aviso.
export function respaldoAyuda(niveles) {
  return `<details class="facet-help"><summary>¿Qué significa cada nivel?</summary><dl>${niveles
    .map(([n, d]) => `<dt>${n}. ${esc(d.label)}</dt><dd>${esc(d.explica)}</dd>`).join("")}</dl>
    <p>El nivel resume las fuentes de cada especie, que la ficha muestra por separado.</p></details>`;
}
// Estatus biogeográfico (config.js → BIO_ESTATUS) y sus subcategorías (INVASORAS): opciones de store.js → estatusOpciones
export function estatusAyuda(opciones) {
  return `<details class="facet-help"><summary>¿Qué significa cada estatus?</summary><dl>${opciones
    .map(([v, l, sub]) => `<dt${sub ? ' class="sub"' : ""}>${esc(l)}</dt><dd${sub ? ' class="sub"' : ""}>${esc(sub ? INVASORAS[v.split(".")[1]].explica : BIO_ESTATUS[v].explica)}</dd>`).join("")}</dl>
    <p>El estatus dice de dónde viene la planta. Si su presencia en Venezuela está bien documentada o en duda lo dice el «Respaldo de la presencia».</p></details>`;
}
/** Aviso de las especies cuestionadas que cumplen los filtros: cuántas quedan fuera del total y cómo verlas. */
export function notaSinContar(n, href) {
  if (!n) return "";
  return n === 1
    ? `No se cuenta 1 especie cuya presencia en Venezuela cuestiona la bibliografía. <a href="${esc(href)}">Verla</a>`
    : `No se cuentan ${fmt(n)} especies cuya presencia en Venezuela cuestiona la bibliografía. <a href="${esc(href)}">Verlas</a>`;
}
export function respaldoPill(n, larga = false) {
  const d = RESPALDO_NIVELES[n];
  if (!d?.aviso) return "";
  return `<span class="pill ${d.aviso.cls}" title="${esc(d.explica)}">${esc(larga ? d.label : d.aviso.short)}</span>`;
}

export function evBadge(def, extra = "", title = "") {
  const t = title || `${def.label} — ${def.desc || ""}`;
  return `<span class="ev-badge${def.audit || def.inferred ? " ev-audit" : ""}" style="--c:${def.color}" title="${esc(t)}"><i></i>${esc(def.short)}${extra ? `<b>${esc(extra)}</b>` : ""}</span>`;
}

/** Barras horizontales. rows: [{label, value, color, key, sub}] */
export function barList(rows, { total = null, clickable = false, active = null, max = null, check = false } = {}) {
  const mx = max ?? Math.max(1, ...rows.map((r) => r.value));
  return `<ul class="bars${clickable ? " clickable" : ""}${check ? " checks" : ""}">${rows.map((r) => {
    const w = Math.max(0.5, (r.value / mx) * 100);
    const on = active && active.has(r.key);
    return `<li${clickable ? ` data-key="${esc(r.key)}" role="button" tabindex="0" aria-pressed="${on ? "true" : "false"}"` : ""} class="${on ? "on" : ""}">
      <div class="bar-label">${check ? `<span class="chk-box" aria-hidden="true">${on ? "✓" : ""}</span>` : ""}<span class="sw" style="background:${r.color || "#97bd3d"}"></span>${r.labelHtml || esc(r.label)}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${w}%;background:${r.color || "#97bd3d"}"></div></div>
      <div class="bar-val">${fmt(r.value)}${r.unit ? ` <span class="bar-unit">${esc(r.unit)}</span>` : ""}${total ? `<small>${pct(r.value, total)}</small>` : ""}${r.sub ? `<small>${r.sub}</small>` : ""}</div>
      ${r.extra ? `<div class="bar-extra">${r.extra}</div>` : ""}
    </li>`;
  }).join("")}</ul>`;
}

/** Barra apilada 100 % (estatus, conservación). */
export function stackBar(rows) {
  const tot = rows.reduce((a, r) => a + r.value, 0) || 1;
  return `<div class="stack">${rows.filter((r) => r.value > 0).map((r) =>
    `<span style="width:${(r.value / tot) * 100}%;background:${r.color}" title="${esc(r.label)}: ${fmt(r.value)} (${pct(r.value, tot)})"></span>`).join("")}</div>
  <ul class="stack-legend">${rows.map((r) => `<li><span class="sw" style="background:${r.color}"></span>${esc(r.label)} <b>${fmt(r.value)}</b></li>`).join("")}</ul>`;
}

export function widget(title, body, { info = "", id = "", tools = "" } = {}) {
  return `<section class="widget"${id ? ` id="${id}"` : ""}>
    <header><h3>${esc(title)}</h3><div class="w-tools">${tools}${info ? `<button class="info-btn" type="button" data-info="${esc(info)}" aria-label="Información">i</button>` : ""}</div></header>
    <div class="w-body">${body}</div></section>`;
}

/** Sección plegada del panel: se abre al pulsar su título. «data-fold» conserva si está abierta al repintar. */
export function fold(id, title, body, { open = false, sub = "" } = {}) {
  return `<details class="widget fold" data-fold="${esc(id)}"${open ? " open" : ""}><summary><h3>${esc(title)}</h3>${sub ? `<span class="fold-sub">${esc(sub)}</span>` : ""}</summary><div class="w-body">${body}</div></details>`;
}

export function pager(page, pages) {
  if (pages <= 1) return "";
  const btn = (p, l, dis = false) => `<button type="button" data-page="${p}" ${dis ? "disabled" : ""}>${l}</button>`;
  return `<div class="pager">${btn(page - 1, "‹ Anterior", page <= 1)}<span>Página ${fmt(page)} de ${fmt(pages)}</span>${btn(page + 1, "Siguiente ›", page >= pages)}</div>`;
}

export function downloadCSV(filename, header, rows) {
  // Celdas que empiezan por = + - @ (o tabulador / retorno) se anteponen con «'» para que una hoja de
  // cálculo no las ejecute como fórmula; los números no se tocan (auditoría H1, 2026-12-12).
  const q = (v) => {
    let s = String(v ?? "");
    if (typeof v !== "number" && /^[=+\-@\t\r]/.test(s)) s = "'" + s;
    return /[",;\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const csv = "﻿" + [header, ...rows].map((r) => r.map(q).join(",")).join("\n");
  descargar(filename, new Blob([csv], { type: "text/csv;charset=utf-8" }));
}

/** Libro de Excel (xlsx.js) con las hojas ya preparadas. */
export async function downloadXLSX(filename, hojas, meta) {
  const [JSZip, { comprimirLibro }] = await Promise.all([loadVendor("jszip"), import("./xlsx.js")]);
  descargar(filename, await comprimirLibro(JSZip, hojas, meta));
}

function descargar(filename, blob) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
}

export function slug(s) {
  return String(s).normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/gi, "_").toLowerCase();
}

// Popover de información (botones "i" estilo GFW)
export function bindInfo(root) {
  root.addEventListener("click", (e) => {
    const b = e.target.closest(".info-btn");
    if (!b) return;
    e.stopPropagation();
    $$(".info-pop").forEach((p) => p.remove());
    const pop = h(`<div class="info-pop" role="dialog">${esc(b.dataset.info)}</div>`);
    document.body.appendChild(pop);
    const r = b.getBoundingClientRect();
    const left = Math.min(window.innerWidth - 300, Math.max(8, r.left - 140));
    pop.style.left = `${left}px`;
    pop.style.top = `${r.bottom + 8 + window.scrollY}px`;
    const close = () => { pop.remove(); document.removeEventListener("click", close); };
    setTimeout(() => document.addEventListener("click", close), 0);
  });
}

export const ICONS = {
  leaf: '<svg viewBox="0 0 24 24"><path d="M5 19c0-8 5-14 15-15-1 10-7 15-15 15zm0 0l7-7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
  eco: '<svg viewBox="0 0 24 24"><path d="M12 3l5 8h-3l4 6H6l4-6H7z M12 17v4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>',
  shield: '<svg viewBox="0 0 24 24"><path d="M12 3l7 3v6c0 4-3 7-7 9-4-2-7-5-7-9V6z" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>',
  water: '<svg viewBox="0 0 24 24"><path d="M12 3c4 5 6 8 6 11a6 6 0 0 1-12 0c0-3 2-6 6-11z" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>',
  book: '<svg viewBox="0 0 24 24"><path d="M4 5c3-1 6-1 8 1 2-2 5-2 8-1v14c-3-1-6-1-8 1-2-2-5-2-8-1z M12 6v14" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>',
  polygon: '<svg viewBox="0 0 24 24"><path d="M5 7l7-4 7 5-2 10H7z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><circle cx="5" cy="7" r="1.6" fill="currentColor"/><circle cx="12" cy="3" r="1.6" fill="currentColor"/><circle cx="19" cy="8" r="1.6" fill="currentColor"/><circle cx="17" cy="18" r="1.6" fill="currentColor"/><circle cx="7" cy="18" r="1.6" fill="currentColor"/></svg>',
  grid: '<svg viewBox="0 0 24 24"><path d="M4 4h16v16H4z M4 9.3h16 M4 14.6h16 M9.3 4v16 M14.6 4v16" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M9.3 9.3h5.3v5.3H9.3z" fill="currentColor"/></svg>',
  upload: '<svg viewBox="0 0 24 24"><path d="M12 16V4m-5 5l5-5 5 5M5 20h14" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
  filter: '<svg viewBox="0 0 24 24"><path d="M4 5h16l-6 7v6l-4 2v-8z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>',
  layers: '<svg viewBox="0 0 24 24"><path d="M12 4l9 5-9 5-9-5z M3 14l9 5 9-5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>',
  close: '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
  mountain: '<svg viewBox="0 0 24 24"><path d="M2 20l7-12 4 6 3-4 6 10z M8.2 9.4l1.6 2.2 1.4-1.2" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>',
  basemap: '<svg viewBox="0 0 24 24"><path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z M9 4v14 M15 6v14" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>',
  download: '<svg viewBox="0 0 24 24"><path d="M12 4v11m-5-5l5 5 5-5M5 20h14" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
};
