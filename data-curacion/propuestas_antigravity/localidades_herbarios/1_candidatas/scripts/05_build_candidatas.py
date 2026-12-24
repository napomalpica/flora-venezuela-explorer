"""
05_build_candidatas.py
Construye las tablas finales del primer lote de la Fase 1 (1_candidatas/):
  - candidatas.csv (100 especies candidatas con mejor respaldo)
  - ejemplares.csv (ejemplares deduplicados de esas 100 especies, con validacion estricta sin centroides)
  - especies_revisadas.csv (100 filas, 1 por especie)
  - para_abrir_a_mano.csv (solo ejemplares de portales bloqueados K/NY/RB/G donde abrir la foto cambia el resultado)
Usa:
  - 1_candidatas/cache/top100_selected.json
  - 1_candidatas/cache/open_portals_100.json
  - 0_piloto/scripts/geo_utils.py (GeoValidator + SRTM + estados/municipios GeoJSON)
  - scripts/coordenadas_relleno.py + data-curacion/distritos_municipios.csv + municipios_nombres.csv
"""
import collections
import csv
import json
import os
import re
import sys
import unicodedata

BASE = r"C:\proyectos\portal_web_flora_venezuela"
OUT = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "1_candidatas")
CACHE = os.path.join(OUT, "cache")
sys.path.insert(0, os.path.join(BASE, "scripts"))
sys.path.insert(0, os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "scripts"))
import coordenadas_relleno
from geo_utils import GeoValidator

def norm(s):
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())

with open(os.path.join(CACHE, "top100_selected.json"), encoding="utf-8") as f:
    sel = json.load(f)
with open(os.path.join(CACHE, "open_portals_100.json"), encoding="utf-8") as f:
    pcache = json.load(f)

top100 = sel["top100"]
selected_specs = sel["selected_specs"]
pub_mentions = sel.get("pub_mentions", {})

gv = GeoValidator()

# Build valid IGVSB municipality lookup: (estado, norm(muni)) -> canonical IGVSB name
muni_lookup = {}
for mid, nm, st, g, pg in gv.municipios:
    muni_lookup[(st, norm(nm))] = nm

# Also load distritos_municipios.csv (old districts -> current IGVSB municipality when unambiguous)
dist_map = {}
dp = os.path.join(BASE, "data-curacion", "distritos_municipios.csv")
if os.path.exists(dp):
    with open(dp, encoding="utf-8-sig") as f:
        for r in csv.DictReader(l for l in f if not l.startswith("#")):
            st = (r.get("estado") or "").strip().upper()
            old = norm(r.get("distrito_antiguo") or r.get("nombre_antiguo") or "")
            new = (r.get("municipio_actual") or r.get("municipio") or "").strip()
            if st and old and new and "," not in new and ";" not in new and "/" not in new:
                if (st, norm(new)) in muni_lookup:
                    dist_map[(st, old)] = muni_lookup[(st, norm(new))]

# Extra state normalization map
EXTRA_STATES = {
    "vargas": "DF", "la guaira": "DF", "distrito federal": "DF", "distrito capital": "DF",
    "amazonas": "AM", "territorio federal amazonas": "AM", "t f amazonas": "AM", "tfa": "AM",
    "anzoategui": "AN", "apure": "AP", "aragua": "AR", "barinas": "BA",
    "bolivar": "BO", "carabobo": "CA", "cojedes": "CO",
    "delta amacuro": "DA", "territorio federal delta amacuro": "DA",
    "dependencias federales": "DE", "falcon": "FA", "guarico": "GU",
    "lara": "LA", "merida": "ME", "miranda": "MI", "monagas": "MO",
    "nueva esparta": "NE", "portuguesa": "PO", "sucre": "SU",
    "tachira": "TA", "trujillo": "TR", "yaracuy": "YA", "zulia": "ZU",
}

