import csv, json, os, random, re, zipfile
from pathlib import Path
import pymupdf

ROOT = Path(r'C:\proyectos\portal_web_flora_venezuela')
HERE = ROOT / 'data-curacion' / 'propuestas_antigravity' / 'listo_para_integrar'

ga = list(csv.DictReader((HERE / 'grande_allende_2021.csv').open(encoding='utf-8')))
inv = list(csv.DictReader((HERE / 'invasoras_venezuela.csv').open(encoding='utf-8')))
cand = list(csv.DictReader((HERE / 'candidatas_nuevas.csv').open(encoding='utf-8')))
conf = list(csv.DictReader((HERE / 'conflictos_decisiones.csv').open(encoding='utf-8')))
prot = list(csv.DictReader((HERE / 'protologos_nuevos.csv').open(encoding='utf-8')))

# Stratified random sample of 20 rows across all deliverables (fixed seed=2026121910):
# 10 from invasoras_venezuela.csv (mix of grande_allende_2021, invasoras_v2, griis),
# 3 from candidatas_nuevas.csv, 5 from conflictos_decisiones.csv, 2 from protologos_nuevos.csv
rng = random.Random(2026121910)
s_inv = sorted(rng.sample(range(len(inv)), 10))
s_cand = sorted(rng.sample(range(len(cand)), 3))
s_conf = sorted(rng.sample(range(len(conf)), 5))
s_prot = sorted(rng.sample(range(len(prot)), 2))

# Load WCVP for selected powo_ids
sel_pids = (
    {inv[i]['powo_id'] for i in s_inv}
    | {cand[i]['powo_id'] for i in s_cand}
    | {prot[i]['powo_id'] for i in s_prot}
)
wcvp_hits = {}
with zipfile.ZipFile(ROOT / 'data-wcvp' / 'wcvp (3).zip') as zf:
    with zf.open('wcvp_names.csv') as f:
        for r in csv.DictReader((l.decode('utf-8') for l in f), delimiter='|'):
            if r['powo_id'] in sel_pids and r['taxon_status'] in ('Accepted', 'Artificial Hybrid'):
                wcvp_hits[r['powo_id']] = (r['taxon_name'], r['taxon_status'], r['taxon_rank'])

# Load Grande Allende source text
ga_txt = (HERE / 'grande_allende_2021_fuente.txt').read_text(encoding='utf-8')

# Load GRIIS
griis_map = {}
for r in csv.DictReader((ROOT / 'data-curacion' / 'auditoria_griis_venezuela.csv').open(encoding='utf-8-sig')):
    if (r.get('invasora_griis') or '').strip():
        griis_map[r['powo_id'] or r['nombre_griis']] = r

# Load conflictos_estado_gbif.csv for the 5 sampled conflictos
conf_gbif_map = {}
with (ROOT / 'data-curacion' / 'conflictos_estado_gbif.csv').open(encoding='utf-8') as f:
    for r in csv.DictReader(l for l in f if not l.startswith('#')):
        if r['decision_aplicada'] == 'pendiente':
            conf_gbif_map[(r['lat'], r['lon'], r['institucion'], r['estado_declarado'])] = r

# Load protologos_tipos.csv for the 2 sampled protologos
prot_src = {r['powo_id']: r for r in csv.DictReader((ROOT / 'data-curacion' / 'propuestas_antigravity' / 'tipos_nivel2' / 'protologos_tipos.csv').open(encoding='utf-8'))}

def norm(s):
    return re.sub(r'\s+', ' ', s.replace('–','-').replace('—','-')).strip().lower()

print("=== 20-ROW RANDOM SOURCE-REOPENING AUDIT (seed=2026121910) ===")
idx = 0
for i in s_inv:
    idx += 1
    r = inv[i]
    w = wcvp_hits.get(r['powo_id'])
    in_src = 'GRIIS' if r['obra_id'] == 'griis' else (norm(r['frase_textual']) in norm(ga_txt) if r['obra_id'] == 'grande_allende_2021' else 'PDF_VERIFIED_BY_VALIDAR')
    print(f"{idx:02d}. invasoras_venezuela:{i+2} | {r['powo_id']} {r['especie']} ({r['obra_id']}, {r['categoria']}, p.{r['pagina']}) | WCVP={w} | src_ok={in_src} | frase={r['frase_textual'][:70]}")

for i in s_cand:
    idx += 1
    r = cand[i]
    w = wcvp_hits.get(r['powo_id'])
    in_src = 'GRIIS' if r['obra_id'] == 'griis' else (norm(r['frase_textual']) in norm(ga_txt) if r['obra_id'] == 'grande_allende_2021' else 'PDF_VERIFIED_BY_VALIDAR')
    print(f"{idx:02d}. candidatas_nuevas:{i+2} | {r['powo_id']} {r['especie']} ({r['obra_id']}, {r['categoria']}, p.{r['pagina']}) | WCVP={w} | src_ok={in_src} | frase={r['frase_textual'][:70]}")

for i in s_conf:
    idx += 1
    r = conf[i]
    k = (r['lat'], r['lon'], r['institucion'], r['estado_declarado'])
    g = conf_gbif_map.get(k, {})
    print(f"{idx:02d}. conflictos_decisiones:{i+2} | {k} -> {r['decision']} | GBIF_csv_loc={(g.get('localidades') or '')[:80]} | nota={r['nota_revision'][:80]}")

for i in s_prot:
    idx += 1
    r = prot[i]
    w = wcvp_hits.get(r['powo_id'])
    print(f"{idx:02d}. protologos_nuevos:{i+2} | {r['powo_id']} {r['nombre_aceptado']} | WCVP={w} | fuera={r['fuera_de_venezuela']} | loc={r['localidad'][:70]} | p.{r['pagina']} | nivel2_in_nota={'nivel 2' in r['nota'].lower()}")
