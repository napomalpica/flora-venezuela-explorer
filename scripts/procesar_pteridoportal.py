"""
Procesador de Darwin Core Archive de PteridoPortal (Symbiota) -> CSV para build_web_data.py
===========================================================================================
Lee `occurrences.csv` directamente desde el .zip descargado de PteridoPortal,
detecta codificación (UTF-8 o Windows-1252), normaliza los 24 estados de Venezuela
y cotas altitudinales (0–5000 m), y exporta:
  data-fuentes/adicionales/pteridoportal_venezuela.csv

Regla de calidad (decisión del autor, 2026-12-12: la misma de GBIF, scripts/calidad_gbif.py, evaluada con
los registros de PteridoPortal). El estado de un ejemplar es el de su etiqueta (stateProvince), como antes,
salvo que tenga coordenada y esta caiga a >= 10 km del estado declarado: entonces decide el grupo con sus
pistas («coordenada» -> el estado de la coordenada; «estado_declarado» -> el de la etiqueta; «excluir» -> el
ejemplar no cuenta en nada; pendiente -> no cuenta en ningún estado, pero sigue siendo un ejemplar en
Venezuela). Los ejemplares sin coordenada cuentan por su etiqueta, como hasta ahora. Los cultivados no dan
estado ni altitud de la especie silvestre: sus estados van a la columna «estados_cultivados» (evidencia
«Cultivada · herbario PteridoPortal», hpc). La altitud de la etiqueta no se usa si difiere del modelo de
elevación, queda fuera del nicho de la especie o el conflicto no se resolvió a favor de la coordenada.
"""

import argparse
import csv
import io
import re
import unicodedata
import sys
import zipfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calidad_gbif  # noqa: E402  (regla única de calidad, también para PteridoPortal)
import leer_gbif  # noqa: E402  (lectura única de PteridoPortal)
from territorio import TECHO_ALTITUD_M  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data-fuentes"
OUT_CSV = DATA_DIR / "adicionales" / "pteridoportal_venezuela.csv"

FUENTE_NOMBRE = "PteridoPortal (Herbario)"

ESTADOS_MAP = {
    "AMAZONAS": "AM",
    "TERRITORIO FEDERAL AMAZONAS": "AM",
    "T F AMAZONAS": "AM",
    "RIO NEGRO": "AM",
    "ATURES": "AM",
    "ANZOATEGUI": "AN",
    "ANZOTEGUI": "AN",
    "APURE": "AP",
    "ARAGUA": "AR",
    "BARINAS": "BA",
    "BOLIVAR": "BO",
    "BOLVAR": "BO",
    "CARABOBO": "CA",
    "COJEDES": "CO",
    "DELTA AMACURO": "DA",
    "TERRITORIO FEDERAL DELTA AMACURO": "DA",
    "T F DELTA AMACURO": "DA",
    "DISTRITO CAPITAL": "DF",
    "CAPITAL DISTRICT": "DF",
    "DISTRITO FEDERAL": "DF",
    "FEDERAL DISTRICT": "DF",
    "CARACAS": "DF",
    "VARGAS": "DF",
    "LA GUAIRA": "DF",
    "DEPENDENCIAS FEDERALES": "DE",
    "FEDERAL DEPENDENCIES": "DE",
    "FALCON": "FA",
    "FALCN": "FA",
    "GUARICO": "GU",
    "GURICO": "GU",
    "LARA": "LA",
    "MERIDA": "ME",
    "MRIDA": "ME",
    "MIRANDA": "MI",
    "MONAGAS": "MO",
    "NUEVA ESPARTA": "NE",
    "ISLA DE MARGARITA": "NE",
    "MARGARITA": "NE",
    "PORTUGUESA": "PO",
    "SUCRE": "SU",
    "TACHIRA": "TA",
    "TCHIRA": "TA",
    "TRUJILLO": "TR",
    "YARACUY": "YA",
    "ZULIA": "ZU",
}

ESTADOS_VALIDOS = set(ESTADOS_MAP.values())


