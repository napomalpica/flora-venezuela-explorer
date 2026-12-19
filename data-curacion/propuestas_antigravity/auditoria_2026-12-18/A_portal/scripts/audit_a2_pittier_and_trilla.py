# -*- coding: utf-8 -*-
"""
Auditoría Fase A2 (continuación):
1) Índice exacto página impresa -> página PDF en Pittier 1926 y cotejo de las 40 filas muestreadas.
2) Verificación de Cephalostemon affinis en huber2006.pdf (p. 10).
3) Renderizado de La Trilla 2002 (PDF pp. 8-11 = impresas 98-101) para las 15 filas muestreadas.
"""
import json, re, pymupdf
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "A_portal"
SCRATCH_IMG = Path(r"C:\Users\napom\.gemini\antigravity\brain\a7e6010d-6dba-4361-8265-eb6cc4540ae4\scratch\a2_imgs")
SCRATCH_IMG.mkdir(parents=True, exist_ok=True)

samples = json.loads((OUT / "a2_samples.json").read_text(encoding="utf-8"))

# 1. Check huber2006.pdf p. 10 for Cephalostemon affinis
huber_doc = pymupdf.open(ROOT / "data-fuentes/biblioteca_referencia/protologos/huber2006.pdf")
p10_txt = huber_doc[9].get_text("text")
print("=== HUBER 2006 p.10 check for Cephalostemon ===")
for ln in p10_txt.splitlines():
    if "cephalo" in ln.lower() or "affinis" in ln.lower() or "rapat" in ln.lower():
        print(" ", ln)
huber_doc.close()

# 2. Render La Trilla 2002 PDF pp. 8-11 (impresas 98-101, relación impresa = PDF + 90)
lt_doc = pymupdf.open(ROOT / "data-fuentes/regionales/pdfs/OA_2018_INVENTARIO FLORÍSTICO DE UN BOSQUE ESTACIONAL EN EL SECTOR LA TRILLA, PARQU.pdf")
print("\n=== LA TRILLA 2002 (15 sampled rows) ===")
for r in sorted(samples["la_trilla_leython_2002"], key=lambda x: (int(x["pagina_pdf"]), x["line"])):
    print(f"  L{r['line']:3d} imp.{r['pagina_pdf']} (PDF {int(r['pagina_pdf'])-90:2d}) | {r['taxon_impreso']:45s} | fam={r['familia']:18s} | {r['nota']}")
for imp_p in [98, 99, 100, 101]:
    pdf_p = imp_p - 90
    pix = lt_doc[pdf_p - 1].get_pixmap(dpi=160)
    pix.save(str(SCRATCH_IMG / f"la_trilla_imp{imp_p}_pdf{pdf_p}.png"))
lt_doc.close()

# 3. Build exact printed_page -> pdf_page map for Pittier 1926!
pit_doc = pymupdf.open(ROOT / "data-fuentes/biblioteca_referencia/literatura_cientifica_ve/Pittier_1926_Manual_plantas_usuales_Venezuela.pdf")
p_map = {}
for pno in range(1, len(pit_doc) + 1):
    t = pit_doc[pno - 1].get_text("text")
    head = " ".join(t.splitlines()[:5])
    # Header pattern: "ENUMERACIÓN DE LAS PLANTAS USUALES 257" or "264 LAS PLANTAS USUALES DE VENEZUELA"
    m = re.search(r"(?:USUALES\s+(\d{2,3})|(\d{2,3})\s+LAS\s+PLANTAS)", head, re.I)
    if m:
        pr = int(m.group(1) or m.group(2))
        if 90 <= pr <= 430 and pr not in p_map:
            p_map[pr] = pno

print(f"\n=== PITTIER 1926 EXACT PAGE MAP: {len(p_map)} printed pages indexed ===")

