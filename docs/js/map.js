/* ==========================================================================
   Motor Cartográfico MapLibre GL JS (v11 — Riqueza Estadal, Altitudinal y GPS)
   - Todas las opciones de «Variable representada en el mapa» se visualizan de
     inmediato sin tener que cambiar la geometría:
       1. richness     -> Coropleta verde de riqueza por estado (también visible en Híbrido).
       2. alt-richness -> Mapa de calor científico (celeste → azul → índigo) de riqueza
                          de especies por cada franja altitudinal de 200 m y estado.
       3. endemic      -> Coropleta ámbar/dorada de endémicas + localidades GPS clicables.
       4. threat       -> Coropleta carmesí de amenazadas + localidades GPS clicables.
       5. elevation    -> Gradiente topográfico clásico (amarillo → naranja → rojo, 0–4.600+ m).
   - Clic sobre puntos GPS abre directamente el Dossier Taxonómico de la especie.
   - Mini-mapa del Dossier muestra estados, cota altitudinal y puntos GPS reales.
   - Exportación directa de mapas en PNG (con leyenda) y GeoJSON (para QGIS).
   ========================================================================== */

const ESTADOS_META = {
  AM: { nombre: "Amazonas", lat: 3.4168, lon: -65.8561, min_alt: 70, max_alt: 2994, region: "Guayana y Pantepui", area: 177617 },
  AN: { nombre: "Anzoátegui", lat: 9.0500, lon: -64.3500, min_alt: 0, max_alt: 2400, region: "Región Nororiental", area: 43300 },
  AP: { nombre: "Apure", lat: 7.2500, lon: -68.2000, min_alt: 40, max_alt: 3200, region: "Los Llanos", area: 76500 },
  AR: { nombre: "Aragua", lat: 10.1200, lon: -67.2500, min_alt: 0, max_alt: 2430, region: "Cordillera de la Costa", area: 7014 },
  BA: { nombre: "Barinas", lat: 8.4000, lon: -69.8000, min_alt: 80, max_alt: 3900, region: "Andes y Piedemonte Llanero", area: 35200 },
  BO: { nombre: "Bolívar", lat: 6.2000, lon: -63.5000, min_alt: 20, max_alt: 2810, region: "Guayana y Pantepui", area: 240528 },
  CA: { nombre: "Carabobo", lat: 10.1500, lon: -68.0500, min_alt: 0, max_alt: 1950, region: "Cordillera de la Costa", area: 4650 },
  CO: { nombre: "Cojedes", lat: 9.3500, lon: -68.3000, min_alt: 60, max_alt: 1200, region: "Los Llanos", area: 14800 },
  DA: { nombre: "Delta Amacuro", lat: 8.6500, lon: -61.3500, min_alt: 0, max_alt: 650, region: "Delta del Orinoco", area: 40200 },
  DF: { nombre: "Distrito Capital y La Guaira", lat: 10.5200, lon: -66.9000, min_alt: 0, max_alt: 2765, region: "Cordillera de la Costa", area: 1930 },
  DE: { nombre: "Dependencias Federales", lat: 11.8500, lon: -66.6500, min_alt: 0, max_alt: 200, region: "Región Insular y Caribe", area: 342 },
  FA: { nombre: "Falcón", lat: 11.1500, lon: -69.7500, min_alt: 0, max_alt: 1550, region: "Sistema Coriano", area: 24800 },
  GU: { nombre: "Guárico", lat: 8.7500, lon: -66.3500, min_alt: 40, max_alt: 1450, region: "Los Llanos", area: 64986 },
  LA: { nombre: "Lara", lat: 10.1500, lon: -69.6500, min_alt: 250, max_alt: 3585, region: "Sistema Coriano y Andes", area: 19800 },
  ME: { nombre: "Mérida", lat: 8.5984, lon: -71.1450, min_alt: 50, max_alt: 4978, region: "Cordillera de los Andes", area: 11300 },
  MI: { nombre: "Miranda", lat: 10.2500, lon: -66.4000, min_alt: 0, max_alt: 2765, region: "Cordillera de la Costa", area: 7950 },
  MO: { nombre: "Monagas", lat: 9.5500, lon: -63.1000, min_alt: 10, max_alt: 2350, region: "Región Nororiental", area: 28900 },
  NE: { nombre: "Nueva Esparta", lat: 11.0000, lon: -63.9500, min_alt: 0, max_alt: 930, region: "Región Insular y Caribe", area: 1150 },
  PO: { nombre: "Portuguesa", lat: 9.1000, lon: -69.1000, min_alt: 70, max_alt: 2600, region: "Andes y Piedemonte Llanero", area: 15200 },
  SU: { nombre: "Sucre", lat: 10.4500, lon: -63.4000, min_alt: 0, max_alt: 2595, region: "Región Nororiental", area: 11800 },
  TA: { nombre: "Táchira", lat: 7.8500, lon: -72.1000, min_alt: 100, max_alt: 3942, region: "Cordillera de los Andes", area: 11100 },
  TR: { nombre: "Trujillo", lat: 9.3800, lon: -70.4500, min_alt: 10, max_alt: 4006, region: "Cordillera de los Andes", area: 7400 },
  YA: { nombre: "Yaracuy", lat: 10.3500, lon: -68.7000, min_alt: 50, max_alt: 1900, region: "Cordillera de la Costa", area: 7100 },
  ZU: { nombre: "Zulia", lat: 10.1000, lon: -72.0000, min_alt: 0, max_alt: 3630, region: "Depresión Marabina y Sierra de Perijá", area: 63100 }
};

const ALTITUDE_COLOR_EXPRESSION = [
  "interpolate", ["linear"], ["coalesce", ["get", "alt_min"], 0],
  0, "#ffe600",
  600, "#ffae00",
  1200, "#ff7300",
  2000, "#ff3b00",
  3000, "#ef1d1d",
  4000, "#cc0000"
];

const ALT_RICHNESS_PALETTE = ["#e0f2fe", "#7dd3fc", "#38bdf8", "#0284c7", "#1d4ed8", "#312e81"];

const STATE_METRIC_PALETTES = {
  richness: ["#bbf7d0", "#4ade80", "#22c55e", "#15803d", "#14532d"],
  endemic: ["#fef08a", "#fcd34d", "#f59e0b", "#d97706", "#92400e"],
  threat: ["#fecaca", "#f87171", "#ef4444", "#dc2626", "#991b1b"]
};

const BASEMAP_CONFIGS = {
  "esri-satellite-labels": {
    tiles: ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"],
    labels: "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",
    attribution: "Imágenes © Esri, Maxar, Earthstar Geographics",
    maxzoom: 17,
    dark: true
  },
  "esri-satellite": {
    tiles: ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"],
    labels: null,
    attribution: "Imágenes © Esri, Maxar, Earthstar Geographics",
    maxzoom: 17,
    dark: true
  },
  "esri-topo": {
    tiles: ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}"],
    labels: null,
    attribution: "Mapa Topográfico © Esri, HERE, Garmin, OpenStreetMap",
    maxzoom: 17,
    dark: false
  },
  "carto-light": {
    tiles: ["https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"],
    labels: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
    attribution: "Mapa Base © Esri, HERE, Garmin, OpenStreetMap",
    maxzoom: 16,
    dark: false
  },
  "osm-relief": {
    tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
    labels: null,
    attribution: "© OpenStreetMap contributors",
    maxzoom: 19,
    dark: false
  },
  "carto-dark": {
    tiles: ["https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}"],
    labels: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
    attribution: "Mapa Base © Esri, HERE, Garmin, OpenStreetMap",
    maxzoom: 16,
    dark: true
  }
};

function isDarkStyle(styleKey) {
  return Boolean((BASEMAP_CONFIGS[styleKey] || BASEMAP_CONFIGS["esri-satellite-labels"]).dark);
}

