"""extraer_nombres_comunes.py - Nombres comunes que imprimen junto a cada especie las obras venezolanas integradas.

Tres clases de fuente, cada una en su archivo de data-curacion/ (los lee el paso «nombres» de build_explorador_data.py):

  nombres_comunes_obras.csv     obras regionales y revisiones con PDF local (OBRAS) y la Flora of the Venezuelan
                                Guayana (nombres tras la raya de la cabecera: «Euterpe oleracea Mart. … –Manaca, Palmito.»)
                                Los de la FVG y los de las obras «revisada» no los lee este script: están transcritos,
                                vistos en su página, en nombres_comunes_revisados.csv
  nombres_comunes_etiquetas.csv nombre común escrito en la etiqueta de un ejemplar colectado en Venezuela
                                (gbif_venezuela_completa.zip, campos vernacularName y occurrenceRemarks)

Solo se toma lo que la obra o la etiqueta escribe, con su página o su ejemplar. Un nombre de especie que no está tal
cual en flora.json, en sus sinónimos o en la lista ya cruzada de la obra (data-fuentes/regionales/compilado) no se
usa; tampoco los «sp.», «cf.» y «aff.». El texto dudoso se descarta (ver `limpiar`), no se corrige.

`decision` = excluir retira la fila y `nombres_corregidos` la sustituye (p. ej. una letra mal leída, vista en la
imagen); ambas columnas y `nota_revision` se conservan al regenerar.

Uso:  python scripts/extraer_nombres_comunes.py [obras] [fvg] [etiquetas]      (sin argumentos, todo)
"""
from __future__ import annotations

import csv
import json
import re
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUR = ROOT / "data-curacion"
REG = ROOT / "data-fuentes" / "regionales"
COMP = REG / "compilado"
LIT = ROOT / "data-fuentes" / "biblioteca_referencia" / "literatura_cientifica_ve"
SAL_OBRAS = CUR / "nombres_comunes_obras.csv"
REVISADOS = CUR / "nombres_comunes_revisados.csv"
SAL_ETQ = CUR / "nombres_comunes_etiquetas.csv"
ZIP_GBIF = ROOT / "data-fuentes" / "gbif_venezuela_completa.zip"

# Obras con nombres comunes y cómo los imprimen:
#   linea   en las líneas que siguen al nombre científico, antes de la forma de vida o del ejemplar
#   tabla   en la celda siguiente a la del nombre científico (una línea; dos si la segunda sigue en minúscula)
#   rotulo  tras un rótulo («Nombre común:», «Nv:», «Common Name.»)
#   antes   en la celda anterior a la del nombre científico
#   revisada transcrita a mano desde su tabla o su texto (nombres_comunes_revisados.csv)
#   sangria en la columna de la derecha, separada por espacios, y en las líneas que siguen a una coma
OBRAS = {
    "catalogo_monagas_larez_2025": "linea", "delta_monagas_larez_2011": "linea",
    "sipapo_camaripano_2003": "linea", "arbustivas_cuao_sipapo_avendano_2006": "linea",
    "trepadoras_cuao_sipapo_fedon_2005": "linea", "dendrologico_cuao_sipapo_morales_2005": "linea",
    "puerto_ayacucho_nozawa_2019": "linea", "ciudad_bolivar_diaz_2007": "linea",
    "coromoto_cuao_guevara_2009": "sangria",
    "rio_san_jose_imataca_diaz_2010": "tabla", "las_delicias_bolivar_diaz_2007": "tabla",
    "rio_kakada_caura_diaz_2012": "tabla", "cano_kani_caura_diaz_2012": "tabla",
    "yudi_erebato_diaz_perez_2022": "tabla",
    "bloque_junin_llanos_gordon_2012": "tabla", "arboreas_maracaibo_soto_2014": "tabla",
    "valle_pascua_arvenses_gamez_2011": "tabla", "pn_mochima_cumana_2008": "tabla",
    "guaribe_bosque_seco_miliani_2008": "antes",
    "paramos_dicot_briceno_2002": "rotulo", "paramos_monocot_briceno_2006": "rotulo",
    "psidium_rivero_2017": "rotulo", "erythrina_avendano_2014": "rotulo", "inga_zulia_soto_2012": "rotulo",
    "passiflora_hato_pinero_delascio_2006": "rotulo", "manglares_sucre_cumana_2010": "rotulo",
    "guaramacal_monocot_dorr_2014": "rotulo", "mucubaji_vivas_2011": "rotulo",
    "kanarakuni_delascio_2023": "revisada", "cultivos_jodi_zent_2012": "revisada", "trepadoras_joti_zent_2016": "revisada",
    "agricultura_pume_saturno_2016": "revisada", "icacinaceae_duno_2013": "revisada", "prosopis_luz_maracaibo_vera_2022": "revisada",
    "calabozo_arroz_vivas_2010": "revisada", "guaribe_dos_fincas_rengifo_2008": "revisada",
    "llanos_altos_centrales_soler_2014": "revisada", "mapirito_morichal_maturin_romero_2023": "revisada",
    "epifitas_morichal_maturin_romero_2025": "revisada",
    "malezas_maracaibo_villarreal_2010": "revisada",   # solo los que la obra marca como nombre local (***)
}
# Obras que dan toda su columna de nombres en una lengua: los castellanos de esa columna, aparte.
# Yudi-Erebato: «Nombre común (Yekuana)»; Kakada: nombres dados por baquianos yekuanas (p. 277)
OBRA_LENGUA = {"yudi_erebato_diaz_perez_2022": ("Yekuana", set()),
               "rio_kakada_caura_diaz_2012": ("Yekuana", {"Cerbatana", "Seje pequeño", "Seje", "Platanillo", "Tirita"})}
