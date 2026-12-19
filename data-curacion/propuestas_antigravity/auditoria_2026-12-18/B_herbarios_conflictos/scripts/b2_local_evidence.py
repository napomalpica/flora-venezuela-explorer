import csv
import json
import math
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "B_herbarios_conflictos"
sys.path.insert(0, str(ROOT / "scripts"))
import leer_gbif

data = json.load(open(OUT / "b0_local_matched.json", encoding="utf-8"))

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).lower().strip()

def norm_col(s):
    s = norm(s)
    # take primary surname
    s = re.sub(r"[^a-z\s]", " ", s)
    parts = [w for w in s.split() if len(w) > 2 and w not in ("del", "los", "las", "van", "von", "with", "and", "al")]
    return parts[0] if parts else ""

def norm_num(s):
    m = re.search(r"\d+", s or "")
    return m.group(0) if m else ""

# Collect collector+num and collector+date keys we want to cross-check across ALL 312k local GBIF records!
need_colnum = set()
need_coldate = set()

for sec in ("pendientes", "auto60", "nicho"):
    for item in data[sec]:
        for sp in item["specimens"]:
            c = norm_col(sp.get("recordedBy", ""))
            n = norm_num(sp.get("recordNumber", ""))
            d = (sp.get("eventDate") or "")[:10]
            if c and n:
                need_colnum.add((c, n))
            if c and len(d) == 10:
                need_coldate.add((c, d))

print(f"Cross-checking {len(need_colnum)} collector+number pairs and {len(need_coldate)} collector+date pairs in gbif_venezuela.zip...")

# Load state polygons for point-in-polygon check
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

est_geo = json.load(open(ROOT / "docs" / "data" / "estados_venezuela.geojson", encoding="utf-8")) if (ROOT / "docs" / "data" / "estados_venezuela.geojson").exists() else None
# Find states geojson
if est_geo is None:
    cands = list((ROOT / "docs").rglob("*estado*.geojson")) + list((ROOT / "data-fuentes").rglob("*estado*.geojson"))
    print("State geojson candidates:", [str(p.relative_to(ROOT)) for p in cands[:10]])
    for c in cands:
        g = json.load(open(c, encoding="utf-8"))
        if g.get("features") and "id" in g["features"][0].get("properties", {}):
            est_geo = g
            print("Using state geojson:", c.relative_to(ROOT))
            break

est_ids = [f["properties"]["id"] for f in est_geo["features"]]
est_geoms = [shape(f["geometry"]) for f in est_geo["features"]]
est_tree = STRtree(est_geoms)

def state_of(lat, lon):
    try:
        pt = Point(float(lon), float(lat))
        hits = est_tree.query(pt, predicate="intersects")
        return est_ids[int(hits[0])] if len(hits) else None
    except Exception:
        return None

def dist_to_state_km(lat, lon, st_code):
    if st_code not in est_ids:
        return None
    idx = est_ids.index(st_code)
    pt = Point(float(lon), float(lat))
    return round(est_geoms[idx].distance(pt) * 111.0, 1)

# Scan gbif_venezuela.zip for exact duplicates (same collector+number) and same-day itinerary
dups_by_cn = defaultdict(list)
day_by_cd = defaultdict(list)

for row in leer_gbif.filas_zip(ROOT / "data-fuentes" / "gbif_venezuela.zip"):
    c = norm_col(row.get("recordedBy", ""))
    if not c:
        continue
    n = norm_num(row.get("recordNumber", ""))
    d = (row.get("eventDate") or "")[:10]
    hit_cn = (c, n) in need_colnum
    hit_cd = len(d) == 10 and (c, d) in need_coldate
    if not hit_cn and not hit_cd:
        continue
    la, lo = row.get("decimalLatitude") or "", row.get("decimalLongitude") or ""
    st_c = state_of(la, lo) if (la and lo) else None
    mini = {
        "gbifID": row.get("gbifID", ""),
        "inst": row.get("institutionCode", ""),
        "sp": row.get("species", ""),
        "st_decl": row.get("stateProvince", ""),
        "st_coord": st_c,
        "lat": la,
        "lon": lo,
        "elev": row.get("elevation", ""),
        "loc": (row.get("locality") or "")[:120],
        "num": row.get("recordNumber", ""),
    }
    if hit_cn and len(dups_by_cn[(c, n)]) < 20:
        dups_by_cn[(c, n)].append(mini)
    if hit_cd and len(day_by_cd[(c, d)]) < 30:
        day_by_cd[(c, d)].append(mini)

