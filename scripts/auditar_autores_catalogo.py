# -*- coding: utf-8 -*-
"""
auditar_autores_catalogo.py
===========================
Cotejo del autor de cada nombre del Nuevo Catálogo (Hokche et al., 2008), tal como lo imprime
el libro (data-curacion/catalogo_2008_autores.csv, leído del PDF con scripts/leer_catalogo_pdf.py),
con el autor del mismo nombre en la WCVP (data-wcvp/wcvp*.zip).

Para qué sirve: el pipeline cruza los nombres SIN autor. Si la WCVP tiene varios nombres iguales
de autores distintos (homónimos), el autor del Catálogo dice cuál quiso decir el libro. Este
cotejo no cambia ningún dato: deja cada caso para la decisión del autor del proyecto.

Clases (columna `clase`):
  igual                  mismo autor (sin «in …», espacios, acentos ni mayúsculas)
  misma_persona          mismos autores escritos de otra forma (abreviatura de IPNI o errata
                         menor: «Boeck.» / «Boeckeler», «Blake» / «S.F.Blake»)
  difiere_basionimo      coincide el autor principal; difiere o falta el del basiónimo «( )»
  autor_distinto         otro autor: errata del libro u otro nombre (revisar)
  posible_cruce_distinto el registro de la WCVP con el autor del Catálogo lleva a OTRA especie
                         aceptada que la que usa el proyecto: posible homónimo mal unido (revisar
                         primero; si se confirma, se corrige en equivalencias_manuales.csv)
  nombre_sin_wcvp        el nombre no está tal cual en la WCVP
  sin_autor              el Catálogo no imprime autor (autónimos) o el lector no pudo separarlo

Salida: data-curacion/autores_catalogo_vs_wcvp.csv (todas las entradas salvo «igual» y
«sin_autor»), con las columnas `decision` y `nota_autor` para el autor del proyecto; al
regenerar se conservan las decisiones ya escritas (clave: nombre + página).

Uso:
  python scripts/auditar_autores_catalogo.py
"""
from __future__ import annotations

import csv
import glob
import io
import json
import re
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUR = ROOT / "data-curacion"
SRC = CUR / "catalogo_2008_autores.csv"
OUT = CUR / "autores_catalogo_vs_wcvp.csv"
FLORA = ROOT / "docs" / "data" / "flora.json"

csv.field_size_limit(10**9)


