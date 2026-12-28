# -*- coding: utf-8 -*-
"""
estados_flora_llanos.py
=======================
Estados llaneros de cada taxón del catálogo sistemático de
  Duno de Stefano, R., G. Aymard & O. Huber (eds.). 2007. Catálogo anotado e ilustrado de la
  flora vascular de los Llanos de Venezuela. FUDENA, Fundación Empresas Polar, FIBV, Caracas.

Formato de cada entrada (Notas explicativas, p. 189):
  1a. nombre y autor — nombre vernáculo [lámina]     1b. sinónimos
  2.  hábito, ecología
  3.  distribución geográfica EN LOS LLANOS (por estado): los ocho estados «llaneros» en orden
      alfabético (Anzoátegui, Apure, Barinas, Cojedes, Guárico, Monagas, Portuguesa y Táchira, por su
      porción llanera, «San Camilo»), con al menos un ejemplar por especie;
  4.  distribución en el resto de Venezuela (ecorregión y estados): NO se toma;
  5-6. notas.
En el PDF cada campo es un párrafo con sangría francesa: el nombre empieza en el margen de la
columna, cada campo a +7 pt y las líneas siguientes a +21 pt. Aquí se lee esa maqueta (el texto
corrido mezclaba entradas en los saltos de página y en las láminas).

El campo 3 es el primer párrafo que empieza por un estado y que, o empieza por un estado llanero,
o cita un ejemplar (cifra entre paréntesis). Se toma hasta el primer punto fuera de paréntesis.
Reglas:
  - los estados que la obra da como «probablemente» o «posiblemente» no se asignan (se anotan);
  - erratas de nombre de estado del libro («Portguesa», «Anzóategui», «Apures») se leen como el
    estado y se anotan;
  - un estado no llanero en el campo 3 (Aragua, Carabobo, Mérida…) se toma tal como lo imprime la
    obra y se anota;
  - «Sembrada en todos los estados llaneros» (cultivada) no es presencia: sin estado, anotado;
  - un taxón sin campo 3 (especie con variedades, que llevan los estados) queda sin estado.
Todo párrafo que no se reduce a estados y separadores se detiene: hay que revisarlo en el PDF.

Uso:
  python scripts/estados_flora_llanos.py        # escribe data-curacion/flora_llanos_estados.csv
"""
from __future__ import annotations

import csv
import re
import sys
import unicodedata
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extraer_listas_regionales as X  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
AUDITORIA = ROOT / "data-curacion" / "flora_llanos_estados.csv"
ID_OBRA = "flora_llanos_duno_2007"

LLANEROS = {"Anzoátegui": "AN", "Apure": "AP", "Barinas": "BA", "Cojedes": "CO", "Guárico": "GU",
            "Monagas": "MO", "Portuguesa": "PO", "Táchira": "TA"}
ESTADOS = {**LLANEROS,
           "Amazonas": "AM", "Aragua": "AR", "Bolívar": "BO", "Carabobo": "CA", "Delta Amacuro": "DA",
           "Distrito Federal": "DF", "Falcón": "FA", "Lara": "LA", "Mérida": "ME", "Miranda": "MI",
           "Nueva Esparta": "NE", "Sucre": "SU", "Trujillo": "TR", "Yaracuy": "YA", "Zulia": "ZU"}
# erratas del libro en el nombre de un estado, vistas en el PDF (página en la auditoría)
ERRATAS = {"Portguesa": "Portuguesa", "Potuguesa": "Portuguesa", "Anzóategui": "Anzoátegui",
           "Apures": "Apure"}
_NOMBRES = sorted(list(ESTADOS) + list(ERRATAS), key=len, reverse=True)
RE_EST = re.compile(r"(?<![\wáéíóú])(" + "|".join(map(re.escape, _NOMBRES)) + r")(?![\wáéíóú])")
DUDA = re.compile(r"\b(probablemente|posiblemente|quizás)\b", re.I)
SEMBRADA = re.compile(r"^Sembrada en todos los estados llaneros", re.I)


