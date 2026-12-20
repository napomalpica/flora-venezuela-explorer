import json
import sys
import time
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\conflictos_2")
dossier = json.loads((OUT / "dossier_120_clean.json").read_text(encoding="utf-8"))

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/2.0 (botanical curation; mailto:botanica@example.org)"})

# 1. Fetch live GBIF details (url_museo / references, url_imagen / media, extra county/municipality/verbatimLocality)
# for the first sample gbif_id of each of the 120 groups (cache so resumable)
cache_gbif = OUT / "live_gbif_120.json"
live_gbif = json.loads(cache_gbif.read_text(encoding="utf-8")) if cache_gbif.exists() else {}

print("=== 1. LIVE GBIF API FOR 120 GROUPS ===", flush=True)
for item in dossier:
    idx = item["idx"]
    g = item["group"]
    ids = [x.strip() for x in g["gbif_ids"].split() if x.strip()]
    if not ids:
        continue
    gid = ids[0]
    if gid in live_gbif:
        continue
    time.sleep(0.35)
    try:
        r = sess.get(f"https://api.gbif.org/v1/occurrence/{gid}", timeout=20)
        if r.status_code == 403:
            print("HTTP 403 - sandbox blocked", flush=True)
            sys.exit(43)
        if r.status_code == 200:
            j = r.json()
            media_url = ""
            for m in (j.get("media") or []):
                if m.get("identifier"):
                    media_url = m["identifier"]
                    break
            live_gbif[gid] = {
                "gbifID": gid,
                "references": j.get("references") or "",
                "media": media_url,
                "county": j.get("county") or "",
                "municipality": j.get("municipality") or "",
                "locality": j.get("locality") or "",
                "verbatimLocality": j.get("verbatimLocality") or "",
                "stateProvince": j.get("stateProvince") or "",
                "occurrenceRemarks": j.get("occurrenceRemarks") or "",
                "locationRemarks": j.get("locationRemarks") or "",
                "habitat": j.get("habitat") or "",
                "catalogNumber": j.get("catalogNumber") or "",
                "institutionCode": j.get("institutionCode") or "",
            }
        else:
            live_gbif[gid] = {"gbifID": gid, "http_error": r.status_code}
        if idx % 20 == 0:
            print(f"  Fetched up to G{idx:03d} ({len(live_gbif)} total)", flush=True)
            cache_gbif.write_text(json.dumps(live_gbif, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        live_gbif[gid] = {"gbifID": gid, "error": str(e)}

cache_gbif.write_text(json.dumps(live_gbif, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Saved live_gbif_120.json ({len(live_gbif)} records)", flush=True)

# 2. Query OSM Nominatim (<= 1 req/s!) for exact toponyms not already in lugares_obras/lugares_mapa
cache_nom = OUT / "nominatim_toponyms.json"
nom_res = json.loads(cache_nom.read_text(encoding="utf-8")) if cache_nom.exists() else {}

toponyms = [
    ("Isla_Caracas_del_Oeste", "Isla Caracas del Oeste, Venezuela"),
    ("Laguna_El_Sillon_Atures", "Laguna El Sillon, Venezuela"),
    ("Palmito_Hwy17", "Palmito, Venezuela"),
    ("La_Aguadita_Batatal", "El Batatal, Venezuela"),
    ("Laguna_La_Bodega_Santa_Fe", "Santa Fe, Sucre, Venezuela"),
    ("Chuspita", "Chuspita, Venezuela"),
    ("Los_Mariches", "Mariche, Venezuela"),
    ("El_Junquito_Tibroncito", "El Junquito, Venezuela"),
    ("Guarapoturo_Chacopata", "Chacopata, Venezuela"),
    ("Caurimare_Caracas", "Caurimare, Caracas, Venezuela"),
    ("Rio_Lora_Zulia", "Rio Lora, Zulia, Venezuela"),
    ("Punta_de_Leiva", "Punta de Leiva, Venezuela"),
    ("Laguna_Grande_Brion", "Laguna Grande, Brion, Miranda, Venezuela"),
    ("Macuquita_San_Luis", "Macuquita, Falcon, Venezuela"),
    ("La_Victoria_Aragua", "La Victoria, Aragua, Venezuela"),
    ("La_Tabla_Falcon", "La Tabla, Falcon, Venezuela"),
    ("Isla_La_Orchila", "Isla La Orchila, Venezuela"),
    ("El_Venado_Zulia", "El Venado, Zulia, Venezuela"),
    ("Raudal_Arata_Ocamo", "Rio Ocamo, Amazonas, Venezuela"),
    ("San_Carlos_del_Meta", "San Carlos del Meta, Venezuela"),
    ("Santa_Barbara_del_Orinoco", "Santa Barbara del Orinoco, Venezuela"),
    ("Rio_Caparo_Santa_Barbara", "Rio Caparo, Venezuela"),
    ("Bailadores_La_Grita", "Bailadores, Venezuela"),
    ("El_Portachuelo_La_Grita", "Paramo El Batallon, Venezuela"),
    ("Aragua_de_Barcelona", "Aragua de Barcelona, Venezuela"),
    ("Los_Giros_Tovar", "Tovar, Merida, Venezuela"),
    ("Paramo_de_Quirora_Estanques", "Estanques, Merida, Venezuela"),
    ("Castillos_de_Guayana", "Castillos de Guayana, Venezuela"),
    ("Boca_del_Pao", "Boca del Pao, Venezuela"),
    ("El_Molino_Merida", "El Molino, Merida, Venezuela"),
    ("Punta_Cabrial_Orinoco", "Playa Iguana, Venezuela"),
    ("Rio_Yabo", "Rio Yabo, Venezuela"),
    ("Siberia_Pregonero", "Pregonero, Venezuela"),
    ("Paramo_de_Guirigay", "Paramo de Guirigay, Venezuela"),
    ("Santa_Cruz_de_Bucaral", "Santa Cruz de Bucaral, Venezuela"),
    ("Guarico_Lara", "Guarico, Moran, Lara, Venezuela"),
    ("Paramo_de_Jabon", "Paramo de Jabon, Venezuela"),
    ("Rio_Canagua_Pedraza", "Rio Canagua, Barinas, Venezuela"),
    ("Parque_Zoologico_Caricuao", "Parque Zoologico de Caricuao, Caracas, Venezuela"),
    ("Los_Caracas", "Los Caracas, Venezuela"),
    ("Monumento_Alejandro_Humboldt_Guacharo", "Cueva del Guacharo, Venezuela"),
    ("Cerro_San_Borja", "Cerro San Borja, Venezuela"),
    ("San_Jose_de_Kayama", "San Jose de Kayama, Venezuela"),
    ("Puerto_Paez", "Puerto Paez, Venezuela"),
]

print("\n=== 2. OSM NOMINATIM TOPONYM VERIFICATION (<= 1 req/s) ===", flush=True)
for key, q in toponyms:
    if key in nom_res:
        continue
    time.sleep(1.15)
    try:
        r = sess.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": q, "format": "jsonv2", "addressdetails": 1, "limit": 4, "countrycodes": "ve"},
            timeout=20,
        )
        if r.status_code == 200:
            hits = []
            for it in r.json():
                addr = it.get("address") or {}
                hits.append({
                    "display_name": it.get("display_name"),
                    "state": addr.get("state") or addr.get("region") or "",
                    "county": addr.get("county") or addr.get("municipality") or "",
                    "lat": it.get("lat"),
                    "lon": it.get("lon"),
                    "type": it.get("type"),
                })
            nom_res[key] = hits
            st_sum = [(h["state"], h["county"], h["lat"][:6], h["lon"][:7]) for h in hits[:2]]
            print(f"  {key:38s}: {len(hits)} -> {st_sum}", flush=True)
        else:
            print(f"  {key}: HTTP {r.status_code}", flush=True)
            nom_res[key] = []
    except Exception as e:
        print(f"  {key}: ERR {e}", flush=True)
        nom_res[key] = []

cache_nom.write_text(json.dumps(nom_res, ensure_ascii=False, indent=2), encoding="utf-8")
print("Saved nominatim_toponyms.json", flush=True)