# PDF local con otro nombre que el del catálogo de obras
PDF_LOCAL = {"guaramacal_monocot_dorr_2014": "Dorr_2014_Flora_Guaramacal_Monocotyledons.pdf"}
FVG_VOLS = {2: "flora_guayana_vol2_1995", 3: "flora_guayana_vol3_1997", 5: "flora_guayana_vol5_1999", 6: "flora_guayana_vol6_2001"}   # el vol. 7 (Orchidaceae) no da nombres comunes
# Colecciones cuyo nombre común es una lista recopilada para la especie (de cualquier país), no la etiqueta del ejemplar
ETQ_EXCLUIDAS = {"18da9e5d-8966-4893-bf70-b3911152d991",   # Herbario Nacional Colombiano (COL)
                 "589460eb-115b-4e81-b5c8-63e50cc23f2a"}   # Herbarium digital de la Faja del Orinoco (LSIGMA-USB)
# Herbarios que escriben el nombre de la etiqueta; los demás ponen nombres en inglés, chino… propios de su base de datos
ETQ_VERNACULAR = {"f33dbf7e-7b24-4bff-aca2-5c1b500f8120", "318730e8-4140-4297-b03c-4d34d0b6e0bd"}   # PORT, MG


def plano(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t or "") if not unicodedata.combining(c)).lower().strip()


# --- Nombres científicos ----------------------------------------------------------------------------------
class Lexico:
    """nombre científico (sin tildes) -> powo_id, si lleva a una sola especie de flora.json."""

    def __init__(self):
        fl = json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))
        self.nombre = {s[19]: s[3] for s in fl["species"]}
        pid = {s[0]: s[19] for s in fl["species"]}
        d = defaultdict(set)
        for s in fl["synonyms"]:
            d[plano(s[0])].add(pid[s[1]])
        self.gen = {plano(s[2]) for s in fl["species"]} | {k.split()[0] for k in d}
        for s in fl["species"]:
            d[plano(s[3])] = {s[19]}          # el nombre aceptado manda sobre un sinónimo homónimo
        self.dic = {k: next(iter(v)) for k, v in d.items() if len(v) == 1}
        aut = " ".join([s[25] or "" for s in fl["species"]] + [s[5] or "" for s in fl["synonyms"] if len(s) > 5])
        self.aut = {plano(x) for x in re.findall(r"[^\W\d_]{3,}", aut)}
        self.obra = {}
        self.erratas = erratas()
        self.epi = {w for k in d for w in k.split()[1:]}
        # Un nombre de una palabra que es también un género o un epíteto («Guazuma», «Tamarindus») solo vale si ya
        # figura como nombre común en la UICN o en las obras publicadas
        self.comunes = {plano(x) for s in fl["species"] for x in re.split(r"[,;]", s[18] or "") if x.strip()}
        for f, c in (("pittier_1926_nombres.csv", "nombre_comun"), ("pittier_1926_nombres.csv", "sinonimos"), ("flora_llanos_estados.csv", "nombres_comunes")):
            with open(CUR / f, encoding="utf-8") as fh:
                for x in csv.DictReader(fh):
                    self.comunes |= {plano(n) for n in re.split(r"[,;|]", re.sub(r"\([^)]*\)", "", x.get(c) or "")) if n.strip()}

    def de_obra(self, oid: str) -> dict:
        if oid not in self.obra:
            m, p = defaultdict(set), COMP / f"{oid}.json"
            if p.exists():
                for sp in json.loads(p.read_text(encoding="utf-8"))["species"]:
                    for n in sp.get("origNames") or []:
                        w = re.sub(r"[×*]\s*", "", n).split()
                        m[plano(" ".join(w[:2]))].add(sp["powoId"])
            self.obra[oid] = {k: next(iter(v)) for k, v in m.items() if len(v) == 1 and next(iter(v)) in self.nombre}
        return self.obra[oid]

    def busca(self, binomio: str, oid: str = "") -> str:
        k = plano(binomio)
        return (oid and self.de_obra(oid).get(k)) or self.dic.get(k, "")


# --- Limpieza de los nombres comunes ----------------------------------------------------------------------
# Forma de vida o hábitat: donde aparece termina la lista de nombres. «Palma», «Bejuco», «Hierba» o «Árbol» también
# empiezan nombres comunes («Bejuco de agua»), así que solo cortan seguidos de lo propio de una descripción.
FORMA = (r"(?:Árbol(?:es|ito)?|Arbol(?:ito)?|Arbusto|Arbustiv[ao]|Hierba|Hierbas|Bejuco|Liana|Trepadora|Palma|Palmera|Planta|Helecho|Epífita|"
         r"Hemiepífita|Sufrútice|Subarbusto|Subfrútice|Graminiforme|Parásita|Hemiparásita|Acuática|Estípite|Enredadera|Roseta|Suculenta|Cespitosa|Escandente|Tallo)")
