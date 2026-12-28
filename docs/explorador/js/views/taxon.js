// Ficha de especie (inspirada en POWO): nomenclatura, distribución por fuente,
// distribución global WCVP, conservación, ecología, bibliografía y sinónimos.
import { DB, loadJSON, taxonHref, speciesFromArg, getFicha, getObras, getEcoFlora, getRespaldo, getInvasoras, norm, clave } from "../store.js";
import { dibujarEsequibo } from "../esequibo.js";
import { evidenceDef, orderedKeys } from "../evidence.js";
import { STATES, CONS, BASEMAPS, EVIDENCE, REFS, refFull, STATE_LIST_KEYS, COUNTED_KEYS, AUDIT_KEYS, EVIDENCE_BY_KEY, cuentaComoPresencia, refName, refIn, refCite, refParen, citaEnTexto, notaPosterior, synStatus, RESPALDO_NIVELES, NOMBRES_CUESTIONADOS, CUESTIONADA_DOCUMENTADA, ENDEMISMO_DUDA, CUESTIONADA_POWO, REGISTRO_DUDOSO, INVASORAS, gradoInvasion, citaFicha, enlacesAviso, PROYECTO, CORRECCIONES_GBIF, ESTATUS_CULTIVADA } from "../config.js";
import { $, $$, esc, safeUrl, fmt, nEspecies, sciName, sciAuth, consBadge, evBadge, toast, ICONS, loadVendor, mapTouchOptions, MAP_LOCALE } from "../ui.js";

let miniMap = null;
let renderTok = 0;   // una ficha que termina de cargar después de abrir otra no se pinta
const EV_RAMP = ["#f3f3ee", "#cfe39a", "#97bd3d", "#57891d", "#2e5410", "#1a330a"];

export function destroy() { renderTok++; if (miniMap) { miniMap.remove(); miniMap = null; } }
export async function update(ctx) { destroy(); await render(document.getElementById("view"), ctx); }

