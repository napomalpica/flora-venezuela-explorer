# -*- coding: utf-8 -*-
"""
extraer_lugares_por_especie.py
==============================
Obras regionales que dicen en qué sitio vieron cada planta (una columna por sitio, una clave de letras o la
localidad de sus ejemplares) y cuya lista ya estaba en el portal sin ese dato. Lee los PDF locales y escribe
data-curacion/lugares_por_especie.csv:

  id_obra, nombre_original (el de la lista de la obra), lugares (códigos de lugares_obras.csv, separados por «;»),
  texto_impreso (la marca o la localidad que da la obra), pagina

compilar_regionales.py lo une a la lista de la obra por id_obra y nombre_original. No está en los flujos: solo se
ejecuta (con los PDF) si cambia la lista de una de estas obras. Una localidad que no se reconoce va al lugar general
de la obra («rio_caura»); nunca se deduce un sitio que la obra no nombra.

Uso: python scripts/extraer_lugares_por_especie.py
"""
from __future__ import annotations

import csv
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
REG = ROOT / "data-fuentes" / "regionales"
SALIDA = ROOT / "data-curacion" / "lugares_por_especie.csv"
CAMPOS = ["id_obra", "nombre_original", "lugares", "texto_impreso", "pagina"]


def llano(s: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z ]", "", s.lower()).strip()


def pdf(id_obra: str):
    import pymupdf
    with (REG / "catalogo_obras.csv").open(encoding="utf-8-sig", newline="") as fh:
        nombre = next(r["archivo_pdf"] for r in csv.DictReader(fh) if r["id_obra"] == id_obra)
    for base in (REG, REG / "pdfs", REG / "pdfs_flora_venezuela", REG.parent / "biblioteca_referencia" / "literatura_cientifica_ve"):
        if (base / nombre).exists():
            return pymupdf.open(base / nombre)
    raise SystemExit(f"{id_obra}: no está el PDF {nombre}")


def filas(id_obra: str) -> list[dict]:
    with (REG / "csv" / f"{id_obra}.csv").open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def lineas(pagina, tol=3.0):
    """Palabras de la página agrupadas por línea (misma altura)."""
    ws = sorted(pagina.get_text("words"), key=lambda w: ((w[1] + w[3]) / 2, w[0]))
    out, y = [], None
    for w in ws:
        c = (w[1] + w[3]) / 2
        if y is None or abs(c - y) > tol:
            out.append([])
            y = c
        out[-1].append(w)
    return [sorted(l, key=lambda w: w[0]) for l in out]


def texto(pagina) -> str:
    return " ".join(re.sub(r"(\w)-\n(\w)", r"\1\2", pagina.get_text()).split())


# ---------------------------------------------------------------- tablas con una columna por sitio
def tabla(id_obra, paginas, columnas, x_nombre, marca, x_datos):
    """Cada fila de la lista de la obra, buscada en la tabla por su epíteto y su género (o inicial).
    columnas: {lugar: x central}; marca: función(palabra) → bool."""
    doc = pdf(id_obra)
    ent = []
    for p in paginas:
        genero = ""
        for l in lineas(doc[p - 1]):
            nom = [w[4] for w in l if x_nombre[0] <= w[0] < x_nombre[1]]
            mk = [(w[0] + w[2]) / 2 for w in l if w[0] >= x_datos and marca(w[4])]
            sitios = {min(columnas, key=lambda k: abs(columnas[k] - x)) for x in mk}
            es_nombre = len(nom) > 1 and re.match(r"[A-Z][a-zë]*\.?$", nom[0]) and re.match(r"(aff\.|cf\.|×|[a-z][a-zïë\-]+)", nom[1])
            if es_nombre:
                genero = nom[0] if not nom[0].endswith(".") else genero
                ent.append([p, genero, " ".join(nom), set()])
            if ent and sitios and ent[-1][0] == p:
                ent[-1][3] |= sitios
    out = []
    for r in filas(id_obra):
        w = llano(r["nombre_original"]).split()
        cand = [e for e in ent if llano(e[1]) == w[0] and w[-1] in llano(e[2]).split() and w[1] in llano(e[2]).split()]
        cand = cand or [e for e in ent if llano(e[1])[:3] == w[0][:3] and w[-1] in llano(e[2]).split()]
        s = set().union(*[e[3] for e in cand]) if cand else set()
        out.append((r["nombre_original"], [k for k in columnas if k in s], "", cand[0][0] if cand else ""))
    return out


