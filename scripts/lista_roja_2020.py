# -*- coding: utf-8 -*-
"""
lista_roja_2020.py
==================
Capa del Libro Rojo de la Flora Venezolana, 2.ª ed. (Huérfano, Fedón & Mostacero 2020)
tomada de la LISTA ROJA COMPLETA publicada en el libro (pp. 81-127, «Lista roja por
categoría de riesgo»), transcrita en data-curacion/libro_rojo_2020_lista_roja.csv.

Motivo: el Excel base del proyecto solo trae columnas EX, ER, CR, EN, VU y NT, y solo
para unas 480 especies; no incluye LC ni DD y omite especies amenazadas (p. ej.
Drosera cendeensis, CR). La lista publicada evalúa 5.016 especies vasculares.

Reglas (cero invenciones; todo lo dudoso queda en la auditoría):
  1. Solo grupos vasculares (pteridófitos, gimnospermas, dicotiledóneas, monocotiledóneas).
  2. Cruce de nombres con flora.json, en este orden: nombre aceptado exacto; sinónimo
     que apunta a UNA sola especie aceptada; si el nombre es infraespecífico (var.,
     subsp., f.), el binomio por las mismas dos vías; por último, la equivalencia de
     nombres que publica el propio libro (tabla «Actualización de nombres científicos»,
     p. 129, en data-curacion/libro_rojo_2020_cambios_2003.csv). Un sinónimo ambiguo no
     se cruza. Por último, las equivalencias resueltas con POWO/WCVP
     (data-curacion/equivalencias_lista_roja_2020.csv, scripts/resolver_nombres_lista_roja.py):
     sinónimos de WCVP y variantes ortográficas asumidas, siempre con nota.
     Antes que todo eso: una variedad o subespecie cuyo nombre exacto lleva la WCVP a otra
     especie se une a esa especie, no a la de su binomio (POWO manda;
     data-curacion/infraespecificos_lista_roja_2020.csv, scripts/infraespecificos_lista_roja.py).
     Si esa especie no está en el catálogo, la entrada no se cruza.
  3. Si varias entradas de la lista caen en la misma especie aceptada, la categoría es
     la de mayor amenaza (PRIORIDAD) y las demás van a «lr_extra», igual que el pipeline.
     Si esas entradas tienen categorías distintas, el detalle (nombre evaluado, categoría,
     página y relación con la especie: misma especie, variedad/subespecie o sinónimo) se
     guarda en flora.json → meta.libro_rojo_lista.varias_evaluaciones, para explicarlo
     en la ficha.
  4. Para toda especie cruzada, la lista publicada SUSTITUYE la categoría del Excel base.
  5. Una especie con categoría en el Excel base que NO aparece en la lista publicada pasa a
     NE: el Excel tiene filas desplazadas (p. ej. CR en Drosera cayennensis, cuando el libro
     da CR a Drosera cendeensis, p. 82). El valor descartado queda en la trazabilidad y en
     la auditoría (tipo «excel_descartado») para revisarlo a mano.
  6. Las cultivadas no se excluyen: el libro decide qué evalúa.
  7. Endemismo del Libro Rojo (campo end_lr): sale SOLO del asterisco («*») de la lista
     publicada, nunca de la columna «Endemica LR» del Excel. Cuenta el asterisco de una
     entrada del mismo taxón (mismo nombre o sinónimo en POWO); el de una variedad o
     subespecie no hace endémica a la especie (queda en la auditoría como
     «endemica_solo_infra»). POWO manda (decisión del autor): si WCVP registra distribución
     nativa fuera de Venezuela, no se marca, y scripts/notas_endemismo.py deja en la ficha
     una nota con la obra y la página que la citan como endémica y las áreas de la WCVP. El estatus
     biogeográfico (campo bio_status) se recalcula con la misma regla del pipeline.

Uso:
  - Desde build_web_data.py: aplicar(payload) antes de escribir flora.json.
  - Independiente, sobre el flora.json ya publicado:
        python scripts/lista_roja_2020.py
"""
from __future__ import annotations

import csv
import json
import os
import re
import unicodedata
from collections import Counter, defaultdict

