// =============================================================================
// exportar_version.mjs
// -----------------------------------------------------------------------------
// Prepara las tablas de una versión citable de los datos (p. ej. para Zenodo) en
// publicacion/version_<n>/, carpeta que git ignora. No publica nada.
//
// Usa los módulos de la web (config.js, store.js, analisis.js): nombres, citas y lo que
// cuenta como presencia son los mismos que en el explorador. No añade ni interpreta datos.
//
// Qué queda fuera, y por qué: las coordenadas de los ejemplares (la descarga de GBIF es
// CC BY-NC; se cita su DOI), las capas de mapas de terceros (sin licencia de redistribución
// conocida), y los textos y PDF de las obras.
//
// Uso:  node scripts/exportar_version.mjs 1.0           borrador para revisar
//       node scripts/exportar_version.mjs 1.0 --final   la que se publica
//       python scripts/verificar_version.py 1.0     comprueba las tablas contra los datos de la web
// =============================================================================
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath, pathToFileURL } from "node:url";

const VERSION = process.argv[2], BORRADOR = !process.argv.includes("--final");
if (!/^\d+\.\d+$/.test(VERSION || "")) { console.error("Uso: node scripts/exportar_version.mjs <versión>, p. ej. 1.0"); process.exit(1); }
const RAIZ = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const EXP = path.join(RAIZ, "docs", "explorador");
const SALIDA = path.join(RAIZ, "publicacion", `version_${VERSION}`);

globalThis.window = globalThis;
globalThis.fetch = async (url) => {
  const p = path.resolve(EXP, decodeURI(url));
  if (!fs.existsSync(p)) return { ok: false, status: 404, json: async () => null };
  return { ok: true, status: 200, json: async () => JSON.parse(fs.readFileSync(p, "utf8")) };
};
const imp = (f) => import(pathToFileURL(path.join(EXP, "js", f)).href);
const C = await imp("config.js");
const S = await imp("store.js");
const { obraDocumentaEstado } = await imp("analisis.js");
const { DB } = S;
if (VERSION !== C.PROYECTO.version) { console.error(`[ERROR] config.js → PROYECTO.version es ${C.PROYECTO.version}, no ${VERSION}`); process.exit(1); }
await S.initCore();
const [EV, OBRAS, PRO, INV, FICHAS, RESP] = await Promise.all([S.getEvidence(), S.getObras(), S.getProtologos(), S.getInvasoras(), S.getFichas(), S.getRespaldo()]);
const leer = (f) => JSON.parse(fs.readFileSync(path.join(EXP, "data", f), "utf8"));
const VERN = leer("nombres_comunes.json"), CORR = leer("correcciones_gbif.json");
for (const [n, d] of Object.entries({ evidencia: EV.raw, protologos: PRO, invasoras: INV, fichas: FICHAS, respaldo: RESP, nombres: VERN, correcciones: CORR })) {
  if (d?.meta?.flora_hash !== DB.meta.flora_hash) { console.error(`[ERROR] ${n}: es de otra versión de flora.json`); process.exit(1); }
}

