# -*- coding: utf-8 -*-
"""
flora_hash.py
=============
Sello de coherencia entre flora.json y los archivos derivados que guardan ids de especie.

Los ids de flora.json son posiciones: cambian cuando entran especies nuevas. Un archivo
derivado generado con otro flora.json apunta a especies equivocadas sin que nada falle. Por
eso flora.json -> meta.flora_hash resume la lista [(id, powo_id)] y cada generador copia ese
valor en el meta de su salida. scripts/verificar_analisis_areas.mjs (y `--comprobar` aquí)
fallan si algún derivado trae un hash distinto o no lo trae.

Uso:
  python scripts/flora_hash.py --comprobar      # informe de todos los derivados (sale con 1 si hay desfase)
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FLORA = ROOT / "docs" / "data" / "flora.json"

# Archivos derivados que guardan ids de especie de flora.json (ruta relativa al repositorio)
DERIVADOS = [
    "docs/data/fichas_detalle.json",
    "docs/data/ocurrencias_gps.json",
    "docs/data/ecosistemas_flora.json",
    "docs/explorador/data/evidencia.json",
    "docs/explorador/data/conservacion.json",
    "docs/explorador/data/protologos.json",
    "docs/explorador/data/ejemplares_etiqueta.json",
    "docs/explorador/data/respaldo.json",
    "docs/explorador/data/invasoras.json",
    "docs/explorador/data/endemismo_en_duda.json",
    "docs/explorador/data/correcciones_gbif.json",
    "docs/explorador/data/ocurrencias_cultivadas.json",
    "docs/explorador/data/municipios_especies.json",
    "docs/explorador/data/esfuerzo.geojson",
    "docs/explorador/data/wcvp.json",
    "docs/explorador/data/catalogo_nombres.json",
    "docs/explorador/data/nombres_comunes.json",
    "docs/explorador/data/nombres_buscador.json",
    "docs/explorador/data/rasgos_fvg.json",
    "docs/explorador/data/areas_gps.json",
    "docs/explorador/data/celdas.json",
    "docs/explorador/data/pdf_citas.json",
    "docs/explorador/data/descripciones/indice.json",
    "docs/explorador/data/gbif_claves.json",
    "docs/explorador/data/ficha/comun.json",
]


def flora_hash(flora: dict) -> str:
    """SHA-256 (16 hex) de [[id, powo_id], ...] en el orden de flora.json."""
    pares = [[a[0], str(a[19] or "")] for a in flora["species"]]
    return hashlib.sha256(json.dumps(pares, separators=(",", ":")).encode("utf-8")).hexdigest()[:16]


def flora_hash_actual() -> str:
    return flora_hash(json.loads(FLORA.read_text(encoding="utf-8")))


def sellar(d: dict, h: str | None = None) -> dict:
    """Escribe meta.flora_hash en un payload derivado (con el hash del flora.json usado)."""
    d.setdefault("meta", {})["flora_hash"] = h or flora_hash_actual()
    return d


def comprobar() -> int:
    h = flora_hash_actual()
    fl = json.loads(FLORA.read_text(encoding="utf-8"))
    malos = 0
    print(f"flora.json -> meta.flora_hash = {fl.get('meta', {}).get('flora_hash')} (calculado: {h})")
    if fl.get("meta", {}).get("flora_hash") != h:
        malos += 1
    for rel in DERIVADOS:
        p = ROOT / rel
        if not p.exists():
            print(f"  [falta]  {rel}")
            continue
        v = (json.loads(p.read_text(encoding="utf-8")).get("meta") or {}).get("flora_hash")
        ok = v == h
        malos += not ok
        print(f"  [{'ok' if ok else 'DESFASE'}] {rel}: {v}")
    return 1 if malos else 0


if __name__ == "__main__":
    if "--comprobar" in sys.argv:
        sys.exit(comprobar())
    print(flora_hash_actual())
