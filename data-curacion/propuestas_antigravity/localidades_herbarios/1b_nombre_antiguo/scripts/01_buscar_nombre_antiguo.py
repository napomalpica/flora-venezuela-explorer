"""
01_buscar_nombre_antiguo.py (Fase 1b: 1b_nombre_antiguo/)
Busca ejemplares escondidos bajo un nombre antiguo (sinónimo, basónimo, variedad o subespecie
WCVP) que GBIF asigna a una especie distinta de la aceptada por WCVP/portal.
Alcance: Prioridad 1 de especies_objetivo.csv (1.244 especies sin estado: 174 endémicas primero,
luego 1.070 resto de prioridad 1).
1. Reúne todos los sinónimos, basónimos y taxones infraespecíficos de WCVP para esas 1.244 especies.
2. Escanea gbif_venezuela_completa.zip (occurrence.txt, verbatim.txt e identification.txt) buscando
   coincidencias exactas por nombre (+ verificación de autor cuando exista, marcando homónimos sin autor
   para dudas). NO cruza por la columna 'species' de GBIF; al contrario, se queda con los registros
   donde GBIF asigna otra especie (species != nombre_portal).
3. Detecta también candidatas para endemismo_a_revisar.csv: endémicas de prioridad 1 cuyo único
   respaldo es WCVP y cuyo basónimo aparece en el Nuevo Catálogo 2008 bajo una especie no endémica.
Guarda todo en 1b_nombre_antiguo/cache/fase1b_raw.json.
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
os.makedirs(CACHE, exist_ok=True)

def norm_auth(s):
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z]+", " ", t).split())

def extract_taxon_core(s):
    """Extract canonical binomial or trinomial (with subsp./var./f.) without authors."""
    s = re.sub(r"\s+", " ", (s or "").strip())
    if not s:
        return ""
    m = re.match(r"^([A-Z][a-z\-]+)\s+(?:[×x]\s+)?([a-z\-]+)\b.*?\b(subsp\.|ssp\.|var\.|f\.|forma)\s+([a-z\-]+)\b", s)
    if m:
        rk = "subsp." if m.group(3) in ("subsp.", "ssp.") else ("var." if m.group(3) == "var." else "f.")
        return f"{m.group(1)} {m.group(2)} {rk} {m.group(4)}".lower()
    m2 = re.match(r"^([A-Z][a-z\-]+)\s+(?:[×x]\s+)?([a-z\-]+)\b", s)
    if m2:
        return f"{m2.group(1)} {m2.group(2)}".lower()
    return ""

# 1. Load Prioridad 1 from especies_objetivo.csv (174 endémicas + 1070 no endémicas = 1244)
p1_rows = []
with open(os.path.join(LH, "especies_objetivo.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        if r["prioridad"].strip() == "1":
            p1_rows.append(r)

# Sort endemics first
p1_rows.sort(key=lambda r: (0 if r["estatus"].strip() == "Endémica de Venezuela" else 1, r["nombre"]))
p1_by_powo = {r["powo_id"].strip(): r for r in p1_rows}
print(f"Prioridad 1 cargadas: {len(p1_rows)} (endémicas: {sum(1 for r in p1_rows if r['estatus'].strip() == 'Endémica de Venezuela')})", flush=True)

# 2. Scan wcvp_names.csv to map powo_id -> plant_name_id, basionym_plant_name_id, and ALL synonyms/infraspecifics
wcvp_zip = os.path.join(BASE, "data-wcvp", "wcvp (3).zip")
p1_pnid_to_powo = {}
p1_basonym_id = {}
all_wcvp_by_pnid = {}
syn_map = collections.defaultdict(list)  # taxon_core_lower -> list of {powo_id, nombre_portal, taxon_name, taxon_authors, is_basionym, is_homonym_in_wcvp}
name_counts_wcvp = collections.Counter()

# First pass on wcvp_names.csv: find plant_name_id for p1_by_powo + count homonyms globally
with zipfile.ZipFile(wcvp_zip) as zf:
    with zf.open("wcvp_names.csv") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        rd = csv.DictReader(t, delimiter="|")
        for r in rd:
            tn = (r.get("taxon_name") or "").strip().lower()
            if tn:
                name_counts_wcvp[tn] += 1
            powo = (r.get("powo_id") or r.get("ipni_id") or "").strip()
            pnid = (r.get("plant_name_id") or "").strip()
            if powo in p1_by_powo:
                p1_pnid_to_powo[pnid] = powo
                bid = (r.get("basionym_plant_name_id") or "").strip()
                if bid:
                    p1_basonym_id[powo] = bid
                all_wcvp_by_pnid[pnid] = {
                    "taxon_name": r.get("taxon_name", ""),
                    "taxon_authors": r.get("taxon_authors", ""),
                    "taxon_rank": r.get("taxon_rank", ""),
                    "basionym_plant_name_id": bid,
                }

needed_bids = set(p1_basonym_id.values())
basonym_info = {}  # powo_id -> {basonimo, autor}

# Second pass on wcvp_names.csv: collect ALL synonyms, basionyms, infraspecifics whose accepted_plant_name_id is in p1_pnid_to_powo
with zipfile.ZipFile(wcvp_zip) as zf:
    with zf.open("wcvp_names.csv") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        rd = csv.DictReader(t, delimiter="|")
        for r in rd:
            pnid = (r.get("plant_name_id") or "").strip()
            acc = (r.get("accepted_plant_name_id") or "").strip()
            tn = (r.get("taxon_name") or "").strip()
            auth = (r.get("taxon_authors") or "").strip()
            if pnid in needed_bids:
                for pw, bid in p1_basonym_id.items():
                    if bid == pnid:
                        basonym_info[pw] = {"basonimo": tn, "autor": auth, "rank": r.get("taxon_rank", "")}
            if acc in p1_pnid_to_powo or pnid in p1_pnid_to_powo:
                pw = p1_pnid_to_powo.get(acc) or p1_pnid_to_powo.get(pnid)
                core = tn.lower()
                if core:
                    syn_map[core].append({
                        "powo_id": pw,
                        "nombre_portal": p1_by_powo[pw]["nombre"],
                        "endemica": (p1_by_powo[pw]["estatus"].strip() == "Endémica de Venezuela"),
                        "taxon_name": tn,
                        "taxon_authors": auth,
                        "is_basionym": (pnid == p1_basonym_id.get(pw)),
                        "is_homonym_wcvp": (name_counts_wcvp[core] > 1),
                    })

print(f"Sinónimos/basónimos/variedades WCVP indexados para Prioridad 1: {len(syn_map)} nombres únicos", flush=True)

# 3. Scan gbif_venezuela_completa.zip (occurrence.txt, verbatim.txt, identification.txt)
gbif_zip = os.path.join(BASE, "data-fuentes", "gbif_venezuela_completa.zip")
hits_gids = collections.defaultdict(list)  # gbifID -> list of (source_table, raw_name, matched_syn_entry)

with zipfile.ZipFile(gbif_zip) as zf:
    # 3a. occurrence.txt
    with zf.open("occurrence.txt") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        hdr = t.readline().rstrip("\r\n").split("\t")
        idx_gid = hdr.index("gbifID")
        idx_scn = hdr.index("scientificName")
        idx_vid = hdr.index("verbatimIdentification") if "verbatimIdentification" in hdr else -1
        idx_sp = hdr.index("species") if "species" in hdr else -1
        for line in t:
            parts = line.rstrip("\r\n").split("\t")
            if len(parts) <= idx_scn:
                continue
            gid = parts[idx_gid].strip()
            sp_gbif = parts[idx_sp].strip() if (idx_sp >= 0 and idx_sp < len(parts)) else ""
            for col_name, idx_c in (("occurrence.scientificName", idx_scn), ("occurrence.verbatimIdentification", idx_vid)):
                if idx_c < 0 or idx_c >= len(parts):
                    continue
                val = parts[idx_c].strip()
                if not val:
                    continue
                core = extract_taxon_core(val)
                if core in syn_map:
                    for entry in syn_map[core]:
                        # Keep ONLY if GBIF assigned it to a DIFFERENT species (or blank species)!
                        if sp_gbif.lower() != entry["nombre_portal"].lower():
                            hits_gids[gid].append((col_name, val, sp_gbif, entry))

    # 3b. verbatim.txt (if present)
    names_in_zip = set(zf.namelist())
    if "verbatim.txt" in names_in_zip:
        with zf.open("verbatim.txt") as raw:
            t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
            hdr = t.readline().rstrip("\r\n").split("\t")
            idx_gid = hdr.index("gbifID")
            vcols = [c for c in ("scientificName", "verbatimIdentification") if c in hdr]
            vidxs = [(c, hdr.index(c)) for c in vcols]
            for line in t:
                parts = line.rstrip("\r\n").split("\t")
                gid = parts[idx_gid].strip()
                for cn, ic in vidxs:
                    if ic < len(parts) and parts[ic].strip():
                        val = parts[ic].strip()
                        core = extract_taxon_core(val)
                        if core in syn_map:
                            for entry in syn_map[core]:
                                hits_gids[gid].append((f"verbatim.{cn}", val, "", entry))

    # 3c. identification.txt (if present)
    for id_fn in ("identification.txt", "verbatim/identification.txt"):
        if id_fn in names_in_zip:
            with zf.open(id_fn) as raw:
                t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
                hdr_raw = t.readline().rstrip("\r\n").split("\t")
                hdr_low = [h.strip("`").lower() for h in hdr_raw]
                if "gbifid" not in hdr_low:
                    continue
                idx_gid = hdr_low.index("gbifid")
                iidxs = [(c, hdr_low.index(c)) for c in ("scientificname", "verbatimidentification") if c in hdr_low]
                for line in t:
                    parts = line.rstrip("\r\n").split("\t")
                    if idx_gid >= len(parts):
                        continue
                    gid = parts[idx_gid].strip()
                    for cn, ic in iidxs:
                        if ic < len(parts) and parts[ic].strip():
                            val = parts[ic].strip()
                            core = extract_taxon_core(val)
                            if core in syn_map:
                                for entry in syn_map[core]:
                                    hits_gids[gid].append((f"ident.{cn}", val, "", entry))

print(f"Candidatos brutos encontrados en gbif_venezuela_completa.zip: {len(hits_gids)} gbifIDs", flush=True)

# 4. Pull full occurrence rows + multimedia for all hits_gids
occ_full = {}
media_full = {}
want_gids = set(hits_gids.keys())
if want_gids:
    with zipfile.ZipFile(gbif_zip) as zf:
        with zf.open("occurrence.txt") as raw:
            t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
            hdr = t.readline().rstrip("\r\n").split("\t")
            KEEP = [
                "gbifID", "institutionCode", "collectionCode", "catalogNumber", "basisOfRecord",
                "scientificName", "species", "verbatimIdentification", "identificationQualifier",
                "recordedBy", "recordNumber", "eventDate", "year", "stateProvince", "county",
                "municipality", "locality", "verbatimLocality", "habitat", "occurrenceRemarks",
                "minimumElevationInMeters", "maximumElevationInMeters", "verbatimElevation",
                "decimalLatitude", "decimalLongitude", "coordinateUncertaintyInMeters",
                "establishmentMeans", "typeStatus", "identifiedBy", "dateIdentified",
                "references", "occurrenceID",
            ]
            kidxs = [(k, hdr.index(k)) for k in KEEP if k in hdr]
            i_gid = hdr.index("gbifID")
            for line in t:
                gid = line.split("\t", 1)[0].strip()
                if gid in want_gids:
                    parts = line.rstrip("\r\n").split("\t")
                    occ_full[gid] = {k: (parts[i].strip() if i < len(parts) else "") for k, i in kidxs}
        if "multimedia.txt" in zf.namelist():
            with zf.open("multimedia.txt") as raw:
                t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
                hdr = t.readline().rstrip("\r\n").split("\t")
                i_gid = hdr.index("gbifID")
                i_id = hdr.index("identifier")
                for line in t:
                    gid = line.split("\t", 1)[0].strip()
                    if gid in want_gids and gid not in media_full:
                        parts = line.rstrip("\r\n").split("\t")
                        if i_id < len(parts) and parts[i_id].strip().startswith("http"):
                            media_full[gid] = parts[i_id].strip()

# Filter hits cleanly: keep ONLY where occurrence.species != entry.nombre_portal (true hidden-under-other-name!)
# and check author compatibility if homonym in WCVP
valid_hits = []
homonym_doubts = []
for gid, mlist in hits_gids.items():
    o = occ_full.get(gid)
    if not o:
        continue
    sp_gbif = o.get("species", "").strip()
    # Deduplicate per (gid, powo_id)
    seen_p = set()
    for src, raw_val, _, entry in mlist:
        pw = entry["powo_id"]
        if pw in seen_p:
            continue
        if sp_gbif.lower() == entry["nombre_portal"].lower():
            continue  # GBIF already mapped it to the portal species!
        # Skip sp./cf./aff.
        if re.search(r"\b(sp\.|cf\.|aff\.)\b", raw_val, re.I) or re.search(r"\b(sp\.|cf\.|aff\.)\b", o.get("identificationQualifier", ""), re.I):
            continue
        seen_p.add(pw)
        # Check author if homonym in WCVP
        auth_ok = True
        auth_note = ""
        if entry["is_homonym_wcvp"]:
            a_wcvp = norm_auth(entry["taxon_authors"])
            a_raw = norm_auth(raw_val.replace(entry["taxon_name"], "", 1))
            # Check if last token (author surname) matches
            w_toks = [x for x in a_wcvp.split() if len(x) >= 3]
            if not a_raw:
                auth_ok = False
                auth_note = f"Homónimo en WCVP ({entry['taxon_name']} {entry['taxon_authors']}) sin autor en GBIF"
            elif w_toks and not any(wt in a_raw for wt in w_toks):
                auth_ok = False
                auth_note = f"Autor distinto en homónimo WCVP: '{raw_val}' vs '{entry['taxon_authors']}'"
        rec = {
            "gbif_id": gid,
            "source_field": src,
            "raw_name": raw_val,
            "gbif_species": sp_gbif,
            "entry": entry,
            "occ": o,
            "img_url": media_full.get(gid, ""),
            "auth_note": auth_note,
        }
        if auth_ok:
            valid_hits.append(rec)
        else:
            homonym_doubts.append(rec)

print(f"Hits válidos escondidos bajo otra especie GBIF: {len(valid_hits)} ejemplares (dudas por homónimo: {len(homonym_doubts)})")
sp_hits = collections.Counter((h["entry"]["powo_id"], h["entry"]["nombre_portal"], h["entry"]["endemica"]) for h in valid_hits)
print(f"  Especies únicas recuperadas: {len(sp_hits)} (endémicas: {sum(1 for k in sp_hits if k[2])})")
for (pw, nm, end), cnt in sp_hits.most_common(25):
    print(f"    {'[END]' if end else '[NAT]'} {nm} ({pw}): {cnt} ej.")

# 5. Endemismo a revisar: endémicas de Prioridad 1 cuyo único respaldo es WCVP (nivel_respaldo == 1)
#    y cuyo basónimo (o nombre) aparece en catalogo_2008_estatus.csv / catalogo_2008_autores.csv / catalogo_2008_nombres_cuestionados.csv
cat_est = {}
with open(os.path.join(BASE, "data-curacion", "catalogo_2008_estatus.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(l for l in f if not l.startswith("#")):
        cat_est[r["nombre"].strip().lower()] = r

cat_end = set()
with open(os.path.join(BASE, "data-curacion", "catalogo_2008_endemicas.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(l for l in f if not l.startswith("#")):
        cat_end.add(r["nombre"].strip().lower())

# Check all 174 endemics of Prioridad 1
end_rev = []
for r in p1_rows:
    if r["estatus"].strip() != "Endémica de Venezuela":
        continue
    pw = r["powo_id"].strip()
    nm = r["nombre"].strip()
    bi = basonym_info.get(pw)
    if not bi:
        continue
    bas = bi["basonimo"]
    # Check if basionym is infraspecific (var./subsp.) whose parent binomial is in Nuevo Catálogo as non-endemic!
    bas_l = bas.lower()
    m_inf = re.match(r"^([A-Z][a-z\-]+\s+[a-z\-]+)\s+(?:var\.|subsp\.|f\.)\s+", bas)
    parent_bin = m_inf.group(1) if m_inf else ""
    cat_hit = cat_est.get(bas_l) or (cat_est.get(parent_bin.lower()) if parent_bin else None)
    if cat_hit and cat_hit["nombre"].strip().lower() not in cat_end:
        end_rev.append({
            "powo_id": pw,
            "nombre": nm,
            "basonimo": f"{bas} {bi['autor']}".strip(),
            "tratado_como": cat_hit["nombre"].strip(),
            "pagina": cat_hit["pagina"].strip(),
            "nivel_respaldo": r["nivel_respaldo"],
        })

print(f"\nCandidatas preliminares para endemismo_a_revisar.csv (endémicas P1 cuyo basónimo/binomio está como no-endémica en Catálogo 2008): {len(end_rev)}")
for e in end_rev[:20]:
    print(f"  {e['nombre']} ({e['powo_id']}) | bas={e['basonimo']} | cat={e['tratado_como']} (p. {e['pagina']})")

with open(os.path.join(CACHE, "fase1b_raw.json"), "w", encoding="utf-8") as f:
    json.dump({
        "valid_hits": valid_hits,
        "homonym_doubts": homonym_doubts,
        "end_rev_prelim": end_rev,
        "p1_total": len(p1_rows),
        "p1_endemicas": sum(1 for r in p1_rows if r["estatus"].strip() == "Endémica de Venezuela"),
    }, f, ensure_ascii=False, indent=1)
print("Saved fase1b_raw.json")
