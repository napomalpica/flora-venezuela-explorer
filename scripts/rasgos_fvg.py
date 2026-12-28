"""rasgos_fvg.py - Cómo es la planta y dónde crece, según la Flora of the Venezuelan Guayana (Berry et al. 1995-2003).

Lee el texto de la obra (copia local del autor, fuera del repositorio: preparado_claude/, hecho con
herramientas_fvg/preparar_fvg.py) y lo reduce a DATOS SUELTOS en español con un vocabulario cerrado (PORTE, MODO,
COL, AMB): porte, altura, color de la flor y del fruto, ambientes y si la obra dice «cima», «laderas» o «base»
delante de un lugar. Nunca guarda ni publica frases del libro, que tiene derechos de autor.

Cada entrada se acepta solo si la altitud leída es la de la transcripción revisada (data-curacion/transcripciones/)
o, si la lectura óptica la perdió, si coincide al menos la mitad de sus lugares. Lo que no se lee con seguridad se
deja vacío (p. ej. «15 m» sin «to»: puede ser «1–5» sin guion).

Salida: data-curacion/rasgos_fvg.csv (decision = excluir retira la fila; se conserva al regenerar)
        -> paso «rasgos» de build_explorador_data.py -> docs/explorador/data/rasgos_fvg.json -> ficha.

Uso:  python scripts/rasgos_fvg.py            todos los volúmenes, en paralelo
"""
from __future__ import annotations
import csv, glob, json, re, unicodedata
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
FVG = ROOT / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana"
PREP = FVG / "preparado_claude"
TRANS = ROOT / "data-curacion" / "transcripciones"

def plano(s): return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()

def unir(lineas):
    s = ""
    for l in lineas:
        l = l.strip()
        if not l: continue
        if re.search(r"[a-zé]-$", s) and l[:1].islower(): s = s[:-1] + l
        else: s += (" " if s else "") + l
    return s

def paginas(vol):
    """{página impresa: texto} de los lotes de un volumen."""
    P = defaultdict(list)
    for f in sorted(glob.glob(str(PREP / f"FVG_vol{vol}_*texto_limpio.md"))):
        for blo in re.split(r"(?m)^## \[", Path(f).read_text(encoding="utf-8"))[1:]:
            cab, _, cuerpo = blo.partition("\n")
            m = re.match(r"p\. (\d+)", cab)
            if m: P[int(m[1])] += [l for l in cuerpo.splitlines() if not l.startswith(("<!--", "---")) and not re.fullmatch(r"\s*(\d+ [A-Z]{5,}|[A-Z]{5,} \d+)\s*", l)]
    return P

ALT = re.compile(r"(?:near |at )?(?:sea level|ca\.? ?\d[\d.,]*|\(?\d[\d.,]*[–-]?\)?)[\d\s.,–()toca-]{0,26}? ?m\b\.?\s*[;:.,]")
def numeros(a):
    a = re.sub(r"(?i)(near )?sea level", "0", a)
    return [int(x) for x in re.findall(r"\d+", re.sub(r"(?<=\d)[,.](?=\d{3})", "", a))]

def filas(vol):
    f = glob.glob(str(TRANS / f"flora_guayana_vol{vol}_*.csv"))[0]
    L = [l for l in open(f, encoding="utf-8-sig") if not l.startswith("#")]
    return Path(f).stem, list(csv.DictReader(L))

EST = re.compile(r"Bol[ií1lf]v?[aá]r|Amazonas|Delta Ama|Dela Ama|[Ww]idespread|[Tt]hroughout|[Cc]ommon")
FIN = re.compile(r"(?:^|[ ,])([^ ,;]*)[ ,]*m ?[;:.,]? (?=(?:\w+ )?(?:Bol[ií1lf]v[aá]r|Amazonas|Delta|widespread|throughout))")
def clave_lugar(l): return re.sub("[^a-z0-9]", "", re.sub(r"^(rio|cerro|cano|sierra_de_la|sierra|macizo_del|near)_", "", l))

