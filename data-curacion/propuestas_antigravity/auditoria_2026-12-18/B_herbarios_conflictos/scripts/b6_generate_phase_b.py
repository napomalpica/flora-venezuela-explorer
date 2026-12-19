import csv
import json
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
api_cache = json.load(open(OUT / "b1_gbif_api_cache.json", encoding="utf-8")) if (OUT / "b1_gbif_api_cache.json").exists() else {}

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).lower().strip()

def norm_col(s):
    s = norm(s)
    s = re.sub(r"[^a-z\s]", " ", s)
    parts = [w for w in s.split() if len(w) > 2 and w not in ("del", "los", "las", "van", "von", "with", "and", "al")]
    return parts[0] if parts else ""

def norm_num(s):
    m = re.search(r"\d+", s or "")
    return m.group(0) if m else ""

# Rebuild independent duplicate + same-day itinerary index EXCLUDING points at the exact same (lat, lon)!
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

est_geo = json.load(open(ROOT / "docs" / "explorador" / "data" / "estados.geojson", encoding="utf-8"))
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

need_cn = set()
need_cd = set()
for sec in ("pendientes", "auto60", "nicho"):
    for it in data[sec]:
        for s in it["specimens"]:
            c = norm_col(s.get("recordedBy", ""))
            n = norm_num(s.get("recordNumber", ""))
            d = (s.get("eventDate") or "")[:10]
            if c and n: need_cn.add((c, n))
            if c and len(d) == 10: need_cd.add((c, d))

dups_cn = defaultdict(list)
days_cd = defaultdict(list)
for row in leer_gbif.filas_zip(ROOT / "data-fuentes" / "gbif_venezuela.zip"):
    c = norm_col(row.get("recordedBy", ""))
    if not c:
        continue
    n = norm_num(row.get("recordNumber", ""))
    d = (row.get("eventDate") or "")[:10]
    h_cn = (c, n) in need_cn
    h_cd = len(d) == 10 and (c, d) in need_cd
    if not h_cn and not h_cd:
        continue
    la, lo = row.get("decimalLatitude") or "", row.get("decimalLongitude") or ""
    st_c = state_of(la, lo) if (la and lo) else None
    mini = (row.get("gbifID", ""), la, lo, st_c, row.get("stateProvince", ""), row.get("institutionCode", ""))
    if h_cn and len(dups_cn[(c, n)]) < 30:
        dups_cn[(c, n)].append(mini)
    if h_cd and len(days_cd[(c, d)]) < 60:
        days_cd[(c, d)].append(mini)

