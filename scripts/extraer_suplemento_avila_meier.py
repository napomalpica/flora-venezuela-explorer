# -*- coding: utf-8 -*-
"""
extraer_suplemento_avila_meier.py
=================================
Lista de especies del suplemento a la «Flora del Ávila» (Steyermark & Huber 1978) en
  Meier, W. 2004. Flora y vegetación del Parque Nacional El Ávila (Venezuela, Cordillera de la
  Costa), con especial énfasis en los bosques nublados. Freiburg. Parte II, pp. 237-464.

Cada entrada empieza con el nombre de la especie en negrita (p. 233). La tipografía dice qué es
(«Explicación de abreviaciones y símbolos», p. 234):
  - negrita: observación sobre una especie ya citada en la Flora del Ávila;
  - negrita cursiva: nombre aceptado que cambia respecto de la Flora del Ávila;
  - cursiva sin negrita: nombre NO aceptado de la Flora del Ávila (sinónimo, error de
    determinación) → no se toma;
  - signos delante del nombre: «*» nuevo para el parque, «**» nuevo para la Cordillera de la
    Costa, «***» nuevo para Venezuela, «****» nuevo para Suramérica, «*****» nuevo para la
    ciencia (se anotan) y «[*]» especie hallada FUERA del parque, cerca de su límite → no se toma.
Los nombres de género solos («Adiantum L. (Pteridaceae)») no son entradas, ni los rótulos en negrita
de tablas y párrafos («Forma de vida», «Nervio medio de las hojas»): la primera palabra tiene que ser
un género de la WCVP (o estar a ≤ 2 letras de uno, grafía de la obra) y la segunda un epíteto.
Se escribe el nombre y el autor separados (en el PDF el autor va pegado al epíteto: «Adiantum
raddianumPresl»), sin la cita de la publicación.
Las entradas «vel aff.» (determinación dudosa: Micropolypodium truncicola, Dendrophthora basiandra,
Ficus richteri) no se escriben.

La obra no separa las especies por estado: el parque pertenece al Distrito Federal (vertiente sur
hasta la quebrada Chacaíto y vertiente norte hasta Chuspa; hoy Distrito Capital y La Guaira) y a
Miranda (resto), p. 5. `estados` queda vacío (= los de la obra, DF MI). Sin altitud por especie.

Salida: data-fuentes/regionales/csv/avila_meier_2004.csv (formato de compilar_regionales.py).

Uso:
  python scripts/extraer_suplemento_avila_meier.py [pdf] [--salida ruta.csv]
"""
from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

import pymupdf
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PDF = (ROOT / "data-fuentes" / "biblioteca_referencia" / "literatura_cientifica_ve"
       / "Meier_2004_Flora_vegetacion_Parque_Nacional_El_Avila_Cordillera_Costa.pdf")
SALIDA = ROOT / "data-fuentes" / "regionales" / "csv" / "avila_meier_2004.csv"
COLS_OUT = ["nombre_original", "estados", "alt_min", "alt_max", "notas"]
CITA = "Meier 2004"

PDF_INICIO, PDF_FIN = 247, 474      # suplemento: pp. 237-464 impresas
DESFASE = 10                        # página impresa = página del PDF − 10
SIGNOS = {"*": "reporte nuevo para el Parque Nacional El Ávila",
          "**": "reporte nuevo para la Cordillera de la Costa",
          "***": "reporte nuevo para Venezuela",
          "****": "reporte nuevo para Suramérica",
          "*****": "reporte nuevo para la ciencia"}
WCVP_ZIP = ROOT / "data-wcvp" / "wcvp (3).zip"
# palabras que siguen a una mayúscula en los rótulos de tablas y párrafos en negrita («Forma de vida»)
NO_EPITETO = {"de", "del", "la", "las", "los", "en", "por", "sobre", "y", "vs", "subg", "medio", "alargado"}
NOMBRE = re.compile(r"^([A-Z][a-zë]+)\s+(×\s?)?([a-z][a-z\-ë]+)((?:\s+(?:var|subsp|ssp|f)\.\s+[a-z\-]+)?)")


def generos_wcvp() -> set[str]:
    with zipfile.ZipFile(WCVP_ZIP) as z, z.open("wcvp_names.csv") as fh:
        cab = fh.readline().decode("utf-8").rstrip("\r\n").split("|")
        i = cab.index("genus")
        return {ln.decode("utf-8").split("|")[i] for ln in fh}


