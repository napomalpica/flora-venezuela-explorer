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

Reglas (decididas por el autor del proyecto; POWO/WCVP manda):
  0. Limpieza del nombre del libro: se quitan anotaciones entre corchetes, la «x» de
     híbrido se normaliza a «×» y, en un autónimo (var./subsp. con el mismo epíteto
     que la especie), si la variedad no está en WCVP se consulta el binomio base, con
     nota de que el Libro Rojo evaluó la variedad típica. «aff.» no se resuelve.
  A. El nombre del libro está en WCVP con estado ACCEPTED o SYNONYM (homotípico o
     heterotípico) → se sigue hasta su ÚNICO nombre aceptado. Los registros
     MISAPPLIED (nombre mal aplicado) no se usan para cruzar. Si existen a la vez un
     nombre híbrido («×») y uno no híbrido con el mismo epíteto (homónimos), se usa el
     que coincide con la grafía del libro; si solo existe la forma híbrida, se usa y la
     nota lo indica.
       · El aceptado está en el catálogo (nombre o sinónimo) → wcvp_aceptado / wcvp_sinonimo.
       · Si no, se buscan en el catálogo los demás sinónimos WCVP de ese aceptado; si
         uno solo de ellos está → wcvp_sinonimo_catalogo (el catálogo lo tiene bajo un
         nombre anterior).
       · Si no → en_wcvp_no_en_catalogo (el Libro Rojo no introduce especies).
       · Varios aceptados posibles (p. ej. sinónimo pro parte) → varios_aceptados_wcvp,
         sin cruzar.
  A'. El nombre del libro está en WCVP pero sin nombre aceptado (DOUBTFUL: «Unplaced»
     en POWO, o similar) → en_wcvp_sin_aceptado, sin cruzar. NUNCA se aplica la regla B.
  B. El nombre del libro NO está en WCVP, pero un nombre muy parecido del catálogo sí
     → se asume que es la misma especie (variante ortográfica), con nota explícita
     (método variante_asumida). «Muy parecido» exige la MISMA FAMILIA que da el libro
     y como mucho 2 letras de diferencia (sin contar guiones ni espacios); si no se
     cumple → parecido_no_asumido. Si el parecido es sinónimo en WCVP, la nota cita
     los dos pasos (variante → sinonimia).
  C. Los dos nombres están en WCVP y llevan a aceptados distintos → distintas_en_wcvp.
  D. Sin respuesta en WCVP → sin_resolver.

Salida: data-curacion/equivalencias_lista_roja_2020.csv (una fila por nombre), que
scripts/lista_roja_2020.py usa como último paso del cruce. Revisable a mano: la
columna «decision» puede ponerse en «rechazar» para anular una fila. Al volver a
ejecutar el script, las decisiones ya escritas se CONSERVAN (por nombre del libro).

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


# Estados de WCVP (en el volcado de GBIF) que permiten seguir hasta un nombre aceptado
SIGUE = {"ACCEPTED", "SYNONYM", "HOMOTYPIC_SYNONYM", "HETEROTYPIC_SYNONYM", "PROPARTE_SYNONYM"}
ESTADO_ES = {"DOUBTFUL": "sin ubicar («Unplaced» en POWO; DOUBTFUL en el volcado de GBIF)", "MISAPPLIED": "nombre mal aplicado"}


def accepted_of(recs: list[dict]) -> dict[int, str]:
    """{clave GBIF del aceptado: nombre canónico} a los que llevan los registros WCVP
    (sin contar MISAPPLIED ni DOUBTFUL)."""
    out = {}
    for x in recs:
        st = (x.get("taxonomicStatus") or "").upper()
        if st not in SIGUE:
            continue
        if st == "ACCEPTED":
            out[x["key"]] = x["canonicalName"]
        elif x.get("acceptedKey"):
            m = re.match(r"([A-Z][a-z-]+(?: [a-z-]+)(?: (?:var\.|subsp\.|f\.) [a-z-]+)?)", x.get("accepted") or "")
            out[x["acceptedKey"]] = m.group(1) if m else (x.get("accepted") or "")
    return out


def synonyms_of(key: int) -> list[str]:
    """Nombres canónicos de los sinónimos WCVP de un taxón aceptado."""
    names, offset = [], 0
    while True:
        url = f"{API}/{key}/synonyms?limit=100&offset={offset}"
        with urllib.request.urlopen(url, timeout=60) as r:
            d = json.load(r)
        names += [x["canonicalName"] for x in d["results"] if x.get("canonicalName")]
        if d.get("endOfRecords", True):
            return names
        offset += 100


def limpiar(n: str) -> str:
    n = re.sub(r"\s*\[.*?\]", "", n).strip()
    return re.sub(r"\s+[x×]\s+", " ", n)   # híbrido: WCVP lo publica sin «×» en el nombre canónico


