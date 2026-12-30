# -*- coding: utf-8 -*-
"""
leer_catalogo_pdf.py
====================
Lector ESTRUCTURAL del PDF del Nuevo Catálogo de la Flora Vascular de Venezuela
(Hokche, Berry & Huber 2008). Usa la maquetación del libro, no heurísticas de texto:

  - Página a dos columnas de texto más un margen izquierdo con los encabezados de
    familia («FAMILIA / Revisada por…», «Sinónimos y nombres excluidos», «Referencias
    de interés»). Cada encabezado del margen abre una franja horizontal; dentro de la
    franja se lee la columna 1 y luego la 2.
  - Tipografía: Frutiger ~8.8 pt = nombre ACEPTADO (abre una entrada); Frutiger ~11 pt =
    género; Veljovic = resto (autores, sinónimos en cursiva, hábito, altitud, estados).
  - Solo cuentan como entradas los nombres de la parte de aceptados; los de «Sinónimos y
    nombres excluidos» se devuelven aparte y nunca aportan estados.

Para cada entrada aceptada devuelve: nombre, familia, página impresa, texto literal,
estados (siglas firmes), dudosos (siglas con «?» o precedidas de «probablemente»), altitud mínima y máxima (m) y si el
Catálogo la da como «Endémica», y el autor y la publicación del nombre tal como los imprime. Aparte, los nombres de «Sinónimos y nombres excluidos»
con su texto literal (p. ej. «= Aloe vera», «cultivada», «registro dudoso (VEN)»).

No interpreta nada más: si el Catálogo no imprime estados o altitud, quedan vacíos.

Uso:
  python scripts/leer_catalogo_pdf.py <catalogo.pdf> <salida.json> [--endemicas data-curacion/catalogo_2008_endemicas.csv] [--generos data-curacion/catalogo_2008_generos.csv] [--autores data-curacion/catalogo_2008_autores.csv] [--altitudes data-curacion/catalogo_2008_altitudes.csv] [--estatus data-curacion/catalogo_2008_estatus.csv] [--excluidos data-curacion/catalogo_2008_pdf_excluidos.csv]
Requiere pymupdf (pip install pymupdf).
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path
from territorio import TECHO_ALTITUD_M  # noqa: E402

CODES = set("AM AN AP AR BA BO CA CO DA DE DF FA GU LA ME MI MO NE PO SU TA TR YA ZU DC".split())
# binomio; admite híbrido («Catasetum x tapiriceps», «× »), «aff.»/«cf.» y la grafía alternativa
# entre corchetes del libro («Bejaria [“Befaria”] neblinensis»)
NOMBRE = re.compile(r"^(×\s*)?([A-Z][a-zë\-]+)\s+(?:\[[^\]]*\]\s*)?((?:[x×]\s+|(?:aff|cf)\.\s*)?[a-zëñ][a-zëñ\-–]+)"
                    r"(?:\s+(var\.|subsp\.|f\.)\s+([a-zëñ\-–]+))?")
ALT = re.compile(r"(\d[\d.]*)\s*(?:[–-]\s*(\d[\d.]*))?\s*m\b")
CODE_TOK = re.compile(r"^([A-Z]{2})(\?)?[,;.]?$")
HABITO = re.compile(r"\b(Hierba|Arbusto|Arbol|Árbol|Sufr[uú]tice|Subarbusto|Liana|Bejuco|Trepadora|"
                    r"Enredadera|Par[aá]sita|Hemipar[aá]sita|Palma|Ep[ií]fita|Hemiep[ií]fita)\b")
# inicio de otra entrada: «Género epíteto Autor» o «Género epíteto (Autor)»
NUEVA_ENTRADA = re.compile(r"(?<=\s)[A-Z][a-zë]+ [a-zëñ][a-zëñ\-]{2,} (?:\(|[A-Z][A-Za-zë]*\.)")
MARGEN_X = 110          # x0 por debajo de esto = primera columna (donde van los encabezados de familia)
CABECERA_Y = 66         # y1 por debajo de esto = cabecera de página
ANCHO_COL = 167         # ancho de columna (pt): x0 de las columnas 48/215/382 o 72/239/406
FAMILIA = re.compile(r"^([A-ZÁÉÍÓÚ]{5,})(\s*\([A-ZÁÉÍÓÚ]+\))?$")   # «ARECACEAE (PALMAE)»


def _lineas_pagina(page):
    """Líneas del cuerpo en orden de lectura: (texto, fuente, tamaño, es_encabezado, x0).

    Se ordena LÍNEA a línea (no por bloques: pymupdf a veces junta en un bloque líneas de dos
    columnas). Columna = posición fija del libro (tres columnas de ANCHO_COL); franja =
    encabezados de familia de la primera columna."""
    d = page.get_text("dict")
    items = []                      # (x0, y0, texto, fuente, tamaño, es_encabezado)
    for b in d["blocks"]:
        if b.get("type") != 0 or b["bbox"][3] < CABECERA_Y:
            continue
        enc = False
        for ln in b["lines"]:
            spans = [s for s in ln["spans"] if s["text"].strip()]
            if not spans or ln["bbox"][3] < CABECERA_Y:
                continue
            t = "".join(s["text"] for s in ln["spans"]).rstrip()
            x0, y0 = ln["bbox"][0], ln["bbox"][1]
            # un encabezado empieza en una línea de familia en mayúsculas de la primera columna y
            # sigue en las líneas siguientes del mismo bloque («Revisada por», «Sinónimos…»)
            if x0 < MARGEN_X and FAMILIA.match(t.strip()):
                enc = True
            elif x0 >= MARGEN_X:
                enc = False
            items.append((x0, y0, t, spans[0]["font"], spans[0]["size"], enc))
    # tres columnas de 167 pt; empiezan en x≈48 (página par, número a la izquierda) o x≈72 (impar)
    num_izq = any(b["bbox"][3] < CABECERA_Y and b["bbox"][0] < 100 and re.fullmatch(r"\s*\d{1,3}\s*", "".join(
        s["text"] for l in b.get("lines", []) for s in l["spans"])) for b in d["blocks"] if b.get("type") == 0)
    off = 48 if num_izq else 72
    colde = lambda x: max(0, min(2, int((x - off + 10) // ANCHO_COL)))
    breaks = sorted(it[1] for it in items if it[5] and FAMILIA.match(it[2].strip()))
    tramo = lambda y: sum(1 for b in breaks if y >= b - 1)
    items.sort(key=lambda it: (tramo(it[1]), colde(it[0]), round(it[1]), it[0]))
    return [(t, f, s, enc, x0) for x0, y0, t, f, s, enc in items]


def _pagina_impresa(page):
    d = page.get_text("blocks")
    nums = [int(t) for b in d if b[6] == 0 and b[3] < CABECERA_Y
            for t in re.findall(r"\b(\d{1,3})\b", b[4]) if 100 <= int(t) <= 900]
    return nums[0] if nums else None


def _unir(lineas):
    txt = ""
    for l in lineas:
        l = l.strip()
        if txt.endswith("-") and re.search(r"[a-záéíóúñü]-$", txt) and re.match(r"^[a-záéíóúñü]", l):
            txt = txt[:-1] + l
        else:
            txt = (txt + " " + l) if txt else l
    return txt


def _tokens(texto):
    """Tokens para leer siglas, deshaciendo erratas tipográficas del libro: «DF.MI», «TAYA», «SUTA»."""
    t = re.sub(r"\b([A-Z]{2})\.([A-Z]{2})\b", r"\1 \2", texto.replace(",", " "))
    out = []
    for tok in t.split():
        m = re.fullmatch(r"([A-Z]{2})([A-Z]{2})(\??)", tok)
        if m and m.group(1) in CODES and m.group(2) in CODES:
            out += [m.group(1), m.group(2) + m.group(3)]
        else:
            out.append(tok)
    return out


def _estados(texto):
    """Primera secuencia de siglas estatales tras la altitud (o tras una frase).
    Dentro de una secuencia se admiten siglas inexistentes del libro («A», «MA», «LI») si
    les sigue otra sigla válida; se devuelven aparte para revisarlas.
    Devuelve (siglas, nº de secuencias, tokens, índice del token siguiente, siglas raras,
    índice del primer token de la secuencia)."""
    toks = _tokens(texto)

    def es_sigla(t):
        m = CODE_TOK.match(t)
        # «DC.» / «DC,» con signo detrás es De Candolle (autor), no una sigla
        return bool(m and m.group(1) in CODES and not (m.group(1) == "DC" and t[-1:] in ".,;"))

    runs, i = [], 0
    while i < len(toks):
        if not es_sigla(toks[i]):
            i += 1
            continue
        start, run, raras = i, [], []
        while i < len(toks):
            if es_sigla(toks[i]):
                m = CODE_TOK.match(toks[i])
                run.append((m.group(1), bool(m.group(2))))
            elif toks[i] == "probablemente" and i + 1 < len(toks) and es_sigla(toks[i + 1]):
                # «AM probablemente BO»: el libro lo da como probable; se trata como dudoso («?»)
                m = CODE_TOK.match(toks[i + 1])
                run.append((m.group(1), True))
                i += 1
            elif re.fullmatch(r"[A-Z]{1,2}\??", toks[i]) and i + 1 < len(toks) and es_sigla(toks[i + 1]):
                raras.append(toks[i])
            else:
                break
            i += 1
        runs.append((start, run, raras, i))
    # prioridad: tras la altitud («… m AR BO», «0–600 AR»); si no hay, tras un punto («Endémica. BO»)
    for cond in (lambda p: p == "m" or p.endswith("m") or re.match(r"^[\d–\-()]+$", p),
                 lambda p: p.endswith(".")):
        for start, run, raras, fin in runs:
            if cond(toks[start - 1] if start else ""):
                return run, len(runs), toks, fin, raras, start
    if runs:
        start, run, raras, fin = runs[0]
        return run, len(runs), toks, fin, raras, start
    return [], 0, toks, len(toks), [], len(toks)


def _nombre(cab, texto):
    """Nombre aceptado: binomio de las líneas en Frutiger + último rango infraespecífico del inicio."""
    cab = re.sub(r"([a-zë])(var\.|subsp\.)\s", r"\1 \2 ", cab)
    m = NOMBRE.match(cab)
    nombre = f"{m.group(2)} {m.group(3)}"
    # el último rango antes de la primera coma (admite «subsp. X var. Y» y autor intercalado,
    # p. ej. «Guatteria duckeana R.E.FR. var. subcordata»; «var.» puede ir en otra tipografía o
    # sin punto; «susp.» y «subp.» son erratas del libro)
    ini = re.sub(r"([a-zë])(var\.|subsp\.)\s", r"\1 \2 ", texto).split(",")[0][:120]
    infra = re.findall(r"\s(var|subsp|susp|subp|f)\.?\s+([a-zëñ][a-zëñ\-–]+)", ini)
    if infra:
        rango = {"susp": "subsp", "subp": "subsp"}.get(infra[-1][0], infra[-1][0])
        nombre += f" {rango}. {infra[-1][1]}"
    return nombre


AÑO_PUB = re.compile(r"\b(1[5-9]\d\d|20[0-2]\d)[a-z]?\b")
RANGO_EP = r"(?:var|subsp|susp|subp|f)\.?\s*"


def _autoria(nombre, texto):
    """Autor y publicación del nombre tal como los imprime el Catálogo:
    «Ormosia bolivarensis (Rudd) C.H.Stirt., Fl. Venez. Guayana 5: 366. 1999.» ->
    ("(Rudd) C.H.Stirt.", "Fl. Venez. Guayana 5: 366. 1999").
    El autor es el texto entre el último epíteto y la primera coma (se conserva «in …», que el
    libro imprime); la publicación, lo que sigue hasta el año. Un autónimo («var. bracteatus.»)
    no tiene autor. Si la entrada no sigue esa forma, se devuelve vacío: nada se adivina."""
    partes = nombre.split()
    ep = partes[-1]
    pre = RANGO_EP if len(partes) > 2 and partes[-2] in ("var.", "subsp.", "f.") else r"\s"
    # el epíteto puede ir pegado al autor («caracasanaNees») o seguido de una grafía entre corchetes
    m = re.search(rf"{pre}{re.escape(ep)}(?![a-zëñ\-–])\s*(?:\[[^\]]*\]\s*)?", texto)
    if not m:
        return "", ""
    resto = texto[m.end():]
    coma = resto.find(",")
    if coma <= 0 or resto.startswith(".") or coma > 90:
        return "", ""
    autor = resto[:coma].strip()
    if re.search(r"\d", autor) or not re.match(r"[(A-ZÁÉÍÓÚÄÖÜ\[]|(?:van|von|de|del|da|d')(?:\s(?:der|den|la))?\s?[A-Z]", autor):
        return "", ""
    tras = resto[coma + 1:].strip()
    y = AÑO_PUB.search(tras[:220])
    pub = tras[:y.end()].strip() if y and not re.match(r"(cultivad|registro|probablemente)", tras, re.I) else ""
    return autor, pub


PALABRA_ESTATUS = re.compile(r"\b(?:[Nn]ativa|[Ii]ntroducida|[Nn]aturalizada|[Cc]ultivada|[Ee]scapada|"
                             r"[Ss]ubespont[aá]nea|[Aa]dventicia|[Aa]silvestrada|[Oo]riginaria|[Oo]rigen)\b")


def _estatus(texto):
    """Frase de estatus que imprime la entrada, literal: «Nativa y cultivada», «Introducida y
    naturalizada», «Cultivada», «También cultivada»… Es la frase (de la coma o el punto anterior
    al punto siguiente) que contiene la primera palabra de estatus. Vacía si la entrada no
    imprime ninguna: en el Catálogo, una entrada sin frase de estatus es nativa."""
    t = re.sub(r"\s+", " ", re.sub(r"(\w)-\s+(\w)", r"\1\2", texto))
    m = PALABRA_ESTATUS.search(t)
    if not m:
        return ""
    ini = max(t.rfind(". ", 0, m.start()), t.rfind(", ", 0, m.start()))
    ini = 0 if ini < 0 else ini + 2
    fin = t.find(". ", m.end())
    frase = t[ini:] if fin < 0 else t[ini:fin]
    # sin la altitud ni las siglas que siguen cuando la frase no termina en punto («Introducida? TA»;
    # «cultivada en DF NE» las conserva), ni el sinónimo o la referencia que siguen en las listas de
    # cultivadas del final de algunas familias («cultivada Castanea vulgaris Lam», «cultivada (Pittier et al»)
    en = re.match(r".*?\ben(?:\s[A-Z]{2}\b)+", frase)
    if en:
        return en.group(0)
    frase = re.split(r"\s(?=\d)|\s(?=[A-Z]{2}\b)|\s(?=[A-Z][a-z]+ [a-z]+ [A-Z(])|"
                     r"\s(?=[A-Z][a-z]+, [A-Z]\b)|\s(?=\([A-Z][a-z]+ et al)", frase)[0]
    return frase.strip().rstrip(".,")


def clase_estatus(frase):
    """Clase del estatus impreso: (clase, dudoso). clase ∈ nativa / introducida / cultivada /
    sin_estatus / desconocido. Una entrada sin frase es nativa (sin_estatus); una frase sin
    estatus reconocible («Origen en Venezuela desconocido») es «desconocido» y no decide. Lo que va entre paréntesis
    («Cultivada (nativa de África)») y «nativa de X» son el origen, no el estatus en Venezuela.
    «También cultivada» / «A veces cultivada» = nativa que además se cultiva. Las partes
    inciertas («posiblemente naturalizada», «Naturalizada?», «inciertamente nativa») no deciden
    si hay una parte firme; si solo hay parte incierta, deciden con dudoso = True."""
    s = re.sub(r"\([^)]*\)", "", frase or "").lower().strip()

    def _clase(x):
        if re.search(r"\bnativa\b(?!\s+de\b)", x) or re.match(r"(también|a veces)\s+cultivada", x):
            return "nativa"
        if re.search(r"introducid|naturalizad|escapad|subespont|adventici|asilvestrad", x):
            return "introducida"
        if "cultivad" in x:
            return "cultivada"
        return "sin_estatus"

    firme = re.sub(r"\b(?:posiblemente|probablemente|inciertamente)\s+\w+|\w+\?", "", s)
    c = _clase(firme)
    if c == "sin_estatus" and s:
        c2 = _clase(s)
        # frase sin estatus reconocible («Origen en Venezuela desconocido»): el Catálogo no decide
        return (c2, True) if c2 != "sin_estatus" else ("desconocido", True)
    return c, False


def _entrada(cab, texto, familia, pagina):
    """Una entrada a partir de su texto. Si tras las siglas empieza otra entrada (nombre que el
    PDF no marcó con la tipografía de aceptado), devuelve también ese resto."""
    texto = re.sub(r"\b(\d{1,2}) (\d{3})\b", r"\1\2", texto)   # miles con espacio: «4 530 m» = 4530 m
    run, nruns, toks, fin, raras, ini = _estados(texto)
    resto = " ".join(toks[fin:])
    propio = " ".join(toks[:fin])          # altitud y «Endémica» solo hasta las siglas de ESTA entrada
    siguiente = resto if (run and NOMBRE.match(resto) and _estados(resto)[0]) else ""
    if not run:
        # Sin siglas estatales (p. ej. orquídeas con solo códigos de hábitat «A B»): si tras la
        # frase de hábito empieza otra entrada cuyo nombre el PDF no marcó como aceptado, se corta
        # ahí (Cyrtochilum falcipetalum / C. grandiflorum, p. 759).
        h = HABITO.search(texto)
        m = NUEVA_ENTRADA.search(texto, h.end()) if h else None
        if m:
            propio, siguiente = texto[:m.start()].strip(), texto[m.start():].strip()
            texto = propio
            run, nruns, toks, fin, raras, ini = _estados(texto)
    # altitud: los números entre la última frase («Arbol.», «Endémica.») y las siglas, p. ej.
    # «1675–2800 (-3400) m» -> 1675–3400 (el libro pone entre paréntesis los extremos raros);
    # admite «0–600 AR» sin «m». Sin siglas, la última expresión «… m» de la entrada.
    alt_txt = ""
    if run:
        j = ini
        while j > 0 and not (toks[j - 1].endswith(".") and not re.fullmatch(r"[\d().–\-]+", toks[j - 1])):
            j -= 1
        alt_txt = " ".join(toks[j:ini])
        # solo es altitud un texto de cifras, guiones, paréntesis y «m» (no una cita «2: 199. 1807.»)
        if not re.fullmatch(r"[\d\s–\-()]*\d[\d\s–\-()]*(m\.?)?", alt_txt.strip()) or len(alt_txt) > 40:
            alt_txt = ""
    if not alt_txt:
        m = ALT.findall(propio)
        alt_txt = " ".join(f"{a}–{b}" if b else a for a, b in m[-1:])      # nunca unir con espacio
    nums = [int(n.replace(".", "")) for n in re.findall(r"\d+(?:\.\d{3})?", alt_txt)]
    nums = [n for n in nums if n <= 6000]
    alts = [(min(nums), max(nums))] if nums else []
    nombre = _nombre(cab, texto)
    autor, publicacion = _autoria(nombre, propio if siguiente else texto)
    e = {
        "nombre": nombre, "autor": autor, "publicacion": publicacion, "familia": familia, "pagina": pagina,
        "estados": sorted({c for c, q in run if not q}),
        "dudosos": sorted({c for c, q in run if q}),
        "dc": any(c == "DC" for c, _ in run),
        "siglas_raras": raras,
        "alt_min": alts[0][0] if alts else None,
        "alt_max": alts[0][1] if alts else None,
        "alt_texto": alt_txt.strip(),
        # errata del libro: mínimo impreso mayor que el máximo, o más de 5.000 m (techo de Venezuela)
        "alt_rara": bool(alts) and (alts[0][1] > TECHO_ALTITUD_M or (len(nums) >= 2 and nums[0] > nums[1])),
        "endemica": bool(re.search(r"\bEnd[ée]mica\b", propio)),
        "estatus": _estatus(propio if siguiente else texto),
        "habito": bool(HABITO.search(propio if siguiente else texto)),
        "secuencias_siglas": nruns,
        "texto": propio if siguiente else texto,
    }
    return e, siguiente


def leer(pdf_path):
    import pymupdf
    doc = pymupdf.open(pdf_path)
    entradas, excluidos, familia, seccion = [], [], None, "aceptados"
    cur = None
    pagina_prev = None

    def cerrar():
        nonlocal cur
        if cur:
            texto, cab = _unir(cur["lineas"]), _unir(cur["frut"])
            while texto:
                e, texto = _entrada(cab, texto, cur["familia"], cur["pagina"])
                entradas.append(e)
                cab = texto
        cur = None

    for page in doc:
        pag = _pagina_impresa(page) or ((pagina_prev + 1) if pagina_prev else None)
        pagina_prev = pag
        for t, font, size, margen, x0 in _lineas_pagina(page):
            s = t.strip()
            if margen:
                m = FAMILIA.match(s)
                if m:
                    cerrar()
                    familia, seccion = m.group(1), "aceptados"   # «Revisada por», «Revisada y completada por»…
                elif re.match(r"^Sin[oó]nimos y nombres", s):  # el libro trae erratas: «Sinonimos», «escluidos»
                    seccion = "sinonimos"
                elif re.match(r"^Referencias de inter", s, re.I):
                    seccion = "referencias"
                continue
            if "Frutiger" in font and size > 10:          # género
                cerrar()
                continue
            if "Frutiger" in font and seccion == "aceptados":
                m = NOMBRE.match(s)
                if m:
                    cerrar()
                    cur = {"familia": familia, "pagina": pag, "lineas": [s], "frut": [s], "en_nombre": True}
                    continue
            if cur and seccion == "aceptados":
                cur["lineas"].append(s)
                if cur["en_nombre"] and "Frutiger" in font:
                    cur["frut"].append(s)
                else:
                    cur["en_nombre"] = False
            elif seccion == "sinonimos":
                # «Sinónimos y nombres excluidos»: una línea por nombre («= aceptado», «cultivada»,
                # «registro dudoso (VEN)»…); las líneas que no empiezan por nombre la continúan
                cerrar()
                m = NOMBRE.match(s)
                if m and not s.startswith(("=", "(")):
                    excluidos.append({"nombre": f"{m.group(2)} {m.group(3)}", "familia": familia,
                                      "pagina": pag, "texto": s})
                elif excluidos and excluidos[-1]["familia"] == familia:
                    excluidos[-1]["texto"] = _unir([excluidos[-1]["texto"], s])
    cerrar()
    return entradas, excluidos


def escribir_excluidos(X, path):
    """Nombres de «Sinónimos y nombres excluidos» que no son simples sinónimos («= aceptado»): registro
    dudoso, no presente, error de identificación, auct. non, cultivada…, con su texto literal y página
    (mismo formato que catalogo_2008_escaneo_excluidos.csv). Lo lee scripts/nombres_cuestionados.py."""
    import csv
    filas = []
    for x in X:
        if int(x["pagina"]) < 185:   # pp. 113–184: del escaneo (leer_catalogo_escaneo.py), ya en su propio archivo
            continue
        t = re.sub(r"\s+", " ", x["texto"]).strip()
        simple = re.fullmatch(r"[^,=]*?=\s*[^,]+", t) and not re.search(r"\bauct\.|\bsensu\b|\bnon\b", t)
        if simple:
            continue
        nombre = x["nombre"]
        infra = re.search(r"\s(var|subsp)\.\s+([a-zëñ\-]+)", t.split(",")[0].split("=")[0])
        if infra:
            nombre += f" {infra.group(1)}. {infra.group(2)}"
        filas.append([nombre, "angiospermas", x["familia"], x["pagina"], t])
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# Nombres de «Sinónimos y nombres excluidos» del Nuevo Catálogo (Hokche et al. 2008), pp. 185–830 "
                "(dicotiledóneas y monocotiledóneas, leídos del PDF con scripts/leer_catalogo_pdf.py --excluidos) que no "
                "son simples sinónimos, con su texto literal. Nunca aportan estados.\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["nombre", "grupo", "familia", "pagina", "texto"])
        w.writerows(filas)
    return len(filas)


def escribir_endemicas(E, path):
    """Nombres que el Catálogo da como «Endémica», con familia y página: es lo que usa el
    pipeline para citar el Catálogo en la nota de endemismo (scripts/notas_endemismo.py)."""
    import csv
    filas = sorted({(e["nombre"], e["familia"], e["pagina"]) for e in E if e["endemica"]})
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# Entradas que el Nuevo Catálogo (Hokche et al. 2008) da como «Endémica», leídas del PDF "
                "con scripts/leer_catalogo_pdf.py. pagina = página impresa.\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["nombre", "familia", "pagina"])
        w.writerows(filas)
    return len(filas)


def escribir_estatus(E, path):
    """Estatus en Venezuela de cada entrada aceptada del Catálogo, con la frase tal como la
    imprime el libro y su página. Lo lee scripts/build_web_data.py: para las especies que la WCVP
    no registra en Venezuela, el estatus del Catálogo impreso manda sobre la transcripción de
    cultivadas (data-fuentes/adicionales/nuevo_catalogo_2008_cultivadas.csv) y sobre la marca
    «cultivado» de GBIF. completa = 0: encabezado de una especie con variedades o subespecies
    (sin hábito, estados ni estatus propios), que no cuenta."""
    import csv
    filas = set()
    for e in E:
        clase, dudoso = clase_estatus(e["estatus"])
        completa = int(bool(e["habito"] or e["estados"] or e["dudosos"] or e["estatus"]))
        filas.add((e["nombre"], " ".join(e["nombre"].split()[:2]), e["familia"], e["pagina"],
                   e["estatus"], clase, int(dudoso), completa))
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# Estatus en Venezuela de cada entrada aceptada del Nuevo Catálogo (Hokche et al. 2008), leído del PDF "
                "con scripts/leer_catalogo_pdf.py. frase_estatus = texto literal («Nativa y cultivada», «Introducida y "
                "naturalizada»…); vacía = el libro no imprime estatus (nativa). clase: nativa / introducida / cultivada / "
                "sin_estatus (= nativa) / desconocido (frase sin estatus, no decide). dudoso = 1 si solo hay estatus incierto («Naturalizada?», «Posiblemente cultivada»). "
                "completa = 0: encabezado de especie con variedades. pagina = página impresa. "
                "Cubre pteridófitos y licófitos (pp. 113–176) y gimnospermas (pp. 179–182), transcritos del escaneo, y dicotiledóneas y monocotiledóneas (pp. 185–830, PDF).\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["nombre", "binomio", "familia", "pagina", "frase_estatus", "clase", "dudoso", "completa"])
        w.writerows(sorted(filas, key=lambda r: (r[0], r[3] or 0)))
    return len(filas)


def escribir_autores(E, path):
    """Autor y publicación de cada nombre aceptado del Catálogo, como los imprime el libro. Los
    lee scripts/build_explorador_data.py (bloque del Catálogo en la ficha) y
    scripts/auditar_autores_catalogo.py (cotejo con la WCVP). El autor que se muestra como
    autoridad del nombre es siempre el de la WCVP (POWO manda)."""
    import csv
    filas = sorted({(e["nombre"], e["autor"], e["publicacion"], e["familia"], e["pagina"]) for e in E})
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# Autor y publicación de cada entrada aceptada del Nuevo Catálogo (Hokche et al. 2008), "
                "leídos del PDF con scripts/leer_catalogo_pdf.py, tal como los imprime el libro (sin corregir). "
                "autor vacío = autónimo o entrada que no sigue la forma «Nombre Autor, Publicación. Año». "
                "pagina = página impresa. Cubre pteridófitos y licófitos (pp. 113–176) y gimnospermas (pp. 179–182), transcritos del escaneo, y dicotiledóneas y monocotiledóneas (pp. 185–830, PDF).\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["nombre", "autor", "publicacion", "familia", "pagina"])
        w.writerows(filas)
    return len(filas), sum(1 for r in filas if r[1])


def _lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def escribir_altitudes(E, path):
    """Altitud tal como la imprime el libro, solo de las entradas con extremos entre paréntesis («870–980 (1400) m»):
    la ficha la muestra literal. Une las del escaneo (pteridófitos y gimnospermas)."""
    escaneo = Path(__file__).resolve().parents[1] / "data-curacion" / "catalogo_2008_escaneo.csv"
    filas = {(e["nombre"], e["pagina"], e["alt_texto"]) for e in E}
    with open(escaneo, encoding="utf-8-sig", newline="") as f:
        filas |= {(r["nombre"], int(r["pagina"]), r["alt_texto"]) for r in csv.DictReader(x for x in f if not x.startswith("#"))}
    limpio = lambda t: re.sub(r"\s*([–-])\s*", r"\1", " ".join(t.split()))
    filas = sorted({(n, p, limpio(t)) for n, p, t in filas if "(" in t})
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# Altitud impresa por Hokche et al. (2008) en las entradas con extremos entre paréntesis (registros raros), "
                "tal como sale en el libro. Generado por scripts/leer_catalogo_pdf.py --altitudes. pagina = página impresa.\n")
        w = csv.writer(f)
        w.writerow(["nombre", "pagina", "altitud_impresa"])
        w.writerows(filas)
    return len(filas)


def escribir_generos(E, X, path, cuota=0.8, familias_reales=None):
    """Familia de cada género según el Catálogo, para corregir familias mal transcritas en
    fuentes derivadas del Catálogo (p. ej. la lista de cultivadas). Se normalizan las erratas
    del libro en el encabezado («LAMIACAEAE» -> LAMIACEAE: a <= 2 letras de una familia más
    frecuente) y se usa la familia mayoritaria de las entradas ACEPTADAS del género (o, si no
    tiene, de las excluidas) solo si reúne al menos `cuota` de ellas."""
    import csv
    from collections import Counter, defaultdict
    tot = Counter(e["familia"] for e in E + X if e["familia"] and re.fullmatch(r"[A-Z]+AE", e["familia"]))
    # familias reales: las de POWO (flora.json) y las del propio libro con encabezado propio frecuente.
    # Solo una grafía que NO es familia real se normaliza, a la real más parecida (LAMIACAEAE -> LAMIACEAE;
    # nunca LAMIACEAE -> LAURACEAE, que son dos familias distintas).
    reales = set(familias_reales or ())
    canon = {}
    for f in tot:
        if f in reales:
            canon[f] = f
            continue
        cerca = sorted((_lev(f, g), -tot[g], g) for g in tot if g != f and g in reales and _lev(f, g) <= 2)
        canon[f] = cerca[0][2] if cerca else f
    filas = []
    for fuente in (E, X):
        g = defaultdict(Counter)
        for e in fuente:
            if e["familia"] in canon:
                g[e["nombre"].split()[0]][canon[e["familia"]]] += 1
        for gen, c in g.items():
            if any(r[0] == gen for r in filas):
                continue
            fam, n = c.most_common(1)[0]
            if n / sum(c.values()) >= cuota:
                filas.append((gen, fam, n, sum(c.values()), "aceptadas" if fuente is E else "excluidas"))
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# Familia de cada género según el Nuevo Catálogo (Hokche et al. 2008), leída del PDF con "
                "scripts/leer_catalogo_pdf.py (familia mayoritaria >= 80 % de las entradas; erratas del encabezado normalizadas).\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["genero", "familia", "entradas_familia", "entradas_genero", "base"])
        w.writerows(sorted(filas))
    return len(filas)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    E, X = leer(sys.argv[1])
    # El PDF disponible empieza en la p. 185: pteridófitos, licófitos y gimnospermas (pp. 113–182) se leen
    # de la transcripción del escaneo (scripts/leer_catalogo_escaneo.py), para que los derivados los conserven.
    from leer_catalogo_escaneo import leer as _leer_escaneo
    _Ep, _Xp, *_ = _leer_escaneo()
    E += [e for e in _Ep if not e["pendiente"] or e["estados"]]
    X += _Xp
    if "--generos" in sys.argv:
        import csv as _csv
        from pathlib import Path as _P
        raiz = _P(__file__).resolve().parents[1]
        reales = set(json.load(open(raiz / "docs" / "data" / "flora.json", encoding="utf-8"))["meta"]["familias"])
        aud = raiz / "data-curacion" / "auditoria_taxonomia.csv"
        if aud.exists():   # familias que usa el propio Catálogo (históricas: MIMOSACEAE, ASCLEPIADACEAE…)
            with open(aud, encoding="utf-8-sig", newline="") as fh:
                reales |= {r["familia_original"].upper() for r in _csv.DictReader(fh) if r["familia_original"]}
        n = escribir_generos(E, X, sys.argv[sys.argv.index("--generos") + 1], familias_reales=reales)
        print(f"géneros con familia según el Catálogo: {n}")
    if "--endemicas" in sys.argv:
        n = escribir_endemicas(E, sys.argv[sys.argv.index("--endemicas") + 1])
        print(f"endémicas según el Catálogo: {n}")
    if "--estatus" in sys.argv:
        n = escribir_estatus(E, sys.argv[sys.argv.index("--estatus") + 1])
        print(f"entradas con estatus leído del Catálogo: {n}")
    if "--autores" in sys.argv:
        n, con = escribir_autores(E, sys.argv[sys.argv.index("--autores") + 1])
        print(f"nombres con autor según el Catálogo: {con} de {n}")
    if "--altitudes" in sys.argv:
        print(f"altitudes con extremos entre paréntesis: {escribir_altitudes(E, sys.argv[sys.argv.index('--altitudes') + 1])}")
    if "--excluidos" in sys.argv:
        n = escribir_excluidos(X, sys.argv[sys.argv.index("--excluidos") + 1])
        print(f"nombres excluidos que no son simples sinónimos: {n}")
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump({"aceptados": E, "excluidos": X}, f, ensure_ascii=False, indent=0)
    print(f"entradas aceptadas: {len(E)} | sin estados: {sum(not e['estados'] and not e['dudosos'] for e in E)}"
          f" | con varias secuencias de siglas: {sum(e['secuencias_siglas'] > 1 for e in E)}"
          f" | nombres en «Sinónimos y nombres excluidos»: {len(X)}")
