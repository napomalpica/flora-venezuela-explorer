// =============================================================================
// Libro de Excel de una zona o de un estudio, para que lo entienda un estudiante (petición del autor, 2026-12-31).
//   1 «Plantas»    una fila por planta; la columna «¿Está en la zona?» dice si está registrada o solo es posible
//   2 «Cómo leer»  qué significa cada valor, cada columna y cada abreviatura, con un ejemplo de la propia lista
//   3 «Estudios»   la referencia completa de las obras citadas
// No interpreta datos: la clase de cada planta es presenceClass (evidence.js), la misma del panel. Los textos de
// las clases y de las fuentes están en config.js (CLASES_EXCEL, FUENTE_EXPLICADA). Sin DOM: se prueba con R26.
// =============================================================================
import { DB, estatusDe, vernPrincipal, taxonHref } from "./store.js";
import { evidenceDef, orderedKeys, presenceClass } from "./evidence.js";
import { BIO_ESTATUS, CONS, CONS_ORDER, COUNTED_KEYS, WORK_KEYS, CLASES_EXCEL, FUENTE_EXPLICADA, NOMBRE_LLANO, RESPALDO_NIVELES, PROYECTO, ESTATUS_SIN_CONFIRMAR, STATES,
  consLabel, citaVersion, fechaConsulta, refName } from "./config.js";

const VERDE = "#2f4d16", GRIS = "#f1f1ea";
const GRUPO = { planta: "#2f4d16", zona: "#8a4b12", fuente: "#2b5580", mas: "#5c5c54" };
const miles = (n) => String(n).replace(/\B(?=(\d{3})+$)/g, ".");
const url = (sp) => `${PROYECTO.sitio}/explorador/${taxonHref(sp)}`;

/** Clase de una planta en la lista: clave de CLASES_EXCEL. */
export function claseEnZona(sp, r, tipo) {
  if (!sp.cuenta) return "cuestionada";
  if (tipo === "pais") return sp.bio === 3 ? "cultivada" : "registrada";   // a escala nacional toda fuente la da en el país
  return { area: "registrada", potencial: "posible", cultivada: "cultivada" }[presenceClass(r)] || "dudosa";
}
function motivo(clase, r, tipo) {
  const M = CLASES_EXCEL[clase].motivo;
  return clase !== "registrada" ? M : tipo === "pais" ? M.pais : COUNTED_KEYS.some((k) => r.keys.has(k)) ? M.coordenadas : M.citada;
}

// Columnas que comparten la lista de una zona y la de un estudio
const PLANTA = [
  { t: "Nombre científico", w: 32, g: "planta", d: `Nombre aceptado hoy para la planta, según la lista mundial de Kew (WCVP). Tiene dos partes: el género y la especie.`, v: ({ sp }) => ({ v: sp.name, estilo: { cursiva: true } }) },
  { t: "Autor del nombre", w: 30, g: "planta", d: "Botánico que publicó el nombre, abreviado como se acostumbra en botánica. Entre paréntesis, quien lo publicó antes en otro género.", v: ({ sp }) => sp.author },
  { t: "Nombre común", w: 20, g: "planta", d: "El nombre común que dan más fuentes. Vacío si ninguna lo da. Un mismo nombre puede usarse para plantas distintas.", v: ({ sp }) => vernPrincipal(sp) },
  { t: "Familia", w: 18, g: "planta", d: "Grupo de géneros emparentados al que pertenece la planta.", v: ({ sp }) => sp.family.charAt(0) + sp.family.slice(1).toLowerCase() },
];
const DESPUES = [
  { t: "¿Nativa o introducida?", w: 30, g: "planta", d: "De dónde viene la planta. Los valores se explican más abajo.", v: ({ sp }) => estatusDe(sp) },
  { t: "Amenaza en Venezuela (Libro Rojo)", w: 25, g: "planta", d: () => `Riesgo de extinción en el país, según el ${refName("libroRojo")}. Las letras se explican más abajo.`, v: ({ sp }) => consLabel(sp.lr) },
  { t: "Amenaza en el mundo (UICN)", w: 25, g: "planta", d: "Riesgo de extinción de la planta en todo el mundo, según la Lista Roja de la UICN. Puede no coincidir con el de Venezuela.", v: ({ sp }) => consLabel(sp.iu) },
];
const FINAL = [
  { t: "Ficha en la web", w: 15, g: "mas", d: "Enlace a la ficha de la planta, que dice de qué fuente sale cada dato.", v: ({ sp }) => ({ v: "Ver la ficha", enlace: url(sp) }) },
  { t: "Código POWO", w: 14, g: "mas", d: "Código de la planta en Plants of the World Online (Kew). Sirve para unir esta tabla con otras.", v: ({ sp }) => sp.powoId },
];