CORTE = re.compile(
    FORMA + r"(?=\s*(?:$|[.;,(]|de \d|de hasta|de porte|hasta|con |o |u |y |a orilla|muy|poco|en |que |\d|peque|baj[ao]\b|median|grande de|alt[ao]s?\b|delgad|robust|"
    r"leños|trepad|volub|terrest|anual|bianual|bienal|perenn|erect|erguid|epíf|acuát|rastrer|herb|postr|decumb|litó|rupí|rupic|saxíc|cultiv|escand|"
    r"arbust|arborescente|suculent|estolon|rizomat|cespit|parás|hemi|subfrut|ramific|glabr|pubesc|flotant|arraig|emerg|sumerg|palust|subl|sufr|monoic|dioic|latex|látex|caduc|siempre))"
    r"|\b(?:Bosques?|Sabanas?|Exsiccata|Distribuci[oó]n|Observaci[oó]n|Material|Usos?|Hábitats?|Matorral(?:es)?|Cultivad[ao]|Morichal(?:es)?|Herbazal(?:es)?|"
    r"Ornamental|Maderable|Forraj\w+|Medicinal|Endémica|Afloramient\w+|Riberas?|Orillas?|Flores?|Frutos?|Hojas)\b(?=\s*(?:[.;,(]|$|de |del |en |y |ribere|húmed|siempre|sec[ao]s?|abiert|blanc[ao]s? |verd|amari|roj|mora|lila|crem))"
    r"|\b(?:Obs\.|En (?:bosque|sabana|matorral|orilla|suelo|lugar|morich|conuco|borde|vertiente|afloram)|[A-Z]\. ?(?:[A-Z]\. ?)?[A-Z][a-zé]+ \d)")
INGLES = re.compile(r"\b(?:the|and|of|tree|shrub|stem|leaves|leaf|flowers?|fruits?|herb|vine|grass|palm|flora|see|with|from|this|not|used|or|in|to|for|name|known|weed|plants?)\b", re.I)
RUIDO = re.compile(r"\b(?:especie|género|sinónimo|nombre|común en|abundante|escas[ao]|frecuente|estado|municipio|parque|nacional|sector|campamento|pozo|observaci|familia|"
                   r"distribuci|registro|nuevo|snm|herbario|colector|colect|desconocid|no se |no existe|sin nombre|ver |véase|kunth|willd|maguire|steyerm|"
                   r"anual|perenne|alimenticio|américa|continuaci|tabla|anexo|ernstia|venezuela|sp\b|spp\b|var\b|subsp\b|flora|usos?)\b", re.I)


REVISTA = set("sect sw cav syn gen repert nachr handb prodr labiat dal enum stirp tabl biol amer amcr brad cat jahrb graf diss symb bot fol sept revis natuurk selsk arch hispan anz voy trans "
              "auct pers poepp vahl veil liint ex and the cent acad notizbl beih eclog recueil natuurk petersbourg petersburgsk flowered naturwiss systemo syst iter".split())


# Hábitat, porte o descripción que no son nombres aunque estén en la lista
DESCRIPCION = re.compile(r"^(?:Bosques? |Bosques?$|Sabanas? |Sabana$|Áreas |M[aá]rgen(?:es)? |Arbustales|Herbazales|Matorral|Morichales|Hierba (?:lact|proc|subp|asc|pil|verde|tom|frut|reó|sapr|recost|hidr|asil|bamb|tub)|"
                         r"Cactus |Liana |Sufrútice|Árbol-|Árbol a|Arbusto[ -]|Helecho [Tt]err|Epífit|Litófil|Terrestre|Rupícola|Geófita|Trepadora |Cardón columnar|Parásita |Hojas simples)"
                         r"|asilvestrad|recostadiz")


def erratas() -> list[tuple[str, str, str]]:
    """data-curacion/nombres_comunes_erratas.csv: (obra o comienzo de su id, texto leído, nombre correcto o vacío)."""
    with open(CUR / "nombres_comunes_erratas.csv", encoding="utf-8") as fh:
        return [(r["id_obra"], r["leido"], r["correcto"]) for r in csv.DictReader(fh)]


def depura(nombres: list[str], taxon: str, lex: Lexico, oid: str) -> list[str]:
    """Aplica las erratas de lectura vistas al revisar la lista y quita los epítetos y las descripciones."""
    fvg = oid.startswith("flora_guayana")
    mal = {a: b for o, a, b in lex.erratas if oid.startswith(o)}
    out = []
    for n in nombres:
        if fvg:                                  # la ñ se lee «fi» y pierde la tilde: «montafiero», «montanero»
            n = re.sub(r"fi(?=[aeo]\w*)", "ñ", n) if n not in mal else n
            n = re.sub(r"montan(?=er[oa])", "montañ", n)
        out += mal[n].split("; ") if n in mal else [n]
    out = [n for n in out if n and not DESCRIPCION.search(n)]
    return [n for n in sin_epitetos(out, taxon, lex, fvg) if mal.get(n, n)]


