# -*- coding: utf-8 -*-
"""
Integra el lote nuevo de data-fuentes/regionales/pdfs_flora_venezuela/:
  - 6 inventarios regionales nuevos (#03, #09, #29, #30, #32, #39)
  - Flora of Guaramacal: Monocotyledons (Dorr, 2014) (#40)
  - Checklist of the Plants of the Guiana Shield (Funk et al., 2007) (#01, solo AM/BO/DA)
  - Mueve los 2 textos históricos (#24 y #35) a biblioteca_referencia/
"""

import csv
import io
import re
import shutil
import zipfile
from pathlib import Path
import pymupdf

ROOT = Path(__file__).resolve().parent.parent
REG_DIR = ROOT / "data-fuentes" / "regionales"
PDF_NEW_DIR = REG_DIR / "pdfs_flora_venezuela"
CSV_DIR = REG_DIR / "csv"
CATALOGO_CSV = REG_DIR / "catalogo_obras.csv"
BIB_REF_DIR = ROOT / "biblioteca_referencia"
WCVP_DIR = ROOT / "data-wcvp"

RE_BINOMIAL = re.compile(r"\b([A-Z][a-z]{2,})\s+([a-z][a-z\-]{2,})\b")
RE_DOUBTFUL = re.compile(r"\b(sp\.|spp\.|cf\.|aff\.|indet\.)\b", re.IGNORECASE)
RE_VEN_GUIANA = re.compile(r"\b(AM|BO|DA)\b")


def load_wcvp_binomials():
    zips = sorted(WCVP_DIR.glob("*.zip"))
    if not zips:
        raise FileNotFoundError(f"No se encontró ZIP de WCVP en {WCVP_DIR}")
    bino_set = set()
    with zipfile.ZipFile(zips[-1], "r") as zf:
        member = next(n for n in zf.namelist() if n.endswith("wcvp_names.csv"))
        with zf.open(member) as raw:
            rdr = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", errors="replace"), delimiter="|")
            for row in rdr:
                g = (row.get("genus") or "").strip()
                s = (row.get("species") or "").strip()
                if g and s:
                    bino_set.add(f"{g} {s}")
    return bino_set


def extract_binomials_from_pdf(pdf_path: Path, valid_binos: set, start_page=0, end_page=None, require_ven_guiana=False):
    found = set()
    doc = pymupdf.open(pdf_path)
    last = min(end_page, len(doc)) if end_page else len(doc)

    for pi in range(start_page, last):
        txt = re.sub(r"-\s*\n\s*", "", doc[pi].get_text())
        for line in txt.splitlines():
            if RE_DOUBTFUL.search(line):
                continue
            if require_ven_guiana and not RE_VEN_GUIANA.search(line):
                continue
            for g, s in RE_BINOMIAL.findall(line):
                cand = f"{g} {s}"
                if cand in valid_binos:
                    found.add(cand)
    doc.close()
    return sorted(found)