export async function render(root, { args }) {
  const sp = speciesFromArg(args[0]);
  const tok = ++renderTok;
  if (!sp) { root.innerHTML = `<div class="page"><div class="alert">Especie no encontrada.</div></div>`; return; }
  // Enlace antiguo con el id numérico: se reescribe a la dirección permanente (sin nueva entrada de historial)
  if (!String(args[0]).startsWith("powo:") && sp.powoId) history.replaceState(history.state, "", taxonHref(sp));
  document.title = `${sp.name} · Flora de Venezuela`;
  // Cabecera inmediata (solo datos de flora.json, ya en memoria) mientras llegan los archivos de la
  // ficha; se sustituye por la ficha completa, con el mismo contenido de siempre, al terminar la carga.
  root.innerHTML = `<div class="taxon-hero"><div class="page">
      <nav class="crumbs" aria-label="Clasificación">${esc(sp.clade)} › ${esc(sp.family)} › <i>${esc(sp.genus)}</i></nav>
      <h1>${sciName(sp.name)} ${sp.author ? `<span class="author">${esc(sp.author)}</span>` : ""}</h1>
    </div></div>
    <div class="page taxon-body taxon-skel" aria-busy="true"><div class="taxon-main"><div class="t-sec panel-loading"><div class="spinner"></div><p>Cargando la ficha…</p></div></div><aside class="taxon-side"><div class="side-card skel-map"></div></aside></div>`;
  loadVendor("maplibre").catch(() => null);   // el minimapa se descarga a la vez que los datos

  // getFicha: solo el bloque de esta especie, con cada fuente en la misma forma que su archivo completo
  const [ficha, obras, eco, desc, respaldoDB, invDB] = await Promise.all([
    getFicha(sp), getObras(), getEcoFlora().catch(() => null), getDescriptions(sp.id), getRespaldo(), getInvasoras(),
  ]);
  const { evidencia: ev, wcvp, fichas, pdfCitas: pdfc, conservacion: consDB, catalogoNombres: catNom, protologos: protoDB, ejemplaresEtiqueta: etqDB,
    correccionesGbif: corrDB, nombresComunes: vernDB, municipios: munDB, endemismoDuda: dudaDB, rasgosFvg: rasgosDB } = ficha;
  if (tok !== renderTok) return;
  const IV = invDB?.species[String(sp.id)] || null;   // citada como invasora (invasoras.json)
  const C = consDB?.species[String(sp.id)] || {};
  // Protólogo o literatura taxonómica: una entrada por lectura de la obra (protologos.json)
  const P = protoDB?.species[String(sp.id)] || [];
  // Endémica según POWO que otras obras citan también fuera del país (endemismo_en_duda.json)
  const ED = dudaDB?.species[String(sp.id)] || [];
  // Ejemplares sin coordenadas, con el estado de su etiqueta (ejemplares_etiqueta.json)
  const ET = etqDB?.species[String(sp.id)] || [];
  // Respaldo de la presencia en Venezuela (respaldo.json → sp.resp; config.js → RESPALDO_NIVELES)
  const R = respaldoDB?.species[String(sp.id)] || null;
  const RN = sp.resp != null ? RESPALDO_NIVELES[sp.resp] || null : null;
  const AV = RN?.aviso ? RN : null;
  const pdfRefs = new Map((pdfc?.species[String(sp.id)] || []).map(([obra, hits]) => [obra, hits]));
  const E = ev.species[String(sp.id)] || {};
  const W = wcvp?.taxa[String(sp.id)] || null;
  // Cómo figura en el Nuevo Catálogo: [nombre, autor, publicación, página], tal como lo imprime el libro
  const CN = catNom?.species[String(sp.id)] || [];
  const F = fichas?.species[String(sp.id)] || {};
  const M = DB.meta;
  // GRIIS Venezuela (flora.json → meta.griis.especies[powoId] = [nombre en GRIIS, 1 si invasora]): fuente aparte
  const G = M.griis?.especies?.[sp.powoId] || null;
  // «Nativa y cultivada», «Introducida y cultivada»… como lo imprime el Catálogo (meta.cultivada_catalogo)
  const CC = M.cultivada_catalogo?.[sp.powoId] || null;
  const bioLabel = CC && ESTATUS_CULTIVADA[sp.bio] ? ESTATUS_CULTIVADA[sp.bio] : M.bio_statuses[sp.bio];

  // Matriz estado × evidencia (dirigida por los datos de esta especie)
  const matrix = new Map();
  const put = (st, k, v = true) => { if (!matrix.has(st)) matrix.set(st, {}); matrix.get(st)[k] = v; };
  for (const k of STATE_LIST_KEYS) for (const st of E[k] || []) put(st, k);
  for (const k of COUNTED_KEYS) for (const [st, n] of Object.entries(E[k] || {})) put(st, k, n);
  for (const [obra, sts] of E.reg || []) for (const st of sts) { const cur = matrix.get(st)?.reg || []; put(st, "reg", [...cur, obra]); }
  const evKeys = orderedKeys(new Set([...matrix.values()].flatMap((o) => Object.keys(o))));
  const states = [...matrix.keys()].sort((a, b) => (STATES[a] || a).localeCompare(STATES[b] || b));
  // Estados con presencia: los que tienen alguna evidencia que no sea dudosa («?»), «Sin desglose» ni de
  // planta cultivada (config.js → cuentaComoPresencia), igual que el minimapa de la ficha (auditoría H03)
  const statesPres = states.filter((st) => Object.keys(matrix.get(st)).some(cuentaComoPresencia));
  const statesCult = states.filter((st) => !statesPres.includes(st) && Object.keys(matrix.get(st)).some((k) => EVIDENCE_BY_KEY[k]?.cultivated));
  const nSoloDud = states.length - statesPres.length - statesCult.length;
  const txtSoloDud = [
    nSoloDud ? `${fmt(nSoloDud)} entidad${nSoloDud === 1 ? "" : "es"} con cita dudosa o sin desglose, que no se cuenta${nSoloDud === 1 ? "" : "n"} como presencia` : "",
    statesCult.length ? `${fmt(statesCult.length)} entidad${statesCult.length === 1 ? "" : "es"} con registros de planta cultivada (${statesCult.map((st) => esc(STATES[st] || st)).join(", ")}), que no se cuenta${statesCult.length === 1 ? "" : "n"} como presencia silvestre` : "",
  ].filter(Boolean).join("; ");

  const endSources = [sp.endCat && refIn("catalogo"), sp.endLr && refIn("libroRojo"), sp.endPowo && refIn("wcvp")].filter(Boolean);
  // Especie publicada después de la copia de la WCVP: POWO aún no tiene su página
  const NP = sp.posterior;
  const powoUrl = sp.powoId && !NP ? `https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:${encodeURIComponent(sp.powoId)}` : null;
  const ipniUrl = sp.powoId ? `https://www.ipni.org/n/${encodeURIComponent(sp.powoId)}` : null;
  const gbif = enlaceGbif(ficha.gbifClaves?.species?.[sp.id]);
  const tropicosUrl = `https://www.tropicos.org/name/Search?name=${encodeURIComponent(sp.name)}`;
  const aviso = enlacesAviso(sp.name, location.href.split(/[?#]/)[0] + taxonHref(sp));
  const iucnUrl = sp.iuUrl ? `https://www.iucnredlist.org/species/${sp.iuUrl.split("/").map(encodeURIComponent).join("/")}` : null;

  const sections = [
    ["general", "Información general"],
    ["descripcion", "Descripción"],
    ["imagenes", "Imágenes"],
    ["venezuela", "Distribución en Venezuela"],
    ["global", "Distribución global"],
    ["conservacion", "Conservación"],
    ["ecologia", "Ecología"],
    ["bibliografia", "Bibliografía regional"],
    ["sinonimos", `Sinónimos (${sp.synonyms.length})`],
    ["fuentes", "Fuentes"],
    ["aviso", "Avisar de un error"],
  ];

  root.innerHTML = `
  <div class="taxon-hero">
    <div class="page">
      <nav class="crumbs" aria-label="Clasificación">
        <a href="#/especies?clade=${sp.cladeIdx}">${esc(sp.clade)}</a> ›
        <a href="#/familia/${encodeURIComponent(sp.family)}">${esc(sp.family)}</a> ›
        <a href="#/especies?genus=${encodeURIComponent(sp.genus)}"><i>${esc(sp.genus)}</i></a>
      </nav>
      <h1>${sciName(sp.name)} ${sp.author || W?.a ? `<span class="author">${esc(sp.author || W.a)}</span>` : ""}</h1>
      ${W?.pub ? `<p class="pub">Publicado por primera vez en <em>${esc(W.pub)}</em>${W.yr ? ` (${esc(W.yr)})` : ""}</p>` : NP ? `<p class="pub">Publicado por primera vez en <em>${esc(NP.pub)}</em></p>` : ""}
      <div class="status-line">
        <span class="pill pill-acc">${NP ? `Publicada en ${esc(NP.fecha.slice(0, 4))} · aún no está en la WCVP` : `Nombre aceptado · WCVP ${esc(refParen("wcvp"))}`}</span>
        <span class="pill bio-pill bio-${sp.bio}"${CC ? ` title="${esc(`${refIn("catalogo")}: «${CC[0]}»`)}"` : ""}>${esc(bioLabel)}</span>
        ${IV?.o && INVASORAS[IV.c] ? `<a class="pill ${INVASORAS[IV.c].cls}" href="#sec-general" title="${esc(INVASORAS[IV.c].explica)}">${esc(INVASORAS[IV.c].short)}</a>` : ""}
        ${ED.length ? `<a class="pill pill-warn" href="#sec-general" title="${esc(tituloDuda(ED))}">${esc(ENDEMISMO_DUDA.short)}</a>` : ""}
        ${G ? `<span class="pill ${G[1] ? "pill-doubt" : "pill-warn"}" title="${esc(`Según ${refIn("griis")}`)}">${G[1] ? "Exótica invasora" : "Exótica"} · GRIIS</span>` : ""}
        ${AV ? `<span class="pill ${AV.aviso.cls}" title="${esc(AV.explica)}">${esc(AV.label)}</span>` : ""}
        ${R?.q && R.n === 1 ? `<a class="pill ${CUESTIONADA_POWO.cls}" href="#sec-general" title="${esc(CUESTIONADA_POWO.titulo)}">${esc(CUESTIONADA_POWO.short)}</a>` : ""}
        ${sp.lr !== "NE" ? `<span class="pill-c">Libro Rojo ${consBadge(sp.lr, `${refName("libroRojo")}`)}</span>` : ""}
        ${sp.iu !== "NE" ? `<span class="pill-c">UICN ${consBadge(sp.iu, "UICN")}</span>` : ""}
      </div>
      ${nombresComunesObras(vernDB, sp)}
      ${sp.vern ? `<p class="vern-line">Nombres comunes que registra la UICN, también de otros países: ${esc(sp.vern)}</p>` : ""}
    </div>
    <nav class="taxon-tabs"><div class="page">${sections.map(([id, l]) => `<a href="#sec-${id}" data-sec="${id}">${esc(l)}</a>`).join("")}</div></nav>
  </div>

  <div class="page taxon-body">
    <div class="taxon-main">
      <section id="sec-general" class="t-sec">
        <h2>Información general</h2>
        ${AV && R && R.n !== 4 ? respaldoNotice(R, AV, W) : ""}
        ${R?.q ? cuestionadaBlock(R, RN, obras, sp, P) : ""}
        <dl class="facts">
          <dt>Estatus biogeográfico</dt><dd>${esc(bioLabel)}${CC ? `<br><span class="small">${esc(refIn("catalogo"))}${CC[1].length ? `, p. ${esc(CC[1].join(", "))}` : ""}: «${esc(CC[0])}».</span>` : ""}${endSources.length ? ` <span class="muted">(${endSources.map(esc).join("; ")})</span>` : ""}${NP ? `<br><span class="note">${esc(notaPosterior(NP, M.nombres_posteriores.wcvp_fecha))}</span>` : ""}${ED.length ? endemismoDudaBlock(ED) : notaFuera(sp, P)}${griisNota(G, sp, W)}${notaZonaCercana(sp, W, wcvp?.areas, M)}${invasoraBlock(IV, invDB, sp)}</dd>
          ${RN ? `<dt>Respaldo de la presencia</dt><dd>${esc(RN.label)} <a class="small" href="#/especies?resp=${sp.resp}">(ver todas)</a><br><span class="small muted">${esc(RN.explicaEspecie && estatusWcvp(W) ? RN.explicaEspecie.replace("{estatus}", estatusWcvp(W)) : RN.explica)}${R?.d ? ` Documentada por: ${esc(R.d)}.` : ""}</span></dd>` : ""}
          <dt>Familia</dt><dd><a href="#/familia/${encodeURIComponent(sp.family)}">${esc(sp.family)}</a></dd>
          <dt>Género</dt><dd><a href="#/especies?genus=${encodeURIComponent(sp.genus)}"><i>${esc(sp.genus)}</i></a> (${nEspecies((DB.genera.get(sp.genus) || []).length)} en Venezuela${sp.cuenta ? "" : ", sin contar esta"})</dd>
          <dt>Grupo</dt><dd>${esc(sp.clade)}</dd>
          ${nombreCatalogoBlock(CN, sp, W)}
          ${W?.hy ? `<dt>Origen híbrido</dt><dd>${esc(W.hy === "g" ? "Híbrido entre dos géneros (notogénero)" : "Híbrido entre dos especies (notoespecie)")}${W.hf || W.hfg ? `: ${formulaHibrido(W.hf || W.hfg)}` : ""} <span class="muted">(${esc(refIn("wcvp"))}${!W.hf && W.hfg ? "; fórmula del género" : ""})</span><br><span class="muted">El signo «×» del nombre lo indica.</span></dd>` : ""}
          <dt>Forma de vida</dt><dd>${formaDeVida(sp, W)}</dd>
          ${W?.cl ? `<dt>Clima donde vive</dt><dd>${esc(W.cl.charAt(0).toUpperCase() + W.cl.slice(1))} <span class="muted">${esc(refParen("wcvp"))}</span></dd>` : ""}
          <dt>Altitud</dt><dd>${altText(sp.altMin, sp.altMax)}${sp.altMin != null || sp.altMax != null ? ` <span class="muted">(todas las fuentes; ver «Altitud por fuente»)</span>` : ""}</dd>
          ${sp.note ? `<dt>Nota de curación</dt><dd>${esc(sp.note)}</dd>` : ""}
        </dl>
      </section>

      <section id="sec-descripcion" class="t-sec">
        <h2>Descripción</h2>
        ${resumenGuayana(sp, F, rasgosDB, obras)}
        ${descriptionBlock(sp, desc, powoUrl, gbif, obras, pdfRefs, pdfc)}
      </section>

      <section id="sec-imagenes" class="t-sec">
        <h2>Imágenes</h2>
        <div id="gbif-gallery" class="gallery"><p class="muted">Buscando imágenes con licencia abierta en GBIF…</p></div>
      </section>

      <section id="sec-venezuela" class="t-sec">
        <h2>Distribución en Venezuela</h2>
        ${!states.length ? `<div class="no-loc"><strong>Sin ubicación precisa en Venezuela.</strong> El taxón está registrado para el país en ${sp.src.map((i) => esc(M.fuentes[i])).join(", ")}, pero ninguna fuente cargada (${esc(refName("catalogo"))}, GBIF, PteridoPortal, bibliografía regional ni protólogos leídos) aporta un estado o una coordenada. <a href="#/especies?ubic=no">Ver todas las especies en esta situación</a>.</div>` : ""}
        <p class="sentence">${states.length ? `${statesPres.length ? `Presente en <strong>${fmt(statesPres.length)}</strong> de 24 entidades federales${txtSoloDud ? ` (más ${txtSoloDud})` : ""}` : `Sin presencia confirmada en ninguna entidad federal: solo ${txtSoloDud}`}, según ${fmt(evKeys.length)} tipo${evKeys.length === 1 ? "" : "s"} de evidencia${evKeys.length === 1 ? "" : ", uno por columna. La coordenada y el estado declarado de un mismo ejemplar van en columnas distintas"}.` : "Sin evidencia por estado."}</p>
        ${states.length ? `<div class="table-wrap"><table class="ev-matrix">
          <thead><tr><th>Estado</th>${evKeys.map((k) => { const d = evidenceDef(k); return `<th title="${esc(d.desc)}"><span class="sw" style="background:${d.color}"></span>${esc(d.short)}</th>`; }).join("")}</tr></thead>
          <tbody>${states.map((st) => `<tr><th><a href="#/mapa?area=estado:${st}&q=${encodeURIComponent(sp.name)}${sp.cuenta ? "" : `&resp=${sp.resp}`}">${esc(STATES[st] || st)}</a></th>${evKeys.map((k) => {
            const v = matrix.get(st)[k];
            if (v == null) return "<td></td>";
            if (k === "reg") return `<td class="yes" title="${esc(v.map((o) => obraCite(obras, o)).join("; "))}">${fmt(v.length)} obra${v.length > 1 ? "s" : ""}</td>`;
            if (typeof v === "number") return `<td class="yes">${fmt(v)} reg.</td>`;
            return `<td class="yes">✓</td>`;
          }).join("")}</tr>`).join("")}</tbody></table></div>` : ""}
        ${AUDIT_KEYS.filter((k) => evKeys.includes(k)).map((k) => `<p class="note">«${esc(evidenceDef(k).short)}»: ${esc(evidenceDef(k).desc)}</p>`).join("")}
        ${municipiosBlock(munDB, sp, obras, P)}
        ${correccionesBlock(corrDB?.species[String(sp.id)] || [], corrDB?.meta)}
        ${etiquetaBlock(ET, etqDB?.meta)}
        ${protologoBlock(P)}
        ${altitudeBySource(F, E, obras, P, ET)}
      </section>

      <section id="sec-global" class="t-sec">
        <h2>Distribución global</h2>
        ${W ? globalDist(W, wcvp.areas, sp) : NP ? `<p>${esc(notaPosterior(NP, M.nombres_posteriores.wcvp_fecha))}</p>` : `<p class="muted">Sin datos WCVP cargados.</p>`}
      </section>

      <section id="sec-conservacion" class="t-sec">
        <h2>Conservación</h2>
        <div class="cons-cards">
          <article class="cons-card">
            <h3>Libro Rojo de la Flora Venezolana</h3>
            ${CONS[sp.lr]?.noCode ? `<p class="cons-none">${esc(CONS[sp.lr].label)}</p>` : `<div class="cons-big" style="--c:${CONS[sp.lr]?.color}">${esc(sp.lr)}</div>
            <p>${esc(CONS[sp.lr]?.label || sp.lr)}</p>`}
            ${multiEval(sp) || (sp.lrExtra ? `<p class="muted">Categoría adicional: ${esc(sp.lrExtra)}</p>` : "")}
            ${sp.lrTrace ? `<p class="muted">${esc(sp.lrTrace)}</p>` : ""}
            ${redBookHistory(sp, C)}
            <p class="cite">Fuente: ${esc(refCite("libroRojo"))}.</p>
          </article>
          <article class="cons-card">
            <h3>Lista Roja de la UICN</h3>
            ${CONS[sp.iu]?.noCode ? `<p class="cons-none">${esc(CONS[sp.iu].label)}</p>` : `<div class="cons-big" style="--c:${CONS[sp.iu]?.color}">${esc(sp.iu)}</div>
            <p>${esc(CONS[sp.iu]?.label || sp.iu)}</p>`}
            ${sp.iuAcc ? `<p class="muted">Evaluada como: <i>${esc(sp.iuAcc)}</i>${sp.iuTipo ? ` (${esc(sp.iuTipo.toLowerCase())} en UICN)` : ""}</p>` : ""}
            ${iucnUrl ? `<p><a href="${iucnUrl}" target="_blank" rel="noopener">Ver evaluación en iucnredlist.org ↗</a></p>` : ""}
            <p class="cite">Fuente: ${esc(refCite("iucn"))}.</p>
          </article>
          ${C.arb ? endemicTreesCard(C.arb) : ""}
        </div>
      </section>

      <section id="sec-ecologia" class="t-sec">
        <h2>Ecología</h2>
        ${ecologyBlock(sp, F, eco, obras)}
      </section>

      <section id="sec-bibliografia" class="t-sec">
        <h2>Bibliografía regional</h2>
        ${(F.regionales || []).length ? `<ol class="biblio">${F.regionales.map((r) => {
          const o = obras.get(r.id);
          return `<li><p>${o ? `${esc(o.cita_completa)}${safeUrl(o.url) ? ` <a href="${esc(safeUrl(o.url))}" target="_blank" rel="noopener">Enlace ↗</a>` : ""}` : esc(r.id)}</p>
            ${pdfRefs.has(r.id) ? `<p class="small">Localizada en ${pageRefs(pdfRefs.get(r.id), pdfc)}</p>` : ""}
            <p class="muted">Citada como ${r.nombre_obra ? r.nombre_obra.split(/;\s*/).map((n) => sciName(n)).join("; ") : "—"}${r.states?.length ? ` · ${r.states.map((s) => esc(STATES[s] || s)).join(", ")}` : ""}${r.states_cult?.length ? ` · cultivada en ${r.states_cult.map((s) => esc(STATES[s] || s)).join(", ")} (no es presencia silvestre)` : r.cultivada ? " · cultivada según la obra (no es presencia silvestre)" : ""}${r.lugares?.length && o?.lugares ? ` · ${r.lugares.map((k) => esc(o.lugares[k]?.nombre || k)).join("; ")}` : ""}${r.alt_min != null || r.alt_max != null ? ` · ${altText(r.alt_min, r.alt_max)}` : ""}${r.notas ? ` · ${esc(r.notas)}` : ""}</p></li>`;
        }).join("")}</ol>` : `<p class="muted">La especie no aparece en las ${fmt(obras.size)} obras regionales indexadas.</p>`}
      </section>

      <section id="sec-sinonimos" class="t-sec">
        <h2>Sinónimos vinculados</h2>
        ${sp.synonyms.length ? `<p class="small muted">Autor de cada nombre según la WCVP ${esc(refParen("wcvp"))}. Sin autor: el nombre de la fuente no está tal cual en la WCVP (p. ej. una variante de grafía).</p>` : ""}
        ${sp.synonyms.length ? `<div class="table-wrap"><table class="syn-table"><thead><tr><th>Nombre</th><th>Estatus</th><th>Familia original</th><th>Registrado en</th></tr></thead><tbody>
          ${sp.synonyms.map((s) => `<tr><td>${sciAuth(s.name, s.author)}</td><td>${esc(synStatus(s.status))}</td><td>${esc(s.origFamily)}</td><td>${s.src.map((i) => esc(M.fuentes[i])).join(", ")}</td></tr>`).join("")}</tbody></table></div>`
          : `<p class="muted">Sin sinónimos en las fuentes nacionales.</p>`}
      </section>

      <section id="sec-fuentes" class="t-sec">
        <h2>Fuentes</h2>
        <p>Registrada para Venezuela en: ${sp.src.map((i) => evBadge(evidenceDef(`src${i}`))).join(" ")}</p>
        <ul class="links">
          ${powoUrl ? `<li><a href="${powoUrl}" target="_blank" rel="noopener">Plants of the World Online (POWO) ↗</a> <span class="muted">ID ${esc(sp.powoId)}</span></li>` : ""}
          ${ipniUrl ? `<li><a href="${ipniUrl}" target="_blank" rel="noopener">IPNI ↗</a></li>` : ""}
          <li>${gbif}</li>
          <li><a href="${tropicosUrl}" target="_blank" rel="noopener">Tropicos ↗</a></li>
          ${iucnUrl ? `<li><a href="${iucnUrl}" target="_blank" rel="noopener">UICN ↗</a></li>` : ""}
        </ul>
        <h3>Referencias citadas en esta ficha</h3>
        <ul class="biblio refs" id="refs-ficha"></ul>
        <p class="cite">Cita sugerida de esta ficha: ${esc(citaFicha(`${sp.name}${sp.author ? ` ${sp.author}` : ""}`, location.href.split("#")[0] + taxonHref(sp)))} Si usas un dato concreto, cita también su fuente.</p>
      </section>

      <section id="sec-aviso" class="t-sec">
        <h2>Avisar de un error</h2>
        <p>¿Ves un dato equivocado en esta ficha? Dinos cuál es y, si puedes, la obra o el ejemplar que lo corrige.</p>
        <ul class="links">
          <li><a href="${esc(aviso.correo)}">Avisar por correo</a> <span class="muted">${esc(PROYECTO.correo)}</span></li>
          <li><a href="${esc(aviso.github)}" target="_blank" rel="noopener">Avisar en GitHub ↗</a> <span class="muted">aviso público; hace falta una cuenta</span></li>
        </ul>
      </section>
    </div>

    <aside class="taxon-side">
      <div class="side-card">
        <div id="taxon-map" class="taxon-map"></div>
        <div class="map-legend-mini">
          <span>Nº de tipos de evidencia por estado:</span>
          <div class="ramp sm">${EV_RAMP.slice(1).map((c, i) => `<span style="background:${c}" title="${i + 1}"></span>`).join("")}</div>
          <div class="ramp-l"><span>1</span><span>${EV_RAMP.length - 1}+</span></div>
          ${evKeys.some((k) => evidenceDef(k).doubtful) ? `<span class="muted small">Contorno azul discontinuo: registro dudoso («?») del Nuevo Catálogo de la Flora Vascular de Venezuela o de un protólogo; no se cuenta como evidencia.</span>` : ""}
          ${evKeys.some((k) => evidenceDef(k).cultivated) ? `<span class="muted small">Contorno ocre punteado: planta cultivada (ejemplar de herbario, material de una revisión o planta cultivada según una obra regional); documenta el cultivo, no la presencia silvestre.</span>` : ""}
          <span id="gps-legend" class="muted small"></span>
        </div>
      </div>
      <div class="side-card facts-mini">
        <div><b>${fmt(statesPres.length)}</b><span>estados</span></div>
        <div><b>${fmt(Object.values(E.gg || {}).reduce((a, b) => a + b, 0) + Object.values(E.gp || {}).reduce((a, b) => a + b, 0))}</b><span>registros GPS</span></div>
        <div><b>${fmt((F.regionales || []).length)}</b><span>obras regionales</span></div>
        <div><b>${fmt(sp.synonyms.length)}</b><span>sinónimos</span></div>
      </div>
      <a class="btn-primary block" href="#/mapa?q=${encodeURIComponent(sp.name)}${sp.cuenta ? "" : `&resp=${sp.resp}`}&capas=estados,gps">Abrir en el mapa</a>
    </aside>
  </div>`;

  $$(".taxon-tabs a").forEach((a) => a.addEventListener("click", (e) => {
    e.preventDefault();
    document.getElementById(`sec-${a.dataset.sec}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
  }));
  referenciasFicha(root, invDB, IV, ED, obras);
  drawMap(ficha, matrix, sp.id);
  loadGallery(sp);
}

// Lista de referencias de la ficha: se busca en el propio texto cada cita corta de REFS (y de las obras de
// invasoras), así que toda cita «(Autor año)» tiene su referencia completa y no sobra ninguna. Las obras
// regionales y los protólogos llevan la suya en su sección.
function referenciasFicha(root, invDB, IV, ED, obras) {
  const ul = root.querySelector("#refs-ficha");
  if (!ul) return;
  const txt = root.querySelector(".taxon-hero").textContent + root.querySelector(".taxon-body").textContent;
  const citada = (corta) => txt.includes(corta) || txt.includes(citaEnTexto(corta));
  const refs = new Set(Object.keys(REFS).filter((k) => citada(refCite(k))).map((k) => refFull(k)));
  for (const [id] of IV?.o || []) if (invDB.meta.obras[id]) refs.add(invDB.meta.obras[id].cita);
  for (const e of ED) if (e.r) refs.add(e.r);
  // Obras de los nombres comunes que no citan la especie por estado: su referencia no está en otra sección
  for (const id of (root.querySelector(".vern-obras")?.dataset.obras || "").split(" ")) {
    const c = obras.get(id)?.cita_completa;
    if (c && !txt.includes(c)) refs.add(c);
  }
  ul.innerHTML = [...refs].sort((a, b) => a.localeCompare(b, "es")).map((r) => `<li class="cite">${esc(r)}</li>`).join("");
}

// Forma de vida con su fuente (flora.json, campo 26): la del Nuevo Catálogo; si el libro no la da, la de la WCVP.
// Si el Catálogo la da y la WCVP dice otra cosa, se muestran las dos, cada una con su cita.
function formaDeVida(sp, W) {
  const cita = (k) => ` <span class="muted">${esc(refParen(k))}</span>`;
  const wcvp = W?.lf ? `${esc(W.lf.charAt(0).toUpperCase() + W.lf.slice(1))}${cita("wcvp")}` : "";
  if (sp.habitSrc === 0) return `${esc(sp.habit)}${cita("catalogo")}${W?.lf && W.lf.toLowerCase() !== sp.habit.toLowerCase() ? `<br>${wcvp}` : ""}`;
  if (wcvp) return wcvp;
  if (sp.habit === "No especificado") return `Sin dato en el Nuevo Catálogo ${esc(refParen("catalogo"))} ni en la WCVP ${esc(refParen("wcvp"))}`;
  return `${esc(sp.habit)}${sp.habit === "Palma" ? ` <span class="muted">(por su familia, Arecaceae)</span>` : ""}`;
}

function respaldoNotice(R, RN, W) {
  const fnt = [
    R.g ? `${fmt(R.g)} registro${R.g === 1 ? "" : "s"} en GBIF` : "",
    R.p ? `${fmt(R.p)} registro${R.p === 1 ? "" : "s"} en PteridoPortal` : "",
  ].filter(Boolean).join(" y ");
  const gpsTxt = R.gps ? `${fmt(R.gps)} punto${R.gps === 1 ? "" : "s"} GPS válido${R.gps === 1 ? "" : "s"}` : "sin coordenadas GPS válidas";
  const geoTxt = W?.geo ? ` Según la WCVP, su distribución conocida es: ${esc(W.geo)}.` : "";
  return `<div class="respaldo-box ${RN.aviso.alertCls}"><strong>${esc(RN.label)}: hay que corroborarla.</strong> POWO/WCVP no registra esta especie en Venezuela y ninguna obra venezolana de las consultadas la cita; la documentan únicamente ${fnt || "registros de herbario"} (${gpsTxt}; ${esc(R.m)}).${geoTxt} ${esc(RN.aviso.nota)}</div>`;
}

// Nombre cuestionado por la bibliografía (respaldo.json → q, qp; config.js → NOMBRES_CUESTIONADOS): cada
// afirmación con su obra y página; si una obra posterior documenta la especie en Venezuela, se dice cuál.
function cuestionadaBlock(R, RN, obras, sp, P) {
  // Las obras que cuestionan el nombre están también en el bloque de protólogos y revisiones, con la referencia completa
  const corta = new Map(P.map((r) => [r.cita, citaEnTexto(r.corta)]));
  const ref = ([t, v]) => (t === "ref" ? refIn(v) : t === "obra" ? citaEnTexto(obraCite(obras, v)) : corta.get(v) || v);
  // «El Nuevo Catálogo… (Hokche et al. 2008, p. 394)» o «Dorr (2014, p. 7)»
  const quien = (obra, pag) => {
    const pg = pag ? `, p. ${pag}` : "";
    return obra === "catalogo"
      ? `El ${refName("catalogo").replace(/\)$/, `${pg})`)}`
      : (corta.get(obra) || obra).replace(/ (\d{4}[a-z]?)$/, ` ($1${pg})`);
  };
  const soloDuda = R.q.every(([clase]) => clase === "dudosa");
  const items = R.q.map(([clase, obra, , pag, texto, nombre, grafia]) => {
    const F = NOMBRES_CUESTIONADOS[clase];
    const dice = nombre && nombre !== sp.name && !grafia
      ? `${esc(F.otroNombre).replace("{n}", sciName(nombre))}, que según POWO es esta misma especie`
      : esc(F.frase);
    // La frase del Catálogo es literal; la de una revisión es la nota de protologos_ubicacion.csv
    const cita = !texto ? "" : ` <span class="small muted">${obra === "catalogo" ? `Texto del libro: «${esc(texto)}».` : esc(texto)}</span>`;
    const autores = quien(obra, pag);   // «Funk et al. (2007) dicen»; «El Nuevo Catálogo…» y «Dorr (2014)», en singular
    const plural = obra !== "catalogo" && / et al\b| & /.test(autores);
    return `${esc(autores)} ${plural ? dice.replace(/^dice /, "dicen ").replace(/^no la acepta /, "no la aceptan ").replace(/^no acepta /, "no aceptan ") : dice}.${cita}`;
  });
  const T = R.n === 4 ? RN.aviso : R.n === 1 ? CUESTIONADA_POWO : R.n === 3 && soloDuda ? REGISTRO_DUDOSO : CUESTIONADA_DOCUMENTADA;
  const post = R.qp?.length ? `${R.qp.length > 1 ? "Obras posteriores sí la citan" : "Una obra posterior sí la cita"} en Venezuela (${R.qp.map((x) => esc(ref(x))).join("; ")})` : "";
  const pie = !post ? esc(T.nota) : T === CUESTIONADA_DOCUMENTADA ? `${post}, así que la especie se cuenta.` : `${post}. ${esc(T.nota).replace("sí la registra", "también la registra")}`;
  return `<div class="respaldo-box ${RN?.aviso ? RN.aviso.alertCls : "respaldo-warn"}"><strong>${esc(T.titulo)}</strong>${
    items.length > 1 ? `<ul>${items.map((x) => `<li>${x}</li>`).join("")}</ul>` : `<p>${items[0]}</p>`}<p>${pie}</p></div>`;
}

// --- Conservación: ficha del Libro Rojo 2020, historia desde 2003 y árboles endémicos 2022.
// Texto llano; cada dato lleva su fuente y página. Nada se muestra si la fuente no lo trae.
const catTxt = (c) => (CONS[c] ? `${CONS[c].label.toLowerCase()} (${c})` : c);
const inText = refIn;   // «Huérfano et al. 2020» (para «(…, p. 247)»)

// Especie evaluada en el Libro Rojo bajo varios nombres con categorías distintas
// (flora.json → meta.libro_rojo_lista.varias_evaluaciones, escrito por lista_roja_2020.py).
// Se usa la categoría de mayor amenaza y se explica el porqué.
function multiEval(sp) {
  const ev = DB.meta.libro_rojo_lista?.varias_evaluaciones?.[String(sp.id)];
  if (!ev?.length) return "";
  const kinds = new Set(ev.map((e) => e[3]));
  const why = [kinds.has("sinonimo") && "con nombres que POWO considera sinónimos de esta especie",
    kinds.has("infra") && "como variedades o subespecies distintas"].filter(Boolean).join(" y ");
  const rel = (n, k) => (k === "sinonimo" ? " (sinónimo en POWO)" : k === "infra" ? (/ subsp\. /.test(n) ? " (subespecie)" : / var\. /.test(n) ? " (variedad)" : / f\. /.test(n) ? " (forma)" : "") : "");
  return `<div class="note multi-eval">
    <p><b>Esta especie tiene más de una evaluación en el Libro Rojo.</b> El libro la evaluó por separado ${why}, con categorías distintas:</p>
    <ul>${ev.map(([n, c, p, k]) => `<li>${sciName(n)}${rel(n, k)}: ${esc(catTxt(c))}, p. ${esc(p)}</li>`).join("")}</ul>
    <p>Aquí se usa la de mayor amenaza: <b>${esc(catTxt(sp.lr))}</b> (${esc(inText("libroRojo"))}).</p>
  </div>`;
}

function redBookHistory(sp, C) {
  const out = [];
  const lr20 = inText("libroRojo"), lr03 = inText("libroRojo2003");
  const f = C.lrf;
  if (f) {
    out.push(`<p>${f.nf ? `Con el nombre ${sciName(f.nf)}, su` : "Su"} ficha en el Libro Rojo la evalúa como <b>${esc(catTxt(f.c))}</b>${f.cr ? `, criterios ${esc(f.cr)}` : ""}${f.alt ? `, entre ${fmt(f.alt[0])} y ${fmt(f.alt[1])} m de altitud` : ""} (${esc(lr20)}, p. ${esc(f.p)}).</p>`);
    if (f.c !== sp.lr) out.push(`<p class="note">La categoría de la ficha (${esc(f.c)}) no coincide con la de la lista roja del mismo libro (${esc(sp.lr)}). Se muestran las dos.</p>`);
  }
  const h = C.lr03;
  if (h) {
    const ref = `${esc(lr20)}, p. ${esc(h.p)}`;
    // Nombre con el que la tabla de cambios cita la especie (si difiere del aceptado)
    const pre = h.nf ? `Con el nombre ${sciName(h.nf)}, ` : "";
    const n03 = h.n03 && h.n03 !== h.nf ? ` (entonces como ${sciName(h.n03)})` : "";
    const cap = (t) => (pre ? t : t.charAt(0).toUpperCase() + t.slice(1));
    if (h.t === "cambio") out.push(`<p class="small">${pre}${cap(`en la primera edición del Libro Rojo (${esc(lr03)}) figuraba como ${esc(catTxt(h.c03))}${n03}; en la segunda edición pasó a ${esc(catTxt(h.c20))}. Motivo según los autores: «${esc(h.arg)}» (${ref}).`)}</p>`);
    if (h.t === "eliminada") out.push(`<p class="small">${pre}${cap(`figuraba en la lista de especies amenazadas de la primera edición (${esc(lr03)})${n03}; la segunda edición la retiró de esa lista. Motivo: «${esc(h.arg)}» (${ref}).`)}</p>`);
    if (h.t === "nombre") out.push(`<p class="small">En la primera edición del Libro Rojo (${esc(lr03)}) se publicó${h.n03 ? ` como ${sciName(h.n03)}` : " con este nombre"}; la segunda edición la cita como ${h.nf ? sciName(h.nf) : "en esta ficha"} (${ref}).</p>`);
  }
  return out.join("");
}

function endemicTreesCard(a) {
  const c = CONS[a.c];
  return `<article class="cons-card">
    <h3>${esc(REFS.arbolesEndemicos.nombre)}</h3>
    ${c?.noCode || !c ? `<p class="cons-none">${esc(c?.label || "Sin categoría")}</p>` : `<div class="cons-big" style="--c:${c.color}">${esc(a.c)}</div><p>${esc(c.label)}</p>`}
    ${a.est?.length ? `<p class="muted">Estados: ${a.est.map((s) => esc(STATES[s] || s)).join(", ")}</p>` : `<p class="muted">Sin estado indicado en la fuente (registrada para Venezuela).</p>`}
    ${a.nf ? `<p class="muted">Evaluada como: ${sciName(a.nf)}</p>` : ""}
    ${a.ref ? `<p class="small">Evaluación: ${esc(a.ref)}</p>` : ""}
    <p><a href="https://www.gbif.org/species/${a.k}" target="_blank" rel="noopener">Ver en GBIF ↗</a></p>
    <p class="cite">Fuente: ${esc(refCite("arbolesEndemicos"))}.</p>
  </article>`;
}

// --- Descripciones de especies (opcionales; generadas por scripts/descargar_descripciones_gbif.py desde GBIF)
let descIndex;
async function getDescriptions(id) {
  if (descIndex === undefined) descIndex = await loadJSON("descripciones").catch(() => null);
  if (!descIndex || !new Set(descIndex.ids).has(id)) return null;
  const b = Math.floor(id / (descIndex.meta.tam_lote || 500));
  const lot = await loadJSON(`desc_b${b}`, `data/descripciones/b${String(b).padStart(3, "0")}.json`).catch(() => null);
  return lot ? lot[String(id)] : null;
}

const DESC_TYPES = {
  general: "Descripción", "morphology:general": "Morfología general", "morphology:general:habit": "Hábito", habit: "Hábito",
  "morphology:general:indumentum": "Indumento", "morphology:vegetative": "Partes vegetativas", "morphology:vegetative:leaf": "Hojas", leaf: "Hojas",
  "morphology:vegetative:stem": "Tallo", "morphology:reproductive": "Partes reproductivas", "morphology:reproductive:inflorescence": "Inflorescencia",
  inflorescence: "Inflorescencia", "morphology:reproductive:flower": "Flores", flower: "Flores", "morphology:reproductive:fruit": "Frutos", fruit: "Frutos",
  "morphology:reproductive:seed": "Semillas", seed: "Semillas", habitat: "Hábitat", distribution: "Distribución", use: "Usos", phenology: "Fenología",
  conservation: "Conservación", diagnostic: "Caracteres diagnósticos", note: "Notas", vernacular: "Nombres comunes",
};
const safeHtml = (t) => esc(t).replace(/&lt;(\/?)(i|em|b|strong|sub|sup)&gt;/gi, "<$1$2>");

// Descripción de la especie: textos de tratamientos taxonómicos publicados, obtenidos de GBIF
// (scripts/descargar_descripciones_gbif.py), cada uno con su obra, conjunto de datos, licencia e
// idioma. El enlace a POWO (y a GBIF) se muestra siempre. POWO no admite descarga automática.
const IDIOMA = { eng: "inglés", spa: "español", por: "portugués" };
const DE_IDIOMA = { eng: "del inglés", por: "del portugués" };
// Enlace a la página de la especie en GBIF por su clave (gbif_claves.json). Nunca por búsqueda: gbif.org
// ya no conserva el nombre buscado y abre la lista general. [clave, nombre] = GBIF la escribe con otra grafía.
function enlaceGbif(c) {
  if (!c) return `<span class="muted">GBIF no tiene esta especie con el nombre de la WCVP</span>`;
  const [clave, nombre] = Array.isArray(c) ? c : [c, ""];
  return `<a href="https://www.gbif.org/species/${encodeURIComponent(clave)}" target="_blank" rel="noopener">GBIF ↗</a>${nombre ? ` <span class="muted">(allí, como ${sciName(nombre)})</span>` : ""}`;
}
// Un texto: en español a la vista (original o traducido); en otro idioma, plegado y rotulado
function textoDesc(it) {
  const original = `<div lang="${esc((it.idioma || "").slice(0, 2))}">${safeHtml(it.texto)}</div>`;
  if (it.idioma === "spa") return original;
  const lengua = IDIOMA[it.idioma] || "otro idioma";
  return it.es
    ? `<div>${safeHtml(it.es)}</div><details class="desc-orig"><summary>Traducción automática ${DE_IDIOMA[it.idioma] || "del original"}; ver el original</summary>${original}</details>`
    : `<details class="desc-orig"><summary>Ver el texto original, en ${lengua}</summary>${original}</details>`;
}
// Resumen en lenguaje llano según la Flora of the Venezuelan Guayana: cómo es, dónde crece y dónde se encontró.
// Rasgos: rasgos_fvg.json (scripts/rasgos_fvg.py; datos sueltos, nunca frases de la obra). Lugares, estados y
// altitud: los de la obra en la bibliografía regional de la especie. Lo que la obra no dice no se escribe.
const lista = (xs, nexo = "y") => (xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} ${nexo === "y" && /^h?i(?!e)/i.test(xs.at(-1)) ? "e" : nexo === "o" && /^h?o/i.test(xs.at(-1)) ? "u" : nexo} ${xs.at(-1)}`);
const mayus = (t) => t.charAt(0).toUpperCase() + t.slice(1);
const MODO_LUGAR = { "epífita": "sobre otras plantas", "sobre rocas": "sobre rocas", terrestre: "en el suelo" };
const MODO_ADJ = { "acuática": "acuátic", "parásita": "parásit", "hemiparásita": "hemiparásit", "hemiepífita": "hemiepífit", anual: "anual", perenne: "perenne" };
const SITIO = { cima: "en la cima", laderas: "en las laderas", base: "en la base" };
const LUGARES_A_LA_VISTA = 6;
function comoEs(R, sp) {
  const uni = (k) => [...new Set(R.flatMap((r) => r[k] || []))];
  const porte = uni("porte").slice(0, 4), modo = uni("modo");
  const generico = /^helecho/i.test(sp.clade) ? "helecho" : "planta";
  const nombre = porte.length ? lista(porte, "o") : modo.length ? generico : "";
  const fem = /^(planta|hierba|trepadora|palma)/.test(porte.at(-1) || generico);
  const adj = modo.filter((m) => MODO_ADJ[m]).map((m) => (/[aeo]l$|e$/.test(MODO_ADJ[m]) ? MODO_ADJ[m] : MODO_ADJ[m] + (fem ? "a" : "o")));
  const donde = modo.filter((m) => MODO_LUGAR[m]).map((m) => MODO_LUGAR[m]);
  const alturas = R.map((r) => r.alt).filter(Boolean), [, , u, parte] = alturas[0] || [], mismas = alturas.filter((a) => a[2] === u && a[3] === parte);
  const n = (x) => x.toLocaleString("es-VE", { maximumFractionDigits: 2 });
  const min = mismas.some((a) => a[0] == null) ? null : Math.min(...mismas.map((a) => a[0])), max = Math.max(...mismas.map((a) => a[1]));
  const de = parte ? ` con ${parte}` : "";   // la obra mide el tronco o el tallo, no la planta
  const alto = !u ? "" : de + (min == null ? ` de hasta ${n(max)} ${u} de alto` : ` de ${n(min)} a ${n(max)} ${u} de alto`);
  const flor = R.find((r) => r.flor)?.flor, fruto = R.find((r) => r.fruto)?.fruto;
  const partes = [flor && `flores ${flor}`, fruto && `frutos ${fruto}`].filter(Boolean);
  if (!nombre) return partes.length ? `${mayus(partes.join("; "))}.` : "";
  return `${mayus(nombre)}${adj.length ? ` ${lista(adj, "o")}` : ""}${alto}${donde.length ? `${!porte.length && !alto && !adj.length ? "" : ","} que crece ${lista(donde, "o")}` : ""}${partes.length ? `, con ${partes.join(" y ")}` : ""}.`;
}
function resumenGuayana(sp, F, rasgosDB, obras) {
  const ids = new Set(rasgosDB?.meta?.obras || []);
  const vols = (F.regionales || []).filter((r) => ids.has(r.id));
  if (!vols.length) return "";
  const R = rasgosDB.species[String(sp.id)] || [];
  const filas = [];
  const como = comoEs(R, sp);
  if (como) filas.push(["Cómo es", esc(como)]);
  // Ambientes y altitud
  const amb = [...new Set(R.flatMap((r) => r.amb || []))].slice(0, 7);
  const mins = vols.map((r) => r.alt_min).filter((x) => x != null), maxs = vols.map((r) => r.alt_max).filter((x) => x != null);
  const a = mins.length ? Math.min(...mins) : null, b = maxs.length ? Math.max(...maxs) : null;
  const alt = b == null ? "" : a == null ? `hasta ${fmt(b)} m de altitud` : a === b ? `a unos ${fmt(b)} m de altitud` : a === 0 ? `desde el nivel del mar hasta ${fmt(b)} m de altitud` : `entre ${fmt(a)} y ${fmt(b)} m de altitud`;
  if (amb.length || alt) filas.push(["Dónde crece", esc(`${mayus([lista(amb), alt].filter(Boolean).join(", "))}.`)]);
  // Lugares por estado, primero las cimas; solo presencia silvestre
  const sitios = Object.assign({}, ...R.map((r) => r.sitios || {}));
  const porEstado = new Map();
  for (const r of vols) {
    const lug = obras.get(r.id)?.lugares || {};
    for (const st of r.states || []) {
      if (!porEstado.has(st)) porEstado.set(st, new Map());
      for (const k of r.lugares || []) if (lug[k] && lug[k].estados.includes(st)) porEstado.get(st).set(k, lug[k].nombre.replace(/ \((?:Amazonas|Bolívar|Delta Amacuro)\)$/, ""));
    }
  }
  const orden = { cima: 0, laderas: 1, base: 2 };
  const nombreLugar = (k, n) => {
    const s = SITIO[sitios[k]];
    if (!s) return esc(/^(Al?|Del?|Entre|Cerca|Unos|Más|Base|Carretera|Orillas|Boca de(?:l| la) (?:Río|Caño)|Cabeceras|Afluentes|Bajo Río|Alto (?:Río|Caño)|Tierras|Islas del|Confluencia|Camino|Collado|Poblado|Sabanas)\b/.test(n) ? n.charAt(0).toLowerCase() + n.slice(1) : n);
    const art = /^(Río|Caño|Cerro|Macizo)\b|-tepui$/.test(n) ? "del " : /^(Sierra|Serranía|Altiplanicie)\b/.test(n) ? "de la " : "de ";
    return `<strong>${esc(s + " " + art + n)}</strong>`;
  };
  const lugares = [...porEstado].sort((x, y) => (STATES[x[0]] || x[0]).localeCompare(STATES[y[0]] || y[0], "es")).map(([st, m]) => {
    const xs = [...m].sort((x, y) => (orden[sitios[x[0]]] ?? 9) - (orden[sitios[y[0]]] ?? 9)).map(([k, n]) => nombreLugar(k, n));
    const resto = xs.length - LUGARES_A_LA_VISTA;
    const txt = resto > 1 ? `${xs.slice(0, LUGARES_A_LA_VISTA).join(", ")} <details class="mas-lugares"><summary>y ${fmt(resto)} lugares más</summary>${xs.slice(LUGARES_A_LA_VISTA).join(", ")}</details>` : lista(xs);
    return `<li><b>${esc(STATES[st] || st)}</b>${xs.length ? `: ${txt}` : ""}</li>`;
  });
  if (lugares.length) filas.push(["Dónde se encontró", `<ul class="plain">${lugares.join("")}</ul>`]);
  // Solo altitud y estados: ya están en el resto de la ficha, así que el recuadro no se muestra
  if (!como && !amb.length && ![...porEstado.values()].some((m) => m.size)) return "";
  const pags = [...new Set(R.map((r) => r.p))].sort((x, y) => x - y);
  return `<article class="desc-src resumen-gy">
      <h3>En pocas palabras, en la Guayana venezolana</h3>
      <dl class="desc-dl">${filas.map(([t, d]) => `<dt>${t}</dt><dd>${d}</dd>`).join("")}</dl>
      <p class="cite">Datos tomados de la <i>Flora of the Venezuelan Guayana</i> (${esc(vols.map((r) => citaEnTexto(obraCite(obras, r.id))).join("; "))}${pags.length ? `, p. ${pags.join(", ")}` : ""}), resumidos para este portal. Solo trata Amazonas, Bolívar y Delta Amacuro: la planta puede crecer también en otros estados.</p>
    </article>`;
}

function descriptionBlock(sp, desc, powoUrl, gbif, obras, pdfRefs, pdfc) {
  const tieneGbif = gbif.startsWith("<a");
  const enlaces = [powoUrl && `<a href="${powoUrl}" target="_blank" rel="noopener">Plants of the World Online (POWO) ↗</a>`, tieneGbif && gbif].filter(Boolean);
  const parts = [];
  parts.push(`<p class="desc-links">${enlaces.length ? `Consulta la especie en ${enlaces.join(" y en ")}. ` : ""}${tieneGbif ? "" : `${gbif}.`}</p>`);
  if (desc && desc.d.length) {
    const bySrc = new Map();
    for (const it of desc.d) { if (!bySrc.has(it.fuente)) bySrc.set(it.fuente, []); bySrc.get(it.fuente).push(it); }
    const limpio = (n) => String(n || "").replace(/\s*\(.*$/, "").split(/\s+/).slice(0, 3).join(" ");
    for (const [src, items] of bySrc) {
      const first = items[0];
      const otroNombre = first.asTaxon && !limpio(first.asTaxon).startsWith(sp.name.replace(/^× /, ""));
      const idiomas = [...new Set(items.map((it) => IDIOMA[it.idioma]).filter(Boolean))];
      parts.push(`<article class="desc-src">
        <h3>${esc(src)}</h3>
        ${otroNombre ? `<p class="small muted">Descrita bajo el nombre ${sciName(limpio(first.asTaxon))}.</p>` : ""}
        <dl class="desc-dl">${items.map((it) => `<dt>${esc(DESC_TYPES[it.tipo] || it.tipo)}</dt><dd>${textoDesc(it)}</dd>`).join("")}</dl>
        <p class="cite">Fuente: ${esc(src)}${first.dataset && first.dataset !== src ? ` (conjunto de datos «${esc(first.dataset)}»)` : ""}${first.license ? ` · Licencia: ${esc(first.license)}` : ""}. Obtenido de GBIF${first.datasetKey ? ` — <a href="https://www.gbif.org/dataset/${encodeURIComponent(first.datasetKey)}" target="_blank" rel="noopener">ver el conjunto de datos ↗</a>` : ""}.${idiomas.length ? ` Texto original en ${idiomas.join(" y ")}${items.some((it) => it.es) ? "; traducido al español para este portal" : ""}.` : ""}</p>
      </article>`);
    }
    parts.push(`<p class="small muted">Estas descripciones vienen de monografías y revisiones publicadas, a menudo hechas con plantas de otros países: el hábitat y las medidas pueden no coincidir del todo con las poblaciones venezolanas.</p>`);
  } else {
    parts.push(`<p class="muted">GBIF no tiene una descripción con licencia abierta de esta especie.</p>`);
  }
  // Obras que tratan la especie, con la página del PDF donde aparece
  // Solo obras de tipo monografía, sinopsis, novedad taxonómica o flora: son las que suelen incluir descripciones.
  const DESCRIPTIVE = /monograf|sinopsis|novedad|flora|revisi/i;
  const treated = [...pdfRefs.entries()].map(([obra, hits]) => ({ obra, hits, meta: obras.get(obra) }))
    .filter((x) => x.meta && (DESCRIPTIVE.test(x.meta.categoria || "") || DESCRIPTIVE.test(x.meta.titulo || "")));
  if (treated.length) {
    parts.push(`<h3>Tratamiento taxonómico en obras venezolanas</h3><p class="small muted">Monografías, sinopsis y floras integradas que tratan la especie; la descripción puede consultarse en la página indicada.</p><ul class="plain">${treated.map((x) => `<li><strong>${esc(x.meta.autores)} (${esc(x.meta.anio)}).</strong> ${esc(x.meta.titulo)} — ${pageRefs(x.hits, pdfc)}</li>`).join("")}</ul>`);
  }
  return parts.join("");
}

function pageRefs(hits, pdfc) {
  const byFile = new Map();
  for (const [fi, p] of hits) { if (!byFile.has(fi)) byFile.set(fi, []); byFile.get(fi).push(p); }
  return [...byFile].map(([, ps]) => `p. ${esc(ps.join(", "))} del PDF`).join("; ");
}

// --- Galería GBIF (licencias abiertas; carga diferida, no afecta al resto de la página)
const LIC = [[/publicdomain\/zero|cc0/i, "CC0"], [/by-nc-sa/i, "CC BY-NC-SA"], [/by-nc-nd/i, "CC BY-NC-ND"], [/by-nc/i, "CC BY-NC"], [/by-sa/i, "CC BY-SA"], [/by-nd/i, "CC BY-ND"], [/licenses\/by|\bcc[- ]by\b/i, "CC BY"]];
const licLabel = (l) => (LIC.find(([re]) => re.test(String(l || ""))) || [null, null])[1];
const thumb = (u) => (/inaturalist-open-data|static\.inaturalist/.test(u) ? u.replace(/\/(original|large)\.(jpe?g|png)/i, "/medium.$2") : u);

async function loadGallery(sp) {
  const box = document.getElementById("gbif-gallery");
  if (!box) return;
  const q = (extra) => `https://api.gbif.org/v1/occurrence/search?scientificName=${encodeURIComponent(sp.name)}&mediaType=StillImage&limit=24${extra}`;
  try {
    let res = await fetch(q("&country=VE")).then((r) => r.json());
    let items = collectImages(res, true);
    if (items.length < 6) {
      const res2 = await fetch(q("")).then((r) => r.json());
      const more = collectImages(res2, false).filter((x) => !items.some((y) => y.url === x.url));
      items = items.concat(more);
    }
    items = items.slice(0, 9);
    if (!document.body.contains(box)) return;
    if (!items.length) { box.innerHTML = `<p class="muted">GBIF no tiene imágenes con licencia abierta para este nombre.</p>`; return; }
    box.innerHTML = `<div class="gal-grid">${items.map((it) => `<figure>
        <a href="${esc(safeUrl(it.link))}" target="_blank" rel="noopener"><img src="${esc(safeUrl(thumb(it.url)))}" alt="${esc(sp.name)} — ${esc(it.kind)}" loading="lazy" referrerpolicy="no-referrer" onerror="this.closest('figure').remove()"/></a>
        <figcaption>${esc(it.kind)}${it.ve ? " · Venezuela" : it.country ? ` · ${esc(it.country)}` : ""}<br>© ${esc(it.creator || it.publisher || "autor no indicado")} · ${esc(it.lic)}</figcaption></figure>`).join("")}</div>
      <p class="cite" id="gal-cite">Imágenes de GBIF.org con licencia Creative Commons; la identificación es la del publicador. Pulsa una imagen para ver el registro.</p>`;
    // Si ninguna imagen llega a cargar (servidor de origen caído), se informa.
    setTimeout(() => { if (document.body.contains(box) && !box.querySelector("figure")) box.innerHTML = `<p class="muted">Las imágenes de GBIF no pudieron cargarse desde sus servidores de origen.</p>`; }, 9000);
  } catch (err) {
    box.innerHTML = `<p class="muted">No se pudo consultar GBIF en este momento.</p>`;
  }
}

function collectImages(res, ve) {
  const out = [];
  for (const o of res.results || []) {
    for (const m of o.media || []) {
      if (m.type !== "StillImage" || !m.identifier) continue;
      const lic = licLabel(m.license || o.license);
      if (!lic) continue;
      out.push({
        url: m.identifier, lic, creator: m.creator || m.rightsHolder, publisher: m.publisher || o.institutionCode,
        link: m.references || `https://www.gbif.org/occurrence/${o.key}`, ve, country: o.country,
        kind: o.basisOfRecord === "PRESERVED_SPECIMEN" ? "Ejemplar de herbario" : o.basisOfRecord === "HUMAN_OBSERVATION" ? "Observación" : "Registro",
      });
      if (out.length >= 9) return out;
    }
  }
  return out;
}

function altText(a, b) {
  if (a == null && b == null) return "Sin datos";
  if (a == null) return `Hasta ${fmt(b)} m`;
  if (a === b || b == null) return `${fmt(a)} m`;
  return `${fmt(a)}–${fmt(b)} m`;
}

function obraCite(obras, id) {
  const o = obras.get(id);
  return o ? o.cita_corta : id;
}

// Localidad del tipo (y material citado) en la publicación original o en una revisión taxonómica,
// con la cita, la página y dónde se leyó (evidencia «pro»; data-curacion/protologos_ubicacion.csv)
// Endémica según POWO/WCVP, que manda, y citada en otro país por otras obras (config.js → ENDEMISMO_DUDA)
const tituloDuda = (ED) => ENDEMISMO_DUDA.titulo[ED.every((e) => e.pos) ? "posible" : new Set(ED.map((e) => e.c)).size > 1 ? "varios" : "uno"];
function endemismoDudaBlock(ED) {
  const item = (e) => {
    const cita = e.nac ? `lista nacional (${esc(e.c)})` : esc(e.p ? e.c.replace(/\)$/, `, ${/^\d/.test(e.p) ? "p. " : ""}${e.p})`) : e.c);
    return `<li><b>${esc(e.en.join(", "))}</b>${e.lugar ? ` (${esc(e.lugar)})` : ""}: ${cita}${e.como ? `, como ${sciName(e.como)}` : ""}${e.end ? `, que la da como endémica de ${esc(e.en[0])}` : ""}${e.pos ? `; ${esc(ENDEMISMO_DUDA.posible)}` : ""}.${e.nota ? ` ${esc(e.nota)}` : ""}</li>`;
  };
  return `<div class="note"><b>${esc(tituloDuda(ED))}.</b> ${esc(ENDEMISMO_DUDA.intro)}<ul>${ED.map(item).join("")}</ul>${esc(ENDEMISMO_DUDA.nota)}</div>`;
}

// Obra que sitúa el tipo o el material fuera de Venezuela (protologos.json → fuera), en una especie que no
// es endémica: se dice junto al estatus, que sigue a POWO/WCVP.
function notaFuera(sp, P) {
  const R = P.filter((r) => r.fuera);
  if (!R.length) return "";
  const paises = [...new Set(R.map((r) => r.fuera))].join(", ");
  return `<br><span class="note">Según la bibliografía, también existe fuera del país (${esc(paises)}): ${R.map((r) => `${esc(citaEnTexto(r.corta))}${r.p ? `, p. ${esc(r.p)}` : ""}`).join("; ")}. Detalle en «Publicación original».</span>`;
}

// Nota de las correcciones automáticas de registros de herbario de GBIF y PteridoPortal (correcciones_gbif.json;
// textos en config.js → CORRECCIONES_GBIF). Cada entrada es un grupo de ejemplares (misma fuente, coordenada,
// institución y estado declarado) o un punto con la altitud fuera del rango de la especie; dice su fuente.
function correccionesBlock(L, meta) {
  if (!L.length) return "";
  const T = CORRECCIONES_GBIF.tipos;
  const est = (s) => (s ? esc(STATES[s] || s) : "el mar o fuera del país");
  const ej = (n) => `${fmt(n)} ejemplar${n === 1 ? "" : "es"}`;
  const coord = (e) => `${e.lat.toLocaleString("es")}, ${e.lon.toLocaleString("es")}`;
  const fte = (e) => esc(CORRECCIONES_GBIF.fuentes[e.f || "G"] || e.f);
  const item = (e) => {
    const tipo = T[e.t] || { label: e.t, efecto: "" };
    if (e.t === "coord_aprox") {
      return `<li><strong>${esc(tipo.label)}.</strong> ${fte(e)}: ${ej(e.n)} con la altitud de la etiqueta a más de ${fmt(meta?.parametros?.max_dif_altitud_dem_m ?? 800)} m de todo el terreno alrededor de su coordenada. ${esc(tipo.efecto)}</li>`;
    }
    if (e.t === "coord_erronea") {
      return `<li><strong>${esc(tipo.label)}.</strong> ${fte(e)}: ${ej(e.n)}${e.inst ? ` de ${esc(e.inst)}` : ""} en ${coord(e)}. ${e.nota ? esc(e.nota) : `Otros ejemplares del mismo colector, del mismo día y de la misma localidad, están a ${fmt(e.km)} km, en ${est(e.estado)}.`} ${esc(tipo.efecto)}</li>`;
    }
    if (e.t === "ident_dudosa") {
      return `<li><strong>${esc(tipo.label)}.</strong> ${fte(e)}: ${ej(e.n)}${e.inst ? ` de ${esc(e.inst)}` : ""} en ${coord(e)}. ${esc(e.nota)} ${esc(tipo.efecto)}</li>`;
    }
    if (e.t === "redeterminado") {
      const donde = e.dup ? `un duplicado del mismo ejemplar en ${esc(e.dup)} está determinado como ${sciName(e.como)} (${esc(e.det)})` : `la versión actual de ese registro en GBIF lo da como ${sciName(e.como)}`;
      return `<li><strong>${esc(tipo.label)}.</strong> ${fte(e)}: ${esc(e.col)}${e.inst ? ` (${esc(e.inst)})` : ""}; ${donde}. ${esc(tipo.efecto)}</li>`;
    }
    if (e.t === "alt_atipica") {
      return `<li><strong>${esc(tipo.label)}.</strong> ${fte(e)}: ${ej(e.n)} con ${fmt(e.alt)} m en la etiqueta, a más de ${fmt(meta?.parametros?.nicho_salto_m ?? 1000)} m de las demás altitudes de la especie (${fmt(e.min)}–${fmt(e.max)} m, ${fmt(e.otros)} registros)${e.cat ? ` y fuera del rango del Nuevo Catálogo ${esc(refParen("catalogo"))} (${fmt(e.cat[0])}–${fmt(e.cat[1])} m)` : ""}. ${esc(tipo.efecto)}</li>`;
    }
    if (e.t === "nicho") {
      return `<li><strong>${esc(tipo.label)}.</strong> ${fte(e)}: ${ej(e.n)} en ${coord(e)}, a unos ${fmt(e.alt)} m según el modelo de elevación: más de ${fmt(meta?.parametros?.nicho_salto_m ?? 1000)} m fuera de los demás puntos de la especie (${fmt(e.min)}–${fmt(e.max)} m, ${fmt(e.puntos)} puntos)${e.cat ? ` y del rango del Nuevo Catálogo ${esc(refParen("catalogo"))} (${fmt(e.cat[0])}–${fmt(e.cat[1])} m)` : ""}. ${esc(tipo.efecto)}</li>`;
    }
    const pistas = (e.pistas || []).map((p) => CORRECCIONES_GBIF.pistas[p] || p);
    return `<li><strong>${esc(tipo.label)}${e.origen === "autor" ? " (revisado a mano)" : ""}.</strong> ${fte(e)}: ${ej(e.n)}${e.inst ? ` de ${esc(e.inst)}` : ""}: la etiqueta dice ${est(e.decl)} y la coordenada (${coord(e)}) cae en ${est(e.coord)}${e.lugar ? `; la localidad es ${esc(e.lugar)}` : ""}${e.estado ? `, pero la localidad está en ${est(e.estado)}` : ""}. ${esc(tipo.efecto)}${pistas.length ? ` <span class="muted">Pistas: ${esc(pistas.join("; "))}.</span>` : ""}</li>`;
  };
  const n = L.reduce((s, e) => s + e.n, 0);
  const fts = [...new Set(L.map((e) => CORRECCIONES_GBIF.fuentes[e.f || "G"] || e.f))];
  return `<div class="note correcciones-gbif"><p><strong>Datos de herbario corregidos.</strong> ${ej(n)} de esta especie (${esc(fts.join(" y "))}) tenían la coordenada en desacuerdo con el estado o la altitud de su etiqueta, una altitud atípica para la especie o una identificación en duda, y se corrigieron con reglas fijas o a mano (<a href="#/fuentes">Fuentes y método</a>).</p>
    <details><summary>Ver las correcciones (${fmt(L.length)})</summary><ul class="small">${L.map(item).join("")}</ul></details></div>`;
}

// Municipios donde está registrada la especie (municipios_especies.json): dato aparte del estado, con la vía
// de cada uno (coordenada, etiqueta, obra). Nunca reparte una cita estatal entre municipios.
function municipiosBlock(D, sp, obras, P) {
  const L = Object.entries(D?.species[String(sp.id)] || {});
  if (!L.length) return "";
  const ej = (n) => `${fmt(n)} ejemplar${n === 1 ? "" : "es"}`;
  const cita = (o) => esc(obraCite(obras, o));
  const vias = (x) => [
    x.G && `${ej(x.G)} de GBIF por su coordenada`, x.P && `${ej(x.P)} de PteridoPortal por su coordenada`,
    x.Ge && `${ej(x.Ge)} de GBIF por su etiqueta`, x.Pe && `${ej(x.Pe)} de PteridoPortal por su etiqueta`,
    x.Gd && `${ej(x.Gd)} de GBIF por el distrito de su etiqueta, que ocupaba el mismo territorio`, x.Pd && `${ej(x.Pd)} de PteridoPortal por el distrito de su etiqueta, que ocupaba el mismo territorio`,
    ...(x.r || []).map(cita), ...(x.z || []).map((o) => `${cita(o)} (deducido: toda el área de la obra está en el municipio)`),
    ...(x.p || []).map((i) => esc(P.find((r) => D.citas[i].startsWith(r.cita))?.corta || D.citas[i])),
  ].filter(Boolean).join("; ");
  const porEstado = new Map();
  for (const [id, x] of L) { const [nom, st, nota] = D.municipios[id]; if (!porEstado.has(st)) porEstado.set(st, []); porEstado.get(st).push({ id, nom, nota, x }); }
  const grupos = [...porEstado].sort((a, b) => (STATES[a[0]] || a[0]).localeCompare(STATES[b[0]] || b[0], "es"));
  const nombre = (m) => `<a href="#/mapa?zona=${encodeURIComponent(`municipio:${m.id}`)}">${esc(m.nom)}</a>`;
  for (const [, l] of grupos) l.sort((a, b) => a.nom.localeCompare(b.nom, "es"));
  return `<h3>Municipios con registro</h3>
    <p>Registrada en <strong>${fmt(L.length)}</strong> municipio${L.length === 1 ? "" : "s"}:</p>
    <ul class="mun-list">${grupos.map(([st, l]) => `<li><strong>${esc(STATES[st] || st)}:</strong> ${l.map(nombre).join(", ")}.</li>`).join("")}</ul>
    <details><summary>Ver la fuente de cada municipio</summary><ul class="small">${grupos.flatMap(([st, l]) => l.map((m) => `<li>${esc(m.nom)} (${esc(STATES[st] || st)}): ${vias(m.x)}.${m.nota ? ` <span class="muted">${esc(m.nota)}</span>` : ""}</li>`)).join("")}</ul></details>
    <p class="muted small">Solo los ejemplares y las obras que permiten saber el municipio; la especie puede vivir también en otros. El Nuevo Catálogo ${esc(refParen("catalogo"))} da el estado, no el municipio. Límites: ${esc(refIn("igvsbMunicipios"))}.</p>`;
}

// Ejemplares sin coordenadas (evidencia «het»): etiqueta, herbario y cómo se ha leído cada uno
const LEIDO_ETIQUETA = { imagen: "etiqueta leída en la imagen", ficha: "según la ficha del herbario", gbif: "según el registro en GBIF" };
function etiquetaBlock(ET, meta) {
  if (!ET.length) return "";
  const punto = ([, , m, origen]) => (origen === "etiqueta" ? "En el mapa: coordenadas impresas en la etiqueta." : `En el mapa: punto aproximado, situado por la localidad (margen de ${fmt(m / 1000)} km).`);
  return `<h3>Ejemplares de herbario sin coordenadas</h3>
    <ol class="biblio">${ET.map((e) => `<li>
      <p><strong>${esc(STATES[e.est] || e.est)}</strong>${e.mun ? ` · municipio ${esc(e.mun)}` : ""}${e.alt ? ` · ${altText(e.alt[0], e.alt[1])}` : ""}</p>
      <p class="small">«${esc(e.etq)}»</p>
      <p class="small">${esc(e.col)}${e.fecha ? `, ${esc(e.fecha)}` : ""} · herbario ${esc(e.herb)}${e.tipo ? ` (${esc(e.tipo)})` : ""}${e.nombre ? `, como <i>${esc(e.nombre)}</i>` : ""} · ${LEIDO_ETIQUETA[e.leido]}. <a href="https://www.gbif.org/occurrence/${e.gbif}" target="_blank" rel="noopener">GBIF ↗</a>${safeUrl(e.url) ? ` · <a href="${esc(safeUrl(e.url))}" target="_blank" rel="noopener">${e.leido === "imagen" ? "Imagen" : "Herbario"} ↗</a>` : ""}</p>
      ${e.pt ? `<p class="muted small">${punto(e.pt)}</p>` : ""}
      ${e.nota ? `<p class="note">${esc(e.nota)}</p>` : ""}
    </li>`).join("")}</ol>
    <p class="muted small">${esc(evidenceDef("het").desc)} Registros de GBIF: <a href="${esc(safeUrl(meta.descarga.doi))}" target="_blank" rel="noopener">${esc(meta.descarga.doi)}</a>.</p>`;
}

function protologoBlock(P) {
  if (!P.length) return "";
  const d = evidenceDef("pro");
  return `<h3>${esc(d.label)}</h3>
    <ol class="biblio">${P.map((r) => `<li>
      <p><strong>${[...(r.est || []).map((s) => esc(STATES[s] || s) + (r.cult ? " (planta cultivada)" : "")), ...(r.estQ || []).map((s) => `${esc(STATES[s] || s)} (dudoso, «?»)`)].join(", ") || (r.fuera ? `Fuera de Venezuela: ${esc(r.fuera)}` : "Sin estado en la obra")}</strong>${r.loc ? ` · ${esc(r.loc)}` : ""}${r.alt ? ` · ${altText(r.alt[0], r.alt[1])}` : ""}</p>
      <p class="small">${esc(r.ev || "")}${r.ej ? `: ${esc(r.ej)}` : ""}</p>
      <p class="cite">${esc(r.cita)}${r.p ? ` Página: ${esc(r.p)}.` : ""}${safeUrl(r.url) ? ` <a href="${esc(safeUrl(r.url))}" target="_blank" rel="noopener">Enlace ↗</a>` : ""}</p>
      ${r.leido ? `<p class="muted small">Leído en: ${esc(r.leido)}</p>` : ""}
      ${r.nota ? `<p class="note">${esc(r.nota)}</p>` : ""}
    </li>`).join("")}</ol>
    <p class="muted small">${esc(d.desc)}</p>`;
}

function altitudeBySource(F, E, obras, P = [], ET = []) {
  const rows = [];
  const fs = F.fuentes || {};
  // Altitud del Nuevo Catálogo (evidencia.json -> catAlt): es la que usa el analizador de áreas
  // para la distribución «Potencial (Catálogo)», por eso se muestra aparte y la primera.
  if (E?.catAlt) rows.push([`${refCite("catalogo")}: Nuevo Catálogo (la que usa el analizador para «Potencial»)`, E.catAlt[0], E.catAlt[1]]);
  else if (E?.altRef) {
    const [a0, a1, f, ids] = E.altRef;
    const de = f === "gbif" ? "ejemplares de GBIF (al menos 2, validada con el modelo de elevación)" : `bibliografía regional (${(ids || []).map((id) => obraCite(obras, id)).join("; ")})`;
    rows.push([`Sin altitud en ${refCite("catalogo")}: respaldo para «Potencial» tomado de ${de}`, a0, a1]);
  }
  if (fs.gbif && (fs.gbif.alt_min != null || fs.gbif.alt_max != null)) rows.push([`Ejemplares de GBIF, altitud de la etiqueta (${refIn("gbif")})`, fs.gbif.alt_min, fs.gbif.alt_max]);
  // Ejemplares de GBIF sin altitud en la etiqueta: franja de 200 m del modelo de elevación en su coordenada
  // (procesar_gbif.py; auditoría D1, 2026-12-12)
  if (fs.gbif?.alt_dem) {
    const [a0, a1, n] = fs.gbif.alt_dem;
    rows.push([`Ejemplares de GBIF sin altitud en la etiqueta (${fmt(n)}): franja de 200 m del modelo SRTM en su coordenada (${refIn("srtm")})`, a0, a1]);
  }
  if (fs.pterido && (fs.pterido.alt_min != null || fs.pterido.alt_max != null)) rows.push([`Ejemplares de PteridoPortal, altitud de la etiqueta (${refIn("pterido")})`, fs.pterido.alt_min, fs.pterido.alt_max]);
  for (const r of F.regionales || []) if (r.alt_min != null || r.alt_max != null) rows.push([`Obra regional: ${obraCite(obras, r.id)}`, r.alt_min, r.alt_max]);
  for (const e of ET) if (e.alt) rows.push([`Ejemplar sin coordenadas: ${e.col} (${e.herb})`, e.alt[0], e.alt[1]]);
  for (const r of P) if (r.alt) rows.push([`Protólogo o revisión: ${r.corta}${r.p ? `, p. ${r.p}` : ""}`, r.alt[0], r.alt[1]]);
  if (!rows.length) return "";
  return `<h3>Altitud por fuente</h3><table class="alt-table"><tbody>${rows.map(([l, a, b]) => `<tr><th>${esc(l)}</th><td>${altText(a, b)}</td></tr>`).join("")}</tbody></table>`;
}

// Subcategoría del estatus (scripts/invasoras.py): invasora o naturalizada, con el grado de la escala y cada
// obra con su página. El estatus sigue a POWO: si la da nativa y una obra la llama invasora, se dice.
function invasoraBlock(I, db, sp) {
  if (!I?.o) return "";
  const d = INVASORAS[I.c];
  const obra = ([id, pag, cat, g, frase, lugar, , eco, nombre, nota]) => {
    const o = db.meta.obras[id] || { cita: id };
    const url = safeUrl(o.url);
    const bits = [
      g ? `La cita como invasora, ${esc(gradoInvasion(g))}` : cat === "invasora" ? "la cita como invasora" : cat === "riesgo" ? "la cita con riesgo de extenderse" : "la cita como naturalizada",
      nota ? esc(nota) : "", frase ? `«${esc(frase)}»` : "", lugar ? `Lugar: ${esc(lugar)}${eco ? ` (${esc(eco)})` : ""}` : "",
      nombre && !nombre.startsWith(sp.name.replace(" × ", " x ")) && !nombre.startsWith(sp.name) ? `Nombre en la obra: <i>${esc(nombre)}</i>` : "",
    ].filter(Boolean).map((t) => t.replace(/[.\s]+$/, ""));
    const txt = bits.join(". ");
    return `<li>${txt.charAt(0).toUpperCase()}${txt.slice(1)}. <span class="cite">(${esc(citaEnTexto(o.corta))}, ${/[,-]/.test(pag) ? "pp." : "p."} ${esc(pag)}${url ? `; <a href="${esc(url)}" target="_blank" rel="noopener">enlace ↗</a>` : ""})</span></li>`;
  };
  return `<div class="sub-estatus"><b>${esc(d.label)}</b> <a class="small" href="#/especies?bio=${d.bio}.${I.c}">(ver todas)</a><br><span class="small muted">${esc(d.explica)}</span>
    <ul class="plain-list small">${I.o.map(obra).join("")}</ul></div>`;
}

// GRIIS Venezuela: la ficha dice cómo la registra (exótica, invasora) y con qué nombre; si POWO/WCVP la da
// nativa de Venezuela, lo dice también: el estatus sigue a POWO (build_web_data.py, regla 5).
function griisNota(G, sp, W) {
  if (!G) return "";
  const nombre = G[0] && G[0] !== sp.name ? ` (como <i>${esc(G[0])}</i>)` : "";
  const nativaPowo = Object.values(W?.ven || {}).includes("n");
  return `<br><span class="small">${esc(refIn("griis"))} la registra como especie exótica${G[1] ? " <b>invasora</b>" : ""} en Venezuela${nombre}.${nativaPowo ? ` Según la WCVP ${esc(refParen("wcvp"))} es nativa de Venezuela: el estatus sigue a POWO.` : ""}</span>`;
}

// Especie «Nativa» que la WCVP no registra en Venezuela (scripts/territorio.py → ZONA_CERCANA, copiada en
// flora.json → meta.zona_cercana): es nativa por defecto, y la ficha dice en qué zonas cercanas la da nativa
// POWO o que solo lo es lejos del país. Si su presencia está en duda (respaldo 3 o 4), remite al respaldo:
// el estatus no lo mezcla (decisión del autor, 2026-12-20).
function notaZonaCercana(sp, W, areas, M) {
  const Z = M.zona_cercana;
  if (!W || !areas || !Z || sp.bio !== 1 || Object.keys(W.ven || {}).length) return "";
  const zona = new Set(Z.codigos);
  const cerca = (W.nat || []).map((it) => areas[Array.isArray(it) ? it[0] : it]).filter((a) => zona.has(a[0])).map((a) => a[1]);
  const duda = RESPALDO_NIVELES[sp.resp]?.aviso ? " Figura como nativa por defecto; su presencia en el país está en duda (ver «Respaldo de la presencia»)." : "";
  if (cerca.length) return `<br><span class="small">La WCVP no la registra en Venezuela; sí como nativa en ${esc(cerca.sort((a, b) => a.localeCompare(b, "es")).join(", "))}.${duda}</span>`;
  if (!W.nat?.length) return duda ? `<br><span class="small">La WCVP no la registra en Venezuela.${duda}</span>` : "";
  return `<br><span class="note">La WCVP no la registra en Venezuela y la da como nativa solo lejos del país (fuera de ${esc(Z.nombres.join(", "))}).${duda}</span>`;
}

// Estatus en Venezuela según la WCVP (wcvp.json → ven: {VEN|VNA: "n"|"i"}): «introducida en Venezuela»,
// «nativa en Venezuela y en las Antillas venezolanas»… Cadena vacía si la WCVP no lista VEN ni VNA.
function estatusWcvp(W) {
  return Object.entries(W?.ven || {}).map(([c, s]) => `${s === "n" ? "nativa" : "introducida"} en ${c === "VEN" ? "Venezuela" : "las Antillas venezolanas"}${W.venQ?.includes(c) ? " (presencia dudosa según la WCVP)" : ""}`).join(" y ");
}

function globalDist(W, areas, sp) {
  const group = (list) => {
    const byRegion = new Map();
    for (const item of list || []) {
      const [ai, flag] = Array.isArray(item) ? item : [item, 0];
      const [code, name, region] = areas[ai];
      if (!byRegion.has(region)) byRegion.set(region, []);
      byRegion.get(region).push(`${esc(name)}${flag & 1 ? " <em>(extinta)</em>" : ""}${flag & 2 ? " <em>(dudosa)</em>" : ""}`);
    }
    return [...byRegion].sort((a, b) => a[0].localeCompare(b[0], "es")).map(([r, l]) => `<li><strong>${esc(r)}:</strong> ${l.sort((a, b) => a.localeCompare(b, "es")).join(", ")}</li>`).join("");
  };
  const venTxt = estatusWcvp(W);
  return `
    ${W.geo ? `<details class="small"><summary>Resumen de la distribución en WCVP (texto original, en inglés)</summary>${esc(W.geo)}</details>` : ""}
    ${venTxt ? `<p>Según WCVP, es ${esc(venTxt)}.</p>` : `<p class="note">La WCVP no la registra en Venezuela (VEN) ni en las Antillas venezolanas (VNA).${sp.bio === 1 ? " Está aquí por las fuentes venezolanas de la ficha; como ninguna la da introducida ni cultivada, figura como nativa por defecto." : ""}</p>`}
    ${W.nat?.length ? `<h3>Nativa en ${fmt(W.nat.length)} ${W.nat.length === 1 ? "región" : "regiones"} del mundo</h3><ul class="dist-list">${group(W.nat)}</ul>` : ""}
    ${W.int?.length ? `<h3>Introducida en ${fmt(W.int.length)} ${W.int.length === 1 ? "región" : "regiones"} del mundo</h3><ul class="dist-list intro">${group(W.int)}</ul>` : ""}
    <p class="cite">Fuente: ${esc(refCite("wcvp"))}. Regiones del esquema geográfico TDWG, nivel 3 (${esc(refIn("tdwg"))}), con sus nombres en español.</p>`;
}

// Fórmula de un híbrido de la WCVP («T. carthagenense × T. luridum»): nombres en cursiva, «×» en redonda
function formulaHibrido(f) {
  return String(f).split(/\s+×\s+/).map((x) => `<i>${esc(x)}</i>`).join(" × ");
}

function ecologyBlock(sp, F, eco, obras) {
  const parts = [];
  const ecoGps = (F.ecos_gps || []).map((e) => (typeof e === "string" ? e : e.name));
  // Bibliografía por formación, cada fuente con su nombre (ecosistemas_flora.json → libroRojo, inventarios)
  const ecoBib = [];
  const nombres = new Set([...(eco?.libroRojo ? Object.keys(eco.libroRojo) : []), ...(eco?.inventarios ? Object.keys(eco.inventarios) : [])]);
  for (const n of [...nombres].sort((a, b) => a.localeCompare(b, "es"))) {
    const fuentes = [];
    if ((eco.libroRojo?.[n] || []).includes(sp.id)) fuentes.push(`Libro Rojo de los Ecosistemas (${refIn("ecosistemas")}; ${refIn("ecoFichas")})`);
    for (const [o, ids] of Object.entries(eco.inventarios?.[n] || {})) if (ids.includes(sp.id)) fuentes.push(obras?.get(o)?.cita_corta || o);
    if (fuentes.length) ecoBib.push({ n, fuentes });
  }
  if (ecoGps.length) parts.push(`<h3>Formaciones vegetales donde hay registros con coordenadas</h3><ul class="tags">${ecoGps.map((n) => `<li>${esc(n)}</li>`).join("")}</ul>`);
  if (ecoBib.length) parts.push(`<h3>Formaciones vegetales donde la cita la bibliografía</h3><ul class="dist-list">${ecoBib.map(({ n, fuentes }) => `<li><strong>${esc(n)}:</strong> ${esc(fuentes.join("; "))}</li>`).join("")}</ul><p class="muted small">«Libro Rojo de los Ecosistemas»: la especie aparece nombrada al describir la formación (descripción general o ficha) en el ${esc(refName("libroRojoEco"))}. Las demás son inventarios regionales hechos en esa formación.</p>`);
  if ((F.ups_gps || []).length) parts.push(`<h3>Unidades de paisaje donde hay registros con coordenadas</h3><ul class="tags">${F.ups_gps.map((n) => `<li>${esc(n)}</li>`).join("")}</ul>`);
  return parts.length ? parts.join("") + `<p class="cite">Mapa de formaciones vegetales y unidades de paisaje: ${esc(refCite("ecosistemas"))}.</p>` : `<p class="muted">Sin asignación a formaciones vegetales ni unidades de paisaje.</p>`;
}

async function drawMap(ficha, matrix, spId) {
  const [estados] = await Promise.all([loadJSON("estados"), loadVendor("maplibre").catch(() => null)]);
  const el = document.getElementById("taxon-map");
  if (!el || !window.maplibregl || miniMap) return;
  const fc = { type: "FeatureCollection", features: estados.features.map((f) => {
    // Solo cuentan las evidencias de presencia: no las de auditoría ni las dudosas
    const ks = matrix.has(f.properties.id) ? Object.keys(matrix.get(f.properties.id)) : [];
    const n = ks.filter(cuentaComoPresencia).length;
    const hasRes = ks.some((k) => EVIDENCE_BY_KEY[k]?.audit);
    const hasDud = ks.some((k) => EVIDENCE_BY_KEY[k]?.doubtful);
    const hasCul = ks.some((k) => EVIDENCE_BY_KEY[k]?.cultivated);
    return { ...f, properties: { ...f.properties, n, res: hasRes ? 1 : 0, dud: hasDud ? 1 : 0, cul: hasCul ? 1 : 0 } };
  }) };
  const b = BASEMAPS.claro;
  miniMap = new maplibregl.Map({
    container: el, locale: MAP_LOCALE,
    style: { version: 8, sources: { base: { type: "raster", tiles: b.tiles, tileSize: 256, maxzoom: b.maxzoom || 18, attribution: b.attribution } }, layers: [{ id: "bg", type: "background", paint: { "background-color": "#e9ece4" } }, { id: "base", type: "raster", source: "base" }] },
    bounds: [[-73.5, 0.6], [-58, 12.3]], fitBoundsOptions: { padding: 8 }, attributionControl: { compact: true },
    ...mapTouchOptions(),
  });
  miniMap.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
  miniMap.on("load", async () => {
    dibujarEsequibo(miniMap, { antes: "st-fill" });   // sin esperar: si llega después, queda debajo de los estados
    miniMap.addSource("st", { type: "geojson", data: fc });
    miniMap.addLayer({ id: "st-fill", type: "fill", source: "st", paint: {
      "fill-color": ["step", ["get", "n"], EV_RAMP[0], 1, EV_RAMP[1], 2, EV_RAMP[2], 3, EV_RAMP[3], 4, EV_RAMP[4], 5, EV_RAMP[5]],
      "fill-opacity": ["case", [">", ["get", "n"], 0], 0.85, 0.35] } });
    miniMap.addLayer({ id: "st-res", type: "line", source: "st", filter: ["==", ["get", "res"], 1], paint: { "line-color": "#8a8a8a", "line-width": 2, "line-dasharray": [1, 1] } });
    miniMap.addLayer({ id: "st-cul", type: "line", source: "st", filter: ["==", ["get", "cul"], 1], paint: { "line-color": EVIDENCE_BY_KEY.hgc?.color || "#b08d57", "line-width": 2, "line-dasharray": [1, 2] } });
    miniMap.addLayer({ id: "st-dud", type: "line", source: "st", filter: ["==", ["get", "dud"], 1], paint: { "line-color": EVIDENCE_BY_KEY.catQ?.color || "#9cbde3", "line-width": 2, "line-dasharray": [2, 1] } });
    miniMap.addLayer({ id: "st-line", type: "line", source: "st", paint: { "line-color": "#fff", "line-width": 0.8 } });
    const pop = new maplibregl.Popup({ closeButton: false, closeOnClick: false, className: "hover-pop" });
    miniMap.on("mousemove", "st-fill", (e) => {
      const p = e.features[0].properties;
      const ks = matrix.get(p.id) ? orderedKeys(Object.keys(matrix.get(p.id))) : [];
      pop.setLngLat(e.lngLat).setHTML(`<strong>${esc(STATES[p.id] || p.name)}</strong><br>${ks.length ? ks.map((k) => esc(evidenceDef(k).short)).join(" · ") : "Sin evidencia"}`).addTo(miniMap);
    });
    miniMap.on("mouseleave", "st-fill", () => pop.remove());
    try {
      const feats = [];
      for (const [, lat, lon, src, n] of ficha.gps) feats.push({ type: "Feature", properties: { src, n }, geometry: { type: "Point", coordinates: [lon, lat] } });
      // Ejemplares cultivados de GBIF («Cultivada (herbario)»): se ven, con su color, pero no son presencia
      const cult = ficha.cultivadas;
      for (const [, lat, lon, n, f] of cult) feats.push({ type: "Feature", properties: { src: "C" + (f || "G"), n }, geometry: { type: "Point", coordinates: [lon, lat] } });
      // Ejemplares sin coordenadas situados por la localidad de su etiqueta: anillo hueco, no son GPS
      const etq = (ficha.ejemplaresEtiqueta?.species?.[String(spId)] || []).filter((e) => e.pt);
      for (const e of etq) feats.push({ type: "Feature", properties: { src: "E", n: 1 }, geometry: { type: "Point", coordinates: [e.pt[1], e.pt[0]] } });
      if (!miniMap) return;
      const colEtq = EVIDENCE_BY_KEY.het.color;
      const colCult = EVIDENCE_BY_KEY.hgc?.color || "#b08d57";
      miniMap.addSource("pts", { type: "geojson", data: { type: "FeatureCollection", features: feats } });
      const colCultP = EVIDENCE_BY_KEY.hpc?.color || "#c9a36b";
      miniMap.addLayer({ id: "pts", type: "circle", source: "pts", paint: { "circle-radius": 3.5, "circle-color": ["match", ["get", "src"], "P", "#138a72", "CG", colCult, "CP", colCultP, "E", "#fff", "#e8590c"], "circle-stroke-color": ["match", ["get", "src"], "E", colEtq, "#fff"], "circle-stroke-width": ["match", ["get", "src"], "E", 2.2, 1] } });
      const lg = document.getElementById("gps-legend");
      const nGps = feats.length - cult.length - etq.length;
      if (lg) lg.innerHTML = (nGps ? `<span class="dot" style="background:#e8590c"></span> GBIF · <span class="dot" style="background:#138a72"></span> PteridoPortal — ${fmt(nGps)} coordenadas únicas` : "Sin coordenadas georreferenciadas.")
        + (cult.length ? `<br><span class="dot" style="background:${colCult}"></span> ${fmt(cult.length)} coordenada${cult.length === 1 ? "" : "s"} de ejemplares cultivados (no cuentan como presencia)` : "")
        + (etq.length ? `<br><span class="dot" style="background:#fff;border:2px solid ${colEtq}"></span> ${fmt(etq.length)} ejemplar${etq.length === 1 ? "" : "es"} sin coordenadas, situado${etq.length === 1 ? "" : "s"} por la localidad de su etiqueta (punto aproximado)` : "");
    } catch (err) { console.warn(err); }
  });
}

// «Nombre en el Nuevo Catálogo»: solo las entradas del Catálogo que no repiten el nombre y el autor de la
// cabecera (WCVP). Si el Catálogo usa otro nombre, se dice qué es según la WCVP (sinónimos de flora.json);
// un nombre que no está entre ellos o que es una «Variante ortográfica» se unió por la regla de grafías.
const normAutor = (a) => (a || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[\s.]/g, "").toLowerCase();
function nombreCatalogoBlock(CN, sp, W) {
  const autorWcvp = sp.author || W?.a || "";
  const filas = CN.filter(([n, a]) => n !== sp.name || normAutor(a) !== normAutor(autorWcvp));
  if (!filas.length) return "";
  const relacion = (n) => {
    if (n === sp.name) return "el Catálogo imprime otro autor";
    const st = sp.synonyms.find((x) => x.name === n)?.status;
    if (!st || st === "Variante ortográfica") return `grafía del Catálogo; se une a ${sciName(sp.name)}`;
    if (st.startsWith("Sinónimo")) return `en la WCVP es sinónimo de ${sciName(sp.name)}`;
    return `en la WCVP: ${esc(synStatus(st).toLowerCase())}; corresponde a ${sciName(sp.name)}`;
  };
  return `<dt>Nombre en el Nuevo Catálogo</dt><dd>${filas.map(([n, a, pub, p]) => `${sciAuth(n, a)}${pub ? `, ${esc(pub)}` : ""} <span class="muted">(p. ${esc(p)}; ${relacion(n)})</span>`).join("<br>")}<br><span class="muted small">Tal como lo imprime el ${esc(refName("catalogo"))}. La autoría que se muestra arriba es la de la ${esc(refName("wcvp"))}.</span></dd>`;
}


// Nombres comunes de las obras y de las etiquetas de herbario (nombres_comunes.json): arriba, cada nombre una vez,
// primero los que dan más fuentes; plegado, quién lo dice, con la página o el ejemplar y el taxón tal como lo
// imprime la obra si no es el nombre aceptado (una variedad, un sinónimo). Ninguna fuente se mezcla con otra.
function nombresComunesObras(vernDB, sp) {
  const filas = vernDB?.species[String(sp.id)] || [];
  if (!filas.length) return "";
  const M = new Map();
  for (const [oid, pag, taxon, nombres, ejemplares] of filas) nombres.forEach((n, i) => {
    const k = clave(n);
    if (!k) return;
    if (!M.has(k)) M.set(k, { grafias: new Map(), fuentes: new Map() });
    const e = M.get(k), g = n.replace(/\s*\([^)]*\)/g, "").trim(), G = g.charAt(0).toUpperCase() + g.slice(1);
    e.grafias.set(G, (e.grafias.get(G) || 0) + 1);
    if (e.fuentes.has(oid)) return;
    const f = vernDB.meta.fuentes[oid] || {};
    const entre = n.match(/\(([^)]+)\)/)?.[1];   // la región o la lengua que da la obra
    const como = taxon !== sp.name && oid !== "etiquetas" ? `, como ${sciName(taxon)}` : "";
    e.fuentes.set(oid, oid === "etiquetas" ? `etiqueta de herbario: ${esc(ejemplares?.[i] || "")}${entre ? `, «${esc(entre)}»` : ""}`
      : `<span title="${esc(`${f.obra || ""}. ${f.alcance || ""}`)}">${esc(f.cita || oid)}, p. ${esc(pag)}${entre ? `, «${esc(entre)}»` : ""}${como}</span>`);
  });
  const conTilde = (n) => (norm(n) === n.toLowerCase() ? 0 : 1);
  const L = [...M.values()].map((e) => ({ label: [...e.grafias].sort((a, b) => b[1] - a[1] || conTilde(b[0]) - conTilde(a[0]))[0][0], fuentes: [...e.fuentes.values()] }))
    .sort((a, b) => b.fuentes.length - a.fuentes.length || a.label.localeCompare(b.label, "es"));
  const MAX = 12, resto = L.length - MAX;
  return `<div class="vern-line vern-obras" data-obras="${esc([...new Set(filas.map((f) => f[0]))].join(" "))}">
    <p>Nombres comunes en Venezuela: ${L.slice(0, MAX).map((e) => `<b>${esc(e.label)}</b>`).join(", ")}${resto > 0 ? ` y ${resto} más` : ""}</p>
    <details><summary>Quién da cada nombre</summary><ul>${L.map((e) => `<li><a href="#/especies?q=${encodeURIComponent(e.label)}" title="Ver las plantas que llevan este nombre">${esc(e.label)}</a> <span>(${e.fuentes.join("; ")})</span></li>`).join("")}</ul></details></div>`;
}
