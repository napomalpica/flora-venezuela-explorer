// =============================================================================
// fuentes.js · «Fuentes y método»
// Explica de dónde sale cada dato y cómo se combina, para cualquier lector y sin perder
// precisión: cada sección empieza con lo esencial en lenguaje llano y deja el detalle
// técnico en un desplegable. Las cifras, la tabla de evidencias, las obras y las
// referencias se generan desde la configuración (config.js) y los datos, nunca a mano.
// Las secciones se numeran solas (SECCIONES): las remisiones internas usan num(id).
// =============================================================================
import { DB, getEvidence, loadJSON, getPdfCitas, getObras, getProtologos, getRespaldo, getInvasoras, nivelesRespaldo, respSinContar, estatusOpciones, matchOne, taxonHref } from "../store.js";
import { BIO_ESTATUS, ESTATUS_SIN_CONFIRMAR, EVIDENCE, LAYERS, STATES, REFS, CONS, RESPALDO_NIVELES, CUESTIONADA_POWO, INVASORAS, GRADOS_INVASION, refFull, refIn, refParen, refName, citaProyecto, ESEQUIBO, LICENCIAS, licenciaHTML, PROYECTO } from "../config.js";
import { metodoHTML as metodoEsfuerzo } from "./mapa_esfuerzo.js";
import { evidenceDef } from "../evidence.js";
import { $, $$, esc, safeUrl, fmt, evBadge, downloadCSV, ICONS, notaSinContar } from "../ui.js";

const REPO = "https://github.com/napomalpica/flora-venezuela-explorer";

// Índice de la página, en tres bloques. Cada título se usa igual en el índice y en el encabezado de su
// sección, y dice exactamente de qué trata. El número de cada sección sale de su posición.
const SECCIONES = [
  ["Lo esencial", [
    ["construccion", "Cómo se integran las fuentes de datos"],
    ["nombres", "Normalización de los nombres científicos según POWO/WCVP"],
    ["estatus", "Estatus biogeográfico: endémicas, nativas, introducidas e invasoras"],
    ["respaldo", "Qué especies incluye el explorador y con qué respaldo"],
    ["evidencia", "Tipos de registro que sitúan una especie en un lugar"],
    ["areas", "Cómo se obtiene la lista de especies de un área"]]],
  ["Más detalle", [
    ["conservacion", "Origen de las categorías de amenaza"],
    ["ecosistemas", "Origen de los mapas de vegetación y de paisaje"],
    ["fichas", "Origen de las descripciones y fotografías de las fichas"],
    ["esfuerzo", "Cómo se mide el esfuerzo de muestreo"],
    ["limites", "Limitaciones conocidas de los datos"],
    ["glosario", "Glosario de términos"]]],
  ["Bibliografía", [
    ["obras", "Obras florísticas regionales utilizadas"],
    ["protologos", "Protólogos y revisiones taxonómicas utilizados"],
    ["referencias", "Referencias de las fuentes principales"],
    ["codigo", "Código abierto y cómo citar el explorador"],
    ["licencias", "Licencias y condiciones de uso"]]],
];
const ORDEN = SECCIONES.flatMap(([, s]) => s.map(([id]) => id));
const TITULO = Object.fromEntries(SECCIONES.flatMap(([, s]) => s));
const num = (id) => ORDEN.indexOf(id) + 1;
const h2 = (id, extra = "") => `<h2>${num(id)}. ${TITULO[id]}${extra}</h2>`;
const enPocas = (txt) => `<p class="en-pocas"><b>En pocas palabras.</b> ${txt.charAt(0).toUpperCase()}${txt.slice(1)}</p>`;
const detalle = (html, titulo = "Detalle técnico") => `<details class="method"><summary>${titulo}</summary>${html}</details>`;

// Referencias agrupadas por tema. Una referencia de REFS que no esté en ningún grupo va a «Otras»,
// así la lista siempre está completa aunque se añadan fuentes nuevas.
const GRUPOS_REF = [
  ["Nombres de las plantas", ["wcvp", "wcvpDatos", "powo", "apg4", "apg5", "ppg1", "tdwg", "pittier1926", "pittier1939", "etnoAro", "etnoWarao", "etnoYanomami", "etnoKarina", "etnoPiaroa", "etnoPalmasAro", "etnoPiaroaHuertos", "etnoPanare", "etnoParamo", "etnoWaraoUre", "etnoLaPalma", "etnoMercados", "etnoMoron", "etnoGuaicaipuro", "etnoPelelojo", "etnoSurAragua"]],
  ["Distribución en Venezuela", ["catalogo", "gbif", "pterido", "pteridoArticulo"]],
  ["Conservación", ["libroRojo", "libroRojo2003", "iucn", "arbolesEndemicos"]],
  ["Endemismo: listas nacionales de los países vecinos", ["paisCO", "paisBR"]],
  ["Especies exóticas e invasoras", ["invasoras2021", "griis"]],
  ["Ecosistemas y paisaje", ["libroRojoEco", "ecosistemas", "ecoFichas", "huber1988"]],
  ["Cartografía", ["provitaEstados", "igvsbMunicipios", "division1961", "srtm", "provitaANP", "provitaCuencas"]],
  ["Esfuerzo de muestreo", ["chao1", "knowbr"]],
];

