# -*- coding: utf-8 -*-
"""
auditar_excel_vs_catalogo.py
============================
Compara, fila a fila, el Excel base (transcripción manual del Nuevo Catálogo hecha por el
autor, 2015-2020) con el PDF del Nuevo Catálogo de la Flora Vascular de Venezuela
(Hokche, Berry & Huber, 2008), que es la FUENTE PRINCIPAL.

Lado Excel: filas «Nuevo Catálogo (2008)» de data-curacion/auditoria_taxonomia.csv
(nombre tal como está en el Excel, estados firmes y dudosos YA CON las correcciones de
data-curacion/correcciones_catalogo.csv aplicadas).
Lado Catálogo: entradas aceptadas leídas con scripts/leer_catalogo_pdf.py.

NO corrige nada. Escribe data-curacion/revision_excel_vs_catalogo.csv con una columna
`decision` vacía para que el autor decida cada caso.

Alcance: el PDF cubre dicotiledóneas y monocotiledóneas; los helechos y las gimnospermas
no están en él y no se auditan aquí. La altitud y el endemismo de cada fila no se comparan:
el Excel no está en el repositorio y lo que guarda el pipeline está agregado por especie.

Uso:
  python scripts/auditar_excel_vs_catalogo.py <catalogo.pdf | entradas.json>
"""
from __future__ import annotations

import csv
import difflib
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
CUR = ROOT / "data-curacion"
OUT = CUR / "revision_excel_vs_catalogo.csv"
REF = "Hokche et al., 2008"
SIGLAS = set("AM AN AP AR BA BO CA CO DA DE DF FA GU LA ME MI MO NE PO SU TA TR YA ZU".split())

# Orden de la revisión: primero lo más probable de ser un error de transcripción
TIPOS = {
    "desfase_fila": "El Excel tiene los estados de una entrada vecina del Catálogo (fila corrida).",
    "dudoso_sin_marca": "El Catálogo marca la sigla con «?» (registro dudoso); el Excel la da como firme.",
    "dudoso_de_mas": "El Excel marca «?» una sigla que el Catálogo da como firme.",
    "excel_sin_estados": "El Excel no tiene estados; el Catálogo sí los imprime.",
    "estado_de_mas": "El Excel tiene estados que el Catálogo no da a esta especie.",
    "estado_falta": "Al Excel le faltan estados que el Catálogo sí da.",
    "estados_distintos": "El Excel tiene estados de más y le faltan otros.",
    "solo_una_variedad": "El Excel copia los estados de una sola variedad/subespecie; el Catálogo da más en las otras.",
    "catalogo_sin_estados": "El Catálogo no imprime estados para esta entrada; el Excel sí tiene.",
    "nombre_excluido_en_catalogo": "El Catálogo solo cita el nombre en «Sinónimos y nombres excluidos» (sinónimo, cultivada, registro dudoso…); no es una especie aceptada del Catálogo.",
    "nombre_es_sinonimo_en_catalogo": "El Catálogo cita el nombre del Excel como sinónimo dentro de otra entrada (nombre_catalogo), pero el Excel le da estados.",
    "nombre_no_hallado": "El nombre del Excel no aparece en el PDF (ni como aceptado, ni como sinónimo, ni como excluido).",
    "errata_nombre_excel": "El nombre del Excel tiene una errata respecto al Catálogo (los estados coinciden).",
}


def _norm(n: str) -> str:
    """Forma comparable de un nombre: minúsculas, sin signos sueltos ni «×»."""
    n = "".join(ch for ch in unicodedata.normalize("NFD", n) if unicodedata.category(ch) != "Mn")   # «Diploön»
    n = re.sub(r"\[[^\]]*\]", " ", n)                               # «[“Befaria”]»
    n = re.sub(r"[()“”\"',;:]", " ", n).replace("×", " ").replace("–", "-")
    n = re.sub(r"(?<=\s)x(?=\s)", " ", f" {n} ")                       # marca de híbrido «x»
    n = re.sub(r"\b(aff|cf)\.?\s", r"\1. ", n)
    n = re.sub(r"\s(var|subsp|ssp|f)\.?\s", lambda m: f" {'subsp' if m.group(1) == 'ssp' else m.group(1)}. ", f" {n} ")
    return re.sub(r"\s+", " ", n).strip().lower()