OBRAS_NUEVAS = [
    {
        "pattern": "OA_2004_Composición florística y abundancia*",
        "id_obra": "bosque_deciduo_lopez_ramirez_2004",
        "titulo": "Composición florística y abundancia de las especies en un remanente de bosque deciduo secundario",
        "autores": "López, M. J., & Ramírez, N.",
        "anio": "2004",
        "categoria": "Inventario regional",
        "estados": "DF MI",
        "alt_min": "850",
        "alt_max": "1100",
        "area_geografica": "Arboretum Escuela de Biología UCV, Caracas (Distrito Capital / Miranda)",
        "cita_completa": "López, M. J., & Ramírez, N. (2004). Composición florística y abundancia de las especies en un remanente de bosque deciduo secundario. Acta Biológica Venezuelica, 24(2), 29–71.",
    },
    {
        "pattern": "OA_2008_FLORA Y VEGETACIÓN DE LA CUENCA ALTA DEL RÍO ARAGUA*",
        "id_obra": "cuenca_alta_rio_aragua_calzadilla_2008",
        "titulo": "Flora y vegetación de la cuenca alta del río Aragua, municipio Piar, estado Monagas, Venezuela",
        "autores": "Calzadilla, J. J., & Lárez, A.",
        "anio": "2008",
        "categoria": "Inventario regional",
        "estados": "MO",
        "alt_min": "400",
        "alt_max": "1400",
        "area_geografica": "Cuenca alta del río Aragua, municipio Piar, estado Monagas",
        "cita_completa": "Calzadilla, J. J., & Lárez, A. (2008). Flora y vegetación de la cuenca alta del río Aragua, municipio Piar, estado Monagas, Venezuela. Acta Botánica Venezuelica, 31(1), 251–272.",
    },
    {
        "pattern": "OA_2016_Characterization of a Sphagnum*",
        "id_obra": "turbera_sphagnum_merida_acero_2016",
        "titulo": "Caracterización de una turbera de Sphagnum L. asociada al bosque montano en Mérida, Venezuela",
        "autores": "Acero-Rodríguez, M., & León Vargas, Y.",
        "anio": "2016",
        "categoria": "Inventario regional",
        "estados": "ME",
        "alt_min": "2000",
        "alt_max": "2600",
        "area_geografica": "Turbera de Sphagnum en bosque montano, estado Mérida",
        "cita_completa": "Acero-Rodríguez, M., & León Vargas, Y. (2016). Caracterización de una turbera de Sphagnum L. asociada al bosque montano en Mérida, Venezuela. Acta Botánica Venezuelica, 39(2), 204–230.",
    },
    {
        "pattern": "OA_2017_CARACTERIZACIÓN FLORÍSTICA Y ESTRUCTURAL DEL BOSQUE SEMICADUCIFOLIO*",
        "id_obra": "la_increible_el_callao_diaz_2017",
        "titulo": "Caracterización florística y estructural del bosque semicaducifolio 'La Increíble 6', al noreste de El Callao, estado Bolívar, Venezuela",
        "autores": "Díaz, W. A., Fernández, V., & Toledo, A.",
        "anio": "2017",
        "categoria": "Inventario regional",
        "estados": "BO",
        "alt_min": "150",
        "alt_max": "350",
        "area_geografica": "Bosque semicaducifolio La Increíble 6, El Callao, estado Bolívar",
        "cita_completa": "Díaz, W. A., Fernández, V., & Toledo, A. (2017). Caracterización florística y estructural del bosque semicaducifolio 'La Increíble 6', al noreste de El Callao, estado Bolívar, Venezuela. Acta Botánica Venezuelica, 40(1), 11–38.",
    },
    {
        "pattern": "OA_2018_COMPOSICIÓN FLORÍSTICA Y ESTRUCTURA DEL BOSQUE SEMIDECIDUO DE LA VILLA*",
        "id_obra": "villa_universitaria_trujillo_angel_2018",
        "titulo": "Composición florística y estructura del bosque semideciduo de la Villa Universitaria, Núcleo Rafael Rangel – ULA, Trujillo",
        "autores": "Angel, M., Álvarez, C., Bermúdez, A., & Robles, M.",
        "anio": "2018",
        "categoria": "Inventario regional",
        "estados": "TR",
        "alt_min": "700",
        "alt_max": "1000",
        "area_geografica": "Villa Universitaria NURR-ULA, estado Trujillo",
        "cita_completa": "Angel, M., Álvarez, C., Bermúdez, A., & Robles, M. (2018). Composición florística y estructura del bosque semideciduo de la Villa Universitaria, Núcleo Rafael Rangel – Universidad de Los Andes, Trujillo. Acta Botánica Venezuelica, 41(1), 111–144.",
    },
    {
        "pattern": "OA_2025_COMPOSICIÓN FLORÍSTICA Y ESTRUCTURA DE COMUNIDADES BOSCOSAS*",
        "id_obra": "desembocadura_rio_yaracuy_2025",
        "titulo": "Composición florística y estructura de comunidades boscosas en la desembocadura del río Yaracuy en el mar Caribe",
        "autores": "Díaz, W. A. et al.",
        "anio": "2025",
        "categoria": "Inventario regional",
        "estados": "YA CA",
        "alt_min": "0",
        "alt_max": "50",
        "area_geografica": "Desembocadura del río Yaracuy, costa Caribe (Yaracuy / Carabobo)",
        "cita_completa": "Composición florística y estructura de comunidades boscosas en la desembocadura del río Yaracuy en el mar Caribe. (2025). Acta Biológica Venezuelica, 45(1) Complemento, 113–117.",
    },
    {
        "pattern": "SCB100*",
        "id_obra": "guaramacal_monocot_dorr_2014",
        "titulo": "Flora of Guaramacal (Venezuela): Monocotyledons",
        "autores": "Dorr, L. J.",
        "anio": "2014",
        "categoria": "Catálogo de Parque Nacional",
        "estados": "TR PO",
        "alt_min": "1600",
        "alt_max": "3150",
        "area_geografica": "Parque Nacional Guaramacal (Trujillo y Portuguesa)",
        "cita_completa": "Dorr, L. J. (2014). Flora of Guaramacal (Venezuela): Monocotyledons. Smithsonian Contributions to Botany, 100, 1–289.",
    },
    {
        "pattern": "ChecklistofthePlantsoftheGuianaShield.pdf",
        "id_obra": "guiana_shield_venezuela_funk_2007",
        "titulo": "Checklist of the Plants of the Guiana Shield (Venezuela: Amazonas, Bolívar, Delta Amacuro)",
        "autores": "Funk, V. A., Hollowell, T., Berry, P. E., Kelloff, C., & Alexander, S. N.",
        "anio": "2007",
        "categoria": "Catálogo regional mayor",
        "estados": "AM BO DA",
        "alt_min": "0",
        "alt_max": "2994",
        "area_geografica": "Escudo Guayanés de Venezuela (Amazonas, Bolívar y Delta Amacuro)",
        "cita_completa": "Funk, V. A., Hollowell, T., Berry, P. E., Kelloff, C., & Alexander, S. N. (2007). Checklist of the Plants of the Guiana Shield (Venezuela: Amazonas, Bolívar, Delta Amacuro; Guyana, Surinam, French Guiana). Contributions from the United States National Herbarium, 55, 1–584.",
        "require_ven_guiana": True,
        "start_page": 25,
    },
]