def sin_epitetos(nombres: list[str], taxon: str, lex: Lexico, fvg: bool = False) -> list[str]:
    """Quita el epíteto que la maqueta deja pegado («Racemosa Jicaquillo») y las palabras que son nombres científicos."""
    propias = set(plano(re.sub(r"[.×]", " ", taxon)).split())
    out = []
    for n in nombres:
        w = n.split()
        while len(w) > 1 and plano(w[0]) in propias:
            w = w[1:]
        n = " ".join(w)
        k = plano(re.sub(r"\([^)]*\)", "", n))
        if k in propias and k not in lex.comunes or (" " not in k and k not in lex.comunes and (k in lex.gen or k in lex.epi and re.search(r"(us|um|is|ii|ens|ea|ata|osa|ica|ana|aria|ides|ima|ora|ula|yx|ta|ra|x)$", k))):
            continue
        if k not in lex.comunes:
            base = re.sub(r"\([^)]*\)", "", n).split()
            if not base:
                continue
            if any(x[:1].isupper() and len(x) > 2 and plano(x.strip(".")) in lex.aut or plano(x) in lex.epi and re.search(r"(us|um|is|ii|ae|ata|ens)$", plano(x))
                   or plano(x) in REVISTA for x in base[1:]) or re.search(r"\(.*(?:\.|DC|auct)|[ßÆ]|[a-z][A-Z]", n):
                continue
            if len(k) <= 4 and "(" not in n and fvg or plano(base[0]) in REVISTA:
                continue
        m = re.fullmatch(r"([^\W\d_]+) [oó] ([^\W\d_]+)", n)      # «Guaba o Guama»: dos nombres
        for x in ([m[1], m[2]] if m else [n]):
            x = x[:1].upper() + x[1:]
            if plano(x) not in {plano(o) for o in out}:
                out.append(x)
    return out


PUEBLOS = set("arekuna pemon taurepan kamarakoto yekwana ye'kwana yekuana piaroa panare yanomami warao baniva baniwa curripaco guahibo jivi hodi joti kariña guajiro yeral bare criollo".split())


def limpiar(texto: str, lex: Lexico) -> list[str]:
    """Lista de nombres comunes de un trozo de texto; [] si no lo parece."""
    t = re.sub(r"\s+", " ", texto.replace("­", "")).strip(" .;,:–—-")
    t = re.sub(r"[“”\"«»*]", "", t).replace("´", "'").replace("’", "'").replace("‘", "'").replace("`", "'")
    if not t:
        return []
    # Las comas dentro de un paréntesis no separan nombres: «kuma (Yekuana, Ye'kwana)»
    trozos, nivel, ini = [], 0, 0
    for i, c in enumerate(t):
        nivel += (c == "(") - (c == ")")
        if nivel <= 0 and c in ",;/|":
            trozos.append(t[ini:i]); ini = i + 1
    trozos.append(t[ini:])
    out, vistos = [], set()
    for x in trozos:
        x = re.sub(r"^(?:y|o|e|ó) ", "", x.strip(" .:–—-")).strip()
        if x.count("(") > x.count(")"):
            x += ")"
        base = re.sub(r"\([^)]*\)", "", x).strip()
        if plano(base) in PUEBLOS or not (3 <= len(base) <= 38) or len(base.split()) > 5 or re.search(r"[\d=<>+%&@#\[\]?]", x) or base.count(".") > 0:
            continue
        if not re.fullmatch(r"[^\W\d_][^\W\d_'’ñëïöü \-]*(?:\([^)]*\))?[^\W\d_' \-]*", base) and re.search(r"[^\w' \-]", base):
            continue
        if INGLES.search(base) or RUIDO.search(base):
            continue
        w = plano(base).split()
        if len(w) >= 2 and " ".join(w[:2]) in lex.dic:           # nombre científico
            continue
        if base[:1].isupper() and all(p in lex.aut for p in w):  # autores: «Woodson», «Steudel»
            continue
        if w[0].endswith("aceae"):
            continue
        k = plano(x)
        if k not in vistos:
            vistos.add(k)
            out.append(x[:1].upper() + x[1:])
    return out


# --- Lectura de los PDF -----------------------------------------------------------------------------------
BIN = re.compile(r"^(?:\d{1,3}\.- ?)?[\s*•†+?–-]*(?:×\s*)?([A-Z][a-zë]{2,}|[A-Z][a-z]{0,2}\.)\s+(?:×\s*|cf\.\s*|aff\.\s*)?([a-zë-]{3,}|sp\.|spp\.)(?=[\s.,(]|$)")


def paginas_pdf(ruta: Path) -> tuple[list[list[str]], list[str]]:
    """Líneas de cada página del PDF y su número impreso (si no se reconoce, «N del PDF»)."""
    import pymupdf
    doc = pymupdf.open(ruta)
    P = [[re.sub(r"[ \t\r]+$", "", l) for l in p.get_text().split("\n")] for p in doc]
    votos = Counter()
    for i, ls in enumerate(P):
        util = [l.strip() for l in ls if l.strip()]
        for l in set(util[:4] + util[-4:]):
            m = re.fullmatch(r"(?:MS)?(\d{1,4})(?:\s+\D.*)?|\D.*?\s(\d{1,4})", l)
            if m:
                votos[int(m[1] or m[2]) - i] += 1
    des, n = votos.most_common(1)[0] if votos else (None, 0)
    if n < max(3, len(P) * 0.35):
        des = None
    return P, [str(i + des) if des is not None and i + des > 0 else f"{i + 1} del PDF" for i in range(len(P))]


def es_autor(l: str, lex: Lexico) -> bool:
    """La línea sigue la autoría del nombre científico («Steyerm. & Frodin»)."""
    w = re.findall(r"[^\W\d_]{2,}", l)
    return bool(w) and (bool(re.search(r"&| ex |^ex |^\(|\)$|^[^(]*\)", l)) and not re.search(r"\([^)]{3,}\)$", l) or all(plano(x) in lex.aut or x in ("ex", "et", "al", "f", "fil", "Hook") for x in w))


