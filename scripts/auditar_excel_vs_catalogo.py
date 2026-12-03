# -*- coding: utf-8 -*-
"""
auditar_excel_vs_catalogo.py
============================
Cotejo, FILA A FILA, del Excel base (transcripción manual hecha por el autor entre 2015 y
2020) con sus dos fuentes impresas, que son las que mandan:

  - Nuevo Catálogo de la Flora Vascular de Venezuela (Hokche, Berry & Huber, 2008):
    columnas Especie, Estados, Altitud min/max y Endemica. Se lee el PDF con
    scripts/leer_catalogo_pdf.py (dicotiledóneas y monocotiledóneas, igual que el Excel).
  - Libro Rojo de la Flora Venezolana, 2.ª ed. (Huérfano et al., 2020), lista roja
    publicada (pp. 81-127) transcrita en data-curacion/libro_rojo_2020_lista_roja.csv:
    columnas EX, ER, CR, EN, VU, NT y Endemica LR.

NO corrige nada. Escribe data-curacion/revision_excel_vs_catalogo.csv: un hallazgo por
línea, con la fila del Excel, el campo, el valor del Excel, el de la fuente, la página y
el texto literal de la fuente, y una columna `decision` vacía para el autor.

Las correcciones ya revisadas de data-curacion/correcciones_catalogo.csv se aplican antes
de comparar (no se vuelven a listar si ya cuadran con el PDF).

Criterios (los mismos que sigue el propio Excel en la mayoría de los casos):
  - Una especie con variedades/subespecies se compara con la UNIÓN de todas (el Excel suma
    las variedades en el 89 % de los casos).
  - «DC» en el Catálogo es el Distrito Capital, la misma entidad que DF (Caracas y La Guaira): no es errata
    (decisión del autor, 2026-12-03); se compara como DF. «probablemente XX» cuenta como dudoso («?»).
  - Altitud: el Catálogo pone entre paréntesis los extremos raros («1675–2800 (-3400) m»);
    vale tanto 1675–2800 como 1675–3400.
  - Libro Rojo: el Excel solo tenía columnas EX a NT; que le falten LC o DD no es un error.

Uso:
  python scripts/auditar_excel_vs_catalogo.py <catalogo.pdf | entradas.json> [excel.xlsx] [--proponer] [--con-libro-rojo]
    --proponer        escribe en data-curacion/correcciones_catalogo.csv las correcciones CLARAS
                      (decisión del autor, 2026-12-01: corregir con el Catálogo lo claro y dejarle lo dudoso)
    --con-libro-rojo  incluye en la revisión las columnas del Libro Rojo del Excel (solo informativo:
                      la web usa la lista publicada)
  (por defecto, el Excel en data-fuentes/Base de datos, Plantas vasculares VE.xlsx)
"""
from __future__ import annotations

import csv
import difflib
import json
import math
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
CUR = ROOT / "data-curacion"
OUT = CUR / "revision_excel_vs_catalogo.csv"
EXCEL = ROOT / "data-fuentes" / "Base de datos, Plantas vasculares VE.xlsx"
LISTA_LR = CUR / "libro_rojo_2020_lista_roja.csv"
CAT = "Hokche et al., 2008"
LR = "Huérfano et al., 2020"
SIGLAS = set("AM AN AP AR BA BO CA CO DA DE DF FA GU LA ME MI MO NE PO SU TA TR YA ZU".split())
COLS_LR = ["EX", "ER", "CR", "EN", "VU", "NT"]
AMENAZA = {"EX": 1, "EW": 2, "ER": 3, "CR": 4, "EN": 5, "VU": 6, "NT": 7, "LC": 8, "DD": 9}
GRUPOS_VASC = {"DICOTILEDÓNEAS", "MONOCOTILEDÓNEAS"}

