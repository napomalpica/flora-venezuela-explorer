// =============================================================================
// paginas_buscadores.mjs
// -----------------------------------------------------------------------------
// Páginas sencillas para que los buscadores encuentren las especies. El explorador
// usa direcciones con «#», que los buscadores no indexan por separado; estas páginas
// tienen dirección propia, llevan los datos principales escritos y enlazan a la ficha.
//
//   docs/plantas/index.html                 familias y géneros
//   docs/plantas/genero/<genero>.html       todas las especies del género que cuentan en los totales
//   docs/plantas/especie/<nombre>.html      solo las endémicas o amenazadas (Libro Rojo o UICN)
//   docs/sitemap.xml, docs/robots.txt
//
// No hay una página por especie porque Cloudflare Pages admite 20.000 archivos en el plan
// gratuito (MAX_ARCHIVOS lo vigila). Las especies cuestionadas por la bibliografía, que no
// cuentan en los totales, solo tienen su ficha en el explorador.
//
// Usa los módulos de la web (config.js, store.js): los nombres, las citas y lo que cuenta como
// presencia en un estado son los mismos que en la ficha. No añade ni interpreta ningún dato.
//
// Uso:  node scripts/paginas_buscadores.mjs               escribe las páginas
//       node scripts/paginas_buscadores.mjs --comprobar   sale con código 1 si no coinciden con los datos
// =============================================================================
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const DOCS = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "docs");
const EXP = path.join(DOCS, "explorador");
const MAX_ARCHIVOS = 20000;   // límite de Cloudflare Pages, plan gratuito (developers.cloudflare.com/pages/platform/limits)
const COMPROBAR = process.argv.includes("--comprobar");

globalThis.window = globalThis;
globalThis.fetch = async (url) => {
  const p = path.resolve(EXP, decodeURI(url));
  if (!fs.existsSync(p)) return { ok: false, status: 404, json: async () => null };
  return { ok: true, status: 200, json: async () => JSON.parse(fs.readFileSync(p, "utf8")) };
};
const imp = (f) => import(pathToFileURL(path.join(EXP, "js", f)).href);
const { CONS, STATES, STATE_LIST_KEYS, COUNTED_KEYS, EVIDENCE_BY_KEY, ESTATUS_CULTIVADA, RESPALDO_NIVELES, CUESTIONADA_POWO, CUESTIONADA_DOCUMENTADA, REGISTRO_DUDOSO,
  PROYECTO, pieLicencias, pieCita, ESEQUIBO, cuentaComoPresencia, refCite, refIn, refName, notaPosterior } = await imp("config.js");
const { DB, initCore, getRespaldo, getObras, taxonHref } = await imp("store.js");
const { obraDocumentaEstado } = await imp("analisis.js");
await initCore();
const RESP = (await getRespaldo()).species;
function leerDatos(archivo) {
  const d = JSON.parse(fs.readFileSync(path.join(EXP, "data", archivo), "utf8"));
  if (d.meta.flora_hash === DB.meta.flora_hash) return d;
  console.error(`[ERROR] ${archivo} es de otra versión de flora.json: ejecuta antes build_explorador_data.py`);
  process.exit(1);
}
const EV = leerDatos("evidencia.json").species;
const OBRAS = await getObras();
const VERN = leerDatos("nombres_comunes.json");

// --- Utilidades --------------------------------------------------------------
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const fmt = (n) => String(n).replace(/\B(?=(\d{3})+$)/g, ".");   // sin toLocaleString: su resultado cambia con la versión de Node
const slug = (s) => s.replace(/×/g, " x ").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const sci = (n) => n.split(" ").map((p) => (/^(×|sect\.|subsp\.|var\.|f\.)$/.test(p) ? p : `<i>${esc(p)}</i>`)).join(" ");
const cap = (f) => f.charAt(0) + f.slice(1).toLowerCase();
const plural = (n, uno, varios) => `${fmt(n)} ${n === 1 ? uno : varios}`;
const porNombre = (a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0);
const lista = (codigos) => codigos.map((c) => STATES[c] || c).sort((a, b) => a.localeCompare(b, "es")).map(esc).join(", ");

const enPropia = (sp) => sp.cuenta && (sp.endemic || sp.lrThreat || sp.iuThreat);
const urlGenero = (g) => `/plantas/genero/${slug(g)}`;
const urlEspecie = (sp) => (enPropia(sp) ? `/plantas/especie/${slug(sp.name)}` : `${urlGenero(sp.genus)}#${slug(sp.name)}`);
const urlFicha = (sp) => `/explorador/${taxonHref(sp)}`;

