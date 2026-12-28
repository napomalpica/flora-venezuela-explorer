"""Nombres comunes de Pittier (1939), *Suplemento a las plantas usuales de Venezuela*.

Lee la capa de texto del escaneo (local, no publicado) y escribe `data-curacion/pittier_1939_nombres.csv`,
con las mismas columnas que el *Manual* de 1926 más `parte` y `entrada_1926`:

- `arboles` (pp. 29-60): lista de árboles por familias; nombre científico a la izquierda («"» repite el género)
  y nombres comunes a la derecha, en la misma línea;
- `nombres` (pp. 61-114): «Adiciones a los nombres vernaculares», entradas nuevas con su binomio y su «Sin.:»;
- `adicion` (pp. 61-114): «Aguacate.—Pl. us. Ven. 96. Sin.: Curo (Mérida)»: el nombre se añade a las plantas que el
  *Manual* de 1926 da en esa entrada (pittier_1926_nombres.csv); solo se escriben los sinónimos nuevos.

El binomio se compara sin espacios con los de la WCVP, porque la lectura óptica parte las palabras. Si no es
idéntico, se propone el más parecido del género (`metodo` = grafia), que solo se usa con `decision` = aceptar.
Las erratas de lectura vistas en la imagen: `data-curacion/pittier_1939_erratas_ocr.csv`. No da presencia por estado.

Uso: python scripts/extraer_suplemento_pittier.py
"""
import csv
import io
import os
import re
import sys
import zipfile
from collections import Counter, defaultdict
from difflib import SequenceMatcher, get_close_matches
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_web_data as bwd  # noqa: E402
from extraer_nombres_pittier import CAMPOS, plano, sigue_sin, solo_nombres  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CUR = ROOT / "data-curacion"
PDF = ROOT / "data-fuentes" / "biblioteca_referencia" / "pittier_1939_suplemento" / "pittier_1939_suplemento.pdf"
OUT, ERRATAS = CUR / "pittier_1939_nombres.csv", CUR / "pittier_1939_erratas_ocr.csv"
DESFASE = 9            # página del PDF = impresa + 9
ARBOLES, NOMBRES = range(29, 61), range(61, 115)
RE_ADD = re.compile(r"^\*?\s*(.{2,45}?)\s*\.?\s*[—–-]+\s*¡?P\s?[l1I]\.?\s*[a-z]{1,3}\.?\s*Ven\.?,?\s*([\dIO]+)")
RE_VEASE = re.compile(r"^\*?\s*(.{2,60}?)\s*\.?\s*[—–-]+\s*V[ée]a\s?se\s+(.+?)\.?\s*$")
RE_FAM = re.compile(r"(?:[aáä&]c[eé][aá]s|[aá]ce[ae]e?|aceao|Palmas|Labiadas|Compuestas|Gram[ií]neas|Leguminosas|Rubi[aá]ceas|íneas|ineas|íferas|iferas)\.?\s*$")
ERR = list(csv.DictReader(open(ERRATAS, encoding="utf-8"))) if ERRATAS.exists() else []
USADAS = set()
junta = lambda t: re.sub(r"[^a-z]", "", plano(t).lower())  # noqa: E731


def lineas(pagina):
    """[(y, x, texto)] de una página, sin los espacios estrechos que la lectura óptica mete dentro de las palabras."""
    out = []
    for b in pagina.get_text("rawdict")["blocks"]:
        for l in b.get("lines", []):
            t = ""
            for s in l["spans"]:
                for c in s["chars"]:
                    if c["c"] == " " and c["bbox"][2] - c["bbox"][0] < 0.215 * s["size"]:
                        continue
                    t += c["c"]
            t = re.sub(r"\bM (?=[a-záéíóú]{4})", "M", re.sub(r"\s+", " ", t)).strip()      # «M érida»
            for k, e in enumerate(ERR):
                if int(e["pagina"]) + DESFASE - 1 == pagina.number and e["leido"] in t:
                    t = t.replace(e["leido"], e["correcto"]).strip()
                    USADAS.add(k)
            if t:
                out.append((l["bbox"][1], l["bbox"][0], t))
    return sorted(out)


