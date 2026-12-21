# -*- coding: utf-8 -*-
"""
citas.py
========
Estilo de cita del proyecto: el botánico de Acta Botanica Venezuelica y Ernstia (decisión del autor,
2026-12-06). Es la ÚNICA definición del estilo: la usan los scripts que generan citas
(citas_protologos.py) y el verificador (verificar_curacion.py, C4).

Formas (con ejemplos de las propias fuentes del proyecto):
  Artículo   Lárez, A., E. Prada & C. Lárez. 2011. Título. Acta Bot. Venez. 34(2): 289-319.
             (+ « https://doi.org/…» si tiene DOI)
  Libro      Duno de Stefano, R., G. Aymard & O. Huber (eds.). 2007. Título. Editorial, Ciudad. 738 pp.
  Capítulo   Huber, O. & M. A. Oliveira-Miranda. 2010. Título. Pp. 29-89. En: J. P. Rodríguez,
             F. Rojas-Suárez & D. Giraldo Hernández (eds.), Libro. Editorial, Ciudad.
  Protólogo en obra antigua (abreviatura TL-2 de IPNI):
             Kunth, C. S. 1816. Xyris vivipara. Pp. 255. En: A. von Humboldt, A. Bonpland & C. S. Kunth,
             Nov. Gen. Sp. 1. …  (el detalle de cada caso va en data-curacion/citas_protologos.csv)
  Base de datos  POWO. 2026. Plants of the World Online. Royal Botanic Gardens, Kew. https://… (consultado: …).

Reglas:
  - Primer autor «Apellido, I. I.»; los demás «I. I. Apellido»; el último unido con « & ».
    Más de AUTORES_MAX autores: los tres primeros y « et al.» (convención del proyecto).
  - Año sin paréntesis, seguido de punto. Año impreso distinto del nominal: «2020 [2021]».
  - Revista abreviada según BPH-2 (IPNI) o, si IPNI no la registra, NLM o la propia revista:
    data-curacion/abreviaturas_revistas.csv (titulo → abreviatura, con su fuente).
  - Volumen(número): páginas, con guion simple («289-319»). DOI como https://doi.org/…
"""
from __future__ import annotations

import csv
import html
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ABREVIATURAS = ROOT / "data-curacion" / "abreviaturas_revistas.csv"
AUTORES_MAX = 10


def _clave(t: str) -> str:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def abreviaturas() -> dict[str, tuple[str, str]]:
    """{clave del título completo: (abreviatura, fuente)}."""
    with ABREVIATURAS.open("r", encoding="utf-8-sig", newline="") as f:
        filas = csv.DictReader(l for l in f if not l.startswith("#"))
        return {_clave(r["titulo"]): (r["abreviatura"], r["fuente"]) for r in filas}


def abreviar(titulo: str, tabla: dict | None = None) -> str | None:
    tabla = tabla if tabla is not None else abreviaturas()
    r = tabla.get(_clave(titulo))
    return r[0] if r else None


def iniciales(nombre: str) -> str:
    """«Carl J.» → «C. J.»; «Jean-Pierre» → «J.-P.»; «EJ» → «E. J.»."""
    nombre = nombre.replace(".", ". ").strip()
    partes = []
    for p in nombre.split():
        if re.fullmatch(r"[A-ZÁÉÍÓÚÑÄÖÜ]{2,3}", p):          # «EJ» (iniciales pegadas, mayúsculas)
            partes += [c + "." for c in p]
        elif "-" in p:
            partes.append("-".join(s[0] + "." for s in p.split("-") if s))
        elif p:
            partes.append(p[0] + ".")
    return " ".join(partes)


def autores(lista: list[tuple[str, str]]) -> str:
    """[(apellido, nombre)] → «Apellido, I., I. Apellido & I. Apellido»."""
    if not lista:
        return ""
    corto = len(lista) > AUTORES_MAX
    lista = lista[:3] if corto else lista
    fmt = [f"{lista[0][0]}, {iniciales(lista[0][1])}".rstrip(", ")]
    fmt += [f"{iniciales(n)} {a}".strip() for a, n in lista[1:]]
    if corto:
        return ", ".join(fmt) + " et al."
    return fmt[0] if len(fmt) == 1 else ", ".join(fmt[:-1]) + " & " + fmt[-1]


def limpiar_titulo(t: str) -> str:
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    return re.sub(r"\s+", " ", t).strip().rstrip(".")