def localizar(c, nums, lug, otros):
    """(puntos, texto previo, altitud, distribución) de la entrada que empieza en c, o None.

    Vale si la altitud impresa es la de la transcripción; si la lectura óptica la perdió, si coinciden
    al menos la mitad de los lugares. Nunca si antes aparece la cabecera de otra especie."""
    m = None
    for m1 in ALT.finditer(c):
        if EST.search(c[m1.end():m1.end() + 60]): m = m1; break
    m2 = FIN.search(c)
    if m2 and (m is None or m2.end() < m.start()): m = m2
    if m is None: return None
    pre = c[:m.start()]; pp = plano(pre)
    if any(re.search(r"\b" + re.escape(plano(g)) + " " + re.escape(plano(e)) + r"\b", pp[25:]) for g, e in otros): return None
    n = numeros(m[0]); exacta = bool(nums) and bool(n) and (nums <= set(n) or min(nums) == min(n) and max(nums) == max(n))
    dist = c[m.end():m.end() + 1500]; dp = re.sub("[^a-z0-9]", "", plano(dist[:1200]))
    hit = sum(1 for l in lug if l in dp)
    if exacta and (hit or len(lug) <= 1): return (2 + hit, pre, m[0], dist)
    if lug and hit >= max(1, len(lug) / 2) and (len(lug) > 1 or len(lug[0]) > 5): return (1 + hit / 100, pre, "", dist)
    return None

def entradas(vol):
    """Por taxón impreso: (página, descripción+hábitat, distribución) solo si la altitud leída es la de la transcripción."""
    obra, F = filas(vol)
    P = paginas(vol)
    fichas = defaultdict(list)
    for f in glob.glob(str(PREP / f"FVG_vol{vol}_*fichas.jsonl")):
        for l in open(f, encoding="utf-8"):
            d = json.loads(l); fichas[(plano(d["genus"]), plano(d["epithet"]))].append(d)
    tax = defaultdict(list)
    for r in F:
        if r["pagina_pdf"].isdigit(): tax[(int(r["pagina_pdf"]), r["taxon_impreso"])].append(r)
    nombres = defaultdict(set)
    for (p, t) in tax:
        w = re.sub(r"[×]\s*", "", t).split(); nombres[p].add((w[0], w[1]) if len(w) > 1 else (w[0], ""))
    out, falta = {}, []
    for (p, t), rs in tax.items():
        w = re.sub(r"[×]\s*", "", t).split()
        if len(w) < 2: continue
        gen, ep = w[0], w[1]
        inf = re.search(r"\b(?:var|subsp|f)\. (\S+)", t)
        alts = {(r["alt_min"], r["alt_max"]) for r in rs}
        nums = {int(x) for a in alts for x in a if x not in ("", None)}
        txt = unir(sum((P.get(q, []) for q in (p, p + 1, p + 2)), [])); ant = unir(P.get(p - 1, []))[-1500:]
        cands = [d["text"] for d in fichas[(plano(gen), plano(ep))] if d["page"] and abs(d["page"] - p) <= 1]
        clave = inf[1] if inf else ep
        base = ant + " " + txt; bp = plano(base)
        if len(bp) == len(base):
            for m in re.finditer(r"\b" + re.escape(plano(clave)) + r"\b", bp):
                cands.append(base[max(0, m.start() - 30):m.start() + 3500])
        lug = [clave_lugar(r["lugar"]) for r in rs if r["lugar"]]
        otros = [n for q in (p - 1, p, p + 1, p + 2) for n in nombres.get(q, ()) if n[1] and plano(n[1]) not in (plano(ep), plano(clave))]
        mejor = None
        for c in cands:
            h = localizar(c, nums, lug, otros)
            if h and (mejor is None or h[0] > mejor[0]): mejor = h
        if mejor: out[(p, t)] = {"pre": mejor[1], "alt": mejor[2], "dist": mejor[3], "filas": rs}
        else: falta.append((p, t, sorted(nums)))
    return obra, out, falta

# --- Vocabulario cerrado: de la frase de la obra a datos sueltos en español ---------------------------
PORTE = [("helecho arborescente", r"tree[- ]ferns?|arborescent ferns?"), ("helecho", r"\bferns?\b"), ("árbol pequeño", r"small(?: to medium-sized)? trees?\b|treelets?\b|shrubby tree|slender tree"), ("subarbusto", r"sub-?shrubs?\b|subfrutex|suffrutex|suffrutescent"),
         ("arbusto", r"\bshrubs?\b|shrublets?\b"), ("árbol", r"\btrees?\b"), ("bejuco leñoso", r"\blianas?\b|woody (?:vine|climber)|lianescent"),
         ("trepadora", r"\bvines?\b|\bclimbers?\b|climbing|twining|scandent|scrambl"), ("palma", r"\bpalms?\b"), ("hierba", r"\bherbs?\b|herbaceous")]