# Load gazetteer from lugares_obras.csv / municipios_especies.json
muni_json = json.load(open(ROOT / "docs" / "explorador" / "data" / "municipios_especies.json", encoding="utf-8"))
muni_by_name = defaultdict(set)
for mcod, mval in muni_json["municipios"].items():
    mname, mest = mval[0], mval[1]
    nm = norm(mname)
    if len(nm) >= 4:
        muni_by_name[nm].add(mest)

# Load lugares_mapa.csv / lugares_obras.csv if present
lug_by_name = defaultdict(set)
for cand in (ROOT / "data-curacion" / "lugares_obras.csv", ROOT / "data-curacion" / "lugares_mapa.csv"):
    if cand.exists():
        lines = [ln for ln in open(cand, encoding="utf-8-sig") if not ln.lstrip().startswith("#") and ln.strip()]
        for r in csv.DictReader(lines):
            est = (r.get("estado") or r.get("estados") or "").strip()
            for col in ("nombre", "lugar", "alias", "toponimo"):
                val = (r.get(col) or "").strip()
                if val and est:
                    for part in re.split(r"[;|,]", val):
                        np = norm(part)
                        if len(np) >= 5:
                            for e in re.findall(r"\b[A-Z]{2}\b", est):
                                lug_by_name[np].add(e)

print(f"Loaded {len(muni_by_name)} municipality names and {len(lug_by_name)} lugares_obras toponyms")

# Foreign country / cultivated detectors
RE_FOREIGN = re.compile(
    r"\b(colombia|antioquia|cundinamarca|boyaca|santander|norte de santander|vichada|guainia|vaupes|casanare|arauca|meta|caqueta|putumayo|magdalena|cesar|guajira|bolivar,\s*colombia|"
    r"guyana|british guiana|essequibo|demerara|berbice|potaro|mazaruni|rupununi|georgetown|kaieteur|"
    r"suriname|surinam|french guiana|cayenne|"
    r"brazil|brasil|roraima|para|amapa|manaus|belem|sao paulo|rio de janeiro|minas gerais|bahia|pernambuco|goias|mato grosso|"
    r"trinidad|tobago|port of spain|arima|caroni,\s*trinidad|curacao|aruba|bonaire|grenada|barbados|jamaica|cuba|puerto rico|hispaniola|haiti|dominican|"
    r"panama|costa rica|nicaragua|honduras|guatemala|mexico|ecuador|peru|bolivia|paraguay|argentina|chile|uruguay|"
    r"florida|miami|coral gables|fairchild|montgomery botanical|hawaii|california|texas|new york|kew gardens|paris|madrid)\b",
    re.I
)
RE_CULT = re.compile(
    r"\b(cultiv|jardin botanico|botanical garden|botanic garden|arboretum|vivero|nursery|greenhouse|invernadero|ornamental|planted|sembrado|sembrada|maceta|pot|campus|parque del este|ucv|finca experimental|huerto)\b",
    re.I
)

