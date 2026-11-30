# -*- coding: utf-8 -*-
"""
Actualiza la pestaña «Análisis de Área» (docs/index.html, docs/css/style.css y
docs/js/analizador.js) para:
  1. Incluir toda la bibliografía regional aplicable al área analizada
     (intersección espacial directa + obras sin polígono compatibles por estado y altitud).
  2. Mostrar al pie del informe un panel con la lista completa de obras seleccionadas,
     explicando la razón exacta de inclusión de cada una.
  3. Permitir activar/desactivar cada obra con recalculo instantáneo de KPIs,
     gráficos, tabla de especies y CSV.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML_PATH = ROOT / "docs" / "index.html"
CSS_PATH = ROOT / "docs" / "css" / "style.css"
JS_PATH = ROOT / "docs" / "js" / "analizador.js"


def patch_html():
    txt = HTML_PATH.read_text(encoding="utf-8")
    if 'id="ana-biblio-panel"' in txt:
        print("[OK] docs/index.html ya contiene el panel de bibliografía controlable.")
        return

    anchor = (
        '            <div class="table-scroll table-scroll-lg">\n'
        '              <table class="data-table" id="table-analizador-species">'
    )
    assert anchor in txt, "No se encontró table-analizador-species en docs/index.html"

    # Insertar justo después del cierre de la tarjeta de la sección 3 (antes de cerrar #ana-report-container)
    target_end = (
        '              </table>\n'
        '            </div>\n'
        '          </div>\n'
        '        </div>\n'
        '      </section>\n\n'
        '      <footer class="site-footer">'
    )
    bib_block = (
        '              </table>\n'
        '            </div>\n'
        '          </div>\n\n'
        '          <div id="ana-biblio-panel" class="panel-card">\n'
        '            <div class="section-header-row" style="margin-bottom:8px;">\n'
        '              <div>\n'
        '                <h3 style="margin:0;">4. Bibliografía Regional Seleccionada para este Diagnóstico</h3>\n'
        '                <p id="ana-biblio-summary" class="muted-text" style="margin:3px 0 0;"></p>\n'
        '              </div>\n'
        '              <div style="display:flex;gap:6px;flex-wrap:wrap;">\n'
        '                <button type="button" id="btn-ana-bib-all" class="btn-outline-sm">Activar todas</button>\n'
        '                <button type="button" id="btn-ana-bib-none" class="btn-outline-sm">Quitar todas</button>\n'
        '              </div>\n'
        '            </div>\n'
        '            <div id="ana-biblio-list" class="ana-biblio-list"></div>\n'
        '          </div>\n'
        '        </div>\n'
        '      </section>\n\n'
        '      <footer class="site-footer">'
    )
    assert target_end in txt, "No se encontró el cierre de #ana-report-container en docs/index.html"
    txt = txt.replace(target_end, bib_block, 1)
    HTML_PATH.write_text(txt, encoding="utf-8")
    print("[OK] docs/index.html actualizado.")


def patch_css():
    txt = CSS_PATH.read_text(encoding="utf-8")
    if ".ana-biblio-list" in txt:
        print("[OK] docs/css/style.css ya contiene los estilos de bibliografía del analizador.")
        return

    extra_css = """