def _nfc(t: str) -> str:
    return unicodedata.normalize("NFKC", t)


def _nombre(n: str) -> str:
    """Nombre como lo escribe extraer_listas_regionales.normalizar (sin diacríticos)."""
    n = "".join(c for c in unicodedata.normalize("NFKD", n) if not unicodedata.combining(c))
    m = re.match(r"([A-Z][a-z]+ (?:x )?[a-z][a-z\-]+)", n)
    if not m:
        return n.strip()
    # rango infraespecífico, también tras un autor en negrita («Sauvagesia erecta L. subsp. erecta»,
    # p. 608); «fma.» = forma («Fimbristylis dichotoma fma. annua», p. 255)
    r = re.search(r"\s(var|subsp|ssp|fma|f)\.\s+([a-z][a-z\-]+)", n[m.end():])
    if r and r.group(2) != "ex":
        rango = {"fma": "f", "ssp": "subsp"}.get(r.group(1), r.group(1))
        return f"{m.group(1)} {rango}. {r.group(2)}"
    return m.group(1)


def entradas():
    """[(nombre, página impresa, [párrafos])] en el orden del libro, leídos por la maqueta."""
    cfg = X.OBRAS[ID_OBRA]
    out, vistos, leidas = [], set(), set()
    act = None        # entrada abierta: sigue en la columna o en la página siguiente
    for parte in cfg["partes"]:
        f = next(d / parte for d in X.PDF_DIRS if (d / parte).exists())
        doc = pymupdf.open(f)
        impresa = next(int(s["text"]) for b in doc[0].get_text("dict")["blocks"] for l in b.get("lines", [])
                       for s in l["spans"] if cfg["fuente_pagina"] in s["font"] and s["text"].strip().isdigit())
        for pn, page in enumerate(doc):
            # las partes repiten la página de unión (magnoliopsida a y b, p. 387): se lee una vez
            if pn + impresa in leidas:
                continue
            leidas.add(pn + impresa)
            lineas = []
            for b in page.get_text("dict")["blocks"]:
                for l in b.get("lines", []):
                    sp = [s for s in l["spans"] if s["text"].strip()]
                    # cuerpo de las entradas: Palatino de 10 pt (cabeceras, láminas y bibliografía, no)
                    if not sp or round(sp[0]["size"]) != 10 or not sp[0]["font"].startswith("Palatino"):
                        continue
                    X.decodificar(l["spans"])   # helechos: texto cifrado en la fuente del PDF
                    lineas.append((l["bbox"][0], l["bbox"][1], l["spans"]))
            # pie de una lámina en 10 pt («Lámina 21» / «CYPERACEAE (cont.): a = …; b = …»), arriba,
            # en medio o abajo de la página: la línea «Lámina N», las de la leyenda («x = Nombre») y,
            # pegadas debajo (≤ 14 pt), las que no caen en una sangría de las entradas
            def es_pie(t):
                return bool(re.match(r"\s*Lámina \d", t) or re.search(r"(?:^|[;:.]\s*)[a-iA-I]\s?=\s?[A-Z]", t))
            xs0 = {round(x) for x, _, _ in lineas}
            m1, m2 = (57, 306) if xs0 & {56, 57, 58, 305, 306, 307} else (71, 320)
            def sangria(x):
                d = x - (m2 if x > 290 else m1)
                return any(abs(d - k) <= 2 for k in (0, 7, 10, 21))
            fuera, ult = set(), []
            for i, (x, y, sp) in sorted(enumerate(lineas), key=lambda t: t[1][1]):
                if es_pie("".join(s["text"] for s in sp)) or any(0 < y - y0 <= 14 for y0 in ult) and not sangria(x):
                    fuera.add(i)
                    ult.append(y)
            lineas = [t for i, t in enumerate(lineas) if i not in fuera]
            # dos maquetas: margen de columna en 71/320 pt o en 57/306 pt
            xs = {round(x) for x, _, _ in lineas}
            ancha = bool(xs & {56, 57, 58, 305, 306, 307})
            for x, _, spans in sorted(lineas, key=lambda t: (t[0] > 290, t[1])):
                margen = (306 if x > 290 else 57) if ancha else (320 if x > 290 else 71)
                d = round(x - margen)
                txt = _nfc("".join(s["text"] for s in spans))
                sp = [s for s in spans if s["text"].strip()]
                negrita = "Bold" in sp[0]["font"]
                if out and out[-1][0].endswith("-") and 19 <= d <= 23 and negrita:
                    out[-1][0] = out[-1][0][:-1] + txt.strip().split()[0]   # epíteto partido
                    continue
                # nombre: en el margen (especie) o a +7 pt (variedad, subespecie), en negrita
                # (a +10 pt en una variedad larga: «Agonandra brasiliensis subsp. racemigera», p. 613)
                if (abs(d) <= 2 or 5 <= d <= 11) and negrita and not re.fullmatch(r"\s*[a-z]\s*", sp[0]["text"]):
                    nm = ""
                    for k, s in enumerate(spans):
                        sig = spans[k + 1] if k + 1 < len(spans) else None
                        if ("Bold" in s["font"] or not s["text"].strip()
                                or (re.fullmatch(r"\s*(?:(?:var|subsp|fma|f)\.|x|×)\s*", s["text"]) and sig and "Bold" in sig["font"])):
                            nm += s["text"]
                        else:
                            break
                    nm = re.sub(r"\s+", " ", _nfc(nm)).strip()
                    if d > 3 and not re.search(r" (var|subsp|fma|f)\. ", nm):
                        # epíteto infraespecífico en redonda («Echinodorus subalatus subsp. subalatus»)
                        if re.search(r"\s(?:var|subsp|fma|f)\.\s+[a-z]", txt):
                            nm = txt.strip()   # _nombre toma el rango tras el autor («L. subsp. erecta»)
                    act = [nm, pn + impresa, [], txt.strip(), True]
                    out.append(act)
                    continue
                # cabecera partida en varias líneas: autor, «— nombres vernáculos» (en cursiva, a
                # veces alineados a la derecha) y «[Lám. N-x]» (p. ej. Crateva tapia, p. 428)
                if act and act[4]:
                    no_cursiva = "".join(s["text"] for s in sp if "Italic" not in s["font"])
                    solo_nombres = not re.sub(r"[\s,;.—–-]|\[Lám\.[^\]]*\]", "", no_cursiva)
                    cab = act[3]
                    if (("—" in txt and not act[2]) or re.match(r"\s*\[Lám", txt)
                            or ("—" in cab and (cab.endswith((",", "—", "-")) or re.search(r"\b(de|del)$", cab) or solo_nombres))
                            or not any(abs(d - k) <= 2 for k in (0, 7, 10, 21))):
                        if re.search(r"[a-záéíóúñ]-$", cab) and re.match(r"\s*[a-záéíóúñ]", txt):
                            act[3] = cab[:-1] + txt.strip()
                        else:
                            act[3] = cab + " " + txt.strip()
                        continue
                    act[4] = False
                # un campo en redonda en el margen, sin sangría («Erythroxylum williamsii», p. 463)
                if act and abs(d) <= 2 and not negrita:
                    act[2].append(txt.strip())
                elif act and 5 <= d <= 9 and act[2] and act[2][-1].count("(") > act[2][-1].count(")"):
                    # paréntesis abierto: la línea sigue el párrafo aunque la maqueta la sangre a +7 pt
                    # («Apure (PNCC:» / «G. Davidse y A. González 14602, MO, VEN)…», p. 281)
                    act[2][-1] = act[2][-1].rstrip() + " " + txt.strip()
                elif act and 5 <= d <= 9:
                    act[2].append(txt.strip())
                elif act and 19 <= d <= 23 and act[2]:
                    prev = act[2][-1]
                    if re.search(r"[a-záéíóúñ]-\s*$", prev) and re.match(r"\s*[a-záéíóúñ]", txt):
                        act[2][-1] = prev.rstrip()[:-1] + txt.strip()   # palabra partida con guion
                    else:
                        act[2][-1] = prev.rstrip() + " " + txt.strip()
    # las partes repiten la página de unión (magnoliopsida a y b, p. 387): una vez cada entrada
    res = []
    for nm, pag, pars, cab, _ in out:
        k = (_nombre(nm), pag)
        if k not in vistos:
            vistos.add(k)
            res.append((_nombre(nm), pag, pars, nombres_comunes(cab)))
    return res


