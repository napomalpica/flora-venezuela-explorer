// Lista de toda la bibliografía que usa hoy el portal, generada desde los datos publicados
// (nada se escribe a mano aquí):
//   1. Fuentes principales, bases de datos y cartografía: docs/explorador/js/config.js → REFS,
//      con los huecos ({iucn_anio}, {co_doi}, {griis_*}…) rellenados con flora.json → meta.
//   2. Obras regionales: docs/explorador/data/obras.json (cita_completa, verificada en citas_obras.csv).
//   3. Protólogos y revisiones taxonómicas: docs/explorador/data/protologos.json (cita de cada fila).
//   4. Descripciones de especies: docs/explorador/data/descripciones/b*.json (obra y conjunto de datos de GBIF).
// Salida: data-curacion/bibliografia_en_uso.md
//
// Uso (Node ≥ 22):  node scripts/bibliografia_en_uso.mjs

import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), "..");
const leer = (ruta) => JSON.parse(readFileSync(join(RAIZ, ruta), "utf8"));
const SALIDA = join(RAIZ, "data-curacion", "bibliografia_en_uso.md");

const { REFS, refFull, usarMetaEnCitas } = await import(
  pathToFileURL(join(RAIZ, "docs", "explorador", "js", "config.js")).href
);

const flora = leer("docs/data/flora.json");
usarMetaEnCitas(flora.meta || {});

const orden = (a, b) => a.localeCompare(b, "es", { sensitivity: "base" });

// 1. Fuentes principales
const principales = Object.keys(REFS)
  .map((k) => ({ clave: k, nombre: REFS[k].nombre, cita: refFull(k) }))
  .sort((a, b) => orden(a.cita, b.cita));

// 2. Obras regionales
const obrasJson = leer("docs/explorador/data/obras.json");
const obras = obrasJson.obras
  .map((o) => ({
    id: o.id_obra,
    cita: o.cita_completa,
    estados: (o.estados || []).join(" "),
    especies: o.n_especies_powo ?? "",
    categoria: o.categoria || "",
    incompleta: /incompleta/i.test(o.cita_verificacion || ""),
  }))
  .sort((a, b) => orden(a.cita, b.cita));

// 3. Protólogos y revisiones
const proto = leer("docs/explorador/data/protologos.json");
const porCita = new Map();
for (const filas of Object.values(proto.species)) {
  for (const f of filas) {
    if (!f.cita) continue;
    const e = porCita.get(f.cita) || { especies: 0, estados: new Set() };
    e.especies += 1;
    (f.est || []).forEach((s) => e.estados.add(s));
    porCita.set(f.cita, e);
  }
}
const incompletas = new Set(proto.meta?.citas_incompletas || []);
const protologos = [...porCita.entries()]
  .map(([cita, e]) => ({ cita, especies: e.especies, estados: [...e.estados].sort().join(" "), incompleta: incompletas.has(cita) }))
  .sort((a, b) => orden(a.cita, b.cita));

// 4. Descripciones (tratamientos taxonómicos vía GBIF)
const dirDesc = join(RAIZ, "docs", "explorador", "data", "descripciones");
const porObra = new Map();
for (const archivo of readdirSync(dirDesc).filter((n) => /^b\d+\.json$/.test(n))) {
  const bloque = JSON.parse(readFileSync(join(dirDesc, archivo), "utf8"));
  for (const sp of Object.values(bloque)) {
    const vistas = new Set();
    for (const d of sp.d || []) {
      const clave = `${d.fuente || ""}\u0000${d.dataset || ""}`;
      if (vistas.has(clave)) continue;
      vistas.add(clave);
      const e = porObra.get(clave) || { fuente: d.fuente || "", dataset: d.dataset || "", licencia: d.license || "", especies: 0 };
      e.especies += 1;
      porObra.set(clave, e);
    }
  }
}
const descripciones = [...porObra.values()].sort((a, b) => orden(a.fuente, b.fuente));

// Documento
const L = [];
const total = principales.length + obras.length + protologos.length + descripciones.length;
L.push("# Bibliografía en uso · Flora Vascular de Venezuela", "");
L.push(`> Generado con \`node scripts/bibliografia_en_uso.mjs\` el ${new Date().toISOString().slice(0, 10)}, desde los datos que publica el portal. No editar a mano.`, "");
L.push("| Grupo | Origen | Referencias |", "|---|---|---:|");
L.push(`| 1. Fuentes principales, bases de datos y cartografía | \`config.js → REFS\` | ${principales.length} |`);
L.push(`| 2. Obras regionales (inventarios, catálogos, listas) | \`obras.json\` | ${obras.length} |`);
L.push(`| 3. Protólogos y revisiones taxonómicas | \`protologos.json\` | ${protologos.length} |`);
L.push(`| 4. Descripciones de especies (tratamientos vía GBIF) | \`descripciones/\` | ${descripciones.length} |`);
L.push(`| **Total** | | **${total}** |`, "");

L.push(`## 1. Fuentes principales, bases de datos y cartografía (${principales.length})`, "");
principales.forEach((r) => L.push(`- ${r.cita}  \n  *${r.nombre}* · \`REFS.${r.clave}\``));
L.push("");

L.push(`## 2. Obras regionales (${obras.length})`, "");
L.push("Estados de la obra y número de especies POWO que aporta al portal.", "");
obras.forEach((o) =>
  L.push(`- ${o.cita}${o.incompleta ? " **[cita incompleta]**" : ""}  \n  ${o.categoria} · ${o.estados || "sin estados"} · ${o.especies} especies · \`${o.id}\``)
);
L.push("");

L.push(`## 3. Protólogos y revisiones taxonómicas (${protologos.length})`, "");
L.push("Número de especies del portal que cita cada obra y estados que documenta (sin estado = la obra no da estado o la especie está fuera de Venezuela).", "");
protologos.forEach((p) =>
  L.push(`- ${p.cita}${p.incompleta ? " **[cita incompleta]**" : ""}  \n  ${p.especies} especie(s) · ${p.estados || "sin estado"}`)
);
L.push("");

L.push(`## 4. Descripciones de especies: tratamientos taxonómicos publicados en GBIF (${descripciones.length})`, "");
L.push("Obra (y conjunto de datos de GBIF si es distinto), licencia y número de especies con descripción.", "");
descripciones.forEach((d) =>
  L.push(`- ${d.fuente}${d.dataset && d.dataset !== d.fuente ? ` — conjunto de datos: ${d.dataset}` : ""} · ${d.licencia} · ${d.especies} especie(s)`)
);
L.push("");

writeFileSync(SALIDA, L.join("\n"), "utf8");
console.log(`Escrito ${SALIDA}`);
console.log(`Principales ${principales.length} · obras ${obras.length} · protólogos/revisiones ${protologos.length} · descripciones ${descripciones.length} · total ${total}`);
