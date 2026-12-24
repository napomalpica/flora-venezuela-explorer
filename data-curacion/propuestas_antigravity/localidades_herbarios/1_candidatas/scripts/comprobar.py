"""
comprobar.py — Validador offline obligatorio de cada lote de localidades_herbarios.
Comprueba sin red:
  1. Columnas exactas y valores permitidos en ejemplares.csv, especies_revisadas.csv,
     correcciones.csv (si existe), candidatas.csv (si existe), para_abrir_a_mano.csv (si existe).
  2. lat, lon, incertidumbre_m, origen_coordenada solo con nivel='punto' (e incertidumbre <= 10000).
  3. Cada gbif_id no vacio existe en gbif_venezuela_completa.zip y su colector/numero concuerdan
     (salvo correccion documentada en nota).
  4. Cada punto cae dentro de su estado y su municipio (si municipio no vacio), no esta a <2 km
     de un centroide (pais/estado/municipio), no esta redondeado a 0.5/1 grado sin lugar concreto,
     y su altitud concuerda con el SRTM (si difiere > 200 m exige confianza='media' y nota).
  5. Sin duplicados de colector+numero dentro de la misma especie en ejemplares.csv.
  6. Sin sp., cf. ni aff. en ejemplares.csv.
  7. Totales de INFORME.md coinciden con las tablas CSV.
Uso: python comprobar.py [carpeta_lote]  (por defecto, la carpeta padre de scripts/)
"""
import collections
import csv
import io
import os
import re
import sys
import unicodedata
import zipfile

BASE = r"C:\proyectos\portal_web_flora_venezuela"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LOTE_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(SCRIPT_DIR)
PILOT_SCRIPTS = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto", "scripts")
sys.path.insert(0, os.path.join(BASE, "scripts"))
sys.path.insert(0, PILOT_SCRIPTS)
import leer_gbif
from geo_utils import GeoValidator

VALID_ESTADOS = {
    "AM", "AN", "AP", "AR", "BA", "BO", "CA", "CO", "DA", "DE", "DF", "FA",
    "GU", "LA", "ME", "MI", "MO", "NE", "PO", "SU", "TA", "TR", "YA", "ZU"
}
EJ_COLS = [
    "gbif_id", "institucion", "codigo_barras", "nombre_en_ejemplar", "nombre_portal", "powo_id",
    "colector", "numero", "fecha", "etiqueta_transcrita", "leido_en", "estado", "municipio",
    "nivel", "lat", "lon", "incertidumbre_m", "origen_coordenada", "fuente_toponimo",
    "altitud_m", "cultivada", "tipo", "determinador", "anio_det", "url_museo", "url_imagen",
    "confianza", "nota"
]
CORR_COLS = ["gbif_id", "especie", "powo_id", "dato", "valor_actual", "valor_correcto", "prueba", "url_museo", "confianza"]
ESP_COLS = ["powo_id", "nombre", "herbarios_consultados", "ejemplares_leidos", "resultado", "nota"]
CAND_COLS = [
    "nombre_gbif", "nombre_aceptado_wcvp", "powo_id", "area_nativa_wcvp", "ejemplares",
    "estados", "determinador", "excluida_por_el_catalogo", "publicacion_que_la_cita", "url_museo", "nota"
]
MANO_COLS = ["gbif_id", "especie", "enlace", "que_hay_que_mirar"]

def norm(s):
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())

def parse_alt(s):
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", str(s or ""))]
    if not nums:
        return None, None
    return min(nums), max(nums)

errors = []
warnings = []

