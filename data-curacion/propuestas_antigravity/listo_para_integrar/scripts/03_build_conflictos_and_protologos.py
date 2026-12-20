import csv
import os
import re
from collections import Counter

BASE = r'C:\proyectos\portal_web_flora_venezuela'
OUT = os.path.join(BASE, 'data-curacion', 'propuestas_antigravity', 'listo_para_integrar')
os.makedirs(os.path.join(OUT, 'scripts'), exist_ok=True)

# ============================================================================
# B) CONFLICTOS -> listo_para_integrar/conflictos_decisiones.csv
# ============================================================================
with open(os.path.join(BASE, 'data-curacion', 'conflictos_estado_gbif.csv'), encoding='utf-8') as f:
    pending_keys = {
        (r['lat'], r['lon'], r['institucion'], r['estado_declarado'])
        for r in csv.DictReader([l for l in f if not l.startswith('#')])
        if r['decision_aplicada'] == 'pendiente'
    }

conf2_rows = list(csv.DictReader(open(os.path.join(BASE, 'data-curacion', 'propuestas_antigravity', 'conflictos_2', 'propuestas_conflictos.csv'), encoding='utf-8')))
assert len(conf2_rows) == 120

EXTRA_PENDING_KEYS = {
    ('3.0167', '-65.6167', 'MEL', 'ZU'),   # 39 km E de El Venado
    ('8.6667', '-67.1167', 'NY', 'AN'),    # Río Yabo
    ('8.8833', '-67.5', 'MO', 'AP'),       # Caño La Pica
}
BROWNEA_KEY = ('10.0667', '-66.1333', 'MO', 'DF')

conf_out = []
excluded_cnt = 0
for r in conf2_rows:
    key = (r['lat'], r['lon'], r['institucion'], r['estado_declarado'])
    assert key in pending_keys, f"Key not in conflictos_estado_gbif.csv: {key}"
    if r['propuesta'] == 'pendiente' or key in EXTRA_PENDING_KEYS:
        excluded_cnt += 1
        continue
    if key == BROWNEA_KEY:
        dec = 'estado_declarado'
        nota = 'Planta cultivada en el Jardín Botánico, Ciudad Universitaria, Caracas, Distrito Capital (etiqueta MO 1260625609; IGVSB / estados.geojson).'
    else:
        dec = r['propuesta']
        topo = r['toponimo_decisivo'].strip().rstrip('.')
        fuente = r['fuente_toponimo'].strip().rstrip('.')
        nota = f"{topo} ({fuente})."
    conf_out.append({
        'lat': r['lat'],
        'lon': r['lon'],
        'institucion': r['institucion'],
        'estado_declarado': r['estado_declarado'],
        'decision': dec,
        'nota_revision': nota,
    })

assert excluded_cnt == 19, f"Expected 19 excluded (16+3), got {excluded_cnt}"
assert len(conf_out) == 101, f"Expected 101 rows, got {len(conf_out)}"

with open(os.path.join(OUT, 'conflictos_decisiones.csv'), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['lat','lon','institucion','estado_declarado','decision','nota_revision'])
    w.writeheader()
    w.writerows(conf_out)

print(f"Wrote conflictos_decisiones.csv: {len(conf_out)} rows (excluded {excluded_cnt} pendientes)")
print("  Decisions breakdown:", Counter(r['decision'] for r in conf_out))

# ============================================================================
# C) PROTÓLOGOS -> listo_para_integrar/protologos_nuevos.csv
# ============================================================================
with open(os.path.join(BASE, 'data-curacion', 'protologos_ubicacion.csv'), encoding='utf-8-sig') as f:
    target_cols = next(csv.reader(f))

src_prot = list(csv.DictReader(open(os.path.join(BASE, 'data-curacion', 'propuestas_antigravity', 'tipos_nivel2', 'protologos_tipos.csv'), encoding='utf-8')))
assert len(src_prot) == 13

prot_out = []
for r in src_prot:
    nota = r['nota']
    nota = re.sub(r'\s*Sube a nivel 2;\s*([a-z])', lambda m: ' ' + m.group(1).upper(), nota, flags=re.I)
    nota = re.sub(r'\s*Sube a nivel 2\.?\s*', ' ', nota, flags=re.I)
    nota = re.sub(r'\s+', ' ', nota).strip()
    assert 'nivel 2' not in nota.lower(), f"Still mentions nivel 2: {nota}"
    row_out = {c: r[c] for c in target_cols}
    row_out['nota'] = nota
    prot_out.append(row_out)

with open(os.path.join(OUT, 'protologos_nuevos.csv'), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=target_cols)
    w.writeheader()
    w.writerows(prot_out)

ve_cnt = sum(1 for r in prot_out if not r['fuera_de_venezuela'].strip())
ext_cnt = sum(1 for r in prot_out if r['fuera_de_venezuela'].strip())
print(f"\nWrote protologos_nuevos.csv: {len(prot_out)} rows ({ve_cnt} Venezuela, {ext_cnt} fuera_de_venezuela)")
print("  Exact column match with protologos_ubicacion.csv:", list(prot_out[0].keys()) == target_cols)
for r in prot_out[:4]:
    print(f"  VE: {r['nombre_aceptado']} ({r['powo_id']}) | nota={r['nota']}")