def nombres_comunes(cab: str) -> list[str]:
    """Nombres vernáculos de la cabecera: lo que sigue a la raya «—», sin «[Lám. N-x]», separados
    por comas, tal como se imprimen (p. 189: en orden alfabético)."""
    if "—" not in cab:
        return []
    t = re.sub(r"\[Lám\.[^\]]*\]", "", cab.split("—", 1)[1])
    t = re.sub(r"\s+", " ", t).strip(" .;")
    return [n.strip() for n in t.split(",") if n.strip()]


def _sin_parentesis(s: str) -> str:
    prev = None
    while prev != s:
        prev, s = s, re.sub(r"\([^()]*\)", "", s)
    return re.sub(r"\([^()]*$", "", s)      # paréntesis sin cerrar al final («PORT.»)


def _primera_frase(p: str) -> str:
    prof = 0
    for i, c in enumerate(p):
        prof += (c == "(") - (c == ")")
        if c == "." and prof <= 0 and (i + 1 == len(p) or p[i + 1] == " "):
            return p[:i]
    return p


# Estados que la obra da solo por ejemplares que una obra posterior identifica como otra especie: se retiran,
# con nota en la ficha. {taxón impreso: (estados, motivo)}. Decisión del autor, 2026-12-15.
REIDENTIFICADAS = {
    "Schoenobiblus daphnoides": ({"BA"}, "la obra la cita en Barinas por los ejemplares van der Werff & Ortíz 5820 y "
                                 "5828, que Aymard (2017, p. 293) reidentifica como Schoenobiblus crassisepala: "
                                 "no se cuenta en Barinas por esta obra"),
    "Galeandra macroplectra": ({"AP"}, "la obra la cita en Apure por el ejemplar Davidse & González 15706a, que Aymard "
        "(2017, p. 95) reidentifica como Galeandra blattiodora: no se cuenta en Apure por esta obra"),
    "Micrandra siphonioides": ({"AP"}, "la obra la cita en Apure por el ejemplar Davidse & González 14242, que Aymard "
        "(2017, p. 168) reidentifica como Micrandra rossiana: no se cuenta en Apure por esta obra"),
    "Gaya gaudichaudiana": ({"GU"}, "la obra la cita en Guárico por el ejemplar Lasser 10349, que Aymard "
        "(2017, p. 234) reidentifica como Gaya domingensis: no se cuenta en Guárico por esta obra"),
    "Lacunaria jenmanii": ({"AP"}, "la obra la cita en Apure por el ejemplar Steyermark et al. 101366, que Aymard "
        "(2017, p. 253) reidentifica como Lacunaria crenata: no se cuenta en Apure por esta obra"),
}