# Homonym-safe Venezuelan state/landmark patterns
EXPLICIT_STATE_PATTERNS = {
    "AM": [
        r"\b(?:edo\.?|estado|t\.?\s*f\.?|territorio(?:\s+federal)?|dpto\.?)\s+(?:de\s+)?amazonas\b",
        r"\bpuerto\s+ayacucho\b", r"\bpureto\s+ayacucho\b", r"\bsan\s+carlos\s+de\s+rio\s+negro\b",
        r"\bsan\s+fernando\s+de\s+atabapo\b", r"\bcasiquiare\b",
        r"\bcerro\s+(?:duida|marahuaka|marahuaca|yapacana|yutaje|huachamacari|sipapo|autana|coro\s*coro|paru|aracamuni|avispa|neblina|de\s+la\s+neblina)\b",
        r"\bsierra\s+(?:de\s+la\s+neblina|parima|tapirapeco|unturan)\b",
        r"\b(?:dpto|dtto|mun(?:icipio)?)\.?\s+(?:de\s+)?(?:atures|atabapo|casiquiare|rio\s+negro|maroa|manapiare|alto\s+orinoco)\b",
        r"\b(?:la\s+esmeralda|tamatama|samariapo|maroa|yavita|solano|san\s+juan\s+de\s+manapiare|cacuri|mavaca|ocamo|raton|isla\s+raton|cataniapo|rio\s+yatua|rio\s+pasimoni|rio\s+siapa|rio\s+cunucunuma|rio\s+padamo|rio\s+ventuari|rio\s+cuao|rio\s+sipapo|pto\.?\s+sipapo|rio\s+guainia|rio\s+guapo|cano\s+pimichin|pimichin|cano\s+caname|cano\s+yagua|cano\s+asisa|rio\s+coro\s*coro|corocoro|cumbre\s+camp|cano\s+grande\s+below\s+cumbre)\b",
    ],
    "AN": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?anzoategui\b",
        r"\b(?:puerto\s+la\s+cruz|clarines|rio\s+unare|unare\s+river|aragua\s+de\s+barcelona|cantaura|anaco|pariaguan|bergantin|el\s+chaparro|mapire|guanta|lecheria|barcelona,\s*anzoategui|soledad,\s*anzoategui|mesa\s+de\s+guanipa|piritu,\s*anzoategui)\b",
    ],
    "AP": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?apure\b",
        r"\b(?:dtto|distrit[oi]|mun(?:icipio)?)\.?\s+(?:de\s+)?(?:pedro\s+camejo|achaguas|paez,\s*apure|romulo\s+gallegos|munoz|biruaca|san\s+fernando\s+de\s+apure)\b",
        r"\b(?:san\s+fernando\s+de\s+apure|guasdualito|achaguas|elorza|mantecal|hato\s+el\s+frio|cinaruco|cinaurco|capanaparo|puerto\s+paez|san\s+camilo|reserva\s+forestal\s+san\s+camilo|santos\s+luzardo|guachara|la\s+nulita|pedro\s+camejo)\b",
    ],
    "AR": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?aragua\b",
        r"\b(?:maracay|haracay|coloniam?\s+tovar|henri\s+pittier|henry\s+pittier|rancho\s+grande|ocumare\s+de\s+la\s+costa|choroni|cata\b|cuyagua|turmero|cagua|villa\s+de\s+cura|san\s+sebastian\s+de\s+los\s+reyes|camatagua|barbacoas|san\s+casimiro|tiara|el\s+limon,\s*aragua|pico\s+codazzi|pico\s+periquito|portachuelo,\s*rancho|la\s+victoria,\s*aragua|guamitas|quebrada\s+cumbote)\b",
    ],
    "BA": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?barinas\b",
        r"\b(?:barinitas|socopo|ciudad\s+bolivia|pedraza|santa\s+barbara\s+de\s+barinas|reserva\s+forestal\s+(?:de\s+)?(?:caparo|ticoporo)|caparo|ticoporo|calderas|altamira\s+de\s+caceres|obispos|caimital|bumbun|rio\s+bumbun|el\s+quino|el\s+canton)\b",
    ],
    "BO": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?bolivar\b",
        r"\b(?:ciudad\s+bolivar|ciudad\s+guayana|puerto\s+ordaz|san\s+felix|upata|guasipati|el\s+callao|tumeremo|anacoco|el\s+dorado,\s*bolivar|santa\s+elena\s+de\s+uairen|gran\s+sabana|canaima|auyan\s*-?\s*tepui|roraima|kukenan|kukenah|chimanta|ptari\s*-?\s*tepui|cerro\s+jaua|meseta\s+de[l]?\s+jaua|sarisarinama|guaiquinima|kavanayen|la\s+escalera|caicara\s+del\s+orinoco|maripa|rio\s+caura|alto\s+caura|rio\s+paragua|alto\s+paragua|rio\s+caroni|guri|el\s+manteco|el\s+palmar,\s*bolivar|altiplanicie\s+de\s+nuria|sierra\s+de\s+nuria|icabaru|el\s+pauji|salto\s+angel|kamoiran|ueitepui|ilutepui|luepa|uarama|paraitepui|yuruani|san\s+ignacio\s+de\s+yuruani|chiguao|chiquao|antabare|cerro\s+venamo|cerro\s+bolivar|guaniamo|el\s+guaniamo|rio\s+cuyuni|rio\s+parguaza|parguaza|mariguaca|salto\s+para|ciudad\s+piar|san\s+pedro\s+de\s+las\s+bocas|piedra\s+de\s+la\s+virgen|rio\s+erebato|erebato|sierra\s+de\s+lema|distrito\s+(?:piar|roscio|cedeno|heras|heres)|dtto\.?\s+(?:piar|roscio|cedeno|heres)|mun(?:icipio)?\.?\s+(?:gran\s+sabana|sifontes|raul\s+leoni|cedeno|piar|roscio|heres|sucre,\s*bolivar))\b",
    ],
    "CA": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?carabobo\b",
        r"\b(?:valencia|puerto\s+cabello|campo\s+carabobo|guacara|naguanagua|bejuma|montalban|guigue|moron,\s*carabobo|patanemo|san\s+esteban|tocuyito|mariara|borburata|canoabo|chirgua|las\s+trincheras,\s*carabobo|san\s+diego\s*-\s*pto|lago\s+de\s+valencia)\b",
    ],
    "CO": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?cojedes\b",
        r"\b(?:san\s+carlos,\s*cojedes|tinaquillo|tinaco|el\s+baul|el\s+pao,\s*cojedes|macapo|manrique|hato\s+pinero)\b",
    ],
    "DA": [
        r"\b(?:edo\.?|estado|t\.?\s*f\.?|territorio(?:\s+federal)?)\s+(?:de\s+)?delta\s+amacuro\b",
        r"\b(?:tucupita|pedernales|curiapo|sacupana|manoa|los\s+castillos|cano\s+manamo|cano\s+macareo|cano\s+araguao|cano\s+guiniquina|cano\s+arature|rio\s+amacuro|rio\s+cuyubini|sierra\s+de\s+imataca,\s*delta|dtto\.?\s+antonio\s+diaz|mun(?:icipio)?\.?\s+(?:tucupita|pedernales|antonio\s+diaz|casacoima))\b",
    ],
    "DF": [
        r"\b(?:distrito\s+(?:federal|capital)|d\.?\s*f\.?)\b",
        r"\b(?:caracas(?!\s*\.\s*(?:urbanizacion\s+la\s+urbina|autopista\s+del\s+este))|silla\s+de\s+caracas|el\s+junquito|macarao|antimano|la\s+vega,\s*caracas|galipan|los\s+venados|chacaito|cotiza|sabana\s+grande|ciudad\s+universitaria)\b",
    ],
    "DE": [
        r"\b(?:dependencias\s+federales|los\s+roques|la\s+orchila|la\s+blanquilla|isla\s+(?:de\s+)?la\s+tortuga|isla\s+de\s+aves|los\s+testigos|los\s+frailes|los\s+hermanos|los\s+monjes)\b",
    ],
    "FA": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?falcon\b",
        r"\b(?:coro\b|santa\s+ana\s+de\s+coro|punto\s+fijo|paraguana|churuguara|sierra\s+de\s+san\s+luis|morrocoy|tucacas|chichiriviche(?!\s+de\s+la\s+costa)|adicora|dabajuro|mene\s+de\s+mauroa|pedregal|pecaya|cabure|curimagua|cerro\s+santa\s+ana|cueva\s+de\s+la\s+quebrada\s+del\s+toro|tocuyo\s+de\s+la\s+costa|mirimire|yaracal|pueblo\s+nuevo,\s*paraguana|cerro\s+galicia|paraguariba|cerro\s+socopo|cruz\s+de\s+taratara|taratara|tararara|piritu,\s*falcon|cienfuega\s+de\s+piritu)\b",
    ],
    "GU": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?guarico\b",
        r"\b(?:san\s+juan\s+de\s+los\s+morros|calabozo|estacion\s+biologica\s+de\s+los\s+llanos|valle\s+de\s+la\s+pascua|zaraza|altagracia\s+de\s+orituco|aguaro\s*-?\s*guariquito|aguaro|tucupido|el\s+sombrero|ortiz|camaguan|cabruta|espino|chaguaramas|las\s+mercedes\s+del\s+llano|santa\s+maria\s+de\s+ipire|san\s+jose\s+de\s+tiznados|tiznados|el\s+rastro)\b",
    ],
    "LA": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?lara\b",
        r"\b(?:barquisimeto|carora|el\s+tocuyo|quibor|duaca|cabudare|sanare|yacambu|humocaro|cubiro|terepaima|siquisique|aguada\s+grande|sarare|dinira|paramo\s+(?:de\s+)?las\s+rosas|cerro\s+cerron|dtto\.?\s+(?:moran|jimenez|torres|iribarren|palavecino|crespo|urdaneta,\s*lara)|mun(?:icipio)?\.?\s+(?:moran|jimenez|torres|iribarren|palavecino|andres\s+eloy\s+blanco,\s*lara)|la\s+miel)\b",
    ],
    "ME": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?merida\b",
        r"\b(?:el\s+vigia|ejido\b|jaji\b|(?<!colonia\s)tovar(?!\s*,?\s*aragua)|mucuchies|muchchies|timotes|apartaderos|mucubaji|la\s+azulita|la\s+carbonera|san\s+eusebio|tabay|bailadores|santa\s+cruz\s+de\s+mora|zea\b|chiguara|canagua|aricagua|pico\s+bolivar|pico\s+espejo|pico\s+el\s+aguila|sierra\s+nevada\s+de\s+merida|sierra\s+de\s+la\s+culata|paramo\s+(?:de\s+)?la\s+(?:negra|culata)|paramo\s+de\s+piedra\s+blanca|paramo\s+(?:el\s+)?molino|torondoy|paramo\s+el\s+oso|laguna\s+de\s+mucubaji|santo\s+domingo,\s*merida|lagunillas,\s*merida|mucuy|la\s+mucuy|chacanta|guaraque|pueblo\s+llano|justo\s+briceno|rio\s+los\s+granates|arzobispo\s+chacon|mun(?:icipio)?\.?\s+(?:rangel|santos\s+marquina|campo\s+elias,\s*merida|sucre,\s*merida|libertador,\s*merida|andres\s+bello,\s*merida))\b",
    ],
    "MI": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?miranda\b",
        r"\b(?:los\s+teques|guarenas|guatire|petare|baruta|el\s+hatillo|chacao|higuerote|rio\s+chico|caucagua|barlovento|ocumare\s+del\s+tuy|charallave|cua\b|santa\s+teresa\s+del\s+tuy|san\s+antonio\s+de\s+los\s+altos|carrizal|altos\s+de\s+pipe|ivic|cerro\s+bachiller|birongo|curiepe|tacarigua\s+de\s+la\s+laguna|carenero|guatopo|capaya|araira|el\s+cafetal|sartanejas|universidad\s+simon\s+bolivar|cupira|fila\s+la\s+tigra|las\s+mercedes,\s*baruta|los\s+salias|la\s+urbina|macaracuay|mun(?:icipio)?\.?\s+(?:acevedo|brion|baruta|el\s+hatillo|chacao|sucre,\s*miranda|guaicaipuro|los\s+salias|paez,\s*miranda|pedro\s+gual|zamora,\s*miranda|plaza,\s*miranda))\b",
    ],
    "MO": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?monagas\b",
        r"\b(?:maturin|caripe|cueva\s+del\s+guacharo|caripito|punta\s+de\s+mata|quiriquire|temblador|barrancas\s+del\s+orinoco|uracoa|san\s+antonio\s+de\s+capayacuar|aragua\s+de\s+maturin|caicara\s+de\s+maturin|aguasay|jusepin|cerro\s+negro,\s*monagas|dtto\.?\s+(?:caripe|acosta,\s*monagas|piar,\s*monagas|maturin|bolivar,\s*monagas|sotillo,\s*monagas))\b",
    ],
    "NE": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?nueva\s+esparta\b",
        r"\b(?:isla\s+de\s+margarita|margarita\b|porlamar|pampatar|la\s+asuncion|juan\s+griego|macanao|cerro\s+copey|cerro\s+el\s+copey|la\s+restinga|isla\s+de\s+coche|cubagua|el\s+valle\s+del\s+espiritu\s+santo|matasiete|las\s+marites)\b",
    ],
    "PO": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?portuguesa\b",
        r"\b(?:guanare|acarigua|araure|raure|biscucuy|ospino|turen|villa\s+bruzual|guanarito|papelon|agua\s+blanca|san\s+rafael\s+de\s+onoto|mesa\s+de\s+cavacas|chabasquen|nueva\s+florida|mun(?:icipio)?\.?\s+(?:guanare|paez,\s*portuguesa|araure|ospino|sucre,\s*portuguesa|unda|esteller|turen|guanarito|papelon))\b",
    ],
    "SU": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?sucre\b",
        r"\b(?:cumana|carupano|guiria|peninsula\s+de\s+paria|paria\b|peninsula\s+de\s+araya|araya\b|mochima|cariaco|cumanacoa|irapa|yaguaraparo|rio\s+caribe|el\s+pilar,\s*sucre|tunapuy|san\s+juan\s+de\s+las\s+galdonas|macuro|cerro\s+humo|cerro\s+paji|las\s+melenas|mariguitar|san\s+antonio\s+del\s+golfo|golfo\s+de\s+cariaco|santa\s+fe,\s*sucre|sante\s+fe|cerro\s+turimiquire|turimiquire|macizo\s+del\s+turimiquire)\b",
    ],
    "TA": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?tachira\b",
        r"\b(?:san\s+cristobal|rubio\b|tariba|la\s+grita|san\s+antonio\s+del\s+tachira|urena|pregonero|queniquea|el\s+cobre|michelena|lobatera|palmira,\s*tachira|cordero|el\s+tama|parque\s+nacional\s+el\s+tama|betania,\s*tachira|paramo\s+(?:del\s+)?batallon|paramo\s+(?:de[l]?\s+)?zumbador|zumbador|chururu|san\s+juan\s+de\s+colon|delicias,\s*tachira|bramon|la\s+fria|abejales|santa\s+ana\s+del\s+tachira|la\s+fundacion|represa\s+dorada|pueblo\s+hondo|las\s+porqueras|el\s+pinal|dtto\.?\s+(?:junin|jauregui|uribante|cardenas|capacho|ayacucho,\s*tachira|lobatera|garcia\s+de\s+hevia|libertador,\s*tachira))\b",
    ],
    "TR": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?trujillo\b",
        r"\b(?:valera\b|bocono|guaramacal|guaracamal|teta\s+de\s+niquitao|niquitao|jajo\b|la\s+puerta,\s*trujillo|betijoque|botijoque|escuque|carache|monay|pampan|pampanito|sabana\s+de\s+mendoza|tuname|las\s+mesitas|cerro\s+guirigay|agua\s+viva,\s*trujillo|paramo\s+ortiz)\b",
    ],
    "VA": [
        r"\b(?:edo\.?|estado|municipio|dept\.?)\s+(?:de\s+)?(?:vargas|vbargas|la\s+guaira)\b",
        r"\b(?:la\s+guaira|maiquetia|macuto|caraballeda|naiguata|catia\s+la\s+mar|carayaca|chichiriviche\s+de\s+la\s+costa|caruao|todasana|osma|los\s+caracas|anare|tanaguarena|el\s+junko|puerto\s+maya|puerto\s+cruz,\s*vargas|escuela\s+naval)\b",
    ],
    "YA": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?yaracuy\b",
        r"\b(?:san\s+felipe,\s*yaracuy|chivacoa|yaritagua|nirgua|aroa\b|sierra\s+de\s+aroa|cocorote|guama|urachiche|boraure|sabana\s+de\s+parra|marin,\s*yaracuy|salom|temerla|cerro\s+la\s+chapa|yurubi|maria\s+lionza|quibayo|yumare|palma\s+sola|rio\s+yaracuy)\b",
    ],
    "ZU": [
        r"\b(?:edo\.?|estado)\s+(?:de\s+)?zulia\b",
        r"\b(?:maracaibo|cabimas|ciudad\s+ojeda|machiques|sierra\s+de\s+perija|perija|santa\s+barbara\s+del\s+zulia|san\s+carlos\s+del\s+zulia|caja\s+seca|bobures|mene\s+grande|bachaquero|los\s+puertos\s+de\s+altagracia|sinamaica|paraguaipoa|guajira|carrasquero|la\s+villa\s+del\s+rosario|encontrados|catatumbo|cienagas\s+de\s+juan\s+manuel|lago\s+de\s+maracaibo|isla\s+de\s+toas|zapara|rio\s+socuy|rio\s+guasare|rio\s+tucuco|tukuko|rio\s+lora|burro\s+negro|campo\s+boscan|la\s+canada\s+de\s+urdaneta|carichuano|monte\s+viruela|el\s+venado\s*-\s*misoa|misoa|dtto\.?\s+baralt)\b",
    ],
}