const tituloFuente = (k) => (NOMBRE_LLANO[k] || evidenceDef(k).label).replace("dentro del polígono", "dentro de la zona");
function columnaFuente(k, obras, tipo) {
  const base = FUENTE_EXPLICADA[k] || `La planta figura para Venezuela en esta fuente: ${evidenceDef(k).label}.`;
  if (COUNTED_KEYS.includes(k)) return { t: tituloFuente(k), w: 18, g: "fuente", d: `${base} El número dice cuántos ejemplares hay.`, v: ({ r }) => (r.keys.has(k) ? r.n[k] || 1 : "") };
  if (WORK_KEYS.includes(k)) return { t: tituloFuente(k), w: 34, g: "fuente", d: `${base} La celda dice qué obras son; su referencia completa está en la hoja «Estudios».`, v: ({ r }) => (r.keys.has(k) ? (r.obrasBy?.[k] || []).map((o) => obras.get(o)?.cita_corta || o).join("; ") || "Sí" : "") };
  return { t: tituloFuente(k), w: 22, g: "fuente", d: `${base} «Sí» = esta fuente la da.`, v: ({ r }) => (r.keys.has(k) ? "Sí" : "") };
}

/** Columnas de la lista de una zona: solo las fuentes que aparecen en ella. */
export function columnasZona(filas, obras, tipo) {
  const claves = orderedKeys(new Set(filas.flatMap(({ r }) => [...r.keys])));
  const donde = tipo === "pais" ? "en Venezuela" : "en la zona";
  return [...PLANTA,
    { t: tipo === "pais" ? "¿Está en Venezuela?" : "¿Está en la zona?", w: 17, g: "zona", clase: true, d: `Lo más importante de la tabla: si la planta está registrada ${donde} o si solo es posible que esté. Los valores y sus colores se explican arriba.`, v: ({ clase }) => ({ v: CLASES_EXCEL[clase].label, estilo: { fondo: CLASES_EXCEL[clase].color, negrita: true, centro: true } }) },
    { t: "¿Por qué?", w: 62, g: "zona", d: "El motivo del valor anterior, en una frase.", v: ({ clase, r }) => motivo(clase, r, tipo) },
    { t: "Número de fuentes", w: 11, g: "zona", d: "Cuántas de las columnas azules tienen dato. Más fuentes suele significar un registro más seguro.", v: ({ r }) => r.keys.size },
    ...DESPUES,
    { t: "Altitud mínima (m)", w: 11, g: "planta", d: "La altitud más baja a la que se conoce la planta en Venezuela, en metros sobre el nivel del mar. Es la de la planta en todo el país, no la de esta zona. Vacío = sin dato.", v: ({ sp }) => sp.altMin ?? "" },
    { t: "Altitud máxima (m)", w: 11, g: "planta", d: "La altitud más alta a la que se conoce la planta en Venezuela, en metros sobre el nivel del mar.", v: ({ sp }) => sp.altMax ?? "" },
    { t: "Respaldo en Venezuela", w: 40, g: "planta", d: `Qué tan bien documentada está la planta en el país. Los valores se explican más abajo.`, v: ({ sp }) => RESPALDO_NIVELES[sp.resp]?.label || "" },
    ...claves.map((k) => columnaFuente(k, obras, tipo)), ...FINAL];
}

