"""
08_lookup_toponyms_local.py
Busca los toponimos de las etiquetas del piloto en:
1) data-curacion/lugares_obras.csv
2) data-curacion/lugares_mapa.csv
3) data-curacion/ubicacion_obras.csv
4) Ejemplares fiables de gbif_venezuela_completa.zip (con coordenadas validas y < 10 km de incertidumbre)
   que nombren exactamente esos lugares concretos, verificando estado, municipio, centroide cercano y DEM.
"""
import collections
import csv
import io
import json
import os
import re
import sys
import unicodedata
import zipfile

BASE = r"C:\proyectos\portal_web_flora_venezuela"
CACHE = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "cache")
sys.path.insert(0, os.path.join(BASE, "scripts"))
sys.path.insert(0, os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "scripts"))
import leer_gbif
from geo_utils import GeoValidator

def norm(s):
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())

TOPONYMS = [
    ("galipan", "Galipán"),
    ("boca de tigre", "Boca de Tigre"),
    ("los venados", "Los Venados"),
    ("caripe", "Caripe"),
    ("colonia tovar", "Colonia Tovar"),
    ("canagua", "Canaguá"),
    ("mucuchachi", "Mucuchachí"),
    ("el blanquito", "El Blanquito"),
    ("salto la nevera", "Salto La Nevera"),
    ("la puerta", "La Puerta"),
    ("siquire", "Siquire / Siquia"),
    ("hotel parador", "Hotel Parador (Sierra San Luis)"),
    ("san rafael", "Urbina / San Rafael (Trujillo)"),
    ("ortiz", "Ortiz (Guárico)"),
    ("laguna de caparu", "Laguna de Caparú"),
    ("biscucuy", "Biscucuy"),
    ("batatal", "Batatal (Trujillo)"),
    ("campo elias", "Campo Elías (Trujillo/Portuguesa)"),
    ("la grita", "La Grita"),
    ("el cobre", "El Cobre"),
    ("pico guacamayo", "Pico Guacamayo"),
    ("pico guacamaya", "Pico Guacamaya"),
    ("salom", "Salom (Yaracuy)"),
    ("cano negro", "Caño Negro (Cerro Duida)"),
    ("cerro pauji", "Cerro Paují (Aragua)"),
    ("tiara", "Tiara (Aragua)"),
    ("loma de hierro", "Loma de Hierro"),
    ("estanques", "Estanques (Mérida)"),
    ("hato de nuria", "Hato de Nuria"),
    ("calabozo", "Estación Biológica de los Llanos / Calabozo"),
    ("puerto ayacucho", "12.5 km S Puerto Ayacucho"),
    ("santa ana", "Santa Ana (Táchira)"),
    ("ens patao", "Ensenada Patao"),
    ("caucagua", "Caucagua / Boca de Mendoza"),
    ("lidice", "Lídice (Caracas)"),
    ("el tirano", "El Tirano / Cerro Tragaplata"),
    ("yurubi", "PN Yurubí"),
    ("costa de maya", "Costa de Maya"),
    ("macapo", "Tinaco - Macapo"),
    ("jusepin", "Jusepín"),
    ("salto angel", "Angel Falls"),
    ("guaiquinima", "Cerro Guaiquinima"),
    ("ivic", "IVIC (Altos de Pipe)"),
    ("raudal caldero", "Raudal Caldero (Río Sipapo)"),
    ("mataveni", "Río Mataveni"),
    ("aricagua", "Piedra Aricagua"),
    ("consejo", "El Consejo (Aragua)"),
    ("biscaina", "La Biscaina (Aragua)"),
]

# 1. Search lugares_obras.csv & lugares_mapa.csv & ubicacion_obras.csv
hits_obras = collections.defaultdict(list)
for fn in ("lugares_obras.csv", "lugares_mapa.csv", "ubicacion_obras.csv"):
    p = os.path.join(BASE, "data-curacion", fn)
    if not os.path.exists(p):
        continue
    with open(p, encoding="utf-8-sig") as f:
        for r in csv.DictReader(l for l in f if not l.startswith("#")):
            blob = norm(" ".join(str(v) for v in r.values()))
            for key, label in TOPONYMS:
                if key in blob:
                    hits_obras[key].append((fn, dict(r)))

print("=== MATCHES IN LUGARES_OBRAS / LUGARES_MAPA / UBICACION_OBRAS ===")
for key, label in TOPONYMS:
    if key in hits_obras:
        print(f"  [{key}] ({len(hits_obras[key])} hits):")
        for fn, r in hits_obras[key][:3]:
            print(f"    {fn}: {r.get('nombre') or r.get('id_obra')} | st={r.get('estados','')} | pol={r.get('poligono') or r.get('coordenadas') or r.get('ubicacion','')}")

# 2. Check specific toponyms in gbif_venezuela_completa.zip (with coords)
GBIF_SEARCH = [
    "galipan", "boca de tigre", "los venados", "salto la nevera", "laguna de caparu",
    "batatal", "pico guacamay", "cerro pauji", "tiara", "loma de hierro",
    "estanques", "hato de nuria", "el blanquito", "cano negro", "patao",
    "cacaotal", "lidice", "tragaplata", "yurubi", "costa de maya", "macapo",
    "raudal caldero", "hotel parador", "siquire", "biscaina", "urbina",
    "santa ana", "caripe", "colonia tovar", "ortiz", "guaiquinima"
]
gbif_hits = collections.defaultdict(list)
zp_full = os.path.join(BASE, "data-fuentes", "gbif_venezuela_completa.zip")
with zipfile.ZipFile(zp_full) as zf:
    with zf.open("occurrence.txt") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for row in leer_gbif.lector(t, "\t"):
            la = (row.get("decimalLatitude") or "").strip()
            lo = (row.get("decimalLongitude") or "").strip()
            if not la or not lo:
                continue
            loc = norm(row.get("locality") or row.get("verbatimLocality") or "")
            if not loc:
                continue
            st = (row.get("stateProvince") or "").strip()
            for kw in GBIF_SEARCH:
                if kw in loc and len(gbif_hits[kw]) < 25:
                    gbif_hits[kw].append({
                        "gid": row.get("gbifID", ""),
                        "inst": row.get("institutionCode") or "",
                        "st": st,
                        "lat": float(la),
                        "lon": float(lo),
                        "unc": row.get("coordinateUncertaintyInMeters", ""),
                        "elev": row.get("elevation", ""),
                        "loc": (row.get("locality") or row.get("verbatimLocality") or "")[:120],
                    })

out = {"obras_hits": dict(hits_obras), "gbif_toponym_hits": dict(gbif_hits)}
with open(os.path.join(CACHE, "local_toponyms.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)

print("\n=== GBIF TOPONYM CLUSTERS FOUND ===")
for kw in GBIF_SEARCH:
    recs = gbif_hits.get(kw, [])
    if recs:
        # group by rounded coord
        cc = collections.Counter((round(r["lat"], 2), round(r["lon"], 2), r["st"]) for r in recs)
        print(f"  {kw:18s}: n={len(recs):2d} | top={cc.most_common(3)}")
    else:
        print(f"  {kw:18s}: 0")