# Venezuelan state names dictionary
STATE_NAMES = {
    "AM": ["amazonas", "puerto ayacucho", "atabapo", "atures", "casiquiare", "maroa", "manapiare", "rio negro", "esmeralda", "neblina", "duida", "marahuaka", "yapacana", "yutaje", "huachamacari", "parima", "cataniapo", "samariapo", "san carlos de rio negro", "san fernando de atabapo", "cuao", "sipapo", "ventuari", "padamo", "cunucunuma", "siapa", "pasimoni", "yatua"],
    "AN": ["anzoategui", "barcelona", "puerto la cruz", "el tigre", "anaco", "cantaura", "guanta", "clarines", "pariaguan", "bergantin", "soledad", "el chaparro", "mapire"],
    "AP": ["apure", "san fernando de apure", "guasdualito", "achaguas", "elorsa", "elorza", "mantecal", "hato el frio", "bruzual", "cinaruco", "capanaparo", "arauca", "puerto paez", "san camilo", "guachara", "biruaca"],
    "AR": ["aragua", "maracay", "colonia tovar", "henri pittier", "rancho grande", "ocumare de la costa", "choroni", "cata", "cuyagua", "la victoria", "turmero", "cagua", "villa de cura", "san sebastian", "camatagua", "barbacoas", "san casimiro", "tiara", "el limon"],
    "BA": ["barinas", "barinitas", "socopo", "ciudad bolivia", "pedraza", "santa barbara de barinas", "caparo", "ticoporo", "calderas", "altamira de caceres", "obispos", "sabaneta", "libertad de barinas", "el canton", "caimital"],
    "BO": ["bolivar", "ciudad bolivar", "ciudad guayana", "puerto ordaz", "san felix", "upata", "guasipati", "el callao", "tumeremo", "el dorado", "santa elena de uairen", "gran sabana", "canaima", "auyan", "roraima", "kukenan", "chimanta", "ptari", "jaua", "sarisarinama", "guaiquinima", "kavanayen", "la escalera", "caicara", "maripa", "caura", "paragua", "caroni", "guri", "el manteco", "el palmar", "nuria", "icabaru", "el pauji", "salto angel", "kamoiran", "ueitepui", "ilutepui"],
    "CA": ["carabobo", "valencia", "puerto cabello", "guacara", "naguanagua", "san joaquin", "bejuma", "montalban", "miranda, carabobo", "guigue", "moron", "patamemo", "patanemo", "san esteban", "tocuyito", "mariara", "borburata", "canoabo", "chirgua", "trincheras"],
    "CO": ["cojedes", "san carlos, cojedes", "tinaquillo", "tinaco", "el baul", "el pao", "macapo", "manrique", "la sierra", "hato pinero"],
    "DA": ["delta amacuro", "tucupita", "pedernales", "curiapo", "sacupana", "manoa", "los castillos", "sierra de imataca, delta", "cano manamo", "cano macareo", "cano araguao", "cano guiniquina", "cano arature", "rio amacuro"],
    "DF": ["distrito federal", "distrito capital", "caracas", "el avila", "avila", "silla de caracas", "el junquito", "macarao", "antimano", "catia", "el valle", "la vega", "galipan", "pico naiguata", "los venados", "chacaito", "cotiza", "sabana grande"],
    "DE": ["dependencias federales", "los roques", "la orchila", "la blanquilla", "la tortuga", "aves de barlovento", "aves de sotavento", "isla de aves", "los testigos", "los frailes", "los hermanos", "la sola", "los monjes"],
    "FA": ["falcon", "coro", "punto fijo", "paraguana", "santa ana de coro", "churuguara", "sierra de san luis", "san luis, falcon", "morrocoy", "tucacas", "chichiriviche", "adcora", "adicora", "dabajuro", "mene de mauroa", "pedregal", "pecaya", "cabure", "curimagua", "cerro santa ana", "cueva de la quebrada del toro", "tocuyo de la costa", "mirimire", "yaracal", "pueblo nuevo"],
    "GU": ["guarico", "san juan de los morros", "calabozo", "valle de la pascua", "zaraza", "altagracia de orituco", "guatopo", "aguaro", "guariquito", "tucupido", "el sombreado", "el sombrero", "ortiz", "camaguan", "cabruta", "espino", "chaguaramas", "las mercedes del llano", "santa maria de ipire"],
    "LA": ["lara", "barquisimeto", "carora", "el tocuyo", "quibor", "duaca", "cabudare", "sanare", "yacambu", "humocaro", "cubiro", "terepaima", "siquisique", "aguada grande", "sarare", "guarico, lara", "anzoategui, lara", "barbuzay", "dinira", "paramo las rosas", "cerro cerron"],
    "ME": ["merida", "el vigia", "ejido", "tovar", "mucuchies", "santo domingo, merida", "timotes", "apartaderos", "mucubaji", "la azulita", "la carbonera", "san eusebio", "tabay", "bailadores", "lagunillas, merida", "santa cruz de mora", "zea", "chiguara", "canagua", "aricagua", "pico bolivar", "pico espejo", "sierra nevada", "sierra de la culata", "paramo de la negra", "paramo de piedra blanca", "teleferico", "chorreral", "loma redonda", "el morro, merida"],
    "MI": ["miranda", "los teques", "guarenas", "guatire", "petare", "baruta", "el hatillo", "chacao", "higuerote", "rio chico", "caucagua", "barlovento", "ocumare del tuy", "charallave", "cua", "santa teresa del tuy", "santa lucia", "san antonio de los altos", "carrizal", "altos de pipe", "ivic", "cerro bachiller", "birongo", "curiepe", "tacarigua", "carenero", "guatopo", "san jose de rio chico", "capaya", "araira", "el cafetal"],
    "MO": ["monagas", "maturin", "caripe", "cueva del guacharo", "caripito", "punta de mata", "quiriquire", "temblador", "barrancas del orinoco", "uracoa", "san antonio de capayacuar", "aragua de maturin", "caicara de maturin", "aguasay", "jusepin", "san agustin, monagas", "cerro negro, monagas", "cerro turimiquire"],
    "NE": ["nueva esparta", "margarita", "isla de margarita", "porlamar", "pampatar", "la asuncion", "juan griego", "macanao", "cerro copey", "san juan bautista", "la restinga", "coche", "cubagua", "el valle del espiritu santo", "santa ana, margarita", "cerro matasiete", "laguna de las marites"],
    "PO": ["portuguesa", "guanare", "acarigua", "araure", "biscucuy", "ospino", "turen", "villa bruzual", "guanarito", "papelón", "papelon", "agua blanca", "piritu, portuguesa", "san rafael de onoto", "mesa de cavacas", "las cruces, portuguesa", "chabasquen"],
    "SU": ["sucre", "cumana", "carupano", "guiria", "paria", "peninsula de paria", "araya", "peninsula de araya", "mochima", "cariaco", "cumanacoa", "irapa", "yaguaraparo", "rio caribe", "el pilar", "tunapuy", "san juan de las galdonas", "macuro", "cerro humo", "cerro paji", "cerro azul", "las melenas", "mariguitar", "san antonio del golfo", "golfo de cariaco", "santa fe, sucre", "turimiquire"],
    "TA": ["tachira", "san cristobal", "rubio", "tariba", "la grita", "colon, tachira", "san antonio del tachira", "urena", "pregonero", "quieniquea", "queniquea", "el cobre", "michelena", "lobatera", "palmira", "cordero", "tama", "el tama", "betania", "paramo del batallon", "paramo de zumbador", "zumbador", "chururu", "san juan de colon", "delicias", "bramon", "la fria", "abejales", "santa ana del tachira", "la fundacion", "pueblo hondo"],
    "TR": ["trujillo", "valera", "bocono", "guaramacal", "teta de niquitao", "niquitao", "jajo", "la puerta", "betijoque", "escucuque", "escuque", "carache", "santa ana, trujillo", "monay", "pampan", "pampanito", "sabana de mendoza", "la concepcion", "tuñame", "tuname", "las mesitas", "campo elias, trujillo", "cerro guirigay"],
    "VA": ["vargas", "la guaira", "maiquetia", "macuto", "caraballeda", "naiguata", "catia la mar", "carayaca", "chichiriviche de la costa", "caruao", "todasana", "osma", "orusa", "chirimena", "los caracas", "anare", "tanaguarena", "el junko", "puerto maya", "puerto cruz"],
    "YA": ["yaracuy", "san felipe", "chivacoa", "yaritagua", "nirgua", "aroa", "cocorote", "guama", "urachiche", "boraure", "sabana de parra", "marin", "salom", "temerla", "cerro la chapa", "sierra de aroa", "yurubi", "maria lionza", "campo elias, yaracuy", "yumare", "palma sola"],
    "ZU": ["zulia", "maracaibo", "cabimas", "ciudad ojeda", "machiques", "perija", "sierra de perija", "santa barbara del zulia", "san carlos del zulia", "caja seca", "bobures", "mene grande", "bachaquero", "los puertos de altagracia", "sinamaica", "paraguaipoa", "guajira", "carrasquero", "la villa del rosario", "enconrados", "encontrados", "casigua", "catatumbo", "cienagas de juan manuel", "lago de maracaibo", "isla de toas", "zapara", "rio socuy", "rio guasare", "rio tucuco", "tukuko", "rio lora", "rio negro, perija", "burro negro", "pueblo viejo"],
}