from territorio import endemica_wcvp

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LISTA_CSV = os.path.join(BASE_DIR, "data-curacion", "libro_rojo_2020_lista_roja.csv")
CAMBIOS_CSV = os.path.join(BASE_DIR, "data-curacion", "libro_rojo_2020_cambios_2003.csv")
EQUIV_CSV = os.path.join(BASE_DIR, "data-curacion", "equivalencias_lista_roja_2020.csv")
INFRA_CSV = os.path.join(BASE_DIR, "data-curacion", "infraespecificos_lista_roja_2020.csv")
METODOS_EQUIV = {"wcvp_aceptado", "wcvp_sinonimo", "wcvp_sinonimo_catalogo", "variante_asumida"}
AUDIT_CSV = os.path.join(BASE_DIR, "data-curacion", "auditoria_lista_roja_2020.csv")
FLORA_JSON = os.path.join(BASE_DIR, "docs", "data", "flora.json")

GRUPOS_VASCULARES = {"PTERIDÓFITOS", "GIMNOSPERMAS", "DICOTILEDÓNEAS", "MONOCOTILEDÓNEAS"}
AMENAZADAS = {"EX", "ER", "CR", "EN", "VU"}   # las mismas que THREAT_LR de la web (config.js)
PRIORIDAD = {"EX": 1, "EW": 2, "ER": 3, "CR": 4, "EN": 5, "VU": 6, "NT": 7, "LC": 8, "DD": 9, "NE": 99}
REF = "Huérfano et al. 2020"   # cita en el texto, estilo botánico (ver REFS.libroRojo en config.js)
# Posiciones en flora.json -> species (ver species_payload en build_web_data.py)
I_ID, I_END_CAT, I_END_LR, I_NAME, I_LR, I_LR_EXTRA, I_NOTA, I_POWO, I_END_POWO, I_BIO, I_LR_TRACE = 0, 5, 6, 3, 7, 8, 16, 19, 21, 23, 24
WCVP_JSON = os.path.join(BASE_DIR, "docs", "explorador", "data", "wcvp.json")

INFRA = re.compile(r"\s+(var\.|subsp\.|f\.)\s+\S+.*$")


def _k(t: str) -> str:
    t = re.sub(r"\s+[x×]\s+", " ", str(t or "")).replace("×", " ")   # marca de híbrido («x» o «×»)
    t = unicodedata.normalize("NFD", t)
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).lower().strip()


def leer_lista(path: str = LISTA_CSV):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f) if r["grupo"] in GRUPOS_VASCULARES]