# Parques nacionales y reservas forestales que la obra abrevia junto a los ejemplares («Apure (PNCC: …)»), con el
# estado en que los sitúa (Notas explicativas, p. 189; siglas, p. 195): {sigla: (lugar de lugares_obras.csv, estado, nombre)}
SIGLAS = {
    "PNCC": ("cinaruco_capanaparo", "AP", "Parque Nacional Cinaruco-Capanaparo"),
    "PNAG": ("aguaro_guariquito", "GU", "Parque Nacional Aguaro-Guariquito"),
    "RFC": ("caparo", "BA", "Reserva Forestal Caparo"),
    "RFSC": ("san_camilo", "AP", "Reserva Forestal San Camilo"),
    "RFT": ("ticoporo", "BA", "Reserva Forestal Ticoporo"),
    "RFG": ("guarapiche", "MO", "Reserva Forestal Guarapiche"),
}
RE_SIGLA = re.compile(r"\b(?:PN|RF)[A-Z]{1,2}\b")
LUGAR_GENERAL = "llanos"   # toda entrada con estado llanero: el área de estudio de la obra


def leer_siglas(frase: str):
    """([siglas], [siglas que no cuadran]): cada sigla va en el paréntesis de un estado. Si el estado impreso no es el
    de la sigla («Guárico (PNCC: …)», p. 553) o la obra no la define (PNG, PNSC), no se usa: no se sabe cuál es la errata."""
    frase = re.sub(r"(?<=[a-záéíóú])-(?=[a-záéíóú])", "", frase)
    marcas = sorted([(m.start(), "e", m.group(1)) for m in RE_EST.finditer(frase)]
                    + [(m.start(), "s", m.group(0)) for m in RE_SIGLA.finditer(frase)])
    si, no, estado = [], [], None
    for i, tipo, x in marcas:
        if tipo == "e":
            if frase[:i].count("(") <= frase[:i].count(")"):   # no el «Barinas» de una localidad entre paréntesis
                estado = x
        elif x in SIGLAS and estado and SIGLAS[x][1] == ESTADOS[ERRATAS.get(estado, estado)]:
            if x not in si:
                si.append(x)
        else:
            no.append(f"{estado} ({x})")
    return si, no