def infer_states_from_text(text):
    nt = norm(text)
    if not nt:
        return []
    hits = []
    for st, kws in STATE_NAMES.items():
        for kw in kws:
            if re.search(r"\b" + re.escape(kw) + r"\b", nt):
                hits.append((st, kw))
                break
    return hits

# Test common coordinate bugs (sign flip, 1 deg shift, lat/lon swap, DMS mistake)
def check_coord_bugs(lat, lon, target_st):
    bugs = []
    try:
        la, lo = float(lat), float(lon)
    except Exception:
        return bugs
    # Check 1-deg / 10-deg / sign / swap
    tests = [
        ("lon_sign", la, -lo),
        ("lat_sign", -la, lo),
        ("lat+1", la + 1, lo), ("lat-1", la - 1, lo),
        ("lon+1", la, lo + 1), ("lon-1", la, lo - 1),
        ("lat+10", la + 10, lo), ("lat-10", la - 10, lo),
        ("lon+10", la, lo + 10), ("lon-10", la, lo - 10),
    ]
    for name, tla, tlo in tests:
        if -1 < tla < 14 and -74 < tlo < -59:
            st = state_of(tla, tlo)
            if st == target_st:
                bugs.append(f"{name}->{st}")
    return bugs

# Analyze pendientes & auto60
def analyze_group(item):
    g = item["group"]
    sps = item["specimens"]
    decl = g["estado_declarado"]
    est_c = g["estado_coordenada"]
    lat, lon = g["lat"], g["lon"]
    dist_km = float(g["distancia_km"]) if g.get("distancia_km") else None

    locs = [s.get("locality") or s.get("verbatimLocality") or "" for s in sps if (s.get("locality") or s.get("verbatimLocality"))]
    all_txt = " | ".join(set(locs)) + " | " + (g.get("localidades") or "")
    rem_txt = " | ".join(filter(None, [s.get("occurrenceRemarks") for s in sps]))
    full_txt = all_txt + " | " + rem_txt

    foreign = list(set(m.group(0).lower() for m in RE_FOREIGN.finditer(full_txt)))
    cult = list(set(m.group(0).lower() for m in RE_CULT.finditer(full_txt)))
    txt_states = infer_states_from_text(all_txt)

    # Check duplicate specimens & same-day itinerary
    dup_states_decl = Counter()
    dup_states_coord = Counter()
    day_states_decl = Counter()
    day_states_coord = Counter()
    for s in sps:
        c = norm_col(s.get("recordedBy", ""))
        n = norm_num(s.get("recordNumber", ""))
        d = (s.get("eventDate") or "")[:10]
        if c and n:
            for dup in dups_by_cn.get((c, n), []):
                if dup["gbifID"] != s["gbifID"]:
                    if dup["st_decl"]: dup_states_decl[dup["st_decl"]] += 1
                    if dup["st_coord"]: dup_states_coord[dup["st_coord"]] += 1
        if c and len(d) == 10:
            for dr in day_by_cd.get((c, d), []):
                if dr["gbifID"] != s["gbifID"]:
                    if dr["st_decl"]: day_states_decl[dr["st_decl"]] += 1
                    if dr["st_coord"]: day_states_coord[dr["st_coord"]] += 1

    bugs = check_coord_bugs(lat, lon, decl)
    return {
        "decl": decl,
        "est_c": est_c,
        "dist_km": dist_km,
        "inst": g["institucion"],
        "n_reg": int(g["registros"]),
        "pistas": g["pistas"],
        "decision_aplicada": g["decision_aplicada"],
        "foreign": foreign,
        "cult": cult,
        "txt_states": txt_states,
        "dup_coord": dict(dup_states_coord),
        "day_coord": dict(day_states_coord),
        "coord_bugs": bugs,
        "sample_loc": locs[0][:160] if locs else g.get("localidades", "")[:160],
        "sample_elev": next((s.get("elevation") or s.get("verbatimElevation") for s in sps if s.get("elevation") or s.get("verbatimElevation")), ""),
        "sample_col": next((f"{s.get('recordedBy','')} #{s.get('recordNumber','')} ({s.get('eventDate','')[:10]})" for s in sps if s.get("recordedBy")), ""),
    }