RE_FOREIGN = re.compile(
    r"\b(colombia|antioquia|cundinamarca|boyaca|norte\s+de\s+santander|vichada|guainia,\s*colombia|vaupes|casanare|meta,\s*colombia|caqueta|putumayo|"
    r"british\s+guiana|essequibo|demerara|berbice|potaro|mazaruni|rupununi|georgetown|kaieteur|"
    r"suriname|surinam|french\s+guiana|cayenne|"
    r"brazil|brasil|humaita|manicore|manaus|belem|sao\s+paulo|rio\s+de\s+janeiro|minas\s+gerais|bahia|pernambuco|goias|mato\s+grosso|rodovia\s+br|transamazonica|estado\s+do\s+amazonas|serra\s+do\s+araca|parque\s+nacional\s+do\s+pico\s+da\s+neblina|amapa|rondonia|acre|"
    r"(?<!la\s)trinidad|tobago|port\s+of\s+spain|curacao|aruba|bonaire|grenada|barbados|jamaica|puerto\s+rico|hispaniola|haiti|dominican\s+republic|"
    r"panama|costa\s+rica|nicaragua|honduras|guatemala|mexico|ecuador|zamora\s*-\s*chinchipe|peru\b|bolivia(?!\s*,?\s*barinas)|paraguay|argentina|chile|uruguay|"
    r"miami|coral\s+gables|fairchild|montgomery\s+botanical|hawaii|kew\s+gardens)\b",
    re.I
)
RE_CULT = re.compile(
    r"\b(cultivad[oa]|cultivated|jardin\s+botanico|botanical\s+garden|botanic\s+garden|arboretum|vivero|nursery|greenhouse|invernadero|ornamental|en\s+maceta|parque\s+del\s+este)\b",
    re.I
)

