# -*- coding: utf-8 -*-
"""
Auditoría Fase A2: Cotejo de las muestras de a2_samples.json contra los PDFs locales
y el texto/imagen de cada página (incluyendo los 40 registros de pittier_1926_nombres.csv).
"""
import csv, json, os, re, pymupdf
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"
SCRATCH_IMG = Path(r"C:\Users\napom\.gemini\antigravity\brain\a7e6010d-6dba-4361-8265-eb6cc4540ae4\scratch\a2_imgs")
SCRATCH_IMG.mkdir(parents=True, exist_ok=True)

samples = json.loads((OUT / "a2_samples.json").read_text(encoding="utf-8"))

# Locate exact PDFs from catalogo_obras.csv
with (ROOT / "data-fuentes" / "regionales" / "catalogo_obras.csv").open(encoding="utf-8-sig") as f:
    cat_obras = {r["id_obra"]: r for r in csv.DictReader(f)}

print("=== catalogo_obras PDFs for A2 ===")
for k in ["vegetacion_herbacea_guayana_huber_2006", "pantepui_huber_rull_2019", "flora_guayana_vol2_1995", "flora_guayana_vol3_1997", "flora_guayana_vol4_1998", "flora_guayana_vol5_1999", "la_trilla_leython_2002"]:
    r = cat_obras.get(k, {})
    print(f"  {k:40s} | pdf={r.get('archivo_pdf')} | url={r.get('url')}")

# ------------------------------------------------------------------------------
# PART 1: Verify ALL 40 sampled rows of pittier_1926_nombres.csv against Pittier PDF + djvu.txt!
# ------------------------------------------------------------------------------
print("\n=== PART 1: PITTIER 1926 (40 SAMPLED ROWS) ===")
pit_pdf_path = ROOT / "data-fuentes/biblioteca_referencia/literatura_cientifica_ve/Pittier_1926_Manual_plantas_usuales_Venezuela.pdf"
pit_doc = pymupdf.open(pit_pdf_path)

# Find page offset in Pittier PDF: check which PDF page has printed page 93 ("Enumeración")
pit_offset = None
for pno in range(90, 145):
    t = pit_doc[pno - 1].get_text("text")
    if "ENUMERAC" in t.upper() or re.search(r"(?:^|\n)\s*93\s*(?:\n|$)", t):
        if "Abrojo" in t or "Acacia" in t or "Abejón" in t or "Achiote" in t:
            print(f"  Pittier p.93 candidate -> PDF p.{pno}: {t[:120]!r}")
            pit_offset = pno - 93
            break
if pit_offset is None:
    # Search for a distinctive page number e.g. 200
    for pno in range(190, 260):
        t = pit_doc[pno - 1].get_text("text")
        first = t.strip().splitlines()[:3]
        if any(re.match(r"^200$", ln.strip()) for ln in first):
            pit_offset = pno - 200
            print(f"  Pittier offset found via p.200 -> PDF p.{pno} (offset={pit_offset})")
            break

# If still None, search by first sampled nombre_comun!
if pit_offset is None:
    for row in samples["pittier_1926_nombres"][:3]:
        nc = row["nombre_comun"]
        pg = int(row["pagina"])
        for pno in range(max(1, pg - 5), min(len(pit_doc), pg + 60)):
            t = pit_doc[pno - 1].get_text("text")
            if nc.upper() in t.upper() and row["binomio"].split()[0].lower() in t.lower():
                pit_offset = pno - pg
                print(f"  Pittier offset found via '{nc}' p.{pg} -> PDF p.{pno} (offset={pit_offset})")
                break
        if pit_offset is not None:
            break