MODO = [("hemiepífita", r"hemi-?epiphyt"), ("epífita", r"(?<!hemi)(?<!hemi-)\bepiphyt"), ("terrestre", r"\bterrestrial"), ("sobre rocas", r"saxicol|epilithic|lithophyt|epipetric|rupicol|\bon (?:\w+ )?(?:rocks?|boulders?|cliffs?)\b"),
        ("acuática", r"\baquatic|submerged|floating"), ("parásita", r"(?<!hemi)parasit"), ("hemiparásita", r"hemi-?parasit"), ("anual", r"\bannual"), ("perenne", r"\bperennial")]
COL = {"white": "blanc", "cream": "crema", "creamy": "crema", "cream-colored": "crema", "ivory": "crema", "yellow": "amarill", "gold": "dorad", "golden": "dorad", "orange": "anaranjad",
       "red": "roj", "scarlet": "roj", "crimson": "roj", "pink": "rosad", "rose": "rosad", "purple": "morad", "violet": "violeta", "lavender": "lila", "lilac": "lila", "mauve": "lila", "magenta": "magenta",
       "blue": "azul", "green": "verde", "maroon": "granate", "wine": "granate", "brown": "pard", "black": "negr", "gray": "gris",
       "whitish": "blanquecin", "yellowish": "amarillent", "greenish": "verdos", "reddish": "rojiz", "pinkish": "rosad", "purplish": "morad", "bluish": "azulad", "brownish": "pardusc", "orangish": "anaranjad", "blackish": "negruzc"}
INV = {"crema", "violeta", "lila", "magenta", "granate"}  # sin plural propio
TONO = r"(?:pale|light|bright|dark|deep|dull|pure|rich|mostly|usually|often|generally|sometimes|vivid)"
C1 = r"(?:" + "|".join(sorted(COL, key=len, reverse=True)) + r")"
SEQ = rf"(?:{TONO}[ -])*{C1}\b(?:(?:, or |, and | and/or |, | or | to | and |-| )(?:{TONO}[ -])*{C1}\b)*"
RELL = r"(?:(?:small|large|showy|fragrant|nodding|pendent|pendulous|sessile|solitary|tubular|minute|numerous|open|fleshy|widely opening|many|are|usually|often|globose|ovoid|ellipsoid)[, ]+)*"
MALO = re.compile(r"\s*(?:\(?(?:inside|within|outside|externally|internally|at|basally|apically|near|toward|when|in (?:bud|age|sicco|fruit)|dry|drying|on|above|below|margins?|hairs?|spots?|spotted|stripes?|striped|veins?|dots?|lobes?|glands?|punct|or|and|to|with)\b|-)")

def genero(c, g):
    f = {"f": "as", "m": "os"}[g]
    if c in INV: return c
    if c in ("azul",): return "azules"
    if c in ("verde",): return "verdes"
    if c == "gris": return "grises"
    return c + f

def color(texto, sujeto, g):
    for rx in (rf"\b(?:{sujeto}) {RELL}({SEQ})", rf"\b({SEQ})(?:,? (?:small|fragrant|showy))? (?:{sujeto})\b"):
        m = re.search(rx, texto)
        if not m: continue
        sigue = MALO.match(texto[m.end(1):])
        if sigue and rx.endswith(")") and not re.match(r"\s*with\b", texto[m.end(1):]): return None
        seq = re.sub(rf"\b{TONO}\b[ -]*", "", m[1])
        partes, usados = [], set()
        for grupo in re.split(r", or |, and | and/or |, | or | to | and ", seq):
            w = [x for x in re.split(r"[ -]", grupo) if x in COL]
            if not w: continue
            base, ad = COL[w[-1]], [COL[x] for x in w[:-1]]
            ad = {"amarill": "amarillent", "verde": "verdos", "roj": "rojiz", "azul": "azulad", "crema": "crema"}.get(ad[-1], ad[-1]) if ad else ""
            # «creamy white», «blue-violet»: con un color sin género propio se lee mejor como dos colores
            ts = [genero(base, g), genero(ad, g)] if ad and ad != base and ad in INV else [genero(base, g) + (" " + genero(ad, g) if ad and ad != base else "")]
            for t in ts:
                b, _, resto = t.partition(" ")
                if resto and b in usados: t = resto  # «blancas o blancas verdosas» → «blancas o verdosas»
                if t not in usados: usados.add(t); partes.append(t)
        if not partes or len(partes) > 4: return None
        nexo = "y" if re.search(r" and ", seq) and not re.search(r" or | to |/or", seq) else "o"
        return partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + f" {nexo} " + partes[-1]
    return None