pend_an = [analyze_group(it) for it in data["pendientes"]]
auto_an = [analyze_group(it) for it in data["auto60"]]

print("\n=== PENDIENTES (380) LOCAL SIGNAL SUMMARY ===")
print("  Has foreign country mention:", sum(1 for x in pend_an if x["foreign"]))
print("  Has cultivated/garden mention:", sum(1 for x in pend_an if x["cult"]))
print("  Text names estado_declarado:", sum(1 for x in pend_an if any(s == x["decl"] for s, _ in x["txt_states"])))
print("  Text names estado_coordenada:", sum(1 for x in pend_an if any(s == x["est_c"] for s, _ in x["txt_states"])))
print("  Duplicate coords confirm decl:", sum(1 for x in pend_an if x["dup_coord"].get(x["decl"], 0) > 0))
print("  Duplicate coords confirm est_c:", sum(1 for x in pend_an if x["dup_coord"].get(x["est_c"], 0) > 0))
print("  Same-day itinerary confirms decl:", sum(1 for x in pend_an if x["day_coord"].get(x["decl"], 0) > 0))
print("  Same-day itinerary confirms est_c:", sum(1 for x in pend_an if x["day_coord"].get(x["est_c"], 0) > 0))
print("  DF<->VA historical split:", sum(1 for x in pend_an if {x["decl"], x["est_c"]} == {"DF", "VA"}))
print("  DF<->MI historical/Avila border:", sum(1 for x in pend_an if {x["decl"], x["est_c"]} == {"DF", "MI"}))

