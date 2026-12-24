"""
05_dump_pilot_summary.py
Imprime un resumen estructurado de los 93 registros de las 30 especies piloto y los 20 puntos del portal,
incluyendo enlaces de museo, imagenes y redeterminaciones de gbif_venezuela_completa.zip.
"""
import json
import os

BASE = r"C:\proyectos\portal_web_flora_venezuela"
CACHE = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "cache")

with open(os.path.join(CACHE, "pilot_gbif_full.json"), encoding="utf-8") as f:
    data = json.load(f)

occ = data["occurrence"]
verb = data["verbatim"]
media = data["multimedia"]
ident = data["identification"]

lines = []
lines.append("=== 30 ESPECIES PILOTO (93 REGISTROS GBIF) ===\n")
for idx, sp in enumerate(data["pilot_30"], 1):
    lines.append(f"\n[{idx:02d}] ({sp['grupo']}) {sp['nombre']} | powo={sp['powo_id']} | n={len(sp['gbif_ids'])}")
    for gid in sp["gbif_ids"]:
        o = occ.get(gid, {})
        v = verb.get(gid, {})
        m = media.get(gid, [])
        ids = ident.get(gid, [])
        inst = o.get("institutionCode") or o.get("collectionCode") or o.get("publisher", "")
        cat = o.get("catalogNumber", "")
        rec_by = o.get("recordedBy", "")
        rec_no = o.get("recordNumber", "")
        dt = o.get("eventDate") or o.get("year") or o.get("verbatimEventDate", "")
        st = o.get("stateProvince", "")
        cty = o.get("county", "")
        mun = o.get("municipality", "")
        loc = o.get("locality", "")
        vloc = o.get("verbatimLocality") or v.get("verbatimLocality") or v.get("locality", "")
        hab = o.get("habitat", "")
        rem = o.get("occurrenceRemarks", "")
        lrem = o.get("locationRemarks", "")
        lat = o.get("decimalLatitude", "")
        lon = o.get("decimalLongitude", "")
        unc = o.get("coordinateUncertaintyInMeters", "")
        elev = o.get("elevation") or o.get("verbatimElevation", "")
        typ = o.get("typeStatus", "")
        det = o.get("identifiedBy", "")
        ddet = o.get("dateIdentified", "")
        sc = o.get("scientificName", "")
        vsc = o.get("verbatimIdentification", "")
        ref = o.get("references") or o.get("occurrenceID", "")
        img = m[0].get("identifier", "") if m else ""
        lines.append(f"  - gid={gid} | inst={inst} ({o.get('collectionCode','')}) | cat={cat} | sc={sc} [v={vsc}] | type={typ}")
        lines.append(f"    coll={rec_by} #{rec_no} | date={dt} | det={det} ({ddet})")
        lines.append(f"    st={st!r} | county={cty!r} | muni={mun!r} | elev={elev!r} | coord=({lat},{lon}) unc={unc}")
        lines.append(f"    loc={loc!r}")
        if vloc and vloc != loc:
            lines.append(f"    vloc={vloc!r}")
        if hab:
            lines.append(f"    hab={hab!r}")
        if rem or lrem:
            lines.append(f"    rem={rem!r} | lrem={lrem!r}")
        if o.get("informationWithheld") or o.get("dataGeneralizations"):
            lines.append(f"    WITHHELD={o.get('informationWithheld')!r} GEN={o.get('dataGeneralizations')!r}")
        lines.append(f"    ref={ref} | occID={o.get('occurrenceID','')} | img={img} (n_img={len(m)})")
        if ids:
            lines.append(f"    idents({len(ids)}): " + " ; ".join(
                f"{x.get('scientificname','')} by {x.get('identifiedby','')} ({x.get('dateidentified','')}) [{x.get('typestatus','')}]"
                for x in ids[:4]
            ))

lines.append("\n\n=== 20 PUNTOS ACTUALES DEL PORTAL SOSPECHOSOS DE CENTROIDE ===\n")
for idx, p in enumerate(data["portal_20"], 1):
    gid = p["gbifID"]
    o = occ.get(gid, {})
    v = verb.get(gid, {})
    m = media.get(gid, [])
    inst = o.get("institutionCode") or o.get("collectionCode") or o.get("publisher", "")
    ref = o.get("references") or o.get("occurrenceID", "")
    img = m[0].get("identifier", "") if m else ""
    lines.append(f"\n[P{idx:02d}] gid={gid} | {p['especie']} ({p['powo_id']}) | inst={inst} cat={o.get('catalogNumber','')}")
    lines.append(f"  sospecha={p['sospecha_motivo']} | detalle={p.get('sospecha_detalle')}")
    lines.append(f"  coord=({o.get('decimalLatitude','')}, {o.get('decimalLongitude','')}) unc={o.get('coordinateUncertaintyInMeters','')} | georef={o.get('georeferencedBy','')} / {o.get('georeferenceSources','')} / {o.get('georeferenceRemarks','')}")
    lines.append(f"  coll={o.get('recordedBy','')} #{o.get('recordNumber','')} | date={o.get('eventDate','')} | elev={o.get('elevation','')}/{o.get('verbatimElevation','')}")
    lines.append(f"  st={o.get('stateProvince','')!r} | cty={o.get('county','')!r} | mun={o.get('municipality','')!r}")
    lines.append(f"  loc={o.get('locality','')!r}")
    vloc = o.get("verbatimLocality") or v.get("verbatimLocality") or v.get("locality", "")
    if vloc and vloc != o.get("locality", ""):
        lines.append(f"  vloc={vloc!r}")
    if o.get("habitat"):
        lines.append(f"  hab={o.get('habitat','')!r}")
    if o.get("occurrenceRemarks") or o.get("locationRemarks"):
        lines.append(f"  rem={o.get('occurrenceRemarks','')!r} | lrem={o.get('locationRemarks','')!r}")
    lines.append(f"  ref={ref} | occID={o.get('occurrenceID','')} | img={img} (n_img={len(m)})")

out_txt = os.path.join(CACHE, "pilot_summary_readable.txt")
with open(out_txt, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print(f"Wrote {len(lines)} lines to {out_txt}")
