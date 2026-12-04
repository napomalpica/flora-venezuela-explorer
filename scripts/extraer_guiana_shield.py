# -*- coding: utf-8 -*-
"""
extraer_guiana_shield.py
========================
Lista venezolana, CON ESTADO POR ESPECIE, del
  Funk, V., T. Hollowell, P. Berry, C. Kelloff & S. N. Alexander. 2007. Checklist of the
  Plants of the Guiana Shield (Venezuela: Amazonas, Bolívar, Delta Amacuro; Guyana, Surinam,
  French Guiana). Contr. U.S. Natl. Herb. 55: 1-584.

Cada nombre aceptado del Checklist va en una línea con columnas de distribución a la
derecha: AM, BO, DA (Venezuela), GU, SU, FG. Los códigos son texto del PDF (no OCR) y están
en la misma línea que el nombre (misma coordenada y). Aquí:
  - en las páginas bien alineadas se toman los nombres con al menos un código venezolano;
  - un código con «?» (p. ej. «BO?») es dudoso: NO va a `estados`, se anota en `notas`;
  - las notas entre corchetes del libro (p. ej. «[Mt. Roraima]») pasan a `notas` con la página.

PÁGINAS DESALINEADAS. En algunas páginas la maquetación del libro desplazó la columna de
códigos respecto a los nombres. Se detectan porque aparece una fila de códigos en una línea
que no es un nombre aceptado: vacía, continuación de un nombre largo, o un sinónimo («=Nombre»).
En esas páginas el código de una línea puede ser de otra especie, así que TODOS sus nombres
aceptados (con o sin código venezolano en su línea) van a data-curacion/guiana_shield_revision.csv,
con todos los códigos leídos en su línea. No se cuentan hasta que su `decision` lo diga.

guiana_shield_revision.csv
  pagina, nombre_original, codigos_leidos_en_su_linea, motivo, decision, nota_revision
  decision (cualquier otro valor detiene el script con ValueError):
    ""               pendiente: no se escribe en la salida;
    aceptar          se usan los códigos venezolanos leídos en su línea (error si no hay ninguno firme);
    estados: AM BO   estados verificados en la imagen del PDF (AM, BO, DA; «?» = dudoso, va a notas);
    excluir          no se escribe en la salida.
  Toda decisión no vacía necesita `nota_revision` (qué se vio en la página). Al regenerar el
  archivo se conservan decision y nota_revision (clave: pagina + nombre_original); las filas
  antiguas que ya no aparezcan se informan.

Salida: data-fuentes/regionales/csv/guiana_shield_venezuela_funk_2007.csv
(nombre_original, estados, alt_min, alt_max, notas), el formato que lee
scripts/compilar_regionales.py; la altitud se deja vacía (el Checklist no da altitudes).

Uso:
  python scripts/extraer_guiana_shield.py <checklist.pdf> [--salida ruta.csv] [--revision ruta.csv]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import re
from collections import Counter
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
SALIDA = ROOT / "data-fuentes" / "regionales" / "csv" / "guiana_shield_venezuela_funk_2007.csv"
REVISION = ROOT / "data-curacion" / "guiana_shield_revision.csv"

# PDF con el que se verificaron las decisiones de guiana_shield_revision.csv (584 págs.)
SHA256_VERIFICADO = "9a568e61cc031c8adbabb2249d228300918d6ff6669ae7176212b71759450f58"

VEN = ("AM", "BO", "DA")
RE_COD = re.compile(r"^(AM|BO|DA|GU|SU|FG)(\?)?$")
X_COD = 285          # x mínima de la columna de códigos (págs. impares ≈ 298, pares ≈ 315)
TOL_Y = 2.5          # tolerancia vertical para agrupar palabras de una línea
RE_NOMBRE = re.compile(r"^[A-Z][a-zë\-]+ (?:\? )?(?:×\s?)?[a-zë\-]+")
RE_FAMILIA = re.compile(r"^[A-Z]+ACEAE\b")
MOTIVO = "Página con la columna de distribución desalineada en el libro: el código leído puede ser de otra especie"
COLS_REV = ["pagina", "nombre_original", "codigos_leidos_en_su_linea", "motivo", "decision", "nota_revision"]
COLS_OUT = ["nombre_original", "estados", "alt_min", "alt_max", "notas"]


GAP_PALABRA = 0.25    # separación entre letras (en tamaños de letra) que marca un espacio


def palabras(page):
    """Palabras (x0, y0, x1, y1, texto) reconstruidas desde las LETRAS del PDF (rawdict).
    No se usa page.get_text("words"): su agrupación de letras cambia entre versiones de PyMuPDF
    (p. ej. «Glea son», «Cord ia»), y el resultado debe ser el mismo en cualquier equipo.
    Regla fija: hay espacio si el PDF trae un carácter de espacio o si el hueco entre dos letras
    de la misma línea supera GAP_PALABRA × tamaño de letra. Probado: con esta regla la salida es
    idéntica a la verificada con PyMuPDF 1.28.6 (10.812 nombres; revisión de 231)."""
    out = []
    # TEXT_INHIBIT_SPACES: sin espacios sintéticos de MuPDF (heurística que varía entre versiones);
    # solo cuentan los espacios del propio PDF y la regla de hueco de aquí.
    flags = (pymupdf.TEXTFLAGS_RAWDICT | pymupdf.TEXT_INHIBIT_SPACES) & ~pymupdf.TEXT_PRESERVE_IMAGES
    for b in page.get_text("rawdict", flags=flags)["blocks"]:
        for l in b.get("lines", []):
            letras = [(ch["bbox"], ch["c"], sp["size"]) for sp in l["spans"] for ch in sp["chars"]]
            letras.sort(key=lambda t: t[0][0])
            cur = None
            for (x0, y0, x1, y1), c, size in letras:
                if c.isspace():
                    if cur:
                        out.append(tuple(cur)); cur = None
                    continue
                if cur and x0 - cur[2] > GAP_PALABRA * size:
                    out.append(tuple(cur)); cur = None
                if cur:
                    cur[2] = max(cur[2], x1); cur[1] = min(cur[1], y0); cur[3] = max(cur[3], y1); cur[4] += c
                else:
                    cur = [x0, y0, x1, y1, c]
            if cur:
                out.append(tuple(cur))
    return out


def lineas(page):
    """Agrupa las palabras de la página en líneas por coordenada y."""
    out = []
    for w in sorted(palabras(page), key=lambda w: (round(w[1], 1), w[0])):
        if out and abs(out[-1][0] - w[1]) <= TOL_Y:
            out[-1][1].append(w)
        else:
            out.append([w[1], [w]])
    return out


def es_sinonimo(texto: str) -> bool:
    """«Nombre Autor =Aceptado»: el «=» fuera de corchetes (los aceptados pueden llevar «[=…]»)."""
    return "=" in re.sub(r"\[[^\]]*\]?", "", texto)


def leer_paginas(pdf: Path):
    """Por página: lista de (texto, códigos, tipo); tipo ∈ {aceptado, sinonimo, otro}.
    Dentro de la página, lo que sigue a «SYNONYMS AND MISIDENTIFICATIONS» o «REFERENCES» no es
    aceptado hasta el siguiente encabezado de familia."""
    doc = pymupdf.open(pdf)
    paginas = {}
    for i in range(doc.page_count):
        seccion, filas = "lista", []
        for _, ws in lineas(doc[i]):
            ws = sorted(ws, key=lambda w: w[0])
            texto = " ".join(w[4] for w in ws if w[0] < X_COD).strip()
            cods = [w[4] for w in ws if w[0] >= X_COD and RE_COD.match(w[4])]
            compacto = texto.replace(" ", "")
            if compacto.upper().startswith("SYNONYMS"):
                seccion = "sinonimos"
            elif re.match(r"^(GENERAL)?REFERENCES", compacto):
                seccion = "referencias"
            elif RE_FAMILIA.match(compacto):
                seccion = "lista"
            if texto.startswith("Checklist of") or not RE_NOMBRE.match(texto):
                tipo = "otro"                      # cabecera, autores, continuación, línea vacía
            elif es_sinonimo(texto):
                tipo = "sinonimo"
            elif seccion == "lista" or cods:
                # una línea con códigos es un nombre de la lista aunque el encabezado de su
                # sección (subfamilia, familia con otro formato) no se haya reconocido
                tipo = "aceptado"
            else:
                tipo = "sinonimo"                  # p. ej. «[not in flora area]» bajo SYNONYMS
            filas.append((texto, cods, tipo))
        paginas[i + 1] = filas
    return paginas


def notas_base(pag: int, texto: str) -> list[str]:
    return [f"Funk et al. 2007, p. {pag}"] + [f"nota del libro: {n}" for n in re.findall(r"\[[^\]]*\]", texto)]


def fila_salida(pag, texto, cods, extra=None):
    """Fila del CSV de salida a partir de códigos (firmes a `estados`, «?» a `notas`)."""
    ven = [c for c in cods if c.rstrip("?") in VEN]
    seguros = sorted({c for c in ven if not c.endswith("?")})
    dudosos = sorted({c.rstrip("?") for c in ven if c.endswith("?")} - set(seguros))
    notas = notas_base(pag, texto)
    if dudosos:
        notas.append("registro dudoso («?») en " + " ".join(dudosos) + "; no se cuenta")
    if extra:
        notas.append(extra)
    return {"nombre_original": texto, "estados": " ".join(seguros), "alt_min": "", "alt_max": "",
            "notas": " · ".join(notas)}


RE_DEC_ESTADOS = re.compile(r"^estados:\s*((?:(?:AM|BO|DA)\??)(?:\s+(?:AM|BO|DA)\??)*)$")


def resolver(rev: dict) -> dict | None:
    """Aplica la decisión de una fila de revisión. None = no se escribe (pendiente o excluida)."""
    dec, nota = (rev.get("decision") or "").strip(), (rev.get("nota_revision") or "").strip()
    pag, texto = int(rev["pagina"]), rev["nombre_original"]
    donde = f"p. {pag}, «{texto}»"
    if not dec:
        return None
    if not nota:
        raise ValueError(f"{donde}: decisión «{dec}» sin nota_revision")
    extra = f"revisión p. {pag}: {nota}"
    if dec == "excluir":
        return None
    if dec == "aceptar":
        cods = rev["codigos_leidos_en_su_linea"].split()
        if not any(c in VEN for c in cods):
            raise ValueError(f"{donde}: «aceptar» sin ningún código venezolano firme en su línea ({' '.join(cods) or 'vacía'})")
        return fila_salida(pag, texto, cods, extra)
    m = RE_DEC_ESTADOS.match(dec)
    if m:
        f = fila_salida(pag, texto, m.group(1).split(), extra)
        if not f["estados"]:
            raise ValueError(f"{donde}: «{dec}» no deja ningún estado firme; use «excluir»")
        return f
    raise ValueError(f"{donde}: decisión no válida «{dec}» (use aceptar, excluir o «estados: AM BO DA»)")


def leer_revision(ruta: Path) -> dict:
    if not ruta.exists():
        return {}
    with ruta.open(encoding="utf-8-sig", newline="") as fh:
        return {(r["pagina"].strip(), r["nombre_original"]): r for r in csv.DictReader(fh)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf", type=Path)
    ap.add_argument("--salida", type=Path, default=SALIDA)
    ap.add_argument("--revision", type=Path, default=REVISION)
    a = ap.parse_args()

    huella = hashlib.sha256(a.pdf.read_bytes()).hexdigest()
    if huella != SHA256_VERIFICADO:
        print(f"ATENCIÓN: este PDF no es el verificado (sha256 {huella[:12]}… ≠ {SHA256_VERIFICADO[:12]}…). "
              "Las páginas y decisiones de la revisión se comprobaron con otro archivo: revise el resultado.")
    paginas = leer_paginas(a.pdf)
    # Página desalineada: fila de códigos en una línea vacía, de continuación o de sinónimo
    malas = {p: [(t, c) for t, c, tipo in filas if c and tipo in ("otro", "sinonimo")] for p, filas in paginas.items()}
    malas = {p: v for p, v in malas.items() if v}

    salida, solo_dudosas, otros_txt = [], [], Counter()
    for p, filas in paginas.items():
        if p in malas:
            continue
        for texto, cods, tipo in filas:
            if tipo != "aceptado" or not any(c.rstrip("?") in VEN for c in cods):
                continue
            f = fila_salida(p, texto, cods)
            (salida if f["estados"] else solo_dudosas).append(f | {"_pag": p, "_cods": cods})

    # Revisión: todos los nombres aceptados de las páginas desalineadas
    previas = leer_revision(a.revision)
    revision, vistas = [], set()
    for p in sorted(malas):
        for texto, cods, tipo in paginas[p]:
            if tipo != "aceptado":
                continue
            k = (str(p), texto)
            vistas.add(k)
            old = previas.get(k, {})
            revision.append({"pagina": p, "nombre_original": texto, "codigos_leidos_en_su_linea": " ".join(cods),
                             "motivo": MOTIVO, "decision": (old.get("decision") or "").strip(),
                             "nota_revision": (old.get("nota_revision") or "").strip()})
    huerfanas = [k for k, r in previas.items() if k not in vistas and (r.get("decision") or "").strip()]
    if huerfanas:
        raise ValueError("decisiones de revisión cuyo nombre ya no se lee en el PDF: "
                         + "; ".join(f"p. {p} «{n}»" for p, n in huerfanas))

    resueltas = [(r, resolver(r)) for r in revision]   # valida todas antes de escribir nada
    with a.revision.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS_REV, lineterminator="\n")
        w.writeheader()
        w.writerows(revision)
    escritas = [f for _, f in resueltas if f]
    with a.salida.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS_OUT, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(salida + escritas)

    dec = Counter((r["decision"].split(":")[0] or "pendiente") for r in revision)
    todas = salida + escritas
    n_est = Counter(c for f in todas for c in f["estados"].split())
    rel = a.salida.relative_to(ROOT) if a.salida.is_relative_to(ROOT) else a.salida
    print(f"{rel}: {len(todas):,} nombres con estado venezolano (AM {n_est['AM']:,} · BO {n_est['BO']:,} · DA {n_est['DA']:,})")
    print(f"  omitidos por tener solo códigos dudosos («?»): {len(solo_dudosas)}"
          + (": " + "; ".join(f"{f['nombre_original']} ({' '.join(f['_cods'])}, p. {f['_pag']})" for f in solo_dudosas[:10]) if solo_dudosas else ""))
    print(f"  páginas desalineadas: {sorted(malas)}")
    for p, v in sorted(malas.items()):
        print(f"    p. {p}: códigos fuera de un nombre aceptado en {len(v)} línea(s), p. ej. «{v[0][0][:50]}» {' '.join(v[0][1])}")
    print(f"  revisión ({a.revision.name}): {len(revision)} nombres aceptados · decisiones: "
          + ", ".join(f"{k} {n}" for k, n in sorted(dec.items())) + f" · escritos en la salida: {len(escritas)}")


if __name__ == "__main__":
    main()