export async function render(root, { query = {} } = {}) {
  root.innerHTML = `<div class="page"><div class="panel-loading"><div class="spinner"></div></div></div>`;
  const [ev, idx, pdfc, descIdx, proto, resp, invas, duda, esfuerzo] = await Promise.all([getEvidence(), getObras(), getPdfCitas(), loadJSON("descripciones").catch(() => null), getProtologos(), getRespaldo(), getInvasoras(), loadJSON("endemismoDuda").catch(() => null), loadJSON("layer_esfuerzo", "data/esfuerzo.geojson").catch(() => null)]);
  // Bibliografía de protólogos y literatura taxonómica: una fila por obra, con sus especies (protologos.json)
  const protoObras = new Map();
  for (const [id, lst] of Object.entries(proto?.species || {})) for (const r of lst) {
    if (!protoObras.has(r.cita)) protoObras.set(r.cita, { cita: r.cita, url: r.url, leido: r.leido, sp: new Map() });
    const sp = DB.byId.get(Number(id));
    if (sp) protoObras.get(r.cita).sp.set(sp.id, sp);
  }
  const protoList = [...protoObras.values()].sort((a, b) => a.cita.localeCompare(b.cita, "es"));
  const protoIncompletas = new Set(proto?.meta?.citas_incompletas || []);
  const pdfRes = pdfc?.meta?.resumen || {};
  const lowPdf = Object.entries(pdfRes).filter(([, r]) => r.especies_citadas && r.localizadas_en_pdf / r.especies_citadas < 0.5);
  const noLoc = DB.species.filter((s) => !DB.locatedIds.has(s.id)).length;
  const M = DB.meta;
  const evCount = {};
  for (const [id, e] of Object.entries(ev.raw.species)) if (DB.byId.get(Number(id))?.cuenta) for (const k of Object.keys(e)) evCount[k] = (evCount[k] || 0) + 1;
  // Plantas vasculares amenazadas: entradas de la lista del Libro Rojo frente a especies del explorador
  // (contadas por lista_roja_2020.py → meta.libro_rojo_lista)
  const LRL = M.libro_rojo_lista || {};
  let amenTxt = "";
  if (LRL.amenazadas_entradas && LRL.amenazadas_especies != null) {
    const sinCruce = LRL.amenazadas_entradas_sin_cruce || 0;
    const repetidas = LRL.amenazadas_entradas - sinCruce - LRL.amenazadas_especies;
    const partes = [
      sinCruce && `${fmt(sinCruce)} nombre${sinCruce === 1 ? "" : "s"} de la lista no corresponde${sinCruce === 1 ? "" : "n"} a ninguna especie aceptada en la WCVP`,
      repetidas > 0 && `${fmt(repetidas)} ${repetidas === 1 ? "es una variedad, subespecie o sinónimo" : "son variedades, subespecies o sinónimos"} de una especie que ya está contada`,
    ].filter(Boolean);
    amenTxt = ` El libro cuenta ${fmt(LRL.amenazadas_entradas)} plantas vasculares amenazadas (p. 74); en este explorador son ${fmt(LRL.amenazadas_especies)} especies${partes.length ? `, porque ${partes.join(" y ")}` : ""}.`;
  }
  // Pares «Sin desglose» por estado, contados de evidencia.json (nunca un texto fijo)
  const resEst = {};
  for (const e of Object.values(ev.raw.species)) for (const st of e.res || []) resEst[st] = (resEst[st] || 0) + 1;
  const resEstTxt = Object.entries(resEst).sort((a, b) => b[1] - a[1] || (STATES[a[0]] || a[0]).localeCompare(STATES[b[0]] || b[0], "es"))
    .map(([st, n]) => `${fmt(n)} en ${STATES[st] || st}`).join(", ").replace(/, ([^,]*)$/, " y $1");
  const srcCount = M.fuentes.map((_, i) => DB.species.filter((s) => s.src.includes(i)).length);
  const obras = [...idx.values()].sort((a, b) => a.cita_completa.localeCompare(b.cita_completa, "es"));
  const m = ev.raw.meta;
  const nEnd = DB.species.filter((s) => s.bio === 0).length;
  const incompletas = obras.filter((o) => (o.estados_sin_poligono || []).length);
  const descGbif = descIdx && /GBIF/.test(descIdx.meta?.fuente || "");
  // Respaldo de la presencia (respaldo.json → sp.resp; niveles en config.js → RESPALDO_NIVELES)
  const respN = {};
  for (const s of DB.todas) if (s.resp != null) respN[s.resp] = (respN[s.resp] || 0) + 1;
  const respDoc = {};
  for (const r of Object.values(resp?.species || {})) if (r.n === 2 && r.d) respDoc[r.d] = (respDoc[r.d] || 0) + 1;
  // Especies que POWO registra en Venezuela y la bibliografía cuestiona (respaldo.json → n = 1 con q)
  const nPowoCuest = Object.values(resp?.species || {}).filter((r) => r.n === 1 && r.q).length;
  const iWcvp = (M.fuentesRaw || []).findIndex((f) => /WCVP/.test(f));
  const nPowoNativas = iWcvp < 0 ? null : DB.species.filter((s) => s.src.includes(iWcvp) || s.powoPost?.e === "n").length;
  const RM = resp?.meta || {};
  const presencia = EVIDENCE.filter((e) => e.presence).length;

  root.innerHTML = `<div class="page prose-page">
    <header class="page-head"><h1>Fuentes y método</h1>
      <p class="lead-sm">Este explorador reúne catálogos, colecciones de herbario, inventarios publicados y listas rojas sobre las plantas vasculares de Venezuela: helechos, licófitos, gimnospermas y plantas con flor. <strong>Cada dato conserva su origen</strong>: ninguna fuente se mezcla con otra, y cualquier cifra se puede rastrear hasta la obra o el registro que la sostiene.</p>
      <div class="kpis-met">
        <div><b>${fmt(DB.species.length)}</b><span>especies aceptadas</span></div>
        <div><b>${fmt(nEnd)}</b><span>endémicas de Venezuela</span></div>
        <div><b>${fmt(m.puntos_gps_total)}</b><span>coordenadas de herbario y observación</span></div>
        <div><b>${fmt(obras.length)}</b><span>obras florísticas regionales</span></div>
        <div><b>${fmt(protoList.length)}</b><span>protólogos y revisiones taxonómicas</span></div>
      </div>
      ${DB.cuestionadas.length ? `<p class="small muted">${notaSinContar(DB.cuestionadas.length, `#/especies?resp=${respSinContar()}`)} (sección ${num("respaldo")}).</p>` : ""}</header>

    <section class="claves"><h2>Cinco principios del método</h2>
      <ol class="claves-list">
        <li><b>Nombres normalizados según POWO/WCVP.</b> Una misma especie puede figurar con nombres distintos en obras de distintas épocas. Cada nombre se remite al nombre aceptado en POWO/WCVP (Jardines Botánicos de Kew), y la especie se cuenta una sola vez. El explorador no propone ni modifica nombres.</li>
        <li><b>Cada dato conserva su fuente.</b> Los registros de Hokche et al. (2008), de los herbarios y de cada obra regional se guardan y se muestran por separado; nunca se fusionan. En el mapa y en las fichas se puede elegir qué fuentes ver.</li>
        <li><b>Presencia y presencia potencial son cosas distintas.</b> Hay presencia cuando un registro (una coordenada de herbario o la cita de una obra para el estado) sitúa la especie en el lugar. Una especie «potencial» no tiene ningún registro en el lugar: solo es compatible con él por su estado y su altitud, y nunca se cuenta como presente.</li>
        <li><b>Cada especie tiene un nivel de respaldo.</b> Va del 1 (la reconoce POWO en Venezuela) al 4 (la bibliografía cuestiona el nombre en el país) y dice qué fuente sostiene su presencia (sección ${num("respaldo")}).</li>
        <li><b>Todo es verificable.</b> Cada dato tomado de una obra lleva su cita y su página, y el código y las tablas de curación son públicos (sección ${num("codigo")}).</li>
      </ol>
      <p class="small muted">Cada sección empieza con un resumen («En pocas palabras»). El método completo de cada paso se abre en «Detalle técnico».</p>
    </section>

    <nav class="toc toc-grupos">${SECCIONES.map(([g, s]) => `<div><span>${g}</span>${s.map(([id, l]) => `<a href="#" data-to="${id}">${num(id)}. ${l}</a>`).join("")}</div>`).join("")}</nav>

    <section id="construccion">${h2("construccion")}
      ${enPocas("el explorador no produce datos propios. Recopila los registros de cada fuente, remite cada nombre a su nombre aceptado en POWO/WCVP, guarda cada registro con su fuente y, con ellos, arma el mapa, las fichas, los informes de área y las descargas.")}
      <p>«Hokche et al. (2008) citan esta especie en Mérida» y «este ejemplar se recolectó en estas coordenadas» son dos datos distintos, y así se muestran.</p>
      ${diagramaFlujo()}
    </section>

    <section id="nombres">${h2("nombres")}
      ${enPocas(`el explorador no propone ni modifica nombres: los nombres de todas las fuentes se normalizan según la <strong>${esc(refName("wcvp"))}</strong>, la lista mundial de los Jardines Botánicos de Kew que publica ${esc(refName("powo"))}. Cada especie aparece con el nombre que POWO/WCVP acepta hoy.`)}
      <p>Si Hokche et al. (2008) o una obra regional usan un nombre que POWO/WCVP trata hoy como sinónimo, la especie se cuenta bajo el nombre aceptado y el nombre de la fuente sigue siendo buscable. Tras esta normalización, el explorador reúne <strong>${fmt(DB.species.length)}</strong> especies aceptadas y <strong>${fmt(DB.synonyms.length)}</strong> <a href="#/sinonimos">sinónimos</a>.</p>
      <p><b>Grupos de plantas.</b> La familia de cada especie es la de POWO/WCVP. Las familias se reúnen en grupos según ${esc(refIn("apg4"))} para las plantas con flores y ${esc(refIn("ppg1"))} para los helechos y los licófitos. Las antiguas «dicotiledóneas» no figuran porque no son un grupo natural: la mayoría son eudicotiledóneas, y las demás son magnólidas (laureles, anonas, pimientas) u otras líneas. «Otras angiospermas» tampoco es un grupo natural: reúne las familias que quedan fuera de los tres grandes grupos, como los nenúfares. La revisión ${esc(refIn("apg5"))} conserva la mayor parte de esa clasificación y todavía no se ha incorporado aquí.</p>
      ${detalle(`<ul class="plain-list">
        <li><b>La WCVP es el criterio de referencia.</b> Si la WCVP (y POWO, que la publica) trata dos nombres como especies distintas, aquí también se consideran distintas, aunque una obra los trate como una sola.</li>
        <li><b>No se fuerza ningún nombre.</b> Un nombre que la WCVP deja «sin ubicar» no se une a ningún otro. Un nombre que no aparece en la WCVP solo se considera igual a otro casi idéntico de la misma familia (como mucho dos letras de diferencia), y la ficha lo avisa. Los nombres mal aplicados (<i>auct., non</i>) no se usan para cruzar.</li>
        <li><b>El autor del nombre es el de la WCVP</b>, con las abreviaturas normalizadas de IPNI. La ficha muestra aparte cómo figura la especie en Hokche et al. (2008), con el nombre, el autor, la publicación y la página tal como los imprime el libro, solo cuando el nombre o el autor difieren de los de la WCVP.</li>
        <li><b>Cada ficha tiene una dirección permanente</b>, basada en el identificador de POWO (<code>#/taxon/powo:…</code>), que no cambia cuando se añaden especies.</li>
        <li><b>Los híbridos llevan el signo «×».</b> Delante del género indica un cruce entre géneros; delante del epíteto, entre especies. La ficha nombra a los padres según la WCVP.</li>
      </ul>
      <p>Bases de datos nacionales del proyecto y número de especies que registra cada una para Venezuela (una misma especie puede estar en varias):</p>
      <div class="table-wrap"><table class="data-table"><thead><tr><th>Base de datos</th><th>Especies que registra</th></tr></thead><tbody>
        ${M.fuentes.map((f, i) => `<tr><td>${evBadge(evidenceDef(`src${i}`))}</td><td>${fmt(srcCount[i])}</td></tr>`).join("")}
      </tbody></table></div>`)}
    </section>

    ${seccionEstatus({ M, invas, duda })}

    ${resp ? seccionRespaldo({ respN, respDoc, nPowoNativas, RM, nPowoCuest }) : ""}

    <section id="evidencia">${h2("evidencia")}
      ${enPocas("los registros difieren en precisión. Una coordenada da el punto de recolección; la cita de una obra o la etiqueta de un ejemplar dan solo el estado; la presencia potencial no se apoya en ningún registro del lugar. El explorador muestra cada tipo por separado, ordenados del más preciso al menos preciso.")}
      ${diagramaEvidencia()}
      <p>En el mapa, las fuentes se leen en cuatro grupos: el <b>Nuevo Catálogo de la Flora Vascular de Venezuela</b> ${esc(refParen("catalogo"))}, los <b>herbarios</b>, la <b>bibliografía</b> (floras, inventarios, revisiones de especialistas y los lugares que citan las listas rojas) y, aparte, las plantas <b>posibles, dudosas y cultivadas</b>. Cada grupo se abre para ver y marcar sus fuentes una a una. La WCVP no aparece porque solo da la distribución por país. Los registros dudosos se pueden añadir, pero nunca cuentan como presencia.</p>
      ${detalle(`<p>${fmt(EVIDENCE.length)} tipos de evidencia, ${fmt(presencia)} de ellos de presencia. La columna «Especies» cuenta las especies con al menos un registro de ese tipo en todo el país.</p>
        <div class="table-wrap"><table class="data-table"><thead><tr><th>Evidencia</th><th>Qué significa</th><th>Especies</th></tr></thead><tbody>
          ${EVIDENCE.map((e) => `<tr><td>${evBadge(e)}</td><td class="small">${esc(e.desc)}</td><td>${evCount[e.key] != null ? fmt(evCount[e.key]) : "<span class=\"muted\">según el área</span>"}</td></tr>`).join("")}
        </tbody></table></div>`, "Ver todos los tipos de evidencia y cuántas especies tiene cada uno")}
    </section>

    <section id="areas">${h2("areas")}
      ${enPocas("para cualquier zona de Venezuela (un estado, un área protegida, una cuenca, una formación vegetal o un polígono propio), el explorador lista las especies con registros en ella e indica, para cada una, qué tipo de registro la sitúa allí.")}
      <p>Para los cálculos, Venezuela está dividida en pequeñas piezas que combinan <b>estado</b>, <b>unidad de paisaje</b>, <b>franja de altitud de 200 m</b> y <b>formación vegetal</b>, cada una con su superficie real. La zona elegida es la suma de sus piezas, y por eso se puede recortar por altitud o por tipo de vegetación.</p>
      ${diagramaArea()}
      <p>La regla clave es la del <b>estado completo</b>. El Nuevo Catálogo de la Flora Vascular de Venezuela (Hokche et al. 2008) y muchas obras regionales dicen en qué estado se ha registrado la especie, no en qué punto. Si la zona cubre un estado entero (al menos el 98 %), esos registros cuentan como presencia. Si lo cubre solo en parte, la especie queda como <b>potencial</b>, y solo cuando su rango de altitud coincide con el de la zona. Lo mismo vale para un inventario local: cuenta como hecho en la zona si al menos la mitad de su área de estudio está dentro; si entra menos, sus especies son potenciales, y si solo toca el límite (por ejemplo, el de una cuenca vecina), no se usa.</p>
      ${detalle(`<ul class="plain-list">
        <li><b>Obras regionales sin desglose por especie.</b> Si una obra da los mismos estados para todas sus especies (por ejemplo, una flora de varios estados), en un área solo cuentan las especies que otra fuente registra en ese estado, con altitud compatible; nunca la obra entera. Vale también si su área de estudio está en el mapa y pasa de un estado a otro: las plantas que ninguna otra fuente da en ese estado quedan como posibles.</li>
        <li><b>Altitud de cada especie.</b> La compatibilidad se mide con la altitud de la especie (la del Catálogo o, si falta, la de los ejemplares de GBIF o la de la bibliografía, y el sitio dice cuál), nunca con el rango de la obra entera.</li>
        <li><b>Resumen del área.</b> Al abrir un área, un texto describe su paisaje, su vegetación y su flora con los datos del mapa de formaciones vegetales y del modelo de elevación, siempre con la fuente de cada cifra; nada se escribe a mano para un área concreta.</li>
      </ul>`)}
    </section>

    <section id="conservacion">${h2("conservacion")}
      ${enPocas("la categoría de amenaza de cada especie es la del Libro Rojo de la Flora Venezolana (2020); la de la Lista Roja de la UICN se muestra aparte.")}
      <p><b>Estado de conservación.</b> La fuente principal es el ${esc(refName("libroRojo"))}: su lista roja completa se transcribió y se verificó entrada por entrada contra el libro impreso. Al lado, siempre por separado, se muestran la Lista Roja de la UICN (${esc(refIn("iucn"))}), la categoría de la edición anterior del Libro Rojo (${esc(refIn("libroRojo2003"))}) y la ${esc(refName("arbolesEndemicos"))}.${amenTxt}</p>
      ${detalle(`<ul class="plain-list">
        <li>Si el Libro Rojo evaluó una especie bajo varios nombres (sinónimos o variedades) con categorías distintas, se usa la de mayor amenaza y la ficha lo explica.</li>
        <li>Categorías de amenaza (las de la UICN, que usa también el Libro Rojo): ${["CR", "EN", "VU"].map((c) => `${c} = ${esc(CONS[c].label.toLowerCase())}`).join(", ")} son las amenazadas. En las cifras de especies amenazadas según el Libro Rojo se suman las que este da por extintas: ${["EX", "ER"].map((c) => `${c} = ${esc(CONS[c].label.toLowerCase())}`).join(", ")}. Las demás no cuentan como amenazadas: ${["NT", "LC", "DD"].map((c) => `${c} = ${esc(CONS[c].label.toLowerCase())}`).join(", ")}.</li>
      </ul>`)}
    </section>

    <section id="ecosistemas">${h2("ecosistemas")}
      ${enPocas(`el mapa de formaciones vegetales, el de unidades de paisaje y la categoría de riesgo de cada formación proceden del ${esc(refName("libroRojoEco"))}.`)}
      <p>De ese libro salen el mapa de las 20 formaciones vegetales naturales, el de unidades de paisaje y, con su página, la descripción breve de cada formación, su categoría de riesgo y su rango de altitud. Cuando el libro no da la altitud, el sitio lo dice y usa la del mapa sin sus extremos más escasos; para los arbustales tepuyanos se usa ${esc(refIn("huber1988"))}.</p>
      ${detalle(`<p>El mapa nacional es una generalización: en sus bordes hay zonas que caen fuera del rango de altitud propio de cada formación. Al analizar una formación sin fijar la altitud, se omiten en cada extremo las franjas de 200 m que suman menos del 2 % de su superficie, y el informe dice cuánta superficie se omitió. Fijar la altitud en «Afinar» anula esa regla.</p>
      <p>Por esa misma escala, el mapa no sirve para saber en qué ambiente vive una planta: la ficha solo dice las formaciones donde la cita la bibliografía. Al analizar una formación, un ejemplar cuenta solo si ninguna otra queda dentro del margen de error de su coordenada, y el informe dice cuántos se dejaron fuera.</p>`)}
    </section>

    <section id="fichas">${h2("fichas")}
      ${enPocas("las descripciones de las especies proceden de monografías y revisiones publicadas con licencia abierta; las fotografías, de registros publicados en GBIF. Cada texto y cada imagen se muestran con su autor, su obra y su licencia.")}
      <p><b>Descripciones.</b> ${descGbif
        ? `Proceden de monografías y revisiones taxonómicas publicadas con licencia abierta, reunidas por GBIF: ${fmt(descIdx.meta.con_descripcion)} especies tienen al menos una. Solo se toman la descripción de la planta y su hábitat, nunca distribuciones ni altitudes de otros países, y cada texto muestra su obra, su licencia y su idioma original. Los textos en inglés o portugués están traducidos al español (traducción automática, con el original al lado).`
        : "Las descripciones se están integrando desde monografías y revisiones taxonómicas publicadas con licencia abierta (GBIF), con su obra, su licencia y su idioma original."} Muchas se escribieron con plantas de otros países, por lo que las medidas o el hábitat pueden no coincidir del todo con las poblaciones venezolanas. Toda ficha enlaza además a POWO y a GBIF.</p>
      <p><b>Plantas de la Guayana venezolana.</b> La ficha resume, con su cita, lo que dice la <i>Flora of the Venezuelan Guayana</i> de cada planta: cómo es (en «Descripción») y en qué ambientes crece y, si la obra lo dice, en la cima, las laderas o la base de qué cerros (en «Ecología»). Los estados, la altitud y la lista de lugares están en las demás secciones de la ficha. No copia su texto: un programa busca en la obra datos sueltos (porte, altura, color de la flor, ambiente) y los escribe en español, con la página. Lo que la obra no dice, o no se leyó con seguridad, no aparece; antes de citar un dato, compruébalo en la obra.</p>
      <p><b>Obras venezolanas.</b> Para cada especie se indica en qué página la tratan las monografías, sinopsis y floras venezolanas integradas (${fmt(Object.keys(pdfRes).length)} obras indexadas).</p>
      <p><b>Imágenes.</b> Se consultan en GBIF al abrir cada ficha, solo con licencias Creative Commons, y se muestran con su autor, su licencia y un enlace al registro original. No se guardan copias.</p>
    </section>

    ${esfuerzo?.meta ? `<section id="esfuerzo">${h2("esfuerzo")}
      ${enPocas("el mapa divide el país en cuadros iguales y muestra dónde se han colectado y estudiado más plantas y dónde menos.")}
      <p>Las colectas de herbario y los estudios publicados se cuentan por separado. Se ve en el mapa, en el menú <a href="#/mapa?capas=esfuerzo">Exploración</a>.</p>
      ${detalle(metodoEsfuerzo(esfuerzo.meta, esfuerzo.features.length))}
    </section>` : ""}

    <section id="limites">${h2("limites")}
      ${enPocas("lo que conviene tener en cuenta al usar los datos.")}
      <ul class="plain-list">
        <li><b>Territorio estudiado.</b> ${esc(ESEQUIBO.nota)} El límite es el de la capa del ${esc(refIn("igvsbMunicipios"))}.</li>
        <li><b>La escala del estado.</b> El Nuevo Catálogo de la Flora Vascular de Venezuela (Hokche et al. 2008), los ejemplares de herbario sin coordenadas y la mayoría de la bibliografía solo dicen en qué estado está una planta. Por eso solo documentan la presencia en un área que cubre el estado entero; si lo cubre en parte (como casi todas las áreas protegidas y cuencas), la especie figura como potencial.</li>
        <li><b>Áreas muy pequeñas.</b> Al analizar una zona muy pequeña (por ejemplo, un polígono de 1 km²), la lista puede incluir especies que no están en ese lugar concreto, porque muchos registros solo indican el estado. Para áreas pequeñas, los registros con coordenadas son lo más fiable.</li>
        <li><b>La precisión de las coordenadas.</b> Se redondean a unos 110 m: un punto en el borde entre dos zonas puede caer en una u otra. No se usan como puntos las coordenadas de herbario con mucha incertidumbre, las que están a más de 1.000 m de todos los demás puntos de la especie (un frailejón a 100 m) ni las aproximadas: si la altitud que anotó el colector no cabe en ningún terreno alrededor de la coordenada, dentro de su margen de imprecisión (radio de incertidumbre, ${esc(refIn("georref"))}), la coordenada no marca el lugar de colecta. En ese caso el ejemplar cuenta en el estado de su etiqueta y su altitud se usa, porque es el dato tomado en el campo; solo se descarta una altitud de etiqueta atípica para la especie (más de 1.000 m lejos de todas las demás), probable errata.</li>
        <li><b>Errores de georreferenciación.</b> Si la coordenada de un ejemplar de GBIF o de PteridoPortal y el estado de su etiqueta no coinciden (manglares de Los Roques situados en Amazonas por un error de tecleo), el portal decide cuál está mal con pistas independientes: el ${esc(refName("catalogo"))}, los demás ejemplares de la especie, la altitud y la localidad. Si no puede decidirlo, el ejemplar no cuenta en ningún estado. Cada corrección se anota en la ficha («Distribución en Venezuela»), con su fuente. Los ejemplares de PteridoPortal sin coordenada cuentan en el estado de su etiqueta.</li>
        <li><b>Ejemplares sin coordenadas.</b> Muchas especies solo tienen ejemplares antiguos cuya etiqueta dice el estado y la localidad, pero no las coordenadas. Se revisan uno a uno, empezando por las endémicas sin ubicación, y cuentan en el estado de la etiqueta como fuente aparte. Si la localidad se puede situar con un margen de 10 km o menos, el mapa la muestra con un anillo: es un punto aproximado, no un registro GPS. La ficha copia la etiqueta y enlaza el registro.</li>
        <li><b>Especie de cada ejemplar.</b> GBIF une a veces en una sola especie nombres que POWO separa. En esos casos, el ejemplar cuenta para la especie que POWO da a su nombre (<i>Passiflora dispar</i> ya no se suma a <i>P. oerstedii</i>).</li>
        <li><b>Plantas cultivadas.</b> Los ejemplares de jardín botánico, vivero o arboreto no son presencia silvestre ni dan altitud: forman evidencias aparte, «Cultivada · herbario GBIF» y «Cultivada · herbario PteridoPortal», con su capa de puntos, fuera de los conteos por defecto.</li>
        
        <li><b>Especies sin ubicación.</b> ${fmt(noLoc)} especies están registradas para Venezuela, pero ninguna fuente confirma en qué estado ni en qué punto (a lo sumo tienen un registro dudoso o sin desglose). Se pueden listar con el filtro <a href="#/especies?ubic=no">«Sin ubicación precisa»</a>.</li>
        ${respN[3] ? `<li><b>Registros de herbario sin corroborar.</b> ${fmt(respN[3])} especies solo las documentan ejemplares de herbario que ninguna otra fuente corrobora (sección ${num("respaldo")}). Cuentan en todos los totales, pero hay que corroborar su identificación; la ficha lo avisa y se pueden listar con el filtro <a href="#/especies?resp=3">«${esc(RESPALDO_NIVELES[3].label)}»</a>.</li>` : ""}
        ${respN[4] ? `<li><b>Nombres cuestionados por la bibliografía.</b> ${fmt(respN[4])} especies figuran en Venezuela por ejemplares de herbario u obras que la bibliografía posterior corrige: el ${esc(refName("catalogo"))} las excluye, o una revisión dice que el nombre está mal aplicado (sección ${num("respaldo")}). No cuentan en ningún total; conservan su ficha, que lo avisa con la cita y la página, y se pueden listar con el filtro <a href="#/especies?resp=4">«${esc(RESPALDO_NIVELES[4].label)}»</a>.</li>` : ""}
        <li><b>Mapas a escala nacional.</b> Los mapas de formaciones vegetales y de paisaje sirven para comparar regiones, no para saber qué vegetación hay en una parcela concreta.</li>
        <li><b>Nombres comunes.</b> Un mismo nombre lo llevan a veces plantas muy distintas: el buscador las muestra todas, primero las que tienen ese nombre en más fuentes. Los nombres salen de obras venezolanas que los imprimen junto a la especie (entre ellas el ${esc(refName("pittier1926"))} y su ${esc(refName("pittier1939"))}, la <i>Flora de los Llanos</i> y la <i>Flora of the Venezuelan Guayana</i>), de estudios con comunidades pemón, warao, yanomami y kariña, de una nota del INCES Amazonas (nombre piaroa del copoazú) y de etiquetas de herbario, donde los escribió el colector; la ficha dice quién da cada uno, con su página o su ejemplar. Se copian como están escritos: en las obras escaneadas puede quedar alguna errata de lectura, sobre todo en los nombres indígenas. Los de la UICN van aparte, porque incluyen nombres usados en otros países.</li>
      </ul>
      ${detalle(`<ul class="plain-list">
        <li><b>Registros por revisar.</b> ${fmt(m.pares_residuo)} combinaciones de especie y estado aparecen en la distribución consolidada sin que ninguna fuente concreta las explique${resEstTxt ? `: ${esc(resEstTxt)}` : ""}. No se ocultan: se muestran con la etiqueta «Sin desglose» para auditarlas.</li>
        ${lowPdf.length ? `<li><b>Obras escaneadas.</b> En ${fmt(lowPdf.length)} ${lowPdf.length === 1 ? "obra" : "obras"} el PDF no tiene texto reconocible y no siempre se encuentra la página donde se cita cada especie.</li>` : ""}
        ${incompletas.length ? `<li><b>Áreas de estudio incompletas.</b> En ${fmt(incompletas.length)} ${incompletas.length === 1 ? "obra regional" : "obras regionales"}, el área de estudio dibujada no cubre todos los estados que la obra declara; allí se aplica la regla de estado y altitud.</li>` : ""}
        <li><b>Datos en mejora continua.</b> Se siguen incorporando bases de datos y obras, y revisando los registros existentes.</li>
      </ul>`, "Más límites, con cifras")}
    </section>

    <section id="glosario">${h2("glosario")}
      ${enPocas("los términos técnicos, en el sentido en que los usa el explorador.")}
      <dl class="glosario">${GLOSARIO.map(([t, d]) => `<dt>${t}</dt><dd>${d}</dd>`).join("")}</dl>
    </section>

    <section id="obras">${h2("obras", ` (${fmt(obras.length)})`)}
      ${enPocas("inventarios, catálogos y revisiones florísticas de regiones concretas de Venezuela de los que se tomaron especies. Cada cita se comprobó contra la propia obra.")}
      <p>«Especies» es el número de nombres de la obra que corresponden a una especie aceptada del explorador; «Nuevas» son las que no registra ninguna fuente nacional. Pasa el cursor sobre ⓘ para ver dónde se comprobó cada cita.</p>
      <div class="results-tools"><button type="button" class="btn-ghost" id="obras-csv">${ICONS.download} Descargar tabla</button></div>
      <div class="table-wrap"><table class="data-table obras"><thead><tr><th>Obra</th><th>Estados</th><th>Especies</th><th>Nuevas</th><th>Área de estudio en el mapa</th></tr></thead><tbody>
        ${obras.map((o) => `<tr><td>${esc(o.cita_completa)}${o.cita_verificacion ? ` <span class="muted" title="Verificación: ${esc(o.cita_verificacion)}">ⓘ</span>` : o.cita_provisional ? ` <span class="note-inline">cita sin verificar</span>` : ""}${/Cita incompleta/.test(o.cita_verificacion || "") ? ` <span class="note-inline">Cita incompleta: falta el rango de páginas, que no se ha podido comprobar.</span>` : ""}${safeUrl(o.url) ? ` <a href="${esc(safeUrl(o.url))}" target="_blank" rel="noopener">↗</a>` : ""}</td>
          <td>${(o.estados || []).map((s) => esc(STATES[s] || s)).join(", ")}</td><td>${fmt(o.n_en_base)}</td><td>${fmt(o.n_nuevas_para_portal)}</td><td>${o.tiene_poligono ? `<a href="#/mapa?capas=estados,zonas">Sí</a>` : `No · <a href="#/mapa?capas=estados,zonas&area=zonas:${esc(o.id_obra)}">ver sus plantas</a>`}</td></tr>`).join("")}
      </tbody></table></div>
    </section>

    <section id="protologos">${h2("protologos", ` (${fmt(protoList.length)})`)}
      ${enPocas("el <em>protólogo</em> es la publicación original de un nombre e indica dónde se recolectó su ejemplar tipo. Esa localidad, y la de los ejemplares que citan las revisiones taxonómicas, sitúa a la especie en un estado de Venezuela.")}
      <p>De cada obra se toma el estado de la localidad del ejemplar tipo y de los demás ejemplares que cite, con la altitud que imprime y la página. Se empezó por las especies que ninguna otra fuente ubica en un estado (las endémicas primero) y se amplía a claves y revisiones que documentan la especie en estados donde las demás fuentes no la registran. Hoy aportan la ubicación de ${fmt(proto?.meta?.con_estado ?? proto?.meta?.especies ?? 0)} especies.</p>
      ${detalle(`<ul class="plain-list">
        <li>Cada obra se leyó en la Biodiversity Heritage Library (a través de Internet Archive), en Plazi o en la propia revista, y la tabla dice dónde.</li>
        <li>Si la localidad puede estar en un estado o en el vecino (un río o un camino que cruza un límite), el estado se marca con «?» y no cuenta como presencia.</li>
        <li>Las obras que no dan estado se muestran igual en la ficha, sin contar como presencia.</li>
        <li>Si la obra sitúa el tipo fuera de Venezuela y POWO/WCVP da la especie como endémica, sigue siendo endémica (POWO manda) y la ficha lo explica.</li>
        <li>Cada cita se completó con la propia obra o con Crossref, IPNI, SciELO o el escaneo de la obra (título, volumen y páginas)${protoIncompletas.size ? `; ${fmt(protoIncompletas.size)} ${protoIncompletas.size === 1 ? "queda marcada como incompleta porque falta un dato" : "quedan marcadas como incompletas porque falta un dato"} que no se ha podido comprobar` : ""}.</li>
      </ul>`)}
      ${protoList.length ? `<div class="results-tools"><button type="button" class="btn-ghost" id="proto-csv">${ICONS.download} Descargar tabla</button></div>
      <div class="table-wrap"><table class="data-table obras"><thead><tr><th>Obra</th><th>Especies</th><th>Leída en</th></tr></thead><tbody>
        ${protoList.map((o) => `<tr><td>${esc(o.cita)}${protoIncompletas.has(o.cita) ? ` <span class="note-inline">Cita incompleta: falta un dato que no se ha podido comprobar.</span>` : ""}${safeUrl(o.url) ? ` <a href="${esc(safeUrl(o.url))}" target="_blank" rel="noopener">↗</a>` : ""}</td>
          <td>${[...o.sp.values()].map((s) => `<a href="${taxonHref(s)}"><i>${esc(s.name)}</i></a>`).join(", ")}</td><td class="small">${esc(o.leido || "")}</td></tr>`).join("")}
      </tbody></table></div>` : `<p class="muted">Aún no hay protólogos cargados.</p>`}
    </section>

    <section id="referencias">${h2("referencias")}
      ${enPocas(`referencias completas de las fuentes principales de datos, agrupadas por tema. Las obras regionales y los protólogos están en las secciones ${num("obras")} y ${num("protologos")}.`)}
      ${comoLeerCita()}
      ${referenciasAgrupadas(M)}
      <p class="small muted">Capas del mapa: ${LAYERS.map((l) => `${esc(l.label)} (${esc(l.citation.replace(/\.$/, ""))})`).join("; ")}.</p>
    </section>

    <section id="codigo">${h2("codigo")}
      ${enPocas("el código y las tablas de curación son públicos: cualquiera puede revisar cómo se obtuvo cada cifra, repetir el proceso y proponer correcciones.")}
      <p>El código y los datos curados del explorador están en GitHub: <a href="${REPO}" target="_blank" rel="noopener">${REPO.replace("https://", "")} ↗</a>. Las decisiones de curación (correcciones del Catálogo con su página, equivalencias de nombres, altitudes de obras y formaciones) están en tablas abiertas, cada una con su justificación.</p>
      <p>Los archivos de datos de esta web incluyen datos procesados de terceros (WCVP, GBIF, PteridoPortal, Lista Roja de la UICN, mapas del Geoportal de Provita, modelo de elevación SRTM del USGS y obras publicadas). Cada fuente conserva su licencia y sus condiciones de uso, y debe citarse como se indica en esta página. Todas las licencias están en la sección ${num("licencias")}.</p>
      <p><b>Cómo citar el explorador.</b></p>
      <p class="cita-bloque">${esc(citaProyecto())}</p>
      <p>Autor: ${esc(PROYECTO.nombre)} (<a href="https://orcid.org/${PROYECTO.orcid}" target="_blank" rel="noopener">ORCID ${PROYECTO.orcid} ↗</a>).</p>
      <p>Las tablas de datos de cada versión se descargan en <a href="${REPO}/releases" target="_blank" rel="noopener">GitHub ↗</a>.</p>
      <p>Cada ficha de especie trae su propia cita, con su dirección permanente y la fecha de consulta. Si usas un dato concreto, cita también su fuente.</p>
    </section>

    <section id="licencias">${h2("licencias")}
      ${enPocas("el trabajo propio se puede usar citando el explorador. Los datos tomados de otras fuentes siguen siendo de sus autores y conservan sus condiciones. Los que incluyen coordenadas de GBIF no pueden usarse con fines comerciales.")}
      ${LICENCIAS.map((g) => `<h3>${esc(g.grupo)}</h3><div class="table-wrap"><table class="data-table tabla-lic"><thead><tr><th>Contenido</th><th>Licencia</th><th>Condiciones</th></tr></thead><tbody>${g.filas.map((f) => `<tr><td>${esc(f.que)}${f.ref ? ` <span class="muted">(${esc(refIn(f.ref))})</span>` : ""}</td><td>${licenciaHTML(f)}</td><td>${esc(f.uso)}</td></tr>`).join("")}</tbody></table></div>`).join("")}
      <p><b>«No declarada»</b> significa que la copia usada no trae ninguna licencia de reutilización. No equivale a uso libre: para reutilizar ese material hay que consultar a su titular.</p>
      <p>Los datos se ofrecen tal como están, sin garantía de que estén completos o libres de errores. Las instituciones y los autores citados no participan en este sitio ni avalan su contenido. Si eres titular de algún material y consideras que no se usa correctamente, escribe a <a href="mailto:${esc(PROYECTO.correo)}">${esc(PROYECTO.correo)}</a>.</p>
      <p class="small muted">Licencias comprobadas en cada fuente el 27 de diciembre de 2026.</p>
    </section>
  </div>`;

  if (query.sec) document.getElementById(query.sec)?.scrollIntoView();   // enlace directo a una sección (#/fuentes?sec=…)
  $$(".toc a", root).forEach((a) => a.addEventListener("click", (e) => { e.preventDefault(); document.getElementById(a.dataset.to)?.scrollIntoView({ behavior: "smooth" }); }));
  $("#obras-csv", root).addEventListener("click", () => downloadCSV("obras_regionales.csv",
    ["id_obra", "cita_corta", "cita_completa", "verificacion_cita", "categoria", "estados", "n_en_base", "n_nuevas_para_portal", "tiene_poligono", "url"],
    obras.map((o) => [o.id_obra, o.cita_corta, o.cita_completa, o.cita_verificacion || "", o.categoria, (o.estados || []).join(" "), o.n_en_base, o.n_nuevas_para_portal, o.tiene_poligono ? 1 : 0, o.url])));
  $("#proto-csv", root)?.addEventListener("click", () => downloadCSV("protologos.csv", ["cita", "cita_incompleta", "url", "leido_en", "especies"],
    protoList.map((o) => [o.cita, protoIncompletas.has(o.cita) ? 1 : 0, o.url || "", o.leido || "", [...o.sp.values()].map((s) => s.name).join("; ")])));
}

// Glosario: solo términos que usa el explorador, con la definición que aplica el método.
const GLOSARIO = [
  ["Especie aceptada", "El nombre que la WCVP reconoce hoy como el correcto para una especie. Es el que encabeza cada ficha."],
  ["Sinónimo", "Otro nombre que se ha usado para la misma planta. Se puede buscar, pero la planta se cuenta bajo su nombre aceptado."],
  ["Autor del nombre", "Quien publicó el nombre científico (por ejemplo, «Kunth» o «Steyerm.»), abreviado según el Índice Internacional de Nombres de Plantas (IPNI)."],
  ["Ejemplar de herbario", "Una planta prensada y seca, conservada en una colección científica con su etiqueta: lugar, fecha y colector. Es la prueba material de que la planta creció en ese lugar."],
  ["Ocurrencia", "Un ejemplar u observación con las coordenadas del lugar donde se recolectó o se vio."],
  ["Protólogo", "Todo lo que se publicó junto con la descripción original de un nombre: el texto, las figuras y el ejemplar tipo."],
  ["Ejemplar tipo", "El ejemplar al que queda ligado un nombre científico. Los <i>paratipos</i> y el <i>material examinado</i> son otros ejemplares que cita la misma obra."],
  ["Nativa, introducida, cultivada", "Nativa: crece de forma natural en el país. Introducida: llegó por acción humana y vive sin cultivo. Cultivada: solo se conoce sembrada. Si Hokche et al. (2008) dicen «Nativa y cultivada» o «Introducida y cultivada», la ficha lo dice así."],
  ["Invasora", "Planta introducida que se extiende sola por ambientes naturales o seminaturales, según una obra citada en la ficha. Es una parte de las introducidas: que una planta sea introducida no basta para llamarla invasora."],
  ["Endémica", "Especie que, según la WCVP, solo crece de forma natural en Venezuela."],
  ["Presencia", "Hay un registro que sitúa la especie en el área: una coordenada, un ejemplar o una cita de una obra para un estado que el área cubre entero."],
  ["Potencial", "La especie podría estar en el área (la cita una obra en un estado que el área cubre solo en parte, o un estudio que entra en ella en menos de la mitad, y su altitud coincide), pero ningún registro lo confirma. Nunca cuenta como presencia."],
  ["Registro dudoso «?»", "La fuente no deja claro el estado (por ejemplo, una localidad en el límite entre dos estados). Se muestra, pero no cuenta como presencia."],
  ["Sin desglose", "Un estado de la distribución consolidada que ninguna fuente concreta explica. Se muestra para revisarlo, no cuenta como presencia."],
  ["Formación vegetal", "Un tipo de vegetación del mapa nacional (por ejemplo, bosques siempreverdes o herbazales tepuyanos), con su riesgo de desaparecer según el Libro Rojo de los Ecosistemas."],
  ["Unidad de paisaje", "Una región natural del país con relieve, clima y vegetación propios, según el mapa del Libro Rojo de los Ecosistemas."],
];

// Estatus biogeográfico: nombres de flora.json → meta.bio_statuses; subcategorías y textos de config.js
// (INVASORAS, BIO_ESTATUS). Cifras contadas de los datos.
function seccionEstatus({ M, invas, duda }) {
  const enDuda = duda ? DB.species.filter((s) => duda.species[String(s.id)]) : [];
  const n = (v) => DB.species.filter((s) => matchOne("bio", v, s)).length;
  const nuevas = DB.species.filter((s) => s.posterior);
  return `<section id="estatus">${h2("estatus")}
      ${enPocas("el estatus dice de dónde viene la planta: endémica, nativa, introducida o cultivada. Las invasoras son una parte de las introducidas. Cada especie tiene un solo estatus, que sigue a POWO/WCVP.")}
      <div class="table-wrap"><table class="data-table tabla-estatus"><thead><tr><th>Estatus</th><th>Qué significa</th><th>Especies</th></tr></thead><tbody>
        ${estatusOpciones().map(([v, l, sub]) => `<tr${sub ? ' class="sub"' : ""}><td>${sub ? esc(l) : `<span class="sw" style="background:${BIO_ESTATUS[v].color}"></span> <b>${esc(l)}</b>`}</td><td class="small">${esc(sub ? INVASORAS[v.split(".")[1]].explica : BIO_ESTATUS[v].explica)}</td><td><a href="#/especies?bio=${v}">${fmt(n(v))}</a></td></tr>`).join("")}
      </tbody></table></div>
      <p class="small muted">Las subcategorías ya están contadas dentro de su estatus.</p>
      <p><b>${esc(ESTATUS_SIN_CONFIRMAR.label)}.</b> Es lo que dice la ficha de las ${fmt(DB.cuestionadas.length)} especies que la bibliografía cuestiona y que no se cuentan. ${esc(ESTATUS_SIN_CONFIRMAR.explica)}</p>
      <p><b>Estatus y respaldo son preguntas distintas.</b> El estatus no dice si la presencia de la especie en Venezuela está bien documentada: eso lo dice el nivel de respaldo (sección ${num("respaldo")}). Una especie que POWO no registra en el país y que ninguna fuente da como introducida ni cultivada figura como nativa por defecto; si además su presencia está en duda, lo avisan su nivel de respaldo y su ficha.</p>
      <p><b>Endemismo.</b> Una especie es endémica de Venezuela cuando su distribución natural conocida está únicamente en el territorio venezolano (incluidas sus islas), según la WCVP/POWO. Si la WCVP la registra como nativa de otro país, no se presenta como endémica, aunque una obra nacional lo diga; la ficha explica la diferencia y cita la página de esa obra.</p>
      ${enDuda.length ? `<p><b>Endemismo en duda.</b> ${fmt(enDuda.length)} especies que POWO/WCVP da solo de Venezuela aparecen también en otro país en alguna de las obras leídas, entre ellas las listas nacionales de Colombia y Brasil (${fmt(duda.meta.solo_posible)}, solo como posibles). Siguen contando como endémicas, porque aquí manda POWO, y su ficha dice qué obra las cita fuera, dónde y en qué página.</p>
      ${detalle(`<p class="small">${enDuda.map((s) => `<a href="${taxonHref(s)}"><i>${esc(s.name)}</i></a>`).join(", ")}</p>`, "Ver la lista")}` : ""}
      ${nuevas.length ? `<p><b>Especies recién publicadas.</b> ${fmt(nuevas.length)} especies se publicaron después de la copia de la WCVP que usa el explorador, así que POWO aún no dice dónde viven. Se toman de la obra que las describe, con el nombre registrado en IPNI, y ${fmt(nuevas.filter((s) => s.bio === 0).length)} figuran como endémicas porque esa obra solo las conoce de Venezuela. La ficha de cada una lo avisa; cuando la WCVP las incluya, mandará ella: ${nuevas.map((s) => `<a href="${taxonHref(s)}"><i>${esc(s.name)}</i></a>`).join(", ")}.</p>` : ""}
      ${detalle(`<ul class="plain-list">
        <li>El asterisco de endemismo de una variedad no hace endémica a la especie: la nota de la ficha lo dice tal cual.</li>
        <li>En esas notas se citan además las listas nacionales de Colombia (${esc(refIn("paisCO"))}) y de Brasil (${esc(refIn("paisBR"))}) cuando registran la especie como nativa, con sus departamentos o estados (hoy en ${fmt(M.listas_vecinas?.notas_con_cita ?? 0)} de ${fmt(M.notas_endemismo_vetado ?? 0)} notas). Son solo una cita de apoyo: no cambian el endemismo ni el estatus (manda POWO) y no son evidencia de presencia en Venezuela. Un nombre de esas listas se une a la especie solo si es su nombre aceptado o un sinónimo de la WCVP que lleva a ella sola, y nunca si los autores no tienen ningún apellido en común (posible homónimo).</li>
        <li><b>Especies exóticas e invasoras.</b> La ficha indica, como fuente aparte, si el ${esc(refName("griis"))} (${esc(refIn("griis"))}) registra la especie como exótica en Venezuela y si la da como invasora (hoy ${fmt(M.griis?.cruzadas_flora ?? 0)} especies del explorador, ${fmt(Object.values(M.griis?.especies || {}).filter((v) => v[1]).length)} invasoras). El estatus sigue a POWO: cuando la WCVP registra la especie como nativa de Venezuela, la ficha muestra la marca de GRIIS y dice que el estatus es el de POWO. Solo si la WCVP no la registra en Venezuela, la marca de exótica de GRIIS la hace figurar como introducida (hoy ${fmt(M.griis?.estatus_por_griis?.length ?? 0)} especies).</li>
        ${invas ? `<li id="invasoras"><b>Invasoras y naturalizadas.</b> Son subcategorías de «Introducida / Naturalizada»: dicen cómo se comporta la planta en Venezuela según la bibliografía. Una planta invasora es siempre introducida, nunca nativa; si POWO da nativa una especie que una obra trata como invasora, figura aparte, dentro de las nativas. La fuente principal es ${esc(refIn("invasoras2021"))}, que solo incluye plantas introducidas que se reproducen solas y les da un grado de 1 a 5 (su lista deja fuera el grado 1 y las malezas que solo crecen en cultivos): ${Object.entries(GRADOS_INVASION).map(([g, t]) => `<b>${g}</b>, ${esc(t)}`).join("; ")}. Un «,5» indica invasividad intensa dentro del grado. Esa obra llama invasoras a todas; aquí la palabra se reserva para el grado 3 o más y para las que así llama otra fuente. Grupos: ${Object.entries(INVASORAS).filter(([k]) => invas.meta.clases[k]).map(([k, d]) => `<a href="#/especies?bio=${d.bio}.${k}">${esc(d.label.toLowerCase().replace("powo", "POWO"))}</a> (${fmt(invas.meta.clases[k])})`).join(", ")}. Además de esa obra se leyeron otras ${fmt(Object.keys(invas.meta.obras).length - 1)}, que la ficha cita con su página. Que una especie no figure en estos grupos no significa que no sea invasora: solo que estas obras no la citan.</li>` : ""}
        <li><b>Especies sin estatus en la WCVP.</b> Si la WCVP no registra una especie en Venezuela y la da como nativa solo fuera de la región neotropical (Sudamérica, Centroamérica, el Caribe y México), no puede ser nativa del país: figura como introducida, con una nota en la ficha (hoy ${fmt(M.griis?.estatus_fuera_neotropico?.length ?? 0)} especies, casi todas citadas en Hokche et al. 2008).</li>
      </ul>`)}
    </section>`;
}

// Sección del respaldo de la presencia de cada especie en Venezuela. Cifras de respaldo.json y flora.json;
// nombres y explicaciones de config.js → RESPALDO_NIVELES (nada escrito a mano aquí).
function seccionRespaldo({ respN, respDoc, nPowoNativas, RM, nPowoCuest }) {
  const total = DB.species.length;
  const U = RM.umbral_herbario || {};
  const vecinos = (RM.paises_vecinos || []).join(", ").replace(/, ([^,]*)$/, " y $1");
  const ex = RM.excluidas_filtro_herbario || {};
  const exCol = Object.entries(ex.por_coleccion || {}).map(([k, v]) => `${fmt(v)} de ${esc(k)}`).join(" y ");
  const docTxt = { obra: "solo por una obra", herbario: "solo por ejemplares de herbario", "obra y herbario": "por una obra y por ejemplares" };
  const docs = Object.entries(respDoc).map(([d, n]) => `${fmt(n)} ${docTxt[d] || esc(d)}`).join(", ").replace(/, ([^,]*)$/, " y $1");
  return `<section id="respaldo">${h2("respaldo")}
      ${enPocas("el explorador recoge toda especie que al menos una de sus fuentes registra en Venezuela: POWO/WCVP, Hokche et al. (2008), otra obra venezolana o ejemplares de herbario. Las que cuestiona la bibliografía (nivel 4) tienen ficha, pero no cuentan en ningún total. A cada especie se le asigna un nivel según la fuente que sostiene su presencia en el país o la obra que la cuestiona.")}
      <p>Por eso la lista es más larga que la de POWO: ${nPowoNativas != null ? `POWO da <b>${fmt(nPowoNativas)}</b> especies como nativas de Venezuela, y el explorador cuenta <b>${fmt(total)}</b>` : `el explorador cuenta <b>${fmt(total)}</b> especies`} (niveles 1 a 3). La diferencia son plantas introducidas o cultivadas y especies que documentan Hokche et al. (2008), otras obras venezolanas o los herbarios, pero que POWO no registra en el país.</p>
      ${diagramaRespaldo(respN)}
      <div class="table-wrap"><table class="data-table"><thead><tr><th>Nivel</th><th>Qué significa</th><th>Especies</th></tr></thead><tbody>
        ${nivelesRespaldo().map(([n, d]) => `<tr><td><b>${n}. ${esc(d.label)}</b></td><td class="small">${esc(d.explica)}${n === "2" && docs ? ` Documentadas ${docs}.` : ""}</td><td>${respN[n] ? `<a href="#/especies?resp=${n}">${fmt(respN[n])}</a>` : "0"}</td></tr>`).join("")}
      </tbody></table></div>
      ${detalle(`<ul class="plain-list">
        <li><b>Un ejemplar de herbario es un registro.</b> Por eso el herbario y la bibliografía venezolana van en el mismo nivel: las obras se basan, a su vez, en ejemplares. Para el nivel 2, el herbario necesita al menos ${fmt(U.ejemplares ?? 2)} ejemplares, ${fmt(U.gps ?? 1)} con coordenadas válidas, de una especie nativa en un país vecino${vecinos ? ` (${esc(vecinos)})` : ""} según POWO. Las listas nacionales de Colombia y Brasil no cuentan aquí: sirven para las notas de endemismo, pero no documentan la presencia en Venezuela. No basta si la bibliografía cuestiona el nombre en Venezuela: el ejemplar es justamente lo que está en duda.</li>
        <li><b>El nivel 4 no cuenta en los totales.</b> Sus ${fmt(DB.cuestionadas.length)} especies quedan fuera del número de especies del país, de cada estado, familia o zona, de los gráficos y del mapa. No se borran: se encuentran en el buscador, conservan su ficha con los ejemplares y la obra que las cuestiona, y se ven al marcar su nivel en el filtro «Respaldo de la presencia». Si una obra posterior las documenta en Venezuela, vuelven a contar.</li>
        <li><b>Se siguen las revisiones taxonómicas (nivel 4).</b> Si el ${esc(refName("catalogo"))} excluye un nombre de la flora de Venezuela (sección «Sinónimos y nombres excluidos»), o una revisión posterior dice que está mal aplicado en el país o excluye la especie, esa afirmación deja sin valor, como respaldo, a los ejemplares de herbario y a las obras anteriores o del mismo año que citan el nombre. Si una obra posterior a la afirmación vuelve a documentar la especie en Venezuela, cuenta esa obra, y la ficha muestra las dos. El Libro Rojo no basta para eso: evalúa el riesgo de extinción, no revisa la taxonomía. Si POWO registra la especie en Venezuela, sigue en el nivel 1 y cuenta como presente (POWO manda), pero la ficha lleva la etiqueta «${esc(CUESTIONADA_POWO.short)}» y una nota con la obra, la página y la frase${nPowoCuest ? ` (${fmt(nPowoCuest)} especies)` : ""}. También van al nivel 4 los nombres que una obra cita en Venezuela y que Kew solo da en otra región del mundo, si nada más los confirma (por ahora, uno: <i>Asplenium</i> × <i>sulcatum</i>, de la isla de Reunión). Un «registro dudoso» del Catálogo no es una exclusión: no anula ninguna obra, pero el herbario solo ya no basta para el nivel 2, y si nada más documenta la especie queda en el nivel 3, con la nota del Catálogo en la ficha.</li>
        <li><b>Sin corroborar no es lo mismo que ausente.</b> Las especies del nivel 3 cuentan en todos los totales del sitio, igual que las de los niveles 1 y 2. La ficha avisa de que hay que corroborar su identificación, con el número de ejemplares, si tienen coordenadas y la distribución que da POWO.</li>
        <li><b>Control de las colecciones de herbario.</b> Una especie que solo aportan GBIF o PteridoPortal, y que ni Hokche et al. (2008) ni otra fuente curada ni POWO registran en Venezuela, solo entra si POWO la da como nativa de Sudamérica o el Caribe. Si POWO la registra en Venezuela como introducida, entra siempre. Así se descartan ejemplares con una identificación o una etiqueta probablemente errónea (por ejemplo, helechos que POWO solo conoce en el Pacífico)${ex.especies ? `: hoy quedan fuera ${fmt(ex.especies)} especies${exCol ? ` (${exCol}; una especie puede venir de las dos)` : ""}. La lista, con el motivo de cada una, está en el repositorio (<code>${esc(ex.archivo || "")}</code>)` : ""}.</li>
        <li><b>El nivel resume; no sustituye a las fuentes.</b> Cada fuente sigue por separado en la ficha y en el mapa. El filtro «Respaldo de la presencia» del catálogo y del mapa permite ver o excluir cada nivel, y la descarga del catálogo incluye la columna <code>respaldo_presencia</code>.</li>
      </ul>`)}
    </section>`;
}

function referenciasAgrupadas(M) {
  const usadas = new Set(GRUPOS_REF.flatMap(([, ks]) => ks));
  const otras = Object.keys(REFS).filter((k) => !usadas.has(k));
  const grupos = [...GRUPOS_REF, ...(otras.length ? [["Otras", otras]] : [])];
  return grupos.map(([titulo, ks]) => {
    const items = ks.filter((k) => REFS[k]).map((k) => `<li>${enlazar(refFull(k, M))} <span class="muted">(${esc(refIn(k))})</span></li>`);
    return items.length ? `<h3>${esc(titulo)}</h3><ul class="ref-list">${items.join("")}</ul>` : "";
  }).join("");
}

// Texto de una cita con sus direcciones (DOI, web) como enlaces.
function enlazar(txt) {
  return esc(txt).replace(/https?:\/\/[^\s<]+[^\s<.,;)]/g, (u) => `<a href="${u}" target="_blank" rel="noopener">${u}</a>`);
}

