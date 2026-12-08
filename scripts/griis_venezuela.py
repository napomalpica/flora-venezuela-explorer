# -*- coding: utf-8 -*-
"""
griis_venezuela.py
==================
Global Register of Introduced and Invasive Species - Venezuela (Pagad 2022; GRIIS, ISSG; CC BY 4.0),
copia Darwin Core en data-fuentes/adicionales/GRIIS_Venezuela_dwca.zip. Única lectura de la fuente
para todo el proyecto:

  - leer()       plantas vasculares (phylum Tracheophyta) con su nombre (y el que GRIIS acepta, si da
                 el suyo como sinónimo), binomio, autor, marca de
                 invasora (speciesprofile.isInvasive = «Invasive»), medio y modo de establecimiento.
  - leer_cita()  año, versión y URL de la cita del eml.xml (nunca escritos a mano; si falta el año o
                 la versión, se detiene, como la UICN y las listas de los países vecinos).

Uso en el pipeline (decisión del autor, 2026-12-08: «vamos a marcar invasoras según GRIIS»):
  - build_web_data.py cruza cada nombre con la WCVP (mismo resolutor que el resto de fuentes, con el
    autor impreso para los homónimos) y guarda en flora.json → meta.griis la cita y, por especie
    (powo_id), el nombre de GRIIS y si la da como invasora. La ficha lo muestra como fuente aparte.
  - Estatus (POWO manda): GRIIS no cambia el estatus de una especie que la WCVP registra en Venezuela
    (nativa o introducida). Solo decide el de las especies que la WCVP NO registra en Venezuela y
    que sin esta regla quedarían «nativas» por defecto: si GRIIS la da exótica, figura como
    Introducida / Naturalizada, con nota.

Auditoría del cruce: scripts/auditar_griis_venezuela.py → data-curacion/auditoria_griis_venezuela.csv.
"""
from __future__ import annotations

import csv
import io
import os
import re
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIP = ROOT / "data-fuentes" / "adicionales" / "GRIIS_Venezuela_dwca.zip"

csv.field_size_limit(2**31 - 1)


def _filas(z, nombre):
    with z.open(nombre) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)


def _reparar(t: str) -> str:
    """Algunos autores vienen con doble codificación UTF-8 en la fuente («Ã\\x81.LÃ¶ve» = «Á.Löve»)."""
    try:
        return t.encode("latin-1").decode("utf-8") if "Ã" in t else t
    except (UnicodeEncodeError, UnicodeDecodeError):
        return t


def binomio_y_autor(nombre: str) -> tuple[str, str]:
    """(«Género epíteto», autor de la especie) de un nombre de GRIIS; autor vacío si el nombre es
    infraespecífico (su autor no es el de la especie) o si no es un binomio."""
    p = (nombre or "").replace(" × ", " ×").split()
    if len(p) < 2 or not p[1][:1].islower():
        return "", ""
    resto = p[2:]
    infra = any(w.rstrip(".") in ("var", "subsp", "ssp", "f", "forma") for w in resto)
    return f"{p[0]} {p[1]}", ("" if infra else " ".join(resto))


def leer(ruta=ZIP) -> list[dict]:
    with zipfile.ZipFile(ruta) as z:
        perfil = {r["id"]: r for r in _filas(z, "speciesprofile.txt")}
        dist = {r["id"]: r for r in _filas(z, "distribution.txt")}
        out = []
        for t in _filas(z, "taxon.txt"):
            if t["phylum"] != "Tracheophyta":
                continue
            nombre = _reparar(t["scientificName"].strip())
            aceptado = _reparar((t["acceptedNameUsage"] or "").strip())
            b, autor = binomio_y_autor(nombre)
            b_acc, autor_acc = binomio_y_autor(aceptado)
            d = dist.get(t["id"], {})
            out.append({
                "id": t["id"], "nombre": nombre, "binomio": b, "autor": autor,
                # nombre que GRIIS acepta cuando da el suyo como sinónimo: solo se usa si la WCVP no
                # resuelve el nombre de GRIIS (POWO manda)
                "nombre_aceptado_griis": aceptado, "binomio_aceptado_griis": b_acc, "autor_aceptado_griis": autor_acc,
                "estatus_taxonomico": t["taxonomicStatus"], "familia": t["family"],
                "invasora": perfil.get(t["id"], {}).get("isInvasive") == "Invasive",
                "habitat": perfil.get(t["id"], {}).get("habitat", ""),
                "establecimiento": d.get("establishmentMeans", ""), "presencia": d.get("occurrenceStatus", ""),
            })
    return out


def leer_cita(ruta=ZIP) -> dict:
    """{anio, version, url, fecha}: de la cita del eml.xml; fecha = descarga del zip."""
    with zipfile.ZipFile(ruta) as z:
        eml = z.read("eml.xml").decode("utf-8")
    m = re.search(r"<citation[^>]*>(.*?)</citation>", eml, re.S)
    cita = re.sub(r"\s+", " ", m.group(1)).replace("&amp;", "&") if m else ""
    anio = (re.search(r"\((\d{4})\)", cita) or [None, ""])[1]
    version = (re.search(r"\bv(\d+(?:\.\d+)*)\b", cita) or [None, ""])[1]
    url = (re.search(r"(https?://\S+)", cita) or [None, ""])[1].rstrip(".")
    if not (anio and version and url):
        raise SystemExit(f"griis_venezuela: la cita del eml.xml no trae año, versión o URL: {cita!r}")
    return {"anio": anio, "version": version, "url": url,
            "fecha": date.fromtimestamp(os.path.getmtime(ruta)).isoformat()}


if __name__ == "__main__":
    regs = leer()
    print(leer_cita())
    print(f"{len(regs)} plantas vasculares; {sum(r['invasora'] for r in regs)} invasoras; "
          f"{sum(1 for r in regs if not r['binomio'])} sin binomio")
