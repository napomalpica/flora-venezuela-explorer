import csv
import json
import os
import random
import zipfile

BASE = r'C:\proyectos\portal_web_flora_venezuela'
OUT = os.path.join(BASE, 'data-curacion', 'propuestas_antigravity', 'conflictos_2')

# Load propuestas_conflictos.csv
with open(os.path.join(OUT, 'propuestas_conflictos.csv'), encoding='utf-8') as f:
    prop_rows = list(csv.DictReader(f))

# Load pending rows from conflictos_estado_gbif.csv
with open(os.path.join(BASE, 'data-curacion', 'conflictos_estado_gbif.csv'), encoding='utf-8') as f:
    lines = [l for l in f if not l.startswith('#')]
    pending_rows = [r for r in csv.DictReader(lines) if r['decision_aplicada'] == 'pendiente']

# Load live_gbif_120.json
with open(os.path.join(OUT, 'live_gbif_120.json'), encoding='utf-8') as f:
    live = json.load(f)

# Load lugares_obras.csv & lugares_mapa.csv
lug_obras = list(csv.DictReader(open(os.path.join(BASE, 'data-curacion', 'lugares_obras.csv'), encoding='utf-8')))
lug_mapa = list(csv.DictReader(open(os.path.join(BASE, 'data-curacion', 'lugares_mapa.csv'), encoding='utf-8')))

# Pick 20 random rows (1-based indices 1..120)
rng = random.Random(20261219)
sample_idxs = sorted(rng.sample(range(1, 121), 20))
print("20 random groups selected (seed=20261219):", sample_idxs)

# Collect all gbifIDs we need to re-open from gbif_venezuela.zip (primary + any mentioned in motivo/fuente)
import re
needed_ids = set()
for i in sample_idxs:
    r = prop_rows[i - 1]
    for gid in r['gbif_ids_revisados'].split():
        needed_ids.add(gid.strip())
    for m in re.findall(r'\b\d{8,10}\b', r['motivo'] + ' ' + r['fuente_toponimo']):
        needed_ids.add(m)

raw_gbif = {}
zpath = os.path.join(BASE, 'data-fuentes', 'gbif_venezuela.zip')
with zipfile.ZipFile(zpath) as zf:
    inner = [n for n in zf.namelist() if n.endswith('.csv') or n.endswith('.txt')][0]
    with zf.open(inner) as f:
        rdr = csv.DictReader((line.decode('utf-8', 'replace') for line in f), delimiter='\t')
        for row in rdr:
            gid = row.get('gbifID', '')
            if gid in needed_ids:
                raw_gbif[gid] = row

print(f"Re-opened {len(raw_gbif)}/{len(needed_ids)} raw GBIF records from gbif_venezuela.zip\n")

# Load estados.geojson point-in-polygon
with open(os.path.join(BASE, 'docs', 'explorador', 'data', 'estados.geojson'), encoding='utf-8') as f:
    gj = json.load(f)
polys = [(feat['properties']['id'], feat['geometry']) for feat in gj['features']]

def point_in_ring(x, y, ring):
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-18) + xi):
            inside = not inside
        j = i
    return inside

def locate(lat, lon):
    hits = []
    for sid, geom in polys:
        t = geom['type']
        coords = geom['coordinates']
        if t == 'Polygon':
            if point_in_ring(lon, lat, coords[0]) and not any(point_in_ring(lon, lat, h) for h in coords[1:]):
                hits.append(sid)
        elif t == 'MultiPolygon':
            for poly in coords:
                if point_in_ring(lon, lat, poly[0]) and not any(point_in_ring(lon, lat, h) for h in poly[1:]):
                    hits.append(sid)
                    break
    return hits

audit_lines = []
for i in sample_idxs:
    r = prop_rows[i - 1]
    p = pending_rows[i - 1]
    gids = r['gbif_ids_revisados'].split()
    gid0 = gids[0]
    raw = raw_gbif.get(gid0, {})
    lv = live.get(gid0, {})
    poly = locate(float(p['lat']), float(p['lon']))

    # Key check
    key_ok = (r['lat'] == p['lat'] and r['lon'] == p['lon'] and r['institucion'] == p['institucion'] and r['estado_declarado'] == p['estado_declarado'])

    audit_lines.append(f"=== Fila {i+1} (G{i:03d}) | key_ok={key_ok} | {p['lat']},{p['lon']} | {p['institucion'] or '-'} | decl={p['estado_declarado']} coord={p['estado_coordenada']} poly={poly} ===")
    audit_lines.append(f"  PROPUESTA: {r['propuesta']} ({r['confianza']}) | TOPO: {r['toponimo_decisivo']} | FUENTE: {r['fuente_toponimo']}")
    audit_lines.append(f"  RAW ZIP {gid0}: st={raw.get('stateProvince')} | loc={raw.get('locality')} | by={raw.get('recordedBy')} #{raw.get('recordNumber')} | dt={raw.get('eventDate')} | elev={raw.get('elevation')} | cat={raw.get('catalogNumber')}")
    audit_lines.append(f"  LIVE API {gid0}: st={lv.get('stateProvince')} | county={lv.get('county')} | mun={lv.get('municipality')} | loc={lv.get('locality')} | hab={lv.get('habitat')} | ref={lv.get('references')}")
    # Also print any cited secondary gbifIDs
    cited_dups = [m for m in re.findall(r'\b\d{8,10}\b', r['motivo'] + ' ' + r['fuente_toponimo']) if m != gid0 and m in raw_gbif]
    for cd in cited_dups:
        dr = raw_gbif[cd]
        audit_lines.append(f"  CITED DUP {cd}: inst={dr.get('institutionCode')} st={dr.get('stateProvince')} ({dr.get('decimalLatitude')},{dr.get('decimalLongitude')}) | by={dr.get('recordedBy')} #{dr.get('recordNumber')} | loc={dr.get('locality')}")
    # Check lugares_obras/mapa match if mentioned
    if 'lugares_obras' in r['fuente_toponimo'] or 'lugares_mapa' in r['fuente_toponimo']:
        kw_candidates = [w.lower() for w in re.findall(r'[A-Za-zÁÉÍÓÚÑáéíóúñ]{5,}', r['toponimo_decisivo']) if w.lower() not in ('cerro','parque','nacional','sierra','estado','municipio','distrito','rio','caño','entre','hacia','sector')]
        lo_hits = [f"{x.get('lugar') or x.get('nombre') or list(x.values())[0]}->{x.get('estados') or x.get('estado')}" for x in lug_obras if any(k in str(x).lower() for k in kw_candidates)][:4]
        lm_hits = [f"{list(x.values())[0]}->{x.get('estados') or x.get('estado')}" for x in lug_mapa if any(k in str(x).lower() for k in kw_candidates)][:4]
        audit_lines.append(f"  LUGARES_OBRAS: {lo_hits} | LUGARES_MAPA: {lm_hits}")

report_txt = '\n'.join(audit_lines)
with open(os.path.join(OUT, 'audit_20_random_raw.txt'), 'w', encoding='utf-8') as f:
    f.write(report_txt)
print(report_txt)
