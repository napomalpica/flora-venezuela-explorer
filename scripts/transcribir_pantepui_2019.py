# -*- coding: utf-8 -*-
"""
Huber & Rull (2019), «Plant communities», cap. 7 de Biodiversity of Pantepui (pp. 149-164; PDF pp. 168-183).
Describe 40 tipos de vegetación de los tepuyes, cada uno con su lugar, su altitud y sus especies características
(PDF pp. 171-179), y después algunas formaciones endémicas (pp. 180-181). No es una lista de flora: solo se toman
las especies que el texto sitúa en un lugar. Se cita la página impresa = PDF - 19.

TIPOS: número del tipo de vegetación → (lugar, estados). "-" = el lugar está en dos estados y la obra no dice en
cuál vio la especie. Los lugares (polígono, altitud y página) están en data-curacion/lugares_obras.csv.
No se toman: las que el texto da para todo Pantepui (Brocchinia hechtioides y Heliamphora nutans, p. 162) ni
Chimantaea lanocaulis de la p. 161, sin lugar. El tipo 32 (Icutú y Yudi) no está explorado.

Salida: data-curacion/transcripciones/pantepui_huber_rull_2019.csv
"""
import csv
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from especies_por_lugar import cargar_generos, extraer
PDF = ROOT / "data-fuentes/biblioteca_referencia/Pantepuimonograph.PDF"
OUT = ROOT / "data-curacion/transcripciones/pantepui_huber_rull_2019.csv"
PAGS = range(171, 183)

TIPOS = {
    1: ("lema_ptari", "BO"), 2: ("gran_sabana_nublados", "BO"), 3: ("auyan_chimanta", "BO"),
    4: ("jaua_sarisarinama", "BO"), 5: ("maigualida", "-"), 6: ("yavi_yutaje", "AM"), 7: ("cuao", "AM"),
    8: ("paru", "AM"), 9: ("duida_marahuaka", "AM"), 10: ("marahuaka", "AM"), 11: ("aracamuni", "AM"),
    12: ("neblina", "AM"), 13: ("auyan", "BO"), 14: ("chimanta", "BO"), 15: ("chimanta", "BO"),
    16: ("jaua", "BO"), 17: ("guanay", "-"), 18: ("yutaje", "AM"), 19: ("duida", "AM"), 20: ("duida", "AM"),
    21: ("huachamacari", "AM"), 22: ("neblina_avispa_aracamuni", "AM"), 23: ("gran_sabana", "BO"),
    24: ("pastizales_altotepuyanos", "-"), 25: ("gran_sabana", "BO"), 26: ("tepuyes_orientales", "BO"),
    27: ("lema_testigos_ptari", "BO"), 28: ("auyan", "BO"), 29: ("chimanta", "BO"), 30: ("guaiquinima", "BO"),
    31: ("jaua_sarisarinama", "BO"), 33: ("maigualida", "-"), 34: ("yavi", "AM"), 35: ("yutaje", "AM"),
    36: ("cuao", "AM"), 37: ("paru", "AM"), 38: ("paru", "AM"), 40: ("neblina", "AM"),
}
# el tipo 39 trata dos cerros por separado; las formaciones endémicas van por párrafos
B = [
    ("Between 1500 and 2400 m on Cerro Duida", "Between 2500 and 2750 m on Cerro Marahuaka", "duida", "AM"),
    ("Between 2500 and 2750 m on Cerro Marahuaka", "40. Upland and high-tepui", "marahuaka", "AM"),
    ("Chimantaea mirabilis shrublands", "Although seven more species", "chimanta", "BO"),
    ("Brewcaria duidensis: terrestrial", "Brewcaria marahuacae: terrestrial", "duida", "AM"),
    ("Brewcaria marahuacae: terrestrial", "Brewcaria hechtioides: terrestrial", "marahuaka", "AM"),
    ("Brewcaria hechtioides: terrestrial", "Brocchinia colonies", "autana", "AM"),
    ("Brewcaria hechtioides: terrestrial", "Brocchinia colonies", "cuao", "AM"),
    ("The diagnostic species for herbaceous", "Safont et al. (2016) also", "roraima", "-"),
]
EXCLUIR = {}
# Grafías de la obra que no están en la WCVP, con la familia que imprime
IMPRESAS = {"Befaria sprucei": "Ericaceae", "Bonnetia kathleenae": "Bonnetiaceae", "Chalepophyllum guianense": "Rubiaceae",
            "Kundhardtia rhodantha": "Rapateaceae", "Lindmannia subsimplex": "Bromeliaceae",
            "Phyllanthus vacciniifolius": "Phyllanthaceae", "Stenopadus jauaensis": "Asteraceae",
            "Tyleria breweri": "Ochnaceae"}
