"""
comprobar.py — Validador offline obligatorio de cada lote de localidades_herbarios (v2, 2026-12-24).
Comprueba sin red:
  1. Columnas exactas y valores permitidos en ejemplares.csv, especies_revisadas.csv,
     correcciones.csv, candidatas.csv, excluidas_a_revisar.csv, nombre_antiguo.csv,
     endemismo_a_revisar.csv y para_abrir_a_mano.csv (según existan en el lote).
  2. lat, lon, incertidumbre_m, origen_coordenada solo con nivel='punto' (e incertidumbre <= 10000).
  3. Cada gbif_id existe en gbif_venezuela_completa.zip y su número concuerda.
  4. Cada punto cae dentro de su estado y municipio, no está a <2 km de un centroide,
     no está redondeado a 0.5/1 grado y su altitud concuerda con el SRTM.
  5. Sin duplicados de colector+número dentro de la misma especie (por apellido principal).
  6. Sin sp., cf. ni aff. en ejemplares.csv.
  7. Cuatro controles de auditoría añadidos tras revisión de la Fase 1b (2026-12-24):
     (a) Autor distinto: compara autor de nombre_en_ejemplar vs WCVP para el powo_id.
     (b) Tipo de otro nombre: si es ejemplar tipo, verifica en WCVP que no sea tipo de otra especie aceptada.
     (c) Determinación posterior: verifica en occurrence.txt y verbatim/identification.txt que no haya
         determinación vigente o posterior a otra especie aceptada distinta de nombre_portal.
     (d) Estado que contradice la localidad: detecta menciones explícitas de otro estado en
         etiqueta_transcrita/locality (y relleno CJBG en BO sin mención a Bolívar).
  8. Totales de INFORME.md coinciden con las tablas CSV.
Uso: python comprobar.py [carpeta_lote]
"""
import collections
import csv
import io
import os
import re
import sys
import unicodedata
import zipfile

BASE = r"C:\proyectos\portal_web_flora_venezuela"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LOTE_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(SCRIPT_DIR)
PILOT_SCRIPTS = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "scripts")
sys.path.insert(0, os.path.join(BASE, "scripts"))
sys.path.insert(0, PILOT_SCRIPTS)
from geo_utils import GeoValidator

VALID_ESTADOS = {
    "AM", "AN", "AP", "AR", "BA", "BO", "CA", "CO", "DA", "DE", "DF", "FA",
    "GU", "LA", "ME", "MI", "MO", "NE", "PO", "SU", "TA", "TR", "YA", "ZU"
}
EJ_COLS = [
    "gbif_id", "institucion", "codigo_barras", "nombre_en_ejemplar", "nombre_portal", "powo_id",
    "colector", "numero", "fecha", "etiqueta_transcrita", "leido_en", "estado", "municipio",
    "nivel", "lat", "lon", "incertidumbre_m", "origen_coordenada", "fuente_toponimo",
    "altitud_m", "cultivada", "tipo", "determinador", "anio_det", "url_museo", "url_imagen",
    "confianza", "nota"
]
CORR_COLS = ["gbif_id", "especie", "powo_id", "dato", "valor_actual", "valor_correcto", "prueba", "url_museo", "confianza"]
ESP_COLS = ["powo_id", "nombre", "herbarios_consultados", "ejemplares_leidos", "resultado", "nota"]
CAND_COLS = [
    "nombre_gbif", "nombre_aceptado_wcvp", "powo_id", "area_nativa_wcvp", "ejemplares",
    "estados", "determinador", "excluida_por_el_catalogo", "publicacion_que_la_cita", "url_museo", "nota"
]
EXCL_COLS = CAND_COLS[:-1] + ["motivo_filtro_biogeo", "nota"]
NA_COLS = ["powo_id", "nombre_portal", "nombre_en_ejemplar", "especie_segun_gbif", "ejemplares", "tipos", "estados_nuevos", "nota"]
END_COLS = ["powo_id", "nombre", "basonimo", "tratado_como", "obra", "pagina", "fuera_de_venezuela_prueba", "url", "nota"]
MANO_COLS = ["gbif_id", "especie", "enlace", "que_hay_que_mirar"]