def autonimo(n: str):
    m = re.match(r"^([A-Z][a-z-]+ ([a-z-]+)) (var\.|subsp\.) ([a-z-]+)$", n)
    return m.group(1) if m and m.group(2) == m.group(4) else None


def cap(t: str) -> str:
    return t[:1].upper() + t[1:] if t else t


def main():
    import copy
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import lista_roja_2020 as lr

    flora = json.load(open(ROOT / "docs" / "data" / "flora.json", encoding="utf-8"))
    acc = {}
    for s in flora["species"]:
        acc.setdefault(_k(s[3]), []).append((s[0], s[3]))
    syn, syn_name = {}, {}
    for s in flora["synonyms"]:
        syn.setdefault(_k(s[0]), set()).add(s[1])
        syn_name.setdefault(_k(s[0]), s[0])
    name_of = {s[0]: s[3] for s in flora["species"]}
    fam_of = {s[0]: flora["meta"]["familias"][s[1]].upper() for s in flora["species"]}
    fam_libro = {r["nombre"]: r["familia"].upper() for r in csv.DictReader(open(CUR / "libro_rojo_2020_lista_roja.csv", encoding="utf-8-sig"))}
    every = {**{k: v[0][1] for k, v in acc.items()}, **syn_name}   # clave normalizada -> nombre con su grafía

    def catalog_id(n):
        k = _k(n)
        if len(acc.get(k, [])) == 1:
            return acc[k][0][0]
        if len(syn.get(k, ())) == 1:
            return next(iter(syn[k]))
        return None

    # Pendientes = nombres de la lista que el cruce base (sin estas equivalencias) no resuelve
    tmp = copy.deepcopy(flora)
    lr.aplicar(tmp, audit_path=str(CUR / ".tmp_auditoria.csv"), equiv_path=None)
    pend = [r for r in csv.DictReader(open(CUR / ".tmp_auditoria.csv", encoding="utf-8-sig"))
            if r["tipo"] == "entrada_lista" and r["cruce"] in ("sin_cruce", "ambiguo")]
    (CUR / ".tmp_auditoria.csv").unlink()

    rows = []
    for r in pend:
        n = r["nombre_lista"]
        row = {"nombre_libro": n, "categoria": r["categoria_lista"], "pagina": r["pagina"], "en_wcvp": "no",
               "estado_wcvp": "", "aceptado_wcvp": "", "nombre_parecido_catalogo": "", "metodo": "", "id": "",
               "nombre_aceptado_catalogo": "", "nota": "", "decision": ""}
        if " aff. " in n or " cf. " in n:
            row.update(metodo="sin_resolver", nota=f"«{n}» lleva «aff.»/«cf.»: identificación no definitiva; las reglas del proyecto no cruzan estos nombres.")
            rows.append(row); continue
        q = limpiar(n)
        pre = []
        if q != re.sub(r"\s*\[.*?\]", "", n).strip():
            pre.append(f"La «x» de híbrido del libro se lee como «×» ({q.split()[0]} ×{' '.join(q.split()[1:])}).")
        hibrido = bool(re.search(r"\s[x×]\s", n))
        def usar(rs):
            rs = [x for x in rs if (x.get("taxonomicStatus") or "").upper() != "MISAPPLIED"]
            same = [x for x in rs if ("×" in (x.get("scientificName") or "")) == hibrido]
            if same or not rs:
                return same
            if not hibrido:   # solo existe la forma híbrida: se usa, con nota
                pre.append(f"En POWO/WCVP el nombre es un híbrido («{rs[0].get('scientificName')}»); el libro lo escribe sin «×».")
            return rs
        recs = usar(wcvp(q))
        base = autonimo(q)
        if base and not accepted_of(recs):
            recs = usar(wcvp(base))
            pre.append(f"El Libro Rojo evaluó la variedad típica (autónimo «{q}»); se consulta la especie «{base}».")
            q = base
        A = accepted_of(recs)
        row["en_wcvp"] = "sí" if recs else "no"
        row["estado_wcvp"] = " | ".join(sorted({(x.get("taxonomicStatus") or "").upper() for x in recs}))
        sug = difflib.get_close_matches(_k(q), every.keys(), n=1, cutoff=0.88)
        S = cap(every[sug[0]]) if sug else ""
        row["nombre_parecido_catalogo"] = S
        P = " ".join(pre) + (" " if pre else "")
        if recs and not A:
            est = "; ".join(sorted({ESTADO_ES.get((x.get("taxonomicStatus") or "").upper(), (x.get("taxonomicStatus") or "").lower()) for x in recs}))
            row.update(metodo="en_wcvp_sin_aceptado", nota=f"{P}En POWO/WCVP «{q}» figura como nombre {est}, sin nombre aceptado: no se une a ningún otro nombre.")
        elif len(A) > 1:
            row.update(metodo="varios_aceptados_wcvp", nota=f"{P}En POWO/WCVP «{q}» remite a varios taxones aceptados ({' y '.join(sorted(A.values()))}): no se cruza automáticamente.")
        elif A:
            akey, aname = next(iter(A.items()))
            row["aceptado_wcvp"] = aname
            es_acc = any((x.get("taxonomicStatus") or "").upper() == "ACCEPTED" for x in recs)
            rel = "es nombre aceptado" if es_acc else f"es sinónimo de «{aname}»"
            sp = catalog_id(aname)
            if sp is not None:
                row.update(metodo="wcvp_aceptado" if es_acc else "wcvp_sinonimo", id=sp, nombre_aceptado_catalogo=name_of[sp],
                           nota=f"{P}En POWO/WCVP «{q}» {rel}.")
            else:
                hits = {}
                for sname in synonyms_of(akey):
                    c = catalog_id(sname)
                    if c is not None:
                        hits.setdefault(c, sname)
                if len(hits) == 1:
                    sp, via = next(iter(hits.items()))
                    row.update(metodo="wcvp_sinonimo_catalogo", id=sp, nombre_aceptado_catalogo=name_of[sp],
                               nota=f"{P}En POWO/WCVP «{q}» {rel}; el catálogo del proyecto tiene esta especie como «{name_of[sp]}» (a través de «{via}», sinónimo de «{aname}» en POWO/WCVP).")
                elif len(hits) > 1:
                    row.update(metodo="varios_aceptados_wcvp", nota=f"{P}En POWO/WCVP «{q}» {rel}; varios nombres del catálogo son sinónimos suyos ({', '.join(name_of[c] for c in hits)}): revisar a mano.")
                elif S and accepted_of(wcvp(S)) and akey not in accepted_of(wcvp(S)):
                    row.update(metodo="distintas_en_wcvp", nota=f"{P}En POWO/WCVP «{q}» ({aname}) y «{S}» ({' y '.join(sorted(accepted_of(wcvp(S)).values()))}) son taxones distintos.")
                else:
                    row.update(metodo="en_wcvp_no_en_catalogo", nota=f"{P}En POWO/WCVP «{q}» {rel}; ni ese nombre ni sus sinónimos están en el catálogo del proyecto (el Libro Rojo no introduce especies).")
        elif S:
            AS = accepted_of(wcvp(S))
            sp = catalog_id(S)
            compact = lambda t: _k(t).replace("-", "").replace(" ", "")
            d = lev(compact(q), compact(S))
            same_fam = sp is not None and fam_of.get(sp) == fam_libro.get(n, "").upper()
            if AS and sp is not None and d <= 2 and same_fam:
                aS = next(iter(AS.values())) if len(AS) == 1 else ""
                paso2 = "" if not aS or _k(aS) == _k(S) else f" En POWO/WCVP «{S}» es sinónimo de «{aS}»."
                row.update(metodo="variante_asumida", id=sp, nombre_aceptado_catalogo=name_of[sp], aceptado_wcvp=aS,
                           nota=f"{P}En el libro figura como «{n}», nombre que no está en POWO/WCVP; se asumió que es «{S}» (variante ortográfica, sí está en POWO/WCVP).{paso2}")
            elif AS and sp is not None:
                row.update(metodo="parecido_no_asumido", nota=f"{P}«{n}» no está en POWO/WCVP; el nombre parecido «{S}» difiere en {d} letras{'' if same_fam else ' y es de otra familia'}: no se asume que sea la misma especie (revisar a mano).")
            else:
                row.update(metodo="sin_resolver", nota=f"{P}Ni «{q}» ni «{S}» se encuentran en POWO/WCVP.")
        else:
            row.update(metodo="sin_resolver", nota=f"{P}«{q}» no está en POWO/WCVP ni hay un nombre parecido en el catálogo.")
        rows.append(row)
        print(f"{row['metodo']:24s} {n}  →  {row['nombre_aceptado_catalogo'] or row['aceptado_wcvp'] or '—'}")
    # Conservar las decisiones manuales de una ejecución anterior
    if OUT.exists():
        with OUT.open(encoding="utf-8") as f:
            prev = {r["nombre_libro"]: r.get("decision", "") for r in csv.DictReader(l for l in f if not l.startswith("#"))}
        for row in rows:
            if prev.get(row["nombre_libro"]):
                row["decision"] = prev[row["nombre_libro"]]
    with OUT.open("w", encoding="utf-8", newline="") as f:
        f.write(f"# Resuelto con WCVP (Govaerts 2026, DOI 10.15468/6h8ucr) vía api.gbif.org el {date.today().isoformat()}\n")
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print(len(rows), dict(Counter(r["metodo"] for r in rows)))


if __name__ == "__main__":
    main()
