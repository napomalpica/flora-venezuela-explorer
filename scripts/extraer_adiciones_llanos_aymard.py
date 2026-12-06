# -*- coding: utf-8 -*-
"""
extraer_adiciones_llanos_aymard.py
==================================
Lista de especies, CON SUS ESTADOS LLANEROS, de
  Aymard C., G. A. 2017. Adiciones a la flora vascular de los Llanos de Venezuela: nuevos
  registros y estados taxonómicos. BioLlania (Edición Especial) 15: 1-296.

Estructura de cada entrada (métodos, pp. 6-7):
  - nombre aceptado en negrita al principio de la línea («!» = especie ya citada en el catálogo
    de 2007 con otro nombre o sin tipo; sin «!» = nuevo registro para los Llanos); debajo, los
    sinónimos en cursiva (no se toman);
  - hábito y hábitat;
  - «Distribución geográfica» en los Llanos: los estados en orden alfabético, «al menos un
    exsiccatum para cada especie» (p. 7), p. ej. «Anzoátegui (R. Montes 3029, MO) y Apure (PNCC: …)».
    Incluye las porciones llaneras de Aragua, Carabobo, Mérida, Táchira y el noroeste de Amazonas (p. 6);
  - «Distribución geográfica en Venezuela» fuera de los Llanos (ecorregión y estados). Ese párrafo
    se compiló del Nuevo Catálogo (Hokche et al. 2008), Tropicos y herbarios (p. 7): NO se toma,
    porque repite otras fuentes del portal y no cita ejemplares.

Aquí se toma, de cada entrada, la primera secuencia «Estado [(ejemplares)] , Estado … y Estado» con al
menos un ejemplar entre paréntesis: son los estados llaneros de la especie según la obra. Un tramo
compartido por dos estados («Barinas-Táchira», «límites de Apure-Táchira») no se asigna a ninguno
(puede estar en cualquiera de los dos) y se anota. La obra no da altitud por especie.

Salida: data-fuentes/regionales/csv/adiciones_llanos_aymard_2017.csv
(nombre_original, estados, alt_min, alt_max, notas), el formato de scripts/compilar_regionales.py.
`notas` lleva la página impresa (= página del PDF) y, si la obra lo dice, «Nuevo registro para la
flora de Venezuela».

Uso:
  python scripts/extraer_adiciones_llanos_aymard.py [pdf] [--salida ruta.csv]
"""
from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = (ROOT / "data-fuentes" / "biblioteca_referencia" / "literatura_cientifica_ve"
       / "C_2017_Adiciones_vascular_Llanos_nuevos_registros_estados_taxonomicos.pdf")
SALIDA = ROOT / "data-fuentes" / "regionales" / "csv" / "adiciones_llanos_aymard_2017.csv"
COLS_OUT = ["nombre_original", "estados", "alt_min", "alt_max", "notas"]
CITA = "Aymard 2017"

ESTADOS = {
    "Amazonas": "AM", "Anzoátegui": "AN", "Apure": "AP", "Aragua": "AR", "Barinas": "BA",
    "Bolívar": "BO", "Carabobo": "CA", "Cojedes": "CO", "Delta Amacuro": "DA",
    "Distrito Capital": "DF", "Distrito Federal": "DF", "Falcón": "FA", "Guárico": "GU",
    "Lara": "LA", "Mérida": "ME", "Miranda": "MI", "Monagas": "MO", "Nueva Esparta": "NE",
    "Portuguesa": "PO", "Sucre": "SU", "Táchira": "TA", "Trujillo": "TR", "Yaracuy": "YA",
    "Zulia": "ZU",
    # grafías sin tilde que imprime la obra
    "Anzoategui": "AN", "Bolivar": "BO", "Guarico": "GU", "Merida": "ME", "Tachira": "TA", "Falcon": "FA",
}
_EST = "|".join(sorted(map(re.escape, ESTADOS), key=len, reverse=True))
TRAMO = re.compile(r"(?:" + _EST + r")(?:\s*-\s*(?:" + _EST + r"))?")
INICIO = re.compile(r"(?<![\w-])" + TRAMO.pattern + r"(?![\w-])")
SEP = re.compile(r"\s*(?:,|;|\by\b|\be\b)\s*")
EJEMPLAR = re.compile(r"\d|s\.?\s?n\b|s/\s?n")
CABECERA = re.compile(r"^([A-Z][a-z]+)\s+(×\s?)?([a-z][a-z\-]+)((?:\s+(?:var|subsp|f)\.\s+[a-z\-]+)?)")
NUEVO_VE = re.compile(r"N[uv]e[vu]o registro para la flora de Venezuela", re.I)


NO_GENERO = {"Nuevo", "Nueva", "Flora", "Catalogue", "Literatura", "Consideraciones"}
NO_EPITETO = {"de", "del", "la", "las", "los", "van", "von", "da", "do", "dos", "y", "et", "bibliogr"}