def araya():
    # Tabla 1 (PDF pp. 8-23): zonas A-D (p. 5: Caimancito, Guayacán, Chacopata y Guarapo)
    return tabla("araya_bello_2021", range(8, 24),
                 {"caimancito": 303, "guayacan": 327, "chacopata": 352, "guarapo": 374}, (60, 200),
                 lambda t: t == "*", 294)


def polylepis():
    # Tabla 3 (PDF pp. 8-10): fragmentos B1-B3 en la Sierra Nevada y B4 en La Culata
    r = tabla("polylepis_merida_delgado_2025", range(8, 12),
              {"b1": 293, "b2": 318, "b3": 342, "la_culata": 370}, (118, 285), lambda t: t == "X", 286)
    return [(n, sorted({"la_culata" if x == "la_culata" else "sierra_nevada" for x in s}), t, p) for n, s, t, p in r]


def aguaro():
    # Tabla 1 (PDF pp. 11-16): sitios 1 y 2 (toposecuencia A), 3, 4 y 5 (B), con 0/1
    r = tabla("aguaro_guariquito_montes_2013", range(11, 17),
              {"1": 355, "2": 370, "3": 384, "4": 398, "5": 412}, (48, 275), lambda t: t == "1", 346)
    return [(n, sorted({"toposecuencia_a" if x in "12" else "toposecuencia_b" for x in s}), "sitios " + ", ".join(s) if s else "", p)
            for n, s, t, p in r]


def chaguaramales():
    # Tablas 2 y 3 (PDF pp. 10-13): parcelas SB I, II, III (Santa Bárbara, Falcón) y La Siete (Yaracuy)
    doc, res = pdf("chaguaramales_aroa_colonnello_2015"), {}
    for p in range(10, 14):
        cols = None
        for l in lineas(doc[p - 1]):
            t = [w[4] for w in l]
            if any(x.startswith(("LSSiete", "Siete", "LS")) for x in t) and "SB" in t and "Familia" in t:
                xs = [w[0] for w in l if w[4] == "SB"]
                siete = [w[0] for w in l if w[4].startswith(("LSSiete", "Siete", "LS"))]
                cols = (xs, siete[-1])
                continue
            if cols and re.match(r"[A-Z][a-z]+$", t[0]) and len(t) > 1:
                mk = [w[0] for w in l if re.match(r"\d+(,\d+)*$", w[4]) and w[0] > cols[0][0] - 12]
                corte = (cols[0][-1] + cols[1]) / 2 + 6
                res.setdefault(llano(" ".join(t[:2])), [set(), p])[0].update(
                    "la_siete" if x > corte else "santa_barbara" for x in mk)
    out = []
    for r in filas("chaguaramales_aroa_colonnello_2015"):
        s, p = res.get(llano(" ".join(r["nombre_original"].split()[:2])), (set(), ""))
        out.append((r["nombre_original"], sorted(s), "", p))
    return out


def fosas():
    # Tabla 4 (PDF pp. 10-11): la presencia es una celda negra (dibujo) en la columna de la fosa
    cols = {"bared_9": 223, "ded_3": 263, "dafo_2": 303, "lg_276": 341, "pao_1": 376}
    doc, ent = pdf("fosas_petroleras_hernandez_2017"), []
    for p in (10, 11):
        negras = [d["rect"] for d in doc[p - 1].get_drawings()
                  if d.get("fill") == (0.0, 0.0, 0.0) and d["rect"].width > 12 and d["rect"].height > 6]
        genero = ""
        for l in lineas(doc[p - 1]):
            nom = [w for w in l if w[0] < 200]
            if len(nom) > 1 and re.match(r"[A-Z][a-z]*\.?$", nom[0][4]) and re.match(r"[a-z\-]{4,}", nom[1][4]):
                genero = nom[0][4] if not nom[0][4].endswith(".") else genero
                y = (nom[0][1] + nom[0][3]) / 2
                s = {min(cols, key=lambda k: abs(cols[k] - (r.x0 + r.x1) / 2)) for r in negras if r.y0 <= y <= r.y1}
                ent.append((llano(genero), llano(nom[1][4]), s, p))
    out = []
    for r in filas("fosas_petroleras_hernandez_2017"):
        w = llano(r["nombre_original"]).split()
        c = [e for e in ent if e[0][:3] == w[0][:3] and e[1] == w[1]]
        out.append((r["nombre_original"], [k for k in cols if any(k in e[2] for e in c)], "", c[0][3] if c else ""))
    return out


