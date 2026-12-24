"""
comprobar.py — Validador offline obligatorio para lotes de fvg_volumenes (Tarea 13).
Comprueba sin red:
  1. Columnas exactas en flora_guayana_vol7_2003.csv, lugares_nuevos.csv, dudas.csv, control_generos.csv.
  2. pagina_pdf (página impresa) dentro del rango del lote (200-333) y familia = Orchidaceae.
  3. Estados solo AM, BO o DA (una fila por especie, estado y lugar).
  4. Altitudes entre 0 y 3100 m (si presentes) y alt_min <= alt_max.
  5. Sin filas repetidas (misma clave: taxon_impreso, estados, lugar).
  6. Sin 'expected', 'sp. A'/'sp.', 'aff.', 'cf.', 'auct. non', 'sensu'.
  7. Cada código de lugar existe en data-curacion/lugares_obras.csv (flora_guayana_vol*) CON EL MISMO ESTADO,
     o está declarado en lugares_nuevos.csv con el mismo estado.
  8. Cada taxon_impreso buscado en data-wcvp/wcvp (3).zip:
     - lista los que no estén en WCVP (sin corregirlos);
     - avisa si lleva autor un nombre que NO es homónimo en WCVP o si falta autor en un homónimo.
  9. Totales por género de control_generos.csv concuerdan con las filas del CSV y con INFORME.md.
"""
import collections
import csv
import io
import os
import re
import sys
import zipfile

BASE = r"C:\proyectos\portal_web_flora_venezuela"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LOTE_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(SCRIPT_DIR)

CSV_NAME = "flora_guayana_vol7_2003.csv"
CSV_COLS = ["pagina_pdf", "taxon_impreso", "estados", "lugar", "alt_min", "alt_max", "familia", "nota"]
LUG_COLS = ["codigo", "nombre_impreso", "estado", "pagina", "especies", "propuesta", "fuente", "nota"]
DUD_COLS = ["pagina", "taxon", "que_pasa", "que_se_hizo"]
CTRL_COLS = ["familia", "genero", "en_clave", "numeradas", "total_impreso", "filas", "diferencia"]
VALID_EST = {"AM", "BO", "DA"}

errors = []
warnings = []

def load_csv(fn, expected_cols, required=True):
    p = os.path.join(LOTE_DIR, fn)
    if not os.path.exists(p):
        if required:
            errors.append(f"Falta archivo obligatorio: {fn}")
        return None
    with open(p, encoding="utf-8-sig", newline="") as f:
        lines = [l for l in f if not l.lstrip().startswith("#") and l.strip()]
    rd = csv.DictReader(lines)
    if rd.fieldnames != expected_cols:
        errors.append(f"{fn}: columnas {rd.fieldnames} != esperadas {expected_cols}")
    return list(rd)

rows = load_csv(CSV_NAME, CSV_COLS, required=True) or []
lug_new = load_csv("lugares_nuevos.csv", LUG_COLS, required=True) or []
dudas = load_csv("dudas.csv", DUD_COLS, required=True) or []
ctrl = load_csv("control_generos.csv", CTRL_COLS, required=True) or []