const alt = (v) => v ?? "";
/** Columnas de la ficha de un estudio: solo lo que dice la obra. `fila(id)` = su registro en la ficha de la especie. */
export function columnasEstudio(o, fila) {
  const de = (f) => ({ sp }) => { const r = fila(sp.id); return r ? f(r) : ""; };
  return [...PLANTA,
    { t: "¿Cómo la cita el estudio?", w: 18, g: "zona", clase: true, d: "Si el estudio la cita como parte de la vegetación del lugar o solo como planta sembrada.", v: ({ clase }) => ({ v: CLASES_EXCEL[clase].labelEstudio, estilo: { fondo: CLASES_EXCEL[clase].color, negrita: true, centro: true } }) },
    { t: "Nombre que usa el estudio", w: 34, g: "zona", d: "Nombre científico tal como lo imprime el estudio. Puede ser distinto del aceptado hoy.", v: de((r) => r.nombre_obra) },
    { t: "Estados", w: 26, g: "zona", d: "Estados donde el estudio da la planta. Vacío si no lo dice.", v: de((r) => [...new Set([...(r.states || []), ...(r.states_cult || [])])].map((s) => STATES[s] || s).join(", ")) },
    { t: "Lugares", w: 34, g: "zona", d: "Lugares donde el estudio la cita, si distingue varios.", v: de((r) => (r.lugares || []).map((l) => o.lugares?.[l]?.nombre || l).join("; ")) },
    { t: "Altitud mínima (m)", w: 11, g: "zona", d: "Altitud más baja que da el estudio para esta planta, en metros sobre el nivel del mar. Vacío = el estudio no la da.", v: de((r) => alt(r.alt_min)) },
    { t: "Altitud máxima (m)", w: 11, g: "zona", d: "Altitud más alta que da el estudio para esta planta.", v: de((r) => alt(r.alt_max)) },
    { t: "Página y notas", w: 50, g: "zona", d: "Página del estudio y observaciones sobre la cita.", v: de((r) => r.notas || "") },
    ...DESPUES, ...FINAL];
}

const texto = (c) => (c && typeof c === "object" ? c.v : c);
const lineas = (t, ancho) => String(t ?? "").split("\n").reduce((n, l) => n + Math.max(1, Math.ceil(l.length / (ancho * 1.05))), 0);

function hojaPlantas(columnas, filas) {
  const cab = { alto: 15 * Math.max(...columnas.map((c) => lineas(c.t, c.w * 0.8))) + 4, celdas: columnas.map((c) => ({ v: c.t, estilo: { negrita: true, color: "#ffffff", fondo: GRUPO[c.g], ajustar: true, centro: true } })) };
  return { nombre: "Plantas", color: VERDE, anchos: columnas.map((c) => c.w), congelar: { filas: 1, columnas: 1 }, filtro: true, filas: [cab, ...filas.map((f) => columnas.map((c) => { const v = c.v(f); return typeof v === "number" || v === "Sí" ? { v, estilo: { centro: true } } : v; }))] };
}