def resolve_state(sp_raw, loc_raw):
    s = norm(sp_raw)
    if s in EXTRA_STATES:
        return EXTRA_STATES[s]
    for k, v in EXTRA_STATES.items():
        if re.search(rf"\b{re.escape(k)}\b", s):
            return v
    # Check coordenadas_relleno.ESTADOS
    for k, v in coordenadas_relleno.ESTADOS.items():
        if norm(k) == s:
            return "DF" if v == "VA" else v
    # Fallback: explicit "Edo. X" or "Estado X" or "Terr. Fed. Amazonas" in locality
    l = norm(loc_raw)
    for k, v in EXTRA_STATES.items():
        if re.search(rf"\b(?:edo|estado|territorio federal|terr fed|t f)\s+{re.escape(k)}\b", l):
            return v
    return ""

def resolve_municipality(st, county_raw, muni_raw, loc_raw):
    if not st:
        return ""
    for cand_s in (muni_raw, county_raw):
        c = norm(cand_s)
        c = re.sub(r"^(?:municipio|mun|mpio|distrito|dtto|dto|departamento|depto)\s+", "", c).strip()
        if not c:
            continue
        if (st, c) in muni_lookup:
            return muni_lookup[(st, c)]
        if (st, c) in dist_map:
            return dist_map[(st, c)]
    # Check explicit "Municipio X" / "Mpio. X" in locality
    m = re.search(r"\b(?:municipio|mpio\.?|mun\.?)\s+([A-ZÁÉÍÓÚÑ][A-Za-záéíóúñ\s\-]{2,35})", loc_raw or "")
    if m:
        c = norm(m.group(1))
        # try prefixes up to 4 words
        parts = c.split()
        for k in range(min(4, len(parts)), 0, -1):
            sub = " ".join(parts[:k])
            if (st, sub) in muni_lookup:
                return muni_lookup[(st, sub)]
            if (st, sub) in dist_map:
                return dist_map[(st, sub)]
    return ""

BROAD_REGION_ONLY = {
    "venezuela", "gran sabana", "la gran sabana", "llanos", "los llanos",
    "alto orinoco", "bajo orinoco", "orinoco", "amazonas", "guayana",
    "guayana venezolana", "andes", "los andes", "cordillera de la costa",
    "sierra de perija", "peninsula de paria", "isla de margarita", "margarita",
    "delta del orinoco", "rio orinoco", "rio negro", "rio casiquiare",
}
OLD_PORTS = {"caracas", "maracaibo", "la guaira", "angostura", "ciudad bolivar", "puerto cabello", "cumana"}
FOREIGN_RE = re.compile(r"\b(?:colombia|brasil|brazil|peru|ecuador|guyana|suriname|trinidad|antioquia|cundinamarca|caqueta|vaupes|loreto|roraima|meta\s+dept)\b", re.I)

def is_old_port_only(loc_raw, state_raw, year_str):
    ln = norm(loc_raw)
    sn = norm(state_raw)
    yr = int(year_str) if (year_str and year_str.isdigit()) else None
    if ln in OLD_PORTS or (not ln and sn in OLD_PORTS):
        # Caracas/Maracaibo/La Guaira alone without concrete site
        if yr is None or yr < 1940:
            return True
    if ln in ("caracas", "maracaibo", "la guaira", "angostura"):
        return True
    return False

def is_broad_or_empty_loc(loc_raw, st_name_norm, muni_name_norm):
    ln = norm(loc_raw)
    if not ln or len(ln) < 5:
        return True
    if ln in BROAD_REGION_ONLY or ln in EXTRA_STATES:
        return True
    if st_name_norm and ln in (st_name_norm, f"estado {st_name_norm}", f"edo {st_name_norm}"):
        return True
    if muni_name_norm and ln in (muni_name_norm, f"municipio {muni_name_norm}", f"distrito {muni_name_norm}"):
        return True
    # Only state + country or municipality + state
    tokens = [w for w in ln.split() if w not in ("venezuela", "estado", "edo", "territorio", "federal", "municipio", "distrito", "de", "del", "la", "el", "los", "las")]
    if len(tokens) <= 1:
        return True
    return False

