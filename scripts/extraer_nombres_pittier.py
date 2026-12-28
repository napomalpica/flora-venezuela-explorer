"""Nombres comunes de Pittier (1926), *Manual de las plantas usuales de Venezuela*.

Lee la «Enumeración de las plantas usuales de Venezuela» (pp. 93-...) de la capa de texto
del escaneo de Internet Archive (local, no publicada) y escribe
`data-curacion/pittier_1926_nombres.csv`: una fila por binomio impreso bajo cada entrada, con

- `nombre_comun`: la cabecera de la entrada («Abrojo. Zigofiláceas.»);
- `sinonimos`: los nombres de la línea «Sin.:», tal como se imprimen (con su localidad entre
  paréntesis);
- `remisiones`: los nombres que remiten a esa entrada («Abrojo — Véase Verdolaga de playa.»),
  solo si la entrada de destino es única;
- `pagina`: página impresa (el número de la cabecera de cada página);
- el cruce con la WCVP (`powo_id`, `nombre_wcvp`, `metodo`).

Solo nombres comunes: la obra es un manual de plantas útiles (muchas cultivadas) y sus
localidades son texto libre, así que no da presencia por estado. Un binomio que el resolutor
solo une por parecido (errores de la lectura óptica) queda con `metodo` = «grafia» y solo se usa
si `decision` = `aceptar`; las demás filas se usan si hay `powo_id` y `decision` no es
`rechazar`. `decision` y `nota_revision` se conservan al regenerar.

Los errores de la lectura óptica vistos en la imagen del libro se corrigen antes de leer las entradas
con `data-curacion/pittier_1926_erratas_ocr.csv` (página, texto leído, texto impreso).

Uso: python scripts/extraer_nombres_pittier.py
"""
import csv
import os
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_web_data as bwd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TXT = ROOT / "data-fuentes" / "biblioteca_referencia" / "literatura_cientifica_ve" / \
    "Pittier_1926_Manual_plantas_usuales_Venezuela_djvu.txt"
OUT = ROOT / "data-curacion" / "pittier_1926_nombres.csv"
ERRATAS = ROOT / "data-curacion" / "pittier_1926_erratas_ocr.csv"
PROSA = {"bejuco", "palma"}   # «Bejuco trepador de hojas…»: comienzo de la descripción, no un género
INICIO = "Enumeración  de  las  plantas  usuales"
SIN_SCI = []
CAMPOS = ["pagina", "nombre_comun", "familia_impresa", "taxon_impreso", "binomio", "autor_impreso",
          "sinonimos", "remisiones", "nombre_cruzado", "powo_id", "nombre_wcvp", "metodo", "decision", "nota_revision"]

FAM = r"[A-ZÁÉÍÓÚ][a-záéíóúü]+(?:áceas|aceas|íneas|eas|as|ae)"
RE_CAB = re.compile(rf"^(?:[*;]\s*)?([A-ZÁÉÍÓÚÑ¡][^.—]{{0,60}}?)\.\s+({FAM})\.?\s*$")
RE_CAB_SOLA = re.compile(r"^(?:[*;]\s*)?([A-ZÁÉÍÓÚÑ][^.—]{0,60}?)\.\s*$")
RE_FAM_SOLA = re.compile(rf"^({FAM})\.?\s*$")
RE_VEASE = re.compile(r"^([A-ZÁÉÍÓÚÑ][^—]{0,80}?)\s*[—-]+\s*V[ée]ase\s+(.+?)\.?\s*$")
RE_SCI = re.compile(r"^([A-Z][a-zë]+)\s+(×\s*)?([a-zäëïöüáéíóúA-Z][a-zäëïöüáéíóú-]{2,})\s+((?:(?:var|subsp|forma|f)\.\s+[a-z-]+\s+)?)(.*)$")
PRIMERA = 93
FIN = 414   # última página de la enumeración («Zorrocloco», p. 414; el índice del libro dice 93-413)
RE_PAG = re.compile(r"^\s*(\d{2,3})\s*$")


def plano(t):
    t = unicodedata.normalize("NFD", t)
    return "".join(c for c in t if not unicodedata.combining(c))


def limpio(t):
    return re.sub(r"\s+", " ", t).strip()


def autor_de(resto):
    """Autor impreso: lo que precede a la primera coma o a la cita («Sp. Pl.», «Nov. Gen.»)."""
    a = resto.split(",")[0]
    return limpio(a)