# Check auto60 potential contradictions!
print("\n=== AUTO-DECIDED SAMPLE (59) POTENTIAL CONTRADICTIONS ===")
for i, x in enumerate(auto_an):
    dec = x["decision_aplicada"]
    txt_s = {s for s, _ in x["txt_states"]}
    flag = []
    if dec == "estado_declarado" and x["est_c"] in txt_s and x["decl"] not in txt_s:
        flag.append("TXT_SUPPORTS_COORD")
    if dec == "coordenada" and x["decl"] in txt_s and x["est_c"] not in txt_s:
        flag.append("TXT_SUPPORTS_DECL")
    if dec != "excluir" and (x["foreign"] or x["cult"]):
        flag.append(f"FOREIGN_OR_CULT({x['foreign']},{x['cult']})")
    if dec == "estado_declarado" and x["day_coord"].get(x["est_c"], 0) >= 3 and x["day_coord"].get(x["decl"], 0) == 0:
        flag.append("DAY_SUPPORTS_COORD")
    if dec == "coordenada" and x["day_coord"].get(x["decl"], 0) >= 3 and x["day_coord"].get(x["est_c"], 0) == 0:
        flag.append("DAY_SUPPORTS_DECL")
    if flag:
        print(f"  AUTO #{i:2d} [{dec}] {x['inst']} decl={x['decl']} coord={x['est_c']} ({x['dist_km']}km) | {flag} | loc={x['sample_loc'][:100]}")