def has_ambiguous_range(loc_raw):
    s = loc_raw or ""
    # "between A and B" / "entre A y B" without specific km/site
    if re.search(r"\b(?:between|entre)\b", s, re.I):
        if not re.search(r"\b\d+\s*(?:km|m\b|mi)", s, re.I):
            return True
    # "X to Y km" or "X-Y km" where span > 10 km
    m = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:to|a|-|–)\s*(\d+(?:\.\d+)?)\s*k?ms?\b", s, re.I)
    if m and "km" in m.group(0).lower():
        try:
            if abs(float(m.group(2)) - float(m.group(1))) > 10:
                return True
        except ValueError:
            pass
    # "Along road A-B" without km
    if re.search(r"\balong\s+road\s+[A-ZÁÉÍÓÚÑ][^,;]*-[A-ZÁÉÍÓÚÑ]", s, re.I) and not re.search(r"\b\d+\s*km\b", s, re.I):
        return True
    return False

# Manual audit overrides for specific contradictory museum records detected during review
MANUAL_COORD_DISCARD = {
    "2515252016": ("pais", "Coord. descartada (7.76694, -72.22500 = ciudad de San Cristóbal, Táchira): contradice '30 km SW of Mérida' (~130 km de desfase) y el estado Táchira vs Mérida; nivel=pais."),
}

def parse_alt(r):
    lo = (r.get("minimumElevationInMeters") or "").strip()
    hi = (r.get("maximumElevationInMeters") or "").strip()
    ve = (r.get("verbatimElevation") or "").strip()
    if lo and hi and lo != hi:
        return f"{lo}-{hi}"
    if lo:
        return lo
    if hi:
        return hi
    if ve:
        nums = re.findall(r"\d+(?:\.\d+)?", ve)
        if nums:
            # If feet, convert
            if re.search(r"\b(?:ft|feet|pies)\b", ve, re.I) and not re.search(r"\bm\b", ve, re.I):
                vals = [str(int(round(float(x) * 0.3048))) for x in nums[:2]]
                return "-".join(vals) if len(vals) == 2 and vals[0] != vals[1] else vals[0]
            return f"{nums[0]}-{nums[1]}" if len(nums) >= 2 and nums[0] != nums[1] else nums[0]
    return ""

def parse_alt_nums(s):
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", str(s or ""))]
    if not nums:
        return None, None
    return min(nums), max(nums)

def best_museum_url(r):
    gid = r["gbifID"]
    if gid in pcache and pcache[gid]["result"].get("status") == 200:
        return pcache[gid]["url"]
    for k in ("references", "occurrenceID"):
        v = (r.get(k) or "").strip()
        if v.startswith("http"):
            return v
    return f"https://www.gbif.org/occurrence/{gid}"

def is_open_ficha_confirmed(gid):
    ent = pcache.get(gid)
    if not ent:
        return False
    res = ent.get("result") or {}
    if res.get("status") != 200:
        return False
    txt = res.get("text") or res.get("json") or ""
    if len(txt) < 150:
        return False
    if "page not found" in txt.lower() or "404 not found" in txt.lower():
        return False
    return True

# Pre-scan repeated coordinates across distinct localities in selected_specs
coord_locs = collections.defaultdict(set)
for pid, recs in selected_specs.items():
    for r in recs:
        la_s, lo_s = (r.get("decimalLatitude") or "").strip(), (r.get("decimalLongitude") or "").strip()
        if la_s and lo_s:
            try:
                key = (round(float(la_s), 3), round(float(lo_s), 3))
                ln = norm(r.get("locality") or r.get("verbatimLocality") or "")[:60]
                if ln:
                    coord_locs[key].add(ln)
            except ValueError:
                pass
repeated_coords = {k for k, v in coord_locs.items() if len(v) >= 2}

# Build rows
ej_rows = []
esp_rows = []
cand_rows = []
mano_rows = []

stats = collections.Counter()
discard_reasons = collections.Counter()

LEVEL_RANK = {"punto": 3, "municipio": 2, "estado": 1, "pais": 0}
BLOCKED_INSTS = {"K", "NY", "RB", "JBRJ", "G", "CJBG"}

