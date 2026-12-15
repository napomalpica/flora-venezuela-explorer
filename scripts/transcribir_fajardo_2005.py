# -*- coding: utf-8 -*-
"""
transcribir_fajardo_2005.py
===========================
Fajardo et al. (2005), Biotropica 37(4): 531-546: lianas de cinco bosques secos de Venezuela (Appendix 2,
pp. 545-546) y especies de los perfiles de vegetación de la Figura 5 (p. 539).
PDF → data-curacion/transcripciones/bosques_secos_fajardo_2005.csv (lee lista_desde_transcripcion.py).

El Appendix 2 imprime, bajo el rótulo de cada bosque, la familia y sus especies: se lee de la capa de texto.
Cada fila lleva el estado que imprime el rótulo; el bosque de los Llanos orientales (González 1988) no lo
imprime y va con «-» (sin estado). La Figura 5 es una imagen: qué número aparece en cada perfil se leyó en
ella (2026-12-15) y el nombre de cada número, en su pie.

Uso:  python scripts/transcribir_fajardo_2005.py
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data-fuentes/biblioteca_referencia/protologos/fajardo2005.pdf"
OUT = ROOT / "data-curacion/transcripciones/bosques_secos_fajardo_2005.csv"

# rótulo (comienzo) -> (estado, descripción, total de lianas que imprime la obra)
BOSQUES = [
    ("Charallave", "MI", "bosque deciduo cerca de Charallave, Miranda (Tugues 1983)", 45),
    ("Camatagua", "AR", "bosque deciduo cerca de Camatagua, Aragua (Aristeguieta 1968; el texto, p. 538, lo sitúa en Guárico)", 27),
    ("Eastern Venezuela Llanos", "-", "bosque deciduo de los Llanos orientales (González 1988); la obra no da el estado", 36),
    ("near Cua", "MI", "bosque semisiempreverde cerca de Cúa, Miranda (Pietrangeli & Brandin 1984)", 26),
    ("North-eastern Bolivar", "BO", "bosque semisiempreverde del noreste de Bolívar (González 2003)", 31),
]
# Familia impresa con errata de composición -> la que imprime la propia obra en otro lugar o su forma correcta
FAMILIAS = {"Caesalpinaceae": "Caesalpiniaceae", "Malphigiaceae": "Malpighiaceae", "Nygtaginaceae": "Nyctaginaceae",
            "Sterculaceae": "Sterculiaceae", "Caparidaceae": "Capparaceae"}

FIGURA5 = {
    "NE": ("a, noreste de la península de Macanao, Margarita", [
        ("Ritterocereus griseus", "Cactaceae"), ("Bourreria cumanensis", "Boraginaceae"),
        ("Capparis odoratissima", "Capparaceae"), ("Guaiacum officinale", "Zygophyllaceae"),
        ("Prosopis juliflora", "Fabaceae"), ("Croton rhamnifolius", "Euphorbiaceae"), ("Opuntia wentiana", "Cactaceae"),
        ("Cercidium praecox", "Fabaceae"), ("Subpilocereus repandus", "Cactaceae"),
        ("Acanthocereus tetragonus", "Cactaceae")]),
    "MO": ("b, Las Cuibas, noreste de Monagas", [
        ("Bourreria cumanensis", "Boraginaceae"), ("Capparis odoratissima", "Capparaceae"),
        ("Lonchocarpus violaceus", "Fabaceae"), ("Acacia glomerosa", "Fabaceae"), ("Tabebuia chrysantha", "Bignoniaceae"),
        ("Capparis flexuosa", "Capparaceae"), ("Pithecellobium oblongum", "Fabaceae"), ("Bromelia pinguin", "Bromeliaceae"),
        ("Bauhinia guianensis", "Fabaceae"), ("Platymiscium pinnatum", "Fabaceae"),
        ("Erythroxylum havanense", "Erythroxylaceae")]),
    "MI": ("c, Miranda («north-western section»)", [
        ("Trchilia pallida", ""), ("Coursetia ferruginia", ""), ("Chimarris pittieri", ""),
        ("Bursera simaruba", "Burseraceae"), ("Pterocarpus acapulcensis", "Fabaceae"), ("Talisia intermedia", "Sapindaceae"),
        ("Talisia oliviformis", "Sapindaceae"), ("Machaerium robiniifolium", "Fabaceae"),
        ("Lonchocarpus dipteroneurus", "Fabaceae")]),
}


def limpiar(t: str) -> str:
    for a, b in (("ﬂ", "fl"), ("ﬁ", "fi"), ("K¨o", "Kö"), ("’", "'")):
        t = t.replace(a, b)
    return re.sub(r"\s+", " ", t).strip()


def main():
    filas, cuenta = [], [0] * len(BOSQUES)
    i, fam, dentro = -1, "", False
    with pymupdf.open(PDF) as doc:
        for np in (15, 16):
            for l in doc[np - 1].get_text().splitlines():
                l = limpiar(l)
                if l.startswith("APPENDIX 2"):
                    dentro = True
                if not dentro:
                    continue
                for k, (rot, *_), in enumerate(BOSQUES):
                    if rot in l and k != i:
                        i, fam = k, ""
                m = re.match(r"^([A-Z][a-z]+aceae)\b\s*(.*)$", l)
                if m:
                    fam, l = FAMILIAS.get(m[1], m[1]), m[2]
                if i < 0 or not fam:
                    continue
                if not re.match(r"^[A-Z][a-z]+ [a-z][a-z\-]{2,}\b", l) or re.match(r"^(Number|Total|Seasonally|Semievergreen|Liana)", l):
                    # segunda línea del autor («E. Fourn.», «Sprague & Sandwith»)
                    if filas and re.match(r"^(E\. Fourn\.|Sprague & Sandwith)$", l):
                        filas[-1][1] += " " + l
                    continue
                filas.append([np, l, fam, BOSQUES[i][1], "liana; " + BOSQUES[i][2]])
                cuenta[i] += 1
    for (rot, est, _, tot), n in zip(BOSQUES, cuenta):
        print(f"  {rot}: {n} filas; la obra imprime {tot}")
    for est, (perfil, spp) in FIGURA5.items():
        for sp, f in spp:
            filas.append([9, sp, f, est, f"perfil de vegetación de la Figura 5 ({perfil})"])
    with OUT.open("w", encoding="utf-8", newline="") as fh:
        fh.write("# Fajardo et al. 2005, Appendix 2 (lianas de cinco bosques secos; PDF pp. 15-16, impresas 545-546) y Figura 5 "
                 "(perfiles; PDF p. 9, impresa 539). Generado por scripts/transcribir_fajardo_2005.py.\n")
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["pagina_pdf", "taxon_impreso", "familia", "estados", "nota"])
        w.writerows(filas)
    print(f"{len(filas)} filas -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
