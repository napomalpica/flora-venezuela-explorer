# -*- coding: utf-8 -*-
"""
Aclara en Catálogos Regionales (docs/js/regionales.js y docs/css/style.css):
  - Elimina 'Aportan nuevo estado' / 'Nuevo estado'.
  - Reemplaza 'Nueva especie' por 'No citada en base' y 'Confirmada' por 'En bases generales'.
  - Añade un desplegable clicable con las citas de las bases generales que se adapta
    automáticamente si el usuario activa obras en 'Otra bibliografía'.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG_JS = ROOT / "docs" / "js" / "regionales.js"
CSS_PATH = ROOT / "docs" / "css" / "style.css"


def patch_css():
    txt = CSS_PATH.read_text(encoding="utf-8")
    if ".reg-base-explainer" in txt:
        print("[OK] docs/css/style.css ya tiene .reg-base-explainer.")
        return

    extra = """
/* Desplegable explicativo de bases generales en Catálogos Regionales */
.reg-base-explainer {
  margin: 8px 0 10px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  background: #f8fafc;
  font-size: 12.5px;
  color: #334155;
}
.reg-base-explainer > summary {
  cursor: pointer;
  padding: 7px 11px;
  font-weight: 600;
  color: var(--primary);
  list-style: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.reg-base-explainer > summary::-webkit-details-marker { display: none; }
.reg-base-explainer-body {
  padding: 0 12px 10px;
  line-height: 1.55;
  border-top: 1px solid #e2e8f0;
  padding-top: 8px;
}
"""
    CSS_PATH.write_text(txt.rstrip() + "\n" + extra, encoding="utf-8")
    print("[OK] docs/css/style.css actualizado.")


def patch_js():
    txt = REG_JS.read_text(encoding="utf-8")
    if "_renderBaseExplainer" in txt:
        print("[OK] docs/js/regionales.js ya tiene la explicación de bases generales.")
        return

    # 1. Actualizar _updateSumBanner para refrescar también el texto del desplegable
    old_banner = """      } else {
        b.innerHTML = `<span class="reg-sum-on">${this.summedIds.size} catálogo(s) regional(es) sumado(s) al catálogo principal</span>`;
        btn?.classList.remove("hidden");
      }
    },"""
    new_banner = """      } else {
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
    },"""
    assert old_banner in txt, "No se encontró _updateSumBanner en docs/js/regionales.js"
    txt = txt.replace(old_banner, new_banner, 1)

    # 2. Simplificar pills (quitar 'Aportan nuevo estado') y llamar a _renderBaseExplainer()
    old_pills = """      const nNew = species.filter((s) => s.baseId === null || s.baseId === undefined).length;
      const nSt = species.filter((s) => s.aportaEstado).length;

      const pillsWrap = document.getElementById("reg-detail-pills");
      if (pillsWrap) {
        const pills = [
          { id: "all", lbl: `Todas (${fmt(species.length)})` },
          { id: "new", lbl: `Nuevas para el portal (${fmt(nNew)})` },
          { id: "state", lbl: `Aportan nuevo estado (${fmt(nSt)})` },
        ];"""
    new_pills = """      this._renderBaseExplainer();
      const nNew = species.filter((s) => s.baseId === null || s.baseId === undefined).length;

      const pillsWrap = document.getElementById("reg-detail-pills");
      if (pillsWrap) {
        const pills = [
          { id: "all", lbl: `Todas (${fmt(species.length)})` },
          { id: "new", lbl: `No citadas en bases generales (${fmt(nNew)})` },
        ];"""
    assert old_pills in txt, "No se encontró el bloque de pills en docs/js/regionales.js"
    txt = txt.replace(old_pills, new_pills, 1)

    # 3. Cambiar etiquetas de la columna 'Aporte al Portal'
    old_aporte = """        const aporte =
          s.baseId === null || s.baseId === undefined
            ? `<span class="reg-badge-new">Nueva especie</span>`
            : s.aportaEstado
              ? `<span class="reg-badge-st">Nuevo estado</span>`
              : `<span class="muted-text">Confirmada</span>`;"""
    new_aporte = """        const aporte =
          s.baseId === null || s.baseId === undefined
            ? `<span class="reg-badge-new" title="Nombre válido en POWO (Govaerts, 2026), no registrado en las bases generales del portal; proviene de esta obra regional.">No citada en base</span>`
            : `<span class="muted-text">En bases generales</span>`;"""
    assert old_aporte in txt, "No se encontró el bloque de aporte en docs/js/regionales.js"
    txt = txt.replace(old_aporte, new_aporte, 1)

    REG_JS.write_text(txt, encoding="utf-8")
    print("[OK] docs/js/regionales.js actualizado.")


if __name__ == "__main__":
    patch_css()
    patch_js()