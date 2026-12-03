# -*- coding: utf-8 -*-
"""
descargar_descripciones_powo.py
===============================
EN DESUSO (2026-12-02): la API de POWO responde con una comprobación anti-bots de Cloudflare
(HTTP 403), así que este script no puede descargar nada y no debe intentar saltársela. Las
descripciones se obtienen ahora de GBIF con scripts/descargar_descripciones_gbif.py, que escribe
la misma salida (docs/explorador/data/descripciones/). Se conserva como referencia.

Descarga las descripciones morfológicas y de hábitat que Plants of the World
Online (POWO, Royal Botanic Gardens, Kew) publica para cada especie del portal,
conservando SIEMPRE la obra de origen de cada texto (Flora do Brasil, Flora de
Colombia, Flora of the Guianas, etc.).

  * Reanudable: cada respuesta se guarda en data-curacion/powo_cache/<powo_id>.json
    y no se vuelve a pedir (usar --refrescar para forzarlo).
  * Educado con el servidor: pausa configurable entre peticiones y reintentos con
    espera creciente ante errores 429/5xx.
  * Solo se publican textos que traen fuente; los que no la traen se descartan.

Salida (consumida por la ficha de especie del explorador):
  docs/explorador/data/descripciones/indice.json      ids con descripción + metadatos
  docs/explorador/data/descripciones/b<NNN>.json      lotes de 500 especies (carga perezosa)

Uso:
  python scripts/descargar_descripciones_powo.py                 # todas (~19.500, varias horas)
  python scripts/descargar_descripciones_powo.py --limite 50     # prueba rápida
  python scripts/descargar_descripciones_powo.py --solo-endemicas
  python scripts/descargar_descripciones_powo.py --solo-construir # rehace la salida desde la caché

Antes de publicar el sitio, revise los términos de uso de POWO para la
reutilización de textos: https://powo.science.kew.org/terms-and-conditions
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FLORA = ROOT / "docs" / "data" / "flora.json"
CACHE = ROOT / "data-curacion" / "powo_cache"
OUT = ROOT / "docs" / "explorador" / "data" / "descripciones"
API = "https://powo.science.kew.org/api/2/taxon/urn:lsid:ipni.org:names:{id}?fields=descriptions"
BUCKET = 500
UA = "FloraVenezuela-Explorador/1.0 (uso científico; descarga respetuosa con pausas)"

TEXT_KEYS = ("description", "text", "value")
SOURCE_KEYS = ("source", "sourceName", "title", "citation", "bibliographicCitation")
META_KEYS = ("license", "rights", "rightsHolder", "accessRights", "bibliographicCitation", "citation", "references")


def fetch(pid: str, pausa: float, reintentos: int = 5):
    url = API.format(id=pid)
    espera = max(pausa, 1.0)
    for intento in range(reintentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {"_estado": 404}
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(espera); espera *= 2; continue
            return {"_estado": e.code}
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            time.sleep(espera); espera *= 2
    return {"_estado": "sin_respuesta"}


def normalizar(resp: dict) -> list[dict]:
    """Recorre la estructura de `descriptions` (sea cual sea su anidamiento) y
    extrae cada texto con su tipo, su fuente y los metadatos de derechos que haya."""
    items: list[dict] = []
    raiz = resp.get("descriptions") if isinstance(resp, dict) else None
    if not raiz:
        return items

    def walk(node, tipo: str, fuente: str, meta: dict, ctx: dict):
        if isinstance(node, dict):
            f = next((node[k] for k in SOURCE_KEYS if isinstance(node.get(k), str) and node.get(k).strip()), fuente)
            m = dict(meta)
            for k in META_KEYS:
                if isinstance(node.get(k), str) and node[k].strip():
                    m[k] = node[k].strip()
            c = dict(ctx)
            if "fromSynonym" in node:
                c["fromSynonym"] = bool(node["fromSynonym"])
            if isinstance(node.get("asTaxon"), str):
                c["asTaxon"] = node["asTaxon"]
            txt = next((node[k] for k in TEXT_KEYS if isinstance(node.get(k), str) and len(node.get(k).strip()) > 3), None)
            if txt:
                items.append({"tipo": tipo, "texto": txt.strip(), "fuente": (f or "").strip(), **m, **c})
            for k, v in node.items():
                if isinstance(v, (dict, list)):
                    walk(v, k if not k.isdigit() else tipo, f, m, c)
        elif isinstance(node, list):
            for v in node:
                walk(v, tipo, fuente, meta, ctx)

    walk(raiz, "general", "", {}, {})
    # Deduplicar y descartar textos sin fuente (requisito de trazabilidad)
    vistos, out = set(), []
    for it in items:
        if not it["fuente"]:
            continue
        clave = (it["tipo"], it["texto"][:200], it["fuente"])
        if clave in vistos:
            continue
        vistos.add(clave)
        out.append(it)
    return out


def construir(especies):
    OUT.mkdir(parents=True, exist_ok=True)
    lotes: dict[int, dict] = {}
    con, sin_fuente, consultadas = [], 0, 0
    for sp in especies:
        cf = CACHE / f"{sp['powo_id']}.json"
        if not cf.exists():
            continue
        consultadas += 1
        resp = json.loads(cf.read_text(encoding="utf-8"))
        desc = normalizar(resp)
        if not desc:
            if resp.get("descriptions"):
                sin_fuente += 1
            continue
        b = sp["id"] // BUCKET
        lotes.setdefault(b, {})[str(sp["id"])] = {"powo_id": sp["powo_id"], "d": desc}
        con.append(sp["id"])
    for b, data in lotes.items():
        (OUT / f"b{b:03d}.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    indice = {
        "meta": {
            "generado": time.strftime("%Y-%m-%d %H:%M"),
            "fuente": "Plants of the World Online (POWO), Royal Botanic Gardens, Kew — API /api/2/taxon?fields=descriptions",
            "consultadas": consultadas, "con_descripcion": len(con), "descartadas_sin_fuente": sin_fuente,
            "tam_lote": BUCKET,
        },
        "ids": sorted(con),
    }
    (OUT / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Salida: {len(con):,} especies con descripción ({consultadas:,} consultadas; {sin_fuente} con textos sin fuente descartados) -> {OUT.relative_to(ROOT)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limite", type=int, default=0, help="Máximo de especies nuevas a consultar (0 = todas)")
    ap.add_argument("--pausa", type=float, default=0.6, help="Segundos entre peticiones (por defecto 0.6)")
    ap.add_argument("--solo-endemicas", action="store_true", help="Solo especies endémicas de Venezuela")
    ap.add_argument("--refrescar", action="store_true", help="Vuelve a pedir aunque exista en la caché")
    ap.add_argument("--solo-construir", action="store_true", help="No descarga; rehace la salida desde la caché")
    a = ap.parse_args()

    flora = json.loads(FLORA.read_text(encoding="utf-8"))
    especies = [{"id": s[0], "nombre": s[3], "powo_id": s[19], "bio": s[23]} for s in flora["species"] if s[19]]
    if a.solo_endemicas:
        especies = [s for s in especies if s["bio"] == 0]
    CACHE.mkdir(parents=True, exist_ok=True)

    if not a.solo_construir:
        pendientes = [s for s in especies if a.refrescar or not (CACHE / f"{s['powo_id']}.json").exists()]
        if a.limite:
            pendientes = pendientes[: a.limite]
        print(f"Consultando POWO: {len(pendientes):,} especies (pausa {a.pausa}s). Ctrl+C para detener; se reanuda donde quedó.")
        t0 = time.time()
        try:
            for i, sp in enumerate(pendientes, 1):
                resp = fetch(sp["powo_id"], a.pausa)
                (CACHE / f"{sp['powo_id']}.json").write_text(json.dumps(resp, ensure_ascii=False), encoding="utf-8")
                if i % 50 == 0 or i == len(pendientes):
                    rate = i / max(1e-6, time.time() - t0)
                    print(f"  {i:,}/{len(pendientes):,}  ({rate:.1f}/s, faltan ~{(len(pendientes)-i)/max(rate,1e-6)/60:.0f} min)")
                time.sleep(a.pausa)
        except KeyboardInterrupt:
            print("\nInterrumpido: lo descargado queda en caché.")
    construir(especies)


if __name__ == "__main__":
    sys.exit(main())
