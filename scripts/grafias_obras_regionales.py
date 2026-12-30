# -*- coding: utf-8 -*-
"""
grafias_obras_regionales.py
===========================
Cruce ortográfico de las listas regionales con la WCVP, con la familia que imprime la obra.

Regla taxonómica del proyecto (CLAUDE.md): un nombre de una fuente que no está en POWO solo se
asume igual a uno parecido que sí está si son de la MISMA FAMILIA y difieren en 2 letras como
mucho (sin contar espacios ni guiones), y siempre con nota. Las listas regionales se escriben con
la grafía de la obra («Peperonia pellucida», «Minilkara zapota», Calzadilla & Lárez 2008; López &
Ramírez 2004); compilar_regionales.py las resuelve sin familia, así que un género mal escrito
quedaba sin cruce.

Para cada nombre que el resolutor de build_web_data.py no cruza (el mismo que usa
compilar_regionales.py):
  1. candidatos: nombres de la WCVP a <= 2 letras del binomio impreso (sin espacios ni guiones),
     con la misma inicial del género; un epíteto con 2 letras de diferencia exige >= 7 letras;
  2. familia de la obra: la de la transcripción (columna `familia` o «Nombre Autor (Familia)») o el último
     encabezado de familia que precede al nombre en el PDF de la obra (en la página que da la
     nota de la fila, «p. N», si se conoce; si no, en todas sus apariciones, que deben coincidir);
  3. el candidato vale si su familia en la WCVP es la de la obra, la que el Nuevo Catálogo da a su
     género (data-curacion/catalogo_2008_generos.csv) o una equivalencia de circunscripción
     declarada en data-curacion/familias_equivalentes.csv (Compositae = Asteraceae,
     Sterculiaceae -> Malvaceae…), y lleva a una especie aceptada;
  4. estado: asumida (un único destino), varios_destinos, familia_distinta, familia_no_hallada,
     sin_candidato; otro_autor (a mano: el nombre impreso existe en la WCVP, pero el autor impreso es el
     de otro nombre, p. ej. «Crotalaria stipulacea Desv.» = C. stipularia Desv.).

Salida: data-curacion/grafias_obras_regionales.csv. Columna de decisión del autor, que se
conserva al regenerar (clave id_obra + nombre_impreso): `decision` = rechazar (no se usa aunque
esté asumida) | aceptar (se usa aunque no lo esté; exige nombre_powo). compilar_regionales.py
usa las filas asumidas no rechazadas y las aceptadas, y anota en la especie la grafía de la obra.

Uso:
  python scripts/grafias_obras_regionales.py
"""
from __future__ import annotations

import csv
import io
import os
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_web_data as bwd  # noqa: E402
import extraer_listas_regionales as elr  # noqa: E402
import indexar_pdfs_regionales  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / "data-fuentes" / "regionales"
CUR = ROOT / "data-curacion"
SALIDA = CUR / "grafias_obras_regionales.csv"
EQUIV = CUR / "familias_equivalentes.csv"
TRANS = CUR / "transcripciones"
MAX_LETRAS = bwd.MAX_LETRAS_GRAFIA   # única definición en build_web_data.py
COLS = ["id_obra", "nombre_impreso", "familia_obra", "fuente_familia", "nombre_powo", "familia_wcvp",
        "letras", "estado", "decision", "nota"]

TRADICIONALES = ("Compositae|Gramineae|Leguminosae|Palmae|Cruciferae|Labiatae|Umbelliferae|Guttiferae")
RE_FAMILIA = re.compile(rf"\b([A-Z][a-z]+(?:aceae|oideae)|[A-Z]{{2,}}(?:ACEAE|OIDEAE)|{TRADICIONALES}|"
                        rf"{TRADICIONALES.upper()})\b")


def clave(nombre: str) -> str:
    return re.sub(r"[\s\-]", "", nombre.lower())


def binomio_impreso(nombre: str) -> list[str]:
    w = [x for x in nombre.replace("*", "").split() if x not in ("cf.", "aff.", "x", "×")]
    return w[:2]


def norm_familia(f: str) -> str:
    return f.strip().capitalize()


def nombres_alternativos() -> dict:
    """{nombre alternativo: nombre conservado} (ICN Art. 18.5: Gramineae = Poaceae…), de
    familias_equivalentes.csv: la misma familia con dos nombres no es una discrepancia."""
    with EQUIV.open(encoding="utf-8") as fh:
        return {norm_familia(r["familia_obra"]): norm_familia(r["familia_wcvp"])
                for r in csv.DictReader(l for l in fh if not l.startswith("#")) if r["fuente"].startswith("ICN")}


