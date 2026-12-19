import csv
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "B_herbarios_conflictos"

data = json.load(open(OUT / "b0_local_matched.json", encoding="utf-8"))
loc_an = json.load(open(OUT / "b2_local_analysis.json", encoding="utf-8"))

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).lower().strip()

# STRICT homonym-safe Venezuelan state/landmark patterns
# Explicit state headers (e.g. "estado zulia", "edo. bolivar", "t.f. amazonas")
EXPLICIT_STATE_PATTERNS = {
    "AM": [r"\b(?:edo\.?|estado|t\.?\s*f\.?|territorio(?:\s+federal)?|dpto\.?)\s+(?:de\s+)?amazonas\b", r"\bpuerto\s+ayacucho\b", r"\bsan\s+carlos\s+de\s+rio\s+negro\b", r"\bsan\s+fernando\s+de\s+atabapo\b", r"\bcasiquiare\b", r"\bcerro\s+(?:duida|marahuaka|marahuaca|yapacana|yutaje|huachamacari|sipapo|autana|coro\s*coro|paru|aracamuni|avispa|neblina|de\s+la\s+neblina)\b", r"\bsierra\s+(?:de\s+la\s+neblina|parima|tapirapeco|unturan)\b", r"\b(?:dpto|dtto|mun(?:icipio)?)\.?\s+(?:de\s+)?(?:atures|atabapo|casiquiare|rio\s+negro|maroa|manapiare|alto\s+orinoco)\b", r"\b(?:la\s+esmeralda|tamatama|samariapo|maroa|yavita|solano|san\s+juan\s+de\s+manapiare|cacuri|mavaca|ocamo|platanal|raton|isla\s+raton|cataniapo|rio\s+yatua|rio\s+pasimoni|rio\s+siapa|rio\s+cunucunuma|rio\s+padamo|rio\s+ventuari|rio\s+cuao|rio\s+sipapo|rio\s+guainia|rio\s+guapo|cano\s+pimichin|pimichin|cano\s+caname|cano\s+yagua|cano\s+asisa)\b"],
    "AN": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?anzoategui\b", r"\b(?:puerto\s+la\s+cruz|clarines|rio\s+unare|aragua\s+de\s+barcelona|cantaura|anaco|pariaguan|bergantin|el\s+chaparro|mapire|guanta|lecheria|barcelona,\s*anzoategui|soledad,\s*anzoategui|mesa\s+de\s+guanipa|piritu,\s*anzoategui)\b"],
    "AP": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?apure\b", r"\b(?:dtto|distrit[oi]|mun(?:icipio)?)\.?\s+(?:de\s+)?(?:pedro\s+camejo|achaguas|paez,\s*apure|romulo\s+gallegos|munoz|biruaca|san\s+fernando\s+de\s+apure)\b", r"\b(?:san\s+fernando\s+de\s+apure|guasdualito|achaguas|elorza|mantecal|hato\s+el\s+frio|bruzual|cinaruco|cinaurco|capanaparo|puerto\s+paez|san\s+camilo|reserva\s+forestal\s+san\s+camilo|santos\s+luzardo|guachara|la\s+nulita)\b"],
    "AR": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?aragua\b", r"\b(?:maracay|colonia\s+tovar|henri\s+pittier|rancho\s+grande|ocumare\s+de\s+la\s+costa|choroni|cata\b|cuyagua|turmero|cagua|villa\s+de\s+cura|san\s+sebastian\s+de\s+los\s+reyes|camatagua|barbacoas|san\s+casimiro|tiara|el\s+limon,\s*aragua|pico\s+codazzi|pico\s+periquito|portachuelo,\s*rancho|la\s+victoria,\s*aragua|haracay)\b"],
    "BA": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?barinas\b", r"\b(?:barinitas|socopo|ciudad\s+bolivia|pedraza|santa\s+barbara\s+de\s+barinas|reserva\s+forestal\s+(?:de\s+)?(?:caparo|ticoporo)|caparo|ticoporo|calderas|altamira\s+de\s+caceres|obispos|caimital|bumbun|rio\s+bumbun|el\s+quino|el\s+canton)\b"],
    "BO": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?bolivar\b", r"\b(?:ciudad\s+bolivar|ciudad\s+guayana|puerto\s+ordaz|san\s+felix|upata|guasipati|el\s+callao|tumeremo|anacoco|el\s+dorado,\s*bolivar|santa\s+elena\s+de\s+uairen|gran\s+sabana|canaima|auyan\s*-?\s*tepui|roraima|kukenan|chimanta|ptari\s*-?\s*tepui|cerro\s+jaua|sarisarinama|guaiquinima|kavanayen|la\s+escalera|caicara\s+del\s+orinoco|maripa|rio\s+caura|alto\s+caura|rio\s+paragua|alto\s+paragua|rio\s+caroni|guri|el\s+manteco|el\s+palmar,\s*bolivar|altiplanicie\s+de\s+nuria|sierra\s+de\s+nuria|icabaru|el\s+pauji|salto\s+angel|kamoiran|ueitepui|ilutepui|luepa|uarama|paraitepui|yuruani|san\s+ignacio\s+de\s+yuruani|chiguao|chiquao|antabare|cerro\s+venamo|cerro\s+bolivar|guaniamo|el\s+guaniamo|rio\s+cuyuni|rio\s+parguaza|parguaza|mariguaca|salto\s+para|las\s+trincheras,\s*caura|ciudad\s+piar|san\s+pedro\s+de\s+las\s+bocas|piedra\s+de\s+la\s+virgen|distrito\s+(?:piar|roscio|cedeno|heras|heres)|dtto\.?\s+(?:piar|roscio|cedeno|heres)|mun(?:icipio)?\.?\s+(?:gran\s+sabana|sifontes|raul\s+leoni|cedeno|piar|roscio|sucre,\s*bolivar))\b"],
    "CA": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?carabobo\b", r"\b(?:valencia|puerto\s+cabello|campo\s+carabobo|guacara|naguanagua|bejuma|montalban|guigue|moron,\s*carabobo|patanemo|san\s+esteban|tocuyito|mariara|borburata|canoabo|chirgua|las\s+trincheras,\s*carabobo|san\s+diego\s*-\s*pto|lago\s+de\s+valencia)\b"],
    "CO": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?cojedes\b", r"\b(?:san\s+carlos,\s*cojedes|tinaquillo|tinaco|el\s+baul|el\s+pao,\s*cojedes|macapo|manrique|hato\s+pinero|piñero)\b"],
    "DA": [r"\b(?:edo\.?|estado|t\.?\s*f\.?|territorio(?:\s+federal)?)\s+(?:de\s+)?delta\s+amacuro\b", r"\b(?:tucupita|pedernales|curiapo|sacupana|manoa|los\s+castillos|cano\s+manamo|cano\s+macareo|cano\s+araguao|cano\s+guiniquina|cano\s+arature|rio\s+amacuro|rio\s+cuyubini|sierra\s+de\s+imataca,\s*delta|dtto\.?\s+antonio\s+diaz|mun(?:icipio)?\.?\s+(?:tucupita|pedernales|antonio\s+diaz|casacoima))\b"],
    "DF": [r"\b(?:distrito\s+(?:federal|capital)|d\.?\s*f\.?)\b", r"\b(?:caracas|silla\s+de\s+caracas|el\s+junquito|macarao|antimano|la\s+vega,\s*caracas|galipan|los\s+venados|chacaito|cotiza|sabana\s+grande|ciudad\s+universitaria|jardin\s+botanico,\s*caracas)\b"],
    "DE": [r"\b(?:dependencias\s+federales|los\s+roques|la\s+orchila|la\s+blanquilla|la\s+tortuga|isla\s+de\s+aves|los\s+testigos|los\s+frailes|los\s+hermanos|los\s+monjes)\b"],
    "FA": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?falcon\b", r"\b(?:coro\b|santa\s+ana\s+de\s+coro|punto\s+fijo|paraguana|churuguara|sierra\s+de\s+san\s+luis|morrocoy|tucacas|chichiriviche(?!\s+de\s+la\s+costa)|adicora|dabajuro|mene\s+de\s+mauroa|pedregal|pecaya|cabure|curimagua|cerro\s+santa\s+ana|cueva\s+de\s+la\s+quebrada\s+del\s+toro|tocuyo\s+de\s+la\s+costa|mirimire|yaracal|pueblo\s+nuevo,\s*paraguana|cerro\s+galicia|paraguariba|cerro\s+socopo|sierra\s+de\s+matatere|cruz\s+verde,\s*coro|piritu,\s*falcon)\b"],
    "GU": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?guarico\b", r"\b(?:san\s+juan\s+de\s+los\s+morros|calabozo|estacion\s+biologica\s+de\s+los\s+llanos|valle\s+de\s+la\s+pascua|zaraza|altagracia\s+de\s+orituco|aguaro\s*-?\s*guariquito|aguaro|tucupido|el\s+sombrero|ortiz|camaguan|cabruta|espino|chaguaramas|las\s+mercedes\s+del\s+llano|santa\s+maria\s+de\s+ipire|san\s+jose\s+de\s+tiznados|tiznados|el\s+rastro)\b"],
    "LA": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?lara\b", r"\b(?:barquisimeto|carora|el\s+tocuyo|quibor|duaca|cabudare|sanare|yacambu|humocaro|cubiro|terepaima|siquisique|aguada\s+grande|sarare|dinira|paramo\s+(?:de\s+)?las\s+rosas|cerro\s+cerron|dtto\.?\s+(?:moran|jimenez|torres|iribarren|palavecino|crespo|urdaneta,\s*lara)|mun(?:icipio)?\.?\s+(?:moran|jimenez|torres|iribarren|palavecino|andres\s+eloy\s+blanco,\s*lara)|la\s+miel)\b"],
    "ME": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?merida\b", r"\b(?:el\s+vigia|ejido\b|jaji\b|tovar(?!\s*,?\s*aragua)|mucuchies|timotes|apartaderos|mucubaji|la\s+azulita|la\s+carbonera|san\s+eusebio|tabay|bailadores|santa\s+cruz\s+de\s+mora|zea\b|chiguara|canagua|aricagua|pico\s+bolivar|pico\s+espejo|pico\s+el\s+aguila|sierra\s+nevada\s+de\s+merida|sierra\s+de\s+la\s+culata|paramo\s+(?:de\s+)?la\s+(?:negra|culata)|paramo\s+de\s+piedra\s+blanca|paramo\s+(?:el\s+)?molino|torondoy|paramo\s+el\s+oso|laguna\s+de\s+mucubaji|santo\s+domingo,\s*merida|lagunillas,\s*merida|mucuy|la\s+mucuy|chacanta|chacantá|guaraque|pueblo\s+llano|justo\s+briceno|mun(?:icipio)?\.?\s+(?:rangel|santos\s+marquina|campo\s+elias,\s*merida|sucre,\s*merida|libertador,\s*merida|andres\s+bello,\s*merida))\b"],
    "MI": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?miranda\b", r"\b(?:los\s+teques|guarenas|guatire|petare|baruta|el\s+hatillo|chacao|higuerote|rio\s+chico|caucagua|barlovento|ocumare\s+del\s+tuy|charallave|cua\b|santa\s+teresa\s+del\s+tuy|san\s+antonio\s+de\s+los\s+altos|carrizal|altos\s+de\s+pipe|ivic|cerro\s+bachiller|birongo|curiepe|tacarigua\s+de\s+la\s+laguna|carenero|guatopo|capaya|araira|el\s+cafetal|sartanejas|universidad\s+simon\s+bolivar|cupira|fila\s+la\s+tigra|las\s+mercedes,\s*baruta|los\s+salias|mun(?:icipio)?\.?\s+(?:acevedo|brion|baruta|el\s+hatillo|chacao|sucre,\s*miranda|guaicaipuro|los\s+salias|paez,\s*miranda|pedro\s+gual|zamora,\s*miranda|plaza,\s*miranda))\b"],
    "MO": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?monagas\b", r"\b(?:maturin|caripe|cueva\s+del\s+guacharo|caripito|punta\s+de\s+mata|quiriquire|temblador|barrancas\s+del\s+orinoco|uracoa|san\s+antonio\s+de\s+capayacuar|aragua\s+de\s+maturin|caicara\s+de\s+maturin|aguasay|jusepin|cerro\s+negro,\s*monagas|dtto\.?\s+(?:caripe|acosta,\s*monagas|piar,\s*monagas|maturin|bolivar,\s*monagas|sotillo,\s*monagas))\b"],
    "NE": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?nueva\s+esparta\b", r"\b(?:isla\s+de\s+margarita|margarita\b|porlamar|pampatar|la\s+asuncion|juan\s+griego|macanao|cerro\s+copey|cerro\s+el\s+copey|la\s+restinga|isla\s+de\s+coche|cubagua|el\s+valle\s+del\s+espiritu\s+santo|matasiete|las\s+marites)\b"],
    "PO": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?portuguesa\b", r"\b(?:guanare|acarigua|araure|raure|biscucuy|ospino|turen|villa\s+bruzual|guanarito|papelon|agua\s+blanca|san\s+rafael\s+de\s+onoto|mesa\s+de\s+cavacas|chabasquen|nueva\s+florida|mun(?:icipio)?\.?\s+(?:guanare|paez,\s*portuguesa|araure|ospino|sucre,\s*portuguesa|unda|esteller|turen|guanarito|papelon))\b"],
    "SU": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?sucre\b", r"\b(?:cumana|carupano|guiria|peninsula\s+de\s+paria|paria\b|peninsula\s+de\s+araya|araya\b|mochima|cariaco|cumanacoa|irapa|yaguaraparo|rio\s+caribe|el\s+pilar,\s*sucre|tunapuy|san\s+juan\s+de\s+las\s+galdonas|macuro|cerro\s+humo|cerro\s+paji|las\s+melenas|mariguitar|san\s+antonio\s+del\s+golfo|golfo\s+de\s+cariaco|santa\s+fe,\s*sucre|sante\s+fe|cerro\s+turimiquire|turimiquire)\b"],
    "TA": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?tachira\b", r"\b(?:san\s+cristobal|rubio\b|tariba|la\s+grita|san\s+antonio\s+del\s+tachira|urena|pregonero|queniquea|el\s+cobre|michelena|lobatera|palmira,\s*tachira|cordero|el\s+tama|parque\s+nacional\s+el\s+tama|betania,\s*tachira|paramo\s+(?:del\s+)?batallon|paramo\s+(?:de[l]?\s+)?zumbador|zumbador|chururu|san\s+juan\s+de\s+colon|delicias,\s*tachira|bramon|la\s+fria|abejales|santa\s+ana\s+del\s+tachira|la\s+fundacion|represa\s+dorada|pueblo\s+hondo|dtto\.?\s+(?:junin|jauregui|uribante|cardenas|capacho|ayacucho,\s*tachira|lobatera|garcia\s+de\s+hevia|libertador,\s*tachira))\b"],
    "TR": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?trujillo\b", r"\b(?:valera\b|bocono|guaramacal|guaracamal|teta\s+de\s+niquitao|niquitao|jajo\b|la\s+puerta,\s*trujillo|betijoque|botijoque|escuque|carache|monay|pampan|pampanito|sabana\s+de\s+mendoza|tuname|las\s+mesitas|cerro\s+guirigay|agua\s+viva,\s*trujillo)\b"],
    "VA": [r"\b(?:edo\.?|estado|municipio)\s+(?:de\s+)?(?:vargas|vbargas|la\s+guaira)\b", r"\b(?:la\s+guaira|maiquetia|macuto|caraballeda|naiguata|catia\s+la\s+mar|carayaca|chichiriviche\s+de\s+la\s+costa|caruao|todasana|osma|los\s+caracas|anare|tanaguarena|el\s+junko|puerto\s+maya|puerto\s+cruz,\s*vargas|escuela\s+naval)\b"],
    "YA": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?yaracuy\b", r"\b(?:san\s+felipe,\s*yaracuy|chivacoa|yaritagua|nirgua|aroa\b|sierra\s+de\s+aroa|cocorote|guama|urachiche|boraure|sabana\s+de\s+parra|marin,\s*yaracuy|salom|temerla|cerro\s+la\s+chapa|yurubi|maria\s+lionza|yumare|palma\s+sola|rio\s+yaracuy)\b"],
    "ZU": [r"\b(?:edo\.?|estado)\s+(?:de\s+)?zulia\b", r"\b(?:maracaibo|cabimas|ciudad\s+ojeda|machiques|sierra\s+de\s+perija|perija|santa\s+barbara\s+del\s+zulia|san\s+carlos\s+del\s+zulia|caja\s+seca|bobures|mene\s+grande|bachaquero|los\s+puertos\s+de\s+altagracia|sinamaica|paraguaipoa|guajira|carrasquero|la\s+villa\s+del\s+rosario|encontrados|casigua|catatumbo|cienagas\s+de\s+juan\s+manuel|lago\s+de\s+maracaibo|isla\s+de\s+toas|zapara|rio\s+socuy|rio\s+guasare|rio\s+tucuco|tukuko|rio\s+lora|burro\s+negro|campo\s+boscan|la\s+canada\s+de\s+urdaneta|carichuano|monte\s+viruela)\b"],
}