// --- Escritura ---------------------------------------------------------------
const TABLAS = [];   // [archivo, descripción, [[columna, explicación]], n.º de filas]
const celda = (v) => {
  const t = v == null ? "" : String(v).replace(/\s+/g, " ").trim().replace(/\uFFFD+/g, "[ilegible]");   // letras perdidas en la capa de texto de un PDF
  return /[",]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t;
};
fs.mkdirSync(path.join(SALIDA, "correcciones"), { recursive: true });
for (const d of [SALIDA, path.join(SALIDA, "correcciones")]) for (const f of fs.readdirSync(d)) if (/\.(csv|md|txt)$/.test(f)) fs.unlinkSync(path.join(d, f));   // tablas de una ejecución anterior
const escribir = (f, t) => fs.writeFileSync(path.join(SALIDA, f), t);
function tabla(archivo, descripcion, columnas, filas) {
  for (const f of filas) if (f.length !== columnas.length) throw new Error(`${archivo}: fila con ${f.length} valores y ${columnas.length} columnas`);
  escribir(archivo, `\ufeff${[columnas.map((c) => c[0]), ...filas].map((f) => f.map(celda).join(",")).join("\r\n")}\r\n`);
  TABLAS.push([archivo, descripcion, columnas, filas.length]);
}
const siNo = (b) => (b ? "si" : "no");
const orden = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
const especies = [...DB.todas].sort((a, b) => orden(a.name, b.name));
for (const sp of especies) if (!sp.powoId) throw new Error(`${sp.name}: sin powo_id`);
const de = (sp) => [sp.powoId, sp.name];
const ID = [["powo_id", "Identificador de la especie en POWO/IPNI; une todas las tablas"], ["nombre_aceptado", "Nombre aceptado según la WCVP; si la especie se publicó después de la copia usada, según IPNI"]];

// --- Bibliografía: identificador de cada referencia --------------------------
const refPro = new Map();   // cita completa → id
for (const l of Object.values(PRO.species)) for (const r of l) refPro.set(r.cita, r);
[...refPro.keys()].sort(orden).forEach((c, i) => refPro.set(c, { ...refPro.get(c), id: `pub_${String(i + 1).padStart(3, "0")}` }));
const idPro = (r) => refPro.get(r.cita).id;

// --- Distribución: una fila por especie, estado, fuente y obra ----------------
const TIPO = (k) => {
  const d = C.EVIDENCE_BY_KEY[k];
  return C.cuentaComoPresencia(k) ? "presencia" : d.cultivated ? "cultivada" : d.doubtful ? "dudosa" : "auditoria";
};
// Un estado cuenta como en la ficha: la obra que no dice en cuál de sus estados está la planta solo da un estado posible (CLAUDE.md, regla R25)
const dist = [], presencia = new Map(), posible = new Map(), cultivo = new Map();
for (const sp of especies) {
  const E = EV.raw.species[String(sp.id)] || {}, filas = [];
  const pon = (st, k, obra = "", propio = "", n = "") => filas.push([...de(sp), st, C.STATES[st], k, TIPO(k), obra, propio, n]);
  for (const k of C.STATE_LIST_KEYS) {
    if (k === "regc" || k === "pro" || k === "proQ" || k === "proC") continue;   // con su obra, más abajo
    for (const st of E[k] || []) pon(st, k);
  }
  for (const k of C.COUNTED_KEYS) for (const [st, n] of Object.entries(E[k] || {})) pon(st, k, "", "", n);
  for (const [o, sts] of E.reg || []) for (const st of sts) pon(st, "reg", o, siNo(obraDocumentaEstado(o, OBRAS.get(o), EV, st, sp.id)));
  for (const [o, sts] of E.regcO || []) for (const st of sts) pon(st, "regc", o);
  const vistos = new Set();
  for (const r of PRO.species[String(sp.id)] || []) {
    for (const [k, sts] of [[r.cult ? "proC" : "pro", r.est || []], ["proQ", r.estQ || []]]) for (const st of sts) {
      const c = `${k}|${st}|${idPro(r)}`;
      if (!vistos.has(c)) { vistos.add(c); pon(st, k, idPro(r)); }
    }
  }
  const pres = new Set(filas.filter((f) => f[5] === "presencia" && f[7] !== "no").map((f) => f[2]));
  posible.set(sp.id, [...new Set(filas.filter((f) => f[7] === "no").map((f) => f[2]))].filter((s) => !pres.has(s)).sort());
  presencia.set(sp.id, [...pres].sort());
  cultivo.set(sp.id, [...new Set(filas.filter((f) => f[5] === "cultivada").map((f) => f[2]))].filter((s) => !pres.has(s)).sort());
  dist.push(...filas.sort((a, b) => orden(a[2] + a[4] + a[6], b[2] + b[4] + b[6])));
}

const familia = (f) => f.charAt(0) + f.slice(1).toLowerCase();   // «Fabaceae»

// --- 1. Especies -------------------------------------------------------------
const FUENTE_FORMA = ["Nuevo Catálogo (Hokche et al. 2008)", "WCVP", ""];
tabla("01_especies.csv", "Una fila por especie aceptada, con su estatus, conservación y distribución resumida.", [...ID,
  ["autor", "Autor del nombre según la WCVP"], ["familia", "Familia según la WCVP"], ["genero", "Género"], ["grupo", "Grupo taxonómico"],
  ["estatus", "Origen de la planta en Venezuela: endémica, nativa, introducida o cultivada"],
  ["tambien_cultivada", "Frase del Nuevo Catálogo si la da, además, como cultivada"],
  ["invasora", "Clase de planta invasora o naturalizada, si alguna obra la cita (tabla 10)"],
  ["forma_de_vida", "Forma de vida"], ["fuente_forma_de_vida", "De dónde sale la forma de vida; vacío = deducida de la familia o sin dato"],
  ["altitud_min_m", "Altitud mínima en metros, consolidada de las fuentes"], ["altitud_max_m", "Altitud máxima en metros"],
  ["libro_rojo_2020", "Categoría en el Libro Rojo de la Flora Venezolana, 2.ª ed. (NE = no evaluada)"],
  ["uicn", "Categoría en la Lista Roja de la UICN (NE = no evaluada)"], ["uicn_enlace", "Evaluación de la UICN"],
  ["nivel_respaldo", "Respaldo de la presencia en Venezuela, de 1 (mayor) a 4; ver LEEME"],
  ["cuenta_en_el_total", "«no» para las especies cuestionadas por la bibliografía (nivel 4)"],
  ["estados_presencia", "Siglas de los estados con al menos una fuente de presencia que sitúa la planta en ellos (tabla 3)"],
  ["n_estados_presencia", "Número de esos estados"], ["estados_posibles", "Estados que solo da una obra que abarca varios y no dice en cuál está la planta; no cuentan como presencia"], ["estados_solo_cultivada", "Estados donde solo consta como planta cultivada"],
  ["fuentes_nacionales", "Fuentes generales que registran la especie en Venezuela"],
  ["nombres_comunes_uicn", "Nombres comunes que registra la UICN; los de otras obras, en la tabla 7"],
], especies.map((sp) => [...de(sp), sp.author, familia(sp.family), sp.genus, sp.clade, DB.meta.bio_statuses[sp.bio],
  DB.meta.cultivada_catalogo?.[sp.powoId]?.[0] || "", C.INVASORAS[sp.inv]?.label || "", sp.habit, FUENTE_FORMA[sp.habitSrc] || "", sp.altMin, sp.altMax,
  sp.lr, sp.iu, sp.iuUrl ? `https://www.iucnredlist.org/species/${sp.iuUrl}` : "", sp.resp, siNo(sp.cuenta),
  presencia.get(sp.id).join(" "), presencia.get(sp.id).length, posible.get(sp.id).join(" "), cultivo.get(sp.id).join(" "),
  sp.src.map((i) => DB.meta.fuentesRaw[i]).join("; "), sp.vern]));

// --- 2 a 11 ------------------------------------------------------------------
tabla("02_sinonimos.csv", "Nombres de las fuentes que la WCVP une a una especie aceptada.", [["sinonimo", "Nombre tal como lo dan las fuentes"], ["autor", "Autor según la WCVP, si el nombre está en ella"], ["estatus", "Estatus del nombre"], ["powo_id", ID[0][1]], ["nombre_aceptado", ID[1][1]], ["fuentes", "Fuentes que usan ese nombre"]],
  DB.synonyms.map((s) => [s.name, s.author, C.synStatus(s.status), ...de(DB.byId.get(s.accId)), s.src.map((i) => DB.meta.fuentesRaw[i]).join("; ")]).sort((a, b) => orden(a[0] + a[3], b[0] + b[3])));
tabla("03_distribucion.csv", "Una fila por especie, estado, fuente y obra. Las fuentes nunca se mezclan.", [...ID,
  ["estado_sigla", "Sigla del estado (tabla 12)"], ["estado", "Nombre del estado"], ["evidencia", "Clave de la fuente (tabla 13)"],
  ["tipo", "presencia, cultivada, dudosa o auditoria; solo «presencia» documenta la planta silvestre en el estado"],
  ["id_referencia", "Obra que lo dice (tabla 11); vacío si la fuente es general"],
  ["obra_situa_en_el_estado", "Solo obras regionales: «no» = la obra abarca varios estados y ni su lista ni su área de estudio dicen en cuál está cada especie; usar con cautela"],
  ["n_registros", "Solo ejemplares con coordenadas: número de registros"]], dist);
const lista = (l) => (l || []).join(" ");
// Varias lecturas de una misma obra van unidas con « · »: cada lectura una vez, y el aviso de grafía u homónimo solo la primera.
// Fuera las menciones a archivos internos.
const notaObra = (n) => {
  const vistas = new Set(), avisos = new Set();
  return String(n || "").split(" · ").map((x) => x
    .replace(/;? ?el autor puede anularla\.?/g, "").replace(/, ver dudas\.csv/g, "").replace(/excluida a dudas\.csv por innominada/g, "no se incluye por no tener nombre")
    .replace(/\s*(?:Grafía de la obra|Homónimo): [\s\S]*$/, (a) => (avisos.has(a.trim()) ? "" : (avisos.add(a.trim()), a))).replace(/\.{2,}/g, ".").trim())
    .filter((x) => x && !vistas.has(x) && vistas.add(x)).join(" · ");
};
const obrasSp = [];
for (const sp of especies) for (const r of FICHAS.species[String(sp.id)]?.regionales || []) obrasSp.push([...de(sp), r.id, r.nombre_obra, lista(r.states), lista(r.states_cult), r.alt_min, r.alt_max, lista(r.lugares), notaObra(r.notas)]);
tabla("04_citas_obras_regionales.csv", "Qué dice cada obra regional de cada especie.", [...ID, ["id_referencia", "Obra (tabla 11)"], ["nombre_impreso", "Nombre tal como lo imprime la obra"],
  ["estados", "Estados de la especie según la obra (o los de la obra, si no los desglosa; ver tabla 3)"], ["estados_cultivada", "Estados donde la obra la da como cultivada"],
  ["altitud_min_m", "Altitud mínima que da la obra para la especie"], ["altitud_max_m", "Altitud máxima"], ["lugares", "Lugares de la obra donde la cita (tabla 6)"], ["nota", "Página y observaciones"]], obrasSp);
const pubs = [];
for (const sp of especies) for (const r of PRO.species[String(sp.id)] || []) pubs.push([...de(sp), idPro(r), lista(r.est), lista(r.estQ), siNo(r.cult), r.loc, r.alt?.[0], r.alt?.[1], r.ev, r.ej, r.p, r.nota]);
tabla("05_protologos_y_revisiones.csv", "Localidades y ejemplares citados en publicaciones originales y revisiones taxonómicas.", [...ID, ["id_referencia", "Publicación (tabla 11)"],
  ["estados", "Estados que documenta; vacío si la obra no permite saberlo"], ["estados_dudosos", "Estados posibles, no confirmados"], ["cultivada", "«si» = material de plantas cultivadas"],
  ["localidad", "Localidad según la publicación"], ["altitud_min_m", "Altitud mínima citada"], ["altitud_max_m", "Altitud máxima citada"], ["tipo_de_evidencia", "Ejemplar tipo, material examinado, nombre mal aplicado…"],
  ["ejemplares", "Ejemplares citados"], ["pagina", "Página"], ["nota", "Observaciones"]], pubs);
const lugares = [];
for (const o of [...OBRAS.values()].sort((a, b) => orden(a.id_obra, b.id_obra))) for (const [k, l] of Object.entries(o.lugares || {})) lugares.push([o.id_obra, k, l.nombre, lista(l.estados)]);
tabla("06_lugares_de_obras.csv", "Lugares que distinguen algunas obras regionales.", [["id_referencia", "Obra (tabla 11)"], ["lugar", "Clave usada en la tabla 4"], ["nombre", "Nombre del lugar"], ["estados", "Estados donde está"]], lugares);
const vern = [];
for (const sp of especies) for (const [o, p, t, ns, ej] of VERN.species[String(sp.id)] || []) ns.forEach((n, i) => vern.push([...de(sp), n, (n.match(/\(([^()]+)\)/g) || []).map((x) => VERN.meta.lenguas[x.slice(1, -1)]).filter(Boolean)[0] || "", o === "etiquetas" ? "Etiqueta de herbario (GBIF)" : VERN.meta.fuentes[o].cita, p, t, ej?.[i] || ""]));
tabla("07_nombres_comunes.csv", "Nombres comunes publicados en obras venezolanas o escritos en la etiqueta de un ejemplar de Venezuela.", [...ID, ["nombre_comun", "Nombre tal como se imprime"], ["lengua_indigena", "Lengua indígena, solo si la fuente la dice"], ["obra", "Cita breve de la obra"], ["pagina", "Página"], ["nombre_impreso", "Nombre científico que usa la obra"], ["ejemplar", "Ejemplar de herbario, si el nombre viene de su etiqueta"]], vern);
const corr = [], G = C.CORRECCIONES_GBIF;
for (const sp of especies) for (const c of CORR.species[String(sp.id)] || []) corr.push([...de(sp), G.fuentes[c.f], G.tipos[c.t].label, c.n, c.decl, c.coord, c.inst, (c.pistas || []).map((p) => G.pistas[p] || p).join("; ")]);
tabla("08_correcciones_herbario.csv", "Registros de GBIF y PteridoPortal corregidos o puestos en duda, sin sus coordenadas.", [...ID, ["fuente", "GBIF o PteridoPortal"], ["correccion", "Qué se hizo"], ["n_registros", "Registros afectados"],
  ["estado_declarado", "Estado de la etiqueta"], ["estado_de_la_coordenada", "Estado donde cae la coordenada"], ["institucion", "Sigla de la institución"], ["pistas", "Pruebas usadas para decidir"]], corr);
const cues = [];
for (const sp of especies) for (const [cl, , anio, p, t, n] of RESP.species[String(sp.id)]?.q || []) cues.push([...de(sp), sp.resp, siNo(sp.cuenta), C.NOMBRES_CUESTIONADOS[cl].tipo, anio, p, n, t]);
tabla("09_nombres_cuestionados.csv", "Especies cuya presencia en Venezuela cuestiona alguna obra.", [...ID, ["nivel_respaldo", "Nivel final de la especie"], ["cuenta_en_el_total", "Si cuenta entre las especies de Venezuela"], ["que_dice_la_obra", "Sentido de la afirmación"], ["anio", "Año de la obra"], ["pagina", "Página"], ["nombre_en_la_obra", "Nombre cuestionado"], ["frase", "Frase de Hokche et al. (2008) o, en las demás obras, resumen de lo que dicen"]], cues);
const inv = [];
for (const sp of especies) for (const [o, p, term, g] of INV.species[String(sp.id)]?.o || []) inv.push([...de(sp), C.INVASORAS[sp.inv].label, INV.meta.obras[o]?.corta || o, INV.meta.obras[o]?.cita || "", p, term, g]);
tabla("10_plantas_invasoras.csv", "Plantas citadas como invasoras o naturalizadas, con la obra que lo dice.", [...ID, ["clase", "Clase usada en el explorador"], ["obra", "Cita breve"], ["cita_completa", "Referencia"], ["pagina", "Página"], ["termino", "Término que usa la obra"], ["grado", "Grado de invasividad, si lo da"]], inv);
const incompletas = new Set(PRO.meta.citas_incompletas), web = (u) => (/^https?:/.test(u || "") ? u : "");
tabla("11_bibliografia.csv", "Referencias de las obras citadas en las tablas y de las fuentes generales.", [["id_referencia", "Identificador usado en las demás tablas"], ["tipo", "Fuente general, obra regional o publicación taxonómica"], ["cita_corta", "Cita breve"], ["cita_completa", "Referencia completa"], ["enlace", "Enlace a la publicación, si existe"], ["cita_incompleta", "«si» = falta algún dato de la referencia"]], [
  ...Object.keys(C.REFS).map((k) => [`gen_${k}`, "Fuente general", C.refCite(k), C.refFull(k), "", "no"]),
  ...[...OBRAS.values()].sort((a, b) => orden(a.id_obra, b.id_obra)).map((o) => [o.id_obra, "Obra regional", o.cita_corta, o.cita_completa, web(o.url), siNo(/incompleta/i.test(o.cita_verificacion || ""))]),
  ...[...refPro.values()].sort((a, b) => orden(a.id, b.id)).map((r) => [r.id, "Publicación taxonómica", r.corta, r.cita, web(r.url), siNo(incompletas.has(r.cita))])]);
tabla("12_estados.csv", "Siglas de los estados.", [["estado_sigla", "Sigla"], ["estado", "Nombre"]], Object.entries(C.STATES));
const enTabla = new Set(dist.map((f) => f[4]));
tabla("13_evidencias.csv", "Fuentes de la tabla 3 y qué significa cada una.", [["evidencia", "Clave usada en la tabla 3"], ["nombre", "Nombre de la fuente"], ["tipo", "Qué documenta"], ["metodo", "Cómo se asignó el estado"]],
  C.EVIDENCE.filter((e) => enTabla.has(e.key)).map((e) => [e.key, e.label, TIPO(e.key), e.method]));

// --- Tablas de curación, tal como están en el repositorio ---------------------
const CURACION = {
  "correcciones_catalogo.csv": "Correcciones a la transcripción del Nuevo Catálogo, con su página",
  "catalogo_2008_nombres_cuestionados.csv": "Nombres que el Nuevo Catálogo excluye o da como dudosos",
  "catalogo_2008_escaneo_reubicados.csv": "Variedades y subespecies del Nuevo Catálogo que la WCVP une a otra especie",
  "equivalencias_manuales.csv": "Nombres unidos a mano a su nombre aceptado",
  "equivalencias_lista_roja_2020.csv": "Nombres del Libro Rojo que no cruzaban con la WCVP",
  "homonimos_desempatados.csv": "Homónimos resueltos por el autor que imprime el Nuevo Catálogo",
  "homonimos_obras_regionales.csv": "Homónimos resueltos en las obras regionales",
  "infraespecificos_obras_regionales.csv": "Variedades y subespecies de las obras que la WCVP une a otra especie",
  "grafias_obras_regionales.csv": "Grafías de las obras unidas (o no) a un nombre de la WCVP",
  "autores_impresos_erratas.csv": "Autores mal impresos en una obra",
  "autores_catalogo_equivalentes.csv": "Autores del Nuevo Catálogo escritos de otra forma en la WCVP",
  "infraespecificos_lista_roja_2020.csv": "Variedades del Libro Rojo que la WCVP trata como otra especie",
  "concepto_nombres_obras.csv": "Obras que usan un nombre en un sentido distinto al de POWO",
  "especies_nuevas_bibliografia.csv": "Especies añadidas, o descartadas, por la bibliografía",
  "cultivadas_naturalizadas.csv": "Cultivadas del Nuevo Catálogo que se reproducen solas según otra obra",
  "especies_gbif_vs_wcvp.csv": "Ejemplares cuya especie difiere entre GBIF y la WCVP",
  "redeterminaciones_gbif.csv": "Ejemplares con otra identificación en un duplicado",
  "endemismo_paises_vecinos.csv": "Especies citadas también en las listas de Colombia y Brasil",
};
// Sin las líneas de comentario del principio, que impiden abrirlas como tabla, y con la misma codificación que las demás
for (const f of Object.keys(CURACION)) {
  const l = fs.readFileSync(path.join(RAIZ, "data-curacion", f), "utf8").replace(/^\uFEFF/, "").split(/\r?\n/);
  while (l[0].startsWith("#") || l[0].startsWith('"#')) l.shift();
  escribir(path.join("correcciones", f), `\ufeff${l.join("\r\n")}`);
}

// --- Diccionario, licencia y LEEME --------------------------------------------
const fmt = (n) => String(n).replace(/\B(?=(\d{3})+$)/g, ".");
const porEstatus = DB.meta.bio_statuses.map((l, i) => [l, DB.species.filter((s) => s.bio === i).length]);
const conEstado = DB.species.filter((s) => presencia.get(s.id).length).length;
tabla("00_diccionario.csv", "Explicación de cada columna.", [["archivo", "Tabla"], ["columna", "Columna"], ["explicacion", "Qué contiene"]],
  [...TABLAS].flatMap(([a, , cs]) => cs.map(([c, e]) => [a, c, e])));
const IU = DB.meta.iucn_lista;
escribir("LICENCIA.txt", `Flora vascular de Venezuela, versión ${VERSION} de los datos
Copyright (c) ${C.PROYECTO.anio} ${C.PROYECTO.nombre}

La compilación, la curación y las tablas se publican con la licencia Creative Commons
Atribución 4.0 Internacional (CC BY 4.0): https://creativecommons.org/licenses/by/4.0/deed.es

La licencia cubre la aportación del autor. Los datos tomados de otras fuentes siguen siendo de
sus autores y deben citarse (11_bibliografia.csv):
- WCVP (Kew): CC BY 3.0.
- GRIIS, árboles endémicos (Provita & BGCI 2022), listas de Colombia y Brasil: CC BY.
- Lista Roja de la UICN, versión ${IU.version}: copia publicada en GBIF con licencia CC BY 4.0
  (https://doi.org/${IU.doi}). No se usan logos ni marcas de la Lista Roja.
- PteridoPortal: CC0.
- GBIF: la descarga (${C.refFull("gbif").match(/https?:\S+/)[0]}) reúne registros CC0, CC BY y
  CC BY-NC, y se distribuye en conjunto con licencia CC BY-NC 4.0. La licencia CC BY 4.0 de esta
  compilación NO cubre lo que procede de ella, que no se puede usar con fines comerciales:
    · 03_distribucion.csv: filas con evidencia gg, hg, hgc o het (estados y recuentos por especie)
    · 01_especies.csv: los estados y las altitudes que solo salen de esos ejemplares
    · 07_nombres_comunes.csv: nombres tomados de etiquetas de herbario, con su ejemplar
    · 08_correcciones_herbario.csv y las tablas de correcciones/ que citan ejemplares de GBIF
  No se publican las coordenadas. La licencia de cada registro se consulta en GBIF.
- Nuevo Catálogo (Hokche et al. 2008), Libro Rojo (Huérfano et al. 2020) y demás obras: solo datos,
  con su cita y su página. Los derechos de las obras son de sus autores y editores.
`);
escribir("LEEME.md", `# Flora vascular de Venezuela · datos, versión ${VERSION}${BORRADOR ? " (BORRADOR)" : ""}

Qué plantas vasculares hay en Venezuela, en qué estados se han registrado y **qué fuente lo dice**. Son los datos del explorador ${C.PROYECTO.sitio}, en tablas CSV (UTF-8, separadas por comas).

- **${fmt(DB.species.length)} especies** aceptadas, en ${fmt(DB.families.size)} familias y ${fmt(DB.genera.size)} géneros: ${porEstatus.map(([l, n]) => `${l.toLowerCase().replace("venezuela", "Venezuela")}, ${fmt(n)}`).join("; ")}.
- ${fmt(conEstado)} de ellas tienen al menos un estado con presencia documentada; las demás constan para el país sin saber dónde.
- Otras **${fmt(DB.cuestionadas.length)} especies** figuran en las tablas con \`cuenta_en_el_total\` = «no», porque la bibliografía cuestiona su presencia.
- Taxonomía: World Checklist of Vascular Plants (WCVP/POWO). Territorio: Venezuela y las Antillas Venezolanas.

> ${C.ESEQUIBO.nota.replace(": aparece rayada en los mapas, sin datos", "")}

Autor: ${C.PROYECTO.nombre} (https://orcid.org/${C.PROYECTO.orcid}). English summary: \`README_en.md\`.

## Por dónde empezar

- **Para consultar plantas:** \`01_especies.csv\`, o el libro de Excel que acompaña a estas tablas.
- **Para saber quién dice que una planta está en un estado:** \`03_distribucion.csv\`; las obras se identifican en \`11_bibliografia.csv\`.
- **Para entender una columna:** \`00_diccionario.csv\`.
- La columna \`powo_id\` une todas las tablas.
- Si Excel muestra todo en una sola columna, usa *Datos → Desde texto/CSV* y elige la coma como separador.

## Archivos

| Archivo | Filas | Contenido |
|---|---|---|
${TABLAS.map(([a, d, , n]) => `| \`${a}\` | ${fmt(n)} | ${d} |`).join("\n")}