STATE_LOC_PATTERNS = [
    ("AM", re.compile(r"\b(?:terr\.?\s*fed\.?\s*amazonas|territorio\s+(?:federal\s+)?(?:de\s+)?amazonas|edo\.?\s*amazonas|estado\s+amazonas)\b", re.I)),
    ("AN", re.compile(r"\b(?:edo\.?\s*anzo[aá]tegui|estado\s+anzo[aá]tegui)\b", re.I)),
    ("AP", re.compile(r"\b(?:edo\.?\s*apure|estado\s+apure)\b", re.I)),
    ("AR", re.compile(r"\b(?:edo\.?\s*aragua|estado\s+aragua)\b", re.I)),
    ("BA", re.compile(r"\b(?:edo\.?\s*barinas|estado\s+barinas)\b", re.I)),
    ("BO", re.compile(r"\b(?:edo\.?\s*bol[ií]var|estado\s+bol[ií]var)\b", re.I)),
    ("CA", re.compile(r"\b(?:edo\.?\s*carabobo|estado\s+carabobo)\b", re.I)),
    ("CO", re.compile(r"\b(?:edo\.?\s*cojedes|estado\s+cojedes)\b", re.I)),
    ("DA", re.compile(r"\b(?:delta\s+amacuro|terr\.?\s*(?:fed\.?\s*)?delta\s+amacuro)\b", re.I)),
    ("DF", re.compile(r"\b(?:distrito\s+federal|distrito\s+capital|edo\.?\s*vargas|estado\s+vargas|prov\.?\s*de\s*caracas)\b", re.I)),
    ("FA", re.compile(r"\b(?:edo\.?\s*falc[oó]n|estado\s+falc[oó]n)\b", re.I)),
    ("GU", re.compile(r"\b(?:edo\.?\s*gu[aá]rico|estado\s+gu[aá]rico)\b", re.I)),
    ("LA", re.compile(r"\b(?:edo\.?\s*lara|estado\s+lara|\blara\s*:)\b", re.I)),
    ("ME", re.compile(r"\b(?:edo\.?\s*m[eé]rida|estado\s+m[eé]rida|\bm[eé]rida\s*:)\b", re.I)),
    ("MI", re.compile(r"\b(?:edo\.?\s*miranda|estado\s+miranda|\bmiranda\s*:)\b", re.I)),
    ("MO", re.compile(r"\b(?:edo\.?\s*monagas|estado\s+monagas)\b", re.I)),
    ("NE", re.compile(r"\b(?:nueva\s+esparta)\b", re.I)),
    ("PO", re.compile(r"\b(?:edo\.?\s*portuguesa|estado\s+portuguesa)\b", re.I)),
    ("SU", re.compile(r"\b(?:edo\.?\s*sucre|estado\s+sucre|\bsucre\s*:)\b", re.I)),
    ("TA", re.compile(r"\b(?:edo\.?\s*t[aá]chira|estado\s+t[aá]chira|\bt[aá]chira\s*:)\b", re.I)),
    ("TR", re.compile(r"\b(?:edo\.?\s*trujillo|estado\s+trujillo|\btrujillo\s*:)\b", re.I)),
    ("YA", re.compile(r"\b(?:edo\.?\s*yaracuy|estado\s+yaracuy)\b", re.I)),
    ("ZU", re.compile(r"\b(?:edo\.?\s*zulia|estado\s+zulia)\b", re.I)),
]

def norm(s):
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())

def norm_auth(s):
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z]+", " ", t).split())

def auth_tokens(s):
    stop = {"ex", "in", "et", "de", "da", "do", "del", "la", "le", "van", "von", "nom", "illeg", "cons", "sensu", "auct", "non", "emend", "pro", "syn", "var", "subsp", "ssp", "sp"}
    toks = [w for w in norm_auth(s).split() if len(w) >= 2 and w not in stop]
    if re.search(r"\bL\.?\s*f\.?", s or ""):
        toks.append("lf")
    elif re.search(r"\bL\.", s or "") or (s or "").strip() in ("L", "L."):
        toks.append("linn")
    return set(toks)

def extract_core_and_author(s):
    s = re.sub(r"\s+", " ", (s or "").strip())
    if not s:
        return "", ""
    m = re.match(r"^([A-Z][a-z\-]+)\s+(?:[×x]\s+)?([a-z\-]+)\s+(?:.*?\s+)?(subsp\.|ssp\.|var\.|f\.|forma)\s+([a-z\-]+)(.*)$", s)
    if m:
        rk = "subsp." if m.group(3) in ("subsp.", "ssp.") else ("var." if m.group(3) == "var." else "f.")
        return f"{m.group(1)} {m.group(2)} {rk} {m.group(4)}".lower(), m.group(5).strip()
    m2 = re.match(r"^([A-Z][a-z\-]+)\s+(?:[×x]\s+)?([a-z\-]+)(.*)$", s)
    if m2:
        return f"{m2.group(1)} {m2.group(2)}".lower(), m2.group(3).strip()
    return s.lower(), ""

