# -*- coding: utf-8 -*-
"""
leer_catalogo_escaneo.py
========================
Lector de las transcripciones de las páginas del Nuevo Catálogo de la Flora Vascular de Venezuela
(Hokche, Berry & Huber 2008) que no están en el PDF del proyecto (pp. 185–830), hechas a mano sobre
escaneos del libro impreso (sin capa de texto):
  - pteridófitos y licófitos, pp. 113–176: data-curacion/transcripciones/catalogo_2008_pteridofitas.txt
  - gimnospermas, pp. 179–182:            data-curacion/transcripciones/catalogo_2008_gimnospermas.txt
El formato está descrito en la cabecera de esos archivos.

Cada entrada aceptada se lee con las mismas funciones que el PDF del resto del libro
(scripts/leer_catalogo_pdf.py: `_entrada`, `_estatus`, `clase_estatus`), de modo que estados,
dudosos («?»), altitud, «Endémica», estatus impreso, autor y publicación siguen las mismas reglas.
Solo se añaden las grafías propias de estas páginas: «sbsp.» (= subsp.), la cota «< 1000 m»
(máximo sin mínimo: no se inventa un 0), el híbrido escrito como fórmula («Marsilea deflexa x
polycarpa»), «Distribución geográfica desconocida» (entrada sin estados) y «Endémica?» (endemismo
dudoso: no cuenta como endémica, como en el resumen de Podocarpaceae).

Controles (el script se detiene si falla alguno):
  - nº de géneros, de especies y de endémicas de cada familia = el resumen impreso en su encabezado
    («N géneros, M especies, incluyendo K especies (+ J variedades) endémicas»; «M especies nativas»
    cuenta solo las que el libro no da como introducidas o cultivadas); un resumen con «⟨…⟩» no se
    comprueba y queda en revisión;
  - toda sigla es de un estado (scripts/leer_catalogo_pdf.py → CODES) y toda entrada completa
    tiene estados o lo dice el libro («Conocida sólo de una colección sin datos de localidad»).
Cotejo con una segunda lectura independiente (OCR de Windows sobre el escaneo), opcional
(--ocr <carpeta con N.json por página impresa>): nombre y altitud de cada entrada buscados en el OCR
de su página y la siguiente; lo que no aparece se lista para mirarlo en la imagen (el OCR omite
muchas líneas de solo siglas, por eso no se usa para los estados).

Salidas (data-curacion/):
  catalogo_2008_escaneo.csv            entradas aceptadas, una por nombre (especie o infraespecífico),
                                       con su grupo (pteridofitos / gimnospermas)
  catalogo_2008_escaneo_excluidos.csv  nombres de «Sinónimos y nombres excluidos» que no son
                                       simples sinónimos (registro dudoso, no presente, inédita, cultivada…)
  catalogo_2008_escaneo_revision.csv   cotejo con el libro impreso (texto cortado en el escaneo,
                                       contradicciones y erratas del propio libro) y su decisión
Con --fusionar, además, añade estas entradas a los derivados del Catálogo que lee el pipeline
(catalogo_2008_autores.csv, _estatus.csv, _endemicas.csv, _generos.csv), sustituyendo solo las
filas de pp. 113–184 y conservando las del PDF (pp. 185–830).

Uso:
  python scripts/leer_catalogo_escaneo.py [--ocr <carpeta>] [--fusionar]
"""
from __future__ import annotations

import csv
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from leer_catalogo_pdf import CODES, NOMBRE, _entrada, clase_estatus  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CUR = ROOT / "data-curacion"
# (grupo, transcripción): una por escaneo recibido
TRANSCRIPCIONES = [
    ("pteridofitos", CUR / "transcripciones" / "catalogo_2008_pteridofitas.txt"),
    ("gimnospermas", CUR / "transcripciones" / "catalogo_2008_gimnospermas.txt"),
]
PAGINAS = (113, 184)
OBRA = ("Nuevo Catálogo (Hokche et al. 2008), pp. 113–184 (pteridófitos, licófitos y gimnospermas); "
        "transcripción del escaneo del libro impreso")

# entrada aceptada sin estados: «sin datos de localidad» o «Distribución geográfica desconocida»
# (Elaphoglossum doanense, p. 126, «citada para Venezuela en Fl. Mesoamericana 1995»)
SIN_LOCALIDAD = re.compile(r"sin datos de localidad|distribuci[óo]n geogr[áa]fica desconocida", re.I)
COTA_MAX = re.compile(r"<\s*(\d+)\s*m\b")


