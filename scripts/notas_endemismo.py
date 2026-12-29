# -*- coding: utf-8 -*-
"""
notas_endemismo.py
==================
Nota de curación para las especies que una obra nacional da como endémicas de Venezuela,
pero que POWO/WCVP registra como nativas también fuera del país.

Regla (decisión del autor): POWO manda. Si POWO/WCVP registra la especie fuera de
Venezuela, NO se cuenta como endémica (veto de build_web_data.py). La ficha lo explica con
una nota que dice qué obra la cita como endémica, en qué página, y en qué áreas la registra
WCVP. Todo sale de las fuentes principales:

  - Nuevo Catálogo de la Flora Vascular de Venezuela (Hokche et al. 2008): data-curacion/catalogo_2008_endemicas.csv,
    entradas que el PDF del Catálogo da como «Endémica» (scripts/leer_catalogo_pdf.py).
  - Libro Rojo (Huérfano et al. 2020): asterisco de la lista publicada; lo calcula
    scripts/lista_roja_2020.py con su cruce de nombres y lo deja en payload["_endemica_libro"].
  - Áreas nativas de WCVP: docs/explorador/data/wcvp.json (nombres de área de la WCVP), con sus
    ids traducidos por powo_id si se generó con el flora.json anterior (ver _wcvp).
  - Listas nacionales de Colombia y Brasil (scripts/listas_paises_vecinos.py): si registran la
    especie como nativa, la nota lo añade con su cita y sus departamentos o estados. Solo cita de
    apoyo: no cambia nada (POWO manda).

Una variedad o subespecie endémica no hace endémica a la especie: la nota lo dice tal
cual («da como endémica su variedad X»), sin atribuir el endemismo a la especie.

Uso: lo llama build_web_data.py y `python scripts/lista_roja_2020.py`.
"""
from __future__ import annotations

import csv
import json
import os
import re
from collections import defaultdict

import listas_paises_vecinos
from territorio import AREAS_VENEZUELA, FLAG_DUDOSA, nombre_area

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CAT_CSV = os.path.join(BASE_DIR, "data-curacion", "catalogo_2008_endemicas.csv")
AUD_TAX = os.path.join(BASE_DIR, "data-curacion", "auditoria_taxonomia.csv")
WCVP_JSON = os.path.join(BASE_DIR, "docs", "explorador", "data", "wcvp.json")
I_ID, I_NAME, I_NOTA = 0, 3, 16
REF_CAT, REF_LR = "Hokche et al. 2008", "Huérfano et al. 2020"
# notas antiguas, genéricas, que esta nota sustituye
NOTAS_VIEJAS = re.compile(r"\s*(\|\s*)?(Reportada históricamente como endémica en fuentes nacionales[^|]*"
                          r"|Endemismo: [^|]*Siguiendo a POWO[^|]*)")


def _k(t):
    return re.sub(r"\s+", " ", str(t or "")).strip().lower()


INFRA = re.compile(r"\s+(var\.|subsp\.|f\.)\s+\S+.*$")   # misma regla que lista_roja_2020.py


def _es_infra(n):
    return bool(re.search(r"\s(var\.|subsp\.|f\.)\s", f" {n} "))


FLORA_JSON = os.path.join(BASE_DIR, "docs", "data", "flora.json")


