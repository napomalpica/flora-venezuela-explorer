# -*- coding: utf-8 -*-
"""
endemismo_en_duda.py
====================
Especies que POWO/WCVP da como endémicas de Venezuela y que otras obras citan también fuera del país
(decisión del autor, 2026-12-28: «vamos a poner una nota en estas especies que tenemos dudas, pero las
vamos a dejar como endémicas»). Solo añade una nota a la ficha: no cambia estatus, conteos ni distribución.

Es el caso inverso de notas_endemismo.py (obras que dan endémica una especie que POWO da en otro país).

Tres fuentes, cada una por separado:
  1. data-curacion/endemicas_en_duda.csv, leído en cada obra: una fila por especie y obra, con página.
     `obra` es un id de docs/explorador/data/obras.json o una cita completa; `tipo` = «fuera» (la obra la
     da en otro país) o «posible» (la obra solo lo supone); `decision` = «excluir» retira la fila.
  2. La columna fuera_de_venezuela de data-curacion/protologos_ubicacion.csv (tipo o material de otro país).
  3. Las listas nacionales de Colombia y Brasil, con el cruce de listas_paises_vecinos.py (nombre
     aceptado o sinónimo de una sola especie, y autor compatible).

Una especie que ya no es endémica en flora.json (POWO cambió) no lleva la nota; el script avisa.

Salida: docs/explorador/data/endemismo_en_duda.json (sellado con flora_hash)
  species: {id: [{c: cita corta, r: referencia completa, p, en: [países], lugar, como, pos: 1, nota, nac: 1}]}

Uso:  python scripts/endemismo_en_duda.py     (antes de fichas_bloques.py)
"""
from __future__ import annotations

import csv
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import citas  # noqa: E402
import listas_paises_vecinos as lpv  # noqa: E402
from flora_hash import flora_hash, sellar  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CSV_CURADO = ROOT / "data-curacion" / "endemicas_en_duda.csv"
CSV_PROTOLOGOS = ROOT / "data-curacion" / "protologos_ubicacion.csv"
FLORA = ROOT / "docs" / "data" / "flora.json"
OBRAS = ROOT / "docs" / "explorador" / "data" / "obras.json"
SALIDA = ROOT / "docs" / "explorador" / "data" / "endemismo_en_duda.json"
TIPOS = ("fuera", "posible")
ENDEMICA = 0   # flora.json, campo 23


def _csv(p: Path) -> list[dict]:
    with p.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _paises(t: str) -> list[str]:
    return [x.strip() for x in t.split(";") if x.strip()]


def leer_curado(obras: dict) -> list[dict]:
    """Filas del CSV validadas (se detiene ante una fila incompleta, repetida o con una obra desconocida)."""
    vistas, out = set(), []
    for i, r in enumerate(_csv(CSV_CURADO), 2):
        clave = (r["powo_id"], r["obra"], r["pagina"])
        cita = obras.get(r["obra"]) or (r["obra"] if citas_anio(r["obra"]) else "")
        if (not all(r[c].strip() for c in ("nombre_aceptado", "powo_id", "obra", "pagina", "paises")) or not cita
                or r["tipo"] not in TIPOS or r["decision"] not in ("", "excluir") or clave in vistas):
            raise SystemExit(f"[ERROR] {CSV_CURADO.name}, línea {i}: fila incompleta, repetida o no válida: {r['nombre_aceptado']}")
        vistas.add(clave)
        if r["decision"] != "excluir":
            out.append({**r, "cita": cita})
    return out


def citas_anio(cita: str):
    from nombres_cuestionados import anio_de_cita
    return anio_de_cita(cita)


def calcular() -> dict:
    flora = json.loads(FLORA.read_text(encoding="utf-8"))
    obras = {o["id_obra"]: o["cita_completa"] for o in json.loads(OBRAS.read_text(encoding="utf-8"))["obras"]}
    por_powo = {s[19]: s for s in flora["species"] if s[19]}
    endemicas = {s[0] for s in flora["species"] if s[23] == ENDEMICA}
    sp: dict[int, list] = {}
    fuera, no_endemicas = [], set()

    def anadir(powo: str, nombre: str, e: dict) -> None:
        s = por_powo.get(powo)
        if s is None or s[3] != nombre:
            fuera.append(nombre)
        elif s[0] not in endemicas:
            no_endemicas.add(nombre)
        else:
            sp.setdefault(s[0], []).append({k: v for k, v in e.items() if v})

    for r in leer_curado(obras):
        anadir(r["powo_id"], r["nombre_aceptado"], {
            "c": citas.corta(r["cita"]), "r": r["cita"], "p": r["pagina"], "en": _paises(r["paises"]), "lugar": r["lugar"],
            "como": r["nombre_impreso"], "pos": 1 if r["tipo"] == "posible" else 0, "nota": citas.nota_publica(r["nota"])})
    for r in _csv(CSV_PROTOLOGOS):
        if (r["fuera_de_venezuela"] or "").strip():
            anadir(r["powo_id"], r["nombre_aceptado"], {
                "c": citas.corta(r["cita"]), "r": r["cita"], "p": r["pagina"], "en": _paises(r["fuera_de_venezuela"])})
    if fuera:
        raise SystemExit(f"[ERROR] endemismo_en_duda: nombres que no están en flora.json: {', '.join(sorted(set(fuera)))}")
    if no_endemicas:
        print(f"  AVISO: ya no son endémicas en flora.json, sin nota: {', '.join(sorted(no_endemicas))}")

    # Listas nacionales: la referencia completa la pone config.js -> REFS.paisCO / paisBR
    regs, lista_citas, _ = lpv.cruzar(flora, endemicas)
    if set(lista_citas) != set(lpv.FUENTES):
        raise SystemExit("[ERROR] endemismo_en_duda: falta alguna lista nacional (Colombia, Brasil) en data-fuentes/adicionales/")
    n_listas = 0
    for sid, por_pais in regs.items():
        n_listas += 1
        for code, g in por_pais.items():
            sp.setdefault(sid, []).append({k: v for k, v in {
                "c": lpv.corta(code, lista_citas[code]), "en": [lpv.FUENTES[code]["pais"]], "lugar": ", ".join(g["areas"]),
                "como": g["como"], "nac": 1, "end": 1 if g["endemica"] else 0}.items() if v})
    for l in sp.values():   # de la obra más antigua a la más reciente
        l.sort(key=lambda e: re.findall(r"\d{4}", e["c"])[-1])
    d = {"meta": {"generado": time.strftime("%Y-%m-%d"), "especies": len(sp), "especies_listas_nacionales": n_listas,
                  "solo_posible": sum(all(e.get("pos") for e in l) for l in sp.values())},
         "species": {str(k): sp[k] for k in sorted(sp)}}
    return sellar(d, flora_hash(flora))


if __name__ == "__main__":
    d = calcular()
    SALIDA.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  endemismo en duda: {d['meta']['especies']} endémicas según POWO citadas también fuera del país "
          f"({d['meta']['especies_listas_nacionales']} en las listas de Colombia o Brasil) → {SALIDA.name}")
