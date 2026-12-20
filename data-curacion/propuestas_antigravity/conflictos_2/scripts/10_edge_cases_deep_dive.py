import csv, json, os, zipfile

BASE = r'C:\proyectos\portal_web_flora_venezuela'
OUT = os.path.join(BASE, 'data-curacion', 'propuestas_antigravity', 'conflictos_2')

with open(os.path.join(OUT, 'dossier_120_clean.json'), encoding='utf-8') as f:
    dossier = json.load(f)

edge_idxs = [1, 3, 4, 7, 9, 12, 14, 18, 21, 26, 31, 37, 40, 50, 65, 66, 71, 73, 80, 81, 82, 88, 96, 97, 99, 102, 103, 104, 106, 107, 111, 115, 119]
by_idx = {g['idx']: g for g in dossier}

# 1. Print full dossier details for edge cases
print("=== EDGE CASES FROM DOSSIER ===")
for i in edge_idxs:
    g = by_idx[i]
    grp = g['group']
    print(f"\n--- G{i:03d} | {grp['lat']},{grp['lon']} | inst={grp['institucion']} | decl={grp['estado_declarado']} | coord={grp['estado_coordenada']} | dist={grp['distancia_km']} | n={grp['registros']} ---")
    for r in g['sample_recs'][:3]:
        print(f"  REC {r['gbifID']}: st={r['stateProvince']} | loc={r['locality']} | by={r['recordedBy']} #{r['recordNumber']} | dt={r['eventDate']} | elev={r['elevation']}")
    if g['dup_hits']:
        print(f"  DUPS ({len(g['dup_hits'])}):")
        for d in g['dup_hits'][:5]:
            print(f"    {d}")
    if g['same_day_states']:
        print(f"  SAME_DAY_STATES: {g['same_day_states']}")
    if g['same_day_locs']:
        print(f"  SAME_DAY_LOCS: {g['same_day_locs'][:4]}")

# 2. Check specific collector series in gbif_venezuela.zip
print("\n=== SPECIFIC COLLECTOR SERIES IN GBIF_VENEZUELA.ZIP ===")
targets = {
    'Elcoro_1988_05': lambda r: 'elcoro' in (r.get('recordedBy') or '').lower() and (r.get('eventDate') or '').startswith('1988-05'),
    'Johnson_1985_01': lambda r: 'johnson' in (r.get('recordedBy') or '').lower() and (r.get('eventDate') or '').startswith('1985-01'),
    'Nino_Canelon_60xx': lambda r: ('niño' in (r.get('recordedBy') or '').lower() or 'nino' in (r.get('recordedBy') or '').lower()) and (r.get('recordNumber') or '').startswith('60'),
    'Wingfield_52xx': lambda r: 'wingfield' in (r.get('recordedBy') or '').lower() and (r.get('recordNumber') or '').startswith('52'),
    'Fernandez_1984_01': lambda r: 'fern' in (r.get('recordedBy') or '').lower() and (r.get('eventDate') or '').startswith('1984-01'),
    'Garcia_Scholtz': lambda r: 'scholtz' in (r.get('recordedBy') or '').lower(),
    'Aymard_121xx': lambda r: 'aymard' in (r.get('recordedBy') or '').lower() and (r.get('recordNumber') or '').startswith('121'),
    'Zent_1831_1998_10': lambda r: 'zent' in (r.get('recordedBy') or '').lower() and (r.get('eventDate') or '').startswith('1998-10'),
    'Liesner_92xx': lambda r: 'liesner' in (r.get('recordedBy') or '').lower() and (r.get('recordNumber') or '').startswith('92'),
    'Gentry_111xx': lambda r: 'gentry' in (r.get('recordedBy') or '').lower() and (r.get('recordNumber') or '').startswith('111'),
    'Diaz_657x': lambda r: ('díaz' in (r.get('recordedBy') or '').lower() or 'diaz' in (r.get('recordedBy') or '').lower()) and (r.get('recordNumber') or '').startswith('657'),
    'Bunting_1979_08': lambda r: 'bunting' in (r.get('recordedBy') or '').lower() and 'palmito' in (r.get('locality') or '').lower(),
    'Moitaco_Indep': lambda r: 'moitaco' in (r.get('locality') or '').lower(),
    'La_Pica': lambda r: 'la pica' in (r.get('locality') or '').lower(),
    'Guirigay_Corredor': lambda r: 'guirigay' in (r.get('locality') or '').lower() or 'llano corredor' in (r.get('locality') or '').lower(),
    'Granzonera': lambda r: 'granzonera' in (r.get('locality') or '').lower(),
    'El_Vegon': lambda r: 'vegon' in (r.get('locality') or '').lower() or 'vegón' in (r.get('locality') or '').lower(),
    'Portachuelo_Grita': lambda r: 'portachuelo' in (r.get('locality') or '').lower() and ('grita' in (r.get('locality') or '').lower() or 'tovar' in (r.get('locality') or '').lower()),
    'Yabo': lambda r: 'yabo' in (r.get('locality') or '').lower(),
    'Coloradito_Mata': lambda r: 'mata negra' in (r.get('locality') or '').lower() or 'mata-negra' in (r.get('locality') or '').lower() or 'coloradito' in (r.get('locality') or '').lower(),
    'El_Potrero_inund': lambda r: 'potrero' in (r.get('locality') or '').lower() and 'inund' in (r.get('locality') or '').lower(),
    'Parmana': lambda r: 'parmana' in (r.get('locality') or '').lower(),
}

hits = {k: [] for k in targets}
zpath = os.path.join(BASE, 'data-fuentes', 'gbif_venezuela.zip')
with zipfile.ZipFile(zpath) as zf:
    inner = [n for n in zf.namelist() if n.endswith('.csv') or n.endswith('.txt')][0]
    with zf.open(inner) as f:
        rdr = csv.DictReader((line.decode('utf-8', 'replace') for line in f), delimiter='\t')
        for r in rdr:
            for k, fn in targets.items():
                if len(hits[k]) < 12 and fn(r):
                    hits[k].append((r.get('gbifID'), r.get('institutionCode'), r.get('stateProvince'), r.get('decimalLatitude'), r.get('decimalLongitude'), r.get('recordedBy'), r.get('recordNumber'), r.get('eventDate'), (r.get('locality') or '')[:110]))

for k, lst in hits.items():
    print(f"\n[{k}] ({len(lst)} hits)")
    for row in lst:
        print("  ", row)