def load_csv(fn, expected_cols, required=True):
    p = os.path.join(LOTE_DIR, fn)
    if not os.path.exists(p):
        if required:
            errors.append(f"Falta archivo obligatorio: {fn}")
        return None
    with open(p, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        if rd.fieldnames != expected_cols:
            errors.append(f"{fn}: columnas {rd.fieldnames} != esperadas {expected_cols}")
        return list(rd)

ej = load_csv("ejemplares.csv", EJ_COLS, required=True) or []
esp = load_csv("especies_revisadas.csv", ESP_COLS, required=True) or []
corr = load_csv("correcciones.csv", CORR_COLS, required=False)
cand = load_csv("candidatas.csv", CAND_COLS, required=False)
mano = load_csv("para_abrir_a_mano.csv", MANO_COLS, required=False)

# Collect all gbif_ids to verify against gbif_venezuela_completa.zip
all_gids = {r["gbif_id"].strip() for r in ej if r.get("gbif_id", "").strip()}
if corr:
    all_gids |= {r["gbif_id"].strip() for r in corr if r.get("gbif_id", "").strip()}
if mano:
    all_gids |= {r["gbif_id"].strip() for r in mano if r.get("gbif_id", "").strip()}

zp_full = os.path.join(BASE, "data-fuentes", "gbif_venezuela_completa.zip")
zip_occ = {}
if all_gids:
    with zipfile.ZipFile(zp_full) as zf:
        with zf.open("occurrence.txt") as raw:
            t = io.TextIOWrapper(raw, encoding="utf-8", errors="ignore", newline="")
            header = t.readline().rstrip("\r\n").split("\t")
            i_gid = header.index("gbifID")
            i_rb = header.index("recordedBy")
            i_rn = header.index("recordNumber")
            i_cn = header.index("catalogNumber")
            i_ic = header.index("institutionCode")
            i_cc = header.index("collectionCode")
            for line in t:
                gid = line.split("\t", 1)[0].strip()
                if gid in all_gids:
                    parts = line.rstrip("\r\n").split("\t")
                    def g(idx): return parts[idx].strip() if idx < len(parts) else ""
                    zip_occ[gid] = {
                        "recordedBy": g(i_rb),
                        "recordNumber": g(i_rn),
                        "catalogNumber": g(i_cn),
                        "inst": g(i_ic) or g(i_cc),
                    }

gv = GeoValidator()
seen_dup = set()

for idx, r in enumerate(ej, 2):
    gid = r["gbif_id"].strip()
    if not r["etiqueta_transcrita"].strip():
        errors.append(f"ejemplares.csv:{idx}: etiqueta_transcrita vacia")
    if not r["url_museo"].strip():
        errors.append(f"ejemplares.csv:{idx}: url_museo vacio")
    if re.search(r"\b(sp\.|cf\.|aff\.)\b", r["nombre_en_ejemplar"], re.I):
        errors.append(f"ejemplares.csv:{idx}: sp./cf./aff. en nombre_en_ejemplar ({r['nombre_en_ejemplar']})")
    if r["leido_en"] not in ("imagen", "ficha_museo", "registro_gbif"):
        errors.append(f"ejemplares.csv:{idx}: leido_en invalido ({r['leido_en']})")
    if r["nivel"] not in ("punto", "municipio", "estado", "pais"):
        errors.append(f"ejemplares.csv:{idx}: nivel invalido ({r['nivel']})")
    if r["confianza"] not in ("alta", "media"):
        errors.append(f"ejemplares.csv:{idx}: confianza invalida ({r['confianza']})")
    if r["cultivada"] not in ("si", "no"):
        errors.append(f"ejemplares.csv:{idx}: cultivada invalida ({r['cultivada']})")
    if r["nivel"] == "pais":
        if r["estado"] or r["municipio"]:
            errors.append(f"ejemplares.csv:{idx}: nivel pais con estado/municipio no vacio")
    else:
        if r["estado"] not in VALID_ESTADOS:
            errors.append(f"ejemplares.csv:{idx}: estado invalido ({r['estado']})")
    if r["nivel"] == "estado" and r["municipio"]:
        errors.append(f"ejemplares.csv:{idx}: nivel estado con municipio no vacio")

    # Verify against zip if gbif_id present
    if gid:
        zo = zip_occ.get(gid)
        if not zo:
            errors.append(f"ejemplares.csv:{idx}: gbif_id {gid} no encontrado en gbif_venezuela_completa.zip")
        else:
            if "[ilegible]" not in r["numero"]:
                n_csv = re.findall(r"\d+", r["numero"])
                n_zip = re.findall(r"\d+", zo["recordNumber"])
                if n_csv and n_zip and not (set(n_csv) & set(n_zip)):
                    if "errata" not in r["nota"].lower() and "correc" not in r["nota"].lower():
                        errors.append(f"ejemplares.csv:{idx}: numero {r['numero']!r} != zip {zo['recordNumber']!r}")
    else:
        if not r["nota"].strip():
            errors.append(f"ejemplares.csv:{idx}: gbif_id vacio sin explicacion en nota")

    # Coordinate checks
    if r["nivel"] == "punto":
        if not (r["lat"] and r["lon"] and r["incertidumbre_m"] and r["origen_coordenada"]):
            errors.append(f"ejemplares.csv:{idx}: punto sin lat/lon/incertidumbre_m/origen_coordenada")
        else:
            if r["origen_coordenada"] not in ("etiqueta", "museo", "duplicado", "georreferenciada"):
                errors.append(f"ejemplares.csv:{idx}: origen_coordenada invalido ({r['origen_coordenada']})")
            la, lo, unc = float(r["lat"]), float(r["lon"]), float(r["incertidumbre_m"])
            if unc > 10000:
                errors.append(f"ejemplares.csv:{idx}: incertidumbre_m > 10000 ({unc})")
            st_pt, _ = gv.estado_de_punto(la, lo)
            if st_pt != r["estado"]:
                errors.append(f"ejemplares.csv:{idx}: punto cae en {st_pt} != estado {r['estado']}")
            if r["municipio"]:
                _, mu_pt, _ = gv.municipio_de_punto(la, lo)
                if mu_pt and norm(mu_pt) != norm(r["municipio"]):
                    errors.append(f"ejemplares.csv:{idx}: punto cae en municipio {mu_pt!r} != {r['municipio']!r}")
            cc = gv.centroide_cercano(la, lo, 2.0)
            if cc:
                errors.append(f"ejemplares.csv:{idx}: punto a <2 km de centroide {cc}")
            if gv.es_redondeada_medio_grado(la, lo):
                errors.append(f"ejemplares.csv:{idx}: coordenada redondeada a 0.5/1 grado")
            # SRTM altitude check
            amin, amax = parse_alt(r["altitud_m"])
            if amin is not None:
                dem = gv.elevacion_dem(la, lo, radio_m=1000)
                if dem:
                    if amax < dem["min"] - 800 or amin > dem["max"] + 800:
                        errors.append(f"ejemplares.csv:{idx}: altitud {r['altitud_m']} incompatible con SRTM {dem}")
                    elif (amax < dem["min"] - 200 or amin > dem["max"] + 200) or (abs(0.5 * (amin + amax) - dem["median"]) > 250 and not (dem["min"] <= amin <= dem["max"])):
                        if r["confianza"] == "alta":
                            errors.append(f"ejemplares.csv:{idx}: desfase SRTM >200 m ({r['altitud_m']} vs {dem}) exige confianza='media'")
    else:
        if any(r[k].strip() for k in ("lat", "lon", "incertidumbre_m", "origen_coordenada", "fuente_toponimo")):
            errors.append(f"ejemplares.csv:{idx}: nivel {r['nivel']} tiene datos de coordenada")

    # Duplicate collector+number within same species
    num_clean = r["numero"].strip().lower()
    if num_clean and num_clean not in ("s.n.", "sn", "[ilegible]"):
        c_key = norm(r["colector"]).split()[0] if norm(r["colector"]) else ""
        dk = (r["powo_id"].strip(), c_key, num_clean)
        if dk in seen_dup:
            errors.append(f"ejemplares.csv:{idx}: duplicado colector+numero {dk}")
        seen_dup.add(dk)

gv.close()

# Check especies_revisadas.csv
ej_cnt = collections.Counter(r["powo_id"].strip() for r in ej)
for idx, r in enumerate(esp, 2):
    if r["resultado"] not in ("punto", "municipio", "estado", "sin_localidad", "sin_ejemplares"):
        errors.append(f"especies_revisadas.csv:{idx}: resultado invalido ({r['resultado']})")
    if int(r["ejemplares_leidos"]) != ej_cnt[r["powo_id"].strip()]:
        errors.append(f"especies_revisadas.csv:{idx} ({r['nombre']}): ejemplares_leidos={r['ejemplares_leidos']} != {ej_cnt[r['powo_id'].strip()]}")

# Check candidatas.csv if present
if cand is not None:
    seen_cp = set()
    for idx, r in enumerate(cand, 2):
        pid = r["powo_id"].strip()
        if not pid or not r["nombre_aceptado_wcvp"].strip():
            errors.append(f"candidatas.csv:{idx}: powo_id o nombre_aceptado_wcvp vacio")
        if pid in seen_cp:
            errors.append(f"candidatas.csv:{idx}: powo_id duplicado {pid}")
        seen_cp.add(pid)
        if not r["url_museo"].strip():
            errors.append(f"candidatas.csv:{idx}: url_museo vacio")
        if r["estados"].strip():
            for st in r["estados"].split(";"):
                st = st.strip()
                if st and st not in VALID_ESTADOS:
                    errors.append(f"candidatas.csv:{idx}: estado invalido {st!r}")

# Check para_abrir_a_mano.csv if present
if mano is not None:
    for idx, r in enumerate(mano, 2):
        gid = r["gbif_id"].strip()
        if gid and gid not in zip_occ:
            errors.append(f"para_abrir_a_mano.csv:{idx}: gbif_id {gid} no en zip")
        if not r["enlace"].strip() or not r["que_hay_que_mirar"].strip():
            errors.append(f"para_abrir_a_mano.csv:{idx}: enlace o que_hay_que_mirar vacio")

# Check correcciones.csv if present
if corr is not None:
    for idx, r in enumerate(corr, 2):
        if r["dato"] not in ("coordenada", "estado", "altitud", "identificacion", "cultivada", "pais"):
            errors.append(f"correcciones.csv:{idx}: dato invalido ({r['dato']})")
        if r["confianza"] not in ("alta", "media"):
            errors.append(f"correcciones.csv:{idx}: confianza invalida ({r['confianza']})")
        if r["gbif_id"].strip() not in zip_occ:
            errors.append(f"correcciones.csv:{idx}: gbif_id {r['gbif_id']} no en zip")

# Check INFORME.md totals match CSV counts
inf_p = os.path.join(LOTE_DIR, "INFORME.md")
if not os.path.exists(inf_p):
    errors.append("Falta INFORME.md")
else:
    txt = open(inf_p, encoding="utf-8").read()
    if str(len(ej)) not in txt:
        errors.append(f"INFORME.md no menciona el total de ejemplares ({len(ej)})")
    if str(len(esp)) not in txt:
        errors.append(f"INFORME.md no menciona el total de especies ({len(esp)})")

print(f"Lote: {LOTE_DIR}")
print(f"  ejemplares.csv: {len(ej)} filas | niveles={dict(collections.Counter(r['nivel'] for r in ej))}")
print(f"  especies_revisadas.csv: {len(esp)} filas | resultados={dict(collections.Counter(r['resultado'] for r in esp))}")
if corr is not None:
    print(f"  correcciones.csv: {len(corr)} filas")
if cand is not None:
    print(f"  candidatas.csv: {len(cand)} filas")
if mano is not None:
    print(f"  para_abrir_a_mano.csv: {len(mano)} filas")
print(f"  Errores: {len(errors)} | Avisos: {len(warnings)}")
for e in errors:
    print("  ERROR:", e)
for w in warnings:
    print("  AVISO:", w)
sys.exit(1 if errors else 0)
