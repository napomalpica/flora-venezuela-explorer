# -*- coding: utf-8 -*-
"""
extraer_catalogo_monagas.py
===========================
Lista de especies, con su altitud en el estado y los municipios de sus ejemplares, del Anexo 1
(material suplementario, pp. MS1-MS191) de

  Lárez Rivas, A., Á. Fernández, E. Prada Andrade & R. Gonto. 2025. Catálogo de las plantas
  vasculares del estado Monagas, Venezuela. Saber 37: 100-131. https://doi.org/10.5281/zenodo.18764088
  Material suplementario: https://doi.org/10.5281/zenodo.18764092 (CC BY 4.0)

Estructura de cada entrada (Metodología, p. 113, y el propio anexo):
  - nombre en cursiva con su autor en redonda (encabezado de la entrada);
  - nombre común en la zona (opcional, línea en redonda);
  - hábito, hábitat y altitud («… 950 m snm», «1200-1650 m snm»): altitud de la especie en Monagas;
  - ejemplares por municipio («Caripe: J. A. Steyermark 62321 (VEN); Piar: …»), o bien
    «Especie citada en el Nuevo Catálogo de la Flora Vascular de Venezuela (2008)» cuando la obra no
    cita ejemplar propio;
  - «Endémica de Venezuela.» si lo es según la obra.

Reglas (las del proyecto para obras que repiten otras fuentes; precedente: Aymard 2017):
  - Las entradas sin ejemplar, solo «citada en el Nuevo Catálogo», NO se toman: repiten el Catálogo,
    que el portal ya usa por separado, y no aportan evidencia propia. Se cuentan.
  - Las demás entradas dan el estado MO (la obra es el catálogo del estado entero) y la altitud impresa.
    Si los únicos ejemplares son «entre Acosta (Monagas) y Montes (Sucre)», se anota: la obra los
    incluye en la flora de Monagas, pero el lugar está en el límite con Sucre.
  - El endemismo de la obra no se usa (POWO manda); se guarda para auditoría.

Salida: data-fuentes/regionales/csv/catalogo_monagas_larez_2025.csv con las columnas de
scripts/compilar_regionales.py (nombre_original, estados, alt_min, alt_max, notas) y, solo para
auditoría, municipios, nombre_comun y endemica_segun_obra (el compilador no las lee).

Uso:
  python scripts/extraer_catalogo_monagas.py [pdf] [--salida ruta.csv]
"""
from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

import pymupdf

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from territorio import TECHO_ALTITUD_M  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PDF = (ROOT / "data-fuentes" / "biblioteca_referencia" / "literatura_cientifica_ve"
       / "Larez_Rivas_2025_Monagas_Material_Suplementario.pdf")
SALIDA = ROOT / "data-fuentes" / "regionales" / "csv" / "catalogo_monagas_larez_2025.csv"
COLS = ["nombre_original", "estados", "alt_min", "alt_max", "notas", "municipios", "nombre_comun",
        "endemica_segun_obra"]
CITA = "Lárez Rivas et al. 2025"

# Los 13 municipios que nombra la obra (p. 102), con las grafías del anexo
MUNICIPIOS = ["Acosta", "Aguasay", "Bolívar", "Caripe", "Cedeño", "Maturín", "Libertador", "Piar",
              "Punceres", "Santa Bárbara", "Sotillo", "Uracoa", "Ezequiel Zamora"]
LIMITE_SU = re.compile(r"Entre Acosta \(Monagas\) y Montes \(Sucre\)", re.I)
# municipio al empezar un grupo de ejemplares: «Caripe: …», y las erratas del anexo «Caripe. …», «Caripe; …»
MUNI = re.compile(r"(?:^|[;.]\s*|\bentre\s+|\by\s+)(" + "|".join(map(re.escape, MUNICIPIOS)) + r")\b"
                  r"(?=\s*[:;.,]\s*[A-Z]|[^:;]{0,40}:)", re.M)