def es_cabecera(txt: str) -> bool:
    """Nombre aceptado: «Género epíteto» seguido de autor, «!», «*», infraespecífico o fin de línea."""
    m = CABECERA.match(txt)
    if not m or txt.isupper() or m.group(3) in NO_EPITETO or m.group(1) in NO_GENERO or txt.startswith("Referencias"):
        return False
    resto = txt[m.end():]
    return not resto.strip() or bool(re.match(r"\s*[!*]|\s+[A-Z(×]|\s+[a-z]+\.", resto)) and "," not in txt[:m.end() + 2]


def lineas(pdf: Path):
    """(página, texto, empieza_en_negrita) de cada línea del PDF."""
    doc = pymupdf.open(pdf)
    for i, pag in enumerate(doc, start=1):
        for b in pag.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                spans = [s for s in l["spans"] if s["text"].strip()]
                if not spans:
                    continue
                txt = "".join(s["text"] for s in l["spans"]).strip()
                yield i, txt, "Bold" in spans[0]["font"]


def entradas(pdf: Path):
    """Cada entrada: cabecera en negrita con binomio + líneas hasta la siguiente cabecera."""
    act = None
    for pag, txt, negrita in lineas(pdf):
        if re.fullmatch(r"\d{1,3}", txt) or txt.startswith("BioLlania Edici"):
            continue                                   # folio y cabecera de página
        if negrita and es_cabecera(txt):
            if act:
                yield act
            act = {"pag": pag, "cab": txt, "lin": []}
        elif negrita and (txt.isupper() or txt.startswith("Referencias")):
            if act:                                    # familia o bibliografía: cierra la entrada
                yield act
                act = None
        elif act is not None:
            act["lin"].append((pag, txt))
    if act:
        yield act


def unir(lin):
    t = ""
    for _, s in lin:
        t = (t[:-1] if t.endswith("-") and not t.endswith(" -") else t + " ") + s
    return t.strip()


def secuencia_llanera(texto: str):
    """Primera secuencia de estados con al menos un ejemplar entre paréntesis: (tramos, pos)."""
    for m in INICIO.finditer(texto):
        tramos, con_ejemplar, j = [], False, m.start()
        while True:
            mm = TRAMO.match(texto, j)
            if not mm:
                break
            tramos.append(mm.group(0))
            j = mm.end()
            k = j
            while k < len(texto) and texto[k] in " :":
                k += 1
            if k < len(texto) and texto[k] == "(":
                prof, q = 0, k
                while q < len(texto):
                    prof += (texto[q] == "(") - (texto[q] == ")")
                    q += 1
                    if prof == 0:
                        break
                con_ejemplar |= bool(EJEMPLAR.search(texto[k:q]))
                j = q
            ms = SEP.match(texto, j)
            if not ms or not TRAMO.match(texto, ms.end()):
                break
            j = ms.end()
        if tramos and con_ejemplar:
            return tramos, m.start()
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf", nargs="?", default=str(PDF))
    ap.add_argument("--salida", default=str(SALIDA))
    a = ap.parse_args()

    filas, sin_estados = [], []
    for e in entradas(Path(a.pdf)):
        cab = re.sub(r"\s*—.*$", "", e["cab"]).replace("!", "").strip()   # sin nombre común ni «!»
        texto = unir(e["lin"])
        r = secuencia_llanera(texto)
        if not r:
            sin_estados.append((e["pag"], cab))
            continue
        tramos, pos = r
        simples = sorted({ESTADOS[t] for t in tramos if "-" not in t})
        compartidos = [re.sub(r"\s*-\s*", "-", t) for t in tramos if "-" in t]
        # página de la secuencia: la de la línea donde empieza
        pag, acum = e["pag"], 0
        for p, s in e["lin"]:
            acum += len(s) + 1
            if acum > pos:
                pag = p
                break
        notas = [f"{CITA}, p. {pag}"]
        if compartidos:
            notas.append("la obra la cita también de " + ", ".join(f"«{c}»" for c in compartidos)
                         + " (tramo entre dos estados; no se asigna)")
        if NUEVO_VE.search(texto):
            notas.append("nuevo registro para la flora de Venezuela según la obra")
        filas.append({"nombre_original": cab, "estados": " ".join(simples), "alt_min": "", "alt_max": "",
                      "notas": " · ".join(notas)})

    # sin estado propio (solo tramos compartidos): la fila no puede quedar con `estados` vacío,
    # porque compilar_regionales.py le pondría los estados de la obra entera
    solo_compartidos = [f for f in filas if not f["estados"]]
    filas = [f for f in filas if f["estados"]]
    with open(a.salida, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS_OUT)
        w.writeheader()
        w.writerows(filas)
    print(f"{len(filas)} entradas con estados llaneros -> {a.salida}")
    print(f"{len(solo_compartidos)} solo con tramos entre dos estados (no se escriben):")
    for f in solo_compartidos:
        print("   ", f["nombre_original"], "|", f["notas"])
    print(f"{len(sin_estados)} entradas sin secuencia de estados con ejemplar:")
    for p, c in sin_estados:
        print(f"    p. {p}: {c}")


if __name__ == "__main__":
    main()