def articulo(aut: str, anio: str, titulo: str, revista: str, vol: str = "", num: str = "",
             pags: str = "", doi: str = "") -> str:
    fuente = revista
    if vol:
        fuente += f" {vol}" + (f"({num})" if num else "")
    if pags:
        fuente += f": {pags.replace('–', '-').replace('—', '-')}"
    cita = f"{aut.rstrip('.')}. {anio}. {limpiar_titulo(titulo)}. {fuente}."
    return cita + (f" https://doi.org/{doi}" if doi else "")


def desde_crossref(m: dict, tabla: dict | None = None) -> tuple[str, list[str]]:
    """Cita botánica a partir de un registro «message» de la API de Crossref. Devuelve (cita, avisos)."""
    avisos = []
    aut = autores([(a.get("family", ""), a.get("given", "")) for a in m.get("author", []) if a.get("family")])
    if not aut:
        avisos.append("Crossref sin autores")
    partes = (m.get("published-print") or m.get("issued") or {}).get("date-parts", [[None]])[0]
    anio = str(partes[0]) if partes and partes[0] else ""
    revista = (m.get("container-title") or [""])[0]
    abrev = abreviar(revista, tabla)
    if not abrev:
        avisos.append(f"revista sin abreviatura en abreviaturas_revistas.csv: «{revista}»")
    pags = m.get("page") or m.get("article-number") or ""
    if not pags:
        avisos.append("Crossref sin páginas")
    cita = articulo(aut, anio, (m.get("title") or [""])[0], abrev or revista, m.get("volume", ""),
                    m.get("issue", ""), pags, m.get("DOI", "").lower() if m.get("DOI") else "")
    return cita, avisos


# --- Cita en el texto --------------------------------------------------------------------
_CORTE_ANIO = re.compile(r"(?:^|\s)((?:1[6-9]|20)\d\d(?:-\d{2,4})?[a-z]?(?: \[(?:1[6-9]|20)\d\d\])?|s\. f\.(?: [a-z])?)\.?(?:\s|$)")
_MAY = "A-ZÁÉÍÓÚÑÜÖ"
_INICIALES = re.compile(rf"^(?:[{_MAY}][a-z]?\.-?\s?|d[aeo]s? (?=[{_MAY}]\.))+")
# Inicial del segundo apellido («Díaz P., W. A.», «A. Lárez R.»): la cita en el texto no la lleva
_INICIAL_FINAL = re.compile(rf"(?<=[a-záéíóúñü])(?<! d[aeo])(?<! dos) (?:[{_MAY}][a-z]?\.)(?: [{_MAY}]\.)*(?=,|$| &| \(eds)")


def partes_autores(cita: str) -> tuple[str, str]:
    """(autores, año) de una cita completa; («», «») si no tiene año."""
    m = _CORTE_ANIO.search(cita)
    return (cita[:m.start()].strip(), m.group(1)) if m else ("", "")


def corta(cita: str) -> str:
    """Cita narrativa que corresponde a una cita completa: «Autor (año)», «Autor & Autor (año)» o, con
    tres autores o más, «Autor et al. (año)». Es la única forma admitida (verificar_curacion.py, C4)."""
    aut, anio = partes_autores(cita)
    if not aut:
        return ""
    aut = re.sub(r"\s*\(eds?\.\)\.?$", "", aut)
    lista = re.split(rf", (?=[{_MAY}][a-z]?\.)| & ", aut)
    primero = lista[0].split(",")[0].rstrip(".")
    n = max(1, len(lista) - 1) if " & " in aut or len(lista) > 1 else 1
    if "et al" in aut or n > 2:
        return f"{re.sub(r' et al$', '', primero)} et al. ({anio})"
    if n == 2:
        return f"{primero} & {_INICIALES.sub('', lista[2]).rstrip('.')} ({anio})"
    return f"{primero} ({anio})"


def revisar_autores(cita: str) -> list[str]:
    """Problemas que impiden que la cita en el texto coincida con la lista de referencias."""
    aut, _ = partes_autores(cita)
    p = []
    if "†" in aut:
        p.append("signo «†» en los autores")
    if _INICIAL_FINAL.search(re.sub(r"\.$", ".", aut)):
        p.append("inicial del segundo apellido en los autores")
    if re.search(rf"[{_MAY}]\.[{_MAY}]\.", aut.replace("U.S. Geological", "")):
        p.append("iniciales sin espacio")
    if re.search(r", pp\. \d|\bIn: ", cita):
        p.append("capítulo: va «Título. Pp. 1-10. En: …»")
    return p



