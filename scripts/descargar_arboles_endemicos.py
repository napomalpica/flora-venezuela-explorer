# -*- coding: utf-8 -*-
"""
descargar_arboles_endemicos.py
==============================
Descarga desde la API de GBIF la lista de especies «Lista roja de los árboles
endémicos de Venezuela» (Provita & BGCI 2022, checklist, DOI 10.15468/vfkuxf,
licencia CC BY 4.0) y la guarda como CSV en
data-fuentes/listas_rojas/arboles_endemicos_provita_bgci_2022.csv.

Por cada taxón guarda: nombre, autoría, familia, rango, categoría de amenaza
(threatStatus de sus distribuciones; si falta, threatStatuses del taxón), los
estados donde se registra (campo locality de las distribuciones con country = VE,
separado por comas tal como lo publica el checklist) y la referencia de la evaluación (campo source de la
distribución: cita de la evaluación en la Lista Roja de la UICN, con DOI).
No interpreta ni completa nada: copia los campos tal como los publica GBIF.

Uso:
    python scripts/descargar_arboles_endemicos.py
Requiere acceso a https://api.gbif.org (sin dependencias fuera de la biblioteca estándar).
"""
from __future__ import annotations

import csv
import json
import time
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = "35f444fa-b3bb-4a1d-bf56-93fbc81f28d5"
API = "https://api.gbif.org/v1"
OUT = ROOT / "data-fuentes" / "listas_rojas" / "arboles_endemicos_provita_bgci_2022.csv"

# threatStatuses de GBIF -> código de categoría UICN
CAT = {
    "EXTINCT": "EX", "EXTINCT_IN_THE_WILD": "EW", "CRITICALLY_ENDANGERED": "CR",
    "ENDANGERED": "EN", "VULNERABLE": "VU", "NEAR_THREATENED": "NT",
    "LEAST_CONCERN": "LC", "DATA_DEFICIENT": "DD", "NOT_EVALUATED": "NE",
}


def get(url: str):
    for intento in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)
        except Exception:  # red inestable: reintento con espera creciente
            if intento == 3:
                raise
            time.sleep(2 ** intento)


def main():
    meta = get(f"{API}/dataset/{DATASET}")
    taxa, offset = [], 0
    while True:
        page = get(f"{API}/species?datasetKey={DATASET}&limit=1000&offset={offset}")
        taxa += page["results"]
        if page.get("endOfRecords", True):
            break
        offset += len(page["results"])
    rows = []
    for t in taxa:
        if t.get("rank") not in ("SPECIES", "SUBSPECIES", "VARIETY", "FORM"):
            continue
        dist = get(f"{API}/species/{t['key']}/distributions?limit=100")["results"]
        ve = [d for d in dist if d.get("country") == "VE"]
        cats = {CAT.get(d["threatStatus"], d["threatStatus"]) for d in ve if d.get("threatStatus")}
        if not cats:
            cats = {CAT.get(s, s) for s in (t.get("threatStatuses") or [])}
        estados = sorted({e.strip().rstrip(".").strip() for d in ve for e in (d.get("locality") or "").split(",") if e.strip().rstrip(".")})
        rows.append({
            "gbif_key": t["key"],
            "nombre": t.get("canonicalName", ""),
            "autoria": t.get("authorship", ""),
            "familia": t.get("family", ""),
            "rango": t.get("rank", ""),
            "categoria": " ".join(sorted(cats)),
            "estados": "; ".join(estados),
            "fuente_evaluacion": " | ".join(sorted({d.get("source", "").strip() for d in ve if d.get("source")})),
        })
        time.sleep(0.05)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as f:
        f.write(f"# {meta.get('title')} · DOI {meta.get('doi')} · licencia {meta.get('license')}\n")
        f.write(f"# Descargado de {API}/dataset/{DATASET} el {date.today().isoformat()}\n")
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} taxones -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