// «Cómo leer una cita»: una referencia real de REFS, partida en sus elementos. Si la cita no tiene
// la forma esperada (autores. año. título. revista vol(núm): páginas. doi) no se muestra.
function comoLeerCita() {
  const c = REFS.huber1988?.completa || "";
  const m = /^(.+?\.) (\d{4})\. (.+?\.) (.+?) (\d+(?:\([^)]*\))?): ([\d-]+)\. (https:\/\/doi\.org\/\S+)$/.exec(c);
  if (!m) return "";
  const [, aut, anio, tit, rev, vol, pags, doi] = m;
  const partes = [["c-aut", aut, "Autor o autores"], ["c-anio", anio + ".", "Año de publicación"], ["c-tit", tit, "Título de la obra"],
    ["c-rev", rev, "Revista, con su abreviatura normalizada"], ["c-vol", `${vol}: ${pags}.`, "Volumen(número): páginas"], ["c-doi", doi, "Identificador permanente (DOI)"]];
  return `<figure class="cita-anotada"><p>${partes.map(([k, t]) => `<span class="${k}">${esc(t)}</span>`).join(" ")}</p>
    <figcaption>Cómo leer una cita, con una de las referencias del sitio. Las citas siguen el estilo de las revistas botánicas venezolanas (<i>Acta Botanica Venezuelica</i>, <i>Ernstia</i>):
      <ul>${partes.map(([k, , l]) => `<li><span class="${k}">■</span> ${l}</li>`).join("")}</ul>
      En el texto, la misma obra se cita como «${esc(refIn("huber1988"))}», y con la página si hace falta: «(${esc(refIn("huber1988"))}, p. 45)».</figcaption></figure>`;
}

