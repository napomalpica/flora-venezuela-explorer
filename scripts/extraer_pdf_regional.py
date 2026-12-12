import argparse
import csv
import io
import os
import re
import zipfile
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data-fuentes"
REG_DIR = DATA_DIR / "regionales"
PDF_DIR = REG_DIR / "pdfs"
CSV_DIR = REG_DIR / "csv"
CATALOGO_CSV = REG_DIR / "catalogo_obras.csv"

STOP_WORDS_EPITHET = {
    "de", "del", "la", "las", "el", "los", "en", "con", "sin", "por", "para",
    "and", "the", "for", "from", "with", "into", "over", "under", "between",
    "sp", "spp", "aff", "cf", "var", "subsp", "ssp", "nov", "ined", "auct",
    "sensu", "non", "ex", "in", "et", "al", "snm", "asl", "msnm", "fig",
    "tabla", "table", "anexo", "cuadro", "zona", "area", "sector", "bosque",
    "sabana", "hierba", "arbol", "arbusto", "palma", "liana", "trepadora",
    "cuenca", "baja", "media", "alta", "estado", "municipio", "parque",
    "nacional", "venezuela", "colombia", "brasil", "guyana", "surinam",
    "marge", "margen", "margenes", "rio", "cano", "cerro", "sierra",
}

CUTOFF_HEADERS = (
    "BIBLIOGRAFÍA", "BIBLIOGRAFIA", "REFERENCIAS", "REFERENCES",
    "LITERATURA CITADA", "AGRADECIMIENTOS", "ACKNOWLEDGMENTS",
)

IGNORAR_DUPLICADOS = {
    "JosRGuevaraetalBIOLLANIA9pg276-293.pdf",
    "Vegetacion_y_flora_de_Pantepui_Region_Guayana.pdf",
    "Volume 1 text only.pdf",
}


def find_wcvp(custom_path=None):
    """Localiza wcvp_names.csv / .txt (suelto o dentro de .zip) en data-fuentes, el proyecto o carpeta padre."""
    if custom_path:
        p = Path(custom_path)
        if p.suffix.lower() == ".zip":
            with zipfile.ZipFile(p) as zf:
                for name in zf.namelist():
                    if "wcvp_names" in name.lower() and name.lower().endswith((".csv", ".txt")):
                        return ("zip", (p, name))
        if p.exists():
            return ("file", p)
        raise FileNotFoundError(f"No existe la ruta indicada en --wcvp: {p}")

    # 1) Buscar rutas explícitas en build_web_data.py si existe
    build_script = ROOT / "scripts" / "build_web_data.py"
    search_roots = [DATA_DIR, ROOT]   # nunca la carpeta superior (auditoría G1)

    def match_wcvp_file(path_obj):
        low = path_obj.name.lower()
        return ("wcvp_names" in low or ("wcvp" in low and "name" in low)) and low.endswith((".csv", ".txt"))

    skip_dirs = {".git", "__pycache__", "node_modules", "pdfs", "venv", ".venv"}

    for base in search_roots:
        if not base.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d.lower() not in skip_dirs]
            for fn in filenames:
                p = Path(dirpath) / fn
                if match_wcvp_file(p):
                    return ("file", p)
            for fn in filenames:
                if fn.lower().endswith(".zip"):
                    zp = Path(dirpath) / fn
                    # Priorizar zips con wcvp/powo en el nombre o dentro de data-fuentes
                    if "wcvp" in fn.lower() or "powo" in fn.lower() or DATA_DIR in zp.parents:
                        try:
                            with zipfile.ZipFile(zp) as zf:
                                for name in zf.namelist():
                                    low = name.lower()
                                    if "wcvp_names" in low and low.endswith((".csv", ".txt")):
                                        return ("zip", (zp, name))
                        except Exception:
                            continue

    # 2) Mostrar pista útil si build_web_data.py menciona la ruta
    hint = ""
    if build_script.exists():
        txt = build_script.read_text(encoding="utf-8", errors="ignore")
        hits = re.findall(r".{0,40}wcvp.{0,80}", txt, re.I)
        if hits:
            hint = "\nReferencias a WCVP encontradas en build_web_data.py:\n  " + "\n  ".join(hits[:5])

    raise FileNotFoundError(
        f"No se encontró wcvp_names (.csv/.txt/.zip) en {DATA_DIR} ni en {ROOT}.{hint}\n"
        f"Puedes pasar la ruta exacta con: --wcvp \"RUTA_AL_ARCHIVO\""
    )


