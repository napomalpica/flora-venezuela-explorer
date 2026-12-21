"""
invasoras.py — Plantas introducidas que se extienden solas en Venezuela (decisión del autor, 2026-12-19).

Es una etiqueta aparte del estatus: «Nativa», «Introducida» y «Cultivada» dicen de dónde viene la
planta (POWO manda); esta dice cómo se comporta según una obra leída. Nunca cambia el estatus, los
estados ni el respaldo de la especie.

Lee:  data-curacion/invasoras_venezuela.csv  (una fila por especie y obra, con cita y página)
      data-curacion/obras_invasoras.csv      (cita de cada obra)
      docs/data/flora.json                   (ids, estatus y meta.griis)
Escribe: docs/explorador/data/invasoras.json (sellado con flora_hash)
      species[id] = {"c": clase, "g": grado o ausente, "r": 1 si GRIIS la marca invasora,
                     "o": [[obra, página, categoría, grado, frase, lugar, [estados], ecosistema, nombre impreso, nota], …]}

Clase (única definición; textos en config.js → INVASORAS). «Invasora» se reserva para plantas no nativas
(natural y otra); Grande Allende (2021, p. 212) solo incluye exóticas que se reproducen solas, pero llama
invasoras también a las de grado 2, que no salen de ambientes alterados: aquí se dicen «naturalizadas».
  nativa      POWO la da nativa de Venezuela y una obra la trata como invasora o exótica: no se llama invasora
  natural     grado ≥ 3 de Cronk & Fuller (1995), según Grande Allende (2021, tabla 11.1): invade ambientes naturales
  otra        grado menor o sin grado, pero otra obra leída o GRIIS la llama invasora
  alterado    solo el grado 2 o 2,5: bordes de camino, barbechos y plantaciones forestales
Una especie que ninguna obra llama invasora (solo «naturalizada» o «riesgo») detiene el script: necesitaría clase propia.
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from flora_hash import flora_hash  # noqa: E402
import citas  # noqa: E402

INVASORAS = ROOT / "data-curacion" / "invasoras_venezuela.csv"
OBRAS = ROOT / "data-curacion" / "obras_invasoras.csv"
SALIDA = ROOT / "docs" / "explorador" / "data" / "invasoras.json"
CATEGORIAS = {"invasora", "naturalizada", "riesgo"}
GRADOS = {"", "2", "2.5", "3", "3.5", "4", "4.5", "5"}
GRADO_NATURAL = 3.0
BIO_NATIVAS = (0, 1)   # meta.bio_statuses: endémica, nativa


def _filas(ruta: Path) -> list[dict]:
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))


def leer() -> tuple[list[dict], dict[str, dict]]:
    """Filas y obras validadas; se detiene ante una categoría, un grado o una obra desconocidos."""
    obras = {o["obra_id"]: {"cita": o["cita"], "corta": citas.corta(o["cita"]), "url": o["url"]} for o in _filas(OBRAS)}
    filas, vistas, malas = _filas(INVASORAS), set(), []
    for r in filas:
        clave = (r["powo_id"], r["obra_id"])
        if (r["categoria"] not in CATEGORIAS or r["grado"] not in GRADOS or r["obra_id"] not in obras
                or not r["powo_id"] or not r["pagina"] or clave in vistas
                or not (r["grado"] or r["frase_textual"])):
            malas.append(clave)
        vistas.add(clave)
    sobran = set(obras) - {r["obra_id"] for r in filas}
    if malas or sobran:
        raise SystemExit(f"invasoras_venezuela.csv: filas no válidas o repetidas {malas}; obras sin uso {sobran}")
    return filas, obras


def clase(bio: int, grado: float | None, invasora: bool) -> str:
    if bio in BIO_NATIVAS:
        return "nativa"
    if grado and grado >= GRADO_NATURAL:
        return "natural"
    if invasora:
        return "otra"
    if not grado:
        raise SystemExit("invasoras_venezuela.csv: una especie no tiene grado ni obra que la llame invasora")
    return "alterado"


def generar(flora: dict) -> dict:
    filas, obras = leer()
    por_powo = {s[19]: s for s in flora["species"] if s[19]}
    griis = {p for p, v in (flora["meta"].get("griis", {}).get("especies") or {}).items() if v[1]}
    de: dict[str, list[dict]] = {}
    for r in filas:
        s = por_powo.get(r["powo_id"])
        if not s or s[3] != r["especie"]:
            raise SystemExit(f"invasoras_venezuela.csv: {r['especie']} ({r['powo_id']}) no es una especie de flora.json")
        de.setdefault(r["powo_id"], []).append(r)
    especies = {}
    for p in sorted(set(de) | (griis & set(por_powo)), key=lambda p: por_powo[p][0]):
        rs, s = sorted(de.get(p, []), key=lambda r: not r["grado"]), por_powo[p]   # primero la obra que da el grado
        grado = max((float(r["grado"]) for r in rs if r["grado"]), default=None)
        e = {"c": clase(s[23], grado, p in griis or any(r["categoria"] == "invasora" and not r["grado"] for r in rs))}
        if grado:
            e["g"] = grado
        if p in griis:
            e["r"] = 1
        if rs:
            e["o"] = [[r["obra_id"], r["pagina"], r["categoria"], float(r["grado"]) if r["grado"] else None,
                       r["frase_textual"], r["lugar"], r["estados"].split(), r["ecosistema_impreso"],
                       r["nombre_impreso"], r["nota"]] for r in rs]
        especies[str(s[0])] = e
    return {"meta": {"flora_hash": flora_hash(flora), "obras": obras,
                     "clases": dict(Counter(e["c"] for e in especies.values()))},
            "species": especies}


def main() -> None:
    flora = json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))
    d = generar(flora)
    SALIDA.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{SALIDA.name}: {len(d['species'])} especies, {len(d['meta']['obras'])} obras, {d['meta']['clases']}")


if __name__ == "__main__":
    main()