# ---------------------------------------------------------------- claves de letras
GRAN_SABANA = {"J": "jardin", "M": "mareman", "L": "liworiwo", "Ma": "parupa", "H": "herbazal", "S": "parupa", "B": "parupa"}
GRAN_SABANA_N = {"M": 146, "Ma": 139, "L": 124, "J": 113, "H": 108, "S": 104}   # totales del resumen de la obra


def gran_sabana():
    # Anexo 1 (PDF pp. 37-57): comunidad en la que se vio cada especie («JMLHS»); leyenda en la p. 57
    doc = pdf("gran_sabana_ramirez_2012")
    t, ini = "", {}
    for p in range(37, len(doc) + 1):
        ini[p] = len(t)
        t += texto(doc[p - 1]) + " "
    cod = re.compile(r" ((?:J|Ma|M|L|H|S|B)+) (?:HA|HP|S|A|Ar|T)(?:/| )")
    out, tot, k = [], Counter(), 0
    for r in filas("gran_sabana_ramirez_2012"):
        w = r["nombre_original"].split()
        m = re.compile(r"(?:%s|%s\.) %s" % (re.escape(w[0]), re.escape(w[0][0]), re.escape(w[1]))).search(t, k)
        if not m:
            out.append((r["nombre_original"], [], "", ""))
            continue
        c = cod.search(t, m.end())
        letras = re.findall(r"Ma|[JMLHSB]", c[1]) if c and c.start() - m.end() < 160 else []
        k = m.end()
        tot.update(letras)
        out.append((r["nombre_original"], list(dict.fromkeys(GRAN_SABANA[x] for x in letras)), c[1] if letras else "",
                    max(p for p in ini if ini[p] <= m.start())))
    print("   control (obra → leído):", {x: (n, tot[x]) for x, n in GRAN_SABANA_N.items()}, "barbecho", tot["B"])
    return out


# ---------------------------------------------------------------- transcritas a mano (tabla en imagen)
YUCA = """Mollugo verticillata LMI;Amaranthus dubius LMI;Froelichia interrupta LMI;Calotropis procera L;Heliotropium angiospermun L;
Heliotropium curassavicum L;Heliotropium filiforme I;Heliotropium indicum LMI;Chamaechrista desvauxili L;Chamaechrista nictitans L;
Cleome espinosa M;Cyanthillium cinereum LM;Eclipta alba M;Tridax procumbens LMI;Convolvulus nodiflorus I;Evolvulus alsinoides LI;
Evolvulus filipes I;Evolvulus tenuis I;Ipomoea batatas M;Ipomoea carica I;Ipomoea crassicaulis L;Ipomoea hederifolia M;
Ipomoea quinquefolia M;Ipomoea trifida M;Jacquemontia agrestis L;Citrullus lanatus L;Cucumis anguria L;Cucurbita maxima L;
Momordica charantia M;Cyperus ferax L;Cyperus oxilepis L;Croton glandulosus LMI;Croton lobatus LM;Euphorbia heterophylla I;
Euphorbia hirta LMI;Euphorbia thymifolia L;Phyllanthus niruri LMI;Anthephora hermafrodita LMI;Aristida venesuelae L;
Cenchrus ciliaris LMI;Cenchrus echinatus LM;Cenchrus pilosus L;Chloris inflata MI;Cynodon dactylon M;Cynodon plectostachyus M;
Dactyloctenium aegyptium LMI;Digitaria bicornis MI;Digitaria ciliaris LI;Eragrostis ciliaris LMI;Melinis repens LM;
Sporobolus virginicus I;Urochloa fasciculata LM;Urochloa mollis LI;Pavonia sidaefolia LM;Sida acuta MI;Sida aggregata I;
Sida rhombifolia LI;Craniolaria annua I;Acacia macracantha M;Mimosa camporum I;Mimosa pudica I;Boerhavia diffusa LM;
Boerhavia erecta LM;Ludwigia affinis M;Crotalaria retusa M;Desmodium scorpiurus MI;Indigofera hirsuta LM;Phaseolus lathyroides I;
Stylosanthes guianensis M;Tephrosia cinerea M;Passiflora foetida LM;Portulaca oleracea LMI;Portulaca pilosa MI;Borreria capitata I;
Melochia caracassana M;Melochia piramidata LMI;Melochia tomentosa I;Scoparia dulcis LMI;Corchorus aestuans LMI;
Corchorus pilobulus L;Piriqueta undulata L;Lantana armata L;Stachytarpheta cayennensis I"""


