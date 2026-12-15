# -*- coding: utf-8 -*-
"""
Huber (1995), «Vegetation», cap. 3 de Flora of the Venezuelan Guayana, vol. 1 (impreso, pp. 97-160; el PDF
local es el original de imprenta «text only», capítulo en las pp. 138-249). Describe la vegetación lugar por
lugar y nombra las especies dominantes de cada uno. No es una lista de flora: solo se toman las especies que el
texto sitúa en un lugar, con la página del PDF.

B asigna cada párrafo a su lugar y a su estado, leídos en el texto:
  (principio del fragmento, final del fragmento o "" = hasta el fin del párrafo, lugar, estados)
El mismo fragmento puede ir a varios lugares. estados = "-": el lugar está en dos estados y la obra no dice en
cuál vio la especie (la ficha cita el lugar y la especie no cuenta como presencia en ningún estado).
EXCLUIR: nombres que el fragmento menciona sin situarlos allí (sinónimos, especies de otro país).
Los lugares (nombre, polígono, altitud y página) están en data-curacion/lugares_obras.csv.
No se toman: las especies del lado brasileño de la sierra de la Neblina (meseta de Titiricó, PDF p. 242),
Schoenocephalium martianum (Colombia, p. 229) ni las determinadas solo a género.

Salida: data-curacion/transcripciones/vegetacion_guayana_huber_1995.csv
"""
import csv
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from especies_por_lugar import cargar_generos, extraer
PDF = ROOT / "data-fuentes/regionales/pdfs/Volume 1 text only.pdf"
OUT = ROOT / "data-curacion/transcripciones/vegetacion_guayana_huber_1995.csv"
PAGS = range(151, 250)

