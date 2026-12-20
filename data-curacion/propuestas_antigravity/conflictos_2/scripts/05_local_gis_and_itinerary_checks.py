import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
sys.path.insert(0, str(ROOT / "scripts"))
import leer_gbif

OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "conflictos_2"

# 1. Inspect GIS layers (municipios, parques_nacionales) to see what files exist
for sub in ["municipios", "parques_nacionales"]:
    p = ROOT / "data-fuentes" / "gis" / sub
    print(f"GIS/{sub}:", [x.name for x in p.glob("*")])

# 2. Check specific toponyms in lugares_obras.csv and lugares_mapa.csv
lo_rows = []
with open(ROOT / "data-curacion" / "lugares_obras.csv", encoding="utf-8-sig") as f:
    lines = [ln for ln in f if not ln.startswith("#")]
    lo_rows = list(csv.DictReader(lines))
lm_rows = []
with open(ROOT / "data-curacion" / "lugares_mapa.csv", encoding="utf-8-sig") as f:
    lines = [ln for ln in f if not ln.startswith("#")]
    lm_rows = list(csv.DictReader(lines))

topo_kws = [
    "Mochima", "Caracas del Oeste", "San Borja", "Mariguaca", "Sillón", "Erebato", "Nichare",
    "Maigualida", "Henri Pittier", "Rancho Grande", "María Lionza", "Quibayo", "Mosquito",
    "Guaramacal", "Batatal", "Orchila", "Ocamo", "Yapacana", "Guayapo", "Moriche", "Yaví",
    "Ualipano", "Parucito", "Caparo", "Quirorá", "Guirigay", "Jabón", "Dinira", "Cocuina",
    "Aguaro", "Quebrada del Toro", "San Luis", "Río Grande", "Casacoima", "Moitaco", "Yabo",
    "Toro", "Mariche", "Paria", "Atabapo", "Atures", "Bruzual", "Cedeño", "Bucaral", "Guárico"
]
print("\n=== MATCHES IN lugares_obras.csv / lugares_mapa.csv ===")
for kw in topo_kws:
    hits_lo = [(r["nombre"], r["estados"]) for r in lo_rows if kw.lower() in (r["nombre"] or "").lower()]
    hits_lm = [(r["nombre"], r["estados"]) for r in lm_rows if kw.lower() in (r["nombre"] or "").lower()]
    if hits_lo or hits_lm:
        print(f"  [{kw}]: LO={hits_lo[:3]} | LM={hits_lm[:3]}")

# 3. Scan gbif_venezuela.zip for targeted collector itineraries & exact toponyms!
print("\n=== TARGETED ITINERARY & TOPONYM SEARCH IN gbif_venezuela.zip ===")
queries = {
    "Johnson_Feb89": [],
    "Johnson_Jan85": [],
    "Steyermark_95695_area": [],
    "Aristeguieta_38xx": [],
    "Cumana_57xx": [],
    "Wingfield_52xx": [],
    "AFernandez_1001": [],
    "WDiaz_3010_Bauxiven": [],
    "Aymard_121xx": [],
    "GarciaScholtz": [],
    "Trujillo_2987": [],
    "Bianco_116": [],
    "Pittier_1928_02": [],
    "Alston_1938_11": [],
    "Foldats_918x": [],
    "Elcoro_May88": [],
    "Nino_6062": [],
    "CESmith_6031": [],
    "Tamayo_3533": [],
    "Sanoja_1658": [],
    "Steyermark_56513": [],
    "WDiaz_6572": [],
    "Chacon_Moitaco": [],
    "Steyermark_41377_Marinarota": [],
    "Palmito_Hwy17": [],
    "Chuspita": [],
    "Rio_Lora": [],
    "Caracas_del_Oeste": [],
    "Cerro_San_Borja": [],
    "Laguna_El_Sillon": [],
    "La_Tabla_Falcon": [],
    "Isla_de_Cuba_Orinoco": [],
    "Punta_Cabrial": [],
    "Río_Yabo": [],
    "Caño_La_Pica": [],
    "Coloradito_Matanegra": [],
    "El_Salto_Platanal": [],
    "Merida_Barinas_5km": [],
}