def renglones(pagina):
    """Une en un renglón los trozos a la misma altura."""
    R = []
    for y, x, t in lineas(pagina):
        if R and abs(R[-1][0] - y) < 4:
            R[-1][1].append((x, t))
        else:
            R.append([y, [(x, t)]])
    return [(y, sorted(p)) for y, p in R]


def une(partes):
    """Une renglones y las palabras partidas con guion."""
    t = ""
    for p in partes:
        t = re.sub(r"[\xad-]\s*$", "", t) + p if re.search(r"[a-záéíóúñü][\xad-]\s*$", t) and re.match(r"[a-záéíóúñü]", p) else f"{t} {p}".strip()
    return t


LUGAR = r"(?:Anzo[aá]tegui|Aragua|Barinas|Bol[ií]var|Carabobo|Caracas|Cojedes|El Tocuyo|Falc[oó]n|Gu[aá]rico|Lara|M[eé]rida|Miranda|Monagas|Portuguesa|Sucre|Tabay|T[aá]chira|Trujillo|Yaracuy|Zulia|Zamora|D\. F)"


COMENTARIO = r"(?:el primero|en |seg[uú]n |alusi[oó]n|nombre que|dadas |sin duda)"


def lugares(t):
    """Separa los sinónimos; un lugar tras una coma («Salvia, Mérida (Gehriger)») es la región del nombre anterior."""
    out = []
    for x in re.split(r"[;,](?![^(]*\))", t):
        x = x.strip(" .")
        if out and re.match(LUGAR + r"\b", x):
            out[-1] += f" ({re.match(LUGAR, x)[0]})" if "(" not in out[-1] else ""
        elif x and not re.match(COMENTARIO, x):
            out.append(x)
    return "; ".join(out)


class Nombres:
    """Binomios de la WCVP sin espacios, para leer los que la lectura óptica parte."""

    def __init__(self):
        self.ruta = next(p for p in bwd.CANDIDATOS_WCVP if os.path.exists(p))
        self.bin, self.gen = {}, defaultdict(set)
        with zipfile.ZipFile(self.ruta) as z, z.open(next(n for n in z.namelist() if "names" in n)) as f:
            for r in csv.DictReader(io.TextIOWrapper(f, "utf-8-sig"), delimiter="|", quoting=csv.QUOTE_NONE):
                if r["taxon_rank"] == "Species" and "×" not in r["taxon_name"]:
                    self.bin[junta(r["taxon_name"])] = r["taxon_name"]
                    self.gen[junta(r["genus"])].add(r["taxon_name"])

    def lee(self, linea):
        """(binomio, resto, metodo) de una línea que empieza por un nombre científico."""
        s = re.sub(r"^[*\s•]+", "", linea)
        pos = [i for i, c in enumerate(s) if c.isalpha()]
        for n in range(min(48, len(pos)), 6, -1):
            sig = s[pos[n - 1] + 1:].lstrip()
            if sig[:1].islower():
                continue
            k = junta(s[:pos[n - 1] + 1])
            if k in self.bin:
                return self.bin[k], sig, "exacto"
        g0 = re.match(r"[A-Z][a-z]{4,}", s)
        if g0 and junta(g0[0]) not in self.gen:            # género con otra grafía («Guajacum», «Zizyphus»)
            m = re.match(r"\s+(\w[a-zà-ÿ-]+)", s[g0.end():])
            op = []
            for g in get_close_matches(junta(g0[0]), list(self.gen), 6, 0.78) if m else []:
                c = {junta(x.split(" ", 1)[1]): x for x in self.gen[g]}
                op += [(SequenceMatcher(None, junta(g0[0] + m[1]), g + v).ratio(), c[v]) for v in get_close_matches(junta(m[1]), sorted(c), 1, 0.85)]
            if op:
                return max(op)[1], s[g0.end() + m.end():].strip(), "grafia"
        for n in range(min(24, len(pos)), 3, -1):          # género reconocido y epíteto mal leído
            g = junta(s[:pos[n - 1] + 1])
            if g in self.gen and s[:1].isupper():
                m = re.match(r"\s*(\w[a-zà-ÿ ]*[a-zà-ÿ])", s[pos[n - 1] + 1:])
                if not m or m[1].split()[0] in ("sp", "spp", "ex"):
                    return None
                ep = junta(m[1])
                c = {junta(x.split(" ", 1)[1]): x for x in self.gen[g]}
                v = get_close_matches(ep, sorted(c), 1, 0.8)
                resto = s[pos[n - 1] + 1 + m.end():].strip()
                gen = next(iter(self.gen[g])).split()[0]
                return (c[v[0]], resto, "grafia") if v else (f"{gen} {ep}", resto, "sin_cruce")
        return None


