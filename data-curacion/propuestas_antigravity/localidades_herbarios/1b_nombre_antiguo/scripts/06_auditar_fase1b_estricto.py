"""
06_auditar_fase1b_estricto.py
Audita en profundidad TODOS los ejemplares recuperados en Fase 1b (cache/fase1b_raw.json)
contra:
  1. Todas las determinaciones en occurrence.txt y verbatim/identification.txt de gbif_venezuela_completa.zip
     (manda la última determinación; se descartan determinaciones antiguas superadas).
  2. Tipo de otra especie aceptada (typeStatus + nombre vigente/tipificado en WCVP).
  3. Autor del nombre (compara autor del ejemplar vs WCVP para el sinónimo y detecta homónimos
     de otra especie aceptada en WCVP, ej. Ternstroemia meridionalis Mutis ex L.f. vs Sw.,
     Jasminum humile Gueldenst. vs L.).
  4. Lectura completa de la localidad (detecta estados en toda la etiqueta, rellenos de Ginebra/CJBG
     y contradicciones estado vs localidad escrita como Blechnum ryanii o Parinari brachystachya).
  5. Quita las 3 especies ya integradas (Baccharis wurdackeana, Monnina duidae, Duckeella linearilabia).
Guarda el diagnóstico completo en 1b_nombre_antiguo/cache/auditoria_estricta_1b.json.
"""
import collections
import csv
import io
import json
import os
import re
import unicodedata
import zipfile

BASE = r"C:\proyectos\portal_web_flora_venezuela"
LH = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios")
OUT = os.path.join(LH, "1b_nombre_antiguo")
CACHE = os.path.join(OUT, "cache")

ALREADY_INTEGRATED = {
    "183882-1",    # Baccharis wurdackeana
    "691755-1",    # Monnina duidae (verificaremos también por nombre)
    "77216830-1",  # Duckeella linearilabia
}
ALREADY_INTEGRATED_NAMES = {"baccharis wurdackeana", "monnina duidae", "duckeella linearilabia"}

def norm(s):
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())

def norm_auth(s):
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    # Keep letters and spaces, drop parenthetical punctuation noise
    return " ".join(re.sub(r"[^a-z]+", " ", t).split())

def auth_tokens(s):
    # Extract meaningful surname tokens (>= 2 chars, excluding ex, in, et, de, van, von, f, fil, nom, illeg, sensu)
    stop = {"ex", "in", "et", "de", "da", "do", "del", "la", "le", "van", "von", "nom", "illeg", "cons", "sensu", "auct", "non", "emend", "pro", "syn", "var", "subsp", "ssp", "sp"}
    toks = [w for w in norm_auth(s).split() if len(w) >= 2 and w not in stop]
    # Also keep single-letter 'l' for Linnaeus when followed by 'f' or standalone 'L.'
    if re.search(r"\bL\.?\s*f\.?", s or ""):
        toks.append("lf")
    elif re.search(r"\bL\.", s or "") or (s or "").strip() in ("L", "L."):
        toks.append("linn")
    return set(toks)

def extract_core_and_author(s):
    """Returns (core_lower, author_str) from a scientific name string."""
    s = re.sub(r"\s+", " ", (s or "").strip())
    if not s:
        return "", ""
    # Infraspecific: Genus species (auth1)? subsp./var./f. infra (auth2)?
    m = re.match(r"^([A-Z][a-z\-]+)\s+(?:[×x]\s+)?([a-z\-]+)\s+(?:.*?\s+)?(subsp\.|ssp\.|var\.|f\.|forma)\s+([a-z\-]+)(.*)$", s)
    if m:
        rk = "subsp." if m.group(3) in ("subsp.", "ssp.") else ("var." if m.group(3) == "var." else "f.")
        core = f"{m.group(1)} {m.group(2)} {rk} {m.group(4)}".lower()
        auth = m.group(5).strip()
        return core, auth
    m2 = re.match(r"^([A-Z][a-z\-]+)\s+(?:[×x]\s+)?([a-z\-]+)(.*)$", s)
    if m2:
        core = f"{m2.group(1)} {m2.group(2)}".lower()
        auth = m2.group(3).strip()
        return core, auth
    return s.lower(), ""