def bloques(P, pag, lex):
    """(página, binomio, líneas que siguen, líneas anteriores) por cada encabezado de especie."""
    gen, act, prev = "", None, []
    for ls, p in zip(P, pag):
        for l in ls:
            s = l.strip()
            if not s:
                continue
            m = BIN.match(l)
            g = m and m[1]
            if g and g.endswith(".") and gen and gen.startswith(g[:-1]):
                g = gen
            if m and plano(g) in lex.gen:
                if act:
                    yield act
                gen = g
                act = [p, f"{g} {m[2]}", [l[m.end():]], prev[-2:]]
            elif re.match(r"^\W*(?:\d+\.\s*)?[A-Z][A-Za-z]+(?:ACEAE|aceae)\b", s):
                if act:
                    yield act
                act = None
            elif act and len(act[2]) < 16:
                act[2].append(l)
            prev.append(s)
    if act:
        yield act


def quita_autor(resto: str, lex) -> str:
    """Lo que queda en la misma línea del nombre científico, sin la autoría: tras un hueco de tabla o tras el autor."""
    partes = re.split(r"\s{3,}|\t", resto.strip())
    if len(partes) > 1:
        return " ".join(partes[1:])
    w, i = resto.split(), 0
    while i < len(w):
        n = re.sub(r"[^\w]", "", w[i])
        if n and not (plano(n) in lex.aut or w[i].endswith(".") or re.search(r"[().&]", w[i]) or w[i] in ("ex", "in", "et", "f", "var", "subsp", "de", "von", "ex.") or n.isdigit()):
            break
        i += 1
    return " ".join(w[i:])


def une(a: str, b: str) -> str:
    return a[:-1] + b if re.search(r"[a-zñáéíóú]-$", a) and b[:1].islower() else f"{a} {b}".strip()


def nombres_bloque(modo: str, lineas: list[str], antes: list[str], lex: Lexico) -> list[str]:
    if modo == "sangria":
        t = ""
        for i, l in enumerate(lineas[:4]):
            m = re.search(r"\s{3,}(\S.*)$", l)
            if m or t.endswith(","):
                t = f"{t} {m[1] if m else l.strip()}".strip()
            elif i:
                break
        return limpiar(re.sub(r"\s{2,}", " ", t), lex)
    cab = quita_autor(lineas[0], lex)
    resto = [l.strip() for l in lineas[1:] if l.strip()]
    if modo == "antes":
        return limpiar(antes[-1], lex) if antes and re.match(r"[A-ZÁÉÍÓÚ]", antes[-1]) else []
    if modo == "tabla":
        for i, l in enumerate(([cab] if cab else []) + resto[:3]):
            l = re.sub(r"\([lmr]\*+\)", "", l)
            if es_autor(l, lex) or re.search(r"\d", l) and re.match(r"[A-Z]\. ", l):
                continue
            if CORTE.match(l) or re.fullmatch(r"[A-Z][a-z]?|–|Hp.*|Ha.*|S o .*|T .*|Ar.*|Obs\.?|\d.*", l):
                if re.fullmatch(r"Hp.*|Ha.*|S o .*|T .*|Ar|A|T|H|S|Hierba.*|T", l):
                    continue          # columna de forma de crecimiento delante del nombre común (Río Tigre)
                return []
            j = ([cab] if cab else []) + resto
            sig = j[i + 1] if i + 1 < len(j) else ""
            if l.endswith(",") or re.fullmatch(r"[a-záéíóúñ' ]{3,22}", sig) and not es_autor(sig, lex):
                l = une(l, sig)
            return limpiar(l, lex)
        return []
    # linea
    t = cab
    empezado = bool(cab)
    for l in resto:
        if not empezado and es_autor(l, lex) and not l.startswith("“"):
            continue
        empezado = True
        t = une(t, l)
        if CORTE.search(t):
            break
    m = CORTE.search(t)
    if not m:
        return []
    t = t[:m.start()]
    # restos de autoría delante de los nombres («…) Kuntze Merey»): solo si termina en punto o paréntesis
    t = re.sub(r"^.*?(?:\)|&|\bex\b)\s*[A-Z][\w.]*\.?\s+(?=[A-ZÁÉÍÓÚ“a-z])", "", t) if re.search(r"&|\bex\b|^[^(]*\)", t) else t
    return limpiar(t.rstrip(" ."), lex)


ROTULO = re.compile(r"(?i:nombres?\s+(?:comun(?:es)?|común|vern[aá]cul[oa]s?|vulgar(?:es)?)(?:\s+y\s+usos)?\s*:|n\.?v\.?:|Common Names?\.\s*\n)")


