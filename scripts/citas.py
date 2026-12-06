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
    return p