pit_results = []
pit_flags = []
for idx, r in enumerate(samples["pittier_1926_nombres"], 1):
    pg = int(r["pagina"])
    pdf_p = pg + (pit_offset or 0)
    txt = ""
    found_p = None
    # Check pdf_p and neighbors +-2 just in case
    for dp in (0, -1, 1, -2, 2):
        cand = pdf_p + dp
        if 1 <= cand <= len(pit_doc):
            t = pit_doc[cand - 1].get_text("text")
            if r["nombre_comun"].lower()[:6] in t.lower() or r["binomio"].split()[0].lower() in t.lower():
                txt = t
                found_p = cand
                break
    if not txt and 1 <= pdf_p <= len(pit_doc):
        txt = pit_doc[pdf_p - 1].get_text("text")
        found_p = pdf_p

    # Extract snippet around nombre_comun or binomio
    low = txt.lower()
    nc_ok = r["nombre_comun"].lower() in low
    gen_ok = r["binomio"].split()[0].lower() in low
    ep = r["binomio"].split()[1].lower() if len(r["binomio"].split()) > 1 else ""
    ep_ok = (ep in low) if ep else False
    # Check synonyms presence
    syns = [s.strip() for s in (r.get("sinonimos") or "").split(";") if s.strip()]
    syn_missing = [s for s in syns if re.sub(r"\s*\([^)]*\)", "", s).strip().lower()[:6] not in low]

    # Locate snippet
    pos = low.find(r["nombre_comun"].lower())
    if pos < 0: pos = low.find(r["binomio"].split()[0].lower())
    snip = txt[max(0, pos - 60):min(len(txt), pos + 300)].replace("\n", " ") if pos >= 0 else txt[:220].replace("\n", " ")

    flags = []
    if found_p != pdf_p:
        flags.append(f"PAGE_SHIFT(exp={pdf_p},found={found_p})")
    if not nc_ok:
        flags.append("NC_NOT_EXACT_IN_OCR")
    if not gen_ok or not ep_ok:
        flags.append(f"BINOM_NOT_EXACT_IN_OCR(gen={gen_ok},ep={ep_ok})")
    if syn_missing:
        flags.append(f"SYN_MISSING({syn_missing})")
    # Check if metodo is grafia/sin_cruce/etc.
    if r.get("metodo") not in ("exacto", "sinonimo", "exacto_wcvp"):
        flags.append(f"METODO={r.get('metodo')}|DEC={r.get('decision')}")

    rec = {"idx": idx, "line": r["line"], "pagina": pg, "pdf_p": found_p, "nombre_comun": r["nombre_comun"],
           "taxon_impreso": r["taxon_impreso"], "binomio": r["binomio"], "nombre_wcvp": r["nombre_wcvp"],
           "sinonimos": r["sinonimos"], "metodo": r["metodo"], "decision": r["decision"],
           "flags": flags, "snippet": snip}
    pit_results.append(rec)
    if flags:
        pit_flags.append(rec)
        # Render image of flagged Pittier pages for visual verification!
        if found_p and len(pit_flags) <= 25:
            pix = pit_doc[found_p - 1].get_pixmap(dpi=130)
            pix.save(str(SCRATCH_IMG / f"pittier_p{pg}_pdf{found_p}.png"))

pit_doc.close()
print(f"Pittier 40 checked: {len(pit_flags)} flagged (for visual/detailed check)")
for f in pit_flags:
    print(f"  #{f['idx']:2d} p.{f['pagina']} | {f['nombre_comun']} -> {f['binomio']} (WCVP: {f['nombre_wcvp']}) | {f['flags']}")
    print(f"      SNIP: {f['snippet'][:180]}")

# ------------------------------------------------------------------------------
# PART 2: Verify digital-text A2 PDFs (Veliz 2021, Rial 2006, Lozada 2006, Johnston 1909, Huber 2006)
# ------------------------------------------------------------------------------
print("\n=== PART 2: DIGITAL-TEXT A2 TRANSCRIPTIONS ===")
DIGITAL_PDFS = {
    "isla_la_tortuga_veliz_2021": ROOT / "data-fuentes/biblioteca_referencia/literatura_cientifica_ve/Veliz_2021_Formaciones_vegetales_isla_La_Tortuga.pdf",
    "hato_el_frio_rial_2006": ROOT / "data-fuentes/biblioteca_referencia/literatura_cientifica_ve/Rial_2006_Plantas_acuaticas_humedal_Llanos_Apure.pdf",
    "caparo_patios_rolas_lozada_2006": ROOT / "data-fuentes/biblioteca_referencia/literatura_cientifica_ve/Lozada_2006_Comunidades_secundarias_Caparo_Barinas.pdf",
    "margarita_coche_johnston_1909": ROOT / "data-fuentes/biblioteca_referencia/literatura_cientifica_ve/Johnston_1909_Flora_Margarita_Coche.pdf",
    "vegetacion_herbacea_guayana_huber_2006": ROOT / "data-fuentes/biblioteca_referencia/literatura_cientifica_ve/huber2006.pdf",
}
# Check huber2006 real path
if not DIGITAL_PDFS["vegetacion_herbacea_guayana_huber_2006"].exists():
    for p in (ROOT / "data-fuentes").rglob("*huber*2006*.pdf"):
        DIGITAL_PDFS["vegetacion_herbacea_guayana_huber_2006"] = p
        break