def yuca():
    # Tabla 1 (impresa 101-104, en imagen): municipios J. E. Losada (L), Mara (M) y Miranda (I)
    nom = {"L": "lossada", "M": "mara", "I": "miranda"}
    d = {x.rsplit(" ", 1)[0]: x.rsplit(" ", 1)[1] for x in YUCA.replace("\n", "").split(";")}
    fs = [r["nombre_original"] for r in filas("yuca_zulia_pacheco_2007")]
    if set(fs) != set(d):
        raise SystemExit(f"yuca: {set(fs) ^ set(d)}")
    pag = {"Mollugo": 101, "Ipomoea trifida": 102, "Pavonia": 103, "Melochia piramidata": 104}
    out, p = [], 101
    for n in fs:
        p = next((v for k, v in pag.items() if n.startswith(k)), p)
        out.append((n, [nom[c] for c in d[n]], "", p))
    return out


def bambues():
    # Resultados (impresa 106): «Las especies encontradas en cada municipio fueron: Veroes: …»
    t = texto(pdf("bambusoideae_yaracuy_marquez_2013")[5]).replace(" cf.", "")
    t = t[t.index("en cada municipio fueron"):t.index("El listado de estas especies")]
    m = re.split(r"(Veroes|San Felipe|Bruzual|Urachiche|La Trinidad): ", t)
    por = {m[i]: m[i + 1] for i in range(1, len(m), 2)}
    return [(r["nombre_original"], [llano(k).replace(" ", "_") for k, v in por.items()
             if r["nombre_original"].replace(" cf.", "").replace(" aff.", "") in v], "", 106)
            for r in filas("bambusoideae_yaracuy_marquez_2013")]


def riberenos_aroa():
    # Tablas 4 y 5 (PDF pp. 10-11): especies con más individuos o mayor IVI en cada bosque
    doc, sit = pdf("bosques_riberenos_aroa_alvarado_2008"), {}
    for p in (10, 11):
        cual = None
        for l in lineas(doc[p - 1]):
            t = " ".join(w[4] for w in l)
            c = re.match(r"(El Tigre|Buenos Aires|Cerro Azul|Guarataro)$", t)
            if c:
                cual = llano(c[1]).replace(" ", "_")
            elif cual and (m := re.match(r"([A-Z][a-z]+ [a-z]{4,}) [\d,]+", t)):
                sit.setdefault(m[1], set()).add(cual)
    return [(r["nombre_original"], sorted(sit.get(r["nombre_original"], [])), "", "282-283")
            for r in filas("bosques_riberenos_aroa_alvarado_2008")]


def transcripcion(id_obra):
    with (ROOT / "data-curacion" / "transcripciones" / f"{id_obra}.csv").open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(l for l in fh if not l.startswith("#")))


def desde_transcripcion(id_obra, lugar_de):
    """La transcripción ya dice el sitio de cada fila (columna o nota)."""
    def clave(w):
        return llano(w[0]) + " " + llano(next(x for x in w[1:] if x not in ("aff.", "cf.", "×")))
    sit, genero = {}, ""
    for r in transcripcion(id_obra):
        w = (r.get("taxon_impreso") or r.get("nombre_original") or "").split()
        genero = genero if w[0].endswith(".") else w[0]
        n = clave([genero] + w[1:])
        s = lugar_de(r)
        if s:
            sit.setdefault(n, (set(), r["pagina_pdf"]))[0].add(s)
    out = []
    for n in dict.fromkeys(r["nombre_original"] for r in filas(id_obra)):
        s, p = sit.get(clave(n.split()), (set(), ""))
        out.append((n, sorted(s), "", f"PDF {p}" if p else ""))
    return out