def lee_arboles(doc, N):
    filas, genero, fam, repite = [], "", "", ""
    for pag in ARBOLES:
        izq, der = [], []
        R = [(y, p) for y, p in renglones(doc[pag + DESFASE - 1]) if y > 60 and (pag > 29 or y < 520)]
        corte = 215
        margen = min(p[0][0] for _, p in R)
        for y, partes in R:
            a = " ".join(t for x, t in partes if x < corte)
            b = " ".join(t for x, t in partes if x >= corte)
            if a:
                x0 = next((x for x, t in partes if x < corte and re.search(r"[A-Za-zÀ-ÿ]{3}", t)), partes[0][0])
                izq.append([y, x0, a, []])
            if b:
                if a:
                    izq[-1][3].append(b)
                    der = izq[-1][3]
                elif der:
                    der.append(b)
        for y, x, a, b in izq:
            t = re.sub(r"^[*\s•]+", "", a)
            if RE_FAM.search(t) and " " not in t.strip():
                fam = t.strip(" .")
                continue
            ditto = re.match(r"^[^A-Za-z(]*(?:[“”\"„,.'’*\d]+\s*)+", t)
            sangrado = ditto or x > margen + 24 or t[:1].islower()
            r = None if sangrado else N.lee(t)
            if r:
                genero = r[0].split()[0]
            elif not sangrado:
                genero = ""              # género sin reconocer: las líneas siguientes no heredan el anterior
            elif genero:
                r = N.lee(f"{genero} {t[ditto.end():] if ditto else t}")
            if b:
                nn = [x.strip(" .•♦*") for x in re.split(r"[,;]", re.sub(r"- • ", "-", une(b))) if x.strip(" .•♦*")]
                m = re.match(r"^[“”\"n]\s+(.+)", nn[0]) if nn else None      # «“ caraota»: repite «Guamo»
                if nn and re.fullmatch(r"[“”\"\s]+", nn[0]):                    # comillas solas: repiten el nombre entero
                    nn[0] = repite
                elif m:
                    nn[0] = f"{repite} {m[1]}"
                elif nn and repite and nn[0][0].islower():      # comillas que la lectura óptica perdió
                    nn[0] = f"{repite} {nn[0]}"
                if nn:
                    repite = nn[0].split()[0]
                    nn = [re.sub(rf"^{re.escape(repite[0].lower())}\. ", repite + " ", x) for x in nn]   # «g. bejuco»
                filas.append(dict(parte="arboles", pagina=pag, familia_impresa=fam, taxon_impreso=a, r=r, nombre_comun=nn[0] if nn else "", sinonimos="; ".join(nn[1:])))
    return filas


