# -*- coding: utf-8 -*-
"""
auditar_griis_venezuela.py
==========================
Cruce (solo lectura) de las plantas vasculares del Global Register of Introduced and Invasive
Species - Venezuela (Pagad 2022, GRIIS; data-fuentes/adicionales/GRIIS_Venezuela_dwca.zip,
CC BY 4.0) con el estatus de cada especie en flora.json (columna 23: endémica, nativa,
introducida/naturalizada, cultivada; POWO/WCVP manda).

No cambia nada: escribe data-curacion/auditoria_griis_venezuela.csv para que el autor decida si
la marca «invasora» de GRIIS se muestra en la ficha (sería una fuente nueva, citada aparte).

Cruce: binomio del nombre GRIIS (o de su acceptedNameUsage si GRIIS lo da como sinónimo) =
nombre aceptado de flora.json o sinónimo WCVP de una única especie (misma regla que
scripts/listas_paises_vecinos.py).

Clases (columna `clase`):
  coincide          GRIIS: exótica; flora.json: introducida/naturalizada o cultivada
  difiere           GRIIS: exótica; flora.json: nativa o endémica. La columna `wcvp_venezuela` dice si
                    la WCVP la da nativa («n») o introducida («i») en VEN/VNA; vacía = la WCVP no la
                    registra en Venezuela y el estatus de flora.json es el de la fuente (nivel de
                    respaldo 2 o 3): son los casos que el autor puede revisar con GRIIS
  no_en_flora       la especie no está en flora.json
  sin_cruce         el nombre no lleva a una única especie

Uso: python scripts/auditar_griis_venezuela.py
"""
from __future__ import annotations

import csv
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIP = ROOT / "data-fuentes" / "adicionales" / "GRIIS_Venezuela_dwca.zip"
FLORA = ROOT / "docs" / "data" / "flora.json"
WCVP = ROOT / "docs" / "explorador" / "data" / "wcvp.json"
SALIDA = ROOT / "data-curacion" / "auditoria_griis_venezuela.csv"


def _k(t):
    return re.sub(r"\s+", " ", str(t or "")).strip().lower()


def binomio(nombre):
    p = re.sub(r"\s×\s", " ×", nombre or "").split()
    return _k(" ".join(p[:2])) if len(p) >= 2 and p[1][:1].islower() else ""


def leer(z, fn):
    with z.open(fn) as f:
        return {r["id"]: r for r in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"), delimiter="\t",
                                                   quoting=csv.QUOTE_NONE)}


def main():
    flora = json.loads(FLORA.read_text(encoding="utf-8"))
    estatus = flora["meta"]["bio_statuses"]
    acc, syn = defaultdict(set), defaultdict(set)
    por_id = {}
    for a in flora["species"]:
        acc[_k(a[3])].add(a[0])
        por_id[a[0]] = a
    for s in flora["synonyms"]:
        syn[_k(s[0])].add(s[1])

    wcvp = json.loads(WCVP.read_text(encoding="utf-8"))
    if wcvp["meta"].get("flora_hash") != flora["meta"].get("flora_hash"):
        raise SystemExit("wcvp.json no corresponde a flora.json (flora_hash): regenera el paso wcvp")
    ven = {int(k): t.get("ven", {}) for k, t in wcvp["taxa"].items()}

    with zipfile.ZipFile(ZIP) as z:
        tax, dist, perfil = leer(z, "taxon.txt"), leer(z, "distribution.txt"), leer(z, "speciesprofile.txt")

    filas = []
    for tid, t in tax.items():
        if t["phylum"] != "Tracheophyta":
            continue
        nombre = t["acceptedNameUsage"] or t["scientificName"]
        b = binomio(nombre)
        destinos, via = (acc[b], "nombre_aceptado") if b in acc else (syn.get(b, set()), "sinonimo_wcvp")
        fila = {"nombre_griis": t["scientificName"], "estatus_taxonomico_griis": t["taxonomicStatus"],
                "familia_griis": t["family"], "establecimiento_griis": dist.get(tid, {}).get("establishmentMeans", ""),
                "invasora_griis": "sí" if perfil.get(tid, {}).get("isInvasive") == "Invasive" else "",
                "habitat_griis": perfil.get(tid, {}).get("habitat", ""),
                "powo_id": "", "nombre_flora": "", "estatus_flora": "", "wcvp_venezuela": "", "cruce": "",
                "clase": ""}
        if len(destinos) == 1:
            a = por_id[next(iter(destinos))]
            bio = int(a[23]) if a[23] is not None else 1
            fila.update(powo_id=a[19], nombre_flora=a[3], estatus_flora=estatus[bio], cruce=via,
                        wcvp_venezuela=" ".join(sorted(set(ven.get(a[0], {}).values()))),
                        clase="coincide" if bio in (2, 3) else "difiere")
        elif not destinos:
            fila["clase"] = "no_en_flora"
        else:
            fila["clase"] = "sin_cruce"
        filas.append(fila)

    filas.sort(key=lambda r: (["difiere", "no_en_flora", "sin_cruce", "coincide"].index(r["clase"]), r["nombre_griis"]))
    with SALIDA.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    c = Counter(r["clase"] for r in filas)
    inv = Counter(r["clase"] for r in filas if r["invasora_griis"])
    print(f"GRIIS Venezuela, plantas vasculares: {len(filas)}")
    for k in ("coincide", "difiere", "no_en_flora", "sin_cruce"):
        print(f"  {k:12s} {c[k]:4d}   (invasoras: {inv[k]})")
    sin = [r["nombre_flora"] for r in filas if r["clase"] == "difiere" and not r["wcvp_venezuela"]]
    print(f"  difiere sin estatus WCVP en Venezuela: {len(sin)} {sin}")
    print(f"-> {SALIDA.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