B = [
    # --- bosques de tierras bajas
    ("namely Rhizophora mangle", "Some of the mangrove forests", "delta_manglares", "DA"),
    ("Lower Delta: low (15--20 m)", "Middle Delta: medium/low", "delta_inferior", "DA"),
    ("Middle Delta: medium/low", "Upper Delta: medium", "delta_medio", "DA"),
    ("Upper Delta: medium (up to 25 m)", "In the southern alluvial plains", "delta_superior", "DA"),
    ("the main forest use is the harvest", "In the southern plains of the Amacuro", "delta_medio", "DA"),
    ("In the southern alluvial plains and interior", "The inland forests of the Orinoco Delta plains", "amacuro", "DA"),
    ("In the premontane zone that extends over the foothill", "In the early 1990s, the evergreen forests", "lema_piedemonte", "BO"),
    ("Farther north and west, somewhat drier", "Most of the forests between the Río Cuyuní", "tumeremo_guri", "BO"),
    ("In the lower section of the Río Orinoco, these", "Along the rocky and sandy shores", "orinoco_ribereno", "-"),
    ("Along the rocky and sandy shores of the Río Caroní", "In the more western section", "caroni_bajo", "BO"),
    ("A detailed study by Rosales (1988)", "These generally low to medium forests", "mapire", "AN"),
    ("According to Williams (1942), one of the few", "The second type of forest", "caura_bajo", "BO"),
    ("a boom in the exploitation of tonka beans", "[C]Forests of the northwestern piedmont", "caura_bajo", "BO"),
    ("The predominant forests are of a semideciduous", "Further studies of these interesting", "piedemonte_no", "BO"),
    ("Among the many tree species growing in these variable", "True flooded forests growing", "amazonas_tierra_firme", "AM"),
    ("contain botanically interesting families", "From 1972 to 1985, the UNESCO", "caatinga_rio_negro", "AM"),
    ("The dominant palms seem to belong either", "Although flooded forests are frequent", "morichales_amazonas", "AM"),
    ("By far the most important arboreal element", "The lowland forests of Amazonas state are used", "riberas_amazonas", "AM"),
    ("such as the oil of the seje palm", "In the past, many of these forests", "amazonas_tierra_firme", "AM"),
    # --- bosques montanos
    ("According to Steyermark (1968), the submontane", "In the southeastern part of the Serranía", "imataca", "-"),
    ("On the lower and mid-elevation slopes of the Sierra de Lema", "Evergreen submontane forests are widespread", "lema", "BO"),
    ("Evergreen submontane forests are widespread", "A different forest type, in which", "amaruay", "BO"),
    ("A different forest type, in which", "Between roughly 1600 and 2000 m", "gran_sabana_bosques", "BO"),
    ("Bonnetia tepuiensis and B. roraimae are", "whereas B. steyermarkii", "tepuyes_orientales", "BO"),
    ("Bonnetia tepuiensis and B. roraimae are", "whereas B. steyermarkii", "chimanta", "BO"),
    ("B. steyermarkii is dominant on the upper slopes of Auyán", "Other important trees are", "auyan", "BO"),
    ("Other important trees are Podocarpus spp. (Podocarpaceae), Magnolia", "These low, evergreen, high-tepui", "tepuyes_caroni", "BO"),
    ("tepui forests on peat are always dominated", "The uppermost forest belt", "tepuyes_caroni", "BO"),
    ("The dominant trees in this medium-sized (20--25 m), evergreen, montane forest are Pradosia", "Interesting upper montane", "sarisarinama", "BO"),
    ("Interesting upper montane forests occur on the higher summits of the Jaua", "Due to a very low population", "jaua", "BO"),
    ("In the first area, a very moist", "The upper montane forest visited on Serranía Uasadi", "maigualida", "-"),
    ("According to Boom (1990a), who made a detailed", "In another forest inventory made by Finol", "maniapure", "BO"),
    ("In another forest inventory made by Finol", "Medium-sized (12--25 m), evergreen, basimontane", "parguaza", "BO"),
    ("Its dominant species, Caryocar pallidum", "Finally, medium-sized, evergreen, submontane", "pijiguaos", "BO"),
    ("collected the following common, large trees in the valley between", "Finally, dense, low-sized, wet", "yutaje", "AM"),
    ("On Cerro Yaví, the dominant trees are", "whereas on Cerro Yutajé", "yavi", "AM"),
    ("whereas on Cerro Yutajé, at an elevation", "[C]Forests of the Cuao-Sipapo massif", "yutaje", "AM"),
    ("Near the summit of Cerro Cuao", "In his account of the vegetation", "cuao", "AM"),
    ("described a small forest community growing", "This azonal fringe forest", "autana", "AM"),
    ("The latter, a wet forest, has approximately", "Although the lower slopes of Cerro Yapacana", "yapacana", "AM"),
    ("A small forest island, situated at", "[C]Forests of the Duida-Marahuaka massif", "paru", "AM"),
    ("Typically lowland plants such as the palm", "Low (7--10 m), evergreen, upper", "duida", "AM"),
    ("Low (7--10 m), evergreen, upper", "Finally, according to Delascio", "duida", "AM"),
    ("Finally, according to Delascio and Steyermark", "Few other tepuis", "marahuaka", "AM"),
    ("The most important tree species of these forests, which were studied", "Along the west-central edge of Sierra Parima", "parima_norte", "AM"),
    ("cited the following species for low forest patches", "Because of the lack of Bonnetia", "aracamuni", "AM"),
    ("According to Maguire (1972a), the dominant trees", "Considering the enormous physiographic", "neblina", "AM"),
    # --- arbustales
    ("The dominant species are Platycarpum rhododactylum", "In the Gran Sabana, another type", "caroni_paragua", "BO"),
    ("The following species dominate in these shrublands: Euphronia", "On the summit of Cerro Guaiquinima", "gran_sabana_arbustales", "BO"),
    ("On the summit of Cerro Guaiquinima, at elevations between 800", "Another upland region in the Paragua", "guaiquinima", "BO"),
    ("Another upland region in the Paragua", "At higher elevations in the meso", "marutani", "BO"),
    ("On Auyán-tepui, a relatively homogeneous", "The huge, fragmented Chimantá", "auyan", "BO"),
    ("The second type, tall, paramoid scrub", "Several other scrub types occur", "chimanta", "BO"),
    ("The most frequent species of sclerophyllous shrubs or low trees recorded", "The shrublands on the southern summit", "sarisarinama", "BO"),
    ("due to the striking predominance of Bonnetia jauaensis", "In the Sierra de Maigualida, there are occasional", "jaua", "BO"),
    ("In the Sierra de Maigualida, there are occasional", "[B]Shrublands of the Northern Amazonas", "maigualida", "-"),
    ("It is dominated mostly by Bonnetia crassa", "Similar shrublands also occur", "guanay", "-"),
    ("It is dominated mostly by Bonnetia crassa", "Several types of shrublands occur on the summits of the Cuao", "yutaje", "AM"),
    ("Several types of shrublands occur on the summits of the Cuao", "[B]Shrublands of the Northwestern", "cuao", "AM"),
    ("The most frequent species of these interesting shrublands are Humiria", "Farther south, especially in the drainages", "arenas_atabapo", "AM"),
    ("Along the many black-water creeks", "[B]Upland and Highland Scrub", "boyales", "AM"),
    ("Dominant families are Malpighiaceae (Diacidia", "The summits of Cerro Duida", "paru", "AM"),
    ("The upland scrub is 3--6 m tall, dense", "The dense shrublands on the western side", "duida", "AM"),
    ("The dense shrublands on the western side of the summit", "Finally, on the summits of the large Sierra", "huachamacari", "AM"),
    ("It is a dense plant community approximately 2--3 m tall", "According to a hypothesis by Givnish", "neblina", "AM"),
    # --- sabanas y herbazales
    ("Their herbaceous layer is dominated by flood-resistant", "[C]Lowland savannas of northeastern", "delta_sabanas", "DA"),
    ("The main herbaceous species are Trachypogon plumosus, Axonopus", "West of El Dorado to the lower", "sabanas_ne_bolivar", "BO"),
    ("West of El Dorado to the lower", "Another treeless, open savanna type", "dorado_paragua", "BO"),
    ("Another treeless, open savanna type", "Another physiognomically very peculiar", "caroni_medio", "BO"),
    ("Another physiognomically very peculiar", "[C]Lowland savannas of northwestern", "guaiquinima_piedemonte", "BO"),
    ("The usually dense and tall herb layer is almost always", "The alluvial plains that border", "sabanas_no_bolivar", "BO"),
    ("The alluvial plains that border", "[C]Lowland savannas of Amazonas", "orinoco_vegas", "BO"),
    ("The shrub and tree savannas around Puerto Ayacucho have", "Interestingly, Curatella", "puerto_ayacucho", "AM"),
    ("Interestingly, Curatella americana", "There is so far no satisfactory", "manapiare_ventuari", "AM"),
    ("The flooded savannas of the central and eastern", "[C]Upland savannas of southeastern", "manapiare", "AM"),
    ("The dominant grasses are Axonopus pruinosus", "Palm savannas grow in the wide", "gran_sabana_sabanas", "BO"),
    ("Palm savannas grow in the wide", "The third type, shrub savannas", "gran_sabana_morichales", "BO"),
    ("The third type, shrub savannas", "Opinions vary considerably", "gran_sabana_sur", "BO"),
    ("The dominant herbs are Trachypogon plumosus, Axonopus canescens, and Paspalum", "[C]Savannas of the Sierra Parima", "guanay_cuao_sabanas", "AM"),
    ("The dominant grasses are Axonopus chrysites", "Human-induced savannas are found", "parima_norte", "AM"),
    ("Human-induced savannas are found", "The limited presence of two distinct", "parima_sur", "AM"),
    ("In most cases, these grasslands are dominated by Cortaderia", "which forms dense", "auyan", "BO"),
    ("In most cases, these grasslands are dominated by Cortaderia", "which forms dense", "chimanta", "BO"),
    ("In most cases, these grasslands are dominated by Cortaderia", "which forms dense", "marahuaka", "AM"),
    ("In most cases, these grasslands are dominated by Cortaderia", "which forms dense", "maigualida", "-"),
    ("Completely different high-montane grasslands", "[B]Lowland Meadows", "maigualida", "-"),
    ("These broad-leaved marsh meadows (unit 85", "The second type of meadow grows", "delta_medio", "DA"),
    ("These broad-leaved swampy meadows have", "[C]Lowland meadows of the upper Orinoco", "delta_inferior", "DA"),
    ("In most cases, the genus Schoenocephalium", "[B]Upland and Highland Meadows", "herbazales_alto_orinoco", "AM"),
    ("The dominant herbs are Stegolepis ptaritepuiensis", "Ecologically, Stegolepis seems", "gran_sabana_herbazales", "BO"),
    ("Many of these communities are peculiar rosette meadows", "The second category of highland meadows", "tepuyes_orientales", "BO"),
    ("The second category of highland meadows", "A third type of dense broad-leaved", "ptari_testigos", "BO"),
    ("A third type of dense broad-leaved", "Finally, the summits of the many interior", "auyan", "BO"),
    ("Finally, the summits of the many interior", "[C]Upland meadows of Cerro Guaiquinima", "chimanta", "BO"),
    ("The dominant herb of these meadows is the endemic Stegolepis squarrosa", "Although the broad-leaved meadows of Cerro", "guaiquinima", "BO"),
    ("The meadows that occur on the summit plateaus of the Jaua", "[C]Upland and highland meadows of the tepuis of northern", "jaua", "BO"),
    ("The dominant herbs are Kunhardtia rhodantha (Rapateaceae), Brocchinia melanacra", "The relatively small summit plateau", "maigualida", "-"),
    ("The relatively small summit plateau", "On the summits of the large sandstone massif of Yutajé", "yavi", "AM"),
    ("On the summits of the large sandstone massif of Yutajé", "In the Cuao-Sipapo massif, large", "yutaje", "AM"),
    ("In the Cuao-Sipapo massif, large", "The upland meadows on the summit of the nearby", "cuao", "AM"),
    ("The upland meadows on the summit of the nearby", "Due to limitations of scale on the accompanying vegetation map, all", "autana", "AM"),
    ("The predominant herb is the large, broad-leaved Saxofridericia grandis", "[C]Highland meadows of the Duida", "paru", "AM"),
    ("These meadows (unit 93 on map) occur irregularly", "The herbaceous vegetation of the summit of Cerro Marahuaka", "duida", "AM"),
    ("The herbaceous vegetation of the summit of Cerro Marahuaka", "Finally, the summit of the smaller Cerro Huachamacari", "marahuaka", "AM"),
    ("Finally, the summit of the smaller Cerro Huachamacari", "[C]Upland and highland meadows of the tepuis of southern", "huachamacari", "AM"),
    ("On the southern summit of Cerro Vinilla", "The summit of Cerro Aracamuni lies", "vinilla", "AM"),
    ("The summit of Cerro Aracamuni lies", "There are several herbaceous vegetation types", "aracamuni", "AM"),
    # --- pioneras y acuáticas
    ("together with Vellozia tubiflora (Velloziaceae), Cactaceae", "As soon as the organic", "lajas_noroeste", "-"),
    ("together with the gregarious palm Syagrus", "The flora of these lowland granitic", "lajas_noroeste", "-"),
    ("Other common taxa on these dry lajas", "A third, large complex of lowland", "lajas_este", "BO"),
    ("On the Chimantá massif, species of Lindmania", "On the hump-like, open", "chimanta", "BO"),
    ("On the hump-like, open", "So far, very little is known", "maigualida", "-"),
    ("This Eriocaulon species has", "In the small, mostly seasonal ponds", "duida", "AM"),
    ("Jasarum steyermarkii (Araceae) lives", "and down to 500 m", "gran_sabana_rios", "BO"),
    ("In the black-water rivers of the upper Orinoco and Negro", "At low water levels during", "rios_aguas_negras_amazonas", "AM"),
]
# (lugar o "*", nombre): mencionado, pero no situado allí por la obra
EXCLUIR = {("*", "Neblinaria celiae"): "sinónimo citado de Bonnetia maguireorum (p. 210)",
           ("*", "Schoenocephalium martianum"): "Colombia (Araracuara), p. 229"}