def maigualida():
    nom = {"IG": "cano_iguana", "KA": "kayama", "MA": "cano_majagua", "MO": "cano_mosquito"}
    return desde_transcripcion("maigualida_zent_2004", lambda r: nom[r["parcela"].strip()])


def bosques_secos():
    claves = [("Charallave", "charallave"), ("Cúa", "cua"), ("Camatagua", "camatagua"), ("noreste de Bolívar", "noreste_bolivar"),
              ("Las Cuibas", "las_cuibas"), ("Macanao", "macanao"),
              ("north-western", "noroeste_miranda")]
    return desde_transcripcion("bosques_secos_fajardo_2005",
                               lambda r: next((v for k, v in claves if k in (r.get("nota") or "")), None))


# ---------------------------------------------------------------- localidad de los ejemplares
def entradas(id_obra, doc, t, ini, pagina_de, largo=1500):
    """(nombre, página, texto de la entrada): desde el nombre hasta el nombre de la fila siguiente."""
    pos = []
    for r in filas(id_obra):
        n = r["nombre_original"]
        pg = pagina_de(r)
        w = [x for x in n.split() if x != "×"]
        a, b = ini[pg], ini[pg] + 9000
        for pat in (r"\s+".join(map(re.escape, w)), re.escape(w[0]) + r"\s+(?:× ?|aff\. |cf\. )?" + re.escape(w[1])):
            m = re.compile(pat).search(t, a, b)
            if m:
                break
        pos.append((m.start() if m else None, n, pg))
    con = sorted(p for p in pos if p[0] is not None)
    fin = {p[0]: (con[i + 1][0] if i + 1 < len(con) else p[0] + largo) for i, p in enumerate(con)}
    return [(n, pg, t[k:max(k + 30, min(fin[k], k + largo))] if k is not None else "") for k, n, pg in pos]


def cucurital():
    # Anexo 1 (impresas 36-107): «Cuenca baja, media, alta» en cada entrada
    doc = pdf("cucurital_rodriguez_2018")
    desp = next(i for i in range(len(doc)) if "Asplenium flabellulatum" in texto(doc[i])) - 36
    t, ini = "", {}
    for p in range(len(doc)):
        ini[p - desp] = len(t)
        t += re.sub(r"(?<=[a-z])- (?=[a-z])", "", texto(doc[p])) + " "
    out = []
    for n, pg, s in entradas("cucurital_rodriguez_2018", doc, t, ini, lambda r: int(re.search(r"p\. (\d+)", r["notas"])[1])):
        m = re.search(r"[Cc]uencas? ((?:(?:baja|media|alta)[,; y]*)+)", s)
        z = re.findall(r"baja|media|alta", m[1]) if m else []
        out.append((n, [f"cuenca_{x}" for x in dict.fromkeys(z)], m[0].strip(" ,;") if m else "", pg))
    return out


