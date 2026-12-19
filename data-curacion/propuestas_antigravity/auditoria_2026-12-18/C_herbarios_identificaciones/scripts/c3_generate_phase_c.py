import csv
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "C_herbarios_identificaciones"

triage = json.load(open(OUT / "c1_triage.json", encoding="utf-8"))["triage"]
api_cache = json.load(open(OUT / "c2_gbif_api_cache.json", encoding="utf-8")) if (OUT / "c2_gbif_api_cache.json").exists() else {}

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).lower().strip()

RE_CULT_LIVE = re.compile(r"\b(cultivad[oa]|cultivated|jardin\s+botanico|arboretum|vivero|nursery|greenhouse|invernadero|ornamental|en\s+maceta|planted\s+in)\b", re.I)

def edit_dist_le1(a, b):
    a = re.sub(r"[×x]\s+", "", a.lower().strip())
    b = re.sub(r"[×x]\s+", "", b.lower().strip())
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    # Check 1 insertion/deletion/substitution
    i = j = diffs = 0
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            i += 1; j += 1
        else:
            diffs += 1
            if diffs > 1:
                return False
            if len(a) > len(b): i += 1
            elif len(b) > len(a): j += 1
            else: i += 1; j += 1
    return True

COLS = [
    "especie", "powo_id", "gbif_id", "institucion", "catalogo",
    "determinador", "fecha_det", "redeterminaciones",
    "url_museo", "url_imagen", "hallazgo", "propuesta", "prueba",
]

rows_out = []
counts = Counter()
live_redets = 0
live_cult_new = 0
dudas_open = []

