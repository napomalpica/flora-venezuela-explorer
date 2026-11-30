# -*- coding: utf-8 -*-
from pathlib import Path

ROOT = Path(".").resolve()
JS_PATH = ROOT / "docs" / "js" / "analizador.js"
CSS_PATH = ROOT / "docs" / "css" / "style.css"

def patch_css():
    txt = CSS_PATH.read_text(encoding="utf-8")
    if ".ana-bib-tag-rev" not in txt:
        CSS_PATH.write_text(
            txt.rstrip() + "\n.ana-bib-tag-rev { background: #ede9fe; color: #5b21b6; border: 1px solid #c4b5fd; }\n",
            encoding="utf-8",
        )
    print("[OK] CSS listo.")

def patch_js():
    txt = JS_PATH.read_text(encoding="utf-8")
    if "isTaxonomicRevision" in txt:
        print("[OK] JS ya tenía isTaxonomicRevision.")
        return

    old_loop = "      const candidateRegWorks = [];\n      for (const meta of (this.regionalIndex || [])) {"
    new_loop = """      const isTaxonomicRevision = (m) => {
        const cat = String(m.categoria || "").toLowerCase();
        const tit = String(m.titulo || "").toLowerCase();
        if (/revisi[oó]n|monograf|taxonom|novedad/.test(cat)) return true;
        if (/^(revisi[oó]n|taxonom[ií]a|la familia|el g[eé]nero|contribuciones al estudio sistem[aá]tico|primer reporte|novedades taxon[oó]micas|notas sobre la naturalizaci[oó]n)/.test(tit)) return true;
        return false;
      };

      const candidateRegWorks = [];
      for (const meta of (this.regionalIndex || [])) {"""
    assert old_loop in txt, "No se encontró el bucle candidateRegWorks"
    txt = txt.replace(old_loop, new_loop, 1)

    old_state_match = """              matchType = "state_alt";
              const stNames = sharedStates.map((s) => (window.ESTADOS_META && window.ESTADOS_META[s]?.nombre) || s).join(", ");
              reason = `Cobertura territorial compatible (obra sin polígono delimitado): cubre ${stNames} en un rango altitudinal compatible con el sitio (${fmt(demMin)}–${demMax >= 4600 ? "4.600+" : fmt(demMax)} m).`;"""
    new_state_match = """              const stNames = sharedStates.map((s) => (window.ESTADOS_META && window.ESTADOS_META[s]?.nombre) || s).join(", ");
              if (isTaxonomicRevision(meta)) {
                matchType = "revision";
                reason = `Revisión taxonómica de alcance nacional (cita ejemplares en ${stNames}). Desactivada por defecto para no inflar el listado local; actívela si desea consultar este grupo.`;
              } else {
                matchType = "state_alt";
                reason = `Cobertura territorial compatible (obra sin polígono delimitado): cubre ${stNames} en un rango altitudinal compatible con el sitio (${fmt(demMin)}–${demMax >= 4600 ? "4.600+" : fmt(demMax)} m).`;
              }"""
    assert old_state_match in txt, "No se encontró el bloque state_alt"
    txt = txt.replace(old_state_match, new_state_match, 1)

    old_sort = """      candidateRegWorks.sort((a, b) => {
        if (a.matchType !== b.matchType) return a.matchType === "spatial" ? -1 : 1;
        return b.matchedCount - a.matchedCount;
      });"""
    new_sort = """      const typeRank = { spatial: 0, state_alt: 1, revision: 2 };
      candidateRegWorks.sort((a, b) => {
        const ra = typeRank[a.matchType] ?? 9;
        const rb = typeRank[b.matchType] ?? 9;
        if (ra !== rb) return ra - rb;
        return b.matchedCount - a.matchedCount;
      });"""
    assert old_sort in txt, "No se encontró el bloque sort"
    txt = txt.replace(old_sort, new_sort, 1)

    old_reset = "      // Reiniciar obras desactivadas al cambiar de área\n      this.disabledRegWorkIds = new Set();"
    new_reset = (
        "      // Desactivar por defecto las revisiones taxonómicas nacionales\n"
        "      this.disabledRegWorkIds = new Set(\n"
        "        candidateRegWorks.filter((w) => w.matchType === \"revision\").map((w) => w.id_obra)\n"
        "      );"
    )
    if old_reset in txt:
        txt = txt.replace(old_reset, new_reset, 1)

    old_tags = """      const nSpatial = allWorks.filter((w) => w.matchType === "spatial").length;
      const nState = allWorks.length - nSpatial;
      sumEl.textContent = `${activeCount} de ${allWorks.length} obra(s) activa(s) en este informe (${nSpatial} por intersección espacial directa · ${nState} por coincidencia territorial). Desmarca cualquier obra para excluirla del cálculo.`;

      listEl.innerHTML = allWorks.map((w) => {
        const isOn = !this.disabledRegWorkIds.has(w.id_obra);
        const tagCls = w.matchType === "spatial" ? "ana-bib-tag-spatial" : "ana-bib-tag-state";
        const tagLbl = w.matchType === "spatial" ? "Intersección directa" : "Coincidencia territorial";"""
    new_tags = """      const nSpatial = allWorks.filter((w) => w.matchType === "spatial").length;
      const nState = allWorks.filter((w) => w.matchType === "state_alt").length;
      const nRev = allWorks.filter((w) => w.matchType === "revision").length;
      sumEl.textContent = `${activeCount} de ${allWorks.length} obra(s) activa(s) (${nSpatial} catálogo(s) con intersección directa · ${nState} inventario(s) territorial(es) · ${nRev} revisión(es) taxonómica(s) opcional(es)).`;

      listEl.innerHTML = allWorks.map((w) => {
        const isOn = !this.disabledRegWorkIds.has(w.id_obra);
        const tagCls = w.matchType === "spatial" ? "ana-bib-tag-spatial" : w.matchType === "revision" ? "ana-bib-tag-rev" : "ana-bib-tag-state";
        const tagLbl = w.matchType === "spatial" ? "Catálogo en el área" : w.matchType === "revision" ? "Revisión taxonómica (opcional)" : "Inventario territorial";"""
    assert old_tags in txt, "No se encontró el bloque de etiquetas"
    txt = txt.replace(old_tags, new_tags, 1)

    JS_PATH.write_text(txt, encoding="utf-8")
    print("[OK] JS actualizado con clasificación + filtro de revisiones.")

if __name__ == "__main__":
    patch_css()
    patch_js()
