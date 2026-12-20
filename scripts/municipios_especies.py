# -*- coding: utf-8 -*-
"""
municipios_especies.py — municipios donde está registrada cada especie
======================================================================
Petición del autor (2026-12-15): más detalle que el estado, sin reinterpretar ninguna fuente. El municipio es
un dato APARTE: no cambia los estados, no reparte las citas del Catálogo (que es por estado) y nunca dice que
la especie falte en otro municipio. Cada vía se guarda y se cuenta por separado:

  G / P  coordenada de un ejemplar silvestre de GBIF / PteridoPortal que es punto GPS del portal
         (calidad_gbif, coordenadas_relleno) y cuyo círculo de incertidumbre cabe en el municipio
  Ge/Pe  municipio impreso en la etiqueta («Municipio X»), en un ejemplar de 1990 o después (antes el
         municipio era una parte del distrito) que cuenta para ese estado, cuando la coordenada no basta
  Gd/Pd  distrito o departamento impreso en la etiqueta (división anterior a 1990), solo si su territorio es el
         mismo del municipio actual (data-curacion/distritos_municipios.csv)
  r      municipio que da la obra regional: el de cada especie en su lista (columna «municipios» de su CSV) o el
         único que nombra el título o el área de estudio de la obra
  z      la obra no nombra el municipio, pero toda su área de estudio (zonas_regionales.geojson, con coordenadas
         de la propia obra) cae en uno solo: deducido
  p      municipio impreso en la localidad de un protólogo o revisión

Si la etiqueta y la coordenada dan municipios distintos, el ejemplar no se asigna a ninguno. Los ejemplares
cultivados y las plantas cultivadas de las obras no cuentan.

Salida: docs/explorador/data/municipios_especies.json (sellado) y data-curacion/municipios_protologos.csv
(auditoría: qué municipio se leyó en cada localidad que nombra uno).
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import shapely
from shapely.geometry import shape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calidad_gbif  # noqa: E402
import coordenadas_relleno  # noqa: E402
import generar_ocurrencias_gps as ocu  # noqa: E402
import leer_gbif  # noqa: E402
from flora_hash import sellar  # noqa: E402
from municipios import CITA, NOTAS, RX_DIVISION_ANTERIOR, Municipios, clave  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
COMPILADO = ROOT / "data-fuentes" / "regionales" / "compilado"
CSV_OBRAS = ROOT / "data-fuentes" / "regionales" / "csv"
ZONAS = ROOT / "docs" / "data" / "zonas_regionales.geojson"
ESTADOS = ROOT / "docs" / "explorador" / "data" / "estados.geojson"
PROTOLOGOS = ROOT / "data-curacion" / "protologos_ubicacion.csv"
AUDITORIA = ROOT / "data-curacion" / "municipios_protologos.csv"
SALIDA = ROOT / "docs" / "explorador" / "data" / "municipios_especies.json"
ANIO_MUNICIPIO_ACTUAL = 1990
MARGEN_KM = 10.0                 # la etiqueta solo vale si la coordenada no la contradice por más de esto
MARGEN_OBRA_GRADOS = 1 / 60      # la ubicación impresa de una obra, a 1′ o más del límite del municipio

# Obras cuya ubicación en la capa no casa con el lugar que dicen: no se deduce el municipio
OBRAS_SIN_DEDUCIR = {"la_increible_el_callao_diaz_2017":
                     "la obra la sitúa en El Callao y su rectángulo cae en el municipio Roscio"}


class Estados:
    def __init__(self):
        fs = json.loads(ESTADOS.read_text(encoding="utf-8"))["features"]
        self.ids = [f["properties"]["id"] for f in fs]
        self.arbol = shapely.STRtree([shape(f["geometry"]) for f in fs])

    def de(self, lat, lon):
        h = self.arbol.query(shapely.Point(lon, lat), predicate="intersects")
        return self.ids[int(h[0])] if len(h) else None


def de_herbario(M: Municipios, cuenta, st: Counter):
    est, (exact, bino) = Estados(), ocu.load_flora_lookup()
    gbif, pter = ocu.discover_dwc_sources()
    for fuentes, src in ((gbif, "G"), (pter, "P")):
        for fp, interno in fuentes:
            pp = src == "P"
            relleno = coordenadas_relleno.detectar_coordenadas(fp, interno, **({"fuente": "pterido"} if pp else {}))
            cal = calidad_gbif.cargar(fp, interno, **({"fuente": "pterido"} if pp else {}))
            filas = leer_gbif.filas_pteridoportal(fp, interno) if pp else leer_gbif.filas_gbif_zip(fp, interno)
            for row in filas:
                if "cultivado" in cal.motivos(row):
                    continue
                try:
                    lat, lon = float(row.get("decimalLatitude") or ""), float(row.get("decimalLongitude") or "")
                except ValueError:
                    lat = lon = None
                declarado = calidad_gbif.estado_declarado(row)
                gps = (lat is not None and not coordenadas_relleno.motivo(row, lat, lon, relleno)
                       and not cal.motivo_no_gps(row))
                e_coord = est.de(lat, lon) if gps else None
                por_coord = None
                if e_coord and declarado in (None, e_coord):
                    por_coord = M.de_coordenada(lat, lon, calidad_gbif.radio_coordenada_grados(row), e_coord)
                # Estado al que cuenta el ejemplar (la misma decisión que «Herbario · GBIF»)
                e_ej = cal.estado_herbario(row, e_coord) if lat is not None else declarado
                nombrados = M.en_texto(row.get("locality") or "", e_ej) if e_ej else []
                por_etq = None
                if len(nombrados) == 1:
                    anio = (row.get("year") or row.get("eventDate") or "")[:4]
                    if anio.isdigit() and int(anio) >= ANIO_MUNICIPIO_ACTUAL:
                        por_etq = nombrados[0]
                via_etq = "e"
                if not por_etq and e_ej:
                    por_etq, via_etq = M.de_distrito(row.get("locality") or "", e_ej), "d"
                if por_coord and por_etq and por_coord != por_etq:
                    st[f"{src}_contradiccion"] += 1
                    continue
                if por_etq and not por_coord and gps and M.distancia_km(por_etq, lat, lon) > MARGEN_KM:
                    st[f"{src}_contradiccion"] += 1
                    continue
                mun = por_coord or por_etq
                if not mun:
                    st[f"{src}_gps_dudoso" if gps else f"{src}_sin_dato"] += 1
                    continue
                sp = ocu.match_species_id(row, exact, bino)
                if sp is None:
                    continue
                via = src if por_coord else src + via_etq
                cuenta[sp][mun][via] = cuenta[sp][mun].get(via, 0) + 1
                st[via] += 1


def municipios_impresos(M: Municipios, texto: str, estado: str, obra: str):
    """Lista de nombres separados por espacios («Caripe Ezequiel Zamora») -> ids."""
    w, out = clave(texto).split(), []
    while w:
        for n in range(min(5, len(w)), 0, -1):
            i = M.por_nombre(" ".join(w[:n]), estado)
            if i:
                out.append(i)
                w = w[n:]
                break
        else:
            raise SystemExit(f"{obra}: municipio no reconocido en «{texto}» ({estado})")
    return out


def de_obras(M: Municipios, cuenta, ids, st: Counter):
    zona = {}
    for f in json.loads(ZONAS.read_text(encoding="utf-8"))["features"]:
        pr = f["properties"]
        # «aproximado» a secas: polígono dibujado sin coordenadas de la obra
        if not f.get("geometry") or pr.get("precision") == "aproximado" or pr["id_obra"] in OBRAS_SIN_DEDUCIR \
                or pr.get("lugar"):   # obra con varios lugares: ninguno es toda su área
            continue
        g = shapely.make_valid(shape(f["geometry"]))
        if g.geom_type in ("Point", "MultiPoint"):
            g = g.buffer(MARGEN_OBRA_GRADOS)
        hit = [int(i) for i in M.arbol.query(g, predicate="within")]
        if len(hit) == 1 and not len(M.arbol_zonas.query(g, predicate="intersects")):
            zona[pr["id_obra"]] = M.ids[hit[0]]
    for p in sorted(COMPILADO.glob("*.json")):
        if p.stem == "regionales_index":
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        impresos = {}
        f_csv = CSV_OBRAS / f"{p.stem}.csv"
        if f_csv.exists():
            with f_csv.open(encoding="utf-8-sig", newline="") as f:
                rd = csv.DictReader(f)
                if "municipios" in (rd.fieldnames or []):
                    for r in rd:
                        if (r["municipios"] or "").strip():
                            impresos[r["nombre_original"]] = municipios_impresos(M, r["municipios"], r["estados"] or " ".join(d["meta"]["estados"]), p.stem)
        # Municipio único que nombra la obra para toda su área; manda sobre el deducido de la geometría
        texto = f"{d['meta'].get('titulo') or ''}; {d['meta'].get('area_geografica') or ''}"
        nombrado = {i for e in d["meta"].get("estados") or [] for i in M.en_texto(texto, e)}
        mz, via_z = (next(iter(nombrado)), "r") if len(nombrado) == 1 else (None, "r") if nombrado else (zona.get(p.stem), "z")
        if not impresos and not mz:
            continue
        n = 0
        for s in d["species"]:
            sp = ids.get(s["powoId"])
            if sp is None or s.get("cultivada"):
                continue
            hallados = {i: "r" for o in s.get("origNames") or [] for i in impresos.get(o, [])}
            if not hallados and mz and M.estado[mz] in (s.get("states") or []):
                hallados = {mz: via_z}
            for i, via in hallados.items():
                lista = cuenta[sp][i].setdefault(via, [])
                if p.stem not in lista:
                    lista.append(p.stem)
                    st[via] += 1
                    n += 1
        print(f"   {p.stem}: {n} pares especie-municipio ({'impreso por especie' if impresos else ('la obra nombra ' if via_z == 'r' else 'deducido: ') + M.nombre[mz]})")


def de_protologos(M: Municipios, cuenta, ids, st: Counter):
    citas, auditoria = [], []
    with PROTOLOGOS.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if not re.search(r"\b(municipios?|mpio|mun)\b", r["localidad"], re.I) and not RX_DIVISION_ANTERIOR.search(r["localidad"]):
                continue
            hall = []
            if (r.get("cultivada") or "").strip() != "si":
                for e in (r["estados"] or "").split():
                    if not e.endswith("?"):
                        hall += [i for i in [*M.en_texto(r["localidad"], e), M.de_distrito(r["localidad"], e)]
                                 if i and i not in hall]
            auditoria.append({"nombre_aceptado": r["nombre_aceptado"], "estados": r["estados"], "localidad": r["localidad"],
                              "municipios": "; ".join(f"{M.nombre[i]} ({M.estado[i]}, {i})" for i in hall),
                              "cita": r["cita"], "pagina": r["pagina"]})
            sp = ids.get(r["powo_id"])
            if sp is None:
                continue
            c = f"{r['cita']} Página: {r['pagina']}." if r["pagina"] else r["cita"]
            for i in hall:
                if c not in citas:
                    citas.append(c)
                k = citas.index(c)
                lista = cuenta[sp][i].setdefault("p", [])
                if k not in lista:
                    lista.append(k)
                    st["p"] += 1
    with AUDITORIA.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(auditoria[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(auditoria)
    return citas


def main():
    M = Municipios()
    flora = json.loads(ocu.FLORA_JSON.read_text(encoding="utf-8"))
    ids = {s[19]: s[0] for s in flora["species"]}
    cuenta, st = defaultdict(lambda: defaultdict(dict)), Counter()
    de_herbario(M, cuenta, st)
    de_obras(M, cuenta, ids, st)
    citas = de_protologos(M, cuenta, ids, st)
    especies = {str(sp): {i: d[i] for i in sorted(d)} for sp, d in sorted(cuenta.items())}
    d = {"meta": {"cita": CITA,
                  "campos": "species → id de municipio → {G, P: ejemplares por coordenada; Ge, Pe: por el municipio de la etiqueta; "
                            "Gd, Pd: por el distrito de la etiqueta, del mismo territorio; "
                            "r: obras que imprimen el municipio; z: obras con toda su área en él; p: índices de citas}",
                  "especies": len(especies), "pares": sum(len(x) for x in especies.values()), "cuentas": dict(sorted(st.items()))},
         "municipios": {i: [M.nombre[i], M.estado[i], *([NOTAS[i]] if i in NOTAS else [])] for i in M.ids},
         "citas": citas, "species": especies}
    sellar(d)
    with SALIDA.open("w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{SALIDA.name}: {d['meta']['especies']:,} especies, {d['meta']['pares']:,} pares especie-municipio, "
          f"{SALIDA.stat().st_size / 1e6:.2f} MB\n   {d['meta']['cuentas']}")


if __name__ == "__main__":
    main()