def familia_norm(f):
    """«ISOËTACEAE» -> «ISOETACEAE» (la diéresis es del libro; las familias del portal van sin ella)."""
    return "".join(c for c in unicodedata.normalize("NFD", f) if unicodedata.category(c) != "Mn")


def _preparar(linea):
    """Grafías de estas páginas que el lector del PDF no conoce."""
    t = re.sub(r"\bsbsp\.", "subsp.", linea)
    return t


def _entrada_escaneo(linea, familia, pagina):
    texto = _preparar(linea)
    e, siguiente = _entrada(texto, texto, familia, pagina)
    if siguiente:
        raise SystemExit(f"p. {pagina}: dos entradas en una línea: {linea[:90]}")
    m = COTA_MAX.search(texto)
    if m:   # «< 1000 m»: solo el máximo; el mínimo no se inventa
        e["alt_min"], e["alt_max"], e["alt_texto"] = None, int(m.group(1)), m.group(0)
    hib = re.match(r"^([A-Z][a-zë]+) ([a-z\-]+) [x×] ([a-z\-]+)\.", texto)
    if hib:  # híbrido como fórmula: no es un binomio
        e["nombre"] = f"{hib.group(1)} {hib.group(2)} × {hib.group(3)}"
        e["autor"], e["publicacion"] = "", ""
    # «Endémica?»: endemismo dudoso, no firme (Podocarpus buchholzii, p. 181; fuera del resumen de la familia)
    e["endemica_dudosa"] = bool(re.search(r"\bEnd[ée]mica\?", texto))
    if e["endemica_dudosa"]:
        e["endemica"] = False
    e["sin_localidad"] = bool(SIN_LOCALIDAD.search(texto))
    e["completa"] = int(bool(e["habito"] or e["estados"] or e["dudosos"] or e["estatus"] or e["endemica"]
                             or e["sin_localidad"] or e["alt_max"] is not None))
    return e


def _excluido(linea, familia, pagina):
    t = _preparar(linea)
    m = NOMBRE.match(t)
    nombre = f"{m.group(2)} {m.group(3)}"
    infra = re.search(r"\s(var|subsp)\.\s+([a-zëñ\-]+)", t.split(",")[0])
    if infra:
        nombre += f" {infra.group(1)}. {infra.group(2)}"
    return {"nombre": nombre, "familia": familia, "pagina": pagina, "texto": t}


def leer():
    E, X, resumen, notas, pendientes = [], [], {}, [], []
    for grupo, path in TRANSCRIPCIONES:
        _leer_archivo(path, grupo, E, X, resumen, notas, pendientes)
    return E, X, resumen, notas, pendientes


def _leer_archivo(path, grupo, E, X, resumen, notas, pendientes):
    pagina, familia = None, None
    for n, linea in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        if linea.startswith("== p."):
            pagina = int(linea[5:].strip())
            continue
        if linea.startswith("@ "):
            fam, txt = (s.strip() for s in linea[2:].split("|", 1))
            familia = familia_norm(fam)
            resumen[familia] = (txt, pagina)
            if "⟨" in txt:
                pendientes.append({"pagina": pagina, "familia": familia, "nombre": "",
                                   "que_mirar": f"Resumen de la familia, cortado en el escaneo: «{txt}»"})
            continue
        if linea.startswith("! "):
            notas.append({"pagina": pagina, "familia": familia, "texto": linea[2:]})
            continue
        if linea.startswith("X "):
            fam, txt = (s.strip() for s in linea[2:].split("|", 1))
            X.append(dict(_excluido(txt, familia_norm(fam), pagina), grupo=grupo))
            continue
        if familia is None or pagina is None:
            raise SystemExit(f"{path.name}, línea {n}: entrada antes del primer encabezado")
        pend = "⟨" in linea
        e = _entrada_escaneo(linea.replace("⟨", "").replace("⟩", "").replace("?", "") if pend else linea,
                             familia, pagina)
        if pend:
            # lo cortado no se cuenta: se quitan las siglas leídas con duda («⟨B?⟩») y la entrada queda pendiente
            dentro = re.findall(r"⟨([^⟩]*)⟩", linea)
            quitar = {re.sub(r"[^A-Z]", "", d) for d in dentro}
            e["estados"] = [c for c in e["estados"] if c not in quitar]
            pendientes.append({"pagina": pagina, "familia": familia, "nombre": e["nombre"],
                               "que_mirar": f"Texto cortado en el escaneo: {', '.join('«' + d + '»' for d in dentro)} "
                                            f"en «{linea[-60:]}»"})
        e["pendiente"] = pend
        e["linea"] = n
        e["grupo"] = grupo
        E.append(e)