CABECERA = re.compile(r"^([A-Z][a-zë]+)\s+(×\s?)?([a-zë][a-zë\-]+)")
INFRA = re.compile(r"\b(var|subsp|f)\.\s+([a-zë][a-zë\-]+)")
ALT = re.compile(r"(\d{1,2}\.\d{3}|\d{1,4})(?:\s*[-–]\s*(\d{1,2}\.\d{3}|\d{1,4}))?\s*m\s*snm", re.I)
SOLO_CATALOGO = re.compile(r"Especie citada en el Nuevo Cat[aá]logo", re.I)
ENDEMICA = re.compile(r"End[eé]mica de Venezuela", re.I)
RUIDO = re.compile(r"^(L[ÁA]REZ-RIVAS et al\.|Saber, Universidad|Cat[aá]logo de las plantas vasculares|MS \d+$|ISSN"
                   r"|REVISI[ÓO]N$|AGROBIOLOG[ÍI]A$)")
NO_EPITETO = {"de", "del", "la", "las", "los", "y", "et", "en"}
SP = re.compile(r"^[A-Z][a-zë]+\s+(sp|spp)\.?(\s|$)")
FAMILIA = re.compile(r"^[A-Z]{4,}(?:ACEAE|AE)\b|^(PTERIDOPHYTA|GYMNOSPERMAE|DICOTYLEDONAE|MONOCOTYLEDONAE|LYCOPHYTA)\b")
NO_NOMBRE = re.compile(r"\d|\bet al\b|\sy\s|s/n|\(")


def _n(t: str) -> int:
    return int(t.replace(".", ""))


def lineas(pdf: Path):
    """(página, texto, ¿empieza en cursiva?, texto en cursiva inicial) por línea, sin cabeceras."""
    doc = pymupdf.open(pdf)
    for i, pag in enumerate(doc):
        for b in pag.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                spans = [s for s in l["spans"] if s["text"].strip()]
                if not spans:
                    continue
                txt = re.sub(r"\s+", " ", "".join(s["text"] for s in l["spans"])).strip()
                if RUIDO.match(txt):
                    continue
                cursiva = "Italic" in spans[0]["font"] and "Bold" not in spans[0]["font"]
                yield i + 1, txt, cursiva, spans[0]["text"].strip()


def es_cabecera(txt: str, cursiva: bool, primera: str) -> bool:
    if not cursiva:
        return False
    m = CABECERA.match(primera)
    if SP.match(primera):
        return True     # «Juncus sp.»: es una entrada (se cuenta aparte, no se toma)
    return (bool(m) and m.group(3) not in NO_EPITETO and not NO_NOMBRE.search(primera)
            and not primera.endswith(","))


def entradas(pdf: Path):
    cur = None
    for pag, txt, cursiva, primera in lineas(pdf):
        if FAMILIA.match(txt) and not cursiva:
            if cur:
                yield cur
            cur = None
            continue
        if es_cabecera(txt, cursiva, primera):
            if cur:
                yield cur
            cur = {"pagina": pag, "cabecera": txt, "lineas": []}
        elif cur:
            cur["lineas"].append(txt)
    if cur:
        yield cur


