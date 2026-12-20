import csv, json, os, zipfile, math
from collections import Counter, defaultdict

BASE = r'C:\proyectos\portal_web_flora_venezuela'
OUT = os.path.join(BASE, 'data-curacion', 'propuestas_antigravity', 'conflictos_2')

with open(os.path.join(OUT, 'dossier_120_clean.json'), encoding='utf-8') as f:
    dossier = json.load(f)
with open(os.path.join(OUT, 'live_gbif_120.json'), encoding='utf-8') as f:
    live = json.load(f)

# Load estado polygons from altura_estados.geojson or official boundaries
geo_path = os.path.join(BASE, 'data-fuentes', 'limites', 'altura_estados.geojson')
if not os.path.exists(geo_path):
    # search for geojson
    for root, dirs, files in os.walk(BASE):
        for fn in files:
            if fn.endswith('.geojson') and 'estado' in fn.lower():
                geo_path = os.path.join(root, fn)
                break

print('GeoJSON:', geo_path, os.path.exists(geo_path))

def point_in_ring(x, y, ring):
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-18) + xi):
            inside = not inside
        j = i
    return inside

def point_in_geom(lon, lat, geom):
    t = geom['type']
    coords = geom['coordinates']
    if t == 'Polygon':
        if not point_in_ring(lon, lat, coords[0]):
            return False
        for hole in coords[1:]:
            if point_in_ring(lon, lat, hole):
                return False
        return True
    elif t == 'MultiPolygon':
        for poly in coords:
            if point_in_ring(lon, lat, poly[0]):
                if not any(point_in_ring(lon, lat, hole) for hole in poly[1:]):
                    return True
        return False
    return False

polys = []
if os.path.exists(geo_path):
    with open(geo_path, encoding='utf-8') as f:
        gj = json.load(f)
    for feat in gj.get('features', []):
        props = feat.get('properties', {})
        polys.append((props, feat['geometry']))
    print('Loaded polygons:', len(polys), 'sample props:', polys[0][0] if polys else None)

def locate_point(lat, lon):
    hits = []
    for props, geom in polys:
        if point_in_geom(lon, lat, geom):
            hits.append(props.get('id') or props.get('codigo') or props.get('ESTADO') or props.get('name') or str(props))
    return hits

# Print summary of live_gbif_120.json new info (county, municipality, verbatimLocality, references, media, locality)
out_lines = []
for g in dossier:
    idx = g['idx']
    gid = f"G{idx:03d}"
    grp = g['group']
    gids_list = [x.strip() for x in grp['gbif_ids'].split() if x.strip()]
    lv = None
    used_id = None
    for x in gids_list:
        if x in live:
            lv = live[x]
            used_id = x
            break
    if not lv:
        out_lines.append(f"{gid}: NO LIVE RECORD for {gids_list}")
        continue
    if 'error' in lv:
        out_lines.append(f"{gid} ({used_id}): LIVE ERROR {lv['error']}")
        continue
    extras = []
    for k in ['stateProvince', 'county', 'municipality', 'locality', 'verbatimLocality', 'habitat', 'occurrenceRemarks', 'locationRemarks', 'catalogNumber', 'references', 'media']:
        v = lv.get(k)
        if v:
            if k == 'media':
                extras.append(f"img={v[0] if isinstance(v, list) else v}")
            else:
                extras.append(f"{k}={v}")
    p_hit = locate_point(float(grp['lat']), float(grp['lon']))
    out_lines.append(f"{gid} ({used_id} n={grp['registros']} {grp['institucion'] or '-'} decl={grp['estado_declarado']} coord={grp['estado_coordenada']} poly={p_hit}): " + " | ".join(extras))

with open(os.path.join(OUT, 'live_gbif_summary.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(out_lines))
print(f"Wrote live_gbif_summary.txt ({len(out_lines)} lines)")

# Check specific test points for edge cases
test_points = [
    ('G001 Laguna El Sillon coord', 5.8167, -66.8333),
    ('G012 Palmito Hwy17 coord', 10.0833, -70.3333),
    ('G026 22km E Santo Domingo TA (~7.57,-71.87)', 7.57, -71.87),
    ('G026 Santo Domingo TA (7.57,-72.07)', 7.57, -72.07),
    ('G050 El Venado ZU (9.96,-70.72)', 9.96, -70.72),
    ('G050 39km E El Venado (~9.96,-70.36)', 9.96, -70.36),
    ('G050 39km E El Venado Hwy17 (~10.05,-70.38)', 10.05, -70.38),
    ('G080 Liesner 9272 Caparo (7.6833,-71.4667)', 7.6833, -71.4667),
    ('G082 Bailadores-La Grita (7.997,-71.8333)', 7.997, -71.8333),
    ('G085 Aragua de Barcelona (9.455,-64.829)', 9.455, -64.829),
    ('G085 14km W Aragua de Barcelona (~9.455,-64.957)', 9.455, -64.957),
    ('G088 El Portachuelo La Grita-Tovar (~8.19,-71.90)', 8.19, -71.90),
    ('G096 Isla Playa Iguana - Punta Cabrial (8.5932,-62.3231)', 8.5932, -62.3231),
    ('G097 Parmana (7.83,-65.76)', 7.83, -65.76),
    ('G099 Rio Yabo AN (~8.75,-63.40)', 8.75, -63.40),
    ('G103 5km W Merida-Barinas border (~8.89,-70.66)', 8.89, -70.66),
    ('G104 Cano La Pica Apure (~6.92,-67.77)', 6.92, -67.77),
    ('G104 coord Calabozo (8.8833,-67.5)', 8.8833, -67.5),
    ('G073 San Jose de Kayama (6.3135,-65.3577)', 6.3135, -65.3577),
]
print("\n=== POINT-IN-POLYGON CHECKS ===")
for label, la, lo in test_points:
    print(f"  {label}: {locate_point(la, lo)}")