function hojaLeer({ titulo, datos, columnas, filas, clases, estudio, notas, tipo }) {
  const W = [36, 88, 36], out = [];
  const caja = { ajustar: true, borde: true };
  const fila = (a, b, c, ea = {}) => out.push({ alto: 15 * Math.max(lineas(a, W[0]), lineas(b, W[1]), lineas(texto(c), W[2])) + 4,
    celdas: [{ v: a, estilo: { ...caja, negrita: true, ...ea } }, { v: b, estilo: caja }, c == null ? null : typeof c === "object" ? c : { v: c, estilo: caja }] });
  const seccion = (t, cols) => {
    out.push([]);
    out.push({ alto: 22, celdas: [{ v: t, estilo: { negrita: true, tam: 14, color: VERDE } }] });
    if (cols) out.push(cols.map((c) => ({ v: c, estilo: { negrita: true, fondo: GRIS, borde: true } })));
  };
  const parrafo = (t) => out.push({ alto: 15 * lineas(t, W[0] + W[1] + W[2]) + 4, celdas: [{ v: t, estilo: { ajustar: true }, combinar: 3 }] });

  out.push({ alto: 28, celdas: [{ v: titulo, estilo: { negrita: true, tam: 18, color: VERDE } }] });
  parrafo("Esta hoja explica la hoja «Plantas»: qué significa cada valor, cada columna y cada abreviatura.");
  for (const [a, b, u] of datos) fila(a, b, u ? { v: "Abrir en la web", enlace: u } : null);

  seccion(estudio ? "Lo primero: cómo cita el estudio cada planta" : tipo === "pais" ? "Lo primero: ¿está la planta en Venezuela?" : "Lo primero: ¿está la planta en la zona?", ["Valor", "Qué significa", "Plantas en esta lista"]);
  for (const k of Object.keys(CLASES_EXCEL)) {
    const C = CLASES_EXCEL[k], n = clases.get(k) || 0;
    if (estudio ? !C.labelEstudio : tipo === "pais" && ["posible", "dudosa"].includes(k)) continue;
    if (!n && k === "cuestionada") continue;
    fila(estudio ? C.labelEstudio : C.label, estudio ? C.explicaEstudio : tipo === "pais" && C.explicaPais ? C.explicaPais : C.explica, { v: n, estilo: { ...caja, centro: true } }, { fondo: C.color });
  }
  if (!estudio && tipo !== "pais") parrafo("Para trabajar solo con las plantas registradas, abre el filtro (la flecha) de la columna «¿Está en la zona?» y deja marcado «Registrada».");

  seccion("Qué significa cada columna", ["Columna", "Qué contiene", "Ejemplo de esta lista"]);
  for (const c of columnas) {
    let ej = "";
    for (const f of filas) { const v = texto(c.v(f)); if (v != null && v !== "") { ej = v; break; } }
    const e = String(ej);
    fila(c.t, typeof c.d === "function" ? c.d() : c.d, { v: typeof ej === "number" ? ej : e.length > 90 ? `${e.slice(0, 88)}…` : e, estilo: { ...caja, izquierda: true } }, { color: "#ffffff", fondo: GRUPO[c.g] });
  }
  parrafo(estudio ? "Colores de los encabezados: verde, datos de la planta; marrón, lo que dice el estudio; gris, enlaces y códigos."
    : `Colores de los encabezados: verde, datos de la planta; marrón, si está ${tipo === "pais" ? "en el país" : "en la zona"}; azul, una columna por fuente; gris, enlaces y códigos. Una celda azul vacía significa que esa fuente no la da aquí.`);

  seccion("¿Nativa o introducida?", ["Valor", "Qué significa"]);
  DB.meta.bio_statuses.forEach((l, i) => fila(l, BIO_ESTATUS[i].explica.match(/^.*?\.(?= |$)/)[0]));   // la primera frase: el resto habla de la web
  if (filas.some(({ sp }) => !sp.cuenta)) fila(ESTATUS_SIN_CONFIRMAR.label, ESTATUS_SIN_CONFIRMAR.explica);

  const niveles = [...new Set(filas.map(({ sp }) => sp.resp))].filter((n) => RESPALDO_NIVELES[n]).sort();
  if (!estudio && niveles.length) {
    seccion("Respaldo en Venezuela", ["Valor", "Qué significa"]);
    for (const n of niveles) fila(RESPALDO_NIVELES[n].label, RESPALDO_NIVELES[n].sencillo);
  }

  seccion("Categorías de amenaza", ["Abreviatura", "Qué significa"]);
  for (const c of CONS_ORDER) fila(CONS[c].noCode ? CONS[c].label : c, CONS[c].explica, null, { fondo: CONS[c].color, color: CONS[c].ink || "#222222" });

  seccion("Otras abreviaturas", ["Abreviatura", "Qué significa"]);
  for (const [a, b] of [
    ["GBIF", "Global Biodiversity Information Facility: base de datos mundial que reúne los ejemplares de muchos herbarios."],
    ["PteridoPortal", "Base de datos de herbario dedicada a los helechos y plantas afines."],
    ["WCVP y POWO", "World Checklist of Vascular Plants y Plants of the World Online: la lista mundial de plantas del jardín botánico de Kew y su página web."],
    ["UICN", "Unión Internacional para la Conservación de la Naturaleza."],
    ["et al.", "«Y otros»: la obra tiene más autores de los que se nombran."],
    ["×", "La planta es un híbrido, un cruce entre dos especies."],
    ["m", "Metros sobre el nivel del mar."],
  ]) fila(a, b);

  seccion("Ten en cuenta");
  for (const n of notas) parrafo(`• ${n}`);

  seccion("Cómo citar y licencia");
  parrafo(`${citaVersion()} (consultado: ${fechaConsulta()}).`);
  parrafo("Si usas un dato concreto, cita también la fuente que lo da. Las columnas de GBIF salen de una descarga con licencia CC BY-NC 4.0, que no permite el uso comercial; los demás datos conservan la licencia de su fuente.");
  return { nombre: "Cómo leer", color: "#d9a21b", anchos: W, filas: out };
}

