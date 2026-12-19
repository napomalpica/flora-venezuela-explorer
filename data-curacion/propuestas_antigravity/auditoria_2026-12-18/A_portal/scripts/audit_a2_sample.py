# -*- coding: utf-8 -*-
"""
Auditoría Fase A2: Muestreo aleatorio reproducible (semilla 20261218) de:
- 15 filas al azar de cada transcripción integrada desde el 2026-12-16:
    * FVG vols. 2, 3, 4 y 5 (flora_guayana_vol2_1995, vol3_1997, vol4_1998, vol5_1999)
    * Lote 1 Antigravity (la_trilla_leython_2002)
    * Lote 2 Antigravity (isla_la_tortuga_veliz_2021, hato_el_frio_rial_2006,
      caparo_patios_rolas_lozada_2006, margarita_coche_johnston_1909)
    * Huber 2006 (vegetacion_herbacea_guayana_huber_2006)
    * Huber & Rull 2019 (pantepui_huber_rull_2019)
    * (También 15 filas al azar de las revisiones de Lotes 1 y 2 en protologos_ubicacion.csv)
- 40 filas al azar de data-curacion/pittier_1926_nombres.csv

Coteja cada fila contra el texto / página exacta del PDF local y prepara imágenes PNG
en A_portal/evidencia_a2/ (en scratch) para las páginas escaneadas sin texto o con duda.
"""
import csv, json, os, random, re, pymupdf
from pathlib import Path
from collections import defaultdict

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"
SCRATCH = Path(r"C:\Users\napom\.gemini\antigravity\brain\a7e6010d-6dba-4361-8265-eb6cc4540ae4\scratch\a2_imgs")
SCRATCH.mkdir(parents=True, exist_ok=True)

TRANS = ROOT / "data-curacion" / "transcripciones"
BIB = ROOT / "data-fuentes" / "biblioteca_referencia" / "literatura_cientifica_ve"
REG_PDF = ROOT / "data-fuentes" / "regionales" / "pdfs"
FVG_DIR = ROOT / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana"

def load_csv(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))

rng = random.Random(20261218)

# 1. Inspect PDF page counts of FVG vols 2, 3, 5 parts and other PDFs
def find_pdf_by_keyword(dirs, kws):
    for d in dirs:
        if not d.exists(): continue
        for p in d.rglob("*.pdf"):
            low = p.name.lower()
            if all(k in low for k in kws):
                return p
    return None

pdf_map = {
    "la_trilla_leython_2002": find_pdf_by_keyword([REG_PDF, BIB], ["trilla", "parqu"]),
    "isla_la_tortuga_veliz_2021": BIB / "Veliz_2021_Formaciones_vegetales_isla_La_Tortuga.pdf",
    "hato_el_frio_rial_2006": BIB / "Rial_2006_Plantas_acuaticas_humedal_Llanos_Apure.pdf",
    "caparo_patios_rolas_lozada_2006": BIB / "Lozada_2006_Comunidades_secundarias_Caparo_Barinas.pdf",
    "margarita_coche_johnston_1909": BIB / "Johnston_1909_Flora_Margarita_Coche.pdf",
    "vegetacion_herbacea_guayana_huber_2006": find_pdf_by_keyword([BIB, REG_PDF, ROOT/"data-fuentes"], ["huber", "2006"]),
    "pantepui_huber_rull_2019": find_pdf_by_keyword([BIB, REG_PDF, ROOT/"data-fuentes"], ["pantepui"]),
    "pittier_1926": BIB / "Pittier_1926_Manual_plantas_usuales_Venezuela.pdf",
}

print("=== PDF MAP ===")
for k, v in pdf_map.items():
    exists = bool(v and v.exists())
    pages = len(pymupdf.open(v)) if exists else 0
    print(f"  {k:40s} | exists={exists} | pp={pages:4d} | {v.name if v else None}")

# Check FVG tomos_unidos or parts
print("\n=== FVG PDFs ===")
for sub in [FVG_DIR / "tomos_unidos", FVG_DIR]:
    if sub.exists():
        for p in sorted(sub.glob("*.pdf")):
            doc = pymupdf.open(p)
            print(f"  {p.relative_to(FVG_DIR)} | {len(doc)} pp.")
            doc.close()

# 2. Sample 15 rows from each A2 transcription + 40 rows from pittier_1926_nombres.csv
A2_TRANS = [
    "flora_guayana_vol2_1995",
    "flora_guayana_vol3_1997",
    "flora_guayana_vol4_1998",
    "flora_guayana_vol5_1999",
    "la_trilla_leython_2002",
    "isla_la_tortuga_veliz_2021",
    "hato_el_frio_rial_2006",
    "caparo_patios_rolas_lozada_2006",
    "margarita_coche_johnston_1909",
    "vegetacion_herbacea_guayana_huber_2006",
    "pantepui_huber_rull_2019",
]

samples = {}
print("\n=== A2 SAMPLES ===")
for oid in A2_TRANS:
    p = TRANS / f"{oid}.csv"
    rows = load_csv(p)
    k = min(15, len(rows))
    sel = rng.sample(list(enumerate(rows, 2)), k) # 1-indexed file line ~ idx
    samples[oid] = [{"line": ln, **r} for ln, r in sel]
    print(f"  {oid:40s} | total={len(rows):5d} | sampled={k} | cols={list(rows[0].keys()) if rows else []}")

# Pittier 1926: 40 random rows
pit_rows = load_csv(ROOT / "data-curacion" / "pittier_1926_nombres.csv")
pit_sel = rng.sample(list(enumerate(pit_rows, 2)), min(40, len(pit_rows)))
samples["pittier_1926_nombres"] = [{"line": ln, **r} for ln, r in pit_sel]
print(f"  {'pittier_1926_nombres':40s} | total={len(pit_rows):5d} | sampled={len(pit_sel)} | cols={list(pit_rows[0].keys())}")

# Also sample 15 rows from Lote 1 + Lote 2 revisiones in protologos_ubicacion.csv
proto_rows = load_csv(ROOT / "data-curacion" / "protologos_ubicacion.csv")
l12_kws = ["Noguera-Savelli", "Lapp, P.", "Allen, C. K.", "Castro-Laportte", "Ferrer-Pereira", "Rondón, J.B.", "foldatsii"]
proto_l12 = [(i, r) for i, r in enumerate(proto_rows, 2) if any(k.lower() in (r.get("cita","") + r.get("nombre_aceptado","")).lower() for k in l12_kws)]
proto_sel = rng.sample(proto_l12, min(15, len(proto_l12)))
samples["protologos_lotes_1_2"] = [{"line": ln, **r} for ln, r in proto_sel]
print(f"  {'protologos_lotes_1_2':40s} | total={len(proto_l12):5d} | sampled={len(proto_sel)}")

(OUT / "a2_samples.json").write_text(json.dumps(samples, ensure_ascii=False, indent=2), encoding="utf-8")
print("\nSaved a2_samples.json")