for x in triage:
    sp_name = x["especie"]
    powo_id = x["powo_id"]
    bio = x["bio"]
    n_spec = x["n_spec"]
    specs = x["specimens"]
    redets = x["redets"]

    # Choose representative specimen (redetermined specimen first, then type, then determiner/catalog)
    rep_gid = ""
    rep_spec = None
    if redets:
        for rd in redets:
            g = str(rd.get("lvl3_gbif") or "").strip()
            if g:
                rep_gid = g
                rep_spec = next((s for s in specs if str(s.get("gbifID") or s.get("id") or "") == g), None)
                break
    if rep_spec is None and specs:
        ranked = sorted(specs, key=lambda s: (bool(s.get("typeStatus")), bool(s.get("identifiedBy")), s.get("_src") == "GBIF", bool(s.get("catalogNumber"))), reverse=True)
        rep_spec = ranked[0]
        rep_gid = str(rep_spec.get("gbifID") or rep_spec.get("id") or "").strip()

    api_rec = api_cache.get(rep_gid) if (rep_gid and rep_gid in api_cache and "error" not in api_cache[rep_gid]) else None

    inst = (api_rec.get("institutionCode") if api_rec else None) or (rep_spec.get("institutionCode") if rep_spec else "") or ""
    cat = (api_rec.get("catalogNumber") if api_rec else None) or (rep_spec.get("catalogNumber") if rep_spec else "") or ""
    det = (api_rec.get("identifiedBy") if api_rec else None) or (rep_spec.get("identifiedBy") if rep_spec else "") or ""
    fecha_det = str((api_rec.get("dateIdentified") if api_rec else None) or (rep_spec.get("dateIdentified") if rep_spec else "") or "")[:10]
    type_st = (api_rec.get("typeStatus") if api_rec else None) or (rep_spec.get("typeStatus") if rep_spec else "") or ""

    # Museum & Image URLs
    url_museo = ""
    url_imagen = ""
    if api_rec:
        url_museo = (api_rec.get("references") or "").strip()
        if not url_museo:
            occ = (api_rec.get("occurrenceID") or "").strip()
            url_museo = occ if occ.startswith("http") else f"https://www.gbif.org/occurrence/{rep_gid}"
        imgs = api_rec.get("media_urls") or []
        url_imagen = imgs[0] if imgs else ""
    elif rep_spec:
        if rep_spec.get("_src") == "PteridoPortal" and rep_gid:
            url_museo = f"https://www.pteridoportal.org/portal/collections/individual/index.php?occid={rep_gid}"
        elif rep_gid:
            url_museo = f"https://www.gbif.org/occurrence/{rep_gid}"

    # Check live GBIF API redetermination (exclude orthographic 1-char variants and hybrid × signs!)
    live_sp = (api_rec.get("species") or "").strip() if api_rec else ""
    live_changed = bool(live_sp and not edit_dist_le1(live_sp, sp_name) and live_sp.split()[0].lower() == sp_name.split()[0].lower())
    if live_changed:
        live_redets += 1

    # Check live GBIF API newly detected cultivated status on bio != 3
    live_rem = " ".join(filter(None, [
        str(api_rec.get("occurrenceRemarks") or "") if api_rec else "",
        str(api_rec.get("habitat") or "") if api_rec else "",
        str(api_rec.get("locality") or "") if api_rec else "",
        str(api_rec.get("verbatimLocality") or "") if api_rec else "",
    ]))
    is_live_cult = bool(bio != 3 and live_rem and RE_CULT_LIVE.search(norm(live_rem)) and not ("proyecto conicit" in norm(live_rem) and "selvas pluviales" in norm(live_rem)))
    if is_live_cult:
        live_cult_new += 1

    # Build redetermination string
    redet_parts = []
    if live_changed:
        redet_parts.append(f"GBIF vivo ahora determina como {live_sp} (det={det or 's/d'} {fecha_det})")
    for rd in redets[:3]:
        d_txt = f" [det: {rd['other_det']} {rd['other_det_date']}]".strip() if (rd.get("other_det") or rd.get("other_det_date")) else ""
        redet_parts.append(f"Duplicado {rd['col']} en {rd['other_inst'] or 'otro herbario'} (ID {rd['other_gbif']}): {rd['other_sp']}{d_txt}")
    redet_str = "; ".join(redet_parts)

    # Determine hallazgo & propuesta ONLY with concrete evidence!
    hallazgo = ""
    propuesta = ""
    prueba = ""

    if live_changed:
        hallazgo = "redeterminado_en_gbif_vivo"
        propuesta = "excluir" if n_spec == 1 else "revisar_identificacion"
        prueba = f"La API viva de GBIF para el mismo ejemplar ({rep_gid}) ya lo muestra bajo {live_sp} (antes {sp_name}); n_ejemplares={n_spec}."
    elif is_live_cult:
        hallazgo = "cultivada_en_etiqueta_viva"
        propuesta = "marcar_cultivada"
        prueba = f"Etiqueta/hábitat en API viva de GBIF indica planta cultivada ({live_rem[:140]}), pero figura con bio={bio} en el portal."
    elif redets:
        # Check if any duplicate has a named determiner or newer date
        best_rd = sorted(redets, key=lambda r: (bool(r.get("other_det")) and not re.search(r"illegible|unknown|anon|indet", r.get("other_det", ""), re.I), r.get("other_det_date") or ""), reverse=True)[0]
        has_named_other = bool(best_rd.get("other_det")) and not re.search(r"illegible|unknown|anon|indet", best_rd.get("other_det", ""), re.I)
        # Check if ALL specimens of this species are contradicted (n_spec == 1)
        if n_spec == 1 and has_named_other:
            hallazgo = "redeterminado_en_duplicado_especialista"
            propuesta = "excluir"
            prueba = f"Único ejemplar en Venezuela ({best_rd['col']}, {inst or 'herbario'} {rep_gid}) tiene duplicado en {best_rd['other_inst'] or 'otro herbario'} (ID {best_rd['other_gbif']}) determinado por {best_rd['other_det']} ({best_rd['other_det_date'] or 's/f'}) como {best_rd['other_sp']}."
        elif n_spec == 1:
            hallazgo = "redeterminado_en_duplicado_unico"
            propuesta = "revisar_exclusion"
            prueba = f"Único ejemplar en Venezuela ({best_rd['col']}, ID {rep_gid}) tiene duplicado en {best_rd['other_inst'] or 'otro herbario'} (ID {best_rd['other_gbif']}) archivado como {best_rd['other_sp']}."
        else:
            hallazgo = "redeterminado_en_duplicado_parcial"
            propuesta = "revisar_identificacion"
            prueba = f"Al menos 1 de {n_spec} ejemplares ({best_rd['col']}, ID {rep_gid}) tiene duplicado en {best_rd['other_inst'] or 'otro herbario'} (ID {best_rd['other_gbif']}) determinado como {best_rd['other_sp']}" + (f" por {best_rd['other_det']}" if best_rd.get("other_det") else "") + "."
    elif type_st and bio != 3:
        # Authentic Venezuelan type specimen (without contradicting duplicate redetermination!)
        loc_s = (api_rec.get("locality") if api_rec else None) or (rep_spec.get("locality") if rep_spec else "") or ""
        hallazgo = "ejemplar_tipo_venezuela"
        propuesta = "mantener_y_revisar_protologo"
        prueba = f"Ejemplar con typeStatus=«{type_st}» ({inst} {cat}, ID {rep_gid}; loc: {loc_s[:90]}); revisar si su protólogo documenta presencia confirmada en Venezuela."
    elif bio == 4 and n_spec <= 2 and not det and not x["in_neighbors"]:
        # High-risk unverified Por confirmar specimen outside neighboring countries (only emit if verified in live API!)
        if api_rec:
            hallazgo = "por_confirmar_sin_determinador_ni_vecinos"
            propuesta = "revisar_identificacion"
            prueba = f"Especie «Por confirmar» con solo {n_spec} ejemplar(es) en GBIF, sin determinador (`identifiedBy` vacío en API viva) y ausente en países vecinos según WCVP ({x['geo'][:90]})."
        else:
            dudas_open.append(x["especie"])
    elif det and fecha_det[:4].isdigit() and int(fecha_det[:4]) >= 1995 and x["in_neighbors"] and api_rec:
        hallazgo = "determinacion_reciente_con_vecinos"
        propuesta = "mantener"
        prueba = f"Determinado por {det} ({fecha_det}) en {inst} ({cat or rep_gid}), sin duplicados contradictorios y nativo en país vecino según WCVP ({x['geo'][:80]})."
    else:
        if api_rec and bio == 4:
            dudas_open.append(x["especie"])

    if hallazgo:
        counts[(hallazgo, propuesta)] += 1
        rows_out.append({
            "especie": sp_name,
            "powo_id": powo_id,
            "gbif_id": rep_gid,
            "institucion": inst,
            "catalogo": cat,
            "determinador": det,
            "fecha_det": fecha_det,
            "redeterminaciones": redet_str,
            "url_museo": url_museo,
            "url_imagen": url_imagen,
            "hallazgo": hallazgo,
            "propuesta": propuesta,
            "prueba": prueba,
        })