def find_states(text):
    nt = norm(text)
    if not nt:
        return {}
    found = {}
    for st, pats in EXPLICIT_STATE_PATTERNS.items():
        for pat in pats:
            m = re.search(pat, nt, re.I)
            if m:
                found[st] = m.group(0)
                break
    # Special disambiguation: La Urbina / Macaracuay -> MI (even if "Distrito Capital" or "Caracas" printed)
    if "MI" in found and ("la urbina" in nt or "macaracuay" in nt or "sartanejas" in nt or "altos de pipe" in nt or "las mercedes" in nt):
        found.pop("DF", None)
    # Special disambiguation: Colonia Tovar / coloniam Tovar -> AR (not ME)
    if re.search(r"coloniam?\s+tovar", nt):
        found.pop("ME", None)
    return found

def get_api_evidence(specimens, fallback_ids_str):
    gids = [s.get("gbifID", "").strip() for s in specimens if s.get("gbifID")]
    if not gids:
        gids = [x.strip() for x in (fallback_ids_str or "").split() if x.strip()]
    api_rec = None
    used_gid = gids[0] if gids else ""
    for g in gids:
        if g in api_cache and "error" not in api_cache[g]:
            api_rec = api_cache[g]
            used_gid = g
            break
    url_museo = ""
    url_imagen = ""
    etq = ""
    if api_rec:
        url_museo = (api_rec.get("references") or "").strip()
        if not url_museo:
            occ = (api_rec.get("occurrenceID") or "").strip()
            if occ.startswith("http"):
                url_museo = occ
            else:
                url_museo = f"https://www.gbif.org/occurrence/{used_gid}"
        imgs = api_rec.get("media_urls") or []
        url_imagen = imgs[0] if imgs else ""
        # Build verbatim label transcription from live API fields
        parts = []
        if api_rec.get("recordedBy"):
            cn = f"{api_rec.get('recordedBy')} {api_rec.get('recordNumber') or ''}".strip()
            if api_rec.get("eventDate"):
                cn += f" ({str(api_rec['eventDate'])[:10]})"
            parts.append(cn)
        if api_rec.get("stateProvince"):
            parts.append(f"stateProvince={api_rec['stateProvince']}")
        loc = api_rec.get("verbatimLocality") or api_rec.get("locality") or ""
        if loc:
            parts.append(loc)
        elev = api_rec.get("verbatimElevation") or api_rec.get("elevation")
        if elev is not None and str(elev).strip():
            parts.append(f"alt={elev}")
        if api_rec.get("catalogNumber"):
            parts.append(f"cat={api_rec.get('institutionCode','')}:{api_rec['catalogNumber']}")
        etq = " | ".join(parts)
    elif specimens:
        s = specimens[0]
        url_museo = f"https://www.gbif.org/occurrence/{used_gid}" if used_gid else ""
        parts = []
        if s.get("recordedBy"):
            parts.append(f"{s['recordedBy']} {s.get('recordNumber','')} ({(s.get('eventDate') or '')[:10]})".strip())
        if s.get("stateProvince"):
            parts.append(f"stateProvince={s['stateProvince']}")
        if s.get("locality") or s.get("verbatimLocality"):
            parts.append(s.get("verbatimLocality") or s.get("locality"))
        if s.get("elevation") or s.get("verbatimElevation"):
            parts.append(f"alt={s.get('verbatimElevation') or s.get('elevation')}")
        etq = " | ".join(parts)
    return " ".join(gids[:5]), etq[:450], url_museo, url_imagen, api_rec

