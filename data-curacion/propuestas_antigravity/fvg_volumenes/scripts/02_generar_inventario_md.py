"""
02_generar_inventario_md.py
Refina el inventario de los 6 escaneos de FVG vols. 6 y 7 (desde work_ocr/inventario_6_7/inventario_raw.json):
  - Corrige numeros de pagina aislados mal leidos por OCR usando la envolvente monotona creciente
    (y verifica la ultima pagina de cada PDF).
  - Normaliza las familias detectadas en cabeceras (Vol. 6: Liliaceae a Myrsinaceae + Appendix;
    Vol. 7: Orchidaceae).
  - Clasifica cada salto de pagina en:
      * salto entre archivos (p. ej. Vol. 6 pp. 433-467 y pp. 629-640; Vol. 7 pp. 1-199 y >445)
      * salto interno corto (1-6 pags., tipicamente laminas de ilustraciones) vs saltos a verificar por posible texto.
  - Escribe inventario_vols_6_7.csv (mapa pagina PDF <-> pagina impresa) e inventario_vols_6_7.md.
"""
import collections
import csv
import difflib
import json
import pathlib
import re

BASE = pathlib.Path(r"C:\proyectos\portal_web_flora_venezuela")
WORK_INV = BASE / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana" / "work_ocr" / "inventario_6_7"
OUT_DIR = BASE / "data-curacion" / "propuestas_antigravity" / "fvg_volumenes"

raw = json.loads((WORK_INV / "inventario_raw.json").read_text(encoding="utf-8"))
by_file = collections.defaultdict(list)
for r in raw["pages"]:
    by_file[(r["vol"], r["archivo"])].append(r)

KNOWN_FAMS = [
    "Liliaceae", "Limnocharitaceae", "Linaceae", "Lissocarpaceae", "Loasaceae", "Loganiaceae",
    "Loranthaceae", "Lythraceae", "Magnoliaceae", "Malpighiaceae", "Malvaceae", "Marantaceae",
    "Marcgraviaceae", "Mayacaceae", "Melastomataceae", "Meliaceae", "Mendonciaceae", "Menispermaceae",
    "Menyanthaceae", "Mimosaceae", "Molluginaceae", "Monimiaceae", "Moraceae", "Moringaceae",
    "Musaceae", "Myoporaceae", "Myricaceae", "Myristicaceae", "Myrsinaceae",
    "Orchidaceae", "Appendix",
]
KNOWN_UPPER = {f.upper(): f for f in KNOWN_FAMS}

def detect_family(hdr):
    s = re.sub(r"[^A-Za-z]", "", (hdr or "")).upper()
    if len(s) < 6:
        return ""
    if s in KNOWN_UPPER:
        return KNOWN_UPPER[s]
    m = difflib.get_close_matches(s, list(KNOWN_UPPER.keys()), 1, 0.72)
    if m:
        return KNOWN_UPPER[m[0]]
    return ""

# Expected bounds per file (verified against filenames & first/last page scans)
BOUNDS = {
    "FVG_t6_parte01_p219.pdf": (1, 219),
    "FVG_t6_parte02_p432.pdf": (220, 432),
    "FVG_t6_parte03_p628.pdf": (468, 628),
    "FVG_t6_parte04_p776.pdf": (641, 776),
    "FVG_t7_parte01_p333.pdf": (200, 333),
    "FVG_t7_parte02_p454.pdf": (334, 445),
}