La carpeta \`correcciones/\` guarda las decisiones de curación del proyecto. «Excel» se refiere a la transcripción del Nuevo Catálogo hecha por el autor:

| Archivo | Contenido |
|---|---|
${Object.entries(CURACION).map(([a, d]) => `| \`${a}\` | ${d} |`).join("\n")}

## Cómo usar la distribución

En \`03_distribucion.csv\` cada fila es lo que dice **una** fuente. Para saber dónde vive una planta silvestre, usa las filas con \`tipo\` = «presencia» y deja fuera las que tienen \`obra_situa_en_el_estado\` = «no».

- **cultivada**: la planta se cultiva en ese estado; no prueba que crezca sola.
- **dudosa**: la obra la cita con «?».
- **auditoria**: estado sin fuente identificada, que se muestra para no ocultarlo.
- \`obra_situa_en_el_estado\` = «no»: la obra abarca varios estados y no dice en cuál está cada planta. Si ninguna otra fuente la da en ese estado, la tabla 1 lo pone en \`estados_posibles\`, no en \`estados_presencia\`, igual que la ficha y el mapa del explorador.

Que una especie no tenga filas en un estado **no significa que falte allí**: puede no haberse buscado o no estar todavía en estas fuentes.

## Respaldo de la presencia

${Object.entries(C.RESPALDO_NIVELES).filter(([n]) => DB.respConteos[n]).map(([n, d]) => `${n}. **${d.label}** (${fmt(DB.respConteos[n])} especies). ${d.explica}`).join("\n")}

## Cómo se hizo

Los nombres de cada fuente se unieron a los aceptados por la WCVP con reglas fijas y revisión de los casos dudosos. Cada corrección lleva su fuente y su página. En la programación, la lectura de obras y la revisión de los datos se usaron asistentes de inteligencia artificial (Claude y Antigravity), bajo la dirección del autor, que decidió los criterios. Las tablas se comprobaron con programas que las comparan con los datos publicados en la web. El método completo está en ${C.PROYECTO.repositorio}/blob/main/guias/metodo_y_fuentes.md

## Limitaciones

- Es una recopilación hecha por una sola persona; ningún comité externo la ha revisado todavía.
- Los nombres de los ejemplares de herbario son los que publican GBIF y PteridoPortal; no se han revisado los ejemplares.
- Los estados de GBIF salen de la coordenada, después de un control de calidad automático (\`08_correcciones_herbario.csv\`).
- La cobertura bibliográfica es desigual: quedan volúmenes de la *Flora of the Venezuelan Guayana* y otras obras por incorporar.
- La altitud de la tabla 1 es un rango consolidado; la de cada obra está en las tablas 4 y 5.
- La Lista Roja de la UICN es la versión ${IU.version}, descargada el ${IU.descarga}.

## Cómo citar

> ${C.citaVersion()}${C.PROYECTO.doi || !BORRADOR ? "" : " [DOI pendiente]"}

Si usas un dato concreto, cita también su fuente original. Licencia de la compilación: CC BY 4.0. Los datos de otras fuentes conservan la suya; lo que procede de GBIF (CC BY-NC 4.0) no admite uso comercial. Detalle en \`LICENCIA.txt\`.

Generado con \`scripts/exportar_version.mjs\` (${C.PROYECTO.repositorio}); sello de los datos: ${DB.meta.flora_hash}.
`);
const ing = (n) => String(n).replace(/\B(?=(\d{3})+$)/g, ",");
escribir("README_en.md", `# Flora vascular de Venezuela · data, version ${VERSION}${BORRADOR ? " (DRAFT)" : ""}

Which vascular plants grow in Venezuela, in which states they have been recorded, and **which source says so**. These are the data behind the explorer ${C.PROYECTO.sitio}, as CSV tables (UTF-8, comma-separated). Column names and values are in Spanish; the full documentation is in \`LEEME.md\`.

- **${ing(DB.species.length)} accepted species**, ${ing(porEstatus[0][1])} of them endemic to Venezuela according to POWO. Another ${ing(DB.cuestionadas.length)} species are flagged (\`cuenta_en_el_total\` = "no") because the literature questions their presence.
- Taxonomy: World Checklist of Vascular Plants (WCVP/POWO). Territory: Venezuela, including the Venezuelan Antilles; the Guayana Esequiba is not covered.
- The column \`powo_id\` links all tables.

| File | Rows | Content |
|---|---|---|
${[["01_especies.csv", "One row per accepted species: status, conservation, elevation and states"], ["02_sinonimos.csv", "Synonyms used by the sources"], ["03_distribucion.csv", "One row per species, state, source and work"], ["04_citas_obras_regionales.csv", "What each regional work says about each species"], ["05_protologos_y_revisiones.csv", "Localities and specimens cited in protologues and taxonomic revisions"], ["06_lugares_de_obras.csv", "Places distinguished by some regional works"], ["07_nombres_comunes.csv", "Common and indigenous names, with their source"], ["08_correcciones_herbario.csv", "Corrected or doubtful herbarium records, without coordinates"], ["09_nombres_cuestionados.csv", "Species whose presence is questioned, and by which work"], ["10_plantas_invasoras.csv", "Invasive or naturalised plants, with the work that says so"], ["11_bibliografia.csv", "References"], ["12_estados.csv", "State codes"], ["13_evidencias.csv", "Evidence types used in table 3"], ["00_diccionario.csv", "Explanation of every column (in Spanish)"]].map(([a, d]) => `| \`${a}\` | ${ing(TABLAS.find((t) => t[0] === a)[3])} | ${d} |`).join("\n")}