def _wcvp(payload=None):
    """Áreas WCVP por id de especie del payload que se está generando.

    wcvp.json lo escribe build_explorador_data.py DESPUÉS de build_web_data.py, así que puede
    llevar los ids del flora.json anterior (sello meta.flora_hash). Si el sello no es el del
    payload, se traducen sus ids por powo_id con el flora.json anterior, que sigue en disco
    mientras build_web_data.py no lo reescribe. Si tampoco coincide con ese, se detiene: una nota
    con las áreas de otra especie es peor que ninguna."""
    if not os.path.exists(WCVP_JSON):
        return [], {}
    with open(WCVP_JSON, encoding="utf-8") as f:
        w = json.load(f)
    h_w = (w.get("meta") or {}).get("flora_hash")
    h_p = ((payload or {}).get("meta") or {}).get("flora_hash")
    if not h_p or h_w == h_p:
        return w["areas"], w["taxa"]
    from flora_hash import flora_hash
    previo = None
    if os.path.exists(FLORA_JSON):
        with open(FLORA_JSON, encoding="utf-8") as f:
            previo = json.load(f)
    if previo is None or flora_hash(previo) != h_w:
        raise SystemExit(
            f"notas_endemismo: wcvp.json (flora_hash {h_w}) no corresponde ni a este flora.json ({h_p}) ni al "
            "anterior. Regenerar con `python scripts/build_explorador_data.py --pasos wcvp` y repetir.")
    powo_viejo = {str(a[0]): str(a[19] or "") for a in previo["species"]}
    id_nuevo = {str(a[19]): str(a[0]) for a in payload["species"] if a[19]}
    taxa = {}
    for k, v in w["taxa"].items():
        nid = id_nuevo.get(powo_viejo.get(k, ""))
        if nid is not None:
            taxa[nid] = v
    print(f"  notas_endemismo: wcvp.json traducido por powo_id al nuevo flora.json ({len(taxa):,} taxones)")
    return w["areas"], taxa


