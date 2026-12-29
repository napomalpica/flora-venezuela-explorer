# -*- coding: utf-8 -*-
"""
infraespecificos_lista_roja.py
==============================
Variedades y subespecies de la lista roja del Libro Rojo 2020 (Huérfano et al. 2020) cuyo nombre
exacto lleva la WCVP a una especie distinta de la de su binomio (p. ej. «Euterpe precatoria var.
longevaginata» → Euterpe longevaginata). POWO manda: la evaluación es de esa especie, no de la del
binomio. Es la misma regla que ya siguen el Nuevo Catálogo y las obras regionales.

Lee data-wcvp/wcvp (3).zip y escribe data-curacion/infraespecificos_lista_roja_2020.csv, que aplica
lista_roja_2020.py por powo_id. «decision» = `rechazar` (del autor, se conserva al regenerar) devuelve
la entrada al cruce por el binomio. Un nombre con varios destinos posibles no se escribe.

Uso:  python scripts/infraespecificos_lista_roja.py
"""
from __future__ import annotations

import csv
import io
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import lista_roja_2020 as lr

ROOT = Path(__file__).resolve().parents[1]
WCVP = ROOT / "data-wcvp" / "wcvp (3).zip"
OUT = Path(lr.INFRA_CSV)
CAMPOS = ["nombre_libro", "categoria", "pagina", "autor_wcvp", "estado_wcvp", "especie", "powo_id", "nota", "decision"]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    csv.field_size_limit(10 ** 9)
    entradas = {re.sub(r"\s+", " ", r["nombre"]).strip(): r for r in lr.leer_lista() if lr.INFRA.search(r["nombre"])}
    previas = {}
    if OUT.exists():
        with OUT.open(encoding="utf-8-sig", newline="") as f:
            previas = {r["nombre_libro"]: r["decision"] for r in csv.DictReader(f)}
    aceptados, regs = {}, defaultdict(list)
    with zipfile.ZipFile(WCVP) as z:
        nombre = next(n for n in z.namelist() if "names" in n)
        for r in csv.DictReader(io.TextIOWrapper(z.open(nombre), encoding="utf-8"), delimiter="|"):
            if r["taxon_status"] == "Accepted":
                aceptados[r["plant_name_id"]] = (r["taxon_name"], r["taxon_rank"], r["parent_plant_name_id"], r["powo_id"])
            if r["taxon_name"] in entradas and r["taxon_status"] != "Misapplied":
                regs[r["taxon_name"]].append(r)
    filas = []
    for n, rs in sorted(regs.items()):
        destinos = {}
        for r in rs:
            a = aceptados.get(r["accepted_plant_name_id"])
            while a and a[1] != "Species" and a[2] in aceptados:   # variedad aceptada: su especie
                a = aceptados[a[2]]
            if a and a[1] == "Species":
                destinos[a[3]] = (a[0], r)
        if len(destinos) != 1:
            continue
        powo, (especie, r) = next(iter(destinos.items()))
        if lr._k(especie) == lr._k(lr.INFRA.sub("", n)):
            continue
        filas.append({"nombre_libro": n, "categoria": entradas[n]["categoria"], "pagina": entradas[n]["pagina"],
                      "autor_wcvp": r["taxon_authors"], "estado_wcvp": r["taxon_status"], "especie": especie, "powo_id": powo,
                      "nota": f"El libro evalúa «{n}»; en POWO/WCVP ese nombre es sinónimo de «{especie}».",
                      "decision": previas.get(n, "")})
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS, lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    print(f"{len(entradas)} variedades y subespecies en la lista; {len(filas)} son otra especie en la WCVP → {OUT.name}")


if __name__ == "__main__":
    main()