The folder \`correcciones/\` holds the curation decisions.

## Using the distribution

Each row of \`03_distribucion.csv\` is what **one** source says. For wild plants, use the rows with \`tipo\` = "presencia" and leave out those with \`obra_situa_en_el_estado\` = "no" (the work covers several states and does not say in which one the plant grows). \`cultivada\` = cultivated, \`dudosa\` = doubtful. The absence of a species from a state is **not** evidence that it does not grow there.

## Please note

- This is a compilation by a single author and has not yet been reviewed by an external committee. Herbarium specimens were not re-examined.
- AI assistants (Claude and Antigravity) were used for programming, reading works and checking data, under the direction of the author, who set the criteria.
- ${ing(DB.respConteos[3])} species are known only from herbarium records that no other source confirms (\`nivel_respaldo\` = 3).

## Citation and licence

> ${C.citaVersion()}${C.PROYECTO.doi || !BORRADOR ? "" : " [DOI pending]"}

Please also cite the original source of any specific fact. The author's compilation and curation are CC BY 4.0; data from other sources keep their own licences. Anything derived from the GBIF download (CC BY-NC 4.0) may not be used commercially; \`LICENCIA.txt\` lists the tables concerned.
`);
const todos = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? todos(path.join(d, e.name)) : [path.join(d, e.name)]));
const archivos = todos(SALIDA).sort();
escribir("SHA256SUMS.txt", archivos.map((f) => `${crypto.createHash("sha256").update(fs.readFileSync(f)).digest("hex")}  ${path.relative(SALIDA, f).split(path.sep).join("/")}`).join("\n") + "\n");
for (const [a, , , n] of TABLAS) console.log(`  ${a.padEnd(36)} ${fmt(n).padStart(9)} filas`);
console.log(`  ${archivos.length + 1} archivos, ${(archivos.reduce((s, f) => s + fs.statSync(f).size, 0) / 1e6).toFixed(1)} MB en publicacion/version_${VERSION}/`);
process.exit(0);