def endemicas_catalogo(payload, path=CAT_CSV):
    """(especie, variedades): id -> páginas donde el Catálogo da la ESPECIE como «Endémica»;
    id -> [(nombre de la variedad/subespecie, página)] cuando solo lo dice de variedades."""
    if not os.path.exists(path):
        return {}, {}
    acc = defaultdict(set)
    for a in payload["species"]:
        acc[_k(a[I_NAME])].add(a[I_ID])
    syn = defaultdict(set)
    for s in payload.get("synonyms") or []:
        syn[_k(s[0])].add(s[1])
    # nombre del Catálogo (tal como lo transcribió el Excel) -> nombre aceptado en POWO
    a_powo = {}
    if os.path.exists(AUD_TAX):
        with open(AUD_TAX, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if r["fuentes"].startswith("Nuevo Cat"):
                    for n in (r["nombre_excel"], r["binomio_limpio"]):
                        a_powo.setdefault(_k(n), _k(r["nombre_aceptado_powo"]))

    def id_de(nombre):
        k = _k(nombre)
        # primero la especie que el pipeline asignó a esa fila del Catálogo (homónimos: regla 8 de
        # build_web_data.py); luego el nombre aceptado o el sinónimo
        ids = acc.get(a_powo.get(k, "")) or acc.get(k) or (syn.get(k) if len(syn.get(k, ())) == 1 else None)
        return next(iter(ids)) if ids and len(ids) == 1 else None

    especie, infra = defaultdict(set), defaultdict(list)
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(line for line in f if not line.startswith("#")):
            if _es_infra(r["nombre"]):
                sid = id_de(INFRA.sub("", r["nombre"]))   # conserva híbridos («Catasetum x tapiriceps»)
                if sid is not None:
                    infra[sid].append((r["nombre"], r["pagina"]))
            else:
                sid = id_de(r["nombre"])
                if sid is not None:
                    especie[sid].add(r["pagina"])
    return especie, {k: v for k, v in infra.items() if k not in especie}


def _rango(nombre):
    """«Macrolobium savannarum var. foldatsii» -> «var. foldatsii»."""
    m = re.search(r"\s((var\.|subsp\.|f\.)\s+\S+)\s*$", nombre)
    return m.group(1) if m else nombre


def _lista(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " y " + xs[-1]


def aplicar(payload, contradice_endemismo, path_cat=CAT_CSV):
    """Escribe la nota en las especies vetadas que alguna obra cita como endémicas.
    Quita antes las notas genéricas antiguas. Devuelve el nº de notas."""
    lr = payload.pop("_endemica_libro", {})
    lr_infra = payload.pop("_endemica_libro_infra", {})
    cat, cat_infra = endemicas_catalogo(payload, path_cat)
    areas, taxa = _wcvp(payload)
    # Listas nacionales de Colombia y Brasil: solo cita de apoyo (scripts/listas_paises_vecinos.py)
    con_obra = set(contradice_endemismo) & (set(cat) | set(cat_infra) | set(lr) | set(lr_infra))
    vecinas, citas_vecinas, audit = listas_paises_vecinos.cruzar(payload, con_obra)
    listas_paises_vecinos.escribir_auditoria(audit)
    n = n_vecinas = 0
    for a in payload["species"]:
        a[I_NOTA] = NOTAS_VIEJAS.sub("", a[I_NOTA] or "").strip(" |")
        sid = a[I_ID]
        if sid not in contradice_endemismo:
            continue
        refs, refs_infra = [], []          # la especie / solo variedades o subespecies
        if sid in cat:
            refs.append(f"el Nuevo Catálogo de la Flora Vascular de Venezuela ({REF_CAT}, p. {', '.join(sorted(cat[sid], key=int))})")
        elif sid in cat_infra:
            refs_infra.append(("el Nuevo Catálogo de la Flora Vascular de Venezuela", REF_CAT, cat_infra[sid]))
        if sid in lr:
            refs.append(f"el Libro Rojo ({REF_LR}, p. {', '.join(sorted(lr[sid], key=int))})")
        elif sid in lr_infra:
            refs_infra.append(("el Libro Rojo", REF_LR, lr_infra[sid]))
        if not refs and not refs_infra:
            continue
        nat = (taxa.get(str(sid)) or {}).get("nat") or []
        fuera, dudosas = [], []
        for it in nat:
            ai, fl = (it, 0) if isinstance(it, int) else (it[0], it[1])
            code, nombre = areas[ai][0], nombre_area(areas[ai][0], areas[ai][1])
            if code in AREAS_VENEZUELA:
                if fl & FLAG_DUDOSA:
                    dudosas.append(nombre)
                continue
            (dudosas if fl & FLAG_DUDOSA else fuera).append(nombre)
        if fuera:
            donde = f"la registra como nativa también en {_lista(fuera[:6])}" + (f" y {len(fuera) - 6} área{'' if len(fuera) == 7 else 's'} más" if len(fuera) > 6 else "")
        else:
            donde = "no la confirma como nativa exclusiva de Venezuela"
        if dudosas:
            donde += f" (presencia dudosa en {_lista(dudosas)})"
        partes = []
        if refs:
            partes.append(f"{_lista(refs)} la {'citan' if len(refs) > 1 else 'cita'} como endémica de Venezuela")
        for obra, ref, vs in refs_infra:
            pags = ", ".join(sorted({p for _, p in vs}, key=int))
            rangos = sorted({_rango(v) for v, _ in vs})
            plural = len(rangos) > 1
            tipos = {r.split()[0] for r in rangos}
            palabra = ("variedad" if tipos == {"var."} else "subespecie" if tipos == {"subsp."}
                       else "forma" if tipos == {"f."} else "variedad o subespecie")
            palabra = {"variedad": "variedades", "subespecie": "subespecies", "forma": "formas",
                       "variedad o subespecie": "variedades y subespecies"}[palabra] if plural else palabra
            partes.append(f"{obra} ({ref}, p. {pags}) da como endémica{'s' if plural else ''} de Venezuela "
                          f"{'sus' if plural else 'su'} {palabra} {_lista(rangos)}")
        vec = listas_paises_vecinos.frase(vecinas.get(sid, {}), citas_vecinas)
        n_vecinas += bool(vec)
        nota = (f"Endemismo: {'; '.join(partes)}. Pero POWO/WCVP {donde} (áreas TDWG de la WCVP). "
                + (f"{vec} " if vec else "") + "Siguiendo a POWO, aquí no se cuenta como endémica.")
        a[I_NOTA] = " | ".join(filter(None, [a[I_NOTA], nota]))
        n += 1
    meta = payload.setdefault("meta", {})
    meta["notas_endemismo_vetado"] = n
    # cita de cada lista (año, versión, DOI, fecha de descarga) para config.js → REFS.paisCO / paisBR
    meta["listas_vecinas"] = {**citas_vecinas, "notas_con_cita": n_vecinas}
    return n