def authors_compatible(raw_auth, wcvp_auth):
    t_raw, t_wcvp = auth_tokens(raw_auth), auth_tokens(wcvp_auth)
    if not t_raw or not t_wcvp:
        return None
    if ("lf" in t_raw and "linn" in t_wcvp and "lf" not in t_wcvp) or ("lf" in t_wcvp and "linn" in t_raw and "lf" not in t_raw):
        return False
    if t_raw & t_wcvp:
        return True
    for a in t_raw:
        for b in t_wcvp:
            if len(a) >= 3 and len(b) >= 3 and (a.startswith(b[:4]) or b.startswith(a[:4])):
                return True
    rl, wl = norm_auth(raw_auth), norm_auth(wcvp_auth)
    for g1, g2 in (("h b k", "kunth"), ("hbk", "kunth"), ("humboldt", "kunth"), ("dc", "candolle"), ("swartz", "sw"), ("schlechter", "schltr")):
        if (g1 in rl and g2 in wl) or (g2 in rl and g1 in wl):
            return True
    return False

def collector_surname(s):
    t = norm(s)
    if not t: return ""
    if "," in (s or ""):
        pre = norm((s or "").split(",", 1)[0])
        toks = [w for w in pre.split() if len(w) >= 3]
        if toks: return toks[0]
    toks = [w for w in t.split() if len(w) >= 3 and w not in ("del", "las", "los", "van", "von", "leg", "coll")]
    return toks[-1] if toks else t.split()[0]

def parse_alt(s):
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", str(s or ""))]
    return (min(nums), max(nums)) if nums else (None, None)

def parse_year(s):
    m = re.search(r"\b(1[789]\d\d|20[0-2]\d)\b", str(s or ""))
    return int(m.group(1)) if m else 0

errors = []
warnings = []