def procesar(e: dict) -> dict:
    if SP.match(e["cabecera"]):
        return {"sp": True, "pagina": e["pagina"], "cabecera": e["cabecera"]}
    m = CABECERA.match(e["cabecera"])
    gen, ep = m.group(1), m.group(3)
    hib = "× " if m.group(2) else ""
    inf = INFRA.search(e["cabecera"][m.end():])
    nombre = f"{gen} {hib}{ep}" + (f" {inf.group(1)}. {inf.group(2)}" if inf else "")
    cuerpo = "\n".join(e["lineas"])
    # la línea descriptiva (hábito, hábitat, altitud) es la primera que no es un ejemplar ni una marca
    desc = [l for l in e["lineas"] if not MUNI.search(l) and not LIMITE_SU.search(l)
            and not SOLO_CATALOGO.search(l) and not ENDEMICA.search(l)]
    alts = [(_n(a), _n(b) if b else _n(a)) for a, b in ALT.findall(" ".join(desc))]
    amin = min((a for a, _ in alts), default=None)
    amax = max((b for _, b in alts), default=None)
    munis = sorted({x.group(1) for x in MUNI.finditer(cuerpo)})
    limite = bool(LIMITE_SU.search(cuerpo))
    # nombre común: línea en redonda, antes de la descriptiva, sin punto final ni cifras
    comun = ""
    if e["lineas"] and len(e["lineas"]) > 1 and not re.search(r"[.\d:]", e["lineas"][0]):
        comun = e["lineas"][0]
    return {
        "pagina": e["pagina"], "cabecera": e["cabecera"], "nombre": nombre,
        "solo_catalogo": bool(SOLO_CATALOGO.search(cuerpo)) and not munis and not limite,
        "alt_min": amin, "alt_max": amax, "municipios": munis, "limite_su": limite,
        "endemica": bool(ENDEMICA.search(cuerpo)), "comun": comun, "sp": False,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf", nargs="?", default=str(PDF))
    ap.add_argument("--salida", default=str(SALIDA))
    a = ap.parse_args()
    filas, solo_cat, sin_alt, n_sp = [], 0, 0, 0
    for e in entradas(Path(a.pdf)):
        r = procesar(e)
        if r["sp"]:
            n_sp += 1
            continue
        if r["solo_catalogo"]:
            solo_cat += 1
            continue
        notas = [f"{CITA}, p. MS{r['pagina']}"]
        if r["limite_su"] and not r["municipios"]:
            notas.append("la obra solo cita ejemplares «entre Acosta (Monagas) y Montes (Sucre)», en el límite con Sucre")
        # Una altitud imposible en Venezuela es una errata de la obra: no se corrige sola (regla del
        # proyecto); la fila queda sin altitud y la nota lo dice (p. ej. Lygodium volubile, «6150 m snm», p. MS8)
        if r["alt_max"] is not None and r["alt_max"] > TECHO_ALTITUD_M:
            notas.append(f"la obra imprime {r['alt_min']}-{r['alt_max']} m snm, imposible en Venezuela "
                         f"(máximo {TECHO_ALTITUD_M} m): errata de la obra, no se usa")
            r["alt_min"] = r["alt_max"] = None
        sin_alt += r["alt_min"] is None
        filas.append({
            "nombre_original": r["cabecera"], "estados": "MO",
            "alt_min": "" if r["alt_min"] is None else r["alt_min"],
            "alt_max": "" if r["alt_max"] is None else r["alt_max"],
            "notas": "; ".join(notas), "municipios": " ".join(r["municipios"]),
            "nombre_comun": r["comun"], "endemica_segun_obra": "sí" if r["endemica"] else "",
        })
    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    with open(a.salida, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(filas)
    total = len(filas) + solo_cat + n_sp
    print(f"Entradas leídas: {total} (la obra declara 3.050 especies + subcategorías, p. 116)")
    print(f"  con ejemplar propio: {len(filas)} -> {a.salida}")
    print(f"  solo «citada en el Nuevo Catálogo» (no se toman): {solo_cat}")
    print(f"  «sp.» sin determinar (no se toman): {n_sp}")
    print(f"  nombres repetidos en el anexo: {len(filas) - len({x['nombre_original'] for x in filas})}")
    print(f"  con ejemplar y sin altitud impresa: {sin_alt}")
    print(f"  endémicas según la obra: {sum(1 for x in filas if x['endemica_segun_obra'])} (la obra dice 96, p. 116)")
    print(f"  con nombre común: {sum(1 for x in filas if x['nombre_comun'])}")


if __name__ == "__main__":
    main()