def lee_nombres(doc, N):
    L = []
    for pag in NOMBRES:
        for y, partes in renglones(doc[pag + DESFASE - 1]):
            t = " ".join(t for _, t in partes)
            if re.match(r"^(\d+\s*)?(H ?\. ?[PF] ?I|SUPLEMENTO A LAS|Adici+ones a los)", t) or re.fullmatch(r"\d+", t):
                continue
            L.append((pag, t))
    filas, remis, sueltos, cab = [], [], [], None
    i = 0
    while i < len(L):
        pag, t = L[i]
        i += 1
        mv, ma = RE_VEASE.match(t), RE_ADD.match(t)
        if mv:
            remis.append((mv[1].strip(" .*"), mv[2].strip(" .")))
            if cab and cab["tax"]:
                cab = None
            continue
        m = re.match(r"^\*?\s*([A-ZÁÉÍÓÚÑ][^.—]{1,45}?)\.\s+([^\W\d]\S+)$", t)
        if not ma and not m:
            m = re.match(r"^\W?\s*([A-ZÁÉÍÓÚÑ][^.—]{1,45}?)\.\s+([A-Z][\w ]{3,18}\W{0,2})$", t)
        if not ma and not m and i < len(L) and re.search(r"\d", L[i][1]):      # cabecera sin familia
            m = re.match(r"^\*?\s*([A-ZÁÉÍÓÚÑ][^.—\d]{2,30}?)()(?:\.| \(corr\.\))$", t)
        sig = N.lee(L[i][1]) if m and i < len(L) else None
        if ma or (m and (RE_FAM.search(m[2]) or sig and re.match(r"[A-Z(]", sig[1]))):
            cab = dict(pagina=pag, nombre=(ma or m)[1].strip(" .*"), fam="" if ma else m[2].strip("."), p26=int(re.sub("O", "0", re.sub("I", "1", ma[2]))) if ma else None, resto=t[ma.end():] if ma else "", tax=[], sin=[])
            filas.append(cab)
            continue
        if not cab or cab.get("prosa"):
            r = N.lee(t)
            if r and r[2] == "exacto" and re.search(r"\d{2,4}\.?$", t) and re.match(r"[A-Z(]", r[1]):
                sueltos.append(f"p. {pag} (tras «{cab and cab['nombre']}»): {t}")
        if not cab:
            continue
        ms = re.match(r"^S\s?in\s?\.\s*:?\s*(.*)$", t)
        if ms:
            s = [ms[1]]
            while i < len(L) and (sigue_sin(s[-1]) or re.search(r"[\xad]$|\w$", s[-1])) and len(s) < 6:
                s.append(L[i][1])
                i += 1
            if cab.get("prosa"):
                sueltos.append(f"p. {pag} (tras «{cab['nombre']}»): {une(s)}")
                continue
            cab["sin"].append(solo_nombres(une(s)))
            continue
        if len(cab["tax"]) < 6 and not cab["sin"] and not cab.get("prosa"):
            r = N.lee(t)
            if r and (r[2] == "exacto" or re.search(r"\d{4}|[A-Z(]", r[1])) and re.search(r"[A-Z(]", r[1][:3] or "-"):
                cab["tax"].append((t, r))
            elif not re.match(r"^[\d(:.]|^Non |^m ?itis|^D\. C|^R\. a|^[A-Z][a-z]*\.? .*\d", t) or len(t) > 60:
                cab["prosa"] = True      # empieza la descripción: los binomios que cite no son de la entrada
    return filas, remis, sueltos


