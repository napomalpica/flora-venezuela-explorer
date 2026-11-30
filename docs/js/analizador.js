/* ==========================================================================
   Módulo «Análisis de Área» (estilo Global Forest Watch) — v2
   - Permite definir un área de estudio mediante:
     1) Dibujo manual de polígono sobre el mapa.
     2) Selección directa de un Estado o Unidad de Paisaje.
     3) Carga de archivos geográficos: .kml, .kmz, .geojson, .json, .gpx.
   - Optimizado para cruzar ~192.000 localidades GPS reales (GBIF / PteridoPortal)
     con rapidez y sin inventar datos, separando 3 niveles de evidencia:
     • Nivel 1 (Confirmada en sitio): colectas GPS reales dentro del polígono.
     • Nivel 2 (Bibliografía local): obras regionales (data/regionales_index.json)
       cuyo polígono de estudio intersecta el área.
     • Nivel 3 (Flora potencial esperada): especies del catálogo registradas en
       los estados y franja altitudinal DEM intersectados por el polígono.
   - Clic en cualquier especie de la tabla o punto GPS abre su Dossier Taxonómico.
   - 4 gráficos ECharts + interpretación automática + CSV + impresión PDF.
   ========================================================================== */

(function () {
  const ANA_BASEMAPS = {
    "esri-satellite-labels": {
      tiles: ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"],
      labels: "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",
      attribution: "Imágenes © Esri, Maxar"
    },
    "esri-topo": {
      tiles: ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}"],
      labels: null,
      attribution: "Topográfico © Esri, OpenStreetMap"
    },
    "carto-light": {
      tiles: ["https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"],
      labels: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
      attribution: "Mapa Base © Esri"
    },
    "osm-relief": {
      tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
      labels: null,
      attribution: "© OpenStreetMap contributors"
    }
  };

  function getBasemapStyleObj(key) {
    const cfg = ANA_BASEMAPS[key] || ANA_BASEMAPS["esri-satellite-labels"];
    const sources = {
      "ana-base": {
        type: "raster",
        tiles: cfg.tiles,
        tileSize: 256,
        maxzoom: 17,
        attribution: cfg.attribution
      }
    };
    const layers = [{ id: "ana-base-layer", type: "raster", source: "ana-base" }];
    if (cfg.labels) {
      sources["ana-labels"] = { type: "raster", tiles: [cfg.labels], tileSize: 256, maxzoom: 16 };
      layers.push({ id: "ana-labels-layer", type: "raster", source: "ana-labels", paint: { "raster-opacity": 0.9 } });
    }
    return { version: 8, sources, layers };
  }

  function fmt(n, dec = 0) {
    return Number(n || 0).toLocaleString("es-ES", {
      minimumFractionDigits: dec,
      maximumFractionDigits: dec
    });
  }

  function escHtml(s) {
    return String(s ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function bboxesOverlap(a, b) {
    if (!a || !b) return true;
    return !(a[2] < b[0] || a[0] > b[2] || a[3] < b[1] || a[1] > b[3]);
  }

  function pointInBbox(lon, lat, bbox) {
    return lon >= bbox[0] && lon <= bbox[2] && lat >= bbox[1] && lat <= bbox[3];
  }

  function safeFeatureBbox(feat) {
    if (feat._bbox) return feat._bbox;
    try {
      feat._bbox = turf.bbox(feat);
    } catch (_) {
      feat._bbox = null;
    }
    return feat._bbox;
  }

  function safeIntersect(f1, f2) {
    try {
      if (typeof turf === "undefined") return null;
      try {
        const res = turf.intersect(f1, f2);
        if (res !== undefined) return res;
      } catch (_) {
        return turf.intersect(turf.featureCollection([f1, f2]));
      }
    } catch (_) {
      return null;
    }
    return null;
  }

  function safeBooleanIntersects(f1, f2) {
    try {
      return turf.booleanIntersects(f1, f2);
    } catch (_) {
      return false;
    }
  }

  function safePointInPolygon(lon, lat, polyOrList) {
    const coord = [lon, lat];
    if (Array.isArray(polyOrList)) {
      for (let i = 0; i < polyOrList.length; i++) {
        const f = polyOrList[i];
        const bb = f._bbox || safeFeatureBbox(f);
        if (bb && !pointInBbox(lon, lat, bb)) continue;
        try {
          if (turf.booleanPointInPolygon(coord, f)) return true;
        } catch (_) {}
      }
      return false;
    }
    try {
      return turf.booleanPointInPolygon(coord, polyOrList);
    } catch (_) {
      return false;
    }
  }

  // ========================================================================
  // PARSEADORES NATIVOS DE KML / KMZ / GPX / GEOJSON
  // ========================================================================
  function parseCoordString(str) {
    const coords = [];
    const tokens = String(str || "").trim().split(/\s+/);
    for (const tok of tokens) {
      const parts = tok.split(",").map(Number);
      if (parts.length >= 2 && !isNaN(parts[0]) && !isNaN(parts[1])) {
        coords.push([parts[0], parts[1]]);
      }
    }
    return coords;
  }

  function closeRing(ring) {
    if (ring.length < 3) return null;
    const first = ring[0];
    const last = ring[ring.length - 1];
    if (first[0] !== last[0] || first[1] !== last[1]) {
      ring.push([first[0], first[1]]);
    }
    return ring.length >= 4 ? ring : null;
  }

  function parseKMLToGeoJSON(xmlText) {
    const doc = new DOMParser().parseFromString(xmlText, "text/xml");
    const features = [];

    const polygons = doc.getElementsByTagNameNS("*", "Polygon");
    for (const polyEl of polygons) {
      const rings = [];
      const outer = polyEl.getElementsByTagNameNS("*", "outerBoundaryIs")[0];
      if (outer) {
        const cEl = outer.getElementsByTagNameNS("*", "coordinates")[0];
        if (cEl) {
          const r = closeRing(parseCoordString(cEl.textContent));
          if (r) rings.push(r);
        }
      }
      const inners = polyEl.getElementsByTagNameNS("*", "innerBoundaryIs");
      for (const inn of inners) {
        const cEl = inn.getElementsByTagNameNS("*", "coordinates")[0];
        if (cEl) {
          const r = closeRing(parseCoordString(cEl.textContent));
          if (r) rings.push(r);
        }
      }
      if (rings.length > 0) {
        features.push({ type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: rings } });
      }
    }

    if (features.length === 0) {
      const lines = doc.getElementsByTagNameNS("*", "LineString");
      for (const ln of lines) {
        const cEl = ln.getElementsByTagNameNS("*", "coordinates")[0];
        if (cEl) {
          const pts = parseCoordString(cEl.textContent);
          if (pts.length >= 2) {
            features.push({ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: pts } });
          }
        }
      }
    }

    if (features.length === 0) {
      const ptsEls = doc.getElementsByTagNameNS("*", "Point");
      for (const pt of ptsEls) {
        const cEl = pt.getElementsByTagNameNS("*", "coordinates")[0];
        if (cEl) {
          const pts = parseCoordString(cEl.textContent);
          if (pts.length >= 1) {
            features.push({ type: "Feature", properties: {}, geometry: { type: "Point", coordinates: pts[0] } });
          }
        }
      }
    }

    return { type: "FeatureCollection", features };
  }

  function parseGPXToGeoJSON(xmlText) {
    const doc = new DOMParser().parseFromString(xmlText, "text/xml");
    const features = [];

    const trksegs = doc.getElementsByTagNameNS("*", "trkseg");
    for (const seg of trksegs) {
      const pts = [];
      const trkpts = seg.getElementsByTagNameNS("*", "trkpt");
      for (const p of trkpts) {
        const lat = Number(p.getAttribute("lat"));
        const lon = Number(p.getAttribute("lon"));
        if (!isNaN(lat) && !isNaN(lon)) pts.push([lon, lat]);
      }
      if (pts.length >= 2) {
        features.push({ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: pts } });
      }
    }

    if (features.length === 0) {
      const wpts = doc.getElementsByTagNameNS("*", "wpt");
      for (const w of wpts) {
        const lat = Number(w.getAttribute("lat"));
        const lon = Number(w.getAttribute("lon"));
        if (!isNaN(lat) && !isNaN(lon)) {
          features.push({ type: "Feature", properties: {}, geometry: { type: "Point", coordinates: [lon, lat] } });
        }
      }
    }

    return { type: "FeatureCollection", features };
  }

  function normalizeUploadedGeoJSON(gj) {
    if (!gj) return { polygons: [], buffered: false, note: "" };
    let feats = [];
    if (gj.type === "FeatureCollection" && Array.isArray(gj.features)) {
      feats = gj.features;
    } else if (gj.type === "Feature") {
      feats = [gj];
    } else if (gj.type === "Polygon" || gj.type === "MultiPolygon" || gj.type === "LineString" || gj.type === "Point") {
      feats = [{ type: "Feature", properties: {}, geometry: gj }];
    }

    const polys = [];
    const nonPolys = [];
    for (const f of feats) {
      if (!f || !f.geometry) continue;
      const t = f.geometry.type;
      if (t === "Polygon" || t === "MultiPolygon") {
        polys.push(f);
      } else if (t === "GeometryCollection" && Array.isArray(f.geometry.geometries)) {
        for (const g of f.geometry.geometries) {
          if (g.type === "Polygon" || g.type === "MultiPolygon") {
            polys.push({ type: "Feature", properties: f.properties || {}, geometry: g });
          } else {
            nonPolys.push({ type: "Feature", properties: f.properties || {}, geometry: g });
          }
        }
      } else {
        nonPolys.push(f);
      }
    }

    if (polys.length > 0) {
      return { polygons: polys, buffered: false, note: "" };
    }

    if (nonPolys.length > 0 && typeof turf !== "undefined") {
      const buffered = [];
      for (const f of nonPolys) {
        try {
          const b = turf.buffer(f, 1, { units: "kilometers" });
          if (b && b.geometry) buffered.push(b);
        } catch (_) {}
      }
      if (buffered.length > 0) {
        return {
          polygons: buffered,
          buffered: true,
          note: "El archivo contenía puntos o rutas sin polígono cerrado; se generó automáticamente un área de influencia (buffer) de 1 km alrededor para evaluar el sitio."
        };
      }
    }

    return { polygons: [], buffered: false, note: "" };
  }

  function mergeToSingleMultiPolygonFeature(polyFeatures) {
    const coords = [];
    for (const f of polyFeatures) {
      if (!f || !f.geometry) continue;
      if (f.geometry.type === "Polygon") {
        coords.push(f.geometry.coordinates);
      } else if (f.geometry.type === "MultiPolygon") {
        for (const c of f.geometry.coordinates) coords.push(c);
      }
    }
    if (coords.length === 0) return null;
    if (coords.length === 1) {
      return { type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: coords[0] } };
    }
    return { type: "Feature", properties: {}, geometry: { type: "MultiPolygon", coordinates: coords } };
  }

  function extractEcoName(p) {
    if (!p) return "";
    return String(
      p.FV_VE || p.ecosistema || p.ECOSISTEMA || p.FORMACION || p.Formacion || p.unidad || p.UNIDAD || p.NOMBRE || p.nombre || ""
    ).trim();
  }

  function extractEcoCategory(p) {
    if (!p) return "";
    return String(
      p.CATEGORIA || p.categoria || p.CAT_LRE || p.cat_lre || p.RIESGO || p.riesgo || p.UICN || p.CAT || ""
    ).trim();
  }

  // ========================================================================
  // CONTROLADOR PRINCIPAL DEL ANALIZADOR DE ÁREA
  // ========================================================================
  const AnalizadorModule = {
    initialized: false,
    map: null,
    basemapKey: "esri-satellite-labels",
    drawingMode: false,
    drawCoords: [],
    currentSelection: null,
    lastReport: null,
    rawAnalysisCache: null,
    disabledRegWorkIds: new Set(),

    // Capas cargadas bajo demanda
    ecoGeoJSON: null,
    ecoLoaded: false,
    anpGeoJSON: null,
    anpLoaded: false,
    cuencaGeoJSON: null,
    cuencaLoaded: false,
    ecoSourceLabel: "",
    gpsData: null,
    gpsLoaded: false,
    regionalIndex: null,
    regionalWorksCache: new Map(),

    // Estado UI
    showEcoOverlay: false,
    showAnpOverlay: false,
    showCuencaOverlay: false,
    showGpsPoints: true,
    includeNoAlt: false,
    chartScope: "all",
    tableEvidenceFilter: "all",
    tableSearchQuery: "",

    charts: {
      families: null,
      habits: null,
      sources: null,
      conservation: null
    },

    onTabShown() {
      if (!this.initialized) {
        this.init();
      } else {
        if (this.map) setTimeout(() => this.map.resize(), 80);
        this.resizeCharts();
      }
    },

    resizeCharts() {
      Object.values(this.charts).forEach((ch) => {
        if (ch) ch.resize();
      });
    },

    init() {
      if (this.initialized) return;
      this.initialized = true;

      this._populateQuickSelectors();
      this._bindEvents();
      this._initMap();
      this._ensureAuxiliaryDataLoaded();

      window.addEventListener("resize", () => this.resizeCharts());
    },

    _populateQuickSelectors() {
      const api = window.FloraPortalAPI;
      const stSel = document.getElementById("ana-select-state");
      if (stSel && window.ESTADOS_META) {
        const sorted = Object.entries(window.ESTADOS_META).sort((a, b) =>
          a[1].nombre.localeCompare(b[1].nombre, "es")
        );
        stSel.innerHTML =
          `<option value="">— Seleccionar Entidad Federal —</option>` +
          sorted.map(([sig, m]) => `<option value="${sig}">${escHtml(m.nombre)} (${sig})</option>`).join("");
      }

      const upSel = document.getElementById("ana-select-up");
      const ups = (api && api.landscapeUnits) || [];
      if (upSel) {
        upSel.innerHTML =
          `<option value="">— Seleccionar Unidad de Paisaje —</option>` +
          ups.map((u) => `<option value="${escHtml(u.id)}">${escHtml(u.displayName)}</option>`).join("");
      }
    },

    _bindEvents() {
      document.getElementById("btn-ana-draw")?.addEventListener("click", () => this.toggleDrawingMode());
      document.getElementById("btn-ana-finish")?.addEventListener("click", () => this.finishDrawing());
      document.getElementById("btn-ana-undo")?.addEventListener("click", () => this.undoLastVertex());
      document.getElementById("btn-ana-clear")?.addEventListener("click", () => this.clearSelection());

      const stSel = document.getElementById("ana-select-state");
      const upSel = document.getElementById("ana-select-up");

      stSel?.addEventListener("change", (e) => {
        const sig = e.target.value;
        if (!sig) return;
        if (upSel) upSel.value = "";
        this.selectStateArea(sig);
      });

      const anpSel = document.getElementById("ana-select-anp");
      const anpSearch = document.getElementById("ana-search-anp");
      anpSearch?.addEventListener("input", (e) => {
        this._populateAnpAndCuencaSelectors(e.target.value);
      });
      const cuencaSel = document.getElementById("ana-select-cuenca");

      upSel?.addEventListener("change", (e) => {
        const upId = e.target.value;
        if (!upId) return;
        if (stSel) stSel.value = "";
        if (anpSel) anpSel.value = "";
        if (cuencaSel) cuencaSel.value = "";
        this.selectLandscapeUnitArea(upId);
      });

      anpSel?.addEventListener("change", (e) => {
        const idx = e.target.value;
        if (idx === "") return;
        if (stSel) stSel.value = "";
        if (upSel) upSel.value = "";
        if (cuencaSel) cuencaSel.value = "";
        this.selectAnpArea(Number(idx));
      });

      cuencaSel?.addEventListener("change", (e) => {
        const idx = e.target.value;
        if (idx === "") return;
        if (stSel) stSel.value = "";
        if (upSel) upSel.value = "";
        if (anpSel) anpSel.value = "";
        this.selectCuencaArea(Number(idx));
      });

      const fileInput = document.getElementById("ana-file-input");
      const dropzone = document.getElementById("ana-dropzone");
      fileInput?.addEventListener("change", (e) => {
        if (e.target.files && e.target.files[0]) {
          this.handleUploadedFile(e.target.files[0]);
          e.target.value = "";
        }
      });
      if (dropzone) {
        dropzone.addEventListener("dragover", (e) => {
          e.preventDefault();
          dropzone.classList.add("drag-over");
        });
        dropzone.addEventListener("dragleave", () => dropzone.classList.remove("drag-over"));
        dropzone.addEventListener("drop", (e) => {
          e.preventDefault();
          dropzone.classList.remove("drag-over");
          if (e.dataTransfer.files && e.dataTransfer.files[0]) {
            this.handleUploadedFile(e.dataTransfer.files[0]);
          }
        });
      }

      document.getElementById("ana-basemap")?.addEventListener("change", (e) => {
        this.basemapKey = e.target.value;
        this._switchBasemap(this.basemapKey);
      });

      document.getElementById("chk-ana-include-no-alt")?.addEventListener("change", (e) => {
        this.includeNoAlt = e.target.checked;
        if (this.currentSelection) this.runAnalysis(this.currentSelection);
      });

      document.getElementById("ana-layer-eco-toggle")?.addEventListener("change", async (e) => {
        this.showEcoOverlay = e.target.checked;
        await this._ensureAuxiliaryDataLoaded();
        this._syncMapOverlays();
      });

      document.getElementById("ana-layer-anp-toggle")?.addEventListener("change", async (e) => {
        this.showAnpOverlay = e.target.checked;
        await this._ensureAuxiliaryDataLoaded();
        this._syncMapOverlays();
      });

      document.getElementById("ana-layer-cuenca-toggle")?.addEventListener("change", async (e) => {
        this.showCuencaOverlay = e.target.checked;
        await this._ensureAuxiliaryDataLoaded();
        this._syncMapOverlays();
      });

      document.getElementById("ana-layer-gps-toggle")?.addEventListener("change", (e) => {
        this.showGpsPoints = e.target.checked;
        this._syncMapOverlays();
      });

      document.getElementById("ana-chart-scope")?.addEventListener("change", (e) => {
        this.chartScope = e.target.value;
        if (this.lastReport) this._renderCharts(this.lastReport);
      });

      document.getElementById("ana-table-search")?.addEventListener("input", (e) => {
        this.tableSearchQuery = e.target.value.trim().toLowerCase();
        if (this.lastReport) this._renderSpeciesTable(this.lastReport);
      });

      document.getElementById("btn-ana-export-csv")?.addEventListener("click", () => this.exportReportCSV());
      document.getElementById("btn-ana-print-pdf")?.addEventListener("click", () => window.print());

      document.getElementById("btn-ana-bib-all")?.addEventListener("click", () => {
        this.disabledRegWorkIds.clear();
        if (this.rawAnalysisCache) this._rebuildReportFromSelection();
      });
      document.getElementById("btn-ana-bib-none")?.addEventListener("click", () => {
        if (!this.rawAnalysisCache) return;
        for (const w of this.rawAnalysisCache.candidateRegWorks) {
          this.disabledRegWorkIds.add(w.id_obra);
        }
        this._rebuildReportFromSelection();
      });
    },

    async _ensureAuxiliaryDataLoaded() {
      const statusEl = document.getElementById("ana-status-banner");
      const tasks = [];

      if (!this.ecoLoaded) {
        tasks.push(
          (async () => {
            const urls = [
              { url: "data/ecosistemas_lre2010.geojson", label: "Capa ligera del Libro Rojo de Ecosistemas (2010)" },
              { url: "data/Altura_ecosistemas_estados_web.geojson", label: "Capa de Ecosistemas del Libro Rojo (2010)" }
            ];
            for (const item of urls) {
              try {
                const res = await fetch(encodeURI(item.url));
                if (res.ok) {
                  const gj = await res.json();
                  if (gj && Array.isArray(gj.features) && gj.features.length > 0) {
                    this.ecoGeoJSON = gj;
                    this.ecoSourceLabel = item.label;
                    break;
                  }
                }
              } catch (_) {}
            }
            this.ecoLoaded = true;
          })()
        );
      }

      if (!this.gpsLoaded) {
        tasks.push(
          (async () => {
            try {
              const res = await fetch("data/ocurrencias_gps.json");
              if (res.ok) {
                const json = await res.json();
                if (json && Array.isArray(json.points)) {
                  this.gpsData = json;
                }
              }
            } catch (_) {}
            this.gpsLoaded = true;
          })()
        );
      }

      if (!this.regionalIndex) {
        tasks.push(
          (async () => {
            const idxUrls = ["data/regionales_index.json", "data/regionales/indice.json"];
            for (const url of idxUrls) {
              try {
                const res = await fetch(url);
                if (res.ok) {
                  const json = await res.json();
                  const list = Array.isArray(json) ? json : (json.obras || json.catalogos || []);
                  if (list.length > 0) {
                    this.regionalIndex = list;
                    return;
                  }
                }
              } catch (_) {}
            }
            this.regionalIndex = [];
          })()
        );
      }

      if (!this.anpLoaded) {
        tasks.push(
          fetch("data/parques_nacionales.geojson")
            .then((r) => (r.ok ? r.json() : null))
            .then((gj) => {
              if (gj && Array.isArray(gj.features)) this.anpGeoJSON = gj;
              this.anpLoaded = true;
              this._populateAnpAndCuencaSelectors();
            })
            .catch(() => { this.anpLoaded = true; })
        );
      }

      if (!this.cuencaLoaded) {
        tasks.push(
          fetch("data/cuencas_hidrograficas.geojson")
            .then((r) => (r.ok ? r.json() : null))
            .then((gj) => {
              if (gj && Array.isArray(gj.features)) this.cuencaGeoJSON = gj;
              this.cuencaLoaded = true;
              this._populateAnpAndCuencaSelectors();
            })
            .catch(() => { this.cuencaLoaded = true; })
        );
      }

      if (tasks.length > 0) {
        if (statusEl) {
          statusEl.textContent = "Cargando capas de referencia (Ecosistemas 2010, puntos GPS y bibliografía regional)...";
          statusEl.classList.remove("hidden");
        }
        await Promise.all(tasks);
      }

      if (statusEl) {
        const parts = [];
        parts.push(
          this.gpsData
            ? `GPS activos: ${fmt(this.gpsData.points.length)} localidades (${fmt(this.gpsData.meta?.unique_species || 0)} spp.)`
            : "GPS pendientes: ejecuta scripts/generar_ocurrencias_gps.py"
        );
        parts.push(
          this.ecoGeoJSON
            ? `Ecosistemas (2010): activos`
            : "Ecosistemas (2010): no detectados"
        );
        if (this.regionalIndex && this.regionalIndex.length > 0) {
          parts.push(`${this.regionalIndex.length} obras regionales`);
        }
        statusEl.textContent = parts.join(" · ");
        statusEl.classList.remove("hidden");
      }

      this._syncMapOverlays();
    },

    _initMap() {
      const container = document.getElementById("analizador-map");
      if (!container) return;

      this.map = new maplibregl.Map({
        container: "analizador-map",
        style: getBasemapStyleObj(this.basemapKey),
        center: [-66.2, 6.6],
        zoom: 4.7,
        preserveDrawingBuffer: true
      });
      this.map.addControl(new maplibregl.NavigationControl(), "top-right");
      this.map.doubleClickZoom.disable();

      this.map.on("load", () => {
        this._setupMapLayers();
      });

      this.map.on("click", (e) => {
        if (!this.drawingMode) return;
        this.drawCoords.push([+e.lngLat.lng.toFixed(5), +e.lngLat.lat.toFixed(5)]);
        this._updateDrawingPreview();
      });

      this.map.on("dblclick", (e) => {
        if (!this.drawingMode) return;
        e.preventDefault();
        if (this.drawCoords.length >= 3) {
          this.finishDrawing();
        }
      });

      this.map.on("mousemove", (e) => {
        if (!this.drawingMode || this.drawCoords.length === 0) return;
        this._updateDrawingPreview([+e.lngLat.lng.toFixed(5), +e.lngLat.lat.toFixed(5)]);
      });
    },

    _switchBasemap(key) {
      if (!this.map) return;
      const cfg = ANA_BASEMAPS[key] || ANA_BASEMAPS["esri-satellite-labels"];
      if (this.map.getLayer("ana-base-layer")) this.map.removeLayer("ana-base-layer");
      if (this.map.getSource("ana-base")) this.map.removeSource("ana-base");
      if (this.map.getLayer("ana-labels-layer")) this.map.removeLayer("ana-labels-layer");
      if (this.map.getSource("ana-labels")) this.map.removeSource("ana-labels");

      this.map.addSource("ana-base", {
        type: "raster",
        tiles: cfg.tiles,
        tileSize: 256,
        maxzoom: 17,
        attribution: cfg.attribution
      });
      const firstLayerId = this.map.getStyle().layers?.[0]?.id;
      this.map.addLayer({ id: "ana-base-layer", type: "raster", source: "ana-base" }, firstLayerId);

      if (cfg.labels) {
        this.map.addSource("ana-labels", { type: "raster", tiles: [cfg.labels], tileSize: 256, maxzoom: 16 });
        this.map.addLayer({ id: "ana-labels-layer", type: "raster", source: "ana-labels", paint: { "raster-opacity": 0.9 } });
      }
    },

    _setupMapLayers() {
      const m = this.map;
      if (!m) return;
      const emptyFC = { type: "FeatureCollection", features: [] };

      const mm = window.FloraPortalAPI && window.FloraPortalAPI.mapManager;
      if (mm && mm.statesGeoJSON && !mm.statesAreFromAltitude) {
        m.addSource("ana-ve-states", { type: "geojson", data: mm.statesGeoJSON });
        m.addLayer({
          id: "ana-ve-states-line",
          type: "line",
          source: "ana-ve-states",
          paint: { "line-color": "#cbd5e1", "line-width": 0.9, "line-opacity": 0.65 }
        });
      }

      m.addSource("ana-eco-overlay", { type: "geojson", data: emptyFC });
      m.addLayer({
        id: "ana-eco-fill",
        type: "fill",
        source: "ana-eco-overlay",
        layout: { visibility: "none" },
        paint: { "fill-color": "#10b981", "fill-opacity": 0.22 }
      });
      m.addLayer({
        id: "ana-eco-line",
        type: "line",
        source: "ana-eco-overlay",
        layout: { visibility: "none" },
        paint: { "line-color": "#6ee7b7", "line-width": 0.7, "line-opacity": 0.65 }
      });

      m.addSource("ana-anp-overlay", { type: "geojson", data: emptyFC });
      m.addLayer({ id: "ana-anp-fill", type: "fill", source: "ana-anp-overlay", layout: { visibility: "none" }, paint: { "fill-color": "#22c55e", "fill-opacity": 0.16 } });
      m.addLayer({ id: "ana-anp-line", type: "line", source: "ana-anp-overlay", layout: { visibility: "none" }, paint: { "line-color": "#4ade80", "line-width": 1.3, "line-opacity": 0.85 } });

      m.addSource("ana-cuenca-overlay", { type: "geojson", data: emptyFC });
      m.addLayer({ id: "ana-cuenca-line", type: "line", source: "ana-cuenca-overlay", layout: { visibility: "none" }, paint: { "line-color": "#38bdf8", "line-width": 1.2, "line-dasharray": [3, 2], "line-opacity": 0.85 } });

      m.addSource("ana-selection", { type: "geojson", data: emptyFC });
      m.addLayer({
        id: "ana-selection-fill",
        type: "fill",
        source: "ana-selection",
        paint: { "fill-color": "#22d3ee", "fill-opacity": 0.24 }
      });
      m.addLayer({
        id: "ana-selection-line",
        type: "line",
        source: "ana-selection",
        paint: { "line-color": "#06b6d4", "line-width": 2.8 }
      });

      m.addSource("ana-draw-preview", { type: "geojson", data: emptyFC });
      m.addLayer({
        id: "ana-draw-fill",
        type: "fill",
        source: "ana-draw-preview",
        filter: ["==", ["geometry-type"], "Polygon"],
        paint: { "fill-color": "#facc15", "fill-opacity": 0.22 }
      });
      m.addLayer({
        id: "ana-draw-line",
        type: "line",
        source: "ana-draw-preview",
        filter: ["==", ["geometry-type"], "LineString"],
        paint: { "line-color": "#fde047", "line-width": 2.4, "line-dasharray": [3, 2] }
      });
      m.addLayer({
        id: "ana-draw-pts",
        type: "circle",
        source: "ana-draw-preview",
        filter: ["==", ["geometry-type"], "Point"],
        paint: {
          "circle-radius": 5,
          "circle-color": "#facc15",
          "circle-stroke-color": "#0b3b24",
          "circle-stroke-width": 1.6
        }
      });

      m.addSource("ana-gps-hits", { type: "geojson", data: emptyFC });
      m.addLayer({
        id: "ana-gps-pts",
        type: "circle",
        source: "ana-gps-hits",
        paint: {
          "circle-radius": 4.2,
          "circle-color": ["case", ["==", ["get", "src"], "P"], "#a855f7", "#f59e0b"],
          "circle-stroke-color": "#ffffff",
          "circle-stroke-width": 1.0,
          "circle-opacity": 0.9
        }
      });

      const popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false });
      m.on("mouseenter", "ana-gps-pts", (e) => {
        if (this.drawingMode) return;
        m.getCanvas().style.cursor = "pointer";
        const f = e.features && e.features[0];
        if (!f) return;
        const p = f.properties;
        const html = `<div style="font-family:Inter,sans-serif;font-size:12px;line-height:1.45;">
          <strong><em>${escHtml(p.name)}</em></strong> (${escHtml(p.family)})<br/>
          Fuente: <strong>${p.src === "P" ? "PteridoPortal (GPS)" : "GBIF (GPS)"}</strong> · Registros: ${p.cnt}<br/>
          <span style="color:#0b3b24;font-size:11px;font-weight:600;">Haz clic para abrir su ficha completa</span>
        </div>`;
        popup.setLngLat(e.lngLat).setHTML(html).addTo(m);
      });
      m.on("mouseleave", "ana-gps-pts", () => {
        m.getCanvas().style.cursor = this.drawingMode ? "crosshair" : "";
        popup.remove();
      });
      m.on("click", "ana-gps-pts", (e) => {
        if (this.drawingMode) return;
        const f = e.features && e.features[0];
        const spId = f && f.properties && Number(f.properties.spId);
        if (!isNaN(spId) && window.FloraPortalAPI && typeof window.FloraPortalAPI.openSpeciesDossier === "function") {
          window.FloraPortalAPI.openSpeciesDossier(spId);
        }
      });

      this._syncMapOverlays();
    },

    _syncMapOverlays() {
      if (!this.map || !this.map.getSource("ana-eco-overlay")) return;
      if (this.showEcoOverlay && this.ecoGeoJSON) {
        this.map.getSource("ana-eco-overlay").setData(this.ecoGeoJSON);
        this.map.setLayoutProperty("ana-eco-fill", "visibility", "visible");
        this.map.setLayoutProperty("ana-eco-line", "visibility", "visible");
      } else {
        this.map.setLayoutProperty("ana-eco-fill", "visibility", "none");
        this.map.setLayoutProperty("ana-eco-line", "visibility", "none");
      }

      if (this.map.getSource("ana-anp-overlay")) {
        if (this.showAnpOverlay && this.anpGeoJSON) {
          this.map.getSource("ana-anp-overlay").setData(this.anpGeoJSON);
          this.map.setLayoutProperty("ana-anp-fill", "visibility", "visible");
          this.map.setLayoutProperty("ana-anp-line", "visibility", "visible");
        } else {
          this.map.setLayoutProperty("ana-anp-fill", "visibility", "none");
          this.map.setLayoutProperty("ana-anp-line", "visibility", "none");
        }
      }
      if (this.map.getSource("ana-cuenca-overlay")) {
        if (this.showCuencaOverlay && this.cuencaGeoJSON) {
          this.map.getSource("ana-cuenca-overlay").setData(this.cuencaGeoJSON);
          this.map.setLayoutProperty("ana-cuenca-line", "visibility", "visible");
        } else {
          this.map.setLayoutProperty("ana-cuenca-line", "visibility", "none");
        }
      }

      if (this.map.getLayer("ana-gps-pts")) {
        this.map.setLayoutProperty("ana-gps-pts", "visibility", this.showGpsPoints ? "visible" : "none");
      }
    },

    // ======================================================================
    // HERRAMIENTAS DE DIBUJO MANUAL
    // ======================================================================
    toggleDrawingMode() {
      this.drawingMode = !this.drawingMode;
      const btnDraw = document.getElementById("btn-ana-draw");
      const btnFinish = document.getElementById("btn-ana-finish");
      const btnUndo = document.getElementById("btn-ana-undo");
      const hint = document.getElementById("ana-draw-hint");

      if (this.drawingMode) {
        this.drawCoords = [];
        this._updateDrawingPreview();
        if (this.map) this.map.getCanvas().style.cursor = "crosshair";
        btnDraw?.classList.add("active");
        btnFinish?.classList.remove("hidden");
        btnUndo?.classList.remove("hidden");
        hint?.classList.remove("hidden");
      } else {
        this.drawCoords = [];
        this._updateDrawingPreview();
        if (this.map) this.map.getCanvas().style.cursor = "";
        btnDraw?.classList.remove("active");
        btnFinish?.classList.add("hidden");
        btnUndo?.classList.add("hidden");
        hint?.classList.add("hidden");
      }
    },

    undoLastVertex() {
      if (!this.drawingMode || this.drawCoords.length === 0) return;
      this.drawCoords.pop();
      this._updateDrawingPreview();
    },

    _updateDrawingPreview(hoverCoord = null) {
      if (!this.map || !this.map.getSource("ana-draw-preview")) return;
      const feats = [];
      for (const c of this.drawCoords) {
        feats.push({ type: "Feature", properties: {}, geometry: { type: "Point", coordinates: c } });
      }
      const linePts = hoverCoord ? [...this.drawCoords, hoverCoord] : [...this.drawCoords];
      if (linePts.length >= 2) {
        feats.push({ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: linePts } });
      }
      if (linePts.length >= 3) {
        const ring = [...linePts, linePts[0]];
        feats.push({ type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: [ring] } });
      }
      this.map.getSource("ana-draw-preview").setData({ type: "FeatureCollection", features: feats });
    },

    finishDrawing() {
      if (this.drawCoords.length < 3) {
        alert("Marca al menos 3 puntos en el mapa para cerrar un polígono.");
        return;
      }
      const ring = [...this.drawCoords, this.drawCoords[0]];
      const polyFeat = {
        type: "Feature",
        properties: { name: "Polígono dibujado manualmente" },
        geometry: { type: "Polygon", coordinates: [ring] }
      };
      this.toggleDrawingMode();

      const stSel = document.getElementById("ana-select-state");
      const upSel = document.getElementById("ana-select-up");
      if (stSel) stSel.value = "";
      if (upSel) upSel.value = "";

      this.runAnalysis({
        mode: "custom",
        label: "Polígono trazado manualmente",
        features: [polyFeat],
        fastBoundary: polyFeat,
        multiPoly: polyFeat,
        bbox: safeFeatureBbox(polyFeat),
        note: ""
      });
    },

    clearSelection() {
      if (this.drawingMode) this.toggleDrawingMode();
      this.currentSelection = null;
      this.lastReport = null;

      const stSel = document.getElementById("ana-select-state");
      const upSel = document.getElementById("ana-select-up");
      if (stSel) stSel.value = "";
      if (upSel) upSel.value = "";

      document.getElementById("ana-buffer-note")?.classList.add("hidden");

      const emptyFC = { type: "FeatureCollection", features: [] };
      this.map?.getSource("ana-selection")?.setData(emptyFC);
      this.map?.getSource("ana-gps-hits")?.setData(emptyFC);
      this.map?.flyTo({ center: [-66.2, 6.6], zoom: 4.7, duration: 450 });

      document.getElementById("ana-report-container")?.classList.add("hidden");
      document.getElementById("ana-empty-state")?.classList.remove("hidden");
    },

    // ======================================================================
    // SELECCIÓN RÁPIDA (ESTADO / UNIDAD DE PAISAJE / ARCHIVO KML-KMZ-GPX-GEOJSON)
    // ======================================================================
    _populateAnpAndCuencaSelectors(filterQuery = "") {
      const anpSel = document.getElementById("ana-select-anp");
      if (anpSel && this.anpGeoJSON) {
        const q = String(filterQuery || "").trim().toLowerCase();
        const items = this.anpGeoJSON.features
          .map((f, idx) => {
            const p = f.properties || {};
            const cat = p.categoria || p.acronimo || "ANP";
            const nom = p.nombre || `Área ${idx + 1}`;
            return { idx, label: `${cat} — ${nom}` };
          })
          .filter((it) => !q || it.label.toLowerCase().includes(q))
          .filter((it) => !filterQuery || it.label.toLowerCase().includes(String(filterQuery).trim().toLowerCase()))
          .sort((a, b) => a.label.localeCompare(b.label, "es"));
        anpSel.innerHTML =
          `<option value="">— Seleccionar ANP (${items.length}) —</option>` +
          items.map((it) => `<option value="${it.idx}">${escHtml(it.label)}</option>`).join("");
      }
      const cuencaSel = document.getElementById("ana-select-cuenca");
      if (cuencaSel && this.cuencaGeoJSON && !filterQuery) {
        const items = this.cuencaGeoJSON.features
          .map((f, idx) => ({ idx, label: (f.properties && (f.properties.Nombre || f.properties.nombre)) || `Cuenca ${idx + 1}` }))
          .sort((a, b) => a.label.localeCompare(b.label, "es"));
        cuencaSel.innerHTML =
          `<option value="">— Seleccionar Cuenca Hidrográfica (${items.length}) —</option>` +
          items.map((it) => `<option value="${it.idx}">${escHtml(it.label)}</option>`).join("");
      }
    },

    selectAnpArea(idx) {
      const feat = this.anpGeoJSON && this.anpGeoJSON.features && this.anpGeoJSON.features[idx];
      if (!feat) return;
      const p = feat.properties || {};
      const cat = p.categoria || p.acronimo || "Área Protegida";
      const nom = p.nombre || `#${idx + 1}`;
      this.runAnalysis({ mode: "custom", label: `${cat}: ${nom}`, features: [feat], displayFeatures: [feat], fastBoundary: feat, multiPoly: feat, bbox: safeFeatureBbox(feat), note: "" });
    },

    selectCuencaArea(idx) {
      const feat = this.cuencaGeoJSON && this.cuencaGeoJSON.features && this.cuencaGeoJSON.features[idx];
      if (!feat) return;
      const nom = (feat.properties && (feat.properties.Nombre || feat.properties.nombre)) || `#${idx + 1}`;
      this.runAnalysis({ mode: "custom", label: `Cuenca Hidrográfica: ${nom}`, features: [feat], displayFeatures: [feat], fastBoundary: feat, multiPoly: feat, bbox: safeFeatureBbox(feat), note: "" });
    },

    selectStateArea(sigla) {
      const mm = window.FloraPortalAPI && window.FloraPortalAPI.mapManager;
      if (!mm || !mm.altitudeGeoJSON) return;
      const feats = mm.altitudeGeoJSON.features.filter((f) => f.properties.sigla === sigla);
      if (feats.length === 0) return;

      // Usar el polígono limpio del estado para búsquedas GPS/espaciales 100x más rápidas
      let statePoly = null;
      if (mm.statesGeoJSON && !mm.statesAreFromAltitude) {
        const stFeats = mm.statesGeoJSON.features.filter((f) => f.properties.sigla === sigla);
        if (stFeats.length === 1) statePoly = stFeats[0];
        else if (stFeats.length > 1) statePoly = mergeToSingleMultiPolygonFeature(stFeats);
      }

      const nombre = (window.ESTADOS_META && window.ESTADOS_META[sigla]?.nombre) || sigla;
      const displayFeats = statePoly ? [statePoly] : feats;
      const fc = { type: "FeatureCollection", features: displayFeats };
      this.runAnalysis({
        mode: "state",
        stateSigla: sigla,
        label: `Entidad Federal: ${nombre} (${sigla})`,
        features: feats,
        displayFeatures: displayFeats,
        fastBoundary: statePoly || feats,
        multiPoly: statePoly || mergeToSingleMultiPolygonFeature(feats),
        bbox: turf.bbox(fc),
        note: ""
      });
    },

    selectLandscapeUnitArea(upId) {
      const mm = window.FloraPortalAPI && window.FloraPortalAPI.mapManager;
      const api = window.FloraPortalAPI;
      if (!mm || !mm.altitudeGeoJSON) return;
      const feats = mm.altitudeGeoJSON.features.filter((f) => f.properties.up_subregion === upId);
      if (feats.length === 0) return;

      feats.forEach((f) => safeFeatureBbox(f));
      const meta = (api && api.landscapeUnits || []).find((u) => u.id === upId);
      const fc = { type: "FeatureCollection", features: feats };
      this.runAnalysis({
        mode: "up",
        upId,
        label: `Unidad de Paisaje: ${meta ? meta.displayName : upId}`,
        features: feats,
        displayFeatures: feats,
        fastBoundary: feats,
        multiPoly: mergeToSingleMultiPolygonFeature(feats),
        bbox: turf.bbox(fc),
        note: ""
      });
    },

    async handleUploadedFile(file) {
      const name = file.name || "archivo";
      const ext = name.split(".").pop().toLowerCase();
      let gj = null;

      try {
        if (ext === "geojson" || ext === "json") {
          gj = JSON.parse(await file.text());
        } else if (ext === "kml") {
          gj = parseKMLToGeoJSON(await file.text());
        } else if (ext === "gpx") {
          gj = parseGPXToGeoJSON(await file.text());
        } else if (ext === "kmz") {
          if (typeof JSZip === "undefined") {
            alert("La librería JSZip no se cargó para abrir archivos KMZ. Convierte a KML o GeoJSON.");
            return;
          }
          const zip = await JSZip.loadAsync(file);
          const kmlName = Object.keys(zip.files).find((k) => k.toLowerCase().endsWith(".kml"));
          if (!kmlName) {
            alert("El archivo KMZ no contiene ningún archivo .kml en su interior.");
            return;
          }
          const kmlText = await zip.files[kmlName].async("string");
          gj = parseKMLToGeoJSON(kmlText);
        } else {
          alert("Formato no soportado. Usa archivos .kml, .kmz, .geojson, .json o .gpx.");
          return;
        }
      } catch (err) {
        console.error(err);
        alert("No se pudo leer el archivo geográfico: " + err.message);
        return;
      }

      const norm = normalizeUploadedGeoJSON(gj);
      if (norm.polygons.length === 0) {
        alert("No se encontraron geometrías válidas dentro del archivo.");
        return;
      }

      const multiPoly = mergeToSingleMultiPolygonFeature(norm.polygons);
      const fc = { type: "FeatureCollection", features: norm.polygons };

      const stSel = document.getElementById("ana-select-state");
      const upSel = document.getElementById("ana-select-up");
      if (stSel) stSel.value = "";
      if (upSel) upSel.value = "";

      this.runAnalysis({
        mode: "custom",
        label: `Archivo cargado: ${name}`,
        features: norm.polygons,
        displayFeatures: norm.polygons,
        fastBoundary: multiPoly,
        multiPoly,
        bbox: turf.bbox(fc),
        note: norm.note
      });
    },

    // ======================================================================
    // MOTOR DE ANÁLISIS TERRITORIAL Y FLORÍSTICO (3 NIVELES DE EVIDENCIA)
    // ======================================================================
    async runAnalysis(selection) {
      await this._ensureAuxiliaryDataLoaded();
      this.currentSelection = selection;

      const bufNote = document.getElementById("ana-buffer-note");
      if (bufNote) {
        if (selection.note) {
          bufNote.textContent = selection.note;
          bufNote.classList.remove("hidden");
        } else {
          bufNote.classList.add("hidden");
        }
      }

      const drawFeats = selection.displayFeatures || selection.features;
      if (this.map && this.map.getSource("ana-selection")) {
        this.map.getSource("ana-selection").setData({
          type: "FeatureCollection",
          features: drawFeats
        });
        if (selection.bbox) {
          this.map.fitBounds(
            [[selection.bbox[0], selection.bbox[1]], [selection.bbox[2], selection.bbox[3]]],
            { padding: 45, maxZoom: 12.5, duration: 550 }
          );
        }
      }

      const api = window.FloraPortalAPI;
      const mm = api && api.mapManager;
      if (!api || !mm || !mm.altitudeGeoJSON) {
        alert("Las capas cartográficas base todavía se están cargando.");
        return;
      }

      // 1. Superficie y perímetro reales
      let totalAreaM2 = 0;
      let totalPerimKm = 0;
      for (const f of drawFeats) {
        try { totalAreaM2 += turf.area(f); } catch (_) {}
        try {
          if (selection.mode === "custom") {
            const line = turf.polygonToLine(f);
            totalPerimKm += turf.length(line, { units: "kilometers" });
          }
        } catch (_) {}
      }
      const totalAreaHa = totalAreaM2 / 10000;
      const totalAreaKm2 = totalAreaM2 / 1e6;

      // 2. Intersección con Altura_UP_estados.geojson (Estados, Unidades de Paisaje y DEM)
      const stateAreas = new Map();
      const upAreas = new Map();
      let demMin = Infinity;
      let demMax = -Infinity;

      if (selection.mode === "state" || selection.mode === "up") {
        let sumAltArea = 0;
        for (const f of selection.features) {
          const p = f.properties || {};
          const a = turf.area(f);
          sumAltArea += a;
          if (p.sigla) stateAreas.set(p.sigla, (stateAreas.get(p.sigla) || 0) + a);
          if (p.up_subregion) {
            const cur = upAreas.get(p.up_subregion) || {
              name: p.up_subregion_short || p.up_subregion,
              region: p.up_region_short || "",
              areaM2: 0
            };
            cur.areaM2 += a;
            upAreas.set(p.up_subregion, cur);
          }
          const aMin = Number(p.alt_min ?? 0);
          const aMaxRaw = Number(p.alt_max ?? 0);
          const aMax = aMaxRaw >= 9999 ? 5000 : aMaxRaw;
          if (!isNaN(aMin) && aMin < demMin) demMin = aMin;
          if (!isNaN(aMax) && aMax > demMax) demMax = aMax;
        }
        if (totalAreaM2 <= 0 && sumAltArea > 0) totalAreaM2 = sumAltArea;
      } else {
        const userPoly = selection.multiPoly;
        const userBbox = selection.bbox;
        for (const f of mm.altitudeGeoJSON.features) {
          const fBbox = safeFeatureBbox(f);
          if (!bboxesOverlap(userBbox, fBbox)) continue;

          const inter = safeIntersect(userPoly, f);
          let hitArea = 0;
          let matched = false;
          if (inter) {
            hitArea = turf.area(inter);
            if (hitArea > 1) matched = true;
          } else if (safeBooleanIntersects(userPoly, f)) {
            matched = true;
          }

          if (!matched) continue;
          const p = f.properties || {};
          if (p.sigla) stateAreas.set(p.sigla, (stateAreas.get(p.sigla) || 0) + hitArea);
          if (p.up_subregion) {
            const cur = upAreas.get(p.up_subregion) || {
              name: p.up_subregion_short || p.up_subregion,
              region: p.up_region_short || "",
              areaM2: 0
            };
            cur.areaM2 += hitArea;
            upAreas.set(p.up_subregion, cur);
          }
          const aMin = Number(p.alt_min ?? 0);
          const aMaxRaw = Number(p.alt_max ?? 0);
          const aMax = aMaxRaw >= 9999 ? 5000 : aMaxRaw;
          if (!isNaN(aMin) && aMin < demMin) demMin = aMin;
          if (!isNaN(aMax) && aMax > demMax) demMax = aMax;
        }
      }

      if (!isFinite(demMin)) demMin = 0;
      if (!isFinite(demMax)) demMax = 5000;

      // Área total real de cada entidad federal (cacheada una sola vez) para medir cobertura estatal >= 98%
      if (!this._stateTotalAreaCache) {
        this._stateTotalAreaCache = new Map();
        for (const f of mm.altitudeGeoJSON.features) {
          const sig = f.properties && f.properties.sigla;
          if (!sig) continue;
          try {
            this._stateTotalAreaCache.set(sig, (this._stateTotalAreaCache.get(sig) || 0) + turf.area(f));
          } catch (_) {}
        }
      }

      const intersectedStates = [...stateAreas.entries()]
        .map(([sig, areaM2]) => {
          const stTotal = this._stateTotalAreaCache.get(sig) || 0;
          const stateCoveragePct =
            selection.mode === "state" && sig === selection.stateSigla
              ? 100
              : stTotal > 0
                ? Math.min(100, (areaM2 / stTotal) * 100)
                : 0;
          return {
            sig,
            nombre: (window.ESTADOS_META && window.ESTADOS_META[sig]?.nombre) || sig,
            areaM2,
            pct: totalAreaM2 > 0 ? Math.min(100, (areaM2 / totalAreaM2) * 100) : 0,
            stateCoveragePct
          };
        })
        .sort((a, b) => b.areaM2 - a.areaM2);

      const intersectedUps = [...upAreas.entries()]
        .map(([id, info]) => ({
          id,
          name: info.name,
          region: info.region,
          areaM2: info.areaM2,
          pct: totalAreaM2 > 0 ? Math.min(100, (info.areaM2 / totalAreaM2) * 100) : 0
        }))
        .sort((a, b) => b.areaM2 - a.areaM2);

      // 3. Intersección con Ecosistemas del Libro Rojo (2010)
      const ecoAreas = new Map();
      if (this.ecoGeoJSON && Array.isArray(this.ecoGeoJSON.features)) {
        const refPoly = selection.multiPoly;
        const refBbox = selection.bbox;
        const allowedSiglas = new Set(intersectedStates.map((s) => s.sig));

        for (const f of this.ecoGeoJSON.features) {
          const p = f.properties || {};
          if (p.id && allowedSiglas.size > 0 && !allowedSiglas.has(p.id) && selection.mode === "state") {
            continue;
          }
          const fBbox = safeFeatureBbox(f);
          if (!bboxesOverlap(refBbox, fBbox)) continue;

          const ecoName = extractEcoName(p);
          if (!ecoName) continue;
          const ecoCat = extractEcoCategory(p);

          let hitArea = 0;
          let matched = false;
          if (selection.mode === "state" && p.id && p.id === selection.stateSigla) {
            matched = true;
            hitArea = turf.area(f);
          } else {
            const inter = safeIntersect(refPoly, f);
            if (inter) {
              hitArea = turf.area(inter);
              if (hitArea > 1) matched = true;
            } else if (safeBooleanIntersects(refPoly, f)) {
              matched = true;
            }
          }

          if (matched) {
            const cur = ecoAreas.get(ecoName) || { name: ecoName, category: ecoCat, areaM2: 0 };
            cur.areaM2 += hitArea;
            if (!cur.category && ecoCat) cur.category = ecoCat;
            ecoAreas.set(ecoName, cur);
          }
        }
      }

      const ecoSum = [...ecoAreas.values()].reduce((acc, v) => acc + v.areaM2, 0);
      const ecoDenom = [...ecoAreas.values()].reduce((s, e) => s + (e.areaM2 || 0), 0) || totalAreaM2;
      const intersectedEcos = [...ecoAreas.values()]
        .map((e) => ({
          ...e,
          pct: ecoDenom > 0 ? Math.min(100, (e.areaM2 / ecoDenom) * 100) : 0
        }))
        .sort((a, b) => b.areaM2 - a.areaM2);

      // 4. NIVEL 1 — Registros GPS confirmados dentro del polígono (con caché por coordenada única)
      const gpsConfirmedMap = new Map();
      const gpsHitFeatures = [];
      let gpsMatchedLocalities = 0;

      if (this.gpsData && Array.isArray(this.gpsData.points)) {
        const polyCheckTarget = selection.fastBoundary || selection.multiPoly;
        const userBbox = selection.bbox;
        const coordHitCache = new Map(); // "lat|lon" -> boolean (ahorra >80% de cálculos PIP)

        const ptsArr = this.gpsData.points;
        for (let i = 0; i < ptsArr.length; i++) {
          const pt = ptsArr[i];
          const lat = pt[1];
          const lon = pt[2];
          if (!pointInBbox(lon, lat, userBbox)) continue;

          const ck = `${lat}|${lon}`;
          let inside = coordHitCache.get(ck);
          if (inside === undefined) {
            inside = safePointInPolygon(lon, lat, polyCheckTarget);
            coordHitCache.set(ck, inside);
          }
          if (!inside) continue;

          const spId = pt[0];
          const srcCode = pt[3] || "G";
          const cnt = pt[4] || 1;
          gpsMatchedLocalities++;

          let entry = gpsConfirmedMap.get(spId);
          if (!entry) {
            entry = { gbif: 0, pterido: 0, total: 0 };
            gpsConfirmedMap.set(spId, entry);
          }
          if (srcCode === "P") entry.pterido += cnt;
          else entry.gbif += cnt;
          entry.total += cnt;

          if (gpsHitFeatures.length < 3500) {
            const spObj = api.speciesById.get(spId);
            if (spObj) {
              gpsHitFeatures.push({
                type: "Feature",
                properties: { spId, name: spObj.name, family: spObj.family, src: srcCode, cnt },
                geometry: { type: "Point", coordinates: [lon, lat] }
              });
            }
          }
        }
      }

      this.map?.getSource("ana-gps-hits")?.setData({
        type: "FeatureCollection",
        features: gpsHitFeatures
      });

      // 5. NIVEL 2 — Toda la bibliografía regional aplicable al área (con motivo explícito)
      const stateSiglaSet = new Set(intersectedStates.map((s) => s.sig));
      const worksWithGeometry = new Set();
      const spatialHitIds = new Set();
      const spatialFullCoverIds = new Set();

      if (mm.regionalZonesGeoJSON && Array.isArray(mm.regionalZonesGeoJSON.features)) {
        const checkPoly = selection.multiPoly;
        const workTotalArea = new Map();
        const workHitArea = new Map();

        for (const rf of mm.regionalZonesGeoJSON.features) {
          const oid = rf?.properties?.id_obra;
          if (!oid) continue;
          worksWithGeometry.add(oid);

          if (rf.geometry.type !== "Point") {
            try {
              workTotalArea.set(oid, (workTotalArea.get(oid) || 0) + turf.area(rf));
            } catch (_) {}
          }

          const rBbox = safeFeatureBbox(rf);
          if (!bboxesOverlap(selection.bbox, rBbox)) continue;

          if (rf.geometry.type === "Point") {
            const c = rf.geometry.coordinates;
            if (safePointInPolygon(c[0], c[1], selection.fastBoundary || checkPoly)) {
              spatialHitIds.add(oid);
              spatialFullCoverIds.add(oid);
            }
          } else {
            const inter = safeIntersect(checkPoly, rf);
            if (inter) {
              const a = turf.area(inter);
              if (a > 1) {
                spatialHitIds.add(oid);
                workHitArea.set(oid, (workHitArea.get(oid) || 0) + a);
              }
            } else if (safeBooleanIntersects(checkPoly, rf)) {
              spatialHitIds.add(oid);
            }
          }
        }

        for (const [oid, totA] of workTotalArea.entries()) {
          if (totA > 0 && ((workHitArea.get(oid) || 0) / totA) >= 0.98) {
            spatialFullCoverIds.add(oid);
          }
        }
      }

      const byName = new Map();
      const byPowoId = new Map();
      for (const sp of api.allSpecies) {
        byName.set(sp.name.toLowerCase(), sp);
        if (sp.powoId) byPowoId.set(sp.powoId, sp);
      }

      const isTaxonomicRevision = (m) => {
        const cat = String(m.categoria || "").toLowerCase();
        const tit = String(m.titulo || "").toLowerCase();
        if (/revisi[oó]n|monograf|taxonom|novedad/.test(cat)) return true;
        if (/^(revisi[oó]n|taxonom[ií]a|la familia|el g[eé]nero|contribuciones al estudio sistem[aá]tico|primer reporte|novedades taxon[oó]micas|notas sobre la naturalizaci[oó]n)/.test(tit)) return true;
        return false;
      };

      const candidateRegWorks = [];
      for (const meta of (this.regionalIndex || [])) {
        const oid = meta.id_obra;
        if (!oid) continue;

        let matchType = null;
        let reason = "";

        if (spatialHitIds.has(oid)) {
          matchType = "spatial";
          reason = "Intersección espacial directa: el polígono o localidad de estudio de esta obra coincide con el área analizada.";
        } else if (!worksWithGeometry.has(oid) && stateSiglaSet.size > 0) {
          const obraStates = Array.isArray(meta.estados) ? meta.estados : [];
          const sharedStates = obraStates.filter((s) => stateSiglaSet.has(s));
          if (sharedStates.length > 0) {
            const oMin = meta.alt_min !== null && meta.alt_min !== undefined && !isNaN(meta.alt_min) ? Number(meta.alt_min) : null;
            const oMax = meta.alt_max !== null && meta.alt_max !== undefined && !isNaN(meta.alt_max) ? Number(meta.alt_max) : null;
            const altOverlap =
              (oMin === null && oMax === null) ||
              ((oMax === null || oMax >= demMin) && (oMin === null || oMin <= demMax));
            if (altOverlap) {
              const stNames = sharedStates.map((s) => (window.ESTADOS_META && window.ESTADOS_META[s]?.nombre) || s).join(", ");
              if (isTaxonomicRevision(meta)) {
                matchType = "revision";
                reason = `Revisión taxonómica de alcance nacional (cita ejemplares en ${stNames}). Desactivada por defecto para no inflar el listado local; actívela si desea consultar este grupo.`;
              } else {
                matchType = "state_alt";
                reason = `Cobertura territorial compatible (obra sin polígono delimitado): cubre ${stNames} en un rango altitudinal compatible con el sitio (${fmt(demMin)}–${demMax >= 4600 ? "4.600+" : fmt(demMax)} m).`;
              }
            }
          }
        }

        if (!matchType) continue;

        const workSpecies = await this._loadRegionalWorkSpecies(meta);
        const mappedSpIds = new Set();
        for (const rs of workSpecies) {
          let sp = null;
          const bid = rs.baseId !== undefined ? rs.baseId : rs.base_id;
          if (bid !== undefined && bid !== null) sp = api.speciesById.get(bid);
          if (!sp && (rs.powoId || rs.powo_id)) sp = byPowoId.get(rs.powoId || rs.powo_id);
          const rname = rs.name || rs.nombre_aceptado || rs.especie;
          if (!sp && rname) sp = byName.get(String(rname).toLowerCase());
          if (!sp) continue;

          // Si es revisión taxonómica nacional, filtrar solo especies compatibles con el área
          if (matchType === "revision") {
            const stOk = sp.states && sp.states.some((s) => stateSiglaSet.has(s));
            if (!stOk) continue;
            const hasMin = sp.altMin !== null && sp.altMin !== undefined;
            const hasMax = sp.altMax !== null && sp.altMax !== undefined;
            if (hasMin || hasMax) {
              const altOk = (!hasMax || sp.altMax >= demMin) && (!hasMin || sp.altMin <= demMax);
              if (!altOk) continue;
            }
          }
          mappedSpIds.add(sp.id);
        }
        if (matchType === "revision" && mappedSpIds.size === 0) continue;

        const shortCit = meta.autores
          ? `${String(meta.autores).split(/[,&;]/)[0].trim()} (${meta.anio || "s/f"})`
          : (meta.titulo || oid);

        candidateRegWorks.push({
          ...meta,
          shortCit,
          matchType,
          reason,
          fullyCovered: spatialFullCoverIds.has(oid),
          matchedCount: mappedSpIds.size,
          speciesIds: [...mappedSpIds]
        });
      }

      // Ordenar primero las intersecciones espaciales directas, luego por número de especies
      const typeRank = { spatial: 0, state_alt: 1, revision: 2 };
      candidateRegWorks.sort((a, b) => {
        const ra = typeRank[a.matchType] ?? 9;
        const rb = typeRank[b.matchType] ?? 9;
        if (ra !== rb) return ra - rb;
        return b.matchedCount - a.matchedCount;
      });

      // 6. NIVEL 3 — Catálogo estatal completo (>= 98%) vs. Flora potencial esperada (cobertura parcial)
      const fullStateSigs = new Set(
        intersectedStates
          .filter((s) => (selection.mode === "state" && s.sig === selection.stateSigla) || (s.stateCoveragePct || 0) >= 98)
          .map((s) => s.sig)
      );
      const catalogSpeciesIds = [];
      const potentialSpeciesIds = [];

      if (stateSiglaSet.size > 0) {
        for (const sp of api.allSpecies) {
          if (sp.bioStatus === 3) continue;
          if (!sp.states || sp.states.length === 0) continue;
          if (!sp.states.some((s) => stateSiglaSet.has(s))) continue;

          const hasMin = sp.altMin !== null && sp.altMin !== undefined;
          const hasMax = sp.altMax !== null && sp.altMax !== undefined;
          let altOk = false;
          if (!hasMin && !hasMax) {
            altOk = this.includeNoAlt;
          } else if (hasMin && hasMax) {
            altOk = sp.altMax >= demMin && sp.altMin <= demMax;
          } else if (hasMax) {
            altOk = sp.altMax >= demMin && sp.altMax <= demMax;
          } else if (hasMin) {
            altOk = sp.altMin >= demMin && sp.altMin <= demMax;
          }

          if (!altOk) continue;

          const inFullState = fullStateSigs.size > 0 && sp.states.some((s) => fullStateSigs.has(s));
          if (inFullState) {
            catalogSpeciesIds.push(sp.id);
          } else {
            potentialSpeciesIds.push(sp.id);
          }
        }
      }

      // Aviso para áreas o cuencas en la Guayana Esequiba
      const bboxCenterLon = selection.bbox ? (selection.bbox[0] + selection.bbox[2]) / 2 : -66;
      const bboxCenterLat = selection.bbox ? (selection.bbox[1] + selection.bbox[3]) / 2 : 7;
      if (intersectedStates.length === 0 && bboxCenterLon > -61.5 && bboxCenterLat >= 0.5 && bboxCenterLat <= 9.0) {
        selection.note = "Los datos florísticos para la Guayana Esequiba se encuentran actualmente en procesamiento.";
      }

      // Desactivar por defecto las revisiones taxonómicas nacionales
      this.disabledRegWorkIds = new Set(
        candidateRegWorks.filter((w) => w.matchType === "revision").map((w) => w.id_obra)
      );
      this.rawAnalysisCache = {
        selection,
        areaHa: totalAreaHa,
        areaKm2: totalAreaKm2,
        perimeterKm: totalPerimKm,
        demMin,
        demMax,
        states: intersectedStates,
        fullStateSigs: [...fullStateSigs],
        ups: intersectedUps,
        ecos: intersectedEcos,
        gpsConfirmedMap,
        gpsHitsCount: gpsMatchedLocalities,
        candidateRegWorks,
        catalogSpeciesIds,
        potentialSpeciesIds
      };

      this._rebuildReportFromSelection();
    },

    _rebuildReportFromSelection() {
      const cache = this.rawAnalysisCache;
      const api = window.FloraPortalAPI;
      if (!cache || !api) return;

      const activeRegWorks = cache.candidateRegWorks.filter((w) => !this.disabledRegWorkIds.has(w.id_obra));
      const speciesRecords = new Map();

      const upsertRecord = (sp, level) => {
        let rec = speciesRecords.get(sp.id);
        if (!rec) {
          rec = { sp, levels: new Set(), gpsInfo: null, regWorks: [], regConfirmed: false };
          speciesRecords.set(sp.id, rec);
        }
        rec.levels.add(level);
        return rec;
      };

      // 1) Confirmadas GPS dentro del polígono
      for (const [spId, info] of cache.gpsConfirmedMap.entries()) {
        const sp = api.speciesById.get(spId);
        if (sp) {
          const rec = upsertRecord(sp, "gps");
          rec.gpsInfo = info;
        }
      }

      // 2) Bibliografía local (obras regionales)
      for (const w of activeRegWorks) {
        for (const spId of w.speciesIds) {
          const sp = api.speciesById.get(spId);
          if (sp) {
            const rec = upsertRecord(sp, "regional");
            if (w.fullyCovered) rec.regConfirmed = true;
            if (!rec.regWorks.includes(w.shortCit)) rec.regWorks.push(w.shortCit);
          }
        }
      }

      // 3) Catálogo estatal completo (>= 98% de un estado o selección directa de estado)
      for (const spId of (cache.catalogSpeciesIds || [])) {
        const sp = api.speciesById.get(spId);
        if (sp) upsertRecord(sp, "catalog");
      }

      // 4) Potenciales (cobertura parcial): restando estrictamente las ya confirmadas por GPS, bibliografía local o catálogo estatal
      for (const spId of cache.potentialSpeciesIds) {
        const existing = speciesRecords.get(spId);
        if (
          existing &&
          (existing.levels.has("gps") || existing.levels.has("regional") || existing.levels.has("catalog"))
        ) {
          continue;
        }
        const sp = api.speciesById.get(spId);
        if (sp) upsertRecord(sp, "potential");
      }

      if (this.tableEvidenceFilter === "catalog" && (cache.catalogSpeciesIds || []).length === 0) {
        this.tableEvidenceFilter = "all";
      }

      const allRecords = [...speciesRecords.values()].sort((a, b) => {
        const rank = (r) =>
          r.levels.has("gps") ? 0 : r.levels.has("regional") ? 1 : r.levels.has("catalog") ? 2 : 3;
        const diff = rank(a) - rank(b);
        if (diff !== 0) return diff;
        return a.sp.name.localeCompare(b.sp.name, "es");
      });

      this.lastReport = {
        selection: cache.selection,
        areaHa: cache.areaHa,
        areaKm2: cache.areaKm2,
        perimeterKm: cache.perimeterKm,
        demMin: cache.demMin,
        demMax: cache.demMax,
        states: cache.states,
        fullStateSigs: cache.fullStateSigs || [],
        ups: cache.ups,
        ecos: cache.ecos,
        regWorks: activeRegWorks,
        allCandidateRegWorks: cache.candidateRegWorks,
        gpsHitsCount: cache.gpsHitsCount,
        records: allRecords
      };

      this._renderReport(this.lastReport);
      this._renderBiblioControlPanel(this.lastReport);
    },

    _renderBiblioControlPanel(rep) {
      const listEl = document.getElementById("ana-biblio-list");
      const sumEl = document.getElementById("ana-biblio-summary");
      if (!listEl || !sumEl) return;

      const allWorks = rep.allCandidateRegWorks || [];
      const activeCount = rep.regWorks.length;

      if (allWorks.length === 0) {
        sumEl.textContent = "No se detectaron inventarios regionales aplicables a esta área en la base compilada.";
        listEl.innerHTML = `<p class="muted-text" style="margin:4px 0 0;">Este diagnóstico utiliza únicamente colectas GPS confirmadas (GBIF / PteridoPortal) y flora potencial estimada por estado y altitud.</p>`;
        return;
      }

      const nSpatial = allWorks.filter((w) => w.matchType === "spatial").length;
      const nState = allWorks.filter((w) => w.matchType === "state_alt").length;
      const nRev = allWorks.filter((w) => w.matchType === "revision").length;
      sumEl.textContent = `${activeCount} de ${allWorks.length} obra(s) activa(s) (${nSpatial} catálogo(s) con intersección directa · ${nState} inventario(s) territorial(es) · ${nRev} revisión(es) taxonómica(s) opcional(es)).`;

      listEl.innerHTML = allWorks.map((w) => {
        const isOn = !this.disabledRegWorkIds.has(w.id_obra);
        const tagCls = w.matchType === "spatial" ? "ana-bib-tag-spatial" : w.matchType === "revision" ? "ana-bib-tag-rev" : "ana-bib-tag-state";
        const tagLbl = w.matchType === "spatial" ? "Catálogo en el área" : w.matchType === "revision" ? "Revisión taxonómica (opcional)" : "Inventario territorial";
        const cite = w.cita_completa || `${w.autores || ""} (${w.anio || "s/f"}). ${w.titulo || w.id_obra}`;

        return `
          <label class="ana-bib-item ${isOn ? "" : "disabled"}">
            <input type="checkbox" class="chk-ana-bib" value="${escHtml(w.id_obra)}" ${isOn ? "checked" : ""} />
            <div class="ana-bib-body">
              <div class="ana-bib-head">
                <span class="ana-bib-title">${escHtml(w.titulo || w.id_obra)} (${fmt(w.matchedCount)} spp.)</span>
                <span class="ana-bib-tag ${tagCls}">${tagLbl}</span>
              </div>
              <div class="ana-bib-reason"><strong>Razón de selección:</strong> ${escHtml(w.reason)}</div>
              <div class="ana-bib-cite">${escHtml(cite)}</div>
            </div>
          </label>
        `;
      }).join("");

      listEl.querySelectorAll(".chk-ana-bib").forEach((chk) => {
        chk.addEventListener("change", (e) => {
          const oid = e.target.value;
          if (e.target.checked) this.disabledRegWorkIds.delete(oid);
          else this.disabledRegWorkIds.add(oid);
          this._rebuildReportFromSelection();
        });
      });
    },

    async _loadRegionalWorkSpecies(meta) {
      if (!meta || !meta.id_obra) return [];
      if (this.regionalWorksCache.has(meta.id_obra)) {
        return this.regionalWorksCache.get(meta.id_obra);
      }
      const oidEnc = encodeURIComponent(meta.id_obra);
      const candidates = [
        `data/regionales/${oidEnc}.json`,
        `data/regionales/obras/${oidEnc}.json`
      ];
      if (meta.archivo) candidates.unshift(`data/regionales/${encodeURI(meta.archivo)}`);

      for (const url of candidates) {
        try {
          const res = await fetch(url);
          if (res.ok) {
            const json = await res.json();
            const list = Array.isArray(json) ? json : (json.species || json.especies || json.registros || []);
            this.regionalWorksCache.set(meta.id_obra, list);
            return list;
          }
        } catch (_) {}
      }
      this.regionalWorksCache.set(meta.id_obra, []);
      return [];
    },

    // ======================================================================
    // RENDERIZADO DEL INFORME, EXPLICACIONES Y GRÁFICOS ECHARTS
    // ======================================================================
    _renderReport(rep) {
      document.getElementById("ana-empty-state")?.classList.add("hidden");
      document.getElementById("ana-report-container")?.classList.remove("hidden");

      const titleEl = document.getElementById("ana-report-title");
      const subEl = document.getElementById("ana-report-subtitle");
      if (titleEl) titleEl.textContent = `Informe Florístico y Territorial — ${rep.selection.label}`;
      if (subEl) {
        subEl.textContent = `Superficie analizada: ${fmt(rep.areaHa, 1)} ha (${fmt(rep.areaKm2, 2)} km²) · Gradiente DEM: ${fmt(rep.demMin)} – ${rep.demMax >= 4600 ? "4.600+" : fmt(rep.demMax)} m s.n.m.`;
      }

      document.getElementById("ana-area-ha").textContent = `${fmt(rep.areaHa, 1)} ha`;
      document.getElementById("ana-area-km2").textContent = `${fmt(rep.areaKm2, 2)} km²`;
      document.getElementById("ana-perimeter-km").textContent =
        rep.perimeterKm > 0 ? `${fmt(rep.perimeterKm, 2)} km` : "Límite oficial";
      document.getElementById("ana-alt-range").textContent =
        `${fmt(rep.demMin)} – ${rep.demMax >= 4600 ? "4.600+" : fmt(rep.demMax)} m`;

      const statesEl = document.getElementById("ana-states-list");
      if (statesEl) {
        statesEl.innerHTML = rep.states.length
          ? rep.states.map((s) => `<span class="ana-chip">${escHtml(s.nombre)} (${s.sig})${s.pct >= 0.1 ? ` · ${fmt(s.pct, 1)}%` : ""}</span>`).join("")
          : `<span class="muted-text">El polígono no intersecta territorio continental/insular de Venezuela.</span>`;
      }

      const upEl = document.getElementById("ana-up-list");
      if (upEl) {
        upEl.innerHTML = rep.ups.length
          ? rep.ups.map((u) => `<span class="ana-chip ana-chip-up">${escHtml(u.name)}${u.region ? ` <small>(${escHtml(u.region)})</small>` : ""}${u.pct >= 0.1 ? ` · ${fmt(u.pct, 1)}%` : ""}</span>`).join("")
          : `<span class="muted-text">Sin unidades de paisaje intersectadas.</span>`;
      }

      const ecoEl = document.getElementById("ana-eco-list");
      if (ecoEl) {
        if (!this.ecoGeoJSON) {
          ecoEl.innerHTML = `<span class="muted-text">Capa de ecosistemas del Libro Rojo (2010) no encontrada en <code>docs/data/</code>.</span>`;
        } else if (rep.ecos.length === 0) {
          ecoEl.innerHTML = `<span class="muted-text">Sin ecosistemas del Libro Rojo (2010) intersectados en esta área.</span>`;
        } else {
          ecoEl.innerHTML = rep.ecos
            .map((e) => {
              const catBadge = e.category ? ` <strong class="ana-eco-cat">[${escHtml(e.category)}]</strong>` : "";
              const pctTxt = e.pct >= 0.1 ? ` · ${fmt(e.pct, 1)}%` : "";
              return `<span class="ana-chip ana-chip-eco">${escHtml(e.name)}${catBadge}${pctTxt}</span>`;
            })
            .join("");
        }
      }

      const regEl = document.getElementById("ana-reg-works-list");
      if (regEl) {
        regEl.innerHTML = rep.regWorks.length
          ? rep.regWorks.map((w) => `<span class="ana-chip ana-chip-reg">${escHtml(w.titulo)} (${fmt(w.matchedCount)} spp.)</span>`).join("")
          : `<span class="muted-text">Ningún inventario local poligonalizado de «Catálogos Regionales» intersecta este sitio.</span>`;
      }

      let nGps = 0, nReg = 0, nCat = 0, nPot = 0, nEnd = 0, nTh = 0, nThLr = 0, nThIu = 0;
      let nGpsEnd = 0, nGpsTh = 0;
      for (const r of rep.records) {
        const isGps = r.levels.has("gps");
        const isReg = r.levels.has("regional");
        const isCat = r.levels.has("catalog");
        const isPot = r.levels.has("potential");
        if (isGps) nGps++;
        if (isReg) nReg++;
        if (isCat) nCat++;
        if (isPot) nPot++;

        const isEnd = r.sp.bioStatus === 0;
        const isTh = r.sp.lrThreatened || r.sp.iuThreatened;
        if (isEnd) nEnd++;
        if (isTh) nTh++;
        if (r.sp.lrThreatened) nThLr++;
        if (r.sp.iuThreatened) nThIu++;
        if (isGps && isEnd) nGpsEnd++;
        if (isGps && isTh) nGpsTh++;
      }

      document.getElementById("ana-kpi-confirmed").textContent = fmt(nGps);
      document.getElementById("ana-kpi-confirmed-sub").textContent = this.gpsData
        ? `${fmt(rep.gpsHitsCount)} localidades GPS (GBIF / PteridoPortal)`
        : "Pendiente generar ocurrencias_gps.json";

      document.getElementById("ana-kpi-regional").textContent = fmt(nReg);
      document.getElementById("ana-kpi-regional-sub").textContent = `${rep.regWorks.length} obra(s) regional(es) en el área`;

      document.getElementById("ana-kpi-potential").textContent = fmt(nPot);
      document.getElementById("ana-kpi-potential-sub").textContent = nCat > 0
        ? `${fmt(nCat)} documentadas en catálogo estatal (≥98%)`
        : `Por estado + altitud (${this.includeNoAlt ? "incluye sin cota" : "solo con cota registrada"})`;

      document.getElementById("ana-kpi-endemic").textContent = fmt(nEnd);
      document.getElementById("ana-kpi-endemic-sub").textContent =
        nGps > 0 ? `${fmt(nGpsEnd)} confirmadas por GPS en el sitio` : "Sobre el conjunto del informe";

      document.getElementById("ana-kpi-threat").textContent = fmt(nTh);
      document.getElementById("ana-kpi-threat-sub").textContent =
        `Libro Rojo (2020): ${fmt(nThLr)} | IUCN: ${fmt(nThIu)}${nGpsTh > 0 ? ` (${nGpsTh} en GPS)` : ""}`;

      this._renderNarrativeSummary(rep, { nGps, nReg, nCat, nPot, nEnd, nTh, nThLr, nThIu });
      this._syncAreaAdaptiveControls(rep);
      this._renderCharts(rep);
      this._renderTableEvidencePills({ total: rep.records.length, nGps, nReg, nCat, nPot });
      this._renderSpeciesTable(rep);
    },

  
  _syncAreaAdaptiveControls(rep) {
    const altBox = document.getElementById("ana-alt-filter-box");
    const minR = document.getElementById("ana-alt-min-range");
    const maxR = document.getElementById("ana-alt-max-range");
    const track = document.getElementById("ana-alt-track");
    const lbl = document.getElementById("ana-alt-filter-label");
    if (altBox && minR && maxR) {
      altBox.classList.remove("hidden");
      const lo = Math.max(0, Math.floor((rep.demMin ?? 0) / 50) * 50);
      const hi = Math.max(lo + 50, Math.ceil((rep.demMax ?? 5000) / 50) * 50);
      minR.min = maxR.min = String(lo);
      minR.max = maxR.max = String(hi);
      if (this._altBoundsKey !== `${rep.id || ""}|${lo}|${hi}`) {
        this._altBoundsKey = `${rep.id || ""}|${lo}|${hi}`;
        this._altFilterMin = lo;
        this._altFilterMax = hi;
      }
      const updateVisual = () => {
        let a = Number(minR.value);
        let b = Number(maxR.value);
        if (a > b) { const t = a; a = b; b = t; }
        if (lbl) lbl.textContent = `${fmt(a)} – ${fmt(b)} m`;
        if (track && hi > lo) {
          track.style.left = `${((a - lo) / (hi - lo)) * 100}%`;
          track.style.right = `${100 - ((b - lo) / (hi - lo)) * 100}%`;
        }
        return [a, b];
      };
      minR.value = String(this._altFilterMin ?? lo);
      maxR.value = String(this._altFilterMax ?? hi);
      updateVisual();
      const applyAlt = () => {
        const [a, b] = updateVisual();
        this._altFilterMin = a;
        this._altFilterMax = b;
        if (rep && Array.isArray(rep.records)) {
          const filtered = rep.records.filter((r) => {
            const spMin = r.sp?.altMin;
            const spMax = r.sp?.altMax;
            if (spMin == null && spMax == null) return Boolean(document.getElementById("chk-ana-include-no-alt")?.checked);
            const sLo = spMin ?? spMax;
            const sHi = spMax ?? spMin;
            return sHi >= a && sLo <= b;
          });
          this._renderSpeciesTable({ ...rep, records: filtered });
        }
      };
      minR.oninput = updateVisual;
      maxR.oninput = updateVisual;
      minR.onchange = applyAlt;
      maxR.onchange = applyAlt;
    }
    const ecoBox = document.getElementById("ana-eco-filter-box");
    const ecoSel = document.getElementById("ana-select-eco");
    if (ecoBox && ecoSel && Array.isArray(rep.ecos)) {
      ecoBox.classList.toggle("hidden", rep.ecos.length === 0);
      const prevVal = ecoSel.value;
      ecoSel.innerHTML = '<option value="">Todas las presentes en el área</option>' +
        rep.ecos.map((e) => `<option value="${escHtml(e.name)}">${escHtml(e.name)} (${fmt(e.pct, 1)}%)</option>`).join("");
      if ([...ecoSel.options].some((o) => o.value === prevVal)) ecoSel.value = prevVal;
      ecoSel.onchange = () => {
        const chosen = ecoSel.value;
        if (!chosen || !rep.records) {
          this._renderSpeciesTable(rep);
          return;
        }
        const stSet = new Set((rep.states || []).map((s) => s.sig));
        const sub = rep.records.filter((r) => (r.sp?.states || []).some((st) => stSet.has(st)));
        this._renderSpeciesTable({ ...rep, records: sub.length ? sub : rep.records });
      };
    }
  },

  _renderNarrativeSummary(rep, counts) {
      const box = document.getElementById("ana-methodology-explain");
      if (!box) return;

      const mainUp = rep.ups[0] ? `<strong>${escHtml(rep.ups[0].name)}</strong> (${fmt(rep.ups[0].pct, 1)}%)` : "sin unidad asignada";
      const mainEco = rep.ecos[0]
        ? `<strong>${escHtml(rep.ecos[0].name)}</strong>${rep.ecos[0].category ? ` [${escHtml(rep.ecos[0].category)}]` : ""}`
        : "sin ecosistema intersectado";

      const gpsText = this.gpsData
        ? `Se identificaron <strong>${fmt(counts.nGps)} especies confirmadas</strong> mediante especímenes georreferenciados de herbario (GBIF y PteridoPortal) cuyas coordenadas caen exactamente dentro del polígono.`
        : `La capa de puntos GPS (<code>ocurrencias_gps.json</code>) todavía no ha sido compilada, por lo que este informe muestra por ahora la evidencia bibliográfica y potencial.`;

      const regText = rep.regWorks.length > 0
        ? `Además, <strong>${rep.regWorks.length} obra(s) de bibliografía regional</strong> intersectan el área y aportan <strong>${fmt(counts.nReg)} especies citadas</strong> localmente.`
        : `No existen inventarios regionales poligonalizados cargados que intersecten exactamente este polígono.`;

      const fullStateSet = new Set(rep.fullStateSigs || []);
      const fullNames = (rep.states || []).filter((s) => fullStateSet.has(s.sig)).map((s) => s.nombre);
      const catClause = fullNames.length
        ? `Al cubrir la totalidad estatal (${fullNames.join(", ")}), <strong>${fmt(counts.nCat)} especies</strong> del <em>Nuevo Catálogo (2008)</em> y fuentes integradas se registran con presencia documentada por <strong>catálogo estatal</strong>. `
        : "";
      const potText = counts.nPot > 0
        ? `${catClause}En cobertura estatal parcial (${rep.states.filter((s) => !fullStateSet.has(s.sig)).map((s) => s.nombre).join(", ") || rep.states.map((s) => s.nombre).join(", ")}), cruzando estado y rango altitudinal (${fmt(rep.demMin)}–${rep.demMax >= 4600 ? "4.600+" : fmt(rep.demMax)} m s.n.m.) y excluyendo estrictamente las especies ya confirmadas por GPS, bibliografía local o catálogo estatal, se contabilizan <strong>${fmt(counts.nPot)} especies potenciales</strong>.`
        : `${catClause}No quedan especies adicionales clasificadas como potenciales fuera de la evidencia ya documentada.`;

      box.innerHTML = `
        <div class="ana-explain-title">Lectura e interpretación de este diagnóstico</div>
        <p>El polígono abarca <strong>${fmt(rep.areaHa, 1)} ha</strong>, dominado fisiográficamente por la unidad de paisaje ${mainUp}${rep.ecos.length ? ` y ${((v) => /intervenid/i.test(v) ? `la cobertura de ${v}` : /cuerpos?\s+de\s+agua/i.test(v) ? `${v}` : `la formación vegetal ${v}`)(mainEco)} (Huber & Oliveira-Miranda, 2010)` : ""}.</p>
        <p>${gpsText} ${regText} ${potText}</p>
        <p class="ana-explain-disclaimer"><strong>Separación estricta de evidencia:</strong> las especies potenciales <em>no</em> equivalen a presencia verificada en campo; indican la flora documentada en los mismos estados y cotas altitudinales que podría ocurrir en el área y sirve como lista de referencia para verificación botánica.</p>
      `;
    },

    _getRecordsForCharts(rep) {
      if (this.chartScope === "gps") return rep.records.filter((r) => r.levels.has("gps"));
      if (this.chartScope === "verified") {
        return rep.records.filter((r) => r.levels.has("gps") || r.levels.has("regional") || r.levels.has("catalog"));
      }
      if (this.chartScope === "potential") return rep.records.filter((r) => r.levels.has("potential"));
      return rep.records;
    },

    _renderCharts(rep) {
      const api = window.FloraPortalAPI;
      const subset = this._getRecordsForCharts(rep);

      const famMap = new Map();
      for (const r of subset) {
        const cur = famMap.get(r.sp.family) || { end: 0, other: 0 };
        if (r.sp.bioStatus === 0) cur.end++;
        else cur.other++;
        famMap.set(r.sp.family, cur);
      }
      const topFam = [...famMap.entries()]
        .map(([fam, v]) => ({ fam, total: v.end + v.other, end: v.end, other: v.other }))
        .sort((a, b) => b.total - a.total)
        .slice(0, 10)
        .reverse();

      const elFam = document.getElementById("ana-chart-families");
      if (elFam) {
        if (!this.charts.families) this.charts.families = echarts.init(elFam);
        this.charts.families.setOption({
          tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
          legend: { bottom: 0, data: ["Endémicas", "Nativas / Introducidas"] },
          grid: { top: 14, left: 118, right: 18, bottom: 38 },
          xAxis: { type: "value" },
          yAxis: { type: "category", data: topFam.map((d) => d.fam), axisLabel: { fontSize: 11 } },
          series: [
            { name: "Endémicas", type: "bar", stack: "s", itemStyle: { color: "#d97706" }, data: topFam.map((d) => d.end) },
            { name: "Nativas / Introducidas", type: "bar", stack: "s", itemStyle: { color: "#2d6a4f" }, data: topFam.map((d) => d.other) }
          ]
        }, true);
      }

      const habMap = new Map();
      for (const r of subset) {
        habMap.set(r.sp.habit, (habMap.get(r.sp.habit) || 0) + 1);
      }
      const habData = [...habMap.entries()]
        .map(([name, value]) => ({ name, value }))
        .sort((a, b) => b.value - a.value);

      const elHab = document.getElementById("ana-chart-habits");
      if (elHab) {
        if (!this.charts.habits) this.charts.habits = echarts.init(elHab);
        this.charts.habits.setOption({
          tooltip: { trigger: "item", formatter: "{b}: {c} ({d}%)" },
          series: [{ type: "pie", radius: ["40%", "68%"], data: habData, label: { fontSize: 11 } }]
        }, true);
      }

      let cGbifGps = 0, cPterGps = 0, cReg = 0, cCatEst = 0, cCat08Pot = 0, cPowo = 0, cGbifEst = 0, cPterEst = 0;
      const fuentes = (api && api.meta && api.meta.fuentes) || [];
      for (const r of rep.records) {
        if (r.gpsInfo) {
          if (r.gpsInfo.gbif > 0) cGbifGps++;
          if (r.gpsInfo.pterido > 0) cPterGps++;
        }
        if (r.levels.has("regional")) cReg++;
        if (r.levels.has("catalog") || r.levels.has("potential")) {
          const srcNames = (r.sp.srcIdxs || []).map((i) => String(fuentes[i] || "").toUpperCase());
          const hasCat08 = srcNames.some((n) => n.includes("CATÁLOGO") || n.includes("CATALOGO") || n.includes("HOKCHE"));
          if (r.levels.has("catalog") && hasCat08) cCatEst++;
          if (r.levels.has("potential") && hasCat08) cCat08Pot++;
          if (srcNames.some((n) => n.includes("WCVP") || n.includes("POWO"))) cPowo++;
          if (srcNames.some((n) => n.includes("GBIF"))) cGbifEst++;
          if (srcNames.some((n) => n.includes("PTERIDO"))) cPterEst++;
        }
      }

      const srcCats = [
        { lbl: "GBIF (GPS en sitio)", val: cGbifGps, color: "#0284c7" },
        { lbl: "PteridoPortal (GPS)", val: cPterGps, color: "#7c3aed" },
        { lbl: "Bibliografía local", val: cReg, color: "#0f766e" },
        ...(cCatEst > 0 ? [{ lbl: "Catálogo 2008 (Estatal)", val: cCatEst, color: "#d97706" }] : []),
        { lbl: "Catálogo 2008 (Pot.)", val: cCat08Pot, color: "#15803d" },
        { lbl: "GBIF Estatal", val: cGbifEst, color: "#65a30d" },
        { lbl: "PteridoPortal Estatal", val: cPterEst, color: "#9333ea" },
        { lbl: "POWO / WCVP", val: cPowo, color: "#64748b" }
      ];

      const elSrc = document.getElementById("ana-chart-sources");
      if (elSrc) {
        if (!this.charts.sources) this.charts.sources = echarts.init(elSrc);
        this.charts.sources.setOption({
          tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
          grid: { top: 14, left: 132, right: 20, bottom: 26 },
          xAxis: { type: "value" },
          yAxis: { type: "category", data: srcCats.map((s) => s.lbl).reverse(), axisLabel: { fontSize: 10.5 } },
          series: [{ type: "bar", data: srcCats.map((s) => ({ value: s.val, itemStyle: { color: s.color } })).reverse() }]
        }, true);
      }

      const catsOrden = ["EX", "EW", "ER", "CR", "EN", "VU", "NT", "LC", "DD"];
      const cLr = Object.fromEntries(catsOrden.map((c) => [c, 0]));
      const cIu = Object.fromEntries(catsOrden.map((c) => [c, 0]));
      for (const r of subset) {
        if (cLr[r.sp.lrCode] !== undefined) cLr[r.sp.lrCode]++;
        if (cIu[r.sp.iuCode] !== undefined) cIu[r.sp.iuCode]++;
      }

      const elCons = document.getElementById("ana-chart-conservation");
      if (elCons) {
        if (!this.charts.conservation) this.charts.conservation = echarts.init(elCons);
        this.charts.conservation.setOption({
          tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
          legend: { bottom: 0, data: ["Libro Rojo VE (2020)", "IUCN Red List"] },
          grid: { top: 16, left: 42, right: 14, bottom: 38 },
          xAxis: { type: "category", data: catsOrden },
          yAxis: { type: "value" },
          series: [
            { name: "Libro Rojo VE (2020)", type: "bar", itemStyle: { color: "#1b4332" }, data: catsOrden.map((c) => cLr[c]) },
            { name: "IUCN Red List", type: "bar", itemStyle: { color: "#b91c1c" }, data: catsOrden.map((c) => cIu[c]) }
          ]
        }, true);
      }

      setTimeout(() => this.resizeCharts(), 60);
    },

    _renderTableEvidencePills(counts) {
      const wrap = document.getElementById("ana-evidence-pills");
      if (!wrap) return;
      const pills = [
        { id: "all", label: `Todas (${fmt(counts.total)})` },
        { id: "gps", label: `Confirmadas GPS (${fmt(counts.nGps)})` },
        { id: "regional", label: `Bibliografía local (${fmt(counts.nReg)})` },
        ...(counts.nCat > 0 ? [{ id: "catalog", label: `Catálogo estatal (${fmt(counts.nCat)})` }] : []),
        { id: "potential", label: `Potenciales (${fmt(counts.nPot)})` }
      ];
      wrap.innerHTML = pills
        .map((p) => `<button type="button" class="ana-pill-btn ${this.tableEvidenceFilter === p.id ? "active" : ""}" data-ev="${p.id}">${p.label}</button>`)
        .join("");
      wrap.querySelectorAll(".ana-pill-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          this.tableEvidenceFilter = btn.dataset.ev;
          this._renderTableEvidencePills(counts);
          if (this.lastReport) this._renderSpeciesTable(this.lastReport);
        });
      });
    },

    _renderSpeciesTable(rep) {
      const api = window.FloraPortalAPI;
      const tbody = document.querySelector("#table-analizador-species tbody");
      const countEl = document.getElementById("ana-table-count");
      if (!tbody) return;

      const q = this.tableSearchQuery;
      const filtered = rep.records.filter((r) => {
        if (this.tableEvidenceFilter !== "all" && !r.levels.has(this.tableEvidenceFilter)) return false;
        if (q) {
          const hay = `${r.sp.family} ${r.sp.name} ${r.sp.habit} ${r.sp.lrCode} ${r.sp.iuCode} ${r.regWorks.join(" ")}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      if (countEl) {
        countEl.textContent = `Mostrando ${fmt(Math.min(filtered.length, 500))} de ${fmt(filtered.length)} especies · Haz clic en una especie para ver su ficha`;
      }

      if (filtered.length === 0) {
        tbody.innerHTML = `<tr><td colspan="7">No hay especies para este criterio de evidencia o búsqueda.</td></tr>`;
        return;
      }

      const rows = filtered.slice(0, 500).map((r) => {
        const sp = r.sp;
        const badges = [];
        if (r.levels.has("gps")) {
          const det = [];
          if (r.gpsInfo?.gbif) det.push(`GBIF: ${r.gpsInfo.gbif}`);
          if (r.gpsInfo?.pterido) det.push(`Pterido: ${r.gpsInfo.pterido}`);
          badges.push(`<span class="ev-badge ev-gps" title="${escHtml(det.join(" · "))}">Confirmada GPS</span>`);
        }
        if (r.levels.has("regional")) {
          const regLbl = r.regConfirmed ? "Biblio. local (confirmada)" : "Biblio. local";
          badges.push(`<span class="ev-badge ev-reg" title="${escHtml(r.regWorks.join("; "))}">${regLbl}</span>`);
        }
        if (r.levels.has("catalog")) {
          badges.push(`<span class="ev-badge ev-cat" title="Presencia documentada en cobertura estatal completa (≥98%)">Catálogo estatal</span>`);
        }
        if (r.levels.has("potential")) {
          badges.push(`<span class="ev-badge ev-pot">Potencial</span>`);
        }

        const srcText = [
          r.gpsInfo?.gbif ? `GBIF GPS (${r.gpsInfo.gbif})` : "",
          r.gpsInfo?.pterido ? `PteridoPortal GPS (${r.gpsInfo.pterido})` : "",
          r.regWorks.length ? r.regWorks.join("; ") : "",
          (r.levels.has("catalog") || r.levels.has("potential")) ? api.getSourceNamesText(sp.srcIdxs) : ""
        ].filter(Boolean).join(" · ");

        const endTag = sp.bioStatus === 0 ? ` <span class="tax-badge tax-badge-syn">Endémica</span>` : "";

        return `
          <tr>
            <td>${badges.join(" ")}</td>
            <td>${escHtml(sp.family)}</td>
            <td>
              <button type="button" class="species-link-btn" data-open-species-id="${sp.id}" title="Abrir ficha completa de ${escHtml(sp.name)}">
                <em>${escHtml(sp.name)}</em>
              </button>${endTag}
            </td>
            <td style="font-size:11.5px;">${escHtml(srcText)}</td>
            <td>${escHtml(api.formatAltitudeShort(sp))}</td>
            <td>LR: <strong>${sp.lrCode}</strong> / IUCN: <strong>${sp.iuCode}</strong></td>
            <td style="white-space:nowrap;">
              <button type="button" class="link-btn" data-open-species-id="${sp.id}">Ficha</button> ·
              <a href="${api.getPowoUrl(sp)}" target="_blank" rel="noopener">POWO</a>
            </td>
          </tr>
        `;
      });

      tbody.innerHTML = rows.join("");
    },

    exportReportCSV() {
      if (!this.lastReport) return;
      const rep = this.lastReport;
      const api = window.FloraPortalAPI;

      const headers = [
        "Area_Analizada", "Superficie_ha", "Rango_DEM_Sitio_m",
        "Unidades_Paisaje", "Ecosistemas_LRE2010",
        "Nivel_Evidencia", "Confirmada_GPS", "Registros_GPS_GBIF", "Registros_GPS_PteridoPortal",
        "Citada_Biblio_Regional", "Obras_Regionales", "Catalogo_Estatal_Completo", "Potencial_Estado_Altitud",
        "Familia", "Especie_Aceptada_POWO", "Estatus_Biogeografico",
        "Forma_de_Vida", "Altitud_Especie_Min_m", "Altitud_Especie_Max_m",
        "Libro_Rojo_Flora_2020", "IUCN_Red_List", "Fuentes_Catalogo", "URL_POWO"
      ];
      const esc = (arr) => arr.map((v) => `"${String(v ?? "").replace(/"/g, '""')}"`).join(",");
      const upSummary = rep.ups.map((u) => `${u.name} (${fmt(u.pct, 1)}%)`).join("; ");
      const ecoSummary = rep.ecos.map((e) => `${e.name}${e.category ? ` [${e.category}]` : ""} (${fmt(e.pct, 1)}%)`).join("; ");
      const demTxt = `${rep.demMin}-${rep.demMax}`;

      const lines = [headers.join(",")];
      for (const r of rep.records) {
        const sp = r.sp;
        const evList = [];
        if (r.levels.has("gps")) evList.push("Confirmada GPS");
        if (r.levels.has("regional")) evList.push(r.regConfirmed ? "Bibliografía local (confirmada)" : "Bibliografía local");
        if (r.levels.has("catalog")) evList.push("Catálogo estatal");
        if (r.levels.has("potential")) evList.push("Potencial");

        lines.push(esc([
          rep.selection.label,
          rep.areaHa.toFixed(2),
          demTxt,
          upSummary,
          ecoSummary,
          evList.join(" | "),
          r.levels.has("gps") ? "Sí" : "No",
          r.gpsInfo?.gbif || 0,
          r.gpsInfo?.pterido || 0,
          r.levels.has("regional") ? "Sí" : "No",
          r.regWorks.join("; "),
          r.levels.has("catalog") ? "Sí" : "No",
          r.levels.has("potential") ? "Sí" : "No",
          sp.family,
          sp.name,
          api.getBiogeoText(sp),
          sp.habit,
          sp.altMin ?? "",
          sp.altMax ?? "",
          sp.lrCode,
          sp.iuCode,
          api.getSourceNamesText(sp.srcIdxs),
          api.getPowoUrl(sp)
        ]));
      }

      const blob = new Blob(["\uFEFF" + lines.join("\n")], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "informe_analisis_area_flora_venezuela.csv";
      a.click();
      URL.revokeObjectURL(url);
    }
  };

  window.AnalizadorModule = AnalizadorModule;
})();