def load_wcvp_index(custom_path=None):
    kind, ref = find_wcvp(custom_path)
    print(f"Cargando índice WCVP desde: {ref}")

    def parse_stream(stream):
        first_line = stream.readline()
        sep = "|" if "|" in first_line else ("\t" if "\t" in first_line else ",")
        stream.seek(0)
        reader = csv.DictReader(stream, delimiter=sep)
        genera, binomials, infras = set(), set(), set()
        for r in reader:
            g = (r.get("genus") or "").strip()
            sp = (r.get("species") or "").strip().lower()
            if g and len(g) >= 3:
                genera.add(g)
            if g and sp:
                binomials.add((g, sp))
                inf = (r.get("infraspecies") or "").strip().lower()
                rank = (r.get("infraspecific_rank") or "").strip().lower().rstrip(".")
                if inf and rank:
                    infras.add((g, sp, rank, inf))
        return genera, binomials, infras

    if kind == "file":
        with open(ref, "r", encoding="utf-8-sig", errors="ignore") as f:
            genera, binomials, infras = parse_stream(f)
    else:
        zp, inner = ref
        with zipfile.ZipFile(zp) as zf:
            with zf.open(inner) as raw:
                with io.TextIOWrapper(raw, encoding="utf-8-sig", errors="ignore") as f:
                    genera, binomials, infras = parse_stream(f)

    print(f"  Índice WCVP listo: {len(genera):,} géneros | {len(binomials):,} binomios")
    return genera, binomials, infras


def extract_page_text(page, columnas=1):
    if columnas == 2:
        w = page.rect.width
        mid = w * 0.48
        blocks = page.get_text("blocks")
        left = sorted([b for b in blocks if b[0] < mid], key=lambda b: (b[1], b[0]))
        right = sorted([b for b in blocks if b[0] >= mid], key=lambda b: (b[1], b[0]))
        return "\n".join(b[4] for b in left + right)
    return page.get_text("text", sort=True)