// Estados de la ficha (una obra que no dice en cuál de sus estados está la planta no da ninguno): presencia y, aparte, solo planta cultivada (config.js → cuentaComoPresencia)
function estados(sp) {
  const E = EV[String(sp.id)] || {};
  const porEstado = new Map();
  const pon = (st, k) => (porEstado.get(st) || porEstado.set(st, new Set()).get(st)).add(k);
  for (const k of STATE_LIST_KEYS) for (const st of E[k] || []) pon(st, k);
  for (const k of COUNTED_KEYS) for (const st of Object.keys(E[k] || {})) pon(st, k);
  for (const [o, sts] of E.reg || []) for (const st of sts) if (obraDocumentaEstado(o, OBRAS.get(o), { raw: { species: EV } }, st, sp.id)) pon(st, "reg");
  const pres = [], cult = [];
  for (const [st, ks] of porEstado) {
    if ([...ks].some(cuentaComoPresencia)) pres.push(st);
    else if ([...ks].some((k) => EVIDENCE_BY_KEY[k]?.cultivated)) cult.push(st);
  }
  return { pres, cult };
}
const estatus = (sp) => (DB.meta.cultivada_catalogo?.[sp.powoId] && ESTATUS_CULTIVADA[sp.bio]) || DB.meta.bio_statuses[sp.bio];
const nombresComunes = (sp) => [
  ...(VERN.species[String(sp.id)] || []).map(([oid, pag, , noms]) => `${esc(noms.join(", "))} (${oid === "etiquetas" ? "etiquetas de herbario" : `${esc(VERN.meta.fuentes[oid]?.cita || oid)}, p. ${esc(pag)}`})`),
  ...(sp.vern ? [`${esc(sp.vern)} (${esc(refIn("iucn"))})`] : []),
];
const categorias = (sp) => [
  ...(sp.lr !== "NE" ? [`${esc(CONS[sp.lr]?.label || sp.lr)} (${esc(sp.lr)}) en el Libro Rojo de la Flora Venezolana (${esc(refIn("libroRojo"))})`] : []),
  ...(sp.iu !== "NE" ? [`${esc(CONS[sp.iu]?.label || sp.iu)} (${esc(sp.iu)}) según la UICN (${esc(refIn("iucn"))})`] : []),
];
const altitud = (sp) => {
  const [a, b] = [sp.altMin, sp.altMax];
  if (a == null && b == null) return "";
  if (a == null) return `hasta ${fmt(b)} m`;
  if (b == null) return `desde ${fmt(a)} m`;
  return a === b ? `${fmt(a)} m` : `${fmt(a)}–${fmt(b)} m`;
};
function avisos(sp) {
  const N = RESPALDO_NIVELES[sp.resp];
  if (N?.aviso) return `${N.aviso.titulo || N.label}. ${N.aviso.nota}`;
  // El texto depende del nivel, como en la ficha (taxon.js → cuestionadaBlock): «POWO sí la registra» solo vale en el 1
  const R = RESP[String(sp.id)];
  if (!R?.q) return "";
  const soloDuda = R.q.every((a) => a[0] === "dudosa");
  const T = (R.n ?? 1) === 1 ? CUESTIONADA_POWO : R.n === 3 && soloDuda ? REGISTRO_DUDOSO : CUESTIONADA_DOCUMENTADA;
  return `${T.titulo}. ${T.nota}`;
}
const textoEstados = (sp) => {
  const { pres, cult } = estados(sp);
  return { con: pres.length ? lista(pres) : "Ninguna fuente dice en qué estado.", cult: cult.length ? lista(cult) : "", n: pres.length };
};
const sinonimos = (sp) => [...new Set(sp.synonyms.map((s) => `${sci(s.name)}${s.author ? ` ${esc(s.author)}` : ""}`))].sort();