def _dist(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def es_genero(g: str, generos: set[str]) -> bool:
    """Género de la WCVP, o a ≤ 2 letras de uno con la misma inicial (grafía de la obra, que
    resuelve grafias_obras_regionales.py). Descarta los rótulos en negrita de tablas («Nervio medio»)."""
    return g in generos or any(h[0] == g[0] and abs(len(h) - len(g)) <= 2 and _dist(g, h) <= 2 for h in generos)


def entradas(pdf: Path):
    doc = pymupdf.open(pdf)
    for i in range(PDF_INICIO, PDF_FIN + 1):
        for b in doc[i - 1].get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                spans = [s for s in l["spans"] if s["text"].strip()]
                if not spans:
                    continue
                pre = ""
                while spans and re.fullmatch(r"\s*\[?\*+\]?\s*", spans[0]["text"]):
                    pre += spans[0]["text"].strip()
                    spans = spans[1:]
                if not spans or "Bold" not in spans[0]["font"]:
                    continue                                   # no negrita: no es entrada aceptada
                texto = "".join(s["text"] for s in spans).strip()
                m = NOMBRE.match(texto)
                if (not m or m.group(3) in ("sp", "spp", "cf", "aff") or m.group(3) in NO_EPITETO
                        or texto[m.end(3):m.end(3) + 1] in tuple("áéíóúñü")):   # palabra cortada: «Otras gramíneas»
                    continue
                negrita = "".join(s["text"] for s in spans if "Bold" in s["font"]).strip()
                if len(negrita.split()) < 2:                   # solo el género en negrita
                    continue
                yield i - DESFASE, pre, texto


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf", nargs="?", default=str(PDF))
    ap.add_argument("--salida", default=str(SALIDA))
    a = ap.parse_args()

    generos = generos_wcvp()
    filas, fuera, vistos, descartes, dudosas = [], [], set(), [], []
    for pag, pre, texto in entradas(Path(a.pdf)):
        if pre.startswith("["):
            fuera.append((pag, texto))
            continue
        if re.search(r"\bvel\.?\s+aff\b", texto):          # «vel aff.»: determinación dudosa, no se usa
            dudosas.append((pag, texto))
            continue
        m = NOMBRE.match(texto)
        if not es_genero(m.group(1), generos):
            # género y epíteto pegados en el PDF («Piperamalago», p. 424): se separan solo si la
            # palabra empieza por un único género de la WCVP
            pal = texto.split()[0]
            pref = [g for g in generos if len(g) >= 4 and pal.startswith(g) and pal[len(g):].islower()]
            if len(pref) == 1:
                texto = pref[0] + " " + texto[len(pref[0]):]
                m = NOMBRE.match(texto)
        if not m or not es_genero(m.group(1), generos):
            descartes.append((pag, texto))
            continue
        clave = re.sub(r"\s+", " ", m.group(0)).strip()     # solo el nombre: el autor va pegado en el PDF
        if clave in vistos:
            continue
        vistos.add(clave)
        notas = [f"{CITA}, p. {pag}"]
        if pre in SIGNOS:
            notas.append(SIGNOS[pre] + " según la obra")
        # autor (separado del epíteto, al que va pegado en el PDF), hasta la cita de la publicación:
        # sirve para resolver homónimos de la WCVP (regla 8, compilar_regionales.py)
        autor = re.split(r",| in ", texto[m.end():], maxsplit=1)[0].strip()
        filas.append({"nombre_original": f"{clave} {autor}".strip(), "estados": "", "alt_min": "", "alt_max": "",
                      "notas": " · ".join(notas)})
    with open(a.salida, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS_OUT)
        w.writeheader()
        w.writerows(filas)
    print(f"{len(filas)} especies del suplemento -> {a.salida}")
    print(f"{len(fuera)} halladas fuera del parque («[*]», no se escriben):")
    for p, t in fuera:
        print(f"    p. {p}: {t[:80]}")
    print(f"{len(dudosas)} con «vel aff.» (determinación dudosa; no se escriben):")
    for p, t in dudosas:
        print(f"    p. {p}: {t[:80]}")
    print(f"{len(descartes)} líneas en negrita cuyo «género» no es de la WCVP (rótulos; no se escriben):")
    for p, t in descartes:
        print(f"    p. {p}: {t[:80]}")


if __name__ == "__main__":
    main()