# Género abreviado que no es el último nombrado con esa inicial: (lugar, nombre, estados, página del PDF, nota)
DIRECTAS = [
    ("roraima", "Schefflera umbellata", "-", 181,
     "la obra imprime «S. umbellata (Araliaceae)» tras Stenopadus; es la Schefflera umbellata del tipo 10"),
    ("pastizales_altotepuyanos", "Rhynchospora rigidifolia", "-", 175,
     "la obra imprime «R. rigidifolia (Cyperaceae)» tras Rhynchocladium; la WCVP solo tiene ese epíteto en "
     "Rhynchospora (sur de Venezuela)"),
]


def texto():
    d = pymupdf.open(PDF)
    t, pag = "", []
    for p in PAGS:
        s = d[p - 1].get_text()
        s = re.sub(r"(?m)^(II\. The Photosynthetic World|7\. Plant communities|Vegetation types|1[56]\d)\s*$", "", s)
        s = re.sub(r"(?s)^\s*PLATE 7\.\d.*", "", s)      # láminas
        s = re.sub(r"(?<=[a-z])-\s*\n(?=[a-z])", "", s)  # guion de final de línea
        s = re.sub(r"\s+", " ", s).strip() + " "
        t += s
        pag += [p] * len(s)
    return t, pag


def main():
    t, pag = texto()
    ini = {}
    pos = 0
    for n in range(1, 41):   # encabezados «N. …» en orden
        m = re.compile(rf"(?<![\d.]){n}\. (?=[A-Z])").search(t, pos)
        if not m:
            raise SystemExit(f"No se halla el tipo {n}")
        ini[n] = pos = m.start()
    ini[41] = t.index("Pioneer formations")
    cortes = {12: "Shrubland formation", 22: "Herbaceous formation"}
    bloques = []
    for n, (lugar, est) in TIPOS.items():
        a, b = ini[n], ini[n + 1]
        if n in cortes:
            b = t.index(cortes[n], a)
        bloques.append((t[a:a + 60], t[b:b + 40], lugar, est))
    filas, vistos, raros = extraer(t, pag, bloques + B, cargar_generos(), EXCLUIR, IMPRESAS)
    print("No se toman (no son un nombre de la WCVP en ese género; revisar):")
    for r in sorted(set(raros)):
        print("   ", r)
    with OUT.open("w", encoding="utf-8", newline="") as fh:
        fh.write("# Huber & Rull 2019, cap. 7 «Plant communities». Generado por scripts/transcribir_pantepui_2019.py\n")
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["pagina_pdf", "taxon_impreso", "estados", "lugar", "familia", "nota"])
        w.writerows(f + [IMPRESAS.get(" ".join(f[1].split()[:2]), ""), ""] for f in filas)
        w.writerows([p, n, e, l, "", nota] for l, n, e, p, nota in DIRECTAS)
    print(len(filas), "filas;", len({f[1] for f in filas}), "taxones;", len({f[3] for f in filas}), "lugares")


if __name__ == "__main__":
    main()
