# -*- coding: utf-8 -*-
"""
reindexar_ids.py
================
Reindexa un archivo derivado que guarda ids de especie de un flora.json ANTERIOR a los ids
del flora.json actual. Los ids de flora.json cambian cuando entran especies nuevas; este
script traduce id antiguo -> powo_id (o nombre aceptado) en el flora.json con el que se
generó el archivo -> id actual. Lo que no se puede traducir sin ambigüedad se descarta y
se informa. Después sella el archivo con el flora_hash actual.

Archivos admitidos (estructura conocida):
  docs/explorador/data/pdf_citas.json     species: {id: [...]}
  docs/data/ecosistemas_flora.json        speciesEco: [[id, gps, bib], ...]

Uso:
  python scripts/reindexar_ids.py <archivo.json> <flora.json con el que se generó | commit:ruta>
  p. ej.  python scripts/reindexar_ids.py docs/explorador/data/pdf_citas.json b2dfc63:docs/data/flora.json

Es un recurso de reparación: lo correcto es regenerar el archivo con su script
(indexar_pdfs_regionales.py, procesar_ecosistemas.py) cuando se tengan sus fuentes.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from flora_hash import flora_hash, sellar  # noqa: E402

FLORA = ROOT / "docs" / "data" / "flora.json"


def cargar(ref: str):
    if ":" in ref and not Path(ref).exists():
        txt = subprocess.run(["git", "show", ref], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        return json.loads(txt)
    return json.loads(Path(ref).read_text(encoding="utf-8"))


def mapa_ids(vieja, nueva):
    """id antiguo -> id actual, por powo_id y, si falta, por nombre aceptado (únicos)."""
    por_powo, por_nombre = {}, {}
    for a in nueva["species"]:
        if a[19]:
            por_powo.setdefault(str(a[19]), []).append(a[0])
        por_nombre.setdefault(a[3].lower(), []).append(a[0])
    out = {}
    for a in vieja["species"]:
        c = por_powo.get(str(a[19] or "")) or por_nombre.get(a[3].lower()) or []
        if len(c) == 1:
            out[a[0]] = c[0]
    return out


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    path = ROOT / sys.argv[1]
    d = json.loads(path.read_text(encoding="utf-8"))
    nueva = json.loads(FLORA.read_text(encoding="utf-8"))
    m = mapa_ids(cargar(sys.argv[2]), nueva)
    perdidos = 0
    if "speciesEco" in d:
        filas = []
        for sp, g, b in d["speciesEco"]:
            if sp in m:
                filas.append([m[sp], g, b])
            else:
                perdidos += 1
        d["speciesEco"] = sorted(filas)
        total = len(filas) + perdidos
    elif isinstance(d.get("species"), dict):
        nuevo = {}
        for sid, v in d["species"].items():
            if int(sid) in m:
                nuevo[str(m[int(sid)])] = v
            else:
                perdidos += 1
        d["species"] = dict(sorted(nuevo.items(), key=lambda kv: int(kv[0])))
        total = len(nuevo) + perdidos
    else:
        sys.exit("Estructura no reconocida")
    d.setdefault("meta", {})["reindexado"] = (f"ids traducidos desde {sys.argv[2]} al flora.json actual por powo_id/nombre "
                                              f"(scripts/reindexar_ids.py); descartados: {perdidos}")
    sellar(d, flora_hash(nueva))
    path.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{sys.argv[1]}: {total - perdidos:,} especies reindexadas, {perdidos:,} sin equivalente único")


if __name__ == "__main__":
    main()
