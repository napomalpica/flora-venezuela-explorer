"""
08_corregir_lote1.py
1. Separa las 28 candidatas presentes en data-curacion/gbif_excluidas_filtro_biogeo.csv
   hacia 1_candidatas/excluidas_a_revisar.csv.
2. Busca las 100 candidatas (72 activas + 28 excluidas), junto con todos sus sinonimos,
   basonimos y variedades/subespecies de WCVP, en:
     - data-fuentes/regionales/compilado/*.json (todos los compilados sin unir)
     - data-curacion/protologos_ubicacion.csv
     - data-curacion/infraespecificos_obras_regionales.csv
     - CLAUDE.md, invasoras_v2/altas.csv, listo_para_integrar/candidatas_nuevas.csv
3. Para las 72 candidatas activas, identifica cual es el mejor ejemplar de cada una en
   candidatas_occ_all.json con portal abierto o imagen abierta (para leer al menos 1
   ficha/foto fuera de GBIF por candidata) y guarda la cola en cache/lote1_72_fetch_queue.json.
"""
import collections
import csv
import glob
import io
import json
import os
import re
import unicodedata
import zipfile

BASE = r"C:\proyectos\portal_web_flora_venezuela"
OUT = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "1_candidatas")
CACHE = os.path.join(OUT, "cache")

def norm_name(s):
    s = re.sub(r"\s+", " ", (s or "").strip())
    # remove authors if any after binomial/trinomial? For exact lookup keep lower stripped
    return s.lower()

def strip_author(s):
    """Extract genus + species (+ subsp./var./f. + infraepithet) from a printed name with authors."""
    s = re.sub(r"\s+", " ", (s or "").strip())
    if not s:
        return ""
    toks = s.split()
    if len(toks) < 2:
        return s.lower()
    # Check for infraspecific rank
    m = re.match(r"^([A-Z][a-z\-]+)\s+([a-z\-]+)\b.*?\b(subsp\.|ssp\.|var\.|f\.|forma)\s+([a-z\-]+)\b", s)
    if m:
        rk = "subsp." if m.group(3) in ("subsp.", "ssp.") else ("var." if m.group(3) == "var." else "f.")
        return f"{m.group(1)} {m.group(2)} {rk} {m.group(4)}".lower()
    m2 = re.match(r"^([A-Z][a-z\-]+)\s+(?:[×x]\s+)?([a-z\-]+)\b", s)
    if m2:
        return f"{m2.group(1)} {m2.group(2)}".lower()
    return f"{toks[0]} {toks[1]}".lower()

