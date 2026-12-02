// Fuentes, definiciones de evidencia y limitaciones conocidas (generado desde config + datos).
import { DB, getEvidence, loadJSON, getPdfCitas, getObras } from "../store.js";
import { EVIDENCE, LAYERS, STATES, REFS, refFull, refIn, refName, refCite } from "../config.js";
import { evidenceDef } from "../evidence.js";
import { $, $$, esc, fmt, evBadge, downloadCSV, ICONS } from "../ui.js";

export async function render(root) {
  root.innerHTML = `<div class="page"><div class="panel-loading"><div class="spinner"></div></div></div>`;
  const [ev, idx, pdfc, descIdx] = await Promise.all([getEvidence(), getObras(), getPdfCitas(), loadJSON("descripciones").catch(() => null)]);
  const pdfRes = pdfc?.meta?.resumen || {};
  const lowPdf = Object.entries(pdfRes).filter(([, r]) => r.especies_citadas && r.localizadas_en_pdf / r.especies_citadas < 0.5);
  const noLoc = DB.species.filter((s) => !DB.locatedIds.has(s.id)).length;
  const M = DB.meta;
  const evCount = {};
  for (const e of Object.values(ev.raw.species)) for (const k of Object.keys(e)) evCount[k] = (evCount[k] || 0) + 1;
  const pairs = {};
  for (const [, m] of ev.byState) for (const r of m.values()) for (const k of r.keys) pairs[k] = (pairs[k] || 0) + 1;
  const srcCount = M.fuentes.map((_, i) => DB.species.filter((s) => s.src.includes(i)).length);
  const obras = [...idx.values()].sort((a, b) => a.cita_completa.localeCompare(b.cita_completa, "es"));
  const m = ev.raw.meta;

  root.innerHTML = `<div class="page prose-page">
    <header class="page-head"><h1>Fuentes y método</h1>
      <p class="lead-sm">Este explorador integra varias fuentes sin fusionarlas. Cada dato conserva su origen para que cualquier conteo pueda auditarse.</p></header>

    <nav class="toc">${[["taxonomia", "Base taxonómica"], ["evidencias", "Tipos de evidencia"], ["analizador", "Analizador de áreas"], ["fichas", "Descripciones e imágenes"], ["capas", "Capas geográficas"], ["obras", "Obras regionales"], ["referencias", "Referencias"], ["limitaciones", "Limitaciones conocidas"], ["pipeline", "Regenerar los datos"]].map(([id, l]) => `<a href="#" data-to="${id}">${l}</a>`).join("")}</nav>

    <section id="taxonomia"><h2>Base taxonómica</h2>
      <p>El catálogo contiene <strong>${fmt(DB.species.length)}</strong> especies aceptadas y <strong>${fmt(DB.synonyms.length)}</strong> sinónimos vinculados. Todos los nombres se reconciliaron con la World Checklist of Vascular Plants (WCVP), la autoridad taxonómica del proyecto, consultable en ${refName("powo")}. Se citan por separado el artículo metodológico (${esc(refIn("wcvp"))}) y la base de datos de Kew (${esc(refIn("wcvpDatos"))}). Los sinónimos apuntan a su nombre aceptado y no duplican conteos.</p>
      <p class="small muted">Nota técnica: POWO no admite consultas automáticas, por lo que la resolución programática de nombres (por ejemplo, los nombres de la lista roja del Libro Rojo que no cruzaban con el catálogo) se hizo contra el volcado oficial de la WCVP publicado en GBIF (Govaerts, 2026; <a href="https://doi.org/10.15468/6h8ucr" target="_blank" rel="noopener">DOI 10.15468/6h8ucr</a>), consultado el 1 de diciembre de 2026: es el mismo backbone taxonómico que muestra POWO.</p>
      <table class="data-table"><thead><tr><th>Fuente nacional (flora.json → meta.fuentes)</th><th>Especies con registro</th></tr></thead><tbody>
        ${M.fuentes.map((f, i) => `<tr><td>${evBadge(evidenceDef(`src${i}`))}</td><td>${fmt(srcCount[i])}</td></tr>`).join("")}
      </tbody></table>
      <p>Distribución por estado y altitud de referencia: ${refName("catalogo")}. La altitud del Catálogo se toma de la hoja 1 del Excel base con las reglas de limpieza del pipeline del proyecto.</p>
      <p>Conservación: ${refName("libroRojo")} y Lista Roja de la UICN (${refIn("iucn")}; conjunto de datos con fecha ${esc(M.iucn_version || "no indicada")}). Se presentan siempre por separado. Las referencias completas están en <a href="#" data-to="referencias">Referencias</a>.</p>
      <p>La categoría del Libro Rojo se toma de la lista roja completa publicada en el libro (pp. 81-127; ${fmt(M.libro_rojo_lista?.especies_con_categoria_de_la_lista || 0)} especies del catálogo cruzadas por nombre aceptado, sinónimo, equivalencia publicada en el propio libro o, para los nombres restantes, con POWO/WCVP como autoridad: sinónimos según la WCVP (sin usar nombres mal aplicados) y variantes ortográficas asumidas solo si el nombre del libro no está en POWO, es de la misma familia y difiere en dos letras como máximo, siempre con una nota en la ficha. Los nombres que POWO deja sin ubicar («Unplaced») no se unen a ningún otro; <code>data-curacion/equivalencias_lista_roja_2020.csv</code>). Sustituye a la categoría del Excel base del proyecto, que no incluía las categorías LC ni DD y tenía filas desplazadas; los valores descartados y los nombres de la lista que no cruzan con el catálogo están en <code>data-curacion/auditoria_lista_roja_2020.csv</code>. El endemismo según el Libro Rojo sale del asterisco («*») de esa misma lista (${fmt(M.libro_rojo_lista?.endemicas_libro_rojo || 0)} especies): cuenta el de la especie o de un sinónimo, no el de una sola variedad, y se respeta el mismo veto de POWO que para el resto de fuentes. La lista transcrita se verificó entrada a entrada contra el PDF del libro (<code>scripts/verificar_lista_roja_pdf.py</code>).</p>
      <p>Banderas del pipeline: reconciliación WCVP ${M.wcvp_reconciled ? "activa" : "inactiva"}; filtro neotropical GBIF ${M.gbif_neotropical_filter ? "activo" : "inactivo"}; veto de endemismo por POWO ${M.powo_veto_endemismo ? "activo" : "inactivo"}; enriquecimiento de estados por GPS ${M.gps_state_enrichment ? "activo" : "inactivo"}.</p>
    </section>

    <section id="evidencias"><h2>Tipos de evidencia de presencia</h2>
      <p>Una especie puede tener varias evidencias en el mismo estado o polígono. Ninguna oculta a otra. Los nombres, colores y descripciones de esta tabla se generan desde la configuración (<code>js/config.js</code>) y los conteos desde <code>data/evidencia.json</code>.</p>
      <table class="data-table"><thead><tr><th>Evidencia</th><th>Método</th><th>Ámbito</th><th>Especies</th><th>Pares especie‑estado</th></tr></thead><tbody>
        ${EVIDENCE.map((e) => `<tr><td>${evBadge(e)}<p class="small">${esc(e.desc)}</p></td><td>${esc(e.method)}</td><td>${e.scopes.map(scopeLabel).join(", ")}</td><td>${evCount[e.key] != null ? fmt(evCount[e.key]) : "—"}</td><td>${pairs[e.key] != null ? fmt(pairs[e.key]) : "—"}</td></tr>`).join("")}
      </tbody></table>
      <p class="small muted">Archivos de origen: ${Object.entries(m.fuentes_archivo || {}).map(([k, v]) => `<code>${esc(k)}</code> ← ${esc(v)}`).join(" · ")}. Generado: ${esc(m.generado || "")}. Puntos GPS ubicados en algún estado: ${fmt(m.puntos_gps_en_estados)} de ${fmt(m.puntos_gps_total)}.</p>
    </section>

    <section id="analizador"><h2>Analizador de áreas</h2>
      <p>En el mapa, el botón <b>Analizar</b> permite elegir uno o varios territorios (estados, unidades de paisaje, formaciones vegetales, áreas protegidas, cuencas), dibujar un polígono o subir un archivo (.kml, .kmz, .geojson, .gpx o shapefile en .zip). Todo lo elegido se une en una sola zona, que puede recortarse por altitud (bandas de 200 m) y por formación vegetal. Internamente la zona se divide en celdas de estado × unidad de paisaje × banda de altitud × formación vegetal, con su superficie geodésica exacta (<code>data/celdas.json</code>). Se sigue la metodología del analizador del portal original, en cuatro niveles:</p>
      <ol class="plain-ol">
        <li><b>GPS dentro de la zona</b> (GBIF y PteridoPortal por separado).</li>
        <li><b>Bibliografía regional</b>: obras cuya área de estudio se cruza con el polígono; obras sin polígono que citan la especie en un estado del área (presencia si el área cubre ese estado por completo; si no, potencial, con la altitud de la especie); y revisiones taxonómicas nacionales, con el mismo criterio y desactivadas por defecto. Cada obra muestra la razón de su selección y puede activarse o desactivarse.</li>
        <li><b>Estado completo</b>: si la zona cubre ≥ 98 % de un estado y no hay recorte, se suman sus registros estatales (${refName("catalogo")}, y especímenes de herbario con estado declarado).</li>
        <li><b>Potencial según el Nuevo Catálogo de la Flora Vascular de Venezuela</b>: si el área cubre solo parte de un estado, se proyectan las especies que el Catálogo registra en ese estado y cuyo rango de altitud <i>en el propio Catálogo</i> se solapa con el del área. Las que no tienen otro registro en el área quedan como potenciales. Es una lista de referencia, no presencia verificada.</li>
      </ol>
      <p class="small muted">Diferencias con el portal original: las fuentes no se fusionan (cada especie conserva todas sus evidencias); el nivel 3 usa la evidencia estatal desagregada en lugar de los estados consolidados; y la bibliografía regional sin localidad en el área se trata como el Catálogo: es presencia en los estados que el área cubre por completo y potencial (estado + altitud de la especie) en los cubiertos solo en parte (si la obra no dice en qué estado está cada especie, solo cuentan las que otra fuente confirma en ese estado). La superficie de cada formación vegetal se calcula exactamente por cruce de capas, no por muestreo. La capa de formaciones tiene solapes entre polígonos (unos 1.490 km²): cada trozo se asigna a una sola formación para no contarlo dos veces (<code>data-curacion/auditoria_solapes_formaciones.csv</code>).</p>
    </section>

    <section id="fichas"><h2>Descripciones e imágenes</h2>
      <p><b>Descripciones.</b> La columna «Descripción General» del Excel base está vacía. Las descripciones proceden de ${refName("powo")} y se muestran siempre con la obra original que cita POWO (p. ej., Flora do Brasil). ${descIdx ? `Integradas: ${fmt(descIdx.meta.con_descripcion)} especies con descripción de ${fmt(descIdx.meta.consultadas)} consultadas (${esc(descIdx.meta.generado)}).` : `<span class="note-inline">Aún no se han descargado: ejecute <code>python scripts/descargar_descripciones_powo.py</code>.</span>`}</p>
      <p>Además, para cada especie se indica en qué página del PDF la tratan las monografías, sinopsis y floras venezolanas integradas (${fmt(Object.keys(pdfRes).length)} obras indexadas). Las páginas son las del archivo PDF, no la paginación impresa.</p>
      <p><b>Imágenes.</b> Se consultan en vivo en GBIF al abrir una ficha, solo con licencias Creative Commons, mostrando autor, licencia y enlace al registro original. No se almacenan copias.</p>
    </section>

    <section id="capas"><h2>Capas geográficas</h2>
      <ul class="plain">${LAYERS.map((l) => `<li><strong>${esc(l.label)}.</strong> ${esc(l.citation)}</li>`).join("")}</ul>
    </section>

    <section id="obras"><h2>Obras florísticas regionales (${fmt(obras.length)})</h2>
      <p>Inventarios, catálogos y revisiones indexados en <code>regionales_index.json</code>. Cada cita se verificó contra el PDF de la obra (cabecera, portada o encabezado de página) y se cura en <code>data-curacion/citas_obras.csv</code>; pasa el cursor sobre ⓘ para ver de dónde se tomó. «En base» = nombres que coinciden con una especie aceptada del catálogo.</p>
      <div class="results-tools"><button type="button" class="btn-ghost" id="obras-csv">${ICONS.download} Descargar tabla</button></div>
      <div class="table-wrap"><table class="data-table obras"><thead><tr><th>Obra</th><th>Estados</th><th>En base</th><th>Nuevas para el portal</th><th>Polígono</th></tr></thead><tbody>
        ${obras.map((o) => `<tr><td>${esc(o.cita_completa)}${o.cita_verificacion ? ` <span class="muted" title="Verificación: ${esc(o.cita_verificacion)}">ⓘ</span>` : o.cita_provisional ? ` <span class="note-inline">cita sin verificar</span>` : ""}${o.categoria ? ` <span class="muted">· ${esc(o.categoria)}</span>` : ""}${o.url ? ` <a href="${esc(o.url)}" target="_blank" rel="noopener">↗</a>` : ""}</td>
          <td>${(o.estados || []).map((s) => esc(STATES[s] || s)).join(", ")}</td><td>${fmt(o.n_en_base)}</td><td>${fmt(o.n_nuevas_para_portal)}</td><td>${o.tiene_poligono ? `<a href="#/mapa?capas=estados,zonas">Sí</a>` : "No"}</td></tr>`).join("")}
      </tbody></table></div>
    </section>

    <section id="referencias"><h2>Referencias</h2>
      <p>Fuentes principales de datos, citadas en el texto como se indica entre paréntesis. Las obras regionales se listan en la sección anterior.</p>
      <ul class="ref-list">${Object.keys(REFS).map((k) => [k, refFull(k, M)]).sort((a, b) => a[1].localeCompare(b[1], "es")).map(([k, r]) => `<li>${esc(r)} <span class="muted">— en el texto: ${esc(REFS[k].corta)}</span></li>`).join("")}</ul>
    </section>

    <section id="limitaciones"><h2>Limitaciones conocidas</h2>
      <ol class="plain-ol">
        <li><strong>Evidencia del Catálogo en <code>fichas_detalle.json</code>.</strong> En el portal anterior, el bloque <code>cat2008</code> se calculaba como estados consolidados menos los de GBIF/PteridoPortal (o todos, si el resto quedaba vacío), por lo que no reflejaba la distribución original del Catálogo. Este explorador no lo usa: reconstruye la evidencia del Catálogo desde <code>auditoria_taxonomia.csv</code>.</li>
        <li><strong>Formaciones vegetales.</strong> La descripción, el riesgo y la altitud de cada formación salen del ${esc(refName("libroRojoEco"))}, con su página: descripción general de ${esc(refCite("ecosistemas"))} y fichas de ${esc(refCite("ecoFichas"))} (<code>data-curacion/formaciones_libro_rojo.csv</code> y <code>altitud_formaciones.csv</code>). Para 11 de las 20 formaciones el libro no da altitud; para los arbustales tepuyanos se usa ${esc(refCite("huber1988"))}. Al hacer clic en una formación se abre su informe completo, igual que en cualquier zona analizada. En él, el Libro Rojo cuenta como fuente propia («${esc(evidenceDef("lre").short)}»: especies que nombra al describir la formación), y cada inventario regional aparece con su nombre.</li>
        <li><strong>Residuo sin desglose.</strong> ${fmt(m.pares_residuo)} pares especie‑estado de la distribución consolidada no se explican por ninguna fuente desagregada (la mayoría en Dependencias Federales). Se muestran con la etiqueta de auditoría.</li>
        <li><strong>Escala de las evidencias.</strong> El Catálogo, los especímenes con estado declarado y la mayoría de la bibliografía se refieren a estados. En áreas protegidas y cuencas solo hay evidencia por coordenadas.</li>
        <li><strong>Precisión de coordenadas.</strong> <code>ocurrencias_gps.json</code> redondea a 3 decimales (≈110 m); puntos en el límite entre dos polígonos pueden asignarse a uno u otro.</li>
        <li><strong>Nombres comunes.</strong> Provienen de la UICN y pueden incluir nombres de otros países.</li>
        <li><strong>Especies sin ubicación precisa.</strong> ${fmt(noLoc)} especies están registradas para Venezuela, pero ninguna fuente cargada les asigna un estado o una coordenada. Se listan con el filtro <a href="#/especies?ubic=no">«Sin ubicación precisa»</a>.</li>
        <li><strong>Índice de páginas de los PDF.</strong> ${lowPdf.length ? `Cobertura baja (< 50 %) en: ${lowPdf.map(([o, r]) => `${esc(o)} (${r.localizadas_en_pdf}/${r.especies_citadas})`).join(", ")}; probablemente son PDF escaneados sin capa de texto.` : "Todas las obras tienen buena cobertura."}</li>
        ${(() => { const inc = obras.filter((o) => (o.estados_sin_poligono || []).length); return inc.length ? `<li><strong>Polígonos de obras incompletos.</strong> En <code>zonas_regionales.geojson</code>, el polígono de estas obras no cubre todos los estados que declaran: ${inc.map((o) => `${esc(o.id_obra)} (falta ${o.estados_sin_poligono.map((x) => esc(STATES[x] || x)).join(", ")})`).join("; ")}. El analizador aplica en esos estados el criterio por estado y altitud y lo indica en la razón de selección; conviene corregir los polígonos.</li>` : ""; })()}
        <li><strong>Términos de uso.</strong> Antes de publicar el sitio, conviene revisar los términos de reutilización de los textos de POWO; las imágenes de GBIF se muestran con la licencia y la autoría de cada registro.</li>
        <li><strong>Año de la capa de cuencas.</strong> La capa procede del Geoportal de Provita, pero sus metadatos no indican el año de publicación.</li>
      </ol>
    </section>

    <section id="pipeline"><h2>Regenerar los datos</h2>
      <p>Desde la carpeta raíz del proyecto, después de ejecutar el pipeline habitual:</p>
      <pre><code>python scripts/descargar_arboles_endemicos.py  # lista roja de árboles endémicos (GBIF)
python scripts/build_explorador_data.py        # evidencia, conservación, capas, WCVP, obras
python scripts/indexar_pdfs_regionales.py      # páginas de cita en los PDF (requiere pymupdf)
python scripts/descargar_descripciones_powo.py # descripciones de POWO (reanudable; varias horas)</code></pre>
      <p>Para servir el sitio en local: <code>cd docs &amp;&amp; python -m http.server</code> y abrir <code>http://localhost:8000/explorador/</code>. Las citas de las obras se editan en <code>data-curacion/citas_obras.csv</code>; la correspondencia obra → PDF, en <code>data-curacion/obras_complemento.csv</code>. Las referencias de las fuentes principales están en <code>js/config.js</code> (REFS).</p>
    </section>
  </div>`;

  $$(".toc a", root).forEach((a) => a.addEventListener("click", (e) => { e.preventDefault(); document.getElementById(a.dataset.to)?.scrollIntoView({ behavior: "smooth" }); }));
  $("#obras-csv", root).addEventListener("click", () => downloadCSV("obras_regionales.csv",
    ["id_obra", "cita_corta", "cita_completa", "verificacion_cita", "categoria", "estados", "n_en_base", "n_nuevas_para_portal", "tiene_poligono", "url"],
    obras.map((o) => [o.id_obra, o.cita_corta, o.cita_completa, o.cita_verificacion || "", o.categoria, (o.estados || []).join(" "), o.n_en_base, o.n_nuevas_para_portal, o.tiene_poligono ? 1 : 0, o.url])));
}

function scopeLabel(s) {
  return { estado: "Estado", anp: "Áreas protegidas", cuencas: "Cuencas", ecosistemas: "Formaciones", zonas: "Áreas de obras" }[s] || s;
}