// --- Plantilla ---------------------------------------------------------------
const MARCA = `<svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 3c6 5 9 10 9 15a9 9 0 0 1-18 0c0-5 3-10 9-15z" fill="#97bd3d"/><path d="M16 9v19M16 17l-4-3M16 21l5-4" stroke="#fff" stroke-width="1.8" fill="none" stroke-linecap="round"/></svg>`;
function pagina({ url, titulo, descripcion, migas, cuerpo, taxon }) {
  const json = taxon ? `\n<script type="application/ld+json">${JSON.stringify({ "@context": "https://schema.org", "@type": "Taxon", ...taxon }).replace(/</g, "\\u003c")}</script>` : "";
  return `<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(titulo)} · Flora de Venezuela</title>
<meta name="description" content="${esc(descripcion)}">
<link rel="canonical" href="${PROYECTO.sitio}${url}">
<meta property="og:title" content="${esc(titulo)}">
<meta property="og:description" content="${esc(descripcion)}">
<meta property="og:url" content="${PROYECTO.sitio}${url}">
<meta property="og:locale" content="es_VE">
<link href="https://fonts.googleapis.com/css2?family=Fira+Sans:ital,wght@0,400;0,500;0,600;1,400;1,500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/plantas/plantas.css">${json}
</head>
<body>
<header><a class="marca" href="/explorador/">${MARCA}<strong>Flora de Venezuela</strong></a><a href="/explorador/#/mapa">Mapa</a><a href="/explorador/#/especies">Especies</a></header>
<main>
<nav class="migas" aria-label="Clasificación">${migas}</nav>
${cuerpo}
</main>
<footer><p>${esc(ESEQUIBO.nota)}</p><p>Datos y fuentes: <a href="/explorador/#/fuentes">Fuentes y método</a>.</p>${pieCita()}${pieLicencias("/explorador/")}</footer>
</body>
</html>
`;
}
const dl = (filas) => `<dl>${filas.filter(([, v]) => v).map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("\n")}</dl>`;

function paginaEspecie(sp) {
  const st = textoEstados(sp), alt = altitud(sp), aviso = avisos(sp), est = estatus(sp);
  const cons = categorias(sp), sin = sinonimos(sp);
  const desc = `${sp.name}${sp.author ? ` ${sp.author}` : ""}, familia ${cap(sp.family)}. ${est}.${st.n ? ` Registrada en ${plural(st.n, "estado", "estados")}.` : ""}${sp.lrThreat ? ` ${CONS[sp.lr].label} en el Libro Rojo de la Flora Venezolana.` : ""}`;
  return pagina({
    url: urlEspecie(sp), titulo: `${sp.name}${sp.endemic ? ", planta endémica de Venezuela" : " en Venezuela"}`, descripcion: desc,
    migas: `<a href="/plantas/">Plantas</a> › <a href="/plantas/#${slug(sp.family)}">${cap(sp.family)}</a> › <a href="${urlGenero(sp.genus)}">${sci(sp.genus)}</a>`,
    taxon: { name: sp.name, taxonRank: "species", parentTaxon: { "@type": "Taxon", name: sp.genus, taxonRank: "genus" }, ...(sp.powoId && !sp.posterior ? { sameAs: `https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:${sp.powoId}` } : {}) },
    cuerpo: `<h1>${sci(sp.name)} <span class="autor">${esc(sp.author)}</span></h1>
${aviso ? `<p class="aviso">${esc(aviso)}</p>` : ""}
${dl([
    ["Estatus", esc(est)],
    ["Estados con registro", st.con],
    ["Solo cultivada en", st.cult],
    ["Altitud", alt],
    ["Conservación", cons.join("<br>")],
    ["Nombres comunes", nombresComunes(sp).join("<br>")],
    ["Sinónimos", sin.join("; ")],
    ["Familia", esc(cap(sp.family))],
  ])}
<p><a class="boton" href="${urlFicha(sp)}">Ver la ficha completa y el mapa</a></p>
<p class="nota">La ficha dice de qué fuente sale cada dato. ${sp.posterior ? esc(notaPosterior(sp.posterior, DB.meta.nombres_posteriores.wcvp_fecha)) : `Nombre aceptado y autor según la ${esc(refName("wcvp"))}.`}</p>`,
  });
}