def leer_rotulos(P, pag, lex, oid):
    """Obras con rótulo: el nombre pertenece a la última especie aceptada que encabeza el tratamiento."""
    act, gen = None, ""
    for ls, p in zip(P, pag):
        txt = "\n".join(ls)
        ev = []
        pos = 0
        for l in ls:
            m = BIN.match(l)
            h = re.match(r"([A-Z][a-zë]{3,}) (?:[A-Z(]|ex\b|L\.)", l)
            if h and len(l) < 60 and plano(h[1]) in lex.gen and "[" not in l and "]" not in l:   # encabezado de género: «Azorella Lam.»
                gen = h[1]
            if m:
                g = gen if m[1].endswith(".") and gen.startswith(m[1][:-1]) else m[1]
                if plano(g) in lex.gen and not m[2].startswith("sp"):
                    b = f"{g} {m[2]}"
                    # dentro del tratamiento, un sinónimo o una comparación no cambia de especie
                    if lex.de_obra(oid).get(plano(b)):
                        ev.append((pos, "sp", b))
                    elif oid.startswith("paramos"):      # otra entrada, que la lista no recoge: su nombre no es de la anterior
                        ev.append((pos, "sp", None))
                        gen = g
            pos += len(l) + 1
        for m in ROTULO.finditer(txt):
            ev.append((m.start(), "nv", m.end()))
        for _, k, v in sorted(ev, key=lambda e: e[0]):
            if k == "sp":
                act = v
            elif act:
                t = re.sub(r"-\n(?=[a-zñáéíóú])", "", txt[v:v + 420]).replace("\n", " ")
                if oid == "mucubaji_vivas_2011":      # «Frailejón manso - L. Ruiz-Terán 332, Me (VEN); …»: se quita el colector
                    t = re.sub(r"[-–] ?[A-ZÁ][^;]*?\((?:VEN|MER|\d{4})[^)]*\)(?:, [A-ZÁ][^;]*?\((?:VEN|MER|\d{4})[^)]*\))*", "", re.sub(r"\s+", " ", t))
                t = re.split(r"\.(?:\s|$)|\s{3,}|Usos|Árbol de|Material exam", t)[0]
                yield p, act, limpiar(re.sub(r"\s\([A-Z][a-záéíóú]+[^)]*\d{4}[^)]*\)", "", t), lex)


def con_lengua(oid: str, noms: list[str]) -> list[str]:
    """Pone entre paréntesis la lengua de los nombres cuando la obra la da para toda la lista, no en cada nombre."""
    if oid in OBRA_LENGUA:
        lengua, castellano = OBRA_LENGUA[oid]
        return [n if "(" in n or n in castellano else f"{n} ({lengua})" for n in noms]
    if oid == "coromoto_cuao_guevara_2009":    # «el nombre vulgar en castellano, y luego en lengua Piaroa» (p. 283)
        return [n if not i or "(" in n or re.match(r"Palo (Liso|e.? ?(Mani|Tucán))$", n) else f"{n} (Piaroa)" for i, n in enumerate(noms)]
    if oid == "delta_monagas_larez_2011":      # «entre paréntesis los de la etnia Warao»: «Moriche (Ojiru)»
        out = []
        for n in noms:
            m = re.fullmatch(r"(.*?) *\(([^)]*)\)", n)
            out += [m[1]] + [f"{x[:1].upper()}{x[1:]} (Warao)" for x in m[2].split(", ")] if m else [n]
        return out
    return noms


def leer_obra(oid: str) -> list[dict]:
    lex = Lexico()
    if OBRAS[oid] == "revisada":
        return revisada(oid, lex)
    with open(REG / "catalogo_obras.csv", encoding="utf-8-sig") as fh:
        pdf = next(r["archivo_pdf"] for r in csv.DictReader(l for l in fh if not l.startswith("#")) if r["id_obra"] == oid)
    pdf = PDF_LOCAL.get(oid, pdf)
    ruta = next((r for r in (REG / "pdfs" / pdf, REG / pdf, LIT / Path(pdf).name) if r.is_file()), None)
    if not ruta:
        print(f"   {oid}: sin PDF local ({pdf})")
        return []
    P, pag = paginas_pdf(ruta)
    modo = OBRAS[oid]
    it = leer_rotulos(P, pag, lex, oid) if modo == "rotulo" else (
        (p, b, nombres_bloque(modo, ls, an, lex)) for p, b, ls, an in bloques(P, pag, lex))
    out, vistos = [], set()
    for p, b, noms in it:
        pid = lex.busca(b, oid)
        noms = con_lengua(oid, depura(noms, b, lex, oid))
        # Un nombre fuera de la lista de la obra es una mención en el texto, no una entrada
        if not noms or not pid or plano(b) not in lex.de_obra(oid) or plano(b) in vistos:
            continue
        vistos.add(plano(b))
        out.append({"id_obra": oid, "pagina": p, "taxon": b, "powo_id": pid, "nombres": "; ".join(noms)})
    return out


# --- Flora of the Venezuelan Guayana ----------------------------------------------------------------------
def revisada(oid: str, lex: Lexico) -> list[dict]:
    """Nombres de una obra ya transcritos, vistos en su página (data-curacion/nombres_comunes_revisados.csv)."""
    with open(REVISADOS, encoding="utf-8") as fh:
        filas = [r for r in csv.DictReader(fh) if r["id_obra"] == oid]
    out = []
    for r in filas:
        pid = lex.busca(" ".join(re.sub(r"[×]\s*", "", r["taxon"]).split()[:2]), oid)
        if pid:
            out.append({**r, "powo_id": pid})
        else:
            print(f"   {oid}: {r['taxon']} (p. {r['pagina']}) no está en flora.json")
    return out