# Load curated FVG place codes with their allowed states from data-curacion/lugares_obras.csv
curated_places = collections.defaultdict(set)
with open(os.path.join(BASE, "data-curacion", "lugares_obras.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(l for l in f if not l.lstrip().startswith("#") and l.strip()):
        if r["id_obra"].startswith("flora_guayana_vol"):
            cod = r["lugar"].strip()
            for st in re.findall(r"\b(AM|BO|DA)\b", r["estados"]):
                curated_places[cod].add(st)

new_places = collections.defaultdict(set)
for idx, r in enumerate(lug_new, 2):
    cod = r["codigo"].strip()
    st = r["estado"].strip()
    if not cod or st not in VALID_EST:
        errors.append(f"lugares_nuevos.csv:{idx}: codigo vacio o estado invalido ({cod!r}, {st!r})")
    new_places[cod].add(st)

def strip_taxon_core(s):
    s = re.sub(r"\s+", " ", (s or "").strip())
    m = re.match(r"^([A-Z][a-zë\-]+)\s+(?:([×x])\s*)?([a-zë\-]+)\s+(?:.*?\s+)?(subsp\.|var\.|f\.)\s+([a-zë\-]+)", s)
    if m:
        hx = "×" if m.group(2) else ""
        return f"{m.group(1)} {hx}{m.group(3)} {m.group(4)} {m.group(5)}", s[m.end():].strip()
    m2 = re.match(r"^([A-Z][a-zë\-]+)\s+(?:([×x])\s*)?([a-zë\-]+)(.*)$", s)
    if m2:
        hx = "×" if m2.group(2) else ""
        return f"{m2.group(1)} {hx}{m2.group(3)}", m2.group(4).strip()
    return s, ""

# Load WCVP index for all taxa in rows (check literal + standard hybrid/diaeresis normalization)
need_cores = {strip_taxon_core(r["taxon_impreso"])[0].lower() for r in rows}
need_queries = set(need_cores)
for c in need_cores:
    need_queries.add(c.replace("×", "× "))
    need_queries.add(c.replace("ë", "e"))
    need_queries.add(c.replace("ë", "e").replace("×", "× "))
wcvp_acc_by_core = collections.defaultdict(set)
wcvp_seen = set()
wcvp_zip = os.path.join(BASE, "data-wcvp", "wcvp (3).zip")
with zipfile.ZipFile(wcvp_zip) as zf:
    with zf.open("wcvp_names.csv") as raw:
        t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
        for r in csv.DictReader(t, delimiter="|"):
            tn = r["taxon_name"].strip().lower()
            if tn in need_queries:
                wcvp_seen.add(tn)
                acc = r["accepted_plant_name_id"].strip()
                if acc:
                    wcvp_acc_by_core[tn].add(acc)

seen_rows = set()
filas_by_gen = collections.Counter()
taxa_by_gen = collections.defaultdict(set)
not_in_wcvp = set()

for idx, r in enumerate(rows, 2):
    pag_s = r["pagina_pdf"].strip()
    if not pag_s.isdigit() or not (200 <= int(pag_s) <= 333):
        errors.append(f"{CSV_NAME}:{idx}: pagina_pdf fuera de 200-333 ({pag_s!r})")
    tx = r["taxon_impreso"].strip()
    if not tx:
        errors.append(f"{CSV_NAME}:{idx}: taxon_impreso vacio")
        continue
    if re.search(r"\b(expected|sp\.|aff\.|cf\.|auct\.?\s*non|sensu)\b", tx, re.I):
        errors.append(f"{CSV_NAME}:{idx}: nombre prohibido en taxon_impreso ({tx!r})")
    st = r["estados"].strip()
    if st not in VALID_EST:
        errors.append(f"{CSV_NAME}:{idx}: estado invalido ({st!r}); debe ser AM, BO o DA")
    lug = r["lugar"].strip()
    if lug:
        ok_cur = st in curated_places.get(lug, set())
        ok_new = st in new_places.get(lug, set())
        if not ok_cur and not ok_new:
            errors.append(f"{CSV_NAME}:{idx}: lugar {lug!r} no existe para estado {st} ni en lugares_obras.csv ni en lugares_nuevos.csv")
    amin_s, amax_s = r["alt_min"].strip(), r["alt_max"].strip()
    if amin_s or amax_s:
        if not (amin_s.isdigit() and amax_s.isdigit()):
            errors.append(f"{CSV_NAME}:{idx}: altitud no numerica ({amin_s!r}, {amax_s!r})")
        else:
            a1, a2 = int(amin_s), int(amax_s)
            if not (0 <= a1 <= 3100 and 0 <= a2 <= 3100) or a1 > a2:
                errors.append(f"{CSV_NAME}:{idx}: altitud fuera de 0-3100 o min>max ({a1}-{a2})")
    if r["familia"].strip() != "Orchidaceae":
        errors.append(f"{CSV_NAME}:{idx}: familia != Orchidaceae ({r['familia']!r})")
    dup_key = (tx, st, lug)
    if dup_key in seen_rows:
        errors.append(f"{CSV_NAME}:{idx}: fila repetida {dup_key}")
    seen_rows.add(dup_key)

    core, auth = strip_taxon_core(tx)
    gen = core.split()[0]
    filas_by_gen[gen] += 1
    taxa_by_gen[gen].add(core)
    core_l = core.lower()
    wkey = next((k for k in (core_l, core_l.replace("×", "× "), core_l.replace("ë", "e"), core_l.replace("ë", "e").replace("×", "× ")) if k in wcvp_seen), None)
    if not wkey:
        not_in_wcvp.add(tx)
    else:
        is_hom = len(wcvp_acc_by_core[wkey]) > 1
        if auth and not is_hom:
            warnings.append(f"{CSV_NAME}:{idx}: autor en nombre no homonimo WCVP ({tx!r})")
        if not auth and is_hom:
            warnings.append(f"{CSV_NAME}:{idx}: falta autor en homonimo WCVP ({tx!r})")

# Check control_generos.csv consistency
ctrl_gens = set()
for idx, r in enumerate(ctrl, 2):
    g = r["genero"].strip()
    ctrl_gens.add(g)
    f_ctrl = int(r["filas"]) if r["filas"].strip().isdigit() else -1
    if f_ctrl != filas_by_gen[g]:
        errors.append(f"control_generos.csv:{idx} ({g}): filas={f_ctrl} != CSV {filas_by_gen[g]}")
for g in filas_by_gen:
    if g not in ctrl_gens:
        errors.append(f"Genero {g} presente en CSV pero ausente en control_generos.csv")

# Check INFORME.md
inf_p = os.path.join(LOTE_DIR, "INFORME.md")
if not os.path.exists(inf_p):
    errors.append("Falta INFORME.md")
else:
    txt = open(inf_p, encoding="utf-8").read()
    if str(len(rows)) not in txt:
        errors.append(f"INFORME.md no menciona el total de filas ({len(rows)})")
    uniq_sp = len({strip_taxon_core(r["taxon_impreso"])[0] for r in rows})
    if str(uniq_sp) not in txt:
        errors.append(f"INFORME.md no menciona el total de taxones ({uniq_sp})")

uniq_taxa = sorted({strip_taxon_core(r["taxon_impreso"])[0] for r in rows})
print(f"Lote: {LOTE_DIR}")
print(f"  {CSV_NAME}: {len(rows)} filas | {len(uniq_taxa)} taxones unicos | {len(filas_by_gen)} generos | estados={dict(collections.Counter(r['estados'] for r in rows))}")
print(f"  lugares_nuevos.csv: {len(lug_new)} | dudas.csv: {len(dudas)} | control_generos.csv: {len(ctrl)}")
print(f"  No encontrados en WCVP ({len(not_in_wcvp)}): {sorted(not_in_wcvp)}")
print(f"  Errores: {len(errors)} | Avisos: {len(warnings)}")
for e in errors:
    print("  ERROR:", e)
for w in warnings[:25]:
    print("  AVISO:", w)
sys.exit(1 if errors else 0)
