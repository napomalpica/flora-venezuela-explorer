# -*- coding: utf-8 -*-
"""
fichas_bloques.py
=================
Reparte en bloques pequeños los datos que necesita la ficha de una especie, para que al abrirla el
navegador no descargue los archivos completos (unos 40 MB). No añade, quita ni interpreta nada: cada
fuente sigue por separado, copiada tal cual de su archivo.

Entrada: los archivos de FUENTES (los publicados en docs/). Los usan enteros otras vistas y scripts.
Salida:  docs/explorador/data/ficha/comun.json   tablas comunes de cada fuente (áreas TDWG, citas, meta…)
         docs/explorador/data/ficha/b<NNN>.json  {clave de la especie: {fuente: su entrada}}
La lee docs/explorador/js/store.js -> getFicha, que devuelve a la ficha las mismas estructuras.

Clave y bloque salen del identificador POWO, no del id de flora.json: así, cuando entran especies nuevas,
los bloques de las demás no cambian. «281473-2» va al bloque 281473 % N_BLOQUES; una especie sin
identificador usa «id:<id>» y el bloque id % N_BLOQUES (la misma regla en getFicha).

Hay que ejecutarlo después de cambiar cualquiera de los archivos de entrada (lo hacen los tres flujos de
actualizar_portal.py y build_explorador_data.py); si no, falla verificar_curacion.py (C16).

Uso:  python scripts/fichas_bloques.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flora_hash import flora_hash, sellar  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA, EXP = ROOT / "docs" / "data", ROOT / "docs" / "explorador" / "data"
OUT = EXP / "ficha"
N_BLOQUES = 200

# fuente -> (archivo, campo con las entradas por especie, campos comunes que usa la ficha)
FUENTES = {
    "evidencia": (EXP / "evidencia.json", "species", []),
    "wcvp": (EXP / "wcvp.json", "taxa", ["areas"]),
    "fichas": (DATA / "fichas_detalle.json", "species", []),
    "pdfCitas": (EXP / "pdf_citas.json", "species", ["meta", "archivos"]),
    "conservacion": (EXP / "conservacion.json", "species", ["meta"]),
    "catalogoNombres": (EXP / "catalogo_nombres.json", "species", ["meta"]),
    "protologos": (EXP / "protologos.json", "species", ["meta"]),
    "ejemplaresEtiqueta": (EXP / "ejemplares_etiqueta.json", "species", ["meta"]),
    "endemismoDuda": (EXP / "endemismo_en_duda.json", "species", []),
    "correccionesGbif": (EXP / "correcciones_gbif.json", "species", ["meta"]),
    "nombresComunes": (EXP / "nombres_comunes.json", "species", ["meta"]),
    "rasgosFvg": (EXP / "rasgos_fvg.json", "species", ["meta"]),
    "gbifClaves": (EXP / "gbif_claves.json", "species", ["meta"]),
    "municipios": (EXP / "municipios_especies.json", "species", ["meta", "municipios", "citas"]),
}
# Puntos [id de especie, ...]: se guardan sin el id
PUNTOS = {"gps": DATA / "ocurrencias_gps.json", "cultivadas": EXP / "ocurrencias_cultivadas.json"}


class Desfase(RuntimeError):
    """Un archivo de entrada no corresponde al flora.json actual."""


def clave_y_bloque(sid: int, powo: str) -> tuple[str, int]:
    return (powo, int(powo.split("-")[0]) % N_BLOQUES) if powo else (f"id:{sid}", sid % N_BLOQUES)


def construir() -> dict[str, str]:
    """{nombre de archivo: contenido} de la carpeta ficha/. Salida reproducible: solo depende de la entrada."""
    leer = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
    flora = leer(DATA / "flora.json")
    sello = flora_hash(flora)
    clave = {a[0]: clave_y_bloque(a[0], str(a[19] or "")) for a in flora["species"]}
    if len({c for c, _ in clave.values()}) != len(clave):
        raise SystemExit("[fichas_bloques] Dos especies de flora.json comparten identificador POWO.")
    bloques: list[dict] = [{} for _ in range(N_BLOQUES)]
    for c, b in sorted(clave.values()):
        bloques[b][c] = {}
    comun: dict = {"meta": sellar({"meta": {"n_bloques": N_BLOQUES}}, sello)["meta"]}

    def abrir(p: Path) -> dict:
        d = leer(p)
        if d["meta"].get("flora_hash") != sello:
            raise Desfase(f"{p.name} no corresponde a flora.json")
        return d

    for fuente, (p, campo, comunes) in FUENTES.items():
        d = abrir(p)
        comun[fuente] = {k: d[k] for k in comunes}
        for sid, entrada in d[campo].items():
            c, b = clave[int(sid)]
            bloques[b][c][fuente] = entrada
    for fuente, p in PUNTOS.items():
        for sid, *resto in abrir(p)["points"]:
            c, b = clave[sid]
            bloques[b][c].setdefault(fuente, []).append(resto)

    txt = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))  # noqa: E731
    return {"comun.json": txt(comun), **{f"b{i:03d}.json": txt(b) for i, b in enumerate(bloques)}}


def generar(log=print) -> None:
    archivos = construir()
    OUT.mkdir(parents=True, exist_ok=True)
    for viejo in OUT.glob("*.json"):
        if viejo.name not in archivos:
            viejo.unlink()
    for nombre, t in archivos.items():
        (OUT / nombre).write_text(t, encoding="utf-8", newline="\n")
    log(f"   ficha/: {N_BLOQUES} bloques y comun.json, {sum(len(t.encode()) for t in archivos.values()) / 1e6:.1f} MB")


def diferencias() -> list[str]:
    """Archivos de ficha/ que faltan, sobran o no coinciden con sus fuentes (verificar_curacion.py, C16)."""
    archivos = construir()
    mal = [n for n, t in archivos.items() if not (OUT / n).exists() or (OUT / n).read_text(encoding="utf-8") != t]
    return mal + [p.name for p in OUT.glob("*.json") if p.name not in archivos]


if __name__ == "__main__":
    generar()
