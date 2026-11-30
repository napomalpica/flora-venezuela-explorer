"""
Procesador de Darwin Core Archive de PteridoPortal (Symbiota) -> CSV para build_web_data.py
===========================================================================================
Lee `occurrences.csv` directamente desde el .zip descargado de PteridoPortal,
detecta codificación (UTF-8 o Windows-1252), normaliza los 24 estados de Venezuela
y cotas altitudinales (0–5000 m), y exporta:
  data-fuentes/adicionales/pteridoportal_venezuela.csv
"""

import argparse
import csv
import io
import re
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path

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
        if 0 <= v <= 5000:
            return int(round(v))
    except ValueError:
        pass
    return None


def extract_binomial(row):
    gen = (row.get("genus") or "").strip()
    ep = (row.get("specificEpithet") or "").strip().lower()
    if gen and ep and re.match(r"^[A-Za-z\-]+$", gen) and re.match(r"^[a-z\-]{2,}$", ep):
        if ep not in ("sp", "spp", "cf", "aff", "indet"):
            return f"{gen.capitalize()} {ep}"

    sc = (row.get("scientificName") or "").strip()
    if not sc:
        return ""
    parts = [p.strip("(),.;:") for p in sc.split() if p.strip("(),.;:")]
    if len(parts) < 2:
        return ""
    g = parts[0]
    idx = 1
    while idx < len(parts) and parts[idx].lower() in ("x", "×", "cf.", "cf", "aff.", "aff"):
        idx += 1
    if idx >= len(parts):
        return ""
    e = parts[idx].lower()
    if not re.match(r"^[A-Z][a-z\-]{2,}$", g) or not re.match(r"^[a-z\-]{2,}$", e):
        return ""
    if e in ("sp", "spp", "indet", "nov"):
        return ""
    return f"{g} {e}"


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

    with zipfile.ZipFile(zp, "r") as zf:
        occ_name = next(n for n in zf.namelist() if n.lower() == "occurrences.csv")
        enc = detect_encoding(zf, occ_name)
        print(f"Codificación detectada en {occ_name}: {enc}")
        with zf.open(occ_name) as raw:
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding=enc, errors="replace"))
            for row in reader:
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
                    }

                entry = by_species[key]
                entry["n_reg"] += 1

                fam = (row.get("family") or "").strip().upper()
                if fam:
                    entry["familias"][fam] += 1

                st_raw = (row.get("stateProvince") or "").strip()
                if st_raw:
                    sig = map_state(st_raw)
                    if sig:
                        entry["estados"].add(sig)
                        state_counts[sig] += 1
                    else:
                        unmapped_states[st_raw] += 1

                emin = parse_elev(row.get("minimumElevationInMeters"))
                emax = parse_elev(row.get("maximumElevationInMeters"))
                if emin is not None:
                    entry["alts"].append(emin)
                if emax is not None:
                    entry["alts"].append(emax)

                cult = (row.get("cultivationStatus") or "").strip().lower()
                est_m = (row.get("establishmentMeans") or "").strip().lower()
                if cult in ("1", "true", "yes", "cultivated") or "cultiv" in est_m:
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
            "habito": "Hierba",
            "fuente": FUENTE_NOMBRE,
            "n_registros": entry["n_reg"],
            "estatus_origen": estatus_orig,
        })

    with open(OUT_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["nombre", "familia", "estados", "alt_min", "alt_max", "habito", "fuente", "n_registros", "estatus_origen"],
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
    print(f"Archivo generado: {OUT_CSV}")


if __name__ == "__main__":
    main()