def _plano(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode()
    return t.lower()


def norm_autor(a: str) -> str:
    """Forma comparable: sin «in …» (lugar de publicación, no autoría), sin grafías entre
    corchetes, sin espacios, acentos ni mayúsculas."""
    a = re.sub(r"\[[^\]]*\]", "", a or "")
    a = re.sub(r"\s+in\s+.*$", "", a.strip())
    a = a.replace("–", "-")
    return re.sub(r"\s+", "", _plano(a))


def partes(a: str):
    """(autores del basiónimo, autores principales), cada uno como lista de apellidos."""
    a = re.sub(r"\[[^\]]*\]", "", a or "")
    a = re.sub(r"\s+in\s+.*$", "", a.strip())
    m = re.match(r"^\((.*?)\)\s*(.*)$", a)
    bas, pri = (m.group(1), m.group(2)) if m else ("", a)

    def apellidos(s):
        out = []
        for p in re.split(r"\s*(?:&|,|\bex\b|\bet al\.?)\s*", s):
            p = p.strip()
            if not p:
                continue
            # quita iniciales («C.H.», «J. W.») y deja el apellido (con partícula)
            p = re.sub(r"\b[A-Z][a-z]?\.\s*(?=[A-Z])", "", p)
            out.append(re.sub(r"[\s.\-]", "", _plano(p)))
        return out
    return apellidos(bas), apellidos(pri)


def _mismo_apellido(x: str, y: str) -> bool:
    if not x or not y:
        return x == y
    corto, largo = sorted((x, y), key=len)
    return len(corto) >= 2 and largo.startswith(corto)   # «Sm.» = Smith (IPNI)


def _mismas(xs, ys) -> bool:
    return len(xs) == len(ys) and all(_mismo_apellido(a, b) for a, b in zip(xs, ys))


def comparar(a_cat: str, a_wcvp: str) -> str:
    if norm_autor(a_cat) == norm_autor(a_wcvp):
        return "igual"
    bc, pc = partes(a_cat)
    bw, pw = partes(a_wcvp)
    if _mismas(pc, pw):
        return "misma_persona" if _mismas(bc, bw) else "difiere_basionimo"
    return "autor_distinto"


ORDEN = {"igual": 0, "misma_persona": 1, "difiere_basionimo": 2, "autor_distinto": 3}


def leer_wcvp():
    zips = sorted(glob.glob(str(ROOT / "data-wcvp" / "wcvp*.zip")))
    if not zips:
        sys.exit("No hay data-wcvp/wcvp*.zip")
    zf = zipfile.ZipFile(zips[-1])
    miembro = next(n for n in zf.namelist() if n.endswith("wcvp_names.csv"))
    por_nombre = defaultdict(list)     # nombre -> [(plant_name_id, autores, estatus, acc_id)]
    info = {}                          # plant_name_id -> (rango, padre, powo_id)
    with zf.open(miembro) as raw:
        for r in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", errors="ignore"), delimiter="|"):
            pid = r["plant_name_id"]
            info[pid] = (r["taxon_rank"], r["parent_plant_name_id"].strip(), r["powo_id"].strip())
            por_nombre[r["taxon_name"].strip().lower()].append(
                (pid, r["taxon_authors"].strip(), r["taxon_status"], r["accepted_plant_name_id"].strip()))
    return Path(zips[-1]).name, por_nombre, info


def especie_aceptada(acc_id, info):
    """powo_id de la especie aceptada (sube de variedad/subespecie a especie, como el pipeline)."""
    pid, pasos = acc_id, 0
    while pid in info and info[pid][0] not in ("Species",) and info[pid][1] and pasos < 3:
        pid, pasos = info[pid][1], pasos + 1
    return info[pid][2] if pid in info else ""


def main():
    if not SRC.exists():
        sys.exit(f"Falta {SRC.relative_to(ROOT)} (python scripts/leer_catalogo_pdf.py <pdf> <salida.json> --autores ...)")
    with SRC.open(encoding="utf-8") as f:
        cat = list(csv.DictReader(l for l in f if not l.startswith("#")))
    zname, wcvp, info = leer_wcvp()
    flora = json.loads(FLORA.read_text(encoding="utf-8"))
    sp_por_nombre = defaultdict(set)
    for a in flora["species"]:
        sp_por_nombre[a[3].lower()].add(a[0])
    for s in flora["synonyms"]:
        sp_por_nombre[s[0].lower()].add(s[1])
    sp = {a[0]: a for a in flora["species"]}
    por_powo = {a[19]: a for a in flora["species"]}

    previas = {}
    if OUT.exists():
        with OUT.open(encoding="utf-8") as f:
            for r in csv.DictReader(l for l in f if not l.startswith("#")):
                if r.get("decision") or r.get("nota_autor"):
                    previas[(r["nombre"], r["pagina"])] = (r.get("decision", ""), r.get("nota_autor", ""))

    filas, cuenta = [], Counter()
    for r in cat:
        n, a = r["nombre"], r["autor"]
        recs = wcvp.get(n.lower(), [])
        ids = sp_por_nombre.get(n.lower(), set())
        sp_proy = sp[next(iter(ids))] if len(ids) == 1 else None
        powo_proy = sp_proy[19] if sp_proy else ""
        if not a:
            cuenta["sin_autor"] += 1
            continue
        if not recs:
            clase, mejor, otra = "nombre_sin_wcvp", [], ""
        else:
            res = [(comparar(a, ra), pid, ra, st, acc) for pid, ra, st, acc in recs]
            clase = min((c for c, *_ in res), key=ORDEN.get)
            mejor = [x for x in res if x[0] == clase]
            otra = ""
            # ¿el registro con el autor del Catálogo lleva a otra especie que la del proyecto?
            if clase in ("igual", "misma_persona") and powo_proy:
                destinos = {especie_aceptada(acc or pid, info) for _, pid, _, st, acc in mejor
                            if st in ("Accepted", "Synonym") and (acc or st == "Accepted")}
                destinos.discard("")
                if destinos and powo_proy not in destinos:
                    clase = "posible_cruce_distinto"
                    otra = "; ".join(f"{por_powo[d][3]} ({d})" if d in por_powo else f"fuera de la flora del proyecto ({d})"
                                     for d in sorted(destinos))
        cuenta[clase] += 1
        if clase == "igual":
            continue
        dec, nota = previas.get((n, r["pagina"]), ("", ""))
        filas.append({
            "nombre": n, "pagina": r["pagina"], "familia": r["familia"],
            "autor_catalogo": a,
            "autor_wcvp": "; ".join(f"{ra or '(sin autor)'} [{st}]" for _, ra, st, _ in recs),
            "clase": clase,
            "especie_proyecto": sp_proy[3] if sp_proy else ("(ambiguo)" if ids else "(no está en flora.json)"),
            "powo_proyecto": powo_proy,
            "especie_segun_autor_catalogo": otra,
            "decision": dec, "nota_autor": nota,
        })

    orden_clase = {"posible_cruce_distinto": 0, "autor_distinto": 1, "difiere_basionimo": 2,
                   "nombre_sin_wcvp": 3, "misma_persona": 4}
    filas.sort(key=lambda x: (orden_clase[x["clase"]], x["familia"], x["nombre"]))
    with OUT.open("w", encoding="utf-8", newline="") as f:
        f.write(f"# Autor del Nuevo Catálogo (Hokche et al., 2008; data-curacion/catalogo_2008_autores.csv) frente al "
                f"de la WCVP ({zname}). Generado por scripts/auditar_autores_catalogo.py; no cambia ningún dato. "
                f"Resumen: {', '.join(f'{k} {v}' for k, v in sorted(cuenta.items()))}. "
                f"Se omiten «igual» y «sin_autor». decision / nota_autor: del autor del proyecto (se conservan al regenerar).\n")
        w = csv.DictWriter(f, fieldnames=list(filas[0]) if filas else ["nombre"], lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    total = sum(cuenta.values())
    print(f"Entradas del Catálogo: {total:,}")
    for k in ("igual", "misma_persona", "difiere_basionimo", "autor_distinto", "posible_cruce_distinto",
              "nombre_sin_wcvp", "sin_autor"):
        print(f"  {k:24s} {cuenta[k]:6,}")
    print(f"Escrito {OUT.relative_to(ROOT)} ({len(filas):,} filas; decisiones conservadas: {len(previas):,})")


if __name__ == "__main__":
    main()