def leer_fvg(vol: int) -> list[dict]:
    """Nombres de la Flora of the Venezuelan Guayana. Si el volumen está revisado, su lectura manda; si no (un volumen
    nuevo), se toman del texto óptico: tras una raya en la cabecera de la especie (las demás rayas llevan sinónimos)."""
    lex, oid = Lexico(), FVG_VOLS[vol]
    if filas := revisada(oid, lex):
        return filas
    import rasgos_fvg as rf
    _, F = rf.filas(vol)
    tax = sorted({(int(r["pagina_pdf"]), r["taxon_impreso"]) for r in F if r["pagina_pdf"].isdigit()})
    P = {k: v for k, v in rf.paginas(vol).items()}
    fichas = defaultdict(list)
    for f in rf.PREP.glob(f"FVG_vol{vol}_*fichas.jsonl"):
        for l in open(f, encoding="utf-8"):
            d = json.loads(l)
            fichas[(plano(d["genus"]), plano(d["epithet"]))].append(d)
    epit = defaultdict(set)
    for p, t in tax:
        w = re.sub(r"[×]\s*", "", t).split()
        if len(w) > 1:
            epit[p].add((w[0], w[1]))
    out = []
    for p, t in tax:
        w = re.sub(r"[×]\s*", "", t).split()
        if len(w) < 2:
            continue
        inf = re.search(r"\b(?:var|subsp|f)\. (\S+)", t)
        ini = re.escape(plano(w[0])[0])
        cands = [d["text"] for d in fichas[(plano(w[0]), plano(w[1]))] if d["page"] and abs(d["page"] - p) <= 1]
        base = rf.unir(sum(([re.sub(r"^<!--.*", "", x) for x in P.get(q, [])] for q in (p - 1, p, p + 1)), []))
        bp = plano(base)
        if len(bp) == len(base):
            clave = re.escape(plano(inf[1] if inf else w[1]))
            pre = r"(?:var|subsp|f)\. " if inf else rf"\b(?:{re.escape(plano(w[0]))}|{ini}\.) "
            cands += [base[m.start():m.start() + 1100] for m in re.finditer(pre + clave + r"\b", bp)]
        mejor = []
        for c in cands:
            c = c.replace("—", "–")
            # la cabecera acaba donde empieza la descripción o la entrada de otra especie de la página
            for g, e in epit[p] | epit.get(p + 1, set()):
                if e != w[1]:
                    i = c.find(f"{g} {e}", 12)
                    if i > 0:
                        c = c[:i]
            m = re.search(r"\b(?:Stems?|Trees?|Shrubs?|Herbs?|Vines?|Lianas?|Leaves|Leaf|Plants?|Epiphyt\w+|Perennials?|Annuals?|Terrestrial|Small|Large|Slender|Aquatic|Rosul\w+|Treelets?|Subshrubs?|Robust|Erect)\b(?! \()", c[15:])
            cab = c[:15 + m.start()] if m else c[:500]
            noms = []
            for s in re.findall(r"(?:^|[\s.])[–-]\s?([^–]+?)(?=\.\s|\.$|$| –)", cab):
                if re.match(r"[?=]?\s*[A-Z][a-z]+ [a-z-]{3,} (?:\(|[A-Z])", s) or re.search(r"\d", s):
                    continue
                noms += [n for n in limpiar(s, lex) if n not in noms]
            if len(noms) > len(mejor):
                mejor = noms
        mejor = depura(mejor, t, lex, oid)
        pid = lex.busca(" ".join(w[:2]), oid)
        if mejor and pid:
            out.append({"id_obra": oid, "pagina": p, "taxon": t, "powo_id": pid, "nombres": "; ".join(mejor)})
    return out


# --- Etiquetas de herbario --------------------------------------------------------------------------------
NV = re.compile(r"(?i)(?:\bN\.? ?[Vv]\.?\s*[:.]|\|CN\||(?:Common|Local|Vernacular) names?\s*:|\[Vernacular name:\]|Nombres? (?:com[uú]n(?:es)?|vulgar(?:es)?|vern[aá]culos?|local(?:es)?|ind[ií]gena)\s*:)\s*[:.]?\s*")


def nombre_etiqueta(vern: str, notas: str, lex: Lexico) -> list[str]:
    t = vern
    if not t:
        ms = list(NV.finditer(notas))
        t = " | ".join(re.split(r"[.;](?:\s|$)|\||\s{2,}", re.sub(r"^\W*(?:N\.V\.)?\s*", "", notas[m.end():m.end() + 90]))[0] for m in ms)
    t = re.sub(r"(?i)nombres? (?:ind[ií]gena|com[uú]n|vulgar)\s*:?|common name( language)?\s*:?|local name\s*:?", "", t)
    return limpiar(t.replace("|", ";").replace(" = ", " - "), lex)


