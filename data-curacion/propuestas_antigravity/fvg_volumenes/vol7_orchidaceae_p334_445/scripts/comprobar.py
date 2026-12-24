"""
comprobar.py — Validador offline obligatorio para Lote 2 de fvg_volumenes (vol7_orchidaceae_p334_445).
Comprueba sin red:
  1. Columnas exactas en flora_guayana_vol7_2003.csv, lugares_nuevos.csv, dudas.csv, control_generos.csv y puntos_lote1.csv.
  2. pagina_pdf (página impresa) dentro del rango del lote (333-445) y familia = Orchidaceae.
  3. Estados solo AM, BO o DA (una fila por especie, estado y lugar).
  4. Altitudes entre 0 y 3100 m (si presentes) y alt_min <= alt_max.
  5. Sin filas repetidas (misma clave: taxon_impreso, estados, lugar).
  6. Sin 'expected', 'sp. A'/'sp.', 'subsp. A', 'aff.', 'cf.', 'auct. non', 'sensu'.
  7. Cada código de lugar existe en data-curacion/lugares_obras.csv (flora_guayana_vol*),
     o en vol7_orchidaceae_p200_333/lugares_nuevos.csv, o en lugares_nuevos.csv del Lote 2 CON EL MISMO ESTADO.
     Además verifica que ningún código del Lote 1 se repita en lugares_nuevos.csv del Lote 2.
  8. Cada punto propuesto en lugares_nuevos.csv cita al menos 2 gbifID, distancia en km y altitud en m.
  9. Cada taxon_impreso buscado en data-wcvp/wcvp (3).zip (homónimos con autor, no-homónimos sin autor, lista no encontrados sin corregirlos).
 10. Totales por género de control_generos.csv concuerdan con el CSV y con INFORME.md.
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
L1_DIR = os.path.join(os.path.dirname(LOTE_DIR), "vol7_orchidaceae_p200_333")

CSV_NAME = "flora_guayana_vol7_2003.csv"
CSV_COLS = ["pagina_pdf", "taxon_impreso", "estados", "lugar", "alt_min", "alt_max", "familia", "nota"]
LUG_COLS = ["codigo", "nombre_impreso", "estado", "pagina", "especies", "propuesta", "fuente", "nota"]
DUD_COLS = ["pagina", "taxon", "que_pasa", "que_se_hizo"]
CTRL_COLS = ["familia", "genero", "en_clave", "numeradas", "total_impreso", "filas", "diferencia"]
VALID_EST = {"AM", "BO", "DA"}

errors = []
warnings = []

def load_csv(path, expected_cols, required=True):
    if not os.path.exists(path):
        if required:
            errors.append(f"Falta archivo obligatorio: {os.path.basename(path)}")
        return None
    with open(path, encoding="utf-8-sig", newline="") as f:
        lines = [l for l in f if not l.lstrip().startswith("#") and l.strip()]
    rd = csv.DictReader(lines)
    if expected_cols and rd.fieldnames != expected_cols:
        errors.append(f"{os.path.basename(path)}: columnas {rd.fieldnames} != esperadas {expected_cols}")
    return list(rd)

rows = load_csv(os.path.join(LOTE_DIR, CSV_NAME), CSV_COLS, True) or []
lug_new = load_csv(os.path.join(LOTE_DIR, "lugares_nuevos.csv"), LUG_COLS, True) or []
dudas = load_csv(os.path.join(LOTE_DIR, "dudas.csv"), DUD_COLS, True) or []
ctrl = load_csv(os.path.join(LOTE_DIR, "control_generos.csv"), CTRL_COLS, True) or []
pts_l1 = load_csv(os.path.join(LOTE_DIR, "puntos_lote1.csv"), None, True) or []
if len(pts_l1) != 9:
    errors.append(f"puntos_lote1.csv: se esperaban 9 filas (los 9 puntos del Lote 1), hay {len(pts_l1)}")

# Load curated FVG place codes + Lot 1 new place codes
curated_places = collections.defaultdict(set)
with open(os.path.join(BASE, "data-curacion", "lugares_obras.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(l for l in f if not l.lstrip().startswith("#") and l.strip()):
        if r["id_obra"].startswith("flora_guayana_vol"):
            cod = r["lugar"].strip()
            for st in re.findall(r"\b(AM|BO|DA)\b", r["estados"]):
                curated_places[cod].add(st)

l1_places = collections.defaultdict(set)
for r in load_csv(os.path.join(L1_DIR, "lugares_nuevos.csv"), LUG_COLS, True) or []:
    l1_places[r["codigo"].strip()].add(r["estado"].strip())

new_places = collections.defaultdict(set)
for idx, r in enumerate(lug_new, 2):
    cod = r["codigo"].strip()
    st = r["estado"].strip()
    if not cod or st not in VALID_EST:
        errors.append(f"lugares_nuevos.csv:{idx}: codigo vacio o estado invalido ({cod!r}, {st!r})")
    if st in l1_places.get(cod, set()):
        errors.append(f"lugares_nuevos.csv:{idx}: codigo {cod!r} ({st}) repite un codigo ya declarado en Lote 1")
    new_places[cod].add(st)
    if r["propuesta"].strip().lower().startswith("punto"):
        gids = re.findall(r"gbifID=\d+", r["fuente"])
        if len(gids) < 2:
            errors.append(f"lugares_nuevos.csv:{idx} ({cod}): punto propuesto con <2 gbifID en fuente")
        if "km" not in r["fuente"].lower():
            errors.append(f"lugares_nuevos.csv:{idx} ({cod}): falta distancia en km en fuente")
        if " m" not in r["fuente"].lower():
            errors.append(f"lugares_nuevos.csv:{idx} ({cod}): falta altitud en m en fuente")

def strip_taxon_core(s):
    s = re.sub(r"\s+", " ", (s or "").strip())
    if " × " in s and len(s.split()) >= 5 and s.split()[3][0].isupper():
        return s, ""
    m = re.match(r"^([A-Z][a-zëö\-]+)\s+(?:(×)\s*|(x)\s+)?([a-zëö\-]+)\s+(?:.*?\s+)?(subsp\.|var\.|f\.)\s+([a-zëö\-]+)", s)
    if m:
        hx = "×" if (m.group(2) or m.group(3)) else ""
        return f"{m.group(1)} {hx}{m.group(4)} {m.group(5)} {m.group(6)}", s[m.end():].strip()
    m2 = re.match(r"^([A-Z][a-zëö\-]+)\s+(?:(×)\s*|(x)\s+)?([a-zëö\-]+)(.*)$", s)
    if m2:
        hx = "×" if (m2.group(2) or m2.group(3)) else ""
        return f"{m2.group(1)} {hx}{m2.group(4)}", m2.group(5).strip()
    return s, ""

# WCVP lookup
need_cores = {strip_taxon_core(r["taxon_impreso"])[0].lower() for r in rows}
need_queries = set(need_cores)
for c in need_cores:
    c_ascii = c.replace("ë", "e").replace("ö", "o")
    need_queries.update([c.replace("×", "× "), c_ascii, c_ascii.replace("×", "× ")])

wcvp_acc_by_core = collections.defaultdict(set)
wcvp_seen = set()
with zipfile.ZipFile(os.path.join(BASE, "data-wcvp", "wcvp (3).zip")) as zf:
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
not_in_wcvp = set()

for idx, r in enumerate(rows, 2):
    pag_s = r["pagina_pdf"].strip()
    if not pag_s.isdigit() or not (333 <= int(pag_s) <= 445):
        errors.append(f"{CSV_NAME}:{idx}: pagina_pdf fuera de 333-445 ({pag_s!r})")
    tx = r["taxon_impreso"].strip()
    if not tx:
        errors.append(f"{CSV_NAME}:{idx}: taxon_impreso vacio")
        continue
    if re.search(r"\b(expected|sp\.|subsp\.\s+[A-Z]\b|aff\.|cf\.|auct\.?\s*non|sensu)\b", tx, re.I):
        errors.append(f"{CSV_NAME}:{idx}: nombre prohibido en taxon_impreso ({tx!r})")
    st = r["estados"].strip()
    if st not in VALID_EST:
        errors.append(f"{CSV_NAME}:{idx}: estado invalido ({st!r})")
    lug = r["lugar"].strip()
    if lug:
        ok = (st in curated_places.get(lug, set())) or (st in l1_places.get(lug, set())) or (st in new_places.get(lug, set()))
        if not ok:
            errors.append(f"{CSV_NAME}:{idx}: lugar {lug!r} no existe para estado {st} en obras/Lote1/Lote2")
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
    cl = core.lower()
    ca = cl.replace("ë", "e").replace("ö", "o")
    wkey = next((k for k in (cl, cl.replace("×", "× "), ca, ca.replace("×", "× ")) if k in wcvp_seen), None)
    if not wkey:
        not_in_wcvp.add(tx)
    else:
        is_hom = len(wcvp_acc_by_core[wkey]) > 1
        if auth and not is_hom:
            warnings.append(f"{CSV_NAME}:{idx}: autor en nombre no homonimo WCVP ({tx!r})")
        if not auth and is_hom:
            warnings.append(f"{CSV_NAME}:{idx}: falta autor en homonimo WCVP ({tx!r})")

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
print(f"  lugares_nuevos.csv: {len(lug_new)} | dudas.csv: {len(dudas)} | control_generos.csv: {len(ctrl)} | puntos_lote1.csv: {len(pts_l1)}")
print(f"  No encontrados en WCVP ({len(not_in_wcvp)}): {sorted(not_in_wcvp)}")
print(f"  Errores: {len(errors)} | Avisos: {len(warnings)}")
for e in errors:
    print("  ERROR:", e)
for w in warnings[:25]:
    print("  AVISO:", w)
sys.exit(1 if errors else 0)
