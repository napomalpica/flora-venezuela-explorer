/* ==========================================================================
   Módulo «Exposición y Explorador de Catálogos Regionales» (v4)
   - Expone cada catálogo regional con su introducción real (extraída del PDF o
     metadatos propios), cita APA 7.ª ed., mapa del área de levantamiento y tabla
     de especies clicables hacia el Dossier Taxonómico.
   - Mantiene la integración opcional con «Otra bibliografía» en el catálogo principal.
   ========================================================================== */

(function () {
  function esc(s) {
    return String(s ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function fmt(n) {
    return Number(n || 0).toLocaleString("es-ES");
  }

  const RegionalesModule = {
    obras: [],
    cacheById: new Map(),
    summedIds: new Set(),
    selectedId: null,
    detailFilter: "all",
    detailSearch: "",
    basemapKey: "esri-satellite-labels",
    initialized: false,

    async init() {
      if (this.initialized) return;
      this.initialized = true;
      try {
        const resp = await fetch("data/regionales_index.json");
        if (!resp.ok) return;
        const json = await resp.json();
        const list = Array.isArray(json) ? json : (json.obras || json.catalogos || []);
        this.obras = list.sort((a, b) => Number(b.anio || 0) - Number(a.anio || 0));
        this._populateFilters();
        this._bindEvents();
        this._renderSidebarChecklist();
        this._renderObrasList();
        if (this.obras.length > 0) {
          this.selectObra(this.obras[0].id_obra, { skipMap: true });
        }
      } catch (err) {
        console.error("Error cargando regionales_index.json:", err);
      }
    },

    onTabShown() {
      const mm = window.FloraPortalAPI && window.FloraPortalAPI.mapManager;
      const sel = this.obras.find((o) => o.id_obra === this.selectedId) || this.obras[0];
      if (sel) {
        this._renderMapForObra(sel);
      }
      if (mm && mm.regionalMap) {
        setTimeout(() => mm.regionalMap.resize(), 80);
      }
    },

    async loadWork(idObra) {
      if (this.cacheById.has(idObra)) return this.cacheById.get(idObra);
      const resp = await fetch(`data/regionales/${encodeURIComponent(idObra)}.json`);
      if (!resp.ok) throw new Error(`No se pudo cargar data/regionales/${idObra}.json`);
      const data = await resp.json();
      const species = Array.isArray(data) ? data : (data.species || data.especies || []);
      const meta = this.obras.find((o) => o.id_obra === idObra) || data.meta || {};
      const obj = { meta, species };
      this.cacheById.set(idObra, obj);
      return obj;
    },

    clearAll(opts = {}) {
      this.summedIds.clear();
      this._renderSidebarChecklist();
      this._renderObrasList();
      this._updateSumBanner();
      if (!opts.skipSync) this._syncWithMainCatalog();
    },

    _populateFilters() {
      const stSel = document.getElementById("reg-filter-state");
      if (stSel && window.ESTADOS_META) {
        const sorted = Object.entries(window.ESTADOS_META).sort((a, b) =>
          a[1].nombre.localeCompare(b[1].nombre, "es")
        );
        stSel.innerHTML =
          `<option value="">Todos los estados</option>` +
          sorted.map(([sig, m]) => `<option value="${sig}">${esc(m.nombre)} (${sig})</option>`).join("");
      }

      const catSel = document.getElementById("reg-filter-cat");
      if (catSel) {
        const cats = [...new Set(this.obras.map((o) => o.categoria).filter(Boolean))].sort();
        catSel.innerHTML =
          `<option value="">Todas las categorías</option>` +
          cats.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("");
      }
    },

    _bindEvents() {
      document.getElementById("reg-filter-state")?.addEventListener("change", () => this._renderObrasList());
      document.getElementById("reg-filter-cat")?.addEventListener("change", () => this._renderObrasList());
      document.getElementById("reg-filter-search")?.addEventListener("input", () => this._renderObrasList());

      document.getElementById("reg-map-basemap")?.addEventListener("change", (e) => {
        this.basemapKey = e.target.value;
        const sel = this.obras.find((o) => o.id_obra === this.selectedId);
        if (sel) this._renderMapForObra(sel);
      });

      document.getElementById("btn-reg-clear-sum")?.addEventListener("click", () => this.clearAll());

      document.getElementById("reg-species-search")?.addEventListener("input", (e) => {
        this.detailSearch = e.target.value.trim().toLowerCase();
        this._renderSelectedTable();
      });

      document.getElementById("btn-reg-export-csv")?.addEventListener("click", () => this._exportSelectedCSV());

      // Sidebar «Otra bibliografía»
      document.getElementById("other-bib-search")?.addEventListener("input", () => this._renderSidebarChecklist());
      document.getElementById("btn-other-bib-all")?.addEventListener("click", () => {
        this.obras.forEach((o) => this.summedIds.add(o.id_obra));
        this._renderSidebarChecklist();
        this._renderObrasList();
        this._syncWithMainCatalog();
      });
      document.getElementById("btn-other-bib-none")?.addEventListener("click", () => this.clearAll());
    },

    _renderSidebarChecklist() {
      const container = document.getElementById("other-bib-checklist");
      const badge = document.getElementById("other-bib-badge");
      const countLbl = document.getElementById("other-bib-count-label");
      const q = (document.getElementById("other-bib-search")?.value || "").trim().toLowerCase();

      if (badge) {
        badge.textContent = `${this.summedIds.size} activas`;
        badge.classList.toggle("active", this.summedIds.size > 0);
      }
      if (countLbl) {
        countLbl.textContent = `${this.summedIds.size} de ${this.obras.length} obras activas`;
      }
      if (!container) return;

      const filtered = this.obras.filter((o) => {
        if (!q) return true;
        const hay = `${o.titulo} ${o.autores} ${o.anio} ${(o.estados || []).join(" ")} ${o.area_geografica || ""}`.toLowerCase();
        return hay.includes(q);
      });

      container.innerHTML = filtered.map((o) => {
        const chk = this.summedIds.has(o.id_obra) ? "checked" : "";
        const nSpp = o.n_especies || o.total_especies || o.especies_powo || 0;
        return `
          <label class="other-bib-item">
            <input type="checkbox" class="chk-other-bib" value="${esc(o.id_obra)}" ${chk} />
            <span>
              <strong>${esc(o.titulo)}</strong>
              <span class="other-bib-meta">${esc(o.autores || "")} (${esc(o.anio || "s/f")}) · ${fmt(nSpp)} spp. · ${(o.estados || []).join(", ")}</span>
            </span>
          </label>
        `;
      }).join("");

      container.querySelectorAll(".chk-other-bib").forEach((el) => {
        el.addEventListener("change", (e) => {
          const oid = e.target.value;
          if (e.target.checked) this.summedIds.add(oid);
          else this.summedIds.delete(oid);
          this._renderSidebarChecklist();
          this._renderObrasList();
          this._syncWithMainCatalog();
        });
      });
    },

    async _syncWithMainCatalog() {
      const stEl = document.getElementById("other-bib-status");
      if (stEl) stEl.classList.remove("hidden");
      this._updateSumBanner();

      try {
        const works = [];
        for (const oid of this.summedIds) {
          works.push(await this.loadWork(oid));
        }
        if (window.FloraPortalAPI && typeof window.FloraPortalAPI.applyRegionalMerge === "function") {
          window.FloraPortalAPI.applyRegionalMerge(works);
        }
      } catch (err) {
        console.error(err);
      } finally {
        if (stEl) stEl.classList.add("hidden");
      }
    },

    _updateSumBanner() {
      const b = document.getElementById("reg-active-sum-badge");
      const btn = document.getElementById("btn-reg-clear-sum");
      if (!b) return;
      if (this.summedIds.size === 0) {
        b.innerHTML = "0 catálogos sumados al catálogo principal (catálogo base intacto)";
        btn?.classList.add("hidden");
      } else {
        b.innerHTML = `<span class="reg-sum-on">${this.summedIds.size} catálogo(s) regional(es) sumado(s) al catálogo principal</span>`;
        btn?.classList.remove("hidden");
      }
      this._renderBaseExplainer();
    },

    _renderBaseExplainer() {
      const pillsWrap = document.getElementById("reg-detail-pills");
      if (!pillsWrap) return;

      let box = document.getElementById("reg-base-explainer");
      if (!box) {
        box = document.createElement("details");
        box.id = "reg-base-explainer";
        box.className = "reg-base-explainer";
        pillsWrap.parentNode.insertBefore(box, pillsWrap);
      }

      const activeTitles = [...this.summedIds]
        .map((id) => {
          const o = this.obras.find((x) => x.id_obra === id);
          return o ? `${o.titulo} (${o.anio || "s/f"})` : id;
        });

      const extraHtml = activeTitles.length > 0
        ? `<p style="margin:6px 0 0;"><strong>Obras regionales sumadas actualmente en «Otra bibliografía» (${activeTitles.length}):</strong> ${esc(activeTitles.join("; "))}.</p>`
        : "";

      const summaryLabel = activeTitles.length > 0
        ? `¿Qué incluyen las bases generales? (+${activeTitles.length} obra(s) regional(es) activa(s))`
        : "¿Qué incluyen las bases generales?";

      box.innerHTML = `
        <summary>
          <span>${esc(summaryLabel)}</span>
          <span aria-hidden="true">▾</span>
        </summary>
        <div class="reg-base-explainer-body">
          <p style="margin:0;">
            La lista base del portal reúne el <em>Nuevo Catálogo de la Flora Vascular de Venezuela</em> (Hokche et al., 2008),
            la base de pteridófitos (PteridoPortal, 2026) y los registros de ocurrencia de GBIF (2026), con los nombres científicos
            estandarizados según WCVP / POWO (Govaerts, 2026).
          </p>
          <p style="margin:6px 0 0;">
            Las especies marcadas como <strong>«No citada en base»</strong> tienen nombre válido en POWO, pero no figuraban en esas
            fuentes generales; provienen de esta obra regional.
          </p>
          ${extraHtml}
        </div>
      `;
    },

    _renderObrasList() {
      const st = document.getElementById("reg-filter-state")?.value || "";
      const cat = document.getElementById("reg-filter-cat")?.value || "";
      const q = (document.getElementById("reg-filter-search")?.value || "").trim().toLowerCase();

      const filtered = this.obras.filter((o) => {
        if (st && !(o.estados || []).includes(st)) return false;
        if (cat && o.categoria !== cat) return false;
        if (q) {
          const hay = `${o.titulo} ${o.autores} ${o.anio} ${o.area_geografica || ""} ${(o.estados || []).join(" ")}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      const cntEl = document.getElementById("reg-list-count");
      if (cntEl) cntEl.textContent = `${filtered.length} de ${this.obras.length} obras`;

      const listEl = document.getElementById("reg-obras-list");
      if (!listEl) return;

      listEl.innerHTML = filtered.map((o) => {
        const isSel = o.id_obra === this.selectedId;
        const isSum = this.summedIds.has(o.id_obra);
        const nSpp = o.n_especies || o.total_especies || o.especies_powo || 0;
        const nNew = o.nuevas_para_portal || o.n_nuevas || 0;
        const nSt = o.aportan_estado || o.n_aportan_estado || 0;

        return `
          <article class="reg-obra-card ${isSel ? "selected" : ""} ${isSum ? "summed" : ""}" data-oid="${esc(o.id_obra)}">
            <div class="reg-card-top">
              <span class="reg-cat-pill">${esc(o.categoria || "Inventario regional")}</span>
              <span class="reg-year">${esc(o.anio || "s/f")}</span>
            </div>
            <h4 class="reg-card-title">${esc(o.titulo)}</h4>
            <div class="reg-card-authors">${esc(o.autores || "")}</div>
            <div class="reg-card-meta">
              ${(o.estados || []).map((s) => `<span class="reg-state-tag">${esc(s)}</span>`).join("")}
              ${o.tiene_poligono ? `<span class="reg-geo-pill">Área mapeada</span>` : ""}
            </div>
            <div class="reg-card-stats">
              <strong>${fmt(nSpp)}</strong> spp. POWO
              ${nNew ? ` · <span class="reg-stat-new">+${fmt(nNew)} nuevas</span>` : ""}
              ${nSt ? ` · <span class="reg-stat-st">+${fmt(nSt)} estado</span>` : ""}
            </div>
            <div class="reg-card-actions">
              <label class="reg-sum-toggle" onclick="event.stopPropagation()">
                <input type="checkbox" class="chk-reg-sum" value="${esc(o.id_obra)}" ${isSum ? "checked" : ""} />
                <span>Sumar al catálogo</span>
              </label>
              <span class="link-btn">Ver exposición →</span>
            </div>
          </article>
        `;
      }).join("");

      listEl.querySelectorAll(".reg-obra-card").forEach((card) => {
        card.addEventListener("click", () => this.selectObra(card.dataset.oid));
      });
      listEl.querySelectorAll(".chk-reg-sum").forEach((chk) => {
        chk.addEventListener("change", (e) => {
          const oid = e.target.value;
          if (e.target.checked) this.summedIds.add(oid);
          else this.summedIds.delete(oid);
          this._renderSidebarChecklist();
          this._renderObrasList();
          this._syncWithMainCatalog();
        });
      });
    },

    async selectObra(idObra, opts = {}) {
      this.selectedId = idObra;
      this.detailFilter = "all";
      this._renderObrasList();

      const obra = this.obras.find((o) => o.id_obra === idObra);
      if (!obra) return;

      this._renderSelectedInfoCard(obra);
      if (!opts.skipMap) this._renderMapForObra(obra);

      try {
        await this.loadWork(idObra);
        document.getElementById("reg-detail-panel")?.classList.remove("hidden");
        this._renderSelectedTable();
      } catch (err) {
        console.error(err);
      }
    },

    _renderSelectedInfoCard(o) {
      const box = document.getElementById("reg-selected-info");
      if (!box) return;

      const statesTxt = (o.estados || [])
        .map((s) => (window.ESTADOS_META && window.ESTADOS_META[s] ? `${window.ESTADOS_META[s].nombre} (${s})` : s))
        .join(", ");
      const altTxt =
        o.alt_min !== null && o.alt_min !== undefined && o.alt_max !== null && o.alt_max !== undefined
          ? `${fmt(o.alt_min)} – ${fmt(o.alt_max)} m s.n.m.`
          : "No especificado en la obra";
      const intro = o.resumen_obra || `Levantamiento florístico en ${o.area_geografica || statesTxt || "Venezuela"}.`;
      const cite = o.cita_completa || `${o.autores || ""} (${o.anio || "s/f"}). ${o.titulo || o.id_obra}.`;
      const geoMsg = o.tiene_poligono
        ? "Área delimitada mediante polígono/localidad geográfica exacta del levantamiento."
        : "Representación cartográfica por entidad(es) federal(es) donde se efectuó el estudio.";

      box.innerHTML = `
        <div class="reg-expo-card">
          <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:4px;">
            <span class="reg-cat-pill">${esc(o.categoria || "Catálogo regional")}</span>
            <span class="muted-text">${esc(o.anio || "s/f")}</span>
          </div>
          <h4 class="reg-expo-title">${esc(o.titulo)}</h4>
          <div class="muted-text" style="margin-bottom:6px;">
            <strong>Área de levantamiento:</strong> ${esc(o.area_geografica || statesTxt || "Venezuela")} ·
            <strong>Entidades:</strong> ${esc(statesTxt || "—")} ·
            <strong>Altitud:</strong> ${altTxt}
          </div>
          <p class="reg-expo-intro">${esc(intro)}</p>
          <div class="reg-geo-hint">${geoMsg}</div>
          <div class="reg-expo-cite"><strong>Cita bibliográfica (APA):</strong> ${esc(cite)}</div>
        </div>
      `;
    },

    _renderMapForObra(obra) {
      const mm = window.FloraPortalAPI && window.FloraPortalAPI.mapManager;
      if (!mm) return;
      mm.renderRegionalCatalogMap(
        "regional-map",
        this.obras,
        obra,
        (clickedId) => this.selectObra(clickedId),
        this.basemapKey
      );
    },

    _renderSelectedTable() {
      // Id actual de la especie de la obra: el «baseId» guardado al compilar puede estar desfasado
      // si flora.json ganó especies después; se resuelve por powoId y nombre (como app.js).
      const api0 = window.FloraPortalAPI;
      if (!this._idx && api0 && api0.allSpecies?.length) {
        this._idx = { powo: new Map(), name: new Map() };
        for (const sp of api0.allSpecies) {
          if (sp.powoId) this._idx.powo.set(String(sp.powoId), sp.id);
          this._idx.name.set(String(sp.name || "").toLowerCase(), sp.id);
        }
      }
      const idx = this._idx;
      const resolverEspecie = (s) => {
        if (!idx) return null;
        const id = (s.powoId && idx.powo.get(String(s.powoId))) ?? idx.name.get(String(s.name || "").toLowerCase());
        return id === undefined ? null : id;
      };
      const work = this.cacheById.get(this.selectedId);
      if (!work) return;
      const { meta, species } = work;

      const titleEl = document.getElementById("reg-detail-title");
      if (titleEl) titleEl.textContent = `Especies registradas en «${meta.titulo || meta.id_obra}» (${fmt(species.length)})`;

      this._renderBaseExplainer();
      const nNew = species.filter((s) => s.baseId === null || s.baseId === undefined).length;

      const pillsWrap = document.getElementById("reg-detail-pills");
      if (pillsWrap) {
        const pills = [
          { id: "all", lbl: `Todas (${fmt(species.length)})` },
          { id: "new", lbl: `No citadas en bases generales (${fmt(nNew)})` },
        ];
        pillsWrap.innerHTML = pills
          .map((p) => `<button type="button" class="ana-pill-btn ${this.detailFilter === p.id ? "active" : ""}" data-f="${p.id}">${p.lbl}</button>`)
          .join("");
        pillsWrap.querySelectorAll(".ana-pill-btn").forEach((b) => {
          b.addEventListener("click", () => {
            this.detailFilter = b.dataset.f;
            this._renderSelectedTable();
          });
        });
      }

      const q = this.detailSearch;
      const rows = species.filter((s) => {
        if (this.detailFilter === "new" && s.baseId !== null && s.baseId !== undefined) return false;
        if (this.detailFilter === "state" && !s.aportaEstado) return false;
        if (q) {
          const orig = Array.isArray(s.origNames) ? s.origNames.join(" ") : (s.origName || "");
          const hay = `${s.family || ""} ${s.name || ""} ${orig} ${s.notas || ""}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      const tbody = document.querySelector("#table-regional-species tbody");
      if (!tbody) return;
      if (rows.length === 0) {
        tbody.innerHTML = `<tr><td colspan="8">No hay especies que coincidan con este filtro.</td></tr>`;
        return;
      }

      const api = window.FloraPortalAPI;
      tbody.innerHTML = rows.slice(0, 600).map((s) => {
        const orig = Array.isArray(s.origNames) ? s.origNames.join("; ") : (s.origName || s.name || "");
        const alt =
          s.altMin !== null && s.altMin !== undefined && s.altMax !== null && s.altMax !== undefined
            ? `${fmt(s.altMin)}–${fmt(s.altMax)}`
            : s.altMin !== null && s.altMin !== undefined
              ? `≥ ${fmt(s.altMin)}`
              : s.altMax !== null && s.altMax !== undefined
                ? `≤ ${fmt(s.altMax)}`
                : "—";
        const aporte =
          s.baseId === null || s.baseId === undefined
            ? `<span class="reg-badge-new" title="Nombre válido en POWO (Govaerts, 2026), no registrado en las bases generales del portal; proviene de esta obra regional.">No citada en base</span>`
            : `<span class="muted-text">En bases generales</span>`;
        const spId = resolverEspecie(s);
        const nameCell =
          spId !== null
            ? `<button type="button" class="species-link-btn" data-open-species-id="${spId}"><em>${esc(s.name)}</em></button>`
            : `<em>${esc(s.name)}</em>`;
        const powoUrl = api ? api.getPowoUrl({ name: s.name, powoId: s.powoId }) : "#";

        return `
          <tr>
            <td>${esc(s.family || "—")}</td>
            <td>${nameCell}</td>
            <td><em>${esc(orig)}</em></td>
            <td>${esc((s.states || []).join(" "))}</td>
            <td>${alt}</td>
            <td>${aporte}</td>
            <td style="font-size:11.5px;">${esc(s.notas || "")}</td>
            <td><a href="${powoUrl}" target="_blank" rel="noopener">POWO</a></td>
          </tr>
        `;
      }).join("");
    },

    _exportSelectedCSV() {
      const work = this.cacheById.get(this.selectedId);
      if (!work) return;
      const { meta, species } = work;
      const escCsv = (arr) => arr.map((v) => `"${String(v ?? "").replace(/"/g, '""')}"`).join(",");
      const lines = ["Familia,Especie_Aceptada_POWO,Nombre_en_Obra,Estados,Altitud_Min,Altitud_Max,Notas,Cita_Obra"];
      for (const s of species) {
        const orig = Array.isArray(s.origNames) ? s.origNames.join("; ") : (s.origName || "");
        lines.push(escCsv([
          s.family, s.name, orig, (s.states || []).join(" "), s.altMin ?? "", s.altMax ?? "", s.notas || "", meta.cita_completa || meta.titulo
        ]));
      }
      const blob = new Blob(["\uFEFF" + lines.join("\n")], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${meta.id_obra || "catalogo_regional"}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    }
  };

  window.RegionalesModule = RegionalesModule;
})();