def authors_compatible(raw_auth, wcvp_auth):
    """True if authors share at least one meaningful surname token (taking care of L. vs L.f.)."""
    t_raw = auth_tokens(raw_auth)
    t_wcvp = auth_tokens(wcvp_auth)
    if not t_raw or not t_wcvp:
        return None  # cannot compare (missing author)
    # Distinguish L. from L.f.
    if ("lf" in t_raw and "linn" in t_wcvp and "lf" not in t_wcvp) or ("lf" in t_wcvp and "linn" in t_raw and "lf" not in t_raw):
        return False
    # Check intersection or prefix match (e.g. 'humb' vs 'humboldt', 'kunth' vs 'hbk', 'schlecht' vs 'schltdl')
    if t_raw & t_wcvp:
        return True
    for a in t_raw:
        for b in t_wcvp:
            if len(a) >= 3 and len(b) >= 3 and (a.startswith(b[:4]) or b.startswith(a[:4])):
                return True
    # Common botanical equivalences
    raw_l = norm_auth(raw_auth)
    wcvp_l = norm_auth(wcvp_auth)
    if ("h b k" in raw_l or "hbk" in raw_l or "humboldt" in raw_l) and ("kunth" in wcvp_l or "humb" in wcvp_l):
        return True
    if ("kunth" in raw_l) and ("humb" in wcvp_l or "h b k" in wcvp_l):
        return True
    if ("dc" in raw_l or "candolle" in raw_l) and ("dc" in wcvp_l or "candolle" in wcvp_l):
        return True
    if ("swartz" in raw_l or "sw" in raw_l.split()) and ("sw" in wcvp_l.split() or "swartz" in wcvp_l):
        return True
    if ("willd" in raw_l) and ("willd" in wcvp_l):
        return True
    if ("spreng" in raw_l) and ("spreng" in wcvp_l):
        return True
    if ("schltr" in raw_l or "schlechter" in raw_l) and ("schltr" in wcvp_l or "schlechter" in wcvp_l):
        return True
    if ("mart" in raw_l) and ("mart" in wcvp_l):
        return True
    if ("benth" in raw_l) and ("benth" in wcvp_l):
        return True
    if ("jacq" in raw_l) and ("jacq" in wcvp_l):
        return True
    if ("aubl" in raw_l) and ("aubl" in wcvp_l):
        return True
    if ("pohl" in raw_l) and ("pohl" in wcvp_l):
        return True
    return False

with open(os.path.join(CACHE, "fase1b_raw.json"), encoding="utf-8") as f:
    raw = json.load(f)

valid_hits = raw["valid_hits"]
target_gids = {h["gbif_id"] for h in valid_hits}

# 1. Load ALL WCVP entries for all taxon_names appearing in valid_hits (both occurrence.scientificName, raw_name, and identifications!)
gbif_zip = os.path.join(BASE, "data-fuentes", "gbif_venezuela_completa.zip")
idents_by_gid = collections.defaultdict(list)
with zipfile.ZipFile(gbif_zip) as zf:
    if "verbatim/identification.txt" in zf.namelist():
        with zf.open("verbatim/identification.txt") as raw_f:
            t = io.TextIOWrapper(raw_f, encoding="utf-8", errors="ignore", newline="")
            hdr = [h.strip("`").lower() for h in t.readline().rstrip("\r\n").split("\t")]
            i_gid = hdr.index("gbifid")
            i_scn = hdr.index("scientificname") if "scientificname" in hdr else -1
            i_vid = hdr.index("verbatimidentification") if "verbatimidentification" in hdr else -1
            i_by = hdr.index("identifiedby") if "identifiedby" in hdr else -1
            i_dt = hdr.index("dateidentified") if "dateidentified" in hdr else -1
            i_ts = hdr.index("typestatus") if "typestatus" in hdr else -1
            i_rm = hdr.index("identificationremarks") if "identificationremarks" in hdr else -1
            for line in t:
                gid = line.split("\t", 1)[0].strip()
                if gid in target_gids:
                    p = line.rstrip("\r\n").split("\t")
                    def g(i): return p[i].strip() if (0 <= i < len(p)) else ""
                    idents_by_gid[gid].append({
                        "scientificName": g(i_scn),
                        "verbatimIdentification": g(i_vid),
                        "identifiedBy": g(i_by),
                        "dateIdentified": g(i_dt),
                        "typeStatus": g(i_ts),
                        "remarks": g(i_rm),
                    })