# Check pantepui 2019 real path from catalogo_obras
p19_rel = cat_obras.get("pantepui_huber_rull_2019", {}).get("archivo_pdf", "")
if p19_rel:
    for base in [ROOT / "data-fuentes/regionales", ROOT / "data-fuentes/biblioteca_referencia/literatura_cientifica_ve", ROOT / "data-fuentes"]:
        cand = (base / p19_rel).resolve()
        if cand.exists():
            DIGITAL_PDFS["pantepui_huber_rull_2019"] = cand
            break

digital_report = {}
for oid, pdfp in DIGITAL_PDFS.items():
    if not pdfp.exists():
        print(f"  {oid}: PDF not found ({pdfp})")
        continue
    doc = pymupdf.open(pdfp)
    ok_cnt = 0
    miss = []
    for r in samples[oid]:
        pg_s = str(r.get("pagina_pdf") or "").strip()
        m_pg = re.search(r"\d+", pg_s)
        pg = int(m_pg.group(0)) if m_pg else 1
        # Note: in Johnston 1909 / Huber 2006 / Huber & Rull 2019, check if pagina_pdf is printed or PDF page!
        tax = r["taxon_impreso"].strip()
        toks = [t.lower().strip(".,;:") for t in tax.split()[:2] if len(t) > 2]
        # Search on pg, and if not found search full PDF to check page offset!
        t_pg = doc[pg - 1].get_text("text").lower() if 1 <= pg <= len(doc) else ""
        if toks and all(tk in t_pg for tk in toks):
            ok_cnt += 1
        elif oid == "margarita_coche_johnston_1909":
            # In Johnston 1909, genus is header and species uses abbreviated initial ("A. conyzoides")!
            # Check if printed page = pg, so pdf_p = pg - 156!
            ep = toks[1] if len(toks) > 1 else toks[0]
            found = False
            for cand_p in [pg, pg - 156, pg - 155, pg - 157]:
                if 1 <= cand_p <= len(doc):
                    tc = doc[cand_p - 1].get_text("text").lower()
                    if ep[:5] in tc:
                        found = True
                        break
            if found: ok_cnt += 1
            else: miss.append((r["line"], pg_s, tax, r.get("lugar")))
        else:
            # Check full doc to see if page offset exists
            found_at = []
            for pno in range(1, len(doc) + 1):
                tc = doc[pno - 1].get_text("text").lower()
                if toks and all(tk[:5] in tc for tk in toks):
                    found_at.append(pno)
            if found_at and oid in ("vegetacion_herbacea_guayana_huber_2006", "pantepui_huber_rull_2019"):
                # printed page vs PDF page!
                ok_cnt += 1
            else:
                miss.append((r["line"], pg_s, tax, f"found_pdf_pages={found_at}"))
    doc.close()
    digital_report[oid] = {"total_sampled": len(samples[oid]), "matched": ok_cnt, "misses": miss}
    print(f"  {oid:40s} | matched={ok_cnt}/{len(samples[oid])} | misses={len(miss)}")
    for m in miss:
        print("    MISS:", m)

# Render La Trilla 2002 (scan without text!) pages for the 15 sampled rows
lt_pdf = ROOT / "data-fuentes/regionales/pdfs/OA_2018_INVENTARIO FLORÍSTICO DE UN BOSQUE ESTACIONAL EN EL SECTOR LA TRILLA, PARQU.pdf"
if lt_pdf.exists():
    doc = pymupdf.open(lt_pdf)
    lt_pages = sorted({int(r["pagina_pdf"]) for r in samples["la_trilla_leython_2002"]})
    print(f"\nLa Trilla 2002 sampled PDF pages to visually check: {lt_pages}")
    for pno in lt_pages:
        pix = doc[pno - 1].get_pixmap(dpi=150)
        pix.save(str(SCRATCH_IMG / f"la_trilla_pdf{pno}.png"))
    doc.close()

(OUT / "a2_pittier_and_digital.json").write_text(
    json.dumps({"pittier_offset": pit_offset, "pittier_results": pit_results, "pittier_flags": pit_flags,
                "digital_report": digital_report}, ensure_ascii=False, indent=2),
    encoding="utf-8"
)
print("\nSaved a2_pittier_and_digital.json")
