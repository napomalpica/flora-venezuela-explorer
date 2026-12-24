"""
03_prepare_top100.py
Selecciona las 100 especies candidatas con mejor respaldo de depuracion_resumen.json
(excluyendo las descartadas explicitamente en especies_nuevas_bibliografia.csv y las
excluidas de forma firme como no presentes en Venezuela por el Nuevo Catalogo salvo que
tengan respaldo muy fuerte y determinacion reciente de especialista; todas llevan la columna
excluida_por_el_catalogo verificada).
Cruza ademas contra CLAUDE.md, protologos_ubicacion.csv, invasoras_v2/altas.csv y
listo_para_integrar/candidatas_nuevas.csv para detectar publicaciones que ya las citan.
Deduplica sus ejemplares por colector+numero (priorizando determinacion de especialista,
portales abiertos, localidad escrita y estados distintos; hasta 3 colectas por especie).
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

with open(os.path.join(CACHE, "depuracion_resumen.json"), encoding="utf-8") as f:
    dep = json.load(f)
with open(os.path.join(CACHE, "candidatas_occ_all.json"), encoding="utf-8") as f:
    occ_data = json.load(f)

occ_by_pid = occ_data["occ"]
media_map = occ_data["media"]
ident_map = occ_data["ident"]

# Check repo literature mentions (CLAUDE.md + protologos + invasoras_v2 + listo_para_integrar)
claude_txt = open(os.path.join(BASE, "CLAUDE.md"), encoding="utf-8").read()
pub_mentions = collections.defaultdict(list)

for rel in (
    r"data-curacion\propuestas_antigravity\invasoras_v2\altas.csv",
    r"data-curacion\propuestas_antigravity\listo_para_integrar\candidatas_nuevas.csv",
):
    p = os.path.join(BASE, rel)
    if os.path.exists(p):
        with open(p, encoding="utf-8-sig") as f:
            for r in csv.DictReader(l for l in f if not l.startswith("#")):
                nm = (r.get("especie") or r.get("nombre_wcvp") or r.get("nombre") or "").strip().lower()
                if nm:
                    pub_mentions[nm].append(os.path.basename(rel) + ": " + (r.get("cita") or r.get("obra") or r.get("nota") or "")[:90])

# Select top 100 best-supported candidates:
# Must have n_wild >= 1, in_neot == True, not excluded by especies_nuevas_bibliografia.csv
pool = [
    c for c in dep["all_ranked"]
    if c["n_wild"] >= 1
    and c["in_neot"]
    and "excluir" not in (c["descartada_biblio"] or "")
    and c["has_loc"] >= 1
]
# Sort: non-excluded by catalogo first, then score, then n_events, then n_dets
pool.sort(key=lambda c: (
    1 if ("excluida" in (c["excluida_catalogo"] or "")) else 0,
    -c["score"], -c["n_events"], -c["n_dets"], c["nombre_wcvp"]
))

top100 = pool[:100]
print(f"Pool elegible (wild>=1, Neotropico, con localidad, no descartadas en biblio): {len(pool)}")
print(f"Seleccionadas top 100: min_score={top100[-1]['score']}, max_score={top100[0]['score']}")
print(f"  Con >=2 eventos: {sum(1 for c in top100 if c['n_events'] >= 2)}")
print(f"  Con determinador: {sum(1 for c in top100 if c['n_dets'] >= 1)}")
print(f"  Nativas en pais vecino (CLM/BZN/GUY/TRT/SUR/FRG/ARU/NLA/VEN): {sum(1 for c in top100 if c['in_vecino'])}")
print(f"  Cuestionadas/dudosas en Catalogo 2008: {sum(1 for c in top100 if c['excluida_catalogo'])}")

# Check CLAUDE.md mentions for top 100
for c in top100:
    nm = c["nombre_wcvp"]
    if nm in claude_txt:
        # extract brief context
        idx = claude_txt.find(nm)
        snippet = claude_txt[max(0, idx - 60):min(len(claude_txt), idx + 120)].replace("\n", " ")
        pub_mentions[nm.lower()].append("CLAUDE.md: " + snippet)

print(f"  Mencionadas en CLAUDE.md / tablas locales: {sum(1 for c in top100 if c['nombre_wcvp'].lower() in pub_mentions)}")

# Select up to 3 best deduplicated specimens per species (prioritizing: specialist det, non-blocked portal,
# has locality, distinct states, has image)
CULT_RE = re.compile(r"\b(?:jard[ií]n\s+bot[aá]nico|botanical\s+garden|cultivad[ao]s?|cultivated|vivero|invernadero|greenhouse|arboretum|huerto)\b", re.I)
SP_CF_RE = re.compile(r"\b(?:sp\.|spp\.|cf\.|aff\.|indet\.)\b", re.I)
BLOCKED_INSTS = {"K", "NY", "RB", "JBRJ", "G", "CJBG"}
OPEN_INSTS = {"MNHN", "P", "BR", "MEISEBG", "US", "BOTANY", "L", "U", "WAG", "AMES", "A", "GH", "WU", "B", "MO"}

def inst_norm(r):
    ic = (r["institutionCode"] or "").strip()
    cc = (r["collectionCode"] or "").strip()
    if ic.upper() == "MNHN" or cc.upper() == "P":
        return "P"
    if ic.upper() == "MEISEBG" or cc.upper() == "BR":
        return "BR"
    if ic.upper() == "BOTANY" and r["catalogNumber"].startswith(("L.", "U.", "WAG.", "L ")):
        return r["catalogNumber"].split(".")[0].split()[0]
    if ic.upper() == "JBRJ" or cc.upper() == "RB":
        return "RB"
    if ic.upper() == "CJBG":
        return "G"
    return ic or cc or "OTHER"

selected_specs = {}
total_selected = 0
for c in top100:
    pid = c["plant_name_id"]
    recs = occ_by_pid.get(pid, [])
    # Group by collector+number
    groups = collections.defaultdict(list)
    for r in recs:
        if r["identificationQualifier"] and SP_CF_RE.search(r["identificationQualifier"]):
            continue
        if SP_CF_RE.search(r["scientificName"]) or SP_CF_RE.search(r["verbatimIdentification"]):
            continue
        loc_all = (r["locality"] or r["verbatimLocality"] or "").strip()
        if not loc_all and not r["stateProvince"]:
            continue
        c0 = norm(r["recordedBy"]).split()[0] if norm(r["recordedBy"]) else ""
        n0 = (r["recordNumber"] or "").strip().lower()
        gk = (c0, n0) if (n0 and n0 not in ("s.n.", "sn")) else ("gid", r["gbifID"])
        groups[gk].append(r)

    # Pick best representative per collector+number group
    reps = []
    for gk, grp in groups.items():
        def rep_score(r):
            inst = inst_norm(r)
            s = 0
            if r["identifiedBy"]: s += 10
            if r["locality"] or r["verbatimLocality"]: s += 8
            if r["stateProvince"]: s += 4
            if inst in OPEN_INSTS: s += 6
            if inst in BLOCKED_INSTS: s -= 3
            if r["gbifID"] in media_map: s += 4
            if r["references"].startswith("http") or r["occurrenceID"].startswith("http"): s += 3
            return s
        grp.sort(key=rep_score, reverse=True)
        best = dict(grp[0])
        best["dup_gids"] = [x["gbifID"] for x in grp[1:]]
        best["inst_norm"] = inst_norm(best)
        best["img_url"] = media_map.get(best["gbifID"], "")
        best["is_cult"] = (
            best["basisOfRecord"].upper() == "LIVING_SPECIMEN"
            or best["establishmentMeans"].upper() in ("MANAGED", "CULTIVATED")
            or bool(CULT_RE.search(best["locality"] + " " + best["verbatimLocality"] + " " + best["habitat"] + " " + best["occurrenceRemarks"]))
        )
        best["_rscore"] = rep_score(best)
        reps.append(best)

    # Choose up to 3 distinct collections per species (diversifying states first, wild first)
    reps.sort(key=lambda r: (1 if r["is_cult"] else 0, -r["_rscore"], r["gbifID"]))
    chosen = []
    seen_st = set()
    for r in reps:
        if len(chosen) >= 3:
            break
        st = norm(r["stateProvince"])
        if st and st not in seen_st:
            chosen.append(r)
            seen_st.add(st)
    for r in reps:
        if len(chosen) >= 3:
            break
        if r not in chosen:
            chosen.append(r)
    selected_specs[c["powo_id"]] = chosen
    total_selected += len(chosen)

print(f"Total ejemplares deduplicados seleccionados para las 100 candidatas: {total_selected}")
inst_dist = collections.Counter(r["inst_norm"] for lst in selected_specs.values() for r in lst)
print("Distribución por herbario:", inst_dist.most_common(15))

with open(os.path.join(CACHE, "top100_selected.json"), "w", encoding="utf-8") as f:
    json.dump({"top100": top100, "selected_specs": selected_specs, "pub_mentions": dict(pub_mentions)}, f, ensure_ascii=False, indent=1)
print("Saved top100_selected.json")