function paginaGenero(g, spp) {
  const fam = spp[0].family, end = spp.filter((s) => s.endemic).length, ame = spp.filter((s) => s.lrThreat).length;
  const resumen = `${plural(spp.length, "especie", "especies")} en Venezuela${end ? `, ${plural(end, "endémica", "endémicas")}` : ""}${ame ? `, ${plural(ame, "amenazada", "amenazadas")} según el Libro Rojo` : ""}`;
  const item = (sp) => {
    const st = textoEstados(sp), alt = altitud(sp), aviso = avisos(sp), nc = nombresComunes(sp), sin = sinonimos(sp), cons = categorias(sp);
    return `<li id="${slug(sp.name)}"><h2><a href="${enPropia(sp) ? urlEspecie(sp) : urlFicha(sp)}">${sci(sp.name)}</a> <span class="autor">${esc(sp.author)}</span></h2>
<p>${esc(estatus(sp))}. ${st.n ? `Estados: ${st.con}.` : st.con}${st.cult ? ` Solo cultivada en: ${st.cult}.` : ""}${alt ? ` Altitud: ${alt}.` : ""}</p>${cons.length ? `\n<p>${cons.join("; ")}.</p>` : ""}${nc.length ? `\n<p>Nombres comunes: ${nc.join("; ")}.</p>` : ""}${sin.length ? `\n<p class="sin">Sinónimos: ${sin.join("; ")}.</p>` : ""}${aviso ? `\n<p class="aviso">${esc(aviso)}</p>` : ""}</li>`.replace(/\.\.<\/p>/g, ".</p>");   // «Schult..» al cerrar la frase
  };
  return pagina({
    url: urlGenero(g), titulo: `${g} en Venezuela: ${plural(spp.length, "especie", "especies")}`,
    descripcion: `Género ${g} (${cap(fam)}): ${resumen}. Estatus, estados donde se ha registrado, altitud y conservación, con sus fuentes.`,
    migas: `<a href="/plantas/">Plantas</a> › <a href="/plantas/#${slug(fam)}">${cap(fam)}</a>`,
    taxon: { name: g, taxonRank: "genus", parentTaxon: { "@type": "Taxon", name: cap(fam), taxonRank: "family" } },
    cuerpo: `<h1>${sci(g)}</h1>
<p>Familia ${esc(cap(fam))}. ${resumen}.</p>
<p><a class="boton" href="/explorador/#/especies?genus=${encodeURIComponent(g)}">Ver el género en el explorador</a></p>
<ul class="especies">
${spp.map(item).join("\n")}
</ul>
<p class="nota">Nombres aceptados y autores según la ${esc(refName("wcvp"))}. La ficha de cada especie dice de qué fuente sale cada dato.</p>`,
  });
}

function paginaIndice(generos) {
  const familias = new Map();
  for (const [g, spp] of generos) (familias.get(spp[0].family) || familias.set(spp[0].family, []).get(spp[0].family)).push([g, spp.length]);
  const fams = [...familias].sort((a, b) => (a[0] < b[0] ? -1 : 1));
  return pagina({
    url: "/plantas/", titulo: "Plantas vasculares de Venezuela por familia y género",
    descripcion: `${fmt(DB.species.length)} especies de plantas vasculares registradas en Venezuela, en ${fmt(fams.length)} familias y ${fmt(generos.length)} géneros.`,
    migas: `<a href="/explorador/">Explorador</a>`,
    cuerpo: `<h1>Plantas vasculares de Venezuela</h1>
<p>${fmt(DB.species.length)} especies, en ${fmt(fams.length)} familias y ${fmt(generos.length)} géneros. Entre paréntesis, las especies de cada género.</p>
<p><a class="boton" href="/explorador/">Abrir el explorador</a></p>
${fams.map(([f, gs]) => `<section id="${slug(f)}"><h2>${esc(cap(f))}</h2><p>${gs.map(([g, n]) => `<a href="${urlGenero(g)}">${sci(g)}</a> (${n})`).join(", ")}</p></section>`).join("\n")}`,
  });
}