def lugares_por_taxon(res: dict) -> dict:
    """{taxón: ([lugares], nota)} de lo que da estados_por_taxon(); un lugar solo cuenta si la obra conserva su estado."""
    out, n_no = {}, 0
    for nm, (ests, _, _, p, _) in res.items():
        if not ests:
            out[nm] = ([], "")
            continue
        si, no = leer_siglas(campo3([p])[1] or "")
        si = [s for s in si if SIGLAS[s][1] in ests]
        nota = []
        if no:
            n_no += len(no)
            nota.append("sigla de área protegida que no es de ese estado o que la obra no define, no se usa: "
                        + ", ".join(no))
        out[nm] = ([LUGAR_GENERAL] + [SIGLAS[s][0] for s in si], "; ".join(nota))
    print(f"  lugares: {sum(len(l) > 1 for l, _ in out.values())} taxones en un parque o reserva; {n_no} siglas sin usar")
    return out


def campo3(pars: list[str]):
    """(párrafo impreso, frase del campo 3) o (None, None)."""
    for p in pars:
        if SEMBRADA.match(p):
            return p, None
        # el campo 3 puede ir pegado al de ecología en el mismo párrafo («…bancos de ríos. Apure (…)»)
        trozos = [p] + [p[m.end():] for m in re.finditer(r"\.\s+(?=[A-Z])", p)]
        for t in trozos:
            m = RE_EST.match(t)
            if not m:
                continue
            nombre = ERRATAS.get(m.group(1), m.group(1))
            frase = _primera_frase(t)
            if nombre in LLANEROS or re.search(r"\(.*\d", frase):
                return p, frase
    return None, None


