# -*- coding: utf-8 -*-
"""
nombres_cuestionados.py
=======================
Única definición de los nombres cuya presencia en Venezuela cuestiona la bibliografía
(decisión del autor, 2026-12-12: «si tenemos bibliografía posterior a 2008 que afirma que el nombre
está mal aplicado, debemos señalarlo … seguir las revisiones taxonómicas»).

Dos fuentes de afirmaciones, cada una con su obra, página y año:

  1. Nuevo Catálogo (Hokche et al. 2008), sección «Sinónimos y nombres excluidos»: los nombres que no
     son simples sinónimos y cuya frase niega la presencia («no presente en Venezuela», «restringida a…»,
     «determinación errónea», «auct. non», …: clase «excluida») o la pone en duda («registro dudoso»,
     «posible error de identificación», «su presencia no ha sido verificada»…: clase «dudosa»).
     Archivos: data-curacion/catalogo_2008_pdf_excluidos.csv (angiospermas, del PDF) y
     catalogo_2008_escaneo_excluidos.csv (pteridófitos, licófitos y gimnospermas, del escaneo).
     Las demás frases (cultivada, nom. nud., inédita, error de escritura, «aquí tratada como»…) no
     cuestionan la presencia de la especie y no se usan.
  2. Revisiones taxonómicas: filas de data-curacion/protologos_ubicacion.csv con evidencia
     «revisión: nombre mal aplicado en Venezuela», «revisión: excluida de la flora de Venezuela» o
     «revisión: presencia dudosa en Venezuela» (clase «dudosa»: solo una nota).
  3. WCVP/POWO, solo los nombres que decide el autor (2026-12-29): una obra los cita en Venezuela y Kew
     los da únicamente en otra región del mundo (data-curacion/nombres_fuera_de_area.csv; clase
     «fuera_de_area»).

El cruce de los nombres del Catálogo con la WCVP lo hace build_web_data.py (calcular, con el
resolutor ya cargado: nombre exacto, sin parecidos; el autor impreso decide los homónimos; una grafía
del libro que la WCVP no tiene, con la de catalogo_2008_grafias_cuestionados.csv, revisada a mano) y lo
escribe en data-curacion/catalogo_2008_nombres_cuestionados.csv. La regla cronológica (una
afirmación firme —excluida, mal aplicado— anula como respaldo a las fuentes anteriores o del mismo
año que citan el nombre; una obra posterior que lo documenta vuelve a contar) la aplica
scripts/auditar_respaldo_especies.py. Un registro dudoso no anula ninguna obra: solo impide que el
herbario baste para el nivel 2 (CLASES_FIRMES; decisión del autor, 2026-12-12).
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

import citas

ROOT = Path(__file__).resolve().parents[1]
CUR = ROOT / "data-curacion"
EXCLUIDOS_CSV = [CUR / "catalogo_2008_pdf_excluidos.csv", CUR / "catalogo_2008_escaneo_excluidos.csv"]
SALIDA_CSV = CUR / "catalogo_2008_nombres_cuestionados.csv"
# Grafías del Catálogo que la WCVP escribe de otra forma («Anthurium walujewi» = A. walujewii), una a una:
# misma familia y mismo autor. `decision` = rechazar anula la unión.
GRAFIAS_CSV = CUR / "catalogo_2008_grafias_cuestionados.csv"
MOTIVO_GRAFIA = "grafía del Catálogo"
PROTOLOGOS_CSV = CUR / "protologos_ubicacion.csv"
FUERA_DE_AREA_CSV = CUR / "nombres_fuera_de_area.csv"

ANIO_CATALOGO = 2008
EVIDENCIA_REVISION = {
    "revisión: nombre mal aplicado en Venezuela": "mal_aplicado",
    "revisión: excluida de la flora de Venezuela": "excluida",
    "revisión: presencia dudosa en Venezuela": "dudosa",
}
# Clases de afirmación (las mismas en el Catálogo y en las revisiones); texto llano para la web en
# config.js → NOMBRES_CUESTIONADOS
CLASES = ("excluida", "mal_aplicado", "dudosa", "fuera_de_area")
# Firmes: niegan la presencia y llevan al nivel 4 de respaldo, con la regla cronológica. «dudosa» (el
# Catálogo no pudo confirmar el registro) solo impide que el herbario baste para el nivel 2: la especie
# queda en el nivel 3 si nada más la documenta (decisión del autor, 2026-12-12).
CLASES_FIRMES = ("excluida", "mal_aplicado", "fuera_de_area")

# Frases del Catálogo. «excluida» se evalúa antes que «dudosa» («registro dudoso (VEN), no presente en
# Venezuela» niega la presencia); «posible/probablemente error de identificación» es duda, no exclusión.
_DUDA = re.compile(
    r"excluida o dudosa|registros? dudosos?|(?:posibles?|probablemente|probable) errore?s? de (?:identificaci|determinaci)"
    r"|no ha sido verificada|sin verificar|identidad incierta|no bien definida|requiere confirmaci|debe ser confirmada"
    r"|no puede ser confirmada|sin registro certero|presencia (?:en Venezuela )?(?:es )?(?:incierta|dudosa)"
    r"|probable su presencia|es posible su presencia|no existe silvestre en Venezuela", re.I)
_EXCLUSION = re.compile(
    r"no (?:est[áa] )?presente en ?(?:Venezuela|(?:Sur ?)?Am[ée]rica|el pa[íi]s)|no crece en Venezuela|no se encuentra en (?:Venezuela|el pa[íi]s)"
    r"|no (?:ha sido )?reportada (?:para|de|en) Venezuela|no conocida (?:para|de|en) Venezuela"
    r"|excluida (?:de Venezuela|de la flora|para (?:el pa[íi]s|Venezuela))|restringid[ao]s? (?:a|al) |presente s[óo]lo en"
    r"|especie (?:mesoamericana|centroamericana|del Paleotr|de Brasil|de Colombia|end[ée]mica (?:de|del|a) (?!Venezuela))"
    r"|reportada (?:para|de|en) (?!Venezuela)[A-ZÁÉÍÓÚ]"
    r"|(?<!posible )(?<!probable )(?<!probablemente )errore?s? de (?:identificaci|determinaci)"
    r"|determinaci(?:ón|ones) err[óo]neas?|registros? err[óo]neos?|reporte err[óo]neo|identificaci(?:ón|ones) err[óo]neas?"
    r"|mal aplicad|err[óo]neamente aplicad|auct\.,? non|sensu auct|m[áa]s correctamente referible", re.I)


def clase_texto(texto: str) -> str:
    """«excluida», «dudosa» u «otra» (la frase no cuestiona la presencia) para una línea del Catálogo.
    Solo se mira la parte que sigue al nombre (tras la primera coma), salvo «auct. non», que va pegado."""
    t = re.sub(r"\s+", " ", texto or "")
    if re.search(r"\bauct\.,? non\b|\bsensu auct", t):
        return "excluida"
    resto = t.split(",", 1)[1] if "," in t else ""
    if re.search(r"excluida o dudosa", resto, re.I):
        return "dudosa"
    if _EXCLUSION.search(resto):
        return "excluida"
    if _DUDA.search(resto):
        return "dudosa"
    return "otra"


def autor_impreso(nombre: str, texto: str) -> str:
    """Autor que imprime el Catálogo tras el nombre (vacío si «—»): solo para desempatar homónimos."""
    t = re.sub(r"\s+", " ", texto or "")
    partes = nombre.split()
    m = re.match(re.escape(partes[0]) + r"\s+" + re.escape(partes[1]) + r"\s+(.*)", t)
    if not m:
        return ""
    resto = m.group(1)
    if len(partes) > 2:   # «… var. y Autor»: el autor del infraespecífico
        m2 = re.search(re.escape(partes[2]) + r"\s+" + re.escape(partes[3]) + r"\s+(.*)", resto)
        resto = m2.group(1) if m2 else ""
    autor = re.split(r"\s*[,=]\s*|\s+auct\.|\s+sensu\b", resto, maxsplit=1)[0].strip()
    return "" if autor.startswith(("—", "sensu", "auct")) else autor


def leer_excluidos() -> list[dict]:
    """Nombres excluidos del Catálogo cuya frase cuestiona la presencia (clase excluida o dudosa)."""
    filas, vistos = [], set()
    for path in EXCLUIDOS_CSV:
        if not path.exists():
            raise SystemExit(f"[ERROR] Falta {path.relative_to(ROOT)} (ver scripts/nombres_cuestionados.py)")
        with path.open(encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(line for line in fh if not line.startswith("#")):
                c = clase_texto(r["texto"])
                clave = (r["nombre"], r["pagina"], r["texto"])
                if clave in vistos:
                    raise SystemExit(f"[ERROR] {path.name}: nombre excluido repetido: {r['nombre']}, p. {r['pagina']}")
                vistos.add(clave)
                if c != "otra":
                    filas.append({**r, "clase": c, "autor": autor_impreso(r["nombre"], r["texto"])})
    return filas


def leer_grafias() -> dict[tuple[str, str], str]:
    """(nombre impreso, página) → grafía de la WCVP. Se detiene si una fila no corresponde a ningún nombre."""
    impresos = {(r["nombre"], r["pagina"]) for r in leer_excluidos()}
    out = {}
    with GRAFIAS_CSV.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            clave = (r["nombre_catalogo"], r["pagina"])
            if clave not in impresos or clave in out or not r["nombre_wcvp"].strip() or r["decision"] not in ("", "rechazar"):
                raise SystemExit(f"[ERROR] {GRAFIAS_CSV.name}: fila no válida: {r['nombre_catalogo']}, p. {r['pagina']}")
            if r["decision"] != "rechazar":
                out[clave] = r["nombre_wcvp"].strip()
    return out


def nombres_a_resolver() -> set[str]:
    """Nombres (y sus binomios) que build_web_data.py debe indexar al cargar la WCVP."""
    out = set(leer_grafias().values())
    for r in leer_excluidos():
        out.add(r["nombre"])
        out.add(" ".join(r["nombre"].split()[:2]))
    return out


def calcular(backbone, overrides) -> int:
    """Cruza cada nombre cuestionado del Catálogo con la WCVP (nombre exacto, sin parecidos; el autor
    impreso desempata homónimos) y escribe SALIDA_CSV. Una variedad o subespecie solo se aplica si la
    WCVP la lleva a una especie distinta de la de su binomio (la exclusión de una variedad no dice nada
    de la especie); si no, queda en el archivo con `aplica` = no."""
    salida = []
    grafias = leer_grafias()
    for r in leer_excluidos():
        nombre, fam = r["nombre"], r["familia"]
        grafia = grafias.get((nombre, r["pagina"]))
        res = backbone.resolver(grafia or nombre, fam, overrides=overrides, allow_fuzzy=False, autor=r["autor"])
        especie = res["acc"]["name"] if res["matched"] and res["acc"] else ""
        pid = res["acc"]["powo_id"] if res["matched"] and res["acc"] else ""
        aplica, motivo = bool(pid), "" if pid else "sin nombre exacto en la WCVP"
        if grafia:
            if not pid:
                raise SystemExit(f"[ERROR] {GRAFIAS_CSV.name}: «{grafia}» no está en la WCVP")
            motivo = f"{MOTIVO_GRAFIA}: la WCVP escribe {grafia}"
        if pid and len(nombre.split()) > 2:
            b = backbone.resolver(" ".join(nombre.split()[:2]), fam, overrides=overrides, allow_fuzzy=False)
            if b["matched"] and b["acc_id"] == res["acc_id"]:
                aplica, motivo = False, "variedad o subespecie de la misma especie: no cuestiona la especie"
        salida.append([nombre, r["grupo"], fam, r["pagina"], r["clase"], res.get("wcvp_status", ""),
                       especie, pid, "si" if aplica else "no", motivo, r["texto"]])
    with SALIDA_CSV.open("w", encoding="utf-8", newline="") as fh:
        fh.write("# Nombres que el Nuevo Catálogo (Hokche et al. 2008) cita en «Sinónimos y nombres excluidos» con una "
                 "frase que niega (excluida) o pone en duda (dudosa) su presencia en Venezuela, y la especie de la WCVP "
                 "a la que lleva el nombre exacto. Generado por scripts/build_web_data.py con "
                 "scripts/nombres_cuestionados.py; lo lee scripts/auditar_respaldo_especies.py.\n")
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["nombre_catalogo", "grupo", "familia_catalogo", "pagina", "clase", "estatus_wcvp",
                    "especie_wcvp", "powo_id", "aplica", "motivo", "texto"])
        w.writerows(sorted(salida, key=lambda x: (x[0], x[3])))
    n = sum(1 for s in salida if s[8] == "si")
    print(f"  Catálogo: {len(salida)} nombres excluidos o dudosos ({n} llevan a una especie de la WCVP) → "
          f"{SALIDA_CSV.name}")
    return n


def anio_de_cita(cita: str) -> int | None:
    """Año de publicación de una cita en estilo botánico («Apellido, I. 2011. Título…»); si la cita
    da el año impreso y el real («2023 [2025]»), el real."""
    m = re.search(r"\b(1[5-9]\d\d|20\d\d)[a-z]?(?:\s*\[(\d{4})\])?\.", cita or "")
    if not m:
        return None
    return int(m.group(2) or m.group(1))


def afirmaciones() -> dict[str, list[dict]]:
    """powo_id → afirmaciones que cuestionan la presencia, cada una con clase, obra, año, página y texto.
    Las del Catálogo solo si `aplica` = si en SALIDA_CSV."""
    out: dict[str, list[dict]] = {}
    if SALIDA_CSV.exists():
        with SALIDA_CSV.open(encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(line for line in fh if not line.startswith("#")):
                if r["aplica"] == "si":
                    out.setdefault(r["powo_id"], []).append({
                        "clase": r["clase"], "obra": "catalogo", "anio": ANIO_CATALOGO,
                        "pagina": r["pagina"], "texto": r["texto"], "nombre": r["nombre_catalogo"],
                        "grafia": r["motivo"].startswith(MOTIVO_GRAFIA)})
    with PROTOLOGOS_CSV.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            c = EVIDENCIA_REVISION.get(r["evidencia"])
            if c and not r["estados"].strip():
                anio = anio_de_cita(r["cita"])
                if anio is None:
                    raise SystemExit(f"[ERROR] protologos_ubicacion.csv: sin año en la cita de {r['nombre_aceptado']}")
                out.setdefault(r["powo_id"], []).append({
                    "clase": c, "obra": r["cita"], "anio": anio, "pagina": r["pagina"],
                    "texto": citas.nota_publica(r["nota"]), "nombre": r["nombre_aceptado"]})
    with FUERA_DE_AREA_CSV.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(line for line in fh if not line.startswith("#")):
            if not (r["powo_id"] and r["anio"].isdigit() and r["texto"].strip() and r["decision"].strip()):
                raise SystemExit(f"[ERROR] {FUERA_DE_AREA_CSV.name}: fila incompleta: {r['nombre_wcvp']}")
            out.setdefault(r["powo_id"], []).append({
                "clase": "fuera_de_area", "obra": "wcvp", "anio": int(r["anio"]), "pagina": "",
                "texto": r["texto"], "nombre": r["nombre_wcvp"]})
    return out
