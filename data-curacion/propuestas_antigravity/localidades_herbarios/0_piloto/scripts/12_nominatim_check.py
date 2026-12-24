"""
12_nominatim_check.py
Consulta puntual a OpenStreetMap Nominatim (<= 1 req/s, User-Agent identificador) para
toponimos concretos del piloto que no figuran en lugares_obras.csv ni lugares_mapa.csv,
validando cada resultado contra estados.geojson, municipios.geojson, centroides y SRTM DEM.
"""
import json
import os
import socket
import sys
import time
import urllib.parse
import urllib.request

socket.setdefaulttimeout(12)
BASE = r"C:\proyectos\portal_web_flora_venezuela"
CACHE = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "cache")
sys.path.insert(0, os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "scripts"))
from geo_utils import GeoValidator

QUERIES = [
    ("galipan_df", "Galipan, Vargas, Venezuela"),
    ("boca_de_tigre_df", "Boca de Tigre, El Avila, Venezuela"),
    ("los_venados_df", "Los Venados, El Avila, Caracas, Venezuela"),
    ("caripe_mo", "Caripe, Monagas, Venezuela"),
    ("colonia_tovar_ar", "Colonia Tovar, Aragua, Venezuela"),
    ("el_blanquito_la", "El Blanquito, Parque Nacional Yacambu, Lara, Venezuela"),
    ("salto_la_nevera_tr", "Salto La Nevera, Trujillo, Venezuela"),
    ("la_puerta_tr", "La Puerta, Trujillo, Venezuela"),
    ("siquire_mi", "Siquire, Miranda, Venezuela"),
    ("ortiz_gu", "Ortiz, Guarico, Venezuela"),
    ("laguna_caparu_me", "Laguna de Caparu, Merida, Venezuela"),
    ("biscucuy_po", "Biscucuy, Portuguesa, Venezuela"),
    ("salom_ya", "Salom, Yaracuy, Venezuela"),
    ("tiara_ar", "Tiara, Aragua, Venezuela"),
    ("cerro_pauji_ar", "Cerro Pauji, Aragua, Venezuela"),
    ("santa_ana_ta", "Santa Ana del Tachira, Tachira, Venezuela"),
    ("la_grita_ta", "La Grita, Tachira, Venezuela"),
    ("el_cobre_ta", "El Cobre, Tachira, Venezuela"),
    ("estanques_me", "Estanques, Merida, Venezuela"),
    ("hato_nuria_bo", "Hato de Nuria, Bolivar, Venezuela"),
    ("mataveni", "Rio Mataveni"),
    ("mariara_ca", "Mariara, Carabobo, Venezuela"),
]

HEADERS = {"User-Agent": "FloraVascularVenezuelaAudit/1.0 (https://github.com/flora-venezuela; <=1 req/s)"}
results = {}
gv = GeoValidator()

for key, q in QUERIES:
    time.sleep(1.2)
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"q": q, "format": "json", "limit": 3})
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            arr = json.loads(resp.read(100000).decode("utf-8", "replace"))
    except Exception as e:
        results[key] = {"query": q, "error": str(e)}
        print(f"  {key:20s}: ERROR {e}", flush=True)
        continue
    parsed = []
    for item in arr:
        la, lo = float(item["lat"]), float(item["lon"])
        st = gv.estado_de_punto(la, lo)
        mu = gv.municipio_de_punto(la, lo)
        el = gv.elevacion_dem(la, lo, 1000)
        cc = gv.centroide_cercano(la, lo, 2.0)
        parsed.append({
            "display_name": item.get("display_name", ""),
            "lat": round(la, 6), "lon": round(lo, 6),
            "type": item.get("type", ""), "class": item.get("class", ""),
            "boundingbox": item.get("boundingbox", []),
            "estado_ve": st[0], "municipio_ve": mu[1],
            "dem": el, "centroides_2km": cc,
        })
    results[key] = {"query": q, "hits": parsed}
    if parsed:
        p0 = parsed[0]
        print(f"  {key:20s}: ({p0['lat']},{p0['lon']}) st={p0['estado_ve']} mu={p0['municipio_ve']} dem={p0['dem']} | {p0['display_name'][:65]}", flush=True)
    else:
        print(f"  {key:20s}: 0 hits", flush=True)

gv.close()
out_p = os.path.join(CACHE, "nominatim_cache.json")
with open(out_p, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=1)
print("Saved", out_p)
