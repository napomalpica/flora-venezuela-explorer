import csv, json, os, random, re, zipfile

BASE = r'C:\proyectos\portal_web_flora_venezuela'
OUT = os.path.join(BASE, 'data-curacion', 'propuestas_antigravity', 'conflictos_2')

with open(os.path.join(OUT, 'propuestas_conflictos.csv'), encoding='utf-8') as f:
    prop_rows = list(csv.DictReader(f))
with open(os.path.join(BASE, 'data-curacion', 'conflictos_estado_gbif.csv'), encoding='utf-8') as f:
    pending_rows = [r for r in csv.DictReader([l for l in f if not l.startswith('#')]) if r['decision_aplicada'] == 'pendiente']
with open(os.path.join(OUT, 'live_gbif_120.json'), encoding='utf-8') as f:
    live = json.load(f)

lo_txt = open(os.path.join(BASE, 'data-curacion', 'lugares_obras.csv'), encoding='utf-8').read().lower()
lm_txt = open(os.path.join(BASE, 'data-curacion', 'lugares_mapa.csv'), encoding='utf-8').read().lower()
anp_txt = open(os.path.join(BASE, 'data-fuentes', 'gis', 'parques_nacionales', 'parques_nacionales', '230729_ANP_VEN_WGS84.dbf'), 'rb').read().decode('utf-8', 'replace').lower()
prot_txt = open(os.path.join(BASE, 'data-curacion', 'protologos_ubicacion.csv'), encoding='utf-8').read().lower()

print("=== FULL 120-ROW SOURCE CITATION CHECK ===")
issues = []
for i, r in enumerate(prop_rows, 1):
    p = pending_rows[i-1]
    assert (r['lat'], r['lon'], r['institucion'], r['estado_declarado']) == (p['lat'], p['lon'], p['institucion'], p['estado_declarado'])
    assert 'estado:VA' not in r['propuesta']
    ft = r['fuente_toponimo']
    if 'lugares_obras.csv' in ft:
        # Check parenthesized name or toponimo
        m = re.search(r'lugares_obras\.csv[^;]*\(([^)=]+)', ft)
        check_str = (m.group(1) if m else r['toponimo_decisivo']).lower()
        # check key words
        found = any(w in lo_txt for w in re.findall(r'[a-záéíóúñ]{5,}', check_str) if w not in ('cerro','estado','cuenca','parque','sierra','santa'))
        if not found:
            issues.append(f"G{i:03d}: lugares_obras.csv check failed for '{check_str}'")
    if 'lugares_mapa.csv' in ft:
        m = re.search(r'lugares_mapa\.csv[^;]*\(([^)=]+)', ft)
        check_str = (m.group(1) if m else r['toponimo_decisivo']).lower()
        found = any(w in lm_txt for w in re.findall(r'[a-záéíóúñ]{5,}', check_str) if w not in ('cerro','estado','cuenca','parque','sierra','santa'))
        if not found:
            issues.append(f"G{i:03d}: lugares_mapa.csv check failed for '{check_str}'")
    if '230729_ANP_VEN_WGS84' in ft:
        m = re.search(r'230729_ANP_VEN_WGS84[^;]*\(([^)=]+)', ft)
        check_str = (m.group(1) if m else r['toponimo_decisivo']).lower()
        found = any(w in anp_txt for w in re.findall(r'[a-záéíóúñ]{5,}', check_str) if w not in ('parque','nacional','monumento','natural','sierra','cueva','alejandro'))
        if not found:
            issues.append(f"G{i:03d}: ANP check failed for '{check_str}'")
    if 'protologos_ubicacion.csv' in ft:
        if 'jabón' not in prot_txt and 'jabon' not in prot_txt:
            issues.append(f"G{i:03d}: protologos_ubicacion.csv check failed")

print(f"Total source-citation issues across all 120 rows: {len(issues)}")
for iss in issues:
    print("  ISSUE:", iss)

# Fresh 20-row random verification audit (seed=20261220)
rng = random.Random(20261220)
sample_idxs = sorted(rng.sample(range(1, 121), 20))
print("\n=== FRESH 20-ROW RANDOM AUDIT (seed=20261220) ===")
print("Selected groups:", sample_idxs)

needed_ids = set()
for i in sample_idxs:
    r = prop_rows[i - 1]
    for gid in r['gbif_ids_revisados'].split():
        needed_ids.add(gid.strip())
    for m in re.findall(r'\b\d{8,10}\b', r['motivo'] + ' ' + r['fuente_toponimo']):
        needed_ids.add(m)

raw_gbif = {}
with zipfile.ZipFile(os.path.join(BASE, 'data-fuentes', 'gbif_venezuela.zip')) as zf:
    inner = [n for n in zf.namelist() if n.endswith('.csv') or n.endswith('.txt')][0]
    with zf.open(inner) as f:
        for row in csv.DictReader((line.decode('utf-8', 'replace') for line in f), delimiter='\t'):
            if row.get('gbifID') in needed_ids:
                raw_gbif[row['gbifID']] = row

lines_out = []
for i in sample_idxs:
    r = prop_rows[i - 1]
    p = pending_rows[i - 1]
    gid0 = r['gbif_ids_revisados'].split()[0]
    raw = raw_gbif.get(gid0, {})
    lv = live.get(gid0, {})
    cited_dups = [m for m in re.findall(r'\b\d{8,10}\b', r['motivo'] + ' ' + r['fuente_toponimo']) if m != gid0 and m in raw_gbif]
    dup_str = '; '.join([f"dup {cd} ({raw_gbif[cd].get('institutionCode') or '-'} {raw_gbif[cd].get('stateProvince')} {raw_gbif[cd].get('decimalLatitude')},{raw_gbif[cd].get('decimalLongitude')}): {(raw_gbif[cd].get('locality') or '')[:80]}" for cd in cited_dups])
    lines_out.append(f"Fila {i+1} (G{i:03d}) | {p['institucion'] or '-'} {p['estado_declarado']}->{p['estado_coordenada']} | prop={r['propuesta']} ({r['confianza']})")
    lines_out.append(f"  RAW {gid0}: st='{raw.get('stateProvince')}' | county='{lv.get('county','')}' | mun='{lv.get('municipality','')}' | loc='{raw.get('locality')}' | hab='{lv.get('habitat','')}' | by='{raw.get('recordedBy')}' #{raw.get('recordNumber')} dt='{raw.get('eventDate')}'")
    if dup_str:
        lines_out.append(f"  DUPS: {dup_str}")
    lines_out.append(f"  TOPO: {r['toponimo_decisivo']} | FUENTE: {r['fuente_toponimo']}")

with open(os.path.join(OUT, 'audit_20_final.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines_out))
print('\n'.join(lines_out))