def cargar_excel():
    filas, vistos = [], set()
    with (CUR / "auditoria_taxonomia.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if not r["fuentes"].startswith("Nuevo Cat") or r["nombre_excel"] in vistos:
                continue
            vistos.add(r["nombre_excel"])
            filas.append(r)
    return filas


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src = Path(sys.argv[1])
    if src.suffix.lower() == ".pdf":
        from leer_catalogo_pdf import leer
        E, X = leer(str(src))
    else:
        d = json.loads(src.read_text(encoding="utf-8"))
        E, X = d["aceptados"], d["excluidos"]
    excluido = defaultdict(list)          # nombre excluido, o nombre al que remite «= …»
    for x in X:
        excluido[_norm(x["nombre"])].append(x)
        for m in re.finditer(r"=\s*([A-Z][a-zë\-]+ [a-zë\-]+)", x["texto"]):
            excluido[_norm(m.group(1))].append(x)
    texto_de = {i: e["texto"] for i, e in enumerate(E)}

    # índice de entradas del Catálogo
    por_nombre = defaultdict(list)
    for i, e in enumerate(E):
        e["i"] = i
        por_nombre[_norm(e["nombre"])].append(e)
    hijos = defaultdict(list)                       # binomio -> entradas infraespecíficas
    ultima_especie = None
    for e in E:
        p = e["nombre"].split()
        if len(p) > 2:
            b = _norm(" ".join(p[:2]))
            # errata del libro en el binomio de la variedad (p. ej. «Duroia eriopila var.» bajo
            # Duroia eriophila): se asigna a la especie inmediatamente anterior si es casi igual
            if b not in por_nombre and ultima_especie and difflib.SequenceMatcher(None, b, ultima_especie).ratio() >= 0.9:
                b = ultima_especie
            hijos[b].append(e)
        else:
            ultima_especie = _norm(e["nombre"])
    familias_pdf = {e["familia"] for e in E}
    por_genero = defaultdict(list)
    for k in por_nombre:
        por_genero[k.split()[0]].append(k)

    def estados_objetivo(clave):
        """Estados del Catálogo para comparar con una fila del Excel. Para una especie con
        variedades o subespecies, la unión de todas (el Excel las agrega a nivel de especie)."""
        es = por_nombre[clave] + (hijos[clave] if len(clave.split()) == 2 else [])
        firmes, dud = set(), set()
        for e in es:
            firmes |= set(e["estados"]); dud |= set(e["dudosos"])
        # «DC» es errata del Catálogo por DF (Distrito Federal)
        firmes = {"DF" if x == "DC" else x for x in firmes}
        dud = {"DF" if x == "DC" else x for x in dud}
        return firmes, dud - firmes, len(es) > len(por_nombre[clave])

    def buscar(r):
        cands = [r["nombre_excel"], r["binomio_limpio"]]
        # si el nombre crudo trae un rango infraespecífico, probar con su forma normalizada
        for c in cands:
            k = _norm(c)
            if k in por_nombre:
                return k, k != _norm(r["nombre_excel"])
        k = _norm(r["nombre_excel"])
        gen = _norm(r["binomio_limpio"]).split()[0] if r["binomio_limpio"] else k.split()[0]
        m = difflib.get_close_matches(k, por_genero.get(gen, []), n=1, cutoff=0.9)
        if not m and r["binomio_limpio"]:
            m = difflib.get_close_matches(_norm(r["binomio_limpio"]), por_genero.get(gen, []), n=1, cutoff=0.9)
        return (m[0], True) if m else (None, False)

    salida, c = [], Counter()
    filas = cargar_excel()
    excel_estados = {r["nombre_excel"]: (r["estados"] + r["estados_dudosos"]).strip() for r in filas}
    excel_por_binomio = defaultdict(list)
    for r in filas:
        excel_por_binomio[" ".join(_norm(r["nombre_excel"]).split()[:2])].append(r["nombre_excel"])
    for r in filas:
        a = set(r["estados"].split())
        ad = set(r["estados_dudosos"].split())
        clave, errata = buscar(r)
        base = {
            "nombre_excel": r["nombre_excel"], "nombre_catalogo": "", "familia": r["familia_original"],
            "pagina_catalogo": "", "estados_excel": " ".join(sorted(a)), "dudosos_excel": " ".join(sorted(ad)),
            "estados_catalogo": "", "dudosos_catalogo": "", "de_mas_en_excel": "", "faltan_en_excel": "",
            "variedades_sumadas": "", "correccion_previa": r["correccion_catalogo"], "nota_catalogo": "",
            "texto_catalogo": "",
        }
        if clave is None:
            k = _norm(r["binomio_limpio"] or r["nombre_excel"])
            bin_ = " ".join((r["binomio_limpio"] or r["nombre_excel"]).split()[:2])
            sin = [E[i] for i, t in texto_de.items() if bin_ and f" {bin_} " in f" {t} "] if k not in excluido else []
            if k in excluido:
                x = excluido[k][0]
                base.update(nombre_catalogo=x["nombre"], pagina_catalogo=x["pagina"],
                            texto_catalogo=" || ".join(f"{y['familia']}, p. {y['pagina']}: {y['texto']}" for y in excluido[k]))
                en_nota = {t.rstrip("?.,;") for y in excluido[k] for t in y["texto"].replace(",", " ").split()
                           if t.rstrip("?.,;") in SIGLAS}
                if (a or ad) and (a | ad) == en_nota:   # «cultivada en ME»: el Excel copia la nota
                    c["nombre_excluido_en_catalogo (estados = los de la nota «cultivada en…»: coherente)"] += 1
                elif a or ad:            # solo interesa si el Excel le da estados
                    c["nombre_excluido_en_catalogo (con estados en el Excel)"] += 1
                    salida.append({"tipo": "nombre_excluido_en_catalogo", **base})
                else:
                    c["nombre_excluido_en_catalogo (sin estados: coherente)"] += 1
            elif sin and not (a or ad):    # sinónimo sin estados en el Excel: coherente
                c["nombre_es_sinonimo_en_catalogo (sin estados: coherente)"] += 1
            elif sin:
                e = sin[0]
                base.update(nombre_catalogo=e["nombre"], pagina_catalogo=e["pagina"],
                            estados_catalogo=" ".join(e["estados"]), dudosos_catalogo=" ".join(e["dudosos"]),
                            texto_catalogo=e["texto"])
                c["nombre_es_sinonimo_en_catalogo (con estados en el Excel)"] += 1
                salida.append({"tipo": "nombre_es_sinonimo_en_catalogo", **base})
            elif r["familia_original"].upper() in familias_pdf:
                c["nombre_no_hallado"] += 1
                salida.append({"tipo": "nombre_no_hallado", **base})
            else:
                c["fuera_del_pdf (familia no incluida en este PDF)"] += 1
            continue
        e0 = por_nombre[clave][0]
        b, bd, agregado = estados_objetivo(clave)
        base.update(nombre_catalogo=e0["nombre"], pagina_catalogo=e0["pagina"],
                    estados_catalogo=" ".join(sorted(b)), dudosos_catalogo=" ".join(sorted(bd)),
                    variedades_sumadas="sí" if agregado else "",
                    texto_catalogo=" || ".join(x["texto"] for x in por_nombre[clave] + (hijos[clave] if agregado else [])))
        ents = por_nombre[clave] + (hijos[clave] if agregado else [])
        notas = [f"el libro imprime siglas inexistentes: {' '.join(x['siglas_raras'])} ({x['nombre']})" for x in ents if x.get("siglas_raras")]
        notas += [f"el libro imprime «DC» (errata por DF) en {x['nombre']}" for x in ents if x.get("dc")]
        base["nota_catalogo"] = "; ".join(notas)
        todo_x, todo_c = a | ad, b | bd
        vecinas = [E[j] for j in range(max(0, e0["i"] - 3), min(len(E), e0["i"] + 4)) if j != e0["i"]]
        otra = lambda v: difflib.SequenceMatcher(None, " ".join(_norm(v["nombre"]).split()[:2]),
                                                 " ".join(clave.split()[:2])).ratio() < 0.9
        if todo_x == todo_c and ad == bd:
            c["coincide"] += 1
            if errata:
                c["errata_nombre_excel"] += 1
                salida.append({"tipo": "errata_nombre_excel", **base})
            continue
        if todo_x == todo_c:                         # mismas siglas; difiere solo la marca «?»
            tipo = "dudoso_sin_marca" if (bd & a) else "dudoso_de_mas"
        elif not todo_x:
            if any(excel_estados.get(n) for n in excel_por_binomio[" ".join(clave.split()[:2])] if n != r["nombre_excel"]):
                c["excel_sin_estados (los tiene otra fila del mismo binomio: coherente)"] += 1
                continue
            tipo = "excel_sin_estados"
        else:
            # ¿fila corrida? el Excel coincide exactamente con una entrada vecina (±3) del Catálogo
            vec = next((v for v in vecinas if set(v["estados"]) | set(v["dudosos"]) == todo_x and otra(v)), None)
            if vec and (len(todo_x) >= 2 or not todo_c):
                tipo = "desfase_fila"
                base["texto_catalogo"] += f" || [entrada vecina: {vec['nombre']}, p. {vec['pagina']}: {vec['texto']}]"
            elif not todo_c:
                tipo = "catalogo_sin_estados"
            elif agregado and any(set(h["estados"]) | set(h["dudosos"]) == todo_x
                                  for h in por_nombre[clave] + hijos[clave]):
                tipo = "solo_una_variedad"
            elif todo_x - todo_c and todo_c - todo_x:
                tipo = "estados_distintos"
            elif todo_x - todo_c:
                tipo = "estado_de_mas"
            else:
                tipo = "estado_falta"
        base.update(de_mas_en_excel=" ".join(sorted(todo_x - todo_c)), faltan_en_excel=" ".join(sorted(todo_c - todo_x)))
        if tipo in ("estado_de_mas", "estados_distintos") and len(todo_x - todo_c) >= 2:
            # pista: ¿los estados de más son de una entrada vecina? (posible mezcla de filas)
            pista = next((v for v in vecinas if (todo_x - todo_c) <= (set(v["estados"]) | set(v["dudosos"])) and otra(v)), None)
            if pista:
                base["nota_catalogo"] = "; ".join(filter(None, [base["nota_catalogo"],
                    f"los estados de más están en la entrada vecina {pista['nombre']} (p. {pista['pagina']})"]))
        c[tipo] += 1
        salida.append({"tipo": tipo, **base})

    orden = {t: i for i, t in enumerate(TIPOS)}
    salida.sort(key=lambda s: (orden[s["tipo"]], s["familia"], s["nombre_excel"]))
    campos = ["tipo", "explicacion"] + [k for k in salida[0] if k != "tipo"] + ["decision", "nota_autor"]
    with OUT.open("w", encoding="utf-8-sig", newline="") as f:
        f.write(f"# Revisión del Excel base contra el Nuevo Catálogo ({REF}), fuente principal. "
                f"Generado por scripts/auditar_excel_vs_catalogo.py. Columna «decision»: corregir | mantener | revisar.\n")
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        for s in salida:
            w.writerow({**s, "explicacion": TIPOS[s["tipo"]], "decision": "", "nota_autor": ""})
    for k, v in sorted(c.items(), key=lambda kv: -kv[1]):
        print(f"  {k:52s} {v:,}")
    print(f"-> {OUT.relative_to(ROOT)} ({len(salida)} filas para revisar)")


if __name__ == "__main__":
    main()