# Gather all taxon cores we need to resolve in WCVP
needed_cores = set()
for h in valid_hits:
    c1, _ = extract_core_and_author(h["raw_name"])
    c2, _ = extract_core_and_author(h["occ"].get("scientificName", ""))
    c3, _ = extract_core_and_author(h["occ"].get("verbatimIdentification", ""))
    c4 = h["entry"]["taxon_name"].lower()
    c5 = h["entry"]["nombre_portal"].lower()
    for c in (c1, c2, c3, c4, c5):
        if c: needed_cores.add(c)
    for idr in idents_by_gid.get(h["gbif_id"], []):
        for fld in ("scientificName", "verbatimIdentification"):
            cx, _ = extract_core_and_author(idr[fld])
            if cx: needed_cores.add(cx)

wcvp_zip = os.path.join(BASE, "data-wcvp", "wcvp (3).zip")
wcvp_by_pnid = {}
wcvp_by_core = collections.defaultdict(list)
with zipfile.ZipFile(wcvp_zip) as zf:
    with zf.open("wcvp_names.csv") as raw_f:
        t = io.TextIOWrapper(raw_f, encoding="utf-8", errors="ignore", newline="")
        for r in csv.DictReader(t, delimiter="|"):
            pnid = r["plant_name_id"].strip()
            tn = r["taxon_name"].strip().lower()
            # Keep minimal info for accepted lookup
            if r["taxon_status"] == "Accepted":
                wcvp_by_pnid[pnid] = {
                    "taxon_name": r["taxon_name"].strip(),
                    "taxon_authors": r["taxon_authors"].strip(),
                    "powo_id": (r.get("powo_id") or r.get("ipni_id") or "").strip(),
                }
            if tn in needed_cores:
                wcvp_by_core[tn].append({
                    "plant_name_id": pnid,
                    "taxon_name": r["taxon_name"].strip(),
                    "taxon_authors": r["taxon_authors"].strip(),
                    "taxon_status": r["taxon_status"].strip(),
                    "accepted_plant_name_id": r["accepted_plant_name_id"].strip(),
                    "powo_id": (r.get("powo_id") or r.get("ipni_id") or "").strip(),
                })

# Attach accepted name to every entry in wcvp_by_core
for core, lst in wcvp_by_core.items():
    for e in lst:
        acc = wcvp_by_pnid.get(e["accepted_plant_name_id"], {})
        e["accepted_name"] = acc.get("taxon_name", e["taxon_name"] if e["taxon_status"] == "Accepted" else "")
        e["accepted_powo"] = acc.get("powo_id", e["powo_id"] if e["taxon_status"] == "Accepted" else "")

def resolve_name_in_wcvp(raw_str):
    """Resolve raw_str (with optional author) against wcvp_by_core.
    Returns (list of matched accepted_names, matched_entries, author_str)."""
    core, auth = extract_core_and_author(raw_str)
    entries = wcvp_by_core.get(core, [])
    if not entries:
        return [], [], auth
    if auth:
        comp = [e for e in entries if authors_compatible(auth, e["taxon_authors"]) is True]
        if comp:
            return sorted({e["accepted_name"] for e in comp if e["accepted_name"]}), comp, auth
        # Check if explicitly incompatible with all entries
        incomp = [e for e in entries if authors_compatible(auth, e["taxon_authors"]) is False]
        if len(incomp) == len(entries):
            return [], [], auth
    # No author given (or ambiguous): return all possible accepted names
    return sorted({e["accepted_name"] for e in entries if e["accepted_name"]}), entries, auth

def parse_year(s):
    m = re.search(r"\b(1[789]\d\d|20[0-2]\d)\b", str(s or ""))
    return int(m.group(1)) if m else 0