# Sort proposals: excluir first, then marcar_cultivada, revisar_exclusion, revisar_identificacion, mantener_y_revisar_protologo, mantener
ORDER = {"excluir": 0, "marcar_cultivada": 1, "revisar_exclusion": 2, "revisar_identificacion": 3, "mantener_y_revisar_protologo": 4, "mantener": 5}
rows_out.sort(key=lambda r: (ORDER.get(r["propuesta"], 9), r["especie"]))

with open(OUT / "propuestas.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows_out)

print(f"=== FASE C FINAL SUMMARY (API cached: {len(api_cache)}) ===")
print(f"Total concrete proposals written to propuestas.csv: {len(rows_out)}")
print(f"  Live GBIF species redeterminations detected: {live_redets}")
print(f"  Live GBIF newly detected cultivated (bio!=3): {live_cult_new}")
print(f"  With museum URL: {sum(1 for r in rows_out if r['url_museo'])} | With image URL: {sum(1 for r in rows_out if r['url_imagen'])}")
print("\nBreakdown by (hallazgo, propuesta):")
for (h, p), v in sorted(counts.items(), key=lambda kv: (ORDER.get(kv[0][1], 9), -kv[1])):
    print(f"  {h:42s} -> {p:28s}: {v}")
print(f"\nRemaining audited Por confirmar without conclusive signal (dudas): {len(dudas_open)}")

with open(OUT / "c3_audit_summary.json", "w", encoding="utf-8") as f:
    json.dump({
        "api_cached": len(api_cache),
        "total_proposals": len(rows_out),
        "live_redets": live_redets,
        "live_cult_new": live_cult_new,
        "with_museum_url": sum(1 for r in rows_out if r["url_museo"]),
        "with_image_url": sum(1 for r in rows_out if r["url_imagen"]),
        "counts": {f"{h}|{p}": v for (h, p), v in counts.items()},
        "dudas_por_confirmar_count": len(dudas_open),
        "sample_excluir": [r for r in rows_out if r["propuesta"] == "excluir"][:25],
        "sample_live_cult": [r for r in rows_out if r["propuesta"] == "marcar_cultivada"][:15],
        "sample_types": [r for r in rows_out if r["propuesta"] == "mantener_y_revisar_protologo"][:25],
    }, f, ensure_ascii=False, indent=2)