def norm_txt(s):
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"[^A-Za-z0-9\s]", " ", s).upper()
    s = re.sub(r"\b(ESTADO|EDO|STATE|PROVINCIA|DEPARTAMENTO|MUNICIPIO|DEL|DE|LA)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def map_state(raw):
    if not raw:
        return None
    raw_up = unicodedata.normalize("NFD", str(raw))
    raw_up = "".join(ch for ch in raw_up if unicodedata.category(ch) != "Mn").upper().strip()
    if raw_up in ESTADOS_VALIDOS:
        return raw_up
    if raw_up in ESTADOS_MAP:
        return ESTADOS_MAP[raw_up]
    cleaned = norm_txt(raw)
    if cleaned in ESTADOS_MAP:
        return ESTADOS_MAP[cleaned]
    for k, sig in ESTADOS_MAP.items():
        if k in raw_up:
            return sig
    return None


def parse_elev(val):
    if val is None or str(val).strip() == "":
        return None
    try:
        v = float(str(val).strip().replace(",", "."))
        if 0 <= v <= TECHO_ALTITUD_M:
            return int(round(v))
    except ValueError:
        pass
    return None


def extract_binomial(row):
    """Binomio de la fila (única definición: leer_gbif.binomio_pteridoportal)."""
    return leer_gbif.binomio_pteridoportal(row)


def find_pterido_zip(custom_path=None):
    if custom_path:
        p = Path(custom_path)
        if p.exists():
            return p
        raise FileNotFoundError(f"No existe el archivo: {p}")

    candidates = []
    for base in (DATA_DIR, ROOT):
        if not base.exists():
            continue
        for zp in sorted(base.glob("*.zip"), key=lambda x: x.stat().st_mtime, reverse=True):
            try:
                with zipfile.ZipFile(zp) as zf:
                    names = {n.lower() for n in zf.namelist()}
                    if "occurrences.csv" in names:
                        candidates.append(zp)
            except Exception:
                continue

    if not candidates:
        raise FileNotFoundError(
            f"No se encontró ningún .zip de PteridoPortal (con occurrences.csv) en {DATA_DIR}.\n"
            f"Copia el .zip descargado a {DATA_DIR} o pasa la ruta con --zip \"RUTA\""
        )
    return candidates[0]


def detect_encoding(zf, inner_name):
    with zf.open(inner_name) as raw:
        sample = raw.read(200_000)
    try:
        sample.decode("utf-8-sig")
        return "utf-8-sig"
    except UnicodeDecodeError:
        return "cp1252"


def main():
    ap = argparse.ArgumentParser(description="Convierte Darwin Core Archive de PteridoPortal a CSV para el portal.")
    ap.add_argument("--zip", dest="zip_path", default=None, help="Ruta opcional al .zip de PteridoPortal")
    args = ap.parse_args()

    zp = find_pterido_zip(args.zip_path)
    print(f"Procesando PteridoPortal desde: {zp}")

    by_species = {}
    total_rows = 0
    kept_rows = 0
    unmapped_states = Counter()
    state_counts = Counter()
    stats = Counter()
    calidad = calidad_gbif.cargar(zp, fuente="pterido")

    for row in leer_gbif.filas_pteridoportal(zp, validar=False):
        total_rows += 1
        country = (row.get("country") or "").strip().upper()
        cc = (row.get("countryCode") or "").strip().upper()
        if country and "VENEZUELA" not in country and cc != "VE":
            continue

        binom = extract_binomial(row)
        if not binom:
            continue

        kept_rows += 1
        key = binom.lower()
        if key not in by_species:
            by_species[key] = {
                "nombre": binom,
                "familias": Counter(),
                "estados": set(),
                "alts": [],
                "n_reg": 0,
                "cultivada_cnt": 0,
                "estados_cult": set(),
            }

        motivos = calidad.motivos(row)
        if "conflicto_estado" in motivos and calidad.decision(row) == "excluir":
            stats["excluidos_no_venezolanos"] += 1   # no es una localidad venezolana: no cuenta en nada
            kept_rows -= 1
            if by_species[key]["n_reg"] == 0:
                del by_species[key]
            continue

        entry = by_species[key]
        entry["n_reg"] += 1

        fam = (row.get("family") or "").strip().upper()
        if fam:
            entry["familias"][fam] += 1

        cultivado = calidad_gbif.es_cultivado(row)
        st_raw = (row.get("stateProvince") or "").strip()
        # Sin estado en su campo: el que la localidad escribe de forma explícita («Estado Mérida: …»)
        en_loc = "" if st_raw else calidad_gbif.estado_en_localidad(row)
        if st_raw or en_loc:
            sig = map_state(st_raw) if st_raw else en_loc
            if sig:
                sig_final = calidad.estado_etiqueta(row, sig)
                if "conflicto_estado" in motivos:
                    stats["conflicto_" + (calidad.decision(row) or "pendiente")] += 1
                elif sig_final != sig:
                    stats["conflicto_coordenada"] += 1
                if sig_final and cultivado:
                    entry["estados_cult"].add(sig_final)
                elif sig_final:
                    entry["estados"].add(sig_final)
                    state_counts[sig_final] += 1
            else:
                unmapped_states[st_raw] += 1

        # Altitud: solo de la planta silvestre y si la regla de calidad no la invalida
        if not cultivado and calidad.altitud_etiqueta_valida(row):
            emin = parse_elev(row.get("minimumElevationInMeters"))
            emax = parse_elev(row.get("maximumElevationInMeters"))
            if emin is not None:
                entry["alts"].append(emin)
            if emax is not None:
                entry["alts"].append(emax)
        elif not cultivado:
            stats["altitud_no_usada"] += 1

        if cultivado:
            entry["cultivada_cnt"] += 1

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    rows_out = []
    with_states = 0
    with_alt = 0

    for entry in sorted(by_species.values(), key=lambda x: x["nombre"]):
        fam = entry["familias"].most_common(1)[0][0] if entry["familias"] else ""
        ests = sorted(entry["estados"])
        if ests:
            with_states += 1
        amin = min(entry["alts"]) if entry["alts"] else ""
        amax = max(entry["alts"]) if entry["alts"] else ""
        if amin != "":
            with_alt += 1
        estatus_orig = "Cultivada" if entry["cultivada_cnt"] == entry["n_reg"] and entry["n_reg"] > 0 else ""

        rows_out.append({
            "nombre": entry["nombre"],
            "familia": fam,
            "estados": " ".join(ests),
            "alt_min": amin,
            "alt_max": amax,
            "habito": "",   # el portal no da la forma de vida (antes se escribía «Hierba» para toda especie)
            "fuente": FUENTE_NOMBRE,
            "n_registros": entry["n_reg"],
            "estatus_origen": estatus_orig,
            "estados_cultivados": " ".join(sorted(entry["estados_cult"])),
            "registros_cultivados": entry["cultivada_cnt"],
        })

    with open(OUT_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["nombre", "familia", "estados", "alt_min", "alt_max", "habito", "fuente", "n_registros", "estatus_origen",
                        "estados_cultivados", "registros_cultivados"],
        )
        w.writeheader()
        w.writerows(rows_out)

    print("\n=== RESUMEN PTERIDOPORTAL (VENEZUELA) ===")
    print(f"Filas leídas en occurrences.csv : {total_rows:,}")
    print(f"Registros con especie válida    : {kept_rows:,}")
    print(f"Especies únicas exportadas      : {len(rows_out):,}")
    print(f"  - Con distribución estadal    : {with_states:,}")
    print(f"  - Con cota altitudinal        : {with_alt:,}")
    print(f"Top 8 estados por registros     : {state_counts.most_common(8)}")
    if unmapped_states:
        print(f"Valores de stateProvince sin mapear (top 10): {unmapped_states.most_common(10)}")
    print(f"Regla de calidad (calidad_gbif.py): {dict(stats)}")
    calidad_gbif.escribir_auditoria(calidad)
    print(f"Archivo generado: {OUT_CSV}")


if __name__ == "__main__":
    main()