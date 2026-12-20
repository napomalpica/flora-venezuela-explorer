# -*- coding: utf-8 -*-
"""
esfuerzo_muestreo.py — dónde se ha colectado más y dónde falta explorar
======================================================================
Petición del autor (2026-12-19). Divide el país en cuadros de 50 × 50 km de igual superficie y guarda, en cada
uno y siempre POR SEPARADO:

  Ejemplares de herbario (GBIF y PteridoPortal) que son punto GPS del portal (calidad_gbif, coordenadas_relleno)
    ej   ejemplares; n = colectas (ejemplares sin los duplicados del mismo colector, número y especie)
    s    especies; c = completitud, % (especies registradas / esperadas, Chao1; Chao 1984), solo con n >= MIN_COLECTAS
    y    año de la última colecta; dec = ejemplares por década
  Bibliografía del proyecto con lugar
    ob   obras regionales cuyo sitio de estudio no es mayor que un cuadro: [id_obra, especies citadas en el sitio,
         lugares de la obra (obras.json → lugares)]
    b    especies distintas citadas por esas obras
    pr   protólogos y revisiones que sitúan una planta en un municipio del cuadro: [índice de cita, especies]
    am   obras que estudian un área mayor que un cuadro y que lo incluye: [id_obra, especies citadas en esa área,
         lugares]. Son estudios de la zona y cuentan como tales, pero no dicen en qué cuadro se vio cada planta
    ba   especies distintas citadas por las obras de am
    e    estudios del cuadro, para el mapa: 0 ninguno, 1 solo de un área mayor (am), n + 1 = n obras con sitio (ob)
  st     especies distintas entre ejemplares y obras con sitio (unión: nunca la suma)
  k      nivel de conocimiento, 0 a 3 (ver UMBRALES); kb = 1 si lo alcanza solo por la bibliografía

Un sitio (polígono, punto o municipio que imprime la obra) cuenta en los cuadros que contienen al menos
MIN_PARTE_SITIO de él y siempre en el que tiene la parte mayor. El municipio solo se usa para las especies que la obra no sitúa ya en
un sitio más preciso dentro de él. Las obras sin ningún sitio (solo dan el estado)
no se reparten entre cuadros: van en meta.obras_sin_sitio. Las plantas cultivadas no cuentan.
Las especies cuestionadas por la bibliografía (respaldo.json → meta.niveles_sin_contar) no cuentan como especies; sus
colectas sí, porque la planta se colectó aunque el nombre esté en duda.

Salida: docs/explorador/data/esfuerzo.geojson (sellado). Verificado con R18 (verificar_analisis_areas.mjs).
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import shapely
from pyproj import Transformer
from shapely.geometry import box, shape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calidad_gbif  # noqa: E402
import coordenadas_relleno  # noqa: E402
import generar_ocurrencias_gps as ocu  # noqa: E402
import leer_gbif  # noqa: E402
from flora_hash import sellar  # noqa: E402
from territorio import TOLERANCIA_FRONTERA_KM  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATOS = ROOT / "docs" / "explorador" / "data"
ZONAS = ROOT / "docs" / "data" / "zonas_regionales.geojson"
SALIDA = DATOS / "esfuerzo.geojson"

LADO_KM = 50
AREA_CUADRO_KM2 = LADO_KM ** 2
MIN_TIERRA = 0.25        # un cuadro con menos tierra que esto se une al vecino con más borde común
MIN_COLECTAS = 50        # con menos colectas no se estima la completitud
MIN_PARTE_SITIO = 0.25
# Niveles de conocimiento. Colectas por 100 km² (y no totales) para tratar igual los cuadros de costa y frontera.
UMBRALES = {"dens_alta": 8, "dens_baja": 2, "comp_alta": 70, "comp_media": 50, "biblio_media": 100, "biblio_baja": 20}
PROY = "+proj=laea +lat_0=7 +lon_0=-66 +datum=WGS84 +units=m"   # azimutal de Lambert: conserva las superficies
A_M = Transformer.from_crs(4326, PROY, always_xy=True)
A_GEO = Transformer.from_crs(PROY, 4326, always_xy=True)


def leer(ruta):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def proyectar(g, t):
    return shapely.transform(g, lambda c: np.column_stack(t.transform(c[:, 0], c[:, 1])))


def en_metros(geojson):
    return shapely.make_valid(proyectar(shapely.force_2d(shape(geojson)), A_M))


def cuadricula(pais):
    lado = LADO_KM * 1000
    x0, y0, x1, y1 = pais.bounds
    shapely.prepare(pais)
    piezas = []
    for j in range(int(y1 // lado), int(y0 // lado) - 1, -1):        # de norte a sur y de oeste a este
        for i in range(int(x0 // lado), int(x1 // lado) + 1):
            q = box(i * lado, j * lado, (i + 1) * lado, (j + 1) * lado)
            if pais.intersects(q):
                g = q.intersection(pais)
                if g.area > 0:
                    piezas.append(g)
    # Retazos de costa y frontera: al vecino con más borde común (una isla sin vecino queda sola)
    minimo = MIN_TIERRA * AREA_CUADRO_KM2 * 1e6
    sueltas = set()
    while True:
        peq = [(g.area, k) for k, g in enumerate(piezas) if g.area < minimo and k not in sueltas]
        if not peq:
            return piezas
        k = min(peq)[1]
        borde = [(piezas[k].boundary.intersection(g.boundary).length if j != k and g.distance(piezas[k]) < 1 else 0, j)
                 for j, g in enumerate(piezas)]
        largo, j = max(borde)
        if largo < 100:
            sueltas.add(k)
            continue
        piezas[j] = shapely.union_all([piezas[j], piezas[k]], grid_size=0.01)
        piezas.pop(k)
        sueltas = {s - (s > k) for s in sueltas}


def clave_colecta(row, sp):
    """Colector y número de campo: el mismo pliego repartido entre herbarios es una sola colecta."""
    num = re.sub(r"\D", "", row.get("recordNumber") or "")
    primero = re.split(r"[;|&]| and | y | et ", (row.get("recordedBy") or "").lower())[0]
    palabras = re.findall(r"[^\W\d_]{3,}", primero)
    return (max(palabras, key=len), num, sp) if num and palabras else None


def anio(row):
    a = (row.get("year") or row.get("eventDate") or "")[:4]
    return int(a) if a.isdigit() and 1700 < int(a) < 2100 else None


def ejemplares():
    exact, bino = ocu.load_flora_lookup()
    for src, fuentes in zip("GP", ocu.discover_dwc_sources()):
        kw = {"fuente": "pterido"} if src == "P" else {}
        for fp, interno in fuentes:
            relleno = coordenadas_relleno.detectar_coordenadas(fp, interno, **kw)
            cal = calidad_gbif.cargar(fp, interno, **kw)
            filas = leer_gbif.filas_pteridoportal(fp, interno) if kw else leer_gbif.filas_gbif_zip(fp, interno)
            for row in filas:
                try:
                    lat, lon = float(row.get("decimalLatitude") or ""), float(row.get("decimalLongitude") or "")
                except ValueError:
                    continue
                if not (ocu.VE_LAT_MIN <= lat <= ocu.VE_LAT_MAX and ocu.VE_LON_MIN <= lon <= ocu.VE_LON_MAX):
                    continue
                if coordenadas_relleno.motivo(row, lat, lon, relleno) or cal.motivo_no_gps(row):
                    continue
                sp = ocu.match_species_id(row, exact, bino)
                if sp is not None:
                    yield lon, lat, sp, anio(row), clave_colecta(row, sp)


def completitud(especies: Counter, colectas: int):
    """Especies registradas / esperadas (Chao1 con corrección de sesgo), en %; solo con MIN_COLECTAS o más."""
    n, s = sum(especies.values()), len(especies)
    if colectas < MIN_COLECTAS or not n:
        return None
    f1 = sum(v == 1 for v in especies.values())
    f2 = sum(v == 2 for v in especies.values())
    return round(100 * s / (s + (n - 1) / n * f1 * (f1 - 1) / (2 * (f2 + 1))))


def nivel(dens, comp, b, ba):
    """(nivel 0-3, 1 si solo lo alcanza por la bibliografía). Un estudio de área mayor que el cuadro llega como mucho
    al nivel 1: hay estudio de la zona, pero no se sabe cuántas de sus especies se vieron en el cuadro."""
    u = UMBRALES
    comp = comp or 0
    e = (3 if dens >= u["dens_alta"] and comp >= u["comp_alta"] else
         2 if dens >= u["dens_alta"] and comp >= u["comp_media"] else 1 if dens >= u["dens_baja"] else 0)
    p = 2 if b >= u["biblio_media"] else 1 if max(b, ba) >= u["biblio_baja"] else 0
    return max(e, p), int(p > e)


def main():
    est = {f["properties"]["id"]: en_metros(f["geometry"]) for f in leer(DATOS / "estados.geojson")["features"]}
    # Un islote suelto de menos de 1 km² no se ve a esta escala ni forma un cuadro útil
    cuadros = [g for g in cuadricula(shapely.union_all(list(est.values()))) if g.area >= 1e6]
    arbol = shapely.STRtree(cuadros)
    print(f"1) {len(cuadros)} cuadros de {LADO_KM} km")

    # --- Ejemplares ---
    E = list(ejemplares())
    xy = np.column_stack(A_M.transform([e[0] for e in E], [e[1] for e in E]))
    q, c = arbol.query_nearest(shapely.points(xy), max_distance=TOLERANCIA_FRONTERA_KM * 1000, all_matches=False)
    D = [{"ej": 0, "esp": Counter(), "vistas": set(), "y": None, "dec": Counter(), "ob": defaultdict(set),
          "pr": defaultdict(set), "am": defaultdict(set), "lug": defaultdict(set)} for _ in cuadros]
    decadas = Counter()
    for k, cel in zip(q.tolist(), c.tolist()):
        _, _, sp, a, clave = E[k]
        d = D[cel]
        d["ej"] += 1
        if a:
            d["y"] = max(d["y"] or 0, a)
            d["dec"][a // 10 * 10] += 1
            decadas[a // 10 * 10] += 1
        if clave:
            if clave in d["vistas"]:
                continue
            d["vistas"].add(clave)
        d["esp"][sp] += 1
    print(f"2) {len(E):,} ejemplares con punto válido; {len(q):,} en un cuadro")

    # --- Bibliografía: sitios de cada obra → (geometría, especies, lugar) ---
    mun = {f["properties"]["id"]: en_metros(f["geometry"]) for f in leer(DATOS / "municipios.geojson")["features"]}
    M = leer(DATOS / "municipios_especies.json")
    evid = leer(DATOS / "evidencia.json")["species"]
    R = leer(DATOS / "respaldo.json")
    fuera = {int(sid) for sid, v in R["species"].items() if v["n"] in R["meta"]["niveles_sin_contar"]}
    obras = {o["id_obra"]: o for o in leer(DATOS / "obras.json")["obras"]}
    por_obra, por_lugar = defaultdict(set), defaultdict(set)
    for sid, r in evid.items():
        if int(sid) in fuera:
            continue
        for x in r.get("reg", []):
            por_obra[x[0]].add(int(sid))
            for lugar in (x[2] if len(x) > 2 else []):
                por_lugar[x[0], lugar].add(int(sid))
    sitios = []
    for f in leer(ZONAS)["features"]:
        o, lugar = f["properties"]["id_obra"], f["properties"].get("lugar")
        sitios.append((o, en_metros(f["geometry"]), por_lugar[o, lugar] if lugar else por_obra[o], lugar))
    de_mun, de_cita = defaultdict(set), defaultdict(set)
    for sid, ms in M["species"].items():
        if int(sid) in fuera:
            continue
        for m, v in ms.items():
            for o in v.get("r", []):
                de_mun[o, m].add(int(sid))
            for p in v.get("p", []):
                de_cita[p, m].add(int(sid))
    # Un municipio es menos preciso que el sitio de la obra: solo para las especies sin sitio menor dentro de él
    de_obra = defaultdict(list)
    for o, g, especies, _ in sitios:
        de_obra[o].append((g, especies))
    for (o, m), especies in de_mun.items():
        ya = set().union(*[s for g, s in de_obra[o] if g.area <= mun[m].area and g.intersects(mun[m])])
        sitios.append((o, mun[m], especies - ya, None))

    def repartir(g):
        """Cuadros de un sitio: los que tienen >= MIN_PARTE_SITIO de él y el de la parte mayor."""
        out = set()
        for p in ([g] if g.area > 0 else shapely.get_parts(g)):   # varios puntos: cada uno en su cuadro
            if p.area == 0:
                h = arbol.query_nearest(p, max_distance=TOLERANCIA_FRONTERA_KM * 1000, all_matches=False)
                out.update(int(i) for i in h)
                continue
            a = {int(i): cuadros[i].intersection(p).area for i in arbol.query(p, predicate="intersects")}
            if a:
                mayor = max(a, key=a.get)
                out |= {i for i, v in a.items() if v >= MIN_PARTE_SITIO * p.area or i == mayor}
        return out

    localizadas, con_area = set(), set()
    for o, g, especies, lugar in sitios:
        if not especies:
            continue
        if g.area <= AREA_CUADRO_KM2 * 1e6:
            destino = repartir(g)
            for i in destino:
                D[i]["ob"][o] |= especies
                D[i]["lug"]["ob", o] |= {lugar} - {None}
            if destino:
                localizadas.add(o)
        else:
            for i in arbol.query(g, predicate="intersects"):
                if cuadros[i].intersection(g).area >= 0.05 * cuadros[i].area:
                    D[int(i)]["am"][o] |= especies
                    D[int(i)]["lug"]["am", o] |= {lugar} - {None}
                    con_area.add(o)
    citas, idx = [], {}
    for (p, m), especies in de_cita.items():
        if mun[m].area > AREA_CUADRO_KM2 * 1e6:
            continue
        cita = re.sub(r"\s*Página: .*$", "", M["citas"][p])
        if cita not in idx:
            idx[cita] = len(citas)
            citas.append(cita)
        for i in repartir(mun[m]):
            D[i]["pr"][idx[cita]] |= especies
    # Protólogos y revisiones que citan la planta en un estado, con o sin municipio
    por_estado = defaultdict(set)
    for L in leer(DATOS / "protologos.json")["species"].values():
        for x in L:
            for s in x.get("est", []):
                por_estado[s].add(x["cita"])
    sin_sitio = sorted(set(obras) - localizadas - con_area)
    solo_amplias = sorted(con_area - localizadas)
    assert localizadas | con_area <= set(obras)
    print(f"3) {len(obras)} obras: {len(localizadas)} con algún sitio, {len(solo_amplias)} solo de área amplia, "
          f"{len(sin_sitio)} sin sitio; {len(citas)} protólogos y revisiones con municipio")

    feats, niveles = [], Counter()
    nom = {m: v[0] for m, v in M["municipios"].items()}
    arbol_mun, ids_mun = shapely.STRtree(list(mun.values())), list(mun)
    for i, (g, d) in enumerate(zip(cuadros, D)):
        km2 = g.area / 1e6
        n = sum(d["esp"].values())
        esp = Counter({s: v for s, v in d["esp"].items() if s not in fuera})
        amplias = set().union(*d["am"].values())
        biblio = set().union(*d["ob"].values()) if d["ob"] else set()
        comp, dens = completitud(esp, n), 100 * n / km2
        k, kb = nivel(dens, comp, len(biblio), len(amplias))
        niveles[k] += 1
        ests = sorted(((g.intersection(e).area, s) for s, e in est.items() if g.intersects(e)), reverse=True)
        muns = sorted(((g.intersection(mun[ids_mun[j]]).area, ids_mun[j]) for j in arbol_mun.query(g, predicate="intersects")),
                      reverse=True)[:3]
        geo = json.loads(shapely.to_geojson(shapely.set_precision(proyectar(g, A_GEO), 1e-4)))
        feats.append({"type": "Feature", "geometry": geo, "properties": {
            "id": i, "km2": round(km2), "est": [s for a, s in ests if a >= 0.02 * g.area],
            "mun": [nom[m] for a, m in muns if a >= 0.1 * g.area],
            "ej": d["ej"], "n": n, "d": round(dens, 2), "s": len(esp), "c": comp, "y": d["y"],
            "dec": {str(a): v for a, v in sorted(d["dec"].items())},
            **{c: sorted(([o, len(v), sorted(d["lug"][c, o])] for o, v in d[c].items()), key=lambda x: (-x[1], x[0]))
               for c in ("ob", "am")},
            "ba": len(amplias), "e": len(d["ob"]) + 1 if d["ob"] else int(bool(d["am"])),
            "b": len(biblio), "pr": sorted([p, len(v)] for p, v in d["pr"].items()),
            "st": len(biblio | set(esp)), "k": k, "kb": kb}})
    # De las obras que sitúan solo una parte de sus especies en un cuadro: cuántas
    situadas = defaultdict(set)
    for d in D:
        for o, v in d["ob"].items():
            situadas[o] |= v
    payload = {"type": "FeatureCollection", "meta": {
        "lado_km": LADO_KM, "min_colectas": MIN_COLECTAS, "min_parte_sitio": MIN_PARTE_SITIO, "umbrales": UMBRALES,
        "ejemplares": len(E), "ejemplares_en_cuadros": len(q), "colectas": sum(f["properties"]["n"] for f in feats),
        "decadas": {str(a): v for a, v in sorted(decadas.items())}, "cuadros_por_nivel": [niveles[k] for k in range(4)],
        "obras_localizadas": sorted(localizadas),
        "especies_situadas": {o: [len(v), len(por_obra[o])] for o, v in sorted(situadas.items()) if o in con_area}, "obras_solo_amplias": solo_amplias, "obras_sin_sitio": sin_sitio,
        "protologos_por_estado": {s: len(v) for s, v in sorted(por_estado.items())},
        "citas": citas}, "features": feats}
    sellar(payload)
    SALIDA.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"4) {SALIDA.name}: {SALIDA.stat().st_size / 1024:.0f} kB; cuadros por nivel {payload['meta']['cuadros_por_nivel']}")


if __name__ == "__main__":
    main()