def leer_estados(frase: str):
    """(estados, dudosos, erratas, no llaneros, resto sin reconocer)."""
    # guion de composición que el PDF conserva en medio de la línea («Portu-guesa», pp. 432, 490, 499)
    frase = re.sub(r"(?<=[a-záéíóú])-(?=[a-záéíóú])", "", frase)
    duda = DUDA.search(frase)
    firme, dudosa = (frase[:duda.start()], frase[duda.start():]) if duda else (frase, "")
    def nombres(t):
        return [m.group(1) for m in RE_EST.finditer(t)]
    limpio = _sin_parentesis(firme)
    resto = RE_EST.sub("", limpio)
    resto = re.sub(r"[,;.:]|\by\b|\be\b|\ben\b|\s", "", resto)
    ests, erratas, fuera = [], [], []
    for n in nombres(limpio):
        if n in ERRATAS:
            erratas.append(n)
            n = ERRATAS[n]
        if n not in LLANEROS:
            fuera.append(n)
        if ESTADOS[n] not in ests:
            ests.append(ESTADOS[n])
    dud = [ESTADOS[ERRATAS.get(n, n)] for n in nombres(_sin_parentesis(dudosa))]
    if re.search(r"todos los estados llaneros", dudosa):
        dud = ["todos los estados llaneros"]
    return ests, dud, erratas, fuera, resto


def estados_por_taxon():
    """{nombre: (estados, nota, página, párrafo impreso, nombres comunes)}; se detiene ante un campo 3
    sin leer."""
    res, malos = {}, []
    ents = entradas()
    con_infra = {" ".join(nm.split()[:2]) for nm, _, _, _ in ents if len(nm.split()) > 2}
    for nm, pag, pars, vern in ents:
        p, frase = campo3(pars)
        nota = []
        if p is None:
            ests = []
            nota.append("sin estado propio en la obra (los estados van en sus variedades, subespecies o formas)"
                        if nm in con_infra else "la obra no da estado llanero para este taxón")
        elif frase is None:
            ests = []
            nota.append("la obra la da sembrada en todos los estados llaneros (cultivada): sin estado")
        else:
            ests, dud, erratas, fuera, resto = leer_estados(frase)
            if resto or not ests:
                malos.append(f"{nm} (p. {pag}): «{frase}»")
                continue
            if dud:
                nota.append("la obra la da como probable en " + ", ".join(dud) + ": no se asigna")
            if erratas:
                nota.append("errata del libro en el estado: " + ", ".join(f"«{e}» = {ERRATAS[e]}" for e in erratas))
            if fuera:
                nota.append("estado no llanero en la distribución en los Llanos, tal como lo imprime la obra: "
                            + ", ".join(fuera))
        if nm in REIDENTIFICADAS:
            quita, motivo = REIDENTIFICADAS[nm]
            if not quita <= set(ests):
                raise SystemExit(f"REIDENTIFICADAS: {nm} no tiene {quita} en la obra ({ests})")
            ests = [e for e in ests if e not in quita]
            nota.append(motivo)
        res[nm] = (ests, "; ".join(nota), pag, p or "", vern)
    if malos:
        raise SystemExit("Campo 3 sin leer (revisar en el PDF):\n  " + "\n  ".join(malos))
    return res


def main():
    res = estados_por_taxon()
    lug = lugares_por_taxon(res)
    AUDITORIA.parent.mkdir(parents=True, exist_ok=True)
    with AUDITORIA.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        # nombres_comunes: los de la cabecera, tras la raya («— Cuaima, Maraca, Cascabel»), separados
        # por «; » (p. 189: nombres usados en los Llanos o, en su defecto, los de la Flora of the
        # Venezuelan Guayana); los lee el paso «nombres» de build_explorador_data.py
        w.writerow(["taxon", "pagina", "estados", "nota", "nombres_comunes", "lugares", "parrafo_impreso"])
        for nm, (ests, nota, pag, p, vern) in res.items():
            w.writerow([nm, pag, " ".join(ests), "; ".join(x for x in (nota, lug[nm][1]) if x), "; ".join(vern),
                        " ".join(x for x in lug[nm][0] if x != LUGAR_GENERAL), p])
    con = sum(1 for v in res.values() if v[0])
    nv = sum(1 for v in res.values() if v[4])
    print(f"{len(res)} taxones; {con} con estado llanero; {nv} con nombres comunes; escrito {AUDITORIA.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
