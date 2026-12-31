// =============================================================================
// Escritor mínimo de libros de Excel (.xlsx), sin dependencias nuevas: arma los XML del formato y los
// comprime con JSZip, que ya usa el lector de KMZ (vendor/jszip.min.js).
//
//   hojas = [{ nombre, anchos: [n], filas: [fila], congelar: { filas, columnas }, filtro: true }]
//   fila  = [celda] o { alto, celdas: [celda] }
//   celda = null | texto | número | { v, estilo, enlace, combinar }   (combinar = columnas que ocupa)
//   estilo = { negrita, cursiva, fondo, color, tam, ajustar, centro, izquierda, borde }   (colores «#rrggbb»)
//
// Los textos se guardan como texto, nunca como fórmula: una celda que empieza por «=» no se ejecuta.
// =============================================================================
const MAX_TEXTO = 32767;   // límite de Excel por celda
const x = (s) => String(s).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/g, "")
  .replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const CAB = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
const NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main";
const REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships";
const argb = (c) => {   // «#rgb» o «#rrggbb» → AARRGGBB, lo único que admite Excel
  const h = c.slice(1).replace(/^(.)(.)(.)$/, "$1$1$2$2$3$3").toUpperCase();
  if (!/^[0-9A-F]{6}$/.test(h)) throw new Error(`xlsx.js: color no válido «${c}»`);
  return `FF${h}`;
};

export function letra(i) {   // 0 → A, 26 → AA
  let s = "";
  for (let n = i + 1; n; n = Math.floor((n - 1) / 26)) s = String.fromCharCode(65 + ((n - 1) % 26)) + s;
  return s;
}

function crearEstilos() {
  const ids = new Map([["{}", 0]]), fuentes = [], rellenos = [], xfs = [];
  const de = (lista, xml) => { const i = lista.indexOf(xml); return i >= 0 ? i : lista.push(xml) - 1; };
  const anadir = (e) => {
    const f = de(fuentes, `<font>${e.negrita ? "<b/>" : ""}${e.cursiva ? "<i/>" : ""}${e.enlace ? "<u/>" : ""}<sz val="${e.tam || 11}"/><color rgb="${argb(e.color || (e.enlace ? "#1f5fa8" : "#22261c"))}"/><name val="Calibri"/><family val="2"/></font>`);
    // Los rellenos 0 y 1 los reserva el formato
    const r = e.fondo ? 2 + de(rellenos, `<fill><patternFill patternType="solid"><fgColor rgb="${argb(e.fondo)}"/><bgColor indexed="64"/></patternFill></fill>`) : 0;
    xfs.push(`<xf numFmtId="0" fontId="${f}" fillId="${r}" borderId="${e.borde ? 1 : 0}" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="${e.ajustar ? "top" : "center"}"${e.centro ? ' horizontal="center"' : e.izquierda ? ' horizontal="left"' : ""}${e.ajustar ? ' wrapText="1"' : ""}/></xf>`);
  };
  anadir({});
  return {
    id(e) {
      const k = JSON.stringify(e || {});
      if (!ids.has(k)) { ids.set(k, xfs.length); anadir(e); }
      return ids.get(k);
    },
    xml: () => `${CAB}<styleSheet xmlns="${NS}"><fonts count="${fuentes.length}">${fuentes.join("")}</fonts>`
      + `<fills count="${rellenos.length + 2}"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>${rellenos.join("")}</fills>`
      + `<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border><border><left/><right/><top/><bottom style="thin"><color rgb="FFD9D9CF"/></bottom><diagonal/></border></borders>`
      + `<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="${xfs.length}">${xfs.join("")}</cellXfs>`
      + `<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>`,
  };
}

