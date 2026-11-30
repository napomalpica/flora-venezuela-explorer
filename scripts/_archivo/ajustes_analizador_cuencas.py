# -*- coding: utf-8 -*-
"""
Aplica 3 ajustes puntuales sin modificar el diseño del portal:
  1. Corrige 'Manapiare' -> 'Maniapure' en docs/data/cuencas_hidrograficas.geojson.
  2. Filtra las revisiones taxonómicas en analizador.js para que solo aporten
     especies compatibles con los estados y altitud del área analizada.
  3. Muestra aviso de datos en procesamiento para cuencas/áreas en la Guayana Esequiba.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CUENCAS_GJ = ROOT / "docs" / "data" / "cuencas_hidrograficas.geojson"
JS_PATH = ROOT / "docs" / "js" / "analizador.js"


def fix_maniapure():
    if not CUENCAS_GJ.exists():
        print(f"[AVISO] No se encontró {CUENCAS_GJ}")
        return
    data = json.loads(CUENCAS_GJ.read_text(encoding="utf-8"))
    changed = 0
    for ft in data.get("features", []):
        props = ft.get("properties") or {}
        for key in ("Nombre", "nombre"):
            val = props.get(key)
            if isinstance(val, str) and "manapiare" in val.lower():
                props[key] = val.replace("Manapiare", "Maniapure").replace("manapiare", "maniapure").replace("MANAPIARE", "MANIAPURE")
                changed += 1
    if changed:
        CUENCAS_GJ.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
        print(f"[OK] {CUENCAS_GJ.name}: corregido Manapiare -> Maniapure ({changed} registro(s)).")
    else:
        print(f"[OK] {CUENCAS_GJ.name}: no se encontraron registros con 'Manapiare' (ya corregido).")


def patch_analizador():
    txt = JS_PATH.read_text(encoding="utf-8")
    modified = False

    # 1. Filtro inteligente por estado + altitud para revisiones taxonómicas
    old_map = """        for (const rs of workSpecies) {
          let sp = null;
          const bid = rs.baseId !== undefined ? rs.baseId : rs.base_id;
          if (bid !== undefined && bid !== null) sp = api.speciesById.get(bid);
          if (!sp && (rs.powoId || rs.powo_id)) sp = byPowoId.get(rs.powoId || rs.powo_id);
          const rname = rs.name || rs.nombre_aceptado || rs.especie;
          if (!sp && rname) sp = byName.get(String(rname).toLowerCase());
          if (sp) mappedSpIds.add(sp.id);
        }"""

    new_map = """        for (const rs of workSpecies) {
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
        if (matchType === "revision" && mappedSpIds.size === 0) continue;"""

    if "Si es revisión taxonómica nacional, filtrar solo especies compatibles" not in txt:
        assert old_map in txt, "No se encontró el bloque de mapeo de especies en analizador.js"
        txt = txt.replace(old_map, new_map, 1)
        modified = True

    # 2. Aviso automático para Guayana Esequiba cuando el área/cuenca cae en ese sector
    esequibo_marker = "Los datos florísticos para la Guayana Esequiba se encuentran actualmente en procesamiento."
    if esequibo_marker not in txt:
        anchor = "      // Reiniciar obras desactivadas al cambiar de área"
        if anchor not in txt:
            anchor = "      // Desactivar por defecto las revisiones taxonómicas nacionales"
        assert anchor in txt, "No se encontró el ancla para el aviso de Guayana Esequiba en analizador.js"

        esequibo_block = """      // Aviso para áreas o cuencas en la Guayana Esequiba
      const bboxCenterLon = selection.bbox ? (selection.bbox[0] + selection.bbox[2]) / 2 : -66;
      const bboxCenterLat = selection.bbox ? (selection.bbox[1] + selection.bbox[3]) / 2 : 7;
      if (intersectedStates.length === 0 && bboxCenterLon > -61.5 && bboxCenterLat >= 0.5 && bboxCenterLat <= 9.0) {
        selection.note = "Los datos florísticos para la Guayana Esequiba se encuentran actualmente en procesamiento.";
      }

""" + anchor
        txt = txt.replace(anchor, esequibo_block, 1)
        modified = True

    if modified:
        JS_PATH.write_text(txt, encoding="utf-8")
        print("[OK] docs/js/analizador.js actualizado.")
    else:
        print("[OK] docs/js/analizador.js ya tenía ambos ajustes aplicados.")


if __name__ == "__main__":
    fix_maniapure()
    patch_analizador()