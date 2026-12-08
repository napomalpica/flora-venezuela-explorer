# -*- coding: utf-8 -*-
"""
auditar_griis_venezuela.py
==========================
Cruce (solo lectura) de las plantas vasculares del Global Register of Introduced and Invasive
Species - Venezuela (Pagad 2022, GRIIS; data-fuentes/adicionales/GRIIS_Venezuela_dwca.zip,
CC BY 4.0) con el estatus de cada especie en flora.json (columna 23: endémica, nativa,
introducida/naturalizada, cultivada; POWO/WCVP manda).

No cambia nada: escribe data-curacion/auditoria_griis_venezuela.csv (la ficha muestra la marca de
GRIIS como fuente aparte; decisión del autor, 2026-12-08).

Cruce: el que hace build_web_data.py con la WCVP (flora.json → meta.griis.especies; lectura de la
fuente en scripts/griis_venezuela.py).

Clases (columna `clase`):
  coincide          GRIIS: exótica; flora.json: introducida/naturalizada o cultivada
  difiere           GRIIS: exótica; flora.json: nativa o endémica, porque la WCVP la da nativa de
                    Venezuela (columna `wcvp_venezuela`: «n» nativa, «i» introducida en VEN/VNA): POWO manda
  no_en_flora       la especie no está en flora.json (o la WCVP no resuelve el nombre)
La columna `estatus_por_griis` marca las especies cuyo estatus decide GRIIS (regla 5 de build_web_data.py).

Uso: python scripts/auditar_griis_venezuela.py
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import griis_venezuela  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FLORA = ROOT / "docs" / "data" / "flora.json"
WCVP = ROOT / "docs" / "explorador" / "data" / "wcvp.json"
SALIDA = ROOT / "data-curacion" / "auditoria_griis_venezuela.csv"


def main():
    flora = json.loads(FLORA.read_text(encoding="utf-8"))
    estatus = flora["meta"]["bio_statuses"]
    g_meta = flora["meta"].get("griis")
    if not g_meta:
        raise SystemExit("flora.json no tiene meta.griis: ejecuta python actualizar_portal.py base")
    wcvp = json.loads(WCVP.read_text(encoding="utf-8"))
    if wcvp["meta"].get("flora_hash") != flora["meta"].get("flora_hash"):
        raise SystemExit("wcvp.json no corresponde a flora.json (flora_hash): regenera el paso wcvp")
    ven = {int(k): t.get("ven", {}) for k, t in wcvp["taxa"].items()}
    por_powo = {a[19]: a for a in flora["species"]}
    # binomio de GRIIS -> powo_id, del cruce que hizo build_web_data.py con la WCVP (meta.griis.especies)
    destino = {b: pid for pid, (bs, _inv) in g_meta["especies"].items() for b in bs.split(" / ")}
    por_griis = set(g_meta.get("estatus_por_griis", []))

    filas = []
    for g in griis_venezuela.leer():
        pid = destino.get(g["binomio"]) or destino.get(g["binomio_aceptado_griis"])
        fila = {"nombre_griis": g["nombre"], "nombre_aceptado_griis": g["nombre_aceptado_griis"],
                "familia_griis": g["familia"], "establecimiento_griis": g["establecimiento"],
                "invasora_griis": "sí" if g["invasora"] else "", "habitat_griis": g["habitat"],
                "powo_id": "", "nombre_flora": "", "estatus_flora": "", "wcvp_venezuela": "",
                "estatus_por_griis": "", "clase": "no_en_flora"}
        if pid in por_powo:
            a = por_powo[pid]
            bio = int(a[23])
            fila.update(powo_id=pid, nombre_flora=a[3], estatus_flora=estatus[bio],
                        wcvp_venezuela=" ".join(sorted(set(ven.get(a[0], {}).values()))),
                        estatus_por_griis="sí" if a[3] in por_griis else "",
                        clase="coincide" if bio in (2, 3) else "difiere")
        filas.append(fila)

    filas.sort(key=lambda r: (["difiere", "no_en_flora", "coincide"].index(r["clase"]), r["nombre_griis"]))
    with SALIDA.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    c = Counter(r["clase"] for r in filas)
    inv = Counter(r["clase"] for r in filas if r["invasora_griis"])
    print(f"GRIIS Venezuela, plantas vasculares: {len(filas)}")
    for k in ("coincide", "difiere", "no_en_flora"):
        print(f"  {k:12s} {c[k]:4d}   (invasoras: {inv[k]})")
    sin = [r["nombre_flora"] for r in filas if r["clase"] == "difiere" and not r["wcvp_venezuela"]]
    print(f"  difiere sin estatus WCVP en Venezuela: {len(sin)} {sin}")
    print(f"-> {SALIDA.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