def sigue_sin(texto):
    """La línea «Sin.:» sigue en la siguiente si acaba en , ; - o deja un paréntesis abierto."""
    t = texto.rstrip()
    return t.endswith((",", ";", "-")) or t.count("(") > t.count(")")


def solo_nombres(texto):
    """La línea «Sin.:» hasta su primer punto fuera de paréntesis: lo que sigue es comentario o
    descripción. Une además las palabras partidas al final de una línea («Ca- rabobo»)."""
    t = re.sub(r"(?<=[a-záéíóúüñ])- (?=[a-záéíóúüñ])", "", limpio(texto))
    t = re.sub(r"(?<=[a-zñ])ii(?=[a-zñ])", "ü", re.sub(r"^v\.\s*:\s*", "", t))
    prof = 0
    for k, c in enumerate(t):
        if c in "()":
            prof = max(0, prof + (1 if c == "(" else -1))
        elif c == "." and not prof and (k + 1 == len(t) or t[k + 1] == " ") and not t[:k].endswith(("Pto", "Dto")):
            return t[:k]
    return t


def leer_erratas():
    if not ERRATAS.exists():
        return []
    return [(int(r["pagina"]), r["leido"], r["correcto"]) for r in csv.DictReader(open(ERRATAS, encoding="utf-8"))]


def leer_lineas():
    lineas = TXT.read_text(encoding="utf-8").splitlines()
    # la segunda aparición: la primera es el índice del libro
    i0 = [i for i, l in enumerate(lineas) if l.startswith(INICIO)][1]
    pag, out = PRIMERA - 1 + 1, []   # la enumeración empieza en la p. 93 (índice del libro)
    erratas = leer_erratas()
    usadas = set()
    for l in lineas[i0:]:
        m = RE_PAG.match(l)
        if m:
            n = int(m.group(1))
            if 0 < n - pag <= 3:
                pag = n
                continue
        if pag and pag > FIN:
            break
        l = limpio(l)
        for e in erratas:
            # el número de página impreso va en la cabecera o al pie: la línea puede llevar la anterior
            if abs(e[0] - pag) <= 2 and e[1] in l:
                l = l.replace(e[1], e[2])
                usadas.add(e)
        out.append((pag, l))
    for e in erratas:
        if e not in usadas:
            raise SystemExit(f"{ERRATAS.name}: «{e[1]}» no aparece hacia la p. {e[0]}")
    return out