# Load conflictos_estado_gbif.csv to flag known relleno/conflict groups if any
conflict_gids = set()
cp = os.path.join(BASE, "data-curacion", "conflictos_estado_gbif.csv")
if os.path.exists(cp):
    with open(cp, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            for gid_m in re.findall(r"\b\d{7,11}\b", str(r)):
                conflict_gids.add(gid_m)

# State patterns for reading FULL locality text (and stateProvince)
STATE_PATTERNS = [
    ("AM", re.compile(r"\b(?:amazonas|terr\.?\s*fed\.?\s*amazonas|territorio\s+(?:federal\s+)?(?:de\s+)?amazonas|t\.?\s*f\.?\s*amazonas)\b", re.I)),
    ("AN", re.compile(r"\b(?:anzo[aá]tegui)\b", re.I)),
    ("AP", re.compile(r"\b(?:edo\.?\s*apure|estado\s+apure|\bapure\b)\b", re.I)),
    ("AR", re.compile(r"\b(?:edo\.?\s*aragua|estado\s+aragua|\baragua\b)\b", re.I)),
    ("BA", re.compile(r"\b(?:edo\.?\s*barinas|estado\s+barinas|\bbarinas\b)\b", re.I)),
    ("BO", re.compile(r"\b(?:edo\.?\s*bol[ií]var|estado\s+bol[ií]var|bol[ií]var\s+state|\bbol[ií]var:)\b", re.I)),
    ("CA", re.compile(r"\b(?:edo\.?\s*carabobo|estado\s+carabobo|\bcarabobo\b)\b", re.I)),
    ("CO", re.compile(r"\b(?:edo\.?\s*cojedes|estado\s+cojedes|\bcojedes\b)\b", re.I)),
    ("DA", re.compile(r"\b(?:delta\s+amacuro|terr\.?\s*(?:fed\.?\s*)?delta\s+amacuro)\b", re.I)),
    ("DE", re.compile(r"\b(?:dependencias\s+federales|los\s+roques)\b", re.I)),
    ("DF", re.compile(r"\b(?:distrito\s+federal|distrito\s+capital|edo\.?\s*vargas|estado\s+vargas|la\s+guaira|prov\.?\s*de\s*caracas)\b", re.I)),
    ("FA", re.compile(r"\b(?:edo\.?\s*falc[oó]n|estado\s+falc[oó]n|\bfalc[oó]n\b)\b", re.I)),
    ("GU", re.compile(r"\b(?:edo\.?\s*gu[aá]rico|estado\s+gu[aá]rico|\bgu[aá]rico\b)\b", re.I)),
    ("LA", re.compile(r"\b(?:edo\.?\s*lara|estado\s+lara|\blara:)\b", re.I)),
    ("ME", re.compile(r"\b(?:edo\.?\s*m[eé]rida|estado\s+m[eé]rida|\bm[eé]rida\s*:)\b", re.I)),
    ("MI", re.compile(r"\b(?:edo\.?\s*miranda|estado\s+miranda|\bmiranda\s*:)\b", re.I)),
    ("MO", re.compile(r"\b(?:edo\.?\s*monagas|estado\s+monagas|\bmonagas\b)\b", re.I)),
    ("NE", re.compile(r"\b(?:nueva\s+esparta|isla\s+de\s+margarita)\b", re.I)),
    ("PO", re.compile(r"\b(?:edo\.?\s*portuguesa|estado\s+portuguesa|\bportuguesa\b)\b", re.I)),
    ("SU", re.compile(r"\b(?:edo\.?\s*sucre|estado\s+sucre|\bsucre\s*:)\b", re.I)),
    ("TA", re.compile(r"\b(?:edo\.?\s*t[aá]chira|estado\s+t[aá]chira|\bt[aá]chira\b)\b", re.I)),
    ("TR", re.compile(r"\b(?:edo\.?\s*trujillo|estado\s+trujillo|\btrujillo\s*:|\btrujillo\b)\b", re.I)),
    ("YA", re.compile(r"\b(?:edo\.?\s*yaracuy|estado\s+yaracuy|\byaracuy\b)\b", re.I)),
    ("ZU", re.compile(r"\b(?:edo\.?\s*zulia|estado\s+zulia|\bzulia\b)\b", re.I)),
]

SP_SIMPLE = {
    "amazonas": "AM", "anzoategui": "AN", "apure": "AP", "aragua": "AR", "barinas": "BA",
    "bolivar": "BO", "carabobo": "CA", "cojedes": "CO", "delta amacuro": "DA",
    "dependencias federales": "DE", "distrito federal": "DF", "distrito capital": "DF",
    "vargas": "DF", "la guaira": "DF", "falcon": "FA", "guarico": "GU", "lara": "LA",
    "merida": "ME", "miranda": "MI", "monagas": "MO", "nueva esparta": "NE",
    "portuguesa": "PO", "sucre": "SU", "tachira": "TA", "trujillo": "TR",
    "yaracuy": "YA", "zulia": "ZU",
}

def state_of_sp(sp_raw):
    s = norm(sp_raw)
    if s in SP_SIMPLE:
        return {SP_SIMPLE[s]}
    out = set()
    for k, v in SP_SIMPLE.items():
        if re.search(rf"\b{re.escape(k)}\b", s):
            out.add(v)
    return out

def states_in_text(txt):
    found = set()
    for code, rx in STATE_PATTERNS:
        if rx.search(txt or ""):
            found.add(code)
    return found

# Audit each hit!
passed = []
rejected = []
rej_reasons = collections.Counter()

for h in valid_hits:
    pw = h["entry"]["powo_id"]
    nm_portal = h["entry"]["nombre_portal"]
    gid = h["gbif_id"]
    o = h["occ"]

    # Rule 5: skip already integrated
    if pw in ALREADY_INTEGRATED or nm_portal.lower() in ALREADY_INTEGRATED_NAMES:
        rej_reasons["ya_integrada"] += 1
        rejected.append({"gbif_id": gid, "especie": nm_portal, "motivo": "ya_integrada"})
        continue

    # Rule 1 & 2: Check CURRENT determination (occurrence.scientificName) AND all identifications in verbatim/identification.txt!
    occ_scn = (o.get("scientificName") or "").strip()
    occ_vid = (o.get("verbatimIdentification") or "").strip()
    occ_type = (o.get("typeStatus") or "").strip()
    occ_yr = parse_year(o.get("dateIdentified", ""))
    id_list = idents_by_gid.get(gid, [])

    # What WCVP accepted species does occurrence.scientificName resolve to?
    occ_accs, occ_entries, occ_auth = resolve_name_in_wcvp(occ_scn)
    # Also resolve raw_name (the matched name)
    raw_accs, raw_entries, raw_auth = resolve_name_in_wcvp(h["raw_name"])
    wcvp_syn_auth = h["entry"]["taxon_authors"]

    reasons = []

    # Check A: Author mismatch on the matched name itself!
    if raw_auth:
        comp = authors_compatible(raw_auth, wcvp_syn_auth)
        if comp is False:
            reasons.append(f"autor_distinto: ejemplar '{h['raw_name']}' vs WCVP '{h['entry']['taxon_name']} {wcvp_syn_auth}'")
    else:
        # No author on raw_name: check if core is homonym in WCVP (points to >1 accepted species)
        core_l = h["entry"]["taxon_name"].lower()
        all_accs_for_core = {e["accepted_name"] for e in wcvp_by_core.get(core_l, []) if e["accepted_name"]}
        if len(all_accs_for_core) > 1:
            reasons.append(f"homonimo_sin_autor: '{core_l}' puede ser {sorted(all_accs_for_core)}")

    # Check B: Does the CURRENT determination (occurrence.scientificName) belong to a DIFFERENT accepted species in WCVP?
    # (Remember: manda la última determinación!)
    if occ_scn:
        if occ_accs and nm_portal not in occ_accs:
            reasons.append(f"determinacion_posterior_otra_especie: occurrence.scientificName='{occ_scn}' -> WCVP {occ_accs} != '{nm_portal}'")
        elif not occ_accs:
            # Check if occ_scn is a different genus/species than raw_name (e.g., occurrence was re-determined to another taxon!)
            c_occ, _ = extract_core_and_author(occ_scn)
            c_raw, _ = extract_core_and_author(h["raw_name"])
            if c_occ and c_raw and c_occ != c_raw and c_occ != nm_portal.lower():
                reasons.append(f"determinacion_posterior_distinta: occurrence.scientificName='{occ_scn}' != '{h['raw_name']}'")

    # Check C: Is there a LATER determination in verbatim/identification.txt to another accepted species?
    if id_list:
        dated = []
        for idr in id_list:
            nm_i = idr["scientificName"] or idr["verbatimIdentification"]
            if not nm_i: continue
            accs_i, _, _ = resolve_name_in_wcvp(nm_i)
            yr_i = parse_year(idr["dateIdentified"])
            dated.append((yr_i, nm_i, accs_i, idr["identifiedBy"], idr["typeStatus"]))
        # Check if any identification is strictly newer than the hit and points to another species
        hit_yrs = [yr for yr, nm_i, accs_i, _, _ in dated if nm_portal in accs_i]
        max_hit_yr = max(hit_yrs) if hit_yrs else 0
        for yr_i, nm_i, accs_i, by_i, ts_i in dated:
            if accs_i and nm_portal not in accs_i:
                if yr_i > max_hit_yr and yr_i > 0:
                    reasons.append(f"det_posterior_en_identification: {yr_i} '{nm_i}' ({by_i}) -> {accs_i}")
                # Check D: Type of another accepted species!
                if ts_i and any(k in ts_i.lower() for k in ("holo", "iso", "para", "syn", "lecto", "neo", "type")):
                    reasons.append(f"tipo_de_otra_especie_en_ident: {ts_i} de '{nm_i}' -> {accs_i}")

    # Check D2: Type of another accepted species in occurrence.typeStatus!
    if occ_type and any(k in occ_type.lower() for k in ("holo", "iso", "para", "syn", "lecto", "neo", "type")):
        # Verify whether occurrence.scientificName or verbatimIdentification resolves to another species
        if occ_accs and nm_portal not in occ_accs:
            reasons.append(f"tipo_de_otra_especie: {occ_type} de '{occ_scn}' -> {occ_accs}")
        # Also check if the specimen's typeStatus text itself names another species (e.g. "ISOTYPE of Solanum nuricum")
        m_of = re.search(r"\bof\s+([A-Z][a-z\-]+\s+[a-z\-]+)", occ_type)
        if m_of:
            t_accs, _, _ = resolve_name_in_wcvp(m_of.group(1))
            if t_accs and nm_portal not in t_accs:
                reasons.append(f"tipo_de_otra_especie_texto: '{occ_type}' -> {t_accs}")

    # Check E: Also check if raw_name came ONLY from ident.* and occurrence.scientificName has a DIFFERENT author or species!
    if h["source_field"].startswith("ident.") and occ_scn:
        c_occ, a_occ = extract_core_and_author(occ_scn)
        c_raw, _ = extract_core_and_author(h["raw_name"])
        if c_occ != c_raw and nm_portal not in occ_accs:
            reasons.append(f"solo_en_ident_antigua: vigente es '{occ_scn}'")

    # Check F: State vs full locality contradiction check (does NOT reject specimen, flags it for nivel=pais & doubt!)
    sp_raw = (o.get("stateProvince") or "").strip()
    loc_full = " | ".join(filter(None, [o.get("locality", ""), o.get("verbatimLocality", ""), o.get("county", ""), o.get("municipality", "")]))
    st_in_sp = state_of_sp(sp_raw)
    st_in_loc = states_in_text(loc_full)
    ic = (o.get("institutionCode") or "").strip().upper()
    contradiccion = ""
    if st_in_sp and st_in_loc and not (st_in_sp & st_in_loc):
        contradiccion = f"Contradicción estado vs localidad: stateProvince='{sp_raw}' ({sorted(st_in_sp)}) vs localidad menciona {sorted(st_in_loc)}"
    elif ic == "CJBG" and "BO" in st_in_sp and "BO" not in st_in_loc:
        contradiccion = f"Posible relleno de Ginebra (CJBG): stateProvince='{sp_raw}' no confirmado por localidad '{loc_full[:80]}'"

    if reasons:
        for rr in reasons:
            rej_reasons[rr.split(":")[0]] += 1
        rejected.append({
            "gbif_id": gid,
            "especie": nm_portal,
            "powo_id": pw,
            "raw_name": h["raw_name"],
            "occ_scn": occ_scn,
            "occ_type": occ_type,
            "motivos": reasons,
        })
    else:
        h2 = dict(h)
        h2["contradiccion_estado"] = contradiccion
        h2["st_in_loc"] = sorted(st_in_loc)
        h2["occ_accs"] = occ_accs
        h2["id_count"] = len(id_list)
        passed.append(h2)

print(f"Total analizados: {len(valid_hits)} -> Pasan filtro estricto: {len(passed)} | Rechazados: {len(rejected)}")
print("Motivos de rechazo:", dict(rej_reasons))
p_spp = collections.Counter((h["entry"]["powo_id"], h["entry"]["nombre_portal"], h["entry"]["endemica"]) for h in passed)
print(f"Especies que sobreviven: {len(p_spp)} (endémicas: {sum(1 for k in p_spp if k[2])})")
for (pw, nm, end), cnt in sorted(p_spp.items(), key=lambda x: (0 if x[0][2] else 1, -x[1], x[0][1])):
    print(f"  {'[END]' if end else '[NAT]'} {nm} ({pw}): {cnt} ej.")

print("\nContradicciones estado-localidad detectadas en los que pasan:")
for h in passed:
    if h["contradiccion_estado"]:
        print(f"  {h['gbif_id']} | {h['entry']['nombre_portal']} | {h['contradiccion_estado']}")

with open(os.path.join(CACHE, "auditoria_estricta_1b.json"), "w", encoding="utf-8") as f:
    json.dump({"passed": passed, "rejected": rejected, "rej_reasons": dict(rej_reasons)}, f, ensure_ascii=False, indent=1)
print("Saved auditoria_estricta_1b.json")