def extract_species_from_pdf(
    pdf_path,
    wcvp_genera,
    wcvp_binomials,
    wcvp_infras,
    pag_inicio=1,
    pag_fin=None,
    columnas=1,
    filtrar_ve_guiana=False,
    default_estados="",
    default_alt_min="",
    default_alt_max="",
):
    doc = pymupdf.open(pdf_path)
    total_pags = len(doc)
    start_idx = max(0, (pag_inicio or 1) - 1)
    end_idx = min(total_pags, pag_fin or total_pags)

    full_lines = []
    skip_synonyms_block = False

    for pno in range(start_idx, end_idx):
        txt = extract_page_text(doc[pno], columnas=columnas)
        txt = re.sub(r"-\s*\n\s*", "", txt)
        for line in txt.splitlines():
            clean = re.sub(r"\s+", " ", line).strip()
            if not clean:
                continue
            upper = clean.upper()
            if pag_fin is None and any(upper.startswith(h) for h in CUTOFF_HEADERS):
                break
            if filtrar_ve_guiana:
                if "SYNONYMS AND MISIDENTIFICATIONS" in upper:
                    skip_synonyms_block = True
                    continue
                if re.match(r"^[A-Z]{4,}ACEAE\b", clean) or "REFERENCES" in upper:
                    skip_synonyms_block = ("REFERENCES" in upper)
                    continue
                if skip_synonyms_block:
                    continue
            full_lines.append(clean)

    doc.close()

    if filtrar_ve_guiana:
        full_lines = [
            ln for ln in full_lines
            if re.search(r"\b(AM|BO|DA)\b", ln) and "=" not in ln
        ]

    joined = "\n".join(full_lines)

    pattern = re.compile(
        r"\b(?P<gen>[A-Z][a-z]{2,}|[A-Z]\.)\s+"
        r"(?:(?P<qual>cf\.|aff\.)\s+)?"
        r"(?P<sp>[a-z][a-z\-]{2,})"
        r"(?:\s+(?:[A-Z][^,\n;]{0,45}?)\s+(?P<rank1>subsp\.|ssp\.|var\.|f\.)\s+(?P<inf1>[a-z][a-z\-]{2,})"
        r"|\s+(?P<rank2>subsp\.|ssp\.|var\.|f\.)\s+(?P<inf2>[a-z][a-z\-]{2,}))?",
        re.MULTILINE,
    )

    found = {}
    last_genus = None
    abbr_resolved = 0

    for m in pattern.finditer(joined):
        gen_raw = m.group("gen")
        qual = (m.group("qual") or "").strip()
        sp = m.group("sp").lower().strip("-")
        if sp in STOP_WORDS_EPITHET:
            continue

        if gen_raw.endswith("."):
            if last_genus and last_genus.startswith(gen_raw[0]):
                gen = last_genus
                if (gen, sp) in wcvp_binomials:
                    abbr_resolved += 1
                else:
                    continue
            else:
                continue
        else:
            gen = gen_raw
            if gen not in wcvp_genera or (gen, sp) not in wcvp_binomials:
                continue
            last_genus = gen

        rank = (m.group("rank1") or m.group("rank2") or "").strip().lower()
        inf = (m.group("inf1") or m.group("inf2") or "").strip().lower()
        if rank == "ssp.":
            rank = "subsp."
        rank_key = rank.rstrip(".")

        full_name = f"{gen} {sp}"
        if rank and inf and (gen, sp, rank_key, inf) in wcvp_infras:
            full_name = f"{gen} {sp} {rank} {inf}"

        ctx = joined[m.end(): m.end() + 260]
        alt_nums = []
        for am in re.finditer(r"(\d{1,4})\s*(?:[-–]\s*(\d{1,4}))?\s*m\s*(?:snm|s\.n\.m\.|asl)", ctx, re.I):
            alt_nums.append(int(am.group(1)))
            if am.group(2):
                alt_nums.append(int(am.group(2)))
        mlist = re.search(r"((?:\d{2,4}\s*,\s*)+\d{2,4})\s*m\s*(?:snm|asl)", ctx, re.I)
        if mlist:
            for n in re.findall(r"\d{2,4}", mlist.group(1)):
                alt_nums.append(int(n))

        # sin cifra junto al nombre, la especie queda sin altitud: el rango de la obra es el de su
        # área de estudio, no un dato de la especie (decisión del autor, 2026-12-03)
        a_min = str(min(alt_nums)) if alt_nums else ""
        a_max = str(max(alt_nums)) if alt_nums else ""

        estados = default_estados
        if filtrar_ve_guiana:
            line_start = joined.rfind("\n", 0, m.start()) + 1
            line_end = joined.find("\n", m.end())
            line_txt = joined[line_start: line_end if line_end != -1 else len(joined)]
            est_codes = sorted(set(re.findall(r"\b(AM|BO|DA)\b", line_txt)))
            if est_codes:
                estados = " ".join(est_codes)

        nota = f"Citada como {qual}" if qual else ""
        key = full_name.lower()
        if key not in found:
            found[key] = {
                "nombre_original": full_name,
                "estados": estados,
                "alt_min": a_min,
                "alt_max": a_max,
                "notas": nota,
            }
        elif alt_nums:
            cur_min = int(found[key]["alt_min"]) if str(found[key]["alt_min"]).isdigit() else None
            cur_max = int(found[key]["alt_max"]) if str(found[key]["alt_max"]).isdigit() else None
            lo = min(alt_nums + ([cur_min] if cur_min is not None else []))
            hi = max(alt_nums + ([cur_max] if cur_max is not None else []))
            found[key]["alt_min"] = str(lo)
            found[key]["alt_max"] = str(hi)

    return sorted(found.values(), key=lambda r: r["nombre_original"]), abbr_resolved


def inspect_new_pdfs():
    registrados = set()
    if CATALOGO_CSV.exists():
        with open(CATALOGO_CSV, "r", encoding="utf-8") as f:
            for o in csv.DictReader(f):
                registrados.add(o["archivo_pdf"])

    nuevos = [
        p for p in sorted(PDF_DIR.glob("*.pdf"))
        if p.name not in registrados and p.name not in IGNORAR_DUPLICADOS
    ]
    print(f"PDFs nuevos (no registrados aún en catalogo_obras.csv): {len(nuevos)}\n" + "=" * 70)
    for p in nuevos:
        try:
            doc = pymupdf.open(p)
            n_pags = len(doc)
            # Tomar página 1 (y página 2 si la 1 es portada de Redalyc/ResearchGate)
            txt1 = re.sub(r"\s+", " ", doc[0].get_text("text")).strip()
            if n_pags > 1 and any(k in txt1.lower() for k in ("redalyc", "researchgate", "cómo citar")):
                txt = re.sub(r"\s+", " ", doc[1].get_text("text")).strip()
            else:
                txt = txt1
            doc.close()
            print(f"\nARCHIVO: {p.name} ({n_pags} págs.)")
            print(f"  INICIO: {txt[:420]}...")
        except Exception as e:
            print(f"\nARCHIVO: {p.name} -> ERROR: {e}")


