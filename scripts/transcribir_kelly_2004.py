# -*- coding: utf-8 -*-
"""
transcribir_kelly_2004.py
=========================
Transcripción de las plantas vasculares del Appendix 1 de Kelly et al. (2004, J. Trop. Ecol. 20(6):
643-666), «Dependent flora of La Montaña study area» (secciones I, angiospermas, y II, pteridófitos;
pp. 660-663, PDF 19-22), desde la capa de texto de la copia de JSTOR → data-curacion/transcripciones/
epifitas_la_montana_kelly_2004.csv. No se toman los briófitos ni los líquenes (secciones III y IV).

Cada fila de la tabla es «Nombre Autor | forma de vida | área»: se toma el nombre (con la línea
siguiente si el epíteto quedó en ella); los encabezados de familia, las formas de vida y las áreas no.
OCR: palabras pegadas por la capa de texto del escaneo («Tillandsiafendleri»), anotadas, vistas en la
imagen como en la Tabla 2 de Kelly et al. (1994). «vel aff.», «sp. aff.», «sp. cf.» → «Género aff./cf.
especie» (no se cruzan); «s. lat.» se anota; la sección (trepadora, hemiepífita, epífita…) va en la nota.

Uso:  python scripts/transcribir_kelly_2004.py
"""
import csv
import re
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data-fuentes/biblioteca_referencia/protologos/kelly2004.pdf"
OUT = ROOT / "data-curacion/transcripciones/epifitas_la_montana_kelly_2004.csv"
OCR = {"Tillandsiafendleri": "Tillandsia fendleri", "Ceradeniafendleri": "Ceradenia fendleri",
       "Melpomenefirma": "Melpomene firma"}
SECCION = {"Ia": "trepadora", "Ib": "hemiepífita primaria", "Ic": "trepadora nómada", "Id": "hemiparásita",
           "Ie": "epífita", "If": "epífita accidental (juvenil de árbol o arbusto)", "IIa": "helecho trepador",
           "IIb": "epífita"}
CODIGOS = re.compile(r"^(rcl|scr|twcl|tecl|ros|bcr|ncr|tuft|bamboo|[ETANPC](\*|\(\?\))?|\?|[a-z]{3,4}[+#?]?( #)?|\(also tree\))$")


def main():
    d = fitz.open(PDF)
    filas, sec = [], None
    for pn in range(18, 22):
        L = [l.strip() for l in d[pn].get_text().split("\n") if l.strip()]
        if pn == 18:
            L = L[next(i for i, l in enumerate(L) if l.startswith("I. Angiosperms")):]
        fin = False
        i = 0
        while i < len(L):
            l = L[i]
            i += 1
            if l.startswith("III. Bryophytes"):
                fin = True
                break
            ms = re.match(r"^(I{1,2}[a-f]|le|If)\. ", l)
            if ms:
                sec = {"le": "Ie"}.get(ms.group(1), ms.group(1))
                continue
            if (CODIGOS.match(l) or re.search(r"aceae( s\. lat\.)?$|^Appendix|^Life form|^Range|JSTOR|downloaded|"
                                               r"^Epiphytes of|^\d+$|^DANIEL|^L\. KELLY|^ET AL\.|indet\.$", l)
                    or not re.match(r"^[A-Z][a-z]", l) or re.match(r"^[A-Z][a-z]*\.", l)):   # resto de autor («Griseb.»)
                continue
            txt = l
            if len(txt.split()) == 1:          # «Themistoclesia» / «pendula Klotzsch»
                if i < len(L) and re.match(r"^[a-z]", L[i]):
                    txt += " " + L[i]
                    i += 1
                elif not any(a in txt for a in OCR):
                    continue                   # resto de un autor («Schweinf.»)
            notas = [SECCION.get(sec, "")]
            for a, b in OCR.items():
                if a in txt:
                    txt = txt.replace(a, b)
                    notas.append(f"capa de texto del escaneo «{a}», leído «{b}»")
            if re.search(r"\bs\. lat\.", txt):
                txt = re.sub(r"\s*s\. lat\.", "", txt)
                notas.append("«s. lat.» en la obra")
            q = re.search(r"\bsp\. (aff|cf)\.|\bvel aff\.?$", txt)
            if q:
                marca = "cf." if "cf." in q.group(0) else "aff."
                txt = re.sub(r"\s+vel aff\.?$", "", txt)
                txt = re.sub(r"^(\S+) sp\. (aff|cf)\. ", r"\1 ", txt)
                g, ep, *r = txt.split(" ", 2)
                txt = " ".join([g, marca, ep] + r)
                notas.append(f"determinada «{marca}» en la obra")
            filas.append((pn + 1, txt, "; ".join(n for n in notas if n)))
        if fin:
            break
    with OUT.open("w", encoding="utf-8", newline="") as f:
        f.write("# Kelly, O'Donovan, Feehan, Murphy, Drangeid & Marcano-Berti 2004, Appendix 1, secciones I y II "
                "(PDF pp. 19-22, impresas 660-663): plantas vasculares dependientes (trepadoras, hemiepífitas, "
                "hemiparásitas y epífitas) de La Montaña (Mérida). Generado por scripts/transcribir_kelly_2004.py.\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["pagina_pdf", "taxon_impreso", "nota"])
        w.writerows(filas)
    print(len(filas))


if __name__ == "__main__":
    main()
