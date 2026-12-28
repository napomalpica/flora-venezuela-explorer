# -*- coding: utf-8 -*-
"""
descargar_descripciones_gbif.py
===============================
Descripciones morfológicas y de hábitat de las especies del portal desde la API de especies de
GBIF (https://api.gbif.org/v1/species/{key}/descriptions), conservando SIEMPRE la obra de origen,
el conjunto de datos, su licencia y el idioma de cada texto.

POWO (Kew) no se puede consultar de forma automática: responde con una comprobación anti-bots de
Cloudflare (403). Por eso las descripciones se toman de GBIF, que reúne tratamientos taxonómicos
publicados (monografías, revisiones; p. ej. vía Plazi) con licencia abierta. Decisión del autor
(2026-12-02): solo morfología y hábitat, citados; nunca distribuciones, altitudes ni usos de otros
países; el enlace a POWO se mantiene siempre en la ficha.

Reglas:
  * Taxón: solo si GBIF reconoce EXACTAMENTE el nombre aceptado del portal (POWO manda). Si GBIF
    lo trata como sinónimo de otro nombre o no lo encuentra, no se usa ningún texto (no se fuerza).
  * Tipos aceptados (TIPOS): descripción morfológica y biología/ecología (hábitat). Textos de
    menos de MIN_CHARS caracteres se descartan (son etiquetas, no descripciones).
  * Obras que no describen la planta (química, cultivo, historia…): data-curacion/
    descripciones_fuentes_excluidas.csv, con el motivo. De los demás textos, limpiar() quita la
    fenología, las altitudes, las notas y la distribución que GBIF trae pegadas.
  * Español (petición del autor, 2026-12-28): los textos traducidos están en data-curacion/
    descripciones_traducidas.csv, unidos por la huella del original limpio; si el original cambia, la
    traducción deja de usarse. La ficha dice que es una traducción y conserva el original.
  * Licencias aceptadas: CC0 y CC BY (la del conjunto de datos de origen en GBIF).
  * Reanudable: cada respuesta se guarda en data-fuentes/gbif_descripciones/ (datos de terceros,
    fuera de git) y no se vuelve a pedir salvo con --refrescar.

Salida (la lee la ficha de especie del explorador):
  docs/explorador/data/descripciones/indice.json   ids con descripción + metadatos + flora_hash
  docs/explorador/data/descripciones/b<NNN>.json   lotes de 500 especies (carga perezosa)

Uso:
  python scripts/descargar_descripciones_gbif.py                  # todas (~19.500; aprox. 1 h)
  python scripts/descargar_descripciones_gbif.py --limite 200     # prueba
  python scripts/descargar_descripciones_gbif.py --solo-construir # rehace la salida desde la caché
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from autores import COINCIDE, comparar  # noqa: E402
from flora_hash import sellar  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FLORA = ROOT / "docs" / "data" / "flora.json"
CACHE = ROOT / "data-fuentes" / "gbif_descripciones"
OUT = ROOT / "docs" / "explorador" / "data" / "descripciones"
API = "https://api.gbif.org/v1"
UA = "FloraVenezuela-Explorador/1.0 (uso cientifico; consultas con pausa)"
BUCKET = 500
MIN_CHARS = 40
# Tipo de texto en GBIF -> tipo en la ficha (taxon.js → DESC_TYPES)
TIPOS = {"description": "general", "morphology": "general", "diagnosis": "diagnostic",
         "biology_ecology": "habitat", "habitat": "habitat", "ecology": "habitat"}
LICENCIAS_OK = ("creativecommons.org/publicdomain/zero", "creativecommons.org/licenses/by/")
# Idiomas que se publican (los tratamientos en alemán o latín no se muestran)
IDIOMAS_OK = {"eng", "spa", "por"}
# Los tratamientos taxonómicos (Plazi, PhytoKeys…) parten el texto en secciones con un
# encabezado («HABITAT. — …», «ILLUSTRATIONS. — …»). Solo se publican las que describen la
# planta o su hábitat; fenología, distribución, tipos, ejemplares, etimología, usos, etc. no.
import re  # noqa: E402
ENCABEZADO = re.compile(r"^\s*([A-Za-zÁÉÍÓÚáéíóúñ ,&/]{3,60}?)\s*[.:]?\s*[—–]\s*")
SECCIONES = {"description": "general", "descripción": "general", "descripcion": "general", "morphology": "general",
             "habitat": "habitat", "hábitat": "habitat", "habitat and ecology": "habitat", "habitat & ecology": "habitat",
             "ecology": "habitat", "ecología": "habitat", "habitat and distribution": None}
# Fuentes que no son descripciones aunque GBIF las etiquete así: el protólogo de Linneo (1753, en
# latín, marcado como inglés) y las listas anotadas («checklist»: colector, nombre local y usos).
FUENTES_EXCLUIDAS = re.compile(r"^Species plantarum|checklist", re.I)
# Una descripción general debe describir la planta: sin vocabulario morfológico es otra cosa
# (p. ej. una lista de países etiquetada como «description»).
MORFOLOGIA = re.compile(r"\b(herbs?|shrubs?|shrublets?|trees?|treelets?|lianas?|climbers?|vines?|leaves|leaf|lamina|stems?|petioles?|flowers?|inflorescences?|"
                        r"petals?|sepals?|calyx|corolla|stamens?|fruits?|capsules?|seeds?|hierbas?|arbustos?|árbol(es)?|hojas?|tallos?|flor(es)?|"
                        r"frutos?|semillas?|ervas?|folhas?)\b", re.I)
EXCLUIDAS_CSV = ROOT / "data-curacion" / "descripciones_fuentes_excluidas.csv"
TRADUCIDAS_CSV = ROOT / "data-curacion" / "descripciones_traducidas.csv"
# Lo que GBIF trae pegado al texto y no se publica (regla del autor: ni fenología ni altitudes ni notas)
FENOLOGIA = re.compile(r"\s*(?:\bPhenology\b|\bFlowering\s*(?:&|:|and fruiting|from|in|throughout|peaks|mainly|all year)).*?(?=\bHabitat\s*:|$)", re.S)
NOTAS = re.compile(r"\s*\bNotes\s*:.*$", re.S)
# Altitud en los dos formatos regulares («; elevation: 0 – 600 m», «At elevations of 0 – 150 m»), siempre al
# final una vez quitada la fenología. En prosa no se toca: cortar la frase la dejaría sin sentido.
ALTITUD = re.compile(r"\s*(?:;?\s*elevation: |\bAt (?:an )?elevations? (?:of|below) ).*$", re.S)
# Lista de ejemplares pegada al final de la descripción («Selected specimens: BRAZIL. Pernambuco…»).
EJEMPLARES = re.compile(r"\s*\b(?:(?:Selected|Representative|Additional) specimens?(?: examined)?|Specimens? examined|Material examinado)\s*[.:]"
                        r".*$", re.S)
DISTRIBUCION = re.compile(r"^(?:Widely distributed|Occurs from|Known from|Cited from|In tropical America, this species|This species occurs from|"
                          r"Endemic to|Apresenta distribui)")
PORTE = re.compile(r"\b(?:Trees?|Shrubs?|Treelets?)\b(?=[^.]*\d)")
LATIN = re.compile(r"\b(?:differt|affinis|vel|foliis|folia|squamis|pinnis|laminis|ramulis|rachidibus)\b", re.I)


def limpiar(tipo: str, texto: str) -> str:
    """Texto publicable, o "" si no queda descripción ni hábitat."""
    texto = re.sub(r"</?p>", "", texto).replace("\r", "\n").strip()
    letras = [c for c in texto if c.isalpha()]
    if sum(ord(c) > 0x24F for c in letras) > 0.2 * max(1, len(letras)):
        return ""   # otro alfabeto, aunque GBIF lo marque como inglés
    if len(LATIN.findall(texto[:400])) >= 3:
        return ""   # diagnosis en latín marcada como inglés
    if DISTRIBUCION.match(texto):
        m = PORTE.search(texto)
        texto = texto[m.start():] if m else ""
    texto = EJEMPLARES.sub("", texto)
    if tipo == "habitat":
        texto = re.sub(r"^(?:Ecology\.?|Habitat(?: & Ecology)?\s*[.:-]?)\s*", "", texto)
        texto = NOTAS.sub("", FENOLOGIA.sub("", texto))
        texto = ALTITUD.sub("", texto)
        texto = re.sub(r"^Habitat\s*:\s*", "", texto.strip())
    return texto.strip(" ;,\n")


def huella(texto: str) -> str:
    return hashlib.sha1(texto.encode("utf-8")).hexdigest()[:12]


def leer_csv(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(x for x in f if not x.startswith("#")))


LIC_TXT = {"publicdomain/zero/1.0": "CC0 1.0", "licenses/by/4.0": "CC BY 4.0", "licenses/by/3.0": "CC BY 3.0"}


def get(url: str, pausa: float, reintentos: int = 5):
    espera = max(pausa, 1.0)
    for _ in range(reintentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=40) as r:
                out = json.loads(r.read().decode("utf-8"))
            time.sleep(pausa)
            return out
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(espera); espera *= 2; continue
            return None
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ConnectionError, OSError):
            time.sleep(espera); espera *= 2
    raise RuntimeError(f"sin respuesta: {url}")


def consultar(sp: dict, pausa: float) -> dict:
    """Respuesta cruda para una especie: emparejamiento GBIF y descripciones (todas las páginas)."""
    q = urllib.parse.urlencode({"name": sp["nombre"], "kingdom": "Plantae", "strict": "true"})
    m = get(f"{API}/species/match?{q}", pausa) or {}
    out = {"nombre": sp["nombre"], "match": {k: m.get(k) for k in ("usageKey", "canonicalName", "status", "matchType", "rank")}, "d": []}
    k = m.get("usageKey")
    if not k or m.get("matchType") != "EXACT":
        return out
    off = 0
    while True:
        page = get(f"{API}/species/{k}/descriptions?limit=100&offset={off}", pausa) or {}
        res = page.get("results", [])
        out["d"].extend({x: r.get(x) for x in ("type", "language", "source", "sourceTaxonKey", "description")} for r in res)
        if page.get("endOfRecords", True) or not res:
            break
        off += len(res)
    return out


_ds_lock = threading.Lock()


def datos_de_origen(sk: int, pausa: float, cache: dict) -> dict:
    """Conjunto de datos de un taxón de origen: título, licencia y cita (con caché)."""
    with _ds_lock:
        if sk in cache:
            return cache[sk]
    t = get(f"{API}/species/{sk}", pausa) or {}
    ds = get(f"{API}/dataset/{t['datasetKey']}", pausa) if t.get("datasetKey") else None
    info = {"dataset": (ds or {}).get("title", ""), "license": (ds or {}).get("license", ""),
            "cita": ((ds or {}).get("citation") or {}).get("text", ""), "datasetKey": t.get("datasetKey", ""),
            "asTaxon": t.get("scientificName", "")}
    with _ds_lock:
        cache[sk] = info
    return info


def es_mismo_nombre(sp_nombre: str, match: dict) -> bool:
    return (match.get("canonicalName") or "").replace("×", "").split() == sp_nombre.replace("×", "").split() and match.get("status") == "ACCEPTED"


BACKBONE = "d7dddbf4-2cf0-4f39-9b2a-bb099caae36c"   # taxonomía de GBIF


def clave_por_autor(sp: dict, pausa: float) -> dict | None:
    """Si el emparejamiento de GBIF no decide (varios nombres iguales de autores distintos), el registro
    del mismo nombre cuyo autor es el de flora.json (autores.COINCIDE); solo si hay uno."""
    q = urllib.parse.urlencode({"name": sp["nombre"].replace("× ", ""), "datasetKey": BACKBONE, "limit": 100})
    res = (get(f"{API}/species?{q}", pausa) or {}).get("results", [])
    con = [(comparar(sp["autor"], r.get("authorship") or ""), r) for r in res if r.get("kingdom") == "Plantae" and sp["autor"]]
    for clase in COINCIDE:
        hit = [r for c, r in con if c == clase]
        if hit:
            return {"usageKey": hit[0]["key"], "scientificName": hit[0]["scientificName"]} if len(hit) == 1 else None
    return None


def claves_gbif(especies: list[dict]) -> dict:
    """Clave de cada especie en GBIF, para enlazar a su página: la búsqueda por nombre de gbif.org ya no
    conserva el nombre y abre la lista general. {id: clave} si el nombre coincide; {id: [clave, nombre]} si
    GBIF lo escribe con otra grafía. Sin entrada: GBIF no tiene la especie con ese nombre."""
    r = {}
    for sp in especies:
        f = CACHE / f"{sp['powo_id']}.json"
        if not f.exists():
            continue
        raw = json.loads(f.read_text(encoding="utf-8"))
        m = raw.get("match") or {}
        if raw.get("clave_autor"):
            r[str(sp["id"])] = raw["clave_autor"]["usageKey"]
            continue
        if not m.get("usageKey") or m.get("rank") not in ("SPECIES", None):
            continue
        if m.get("matchType") == "EXACT":
            r[str(sp["id"])] = m["usageKey"]
        elif m.get("matchType") == "FUZZY":
            r[str(sp["id"])] = [m["usageKey"], m.get("canonicalName") or ""]
    return r


def construir(especies: list[dict], pausa: float):
    ds_cache_f = CACHE / "_datasets.json"
    ds_cache = {int(k): v for k, v in json.loads(ds_cache_f.read_text(encoding="utf-8")).items()} if ds_cache_f.exists() else {}
    lotes: dict[int, dict] = {}
    con, consultadas, sin_match, descartes = [], 0, 0, {"tipo": 0, "corto": 0, "idioma": 0, "fuente": 0, "seccion": 0, "no_morfologico": 0, "licencia": 0, "obra_excluida": 0, "sin_texto_util": 0}
    excluidas = {f["fuente"] for f in leer_csv(EXCLUIDAS_CSV)}
    traducidas = {f["huella"]: f["texto_es"] for f in leer_csv(TRADUCIDAS_CSV)}
    usadas: set[str] = set()
    for sp in especies:
        cf = CACHE / f"{sp['powo_id']}.json"
        if not cf.exists():
            continue
        consultadas += 1
        raw = json.loads(cf.read_text(encoding="utf-8"))
        if raw.get("nombre") != sp["nombre"]:   # la caché es de otra versión de flora.json
            continue
        if not es_mismo_nombre(sp["nombre"], raw.get("match", {})):
            sin_match += 1
            continue
        items, vistos = [], set()
        for r in raw.get("d", []):
            tipo = TIPOS.get((r.get("type") or "").strip().lower())
            texto = (r.get("description") or "").strip()
            if not tipo:
                descartes["tipo"] += 1; continue
            if len(texto) < MIN_CHARS:
                descartes["corto"] += 1; continue
            if (r.get("language") or "") not in IDIOMAS_OK:
                descartes["idioma"] += 1; continue
            if FUENTES_EXCLUIDAS.search(r.get("source") or ""):
                descartes["fuente"] += 1; continue
            m = ENCABEZADO.match(texto)
            if m:   # sección con encabezado: solo descripción y hábitat
                sec = SECCIONES.get(m.group(1).strip().lower())
                if not sec:
                    descartes["seccion"] += 1; continue
                tipo, texto = sec, texto[m.end():].strip()
            if tipo == "general" and not MORFOLOGIA.search(texto):
                descartes["no_morfologico"] += 1; continue
            info = datos_de_origen(r["sourceTaxonKey"], pausa, ds_cache) if r.get("sourceTaxonKey") else {}
            lic = info.get("license", "")
            if not any(x in lic for x in LICENCIAS_OK):
                descartes["licencia"] += 1; continue
            if (r.get("source") or info.get("dataset") or "").strip() in excluidas:
                descartes["obra_excluida"] += 1; continue
            texto = limpiar(tipo, texto)
            if len(texto) < 15 or (tipo == "general" and not MORFOLOGIA.search(texto)):
                descartes["sin_texto_util"] += 1; continue
            clave = (tipo, texto[:200])
            if clave in vistos:
                continue
            vistos.add(clave)
            items.append({
                "tipo": tipo, "texto": texto,
                "fuente": (r.get("source") or info.get("dataset") or "").strip(),
                "dataset": info.get("dataset", ""), "license": next((v for k, v in LIC_TXT.items() if k in lic), lic),
                "idioma": r.get("language") or "", "via": "GBIF", "datasetKey": info.get("datasetKey", ""),
                "asTaxon": info.get("asTaxon", ""),
            })
            h = huella(texto)
            if h in traducidas and items[-1]["idioma"] != "spa":
                items[-1]["es"] = traducidas[h]
                usadas.add(h)
        if not items:
            continue
        b = sp["id"] // BUCKET
        lotes.setdefault(b, {})[str(sp["id"])] = {"powo_id": sp["powo_id"], "gbif": raw["match"]["usageKey"], "d": items}
        con.append(sp["id"])
    ds_cache_f.write_text(json.dumps(ds_cache, ensure_ascii=False), encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("b*.json"):
        old.unlink()
    for b, data in lotes.items():
        (OUT / f"b{b:03d}.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    indice = sellar({
        "meta": {
            "generado": time.strftime("%Y-%m-%d %H:%M"),
            "fuente": "GBIF, API de especies (/v1/species/{key}/descriptions): tratamientos taxonómicos publicados con licencia CC0 o CC BY",
            "consultadas": consultadas, "con_descripcion": len(con), "sin_nombre_exacto_en_gbif": sin_match,
            "descartados": descartes, "tam_lote": BUCKET,
        },
        "ids": sorted(con),
    })
    (OUT / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    claves = claves_gbif(especies)
    (OUT.parent / "gbif_claves.json").write_text(json.dumps(sellar({
        "meta": {"fuente": "GBIF, API de especies (/v1/species/match): clave de la especie en la taxonomía de GBIF"},
        "species": claves}), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Claves de GBIF: {len(claves):,} especies de {len(especies):,}")
    sobran = set(traducidas) - usadas
    if sobran:
        print(f"  aviso: {len(sobran)} traducciones no corresponden a ningún texto publicado: {sorted(sobran)[:5]}")
    print(f"Salida: {len(con):,} especies con descripción de {consultadas:,} consultadas "
          f"({sin_match:,} sin nombre aceptado idéntico en GBIF; textos descartados: {descartes}) -> {OUT.relative_to(ROOT)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limite", type=int, default=0, help="Máximo de especies nuevas a consultar (0 = todas)")
    ap.add_argument("--pausa", type=float, default=0.1, help="Segundos de pausa tras cada petición (por hilo)")
    ap.add_argument("--hilos", type=int, default=4, help="Peticiones simultáneas (por defecto 4)")
    ap.add_argument("--refrescar", action="store_true", help="Vuelve a pedir aunque exista en la caché")
    ap.add_argument("--solo-construir", action="store_true", help="No descarga; rehace la salida desde la caché")
    a = ap.parse_args()

    flora = json.loads(FLORA.read_text(encoding="utf-8"))
    especies = [{"id": s[0], "nombre": s[3], "powo_id": s[19], "autor": s[25] or ""} for s in flora["species"] if s[19]]
    CACHE.mkdir(parents=True, exist_ok=True)
    if not a.solo_construir:
        pendientes = [s for s in especies if a.refrescar or not (CACHE / f"{s['powo_id']}.json").exists()]
        if a.limite:
            pendientes = pendientes[: a.limite]
        print(f"Consultando GBIF: {len(pendientes):,} especies ({a.hilos} hilos). Ctrl+C para detener; se reanuda donde quedó.", flush=True)
        t0, hechos = time.time(), [0]

        def tarea(sp):
            try:
                raw = consultar(sp, a.pausa)
            except RuntimeError as e:
                print(f"  aviso: {sp['nombre']}: {e}", flush=True)
                return
            (CACHE / f"{sp['powo_id']}.json").write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            hechos[0] += 1
            if hechos[0] % 250 == 0:
                rate = hechos[0] / max(1e-6, time.time() - t0)
                print(f"  {hechos[0]:,}/{len(pendientes):,} ({rate:.1f}/s, faltan ~{(len(pendientes) - hechos[0]) / max(rate, 1e-6) / 60:.0f} min)", flush=True)

        with ThreadPoolExecutor(max_workers=a.hilos) as ex:
            list(ex.map(tarea, pendientes))
        # Especies que el emparejamiento por nombre no decide: por autor
        def por_autor(sp):
            f = CACHE / f"{sp['powo_id']}.json"
            raw = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
            if raw and raw["match"].get("matchType") in ("NONE", "HIGHERRANK") and "clave_autor" not in raw:
                raw["clave_autor"] = clave_por_autor(sp, a.pausa)
                f.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")

        with ThreadPoolExecutor(max_workers=a.hilos) as ex:
            list(ex.map(por_autor, especies))
    construir(especies, a.pausa)


if __name__ == "__main__":
    main()