RE_FOREIGN = re.compile(
    r"\b(colombia|antioquia|cundinamarca|boyaca|santander(?!\s+de)|norte\s+de\s+santander|vichada|guainia,\s*colombia|vaupes|casanare|meta,\s*colombia|caqueta|putumayo|"
    r"british\s+guiana|essequibo|demerara|berbice|potaro|mazaruni|rupununi|georgetown|kaieteur|"
    r"suriname|surinam|french\s+guiana|cayenne|"
    r"brazil|brasil|humaita|manicore|manaus|belem|sao\s+paulo|rio\s+de\s+janeiro|minas\s+gerais|bahia|pernambuco|goias|mato\s+grosso|rodovia\s+br|transamazonica|estado\s+do\s+amazonas|amapa|rondonia|acre|"
    r"trinidad|tobago|port\s+of\s+spain|curacao|aruba|bonaire|grenada|barbados|jamaica|puerto\s+rico|hispaniola|haiti|dominican\s+republic|"
    r"panama|costa\s+rica|nicaragua|honduras|guatemala|mexico|ecuador|zamora\s*-\s*chinchipe|peru\b|bolivia(?!\s*,?\s*barinas)|paraguay|argentina|chile|uruguay|"
    r"miami|coral\s+gables|fairchild|montgomery\s+botanical|hawaii|kew\s+gardens)\b",
    re.I
)
RE_CULT = re.compile(
    r"\b(cultivad[oa]|cultivated|jardin\s+botanico(?!\s*[\.\,]?\s*$)|botanical\s+garden|botanic\s+garden|arboretum|vivero|nursery|greenhouse|invernadero|ornamental|planted|sembrad[oa]|en\s+maceta|parque\s+del\s+este)\b",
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
    return found

# Classify all 380 pendientes!
results = []
counts = Counter()
for i, (it, an) in enumerate(zip(data["pendientes"], loc_an["pendientes"])):
    g = it["group"]
    sps = it["specimens"]
    decl = g["estado_declarado"]
    est_c = g["estado_coordenada"]
    pistas = g["pistas"]
    locs = [s.get("locality") or s.get("verbatimLocality") or "" for s in sps if (s.get("locality") or s.get("verbatimLocality"))]
    rems = [s.get("occurrenceRemarks") or "" for s in sps if s.get("occurrenceRemarks")]
    loc_text = " | ".join(dict.fromkeys(locs)) or (g.get("localidades") or "")
    full_text = loc_text + " | " + " | ".join(dict.fromkeys(rems))
    nfull = norm(full_text)

    # Check cultivated (exclude false hit like "proyecto Conicit. Jardin Botanico" = funding institution!)
    is_cult = bool(RE_CULT.search(nfull)) and not ("proyecto conicit" in nfull and "selvas pluviales" in nfull)
    # Check foreign (exclude border mentions like "Mt. Roraima, boundary of Guyana-Brazil-Venezuela" which IS Venezuela BO!)
    m_for = RE_FOREIGN.search(nfull)
    is_foreign = bool(m_for) and not ("venezuela" in nfull and ("boundary" in nfull or "frontera" in nfull or "roraima" in nfull or "neblina" in nfull))
    if "parque nacional do pico da neblina" in nfull:
        is_foreign = True

    st_hits = find_states(loc_text)
    # Remove false DF match when "jardin botanico" is an institution name in Amazonas/Bolivar
    if "DF" in st_hits and "conicit" in nfull:
        st_hits.pop("DF", None)

    dup_c = an["dup_coord"]
    day_c = an["day_coord"]
    dup_decl = dup_c.get(decl, 0)
    dup_coord = dup_c.get(est_c, 0) if est_c else 0
    day_decl = day_c.get(decl, 0)
    day_coord = day_c.get(est_c, 0) if est_c else 0

    prop = "duda"
    conf = "baja"
    motivo = ""

    # 1. Cultivated or Foreign -> excluir
    if is_cult:
        prop, conf = "excluir", "alta"
        motivo = f"Ejemplar cultivado / jardín botánico en etiqueta: «{loc_text[:100]}»"
    elif is_foreign:
        prop, conf = "excluir", "alta"
        motivo = f"Localidad fuera de Venezuela ({m_for.group(0)}): «{loc_text[:100]}»"
    # 2. Unambiguous THIRD state (neither decl nor est_c) — e.g. Clarines (AN) when decl=PO, coord=AM!
    elif len(st_hits) == 1 and next(iter(st_hits.keys())) not in (decl, est_c):
        st3, kw3 = next(iter(st_hits.items()))
        # Special case: VA <-> DF (Vargas split from DF in 1998)
        if st3 == "VA" and decl == "DF":
            prop, conf = "estado_declarado", "media"
            motivo = f"Localidad en Vargas/La Guaira («{kw3}»), antes Distrito Federal (estado_declarado=DF); coordenada cae en {est_c}."
        else:
            prop, conf = "excluir", "alta"
            motivo = f"Localidad señala un tercer estado ({st3}: «{kw3}»), incompatible tanto con estado_declarado={decl} como con estado_coordenada={est_c}."
    # 3. Unambiguous match for estado_declarado (and NOT est_c)
    elif decl in st_hits and est_c not in st_hits:
        kw = st_hits[decl]
        # Extra check: if day_coord strongly contradicts (>5) and day_decl==0, lower confidence to media
        if day_coord >= 5 and day_decl == 0 and dup_decl == 0:
            prop, conf = "duda", "baja"
            motivo = f"Conflicto: localidad menciona «{kw}» ({decl}), pero itinerario del mismo día tiene {day_coord} registros en {est_c}."
        else:
            prop = "estado_declarado"
            conf = "alta" if (dup_decl > 0 or day_decl > 0 or "fuera_de_tierra" in pistas or "coordenada_comodin" in pistas or "coordenada_de_relleno" in pistas or len(st_hits) == 1) else "media"
            extra = []
            if dup_decl: extra.append(f"{dup_decl} duplicado(s) en {decl}")
            if day_decl: extra.append(f"{day_decl} colecta(s) del mismo día en {decl}")
            if "fuera_de_tierra" in pistas: extra.append("coordenada cae fuera de tierra")
            if "coordenada_comodin" in pistas or "coordenada_de_relleno" in pistas: extra.append("coordenada comodín/relleno")
            motivo = f"La etiqueta ubica la colecta en {decl} («{kw}»)" + (f"; además: {', '.join(extra)}." if extra else ".")
    # 4. Unambiguous match for estado_coordenada (and NOT decl)
    elif est_c and est_c in st_hits and decl not in st_hits:
        kw = st_hits[est_c]
        if day_decl >= 5 and day_coord == 0 and dup_coord == 0:
            prop, conf = "duda", "baja"
            motivo = f"Conflicto: localidad menciona «{kw}» ({est_c}), pero itinerario del mismo día tiene {day_decl} registros en {decl}."
        else:
            prop = "coordenada"
            conf = "alta" if (dup_coord > 0 or day_coord > 0 or len(st_hits) == 1) else "media"
            extra = []
            if dup_coord: extra.append(f"{dup_coord} duplicado(s) en {est_c}")
            if day_coord: extra.append(f"{day_coord} colecta(s) del mismo día en {est_c}")
            motivo = f"La etiqueta ubica la colecta en {est_c} («{kw}»), confirmando la coordenada frente a stateProvince={decl}" + (f" ({', '.join(extra)})" if extra else "") + "."
    # 5. Exact duplicate specimen confirms one side with 0 contradiction
    elif dup_coord > 0 and dup_decl == 0 and day_decl == 0:
        prop, conf = "coordenada", "alta" if (dup_coord >= 2 or day_coord >= 2) else "media"
        motivo = f"Duplicado(s) del mismo colector y número en otros herbarios ({dup_coord} en {est_c}" + (f", {day_coord} colectas ese día en {est_c}" if day_coord else "") + f") confirman {est_c}."
    elif dup_decl > 0 and dup_coord == 0 and day_coord == 0:
        prop, conf = "estado_declarado", "alta" if (dup_decl >= 2 or day_decl >= 2) else "media"
        motivo = f"Duplicado(s) del mismo colector y número en otros herbarios ({dup_decl} en {decl}" + (f", {day_decl} colectas ese día en {decl}" if day_decl else "") + f") confirman {decl}."
    # 6. Strong same-day collector itinerary (>=3 specimens same day, 0 in the other state)
    elif day_coord >= 3 and day_decl == 0 and est_c:
        prop, conf = "coordenada", "media"
        motivo = f"Itinerario del colector ese mismo día ({day_coord} colectas en {est_c}, 0 en {decl}) apoya la coordenada ({est_c})."
    elif day_decl >= 3 and day_coord == 0:
        prop, conf = "estado_declarado", "media"
        motivo = f"Itinerario del colector ese mismo día ({day_decl} colectas en {decl}, 0 en {est_c}) apoya estado_declarado ({decl})."
    # 7. Coordinate falls in the sea / outside Venezuela ("fuera_de_tierra") with clear Venezuelan stateProvince
    elif "fuera_de_tierra" in pistas and not est_c and decl:
        prop, conf = "estado_declarado", "media"
        motivo = f"Coordenada cae fuera de tierra/mar ({g['distancia_km']} km de {decl}); no puede usarse como punto válido, pero la etiqueta declara {decl}."
    else:
        prop, conf = "duda", "baja"
        motivo = f"Sin prueba concluyente en etiqueta ni itinerario (pistas: {pistas or 'ninguna'}; hits={st_hits}; dup={dup_c}; day={day_c})."

    counts[(prop, conf)] += 1
    results.append({
        "idx": i,
        "decl": decl,
        "est_c": est_c,
        "inst": g["institucion"],
        "n_reg": g["registros"],
        "dist_km": g["distancia_km"],
        "prop": prop,
        "conf": conf,
        "motivo": motivo,
        "loc": loc_text[:140],
        "st_hits": st_hits,
    })

print("=== 380 PENDIENTES CLASSIFICATION SUMMARY ===")
for k, v in sorted(counts.items()):
    print(f"  {k[0]:18s} ({k[1]:5s}): {v}")
print(f"TOTAL RESOLVED (non-duda): {sum(v for k, v in counts.items() if k[0] != 'duda')}/380 | DUDAS: {sum(v for k, v in counts.items() if k[0] == 'duda')}/380")

print("\n=== ALL EXCLUIR PROPOSALS IN PENDIENTES (VERIFY EVERY ONE!) ===")
for r in results:
    if r["prop"] == "excluir":
        print(f"  #{r['idx']:3d} {r['inst']:6s} decl={r['decl']} coord={r['est_c']} ({r['dist_km']}km) | {r['motivo']}")

print("\n=== SAMPLE 20 DUDAS (to see if any can be resolved with better gazetteer!) ===")
dudas = [r for r in results if r["prop"] == "duda"]
for r in dudas[:25]:
    print(f"  #{r['idx']:3d} {r['inst']:6s} decl={r['decl']} coord={r['est_c']} ({r['dist_km']}km, n={r['n_reg']}) | hits={r['st_hits']} | loc={r['loc'][:95]}")