# Grafías de la obra que no están en la WCVP, vistas en el texto: se toman como se imprimen
# (las une o no la regla de grafías, scripts/grafias_obras_regionales.py)
# con la familia que imprime la obra
IMPRESAS = {"Achyrocline satureioides": "Asteraceae", "Befaria sprucei": "Ericaceae", "Bonnetia kathleenae": "Theaceae",
            "Chalepophyllum guianense": "Rubiaceae", "Chrysophyllum sanguineolentum": "Sapotaceae",
            "Cynometra parviflora": "Caesalpiniaceae", "Dictyocaryum ptariense": "Arecaceae",
            "Diplasia karataefolia": "Cyperaceae", "Monopteryx uacu": "Fabaceae",
            "Phyllanthus vacciniifolius": "Euphorbiaceae", "Piranhea trifoliata": "Euphorbiaceae",
            "Pterocarpus amazonica": "Fabaceae", "Stenopadus jauaensis": "Asteraceae",
            "Tabebuia fluviatalis": "Bignoniaceae", "Tyleria breweri": "Ochnaceae"}
# Especie que el fragmento nombra con una frase («This Eriocaulon species»): nombre tomado de la frase anterior
DIRECTAS = [("duida", "Eriocaulon melanocephalum", "AM", 248),
            # impreso «Pithecellobium (=Abarema) longipedunculatum»
            ("sarisarinama", "Pithecellobium longipedunculatum", "BO", 180)]