def load_csv(fn, expected_cols, required=True):
    p = os.path.join(LOTE_DIR, fn)
    if not os.path.exists(p):
        if required:
            errors.append(f"Falta archivo obligatorio: {fn}")
        return None
    with open(p, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        if rd.fieldnames != expected_cols:
            errors.append(f"{fn}: columnas {rd.fieldnames} != esperadas {expected_cols}")
        return list(rd)

ej = load_csv("ejemplares.csv", EJ_COLS, required=True) or []
esp = load_csv("especies_revisadas.csv", ESP_COLS, required=True) or []
corr = load_csv("correcciones.csv", CORR_COLS, required=False)
cand = load_csv("candidatas.csv", CAND_COLS, required=False)
excl = load_csv("excluidas_a_revisar.csv", EXCL_COLS, required=False)
na = load_csv("nombre_antiguo.csv", NA_COLS, required=False)
end_rev = load_csv("endemismo_a_revisar.csv", END_COLS, required=False)
mano = load_csv("para_abrir_a_mano.csv", MANO_COLS, required=False)

all_gids = {r["gbif_id"].strip() for r in ej if r.get("gbif_id", "").strip()}
if corr: all_gids |= {r["gbif_id"].strip() for r in corr if r.get("gbif_id", "").strip()}
if mano: all_gids |= {r["gbif_id"].strip() for r in mano if r.get("gbif_id", "").strip()}

zp_full = os.path.join(BASE, "data-fuentes", "gbif_venezuela_completa.zip")
zip_occ = {}
zip_idents = collections.defaultdict(list)
if all_gids:
    with zipfile.ZipFile(zp_full) as zf:
        with zf.open("occurrence.txt") as raw:
            t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
            hdr = t.readline().rstrip("\r\n").split("\t")
            i_rb = hdr.index("recordedBy")
            i_rn = hdr.index("recordNumber")
            i_cn = hdr.index("catalogNumber")
            i_ic = hdr.index("institutionCode")
            i_cc = hdr.index("collectionCode")
            i_scn = hdr.index("scientificName")
            i_ts = hdr.index("typeStatus") if "typeStatus" in hdr else -1
            i_loc = hdr.index("locality") if "locality" in hdr else -1
            i_vloc = hdr.index("verbatimLocality") if "verbatimLocality" in hdr else -1
            i_sp = hdr.index("stateProvince") if "stateProvince" in hdr else -1
            for line in t:
                gid = line.split("\t", 1)[0].strip()
                if gid in all_gids:
                    p = line.rstrip("\r\n").split("\t")
                    def g(i): return p[i].strip() if (0 <= i < len(p)) else ""
                    zip_occ[gid] = {
                        "recordedBy": g(i_rb), "recordNumber": g(i_rn), "catalogNumber": g(i_cn),
                        "inst": g(i_ic) or g(i_cc), "scientificName": g(i_scn), "typeStatus": g(i_ts),
                        "locality": g(i_loc), "verbatimLocality": g(i_vloc), "stateProvince": g(i_sp),
                    }
        if "verbatim/identification.txt" in zf.namelist():
            with zf.open("verbatim/identification.txt") as raw:
                t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
                hdr = [h.strip("`").lower() for h in t.readline().rstrip("\r\n").split("\t")]
                i_scn = hdr.index("scientificname") if "scientificname" in hdr else -1
                i_dt = hdr.index("dateidentified") if "dateidentified" in hdr else -1
                i_ts = hdr.index("typestatus") if "typestatus" in hdr else -1
                for line in t:
                    gid = line.split("\t", 1)[0].strip()
                    if gid in all_gids:
                        p = line.rstrip("\r\n").split("\t")
                        def g(i): return p[i].strip() if (0 <= i < len(p)) else ""
                        zip_idents[gid].append({"scientificName": g(i_scn), "dateIdentified": g(i_dt), "typeStatus": g(i_ts)})

# Load WCVP subset for author, type, and later-determination checks
needed_cores = set()
needed_powos = {r["powo_id"].strip() for r in ej if r.get("powo_id", "").strip()}
for r in ej:
    c1, _ = extract_core_and_author(r["nombre_en_ejemplar"])
    if c1: needed_cores.add(c1)
    zo = zip_occ.get(r["gbif_id"].strip(), {})
    c2, _ = extract_core_and_author(zo.get("scientificName", ""))
    if c2: needed_cores.add(c2)
    for idr in zip_idents.get(r["gbif_id"].strip(), []):
        cx, _ = extract_core_and_author(idr["scientificName"])
        if cx: needed_cores.add(cx)

wcvp_zip = os.path.join(BASE, "data-wcvp", "wcvp (3).zip")
wcvp_acc_by_pnid = {}
wcvp_powo_to_name = {}
wcvp_by_core = collections.defaultdict(list)
if os.path.exists(wcvp_zip) and (needed_cores or needed_powos):
    with zipfile.ZipFile(wcvp_zip) as zf:
        with zf.open("wcvp_names.csv") as raw:
            t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
            for r in csv.DictReader(t, delimiter="|"):
                pnid = r["plant_name_id"].strip()
                pw = (r.get("powo_id") or r.get("ipni_id") or "").strip()
                tn = r["taxon_name"].strip()
                if r["taxon_status"] == "Accepted":
                    wcvp_acc_by_pnid[pnid] = (tn, pw)
                    if pw in needed_powos:
                        wcvp_powo_to_name[pw] = tn
                if tn.lower() in needed_cores:
                    wcvp_by_core[tn.lower()].append({
                        "taxon_name": tn, "taxon_authors": r["taxon_authors"].strip(),
                        "taxon_status": r["taxon_status"].strip(), "accepted_plant_name_id": r["accepted_plant_name_id"].strip(),
                        "powo_id": pw,
                    })

def resolve_wcvp_powos(raw_str):
    core, auth = extract_core_and_author(raw_str)
    entries = wcvp_by_core.get(core, [])
    if not entries: return set(), entries, auth
    if auth:
        comp = [e for e in entries if authors_compatible(auth, e["taxon_authors"]) is True]
        if comp:
            entries = comp
    pws = set()
    for e in entries:
        acc = wcvp_acc_by_pnid.get(e["accepted_plant_name_id"])
        pws.add(acc[1] if acc else (e["powo_id"] if e["taxon_status"] == "Accepted" else ""))
    pws.discard("")
    return pws, entries, auth

gv = GeoValidator()
seen_dup = set()

for idx, r in enumerate(ej, 2):
    gid = r["gbif_id"].strip()
    pw = r["powo_id"].strip()
    if not r["etiqueta_transcrita"].strip():
        errors.append(f"ejemplares.csv:{idx}: etiqueta_transcrita vacia")
    if not r["url_museo"].strip():
        errors.append(f"ejemplares.csv:{idx}: url_museo vacio")
    if re.search(r"\b(sp\.|cf\.|aff\.)\b", r["nombre_en_ejemplar"], re.I):
        errors.append(f"ejemplares.csv:{idx}: sp./cf./aff. en nombre_en_ejemplar ({r['nombre_en_ejemplar']})")
    if r["leido_en"] not in ("imagen", "ficha_museo", "registro_gbif"):
        errors.append(f"ejemplares.csv:{idx}: leido_en invalido ({r['leido_en']})")
    if r["nivel"] not in ("punto", "municipio", "estado", "pais"):
        errors.append(f"ejemplares.csv:{idx}: nivel invalido ({r['nivel']})")
    if r["confianza"] not in ("alta", "media"):
        errors.append(f"ejemplares.csv:{idx}: confianza invalida ({r['confianza']})")
    if r["cultivada"] not in ("si", "no"):
        errors.append(f"ejemplares.csv:{idx}: cultivada invalida ({r['cultivada']})")
    if r["nivel"] == "pais":
        if r["estado"] or r["municipio"]:
            errors.append(f"ejemplares.csv:{idx}: nivel pais con estado/municipio no vacio")
    else:
        if r["estado"] not in VALID_ESTADOS:
            errors.append(f"ejemplares.csv:{idx}: estado invalido ({r['estado']})")
    if r["nivel"] == "estado" and r["municipio"]:
        errors.append(f"ejemplares.csv:{idx}: nivel estado con municipio no vacio")

    zo = zip_occ.get(gid) if gid else None
    if gid:
        if not zo:
            errors.append(f"ejemplares.csv:{idx}: gbif_id {gid} no encontrado en gbif_venezuela_completa.zip")
        else:
            if "[ilegible]" not in r["numero"]:
                n_csv = re.findall(r"\d+", r["numero"])
                n_zip = re.findall(r"\d+", zo["recordNumber"])
                if n_csv and n_zip and not (set(n_csv) & set(n_zip)):
                    if "errata" not in r["nota"].lower() and "correc" not in r["nota"].lower():
                        errors.append(f"ejemplares.csv:{idx}: numero {r['numero']!r} != zip {zo['recordNumber']!r}")
    else:
        if not r["nota"].strip():
            errors.append(f"ejemplares.csv:{idx}: gbif_id vacio sin explicacion en nota")

    # === 4 CONTROLES NUEVOS OBLIGATORIOS (2026-12-24) ===
    if pw:
        # (a) Autor distinto
        core_ej, auth_ej = extract_core_and_author(r["nombre_en_ejemplar"])
        if auth_ej and core_ej in wcvp_by_core:
            matching_for_pw = [
                e for e in wcvp_by_core[core_ej]
                if (wcvp_acc_by_pnid.get(e["accepted_plant_name_id"], ("", e["powo_id"]))[1] == pw)
            ]
            if matching_for_pw:
                comps = [authors_compatible(auth_ej, e["taxon_authors"]) for e in matching_for_pw]
                if all(c is False for c in comps):
                    warnings.append(f"ejemplares.csv:{idx} ({gid}): AUTOR DISTINTO '{r['nombre_en_ejemplar']}' vs WCVP {[e['taxon_authors'] for e in matching_for_pw]}")

        # (b) Tipo de otro nombre & (c) Determinación posterior (solo si hay registro zip y powo_id conocido)
        if zo:
            occ_pws, _, _ = resolve_wcvp_powos(zo["scientificName"])
            if occ_pws and pw not in occ_pws:
                if zo["typeStatus"] or r["tipo"]:
                    warnings.append(f"ejemplares.csv:{idx} ({gid}): TIPO DE OTRO NOMBRE ({zo['typeStatus'] or r['tipo']} de '{zo['scientificName']}' -> {sorted(occ_pws)} != {pw})")
                else:
                    warnings.append(f"ejemplares.csv:{idx} ({gid}): DETERMINACION POSTERIOR/VIGENTE en GBIF '{zo['scientificName']}' -> {sorted(occ_pws)} != {pw}")
            # Check verbatim/identification.txt for strictly newer determinations or type of another species
            id_list = zip_idents.get(gid, [])
            if id_list:
                hit_yrs = [parse_year(x["dateIdentified"]) for x in id_list if pw in resolve_wcvp_powos(x["scientificName"])[0]]
                max_hit = max(hit_yrs) if hit_yrs else 0
                for x in id_list:
                    xpws, _, _ = resolve_wcvp_powos(x["scientificName"])
                    if xpws and pw not in xpws:
                        if x["typeStatus"] and any(k in x["typeStatus"].lower() for k in ("holo", "iso", "para", "syn", "lecto", "neo", "type")):
                            warnings.append(f"ejemplares.csv:{idx} ({gid}): TIPO DE OTRO NOMBRE en identification.txt ({x['typeStatus']} de '{x['scientificName']}')")
                        elif parse_year(x["dateIdentified"]) > max_hit and parse_year(x["dateIdentified"]) > 0 and max_hit > 0:
                            warnings.append(f"ejemplares.csv:{idx} ({gid}): DETERMINACION POSTERIOR en identification.txt ({x['dateIdentified']} '{x['scientificName']}')")

    # (d) Estado que contradice la localidad
    if r["estado"]:
        loc_txt = (zo.get("locality", "") + " " + zo.get("verbatimLocality", "")) if zo else r["etiqueta_transcrita"]
        st_in_loc = {code for code, rx in STATE_LOC_PATTERNS if rx.search(loc_txt)}
        if st_in_loc and r["estado"] not in st_in_loc:
            warnings.append(f"ejemplares.csv:{idx} ({gid}): ESTADO CONTRADICE LOCALIDAD (estado={r['estado']} vs localidad menciona {sorted(st_in_loc)})")
        if r["institucion"] in ("G", "CJBG") and r["estado"] == "BO" and "BO" not in st_in_loc and "bolivar" not in norm(loc_txt):
            warnings.append(f"ejemplares.csv:{idx} ({gid}): POSIBLE RELLENO GINEBRA (estado=BO sin Bolívar en localidad)")

    # Coordinate checks
    if r["nivel"] == "punto":
        if not (r["lat"] and r["lon"] and r["incertidumbre_m"] and r["origen_coordenada"]):
            errors.append(f"ejemplares.csv:{idx}: punto sin lat/lon/incertidumbre_m/origen_coordenada")
        else:
            if r["origen_coordenada"] not in ("etiqueta", "museo", "duplicado", "georreferenciada"):
                errors.append(f"ejemplares.csv:{idx}: origen_coordenada invalido ({r['origen_coordenada']})")
            la, lo, unc = float(r["lat"]), float(r["lon"]), float(r["incertidumbre_m"])
            if unc > 10000:
                errors.append(f"ejemplares.csv:{idx}: incertidumbre_m > 10000 ({unc})")
            st_pt, _ = gv.estado_de_punto(la, lo)
            if st_pt != r["estado"]:
                errors.append(f"ejemplares.csv:{idx}: punto cae en {st_pt} != estado {r['estado']}")
            if r["municipio"]:
                _, mu_pt, _ = gv.municipio_de_punto(la, lo)
                if mu_pt and norm(mu_pt) != norm(r["municipio"]):
                    errors.append(f"ejemplares.csv:{idx}: punto cae en municipio {mu_pt!r} != {r['municipio']!r}")
            cc = gv.centroide_cercano(la, lo, 2.0)
            if cc:
                errors.append(f"ejemplares.csv:{idx}: punto a <2 km de centroide {cc}")
            if gv.es_redondeada_medio_grado(la, lo):
                errors.append(f"ejemplares.csv:{idx}: coordenada redondeada a 0.5/1 grado")
            amin, amax = parse_alt(r["altitud_m"])
            if amin is not None:
                dem = gv.elevacion_dem(la, lo, radio_m=1000)
                if dem:
                    if amax < dem["min"] - 800 or amin > dem["max"] + 800:
                        errors.append(f"ejemplares.csv:{idx}: altitud {r['altitud_m']} incompatible con SRTM {dem}")
                    elif (amax < dem["min"] - 200 or amin > dem["max"] + 200) or (abs(0.5 * (amin + amax) - dem["median"]) > 250 and not (dem["min"] <= amin <= dem["max"])):
                        if r["confianza"] == "alta":
                            errors.append(f"ejemplares.csv:{idx}: desfase SRTM >200 m ({r['altitud_m']} vs {dem}) exige confianza='media'")
    else:
        if any(r[k].strip() for k in ("lat", "lon", "incertidumbre_m", "origen_coordenada", "fuente_toponimo")):
            errors.append(f"ejemplares.csv:{idx}: nivel {r['nivel']} tiene datos de coordenada")

    # Duplicate collector+number within same species (using surname)
    num_clean = r["numero"].strip().lower()
    if num_clean and num_clean not in ("s.n.", "sn", "[ilegible]"):
        c_key = collector_surname(r["colector"])
        dk = (pw, c_key, num_clean)
        if dk in seen_dup:
            errors.append(f"ejemplares.csv:{idx}: duplicado colector+numero {dk}")
        seen_dup.add(dk)

gv.close()

ej_cnt = collections.Counter(r["powo_id"].strip() for r in ej)
for idx, r in enumerate(esp, 2):
    if r["resultado"] not in ("punto", "municipio", "estado", "sin_localidad", "sin_ejemplares"):
        errors.append(f"especies_revisadas.csv:{idx}: resultado invalido ({r['resultado']})")
    if int(r["ejemplares_leidos"]) != ej_cnt[r["powo_id"].strip()]:
        errors.append(f"especies_revisadas.csv:{idx} ({r['nombre']}): ejemplares_leidos={r['ejemplares_leidos']} != {ej_cnt[r['powo_id'].strip()]}")

if cand is not None:
    seen_cp = set()
    for idx, r in enumerate(cand, 2):
        pid = r["powo_id"].strip()
        if not pid or not r["nombre_aceptado_wcvp"].strip() or not r["url_museo"].strip():
            errors.append(f"candidatas.csv:{idx}: campo obligatorio vacio")
        if pid in seen_cp:
            errors.append(f"candidatas.csv:{idx}: powo_id duplicado {pid}")
        seen_cp.add(pid)
        for st in r["estados"].split(";"):
            if st.strip() and st.strip() not in VALID_ESTADOS:
                errors.append(f"candidatas.csv:{idx}: estado invalido {st!r}")

if na is not None:
    for idx, r in enumerate(na, 2):
        if not r["powo_id"].strip() or not r["nombre_portal"].strip():
            errors.append(f"nombre_antiguo.csv:{idx}: powo_id o nombre_portal vacio")
        for st in r["estados_nuevos"].split(";"):
            if st.strip() and st.strip() not in VALID_ESTADOS:
                errors.append(f"nombre_antiguo.csv:{idx}: estado invalido {st!r}")

if end_rev is not None:
    for idx, r in enumerate(end_rev, 2):
        if not r["powo_id"].strip() or not r["nombre"].strip() or not r["basonimo"].strip():
            errors.append(f"endemismo_a_revisar.csv:{idx}: campos obligatorios vacios")

if mano is not None:
    for idx, r in enumerate(mano, 2):
        gid = r["gbif_id"].strip()
        if gid and gid not in zip_occ:
            errors.append(f"para_abrir_a_mano.csv:{idx}: gbif_id {gid} no en zip")

inf_p = os.path.join(LOTE_DIR, "INFORME.md")
if not os.path.exists(inf_p):
    errors.append("Falta INFORME.md")
else:
    txt = open(inf_p, encoding="utf-8").read()
    if str(len(ej)) not in txt:
        errors.append(f"INFORME.md no menciona el total de ejemplares ({len(ej)})")
    if str(len(esp)) not in txt:
        errors.append(f"INFORME.md no menciona el total de especies ({len(esp)})")

print(f"Lote: {LOTE_DIR}")
print(f"  ejemplares.csv: {len(ej)} filas | niveles={dict(collections.Counter(r['nivel'] for r in ej))}")
print(f"  especies_revisadas.csv: {len(esp)} filas | resultados={dict(collections.Counter(r['resultado'] for r in esp))}")
if cand is not None: print(f"  candidatas.csv: {len(cand)} filas")
if excl is not None: print(f"  excluidas_a_revisar.csv: {len(excl)} filas")
if na is not None: print(f"  nombre_antiguo.csv: {len(na)} filas")
if end_rev is not None: print(f"  endemismo_a_revisar.csv: {len(end_rev)} filas")
if mano is not None: print(f"  para_abrir_a_mano.csv: {len(mano)} filas")
print(f"  Errores: {len(errors)} | Avisos: {len(warnings)}")
for e in errors:
    print("  ERROR:", e)
for w in warnings:
    print("  AVISO:", w)
sys.exit(1 if errors else 0)