def leer_etiquetas() -> list[dict]:
    lex = Lexico()
    # Especies que el portal ya no acepta para un ejemplar (identificación dudosa, coordenada…) siguen su propia vía:
    # aquí solo cuentan los ejemplares cuya especie de GBIF está en flora.json.
    mal = {a: b for o, a, b in lex.erratas if o == "etiquetas"}
    z = zipfile.ZipFile(ZIP_GBIF)
    G = defaultdict(lambda: defaultdict(set))
    especies_num = defaultdict(set)              # (colector, número) -> especies
    with z.open("occurrence.txt") as f:
        h = f.readline().decode().rstrip("\n").split("\t")
        I = {x: i for i, x in enumerate(h)}
        iv, ir, isp = I["vernacularName"], I["occurrenceRemarks"], I["species"]
        pist = re.compile(rb"(?i)n\.? ?v\.|\|CN\||name|nombre")
        for l in f:
            p = l.split(b"\t")
            if len(p) <= isp or not (p[iv] or pist.search(p[ir])):
                continue
            v = lambda c: p[I[c]].decode("utf-8", "replace").strip()
            if v("kingdom") != "Plantae" or v("datasetKey") in ETQ_EXCLUIDAS or v("basisOfRecord") != "PRESERVED_SPECIMEN":
                continue
            pid = lex.busca(v("species")) if v("species") else ""
            if not pid:
                continue
            vern = v("vernacularName") if v("datasetKey") in ETQ_VERNACULAR else ""
            quien = " ".join(v("recordedBy").split(";")[0].split(" & ")[0].split())[:60]
            quien = quien.replace(",,", ",")
            quien = "" if quien.lower() == "undefined" else quien
            num = v("recordNumber").split("|")[-1].strip().replace("undefined", "")
            especies_num[(quien, num)].add(pid)
            for n in nombre_etiqueta(vern, v("occurrenceRemarks"), lex):
                G[pid][n].add((v("gbifID"), v("institutionCode") if v("institutionCode") != "INBIO" else "PORT", (quien, num), v("year")))
    # El campo del número no es de fiar en parte de PORT: el mismo «52» de un colector sale en 95 especies. Un número
    # repetido en más de dos especies no se cita, y sus ejemplares se cuentan por su registro de GBIF.
    def cita(x):
        (quien, num), ok = x[2], len(especies_num[x[2]]) <= 2
        return f"{quien or 'Sin colector'}{' ' + num if num and ok else ''} ({', '.join(filter(None, (x[1], x[3])))})"
    unico = lambda x: x[2] if x[2][0] and x[2][1] and len(especies_num[x[2]]) <= 2 else x[0]  # noqa: E731
    out = []
    for pid, ns in G.items():
        juntos = {}
        for n, ej in ns.items():             # erratas y textos que no son un nombre (nombres_comunes_erratas.csv)
            for x in filter(None, mal.get(n, n.capitalize() if n.isupper() else n).split("; ")):
                # «Merey.» y «merey» son el mismo nombre
                juntos.setdefault(plano(x), [x, set()])[1].update(ej)
        for n, ej in juntos.values():
            e = sorted(ej)
            out.append({"powo_id": pid, "especie": lex.nombre[pid], "nombre": n, "n_ejemplares": len({unico(x) for x in e}),
                        "herbarios": "; ".join(sorted({x[1] for x in e if x[1]})), "ejemplares": "; ".join(dict.fromkeys(cita(x) for x in e[:4])),
                        "gbif_ids": "; ".join(x[0] for x in e[:6])})
    return sorted(out, key=lambda r: (r["especie"], plano(r["nombre"])))


# --- Escritura -------------------------------------------------------------------------------------------
def anteriores(ruta: Path, clave) -> dict:
    if not ruta.exists():
        return {}
    with open(ruta, encoding="utf-8", newline="") as fh:
        return {clave(r): r for r in csv.DictReader(fh) if r.get("decision") or r.get("nombres_corregidos") or r.get("nota_revision")}


def escribe(ruta: Path, filas: list[dict], clave, revision: tuple):
    prev = anteriores(ruta, clave)
    campos = list(filas[0]) + list(revision)
    hechas = {clave(r) for r in filas}
    for r in filas:
        r.update({c: prev.get(clave(r), {}).get(c, "") for c in revision})
    # una fila añadida o corregida a mano no se pierde aunque la lectura no la encuentre
    filas += [{c: r.get(c, "") for c in campos} for k, r in prev.items() if k not in hechas and r.get("nombres_corregidos")]
    with open(ruta, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, campos, lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    print(f"{ruta.name}: {len(filas)} filas")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.path.insert(0, str(Path(__file__).parent))
    partes = set(sys.argv[1:]) or {"obras", "fvg", "etiquetas"}
    revision = ("nombres_corregidos", "decision", "nota_revision")
    kO = lambda r: (r["id_obra"], str(r["pagina"]), r["taxon"])
    if partes & {"obras", "fvg"}:
        filas = []
        if SAL_OBRAS.exists() and not {"obras", "fvg"} <= partes:   # la otra mitad se conserva
            fvg = set(FVG_VOLS.values())
            with open(SAL_OBRAS, encoding="utf-8", newline="") as fh:
                filas = [{k: v for k, v in r.items() if k not in revision} for r in csv.DictReader(fh) if (r["id_obra"] in fvg) != ("fvg" in partes)]
        with ProcessPoolExecutor(6) as ex:
            tareas = [ex.submit(leer_obra, o) for o in OBRAS] if "obras" in partes else []
            tareas += [ex.submit(leer_fvg, v) for v in FVG_VOLS] if "fvg" in partes else []
            for t in tareas:
                r = t.result()
                if r:
                    print(f"   {r[0]['id_obra']}: {len(r)} especies con nombre común")
                filas += r
        escribe(SAL_OBRAS, filas, kO, revision)
    if "etiquetas" in partes:
        escribe(SAL_ETQ, leer_etiquetas(), lambda r: (r["powo_id"], plano(r["nombre"])), ("decision", "nota_revision"))


if __name__ == "__main__":
    main()
