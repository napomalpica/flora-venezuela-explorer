# -*- coding: utf-8 -*-
"""
Orquestador maestro del Portal Web Flora de Venezuela.

Uso desde la raíz del proyecto:
  python actualizar_portal.py base         -> GBIF, PteridoPortal, flora.json, GPS, fichas y explorador
  python actualizar_portal.py gis          -> Capa de formaciones vegetales, fichas y explorador
  python actualizar_portal.py regionales   -> Obras regionales: polígonos, listas, resúmenes, fichas y explorador
  python actualizar_portal.py servidor     -> Inicia el servidor local en http://localhost:8000

Cuál usar en cada caso y cómo comprobar el resultado: guias/02_actualizar_los_datos.md
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT / "scripts"

PIPELINES = {
    "regionales": [
        "asignar_poligonos_regionales.py",
        "grafias_obras_regionales.py",
        "compilar_regionales.py",
        "enriquecer_resumenes_regionales.py",
        "generar_detalle_fichas.py",
        "indexar_pdfs_regionales.py",
        "build_explorador_data.py",
        "municipios_especies.py",         # municipio de cada ejemplar y obra (capa: scripts/municipios.py)
        "auditar_respaldo_especies.py",   # respaldo.json: lee evidencia.json y wcvp.json
        "esfuerzo_muestreo.py",           # cuadros de 50 km: colectas y obras por cuadro (lee municipios_especies.json y respaldo.json)
        "invasoras.py",                   # invasoras.json: lee el estatus final de flora.json
        "endemismo_en_duda.py",           # endemismo_en_duda.json: endémicas que otras obras citan fuera del país
        "fichas_bloques.py",              # data/ficha/: los datos de cada ficha, en bloques (después de todo lo anterior)
        "paginas_buscadores.mjs",         # docs/plantas/ y sitemap.xml: páginas para buscadores (Node)
    ],
    "gis": [
        "actualizar_capa_ecosistemas.py",
        "formaciones_gps.py",             # ejemplares con la formación clara en el mapa (celdas.json → gps_formacion)
        "generar_detalle_fichas.py",
        "procesar_ecosistemas.py",
        "build_explorador_data.py",
        "municipios_especies.py",         # municipio de cada ejemplar y obra (capa: scripts/municipios.py)
        "auditar_respaldo_especies.py",   # respaldo.json: lee evidencia.json y wcvp.json
        "esfuerzo_muestreo.py",           # cuadros de 50 km: colectas y obras por cuadro (lee municipios_especies.json y respaldo.json)
        "invasoras.py",                   # invasoras.json: lee el estatus final de flora.json
        "endemismo_en_duda.py",           # endemismo_en_duda.json: endémicas que otras obras citan fuera del país
        "fichas_bloques.py",              # data/ficha/: los datos de cada ficha, en bloques (después de todo lo anterior)
        "paginas_buscadores.mjs",         # docs/plantas/ y sitemap.xml: páginas para buscadores (Node)
    ],
    "base": [
        "especies_gbif_wcvp.py",          # ejemplares que GBIF une a otra especie que la WCVP (los aplica leer_gbif.py)
        "procesar_gbif.py",
        "procesar_pteridoportal.py",
        "build_web_data.py",
        "generar_ocurrencias_gps.py",
        "formaciones_gps.py",             # ejemplares con la formación clara en el mapa (celdas.json → gps_formacion)
        "generar_detalle_fichas.py",
        # Derivados que guardan ids de flora.json: se regeneran SIEMPRE tras build_web_data
        # (los ids cambian si entran especies nuevas; ver scripts/flora_hash.py)
        "procesar_ecosistemas.py",
        "indexar_pdfs_regionales.py",
        "build_explorador_data.py",
        "municipios_especies.py",         # municipio de cada ejemplar y obra (capa: scripts/municipios.py)
        "auditar_respaldo_especies.py",   # respaldo.json: lee evidencia.json y wcvp.json
        "esfuerzo_muestreo.py",           # cuadros de 50 km: colectas y obras por cuadro (lee municipios_especies.json y respaldo.json)
        "invasoras.py",                   # invasoras.json: lee el estatus final de flora.json
        "endemismo_en_duda.py",           # endemismo_en_duda.json: endémicas que otras obras citan fuera del país
        "fichas_bloques.py",              # data/ficha/: los datos de cada ficha, en bloques (después de todo lo anterior)
        "paginas_buscadores.mjs",         # docs/plantas/ y sitemap.xml: páginas para buscadores (Node)
        "auditar_griis_venezuela.py",     # solo lectura: meta.griis de flora.json y wcvp.json
    ],
}


def run_step(script_name: str):
    path = SCRIPTS / script_name
    if not path.exists():
        print(f"[AVISO] No se encontró {path}, se omite.")
        return
    print(f"\n>>> Ejecutando {script_name}...")
    # PYTHONUTF8: los scripts escriben «→», «≥»… y en Windows, con la salida redirigida a un archivo,
    # la consola cp1252 los rechaza y detiene el paso
    programa = "node" if path.suffix == ".mjs" else sys.executable
    if programa == "node" and not shutil.which("node"):
        print(f"[AVISO] Falta Node: {script_name} no se ejecuta. Instálalo (guía 1) y ejecuta: node scripts/{script_name}")
        return
    res = subprocess.run([programa, str(path)], cwd=str(ROOT), env={**os.environ, "PYTHONUTF8": "1"})
    if res.returncode != 0:
        print(f"\n[ERROR] Falló {script_name} (código {res.returncode}). Proceso detenido.")
        sys.exit(res.returncode)


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in (*PIPELINES.keys(), "servidor"):
        print(__doc__)
        sys.exit(0)

    cmd = sys.argv[1]
    if cmd == "servidor":
        print("Iniciando servidor en http://localhost:8000 (Ctrl+C para detener)...")
        subprocess.run([sys.executable, "-m", "http.server", "8000", "--directory", "docs"], cwd=str(ROOT))
        return

    for script in PIPELINES[cmd]:
        run_step(script)
    print(f"\n[OK] Flujo '{cmd}' completado.")


if __name__ == "__main__":
    main()