for row in leer_gbif.filas_zip(ROOT / "data-fuentes" / "gbif_venezuela.zip"):
    col = (row.get("recordedBy") or "")
    num = (row.get("recordNumber") or "")
    dt = (row.get("eventDate") or "")
    loc = (row.get("locality") or "")
    st = (row.get("stateProvince") or "")
    lat = (row.get("decimalLatitude") or "")
    lon = (row.get("decimalLongitude") or "")
    inst = (row.get("institutionCode") or "")
    cl = col.lower()
    ll = loc.lower()

    rec = f"{inst}|{st}|({lat},{lon})|{col} #{num}|{dt}|{loc[:95]}"

    if "johnson" in cl and dt.startswith("1989-02-2"):
        if len(queries["Johnson_Feb89"]) < 25: queries["Johnson_Feb89"].append(rec)
    if "johnson" in cl and dt.startswith("1985-01-"):
        if len(queries["Johnson_Jan85"]) < 25: queries["Johnson_Jan85"].append(rec)
    if "steyermark" in cl and re.search(r"\b9569\d\b|\b9568\d\b|\b9570\d\b", num):
        if len(queries["Steyermark_95695_area"]) < 20: queries["Steyermark_95695_area"].append(rec)
    if "aristeguieta" in cl and re.search(r"\b382\d\b|\b383\d\b", num):
        if len(queries["Aristeguieta_38xx"]) < 15: queries["Aristeguieta_38xx"].append(rec)
    if "cumana" in cl and ("578" in num or "577" in num or "guarapo" in ll or dt.startswith("1994-05")):
        if len(queries["Cumana_57xx"]) < 15: queries["Cumana_57xx"].append(rec)
    if "wingfield" in cl and (re.search(r"\b520\d\b|\b521\d\b", num) or "pana" in ll or dt.startswith("1978-04-1")):
        if len(queries["Wingfield_52xx"]) < 15: queries["Wingfield_52xx"].append(rec)
    if ("potrero" in ll and "inund" in ll) or ("fern" in cl and "1001" in num and dt.startswith("1984")):
        if len(queries["AFernandez_1001"]) < 15: queries["AFernandez_1001"].append(rec)
    if "bauxiven" in ll or ("diaz" in cl and "301" in num and dt.startswith("1996-09")):
        if len(queries["WDiaz_3010_Bauxiven"]) < 15: queries["WDiaz_3010_Bauxiven"].append(rec)
    if "aymard" in cl and re.search(r"\b121[012]\d\b", num):
        if len(queries["Aymard_121xx"]) < 15: queries["Aymard_121xx"].append(rec)
    if "scholtz" in cl:
        if len(queries["GarciaScholtz"]) < 15: queries["GarciaScholtz"].append(rec)
    if "trujillo" in cl and (re.search(r"\b298\d\b", num) or dt.startswith("1956-12")):
        if len(queries["Trujillo_2987"]) < 15: queries["Trujillo_2987"].append(rec)
    if "bianco" in cl and ("116" in num or "caricua" in ll):
        if len(queries["Bianco_116"]) < 10: queries["Bianco_116"].append(rec)
    if "pittier" in cl and (dt.startswith("1928-02") or "vegon" in ll or "vegón" in ll):
        if len(queries["Pittier_1928_02"]) < 15: queries["Pittier_1928_02"].append(rec)
    if "alston" in cl and dt.startswith("1938-11-2"):
        if len(queries["Alston_1938_11"]) < 15: queries["Alston_1938_11"].append(rec)
    if "foldats" in cl and re.search(r"\b918\d\b", num):
        if len(queries["Foldats_918x"]) < 15: queries["Foldats_918x"].append(rec)
    if "elcoro" in cl and dt.startswith("1988-05"):
        if len(queries["Elcoro_May88"]) < 15: queries["Elcoro_May88"].append(rec)
    if ("niño" in cl or "nino" in cl) and (dt.startswith("2018-06-2") or "6062" in num):
        if len(queries["Nino_6062"]) < 15: queries["Nino_6062"].append(rec)
    if "smith" in cl and dt.startswith("1978-01-2") and "60" in num:
        if len(queries["CESmith_6031"]) < 15: queries["CESmith_6031"].append(rec)
    if "tamayo" in cl and (dt.startswith("1948-03") or "coloradito" in ll):
        if len(queries["Tamayo_3533"]) < 15: queries["Tamayo_3533"].append(rec)
    if "sanoja" in cl and (re.search(r"\b165\d\b", num) or "platanal" in ll):
        if len(queries["Sanoja_1658"]) < 15: queries["Sanoja_1658"].append(rec)
    if "steyermark" in cl and re.search(r"\b5651\d\b", num):
        if len(queries["Steyermark_56513"]) < 15: queries["Steyermark_56513"].append(rec)
    if ("cabrial" in ll or "playa iguana" in ll or "punta gabriel" in ll) and "2003-09" in dt:
        if len(queries["WDiaz_6572"]) < 15: queries["WDiaz_6572"].append(rec)
    if "moitaco" in ll and "chac" in cl:
        if len(queries["Chacon_Moitaco"]) < 15: queries["Chacon_Moitaco"].append(rec)
    if "marinarota" in ll or "marimare" in ll or ("41377" in num):
        if len(queries["Steyermark_41377_Marinarota"]) < 15: queries["Steyermark_41377_Marinarota"].append(rec)
    if "palmito" in ll and ("108" in ll or "maracaibo" in ll or "barquisimeto" in ll):
        if len(queries["Palmito_Hwy17"]) < 10: queries["Palmito_Hwy17"].append(rec)
    if "chuspita" in ll:
        if len(queries["Chuspita"]) < 10: queries["Chuspita"].append(rec)
    if "lora" in ll and "norte" in ll and "pittier" in cl:
        if len(queries["Rio_Lora"]) < 10: queries["Rio_Lora"].append(rec)
    if "caracas del oeste" in ll:
        if len(queries["Caracas_del_Oeste"]) < 10: queries["Caracas_del_Oeste"].append(rec)
    if "san borja" in ll:
        if len(queries["Cerro_San_Borja"]) < 10: queries["Cerro_San_Borja"].append(rec)
    if "sillon" in ll or "sillón" in ll or "mariguaca" in ll:
        if len(queries["Laguna_El_Sillon"]) < 10: queries["Laguna_El_Sillon"].append(rec)
    if "la tabla" in ll and ("webster" in cl or "bolívar" in ll or "bolivar" in ll or "falcón" in st.lower() or "falcon" in st.lower()):
        if len(queries["La_Tabla_Falcon"]) < 10: queries["La_Tabla_Falcon"].append(rec)
    if "isla de cuba" in ll:
        if len(queries["Isla_de_Cuba_Orinoco"]) < 10: queries["Isla_de_Cuba_Orinoco"].append(rec)
    if "yabo" in ll:
        if len(queries["Río_Yabo"]) < 10: queries["Río_Yabo"].append(rec)
    if "la pica" in ll and ("caño" in ll or "cano" in ll):
        if len(queries["Caño_La_Pica"]) < 10: queries["Caño_La_Pica"].append(rec)
    if "coloradito" in ll and "mata" in ll:
        if len(queries["Coloradito_Matanegra"]) < 10: queries["Coloradito_Matanegra"].append(rec)
    if "el salto" in ll and "platanal" in ll:
        if len(queries["El_Salto_Platanal"]) < 10: queries["El_Salto_Platanal"].append(rec)
    if "merida-barinas" in ll or "mérida-barinas" in ll:
        if len(queries["Merida_Barinas_5km"]) < 10: queries["Merida_Barinas_5km"].append(rec)

out_txt = []
for k, vals in queries.items():
    out_txt.append(f"\n=== {k} ({len(vals)} hits) ===")
    for v in vals[:10]:
        out_txt.append("  " + v)

(OUT / "itineraries_and_toponyms_local.txt").write_text("\n".join(out_txt), encoding="utf-8")
print(f"Wrote itineraries_and_toponyms_local.txt ({len(out_txt)} lines)")