def main():
    import pymupdf
    sys.stdout.reconfigure(encoding="utf-8")
    N = Nombres()
    doc = pymupdf.open(PDF)
    man = defaultdict(list)
    for r in csv.DictReader(open(CUR / "pittier_1926_nombres.csv", encoding="utf-8")):
        if r["powo_id"] and r["decision"] != "rechazar" and (r["metodo"] != "grafia" or r["decision"] == "aceptar"):
            man[junta(r["nombre_comun"])].append(r)
    filas = lee_arboles(doc, N)
    entradas, remis, sueltos = lee_nombres(doc, N)
    por_nombre = defaultdict(list)
    for e in entradas:
        por_nombre[junta(e["nombre"])].append(e)
    rem = defaultdict(list)
    for a, b in remis:
        d = por_nombre.get(junta(b), [])
        if len(d) == 1:
            rem[id(d[0])].append(a)
    avisos = []
    for e in entradas:
        sin = lugares("; ".join(e["sin"]))
        base = dict(pagina=e["pagina"], nombre_comun=e["nombre"], familia_impresa=e["fam"], sinonimos=sin, remisiones="; ".join(rem[id(e)]))
        if e["tax"]:
            filas += [dict(base, parte="nombres", taxon_impreso=t, r=r) for t, r in e["tax"]]
        elif e["p26"]:
            d = [r for r in man.get(junta(e["nombre"]), []) if abs(int(r["pagina"]) - e["p26"]) <= 1]
            if not d:        # nombre o página con errata de lectura
                cerca = [k for k, v in man.items() if any(abs(int(r["pagina"]) - e["p26"]) <= 1 for r in v)]
                k = get_close_matches(junta(e["nombre"]), cerca, 1, 0.8)
                d = [r for r in man[k[0]] if abs(int(r["pagina"]) - e["p26"]) <= 1] if k else man.get(junta(e["nombre"]), [])
            m = re.search(r"\((?:sub )?([A-Z][a-z]{4,})\s*\)", e["resto"])      # «(sub Leonotis)»
            if m:
                d = [r for r in d if r["binomio"].startswith(m[1])]
            if len({r["taxon_impreso"] for r in d}) > 1 and len({(r["sinonimos"], r["remisiones"], r["familia_impresa"]) for r in d}) > 1:
                d = []           # entradas homónimas en el Manual: no se sabe a cuál se añade
            if sin and d:
                filas += [dict(base, nombre_comun="", parte="adicion", entrada_1926=f"{e['nombre']}, p. {r['pagina']}", taxon_impreso=r["taxon_impreso"], previo=r) for r in d]
            elif sin:
                avisos.append(f"p. {e['pagina']} «{e['nombre']}» (1926, p. {e['p26']}): {sin}")
    bb = bwd.WCVPBackbone(N.ruta)
    nb = {f["r"][0].lower() for f in filas if f.get("r")}
    bb.cargar(nb, set(), set())
    prev = {}
    if OUT.exists():
        prev = {(r["parte"], r["pagina"], r["taxon_impreso"]): (r["decision"], r["nota_revision"]) for r in csv.DictReader(open(OUT, encoding="utf-8"))}
    out = []
    for f in filas:
        p, r = f.pop("previo", None), f.pop("r", None)
        for c in ("nombre_comun", "sinonimos", "remisiones"):
            f[c] = f.get(c, "").strip(" ;")
        if p:
            f.update({c: p[c] for c in ("binomio", "autor_impreso", "nombre_cruzado", "powo_id", "nombre_wcvp")}, metodo="exacto")
        elif r:
            autor = re.split(r",|\s\d", r[1])[0].strip()
            res = bb.resolver(r[0], "", allow_fuzzy=False, autor=autor) if r[2] != "sin_cruce" else {}
            acc = res.get("acc") or {}
            f.update(binomio=r[0], autor_impreso=autor, nombre_cruzado=res.get("matched_name", ""), powo_id=acc.get("powo_id", ""), nombre_wcvp=acc.get("name", ""), metodo=r[2] if acc else "sin_cruce")
        else:
            f["metodo"] = "sin_cruce"
        f["decision"], f["nota_revision"] = prev.get((f["parte"], str(f["pagina"]), f["taxon_impreso"]), ("", ""))
        if f["nombre_comun"] or f["sinonimos"] or f["remisiones"]:
            out.append(f)
    if len(USADAS) < len(ERR):
        raise SystemExit(f"{ERRATAS.name}: no aparecen {[e['leido'] for k, e in enumerate(ERR) if k not in USADAS]}")
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, ["parte", *CAMPOS[:-2], "entrada_1926", *CAMPOS[-2:]], lineterminator="\n", restval="")
        w.writeheader()
        w.writerows(out)
    print(Counter((f["parte"], f["metodo"]) for f in out), f"{len(remis)} remisiones, {sum(map(len, rem.values()))} con destino")
    print("Leído fuera de una entrada:", *sueltos, sep="\n   ")
    print("Adiciones sin entrada en el Manual:", *avisos, sep="\n   ")


if __name__ == "__main__":
    main()