# (campo, tipo, explicación) en el orden de la revisión: primero lo más probable de ser error
TIPOS = [
    ("celda", "celda_corrida", "La celda tiene un valor que no corresponde a esa columna (dato desplazado)."),
    ("celda", "altitud_invertida", "Altitud mínima mayor que la máxima."),
    ("celda", "altitud_x10", "Altitud imposible (> 5.100 m): probablemente un cero de más."),
    ("estados", "desfase_fila", "El Excel tiene los estados de una entrada vecina del Catálogo (fila corrida)."),
    ("altitud", "altitud_desfase", "El Excel tiene la altitud de una entrada vecina del Catálogo (fila corrida)."),
    ("libro_rojo", "lr_no_en_lista", "El Excel da una categoría del Libro Rojo a un nombre que no está en la lista publicada."),
    ("libro_rojo", "lr_categoria_distinta", "La categoría del Excel no es la de la lista publicada del Libro Rojo."),
    ("estados", "dudoso_sin_marca", "El Catálogo marca la sigla con «?» o «probablemente»; el Excel la da como firme."),
    ("estados", "dudoso_de_mas", "El Excel marca «?» una sigla que el Catálogo da como firme."),
    ("estados", "sigla_no_valida", "La celda Estados del Excel tiene algo que no es una sigla de estado."),
    ("estados", "excel_sin_estados", "El Excel no tiene estados; el Catálogo sí los imprime."),
    ("estados", "estado_de_mas", "El Excel tiene estados que el Catálogo no da a esta especie."),
    ("estados", "estado_falta", "Al Excel le faltan estados que el Catálogo sí da."),
    ("estados", "estados_distintos", "El Excel tiene estados de más y le faltan otros."),
    ("estados", "solo_una_variedad", "El Excel copia los estados de una sola variedad/subespecie; el Catálogo da más en las otras."),
    ("estados", "catalogo_sin_estados", "El Catálogo no imprime estados para esta entrada; el Excel sí tiene."),
    ("altitud", "altitud_unica_con_cero", "El Catálogo da una sola altitud (X m); el Excel guarda 0–X, lo que extiende la especie hasta el nivel del mar."),
    ("altitud", "altitud_distinta", "La altitud del Excel no es la del Catálogo."),
    ("altitud", "altitud_solo_una_variedad", "El Excel copia la altitud de una sola variedad/subespecie."),
    ("altitud", "altitud_falta_excel", "El Excel no tiene altitud; el Catálogo sí la da."),
    ("altitud", "altitud_sin_catalogo", "El Excel tiene altitud; el Catálogo no imprime ninguna."),
    ("endemismo", "endemica_falta_excel", "El Catálogo dice «Endémica»; el Excel no la marca."),
    ("endemismo", "endemica_de_mas", "El Excel la marca endémica; el Catálogo no dice «Endémica»."),
    ("endemismo", "endemica_solo_variedad", "El Excel marca endémica la especie, pero el Catálogo solo da «Endémica» a alguna variedad."),
    ("endemica_lr", "endemica_lr_de_mas", "El Excel marca «Endemica LR», pero la lista del Libro Rojo no la da como endémica."),
    ("endemica_lr", "endemica_lr_falta", "La lista del Libro Rojo la da como endémica; el Excel (que sí tiene su categoría) no lo marca."),
    ("libro_rojo", "lr_falta_en_excel", "La lista publicada da una categoría EX–NT; el Excel no la tiene."),
    ("familia", "familia_distinta", "La familia del Excel no es la del Catálogo; POWO respalda la del Catálogo (o la reclasifica)."),
    ("nombre", "nombre_excluido_en_catalogo", "El Catálogo solo cita el nombre en «Sinónimos y nombres excluidos»; el Excel le da estados."),
    ("nombre", "nombre_es_sinonimo_en_catalogo", "El Catálogo cita el nombre como sinónimo dentro de otra entrada; el Excel le da estados."),
    ("nombre", "nombre_no_hallado", "El nombre no aparece en el PDF (ni como aceptado, ni como sinónimo, ni como excluido)."),
    ("nombre", "errata_nombre_excel", "El nombre del Excel tiene una errata respecto al Catálogo."),
]
EXPLICA = {t: e for _, t, e in TIPOS}
ORDEN = {t: i for i, (_, t, _) in enumerate(TIPOS)}
CAMPO = {t: c for c, t, _ in TIPOS}


def _norm(n: str) -> str:
    """Forma comparable de un nombre: sin diacríticos, signos sueltos, «×»/«x» ni mayúsculas."""
    n = "".join(ch for ch in unicodedata.normalize("NFD", str(n)) if unicodedata.category(ch) != "Mn")
    n = re.sub(r"\[[^\]]*\]", " ", n)                               # «[“Befaria”]»
    n = re.sub(r"[()“”\"',;:*]", " ", n).replace("×", " ").replace("–", "-")
    n = re.sub(r"(?<=\s)x(?=\s)", " ", f" {n} ")                       # marca de híbrido «x»
    n = re.sub(r"\b(aff|cf)\.?\s", r"\1. ", n)
    n = re.sub(r"\s(var|subsp|ssp|f)\.?\s", lambda m: f" {'subsp' if m.group(1) == 'ssp' else m.group(1)}. ", f" {n} ")
    return re.sub(r"\s+", " ", n).strip().lower()


def _lev(a: str, b: str) -> int:
    """Distancia de edición (Levenshtein)."""
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _casi_igual(k1: str, k2: str, maximo: int = 2) -> bool:
    """Mismo género y el resto del nombre (epíteto y rango) a distancia de edición <= maximo."""
    g1, _, r1 = k1.partition(" ")
    g2, _, r2 = k2.partition(" ")
    return g1 == g2 and bool(r1) and bool(r2) and _lev(r1, r2) <= maximo


def _bin(k: str) -> str:
    return " ".join(k.split()[:2])


def _num(v):
    """Número de una celda de altitud; None si vacía; la cadena original si no es número."""
    if v is None or (isinstance(v, float) and math.isnan(v)) or str(v).strip() == "":
        return None
    try:
        return int(round(float(str(v).strip())))
    except ValueError:
        return str(v).strip()