def main():
    ruta = next((p for p in bwd.CANDIDATOS_WCVP if os.path.exists(p)), None)
    L = leer_lineas()
    nombres, gen = set(), set()
    for _, l in L:
        ms = RE_SCI.match(limpio(l))
        if ms:
            gen.add(ms.group(1).lower())
            nombres.add(f"{ms.group(1)} {plano(ms.group(3))}".lower())
    # Géneros mal leídos por la óptica («Lunchocurpus»): el lector del Suplemento de 1939, que compara el
    # binomio entero con los de la WCVP. Lo que no es idéntico queda como «grafia», a la espera de decisión.
    from extraer_suplemento_pittier import Nombres
    N, leidos = Nombres(), {}
    for _, l in L:
        t = limpio(l)
        if re.search(r"\d", t) and re.match(r"[A-Z]", t):
            x = N.lee(t)
            if x and x[2] != "sin_cruce" and re.match(r"[A-Z(]", x[1]):
                leidos[t] = x
                nombres.add(x[0].lower())
    bb = bwd.WCVPBackbone(ruta)
    bb.cargar(nombres, gen, set())
    generos = {k.split(" ")[0] for k in bb.cands_by_name}
    overrides = bwd.cargar_overrides_manuales()

    previas = {}
    if OUT.exists():
        for r in csv.DictReader(open(OUT, encoding="utf-8")):
            previas[(r["nombre_comun"], r["taxon_impreso"])] = (r["decision"], r["nota_revision"])

    entradas, remisiones, dudosos = [], [], set()
    i = 0
    while i < len(L):
        pag, l = L[i]
        s = limpio(l)
        m = RE_CAB.match(s)
        cab = fam = None
        if m:
            cab, fam = m.group(1), m.group(2)
        else:
            m2 = RE_CAB_SOLA.match(s)
            if m2:   # cabecera y familia en líneas distintas
                for j in range(i + 1, min(i + 5, len(L))):
                    t = limpio(L[j][1])
                    if not t:
                        continue
                    mf = RE_FAM_SOLA.match(t)
                    if mf:
                        cab, fam = m2.group(1), mf.group(1)
                        i = j
                    break
        mv = RE_VEASE.match(s)
        if mv and not cab:
            remisiones.append((pag, limpio(mv.group(1)).rstrip("."), limpio(mv.group(2)).rstrip(".")))
            i += 1
            continue
        if not cab:
            i += 1
            continue
        # bloque de binomios y «Sin.:» tras la cabecera
        scis, sin, vistos, j = [], [], 0, i + 1
        en_sin = False
        while j < len(L) and vistos < 8:
            t = limpio(L[j][1])
            j += 1
            if not t:
                continue
            vistos += 1
            if t.startswith("Sin.") or t.startswith("Sin :") or t.startswith("Sin:"):
                sin.append(re.sub(r"^Sin\s*\.?\s*:?\s*", "", t))
                en_sin = sigue_sin(" ".join(sin))
                continue
            if en_sin or (sin and not sin[-1].endswith(".") and re.match(r"^[a-záéíóúñ(&]", t)):
                sin.append(t)
                en_sin = sigue_sin(" ".join(sin))
                continue
            ms = RE_SCI.match(t)
            if ms and ms.group(1).lower() in generos - PROSA and (re.search(r"\d|,| L\.$", t)):
                binom = f"{ms.group(1)} {plano(ms.group(3)).lower()}"
                inf = limpio(ms.group(4))
                scis.append((L[j - 1][0], t, binom, inf, autor_de(ms.group(5))))
                continue
            if t in leidos:
                b, resto, _ = leidos[t]
                scis.append((L[j - 1][0], t, b, "", autor_de(resto)))
                dudosos.add(t)
                continue
            if scis and not RE_CAB.match(t) and not RE_VEASE.match(t) and len(scis) and \
                    re.match(r"^[A-Z]?[a-z.\d]", t) and not t[0].isupper():
                continue   # cita partida en dos líneas
            break
        sinon = []
        for x in re.split(r"\s*;\s*", solo_nombres(" ".join(sin))):
            x = re.sub(r",(\s*,)+", ",", limpio(x)).rstrip(".,")   # coma repetida en la lectura óptica
            if x and plano(x).lower() != plano(cab).lower():   # la cabecera ya va en nombre_comun
                sinon.append(x)
        entradas.append({"pagina": pag, "cab": cab, "fam": fam, "scis": scis, "sin": sinon})
        i += 1

    # remisiones → entrada de destino única
    por_cab = {}
    for e in entradas:
        por_cab.setdefault(plano(e["cab"]).lower(), []).append(e)
    rem_por_entrada, rem_sin = {}, 0
    for pag, origen, destino in remisiones:
        d = por_cab.get(plano(destino).lower(), [])
        if len(d) == 1:
            rem_por_entrada.setdefault(id(d[0]), []).append(origen)
        else:
            rem_sin += 1

    filas, n_sin_sci = [], 0
    for e in entradas:
        if not e["scis"]:
            n_sin_sci += 1
            SIN_SCI.append(e)
            continue
        for pag, impreso, binom, inf, autor in e["scis"]:
            res = bb.resolver(binom, "", overrides=overrides, allow_fuzzy=False, autor=autor)
            metodo = "grafia" if impreso in dudosos and leidos[impreso][2] == "grafia" else "exacto"
            if not res.get("matched"):
                res = bb.resolver(binom, "", overrides=overrides, allow_fuzzy=True, autor=autor)
                metodo = "grafia" if res.get("matched") else "sin_cruce"
            acc = res.get("acc") or {}
            dec, nota = previas.get((e["cab"], impreso), ("", ""))
            filas.append({
                "pagina": pag, "nombre_comun": e["cab"], "familia_impresa": e["fam"],
                "taxon_impreso": impreso, "binomio": binom + (f" {inf}" if inf else ""),
                "autor_impreso": autor, "sinonimos": "; ".join(e["sin"]),
                "remisiones": "; ".join(rem_por_entrada.get(id(e), [])),
                "powo_id": acc.get("powo_id", "") if metodo != "sin_cruce" else "",
                "nombre_wcvp": acc.get("name", "") if metodo != "sin_cruce" else "",
                "nombre_cruzado": res.get("matched_name", "") if metodo != "sin_cruce" else "",
                "metodo": metodo, "decision": dec, "nota_revision": nota,
            })
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, CAMPOS, lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    from collections import Counter
    c = Counter(r["metodo"] for r in filas)
    print(f"Entradas: {len(entradas)} ({n_sin_sci} sin binomio legible); remisiones: {len(remisiones)} "
          f"({rem_sin} sin destino único). Filas: {len(filas)}: {dict(c)}. Escrito {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
