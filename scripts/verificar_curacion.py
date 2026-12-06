# -*- coding: utf-8 -*-
"""
verificar_curacion.py
=====================
Comprobaciones de la curación manual que no necesitan data-fuentes/, data-wcvp/ ni data-iucn/
(datos de terceros que no están en el repositorio). Las ejecuta la integración continua
(.github/workflows/verificar.yml) en cada cambio, junto con:
  - node scripts/verificar_analisis_areas.mjs   (analizador de áreas y sello flora_hash)
  - la regeneración de formaciones_alt.json y catalogo_nombres.json, que debe dar los mismos archivos.

No define reglas propias de los datos: reutiliza los lectores del pipeline, que son la única
definición de cada regla (altitud_obras.cargar, build_explorador_data.load_protologos).

  C1  Estructura de todos los CSV de data-curacion/: cada fila con tantas columnas como la cabecera
      (csv.DictReader descarta en silencio las columnas de más y deja vacías las que faltan).
  C2  altitud_obras.csv: reglas de altitud_obras.cargar() (fuente válida, cita y página, mín ≤ máx).
  C3  protologos_ubicacion.csv: validación de load_protologos() (siglas de estado de estados.geojson,
      altitud completa y no invertida) y coherencia con lo publicado: protologos.json (sin la fecha
      de generación) y las claves pro/proQ de evidencia.json. Si difieren, falta regenerar:
      python scripts/build_explorador_data.py --pasos evidencia
      Las filas que no cruzan (powo_id + nombre aceptado) se listan como aviso, no como error,
      igual que en el pipeline.

Uso: python scripts/verificar_curacion.py      (sale con código 1 si alguna comprobación falla)
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
CUR = ROOT / "data-curacion"
EXP = ROOT / "docs" / "explorador" / "data"

fallos: list[str] = []


def check(ok: bool, msg: str) -> None:
    print(f"  {'OK  ' if ok else 'FALLA'} {msg}")
    if not ok:
        fallos.append(msg)


def _lineas_comentario(p: Path) -> list[int]:
    with p.open("r", encoding="utf-8-sig", newline="") as f:
        return [i for i, line in enumerate(f, 1) if line.startswith("#")]


def _linea_real(n: int, comentarios: list[int]) -> int:
    """Línea del archivo de la n-ésima línea sin comentarios (los comentarios van al principio)."""
    for c in comentarios:
        if c <= n:
            n += 1
    return n


def c1_estructura() -> None:
    print("\n== C1 Estructura de los CSV de data-curacion/")
    archivos = sorted(CUR.rglob("*.csv"))
    for p in archivos:
        rel = p.relative_to(ROOT).as_posix()
        with p.open("r", encoding="utf-8-sig", newline="") as f:
            lector = csv.reader(line for line in f if not line.startswith("#"))
            filas = [(lector.line_num, r) for r in lector]   # line_num: líneas sin comentarios
        if not filas:
            check(False, f"{rel}: sin cabecera")
            continue
        cab = filas[0][1]
        dup = sorted({c for c in cab if cab.count(c) > 1})
        com = _lineas_comentario(p)
        malas = [_linea_real(n, com) for n, r in filas[1:] if r and len(r) != len(cab)]
        if dup:
            check(False, f"{rel}: columnas repetidas en la cabecera {dup}")
        if malas:
            check(False, f"{rel}: {len(malas)} filas con un número de columnas distinto de la cabecera "
                         f"({len(cab)}); líneas del archivo: {malas[:5]}")
    if not fallos:
        check(True, f"{len(archivos)} archivos revisados, todas las filas con el número de columnas de su cabecera")


def c2_altitud_obras() -> None:
    print("\n== C2 altitud_obras.csv (reglas de scripts/altitud_obras.py)")
    import altitud_obras
    try:
        n = len(altitud_obras.cargar())
        check(True, f"{n} obras con altitud curada válidas")
    except ValueError as e:
        check(False, str(e))


def _sin_fecha(obj: dict) -> dict:
    obj = dict(obj)
    obj["meta"] = {k: v for k, v in obj.get("meta", {}).items() if k != "generado"}
    return obj


def c3_protologos() -> None:
    print("\n== C3 protologos_ubicacion.csv (validación de build_explorador_data.load_protologos)")
    import build_explorador_data as bed

    flora = json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))
    estados_geo = json.loads((EXP / "estados.geojson").read_text(encoding="utf-8"))
    validos = {ft["properties"]["id"] for ft in estados_geo["features"]}

    avisos: list[str] = []
    bed.log = lambda m: avisos.append(m) if "AVISO" in m else None
    escritos: dict[str, dict] = {}
    def capturar(obj, p):   # mismo sello que dump_json, sin escribir en docs/
        if p.name in bed.CON_IDS_DE_ESPECIE:
            bed.sellar(obj)
        escritos[p.name] = json.loads(json.dumps(obj, ensure_ascii=False))
    bed.dump_json = capturar
    try:
        firmes, dudosos = bed.load_protologos(flora, validos)
    except SystemExit as e:
        check(False, str(e))
        return
    nuevo = escritos["protologos.json"]
    for a in avisos:
        print(f"  AVISO{a.split('AVISO', 1)[1]}")

    publicado = json.loads((EXP / "protologos.json").read_text(encoding="utf-8"))
    check(_sin_fecha(nuevo) == _sin_fecha(publicado),
          f"protologos.json = lo que genera el CSV ({nuevo['meta']['especies']} especies, "
          f"{nuevo['meta']['obras']} obras); si falla: build_explorador_data.py --pasos evidencia")

    ev = json.loads((EXP / "evidencia.json").read_text(encoding="utf-8"))["species"]
    for clave, esperado in (("pro", firmes), ("proQ", dudosos)):
        exp = {str(k): set(v) for k, v in esperado.items() if v}
        got = {k: set(v[clave]) for k, v in ev.items() if v.get(clave)}
        difieren = sorted(set(exp) ^ set(got) | {k for k in set(exp) & set(got) if exp[k] != got[k]})
        check(not difieren, f"evidencia.json «{clave}»: {len(got)} especies = CSV ({len(exp)})"
                            + (f"; difieren ids {difieren[:10]}" if difieren else ""))


def main() -> int:
    c1_estructura()
    c2_altitud_obras()
    c3_protologos()
    print()
    if fallos:
        print(f"{len(fallos)} comprobaciones fallidas.")
        return 1
    print("Todas las comprobaciones correctas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