# 1. Load gbif_excluidas_filtro_biogeo.csv
excl_powo = {}
excl_name = {}
with open(os.path.join(BASE, "data-curacion", "gbif_excluidas_filtro_biogeo.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        pid = (r.get("powo_id") or "").strip()
        nm = (r.get("nombre_aceptado_powo") or "").strip().lower()
        mot = (r.get("motivo_exclusion") or "Fuera de Sudamérica/Caribe (WCVP)").strip()
        area = (r.get("area_geografica_wcvp") or "").strip()
        info = f"{mot}: {area}" if area else mot
        if pid:
            excl_powo[pid] = info
        if nm:
            excl_name[nm] = info

with open(os.path.join(CACHE, "top100_selected.json"), encoding="utf-8") as f:
    sel = json.load(f)
with open(os.path.join(CACHE, "candidatas_occ_all.json"), encoding="utf-8") as f:
    occ_data = json.load(f)
with open(os.path.join(CACHE, "open_portals_100.json"), encoding="utf-8") as f:
    pcache = json.load(f)

top100 = sel["top100"]
target_pids = {c["plant_name_id"]: c["powo_id"] for c in top100}
powo_to_cand = {c["powo_id"]: c for c in top100}

# Partition into 72 active vs 28 excluded
active_cands = []
excl_cands = []
for c in top100:
    pid = c["powo_id"]
    nm = c["nombre_wcvp"].lower()
    if pid in excl_powo or nm in excl_name:
        c["motivo_filtro_biogeo"] = excl_powo.get(pid) or excl_name.get(nm)
        excl_cands.append(c)
    else:
        active_cands.append(c)

print(f"Total lote 1: {len(top100)} -> Activas: {len(active_cands)} | Excluidas filtro biogeo: {len(excl_cands)}")

# 2. Gather ALL WCVP synonyms, basionyms, and infraspecifics for all 100 candidates
syn_to_powos = collections.defaultdict(set)
powo_syns = collections.defaultdict(set)
for c in top100:
    p = c["powo_id"]
    nm = c["nombre_wcvp"].lower()
    syn_to_powos[nm].add(p)
    powo_syns[p].add(nm)

wcvp_zip = os.path.join(BASE, "data-wcvp", "wcvp (3).zip")
with zipfile.ZipFile(wcvp_zip) as zf:
    with zf.open("wcvp_names.csv") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        rd = csv.DictReader(t, delimiter="|")
        for r in rd:
            acc = (r.get("accepted_plant_name_id") or "").strip()
            pid_i = (r.get("plant_name_id") or "").strip()
            if acc in target_pids or pid_i in target_pids:
                powo = target_pids.get(acc) or target_pids.get(pid_i)
                tn = (r.get("taxon_name") or "").strip().lower()
                if tn:
                    syn_to_powos[tn].add(powo)
                    powo_syns[powo].add(tn)

print(f"Total nombres/sinónimos/variedades WCVP indexados para las 100 candidatas: {len(syn_to_powos)}")

# 3. Search publications across all project works
pubs_by_powo = collections.defaultdict(list)
seen_pub_key = set()

def add_pub(powo, cite_str):
    k = (powo, cite_str[:70])
    if k not in seen_pub_key:
        seen_pub_key.add(k)
        pubs_by_powo[powo].append(cite_str)

# 3a. data-fuentes/regionales/compilado/*.json
comp_dir = os.path.join(BASE, "data-fuentes", "regionales", "compilado")
for jf in sorted(glob.glob(os.path.join(comp_dir, "*.json"))):
    if os.path.basename(jf) == "regionales_index.json":
        continue
    try:
        with open(jf, encoding="utf-8") as f:
            d = json.load(f)
    except Exception:
        continue
    meta = d.get("meta") or {}
    obra_id = meta.get("id_obra") or os.path.splitext(os.path.basename(jf))[0]
    autores = meta.get("autores") or obra_id
    anio = meta.get("anio") or ""
    obra_short = f"{autores} ({anio})" if anio else autores

    for sp in d.get("species", []):
        sp_powo = (sp.get("powoId") or "").strip()
        sp_name = (sp.get("name") or "").strip().lower()
        origs = sp.get("origNames") or []
        matched_powos = set()
        if sp_powo in powo_to_cand:
            matched_powos.add(sp_powo)
        if sp_name in syn_to_powos:
            matched_powos |= syn_to_powos[sp_name]
        for on in origs:
            on_clean = strip_author(on)
            if on_clean in syn_to_powos:
                matched_powos |= syn_to_powos[on_clean]
        for mp in matched_powos:
            orig_s = origs[0] if origs else sp.get("name", "")
            nota_sp = (sp.get("notas") or "").split("·")[0].strip()
            pag_m = re.search(r"p\.\s*\d+", nota_sp)
            pag = f", {pag_m.group(0)}" if pag_m else ""
            add_pub(mp, f"{obra_short}{pag} [como '{orig_s}']")

    # Also check unmatched / sin_match if present in JSON
    for k_un in ("unmatched", "sin_match", "no_encontradas"):
        for item in d.get(k_un, []) or []:
            nm_u = item if isinstance(item, str) else (item.get("name") or item.get("origName") or "")
            on_clean = strip_author(nm_u)
            if on_clean in syn_to_powos:
                for mp in syn_to_powos[on_clean]:
                    add_pub(mp, f"{obra_short} [sin unir: '{nm_u}']")

# 3b. data-curacion/infraespecificos_obras_regionales.csv
infra_p = os.path.join(BASE, "data-curacion", "infraespecificos_obras_regionales.csv")
if os.path.exists(infra_p):
    with open(infra_p, encoding="utf-8-sig") as f:
        for r in csv.DictReader(l for l in f if not l.startswith("#")):
            ew = (r.get("especie_wcvp") or "").strip().lower()
            ni = (r.get("nombre_impreso") or "").strip()
            obra = (r.get("id_obra") or "").strip()
            matched = set()
            if ew in syn_to_powos:
                matched |= syn_to_powos[ew]
            if strip_author(ni) in syn_to_powos:
                matched |= syn_to_powos[strip_author(ni)]
            for mp in matched:
                add_pub(mp, f"infraespecificos_obras_regionales ({obra}: '{ni}')")

# 3c. data-curacion/protologos_ubicacion.csv
proto_p = os.path.join(BASE, "data-curacion", "protologos_ubicacion.csv")
if os.path.exists(proto_p):
    with open(proto_p, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            pid = (r.get("powo_id") or "").strip()
            nm = (r.get("nombre_aceptado") or "").strip().lower()
            matched = set()
            if pid in powo_to_cand:
                matched.add(pid)
            if nm in syn_to_powos:
                matched |= syn_to_powos[nm]
            for mp in matched:
                cita = (r.get("cita") or "").strip()
                pag = (r.get("pagina") or "").strip()
                add_pub(mp, f"Protólogo: {cita[:95]}" + (f" (p. {pag})" if pag else ""))

# 3d. CLAUDE.md
claude_txt = open(os.path.join(BASE, "CLAUDE.md"), encoding="utf-8").read()
for c in top100:
    if c["nombre_wcvp"] in claude_txt:
        add_pub(c["powo_id"], "Mencionada en CLAUDE.md")

n_act_pub = sum(1 for c in active_cands if pubs_by_powo.get(c["powo_id"]))
n_exc_pub = sum(1 for c in excl_cands if pubs_by_powo.get(c["powo_id"]))
print(f"Candidatas con publicacion_que_la_cita encontrada: activas={n_act_pub}/{len(active_cands)}, excluidas={n_exc_pub}/{len(excl_cands)}")
for c in active_cands:
    ps = pubs_by_powo.get(c["powo_id"], [])
    if ps:
        print(f"  PUB ACTIVA: {c['nombre_wcvp']} ({c['powo_id']}) -> {len(ps)} citas: {ps[0][:90]}")

# 4. Build fetch queue for the 72 active candidates so EVERY active candidate tries to get >=1 open museum ficha or open image URL
def classify_open_ficha(r):
    ref = (r.get("references") or "").strip()
    oid = (r.get("occurrenceID") or "").strip()
    bc = (r.get("catalogNumber") or "").strip()
    ic = (r.get("institutionCode") or "").strip().upper()
    cc = (r.get("collectionCode") or "").strip().upper()
    for s in (ref, oid):
        sl = s.lower()
        if any(b in sl for b in ("specimens.kew.org", "sweetgum.nybg.org", "reflora.jbrj.gov.br", "geneve.ch", "gbif.ch")):
            return None, None
        if "coldb.mnhn.fr/catalognumber/mnhn/p/" in sl:
            b = s.rstrip("/").split("/")[-1].lower()
            return f"https://science.mnhn.fr/institution/mnhn/collection/p/item/{b}", "MNHN (P)"
        if "data.biodiversitydata.nl/naturalis/specimen/" in sl:
            b = s.rstrip("/").split("/")[-1]
            return f"https://api.biodiversitydata.nl/v2/specimen/findByUnitID/{b}", "Naturalis"
        if "data.huh.harvard.edu/" in sl and bc:
            bc_num = bc.replace("barcode-", "").strip()
            return f"https://kiki.huh.harvard.edu/databases/specimen_search.php?mode=details&barcode={bc_num}", "Harvard"
        if "jacq.org/" in sl or "herbarium.bgbm.org/" in sl:
            return s, "JACQ/B"
        if any(d in sl for d in ("midatlanticherbaria.org", "midwestherbaria.org", "cch2.org", "bellatlas.umn.edu", "specieslink.net", "biocase.snsb.info", "swbiodiversity.org", "sernecportal.org", "pteridoportal.org", "bryophyteportal.org", "torcherbaria.org", "neherbaria.org")):
            return s, "Symbiota/Other"
    if ic in ("AMES", "GH", "A", "FH", "ECON") and bc:
        bc_num = bc.replace("barcode-", "").strip()
        if bc_num.isdigit():
            return f"https://kiki.huh.harvard.edu/databases/specimen_search.php?mode=details&barcode={bc_num}", "Harvard"
    if (ic == "MNHN" or cc == "P") and bc.upper().startswith("P0"):
        return f"https://science.mnhn.fr/institution/mnhn/collection/p/item/{bc.lower()}", "MNHN (P)"
    if ic == "BOTANY" and bc.startswith(("L.", "U.", "WAG.")):
        return f"https://api.biodiversitydata.nl/v2/specimen/findByUnitID/{bc}", "Naturalis"
    return None, None

def is_open_confirmed(gid):
    ent = pcache.get(gid)
    if not ent: return False
    res = ent.get("result") or {}
    if res.get("status") != 200: return False
    txt = res.get("text") or res.get("json") or ""
    return len(txt) >= 150 and "404 not found" not in txt.lower() and "page not found" not in txt.lower()

occ_by_pid = occ_data["occ"]
media_map = occ_data["media"]
selected_specs = sel["selected_specs"]

fetch_queue = []
already_open_sp = 0
need_fetch_sp = 0
only_img_or_closed_sp = []

for c in active_cands:
    powo = c["powo_id"]
    pid = c["plant_name_id"]
    sel_recs = selected_specs.get(powo, [])
    if any(is_open_confirmed(r["gbifID"]) for r in sel_recs):
        already_open_sp += 1
        continue
    # Check ALL occurrences of this species for an open museum ficha first
    all_recs = occ_by_pid.get(pid, [])
    found_open = []
    found_img = []
    for r in sel_recs + all_recs:
        gid = r["gbifID"]
        u, grp = classify_open_ficha(r)
        if u:
            found_open.append((gid, u, grp, r))
        img = media_map.get(gid, "")
        if img and not any(b in img.lower() for b in ("kew.org", "nybg.org", "jbrj.gov.br", "geneve.ch", "gbif.ch")):
            found_img.append((gid, img, r))
    if found_open:
        need_fetch_sp += 1
        # queue up to 2 candidates for this species in case 1st fails
        seen_g = set()
        for gid, u, grp, r in found_open:
            if gid not in seen_g:
                seen_g.add(gid)
                fetch_queue.append({"powo_id": powo, "especie": c["nombre_wcvp"], "gbif_id": gid, "url": u, "grupo": grp})
                if len(seen_g) >= 2:
                    break
    else:
        only_img_or_closed_sp.append({
            "powo_id": powo,
            "especie": c["nombre_wcvp"],
            "n_open_img": len(found_img),
            "sample_img": found_img[0][1] if found_img else "",
            "sample_gid": found_img[0][0] if found_img else (sel_recs[0]["gbifID"] if sel_recs else ""),
            "insts": sorted({(r.get("institutionCode") or r.get("collectionCode") or "") for r in sel_recs}),
        })

print(f"\nCobertura de fichas abiertas en las {len(active_cands)} activas:")
print(f"  Ya tienen ficha_museo HTTP 200: {already_open_sp}")
print(f"  En cola para consultar ficha abierta adicional: {need_fetch_sp} especies ({len(fetch_queue)} URLs)")
print(f"  Sin ficha HTTP abierta (solo imagen US/MO/BR o portales bloqueados/IVIC): {len(only_img_or_closed_sp)}")
for x in only_img_or_closed_sp[:15]:
    print(f"    {x['especie']} ({x['powo_id']}): insts={x['insts']}, n_open_img={x['n_open_img']}, img={x['sample_img'][:70]}")

with open(os.path.join(CACHE, "lote1_corr_prep.json"), "w", encoding="utf-8") as f:
    json.dump({
        "active_cands": active_cands,
        "excl_cands": excl_cands,
        "pubs_by_powo": dict(pubs_by_powo),
        "fetch_queue": fetch_queue,
        "only_img_or_closed_sp": only_img_or_closed_sp,
    }, f, ensure_ascii=False, indent=1)
print("Saved lote1_corr_prep.json")