def cargar_equivalencias() -> set:
    with EQUIV.open(encoding="utf-8") as fh:
        return {(norm_familia(r["familia_obra"]), norm_familia(r["familia_wcvp"]))
                for r in csv.DictReader(l for l in fh if not l.startswith("#"))}


def cargar_familia_catalogo() -> dict:
    out = {}
    for f in ("catalogo_2008_generos.csv", "familias_genero_manual.csv"):
        with (CUR / f).open(encoding="utf-8") as fh:
            for r in csv.DictReader(l for l in fh if not l.startswith("#")):
                out.setdefault(r["genero"], norm_familia(r["familia"]))
    return out


def nombres_wcvp(ruta_zip) -> dict:
    """{género: {epíteto: {familias}}} de los nombres de rango especie de la WCVP."""
    idx = defaultdict(lambda: defaultdict(set))
    with zipfile.ZipFile(ruta_zip) as zf, zf.open("wcvp_names.csv") as raw:
        for r in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", errors="ignore"), delimiter="|"):
            if r["taxon_rank"] != "Species":
                continue
            w = r["taxon_name"].split()
            if len(w) >= 2 and w[1] not in ("×", "x"):
                idx[w[0]][w[1]].add(norm_familia(r["family"]))
    return idx


def candidatos(gen: str, ep: str, idx: dict) -> list[tuple[str, int, set]]:
    """Nombres de la WCVP a <= MAX_LETRAS del binomio (sin espacios ni guiones)."""
    out, k = [], clave(f"{gen} {ep}")
    for g in idx:
        if g[0] != gen[0]:   # misma inicial del género (más conservador que la regla)
            continue
        dg = bwd.levenshtein_dist(gen.lower(), g.lower()) if abs(len(g) - len(gen)) <= MAX_LETRAS else 99
        if dg > MAX_LETRAS:
            continue
        for e, fams in idx[g].items():
            if abs(len(e) - len(ep)) > MAX_LETRAS:
                continue
            d = bwd.levenshtein_dist(k, clave(f"{g} {e}"))
            # epíteto con 2 letras de diferencia: solo si tiene >= 7 letras (como
            # build_web_data.es_variante_ortografica_segura): «Calliandra saeri» no es «C. seleri»
            de = bwd.levenshtein_dist(ep.replace("-", ""), e.replace("-", ""))
            if de == MAX_LETRAS and min(len(ep), len(e)) < bwd.MIN_LETRAS_EPITETO_2:
                continue
            if 0 < d <= MAX_LETRAS:
                out.append((f"{g} {e}", d, fams))
    return out


class TextoObra:
    """Texto por página de los PDF de una obra (o de sus partes), con los espacios unidos."""

    def __init__(self, id_obra: str, archivo_pdf: str):
        cfg = elr.OBRAS.get(id_obra, {})
        nombres = cfg.get("partes") or [cfg.get("pdf") or archivo_pdf]
        self.desfase = None if cfg.get("partes") else cfg.get("desfase")
        self.paginas = []
        self.alternativos = nombres_alternativos()
        for n in nombres:
            f = next((d / n for d in elr.PDF_DIRS if n and (d / n).exists()), None)
            if f:
                doc = pymupdf.open(f)
                self.paginas += [re.sub(r"\s+", " ", p.get_text()) for p in doc]

    def familia(self, nombre: str, pag_impresa: int | None) -> tuple[str, str]:
        if not self.paginas:
            return "", "sin PDF"
        g, ep = nombre.split()[:2]
        ocur = []
        # el nombre completo o con el género abreviado («P. pellucida», tablas que abrevian el género)
        for pat in (rf"\b{re.escape(g)}\*?\s*{re.escape(ep)}\b", rf"\b{re.escape(g[0])}\.\s*{re.escape(ep)}\b"):
            ocur = [(i, m.start()) for i, t in enumerate(self.paginas) for m in re.finditer(pat, t)]
            if ocur:
                break
        if pag_impresa is not None and self.desfase is not None:
            en_pag = [o for o in ocur if o[0] == pag_impresa - self.desfase - 1]
            ocur = en_pag or ocur
        fams = set()
        for i, pos in ocur:
            f = ""
            for j in range(i, -1, -1):
                hits = RE_FAMILIA.findall(self.paginas[j][:pos] if j == i else self.paginas[j])
                if hits:
                    f = norm_familia(hits[-1])
                    break
            if f:
                fams.add(f)
        if len({self.alternativos.get(f, f) for f in fams}) == 1 and len(fams) > 1:
            fams = {self.alternativos.get(f, f) for f in fams}   # «Gramineae» y «Poaceae»: la misma
        if len(fams) == 1:
            p = ocur[0][0] + 1
            return fams.pop(), f"PDF p. {p}" + (f" (impresa {p + self.desfase})" if self.desfase is not None else "")
        if not ocur:
            return "", "nombre no hallado en el PDF"
        return "", ("familias distintas en el PDF: " + ", ".join(sorted(fams))) if fams else "sin encabezado de familia"


