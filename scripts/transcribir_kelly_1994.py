# -*- coding: utf-8 -*-
"""
transcribir_kelly_1994.py
=========================
Transcripción de la Tabla 2 de Kelly et al. (1994, J. Biogeogr. 21(4): 421-440), «All vascular taxa
found in the 1.5 ha La Montaña study area» (pp. 428-432, PDF 9-13), desde la capa de texto de la copia
de JSTOR → data-curacion/transcripciones/la_montana_merida_kelly_1994.csv (lee lista_desde_transcripcion.py).

La tabla numera los 219 taxones (1-219); se toma la entrada de cada número, con la línea siguiente si el
nombre quedó cortado. La columna «Altitudinal range» es el rango general de la especie (no el del sitio)
y no se toma.
OCR: la capa de texto del escaneo pega palabras («Tillandsiafendleri») y lee mal ligaduras
(«densifiora», «Phoradendronfiavens»); cada lectura corregida está en OCR, vista en la imagen de la
página, y queda anotada en la fila.
Marcas: «vel aff.», «sp. aff.» → «Género aff. especie» (no se cruza); «sensu lato» se anota.

Uso:  python scripts/transcribir_kelly_1994.py
"""
import csv
import re
import sys
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data-fuentes/biblioteca_referencia/protologos/kelly1994.pdf"
OUT = ROOT / "data-curacion/transcripciones/la_montana_merida_kelly_1994.csv"

# lectura OCR → texto impreso (visto en la imagen de la página)
OCR = {
    "Clethrafagifolia": "Clethra fagifolia", "flex sp.": "Ilex sp.", "densifiora": "densiflora",
    "Myrciafallax": "Myrcia fallax", "paucifiora": "pauciflora", "hoffinannii": "hoffmannii",
    "fexuosus": "flexuosus", "stuebeiji": "stuebelii", "Elleanthusfurfuraceus": "Elleanthus furfuraceus",
    "cereifiorum": "cereiflorum", "Oncidiumfalcipetalum": "Oncidium falcipetalum", "Camevali": "Carnevali",
    "bifiora": "biflora", "Andr6": "André", "Tillandsiafendleri": "Tillandsia fendleri",
    "Grammitisfendleri": "Grammitis fendleri", "Grammitisfirma": "Grammitis firma",
    "Hymenophyllumfucoides": "Hymenophyllum fucoides", "Polypodiumfinckii": "Polypodium funckii",
    "Phoradendronfiavens": "Phoradendron flavens", "aff:": "aff.", "affJ": "aff.",
}
# «vel aff.» o «sensu lato» impresos en la línea siguiente (número de la tabla)
VEL_AFF = {70, 75}
SENSU_LATO = {81, 104}
# entradas cuyo epíteto la capa de texto separa de su línea (visto en la imagen)
IMPRESO = {162: "Stelis sp. aff. cucullata Ames"}


def main():
    d = fitz.open(PDF)
    nxt, filas = 1, []
    for pn in range(8, 13):
        L = [l.strip() for l in d[pn].get_text().split("\n") if l.strip()]
        for i, l in enumerate(L):
            m = re.match(r"^(\d{1,3}) (.+)$", l)
            if not (m and int(m.group(1)) == nxt):
                continue
            txt, j = m.group(2), i + 1
            while j < len(L) and (len(txt.split()) < 2 or re.match(r"^(cf\.|aff\.|var\.|subsp\.)", L[j])
                                  or re.fullmatch(r"[a-z\-]+", L[j])):
                txt += " " + L[j]
                j += 1
            notas = []
            txt = IMPRESO.get(nxt, txt)
            for a, b in OCR.items():
                if a in txt:
                    txt = txt.replace(a, b)
                    if a not in ("aff:", "affJ"):
                        notas.append(f"capa de texto del escaneo «{a}», leído «{b}» en la imagen")
            txt = re.sub(r"\s+(comose|var\.|forma|&|\(R\. & P\. ex|\(Kunze|\(Garay &|C\.|Ames & C\.)$", "", txt)
            txt = txt.replace(" sensu lato", "")
            if " sensu lato" in m.group(2) or nxt in SENSU_LATO:
                notas.append("«sensu lato» en la obra")
            vel = nxt in VEL_AFF or "vel aff" in txt or " sp. aff." in txt or " sp. aff " in txt
            if vel:
                txt = re.sub(r"\s+vel aff\.?$", "", txt)
                txt = re.sub(r"^(\S+) sp\. aff\.? ", r"\1 aff. ", txt)
                if " aff. " not in txt:
                    g, ep, *r = txt.split(" ", 2)
                    txt = " ".join([g, "aff.", ep] + r)
                notas.append("determinada «aff.» en la obra")
            filas.append((pn + 1, nxt, txt.strip(), "; ".join(notas)))
            nxt += 1
    if nxt - 1 != 219:
        sys.exit(f"Se esperaban 219 taxones (Tabla 2); leídos {nxt - 1}")
    with OUT.open("w", encoding="utf-8", newline="") as f:
        f.write("# Kelly, Tanner, Nic Lughadha & Kapos 1994, Tabla 2 (PDF pp. 9-13, impresas 428-432): 219 taxones numerados "
                "de la parcela de 1,5 ha de La Montaña (Mérida). Generado por scripts/transcribir_kelly_1994.py.\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["pagina_pdf", "numero", "taxon_impreso", "nota"])
        w.writerows(filas)
    print(len(filas))


if __name__ == "__main__":
    main()