function hojaEstudios(filas, obras) {
  const usos = new Map();
  for (const { r } of filas) for (const k of WORK_KEYS) for (const o of r.obrasBy?.[k] || []) {
    if (!usos.has(o)) usos.set(o, new Set());
    usos.get(o).add(r);
  }
  if (!usos.size) return null;
  const cab = ["Cita breve", "Referencia completa", "Plantas de esta lista que cita"].map((v) => ({ v, estilo: { negrita: true, color: "#ffffff", fondo: GRUPO.fuente, ajustar: true, centro: true } }));
  const L = [...usos].map(([o, s]) => [obras.get(o)?.cita_corta || o, obras.get(o)?.cita_completa || o, s.size]).sort((a, b) => a[0].localeCompare(b[0], "es"));
  const e = { ajustar: true, borde: true };
  return { nombre: "Estudios", color: "#2b5580", anchos: [34, 120, 16], congelar: { filas: 1 }, filtro: true,
    filas: [{ alto: 34, celdas: cab }, ...L.map(([a, b, n]) => ({ alto: 15 * lineas(b, 120) + 4, celdas: [{ v: a, estilo: e }, { v: b, estilo: e }, { v: n, estilo: e }] }))] };
}

const NOTAS = [
  "Que una planta no aparezca en la lista no significa que no crezca allí: puede que nadie la haya recolectado o publicado todavía.",
  "Una planta posible no es un registro. No la cuentes como presente sin comprobarla.",
  "Las identificaciones de los ejemplares son las que publica cada herbario; no se han revisado los ejemplares.",
];

/**
 * Hojas del libro de una zona. area = { nombre, tipo }; filas = [{ sp, r }] en el orden de la lista;
 * datos = [[título, texto, enlace?]] sobre la zona. Las registradas van primero, en el mismo orden.
 */
export function hojasZona({ area, filas, obras, datos }) {
  const orden = Object.keys(CLASES_EXCEL);
  const F = filas.map((f) => ({ ...f, clase: claseEnZona(f.sp, f.r, area.tipo) })).sort((a, b) => orden.indexOf(a.clase) - orden.indexOf(b.clase));
  const clases = new Map();
  for (const f of F) clases.set(f.clase, (clases.get(f.clase) || 0) + 1);
  const columnas = columnasZona(F, obras, area.tipo);
  const total = ["Plantas en la lista", `${miles(F.length)} ${F.length === 1 ? "especie" : "especies"}, las mismas que muestra la web con las fuentes y los filtros que elegiste.`];
  return [hojaPlantas(columnas, F), hojaLeer({ titulo: `Plantas de ${area.nombre}`, datos: [...datos, total], columnas, filas: F, clases, notas: area.tipo === "pais" ? NOTAS.filter((_, i) => i !== 1) : NOTAS, tipo: area.tipo }), hojaEstudios(F, obras)].filter(Boolean);
}

/** Hojas del libro de un estudio publicado: solo lo que dice la obra. */
export function hojasEstudio({ obra, nombre, filas, fila, datos }) {
  const F = filas.map((f) => ({ ...f, clase: f.r.keys.has("reg") ? "registrada" : "cultivada" }));
  const clases = new Map();
  for (const f of F) clases.set(f.clase, (clases.get(f.clase) || 0) + 1);
  const todas = columnasEstudio(obra, fila);
  const columnas = todas.filter((c) => !["Lugares", "Altitud mínima (m)", "Altitud máxima (m)"].includes(c.t) || F.some((f) => c.v(f) !== ""));   // muchas obras no dan lugares ni altitud
  return [hojaPlantas(columnas, F), hojaLeer({ titulo: nombre, datos, columnas, filas: F, clases, estudio: true,
    notas: ["La tabla dice solo lo que publica este estudio. Otras fuentes pueden dar más plantas en el mismo lugar.", "Los nombres del estudio que no corresponden con seguridad a ninguna especie aceptada no están en la lista."] })];
}