# Localidades del Caura. Primero el sitio concreto; si solo se nombra el río, el río (lugar general).
CAURA_SITIOS = [
    (r"cerro Jaua|meseta de Jaua", "cerro_jaua"), (r"Sarisari[ñn]ama", "cerro_sarisarinama"), (r"cerro Guanacoco", "cerro_guanacoco"),
    (r"cerro Marajano", "cerro_marajano"), (r"r[ií]o Ma(?:raja|jara)no", "rio_marajano"), (r"cerro Pauo|r[ií]o Pauo", "cerro_pauo"),
    (r"cerro Cangrejo", "cerro_cangrejo"),
    (r"r[ií]o Zariapo", "rio_zariapo"), (r"r[ií]o Chajura", "rio_chajura"), (r"[Ss]ierra (?:de )?Maigualida", "sierra_maigualida"),
    (r"ca[ñn]o Wodidi", "erebato_raudal_perro"), (r"raudal El Perro", "erebato_raudal_perro"),
    (r"(?:ca[ñn]o )?Suajirito", "cano_suajirito"), (r"Santa Mar[ií]a de Erebato", "santa_maria_erebato"),
    (r"r[ií]o Cusim[ií]", "rio_cusimi"), (r"r[ií]o Erebato", "rio_erebato"),
    (r"desembocadura (?:del|con el) r[ií]o Cicuta", "rio_cicuta"), (r"r[ií]o T[aá]baro", "rio_tabaro"),
    (r"boca (?:del r[ií]o |del |de )Nichare", "boca_nichare"), (r"r[ií]o Nichare", "rio_nichare"),
    (r"r[ií]o Ca(?:nara|rana)cun[ií]|Karijudishi", "rio_canaracuni"),
    (r"ca[ñn]o Pablo", "cano_pablo"), (r"salto P[aá]r[aá]", "salto_para"), (r"El Playón", "salto_para"),
    (r"raudal Ceiato", "raudal_ceiato"), (r"Guanaguja[ñn]a|Gui[ñn]una", "raudal_guanagujana"),
    (r"ca[ñn]o Guacamaya", "cano_guacamaya"), (r"La Ceiba", "cano_la_ceiba"), (r"El Pavo", "cano_el_pavo"),
    (r"ca[ñn]o Ca[ñn]i|ca[ñn]o Maskani", "cano_canis"), (r"ca[ñn]o Adaua", "cano_adaua"), (r"ca[ñn]o Yumucuke[ñn]e", "cano_yumucukene"),
    (r"ca[ñn]o Arawaque", "cano_arawaque"), (r"ca[ñn]o Antabayo", "cano_antabayo"), (r"ca[ñn]o Cuchara", "cano_cuchara"),
    (r"tramo Man[ií]-Chanaro", "mani_chanaro"),
    (r"laguna Aricagua", "laguna_aricagua"), (r"[Ll]aguna Brava", "laguna_brava"), (r"laguna Naparaico", "laguna_naparaico"),
    (r"laguna Los Garcones", "laguna_garcones"), (r"laguna Patiqu[ií]n", "rio_mato"), (r"laguna Pozo Rico", "rio_mato"),
    (r"laguna Cejal", "rio_mato"), (r"r[ií]o Mato|El Mato", "rio_mato"), (r"^\s*(?:El )?Guayapo", "guayapo"),
    (r"Cinco Mil|isla Yokore|raudal(?:es)? La Mura", "raudales_cinco_mil"), (r"La Prisión", "la_prision"), (r"La Unión", "la_union"),
    (r"Las Trincheras", "las_trincheras"), (r"Las Majadas", "las_majadas"), (r"Maripa", "maripa"),
]
CAURA_SITIOS = [(re.compile(a, re.I), b) for a, b in CAURA_SITIOS]
CAURA_RIO = re.compile(r"r[ií]o|ca[ñn]o|cerro|raudal|laguna|Caura|Maripa|Aripao|Jabillal|Trincheras|Majadas|Sierra|salto|Nichare", re.I)
# «a 10 km del salto», «entre X y Y», «arriba de…»: no es ese sitio
CAURA_LEJOS = re.compile(r"arriba|abajo|\bentre\b|\bde[ls]? .* a |hasta|tramo|carretera|Maripa-|afluente|(?:[3-9]|\d\d+) ?km", re.I)
CAURA_HABITAT = re.compile(r"\s*(?:Bosques?|Sabanas?|Arbust|Árbol|Hierba|Matorral|Vegetaci|Trepadora|Herbazal|Ep[ií]f|Terrestre|Palma|Isla[s]? (?:roc|bosc)|Par[aá]sit|Hemipar|Saxíc|Acuátic|Liana)", re.I)


# Localidades impresas solas, sin «río», «caño»… delante
CAURA_SOLO = re.compile(r"\s*(?:El Mato|(?:El )?Guayapo|La Uni[oó]n|La Prisi[oó]n|Santa Mar[ií]a de Erebato|Temblador|El C[aá]caro)\b")