ALTURA = re.compile(r"(?P<hasta>\b(?:to|up to|ca\.?|about|less than|sometimes to) ?(?:ca\.? ?)?)?(?P<a>\(?\d+(?:\.\d+)?[–-]?\)?)? ?(?P<b>\(?[–-]?\d+(?:\.\d+)?\)?)(?P<c>\(?[–-]\d+(?:\.\d+)?\)?)? ?(?P<u>m|cm) (?:or more )?(?:tall|high)\b")
# «Tree fern; trunk 0.3–8 m tall»: la medida es del tronco, no de la planta
PLANTA = r"trees?|treelets?|shrubs?|shrublets?|subshrubs?|herbs?|plants?|vines?|lianas?|palms?|ferns?|epiphytes?|perennials?|annuals?|terrestrials?|climbers?|hemiepiphytes?|parasites?|aquatics?|bamboos?|grass(?:es)?"
PARTE = {"tronco": r"trunks?|boles?|caudex", "tallo": r"stems?|culms?|canes?|shoots?|stalks?|branches"}
OTRA = r"scapes?|peduncles?|inflorescences?|racemes?|panicles?|spikes?|leaves|leaf|blades?|fronds?|petioles?|rosettes?|pseudobulbs?|crowns?|flowers?|rhizomes?|roots?|buttress(?:es)?|stipes?|internodes?|bulbs?|corms?|tubers?|flowering"
def parte_medida(antes):
    """A qué se refiere la altura: "" la planta, «tronco», «tallo», o None si es otra parte (no se publica).

    Decide el último sustantivo de la frase antes de la cifra."""
    frase = re.split(r"[;.]", antes)[-1]
    if not re.search(rf"\b(?:{PLANTA}|{'|'.join(PARTE.values())}|{OTRA})\b", frase): return ""
    ultimo = max(((m.start(), n) for n, rx in [("", PLANTA), *PARTE.items(), (None, OTRA)] for m in re.finditer(rf"\b(?:{rx})\b", frase)), key=lambda x: x[0])
    return ultimo[1]

def altura(t):
    m = ALTURA.search(t)
    if not m: return None
    crudo = m[0]
    if re.search(r"(?<![\d.])0\d", crudo): return None
    n = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", crudo)]
    if len(n) == 1 and not m["hasta"]: return None  # un guion perdido en la lectura («1–5» → «15») no se distingue
    if n != sorted(n) or len(set(n)) != len(n): return None
    if n[-1] > (60 if m["u"] == "m" else 400) or n[-1] < (0.1 if m["u"] == "m" else 1): return None
    parte = parte_medida(t[:m.start()])
    if parte is None: return None
    # «to 15(–35) m»: 15 no es el mínimo, sino el máximo habitual
    return (n[0] if len(n) > 1 and not m["hasta"] else None, n[-1], m["u"], n, parte)