def _siglas(v):
    """(firmes, dudosos, raros) de una celda Estados del Excel («DA?» = dudoso)."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return set(), set(), []
    toks = [t for t in re.split(r"[\s,;|/]+", str(v).upper().strip()) if t]
    firmes = {t for t in toks if t in SIGLAS}
    dud = {t[:-1] for t in toks if t.endswith("?") and t[:-1] in SIGLAS} - firmes
    raros = [t for t in toks if t.rstrip("?") not in SIGLAS]
    return firmes, dud, raros


def _fmt(firmes, dud=()):
    return " ".join(sorted(firmes)) + ("".join(f" {d}?" for d in sorted(dud)))


def leer_excel(path):
    import pandas as pd
    df = pd.read_excel(path, sheet_name="Hoja1")
    filas = []
    for i, r in df.iterrows():
        esp = "" if pd.isna(r["Especie"]) else " ".join(str(r["Especie"]).split())
        gen = "" if pd.isna(r.get("Genero ")) else str(r.get("Genero ")).strip()
        filas.append({
            "fila": i + 2, "familia": "" if pd.isna(r["Familia"]) else str(r["Familia"]).strip(),
            "estados_crudos": None if pd.isna(r["Estados"]) else r["Estados"],
            "alt_crudo": (_num(r["Altitud min"]), _num(r["Altitud max"])),
            "genero": gen, "especie": esp, "estados": r["Estados"],
            "alt_min": _num(r["Altitud min"]), "alt_max": _num(r["Altitud max"]),
            "endemica": r["Endemica"], "endemica_lr": r["Endemica LR"],
            "lr": [c for c in COLS_LR if c in df.columns and pd.notna(r[c]) and str(r[c]).strip() not in ("", "0", "0.0")],
            "fuera": pd.notna(r.get("PLANTA FUERA DEL CATALOGO")) and float(r.get("PLANTA FUERA DEL CATALOGO") or 0) == 1.0,
        })
    return filas


def _binomio_excel(f):
    """Nombre del Excel con el género reparado con la columna Genero («usticia» -> Justicia)."""
    toks = _norm(f["especie"]).split()
    g = f["genero"].lower()
    if toks and g and toks[0] != g and g.endswith(toks[0]):
        toks[0] = g
    return " ".join(toks)


def cargar_correcciones(sin_automaticas=False):
    out = {}
    p = CUR / "correcciones_catalogo.csv"
    if p.exists():
        with p.open(encoding="utf-8-sig", newline="") as f:
            for c in csv.DictReader(f):
                if sin_automaticas and MARCA_AUTO in (c.get("verificacion") or ""):
                    continue
                if c["aplicar"].strip().lower() == "si" and c["fila_excel"].strip().isdigit():
                    out[int(c["fila_excel"])] = c
    return out


def cargar_lista_lr():
    por_nombre = defaultdict(list)
    with LISTA_LR.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["grupo"] not in GRUPOS_VASC:
                continue
            k = _norm(r["nombre"])
            por_nombre[k].append(r)
            if len(k.split()) > 2:
                por_nombre[_bin(k)].append(r)     # una variedad evaluada cuenta para su especie
    # vía nombre aceptado (POWO): cruce ya resuelto por scripts/lista_roja_2020.py
    por_aceptado = defaultdict(list)
    aud = CUR / "auditoria_lista_roja_2020.csv"
    lista = {(r["nombre"], r["pagina"]): r for rs in por_nombre.values() for r in rs}
    if aud.exists():
        with aud.open(encoding="utf-8-sig", newline="") as f:
            for a in csv.DictReader(f):
                if a["tipo"] == "entrada_lista" and a["nombre_aceptado"] and (a["nombre_lista"], a["pagina"]) in lista:
                    por_aceptado[_norm(a["nombre_aceptado"])].append(lista[(a["nombre_lista"], a["pagina"])])
    aceptado_de = {}
    with (CUR / "auditoria_taxonomia.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["fuentes"].startswith("Nuevo Cat") or r["fuentes"].startswith("Libro Rojo"):
                aceptado_de.setdefault(_norm(r["nombre_excel"]), _norm(r["nombre_aceptado_powo"]))
    return por_nombre, por_aceptado, aceptado_de


CAMPOS_CORREGIBLES = {"estados", "altitud", "endemismo", "celda", "nombre", "familia"}
# hallazgos que por sí solos impiden corregir automáticamente (el autor decide)
MOTIVO_DUDA = {
    "catalogo_sin_estados": "el Catálogo no imprime estados para esta entrada",
    "altitud_sin_catalogo": "el Catálogo no imprime altitud para esta entrada",
    "nombre_excluido_en_catalogo": "el Catálogo solo cita el nombre entre los excluidos",
    "nombre_es_sinonimo_en_catalogo": "el Catálogo trata el nombre como sinónimo de otra especie",
    "nombre_no_hallado": "el nombre no está en el Catálogo",
}
CORR_CSV = CUR / "correcciones_catalogo.csv"
MARCA_AUTO = "corrección clara aplicada por decisión del autor"   # en la columna verificacion


def proponer_correcciones(propuestas, filas, correcciones):
    """Escribe en correcciones_catalogo.csv una corrección por fila clara, con los estados,
    la altitud y el endemismo que da el Catálogo. Si la fila ya tenía corrección, la actualiza
    (mismo id). Devuelve el nº de filas escritas."""
    with CORR_CSV.open(encoding="utf-8-sig", newline="") as fh:
        rd = csv.DictReader(fh)
        campos = list(rd.fieldnames)
        filas_csv = list(rd)
    if "endemica_corregida" not in campos:
        campos.insert(campos.index("nombre_corregido"), "endemica_corregida")
    if "familia_corregida" not in campos:
        campos.insert(campos.index("nombre_corregido"), "familia_corregida")
    por_id = {r["id"]: r for r in filas_csv}
    auto_por_fila = {int(r["fila_excel"]): r for r in filas_csv
                     if MARCA_AUTO in (r.get("verificacion") or "") and r["fila_excel"].strip().isdigit()}
    sig = max(int(r["id"][1:]) for r in filas_csv if re.fullmatch(r"C\d+", r["id"])) + 1
    excel = {f["fila"]: f for f in filas}
    n = 0
    for fila, (info, hs) in sorted(propuestas.items()):
        if not hs:
            continue
        f = excel[fila]
        tipos = sorted({h["tipo"] for h in hs}, key=lambda t: ORDEN[t])
        campos_h = {h["campo"] for h in hs}
        alt_min = alt_max = endem = ""
        if campos_h & {"altitud", "celda"}:
            alt_min, alt_max = (str(info["alt"][0]), str(info["alt"][1])) if info["alt"] else ("vacio", "vacio")
        if "endemismo" in campos_h or any(h["tipo"] == "celda_corrida" for h in hs):
            endem = str(info["endemica"])
        solo_familia = campos_h == {"familia"}
        previa = correcciones.get(fila)
        if previa and MARCA_AUTO not in (previa.get("verificacion") or ""):
            # corrección MANUAL del autor: nunca se reescribe; solo se le añade la familia clara
            if "familia" in campos_h:
                por_id[previa["id"]]["familia_corregida"] = info["familia"]
                n += 1
            continue
        r = por_id.get(previa["id"]) if previa else auto_por_fila.get(fila)
        if r is not None and r.get("aplicar") != "si":
            r["aplicar"] = "si"
            r["nota"] = re.sub(r"^Retirada \([^)]*\): .*?revision_excel_vs_catalogo\.csv\. ", "", r.get("nota") or "")
        if r is None:
            r = {k: "" for k in campos}
            r.update(id=f"C{sig:03d}", accion="familia" if solo_familia else "corregir", aplicar="si", fila_excel=str(fila), especie_excel=f["especie"],
                     estados_excel_actual=" ".join(str(f["estados_crudos"]).split()) if f["estados_crudos"] is not None else "",
                     alt_excel_actual=f"{f['alt_crudo'][0] if f['alt_crudo'][0] is not None else ''}–{f['alt_crudo'][1] if f['alt_crudo'][1] is not None else ''}")
            sig += 1
            filas_csv.append(r)
            por_id[r["id"]] = r
        else:
            r["nota"] = (r.get("nota") or "") + " Actualizada con la lectura completa del PDF."
        if r["accion"] == "familia" and not solo_familia:
            r["accion"] = "corregir"
        if r["accion"] != "familia":
            r.update(estados_corregidos=" ".join(info["estados"]), estados_dudosos=" ".join(info["dudosos"]))
        r["familia_corregida"] = info["familia"] if "familia" in campos_h else (r.get("familia_corregida") if previa else "")
        r.update(tipo_error=" ".join(tipos), pagina_catalogo=str(info["pagina"]),
                 texto_catalogo=info["texto"],
                 verificacion=(f"Cotejado con el texto del Nuevo Catálogo ({CAT}), p. {info['pagina']}, leído del PDF con "
                               "scripts/leer_catalogo_pdf.py; corrección clara aplicada por decisión del autor (2026-12-01)."))
        # en las automáticas se reescribe todo (vacío = sin cambio respecto al Excel)
        if alt_min or not previa:
            r["alt_min_corregida"], r["alt_max_corregida"] = alt_min, alt_max
        if endem or not previa:
            r["endemica_corregida"] = endem
        if not previa:
            r["nota"] = "; ".join(EXPLICA[t] for t in tipos)
        n += 1
    # correcciones automáticas anteriores que ya no son claras: se retiran (no se borran)
    retiradas = 0
    for fila, r in auto_por_fila.items():
        if fila not in propuestas and r.get("aplicar") == "si":
            r["aplicar"] = "no"
            r["nota"] = ("Retirada (revisión independiente, 2026-12-01): ya no es una corrección clara "
                         "con el lector actual del PDF; queda en revision_excel_vs_catalogo.csv. " + (r.get("nota") or ""))
            retiradas += 1
    print(f"Correcciones automáticas retiradas (ya no son claras): {retiradas}")
    with CORR_CSV.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=campos, lineterminator="\n")
        w.writeheader()
        for r in filas_csv:
            w.writerow({k: r.get(k, "") for k in campos})
    return n


def main():
    pos = [x for x in sys.argv[1:] if not x.startswith("--")]
    if not pos:
        sys.exit(__doc__)
    src = Path(pos[0])
    excel = Path(pos[1]) if len(pos) > 1 else EXCEL
    if src.suffix.lower() == ".pdf":
        from leer_catalogo_pdf import leer
        E, X = leer(str(src))
    else:
        d = json.loads(src.read_text(encoding="utf-8"))
        E, X = d["aceptados"], d["excluidos"]

    # --- índices del Catálogo --------------------------------------------------------
    por_nombre = defaultdict(list)
    for i, e in enumerate(E):
        e["i"] = i
        por_nombre[_norm(e["nombre"])].append(e)
    hijos = defaultdict(list)                       # binomio -> entradas infraespecíficas
    ultima = None
    for e in E:
        k = _norm(e["nombre"])
        if len(k.split()) > 2:
            b = _bin(k)
            # errata del libro en el binomio de la variedad («Duroia eriopila var.» bajo
            # Duroia eriophila): se asigna a la especie anterior si es casi igual
            if b not in por_nombre and ultima and _casi_igual(b, ultima):
                b = ultima
            hijos[b].append(e)
        else:
            ultima = k
    por_genero = defaultdict(list)
    for k in por_nombre:
        por_genero[k.split()[0]].append(k)
    excluido = defaultdict(list)                    # nombre excluido, o nombre al que remite «= …»
    for x in X:
        excluido[_norm(x["nombre"])].append(x)
        for m in re.finditer(r"=\s*([A-Z][a-zë\-]+ [a-zë\-]+)", x["texto"]):
            excluido[_norm(m.group(1))].append(x)

    familia_powo = {}                        # nombre del Excel -> familia aceptada en POWO (pipeline)
    with (CUR / "auditoria_taxonomia.csv").open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["fuentes"].startswith("Nuevo Cat"):
                familia_powo.setdefault(r["nombre_excel"], r["familia_aceptada_powo"].upper())
    powo_ids = defaultdict(set)              # nombre (aceptado o sinónimo en POWO/WCVP) -> ids
    flora_path = ROOT / "docs" / "data" / "flora.json"
    if flora_path.exists():
        fl = json.loads(flora_path.read_text(encoding="utf-8"))
        for sp in fl["species"]:
            powo_ids[_norm(sp[3])].add(sp[0])
        for sy in fl.get("synonyms") or []:
            powo_ids[_norm(sy[0])].add(sy[1])

    def entradas(clave):
        es = por_nombre[clave]
        if len(clave.split()) == 2 and hijos.get(clave):
            return es + hijos[clave], True
        return es, False

    def buscar(f):
        for k in (_norm(f["especie"]), _binomio_excel(f)):
            if k in por_nombre:
                return k, k != _norm(f["especie"]) and not k.startswith(_norm(f["especie"]))
        k = _binomio_excel(f)
        if not k:
            return None, False
        # errata de nombre: mismo género y <= 2 letras de diferencia en el epíteto; el más cercano
        # y sin empate. Nunca si POWO/WCVP los trata como taxones distintos (regla taxonómica).
        cands = sorted((_lev(k.partition(" ")[2], c.partition(" ")[2]), c)
                       for c in por_genero.get(k.split()[0], []) if _casi_igual(k, c))
        if not cands or (len(cands) > 1 and cands[0][0] == cands[1][0]):
            return None, False
        c = cands[0][1]
        if powo_ids.get(k) and powo_ids.get(c) and not (powo_ids[k] & powo_ids[c]):
            return None, False
        return c, True

    def otra(v, clave):
        return difflib.SequenceMatcher(None, _bin(_norm(v["nombre"])), _bin(clave)).ratio() < 0.9

    def alt_rangos(e):
        """[(min, max) completo, (min, max) sin extremos entre paréntesis] de una entrada."""
        if e.get("alt_min") is None:
            return []
        out = [(e["alt_min"], e["alt_max"])]
        nums = [int(n) for n in re.findall(r"\d+", re.sub(r"\([^)]*\)", " ", e.get("alt_texto", "")))]
        if nums:
            out.append((min(nums), max(nums)))
        return out

    correcciones = cargar_correcciones(sin_automaticas="--proponer" in sys.argv)
    lr_nombre, lr_aceptado, aceptado_de = cargar_lista_lr()
    filas = leer_excel(excel)
    estados_de_binomio = defaultdict(int)
    for f in filas:
        if any(_siglas(f["estados"])[:2]):
            estados_de_binomio[_bin(_binomio_excel(f))] += 1

    salida, c = [], Counter()

    def hallazgo(f, tipo, valor_excel="", valor_fuente="", fuente="", pagina="", nombre_fuente="",
                 nota="", texto="", corr=""):
        c[f"{CAMPO[tipo]}: {tipo}"] += 1
        salida.append({
            "fila_excel": f["fila"], "campo": CAMPO[tipo], "tipo": tipo, "explicacion": EXPLICA[tipo],
            "nombre_excel": f["especie"], "familia": f["familia"], "valor_excel": valor_excel,
            "valor_fuente": valor_fuente, "fuente": fuente, "pagina_fuente": pagina,
            "nombre_en_fuente": nombre_fuente, "nota": nota, "correccion_previa": corr,
            "texto_fuente": texto,
        })

    pdfinfo = {}                  # fila -> lo que dice el Catálogo (para proponer la corrección)
    for n, f in enumerate(filas):
        corr = correcciones.get(f["fila"])
        cid = corr["id"] if corr else ""
        # valores efectivos: los del Excel con la corrección revisada ya aplicada (igual que
        # _aplicar_correccion de build_web_data.py)
        estados_ef = f["estados"]
        if corr and corr["accion"] == "corregir":
            estados_ef = " ".join(corr["estados_corregidos"].split() + [d + "?" for d in corr["estados_dudosos"].split()])
            for campo, k in (("alt_min_corregida", "alt_min"), ("alt_max_corregida", "alt_max")):
                v = (corr.get(campo) or "").strip().lower()
                if v == "vacio":
                    f[k] = None
                elif v:
                    f[k] = int(v)
            if (corr.get("endemica_corregida") or "").strip() in ("0", "1"):
                f["endemica"] = int(corr["endemica_corregida"])
        if corr and (corr.get("familia_corregida") or "").strip():
            f["familia"] = corr["familia_corregida"].strip()

        # ---------- celdas imposibles (lo que build_web_data.py hoy «parchea») ----------
        end = f["endemica"]
        if not (end is None or (isinstance(end, float) and math.isnan(end)) or end in (0, 1, 0.0, 1.0)):
            hallazgo(f, "celda_corrida", f"Endemica = {end}", nota="Endemica solo admite 0 o 1. "
                     "Hoy el pipeline lo reinterpreta (build_web_data.py, «mask_shift»/«mask_psy»).")
        for col, v in (("Altitud min", f["alt_min"]), ("Altitud max", f["alt_max"])):
            if isinstance(v, str):
                hallazgo(f, "celda_corrida", f"{col} = «{v}»", nota="Texto en una columna numérica.")
            elif isinstance(v, int) and v > 5100:
                hallazgo(f, "altitud_x10", f"{col} = {v}", nota="Hoy el pipeline lo divide por 10.")
        if isinstance(f["alt_min"], int) and isinstance(f["alt_max"], int) and f["alt_min"] > f["alt_max"]:
            hallazgo(f, "altitud_invertida", f"{f['alt_min']}–{f['alt_max']}", nota="Hoy el pipeline los intercambia.")

        # ---------- Libro Rojo (lista publicada) ----------
        k_lr = _norm(f["especie"])
        ent_lr = lr_nombre.get(k_lr) or lr_nombre.get(_bin(_binomio_excel(f))) or []
        via = "nombre"
        if not ent_lr and aceptado_de.get(k_lr):
            ent_lr, via = lr_aceptado.get(aceptado_de[k_lr], []), "nombre aceptado en POWO"
        cat_lista = min((r["categoria"] for r in ent_lr), key=lambda x: AMENAZA.get(x, 99), default="")
        pags = ", ".join(sorted({r["pagina"] for r in ent_lr}, key=int))
        txt_lr = " | ".join(f"{r['nombre_publicado']}: {r['categoria']}{' (endémica)' if r['endemica'] == '1' else ''}, p. {r['pagina']}" for r in ent_lr)
        cat_x = min(f["lr"], key=lambda x: AMENAZA[x], default="")

        def pista_lr(cats):
            for j in range(max(0, n - 3), min(len(filas), n + 4)):
                if j == n:
                    continue
                v = filas[j]
                rs = lr_nombre.get(_norm(v["especie"])) or []
                hit = [r for r in rs if r["categoria"] in cats]
                if hit:
                    return f"posible fila corrida: el libro da {hit[0]['categoria']} a {v['especie']} (fila {v['fila']} del Excel; p. {hit[0]['pagina']})"
            return ""

        if cat_x and not ent_lr:
            hallazgo(f, "lr_no_en_lista", " ".join(f["lr"]), "", LR, nota=pista_lr(f["lr"]))
        elif cat_x and cat_x != cat_lista:
            hallazgo(f, "lr_categoria_distinta", " ".join(f["lr"]), cat_lista, LR, pags,
                     nota=f"cruce por {via}" + (f"; {pista_lr(f['lr'])}" if pista_lr(f["lr"]) else ""), texto=txt_lr)
        elif not cat_x and cat_lista in COLS_LR:
            hallazgo(f, "lr_falta_en_excel", "", cat_lista, LR, pags, nota=f"cruce por {via}", texto=txt_lr)
        end_lr_x = str(f["endemica_lr"]).strip() in ("1", "1.0")
        if ent_lr and (cat_x or end_lr_x):
            end_lista = any(r["endemica"] == "1" for r in ent_lr)
            if end_lr_x and not end_lista:
                hallazgo(f, "endemica_lr_de_mas", "1", "0", LR, pags, texto=txt_lr)
            elif end_lista and not end_lr_x:
                hallazgo(f, "endemica_lr_falta", "vacío" if str(f["endemica_lr"]) == "nan" else str(f["endemica_lr"]), "1", LR, pags, texto=txt_lr)

        if f["fuera"] or not f["especie"]:
            continue          # filas del Libro Rojo que no están en el Catálogo

        # ---------- nombre ----------
        a, ad, raros = _siglas(estados_ef)
        if raros:
            hallazgo(f, "sigla_no_valida", str(f["estados"]), nota=f"no son siglas: {' '.join(raros)}", corr=cid)
        clave, errata = buscar(f)
        if clave is None:
            k = _binomio_excel(f)
            sin = [e for e in E if f" {_bin(k)} " in f" {_norm(e['texto'])} "] if k not in excluido else []
            if k in excluido:
                en_nota = {t.rstrip("?.,;") for y in excluido[k] for t in y["texto"].replace(",", " ").split()
                           if t.rstrip("?.,;") in SIGLAS}
                if (a or ad) and (a | ad) != en_nota:
                    x = excluido[k][0]
                    hallazgo(f, "nombre_excluido_en_catalogo", _fmt(a, ad), "", CAT, x["pagina"], x["nombre"],
                             texto=" || ".join(f"{y['familia']}, p. {y['pagina']}: {y['texto']}" for y in excluido[k]))
                else:
                    c["coherente: nombre excluido en el Catálogo"] += 1
            elif sin and (a or ad):
                e = sin[0]
                hallazgo(f, "nombre_es_sinonimo_en_catalogo", _fmt(a, ad), _fmt(e["estados"], e["dudosos"]), CAT,
                         e["pagina"], e["nombre"], texto=e["texto"])
            elif sin:
                c["coherente: sinónimo en el Catálogo, sin estados en el Excel"] += 1
            else:
                hallazgo(f, "nombre_no_hallado", _fmt(a, ad))
            continue
        ents, agregado = entradas(clave)
        e0 = por_nombre[clave][0]
        # ---------- familia (POWO manda; el Catálogo es la fuente del Excel) ----------
        fam_x, fam_c = f["familia"].upper(), (e0["familia"] or "").upper()
        fam_p = familia_powo.get(f["especie"], "")
        if re.fullmatch(r"[A-Z]+AE", fam_c) and fam_x != fam_c:
            hallazgo(f, "familia_distinta", fam_x, fam_c, CAT, e0["pagina"], e0["nombre"],
                     nota=f"familia en POWO: {fam_p or '—'}", corr=cid)
        texto_cat = " || ".join(x["texto"] for x in ents)
        if errata:
            hallazgo(f, "errata_nombre_excel", f["especie"], e0["nombre"], CAT, e0["pagina"], e0["nombre"])
        vecinas = [E[j] for j in range(max(0, e0["i"] - 3), min(len(E), e0["i"] + 4)) if j != e0["i"]]

        # ---------- estados ----------
        b, bd = set(), set()
        for x in ents:
            b |= set(x["estados"]); bd |= set(x["dudosos"])
        b = {"DF" if s == "DC" else s for s in b}
        bd = {"DF" if s == "DC" else s for s in bd} - b
        con_alt = [x for x in ents if x.get("alt_min") is not None]
        if agregado and not any(x["endemica"] for x in por_nombre[clave]):
            _ends = [x["endemica"] for x in hijos[clave] if x["estados"] or x["dudosos"] or x.get("alt_min") is not None]
            ec_fila = 1 if _ends and all(_ends) else 0
        else:
            ec_fila = 1 if any(x["endemica"] for x in por_nombre[clave]) else 0
        pdfinfo[f["fila"]] = {
            "clave": clave, "estados": sorted(b), "dudosos": sorted(bd),
            "alt": (min(x["alt_min"] for x in con_alt), max(x["alt_max"] for x in con_alt)) if con_alt else None,
            "endemica": ec_fila, "pagina": e0["pagina"], "nombre": e0["nombre"], "texto": texto_cat,
            "errata_libro": any(x.get("siglas_raras") or x.get("alt_rara") for x in ents),
            "entrada_repetida": len(por_nombre[clave]) > 1, "errata_nombre": errata,
            "familia": fam_c, "familia_powo": fam_p, "familia_excel": fam_x,
            "corr_manual": cid if (corr and MARCA_AUTO not in (corr.get("verificacion") or "")) else "",
        }
        notas = [f"el libro imprime siglas inexistentes: {' '.join(x['siglas_raras'])} ({x['nombre']})" for x in ents if x.get("siglas_raras")]
        notas += [f"el libro imprime «DC» (Distrito Capital = DF) en {x['nombre']}" for x in ents if x.get("dc")]
        if agregado:
            notas.append("especie con variedades: se compara con la suma de todas")
        tx, tc = a | ad, b | bd
        tipo = None
        if tx == tc and ad != bd:
            tipo = "dudoso_sin_marca" if (bd & a) else "dudoso_de_mas"
        elif tx != tc and not tx:
            if estados_de_binomio[_bin(clave)] == 0:
                tipo = "excel_sin_estados"
            else:
                c["coherente: sin estados, los tiene otra fila del mismo binomio"] += 1
        elif tx != tc:
            vec = next((v for v in vecinas if set(v["estados"]) | set(v["dudosos"]) == tx and otra(v, clave)), None)
            if not tc:
                # El Catálogo no imprime siglas: nunca se vacían estados automáticamente (dudosa)
                tipo = "catalogo_sin_estados"
                if vec:
                    notas.append(f"posible fila corrida: coincide con la entrada vecina {vec['nombre']} (p. {vec['pagina']})")
            elif vec and len(tx) >= 2:
                tipo = "desfase_fila"
                notas.append(f"coincide con la entrada vecina {vec['nombre']} (p. {vec['pagina']}): {vec['texto']}")
            elif agregado and any(set(h["estados"]) | set(h["dudosos"]) == tx for h in ents):
                tipo = "solo_una_variedad"
            elif tx - tc and tc - tx:
                tipo = "estados_distintos"
            elif tx - tc:
                tipo = "estado_de_mas"
            else:
                tipo = "estado_falta"
            if tipo in ("estado_de_mas", "estados_distintos") and len(tx - tc) >= 2:
                p = next((v for v in vecinas if (tx - tc) <= (set(v["estados"]) | set(v["dudosos"])) and otra(v, clave)), None)
                if p:
                    notas.append(f"los estados de más están en la entrada vecina {p['nombre']} (p. {p['pagina']})")
            if tipo not in ("desfase_fila",):
                notas.insert(0, " · ".join(filter(None, [f"de más en el Excel: {' '.join(sorted(tx - tc))}" if tx - tc else "",
                                                         f"faltan en el Excel: {' '.join(sorted(tc - tx))}" if tc - tx else ""])))
        if tipo:
            hallazgo(f, tipo, _fmt(a, ad), _fmt(b, bd), CAT, e0["pagina"], e0["nombre"], "; ".join(filter(None, notas)),
                     texto_cat, cid)
        else:
            c["coherente: estados"] += 1

        # ---------- altitud ----------
        xmin, xmax = f["alt_min"], f["alt_max"]
        if not (isinstance(xmin, str) or isinstance(xmax, str)):
            if isinstance(xmin, int) and isinstance(xmax, int) and xmin > xmax:
                xmin, xmax = xmax, xmin     # ya listado como altitud_invertida
            xr = (xmin if xmin is not None else xmax, xmax if xmax is not None else xmin)
            con = [x for x in ents if x.get("alt_min") is not None]
            if con:
                full = (min(x["alt_min"] for x in con), max(x["alt_max"] for x in con))
                sin_ext = [r[-1] for r in map(alt_rangos, con)]
                validos = {full, (min(r[0] for r in sin_ext), max(r[1] for r in sin_ext))}
            vx = "" if xr[0] is None else (f"{xr[0]}" if xr[0] == xr[1] else f"{xr[0]}–{xr[1]}")
            vc = "" if not con else (f"{full[0]}" if full[0] == full[1] else f"{full[0]}–{full[1]}")
            textos_alt = "; ".join(f"{x['nombre']}: {x.get('alt_texto') or '—'}" for x in ents)
            tipo = None
            nota_a = []
            if xr[0] is None and con:
                tipo = "altitud_falta_excel"
            elif xr[0] is not None and not con:
                # El Catálogo no imprime altitud: nunca se vacía automáticamente (dudosa)
                vec = next((v for v in vecinas if v.get("alt_min") is not None and (v["alt_min"], v["alt_max"]) == xr and otra(v, clave)), None)
                tipo = "altitud_sin_catalogo"
                if vec:
                    nota_a.append(f"posible fila corrida: coincide con la entrada vecina {vec['nombre']} (p. {vec['pagina']}): {vec.get('alt_texto')}")
            elif con and xr not in validos:
                vec = next((v for v in vecinas if v.get("alt_min") is not None and (v["alt_min"], v["alt_max"]) == xr and otra(v, clave)), None)
                if xr[0] == 0 and full[0] == full[1] == xr[1]:     # patrón sistemático, antes que la coincidencia vecina
                    tipo = "altitud_unica_con_cero"
                elif vec:
                    tipo = "altitud_desfase"
                    nota_a.append(f"coincide con la entrada vecina {vec['nombre']} (p. {vec['pagina']}): {vec.get('alt_texto')}")
                elif agregado and any(xr in alt_rangos(x) for x in con):
                    tipo = "altitud_solo_una_variedad"
                else:
                    tipo = "altitud_distinta"
            if tipo:
                hallazgo(f, tipo, vx, vc, CAT, e0["pagina"], e0["nombre"], "; ".join(nota_a + [f"Catálogo: {textos_alt}"]),
                         texto_cat, cid)
            else:
                c["coherente: altitud"] += 1

        # ---------- endemismo (Catálogo) ----------
        if end in (0, 1, 0.0, 1.0) or end is None or (isinstance(end, float) and math.isnan(end)):
            ex = end in (1, 1.0)
            if agregado and not any(x["endemica"] for x in por_nombre[clave]):
                ends = [x["endemica"] for x in hijos[clave] if x["estados"] or x["dudosos"] or x.get("alt_min") is not None]
                ec = "todas" if ends and all(ends) else ("alguna" if any(ends) else "no")
            else:
                ec = "todas" if any(x["endemica"] for x in por_nombre[clave]) else "no"
            if ex and ec == "no":
                hallazgo(f, "endemica_de_mas", "1", "no dice «Endémica»", CAT, e0["pagina"], e0["nombre"], texto=texto_cat)
            elif not ex and ec == "todas":
                hallazgo(f, "endemica_falta_excel", "0" if end in (0, 0.0) else "vacío", "Endémica", CAT, e0["pagina"],
                         e0["nombre"], texto=texto_cat)
            elif ex and ec == "alguna":
                hallazgo(f, "endemica_solo_variedad", "1", "solo alguna variedad", CAT, e0["pagina"], e0["nombre"], texto=texto_cat)
            else:
                c["coherente: endemismo"] += 1

    # ---------- ¿corrección clara o dudosa? (decisión del autor: corregir con el Catálogo
    # todo lo claro y dejarle solo lo dudoso) ----------
    por_fila = defaultdict(list)
    for h in salida:
        por_fila[h["fila_excel"]].append(h)
    filas_por_clave = Counter(i["clave"] for i in pdfinfo.values())
    motivos, propuestas, propuestos = {}, {}, set()   # propuestos: id() de los hallazgos ya corregibles
    for fila, hs in por_fila.items():
        datos = [h for h in hs if h["campo"] in CAMPOS_CORREGIBLES and h["campo"] != "familia"]
        fams = [h for h in hs if h["campo"] == "familia"]
        if not datos and not fams:
            continue
        info = pdfinfo.get(fila)
        m, mf = [], []          # dudas de los datos (estados, altitud, endemismo) / de la familia
        if info is None:
            m.append("el nombre no se encuentra como entrada aceptada del Catálogo")
        else:
            m += [MOTIVO_DUDA[h["tipo"]] for h in datos if h["tipo"] in MOTIVO_DUDA]
            if any(h["tipo"] == "sigla_no_valida" for h in datos) and not (info["estados"] or info["dudosos"]):
                m.append("la celda Estados del Excel tiene texto que no es una sigla y el Catálogo no imprime estados")
            if info["errata_libro"]:
                m.append("el propio Catálogo tiene una errata en esta entrada (sigla inexistente o altitud imposible)")
            if info["entrada_repetida"]:
                m.append("el nombre aparece dos veces como entrada del Catálogo")
            if filas_por_clave[info["clave"]] > 1:
                m.append("varias filas del Excel corresponden a esta misma entrada del Catálogo")
            if info["errata_nombre"] and any(h["campo"] != "nombre" for h in datos):
                m.append("el nombre del Excel no es idéntico al del Catálogo y además difieren los datos")
            if info["corr_manual"] and any(h["campo"] != "nombre" for h in datos):
                m.append(f"difiere de tu corrección manual {info['corr_manual']}: decide tú (no se cambia sola)")
            # la familia se decide aparte: POWO manda, el Catálogo es la fuente de la transcripción
            if fams and not info["familia_powo"]:
                mf.append("familia: el nombre no cruza con POWO, no se puede confirmar cuál es la correcta")
            elif fams and info["familia_powo"] == info["familia_excel"]:
                mf.append("familia: POWO coincide con el Excel y no con el Catálogo")
        ok = ([h for h in datos if h["campo"] != "nombre"] if not m else []) + (fams if (info and not mf) else [])
        if m or mf:
            motivos[fila] = {"datos": "; ".join(dict.fromkeys(m)), "familia": "; ".join(dict.fromkeys(mf))}
        if ok:
            propuestas[fila] = (info, ok)
            propuestos.update(id(h) for h in ok)
    for h in salida:
        mot = motivos.get(h["fila_excel"]) or {}
        h["motivo_revision"] = ((mot.get("familia") if h["campo"] == "familia" else mot.get("datos")) or
                                ("informativo: la web ya no usa esta columna del Excel (usa la lista publicada)"
                                 if h["campo"] in ("libro_rojo", "endemica_lr") else
                                 "errata de nombre: la web ya la resuelve con POWO/WCVP; corrígela en el Excel si quieres"
                                 if h["tipo"] == "errata_nombre_excel" else ""))
    if "--proponer" in sys.argv:
        n = proponer_correcciones(propuestas, filas, correcciones)
        print(f"Correcciones claras escritas en data-curacion/correcciones_catalogo.csv: {n} filas del Excel")
        print("Vuelve a ejecutar el script sin --proponer para ver solo lo que queda por revisar.")
        return
    # la revisión deja solo lo que necesita al autor (lo claro ya está en correcciones_catalogo.csv)
    salida = [h for h in salida if id(h) not in propuestos]
    if "--con-libro-rojo" not in sys.argv:
        salida = [h for h in salida if h["campo"] not in ("libro_rojo", "endemica_lr")]
    c = Counter(f"{h['campo']}: {h['tipo']}" for h in salida) + Counter({k: v for k, v in c.items() if k.startswith("coherente")})
    c["pendiente: corrección clara aún no escrita (usa --proponer)"] = len(propuestas)

    salida.sort(key=lambda s: (ORDEN[s["tipo"]], s["fila_excel"]))
    campos = list(salida[0]) + ["decision", "nota_autor"]
    with OUT.open("w", encoding="utf-8-sig", newline="") as fh:
        fh.write(f"# Revisión del Excel base contra sus fuentes impresas: Nuevo Catálogo ({CAT}) y lista roja "
                 f"publicada ({LR}). Generado por scripts/auditar_excel_vs_catalogo.py. "
                 "Columna «decision»: corregir | mantener | revisar.\n")
        w = csv.DictWriter(fh, fieldnames=campos, lineterminator="\n")
        w.writeheader()
        for s in salida:
            w.writerow({**s, "decision": "", "nota_autor": ""})
    print(f"Filas del Excel: {len(filas):,}")
    for k, v in sorted(c.items()):
        print(f"  {k:70s} {v:,}")
    print(f"-> {OUT.relative_to(ROOT)} ({len(salida)} hallazgos)")


if __name__ == "__main__":
    main()