# Analyze 178 nicho points
print("\n=== NICHO (178) LOCAL SIGNAL SUMMARY ===")
nicho_an = []
for it in data["nicho"]:
    pt = it["point"]
    sps = it["specimens"]
    locs = [s.get("locality") or s.get("verbatimLocality") or "" for s in sps]
    rems = [s.get("occurrenceRemarks") or "" for s in sps]
    full = " | ".join(locs + rems)
    elevs = [s.get("elevation") or s.get("verbatimElevation") for s in sps if s.get("elevation") or s.get("verbatimElevation")]
    franja = int(pt["altitud_franja"]) if pt["altitud_franja"].isdigit() else None
    # parse numeric label elevation
    lbl_elev = None
    for e in elevs:
        m = re.search(r"\d+", str(e))
        if m:
            lbl_elev = int(m.group(0))
            break
    nicho_an.append({
        "especie": pt["especie"],
        "lat": pt["lat"],
        "lon": pt["lon"],
        "franja": franja,
        "otros": f"{pt['otros_min']}-{pt['otros_max']}",
        "cat_alt": pt["catalogo_alt"],
        "lbl_elev": lbl_elev,
        "elevs_raw": elevs[:3],
        "cult": list(set(m.group(0).lower() for m in RE_CULT.finditer(full))),
        "foreign": list(set(m.group(0).lower() for m in RE_FOREIGN.finditer(full))),
        "st_decl": list(set(s.get("stateProvince", "") for s in sps if s.get("stateProvince"))),
        "st_coord": state_of(pt["lat"], pt["lon"]),
        "loc": locs[0][:150] if locs else "",
        "inst": sps[0].get("institutionCode", "") if sps else "",
        "basis": sps[0].get("basisOfRecord", "") if sps else "",
        "col": f"{sps[0].get('recordedBy','')} #{sps[0].get('recordNumber','')} ({sps[0].get('eventDate','')[:10]})" if sps else "",
    })

print("  Nicho with label elevation:", sum(1 for x in nicho_an if x["lbl_elev"] is not None))
print("  Nicho where |lbl_elev - franja| >= 500m:", sum(1 for x in nicho_an if x["lbl_elev"] is not None and x["franja"] is not None and abs(x["lbl_elev"] - x["franja"]) >= 500))
print("  Nicho with cultivated/garden mention:", sum(1 for x in nicho_an if x["cult"]))
print("  Nicho with state mismatch (decl vs coord):", sum(1 for x in nicho_an if x["st_decl"] and x["st_coord"] and norm(x["st_decl"][0]) not in " ".join(STATE_NAMES.get(x["st_coord"], []))))
print("  Nicho basisOfRecord breakdown:", dict(Counter(x["basis"] for x in nicho_an)))
for x in nicho_an[:12]:
    print(f"  NICHO: {x['especie']:28s} franja={x['franja']} lbl={x['lbl_elev']} otros={x['otros']} cat={x['cat_alt']:9s} {x['inst']:5s} {x['st_coord']} decl={x['st_decl']} | {x['loc'][:75]}")

with open(OUT / "b2_local_analysis.json", "w", encoding="utf-8") as f:
    json.dump({"pendientes": pend_an, "auto60": auto_an, "nicho": nicho_an}, f, ensure_ascii=False, indent=2)
print("\nSaved b2_local_analysis.json")