/* Panel de Bibliografía Regional Controlable en Análisis de Área */
.ana-biblio-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 10px;
}
.ana-bib-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-left: 4px solid #0f766e;
  border-radius: 8px;
  background: #f8faf9;
  transition: opacity 0.15s, background 0.15s;
}
.ana-bib-item.disabled {
  opacity: 0.55;
  background: #f1f5f9;
  border-left-color: #94a3b8;
}
.ana-bib-item input[type="checkbox"] {
  margin-top: 3px;
  accent-color: var(--primary);
  cursor: pointer;
}
.ana-bib-body { flex: 1; min-width: 0; }
.ana-bib-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.ana-bib-title { font-weight: 700; color: var(--primary); font-size: 13px; }
.ana-bib-tag {
  font-size: 10.5px;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 999px;
}
.ana-bib-tag-spatial { background: #ccfbf1; color: #0f766e; border: 1px solid #5eead4; }
.ana-bib-tag-state { background: #fef3c7; color: #92400e; border: 1px solid #fcd34d; }
.ana-bib-reason {
  font-size: 12px;
  color: #334155;
  margin-top: 3px;
}
.ana-bib-cite {
  font-size: 11.5px;
  color: #64748b;
  margin-top: 3px;
}
"""
    CSS_PATH.write_text(txt.rstrip() + "\n" + extra_css, encoding="utf-8")
    print("[OK] docs/css/style.css actualizado.")


def patch_js():
    txt = JS_PATH.read_text(encoding="utf-8")
    if "_rebuildReportFromSelection" in txt:
        print("[OK] docs/js/analizador.js ya contiene la lógica de bibliografía controlable.")
        return

    # 1. Añadir estado disabledRegWorkIds
    txt = txt.replace(
        "    lastReport: null,\n",
        "    lastReport: null,\n    rawAnalysisCache: null,\n    disabledRegWorkIds: new Set(),\n",
        1,
    )

    # 2. Botones Activar todas / Quitar todas en _bindEvents
    old_btn = '      document.getElementById("btn-ana-print-pdf")?.addEventListener("click", () => window.print());'
    new_btn = (
        old_btn + '\n\n'
        '      document.getElementById("btn-ana-bib-all")?.addEventListener("click", () => {\n'
        '        this.disabledRegWorkIds.clear();\n'
        '        if (this.rawAnalysisCache) this._rebuildReportFromSelection();\n'
        '      });\n'
        '      document.getElementById("btn-ana-bib-none")?.addEventListener("click", () => {\n'
        '        if (!this.rawAnalysisCache) return;\n'
        '        for (const w of this.rawAnalysisCache.candidateRegWorks) {\n'
        '          this.disabledRegWorkIds.add(w.id_obra);\n'
        '        }\n'
        '        this._rebuildReportFromSelection();\n'
        '      });'
    )
    assert old_btn in txt, "No se encontró btn-ana-print-pdf en analizador.js"
    txt = txt.replace(old_btn, new_btn, 1)

    # 3. Reemplazar bloques NIVEL 2 y NIVEL 3 en runAnalysis
    start_marker = "      // 5. NIVEL 2 — Inventarios bibliográficos locales que intersectan el área"
    end_marker = "      this._renderReport(this.lastReport);\n    },"
    i_start = txt.find(start_marker)
    i_end = txt.find(end_marker)
    assert i_start != -1 and i_end != -1, "No se encontraron los marcadores de NIVEL 2/3 en analizador.js"

    new_core = """      // 5. NIVEL 2 — Toda la bibliografía regional aplicable al área (con motivo explícito)
      const stateSiglaSet = new Set(intersectedStates.map((s) => s.sig));
      const worksWithGeometry = new Set();
      const spatialHitIds = new Set();

      if (mm.regionalZonesGeoJSON && Array.isArray(mm.regionalZonesGeoJSON.features)) {
        const checkPoly = selection.multiPoly;
        for (const rf of mm.regionalZonesGeoJSON.features) {
          const oid = rf?.properties?.id_obra;
          if (!oid) continue;
          worksWithGeometry.add(oid);
          if (spatialHitIds.has(oid)) continue;
          const rBbox = safeFeatureBbox(rf);
          if (!bboxesOverlap(selection.bbox, rBbox)) continue;

          let hit = false;
          if (rf.geometry.type === "Point") {
            const c = rf.geometry.coordinates;
            hit = safePointInPolygon(c[0], c[1], selection.fastBoundary || checkPoly);
          } else {
            hit = safeBooleanIntersects(checkPoly, rf);
          }
          if (hit) spatialHitIds.add(oid);
        }
      }

      const byName = new Map();
      const byPowoId = new Map();
      for (const sp of api.allSpecies) {
        byName.set(sp.name.toLowerCase(), sp);
        if (sp.powoId) byPowoId.set(sp.powoId, sp);
      }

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
              matchType = "state_alt";
              const stNames = sharedStates.map((s) => (window.ESTADOS_META && window.ESTADOS_META[s]?.nombre) || s).join(", ");
              reason = `Cobertura territorial compatible (obra sin polígono delimitado): cubre ${stNames} en un rango altitudinal compatible con el sitio (${fmt(demMin)}–${demMax >= 4600 ? "4.600+" : fmt(demMax)} m).`;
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
          if (sp) mappedSpIds.add(sp.id);
        }

        const shortCit = meta.autores
          ? `${String(meta.autores).split(/[,&;]/)[0].trim()} (${meta.anio || "s/f"})`
          : (meta.titulo || oid);

        candidateRegWorks.push({
          ...meta,
          shortCit,
          matchType,
          reason,
          matchedCount: mappedSpIds.size,
          speciesIds: [...mappedSpIds]
        });
      }

      // Ordenar primero las intersecciones espaciales directas, luego por número de especies
      candidateRegWorks.sort((a, b) => {
        if (a.matchType !== b.matchType) return a.matchType === "spatial" ? -1 : 1;
        return b.matchedCount - a.matchedCount;
      });

      // 6. NIVEL 3 — Flora potencial esperada (por Estados intersectados + Rango DEM)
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

          if (altOk) potentialSpeciesIds.push(sp.id);
        }
      }

      // Reiniciar obras desactivadas al cambiar de área
      this.disabledRegWorkIds = new Set();
      this.rawAnalysisCache = {
        selection,
        areaHa: totalAreaHa,
        areaKm2: totalAreaKm2,
        perimeterKm: totalPerimKm,
        demMin,
        demMax,
        states: intersectedStates,
        ups: intersectedUps,
        ecos: intersectedEcos,
        gpsConfirmedMap,
        gpsHitsCount: gpsMatchedLocalities,
        candidateRegWorks,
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
          rec = { sp, levels: new Set(), gpsInfo: null, regWorks: [] };
          speciesRecords.set(sp.id, rec);
        }
        rec.levels.add(level);
        return rec;
      };

      for (const [spId, info] of cache.gpsConfirmedMap.entries()) {
        const sp = api.speciesById.get(spId);
        if (sp) {
          const rec = upsertRecord(sp, "gps");
          rec.gpsInfo = info;
        }
      }

      for (const w of activeRegWorks) {
        for (const spId of w.speciesIds) {
          const sp = api.speciesById.get(spId);
          if (sp) {
            const rec = upsertRecord(sp, "regional");
            if (!rec.regWorks.includes(w.shortCit)) rec.regWorks.push(w.shortCit);
          }
        }
      }

      for (const spId of cache.potentialSpeciesIds) {
        const sp = api.speciesById.get(spId);
        if (sp) upsertRecord(sp, "potential");
      }

      const allRecords = [...speciesRecords.values()].sort((a, b) => {
        const rank = (r) => (r.levels.has("gps") ? 0 : r.levels.has("regional") ? 1 : 2);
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
      const nState = allWorks.length - nSpatial;
      sumEl.textContent = `${activeCount} de ${allWorks.length} obra(s) activa(s) en este informe (${nSpatial} por intersección espacial directa · ${nState} por coincidencia territorial). Desmarca cualquier obra para excluirla del cálculo.`;

      listEl.innerHTML = allWorks.map((w) => {
        const isOn = !this.disabledRegWorkIds.has(w.id_obra);
        const tagCls = w.matchType === "spatial" ? "ana-bib-tag-spatial" : "ana-bib-tag-state";
        const tagLbl = w.matchType === "spatial" ? "Intersección directa" : "Coincidencia territorial";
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
    },"""

    txt = txt[:i_start] + new_core + txt[i_end + len(end_marker):]
    JS_PATH.write_text(txt, encoding="utf-8")
    print("[OK] docs/js/analizador.js actualizado.")


if __name__ == "__main__":
    patch_html()
    patch_css()
    patch_js()