def leer_infra(path: str = INFRA_CSV) -> dict:
    """{nombre del libro normalizado: fila} de las variedades que la WCVP lleva a otra especie."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {_k(r["nombre_libro"]): r for r in csv.DictReader(f) if r["decision"].strip().lower() != "rechazar"}


def contradichas_por_wcvp(path: str = WCVP_JSON, flora_hash_esperado: str | None = None):
    """Ids de especies con distribución nativa en WCVP que NO es «solo Venezuela (VEN/VNA), nativa
    y no dudosa»: la misma regla del veto de endemismo de build_web_data.py, leída de
    docs/explorador/data/wcvp.json (scripts/territorio.py). None si no hay archivo."""
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        w = json.load(f)
    h = (w.get("meta") or {}).get("flora_hash")
    if flora_hash_esperado and h != flora_hash_esperado:
        raise SystemExit(f"wcvp.json lleva los ids de otro flora.json (flora_hash {h} ≠ {flora_hash_esperado}): "
                         "regenerar con `python scripts/build_explorador_data.py --pasos wcvp` y repetir.")
    return {int(sid) for sid, t in w["taxa"].items() if endemica_wcvp(t.get("nat"), w["areas"]) is False}


def aplicar(payload: dict, path: str = LISTA_CSV, audit_path: str = AUDIT_CSV, equiv_path: str | None = EQUIV_CSV,
            contradice_endemismo: set | None = None, nativa_ven: dict | None = None) -> Counter:
    """Aplica la lista a payload["species"] (en el sitio). Devuelve estadísticas.

    contradice_endemismo: ids con veto de POWO (lo pasa build_web_data.py; si es None se lee
    de wcvp.json). nativa_ven: id -> 1 nativa / 2 introducida en Venezuela según WCVP, para
    recalcular el estatus de una especie que deja de ser endémica."""
    species = payload["species"]
    stats = Counter()
    acc = defaultdict(set)
    for a in species:
        acc[_k(a[I_NAME])].add(a[I_ID])
    syn = defaultdict(set)
    for s in payload.get("synonyms") or []:
        syn[_k(s[0])].add(s[1])
    by_id = {a[I_ID]: a for a in species}

    # Equivalencias publicadas por el libro (nombre 2020 -> nombre 2003, p. 129)
    equiv = {}
    if os.path.exists(CAMBIOS_CSV):
        with open(CAMBIOS_CSV, encoding="utf-8-sig", newline="") as f:
            equiv = {_k(r["nombre_2020"]): r["nombre_2003"] for r in csv.DictReader(f)
                     if r["tipo"] == "nombre_actualizado" and r["nombre_2020"] and r["nombre_2003"]}

    # Equivalencias resueltas con POWO/WCVP (nombre del libro -> especie del catálogo, con nota).
    # Se cruzan por NOMBRE ACEPTADO, nunca por el «id» guardado: los ids de flora.json cambian
    # cuando entran especies nuevas (el «id» del CSV es solo informativo).
    equiv_wcvp = {}
    if equiv_path and os.path.exists(equiv_path):
        with open(equiv_path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(line for line in f if not line.startswith("#")):
                if r["metodo"] in METODOS_EQUIV and r.get("decision", "").strip().lower() != "rechazar":
                    ids = acc.get(_k(r["nombre_aceptado_catalogo"]), set())
                    if len(ids) == 1:
                        equiv_wcvp[_k(r["nombre_libro"])] = (next(iter(ids)), r["metodo"], r["nota"])
                    else:
                        stats["equivalencia_sin_especie_por_nombre"] += 1
    notas = {}
    infra_wcvp = leer_infra()
    por_powo = {a[I_POWO]: a[I_ID] for a in species}

    def buscar(nombre, _eq=True):
        fila = infra_wcvp.get(_k(nombre))
        if fila:
            sp = por_powo.get(fila["powo_id"])
            if sp is None:
                return None, "infra_otra_especie_no_en_catalogo"
            notas[(sp, nombre)] = fila["nota"]
            return sp, "infra_otra_especie"
        res = _buscar(nombre)
        if res[0] is None and _eq and _k(nombre) in equiv:
            sp, via = _buscar(equiv[_k(nombre)])
            if sp is not None:
                return sp, "equivalencia_libro_p129"
        if res[0] is None and _k(nombre) in equiv_wcvp:
            sp, metodo, nota = equiv_wcvp[_k(nombre)]
            if sp in by_id:
                notas[(sp, nombre)] = nota
                return sp, f"powo_{metodo}"
        return res

    def _buscar(nombre):
        for n, via_infra in ((nombre, False), (INFRA.sub("", nombre), True)):
            if via_infra and n == nombre:
                continue
            k = _k(n)
            if len(acc.get(k, ())) == 1:
                return next(iter(acc[k])), "infraespecifico" if via_infra else "aceptado"
            if len(syn.get(k, ())) == 1:
                return next(iter(syn[k])), "infraespecifico_sinonimo" if via_infra else "sinonimo"
            if syn.get(k):
                return None, "ambiguo"
        return None, "sin_cruce"

    audit = []
    amenazadas_ids = set()                 # especies aceptadas con alguna entrada amenazada de la lista
    varias = {}
    asignadas = defaultdict(list)          # id -> [(categoria, nombre_lista, pagina, via)]
    endemica_de = {}                       # (id, nombre_lista, pagina) -> «*» en la lista
    for r in leer_lista(path):
        sp, via = buscar(r["nombre"])
        stats[f"cruce_{via}"] += 1
        audit.append({"tipo": "entrada_lista", "nombre_lista": r["nombre"], "categoria_lista": r["categoria"],
                      "pagina": r["pagina"], "cruce": via, "id": sp if sp is not None else "",
                      "nombre_aceptado": by_id[sp][I_NAME] if sp is not None else "",
                      "categoria_excel_base": by_id[sp][I_LR] if sp is not None else ""})
        if sp is not None:
            asignadas[sp].append((r["categoria"], r["nombre"], r["pagina"], via))
            endemica_de[(sp, r["nombre"], r["pagina"])] = r["endemica"] == "1"
        if r["categoria"] in AMENAZADAS:   # recuento del libro: 472 vasculares amenazadas (p. 74)
            stats["amenazadas_entradas"] += 1
            if sp is None:
                stats["amenazadas_entradas_sin_cruce"] += 1
            else:
                amenazadas_ids.add(sp)

    for a in species:
        previa = a[I_LR] or "NE"
        entradas = asignadas.get(a[I_ID])
        if entradas:
            cats = sorted({c for c, *_ in entradas}, key=lambda c: PRIORIDAD.get(c, 99))
            a[I_LR] = cats[0]
            a[I_LR_EXTRA] = ",".join(cats[1:])
            if len(cats) > 1:   # evaluaciones con categorías distintas: se guarda el detalle para la ficha
                base = _k(a[I_NAME])
                rel = lambda n: "misma" if _k(n) == base else "infra" if _k(INFRA.sub("", n)) == base else "sinonimo"
                varias[str(a[I_ID])] = sorted(([n, c, int(p), rel(n)] for c, n, p, via in entradas),
                                              key=lambda e: (PRIORIDAD.get(e[1], 99), e[2]))
            otras = [f"{n} ({c}, p. {p})" for c, n, p, via in entradas if _k(n) != _k(a[I_NAME])]
            nts = [notas[(a[I_ID], n)] for c, n, p, via in entradas if (a[I_ID], n) in notas]
            pags = sorted({p for _, _, p, _ in entradas}, key=int)
            a[I_LR_TRACE] = (f"Lista roja publicada ({REF}, p. {', '.join(pags)})"
                             + (f"; evaluada como: {'; '.join(otras)}" if otras else "")
                             + (f". {' '.join(nts)}" if nts else ""))
            stats["especies_con_categoria_de_la_lista"] += 1
            if previa != a[I_LR]:
                stats[f"cambio_{previa}->{a[I_LR]}"] += 1
                stats["especies_que_cambian"] += 1
        elif previa != "NE" and (a[I_LR_TRACE] or "").startswith("Lista roja publicada"):
            # reaplicación sobre un flora.json ya procesado: la categoría venía de un cruce
            # anterior de la lista que ya no se sostiene (p. ej. id desfasado); vuelve a NE
            a[I_LR], a[I_LR_EXTRA], a[I_LR_TRACE] = "NE", "", ""
            stats["retirada_cruce_anterior_de_la_lista"] += 1
            audit.append({"tipo": "retirada_cruce_anterior", "nombre_lista": "", "categoria_lista": previa, "pagina": "",
                          "cruce": "", "id": a[I_ID], "nombre_aceptado": a[I_NAME], "categoria_excel_base": ""})
        elif previa != "NE":
            a[I_LR] = "NE"
            a[I_LR_EXTRA] = ""
            a[I_LR_TRACE] = (f"No figura en la lista roja publicada ({REF}): sin categoría")
            stats["excel_descartado_no_figura_en_lista"] += 1
            stats[f"cambio_{previa}->NE"] += 1
            stats["especies_que_cambian"] += 1
            audit.append({"tipo": "excel_descartado", "nombre_lista": "", "categoria_lista": "", "pagina": "",
                          "cruce": "", "id": a[I_ID], "nombre_aceptado": a[I_NAME], "categoria_excel_base": previa})

    # ---- Endemismo del Libro Rojo: solo el «*» de la lista publicada (regla 7) ----
    if contradice_endemismo is None:
        contradice_endemismo = contradichas_por_wcvp(flora_hash_esperado=payload["meta"].get("flora_hash")) or set()
    if nativa_ven is None:
        nativa_ven = {}
        if os.path.exists(WCVP_JSON):
            with open(WCVP_JSON, encoding="utf-8") as f:
                for sid, t in json.load(f)["taxa"].items():
                    v = set((t.get("ven") or {}).values())     # VEN y VNA
                    if v:
                        nativa_ven[int(sid)] = 1 if "n" in v else 2
    # endémicas según la obra que las describe, aún ausentes de la WCVP (scripts/nombres_posteriores.py)
    posteriores = payload["meta"].get("nombres_posteriores", {}).get("especies", {})
    for a in species:
        entradas = asignadas.get(a[I_ID], [])
        base = _k(a[I_NAME])
        # mismo taxón: el nombre aceptado o un sinónimo SIN rango infraespecífico
        # (salvo que en POWO esa variedad sea la propia especie: infra_wcvp)
        es_infra = lambda n: INFRA.sub("", n) != n and _k(n) != base and _k(n) not in infra_wcvp
        propias = [endemica_de[(a[I_ID], n, p)] for c, n, p, via in entradas if not es_infra(n)]
        infra = [endemica_de[(a[I_ID], n, p)] for c, n, p, via in entradas if es_infra(n)]
        libro = any(propias)
        if not libro and infra and any(infra):
            stats["endemica_solo_infra"] += 1
            payload.setdefault("_endemica_libro_infra", {})[a[I_ID]] = [
                (n, p) for c, n, p, via in entradas if es_infra(n) and endemica_de[(a[I_ID], n, p)]]
            audit.append({"tipo": "endemica_solo_infra", "nombre_lista": "; ".join(n for c, n, p, v in entradas),
                          "categoria_lista": "", "pagina": "", "cruce": "", "id": a[I_ID],
                          "nombre_aceptado": a[I_NAME], "categoria_excel_base": ""})
        vetada = libro and a[I_ID] in contradice_endemismo
        nuevo = 1 if (libro and not vetada) else 0
        if libro:   # páginas del «*», para la nota de endemismo (scripts/notas_endemismo.py)
            payload.setdefault("_endemica_libro", {})[a[I_ID]] = sorted(
                {p for c, n, p, via in entradas if not es_infra(n) and endemica_de[(a[I_ID], n, p)]}, key=int)
        if vetada:
            stats["endemica_libro_vetada_por_powo"] += 1
        if nuevo != a[I_END_LR]:
            stats[f"endemica_lr_{a[I_END_LR]}->{nuevo}"] += 1
        a[I_END_LR] = nuevo
        # estatus biogeográfico con la regla de build_web_data.py (0 = endémica)
        endemica = (a[I_END_CAT] == 1 or a[I_END_LR] == 1 or a[I_END_POWO] == 1
                    or bool(posteriores.get(a[I_POWO], {}).get("frase")))
        if endemica and a[I_BIO] != 0:
            stats[f"bio_status_{a[I_BIO]}->0"] += 1
            a[I_BIO] = 0
        elif not endemica and a[I_BIO] == 0:
            nb = nativa_ven.get(a[I_ID], 1)
            stats[f"bio_status_0->{nb}"] += 1
            a[I_BIO] = nb
    stats["endemicas_libro_rojo"] = sum(1 for a in species if a[I_END_LR] == 1)
    # 472 entradas amenazadas del libro → especies del portal: las que no cruzan y las que caen en la
    # misma especie aceptada (variedades, subespecies o sinónimos) explican la diferencia (fuentes.js)
    stats["amenazadas_especies"] = len(amenazadas_ids)

    with open(audit_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(audit[0]))
        w.writeheader()
        w.writerows(audit)
    payload.setdefault("meta", {})["libro_rojo_lista"] = {
        "fuente": "data-curacion/libro_rojo_2020_lista_roja.csv (Huérfano et al. 2020, pp. 81-127)",
        **{k: v for k, v in stats.items() if not k.startswith(("cambio_", "endemica_lr_", "bio_status_"))},
        # id -> [[nombre evaluado, categoría, página, relación: misma | infra | sinonimo]]
        "varias_evaluaciones": varias,
    }
    return stats


def main():
    with open(FLORA_JSON, encoding="utf-8") as f:
        payload = json.load(f)
    stats = aplicar(payload)
    import notas_endemismo   # nota en las especies que POWO no da como endémicas (POWO manda)
    stats["notas_endemismo_vetado"] = notas_endemismo.aplicar(
        payload, contradichas_por_wcvp(flora_hash_esperado=payload["meta"].get("flora_hash")) or set())
    with open(FLORA_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    for k, v in sorted(stats.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  {k:48s} {v:,}")
    print(f"Auditoría: {os.path.relpath(AUDIT_CSV, BASE_DIR)}")


if __name__ == "__main__":
    main()