// ---------------------------------------------------------------------------
// Dibujos (SVG en línea, escalables y legibles con o sin color)
function diagramaFlujo() {
  const cajas = [
    ["Fuentes", ["Catálogo nacional", "Herbarios (GBIF,", "PteridoPortal)", "Obras regionales", "Listas rojas"]],
    ["Nombres normalizados", ["Cada nombre se", "remite a su nombre", "aceptado en", "POWO / WCVP"]],
    ["Cada dato con su fuente", ["Cada registro se", "guarda junto con", "la fuente de la", "que procede"]],
    ["Resultados", ["Mapa", "Fichas de especie", "Informes de área", "Descargas CSV"]],
  ];
  const w = 170, gap = 34, x0 = 10;
  return `<figure class="diagrama"><svg viewBox="0 0 ${x0 * 2 + cajas.length * w + (cajas.length - 1) * gap} 170" role="img" aria-label="Integración de las fuentes: fuentes, nombres normalizados según POWO/WCVP, registros con su fuente y resultados">
    <defs><marker id="fl" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#6f9a24"/></marker></defs>
    ${cajas.map(([t, ls], i) => {
      const x = x0 + i * (w + gap);
      return `<rect x="${x}" y="10" width="${w}" height="150" rx="8" fill="${i === 2 ? "#eef5dd" : "#fff"}" stroke="#97bd3d" stroke-width="1.5"/>
        <text x="${x + w / 2}" y="38" text-anchor="middle" class="d-t">${i + 1}. ${t}</text>
        ${ls.map((l, j) => `<text x="${x + w / 2}" y="${66 + j * 20}" text-anchor="middle" class="d-s">${l}</text>`).join("")}
        ${i < cajas.length - 1 ? `<line x1="${x + w + 3}" y1="85" x2="${x + w + gap - 4}" y2="85" stroke="#6f9a24" stroke-width="2" marker-end="url(#fl)"/>` : ""}`;
    }).join("")}
  </svg><figcaption>Recorrido de cada registro desde su fuente hasta el explorador.</figcaption></figure>`;
}