pit_results = []
pit_issues = []
for idx, r in enumerate(samples["pittier_1926_nombres"], 1):
    pg = int(r["pagina"])
    # Interpolate pdf_p if exact pg missed due to OCR header glitch
    pdf_p = p_map.get(pg)
    if pdf_p is None:
        # find closest lower mapped page
        lows = [k for k in p_map if k < pg]
        if lows:
            k0 = max(lows)
            pdf_p = p_map[k0] + (pg - k0)
    txt = ""
    found_p = pdf_p
    if pdf_p:
        for dp in (0, -1, 1, -2, 2, -3, 3):
            cand = pdf_p + dp
            if 1 <= cand <= len(pit_doc):
                tc = pit_doc[cand - 1].get_text("text")
                if r["nombre_comun"].lower()[:5] in tc.lower() or r["binomio"].split()[0].lower()[:5] in tc.lower():
                    txt = tc
                    found_p = cand
                    break
        if not txt and 1 <= pdf_p <= len(pit_doc):
            txt = pit_doc[pdf_p - 1].get_text("text")

    low = txt.lower()
    # Normalize accents for robust OCR check
    def norm(s):
        return s.lower().replace("á","a").replace("é","e").replace("í","i").replace("ó","o").replace("ú","u").replace("ñ","n")
    nlow = norm(txt)
    nc = r["nombre_comun"].strip()
    binom = r["binomio"].strip()
    gen = binom.split()[0] if binom else ""
    ep = binom.split()[1] if len(binom.split()) > 1 else ""

    nc_ok = norm(nc)[:6] in nlow
    gen_ok = norm(gen)[:5] in nlow
    ep_ok = (norm(ep)[:5] in nlow) if ep else False

    syns = [s.strip() for s in (r.get("sinonimos") or "").split(";") if s.strip()]
    syn_miss = []
    for sy in syns:
        core = re.sub(r"\s*\([^)]*\)", "", sy).strip()
        if core and norm(core)[:5] not in nlow:
            syn_miss.append(sy)

    pos = nlow.find(norm(nc)[:6])
    if pos < 0: pos = nlow.find(norm(gen)[:5])
    snip = txt[max(0, pos - 40):min(len(txt), pos + 320)].replace("\n", " ") if pos >= 0 else txt[:220].replace("\n", " ")

    flags = []
    if not nc_ok: flags.append("NC_MISS")
    if not gen_ok or not ep_ok: flags.append(f"BINOM_MISS(g={gen_ok},e={ep_ok})")
    if syn_miss: flags.append(f"SYN_MISS({syn_miss})")
    # Also check if nombre_cruzado differs significantly from binomio (grafia / sin_cruce)
    if r.get("metodo") not in ("exacto", "sinonimo", "exacto_wcvp"):
        flags.append(f"METODO={r.get('metodo')}|DEC={r.get('decision')}")

    rec = {"idx": idx, "line": r["line"], "pagina": pg, "pdf_p": found_p, "nombre_comun": nc,
           "familia_impresa": r["familia_impresa"], "taxon_impreso": r["taxon_impreso"],
           "binomio": binom, "nombre_cruzado": r["nombre_cruzado"], "nombre_wcvp": r["nombre_wcvp"],
           "sinonimos": r["sinonimos"], "remisiones": r["remisiones"], "metodo": r["metodo"],
           "decision": r["decision"], "flags": flags, "snippet": snip}
    pit_results.append(rec)
    if flags:
        pit_issues.append(rec)
        if found_p:
            pix = pit_doc[found_p - 1].get_pixmap(dpi=140)
            pix.save(str(SCRATCH_IMG / f"pittier_imp{pg}_pdf{found_p}.png"))

pit_doc.close()
print(f"Pittier 40 verified against exact printed page: {40 - len(pit_issues)}/40 clean in OCR; {len(pit_issues)} flagged for visual/close inspection:")
for f in pit_issues:
    print(f"  #{f['idx']:2d} L{f['line']:3d} p.{f['pagina']} (pdf {f['pdf_p']}) | {f['nombre_comun']} | imp='{f['taxon_impreso']}' | cruz='{f['nombre_cruzado']}' -> WCVP='{f['nombre_wcvp']}' | {f['flags']}")
    print(f"       SNIP: {f['snippet'][:210]}")

(OUT / "a2_pittier40_exact.json").write_text(json.dumps({"results": pit_results, "flagged": pit_issues}, ensure_ascii=False, indent=2), encoding="utf-8")