const CSS = `:root{--verde:#97bd3d;--verde-d:#4f7414;--tinta:#333;--gris:#666;--linea:#e5e5df}
*{box-sizing:border-box}
body{margin:0;font:16px/1.55 "Fira Sans",-apple-system,"Segoe UI",Roboto,Arial,sans-serif;color:var(--tinta);background:#f7f7f4}
a{color:var(--verde-d)}
header{display:flex;flex-wrap:wrap;gap:8px 24px;align-items:center;padding:10px 20px;background:#fff;border-bottom:1px solid var(--linea)}
header a{text-decoration:none;color:var(--tinta)}
.marca{display:flex;gap:8px;align-items:center}
.marca svg{width:26px;height:26px}
main,footer{max-width:820px;margin:0 auto;padding:20px}
.migas,.nota,.sin,footer{font-size:14px;color:var(--gris)}
h1{font-size:30px;font-weight:500;line-height:1.25;margin:12px 0}
h2{font-size:19px;font-weight:500;margin:0 0 4px}
.autor{font-size:.7em;font-weight:400;color:var(--gris)}
dl{display:grid;grid-template-columns:170px 1fr;gap:10px 16px;background:#fff;border:1px solid var(--linea);border-radius:4px;padding:16px}
dt{color:var(--gris)}
dd{margin:0;overflow-wrap:anywhere}
.boton{display:inline-block;background:var(--verde);color:#222;font-weight:600;text-decoration:none;padding:10px 18px;border-radius:4px}
.aviso{background:#fdf3df;border-left:3px solid #d9a21b;padding:8px 12px}
.especies{list-style:none;padding:0}
.especies li{background:#fff;border:1px solid var(--linea);border-radius:4px;padding:12px 16px;margin:0 0 10px}
.especies p{margin:4px 0;overflow-wrap:anywhere}
section{margin:22px 0}
@media (max-width:560px){dl{grid-template-columns:1fr;gap:2px}dd{margin-bottom:10px}}
`;

// --- Generación --------------------------------------------------------------
const generos = [...DB.genera].map(([g, l]) => [g, [...l].sort(porNombre)]).sort((a, b) => (a[0] < b[0] ? -1 : 1));
const propias = DB.species.filter(enPropia).sort(porNombre);
const salida = new Map();   // ruta relativa a docs/ → contenido
const pon = (ruta, texto) => {
  if (salida.has(ruta)) throw new Error(`Dos páginas con la misma dirección: ${ruta}`);
  salida.set(ruta, texto);
};
pon("plantas/plantas.css", CSS);
pon("plantas/index.html", paginaIndice(generos));
for (const [g, spp] of generos) pon(`plantas/genero/${slug(g)}.html`, paginaGenero(g, spp));
for (const sp of propias) pon(`plantas/especie/${slug(sp.name)}.html`, paginaEspecie(sp));
const urls = ["/explorador/", "/plantas/", ...generos.map(([g]) => urlGenero(g)), ...propias.map(urlEspecie)];
pon("sitemap.xml", `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.map((u) => `<url><loc>${PROYECTO.sitio}${u}</loc></url>`).join("\n")}\n</urlset>\n`);
pon("robots.txt", `User-agent: *\nAllow: /\n\nSitemap: ${PROYECTO.sitio}/sitemap.xml\n`);

const recorrer = (d) => (fs.existsSync(d) ? fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? recorrer(path.join(d, e.name)) : [path.join(d, e.name)])) : []);
const rel = (p) => path.relative(DOCS, p).split(path.sep).join("/");
const sobran = recorrer(path.join(DOCS, "plantas")).map(rel).filter((r) => !salida.has(r));
const leer = (r) => { try { return fs.readFileSync(path.join(DOCS, r), "utf8").replace(/\r\n/g, "\n"); } catch { return null; } };
const cambian = [...salida].filter(([r, t]) => leer(r) !== t).map(([r]) => r);
const total = recorrer(DOCS).map(rel).filter((r) => !sobran.includes(r) && !salida.has(r)).length + salida.size;

let codigo = 0;
if (COMPROBAR) {
  if (cambian.length || sobran.length) {
    console.log(`  FALLA páginas para buscadores: ${cambian.length} no coinciden con los datos y ${sobran.length} sobran (p. ej. ${[...cambian, ...sobran].slice(0, 3).join(", ")}). Ejecuta: node scripts/paginas_buscadores.mjs`);
    codigo = 1;
  } else console.log(`  OK   páginas para buscadores: ${salida.size} archivos coinciden con los datos`);
} else {
  for (const d of ["genero", "especie"]) fs.mkdirSync(path.join(DOCS, "plantas", d), { recursive: true });
  for (const r of cambian) fs.writeFileSync(path.join(DOCS, r), salida.get(r));
  for (const r of sobran) fs.unlinkSync(path.join(DOCS, r));
  console.log(`   docs/plantas/: ${generos.length} géneros y ${propias.length} especies con página propia; ${cambian.length} archivos escritos, ${sobran.length} retirados`);
}
console.log(`  ${total > MAX_ARCHIVOS ? "FALLA" : "OK  "} archivos publicados en docs/: ${total} de ${MAX_ARCHIVOS}`);
if (total > MAX_ARCHIVOS) codigo = 1;
process.exit(codigo);