def partes(s: str, seps: str) -> list[str]:
    out, dep, cur = [], 0, ""
    for i, c in enumerate(s):
        dep += (c == "(") - (c == ")" and dep > 0)
        if dep == 0 and c in seps and not (c == "." and (s[i + 1:i + 2] not in ("", " ") or re.search(r"\b(?:ca|[A-Z])$", cur))):
            out.append(cur.strip())
            cur = ""
        else:
            cur += c
    return [x for x in out + [cur.strip()] if x]


def sitio_caura(x: str) -> str | None:
    if not CAURA_LEJOS.search(x) or re.search(r"tramo Man[ií]-Chanaro|laguna|1 km|\b2 km", x):
        for pat, lugar in CAURA_SITIOS:
            if pat.search(x):
                return lugar
    return None


def lugares_caura(loc: str) -> tuple[list[str], list[str]]:
    """Lugares de una entrada y los fragmentos impresos de los que salen."""
    sal, txt = [], []
    for item in partes(loc, ";."):
        if CAURA_HABITAT.match(item) or not (CAURA_RIO.search(item) or CAURA_SOLO.match(item)):
            continue
        fuera = re.sub(r"\([^)]*\)?", " ", item)
        if not (CAURA_RIO.search(fuera) or CAURA_SOLO.match(fuera)) or re.search(r"\d{4,}|\bet al\b|&", fuera):
            continue
        dentro = [y for p in re.findall(r"\(([^)]*)\)?", item) for y in re.split(r"[;,]", p)]
        s = [z for y in dentro if (z := sitio_caura(y)) and z not in ("rio_chajura", "rio_marajano", "cerro_marajano", "rio_canaracuni")
             or (z := sitio_caura(y)) and re.search("Maigualida|Caura", fuera)]
        prin = [z for y in fuera.split(",") if (z := sitio_caura(y))]
        # un cerro o un caño con nombre propio manda sobre lo que lleve entre paréntesis
        if any(z.startswith("cerro_") for z in prin):
            s = []
        rios = {"rio_erebato", "rio_nichare", "sierra_maigualida"}
        if s:
            prin = [z for z in prin if z not in rios]
        elif "sierra_maigualida" in prin and re.search("Kayama", item):
            prin = []
        elif re.search(r"r[ií]o Nichare", fuera, re.I) and re.search("arriba", item):
            prin = ["rio_nichare"]
        nuevos = list(dict.fromkeys(prin + s)) or ["rio_caura"]
        sal += [z for z in nuevos if z not in sal]
        txt.append(item)
    if len(sal) > 1 and "rio_caura" in sal:   # el lugar general no añade nada si ya hay uno concreto
        sal.remove("rio_caura")
    return sal, txt


def caura():
    # Lista (impresas 113-…; PDF = impresa − 106): «… Bosque ribereño. Río Caura (salto Pará); caño Pablo. 240 m snm. …»
    doc = pdf("caura_ven_rodriguez_2008")
    t, ini = "", {}
    for p in range(len(doc)):
        ls = [l for l in doc[p].get_text().split("\n") if l.strip()]
        ls = [l for l in ls if not re.search(r"^\s*Rodr[ií]guez, Carlsen, Bevilacqua", l)]
        ls = [l for i, l in enumerate(ls) if i > 5 or not re.search(r"^\s*\d{3}\s*$|Colecci[oó]n de plantas|Rodr[ií]guez.*D[ií]az|Acta Bot", l)]
        t = re.sub(r"(\w)- $", r"\1", t)   # palabra partida entre dos páginas
        ini[p + 107] = len(t)
        t += " ".join(re.sub(r"(\w)- *\n *(\w)", r"\1\2", "\n".join(ls)).split()) + " "
    t2 = t.replace("- Colección de plantas … ", "")
    if len(t2) != len(t):
        t = t.replace("- Colección de plantas … ", " " * len("- Colección de plantas … "))
    out = []
    for n, pg, s in entradas("caura_ven_rodriguez_2008", doc, t, ini, lambda r: int(re.search(r"p\. (\d+)", r["notas"])[1])):
        m = re.search(r"m s\. ?n\. ?m|m ?snm", s)
        sal, txt = lugares_caura(s[len(n):m.end() if m else len(s)])
        out.append((n, sal or ["rio_caura"], "; ".join(txt)[:220], pg))
    return out