# Diferencias entre el resumen impreso de una familia y las entradas que el mismo libro imprime,
# comprobadas en la imagen: no son errores de lectura; van a pendientes para mirarlas en el libro.
DISCREPANCIAS_LIBRO = {
    "DRYOPTERIDACEAE": ("El resumen (p. 124) dice «44 especies (+ 2 variedades) endémicas», pero el libro imprime "
                        "«Endémica» en 45 especies (pp. 125–130) y en las 2 variedades de Elaphoglossum crispatum: "
                        "comprobadas en la imagen las 47 entradas (2026-12-11). Errata del resumen; cuenta lo impreso "
                        "en cada entrada."),
}

# piezas del resumen impreso: «N géneros», «M especies» (no la de las endémicas), «incluyendo K
# especies (+ J variedades) endémicas» o, sin cifra de especies, «K especies endémicas»
R_GEN = re.compile(r"(\d+)\s+g[ée]neros?")
R_SP = re.compile(r"(\d+)\s+especies?\b(?!\s*(?:\(|end[ée]mic|nativ))")
R_NAT = re.compile(r"(\d+)\s+especies?\s+nativas?")   # «4 especies nativas» (Zamiaceae): solo las nativas
R_END = re.compile(r"(\d+)\s+especies?\s*(?:\(\s*\+\s*(\d+)\s+(?:variedad(?:es)?|subespecies?)\))?\s+end[ée]micas?")


def especie(nombre):
    """Binomio de un nombre; un híbrido escrito como fórmula es su propia «especie»."""
    return nombre if "×" in nombre.split()[2:3] else " ".join(nombre.split()[:2])


def conteos(E):
    """Especies y endémicas por familia, como las cuenta el libro: una especie es un binomio
    aceptado (o un híbrido escrito como fórmula); es endémica si tiene entrada completa propia y
    todas sus entradas completas lo son; las variedades o subespecies endémicas de las demás
    (también las de una especie que solo aparece por sus variedades) se cuentan aparte
    («+ 2 variedades»)."""
    por = defaultdict(lambda: defaultdict(list))
    for e in E:
        por[e["familia"]][especie(e["nombre"])].append(e)
    out = {}
    for fam, sps in por.items():
        end = infra = 0
        for b, es in sps.items():
            comp = [e for e in es if e["completa"]]
            propia = any(len(e["nombre"].split()) == 2 or "×" in e["nombre"] for e in comp)
            if propia and all(e["endemica"] for e in comp):
                end += 1
            else:
                infra += sum(1 for e in comp if e["endemica"] and len(e["nombre"].split()) > 2)
        out[fam] = (len(sps), end, infra)
    return out


def nativas(E):
    """Especies de cada familia que el libro no da como introducidas o cultivadas en ninguna entrada."""
    por = defaultdict(lambda: defaultdict(set))
    for e in E:
        por[e["familia"]][especie(e["nombre"])].add(clase_estatus(e["estatus"])[0])
    return {f: sum(1 for c in sps.values() if not c & {"introducida", "cultivada"}) for f, sps in por.items()}


def controlar(E, resumen):
    errores, filas = [], []
    c = conteos(E)
    nat = nativas(E)
    gen = {f: len({e["nombre"].split()[0] for e in E if e["familia"] == f}) for f in {e["familia"] for e in E}}
    for fam, (txt, pag) in sorted(resumen.items()):
        sp, end, infra = c.get(fam, (0, 0, 0))
        if "⟨" in txt:
            filas.append((fam, pag, txt, sp, end, infra, "sin comprobar (resumen cortado)"))
            continue
        mg, ms, me, mn = R_GEN.search(txt), R_SP.search(txt), R_END.search(txt), R_NAT.search(txt)
        # lo que el resumen no imprime no se comprueba (Polypodiaceae no da la cifra de especies)
        esperado = {"géneros": int(mg.group(1)) if mg else None, "especies": int(ms.group(1)) if ms else None,
                    "endémicas": int(me.group(1)) if me else 0, "infra": int(me.group(2) or 0) if me else 0,
                    "nativas": int(mn.group(1)) if mn else None}
        leido = {"géneros": gen.get(fam, 0), "especies": sp, "endémicas": end, "infra": infra,
                 "nativas": nat.get(fam, 0)}
        ok = all(v is None or leido[k] == v for k, v in esperado.items())
        if not ok and fam in DISCREPANCIAS_LIBRO:
            filas.append((fam, pag, txt, sp, end, infra, "discrepancia del libro: " + DISCREPANCIAS_LIBRO[fam]))
            continue
        filas.append((fam, pag, txt, sp, end, infra, "coincide" if ok else "NO COINCIDE"))
        if not ok:
            errores.append(f"{fam} (p. {pag}): el libro dice «{txt}»; leídos {gen.get(fam, 0)} géneros, {sp} especies, {end} endémicas, +{infra}")
    for e in E:
        if e["completa"] and not (e["estados"] or e["dudosos"] or e["sin_localidad"] or e["pendiente"]):
            errores.append(f"{e['nombre']} (p. {e['pagina']}): entrada completa sin estados")
        if e["siglas_raras"]:
            errores.append(f"{e['nombre']} (p. {e['pagina']}): siglas que no son de un estado {e['siglas_raras']}")
    return filas, errores


