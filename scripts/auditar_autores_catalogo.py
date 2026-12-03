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
  autor_parcial          comparten algún autor: falta o sobra un coautor, o difiere la parte
                         «ex» («Pruski» / «Pruski & V.A.Funk», «Duch. ex Lam.» / «Duchesne»)
  autor_distinto         ningún autor en común: errata del libro u otro nombre (revisar)
  homonimo_sin_resolver  la WCVP tiene este nombre para VARIAS especies aceptadas y el autor del
                         Catálogo no identifica el registro que usa el proyecto (no comparte
                         ningún autor con él, u otro registro coincide igual o mejor): no se
                         sabe a cuál se refiere el libro (revisar)
  posible_cruce_distinto el registro de la WCVP con el autor del Catálogo (igual, misma persona o
                         mismo autor principal) lleva a OTRA especie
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
            k = re.sub(r"[\s.\-]", "", _plano(p))
            out.append(re.sub(r"([aou])e", r"\1", k))       # «Kraenzl.» = «Kränzlin» (ä -> a / ae)
        return out
    return apellidos(bas), apellidos(pri)


def _lev(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _mismo_apellido(x: str, y: str) -> bool:
    """Mismo apellido: uno abrevia al otro («Sm.» = Smith, «Boeck.» = Boeckeler) o difieren en una
    sola letra, o en dos letras traspuestas, en apellidos de 4 o más (erratas del libro: «Valh» / «Vahl»,
    «Schultz» / «Schulz»)."""
    if not x or not y:
        return x == y
    corto, largo = sorted((x, y), key=len)
    return ((len(corto) >= 2 and largo.startswith(corto)) or (len(corto) >= 4 and _lev(x, y) <= 1)
            or (len(x) == len(y) >= 4 and sorted(x) == sorted(y) and sum(p != q for p, q in zip(x, y)) == 2))


def _mismas(xs, ys) -> bool:
    """Mismos autores, en cualquier orden («Planch. & Triana» = «Triana & Planch.»)."""
    if len(xs) != len(ys):
        return False
    libres = list(ys)
    for x in xs:
        k = next((i for i, y in enumerate(libres) if _mismo_apellido(x, y)), None)
        if k is None:
            return False
        libres.pop(k)
    return True


def comparar(a_cat: str, a_wcvp: str) -> str:
    if norm_autor(a_cat) == norm_autor(a_wcvp):
        return "igual"
    bc, pc = partes(a_cat)
    bw, pw = partes(a_wcvp)
    if _mismas(pc, pw):
        return "misma_persona" if _mismas(bc, bw) else "difiere_basionimo"
    # ¿comparten algún autor? (falta o sobra un coautor, o difiere la parte «ex»)
    if any(_mismo_apellido(x, y) for x in bc + pc for y in bw + pw):
        return "autor_parcial"
    return "autor_distinto"


ORDEN = {"igual": 0, "misma_persona": 1, "difiere_basionimo": 2, "autor_parcial": 3, "autor_distinto": 4}
COINCIDE = ("igual", "misma_persona", "difiere_basionimo")   # el autor identifica el mismo nombre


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


def destino(pid, st, acc, info):
    """Especie aceptada (powo_id) a la que lleva un registro de la WCVP; vacío si no lleva a
    ninguna (sin ubicar, o ilegítimo sin nombre aceptado)."""
    if acc:
        return especie_aceptada(acc, info)
    return especie_aceptada(pid, info) if st == "Accepted" else ""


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

    # Equivalencias ya decididas por el autor (nombre de la fuente -> nombre aceptado en POWO)
    equiv = {}
    with (CUR / "equivalencias_manuales.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            equiv[r["nombre_original"].strip().lower()] = r["nombre_aceptado_powo"].strip()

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
        otra, usados, n_dest = "", [], 0
        if not recs:
            clase = "nombre_sin_wcvp"
        else:
            # especie aceptada a la que lleva cada registro de la WCVP con este nombre
            res = [(comparar(a, ra), ra, st, destino(pid, st, acc, info)) for pid, ra, st, acc in recs]
            n_dest = len({d for *_, d in res if d})
            usados = [x for x in res if powo_proy and x[3] == powo_proy]     # los que llevan a la especie del proyecto
            mejor_c = min((c for c, *_ in res), key=ORDEN.get)
            mejor_d = {d for c, _, _, d in res if c == mejor_c and d}
            clase_usado = min((c for c, *_ in usados), key=ORDEN.get) if usados else None
            if mejor_c in COINCIDE and powo_proy and mejor_d and powo_proy not in mejor_d:
                # el registro con el autor del Catálogo lleva a OTRA especie que la del proyecto
                clase = "posible_cruce_distinto"
                otra = "; ".join(f"{por_powo[d][3]} ({d})" if d in por_powo else f"fuera de la flora del proyecto ({d})"
                                 for d in sorted(mejor_d))
            elif (n_dest > 1 and powo_proy and clase_usado not in COINCIDE
                  and (clase_usado in (None, "autor_distinto")
                       or any(d != powo_proy and ORDEN[c] <= ORDEN[clase_usado] for c, _, _, d in res if d))):
                # la WCVP tiene este nombre para varias especies y el autor del Catálogo no identifica
                # el registro que usa el proyecto: no se sabe cuál quiso decir el libro
                clase = "homonimo_sin_resolver"
                otra = "; ".join(f"{ra or '(sin autor)'} → {por_powo[d][3] if d in por_powo else 'fuera de la flora'} ({d})"
                                 for c, ra, st, d in res if d and d != powo_proy)
            else:
                clase = clase_usado or mejor_c
        cuenta[clase] += 1
        if clase == "igual":
            continue
        dec, nota = previas.get((n, r["pagina"]), ("", ""))
        filas.append({
            "nombre": n, "pagina": r["pagina"], "familia": r["familia"],
            "autor_catalogo": a,
            "autor_wcvp": "; ".join(f"{ra or '(sin autor)'} [{st}]" for _, ra, st, _ in recs),
            "autor_wcvp_usado": "; ".join(sorted({ra or "(sin autor)" for _, ra, _, _ in usados})),
            "especies_wcvp_con_este_nombre": n_dest,
            "clase": clase,
            "especie_proyecto": sp_proy[3] if sp_proy else ("(ambiguo)" if ids else "(no está en flora.json)"),
            "powo_proyecto": powo_proy,
            "especie_segun_autor_catalogo": otra,
            "equivalencia_manual": equiv.get(n.lower(), ""),
            "decision": dec, "nota_autor": nota,
        })

    orden_clase = {"posible_cruce_distinto": 0, "homonimo_sin_resolver": 1, "autor_distinto": 2,
                   "autor_parcial": 3, "difiere_basionimo": 4, "nombre_sin_wcvp": 5, "misma_persona": 6}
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
    for k in ("igual", "misma_persona", "difiere_basionimo", "autor_parcial", "autor_distinto",
              "posible_cruce_distinto", "homonimo_sin_resolver", "nombre_sin_wcvp", "sin_autor"):
        print(f"  {k:24s} {cuenta[k]:6,}")
    print(f"Escrito {OUT.relative_to(ROOT)} ({len(filas):,} filas; decisiones conservadas: {len(previas):,})")


if __name__ == "__main__":
    main()