HISTORICOS = [
    "OA_2013_LAS PLANTAS EN 60 AÑOS*",
    "OA_2019_LA BOTÁNICA EN VENEZUELA*",
]


def main():
    print("1) Cargando índice WCVP/POWO...")
    valid_binos = load_wcvp_binomials()
    print(f"   Binomios válidos indexados: {len(valid_binos):,}")

    # Mover textos históricos a biblioteca_referencia/
    BIB_REF_DIR.mkdir(parents=True, exist_ok=True)
    for pat in HISTORICOS:
        for p in PDF_NEW_DIR.glob(pat):
            dest = BIB_REF_DIR / p.name
            if not dest.exists():
                shutil.move(str(p), str(dest))
                print(f"   [Movido a biblioteca_referencia] {p.name}")

    # Leer catalogo_obras.csv existente
    with CATALOGO_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        rdr = csv.DictReader(f)
        fieldnames = rdr.fieldnames
        existing_rows = list(rdr)
    existing_ids = {r.get("id_obra") for r in existing_rows}

    CSV_DIR.mkdir(parents=True, exist_ok=True)
    added = 0

    for spec in OBRAS_NUEVAS:
        matches = list(PDF_NEW_DIR.glob(spec["pattern"]))
        if not matches:
            print(f"   [NO ENCONTRADO] {spec['pattern']}")
            continue
        pdf_path = matches[0]
        spp = extract_binomials_from_pdf(
            pdf_path,
            valid_binos,
            start_page=spec.get("start_page", 0),
            require_ven_guiana=spec.get("require_ven_guiana", False),
        )
        csv_name = f"{spec['id_obra']}.csv"
        csv_path = CSV_DIR / csv_name
        with csv_path.open("w", encoding="utf-8", newline="") as out:
            w = csv.writer(out)
            w.writerow(["nombre_original"])
            for s in spp:
                w.writerow([s])

        print(f"   [OK] {spec['id_obra']:40s} -> {len(spp):4d} binomios WCVP ({pdf_path.name})")

        if spec["id_obra"] not in existing_ids and spp:
            new_row = {col: "" for col in fieldnames}
            for k, v in spec.items():
                if k in new_row:
                    new_row[k] = v
            if "archivo_csv" in new_row:
                new_row["archivo_csv"] = csv_name
            existing_rows.append(new_row)
            existing_ids.add(spec["id_obra"])
            added += 1

    if added > 0:
        with CATALOGO_CSV.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(existing_rows)
        print(f"\nCatálogo maestro actualizado: +{added} obras añadidas a {CATALOGO_CSV.name}")
    else:
        print("\nCatálogo maestro sin cambios nuevos.")


if __name__ == "__main__":
    main()