def familias_transcripcion(id_obra: str) -> dict:
    """{binomio impreso: familia} de las transcripciones: columna `familia` o «Nombre Autor (Familia)»."""
    out = {}
    for f in TRANS.glob(f"{id_obra}*.csv"):
        with f.open(encoding="utf-8") as fh:
            ultimo_genero = ""
            for r in csv.DictReader(l for l in fh if not l.startswith("#")):
                t = (r.get("taxon_impreso") or "").lstrip("*")
                # género abreviado («H. moritziana»): el último género escrito con esa inicial, como
                # en lista_desde_transcripcion.py (opción «abreviado»)
                ma = re.match(r"^([A-Z][a-z]?)\.\s+(?=[a-z])", t)
                if ma and ultimo_genero.startswith(ma.group(1)):
                    t = ultimo_genero + " " + t[ma.end():]
                elif re.match(r"^[A-Z][a-zë]+\b", t):
                    ultimo_genero = re.match(r"^([A-Z][a-zë]+)\b", t).group(1)
                m = re.search(r"\(([A-Z][a-z]+(?:aceae|ae))\)\s*$", t)
                fam = (r.get("familia") or "").strip() or (m.group(1) if m else "")
                if fam:
                    out[" ".join(binomio_impreso(t))] = norm_familia(fam)
    return out