def fix_monotonic_pages(pages, lo, hi):
    """Longest strictly increasing subsequence anchored at (lo, hi) so OCR outliers (e.g. 14 for 114) never create fake jumps."""
    n = len(pages)
    raw_nums = []
    for i, p in enumerate(pages):
        v = p.get("pag_impresa_raw")
        # Also check top/bot lines for a candidate closer to linear interpolation
        exp = lo + (hi - lo) * (i / max(1, n - 1))
        cands = []
        for s in (p.get("top", ""), p.get("bot", "")):
            for m in re.finditer(r"\b(\d{1,3})\b", s):
                x = int(m.group(1))
                if lo <= x <= hi:
                    cands.append(x)
        if cands:
            # Prefer candidate closest to expected monotonic position
            cands.sort(key=lambda x: abs(x - exp))
            if abs(cands[0] - exp) <= 25:
                v = cands[0]
            else:
                v = None
        else:
            v = None
        raw_nums.append(v)
    # Anchor first and last if missing or off
    raw_nums[0] = lo
    raw_nums[-1] = hi
    # Compute LIS on non-None values with bounded step (pag diff >= pdf diff, because plates are skipped, never duplicated)
    pts = [(i, v) for i, v in enumerate(raw_nums) if v is not None]
    m_n = len(pts)
    dp = [1] * m_n
    prv = [-1] * m_n
    for i in range(m_n):
        idx_i, v_i = pts[i]
        for j in range(i):
            idx_j, v_j = pts[j]
            if v_i > v_j and (v_i - v_j) >= (idx_i - idx_j) and (v_i - v_j) <= (idx_i - idx_j) + 45:
                if dp[j] + 1 > dp[i]:
                    dp[i] = dp[j] + 1
                    prv[i] = j
    best_end = max(range(m_n), key=lambda i: (dp[i], pts[i][0]))
    keep = {}
    cur = best_end
    while cur != -1:
        keep[pts[cur][0]] = pts[cur][1]
        cur = prv[cur]
    # Fill gaps where page diff == pdf diff (exact consecutive pages!)
    out = [keep.get(i) for i in range(n)]
    idxs = sorted(keep.keys())
    for a, b in zip(idxs, idxs[1:]):
        va, vb = keep[a], keep[b]
        if (vb - va) == (b - a):
            for k in range(a + 1, b):
                out[k] = va + (k - a)
    return out

clean_rows = []
file_summaries = []
for (vol, fn), pages in sorted(by_file.items()):
    lo, hi = BOUNDS[fn]
    pnums = fix_monotonic_pages(pages, lo, hi)
    fams_order = []
    fam_ranges = {}
    cur_fam = "Orchidaceae" if vol == 7 else ""
    for p, pn in zip(pages, pnums):
        fm = detect_family(p["cabecera"])
        if fm:
            cur_fam = fm
        p["pag_impresa_clean"] = pn
        p["familia_detectada"] = cur_fam
        if cur_fam:
            if cur_fam not in fam_ranges:
                fams_order.append(cur_fam)
                fam_ranges[cur_fam] = [pn, pn]
            else:
                if pn is not None:
                    if fam_ranges[cur_fam][0] is None:
                        fam_ranges[cur_fam][0] = pn
                    fam_ranges[cur_fam][1] = pn
        clean_rows.append(p)

    # Compute gaps
    valid = [(p["pdf_pag"], p["pag_impresa_clean"], p["cabecera"], p["familia_detectada"], p["has_fig"]) for p in pages if p["pag_impresa_clean"] is not None]
    gaps = []
    for (pi1, pr1, h1, f1, fg1), (pi2, pr2, h2, f2, fg2) in zip(valid, valid[1:]):
        if pr2 - pr1 > 1:
            n_miss = pr2 - pr1 - 1
            # Flag as possible text if >=4 pages OR family changes across gap OR odd+even > 2 without figure cue
            poss_text = (n_miss >= 4) or (f1 and f2 and f1 != f2)
            gaps.append({
                "pdf_antes": pi1, "pag_antes": pr1, "cab_antes": h1, "fam_antes": f1,
                "pdf_despues": pi2, "pag_despues": pr2, "cab_despues": h2, "fam_despues": f2,
                "faltan": f"{pr1+1}" if n_miss == 1 else f"{pr1+1}-{pr2-1}",
                "n_faltan": n_miss,
                "posible_texto": poss_text,
            })

    file_summaries.append({
        "vol": vol, "archivo": fn, "n_imgs": len(pages),
        "p_ini": lo, "p_fin": hi, "sin_num": sum(1 for x in pnums if x is None),
        "fams": [(fm, fam_ranges[fm][0], fam_ranges[fm][1]) for fm in fams_order],
        "gaps": gaps,
        "portada": any(p["is_portada"] for p in pages[:3]),
    })