# --- Notas que se publican ---------------------------------------------------------------
_PREFIJO_OBRA = re.compile(rf"^((?:Cerro )?[{_MAY}][^\d;:.(«]{{2,70}}?(?: et al\.)?) ((?:1[89]|20)\d\d)[a-z]?(?: \[\d{{4}}\])?(?:, | (?=\())")


def nota_publica(nota: str, cita: str = "") -> str:
    """Nota de curación tal como la lee el público: sin menciones a quién o con qué se preparó la fila, sin la
    fecha de las decisiones y, si se da la cita de la obra a la que acompaña, sin repetirla al principio
    («Díaz & Rosales 2006, Tabla 1 (PDF p. 5)» → «Tabla 1 (PDF p. 5)»). Los CSV conservan la nota entera."""
    t = (nota or "").strip()
    t = re.sub(r"\s*(?:Transcrito por Antigravity|Revisión de Claude Code)[^.;|]*(?:\.|(?=[;|]|$))", "", t)
    t = re.sub(r"\s*\([Dd]ecisión del autor(?:, [\d-]+)?\)", "", t)
    t = re.sub(r"que la decisión del autor (para [^()]*?) \([\d-]+\)", r"que \1", t)
    t = re.sub(r"decisión del autor,? ?[\d-]+: ", "", t)
    t = re.sub(r"(?:, | por )decisión del autor(?: \([\d-]+\)|, [\d-]+)?", "", t)
    t = re.sub(r"\s*Decisión del autor(?: \([\d-]+\)|, [\d-]+)?(?::\s*(\w)|\.?)",
               lambda m: f" {m.group(1).upper()}" if m.group(1) else "", t)
    if cita and " · " in t:   # varias lecturas de la misma obra
        return " · ".join(nota_publica(x, cita) for x in t.split(" · "))
    if cita:
        aut, anio = partes_autores(cita)
        m = _PREFIJO_OBRA.match(t)
        if m and (m.group(2) in anio or _clave(m.group(1)).split()[0] == _clave(aut).split()[0]):
            t = t[m.end():]
            t = re.sub(r"^\((PDF )?(pp?\. [^()]*)\)", lambda x: x.group(2) + (" del PDF" if x.group(1) else ""), t)
            t = t[:1].upper() + t[1:] if not t.startswith("p") else t
    t = re.sub(r"\.\)\.", ".)", re.sub(r"\s+([.;,)])", r"\1", re.sub(r"\.{2,}", ".", t)))
    return re.sub(r"\s{2,}", " ", t).strip(" ;")


# --- Revisión de una cita ya escrita ------------------------------------------------------
_APA_ANIO = re.compile(r"^[^.(]{2,200}?\(\s*\d{4}[a-z]?(?:\s*\[\d{4}\])?\s*\)\.")   # «Autor, A. (2008).»
_ANIO = re.compile(r"(?:^|\.\s|\)\s)((?:1[6-9]|20)\d\d(?:-\d{2,4})?[a-z]?(?: \[(?:1[6-9]|20)\d\d\])?)\.(?:\s|$)")


def revisar(cita: str, tabla: dict | None = None) -> list[str]:
    """Problemas de estilo de una cita (lista vacía = conforme). No juzga si los datos son ciertos:
    eso se comprueba contra la obra (columna de verificación de cada tabla de citas)."""
    tabla = tabla if tabla is not None else abreviaturas()
    p = []
    c = cita.strip()
    if not c:
        return ["cita vacía"]
    if _APA_ANIO.match(c):
        p.append("año entre paréntesis (estilo APA): va «Autor. Año.»")
    if not _ANIO.search(c) and "s. f." not in c:
        p.append("sin año «. AAAA.»")
    if re.search(r"\bdoi:\s*10\.", c, re.I) or re.search(r"https?://dx\.doi\.org/", c):
        p.append("DOI como https://doi.org/…")
    if re.search(r"\d–\d", c):
        p.append("rango con raya «–»: va guion «-»")
    for clave, (abrev, fuente) in tabla.items():
        # Título completo (o abreviatura no normalizada) de una revista que tiene abreviatura
        # (no aplica si título = abreviatura)
        if _clave(abrev) == clave or len(clave) < 12:
            continue
        if clave in _clave(c) and _clave(abrev) not in _clave(c):
            que = "abreviatura no normalizada" if fuente.startswith("variante") else "revista sin abreviar"
            p.append(f"{que}: va «{abrev}»")
    return p + revisar_autores(c)
