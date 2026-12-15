# -*- coding: utf-8 -*-
"""
Primera parte del Catálogo anotado e ilustrado de la flora vascular de los Llanos de Venezuela (Duno de Stefano,
Aymard & Huber, eds., 2007): tres contribuciones que nombran las especies de sitios concretos.
  - Aymard & González, bosques (impresas 59-71): bosques_llanos_aymard_2007
  - Fernández, morichales (91-98): morichales_llanos_fernandez_2007
  - Rial, plantas acuáticas del Hato El Frío (99-105): acuaticas_apure_rial_2007
Las de Huber (sabanas) y San José & Montes no sitúan sus especies en ningún lugar: no se usan. Tampoco los
morichales «llaneros» en general ni las especies plantadas del morichal antrópico de Cojedes.
El PDF cifra la letra redonda (cada carácter, 29 posiciones antes); los nombres van en cursiva, sin cifrar.
B: (principio, final, lugar, estados), como en especies_por_lugar.py; «-» = el lugar está en dos estados y la obra
no dice en cuál. Lugares: data-curacion/lugares_obras.csv.
"""
import csv
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from especies_por_lugar import cargar_generos, extraer

PDF = ROOT / "data-fuentes/regionales/pdfs/Flora_Llanos_VE_02_2catllanos_parte_01_vegetacion.pdf"
TRANS = ROOT / "data-curacion/transcripciones"
CIFRA = {" ": " ", "\n": "\n", "À": "fi", "Á": "fl", "A": "A", "C": "C", "B": "B", "@": "]", "y": "ó", "t": "í", "i": "á", "p": "é", "~": "ú", "x": "ñ"}

OBRAS = {
    "bosques_llanos_aymard_2007": [
        ("dominadas por Croton gossypiifolius", "Aymard y Cuello (1989)", "tucupido", "PO"),
        ("dos tipos de bosques situados al norte de Guanare", "Este tipo de bosque se le conoce", "norte_guanare", "PO"),
        ("están dominados por Attalea butyracea (palma de agua), Brosimum", "Resultados de estudios recientes", "caimital", "BA"),
        ("se registraron las siguientes", "Esta última especie, hasta", "la_yuca", "BA"),
        ("solamente para cedro", "que representaron", "turen", "PO"),
        ("Selvas de Anaro", "La vegetación boscosa de la Reserva Forestal Caparo", "ticoporo", "BA"),
        ("los bosques en banco dominados por", "Los bosques de la Reserva Forestal de San Camilo", "caparo", "BA"),
        ("otras con afinidad amazónica (Steyermark", "se han observado bosques con las misma", "san_camilo", "AP"),
        ("las especies más representativas se encuentran Lecythis", "Otros tipos de bosques muy abundantes", "santa_barbara", "BA"),
        ("crece en derredor de Las Caldas", "cecropias, burseras", "las_caldas", "PO"),
        ("En la planicie del río Guanare todavía", "También existen otros tipos", "rio_guanare", "-"),
        ("cuenca media del río Portuguesa", "A lo largo del caño Delgadito", "rio_portuguesa", "PO"),
        ("A lo largo del caño Delgadito", "Finalmente cabe mencionar", "cano_delgadito", "PO"),
        ("densas colonias de la palma", "cuyo nombre vernáculo", "maporales", "PO"),
        ("En la región de Dolores, Libertad", "En los alrededores del", "dolores_arismendi", "BA"),
        ("corpulentos ejemplares de samán", "También, esta región posee", "saman_apure", "AP"),
        ("describen dos tipos de bosques de galería, uno", "que crecen aisladas en la sabana", "hato_el_frio", "AP"),
        ("cita entre las dominantes a Chomelia", "Gonzaléz (1985)", "cano_guaritico", "AP"),
        ("Entre los bosques caducifolios y brevicaducifolios cita", "Al sur del río Arauca", "rio_caicara", "AP"),
        ("Los bosques del río Cunaviche", "La región comprendida entre los ríos Capanaparo", "cunaviche", "AP"),
        ("La región comprendida entre los ríos Capanaparo", "Al este de estos bosques", "capanaparo_cinaruco", "AP"),
        ("Al este de estos bosques", "Estas especies, pertenecientes definitivamente", "la_pica_juriepe", "AP"),
        ("región en la cual se han recolectado", "esta última especie sólo", "la_pica_juriepe", "AP"),
        ("las cuales se observan sin interrupción", "LLANOS CENTRALES ALTOS", "palmar_camaguan", "GU"),
        ("Ambos autores describen dos tipos de comunidades boscosas", "Por otra parte, estudios integrados", "calabozo", "GU"),
        ("una comunidad sobre aluviones antiguos", "Estudios sobre diversidad vegetal", "guarico_orituco", "GU"),
        ("Al sur de El Sombrero", "Otros bosques de esta región", "el_sombrero", "GU"),
        ("sobre terrazas aluviales del río Pao", "Otro tipo de vegetación leñosa", "el_baul", "CO"),
        ("aisladas comunidades de palmas", "Es importante mencionar", "morichal_calabozo", "GU"),
        ("caramacatales", "Ponce et al. (1994) describen", "caramacatales", "GU"),
        ("bosques de galería en la planice", "comunidades también muy comunes", "guariquito", "GU"),
        ("los congriales dominados por el", "comunidades también muy comunes", "apure_meridional", "AP"),
        ("diferencia dos tipos de comunidades boscosas", "que constituyen un dosel", "mesas_orientales", "-"),
        ("En el sector de la cuenca del río Unare", "Los bosques secos caducifolios de los Llanos Orientales", "unare", "-"),
        ("Los bosques secos caducifolios de los Llanos Orientales", "En el sector noroccidental del estado Monagas", "secos_orientales", "-"),
        ("En el sector noroccidental del estado Monagas", "El sector de las Mesas Orientales", "noroeste_monagas", "MO"),
        ("se localizan al norte-noroeste de Maturín", "Al norte de Jusepín", "norte_maturin", "MO"),
        ("Al norte de Jusepín", "Al sur-sureste de Maturín", "jusepin", "MO"),
        ("Al sur-sureste de Maturín", "Al noreste del estado Monagas", "guanipa", "MO"),
        ("En la Reserva Forestal Guarapiche, situada", "Hacia el valle aluvial", "guarapiche", "MO"),
        ("en la Reserva Forestal de Guarapiche en Monagas)", "permite afirmar esta observación", "guarapiche", "MO"),
        ("Hacia el valle aluvial del río Orinoco", "CONSIDERACIONES FINALES", "orinoco_mesa", "-"),
    ],
    "morichales_llanos_fernandez_2007": [
        ("cuenca del río Oritupano", "Los morichales ´abiertos", "oritupano", "MO"),
        ("Las especies con mayor peso ecológico son", "Fernández, datos no publicados", "tigre", "AN"),
        ("De forma absoluta, la dominancia", "El bosque de transición", "amana", "MO"),
        ("De forma absoluta, la dominancia", "El bosque de transición", "morichal_largo", "MO"),
        ("en morichales de la cuenca del río Uracoa", "La etapa final de la sucesión", "uracoa", "MO"),
        ("Tres estratos componen estas comunidades", "El último estrato es el herbáceo", "morichal_cojedes", "CO"),
    ],
    "acuaticas_apure_rial_2007": [
        ("ECOFASES Y BIOFORMAS", "Finalmente cabe mencionar que la flora acuática", "hato_el_frio", "AP"),
        ("la singular lenteja de agua", "(Rial y Pott", "hato_el_frio", "AP"),
    ],
}
EXCLUIR = {("*", "Vochysia tintin"): "sinónimo citado de V. lehmannii (p. 63)",
           ("*", "Centrolobium robustum"): "la obra da C. paraense como nombre actual (p. 63)",
           ("morichal_cojedes", "Mauritia flexuosa"): "morichal de origen antrópico (pp. 94 y 97)",
           ("morichal_cojedes", "Mangifera indica"): "frutal plantado en un morichal de origen antrópico (p. 97)"}