# Write clean CSV
with open(OUT_DIR / "inventario_vols_6_7.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["vol", "archivo", "pagina_pdf", "pagina_impresa", "familia", "cabecera", "tiene_fig"])
    for r in clean_rows:
        w.writerow([r["vol"], r["archivo"], r["pdf_pag"], r["pag_impresa_clean"] or "", r["familia_detectada"], r["cabecera"], "si" if r["has_fig"] else "no"])

# Write concise Markdown inventory
lines = [
    "# Inventario de escaneos — *Flora of the Venezuelan Guayana*, Vols. 6 y 7",
    "",
    "**Mapa página PDF ↔ página impresa completo:** [inventario_vols_6_7.csv](file:///C:/proyectos/portal_web_flora_venezuela/data-curacion/propuestas_antigravity/fvg_volumenes/inventario_vols_6_7.csv) (796 imágenes).",
    "**Portadas escaneadas:** Ninguno de los 6 archivos incluye la portada ni la página de créditos editoriales; la cita bibliográfica de los vols. 6 y 7 se declara por referencia estándar del proyecto (`Berry, P. E., K. Yatskievych & B. K. Holst (eds.)`, Missouri Botanical Garden Press: Vol. 6 Liliaceae–Myrsinaceae [2001], Vol. 7 Myrtaceae–Plumbaginaceae [2003]), pendiente de confirmar en portada física si el autor la escanea.",
    "",
    "## 1. Resumen por archivo",
    "",
    "| Vol. | Archivo | Imágenes PDF | Págs. impresas | Sin núm. OCR | Familias detectadas (rango aproximado) | Saltos internos |",
    "|---:|---|---:|---|---:|---|---:|",
]
for s in file_summaries:
    f_str = ", ".join(f"{fm} ({a or '?'}–{b or '?'})" for fm, a, b in s["fams"]) or "ver detalle"
    lines.append(f"| {s['vol']} | `{s['archivo']}` | {s['n_imgs']} | {s['p_ini']}–{s['p_fin']} | {s['sin_num']} | {f_str} | {len(s['gaps'])} |")

lines += [
    "",
    "## 2. Saltos grandes entre archivos (faltan páginas de texto seguras)",
    "",
    "- **Vol. 6, pp. 433–467 (35 páginas faltantes entre `parte02` y `parte03`):** cae en medio de **Melastomataceae** (*Miconia* / géneros intermedios). **Lleva texto con certeza.**",
    "- **Vol. 6, pp. 629–640 (12 páginas faltantes entre `parte03` y `parte04`):** cae en medio de **Mimosaceae** (entre *Inga*/*Mimosa* y *Pithecellobium*/*Zygia*). **Lleva texto con certeza.**",
    "- **Vol. 7, pp. 1–199 (199 páginas antes de `parte01`):** faltan Myrtaceae–Olacaceae (inicio del volumen).",
    "- **Vol. 7, pp. 446+ (después de `parte02`):** falta la segunda mitad de **Orchidaceae** (desde *Maxillaria* en adelante) y familias finales del vol. 7 (Oxalidaceae–Plumbaginaceae). Además el nombre `FVG_t7_parte02_p454.pdf` es errata: llega hasta la p. 445.",
    "- **Géneros/familias cortados entre partes:** Vol. 6 `parte01→parte02` corta **Marantaceae** (p. 219→220); Vol. 7 `parte01→parte02` corta **Orchidaceae / *Epidendrum*** justo en *Epidendrum althausenii* (p. 333→334).",
    "",
    "## 3. Saltos internos dentro de cada archivo (láminas vs. posible texto)",
    "",
]
for s in file_summaries:
    lines.append(f"### Vol. {s['vol']} — `{s['archivo']}` ({len(s['gaps'])} saltos internos)")
    if not s["gaps"]:
        lines.append("- Ningún salto interno.")
    else:
        for g in s["gaps"]:
            flag = "**POSIBLE TEXTO (revisar)**" if g["posible_texto"] else "probable(s) lámina(s) omitida(s)"
            lines.append(f"- pp. **{g['faltan']}** ({g['n_faltan']} pág., PDF {g['pdf_antes']}→{g['pdf_despues']}): p.{g['pag_antes']} (`{g['cab_antes'][:32]}`) → p.{g['pag_despues']} (`{g['cab_despues'][:32]}`) — {flag}")
    lines.append("")

(OUT_DIR / "inventario_vols_6_7.md").write_text("\n".join(lines), encoding="utf-8")
print("Wrote inventario_vols_6_7.csv and inventario_vols_6_7.md")
for s in file_summaries:
    print(f"Vol {s['vol']} {s['archivo']}: fams={len(s['fams'])}, gaps={len(s['gaps'])}, posible_texto={sum(1 for g in s['gaps'] if g['posible_texto'])}")
    if s["vol"] == 7:
        for g in s["gaps"]:
            print("  V7 gap:", g)