AMB = [
 ("cimas de tepuyes", r"tepui[- ]summits?|summits? of (?:the )?tepuis?|high-tepui|tepui tops?"), ("laderas de tepuyes", r"tepui[- ](?:slopes?|escarpments?|bases?|talus)|slopes? (?:and summits? )?of tepuis?|tepui slopes? and"),
 ("herbazales de tepuy", r"tepui (?:\w+ )?meadows?|boggy meadows"), ("matorrales de tepuy", r"tepui (?:meadows? (?:and|or) )?(?:shrub|scrub)(?!s and trees)"),
 ("bosques de tepuy", r"tepui forests?|bonnetia (?:forests?|woodlands?)"),
 ("bosques nublados", r"\bcloud (?:or \w+ )?(?:for|wood)|elfin|mossy forests?"), ("bosques de galería", r"\bgallery\b"), ("bosques ribereños", r"\briparian\b(?! (?:habitats|shrub|thicket|savanna))|riverine forests?"),
 ("bosques inundables", r"(?<!non)(?<!un)(?<!not )\bflooded (?:\w+ ){0,3}(?:forests?|woodlands?)|swamp forests?|swampy forests?|v[aá]rzea|igap[oó]"),
 ("caatinga amazónica", r"caatinga"), ("bosques secos", r"(?<!semi)(?<!semi-)\bdeciduous|\bdry (?:\w+ )?(?:forests?|woodlands?)"), ("bosques semideciduos", r"semi-?deciduous|semi-?evergreen"),
 ("bosques de tierras bajas", r"(?:lowland|lowlands)\b(?=[^,;]*forests?)|forests?[^,;]*lowlands"), ("bosques de montaña", r"(?<!pre)montane\b(?=[^,;]*forests?)|premontane|upland (?:\w+ )?forests?|highland forests?"),
 ("bosques secundarios", r"secondary (?:\w+ )?(?:forests?|vegetation|growth|woodlands?)"), ("bosques húmedos", r"\b(?:rain|humid|wet|moist) (?:or \w+ )?(?:forests?|woods)|evergreen (?:forests?|woods)"),
 ("morichales", r"mauritia|moriche|morichal"), ("manglares", r"mangrove"),
 ("sabanas de arena blanca", r"white-?sand (?:\w+ )?savannas?|savannas? (?:on|over|with) white[- ]sand"), ("sabanas húmedas", r"(?:wet|moist|humid|swampy|(?<!non)flooded|boggy|marshy|damp)(?:,? \w+)? savannas?|low places in savannas"),
 ("sabanas", r"savannas?\b"), ("matorrales sobre arena blanca", r"\bbanas?\b|white-?sand (?:shrub|scrub|thicket)|(?:shrublands?|scrub) on white[- ]sand"), ("suelos de arena blanca", r"white[- ]sand"),
 ("matorrales", r"\bshrublands?|\bscrub\b|thickets?|brush"), ("herbazales", r"\bmeadows?|grasslands?|herbaceous (?:vegetation|formations?)"),
 ("afloramientos de granito", r"granit\w+|igneous|\blajas?\b"), ("afloramientos de arenisca", r"sandstone|quartzite"), ("paredes rocosas", r"cliffs?|bluffs?|escarpments?|vertical"),
 ("lugares rocosos", r"rocky|\brocks?\b|boulders?|crevices|ledges"),
 ("saltos de agua", r"waterfalls?|\bfalls\b|cataracts?"), ("orillas de ríos y caños", r"(?:river|stream|creek)[- ]?(?:banks?|sides?|margins?|edges?|beds?|lets?)|along (?:\w+ )?(?:rivers?|streams?|creeks?)|near (?:\w+ )?(?:rivers?|streams?)|banks of|shores?|borders? of (?:rivers?|streams?)"),
 ("rápidos de los ríos", r"rapids"), ("lagunas y aguas tranquilas", r"lagoons?|\blakes?|ponds?|pools?|still water|slow-moving|quiet water"), ("pantanos", r"\bswamps?\b(?! forest)|swampy (?:places|areas|habitats)|marsh|\bbogs?\b"),
 ("playas y costas", r"beach|coastal|seashore|estuar"), ("bordes de sabana", r"savanna[- ](?:edges?|margins?|borders?)|(?:edges?|margins?|borders?|bordering) (?:of )?(?:\w+ )?savannas?"), ("bordes y claros de bosque", r"forest[- ](?:edges?|margins?|borders?|clearings?|openings?)|(?:edges?|margins?|borders?|clearings?|openings?) (?:of|in) (?:\w+ ){0,2}(?:forests?|woods)|light[- ]gaps|clearings"),
 ("bosques", r"(?<!over)\bforest(?:s|ed)?\b|\bwoods\b|woodlands?"), ("sotobosque", r"understor"), ("lugares alterados", r"disturbed|roadsides?|along roads|weedy|waste|edges? of towns?|near towns|around (?:towns|houses)|pastures?|cultivated (?:fields|areas)|fields\b|ditches|burned|abandoned"),
 ("lugares abiertos", r"\bopen (?:areas?|places?|habitats?|sites?|ground)|exposed (?:places|areas|sites)")]
INCLUYE = {"bosques": ("bosques nublados", "bosques de tepuy", "bosques de galería", "bosques ribereños", "bosques inundables", "caatinga amazónica", "bosques secos", "bosques semideciduos", "bosques de tierras bajas",
                       "bosques de montaña", "bosques secundarios", "bosques húmedos", "bordes y claros de bosque"),
           "sabanas": ("sabanas de arena blanca", "sabanas húmedas"), "matorrales": ("matorrales de tepuy", "matorrales sobre arena blanca"), "herbazales": ("herbazales de tepuy",),
           "suelos de arena blanca": ("sabanas de arena blanca", "matorrales sobre arena blanca"), "lugares rocosos": ("afloramientos de granito", "afloramientos de arenisca", "paredes rocosas"),
           "bosques húmedos": ("bosques de tierras bajas", "bosques de montaña", "bosques nublados"), "paredes rocosas": ("laderas de tepuyes",)}
