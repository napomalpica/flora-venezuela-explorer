# -*- coding: utf-8 -*-
"""
resolver_nombres_lista_roja.py
==============================
Resuelve, con POWO/WCVP como autoridad, los nombres de la lista roja del Libro Rojo
de la Flora Venezolana 2020 (data-curacion/libro_rojo_2020_lista_roja.csv) que no
cruzan con el catálogo (data-curacion/auditoria_lista_roja_2020.csv, cruce = sin_cruce).

Autoridad: The World Checklist of Vascular Plants (WCVP; Govaerts 2026), la base
taxonómica que muestra POWO, consultada en la API de GBIF (checklist
f382f0ce-323a-4091-bb9f-add557f3a9a2, DOI 10.15468/6h8ucr). La web de POWO bloquea
las consultas automáticas, por eso se usa su misma base publicada en GBIF.

Reglas (decididas por el autor del proyecto):
  A. El nombre del libro está en WCVP → se sigue hasta su nombre ACEPTADO; si ese
     aceptado es una especie del catálogo, se cruza (método wcvp_aceptado / wcvp_sinonimo).
  B. El nombre del libro NO está en WCVP, pero un nombre muy parecido del catálogo sí
     → se asume que es la misma especie (variante ortográfica), con nota explícita
     (método variante_asumida). «Muy parecido» exige: la MISMA FAMILIA que da el libro
     y como mucho 2 letras de diferencia (sin contar guiones ni espacios); si no se
     cumple, queda como parecido_no_asumido para revisión manual.
  C. Los dos nombres están en WCVP y llevan a aceptados distintos → son especies
     distintas: no se cruzan (método distintas_en_wcvp).
  D. Sin respuesta en WCVP → queda sin cruzar (sin_resolver).

Salida: data-curacion/equivalencias_lista_roja_2020.csv (una fila por nombre), que
scripts/lista_roja_2020.py usa como último paso del cruce. Revisable a mano: la
columna «decision» puede ponerse en «rechazar» para anular una fila.

Uso:  python scripts/resolver_nombres_lista_roja.py      (requiere acceso a api.gbif.org)
"""
from __future__ import annotations

import csv
import difflib
import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUR = ROOT / "data-curacion"
WCVP_DATASET = "f382f0ce-323a-4091-bb9f-add557f3a9a2"
API = "https://api.gbif.org/v1/species"
OUT = CUR / "equivalencias_lista_roja_2020.csv"
_cache: dict[str, list] = {}


def _k(t: str) -> str:
    t = unicodedata.normalize("NFD", str(t or "").replace("×", " ").replace(" x ", " "))
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).lower().strip()


def lev(a: str, b: str) -> int:
    """Distancia de edición (Levenshtein)."""
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def wcvp(name: str) -> list[dict]:
    """Registros WCVP con ese nombre canónico exacto (sin autores)."""
    if name in _cache:
        return _cache[name]
    url = f"{API}?datasetKey={WCVP_DATASET}&name={urllib.parse.quote(name)}&limit=20"
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                res = json.load(r)["results"]
            break
        except Exception:
            if i == 3:
                raise
            time.sleep(2 ** i)
    res = [x for x in res if _k(x.get("canonicalName", "")) == _k(name)]
    _cache[name] = res
    time.sleep(0.05)
    return res


def accepted_of(recs: list[dict]) -> set[str]:
    """Nombres aceptados (canónicos) a los que llevan los registros WCVP."""
    out = set()
    for x in recs:
        st = (x.get("taxonomicStatus") or "").upper()
        if st == "ACCEPTED":
            out.add(x["canonicalName"])
        elif x.get("accepted"):
            # «accepted» trae el nombre con autores: se toma el binomio/trinomio
            m = re.match(r"([A-Z][a-z-]+(?: [a-z-]+)(?: (?:var\.|subsp\.|f\.) [a-z-]+)?)", x["accepted"])
            if m:
                out.add(m.group(1))
    return out