def _norm(s):
    s = unicodedata.normalize("NFD", s)
    return re.sub(r"[^a-z0-9]", "", "".join(ch for ch in s if unicodedata.category(ch) != "Mn").lower())


def cotejar_ocr(E, carpeta):
    """Nombre y altitud de cada entrada en el OCR de su página (o de la siguiente, si la entrada
    continúa). Devuelve las entradas cuyo nombre o cifras de altitud no aparecen."""
    txt = {}
    for p in range(PAGINAS[0], PAGINAS[1] + 1):
        f = Path(carpeta) / f"{p}.json"
        if f.exists():
            d = json.loads(f.read_text(encoding="utf-8-sig"))
            txt[p] = _norm(" ".join(l["t"] for l in d["lines"]))
    faltan = []
    for e in E:
        t = txt.get(e["pagina"], "") + txt.get(e["pagina"] + 1, "")
        g, ep = e["nombre"].split()[:2]
        ep = ep.strip("×")
        nombre_ok = _norm(ep) in t and _norm(g)[:4] in t
        nums = [str(x) for x in (e["alt_min"], e["alt_max"]) if x is not None]
        alt_ok = all(n in t for n in nums)
        if not (nombre_ok and alt_ok):
            faltan.append((e["pagina"], e["nombre"], "nombre" if not nombre_ok else "altitud " + e["alt_texto"]))
    return faltan, len(txt)