# En la p. 206 el guanay y el yutajé comparten B. crassa; Gongylolepis jauaensis, B. kathleenae y B. celiae solo
# las da en las cumbres del Yutajé-Coro Coro (fragmento que termina antes para guanay)


def texto():
    """Texto corrido del capítulo con la página de cada carácter."""
    d = pymupdf.open(PDF)
    t, pag = "", []
    for p in PAGS:
        s = re.sub(r"^\s*FVG tables, page \d+\s*", "", d[p - 1].get_text())
        s = re.sub(r"\s+", " ", s).strip() + " "
        t += s
        pag += [p] * len(s)
    return t, pag


def main():
    t, pag = texto()
    generos = cargar_generos()
    filas, vistos, raros = extraer(t, pag, B, generos, EXCLUIR, IMPRESAS)
    filas += [[p, n, e, l] for l, n, e, p in DIRECTAS if (l, n) not in vistos]
    print("No se toman (no son un nombre de la WCVP en ese género; revisar):")
    for r in sorted(set(raros)):
        print("   ", r)
    with OUT.open("w", encoding="utf-8", newline="") as fh:
        fh.write("# Huber 1995, cap. 3 «Vegetation». Generado por scripts/transcribir_huber_1995_vegetacion.py\n")
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["pagina_pdf", "taxon_impreso", "estados", "lugar", "familia"])
        w.writerows(f + [IMPRESAS.get(" ".join(f[1].split()[:2]), "")] for f in filas)
    print(len(filas), "filas;", len({f[1] for f in filas}), "nombres;", len({f[3] for f in filas}), "lugares")


if __name__ == "__main__":
    main()