def run_obra(obra, wcvp_data, forzar=False):
    out_csv = CSV_DIR / obra["archivo_csv"]
    if out_csv.exists() and not forzar:
        print(f"  [OMITIDA - ya existe CSV] {obra['id_obra']} -> {out_csv.name}")
        return

    pdf_path = PDF_DIR / obra["archivo_pdf"]
    if not pdf_path.exists():
        print(f"  [FALTA PDF] {obra['id_obra']} -> '{obra['archivo_pdf']}'")
        return

    pag_ini = int(obra["pag_inicio"]) if obra.get("pag_inicio") else 1
    pag_fin = int(obra["pag_fin"]) if obra.get("pag_fin") else None
    cols = int(obra["columnas"]) if obra.get("columnas") else 1
    guiana = (obra.get("filtrar_ve_guiana", "NO").upper() == "SI")

    rows, abbr = extract_species_from_pdf(
        pdf_path,
        *wcvp_data,
        pag_inicio=pag_ini,
        pag_fin=pag_fin,
        columnas=cols,
        filtrar_ve_guiana=guiana,
        default_estados=obra.get("estados", ""),
        default_alt_min=obra.get("alt_min", ""),
        default_alt_max=obra.get("alt_max", ""),
    )

    with open(out_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["nombre_original", "estados", "alt_min", "alt_max", "notas"])
        w.writeheader()
        w.writerows(rows)

    rep = obra.get("especies_reportadas", "?")
    pct = f" ({100.0 * len(rows) / int(rep):.1f}% de {rep} reportadas)" if rep.isdigit() and int(rep) > 0 else ""
    print(f"  [OK] {obra['id_obra']}: {len(rows)} taxones extraídos{pct} | abreviados: {abbr}")


def main():
    ap = argparse.ArgumentParser(description="Extractor de catálogos botánicos PDF -> CSV validado contra WCVP.")
    ap.add_argument("--todos", action="store_true", help="Procesa todas las obras activas en catalogo_obras.csv")
    ap.add_argument("--id", help="Procesa un id_obra específico")
    ap.add_argument("--forzar", action="store_true", help="Sobrescribe CSVs existentes")
    ap.add_argument("--inspeccionar-nuevos", action="store_true", help="Muestra título y resumen de PDFs no registrados")
    ap.add_argument("--wcvp", default=None, help="Ruta opcional a wcvp_names.csv/.txt/.zip")
    ap.add_argument("--pdf", help="Modo libre: ruta a cualquier PDF nuevo")
    ap.add_argument("--inicio", type=int, default=1)
    ap.add_argument("--fin", type=int, default=None)
    ap.add_argument("--columnas", type=int, default=1)
    ap.add_argument("--estados", default="")
    ap.add_argument("--salida", help="Ruta CSV de salida para modo libre")
    args = ap.parse_args()

    if args.inspeccionar_nuevos:
        inspect_new_pdfs()
        return

    wcvp_data = load_wcvp_index(args.wcvp)

    if args.pdf:
        out = Path(args.salida) if args.salida else (CSV_DIR / (Path(args.pdf).stem + ".csv"))
        rows, abbr = extract_species_from_pdf(
            Path(args.pdf), *wcvp_data,
            pag_inicio=args.inicio, pag_fin=args.fin,
            columnas=args.columnas, default_estados=args.estados,
        )
        with open(out, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["nombre_original", "estados", "alt_min", "alt_max", "notas"])
            w.writeheader()
            w.writerows(rows)
        print(f"[OK] Extraídos {len(rows)} taxones -> {out} (abreviados: {abbr})")
        return

    with open(CATALOGO_CSV, "r", encoding="utf-8") as f:
        obras = list(csv.DictReader(f))

    if args.id:
        match = [o for o in obras if o["id_obra"] == args.id]
        if not match:
            raise SystemExit(f"No existe id_obra='{args.id}' en {CATALOGO_CSV}")
        run_obra(match[0], wcvp_data, forzar=args.forzar)
    elif args.todos:
        for o in obras:
            if o.get("activo", "SI").upper() == "SI":
                run_obra(o, wcvp_data, forzar=args.forzar)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()