def main():
    flora = json.load(open(ROOT / "docs" / "data" / "flora.json", encoding="utf-8"))
    acc = {}
    for s in flora["species"]:
        acc.setdefault(_k(s[3]), []).append((s[0], s[3]))
    syn = {}
    for s in flora["synonyms"]:
        syn.setdefault(_k(s[0]), set()).add(s[1])
    name_of = {s[0]: s[3] for s in flora["species"]}
    fam_of = {s[0]: flora["meta"]["familias"][s[1]].upper() for s in flora["species"]}
    fam_libro = {r["nombre"]: r["familia"].upper() for r in csv.DictReader(open(CUR / "libro_rojo_2020_lista_roja.csv", encoding="utf-8-sig"))}
    every = {**{k: v[0][1] for k, v in acc.items()}, **{k: k for k in syn}}

    def catalog_id(n):
        k = _k(n)
        if len(acc.get(k, [])) == 1:
            return acc[k][0][0]
        if len(syn.get(k, ())) == 1:
            return next(iter(syn[k]))
        return None

    pend = [r for r in csv.DictReader(open(CUR / "auditoria_lista_roja_2020.csv", encoding="utf-8-sig"))
            if r["tipo"] == "entrada_lista" and r["cruce"] == "sin_cruce"]
    rows = []
    for r in pend:
        n = r["nombre_lista"]
        n_clean = re.sub(r"\s*\[.*?\]", "", n).strip()
        recs = wcvp(n_clean)
        A = accepted_of(recs)
        sug = difflib.get_close_matches(_k(n_clean), every.keys(), n=1, cutoff=0.88)
        S = every[sug[0]] if sug else ""
        row = {"nombre_libro": n, "categoria": r["categoria_lista"], "pagina": r["pagina"],
               "en_wcvp": "sí" if recs else "no", "aceptado_wcvp": "; ".join(sorted(A)),
               "nombre_parecido_catalogo": S, "metodo": "", "id": "", "nombre_aceptado_catalogo": "", "nota": "", "decision": ""}
        if A:
            ids = {catalog_id(a) for a in A} - {None}
            if len(ids) == 1:
                sp = ids.pop()
                st = "wcvp_aceptado" if any((x.get("taxonomicStatus") or "").upper() == "ACCEPTED" for x in recs) else "wcvp_sinonimo"
                row.update(metodo=st, id=sp, nombre_aceptado_catalogo=name_of.get(sp, ""),
                           nota=f"En POWO/WCVP «{n_clean}» {'es nombre aceptado' if st == 'wcvp_aceptado' else 'es sinónimo de ' + '; '.join(sorted(A))}.")
            elif S and accepted_of(wcvp(S)) and not (accepted_of(wcvp(S)) & A):
                row.update(metodo="distintas_en_wcvp", nota=f"En POWO/WCVP «{n_clean}» ({'; '.join(sorted(A))}) y «{S}» ({'; '.join(sorted(accepted_of(wcvp(S))))}) son taxones distintos.")
            else:
                row.update(metodo="en_wcvp_no_en_catalogo", nota=f"En POWO/WCVP lleva a {'; '.join(sorted(A))}, que no está en el catálogo del proyecto.")
        elif S:
            AS = accepted_of(wcvp(S))
            sp = catalog_id(S)
            compact = lambda t: _k(t).replace("-", "").replace(" ", "")
            d = lev(compact(n_clean), compact(S))
            same_fam = sp is not None and fam_of.get(sp) == fam_libro.get(n, "").upper()
            if AS and sp is not None and (d > 2 or not same_fam):
                row.update(metodo="parecido_no_asumido", nota=f"«{n}» no está en POWO/WCVP; el nombre parecido «{S}» difiere en {d} letras{'' if same_fam else ' y es de otra familia'}: no se asume que sea la misma especie (revisar a mano).")
            elif AS and sp is not None:
                row.update(metodo="variante_asumida", id=sp, nombre_aceptado_catalogo=name_of.get(sp, ""),
                           nota=f"En el libro figura como «{n}», nombre que no está en POWO/WCVP; se asumió que es «{S}» (sí está en POWO/WCVP).")
            else:
                row.update(metodo="sin_resolver", nota=f"Ni «{n_clean}» ni «{S}» se encuentran en POWO/WCVP.")
        else:
            row.update(metodo="sin_resolver", nota=f"«{n_clean}» no está en POWO/WCVP ni hay un nombre parecido en el catálogo.")
        rows.append(row)
        print(f"{row['metodo']:24s} {n}  →  {row['nombre_aceptado_catalogo'] or row['aceptado_wcvp'] or '—'}")
    with OUT.open("w", encoding="utf-8", newline="") as f:
        f.write(f"# Resuelto con WCVP (Govaerts 2026, DOI 10.15468/6h8ucr) vía api.gbif.org el {date.today().isoformat()}\n")
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print(dict(Counter(r["metodo"] for r in rows)))


if __name__ == "__main__":
    main()
