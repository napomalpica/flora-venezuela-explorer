"""Extrae del texto del Nuevo Catálogo (PDF) la distribución estatal de cada entrada.

Salida: {nombre: {"orden", "estados", "dudosos", "dc", "pagina", "texto"}}
 - "dudosos": siglas marcadas con "?" en el Catálogo (p. ej. "FA?").
 - "dc": la entrada usa la sigla "DC" (variante/errata del Catálogo para DF).
 - "pagina": página impresa del Catálogo donde EMPIEZA la entrada. Se deduce de las
   cabeceras de página del texto extraído (línea con el número de página, tras
   "Nuevo Catálogo de la Flora Vascular de Venezuela | 2008 |" o "Hokche, Berry & Huber"):
   el texto que sigue a ese número pertenece a esa página. El texto anterior a la primera
   cabecera pertenece a la página anterior a ella.
 - "texto": transcripción literal de la entrada (sin cabeceras), para auditoría.
"""
import re
import sys
import json

CODES = set("AM AN AP AR BA BO CA CO DA DE DF FA GU LA ME MI MO NE PO SU TA TR YA ZU DC".split())
TOK = re.compile(r"^([A-Z]{2})(\?)?[,;]?$")
HEADER = re.compile(r"Nuevo Cat[aá]logo de la Flora Vascular de Venezuela\s*\|\s*2008\s*\||Hokche, Berry & Huber")
PAGE_NUM = re.compile(r"^\s*(\d{2,3})\s*$")
BINOM = re.compile(r"^([A-Z][a-zë\-]+)\s+(?:×\s*)?([a-zë\-]+)(?:\s+(var\.|subsp\.|f\.)\s+([a-zë\-]+))?")


def is_code_tok(t):
    m = TOK.match(t)
    return bool(m and m.group(1) in CODES)


def page_noise(s):
    return (not s) or HEADER.search(s) or s.isdigit() or (s.isupper() and len(s.split()) == 1 and len(s) > 3)


def page_index(lines):
    """Número de página impresa para cada línea del texto extraído."""
    marks = [(i, int(m.group(1))) for i, ln in enumerate(lines)
             if (m := PAGE_NUM.match(ln)) and i and HEADER.search(lines[i - 1])]
    pages = [None] * len(lines)
    if not marks:
        return pages
    cur, k = marks[0][1] - 1, 0
    for i in range(len(lines)):
        # La línea de cabecera previa al número ya pertenece a la página nueva
        while k < len(marks) and i >= marks[k][0] - 1:
            cur = marks[k][1]
            k += 1
        pages[i] = cur
    return pages


def parse(path):
    lines = open(path, encoding="utf-8").read().split("\n")
    pages = page_index(lines)
    out, order = {}, 0
    cur, codes, in_codes, start, buf = None, [], False, None, []

    def flush():
        nonlocal codes, order, buf
        if cur and codes:
            est, dud, dc = set(), set(), False
            for t in codes:
                m = TOK.match(t)
                c = m.group(1)
                if c == "DC":
                    dc, c = True, "DF"
                (dud if m.group(2) else est).add(c)
            if cur not in out:
                out[cur] = {"orden": order, "estados": sorted(est), "dudosos": sorted(dud - est),
                            "dc": dc, "pagina": pages[start] if start is not None else None,
                            "texto": re.sub(r"\s+", " ", re.sub(r"\x02\s*", "", " ".join(buf))).strip()}
                order += 1
        codes, buf = [], []

    for i, ln in enumerate(lines):
        raw = ln.strip()
        # Anotaciones finales de Orchidaceae (" - A", " - A B", " - C") y forma "cultivada en XX"
        s = re.sub(r"\s+-\s+[A-C](?:\s+[A-C])*\s*$", "", raw)
        s = re.sub(r"\bcultivad[ao]s? en\s+", "m ", s)
        # Cabeceras/pies de página: se ignoran SIN cerrar la entrada en curso
        if HEADER.search(s):
            s = HEADER.split(s)[0].strip()
            raw = HEADER.split(raw)[0].strip()
            if not s:
                continue
        if page_noise(s) and not is_code_tok(s):
            continue
        toks = s.split()
        all_codes = bool(toks) and all(is_code_tok(t) for t in toks)
        if in_codes and all_codes:
            codes += toks
            buf.append(raw)
            continue
        if in_codes:
            flush()
            cur, in_codes = None, False
        m = BINOM.match(s)
        if cur is None and m and " = " not in s:
            cur = " ".join(x for x in m.groups() if x)
            start, buf = i, []
        if cur:
            buf.append(raw)
            mm = re.search(r"(?:(?:^|\s|\d)m|\.|\?)\s+((?:[A-Z]{2}\??\s*)+)$", s)
            if mm and all(is_code_tok(t) for t in mm.group(1).split()):
                codes += mm.group(1).split()
                in_codes = True
            elif all_codes:
                codes += toks
                in_codes = True
    flush()
    return out


if __name__ == "__main__":
    res = parse(sys.argv[1])
    json.dump(res, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
    print("entradas con estados:", len(res),
          "| con estados dudosos (?):", sum(1 for v in res.values() if v["dudosos"]),
          "| con sigla DC:", sum(1 for v in res.values() if v["dc"]))