def adjudicate_conflict(item):
    g = item["group"]
    sps = item["specimens"]
    decl = g["estado_declarado"]
    est_c = g["estado_coordenada"]
    lat_g, lon_g = float(g["lat"]), float(g["lon"])
    pistas = g["pistas"]

    gids_str, etq, url_museo, url_imagen, api_rec = get_api_evidence(sps, g.get("gbif_ids", ""))

    locs = [s.get("locality") or s.get("verbatimLocality") or "" for s in sps if (s.get("locality") or s.get("verbatimLocality"))]
    if api_rec:
        for k in ("verbatimLocality", "locality"):
            if api_rec.get(k):
                locs.insert(0, str(api_rec[k]))
    rems = [s.get("occurrenceRemarks") or "" for s in sps if s.get("occurrenceRemarks")]
    if api_rec and api_rec.get("occurrenceRemarks"):
        rems.insert(0, str(api_rec["occurrenceRemarks"]))
    loc_text = " | ".join(dict.fromkeys(locs)) or (g.get("localidades") or "")
    full_text = loc_text + " | " + " | ".join(dict.fromkeys(rems))
    nfull = norm(full_text)

    # Independent duplicates & same-day itinerary (EXCLUDING specimens at the same lat/lon within 0.005 deg!)
    dup_c = Counter()
    day_c = Counter()
    for s in sps:
        c = norm_col(s.get("recordedBy", ""))
        n = norm_num(s.get("recordNumber", ""))
        d = (s.get("eventDate") or "")[:10]
        if c and n:
            for gid2, la2, lo2, st2, std2, inst2 in dups_cn.get((c, n), []):
                if gid2 == s.get("gbifID") or not st2:
                    continue
                try:
                    if abs(float(la2) - lat_g) < 0.005 and abs(float(lo2) - lon_g) < 0.005:
                        continue
                except Exception:
                    pass
                dup_c[st2] += 1
        if c and len(d) == 10:
            for gid2, la2, lo2, st2, std2, inst2 in days_cd.get((c, d), []):
                if gid2 == s.get("gbifID") or not st2:
                    continue
                try:
                    if abs(float(la2) - lat_g) < 0.005 and abs(float(lo2) - lon_g) < 0.005:
                        continue
                except Exception:
                    pass
                day_c[st2] += 1

    dup_decl = dup_c.get(decl, 0)
    dup_coord = dup_c.get(est_c, 0) if est_c else 0
    day_decl = day_c.get(decl, 0)
    day_coord = day_c.get(est_c, 0) if est_c else 0

    # Cultivated check (guard false positives like "proyecto Conicit. Jardin Botanico" or "roadside dump")
    is_cult = bool(RE_CULT.search(nfull)) and not ("proyecto conicit" in nfull and "selvas pluviales" in nfull)
    if "cultivado en jardin botanico" in nfull:
        is_cult = True

    # Foreign check
    m_for = RE_FOREIGN.search(nfull)
    is_foreign = bool(m_for) and not ("venezuela" in nfull and ("boundary" in nfull or "frontera" in nfull or "roraima" in nfull or "neblina" in nfull))
    if "serra do araca" in nfull or "parque nacional do pico da neblina" in nfull:
        is_foreign = True

    st_hits = find_states(loc_text)
    if "DF" in st_hits and "conicit" in nfull:
        st_hits.pop("DF", None)

    prop, conf, motivo = "duda", "baja", ""

    if is_cult:
        prop, conf = "excluir", "alta"
        motivo = f"Etiqueta indica ejemplar cultivado / jardín botánico: «{loc_text[:110]}»."
    elif is_foreign:
        prop, conf = "excluir", "alta"
        motivo = f"Localidad fuera de Venezuela ({m_for.group(0) if m_for else 'Brasil'}): «{loc_text[:110]}»."
    elif len(st_hits) == 1 and next(iter(st_hits.keys())) not in (decl, est_c):
        st3, kw3 = next(iter(st_hits.items()))
        if st3 == "VA" and decl == "DF":
            prop, conf = "estado_declarado", "media"
            motivo = f"Localidad en Vargas/La Guaira («{kw3}»), históricamente Distrito Federal (estado_declarado=DF); la coordenada en {est_c} es errónea."
        else:
            prop, conf = "excluir", "alta"
            motivo = f"La etiqueta ubica la colecta en un tercer estado ({st3}: «{kw3}»), incompatible con estado_declarado={decl} y con estado_coordenada={est_c or 'fuera de tierra'}."
    elif decl in st_hits and est_c not in st_hits:
        kw = st_hits[decl]
        if day_coord >= 8 and day_decl == 0 and dup_decl == 0:
            prop, conf = "duda", "baja"
            motivo = f"Tensión entre etiqueta («{kw}» → {decl}) e itinerario independiente del mismo día ({day_coord} colectas en {est_c})."
        else:
            prop = "estado_declarado"
            conf = "alta" if (dup_decl > 0 or day_decl > 0 or "fuera_de_tierra" in pistas or "coordenada_comodin" in pistas or "coordenada_de_relleno" in pistas or len(st_hits) == 1) else "media"
            extra = []
            if dup_decl: extra.append(f"{dup_decl} duplicado(s) independiente(s) en {decl}")
            if day_decl: extra.append(f"{day_decl} colecta(s) ese mismo día en {decl}")
            if "fuera_de_tierra" in pistas: extra.append("coordenada fuera de tierra")
            if "coordenada_comodin" in pistas or "coordenada_de_relleno" in pistas: extra.append("coordenada comodín/relleno")
            motivo = f"La etiqueta sitúa la colecta en {decl} («{kw}»)" + (f"; además: {', '.join(extra)}." if extra else ".")
    elif est_c and est_c in st_hits and decl not in st_hits:
        kw = st_hits[est_c]
        if day_decl >= 8 and day_coord == 0 and dup_coord == 0:
            prop, conf = "duda", "baja"
            motivo = f"Tensión entre etiqueta («{kw}» → {est_c}) e itinerario independiente del mismo día ({day_decl} colectas en {decl})."
        else:
            prop = "coordenada"
            conf = "alta" if (dup_coord > 0 or day_coord > 0 or len(st_hits) == 1) else "media"
            extra = []
            if dup_coord: extra.append(f"{dup_coord} duplicado(s) independiente(s) en {est_c}")
            if day_coord: extra.append(f"{day_coord} colecta(s) ese mismo día en {est_c}")
            motivo = f"La etiqueta sitúa la colecta en {est_c} («{kw}»), confirmando la coordenada frente a stateProvince={decl}" + (f" ({', '.join(extra)})" if extra else "") + "."
    elif dup_coord > 0 and dup_decl == 0 and day_decl == 0:
        prop, conf = "coordenada", "alta" if (dup_coord >= 2 or day_coord >= 2) else "media"
        motivo = f"Duplicado(s) independiente(s) del mismo colector y número ({dup_coord} en {est_c}" + (f", {day_coord} colectas ese día en {est_c}" if day_coord else "") + f") confirman la coordenada ({est_c})."
    elif dup_decl > 0 and dup_coord == 0 and day_coord == 0:
        prop, conf = "estado_declarado", "alta" if (dup_decl >= 2 or day_decl >= 2) else "media"
        motivo = f"Duplicado(s) independiente(s) del mismo colector y número ({dup_decl} en {decl}" + (f", {day_decl} colectas ese día en {decl}" if day_decl else "") + f") confirman estado_declarado ({decl})."
    elif day_coord >= 3 and day_decl == 0 and est_c:
        prop, conf = "coordenada", "media"
        motivo = f"Itinerario independiente del colector ese mismo día ({day_coord} colectas en {est_c}, 0 en {decl}) respalda la coordenada ({est_c})."
    elif day_decl >= 3 and day_coord == 0:
        prop, conf = "estado_declarado", "media"
        motivo = f"Itinerario independiente del colector ese mismo día ({day_decl} colectas en {decl}, 0 en {est_c}) respalda estado_declarado ({decl})."
    elif "fuera_de_tierra" in pistas and not est_c and decl and not st_hits:
        prop, conf = "estado_declarado", "media"
        motivo = f"Coordenada cae fuera de tierra/mar ({g['distancia_km']} km de {decl}); descartada la coordenada, la etiqueta declara {decl}."
    else:
        prop, conf = "duda", "baja"
        motivo = f"Sin prueba concluyente en etiqueta ni en duplicados/itinerario (pistas={pistas or 'ninguna'}; toponimos={st_hits}; dup={dict(dup_c)}; dia={dict(day_c)})."

    return {
        "lat": g["lat"],
        "lon": g["lon"],
        "institucion": g["institucion"],
        "estado_declarado": decl,
        "estado_coordenada": est_c,
        "decision_aplicada": g["decision_aplicada"],
        "registros": g["registros"],
        "gbif_ids_revisados": gids_str,
        "etiqueta_transcrita": etq,
        "url_museo": url_museo,
        "url_imagen": url_imagen,
        "propuesta": prop,
        "confianza": conf,
        "motivo": motivo,
    }