function normalizarTextoEstado(texto) {
  return String(texto || "")
    .replace(/\u00ad/g, "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-zA-Z0-9\s]/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .toUpperCase();
}

const ESTADO_LOOKUP = (() => {
  const map = {};
  for (const [sigla, info] of Object.entries(ESTADOS_META)) {
    map[sigla] = sigla;
    map[normalizarTextoEstado(info.nombre)] = sigla;
  }
  map["DC"] = "DF";
  map["VA"] = "DF";
  map["LG"] = "DF";
  map["DISTRITO CAPITAL"] = "DF";
  map["DISTRITO FEDERAL"] = "DF";
  map["DISTRITO CAPITAL Y LA GUAIRA"] = "DF";
  map["VARGAS"] = "DF";
  map["LA GUAIRA"] = "DF";
  map["ESTADO VARGAS"] = "DF";
  map["ESTADO LA GUAIRA"] = "DF";
  map["DEPENDENCIAS FEDERALES"] = "DE";
  map["FEDERAL DEPENDENCIES"] = "DE";
  map["DELTA AMACURO"] = "DA";
  map["NUEVA ESPARTA"] = "NE";
  map["BOLIVAR"] = "BO";
  map["MERIDA"] = "ME";
  map["TACHIRA"] = "TA";
  map["FALCON"] = "FA";
  map["GUARICO"] = "GU";
  map["ANZOATEGUI"] = "AN";
  return map;
})();

function resolveStateSigla(propsOrValue) {
  if (typeof propsOrValue === "string") {
    const clean = normalizarTextoEstado(propsOrValue).replace(/^(?:VE|ESTADO)\s+/, "");
    return ESTADO_LOOKUP[clean] || clean;
  }
  const p = propsOrValue || {};
  const rawName = normalizarTextoEstado(p.name || p.nombre || p.ESTADO || p.estado || p.Estado || p.ENTIDAD || "")
    .replace(/^(?:VE|ESTADO)\s+/, "");
  if (rawName && ESTADO_LOOKUP[rawName]) return ESTADO_LOOKUP[rawName];
  const rawId = normalizarTextoEstado(p.sigla || p.SIGLA || p.id || p.ID || p.code || "").replace(/^VE\s+/, "");
  if (rawId && ESTADO_LOOKUP[rawId]) return ESTADO_LOOKUP[rawId];
  return rawId || rawName || "";
}

function cleanLandscapeShortName(rawSubregion) {
  const txt = String(rawSubregion || "").trim();
  if (!txt) return "";
  const cleaned = txt.replace(/^Subregi[oó]n\s+[A-Za-z0-9.]+\s*/i, "").trim();
  return cleaned || txt;
}

function cleanLandscapeRegionShort(rawRegion) {
  const txt = String(rawRegion || "").trim();
  if (!txt) return "Otras unidades";
  const withoutPrefix = txt.replace(/^Regi[oó]n\s+[A-Za-z0-9.]+\s*/i, "").trim();
  const firstPart = withoutPrefix.split(/\.\s+/)[0].trim();
  return firstPart || withoutPrefix || txt;
}

function getRawRegionProp(p) {
  if (!p) return "";
  return String(p["Región"] ?? p["Region"] ?? p.region ?? p.REGION ?? p.up_region ?? "").trim();
}

function getRawSubregionProp(p) {
  if (!p) return "";
  return String(p["Subregión"] ?? p["Subregion"] ?? p.subregion ?? p.SUBREGION ?? p.up_subregion ?? "").trim();
}

function preprocessStatesGeoJSON(gj) {
  return {
    type: "FeatureCollection",
    features: gj.features.map((feat) => {
      const p = feat.properties || {};
      const sigla = resolveStateSigla(p);
      const nombre = (sigla && ESTADOS_META[sigla])
        ? ESTADOS_META[sigla].nombre
        : (p.nombre || p.name || sigla);
      return {
        ...feat,
        properties: { ...p, sigla, nombre }
      };
    })
  };
}

function getRawDnValue(p) {
  if (!p) return NaN;
  const val = p.DN !== undefined ? p.DN
    : p.DM !== undefined ? p.DM
    : p.dn !== undefined ? p.dn
    : p.dm !== undefined ? p.dm
    : p.alt_max;
  return Number(val);
}

function preprocessAltitudeGeoJSON(gj) {
  const hasZeroBand = gj.features.some((f) => {
    const d = getRawDnValue(f.properties);
    return !isNaN(d) && d === 0;
  });

  return {
    type: "FeatureCollection",
    features: gj.features.map((feat) => {
      const p = feat.properties || {};
      const sigla = resolveStateSigla(p);
      const nombre = (sigla && ESTADOS_META[sigla])
        ? ESTADOS_META[sigla].nombre
        : (p.nombre || p.name || sigla);

      const upRegion = getRawRegionProp(p);
      const upSubregion = getRawSubregionProp(p);
      const upSubregionShort = cleanLandscapeShortName(upSubregion);
      const upRegionShort = cleanLandscapeRegionShort(upRegion);

      const dn = getRawDnValue(p);
      let altMin = 0;
      let altMax = 5000;
      let dnReal = 0;
      let dnLabel = "0 – 200 m";

      if (!isNaN(dn)) {
        dnReal = dn;
        if (hasZeroBand) {
          if (dn >= 4600) {
            altMin = 4600;
            altMax = 9999;
            dnLabel = "4.600+ m";
          } else {
            altMin = Math.max(0, dn);
            altMax = altMin + 200;
            dnLabel = `${altMin.toLocaleString("es-ES")} – ${altMax.toLocaleString("es-ES")} m`;
          }
        } else {
          if (dn >= 4600) {
            altMin = Math.max(0, dn - 200);
            altMax = 9999;
            dnLabel = `${altMin.toLocaleString("es-ES")} – 4.600+ m`;
          } else {
            altMin = Math.max(0, dn - 200);
            altMax = Math.max(200, dn);
            dnLabel = `${altMin.toLocaleString("es-ES")} – ${altMax.toLocaleString("es-ES")} m`;
          }
        }
      } else {
        altMin = Number(p.alt_min ?? 0);
        altMax = Number(p.alt_max ?? 5000);
        dnReal = altMax;
        dnLabel = `${altMin.toLocaleString("es-ES")} – ${altMax.toLocaleString("es-ES")} m`;
      }

      const bandMinNorm = altMin >= 4600 ? 4600 : Math.floor(altMin / 200) * 200;

      return {
        ...feat,
        properties: {
          ...p,
          sigla,
          nombre,
          DN: dnReal,
          alt_min: altMin,
          alt_max: altMax,
          band_key: `${sigla}|${bandMinNorm}`,
          dn_label: dnLabel,
          up_region: upRegion,
          up_region_short: upRegionShort,
          up_subregion: upSubregion,
          up_subregion_short: upSubregionShort
        }
      };
    })
  };
}

function extendBboxFromGeom(geom, bbox) {
  if (!geom || !geom.coordinates) return;
  const walk = (arr) => {
    if (typeof arr[0] === "number" && typeof arr[1] === "number") {
      const lon = arr[0];
      const lat = arr[1];
      if (lon < bbox[0]) bbox[0] = lon;
      if (lat < bbox[1]) bbox[1] = lat;
      if (lon > bbox[2]) bbox[2] = lon;
      if (lat > bbox[3]) bbox[3] = lat;
    } else if (Array.isArray(arr)) {
      for (let i = 0; i < arr.length; i++) walk(arr[i]);
    }
  };
  walk(geom.coordinates);
}

function extractLandscapeUnitsMeta(gj) {
  if (!gj || !Array.isArray(gj.features)) return [];
  const map = new Map();

  for (const feat of gj.features) {
    const p = feat.properties || {};
    const sub = p.up_subregion;
    if (!sub) continue;

    let entry = map.get(sub);
    if (!entry) {
      entry = {
        id: sub,
        name: p.up_subregion_short || sub,
        fullName: sub,
        region: p.up_region_short || "Otras unidades",
        regionFull: p.up_region || "",
        statesSet: new Set(),
        altMinDem: Infinity,
        altMaxDem: -Infinity,
        bbox: [Infinity, Infinity, -Infinity, -Infinity]
      };
      map.set(sub, entry);
    }

    if (p.sigla && ESTADOS_META[p.sigla]) entry.statesSet.add(p.sigla);
    const aMin = Number(p.alt_min ?? 0);
    const aMaxRaw = Number(p.alt_max ?? 0);
    const aMax = aMaxRaw >= 9999 ? 5000 : aMaxRaw;
    if (!isNaN(aMin) && aMin < entry.altMinDem) entry.altMinDem = aMin;
    if (!isNaN(aMax) && aMax > entry.altMaxDem) entry.altMaxDem = aMax;

    extendBboxFromGeom(feat.geometry, entry.bbox);
  }

  return [...map.values()]
    .map((e) => ({
      id: e.id,
      name: e.name,
      fullName: e.fullName,
      region: e.region,
      regionFull: e.regionFull,
      states: [...e.statesSet].sort(),
      altMinDem: isFinite(e.altMinDem) ? e.altMinDem : 0,
      altMaxDem: isFinite(e.altMaxDem) ? e.altMaxDem : 5000,
      bbox: isFinite(e.bbox[0]) ? e.bbox : null
    }))
    .sort((a, b) => {
      const regCmp = a.regionFull.localeCompare(b.regionFull, "es");
      if (regCmp !== 0) return regCmp;
      return a.fullName.localeCompare(b.fullName, "es");
    });
}

function featureMatchesAltitude(props, altMin, altMax) {
  let eMin = (altMin !== null && altMin !== undefined && altMin !== "" && !isNaN(altMin)) ? Number(altMin) : 0;
  let eMax = (altMax !== null && altMax !== undefined && altMax !== "" && !isNaN(altMax)) ? Number(altMax) : 9999;
  if (eMin > eMax) [eMin, eMax] = [eMax, eMin];

  if (eMin > 4600) eMin = 4600;
  if (eMax > 4600) eMax = 9999;

  const bMin = Number(props.alt_min ?? 0);
  const bMax = Number(props.alt_max ?? 9999);

  if (eMin === eMax) return bMax >= eMin && bMin <= eMax;
  return bMax > eMin && bMin < eMax;
}

function buildMapLibreAltitudeFilter(altMin, altMax, siglasArr, landscapeUnitsArr = null) {
  if (!siglasArr || siglasArr.length === 0) {
    return ["==", ["get", "sigla"], "__NONE__"];
  }

  let eMin = (altMin !== null && altMin !== undefined && altMin !== "" && !isNaN(altMin)) ? Number(altMin) : 0;
  let eMax = (altMax !== null && altMax !== undefined && altMax !== "" && !isNaN(altMax)) ? Number(altMax) : 9999;
  if (eMin > eMax) [eMin, eMax] = [eMax, eMin];

  if (eMin > 4600) eMin = 4600;
  if (eMax > 4600) eMax = 9999;

  const filters = ["all"];
  if (eMin === eMax) {
    filters.push([">=", ["coalesce", ["get", "alt_max"], 9999], eMin]);
    filters.push(["<=", ["coalesce", ["get", "alt_min"], 0], eMax]);
  } else {
    filters.push([">", ["coalesce", ["get", "alt_max"], 9999], eMin]);
    filters.push(["<", ["coalesce", ["get", "alt_min"], 0], eMax]);
  }
  filters.push(["in", ["get", "sigla"], ["literal", siglasArr]]);
  if (Array.isArray(landscapeUnitsArr) && landscapeUnitsArr.length > 0) {
    filters.push(["in", ["get", "up_subregion"], ["literal", landscapeUnitsArr]]);
  }
  return filters;
}

function getBasemapStyle(styleKey) {
  const cfg = BASEMAP_CONFIGS[styleKey] || BASEMAP_CONFIGS["esri-satellite-labels"];
  return {
    version: 8,
    sources: {
      basemap: {
        type: "raster",
        tiles: cfg.tiles,
        tileSize: 256,
        maxzoom: cfg.maxzoom || 17,
        attribution: cfg.attribution
      }
    },
    layers: [{ id: "basemap-layer", type: "raster", source: "basemap" }]
  };
}

function buildFallbackStatesGeoJSON() {
  const features = [];
  for (const [sigla, info] of Object.entries(ESTADOS_META)) {
    const r = Math.min(Math.max(Math.sqrt(info.area) / 430, 0.25), 1.3);
    const ring = [];
    for (let i = 0; i <= 12; i++) {
      const a = (i / 12) * 2 * Math.PI;
      ring.push([+(info.lon + r * Math.cos(a)).toFixed(4), +(info.lat + r * Math.sin(a)).toFixed(4)]);
    }
    features.push({
      type: "Feature",
      properties: { sigla, nombre: info.nombre, region: info.region },
      geometry: { type: "Polygon", coordinates: [ring] }
    });
  }
  return { type: "FeatureCollection", features };
}

async function fetchFirstGeoJSON(urls) {
  for (const url of urls) {
    try {
      const res = await fetch(encodeURI(url));
      if (res.ok) {
        const gj = await res.json();
        if (gj && Array.isArray(gj.features) && gj.features.length > 0) {
          return gj;
        }
      }
    } catch (_) {}
  }
  return null;
}

class FloraMapManager {
  constructor() {
    this.map = null;
    this.miniMap = null;
    this.statesGeoJSON = null;
    this.altitudeGeoJSON = null;
    this.landscapeUnitsMeta = [];
    this.usingQgisStates = false;
    this.usingQgisAltitude = false;
    this.usingLandscapeUnits = false;
    this.statesAreFromAltitude = false;
    this.currentBasemap = "esri-satellite-labels";
    this.currentMiniBasemap = "esri-satellite-labels";
    this.popup = null;
    this._eventsBound = false;
    this.lastStateStats = {};
    this.lastAltRichness = null;
    this.lastActiveSiglas = new Set();
    this.lastMainRenderParams = null;
    this.lastMiniRenderParams = null;
    this.regionalZonesGeoJSON = null;
    this.regionalMap = null;
    this.activeRegionalOverlayIds = [];
    this.regionalFocusArea = null;
    this._regBasemapKey = null;
    this.selectedLandscapeUnits = [];
    this.landscapeUnitModeActive = false;
    this.mainGpsFeaturesCount = 0;
    this.onGpsPointClick = null;
  }

  getLandscapeUnitsMeta() {
    return this.landscapeUnitsMeta;
  }

  setLandscapeUnitFilter(subregionsArr, active = false) {
    this.selectedLandscapeUnits = Array.isArray(subregionsArr) ? subregionsArr : [];
    this.landscapeUnitModeActive = Boolean(active && this.selectedLandscapeUnits.length > 0);
    if (!this.map || !this.map.getLayer("altitude-fill")) return;
    const currentFlt = this.map.getFilter("altitude-fill");
    if (Array.isArray(currentFlt) && currentFlt[0] === "all") {
      const nextFlt = currentFlt.filter(
        (cond) => !(Array.isArray(cond) && cond[0] === "in" && Array.isArray(cond[1]) && cond[1][1] === "up_subregion")
      );
      if (this.landscapeUnitModeActive) {
        nextFlt.push(["in", ["get", "up_subregion"], ["literal", this.selectedLandscapeUnits]]);
      }
      this.map.setFilter("altitude-fill", nextFlt);
      if (this.map.getLayer("altitude-outline")) {
        this.map.setFilter("altitude-outline", nextFlt);
      }
    }
  }

  setMainGpsPoints(features, metric = "richness") {
    const list = Array.isArray(features) ? features : [];
    this.mainGpsFeaturesCount = list.length;
    if (!this.map || !this.map.getSource("main-gps-points")) return;

    this.map.getSource("main-gps-points").setData({
      type: "FeatureCollection",
      features: list
    });

    if (this.map.getLayer("main-gps-pts")) {
      const vis = list.length > 0 ? "visible" : "none";
      this.map.setLayoutProperty("main-gps-pts", "visibility", vis);
      const ptColor =
        metric === "threat"
          ? "#f43f5e"
          : metric === "endemic"
            ? "#f59e0b"
            : "#06b6d4";
      this.map.setPaintProperty("main-gps-pts", "circle-color", ptColor);
    }
  }

  async loadLayers() {
    const rawAlt = await fetchFirstGeoJSON([
      "data/Altura_UP_estados.geojson",
      "data/Altura_UP_estados.json",
      "data/altura_estados.geojson",
      "data/Altura y estados.geojson",
      "data/altitud_venezuela.geojson"
    ]);
    if (rawAlt) {
      this.altitudeGeoJSON = preprocessAltitudeGeoJSON(rawAlt);
      this.usingQgisAltitude = true;
      this.landscapeUnitsMeta = extractLandscapeUnitsMeta(this.altitudeGeoJSON);
      this.usingLandscapeUnits = this.landscapeUnitsMeta.length > 0;
    }

    const rawStates = await fetchFirstGeoJSON(["data/estados_venezuela.geojson"]);
    if (rawStates) {
      this.statesGeoJSON = preprocessStatesGeoJSON(rawStates);
      this.usingQgisStates = true;
    } else if (this.altitudeGeoJSON) {
      this.statesGeoJSON = this.altitudeGeoJSON;
      this.statesAreFromAltitude = true;
      this.usingQgisStates = true;
    } else {
      this.statesGeoJSON = buildFallbackStatesGeoJSON();
      this.usingQgisStates = false;
    }

    const rawReg = await fetchFirstGeoJSON(["data/zonas_regionales.geojson"]);
    if (rawReg) this.regionalZonesGeoJSON = rawReg;

    return {
      qgisStates: this.usingQgisStates,
      qgisAltitude: this.usingQgisAltitude,
      qgisLandscapeUnits: this.usingLandscapeUnits
    };
  }

  initMainMap(containerId, onReadyCallback) {
    this.map = new maplibregl.Map({
      container: containerId,
      style: getBasemapStyle(this.currentBasemap),
      center: [-66.2, 6.6],
      zoom: 4.6,
      preserveDrawingBuffer: true
    });
    this.map.addControl(new maplibregl.NavigationControl(), "top-right");
    this.popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false });

    this.map.on("load", () => {
      this._setupSourcesAndLayers();
      if (onReadyCallback) onReadyCallback();
    });
  }

  setBasemap(styleKey, onStyleRestored) {
    if (!this.map) return;
    const cfg = BASEMAP_CONFIGS[styleKey] || BASEMAP_CONFIGS["esri-satellite-labels"];
    this.currentBasemap = styleKey;

    if (!this.map.getSource("venezuela-states")) {
      this.map.once("load", () => this.setBasemap(styleKey, onStyleRestored));
      return;
    }

    if (this.map.getLayer("basemap-layer")) this.map.removeLayer("basemap-layer");
    if (this.map.getSource("basemap")) this.map.removeSource("basemap");

    this.map.addSource("basemap", {
      type: "raster",
      tiles: cfg.tiles,
      tileSize: 256,
      maxzoom: cfg.maxzoom || 17,
      attribution: cfg.attribution
    });

    const beforeId = this.map.getLayer("states-fill") ? "states-fill" : undefined;
    this.map.addLayer({ id: "basemap-layer", type: "raster", source: "basemap" }, beforeId);

    if (this.map.getLayer("esri-labels-layer")) this.map.removeLayer("esri-labels-layer");
    if (this.map.getSource("esri-labels")) this.map.removeSource("esri-labels");
    this._addReferenceLabelsOverlay(this.map, styleKey);

    if (onStyleRestored) onStyleRestored();
  }

  _addReferenceLabelsOverlay(targetMap, styleKey) {
    const cfg = BASEMAP_CONFIGS[styleKey];
    if (!cfg || !cfg.labels) return;

    if (!targetMap.getSource("esri-labels")) {
      targetMap.addSource("esri-labels", {
        type: "raster",
        tiles: [cfg.labels],
        tileSize: 256,
        maxzoom: 16
      });
    }
    if (!targetMap.getLayer("esri-labels-layer")) {
      const beforeId = targetMap.getLayer("main-gps-pts") ? "main-gps-pts" : undefined;
      targetMap.addLayer({
        id: "esri-labels-layer",
        type: "raster",
        source: "esri-labels",
        paint: { "raster-opacity": 0.92 }
      }, beforeId);
    }
  }

  _setupSourcesAndLayers() {
    const darkBg = isDarkStyle(this.currentBasemap);

    if (!this.map.getSource("venezuela-states")) {
      this.map.addSource("venezuela-states", { type: "geojson", data: this.statesGeoJSON });
    }

    if (!this.map.getLayer("states-fill")) {
      this.map.addLayer({
        id: "states-fill",
        type: "fill",
        source: "venezuela-states",
        paint: {
          "fill-color": darkBg ? "#020617" : "#334155",
          "fill-opacity": darkBg ? 0.45 : 0.22
        }
      });
    }

    if (this.altitudeGeoJSON && !this.map.getSource("venezuela-altitude")) {
      this.map.addSource("venezuela-altitude", { type: "geojson", data: this.altitudeGeoJSON });
      this.map.addLayer({
        id: "altitude-fill",
        type: "fill",
        source: "venezuela-altitude",
        paint: {
          "fill-color": "#22c55e",
          "fill-opacity": 0.68
        }
      });
      this.map.addLayer({
        id: "altitude-outline",
        type: "line",
        source: "venezuela-altitude",
        paint: {
          "line-color": darkBg ? "#e2e8f0" : "#334155",
          "line-width": 0.45,
          "line-opacity": 0.28
        }
      });
    }

    if (!this.map.getLayer("states-outline")) {
      this.map.addLayer({
        id: "states-outline",
        type: "line",
        source: "venezuela-states",
        layout: { visibility: this.statesAreFromAltitude ? "none" : "visible" },
        paint: {
          "line-color": darkBg ? "#e2e8f0" : "#475569",
          "line-width": 1.25,
          "line-opacity": 0.92
        }
      });
    }

    if (this.regionalZonesGeoJSON && !this.map.getSource("regional-zones-main")) {
      this.map.addSource("regional-zones-main", { type: "geojson", data: this.regionalZonesGeoJSON });
      this.map.addLayer({
        id: "regional-zones-main-fill",
        type: "fill",
        source: "regional-zones-main",
        filter: ["all", ["!=", ["geometry-type"], "Point"], ["==", ["get", "id_obra"], "__NONE__"]],
        paint: { "fill-color": "#06b6d4", "fill-opacity": 0.24 }
      });
      this.map.addLayer({
        id: "regional-zones-main-line",
        type: "line",
        source: "regional-zones-main",
        filter: ["all", ["!=", ["geometry-type"], "Point"], ["==", ["get", "id_obra"], "__NONE__"]],
        paint: { "line-color": "#22d3ee", "line-width": 2.6 }
      });
      this.map.addLayer({
        id: "regional-zones-main-pts",
        type: "circle",
        source: "regional-zones-main",
        filter: ["all", ["==", ["geometry-type"], "Point"], ["==", ["get", "id_obra"], "__NONE__"]],
        paint: { "circle-radius": 6.5, "circle-color": "#06b6d4", "circle-stroke-color": "#ffffff", "circle-stroke-width": 1.8 }
      });
      if (this.activeRegionalOverlayIds.length) {
        this.setMainRegionalOverlay(this.activeRegionalOverlayIds);
      }
    }

    if (!this.map.getSource("main-gps-points")) {
      this.map.addSource("main-gps-points", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] }
      });
      this.map.addLayer({
        id: "main-gps-pts",
        type: "circle",
        source: "main-gps-points",
        layout: { visibility: "none" },
        paint: {
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, 3.2, 8, 5.5, 12, 7.5],
          "circle-color": "#f59e0b",
          "circle-stroke-color": "#ffffff",
          "circle-stroke-width": 1.1,
          "circle-opacity": 0.92
        }
      });
    }

    this._addReferenceLabelsOverlay(this.map, this.currentBasemap);

    if (!this._eventsBound) {
      this._eventsBound = true;

      this.map.on("click", "main-gps-pts", (e) => {
        const ft = e.features && e.features[0];
        if (!ft || !ft.properties) return;
        const spId = Number(ft.properties.spId);
        if (!isNaN(spId) && typeof this.onGpsPointClick === "function") {
          this.onGpsPointClick(spId);
        }
      });

      this.map.on("mousemove", (e) => {
        if (this.map.getLayer("main-gps-pts") && this.map.getLayoutProperty("main-gps-pts", "visibility") === "visible") {
          const ptHits = this.map.queryRenderedFeatures(e.point, { layers: ["main-gps-pts"] });
          if (ptHits && ptHits.length > 0) {
            const p = ptHits[0].properties;
            this.map.getCanvas().style.cursor = "pointer";
            const srcLabel = p.src === "P" ? "PteridoPortal (GPS)" : "GBIF (GPS)";
            const html = `
              <div style="font-family:Inter,sans-serif;font-size:12px;line-height:1.45;">
                <strong><em>${p.name}</em></strong> <span style="color:#64748b;">(${p.family})</span><br/>
                Fuente puntual: <strong>${srcLabel}</strong> · Colectas: ${p.cnt}<br/>
                ${p.status ? `Estatus: <strong>${p.status}</strong><br/>` : ""}
                <span style="color:#0b3b24;font-size:11px;font-weight:600;">Haz clic en el punto para abrir su ficha</span>
              </div>
            `;
            this.popup.setLngLat(e.lngLat).setHTML(html).addTo(this.map);
            return;
          }
        }

        const layersToQuery = [];
        if (this.map.getLayer("altitude-fill") && this.map.getLayoutProperty("altitude-fill", "visibility") !== "none") {
          layersToQuery.push("altitude-fill");
        }
        if (this.map.getLayer("states-fill")) {
          layersToQuery.push("states-fill");
        }
        if (layersToQuery.length === 0) return;

        const features = this.map.queryRenderedFeatures(e.point, { layers: layersToQuery });
        if (!features || !features.length) {
          this.map.getCanvas().style.cursor = "";
          this.popup.remove();
          return;
        }

        const altFeat = features.find((f) => f.layer.id === "altitude-fill");
        const stFeat = features.find((f) => f.layer.id === "states-fill") || altFeat;
        const p = stFeat.properties;
        const sig = p.sigla;
        const st = this.lastStateStats[sig];
        const metricKey = (this.lastMainRenderParams && this.lastMainRenderParams.metric) || "richness";
        const statField = (metricKey === "endemic" || metricKey === "threat") ? metricKey : "richness";
        const isActive = this.lastActiveSiglas.has(sig) && st && st[statField] > 0;

        if (!isActive && !altFeat) {
          this.map.getCanvas().style.cursor = "";
          this.popup.remove();
          return;
        }

        this.map.getCanvas().style.cursor = "pointer";
        const nombre = (ESTADOS_META[sig] && ESTADOS_META[sig].nombre) || p.nombre || sig;
        const ap = (altFeat && altFeat.properties) || p;
        const altLine = ap.dn_label ? `<br/>Franja altitudinal: <strong>${ap.dn_label}</strong>` : "";
        const upSubLine = ap.up_subregion_short || ap.up_subregion
          ? `<br/>Unidad de paisaje: <strong>${ap.up_subregion_short || ap.up_subregion}</strong>`
          : "";

        let altRichnessLine = "";
        if (this.lastAltRichness && ap.band_key) {
          const sbCnt = this.lastAltRichness.stateBandCounts[ap.band_key] || 0;
          const bMin = ap.alt_min >= 4600 ? 4600 : Math.floor(Number(ap.alt_min || 0) / 200) * 200;
          const bTot = this.lastAltRichness.bandTotals[bMin] || 0;
          altRichnessLine = `<br/><span style="color:#0369a1;font-weight:700;">Riqueza en ${nombre} (${ap.dn_label}): ${sbCnt.toLocaleString("es-ES")} spp.</span><br/><span style="color:#475569;font-size:11px;">Total del filtro en cota ${ap.dn_label}: ${bTot.toLocaleString("es-ES")} spp.</span>`;
        }

        const html = `
          <div style="font-family:Inter,sans-serif;font-size:12px;line-height:1.45;">
            <strong>${nombre} (${sig})</strong>${upSubLine}${altLine}${altRichnessLine}<br/>
            Especies válidas en estado: <strong>${Number((st && st.richness) || 0).toLocaleString("es-ES")}</strong><br/>
            Endémicas: <strong>${Number((st && st.endemic) || 0).toLocaleString("es-ES")}</strong> ·
            Amenazadas: <strong>${Number((st && st.threat) || 0).toLocaleString("es-ES")}</strong>
          </div>
        `;
        this.popup.setLngLat(e.lngLat).setHTML(html).addTo(this.map);
      });

      this.map.on("mouseleave", "states-fill", () => {
        this.map.getCanvas().style.cursor = "";
        this.popup.remove();
      });
    }
  }

  updateAltitudeFilterFast(altMin, altMax, siglasArr, layerMode) {
    if (!this.map || !this.map.getLayer("altitude-fill")) return;
    const showAlt = layerMode !== "states";
    this.map.setLayoutProperty("altitude-fill", "visibility", showAlt ? "visible" : "none");
    if (this.map.getLayer("altitude-outline")) {
      this.map.setLayoutProperty("altitude-outline", "visibility", showAlt ? "visible" : "none");
    }
    if (showAlt) {
      const activeUps = this.landscapeUnitModeActive ? this.selectedLandscapeUnits : null;
      const altFilter = buildMapLibreAltitudeFilter(altMin, altMax, siglasArr, activeUps);
      this.map.setFilter("altitude-fill", altFilter);
      if (this.map.getLayer("altitude-outline")) {
        this.map.setFilter("altitude-outline", altFilter);
      }
    }
  }

  _fitMapToLandscapeUnits(subregionsArr) {
    if (!this.map || !Array.isArray(subregionsArr) || subregionsArr.length === 0) return false;
    const targetSet = new Set(subregionsArr);
    const bbox = [Infinity, Infinity, -Infinity, -Infinity];
    let found = false;

    for (const u of this.landscapeUnitsMeta) {
      if (targetSet.has(u.id) && u.bbox) {
        if (u.bbox[0] < bbox[0]) bbox[0] = u.bbox[0];
        if (u.bbox[1] < bbox[1]) bbox[1] = u.bbox[1];
        if (u.bbox[2] > bbox[2]) bbox[2] = u.bbox[2];
        if (u.bbox[3] > bbox[3]) bbox[3] = u.bbox[3];
        found = true;
      }
    }
    if (!found) return false;

    this.map.fitBounds(
      [[bbox[0] - 0.25, bbox[1] - 0.25], [bbox[2] + 0.25, bbox[3] + 0.25]],
      { padding: 34, maxZoom: 9.2, duration: 550 }
    );
    return true;
  }

  _fitMapToFocusArea(focusSpec) {
    if (!this.map || !focusSpec) return;

    const coords = [];
    const focusIds = new Set(focusSpec.ids || []);

    if (focusIds.size > 0 && this.regionalZonesGeoJSON && Array.isArray(this.regionalZonesGeoJSON.features)) {
      for (const ft of this.regionalZonesGeoJSON.features) {
        const oid = ft?.properties?.id_obra;
        if (oid && focusIds.has(oid)) this._collectGeomCoords(ft.geometry, coords);
      }
    }

    const focusStates = (focusSpec.states || []).filter((s) => Boolean(ESTADOS_META[s]));
    if (coords.length === 0 && focusStates.length > 0 && focusStates.length < 24) {
      for (const sig of focusStates) {
        coords.push([ESTADOS_META[sig].lon, ESTADOS_META[sig].lat]);
      }
    }

    if (coords.length > 0) {
      const lons = coords.map((c) => c[0]);
      const lats = coords.map((c) => c[1]);
      const hasPolygon = focusIds.size > 0 && this.regionalZonesGeoJSON?.features?.some(
        (f) => focusIds.has(f?.properties?.id_obra)
      );
      const pad = hasPolygon ? 0.25 : 1.1;
      if (coords.length === 1) {
        this.map.flyTo({ center: coords[0], zoom: hasPolygon ? 9.5 : 6.4, duration: 550 });
      } else {
        this.map.fitBounds(
          [[Math.min(...lons) - pad, Math.min(...lats) - pad], [Math.max(...lons) + pad, Math.max(...lats) + pad]],
          { padding: 34, maxZoom: hasPolygon ? 10.5 : 7.5, duration: 550 }
        );
      }
    }
  }

  _buildAltRichnessColorExpression(altRichnessData, fallbackColor) {
    if (!altRichnessData || !altRichnessData.stateBandCounts) return fallbackColor;
    const entries = Object.entries(altRichnessData.stateBandCounts).filter(([, v]) => v > 0);
    if (entries.length === 0) return fallbackColor;

    const maxVal = Math.max(1, altRichnessData.maxStateBand || 1);
    const expr = ["match", ["get", "band_key"]];
    const pal = ALT_RICHNESS_PALETTE;

    for (const [bKey, val] of entries) {
      // Escala raíz cuadrada para resaltar tanto cimas (menor riqueza) como piedemonte/tierras bajas
      const ratio = Math.min(Math.sqrt(val / maxVal), 1);
      const idx = Math.min(Math.floor(ratio * pal.length), pal.length - 1);
      expr.push(bKey, pal[idx]);
    }
    expr.push(fallbackColor);
    return expr;
  }

  updateMainMap({
    stateStatsMap,
    altRichnessData = null,
    activeSiglasSet,
    altMin,
    altMax,
    layerMode,
    metric,
    autoFit,
    isAltitudeFocused = false,
    allowEmptyFallback = false,
    skipCamera = false
  }) {
    if (!this.map || !this.map.getSource("venezuela-states")) return;

    const requiresBands = metric === "alt-richness" || metric === "elevation";
    const safeLayerMode = requiresBands ? "hybrid" : (layerMode === "states" ? "states" : "hybrid");
    const darkBg = isDarkStyle(this.currentBasemap);
    this.lastStateStats = stateStatsMap;
    this.lastAltRichness = altRichnessData;
    this.lastActiveSiglas = new Set(activeSiglasSet);

    const stateField = (metric === "endemic" || metric === "threat") ? metric : "richness";
    const siglasWithPresence = [];
    let maxStateVal = 0;
    for (const sig of Object.keys(ESTADOS_META)) {
      const st = stateStatsMap[sig];
      const v = (st && st[stateField]) || 0;
      if (activeSiglasSet.has(sig) && v > 0) {
        siglasWithPresence.push(sig);
        if (v > maxStateVal) maxStateVal = v;
      }
    }
    const safeMaxVal = Math.max(1, maxStateVal);

    const focusStatesSet = new Set(
      (this.regionalFocusArea && Array.isArray(this.regionalFocusArea.states))
        ? this.regionalFocusArea.states.filter((s) => Boolean(ESTADOS_META[s]))
        : []
    );
    const hasScopedFocus = focusStatesSet.size > 0 && focusStatesSet.size < 24;

    const siglasForAltitude = siglasWithPresence.length > 0
      ? siglasWithPresence
      : (allowEmptyFallback && stateField === "richness" ? Array.from(activeSiglasSet) : []);

    this.lastMainRenderParams = {
      stateStatsMap,
      altRichnessData,
      activeSiglasSet: new Set(activeSiglasSet),
      siglasForAltitude: [...siglasForAltitude],
      altMin,
      altMax,
      layerMode: safeLayerMode,
      metric
    };

    const pal = STATE_METRIC_PALETTES[stateField] || STATE_METRIC_PALETTES.richness;
    const stateColorExpr = ["match", ["get", "sigla"]];
    const stateOpacityExpr = ["match", ["get", "sigla"]];
    const lineColorExpr = ["match", ["get", "sigla"]];
    const lineWidthExpr = ["match", ["get", "sigla"]];

    const offColor = darkBg ? "#020617" : "#1e293b";
    const offOpacity = darkBg ? 0.54 : 0.28;

    for (const sig of Object.keys(ESTADOS_META)) {
      const st = stateStatsMap[sig];
      const val = (st && st[stateField]) || 0;
      const isActive = activeSiglasSet.has(sig) && val > 0;
      const inFocusScope = !hasScopedFocus || focusStatesSet.has(sig);

      let fillColor = offColor;
      let fillOpacity = offOpacity;

      if (isActive && inFocusScope) {
        const ratio = Math.min(val / safeMaxVal, 1);
        const idx = Math.min(Math.floor(ratio * pal.length), pal.length - 1);
        fillColor = pal[idx];
        if (safeLayerMode === "states") {
          fillOpacity = darkBg ? 0.72 : 0.78;
        } else if (requiresBands) {
          // Fondo sutil bajo las franjas de 200 m para que destaque el relieve
          fillOpacity = darkBg ? 0.25 : 0.16;
        } else {
          // En Híbrido con métrica estadal, el área fuera de la cota queda atenuada
          fillOpacity = isAltitudeFocused ? (darkBg ? 0.28 : 0.18) : (darkBg ? 0.68 : 0.72);
        }
      } else if (isActive && hasScopedFocus) {
        fillColor = darkBg ? "#0f172a" : "#cbd5e1";
        fillOpacity = darkBg ? 0.45 : 0.25;
      }

      stateColorExpr.push(sig, fillColor);
      stateOpacityExpr.push(sig, fillOpacity);

      const activeBorder =
        hasScopedFocus ? "#22d3ee"
          : metric === "threat" ? "#fda4af"
          : metric === "endemic" ? "#fde047"
          : metric === "alt-richness" ? "#bae6fd"
          : (darkBg ? "#ecfdf5" : "#0b3b24");
      lineColorExpr.push(sig, isActive && inFocusScope ? activeBorder : (darkBg ? "#475569" : "#94a3b8"));
      lineWidthExpr.push(sig, isActive && inFocusScope ? (hasScopedFocus ? 2.4 : 1.7) : 0.75);
    }

    stateColorExpr.push(offColor);
    stateOpacityExpr.push(offOpacity);
    lineColorExpr.push(darkBg ? "#475569" : "#94a3b8");
    lineWidthExpr.push(0.75);

    this.map.setPaintProperty("states-fill", "fill-color", stateColorExpr);
    this.map.setPaintProperty("states-fill", "fill-opacity", stateOpacityExpr);
    if (!this.statesAreFromAltitude && this.map.getLayer("states-outline")) {
      this.map.setPaintProperty("states-outline", "line-color", lineColorExpr);
      this.map.setPaintProperty("states-outline", "line-width", lineWidthExpr);
    }

    // Capa de relieve (franjas de 200 m + Unidades de Paisaje)
    if (this.map.getLayer("altitude-fill")) {
      const showAlt = safeLayerMode !== "states";
      this.map.setLayoutProperty("altitude-fill", "visibility", showAlt ? "visible" : "none");
      if (this.map.getLayer("altitude-outline")) {
        this.map.setLayoutProperty("altitude-outline", "visibility", showAlt ? "visible" : "none");
      }

      if (showAlt) {
        const altSiglas = hasScopedFocus
          ? siglasForAltitude.filter((s) => focusStatesSet.has(s))
          : siglasForAltitude;
        const activeUps = this.landscapeUnitModeActive ? this.selectedLandscapeUnits : null;
        const altFilter = buildMapLibreAltitudeFilter(altMin, altMax, altSiglas, activeUps);
        this.map.setFilter("altitude-fill", altFilter);
        if (this.map.getLayer("altitude-outline")) {
          this.map.setFilter("altitude-outline", altFilter);
        }

        if (metric === "alt-richness") {
          const bandExpr = this._buildAltRichnessColorExpression(altRichnessData, darkBg ? "#1e293b" : "#e2e8f0");
          this.map.setPaintProperty("altitude-fill", "fill-color", bandExpr);
          this.map.setPaintProperty("altitude-fill", "fill-opacity", darkBg ? 0.78 : 0.80);
          if (this.map.getLayer("altitude-outline")) {
            this.map.setPaintProperty("altitude-outline", "line-color", darkBg ? "#e0f2fe" : "#1e3a8a");
            this.map.setPaintProperty("altitude-outline", "line-width", 0.35);
            this.map.setPaintProperty("altitude-outline", "line-opacity", 0.30);
          }
        } else if (metric === "elevation") {
          this.map.setPaintProperty("altitude-fill", "fill-color", ALTITUDE_COLOR_EXPRESSION);
          this.map.setPaintProperty("altitude-fill", "fill-opacity", darkBg ? 0.70 : 0.72);
          if (this.map.getLayer("altitude-outline")) {
            this.map.setPaintProperty("altitude-outline", "line-color", darkBg ? "#fffbeb" : "#991b1b");
            this.map.setPaintProperty("altitude-outline", "line-width", isAltitudeFocused ? 0.65 : 0.35);
            this.map.setPaintProperty("altitude-outline", "line-opacity", isAltitudeFocused ? 0.50 : 0.25);
          }
        } else {
          // Riqueza por Estado / Endémicas / Amenazadas en modo Híbrido:
          // Colorea el relieve activo con la coropleta de la variable elegida (no tapada por amarillo)
          this.map.setPaintProperty("altitude-fill", "fill-color", stateColorExpr);
          this.map.setPaintProperty("altitude-fill", "fill-opacity", darkBg ? 0.72 : 0.76);
          if (this.map.getLayer("altitude-outline")) {
            const cLine = metric === "threat" ? "#ffe4e6" : metric === "endemic" ? "#fef3c7" : (darkBg ? "#dcfce7" : "#14532d");
            this.map.setPaintProperty("altitude-outline", "line-color", cLine);
            this.map.setPaintProperty("altitude-outline", "line-width", isAltitudeFocused ? 0.55 : 0.25);
            this.map.setPaintProperty("altitude-outline", "line-opacity", isAltitudeFocused ? 0.45 : 0.16);
          }
        }
      }
    }

    if (!skipCamera && autoFit) {
      if (this.regionalFocusArea) {
        this._fitMapToFocusArea(this.regionalFocusArea);
      } else if (this.landscapeUnitModeActive && this.selectedLandscapeUnits.length > 0) {
        this._fitMapToLandscapeUnits(this.selectedLandscapeUnits);
      } else if (siglasWithPresence.length > 0 && siglasWithPresence.length < 24) {
        const coords = [];
        for (const sig of siglasWithPresence) {
          if (ESTADOS_META[sig]) coords.push([ESTADOS_META[sig].lon, ESTADOS_META[sig].lat]);
        }
        if (coords.length === 1) {
          this.map.flyTo({ center: coords[0], zoom: 6.4, duration: 550 });
        } else if (coords.length > 1) {
          const lons = coords.map((c) => c[0]);
          const lats = coords.map((c) => c[1]);
          this.map.fitBounds(
            [[Math.min(...lons) - 1.2, Math.min(...lats) - 1.2], [Math.max(...lons) + 1.2, Math.max(...lats) + 1.2]],
            { padding: 30, duration: 550 }
          );
        }
      } else {
        this.map.flyTo({ center: [-66.2, 6.6], zoom: 4.6, duration: 550 });
      }
    }

    this._renderLegend(metric, maxStateVal, safeLayerMode, altMin, altMax, altRichnessData);
  }

  _renderLegend(metric, maxVal, layerMode, altMin, altMax, altRichnessData = null) {
    const el = document.getElementById("map-legend");
    if (!el) return;

    const rMin = Number(altMin ?? 0).toLocaleString("es-ES");
    const rMax = Number(altMax ?? 5000) >= 4600 ? "4.600+" : Number(altMax ?? 5000).toLocaleString("es-ES");
    let html = "";

    if (metric === "alt-richness") {
      const maxSB = (altRichnessData && altRichnessData.maxStateBand) || 0;
      const peakLbl = (altRichnessData && altRichnessData.peakBandLabel) || "";
      html += `<div class="legend-title">Riqueza por franja altitudinal (máx. ${Number(maxSB).toLocaleString("es-ES")} spp.)</div>`;
      html += `<div class="legend-row">${ALT_RICHNESS_PALETTE.map((c) => `<span class="legend-swatch" style="background:${c}"></span>`).join("")} <span style="margin-left:4px;">Menor → Mayor</span></div>`;
      if (peakLbl) {
        html += `<div class="legend-row" style="margin-top:4px;font-size:11px;color:#0369a1;font-weight:600;">Mayor concentración: ${peakLbl}</div>`;
      }
      html += `<div class="legend-row" style="margin-top:3px;font-size:10.5px;color:#475569;">Franja activa: ${rMin} – ${rMax} m s.n.m. (cada 200 m)</div>`;
    } else if (metric === "elevation") {
      html += `<div class="legend-title">Gradiente Topográfico de Altitud (${rMin} – ${rMax} m)</div>`;
      html += `<div class="legend-row"><span class="legend-swatch" style="background:#ffe600"></span>0–600m <span class="legend-swatch" style="background:#ff7300"></span>1200–2400m <span class="legend-swatch" style="background:#ef1d1d"></span>3000m <span class="legend-swatch" style="background:#cc0000"></span>4000+m</div>`;
    } else {
      const titles = {
        richness: "Riqueza de especies por estado",
        endemic: "Especies endémicas por estado",
        threat: "Especies amenazadas por estado"
      };
      const pal = STATE_METRIC_PALETTES[metric] || STATE_METRIC_PALETTES.richness;
      html += `<div class="legend-title">${titles[metric]} (máx. ${Number(maxVal || 0).toLocaleString("es-ES")})</div>`;
      html += `<div class="legend-row">${pal.map((c) => `<span class="legend-swatch" style="background:${c}"></span>`).join("")} <span style="margin-left:4px;">Menor → Mayor</span></div>`;
      if (layerMode !== "states") {
        html += `<div class="legend-row" style="margin-top:4px;font-size:10.5px;color:#475569;">Relieve activo: ${rMin} – ${rMax} m s.n.m.</div>`;
      }
    }

    if (this.mainGpsFeaturesCount > 0) {
      const dotCol = metric === "threat" ? "#f43f5e" : metric === "endemic" ? "#f59e0b" : "#06b6d4";
      html += `<div class="legend-row" style="margin-top:5px;font-size:11px;color:#0f172a;font-weight:600;"><span class="legend-swatch" style="background:${dotCol};border-radius:50%;"></span>${this.mainGpsFeaturesCount.toLocaleString("es-ES")} localidades GPS (clic para ficha)</div>`;
    }

    if (this.landscapeUnitModeActive && this.selectedLandscapeUnits.length > 0) {
      const names = this.selectedLandscapeUnits.map(cleanLandscapeShortName);
      const upLabel = names.length <= 2 ? names.join(", ") : `${names.length} unidades de paisaje`;
      html += `<div class="legend-row" style="margin-top:4px;font-size:11px;color:#1b4332;font-weight:600;"><span class="legend-swatch" style="background:#2d6a4f;"></span>Paisaje: ${upLabel}</div>`;
    }
    if (this.regionalFocusArea && this.regionalFocusArea.label) {
      html += `<div class="legend-row" style="margin-top:4px;font-size:11px;color:#0f766e;font-weight:600;"><span class="legend-swatch" style="background:#22d3ee;"></span>Ámbito bibliográfico: ${this.regionalFocusArea.label}</div>`;
    }
    el.innerHTML = html;
  }

  renderSpeciesMiniMap(containerId, speciesSiglas, altMin, altMax, basemapKey = null, gpsPointsFeatures = []) {
    if (basemapKey) this.currentMiniBasemap = basemapKey;
    if (this.miniMap) {
      this.miniMap.remove();
      this.miniMap = null;
    }
    const container = document.getElementById(containerId);
    if (!container) return;

    const styleKey = this.currentMiniBasemap || "esri-satellite-labels";
    const darkBg = isDarkStyle(styleKey);
    const sigSet = new Set((speciesSiglas || []).map((s) => resolveStateSigla(s)).filter(Boolean));

    this.lastMiniRenderParams = {
      containerId,
      speciesSiglas: Array.from(sigSet),
      altMin,
      altMax
    };

    this.miniMap = new maplibregl.Map({
      container: containerId,
      style: getBasemapStyle(styleKey),
      center: [-66.2, 6.6],
      zoom: 4.1,
      attributionControl: false,
      preserveDrawingBuffer: true
    });

    this.miniMap.on("load", () => {
      const feats = this.statesGeoJSON.features.map((f) => ({
        ...f,
        properties: { ...f.properties, _present: sigSet.has(f.properties.sigla) }
      }));

      this.miniMap.addSource("sp-states", {
        type: "geojson",
        data: { type: "FeatureCollection", features: feats }
      });

      this.miniMap.addLayer({
        id: "sp-states-fill",
        type: "fill",
        source: "sp-states",
        paint: {
          "fill-color": [
            "case",
            ["==", ["get", "_present"], true],
            darkBg ? "#22c55e" : "#86efac",
            darkBg ? "#020617" : "#1e293b"
          ],
          "fill-opacity": [
            "case",
            ["==", ["get", "_present"], true],
            darkBg ? 0.14 : 0.22,
            darkBg ? 0.58 : 0.30
          ]
        }
      });

      if (this.altitudeGeoJSON && sigSet.size > 0) {
        const matchingAltFeats = this.altitudeGeoJSON.features.filter(
          (f) => sigSet.has(f.properties.sigla) && featureMatchesAltitude(f.properties, altMin, altMax)
        );
        this.miniMap.addSource("sp-alt", {
          type: "geojson",
          data: { type: "FeatureCollection", features: matchingAltFeats }
        });
        this.miniMap.addLayer({
          id: "sp-alt-fill",
          type: "fill",
          source: "sp-alt",
          paint: { "fill-color": ALTITUDE_COLOR_EXPRESSION, "fill-opacity": 0.78 }
        });
        this.miniMap.addLayer({
          id: "sp-alt-outline",
          type: "line",
          source: "sp-alt",
          paint: { "line-color": darkBg ? "#fffbeb" : "#991b1b", "line-width": 0.85, "line-opacity": 0.75 }
        });
      }

      if (!this.statesAreFromAltitude) {
        this.miniMap.addLayer({
          id: "sp-states-line",
          type: "line",
          source: "sp-states",
          paint: {
            "line-color": [
              "case",
              ["==", ["get", "_present"], true],
              darkBg ? "#fef08a" : "#0b3b24",
              darkBg ? "#475569" : "#94a3b8"
            ],
            "line-width": ["case", ["==", ["get", "_present"], true], 1.8, 0.7]
          }
        });
      }

      if (Array.isArray(gpsPointsFeatures) && gpsPointsFeatures.length > 0) {
        this.miniMap.addSource("sp-gps", {
          type: "geojson",
          data: { type: "FeatureCollection", features: gpsPointsFeatures }
        });
        this.miniMap.addLayer({
          id: "sp-gps-pts",
          type: "circle",
          source: "sp-gps",
          paint: {
            "circle-radius": 4.2,
            "circle-color": ["case", ["==", ["get", "src"], "P"], "#a855f7", "#06b6d4"],
            "circle-stroke-color": "#ffffff",
            "circle-stroke-width": 1.2
          }
        });
      }

      this._addReferenceLabelsOverlay(this.miniMap, styleKey);

      if (sigSet.size > 0 && sigSet.size < 20) {
        const coords = [];
        for (const sig of sigSet) {
          if (ESTADOS_META[sig]) coords.push([ESTADOS_META[sig].lon, ESTADOS_META[sig].lat]);
        }
        if (coords.length === 1) {
          this.miniMap.flyTo({ center: coords[0], zoom: 6.0, duration: 400 });
        } else if (coords.length > 1) {
          const lons = coords.map((c) => c[0]);
          const lats = coords.map((c) => c[1]);
          this.miniMap.fitBounds(
            [[Math.min(...lons) - 1.0, Math.min(...lats) - 1.0], [Math.max(...lons) + 1.0, Math.max(...lats) + 1.0]],
            { padding: 20, duration: 400 }
          );
        }
      }
    });
  }

  exportMapAsPNG({
    isMiniMap = false,
    title = "Flora Vascular de Venezuela",
    subtitle = "",
    altMin = 0,
    altMax = 5000,
    filename = "mapa_flora_venezuela.png"
  } = {}) {
    const targetMap = isMiniMap ? this.miniMap : this.map;
    if (!targetMap) {
      alert("El mapa todavía se está cargando. Inténtalo de nuevo en un segundo.");
      return;
    }

    targetMap.once("render", () => {
      try {
        const mapCanvas = targetMap.getCanvas();
        const w = mapCanvas.width;
        const h = mapCanvas.height;
        const dpr = Math.max(1, Math.min(window.devicePixelRatio || 1, 2));
        const headerH = Math.round(64 * dpr);
        const footerH = Math.round(44 * dpr);

        const outCanvas = document.createElement("canvas");
        outCanvas.width = w;
        outCanvas.height = h + headerH + footerH;
        const ctx = outCanvas.getContext("2d");

        ctx.fillStyle = "#0b3b24";
        ctx.fillRect(0, 0, w, headerH);

        ctx.fillStyle = "#ffffff";
        ctx.font = `700 ${Math.round(18 * dpr)}px Inter, Arial, sans-serif`;
        ctx.fillText(title, Math.round(18 * dpr), Math.round(28 * dpr));

        ctx.fillStyle = "#d1fae5";
        ctx.font = `400 ${Math.round(12 * dpr)}px Inter, Arial, sans-serif`;
        const subText = subtitle || "Distribución geográfica por estados, unidades de paisaje y gradiente altitudinal";
        ctx.fillText(subText, Math.round(18 * dpr), Math.round(49 * dpr));

        ctx.drawImage(mapCanvas, 0, headerH, w, h);

        const fy = headerH + h;
        ctx.fillStyle = "#f8fafc";
        ctx.fillRect(0, fy, w, footerH);
        ctx.strokeStyle = "#cbd5e1";
        ctx.lineWidth = Math.max(1, dpr);
        ctx.beginPath();
        ctx.moveTo(0, fy);
        ctx.lineTo(w, fy);
        ctx.stroke();

        const metric = (!isMiniMap && this.lastMainRenderParams && this.lastMainRenderParams.metric) || "elevation";
        let swatches = [
          { color: "#ffe600", label: "0–600 m" },
          { color: "#ff7300", label: "1.200–2.400 m" },
          { color: "#ef1d1d", label: "3.000 m" },
          { color: "#cc0000", label: "4.600+ m" }
        ];
        let prefix = "Altitud: ";
        if (metric === "alt-richness") {
          swatches = [
            { color: "#e0f2fe", label: "Baja" },
            { color: "#38bdf8", label: "Media" },
            { color: "#0284c7", label: "Alta" },
            { color: "#312e81", label: "Máxima" }
          ];
          prefix = "Riqueza por altitud (200 m): ";
        } else if (metric === "richness") {
          swatches = [
            { color: "#bbf7d0", label: "Menor" },
            { color: "#22c55e", label: "Media" },
            { color: "#14532d", label: "Mayor" }
          ];
          prefix = "Riqueza por estado: ";
        } else if (metric === "endemic") {
          swatches = [
            { color: "#fef08a", label: "Menor" },
            { color: "#f59e0b", label: "Media" },
            { color: "#92400e", label: "Mayor" }
          ];
          prefix = "Endémicas por estado: ";
        } else if (metric === "threat") {
          swatches = [
            { color: "#fecaca", label: "Menor" },
            { color: "#ef4444", label: "Media" },
            { color: "#991b1b", label: "Mayor" }
          ];
          prefix = "Amenazadas por estado: ";
        }

        let x = Math.round(16 * dpr);
        const yMid = fy + Math.round(footerH * 0.58);
        const boxSz = Math.round(12 * dpr);
        ctx.font = `600 ${Math.round(11 * dpr)}px Inter, Arial, sans-serif`;
        ctx.fillStyle = "#0f172a";
        ctx.fillText(prefix, x, yMid);
        x += Math.round(ctx.measureText(prefix).width + 6 * dpr);

        ctx.font = `400 ${Math.round(11 * dpr)}px Inter, Arial, sans-serif`;
        for (const sw of swatches) {
          ctx.fillStyle = sw.color;
          ctx.fillRect(x, yMid - Math.round(10 * dpr), boxSz, boxSz);
          ctx.strokeStyle = "#475569";
          ctx.strokeRect(x, yMid - Math.round(10 * dpr), boxSz, boxSz);
          x += boxSz + Math.round(5 * dpr);
          ctx.fillStyle = "#334155";
          ctx.fillText(sw.label, x, yMid);
          x += Math.round(ctx.measureText(sw.label).width + 12 * dpr);
        }

        const credit = "Portal Flora Vascular de Venezuela · Mapa base © Esri / OpenStreetMap";
        ctx.font = `400 ${Math.round(10.5 * dpr)}px Inter, Arial, sans-serif`;
        ctx.fillStyle = "#64748b";
        const creditW = ctx.measureText(credit).width;
        if (w - creditW - Math.round(16 * dpr) > x) {
          ctx.fillText(credit, w - creditW - Math.round(16 * dpr), yMid);
        }

        outCanvas.toBlob((blob) => {
          if (!blob) {
            alert("No se pudo generar la imagen PNG del mapa.");
            return;
          }
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url;
          a.download = filename;
          document.body.appendChild(a);
          a.click();
          a.remove();
          URL.revokeObjectURL(url);
        }, "image/png");
      } catch (err) {
        console.error("Error exportando PNG:", err);
        alert("No se pudo exportar la imagen PNG con este mapa base. Prueba cambiando a Satélite (Esri) o Claro Editorial.");
      }
    });

    targetMap.triggerRepaint();
  }

  exportFilteredGeoJSON({
    isMiniMap = false,
    speciesMeta = null,
    filename = "mapa_flora_venezuela.geojson"
  } = {}) {
    const sourceGJ = this.altitudeGeoJSON || this.statesGeoJSON;
    if (!sourceGJ || !Array.isArray(sourceGJ.features)) {
      alert("No hay capas vectoriales cargadas para descargar.");
      return;
    }

    let siglasSet = new Set();
    let altMin = 0;
    let altMax = 5000;
    let stateStats = {};
    let altRich = null;

    if (isMiniMap && this.lastMiniRenderParams) {
      siglasSet = new Set(this.lastMiniRenderParams.speciesSiglas || []);
      altMin = this.lastMiniRenderParams.altMin;
      altMax = this.lastMiniRenderParams.altMax;
    } else if (this.lastMainRenderParams) {
      siglasSet = new Set(this.lastMainRenderParams.siglasForAltitude || []);
      altMin = this.lastMainRenderParams.altMin;
      altMax = this.lastMainRenderParams.altMax;
      stateStats = this.lastMainRenderParams.stateStatsMap || {};
      altRich = this.lastMainRenderParams.altRichnessData || null;
    }

    const activeUpSet = (!isMiniMap && this.landscapeUnitModeActive && this.selectedLandscapeUnits.length > 0)
      ? new Set(this.selectedLandscapeUnits)
      : null;

    const filteredFeatures = sourceGJ.features
      .filter((f) => {
        const sig = f.properties.sigla;
        if (!siglasSet.has(sig)) return false;
        if (activeUpSet && !activeUpSet.has(f.properties.up_subregion)) return false;
        if (this.altitudeGeoJSON) return featureMatchesAltitude(f.properties, altMin, altMax);
        return true;
      })
      .map((f) => {
        const sig = f.properties.sigla;
        const st = stateStats[sig] || {};
        const bandRich = (altRich && f.properties.band_key && altRich.stateBandCounts[f.properties.band_key]) || 0;
        const extraProps = speciesMeta
          ? {
              especie_aceptada_powo: speciesMeta.name,
              powo_id: speciesMeta.powoId || "",
              familia: speciesMeta.family,
              libro_rojo_2020: speciesMeta.lrCode,
              iucn_red_list: speciesMeta.iuCode,
              altitud_especie_min_m: speciesMeta.altMin,
              altitud_especie_max_m: speciesMeta.altMax
            }
          : {
              especies_validas_estado: st.richness || 0,
              especies_validas_franja_estado: bandRich,
              endemicas_estado: st.endemic || 0,
              amenazadas_estado: st.threat || 0
            };

        return {
          type: "Feature",
          properties: {
            sigla: sig,
            estado: (ESTADOS_META[sig] && ESTADOS_META[sig].nombre) || f.properties.nombre || sig,
            region_paisaje: f.properties.up_region || "",
            unidad_paisaje: f.properties.up_subregion || "",
            DN: f.properties.DN ?? null,
            alt_min_m: f.properties.alt_min ?? null,
            alt_max_m: f.properties.alt_max >= 9999 ? 4600 : (f.properties.alt_max ?? null),
            franja_altitudinal: f.properties.dn_label || "",
            ...extraProps
          },
          geometry: f.geometry
        };
      });

    if (filteredFeatures.length === 0) {
      alert("No hay polígonos activos en el filtro actual para descargar.");
      return;
    }

    const outGJ = {
      type: "FeatureCollection",
      name: filename.replace(/\.geojson$/i, ""),
      crs: { type: "name", properties: { name: "urn:ogc:def:crs:OGC:1.3:CRS84" } },
      features: filteredFeatures
    };

    const blob = new Blob([JSON.stringify(outGJ)], { type: "application/geo+json;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  _collectGeomCoords(geom, out) {
    if (!geom || !geom.coordinates) return;
    const walk = (arr) => {
      if (typeof arr[0] === "number" && typeof arr[1] === "number") {
        out.push([arr[0], arr[1]]);
      } else if (Array.isArray(arr)) {
        arr.forEach(walk);
      }
    };
    walk(geom.coordinates);
  }

  setMainRegionalOverlay(activeIds, focusSpec = null) {
    this.activeRegionalOverlayIds = Array.isArray(activeIds) ? activeIds : [];
    this.regionalFocusArea = focusSpec || null;

    if (this.map && this.map.getLayer("regional-zones-main-fill")) {
      const flt = this.activeRegionalOverlayIds.length
        ? ["in", ["get", "id_obra"], ["literal", this.activeRegionalOverlayIds]]
        : ["==", ["get", "id_obra"], "__NONE__"];
      this.map.setFilter("regional-zones-main-fill", ["all", ["!=", ["geometry-type"], "Point"], flt]);
      this.map.setFilter("regional-zones-main-line", ["all", ["!=", ["geometry-type"], "Point"], flt]);
      this.map.setFilter("regional-zones-main-pts", ["all", ["==", ["geometry-type"], "Point"], flt]);
    }

    if (this.lastMainRenderParams) {
      this.updateMainMap({
        ...this.lastMainRenderParams,
        autoFit: Boolean(focusSpec),
        skipCamera: !focusSpec
      });
    } else if (focusSpec) {
      this._fitMapToFocusArea(focusSpec);
    }
  }

  renderRegionalCatalogMap(containerId, obrasIndex, selectedObra, onSelectCallback, basemapKey = "esri-satellite-labels") {
    const container = document.getElementById(containerId);
    if (!container) return;

    const selId = selectedObra ? selectedObra.id_obra : "__NONE__";
    const selStates = new Set(selectedObra && !selectedObra.tiene_poligono ? (selectedObra.estados || []) : []);
    const darkBg = isDarkStyle(basemapKey);

    const buildAndApply = () => {
      const m = this.regionalMap;
      if (!m) return;

      const stateFeats = (this.statesGeoJSON?.features || []).map((f) => ({
        ...f,
        properties: { ...f.properties, _reg_hl: selStates.has(f.properties.sigla) }
      }));

      if (!m.getSource("reg-states")) {
        m.addSource("reg-states", { type: "geojson", data: { type: "FeatureCollection", features: stateFeats } });
        m.addLayer({
          id: "reg-states-fill",
          type: "fill",
          source: "reg-states",
          paint: {
            "fill-color": ["case", ["==", ["get", "_reg_hl"], true], "#06b6d4", darkBg ? "#0f172a" : "#e2e8f0"],
            "fill-opacity": ["case", ["==", ["get", "_reg_hl"], true], 0.34, darkBg ? 0.28 : 0.18]
          }
        });
        m.addLayer({
          id: "reg-states-line",
          type: "line",
          source: "reg-states",
          paint: {
            "line-color": ["case", ["==", ["get", "_reg_hl"], true], "#22d3ee", darkBg ? "#64748b" : "#94a3b8"],
            "line-width": ["case", ["==", ["get", "_reg_hl"], true], 2.0, 0.8]
          }
        });
      } else {
        m.getSource("reg-states").setData({ type: "FeatureCollection", features: stateFeats });
      }

      if (this.regionalZonesGeoJSON) {
        if (!m.getSource("reg-zones")) {
          m.addSource("reg-zones", { type: "geojson", data: this.regionalZonesGeoJSON });
          m.addLayer({
            id: "reg-zones-all-fill",
            type: "fill",
            source: "reg-zones",
            filter: ["!=", ["geometry-type"], "Point"],
            paint: {
              "fill-color": ["case", ["==", ["get", "id_obra"], selId], "#10b981", "#f59e0b"],
              "fill-opacity": ["case", ["==", ["get", "id_obra"], selId], 0.52, 0.22]
            }
          });
          m.addLayer({
            id: "reg-zones-all-line",
            type: "line",
            source: "reg-zones",
            filter: ["!=", ["geometry-type"], "Point"],
            paint: {
              "line-color": ["case", ["==", ["get", "id_obra"], selId], "#ecfdf5", "#fbbf24"],
              "line-width": ["case", ["==", ["get", "id_obra"], selId], 3.0, 1.4]
            }
          });
          m.addLayer({
            id: "reg-zones-all-pts",
            type: "circle",
            source: "reg-zones",
            filter: ["==", ["geometry-type"], "Point"],
            paint: {
              "circle-radius": ["case", ["==", ["get", "id_obra"], selId], 7, 5],
              "circle-color": ["case", ["==", ["get", "id_obra"], selId], "#10b981", "#f59e0b"],
              "circle-stroke-color": "#ffffff",
              "circle-stroke-width": 1.6
            }
          });
          this._addReferenceLabelsOverlay(m, basemapKey);

          const onZoneClick = (e) => {
            const ft = e.features && e.features[0];
            const clickedId = ft && ft.properties && ft.properties.id_obra;
            if (clickedId && onSelectCallback) onSelectCallback(clickedId);
          };
          m.on("click", "reg-zones-all-fill", onZoneClick);
          m.on("click", "reg-zones-all-pts", onZoneClick);
          m.on("mouseenter", "reg-zones-all-fill", () => (m.getCanvas().style.cursor = "pointer"));
          m.on("mouseleave", "reg-zones-all-fill", () => (m.getCanvas().style.cursor = ""));
          m.on("mouseenter", "reg-zones-all-pts", () => (m.getCanvas().style.cursor = "pointer"));
          m.on("mouseleave", "reg-zones-all-pts", () => (m.getCanvas().style.cursor = ""));
        } else {
          m.setPaintProperty("reg-zones-all-fill", "fill-color", ["case", ["==", ["get", "id_obra"], selId], "#10b981", "#f59e0b"]);
          m.setPaintProperty("reg-zones-all-fill", "fill-opacity", ["case", ["==", ["get", "id_obra"], selId], 0.52, 0.22]);
          m.setPaintProperty("reg-zones-all-line", "line-color", ["case", ["==", ["get", "id_obra"], selId], "#ecfdf5", "#fbbf24"]);
          m.setPaintProperty("reg-zones-all-line", "line-width", ["case", ["==", ["get", "id_obra"], selId], 3.0, 1.4]);
          m.setPaintProperty("reg-zones-all-pts", "circle-radius", ["case", ["==", ["get", "id_obra"], selId], 7, 5]);
          m.setPaintProperty("reg-zones-all-pts", "circle-color", ["case", ["==", ["get", "id_obra"], selId], "#10b981", "#f59e0b"]);
        }
      }

      const coords = [];
      if (selectedObra && selectedObra.tiene_poligono && this.regionalZonesGeoJSON) {
        const ft = this.regionalZonesGeoJSON.features.find((f) => f.properties?.id_obra === selId);
        if (ft) this._collectGeomCoords(ft.geometry, coords);
      } else if (selStates.size > 0 && selStates.size < 18) {
        for (const sig of selStates) {
          if (ESTADOS_META[sig]) coords.push([ESTADOS_META[sig].lon, ESTADOS_META[sig].lat]);
        }
      }

      if (coords.length > 0) {
        const lons = coords.map((c) => c[0]);
        const lats = coords.map((c) => c[1]);
        const pad = selectedObra?.tiene_poligono ? 0.18 : 1.1;
        m.fitBounds(
          [[Math.min(...lons) - pad, Math.min(...lats) - pad], [Math.max(...lons) + pad, Math.max(...lats) + pad]],
          { padding: 36, maxZoom: 10.5, duration: 550 }
        );
      } else {
        m.flyTo({ center: [-66.2, 6.6], zoom: 4.5, duration: 500 });
      }
    };

    if (!this.regionalMap || this._regBasemapKey !== basemapKey) {
      if (this.regionalMap) {
        this.regionalMap.remove();
        this.regionalMap = null;
      }
      this._regBasemapKey = basemapKey;
      this.regionalMap = new maplibregl.Map({
        container: containerId,
        style: getBasemapStyle(basemapKey),
        center: [-66.2, 6.6],
        zoom: 4.5
      });
      this.regionalMap.addControl(new maplibregl.NavigationControl(), "top-right");
      this.regionalMap.on("load", buildAndApply);
    } else if (this.regionalMap.loaded()) {
      buildAndApply();
    } else {
      this.regionalMap.once("load", buildAndApply);
    }
  }
}

window.FloraMapManager = FloraMapManager;
window.ESTADOS_META = ESTADOS_META;