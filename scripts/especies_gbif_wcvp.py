"""
especies_gbif_wcvp.py — Ejemplares que GBIF une a una especie y la WCVP (Kew) a otra.

GBIF asigna a cada ejemplar la especie de su propia taxonomía (columna `species`), que a veces une
especies que POWO/WCVP separa: *Passiflora dispar* con *P. oerstedii*, *Paradrymonia glabra* con
*P. ciliosa*… El ejemplar contaba entonces para la especie equivocada y la suya quedaba sin
ubicación. En este proyecto manda POWO/WCVP.

Regla: si el nombre del ejemplar (`scientificName`), con su autor idéntico al de la WCVP, lleva a una
única especie aceptada distinta de aquella a la que la WCVP lleva la especie de GBIF, cuenta la de la
WCVP. Solo dentro de la misma familia: un cambio de familia queda en la tabla sin aplicar
(p. ej. «Cordia alba (Jacq.) Roem. & Schult.»). No se usan nombres mal aplicados ni sin ubicar.

Salida: data-curacion/especies_gbif_vs_wcvp.csv. La aplica leer_gbif.py, la lectura única de GBIF.
`decision` = «rechazar» anula una fila y «aceptar» aplica una de familia distinta; se conservan.

Uso: python scripts/especies_gbif_wcvp.py   (primer paso del flujo «base»; menos de un minuto)
"""
import collections
import csv
import io
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leer_gbif  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
ZIP_GBIF = ROOT / "data-fuentes" / leer_gbif.ZIP_PORTAL
SALIDA = Path(leer_gbif.RUTA_ESPECIES_WCVP)
CAMPOS = ["nombre_ejemplar", "especie_gbif", "especie_wcvp", "familia_gbif", "familia_wcvp", "ejemplares",
          "estado", "decision", "nota_revision"]
SIN_USAR = {"Misapplied", "Unplaced"}


def clave(autor: str) -> str:
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFD", autor.lower()))


def leer_wcvp():
    """nombre -> [(clave del autor, estado, id aceptado)] e id -> (binomio, familia)."""
    zips = sorted((ROOT / "data-wcvp").glob("wcvp*.zip"))
    if not zips:
        raise SystemExit("Falta el zip de la WCVP en data-wcvp/")
    nombres, taxones = collections.defaultdict(list), {}
    with zipfile.ZipFile(zips[-1]) as z, z.open("wcvp_names.csv") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", newline="")
        for r in csv.DictReader(t, delimiter="|", quoting=csv.QUOTE_NONE):
            taxones[r["plant_name_id"]] = (" ".join(x for x in (r["genus"], r["species_hybrid"], r["species"]) if x),
                                           r["family"])
            nombres[r["taxon_name"]].append((clave(r["taxon_authors"]), r["taxon_status"], r["accepted_plant_name_id"]))
    return nombres, taxones


def resolver(nombre, nombres, taxones):
    """(especie, familia, autor_exacto) de la WCVP, o None si no lleva a una única especie."""
    p = nombre.split()
    for n in range(min(len(p), 5), 1, -1):
        regs = nombres.get(" ".join(p[:n]))
        if not regs:
            continue
        autor = clave(" ".join(p[n:]))
        validos = [x for x in regs if x[1] not in SIN_USAR and x[2] in taxones]
        exactos = [x for x in validos if autor and x[0] == autor]
        unico = len({x[2] for x in regs}) == 1
        destinos = {taxones[x[2]] for x in (exactos or (validos if unico else []))}
        return (*destinos.pop(), bool(exactos)) if len(destinos) == 1 else None
    return None


def main() -> None:
    previas = {}
    if SALIDA.exists():
        with open(SALIDA, encoding="utf-8-sig", newline="") as f:
            previas = {(r["nombre_ejemplar"], r["especie_gbif"]): r for r in csv.DictReader(f)}
    nombres, taxones = leer_wcvp()
    cache, cuenta = {}, collections.Counter()

    def res(n):
        if n not in cache:
            cache[n] = resolver(n, nombres, taxones)
        return cache[n]

    familias = {}
    for row in leer_gbif.filas_gbif_zip(ZIP_GBIF, especie_wcvp=False):
        sp, sn = (row.get("species") or "").strip(), (row.get("scientificName") or "").strip()
        if not sp or not sn:
            continue
        a = res(sn)
        b = res(sp) if a and a[2] else None
        if b and a[0] != b[0]:
            cuenta[(sn, sp, a[0], a[1])] += 1
            familias[(sn, sp)] = b[1]
    filas = []
    for (sn, sp, destino, fam), n in sorted(cuenta.items(), key=lambda x: (x[0][1], x[0][0])):
        ant = previas.get((sn, sp), {})
        fam_g = familias[(sn, sp)]
        filas.append({"nombre_ejemplar": sn, "especie_gbif": sp, "especie_wcvp": destino, "familia_gbif": fam_g,
                      "familia_wcvp": fam, "ejemplares": n, "estado": "aplicada" if fam == fam_g else "familia_distinta",
                      "decision": ant.get("decision", ""), "nota_revision": ant.get("nota_revision", "")})
    with open(SALIDA, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, CAMPOS)
        w.writeheader()
        w.writerows(filas)
    ap = [r for r in filas if leer_gbif.se_aplica(r)]
    print(f"{len(filas)} nombres que GBIF y la WCVP llevan a especies distintas; se aplican {len(ap)} "
          f"({sum(r['ejemplares'] for r in ap)} ejemplares) -> {SALIDA.name}")


if __name__ == "__main__":
    main()