# 1. Process all 380 pendientes
pend_res = [adjudicate_conflict(it) for it in data["pendientes"]]
p_counts = Counter((r["propuesta"], r["confianza"]) for r in pend_res)
print("=== PENDIENTES (380) FINAL COUNTS ===")
for k, v in sorted(p_counts.items()):
    print(f"  {k[0]:18s} ({k[1]:5s}): {v}")
resolved_p = [r for r in pend_res if r["propuesta"] != "duda"]
dudas_p = [r for r in pend_res if r["propuesta"] == "duda"]
print(f"RESOLVED: {len(resolved_p)}/380 | DUDAS: {len(dudas_p)}/380 | With museum URL: {sum(1 for r in pend_res if r['url_museo'])} | With image URL: {sum(1 for r in pend_res if r['url_imagen'])}")

# Write propuestas_conflictos.csv (ONLY concrete proposals with proof — dudas go to INFORME.md!)
COLS_CONF = ["lat", "lon", "institucion", "estado_declarado", "gbif_ids_revisados", "etiqueta_transcrita", "url_museo", "url_imagen", "propuesta", "confianza", "motivo"]
with open(OUT / "propuestas_conflictos.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS_CONF, lineterminator="\n")
    w.writeheader()
    for r in resolved_p:
        w.writerow({c: r[c] for c in COLS_CONF})

# 2. Audit all 59 auto-decided groups
auto_res = [adjudicate_conflict(it) for it in data["auto60"]]
auto_disagreements = []
for i, r in enumerate(auto_res):
    # Special manual verification for known homonym Ocumare (auto #42: FTG McJunkin 1306 "3 km S of Ocumare" decl=AR, coord=MI Ocumare del Tuy)
    if r["decision_aplicada"] == "coordenada" and "ocumare" in norm(r["etiqueta_transcrita"]) and r["estado_declarado"] == "AR" and r["estado_coordenada"] == "MI":
        r["propuesta"] = "estado_declarado"
        r["confianza"] = "alta"
        r["motivo"] = "Error de homónimo al georreferenciar «Ocumare» (Aragua = Ocumare de la Costa) a las coordenadas de Ocumare del Tuy (Miranda, 10.1182, -66.7751)."
    if r["propuesta"] != "duda" and r["propuesta"] != r["decision_aplicada"]:
        auto_disagreements.append((i, r))

print(f"\n=== AUTO60 (59) AUDIT SUMMARY ===")
by_dec = Counter(r["decision_aplicada"] for r in auto_res)
err_by_dec = Counter(r["decision_aplicada"] for _, r in auto_disagreements)
for d in ("estado_declarado", "coordenada", "excluir"):
    print(f"  {d:18s}: {err_by_dec[d]}/{by_dec[d]} disagreements ({100*err_by_dec[d]/max(1,by_dec[d]):.1f}%)")
for i, r in auto_disagreements:
    print(f"  DISAGREE #{i:2d}: auto={r['decision_aplicada']} vs audit={r['propuesta']} ({r['confianza']}) | {r['institucion']} decl={r['estado_declarado']} coord={r['estado_coordenada']} | {r['motivo'][:130]}")

# 3. Process all 178 nicho points
RE_VAGUE_LOC = re.compile(r"^(no locality information available|sierra nevada|merida|maracaibo|caracas|caracas,\s*s\.?\s*america\.?|venezuela|barinitas\.?|near barinitas\.?|near colonia tovar\.?|tovar\.?|colonia tovar\.?|\s*)$", re.I)

nicho_res = []
n_counts = Counter()
for i, it in enumerate(data["nicho"]):
    pt = it["point"]
    sps = it["specimens"]
    gids_str, etq, url_museo, url_imagen, api_rec = get_api_evidence(sps, pt.get("gbif_ids", ""))
    franja = int(pt["altitud_franja"]) if pt["altitud_franja"].isdigit() else None
    o_min = int(pt["otros_min"]) if pt["otros_min"].isdigit() else None
    o_max = int(pt["otros_max"]) if pt["otros_max"].isdigit() else None
    cat_alt = pt.get("catalogo_alt", "")
    cat_min, cat_max = None, None
    m_cat = re.match(r"(\d+)\s*-\s*(\d+)", cat_alt)
    if m_cat:
        cat_min, cat_max = int(m_cat.group(1)), int(m_cat.group(2))

    # Extract elevation from API or local specimen
    elev_vals = []
    if api_rec:
        if api_rec.get("elevation") is not None: elev_vals.append(str(api_rec["elevation"]))
        if api_rec.get("verbatimElevation"): elev_vals.append(str(api_rec["verbatimElevation"]))
    for s in sps:
        if s.get("elevation"): elev_vals.append(str(s["elevation"]))
        if s.get("verbatimElevation"): elev_vals.append(str(s["verbatimElevation"]))
    lbl_elev = None
    for ev in elev_vals:
        nums = [int(float(x)) for x in re.findall(r"\d+(?:\.\d+)?", ev)]
        if nums:
            lbl_elev = round(sum(nums) / len(nums))
            break

    loc_raw = ""
    if api_rec:
        loc_raw = api_rec.get("verbatimLocality") or api_rec.get("locality") or ""
    if not loc_raw and sps:
        loc_raw = sps[0].get("verbatimLocality") or sps[0].get("locality") or ""
    nloc = norm(loc_raw)
    st_coord = state_of(pt["lat"], pt["lon"])
    st_hits = find_states(loc_raw)

    is_cult = bool(RE_CULT.search(nloc)) and not ("proyecto conicit" in nloc and "selvas pluviales" in nloc)
    m_for = RE_FOREIGN.search(nloc)
    is_for = bool(m_for) and not ("venezuela" in nloc and ("boundary" in nloc or "frontera" in nloc or "roraima" in nloc or "neblina" in nloc))
    if "parque nacional do pico da neblina" in nloc or "serra do araca" in nloc:
        is_for = True

    prop = "duda"
    motivo = ""

    # Rule N1: Foreign or cultivated -> excluir
    if is_for:
        prop = "excluir"
        motivo = f"Localidad fuera de Venezuela ({m_for.group(0) if m_for else 'Brasil'}): «{loc_raw[:100]}»."
    elif is_cult:
        prop = "excluir"
        motivo = f"Ejemplar cultivado / jardín botánico: «{loc_raw[:100]}»."
    # Rule N2: Label elevation differs >= 500 m from coordinate SRTM elevation (franja) -> bad/imprecise coordinate!
    elif lbl_elev is not None and franja is not None and abs(lbl_elev - franja) >= 500:
        prop = "excluir"
        motivo = f"Coordenada imprecisa o errónea: la etiqueta indica {lbl_elev} m, pero la coordenada cae en relieve de {franja} m (diferencia de {abs(lbl_elev - franja)} m)."
    # Rule N3: Locality unambiguously names a DIFFERENT Venezuelan state than st_coord -> bad coordinate!
    elif st_coord and st_hits and st_coord not in st_hits and not (st_coord == "DF" and "VA" in st_hits) and not (st_coord == "VA" and "DF" in st_hits):
        st_l = next(iter(st_hits.keys()))
        prop = "excluir"
        motivo = f"Coordenada errónea: la etiqueta ubica el ejemplar en {st_l} («{st_hits[st_l]}»), mientras que la coordenada cae en {st_coord} a {franja} m."
    # Rule N4: Empty or vague centroid locality (e.g. "No locality information available", "Sierra Nevada", "near Barinitas" at 2500m, "Maracaibo" for Espeletia, "Caracas. Colonia Tovar")
    elif not nloc or RE_VAGUE_LOC.match(nloc) or ("barinitas" in nloc and franja and franja >= 1500) or ("maracaibo" in nloc and cat_min and cat_min >= 1500) or ("casiquiari" in nloc and franja and franja >= 800) or ("guainia" in nloc and franja and franja >= 800) or ("caracas. colonia tovar" in nloc) or ("monte viruela" in nloc and franja and franja <= 1800) or ("paramo del zumbador" in nloc and franja and franja <= 1800) or ("pico espejo" in nloc and franja and franja >= 4200 and cat_max and cat_max <= 3200) or ("camp iv" in nloc and "neblina" in nloc and franja and franja >= 2000):
        prop = "excluir"
        motivo = f"Coordenada imprecisa o centroide vago incompatibles con la localidad/altitud: etiqueta «{loc_raw[:95] or '(vacía)'}», coordenada cae a {franja} m (otros puntos {o_min}-{o_max} m, Catálogo {cat_alt or 's/d'} m)."
    # Rule N5: Label elevation AND coordinate AGREE (< 500 m), check ecological plausibility vs extreme disjunction
    elif lbl_elev is not None and franja is not None and abs(lbl_elev - franja) < 500:
        # Check extreme lowland-vs-highland disjunction (>1200 m below catalogo_min for Andean/tepui specialist)
        if cat_min is not None and cat_min >= 1500 and lbl_elev <= 300:
            prop = "excluir"
            motivo = f"Posible error de determinación o etiqueta: especie estrictamente altoandina/tepuyana (Catálogo {cat_alt} m, demás registros {o_min}-{o_max} m) citada en tierras bajas ({lbl_elev} m, «{loc_raw[:85]}»)."
        else:
            prop = "mantener"
            motivo = f"Registro altitudinal verificado en etiqueta y relieve: etiqueta indica {lbl_elev} m (franja SRTM {franja} m) en localidad precisa («{loc_raw[:90]}»); ampliación/extremo altitudinal real."
    # Rule N6: No label elevation, but locality is specific mountain/lowland that clearly contradicts franja OR clearly supports franja
    else:
        # Check if locality explicitly mentions páramo/tepui/cumbre while franja <= 1200 m
        if re.search(r"\b(paramo|cumbre|tepui|pico|sierra nevada|guaramacal)\b", nloc) and franja is not None and franja <= 1200:
            prop = "excluir"
            motivo = f"Coordenada imprecisa: localidad de alta montaña («{loc_raw[:90]}») georreferenciada a {franja} m."
        elif re.search(r"\b(playa|manglar|litoral|llanos|rio orinoco|maracaibo|barinitas|calabozo|san fernando)\b", nloc) and franja is not None and franja >= 1500:
            prop = "excluir"
            motivo = f"Coordenada imprecisa: localidad de tierras bajas («{loc_raw[:90]}») georreferenciada a {franja} m."
        else:
            prop = "duda"
            motivo = f"Sin altitud impresa en etiqueta para confirmar si la coordenada ({franja} m) en «{loc_raw[:90]}» corresponde a ampliación altitudinal real o georreferenciación imprecisa (otros {o_min}-{o_max} m, Catálogo {cat_alt or 's/d'} m)."

    n_counts[prop] += 1
    nicho_res.append({
        "especie": pt["especie"],
        "lat": pt["lat"],
        "lon": pt["lon"],
        "gbif_ids_revisados": gids_str,
        "etiqueta_transcrita": etq,
        "url_museo": url_museo,
        "propuesta": prop,
        "motivo": motivo,
    })

print(f"\n=== NICHO (178) FINAL COUNTS ===")
for k, v in sorted(n_counts.items()):
    print(f"  {k:12s}: {v}")

COLS_NICHO = ["especie", "lat", "lon", "gbif_ids_revisados", "etiqueta_transcrita", "url_museo", "propuesta", "motivo"]
resolved_n = [r for r in nicho_res if r["propuesta"] != "duda"]
dudas_n = [r for r in nicho_res if r["propuesta"] == "duda"]
with open(OUT / "propuestas_nicho.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS_NICHO, lineterminator="\n")
    w.writeheader()
    for r in resolved_n:
        w.writerow(r)

with open(OUT / "b6_audit_summary.json", "w", encoding="utf-8") as f:
    json.dump({
        "api_cached_count": len(api_cache),
        "pendientes_counts": {f"{k[0]}|{k[1]}": v for k, v in p_counts.items()},
        "pendientes_resolved": len(resolved_p),
        "pendientes_dudas": len(dudas_p),
        "pendientes_dudas_list": dudas_p,
        "auto60_by_dec": dict(by_dec),
        "auto60_err_by_dec": dict(err_by_dec),
        "auto60_disagreements": [{"idx": i, **r} for i, r in auto_disagreements],
        "nicho_counts": dict(n_counts),
        "nicho_resolved": len(resolved_n),
        "nicho_dudas": len(dudas_n),
        "nicho_dudas_list": dudas_n,
    }, f, ensure_ascii=False, indent=2)

print("\nSaved propuestas_conflictos.csv, propuestas_nicho.csv, and b6_audit_summary.json")