MANGLARES = [(r"Laguna de (?:los )?Patos", "laguna_los_patos"), (r"Chacopata", "chacopata_bocaripo"), (r"Bocaripo", "chacopata_bocaripo"),
             (r"Guarapo", "guarapo"), (r"Isla Larga", "isla_larga"), (r"Mochima", "pn_mochima"), (r"Golfo de Santa Fe", "santa_fe"), (r"Macuro", "macuro"),
             (r"Laguna de Campoma", "campoma"), (r"Chiguana", "municipio_ribero"), (r"Taguapire", "taguapire"), (r"Laguna Grande", "municipio_cruz_salmeron"),
             (r"Bordones", "bordones"), (r"r[ií]o San Juan", "boca_rio_san_juan"),
             (r"Pen[ií]nsula de Paria, .*Arismendi", "municipio_arismendi"), (r"municipio Mariño|Irapa", "municipio_marino"),
             (r"Punta Delgada", "punta_delgada"), (r"municipio Bol[ií]var|Quetepe|Turpialito", "municipio_bolivar"), (r"pen[ií]nsula de Araya|Cruz Sa", "municipio_cruz_salmeron"),
             (r"municipio Sucre", "municipio_sucre")]


def manglares():
    # «Material examinado» de cada especie (el PDF local es la copia HTML de SciELO, sin paginación)
    doc = pdf("manglares_sucre_cumana_2010")
    t = " ".join(texto(p) for p in doc)
    fs = [r["nombre_original"] for r in filas("manglares_sucre_cumana_2010")]
    cab = {}
    for n in fs:
        w = n.replace(" var. ", " ").split()
        for m in re.finditer(re.escape(w[0]) + " " + re.escape(w[1]) + r" (?:\(|L\.|Kunth|Sw|Leechm|Langsd|Nicolson|[A-Z])", t):
            f = t.find("Material examinado", m.end())
            if 0 < f - m.end() < 1400:   # la descripción, no una mención en el texto
                cab[n] = (m.start(), f)
    inicios = sorted(v[0] for v in cab.values())
    out = []
    for n in fs:
        if n not in cab:
            out.append((n, [], "", ""))
            continue
        a, f = cab[n]
        b = min([i for i in inicios if i > f] + [f + 6000])
        sal, txt = [], []
        for x in t[f + 18:b].split(";"):
            loc = re.split(r",? ?\d+ ?m ?snm|, ?\d+/", x)[0].strip(" :.,")
            s = next((v for p, v in MANGLARES if re.search(p, x[:170], re.I)), None)
            if s and s not in sal:
                sal.append(s)
                txt.append(loc.split(",")[0])
        out.append((n, sal, "; ".join(txt), "273-298"))
    return out


OBRAS = {
    "caura_ven_rodriguez_2008": caura, "cucurital_rodriguez_2018": cucurital, "araya_bello_2021": araya,
    "fosas_petroleras_hernandez_2017": fosas, "gran_sabana_ramirez_2012": gran_sabana,
    "polylepis_merida_delgado_2025": polylepis, "yuca_zulia_pacheco_2007": yuca,
    "aguaro_guariquito_montes_2013": aguaro, "bosques_riberenos_aroa_alvarado_2008": riberenos_aroa,
    "chaguaramales_aroa_colonnello_2015": chaguaramales, "maigualida_zent_2004": maigualida,
    "manglares_sucre_cumana_2010": manglares, "bosques_secos_fajardo_2005": bosques_secos,
    "bambusoideae_yaracuy_marquez_2013": bambues,
}


def main():
    out = []
    for oid, f in OBRAS.items():
        r = f()
        sin = [n for n, s, *_ in r if not s]
        c = Counter(x for _, s, *_ in r for x in s)
        print(f"{oid}: {len(r)} filas, {len(sin)} sin lugar {sin[:14]}\n   {dict(c.most_common())}")
        vistos = set()
        for n, s, t, p in r:
            if s and n not in vistos:
                vistos.add(n)
                out.append([oid, n, ";".join(s), t, p])
    with SALIDA.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(CAMPOS)
        w.writerows(out)
    print(f"\n{SALIDA.name}: {len(out)} filas")


if __name__ == "__main__":
    main()
