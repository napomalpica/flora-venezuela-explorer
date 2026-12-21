// =============================================================================
// Cálculo del mapa de calor (sin DOM: lo comprueba también scripts/verificar_analisis_areas.mjs, R21).
// Cada celda guarda cuántas especies DISTINTAS tienen al menos un punto GPS a menos de `radioKm` de su centro.
// Una especie cuenta una sola vez por celda, tenga los ejemplares que tenga: si se sumaran ejemplares, el mapa
// diría dónde se ha colectado más, no dónde hay más especies.
// La rejilla es regular en Mercator, para que la imagen encaje con el mapa.
// =============================================================================
const RAD = Math.PI / 180;
const KM_GRADO = 6371.0088 * RAD;
const aY = (lat) => Math.log(Math.tan(Math.PI / 4 + (lat * RAD) / 2)) / RAD;      // latitud → «grados» Mercator
const aLat = (y) => (2 * Math.atan(Math.exp(y * RAD)) - Math.PI / 2) / RAD;

export function crearRejilla([x0, latMin, x1, latMax], paso) {
  const y0 = aY(latMin), y1 = aY(latMax);
  const nx = Math.ceil((x1 - x0) / paso), ny = Math.ceil((y1 - y0) / paso);
  const lats = Float64Array.from({ length: ny }, (_, j) => aLat(y1 - (j + 0.5) * paso));   // fila 0 = norte
  return {
    nx, ny, paso, x0, y1, lats,
    lon: (i) => x0 + (i + 0.5) * paso,
    fila: (lat) => Math.floor((y1 - aY(lat)) / paso),
    columna: (lon) => Math.floor((lon - x0) / paso),
    esquinas: [[x0, aLat(y1)], [x0 + nx * paso, aLat(y1)], [x0 + nx * paso, aLat(y1 - ny * paso)], [x0, aLat(y1 - ny * paso)]],
  };
}

/** porEspecie: Map id → puntos [id, lat, lon, …]; ids: especies que cuentan. */
export function contarEspecies(G, porEspecie, ids, radioKm) {
  const valores = new Uint16Array(G.nx * G.ny), visto = new Int32Array(G.nx * G.ny).fill(-1);
  const r2 = radioKm * radioKm;
  let especies = 0, sello = 0;
  for (const id of ids) {
    const pts = porEspecie.get(id);
    if (!pts) continue;
    especies++; sello++;
    for (const [, lat, lon] of pts) {
      const dLat = radioKm / KM_GRADO, km = KM_GRADO * Math.cos(lat * RAD), dLon = radioKm / km;
      const j0 = Math.max(0, G.fila(lat + dLat)), j1 = Math.min(G.ny - 1, G.fila(lat - dLat));
      const i0 = Math.max(0, G.columna(lon - dLon)), i1 = Math.min(G.nx - 1, G.columna(lon + dLon));
      for (let j = j0; j <= j1; j++) {
        const dy = (G.lats[j] - lat) * KM_GRADO;
        for (let i = i0; i <= i1; i++) {
          const c = j * G.nx + i;
          if (visto[c] === sello) continue;
          const dx = (G.lon(i) - lon) * km;
          if (dx * dx + dy * dy <= r2) { visto[c] = sello; valores[c]++; }
        }
      }
    }
  }
  return { valores, especies };
}