function diagramaEvidencia() {
  const filas = [
    ["#6c9a1f", "Coordenada dentro de la zona", "Un ejemplar de herbario u observación con sus coordenadas (GBIF, PteridoPortal)", "presencia"],
    ["#c8553d", "Obra regional de la zona", "Un inventario con al menos la mitad de su área de estudio dentro de la zona", "presencia"],
    ["#d9a21b", "Ejemplar de herbario por estado", "Recolectado en un estado que la zona cubre entero, según su etiqueta o coordenada", "presencia"],
    ["#2f6fb5", "Catálogo u obra por estado", "La obra cita la especie en un estado que la zona cubre entero", "presencia"],
    ["#b9b9ae", "Potencial (estado + altitud)", "Citada en un estado que la zona cubre solo en parte, con altitud compatible", "presencia no confirmada"],
  ];
  const h = 46;
  return `<figure class="diagrama"><svg viewBox="0 0 760 ${filas.length * h + 40}" role="img" aria-label="Tipos de registro, del más preciso al menos preciso sobre la ubicación">
    <text x="10" y="18" class="d-s" fill="#555">más preciso</text>
    <text x="10" y="${filas.length * h + 34}" class="d-s" fill="#555">menos preciso</text>
    <line x1="34" y1="26" x2="34" y2="${filas.length * h + 18}" stroke="#bbb" stroke-width="2"/>
    ${filas.map(([c, t, s, p], i) => {
      const y = 26 + i * h;
      const no = p !== "presencia";
      return `<rect x="50" y="${y}" width="700" height="${h - 8}" rx="6" fill="${no ? "#f4f4f0" : "#fff"}" stroke="${c}" stroke-width="1.5"${no ? ' stroke-dasharray="5 3"' : ""}/>
        <rect x="50" y="${y}" width="10" height="${h - 8}" rx="3" fill="${c}"/>
        <text x="72" y="${y + 16}" class="d-t">${t}</text>
        <text x="72" y="${y + 32}" class="d-s">${s}</text>
        <text x="740" y="${y + 24}" text-anchor="end" class="d-tag" fill="${no ? "#9a3b2a" : "#3e5f12"}">${p}</text>`;
    }).join("")}
  </svg><figcaption>Los cuatro primeros documentan la presencia de la especie en la zona, con distinto grado de precisión. El último solo indica que podría encontrarse allí: nunca se cuenta como presencia.</figcaption></figure>`;
}

function diagramaArea() {
  // Izquierda: piezas de la zona (estado × paisaje × altitud × formación). Derecha: estado completo / en parte.
  const cel = [];
  const colores = ["#cfe3a6", "#a9cd6a", "#e4d9a8", "#b9d6c9"];
  for (let r = 0; r < 5; r++) for (let c = 0; c < 7; c++) {
    const dentro = (c - 3) ** 2 / 9 + (r - 2) ** 2 / 4 <= 1.05;
    cel.push(`<rect x="${20 + c * 30}" y="${30 + r * 26}" width="28" height="24" fill="${dentro ? colores[(r + c) % 4] : "#f2f2ee"}" stroke="#fff"/>`);
  }
  return `<figure class="diagrama"><svg viewBox="0 0 800 220" role="img" aria-label="La zona se divide en piezas; un estado cubierto por completo aporta presencia y uno cubierto en parte solo especies potenciales">
    <text x="20" y="20" class="d-t">La zona se divide en piezas</text>
    ${cel.join("")}
    <ellipse cx="125" cy="95" rx="100" ry="58" fill="none" stroke="#3e5f12" stroke-width="2" stroke-dasharray="6 4"/>
    <text x="20" y="182" class="d-s">Cada pieza combina estado, paisaje,</text>
    <text x="20" y="200" class="d-s">altitud y vegetación</text>

    <text x="300" y="20" class="d-t">Estado cubierto entero (≥ 98 %)</text>
    <path d="M310,40 L420,34 L440,90 L400,140 L320,130 Z" fill="#dcebbf" stroke="#6f9a24" stroke-width="1.5"/>
    <path d="M300,30 L455,26 L460,150 L300,150 Z" fill="none" stroke="#3e5f12" stroke-width="2" stroke-dasharray="6 4"/>
    <text x="300" y="182" class="d-s">Sus registros por estado</text>
    <text x="300" y="200" class="d-s" fill="#3e5f12">cuentan como presencia</text>

    <text x="540" y="20" class="d-t">Estado cubierto en parte</text>
    <path d="M550,40 L710,34 L740,100 L690,150 L560,140 Z" fill="#f0f0ea" stroke="#999" stroke-width="1.5"/>
    <path d="M570,60 L650,55 L660,120 L575,125 Z" fill="#dcebbf" stroke="#3e5f12" stroke-width="2" stroke-dasharray="6 4"/>
    <text x="540" y="182" class="d-s">Sus registros por estado solo dan</text>
    <text x="540" y="200" class="d-s" fill="#9a3b2a">especies potenciales, si la altitud coincide</text>
  </svg><figcaption>A la izquierda, la zona analizada (línea discontinua) formada por piezas. A la derecha, la regla del estado completo.</figcaption></figure>`;
}