def escribir(E, X, notas, pendientes, filas_control):
    with open(CUR / "catalogo_2008_escaneo.csv", "w", encoding="utf-8", newline="") as f:
        f.write(f"# Entradas aceptadas del {OBRA} (data-curacion/transcripciones/catalogo_2008_pteridofitas.txt y "
                "catalogo_2008_gimnospermas.txt), leídas con scripts/leer_catalogo_escaneo.py. grupo = pteridofitos / "
                "gimnospermas; estados = siglas firmes; dudosos = siglas con «?»; alt_min vacío con alt_max = cota "
                "«< X m»; endemica_dudosa = 1: «Endémica?» (no cuenta como endémica); completa = 0: encabezado de "
                "especie con variedades; pendiente = 1: texto cortado en el escaneo, que no se cuenta hasta mirarlo "
                "en el libro.\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["nombre", "autor", "publicacion", "grupo", "familia", "pagina", "estados", "dudosos", "alt_min",
                    "alt_max", "alt_texto", "alt_rara", "endemica", "endemica_dudosa", "frase_estatus", "clase_estatus",
                    "completa", "sin_localidad", "pendiente", "texto"])
        for e in E:
            clase, _ = clase_estatus(e["estatus"])
            w.writerow([e["nombre"], e["autor"], e["publicacion"], e["grupo"], e["familia"], e["pagina"],
                        " ".join(e["estados"]),
                        " ".join(e["dudosos"]), "" if e["alt_min"] is None else e["alt_min"],
                        "" if e["alt_max"] is None else e["alt_max"], e["alt_texto"], int(e["alt_rara"]),
                        int(e["endemica"]), int(e["endemica_dudosa"]), e["estatus"], clase, e["completa"], int(e["sin_localidad"]),
                        int(e["pendiente"]), e["texto"]])
    with open(CUR / "catalogo_2008_escaneo_excluidos.csv", "w", encoding="utf-8", newline="") as f:
        f.write(f"# Nombres de «Sinónimos y nombres excluidos» del {OBRA} que no son simples sinónimos "
                "(registro dudoso, no presente, citada sin verificar, inédita, cultivada…), con su texto literal. "
                "Nunca aportan estados.\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["nombre", "grupo", "familia", "pagina", "texto"])
        w.writerows([x["nombre"], x["grupo"], x["familia"], x["pagina"], x["texto"]] for x in X)
    VISTO = "Impreso así en el libro: comprobado en la imagen del escaneo (2026-12-11); se transcribe tal cual."
    pend = [dict(p, decision="") for p in pendientes]
    for n in notas:
        if n["texto"].startswith("Confirmado en el libro por el autor"):
            pend.append({"pagina": n["pagina"], "familia": n["familia"], "nombre": "", "que_mirar": n["texto"],
                         "decision": "Confirmado por el autor en el libro impreso (2026-12-11)."})
        elif re.search(r"contradic|errata|tal cual|no coincide|desenfocad", n["texto"], re.I):
            pend.append({"pagina": n["pagina"], "familia": n["familia"], "nombre": "", "que_mirar": n["texto"],
                         "decision": VISTO})
    for fam, pag, txt, sp, end, infra, est in filas_control:
        if est != "coincide":
            extra = est.split(": ", 1)[1] if est.startswith("discrepancia") else ""
            pend.append({"pagina": pag, "familia": fam, "nombre": "", "decision": VISTO if extra else "",
                         "que_mirar": extra or f"Resumen «{txt}»: leídas {sp} especies, {end} endémicas (+{infra})"})
    with open(CUR / "catalogo_2008_escaneo_revision.csv", "w", encoding="utf-8", newline="") as f:
        f.write(f"# Revisión contra el libro impreso del {OBRA}: texto cortado en el escaneo, contradicciones y erratas "
                "del propio libro. decision vacía = pendiente de mirar en el libro.\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["pagina", "familia", "nombre", "que_mirar", "decision"])
        w.writerows([p["pagina"], p["familia"], p["nombre"], p["que_mirar"], p["decision"]] for p in pend)
    pend = [p for p in pend if not p["decision"]]
    return len(pend)


def _reescribir(path, cabecera_nueva, columnas, filas_nuevas, clave_pagina="pagina", familias=None):
    """Conserva las filas del PDF (fuera de pp. 113–184, o de familias que no son de estas páginas si el
    archivo no tiene página) y añade las de la transcripción."""
    with open(path, encoding="utf-8", newline="") as f:
        lineas = f.read().splitlines()
    cuerpo = [l for l in lineas if not l.startswith("#")]
    viejas = list(csv.DictReader(cuerpo))
    if list(viejas[0].keys()) != columnas:
        raise SystemExit(f"{path.name}: columnas inesperadas {list(viejas[0].keys())}")
    if clave_pagina:
        viejas = [r for r in viejas if not (r[clave_pagina] and PAGINAS[0] <= int(r[clave_pagina]) <= PAGINAS[1])]
    if familias:
        viejas = [r for r in viejas if r["familia"] not in familias]
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(cabecera_nueva + "\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(columnas)
        w.writerows([r[c] for c in columnas] for r in viejas)
        w.writerows(filas_nuevas)
    return len(viejas), len(filas_nuevas)


COBERTURA = ("Cubre pteridófitos y licófitos (pp. 113–176) y gimnospermas (pp. 179–182), transcritos del escaneo "
             "del libro impreso (data-curacion/transcripciones/catalogo_2008_pteridofitas.txt y "
             "catalogo_2008_gimnospermas.txt, scripts/leer_catalogo_escaneo.py), y dicotiledóneas y "
             "monocotiledóneas (pp. 185–830, PDF).")


def fusionar(E, X):
    A = [e for e in E if not e["pendiente"] or e["estados"]]
    res = {}
    res["autores"] = _reescribir(
        CUR / "catalogo_2008_autores.csv",
        "# Autor y publicación de cada entrada aceptada del Nuevo Catálogo (Hokche et al. 2008), tal como los imprime "
        "el libro (sin corregir), leídos con scripts/leer_catalogo_pdf.py. autor vacío = autónimo o entrada que no sigue "
        "la forma «Nombre Autor, Publicación. Año». pagina = página impresa. " + COBERTURA,
        ["nombre", "autor", "publicacion", "familia", "pagina"],
        sorted({(e["nombre"], e["autor"], e["publicacion"], e["familia"], e["pagina"]) for e in A}))
    filas = set()
    for e in A:
        clase, dudoso = clase_estatus(e["estatus"])
        filas.add((e["nombre"], " ".join(e["nombre"].split()[:2]), e["familia"], e["pagina"], e["estatus"], clase,
                   int(dudoso), e["completa"]))
    res["estatus"] = _reescribir(
        CUR / "catalogo_2008_estatus.csv",
        "# Estatus en Venezuela de cada entrada aceptada del Nuevo Catálogo (Hokche et al. 2008), leído con "
        "scripts/leer_catalogo_pdf.py. frase_estatus = texto literal («Nativa y cultivada», «Introducida y "
        "naturalizada»…); vacía = el libro no imprime estatus (nativa). clase: nativa / introducida / cultivada / "
        "sin_estatus (= nativa) / desconocido (frase sin estatus, no decide). dudoso = 1 si solo hay estatus incierto "
        "(«Naturalizada?», «Posiblemente cultivada»). completa = 0: encabezado de especie con variedades. "
        "pagina = página impresa. " + COBERTURA,
        ["nombre", "binomio", "familia", "pagina", "frase_estatus", "clase", "dudoso", "completa"],
        sorted(filas, key=lambda r: (r[0], r[3])))
    res["endemicas"] = _reescribir(
        CUR / "catalogo_2008_endemicas.csv",
        "# Entradas que el Nuevo Catálogo (Hokche et al. 2008) da como «Endémica», leídas con "
        "scripts/leer_catalogo_pdf.py. pagina = página impresa. " + COBERTURA,
        ["nombre", "familia", "pagina"],
        sorted({(e["nombre"], e["familia"], e["pagina"]) for e in A if e["endemica"]}))
    # géneros: familia de cada género de estas páginas (todas sus entradas son de una sola familia del libro)
    g = defaultdict(Counter)
    for e in A:
        g[e["nombre"].split()[0]][e["familia"]] += 1
    gx = defaultdict(Counter)
    for x in X:
        gx[x["nombre"].split()[0]][x["familia"]] += 1
    path = CUR / "catalogo_2008_generos.csv"
    with open(path, encoding="utf-8", newline="") as f:
        viejas = list(csv.DictReader(l for l in f.read().splitlines() if not l.startswith("#")))
    familias = {e["familia"] for e in A} | {x["familia"] for x in X}
    ya = {r["genero"] for r in viejas if r["familia"] not in familias}
    nuevas = []
    for fuente, base in ((g, "aceptadas"), (gx, "excluidas")):
        for gen, c in sorted(fuente.items()):
            if gen in ya or any(r[0] == gen for r in nuevas):
                continue
            fam, n = c.most_common(1)[0]
            if n / sum(c.values()) >= 0.8:
                nuevas.append((gen, fam, n, sum(c.values()), base))
    res["generos"] = _reescribir(
        path,
        "# Familia de cada género según el Nuevo Catálogo (Hokche et al. 2008), leída con scripts/leer_catalogo_pdf.py "
        "(familia mayoritaria >= 80 % de las entradas; erratas del encabezado normalizadas). " + COBERTURA,
        ["genero", "familia", "entradas_familia", "entradas_genero", "base"], nuevas, clave_pagina=None,
        familias=familias)
    return res


def main():
    E, X, resumen, notas, pendientes = leer()
    filas, errores = controlar(E, resumen)
    for fam, pag, txt, sp, end, infra, est in filas:
        print(f"  {fam:<22} p. {pag:<4} {sp:>4} sp. {end:>3} end. +{infra}  {est[:120]}")
    if errores:
        print("\n".join(errores))
        raise SystemExit(f"{len(errores)} errores de control")
    n_pend = escribir(E, X, notas, pendientes, filas)
    especies = {especie(e["nombre"]) for e in E}
    print(f"entradas: {len(E)} ({sum(e['completa'] for e in E)} completas) | especies: {len(especies)} | "
          f"endémicas (entradas): {sum(e['endemica'] for e in E)} | excluidos: {len(X)} | pendientes: {n_pend}")
    if "--ocr" in sys.argv:
        faltan, npag = cotejar_ocr(E, sys.argv[sys.argv.index("--ocr") + 1])
        print(f"cotejo con el OCR ({npag} páginas): {len(faltan)} entradas sin nombre o altitud en el OCR")
        for f in faltan:
            print("   ", f)
    if "--fusionar" in sys.argv:
        for k, (viejas, nuevas) in fusionar(E, X).items():
            print(f"catalogo_2008_{k}.csv: {viejas} filas del PDF + {nuevas} del escaneo")


if __name__ == "__main__":
    main()