function hojaXML(h, estilos, activa) {
  const enlaces = [], unidas = [], filas = [];
  let ncol = 1;
  h.filas.forEach((f, i) => {
    const celdas = Array.isArray(f) ? f : f.celdas, out = [];
    ncol = Math.max(ncol, celdas.length);
    celdas.forEach((c, j) => {
      if (c == null || c === "") return;
      const o = typeof c === "object" ? c : { v: c }, ref = `${letra(j)}${i + 1}`;
      const s = estilos.id(o.enlace ? { ...o.estilo, enlace: true } : o.estilo), st = s ? ` s="${s}"` : "";
      if (o.enlace) enlaces.push([ref, o.enlace]);
      if (o.combinar > 1) unidas.push(`${ref}:${letra(j + o.combinar - 1)}${i + 1}`);
      if (o.v == null || o.v === "") out.push(`<c r="${ref}"${st}/>`);
      else if (typeof o.v === "number" && Number.isFinite(o.v)) out.push(`<c r="${ref}"${st}><v>${o.v}</v></c>`);
      else {
        const t = String(o.v);
        out.push(`<c r="${ref}"${st} t="inlineStr"><is><t xml:space="preserve">${x(t.length > MAX_TEXTO ? `${t.slice(0, MAX_TEXTO - 1)}…` : t)}</t></is></c>`);
      }
    });
    filas.push(`<row r="${i + 1}"${f.alto ? ` ht="${f.alto}" customHeight="1"` : ""}>${out.join("")}</row>`);
  });
  const { filas: nf = 0, columnas: nc = 0 } = h.congelar || {};
  const panel = nf || nc ? `<pane${nc ? ` xSplit="${nc}"` : ""}${nf ? ` ySplit="${nf}"` : ""} topLeftCell="${letra(nc)}${nf + 1}" activePane="${nf && nc ? "bottomRight" : nf ? "bottomLeft" : "topRight"}" state="frozen"/>` : "";
  const xml = `${CAB}<worksheet xmlns="${NS}" xmlns:r="${REL}"><sheetPr>${h.color ? `<tabColor rgb="${argb(h.color)}"/>` : ""}<pageSetUpPr fitToPage="1"/></sheetPr>`
    + `<sheetViews><sheetView${h.filtro ? "" : ' showGridLines="0"'}${activa ? ' tabSelected="1"' : ""} workbookViewId="0">${panel}</sheetView></sheetViews><sheetFormatPr defaultRowHeight="15"/>`
    + `<cols>${h.anchos.map((w, i) => `<col min="${i + 1}" max="${i + 1}" width="${w}" customWidth="1"/>`).join("")}</cols><sheetData>${filas.join("")}</sheetData>`
    + (h.filtro ? `<autoFilter ref="A1:${letra(ncol - 1)}${h.filas.length}"/>` : "")
    + (unidas.length ? `<mergeCells count="${unidas.length}">${unidas.map((r) => `<mergeCell ref="${r}"/>`).join("")}</mergeCells>` : "")
    + (enlaces.length ? `<hyperlinks>${enlaces.map(([r], i) => `<hyperlink ref="${r}" r:id="rId${i + 1}"/>`).join("")}</hyperlinks>` : "")
    + `<pageMargins left="0.5" right="0.5" top="0.6" bottom="0.6" header="0.3" footer="0.3"/><pageSetup orientation="landscape" fitToHeight="0"/></worksheet>`;
  const rels = enlaces.length ? `${CAB}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">${enlaces.map(([, u], i) => `<Relationship Id="rId${i + 1}" Type="${REL}/hyperlink" Target="${x(u)}" TargetMode="External"/>`).join("")}</Relationships>` : "";
  return { xml, rels };
}

/** Archivos del libro: { ruta: contenido }. */
export function archivosLibro(hojas, { titulo = "", autor = "" } = {}) {
  const estilos = crearEstilos(), out = {};
  hojas.forEach((h, i) => {
    const { xml, rels } = hojaXML(h, estilos, i === 0);
    out[`xl/worksheets/sheet${i + 1}.xml`] = xml;
    if (rels) out[`xl/worksheets/_rels/sheet${i + 1}.xml.rels`] = rels;
  });
  const CT = "application/vnd.openxmlformats-officedocument.spreadsheetml";
  const filtros = hojas.map((h, i) => (h.filtro ? `<definedName name="_xlnm._FilterDatabase" localSheetId="${i}" hidden="1">'${x(h.nombre)}'!$A$1:$${letra(Math.max(...h.filas.map((f) => (Array.isArray(f) ? f : f.celdas).length)) - 1)}$${h.filas.length}</definedName>` : "")).join("");
  out["xl/styles.xml"] = estilos.xml();
  out["xl/workbook.xml"] = `${CAB}<workbook xmlns="${NS}" xmlns:r="${REL}"><sheets>${hojas.map((h, i) => `<sheet name="${x(h.nombre)}" sheetId="${i + 1}" r:id="rId${i + 1}"/>`).join("")}</sheets>${filtros ? `<definedNames>${filtros}</definedNames>` : ""}</workbook>`;
  out["xl/_rels/workbook.xml.rels"] = `${CAB}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">${hojas.map((_, i) => `<Relationship Id="rId${i + 1}" Type="${REL}/worksheet" Target="worksheets/sheet${i + 1}.xml"/>`).join("")}<Relationship Id="rId${hojas.length + 1}" Type="${REL}/styles" Target="styles.xml"/></Relationships>`;
  out["_rels/.rels"] = `${CAB}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="${REL}/officeDocument" Target="xl/workbook.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>`;
  out["docProps/core.xml"] = `${CAB}<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>${x(titulo)}</dc:title><dc:creator>${x(autor)}</dc:creator></cp:coreProperties>`;
  out["[Content_Types].xml"] = `${CAB}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="${CT}.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="${CT}.styles+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>${hojas.map((_, i) => `<Override PartName="/xl/worksheets/sheet${i + 1}.xml" ContentType="${CT}.worksheet+xml"/>`).join("")}</Types>`;
  return out;
}

/** Libro comprimido. `tipo`: el de JSZip («blob» en la web, «nodebuffer» en las comprobaciones). */
export function comprimirLibro(JSZip, hojas, meta, tipo = "blob") {
  const zip = new JSZip(), A = archivosLibro(hojas, meta);
  // [Content_Types].xml va primero: algunos programas lo exigen para reconocer el archivo
  for (const r of ["[Content_Types].xml", ...Object.keys(A).filter((r) => r !== "[Content_Types].xml")]) zip.file(r, A[r]);
  return zip.generateAsync({ type: tipo, compression: "DEFLATE", mimeType: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
}