for c in top100:
    powo_id = c["powo_id"]
    wcvp_name = c["nombre_wcvp"]
    recs = selected_specs.get(powo_id, [])
    sp_ej = []
    herbs = []
    wild_states = set()
    all_dets = []
    best_url = ""

    for r in recs:
        gid = r["gbifID"]
        inst = r["inst_norm"]
        if inst not in herbs:
            herbs.append(inst)
        bc = (r.get("catalogNumber") or "").strip()
        nom_ej = (r.get("verbatimIdentification") or r.get("scientificName") or wcvp_name).strip()
        # Strip author if overly long? Keep verbatimIdentification/scientificName cleanly
        colector = (r.get("recordedBy") or "").strip()
        numero = (r.get("recordNumber") or "").strip()
        fecha = (r.get("eventDate") or r.get("year") or "").strip()[:10]
        yr = (r.get("year") or (fecha[:4] if len(fecha) >= 4 and fecha[:4].isdigit() else "")).strip()

        loc_raw = (r.get("locality") or r.get("verbatimLocality") or "").strip()
        sp_raw = (r.get("stateProvince") or "").strip()
        cty_raw = (r.get("county") or "").strip()
        muni_raw = (r.get("municipality") or "").strip()
        hab_raw = (r.get("habitat") or "").strip()
        ve_raw = (r.get("verbatimElevation") or "").strip()

        # Compose literal transcribed label from verbatim fields
        parts = []
        if sp_raw: parts.append(sp_raw)
        if cty_raw and norm(cty_raw) != norm(sp_raw): parts.append(cty_raw)
        if muni_raw and norm(muni_raw) not in (norm(sp_raw), norm(cty_raw)): parts.append(muni_raw)
        if loc_raw: parts.append(loc_raw)
        if ve_raw and ve_raw not in loc_raw: parts.append(f"alt. {ve_raw}")
        if hab_raw and hab_raw not in loc_raw: parts.append(hab_raw[:120])
        etiqueta = "; ".join(p for p in parts if p)
        if not etiqueta:
            etiqueta = "Venezuela [sin localidad detallada]"

        leido_en = "ficha_museo" if is_open_ficha_confirmed(gid) else "registro_gbif"
        stats[f"leido_en:{leido_en}"] += 1

        cult = "si" if r.get("is_cult") else "no"
        alt_m = parse_alt(r)
        tipo = (r.get("typeStatus") or "").strip()
        det = (r.get("identifiedBy") or "").strip()
        anio_det = (r.get("dateIdentified") or "").strip()[:4]
        if anio_det and not anio_det.isdigit():
            m_yr = re.search(r"\b(1[89]\d\d|20[0-2]\d)\b", r.get("dateIdentified") or "")
            anio_det = m_yr.group(1) if m_yr else ""
        if det and det not in all_dets:
            all_dets.append(det)

        url_museo = best_museum_url(r)
        if not best_url:
            best_url = url_museo
        url_img = (r.get("img_url") or "").strip()

        notas = []
        if r.get("dup_gids"):
            notas.append("Duplicados GBIF: " + ", ".join(r["dup_gids"][:5]))
        if leido_en == "ficha_museo":
            notas.append("Ficha abierta verificada HTTP 200.")

        # Foreign homonym check
        is_foreign = bool(FOREIGN_RE.search(loc_raw + " " + sp_raw))
        if is_foreign:
            notas.append("Posible homónimo/localidad fronteriza o extranjera en etiqueta; no se asigna estado.")

        st = "" if is_foreign else resolve_state(sp_raw, loc_raw)
        if st and is_old_port_only(loc_raw, sp_raw, yr):
            notas.append(f"Etiqueta antigua solo nombra puerto/ciudad ({loc_raw or sp_raw}); no se asigna estado.")
            st = ""

        muni = resolve_municipality(st, cty_raw, muni_raw, loc_raw) if st else ""

        # Evaluate coordinates strictly
        la_s = (r.get("decimalLatitude") or "").strip()
        lo_s = (r.get("decimalLongitude") or "").strip()
        unc_s = (r.get("coordinateUncertaintyInMeters") or "").strip()

        nivel = "pais"
        out_lat = ""
        out_lon = ""
        out_unc = ""
        out_orig = ""
        out_fuente = ""
        confianza = "alta" if (det and leido_en == "ficha_museo") else "media"

        if gid in MANUAL_COORD_DISCARD:
            forced_lvl, forced_note = MANUAL_COORD_DISCARD[gid]
            notas.append(forced_note)
            if forced_lvl == "pais":
                st, muni = "", ""
            nivel = forced_lvl
            stats["coords_descartadas"] += 1
            discard_reasons["e_contradiccion_localidad_coord"] += 1
        elif la_s and lo_s and st:
            try:
                la, lo = float(la_s), float(lo_s)
                discard_motivo = []
                # Condición a: localidad vacía o amplia
                if is_broad_or_empty_loc(loc_raw, norm(sp_raw), norm(muni)):
                    discard_motivo.append("cond. a (localidad vacía o amplia)")
                    discard_reasons["a_localidad_vacia_o_amplia"] += 1
                # Condición a2: rango ambiguo entre A y B
                if has_ambiguous_range(loc_raw):
                    discard_motivo.append("cond. a (rango entre dos localidades sin punto exacto)")
                    discard_reasons["a_rango_ambiguo"] += 1
                # Condición b: coordenada repetida en localidades distintas
                if (round(la, 3), round(lo, 3)) in repeated_coords:
                    discard_motivo.append("cond. b (coordenada repetida en localidades distintas)")
                    discard_reasons["b_repetida"] += 1
                # Condición c: incertidumbre > 10 km
                unc_val = None
                if unc_s:
                    try:
                        unc_val = float(unc_s)
                        if unc_val > 10000:
                            discard_motivo.append(f"cond. c (incertidumbre {int(unc_val)} m > 10 km)")
                            discard_reasons["c_incertidumbre_gt_10km"] += 1
                    except ValueError:
                        pass
                # Condición d: redondeada al grado o medio grado
                if gv.es_redondeada_medio_grado(la, lo):
                    discard_motivo.append("cond. d (redondeada a grado o medio grado)")
                    discard_reasons["d_redondeada"] += 1
                # Condición e: fuera del estado o mar
                st_pt, _ = gv.estado_de_punto(la, lo)
                if st_pt != st:
                    discard_motivo.append(f"cond. e (cae en {st_pt or 'mar/exterior'} != {st})")
                    discard_reasons["e_fuera_estado_o_mar"] += 1
                # Municipio mismatch
                _, mu_pt, _ = gv.municipio_de_punto(la, lo)
                if muni and mu_pt and norm(mu_pt) != norm(muni):
                    discard_motivo.append(f"cond. e (cae en municipio {mu_pt} != {muni})")
                    discard_reasons["e_fuera_municipio"] += 1
                # Centroide < 2 km
                cc = gv.centroide_cercano(la, lo, 2.0)
                if cc:
                    discard_motivo.append(f"centroide <2 km ({cc})")
                    discard_reasons["centroide_lt_2km"] += 1
                # SRTM altitude compatibility
                srtm_warn = ""
                amin, amax = parse_alt_nums(alt_m)
                if amin is not None and not discard_motivo:
                    dem = gv.elevacion_dem(la, lo, radio_m=1000)
                    if dem:
                        if amax < dem["min"] - 800 or amin > dem["max"] + 800:
                            discard_motivo.append(f"cond. e (altitud {alt_m} m incompatible con SRTM {dem['min']}-{dem['max']} m)")
                            discard_reasons["e_altitud_srtm"] += 1
                        elif (amax < dem["min"] - 200 or amin > dem["max"] + 200) or (abs(0.5 * (amin + amax) - dem["median"]) > 250 and not (dem["min"] <= amin <= dem["max"])):
                            srtm_warn = f"Desfase altitudinal SRTM: etiqueta {alt_m} m vs SRTM {dem['min']}-{dem['max']} m (mediana {dem['median']} m)."
                            confianza = "media"
                # Precision check if no uncertainty reported: require >= 3 decimal digits on at least one coord
                dec_la = len(la_s.split(".")[1]) if "." in la_s else 0
                dec_lo = len(lo_s.split(".")[1]) if "." in lo_s else 0
                if unc_val is None and max(dec_la, dec_lo) < 3:
                    discard_motivo.append("cond. c/d (precisión <3 decimales sin incertidumbre declarada)")
                    discard_reasons["c_baja_precision"] += 1

                if discard_motivo:
                    notas.append(f"Coord. descartada ({la_s}, {lo_s}): " + "; ".join(discard_motivo) + ".")
                    stats["coords_descartadas"] += 1
                else:
                    nivel = "punto"
                    out_lat = f"{la:.5f}"
                    out_lon = f"{lo:.5f}"
                    out_unc = str(int(round(unc_val))) if unc_val is not None else ("2000" if min(dec_la, dec_lo) >= 4 else "5000")
                    out_orig = "museo"
                    if not muni and mu_pt:
                        muni = mu_pt
                    if srtm_warn:
                        notas.append(srtm_warn)
                    stats["coords_aceptadas"] += 1
            except ValueError:
                pass
        elif la_s and lo_s and not st:
            notas.append(f"Coord. descartada ({la_s}, {lo_s}): sin estado válido en etiqueta.")
            discard_reasons["e_sin_estado"] += 1
            stats["coords_descartadas"] += 1

        if nivel != "punto":
            if st and muni:
                nivel = "municipio"
            elif st:
                nivel = "estado"
            else:
                nivel = "pais"
                muni = ""

        if nivel == "estado":
            muni = ""
        if nivel == "pais":
            st = ""
            muni = ""

        if st and cult == "no":
            wild_states.add(st)

        # Confidence refinement
        if nivel == "punto" and leido_en == "registro_gbif":
            confianza = "media"
        if not det:
            confianza = "media"

        row_ej = {
            "gbif_id": gid,
            "institucion": inst,
            "codigo_barras": bc,
            "nombre_en_ejemplar": nom_ej,
            "nombre_portal": "",
            "powo_id": powo_id,
            "colector": colector,
            "numero": numero,
            "fecha": fecha,
            "etiqueta_transcrita": etiqueta,
            "leido_en": leido_en,
            "estado": st,
            "municipio": muni,
            "nivel": nivel,
            "lat": out_lat,
            "lon": out_lon,
            "incertidumbre_m": out_unc,
            "origen_coordenada": out_orig,
            "fuente_toponimo": out_fuente,
            "altitud_m": alt_m,
            "cultivada": cult,
            "tipo": tipo,
            "determinador": det,
            "anio_det": anio_det,
            "url_museo": url_museo,
            "url_imagen": url_img,
            "confianza": confianza,
            "nota": " ".join(notas).strip(),
        }
        ej_rows.append(row_ej)
        sp_ej.append(row_ej)
        stats[f"nivel:{nivel}"] += 1

    # Determine species best level
    if not sp_ej:
        best_res = "sin_ejemplares"
    else:
        best_n = max(sp_ej, key=lambda x: LEVEL_RANK[x["nivel"]])["nivel"]
        best_res = "sin_localidad" if best_n == "pais" else best_n

    # Decide if a blocked-portal specimen needs manual opening (ONLY if it changes the result!)
    # Cases where photo changes result:
    #  1) Species has NO wild state confirmed (all pais or cultivated) and has a blocked-portal specimen with image/URL
    #  2) Species is flagged in catalogo_2008_nombres_cuestionados.csv and its best specimen is in a blocked portal
    #  3) Species has no named determiner on open specimens and has a blocked-portal specimen with image
    excl_cat = c.get("excluida_catalogo") or ""
    if sp_ej:
        blocked_sp = [x for x in sp_ej if x["institucion"] in BLOCKED_INSTS and (x["url_imagen"] or x["url_museo"])]
        if blocked_sp:
            b0 = blocked_sp[0]
            motivo_mano = ""
            if best_res == "sin_localidad":
                motivo_mano = "Verificar en etiqueta si indica estado/localidad concreta en Venezuela (portal bloqueado)."
            elif excl_cat:
                motivo_mano = f"Especie cuestionada en Catálogo 2008 ({excl_cat}); verificar etiqueta de determinación y localidad."
            elif not all_dets and b0["url_imagen"]:
                motivo_mano = "Sin determinador en GBIF; verificar etiqueta de determinación en la foto."
            if motivo_mano:
                mano_rows.append({
                    "gbif_id": b0["gbif_id"],
                    "especie": wcvp_name,
                    "enlace": b0["url_imagen"] or b0["url_museo"],
                    "que_hay_que_mirar": motivo_mano,
                })

    # Publicación que la cita
    pubs = pub_mentions.get(wcvp_name.lower(), [])
    pub_str = " | ".join(pubs[:2])

    # Nota para candidatas.csv
    c_notas = []
    if c.get("in_vecino"):
        c_notas.append("Nativa en VE o país limítrofe según WCVP.")
    else:
        c_notas.append("Área nativa WCVP neotropical no limítrofe; revisar posible naturalización o determinación.")
    if any(x["cultivada"] == "si" for x in sp_ej):
        c_notas.append("Incluye ejemplar(es) marcado(s) como cultivado(s).")
    if c["n_events"] >= 3:
        c_notas.append(f"{c['n_events']} colectas independientes en GBIF.")

    cand_rows.append({
        "nombre_gbif": "; ".join(c["nombres_gbif"][:3]),
        "nombre_aceptado_wcvp": wcvp_name,
        "powo_id": powo_id,
        "area_nativa_wcvp": ";".join(c["areas_nativas"]),
        "ejemplares": str(c["n_total"]),
        "estados": ";".join(sorted(wild_states)),
        "determinador": "; ".join(all_dets[:3]),
        "excluida_por_el_catalogo": excl_cat,
        "publicacion_que_la_cita": pub_str,
        "url_museo": best_url,
        "nota": " ".join(c_notas),
    })

    esp_rows.append({
        "powo_id": powo_id,
        "nombre": wcvp_name,
        "herbarios_consultados": ";".join(herbs),
        "ejemplares_leidos": str(len(sp_ej)),
        "resultado": best_res,
        "nota": f"{c['n_events']} colectas en GBIF; {len(wild_states)} estado(s) silvestres; det: {all_dets[0] if all_dets else 'sin det.'}.",
    })

