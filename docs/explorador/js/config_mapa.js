// =============================================================================
// Configuración cartográfica del Explorador: mapas base y relieve (DEM).
// Se reexporta desde config.js, así que las vistas pueden importar de cualquiera.
// =============================================================================

// Mapas base (mismos servicios que el portal anterior, docs/js/map.js).
//  labels: capa opcional de nombres y límites que se dibuja ENCIMA de las capas
//          temáticas (así los países vecinos y las ciudades siguen visibles).
//  dark  : fondo oscuro (la interfaz ajusta contrastes).
// El primero marcado default:true es el que se abre por defecto.
const ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services";
export const BASEMAPS = {
  satelite_etiquetas: {
    label: "Satélite con etiquetas", default: true, dark: true, maxzoom: 17,
    tiles: [`${ESRI}/World_Imagery/MapServer/tile/{z}/{y}/{x}`],
    labels: [`${ESRI}/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}`],
    attribution: "Imágenes © Esri, Maxar, Earthstar Geographics · Límites y nombres © Esri",
  },
  satelite: {
    label: "Satélite", dark: true, maxzoom: 17,
    tiles: [`${ESRI}/World_Imagery/MapServer/tile/{z}/{y}/{x}`],
    attribution: "Imágenes © Esri, Maxar, Earthstar Geographics",
  },
  topografico: {
    label: "Topográfico", maxzoom: 17,
    tiles: [`${ESRI}/World_Topo_Map/MapServer/tile/{z}/{y}/{x}`],
    attribution: "© Esri, HERE, Garmin, OpenStreetMap",
  },
  // Claro y oscuro: lienzos grises de Esri, sin clave de API (los de CARTO la exigen desde 2026 y
  // sin ella muestran la marca «API KEY REQUIRED»; decisión del autor, 2026-12-02).
  claro: {
    label: "Claro", maxzoom: 16,
    tiles: [`${ESRI}/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}`],
    labels: [`${ESRI}/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}`],
    attribution: "© Esri, HERE, Garmin, © OpenStreetMap contributors",
  },
  oscuro: {
    label: "Oscuro", dark: true, maxzoom: 16,
    tiles: [`${ESRI}/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}`],
    labels: [`${ESRI}/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}`],
    attribution: "© Esri, HERE, Garmin, © OpenStreetMap contributors",
  },
  osm: {
    label: "OpenStreetMap", maxzoom: 19,
    tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
    attribution: "© OpenStreetMap contributors",
  },
};
export const DEFAULT_BASEMAP = Object.keys(BASEMAPS).find((k) => BASEMAPS[k].default) || Object.keys(BASEMAPS)[0];

// ---------------------------------------------------------------------------
// Relieve (DEM). Datos generados por scripts/build_relieve.py:
//   stats : estadísticas altitudinales por estado (límites del selector, superficies)
//   dem   : teselas WebP sin pérdida; elevación = R*256 + G - offset; B = código de estado
//   shade : sombreado del relieve (solo visual)
// La rampa hipsométrica es solo una convención de color; los límites y las
// superficies salen siempre de stats, nunca de los colores.
// La cita de la fuente está en config.js → REFS.srtm.
// ---------------------------------------------------------------------------
// Cumbres medidas en el terreno, más altas que lo que da el DEM (el SRTM de 30 m suaviza las cumbres
// estrechas). Se muestran junto a la cota del modelo; las superficies siguen saliendo del DEM.
export const CUMBRES = [
  { estado: "ME", nombre: "Pico Bolívar", altura: 4978,
    fuente: "medición GPS de 2002 del Instituto Geográfico de Venezuela Simón Bolívar (IGVSB)" },
];

export const RELIEF = {
  stats: "data/relieve_estados.json",
  tileInfo: "data/dem/info.json",
  dem: "data/dem/{z}/{x}/{y}.webp",
  shade: "data/sombreado/{z}/{x}/{y}.webp",
  offset: 10000,
  bNoData: 255,
  step: 10,                 // m; igual a bin_m del histograma (se comprueba al cargar)
  chartBin: 100,            // m; agregación del histograma dibujado
  ramp: [
    [-100, "#2f6b3a"], [0, "#3d7a3a"], [200, "#6f9a43"], [500, "#a3b55a"], [1000, "#d6c77a"],
    [1500, "#cfa766"], [2000, "#b07f4f"], [2500, "#8f5f3f"], [3000, "#7c5444"],
    [3500, "#9a8a82"], [4000, "#c9c1bb"], [4600, "#f4f2f0"],
  ],
  outColor: [214, 214, 206, 120],   // píxeles de los estados elegidos fuera del rango
  inAlpha: 225,
};