// Niveles de respaldo: una barra por nivel, proporcional al número de especies (respaldo.json).
// Los niveles con aviso (los que hay que corroborar) van en color cálido y con borde discontinuo.
function diagramaRespaldo(respN) {
  const niveles = nivelesRespaldo();
  const max = Math.max(1, ...niveles.map(([n]) => respN[n] || 0));
  const h = 40, x0 = 350, w = 370;
  return `<figure class="diagrama"><svg viewBox="0 0 800 ${niveles.length * h + 16}" role="img" aria-label="Número de especies en cada nivel de respaldo de su presencia en Venezuela">
    ${niveles.map(([n, d], i) => {
      const y = 8 + i * h, v = respN[n] || 0, bw = v ? Math.max(3, (v / max) * w) : 0, duda = !!d.aviso;
      return `<text x="${x0 - 12}" y="${y + 21}" text-anchor="end" class="d-t">${n}. ${esc(d.label)}</text>
        <rect x="${x0}" y="${y + 6}" width="${w}" height="22" rx="3" fill="#f4f4f0"/>
        ${bw ? `<rect x="${x0}" y="${y + 6}" width="${bw}" height="22" rx="3" fill="${d.color || "#999"}"${duda ? ' stroke="#7a3b10" stroke-dasharray="4 3"' : ""}/>` : ""}
        <text x="${x0 + bw + 8}" y="${y + 22}" class="d-tag" fill="#333">${fmt(v)}</text>`;
    }).join("")}
  </svg><figcaption>Especies por nivel. En el 1 y el 2 la presencia está documentada; en el 3 hay que corroborarla; en el 4 la bibliografía cuestiona el nombre, y por eso no cuentan en el total de especies.</figcaption></figure>`;
}