LETRAS = [(r"\bsemi[.\-•]? ?(deciduous|evergreen)", r"semi\1"), (r"\bfor[.•] ?ests?", "forests"), (r"\bsavan[.•] ?nas", "savannas"), (r"([a-z]{2})[.•] (ests|nas|tane|green|land|lands)\b", r"\1\2"), (r"\btorest|\bfo ests|foregt", "forest"), (r"foregt|foresfg|torests|for\. ests|foreste", "forest"), (r"foregtg|foregt8", "forests"), (r"\b[iI]ow", "low"), (r"ever\. green|evergeen", "evergreen"), (r"\bikpui|\bibpui|\btepul\b", "tepui"),
          (r"savannag|sa- ?vannas|sa\. vannas|gavanna", "savanna"), (r"outerop", "outcrop"), (r"white ?sand|white- sand", "white-sand"), (r"\brnont", "mont"), (r"([a-z])[-•] ([a-z])", r"\1\2")]

def arregla(t):
    t = t.replace("’", "'").replace("—", "–")
    t = re.sub(r"\b(yel|pur|or|green|yellow|red|pink|white|or)[-. ]+(low|ple|ange|ish)\b", r"\1\2", t)
    for a, b in LETRAS: t = re.sub(a, b, t)
    return t

def ambientes(h):
    h = arregla(h).lower()
    h = ", ".join(q for q in re.split(r"[,;] *", h) if not re.search(r"\b(?:rarely|occasional\w*|seldom|not|except|never|perhaps|probably|formerly)\b", q))
    hall = {}
    for n, rx in AMB:
        m = re.search(rx, h)
        if m: hall[n] = m.start()
    for g, esp in INCLUYE.items():
        if g in hall and any(e in hall for e in esp): del hall[g]
    return sorted(hall, key=hall.get)

SITIO = {"cima": r"\bsummits? (?:areas? )?(?:of|on)|\btops? of", "laderas": r"\b(?:(?:upper|lower|middle|north\w*|south\w*|east\w*|west\w*|upper and lower) )?slopes? (?:of|on)|\bflanks? of", "base": r"\b(?:base|foot|foothills) of"}
def sitios(dist, lugares):
    """{lugar: cima | laderas | base} solo cuando la obra lo dice justo delante del nombre."""
    out = {}
    d = arregla(dist)
    for s, rx in SITIO.items():
        for m in re.finditer(rx + r" (?:the )?", d):
            r = re.split(r"[)\];]|\b(?:summits?|slopes?|base|foot|near|between|headwaters|along|upper|lower|middle|vicinity|km)\b", d[m.end():m.end() + 260])[0]
            tr = re.split(r",? and |, ", r)
            plural = bool(re.match(r"\S*summits|.*slopes|tops", m[0])) and " and " in r
            if plural:
                # «summits of A and B, C»: la coma tras «A and B» cierra la lista; «A, B, and C» sigue hasta «and»
                primero = re.split(r",? and ", r, maxsplit=1)
                tramo = primero[0].split(", ") + [re.split(r", ", primero[1])[0]]
            else: tramo = tr[:1]
            for x in tramo:
                # nombre completo: «Cerro Autana» no es el Río Autana
                k = re.sub(r"[^a-z0-9]", "", plano(x))
                for l in lugares:
                    c = "" if re.match(r"(?:rio|cano|isla|raudal|laguna|brazo)_", l) else l.replace("_", "")
                    if len(c) > 3 and k and (k.startswith(c) or c == k) and l not in out: out[l] = s
    return out

NOMENCL = re.compile(r"\b(?:1[789]\d\d|20[0-2]\d)\b")
def describe(pre):
    """(texto de la descripción, frase del hábitat)."""
    pre = arregla(pre).strip(" ,.")
    # «Meded. Bot. Mus. Herb. Rijks Univ. Utrecht», «Bull. Herb. Boissier», «Gray Herb.»: revistas, no una hierba
    pre = re.sub(r"\bGray Herb\b|\bHerb(?=\.? (?:Rijks|Boiss|IS\b|Van\b|Utrecht|Pedem|P\b|Mexico|I\b|Fl\.|Charcov|Brit|Amb))", "Hb", pre)
    pre = re.sub(r"\b([Ss])hrub is ?lands", r"\1hrublands", pre)
    tr = re.split(r"(?<=[a-z0-9)\]])[.:] +(?=[A-Z])", pre)
    hab = tr[-1]
    ini = None
    for k, x in enumerate(tr):
        if NOMENCL.search(x): continue
        cl = re.split(r"[;,]", x, maxsplit=1)[0]
        if any(re.search(rx, x[:90], re.I) for _, rx in PORTE + MODO) and not re.search(r"\b(?:forests?|savannas?|Fl\.|Bot\.|Syst)\b", cl): ini = k; break
    if ini is None: return "", hab
    if ini == len(tr) - 1: return (tr[ini], "") if not re.search(r"forests?|savannas?|outcrops|tepui|banks|swamps", hab) else (hab, hab)
    return ". ".join(tr[ini:-1]), hab

