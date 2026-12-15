# -*- coding: utf-8 -*-
"""
especies_por_lugar.py: saca de un texto corrido los nombres de especie que una obra sitúa en cada lugar.
Lo usan los lectores de capítulos que describen la vegetación sitio por sitio (transcribir_huber_1995_vegetacion.py,
transcribir_llanos_2007_vegetacion.py). Qué fragmento corresponde a qué lugar se decide a mano en cada lector.
"""
import csv
import io
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def cargar_generos():
    """{género: {epítetos}} de la WCVP local (todos los nombres de especie, también sinónimos)."""
    ruta = next(p for p in (ROOT / "data-wcvp/wcvp.zip", ROOT / "data-wcvp/wcvp (3).zip") if p.exists())
    out = {}
    with zipfile.ZipFile(ruta) as z:
        nom = next(n for n in z.namelist() if re.search(r"(names|taxon)\.(csv|txt)$", n))
        with z.open(nom) as fh:
            for r in csv.DictReader(io.TextIOWrapper(fh, "utf-8"), delimiter="|"):
                g = (r.get("genus") or "").strip()
                e = (r.get("species") or r.get("specificepithet") or r.get("specificEpithet") or "").strip()
                if g and e:
                    out.setdefault(g, set()).add(e)
    return out


def extraer(t, pag, bloques, generos, excluir, impresas):
    """Filas [página, nombre, estados, lugar] de cada bloque (principio, final, lugar, estados).
    t = texto corrido; pag[i] = página del carácter i.
    Solo cuentan nombres de la WCVP o las grafías declaradas en `impresas`; el resto se devuelve para revisarlo."""
    for n in impresas:
        generos.setdefault(n.split()[0], set())
    filas, vistos, raros = [], set(), []
    for ini, fin, lugar, est in bloques:
        i = t.find(ini)
        if i < 0:
            raise SystemExit(f"No se halla el principio: «{ini}»")
        if t.count(ini) > 1:
            print(f"  [aviso] «{ini[:50]}» aparece {t.count(ini)} veces; se usa la primera")
        j = t.find(fin, i + len(ini) // 2)
        if j < 0:
            raise SystemExit(f"No se halla el final: «{fin}»")
        if j - i > 8000:
            raise SystemExit(f"Fragmento demasiado largo ({j - i}): «{ini}»")
        frag, ultimo = t[i:j], {}
        # género abreviado: el último género nombrado con esa inicial, también antes del fragmento
        for m in re.finditer(r"\b[A-Z][a-zë]+\b", t[max(0, i - 2500):i]):
            if m[0] in generos:
                ultimo[m[0][0]] = m[0]
        for m in re.finditer(r"\b([A-Z][a-zë]+|[A-Z]\.)(?: ((?:cf\. )?[a-z][a-z-]{2,})((?: (?:subsp|var)\. [a-z]+)?))?", frag):
            g, ep, infra = m[1], m[2], m[3] or ""
            if g.endswith("."):
                g = ultimo.get(g[0])
            elif g in generos:
                ultimo[g[0]] = g
            if not ep or ep in ("spp", "species") or g not in generos:
                continue
            if ep.replace("cf. ", "") not in generos[g] and f"{g} {ep}" not in impresas:
                raros.append((f"{g} {ep}", pag[i + m.start()]))
                continue
            n = f"{g} {ep}{infra}"
            if any((l, f"{g} {ep}") in excluir for l in ("*", lugar)) or (lugar, n) in vistos:
                continue
            vistos.add((lugar, n))
            filas.append([pag[i + m.start()], n, est, lugar])
    return filas, vistos, raros