# Grafías de la obra que no están en la WCVP, vistas en el texto, con la familia de esa especie en la obra si la da
IMPRESAS = {"Jaracanda obtusifolia": "Bignoniaceae", "Coccoloba caracassana": "Polygonaceae",
            "Nectandra pichurin": "Lauraceae", "Piranhea trifoliata": "Euphorbiaceae"}


def ancla(s):
    """E, I, P, R y T iniciales van sin cifrar en el PDF y salen como b, f, m, o, q: se busca así."""
    return re.sub(r"(?<![^\W_])[EIPRT](?=[^\W_A-Z]|\\b)", lambda m: "bfmoq"["EIPRT".index(m[0])], s)


def texto():
    t, pag = "", []
    cab = re.compile(r"CATÁLOGO ANOTADO E ILUSTRADO DE LA FLORA VASCULAR DE LOS LLANOS DE VENEZUELA \d+ ")
    for n, p in enumerate(pymupdf.open(PDF), 1):
        s = ""
        for b in p.get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                for sp in ln["spans"]:
                    x = sp["text"]
                    if sp["font"] == "Palatino-Roman":
                        x = "".join(CIFRA.get(c) or (chr(ord(c) + 29) if ord(c) < 94 else c) for c in x)
                    elif "Italic" in sp["font"]:
                        x = " " + x.replace("ﬂ", "fl").replace("ﬁ", "fi") + " "
                    s += x
                s += " "
        s = re.sub(r"\s+([,.;)])", r"\1", re.sub(r"\s+", " ", s))
        s = cab.sub("", s).replace("novo- granatensis", "novogranatensis").strip() + " "
        t += s
        pag += [n] * len(s)
    return t, pag


def main():
    t, pag = texto()
    if "--texto" in sys.argv:
        print(t)
        return
    generos = cargar_generos()
    for oid, bloques in OBRAS.items():
        bloques = [(ancla(a), ancla(b), l, e) for a, b, l, e in bloques]
        filas, _, raros = extraer(t, pag, bloques, generos, EXCLUIR, IMPRESAS)
        print(oid, "| no se toman (revisar):", sorted(set(raros)))
        with (TRANS / f"{oid}.csv").open("w", encoding="utf-8", newline="") as fh:
            fh.write("# Flora de los Llanos (2007), primera parte. Generado por scripts/transcribir_llanos_2007_vegetacion.py\n")
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["pagina_pdf", "taxon_impreso", "estados", "lugar", "familia"])
            w.writerows(f + [IMPRESAS.get(" ".join(f[1].split()[:2]), "")] for f in filas)
        print(len(filas), "filas;", len({f[1] for f in filas}), "nombres;", len({f[3] for f in filas}), "lugares")


if __name__ == "__main__":
    main()