def rasgos(x):
    des, hab = describe(x["pre"])
    des = des.lower() if des else ""
    p1 = re.split(r"[;.] | with ", des, maxsplit=1)[0][:160]
    p1 = re.sub(r"mauritia palms?|palm (?:swamps?|stands?)", " ", p1)
    p1 = re.sub(r"(?:on|low on|lower|of|from|under) (?:\w+ )?(?:trees?|shrubs?|tree trunks?)\b|tree trunks?|on (?:\w+ )?branches", " ", p1)
    r = {}
    po = []
    q = p1
    for n, rx in PORTE:
        m = re.search(rx, q)
        if m:
            po.append((m.start(), n)); q = q[:m.start()] + " " * (m.end() - m.start()) + q[m.end():]
    por = [n for _, n in sorted(po)]
    if "bejuco leñoso" in por and "trepadora" in por: por.remove("trepadora")
    if set(por) & {"árbol", "árbol pequeño", "arbusto"} and "hierba" in por and "or herb" not in p1 and "herb or" not in p1: por.remove("hierba")
    if re.search(r"(?<!hemi)(?<!hemi-)epiphyt", p1) and not re.search(r"epiphytic (?:or \w+ )?(?:shrub|tree)|(?:shrub|tree)s?,? (?:or )?epiphyt", p1): por = [n for n in por if "árbol" not in n]
    r["porte"] = por[:3]
    r["modo"] = [n for _, n in sorted((re.search(rx, p1).start(), n) for n, rx in MODO if re.search(rx, p1))]
    r["altura"] = altura(p1) or altura(re.split(r"\. ", des, maxsplit=1)[0][:260])
    if r["altura"] and "hierba" in por and len(por) == 1 and r["altura"][2] == "m" and r["altura"][1] > 8: r["altura"] = None
    r["flor"] = color(des, r"flowers?|corollas?|petals|perianths?|tepals|perianth segments", "f")
    r["fruto"] = color(des, r"fruits?|berry|berries|drupes?|capsules?|infructescences?", "m")
    r["ambientes"] = ambientes(hab) if len(hab) < 420 else ambientes(hab[-300:])
    r["sitios"] = sitios(x["dist"], [f["lugar"] for f in x["filas"] if f["lugar"]])
    return r, des, hab

SALIDA = ROOT / "data-curacion" / "rasgos_fvg.csv"
CAMPOS = ["id_obra", "pagina", "taxon", "porte", "modo", "altura_min", "altura_max", "unidad", "altura_de", "flor", "fruto", "ambientes", "sitios", "decision", "nota_revision"]