gv.close()

def write_csv(fn, cols, rows):
    p = os.path.join(OUT, fn)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {fn}: {len(rows)} rows")

EJ_COLS = [
    "gbif_id", "institucion", "codigo_barras", "nombre_en_ejemplar", "nombre_portal", "powo_id",
    "colector", "numero", "fecha", "etiqueta_transcrita", "leido_en", "estado", "municipio",
    "nivel", "lat", "lon", "incertidumbre_m", "origen_coordenada", "fuente_toponimo",
    "altitud_m", "cultivada", "tipo", "determinador", "anio_det", "url_museo", "url_imagen",
    "confianza", "nota"
]
ESP_COLS = ["powo_id", "nombre", "herbarios_consultados", "ejemplares_leidos", "resultado", "nota"]
CAND_COLS = [
    "nombre_gbif", "nombre_aceptado_wcvp", "powo_id", "area_nativa_wcvp", "ejemplares",
    "estados", "determinador", "excluida_por_el_catalogo", "publicacion_que_la_cita", "url_museo", "nota"
]
MANO_COLS = ["gbif_id", "especie", "enlace", "que_hay_que_mirar"]

write_csv("ejemplares.csv", EJ_COLS, ej_rows)
write_csv("especies_revisadas.csv", ESP_COLS, esp_rows)
write_csv("candidatas.csv", CAND_COLS, cand_rows)
write_csv("para_abrir_a_mano.csv", MANO_COLS, mano_rows)

print("\nStats:", dict(stats))
print("Discard reasons:", dict(discard_reasons))
print("Species results:", dict(collections.Counter(r["resultado"] for r in esp_rows)))