def main():
    indexar_pdfs_regionales.exigir_pdfs()   # sin el PDF, una grafía ya unida se separaría
    with (REG / "catalogo_obras.csv").open(encoding="utf-8-sig") as fh:
        obras = [o for o in csv.DictReader(fh) if (o.get("activo") or "SI").strip().upper() == "SI"]
    listas = []
    for o in obras:
        p = REG / "csv" / o["archivo_csv"]
        if p.exists():
            with p.open(encoding="utf-8-sig") as fh:
                listas.append((o, list(csv.DictReader(fh))))

    ruta = next(p for p in bwd.CANDIDATOS_WCVP if os.path.exists(p))
    print("Índice de nombres de la WCVP…")
    idx = nombres_wcvp(ruta)
    exactos = {f"{g} {e}" for g in idx for e in idx[g]}

    # nombres que no están tal cual en la WCVP: se buscan candidatos antes de cargar el resolutor
    pendientes = {}
    for o, rows in listas:
        for r in rows:
            bn = bwd.extraer_binomio_limpio(r.get("nombre_original", ""))
            w = binomio_impreso(bn) if bn else []
            if len(w) == 2 and re.fullmatch(r"[a-z][a-z\-]+", w[1]) and w[1] not in ("sp", "spp") \
                    and " ".join(w) not in exactos:
                pendientes.setdefault(" ".join(w), None)
    print(f"{len(pendientes)} binomios que no están tal cual en la WCVP; buscando candidatos…")
    for b in pendientes:
        pendientes[b] = candidatos(*b.split(), idx)

    overrides = bwd.cargar_overrides_manuales()
    nombres = {b.lower() for b in pendientes} | {c[0].lower() for cs in pendientes.values() for c in cs}
    nombres |= {v.lower() for v in overrides.values()}
    backbone = bwd.WCVPBackbone(ruta)
    backbone.cargar(nombres, {n.split()[0] for n in nombres}, set())

    equiv, fam_cat = cargar_equivalencias(), cargar_familia_catalogo()
    previas = {}
    if SALIDA.exists():
        with SALIDA.open(encoding="utf-8") as fh:
            for r in csv.DictReader(l for l in fh if not l.startswith("#")):
                previas[(r["id_obra"], r["nombre_impreso"])] = r

    filas = []
    for o, rows in listas:
        oid, texto, fam_trans = o["id_obra"], None, familias_transcripcion(o["id_obra"])
        vistos = set()
        for r in rows:
            bn = bwd.extraer_binomio_limpio(r.get("nombre_original", ""))
            b = " ".join(binomio_impreso(bn)) if bn else ""
            if b in vistos:
                continue
            if b not in pendientes:
                # Nombre que sí está en la WCVP, pero con otro autor que el impreso: errata del epíteto que
                # solo el autor del proyecto decide (fila «otro_autor» añadida a mano; nunca se propone)
                prev = previas.get((oid, b), {})
                if prev.get("estado") == "otro_autor" and prev.get("decision") == "aceptar":
                    vistos.add(b)
                    filas.append({c: prev[c] for c in COLS})
                continue
            vistos.add(b)
            if backbone.resolver(bn, "", overrides=overrides, allow_fuzzy=True)["matched"]:
                continue   # el resolutor ya lo cruza (misma familia por ser el mismo género)
            if b in fam_trans:
                fam, fuente = fam_trans[b], "transcripción"
            else:
                texto = texto or TextoObra(oid, o.get("archivo_pdf", ""))
                m = re.search(r"\bp\. (\d+)", r.get("notas") or "")
                fam, fuente = texto.familia(b, int(m.group(1)) if m else None)
            destinos = {}
            for cand, d, fams_c in pendientes[b]:
                res = backbone.resolver(cand, "", overrides=overrides, allow_fuzzy=False)
                if not (res["matched"] and res["acc"]):
                    continue
                fam_ok = {f for f in fams_c | {norm_familia(res["acc"]["family"])}}
                cat = fam_cat.get(cand.split()[0])
                compatible = bool(fam) and (fam in fam_ok or fam == cat or any((fam, f) in equiv for f in fam_ok))
                destinos.setdefault(res["acc_id"], []).append((cand, d, sorted(fam_ok), compatible))
            validos = {a: v for a, v in destinos.items() if any(c[3] for c in v)}
            nombre_powo = fam_wcvp = letras = ""
            if not destinos:
                estado = "sin_candidato"
            elif not fam:
                estado = "familia_no_hallada"
            elif len(validos) == 1:
                estado = "asumida"
                cand, d, fams_c, _ = min((c for c in next(iter(validos.values())) if c[3]), key=lambda c: c[1])
                nombre_powo, fam_wcvp, letras = cand, ", ".join(fams_c), d
            elif len(validos) > 1:
                estado = "varios_destinos"
            else:
                estado = "familia_distinta"
            if estado != "asumida" and destinos:
                todos = sorted({(c[0], c[1], ", ".join(c[2])) for v in destinos.values() for c in v}, key=lambda x: (x[1], x[0]))
                fam_wcvp = "; ".join(f"{c} ({f}, {d})" for c, d, f in todos[:4])
            prev = previas.get((oid, b), {})
            dec = (prev.get("decision") or "").strip()
            if dec == "aceptar" and not (prev.get("nombre_powo") or nombre_powo):
                raise SystemExit(f"grafias_obras_regionales.csv: «aceptar» sin nombre_powo en {oid} / {b}")
            filas.append({"id_obra": oid, "nombre_impreso": b, "familia_obra": fam, "fuente_familia": fuente,
                          "nombre_powo": nombre_powo or (prev.get("nombre_powo", "") if dec == "aceptar" else ""),
                          "familia_wcvp": fam_wcvp, "letras": letras, "estado": estado,
                          "decision": dec, "nota": prev.get("nota", "")})
    with SALIDA.open("w", encoding="utf-8", newline="") as fh:
        fh.write("# Grafías de las listas regionales que no están en la WCVP y su nombre POWO a <= 2 letras de la "
                 "misma familia que imprime la obra. Generado por scripts/grafias_obras_regionales.py; "
                 "decision (rechazar | aceptar) y nota son del autor y se conservan.\n")
        w = csv.DictWriter(fh, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    from collections import Counter
    print(Counter(f["estado"] for f in filas))
    print(f"Escrito {SALIDA.relative_to(ROOT)} ({len(filas)} filas)")


def cargar_usables(path: Path = SALIDA) -> dict:
    """{(id_obra, binomio impreso): fila} de las grafías que compilar_regionales.py debe cruzar."""
    if not path.exists():
        return {}
    out = {}
    with path.open(encoding="utf-8") as fh:
        for r in csv.DictReader(l for l in fh if not l.startswith("#")):
            dec = (r.get("decision") or "").strip()
            if dec not in ("", "rechazar", "aceptar"):
                raise ValueError(f"grafias_obras_regionales.csv: decision no válida «{dec}» en {r['id_obra']}")
            if (r["estado"] == "asumida" and dec != "rechazar") or dec == "aceptar":
                out[(r["id_obra"], r["nombre_impreso"])] = r
    return out


if __name__ == "__main__":
    main()