# --- Segunda lectura de las alturas -------------------------------------------------------------------
LECTURAS = FVG / "work_ocr" / "alturas_segunda_lectura.json"   # copia local: {trabajo: {página: [números…]}}
def segunda_lectura(job):
    """Relee con otro motor (RapidOCR) cada «… m tall / high» de las imágenes: {página impresa: [[números], …]}.

    Un 3 leído como 8 no se nota en el texto; dos motores distintos rara vez fallan igual."""
    import numpy as np
    from PIL import Image
    from rapidocr_onnxruntime import RapidOCR
    motor = RapidOCR(intra_op_num_threads=1)
    paginas_impresas = {}
    for l in (PREP / f"FVG_{job}_texto_limpio.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"## \[p\. (\d+) \| img (\d+)", l)
        if m: paginas_impresas[int(m[2])] = int(m[1])
    out = defaultdict(list)
    for idx, pag in paginas_impresas.items():
        for lado in ("pages",):
            f = FVG / "work_ocr" / job / lado / f"{idx:04d}.jpg"
            if not f.with_suffix(".wrd").exists(): continue
            pal = [l.split("\t") for l in f.with_suffix(".wrd").read_text(encoding="utf-8").splitlines()]
            pal = [(int(q[1]), int(q[2]), int(q[3]), int(q[4]), q[5]) for q in pal if len(q) > 5]
            tal = [q for q in pal if re.match(r"(?:tall|high)\b", q[4])]
            if not tal: continue
            im = np.asarray(Image.open(f).convert("RGB"))
            for x0, y0, x1, y1, _ in tal:
                alto = max(24, y1 - y0); txt = []
                a = max(0, x0 - 330)
                for dy in (-alto * 1.25, 0):
                    y = int(y0 + dy)
                    if y < 4: continue
                    der = x1 + (0 if dy == 0 else 560)
                    rec, _ = motor(im[y - 7:y + alto + 7, (a if dy == 0 else max(0, x0 - 60)):der], use_det=False, use_cls=False)
                    txt.append(" ".join(str(q[1]) for q in rec) if rec else "")
                out[pag].append(txt)
    return job, out

def confirmar(alt, lecturas):
    """¿Alguna segunda lectura de la página da los mismos números?"""
    for txt in lecturas:
        n = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", " ".join(txt).replace(",", "."))]
        if all(x in n for x in alt[3]): return True
    return False

def volumen(v):
    obra, ent, falta = entradas(v)
    out, total, descartadas = [], 0, 0
    lect = defaultdict(list)
    for job, d in json.loads(LECTURAS.read_text(encoding="utf-8")).items():
        if job.startswith(f"vol{v}_"):
            for q, l in d.items(): lect[q] += l
    for (p, t), x in ent.items():
        r = rasgos(x)[0]; a = r["altura"]
        if a:
            total += 1
            if not confirmar(a, sum((lect.get(str(q), []) for q in (p, p + 1)), [])): a = None; descartadas += 1
        r["altura"] = a = a or (None, None, "", [], "")
        r["altura"] = a if a[1] else None
        f = lambda n: "" if n is None else f"{n:g}"
        if not any(r.values()): continue
        out.append([obra, p, t, "; ".join(r["porte"]), "; ".join(r["modo"]), f(a[0]), f(a[1]), a[2], a[4], r["flor"] or "", r["fruto"] or "",
                    "; ".join(r["ambientes"]), "; ".join(f"{k}={v}" for k, v in sorted(r["sitios"].items()))])
    return v, sorted(out, key=lambda r: (r[1], r[2])), len(ent), len(falta), total, descartadas

def main():
    from concurrent.futures import ProcessPoolExecutor
    hechas = json.loads(LECTURAS.read_text(encoding="utf-8")) if LECTURAS.exists() else {}
    trabajos = [f.name[4:-len("_texto_limpio.md")] for f in PREP.glob("FVG_vol*_texto_limpio.md")]
    faltan = [j for j in trabajos if j not in hechas]
    if faltan:
        with ProcessPoolExecutor(6) as ex: hechas.update(dict(ex.map(segunda_lectura, faltan)))
        LECTURAS.write_text(json.dumps(hechas, ensure_ascii=False), encoding="utf-8")
    previas = {}
    if SALIDA.exists():
        for r in csv.DictReader(l for l in open(SALIDA, encoding="utf-8") if not l.startswith("#")):
            if r["decision"] or r["nota_revision"]: previas[(r["id_obra"], r["pagina"], r["taxon"])] = (r["decision"], r["nota_revision"])
    with ProcessPoolExecutor(5) as ex: res = sorted(ex.map(volumen, (2, 3, 5, 6, 7)))
    with open(SALIDA, "w", encoding="utf-8", newline="") as fh:
        fh.write("# Datos sueltos de la Flora of the Venezuelan Guayana (scripts/rasgos_fvg.py): pagina = página impresa; altura en la unidad indicada; sitios = lugar=cima|laderas|base.\n"
                 "# Vocabulario propio en español: no son frases de la obra. Vacío = la obra no lo dice o no se leyó con seguridad.\n")
        w = csv.writer(fh, lineterminator="\n"); w.writerow(CAMPOS)
        for v, filas_v, n, m, h, d in res:
            print(f"vol. {v}: {n} entradas localizadas, {m} sin localizar, {len(filas_v)} con datos; alturas {h}, {d} sin confirmar (no se publican)")
            for r in filas_v: w.writerow(r + list(previas.pop((r[0], str(r[1]), r[2]), ("", ""))))
    if previas: raise SystemExit(f"Decisiones sin fila en la nueva lectura: {list(previas)}")

if __name__ == "__main__":
    main()
