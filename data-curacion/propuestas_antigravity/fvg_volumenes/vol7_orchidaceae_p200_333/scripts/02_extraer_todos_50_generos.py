"""
02_extraer_todos_50_generos.py
Audita y segmenta los 50 géneros exactos de Orchidaceae en FVG Vol. 7, pp. 230-333
(1. Acacallis hasta 50. Epidendrum) directamente desde FVG_vol7_p200_333_texto_limpio.md
(excluyendo completamente la introducción histórica y clave de géneros de pp. 200-229).
Para cada uno de los 50 géneros:
  - Extrae la frase de total declarado por el libro
  - Extrae la lista completa de especies en la clave del género
  - Extrae todas las fichas de especie/variedad (ignorando sinónimos '—', 'auct. non', 'sensu' y sinónimos heterotípicos)
  - Compara clave vs impresas vs total declarado y lista cada discrepancia para verificación visual.
Guarda la auditoría estructurada en work_ocr/vol7_p200_333/lote1_50generos.json (fuera de data-curacion/).
"""
import collections
import difflib
import json
import pathlib
import pickle
import re

BASE = pathlib.Path(r"C:\proyectos\portal_web_flora_venezuela")
FVG = BASE / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana"
PREP = FVG / "preparado_claude"
WORK = FVG / "work_ocr" / "vol7_p200_333"

# Load WCVP botanical dict for exact epithet verification
with open(FVG / "herramientas_fvg" / "gen_wcvp.pkl", "rb") as f:
    wdata = pickle.load(f)
G_SET = {g: set(v) for g, v in wdata["G"].items()}

# The exact 50 genera in FVG Vol. 7 pp. 230-333 (alphabetical, numbered 1..50 in the book)
GENERA_50 = [
    (1, "Acacallis"), (2, "Acineta"), (3, "Aganisia"), (4, "Aracamunia"), (5, "Aspasia"),
    (6, "Aspidogyne"), (7, "Barbosella"), (8, "Baskervilla"), (9, "Batemannia"), (10, "Bifrenaria"),
    (11, "Bletia"), (12, "Bollea"), (13, "Brachionidium"), (14, "Brachystele"), (15, "Braemia"),
    (16, "Brassavola"), (17, "Brassia"), (18, "Bulbophyllum"), (19, "Campylocentrum"), (20, "Catasetum"),
    (21, "Cattleya"), (22, "Caularthron"), (23, "Chaubardia"), (24, "Chaubardiella"), (25, "Cheiradenia"),
    (26, "Chelyorchis"), (27, "Cleistes"), (28, "Clowesia"), (29, "Cochleanthes"), (30, "Comparettia"),
    (31, "Coryanthes"), (32, "Cranichis"), (33, "Cryptarrhena"), (34, "Cryptocentrum"), (35, "Cyclopogon"),
    (36, "Cycnoches"), (37, "Cyrtopodium"), (38, "Diadenium"), (39, "Dichaea"), (40, "Dimerandra"),
    (41, "Dipteranthus"), (42, "Discyphus"), (43, "Dryadella"), (44, "Duckeella"), (45, "Dunstervillea"),
    (46, "Elleanthus"), (47, "Eloyella"), (48, "Eltroplectris"), (49, "Encyclia"), (50, "Epidendrum"),
]

md_txt = (PREP / "FVG_vol7_p200_333_texto_limpio.md").read_text(encoding="utf-8")
page_blocks = re.split(r"^##\s+\[p\.\s+(\d+|\?)\b[^\]]*\]\s*$", md_txt, flags=re.M)

# Build clean line stream with page numbers from p. 229 onwards
stream = []  # list of (pnum, col_tag, line_str)
for i in range(1, len(page_blocks), 2):
    ps = page_blocks[i]
    pnum = int(ps) if ps.isdigit() else 0
    if pnum < 229:
        continue
    cur_col = "F"
    for ln in page_blocks[i + 1].splitlines():
        s = ln.strip()
        if not s or s == "---":
            continue
        m_c = re.match(r"^<!--\s*col:([A-Z])\s*-->$", s)
        if m_c:
            cur_col = m_c.group(1)
            continue
        # Skip running page header like "234 ORCHIDACEAE" or "Brachionidium 245"
        if re.match(r"^\d{3}\s+[A-Z]", s) and len(s) < 35:
            continue
        if re.match(r"^[A-Z][a-zA-Zë]+\s+\d{3}$", s) and len(s) < 35:
            continue
        stream.append((pnum, cur_col, s))

# Locate start index in stream for each of the 50 numbered genera
gen_starts = []
search_from = 0
for gnum, gname in GENERA_50:
    found = None
    # Pass 1: exact or close match on "^<gnum>. <GENUS>"
    for idx in range(search_from, len(stream)):
        pnum, col, s = stream[idx]
        m = re.match(r"^(\d{1,2})[.,]\s+([A-Z][A-Za-z\-]{2,})\b", s)
        if m and int(m.group(1)) == gnum:
            cand = m.group(2).capitalize()
            if difflib.SequenceMatcher(None, cand.lower(), gname.lower()).ratio() >= 0.72:
                found = idx
                break
    # Pass 2: fuzzy without number (in case OCR ate number)
    if found is None:
        for idx in range(search_from, len(stream)):
            pnum, col, s = stream[idx]
            if gname.upper() in s.upper() and re.search(r"^[(\d\s.,]*[A-Z]{4,}", s) and len(s) < 120:
                if ".." not in s and not s.startswith("Fig"):
                    found = idx
                    break
    if found is not None:
        gen_starts.append((gnum, gname, found, stream[found][0], stream[found][2]))
        search_from = found + 1
    else:
        print(f"WARNING: Genus header NOT found: {gnum}. {gname}")

print(f"Géneros ubicados exactamente: {len(gen_starts)}/50")

# Now analyze each genus slice cleanly!
results = []
for i, (gnum, gname, idx0, p0, hdr_s) in enumerate(gen_starts):
    idx1 = gen_starts[i + 1][2] if i + 1 < len(gen_starts) else len(stream)
    slice_lines = stream[idx0:idx1]
    p_end = slice_lines[-1][0] if slice_lines else p0

    # Join lines for genus intro + key + species scan
    joined_all = "\n".join(f"[{p}] {s}" for p, c, s in slice_lines)

    # 1. Declared count in genus intro (before "Key to the Species" or first species entry)
    intro_lines = []
    key_idx = None
    for k, (p, c, s) in enumerate(slice_lines):
        if k > 0 and re.search(r"Key\s+to\s+the\s+Species", s, re.I):
            key_idx = k
            break
        intro_lines.append(s)
        if len(intro_lines) > 80:
            break
    intro_txt = " ".join(intro_lines)
    decl_phrase = ""
    decl_num = None
    # Match patterns like "26 in Venezuela, 21 of these plus 4 hybrids in the flora area" or "1 in Venezuela" or "monotypic"
    m_hyb = re.search(r"(\d+)\s+of\s+these\s+plus\s+(\d+)\s+hybrids?\s+in\s+the\s+flora\s+area", intro_txt, re.I)
    m_fa = re.search(r"(\d+|one|two|three|both|all)\s+(?:of\s+(?:these|them)\s+)?in\s+the\s+flora\s+area", intro_txt, re.I)
    m_ve = re.search(r"(\d+|one|two|three|both)\s+in\s+Venezuela", intro_txt, re.I)
    m_mono = re.search(r"\b(monotypic|1\s+species)\b", intro_txt, re.I)
    nw = {"one": 1, "two": 2, "three": 3, "both": 2}
    if m_hyb:
        decl_num = int(m_hyb.group(1)) + int(m_hyb.group(2))
        decl_phrase = m_hyb.group(0)
    elif m_fa:
        tok = m_fa.group(1).lower()
        if tok == "all":
            # Look just before for "X in Venezuela"
            if m_ve and m_ve.group(1).isdigit():
                decl_num = int(m_ve.group(1))
            elif m_ve and m_ve.group(1).lower() in nw:
                decl_num = nw[m_ve.group(1).lower()]
        elif tok.isdigit():
            decl_num = int(tok)
        elif tok in nw:
            decl_num = nw[tok]
        decl_phrase = intro_txt[max(0, m_fa.start() - 35):min(len(intro_txt), m_fa.end() + 15)]
    elif m_ve:
        tok = m_ve.group(1).lower()
        decl_num = int(tok) if tok.isdigit() else nw.get(tok)
        decl_phrase = intro_txt[max(0, m_ve.start() - 35):min(len(intro_txt), m_ve.end() + 15)]
    elif m_mono:
        decl_num = 1
        decl_phrase = intro_txt[max(0, m_mono.start() - 20):min(len(intro_txt), m_mono.end() + 40)]

    # 2. Parse Key to the Species (if present)
    key_species = []
    treat_start = 1
    if key_idx is not None:
        g_init = gname[0]
        # Walk from key_idx until the first species treatment line (starts with full Genus + epithet + author/year, no dotted leader)
        treat_start = key_idx + 1
        for k in range(key_idx + 1, len(slice_lines)):
            p, c, s = slice_lines[k]
            # Check if this is start of first species treatment!
            # Species treatment starts with full genus name (or close OCR match) + lowercase epithet + author/comma/year, without ".."
            if ".." not in s and "..." not in s and not re.match(r"^\d+[a-z]?[\.\(]", s):
                toks = s.split()
                if len(toks) >= 2:
                    w0 = re.sub(r"[^A-Za-z]", "", toks[0])
                    if len(w0) >= 4 and difflib.SequenceMatcher(None, w0.lower(), gname.lower()).ratio() >= 0.78:
                        ep_c = toks[1] if toks[1] not in ("x", "×") else (toks[2] if len(toks) > 2 else "")
                        if re.match(r"^[×x]?[a-zë\-]{3,}", ep_c):
                            treat_start = k
                            break
            # Extract dotted key terminal: "... G. epithet" or "G. xepithet"
            for m_k in re.finditer(rf"(?:\.{{2,}}|\s)\s*({g_init}\.|{re.escape(gname)})\s+([×x]?\s*[a-zë\-]{{3,}}(?:\s+[×x]\s+{g_init}\.\s+[a-zë\-]+)?(?:\s+(?:var\.|subsp\.)\s+[a-zë\-]+)?)\s*$", s):
                ep_k = re.sub(r"\s+", " ", m_k.group(2)).strip(" .;,")
                # Clean accidental leading 'x' glued to epithet only if valid hybrid
                sp_k = f"{gname} {ep_k}"
                if sp_k not in key_species:
                    key_species.append(sp_k)
            # Also catch wrapped key line where genus+epithet is alone on the line right-aligned (e.g. "B. macrostachya")
            m_k2 = re.match(rf"^{g_init}\.\s+([×x]?\s*[a-zë\-]{{3,}}(?:\s+(?:var\.|subsp\.)\s+[a-zë\-]+)?)\s*$", s)
            if m_k2:
                sp_k = f"{gname} {m_k2.group(1).strip()}"
                if sp_k not in key_species:
                    key_species.append(sp_k)

    # 3. Scan treatments for ALL species headers of THIS genus!
    # Rule: A real species treatment header in FVG Vol. 7:
    #   - starts with full genus name (fuzzy >= 0.78 to gname) + epithet (optional ×)
    #   - is NOT preceded by em-dash (— / –)
    #   - does NOT contain "auct. non" or "sensu" (on this line or the immediate next line!)
    #   - is NOT immediately followed by another full genus+epithet header (or if two appear back-to-back before the description, the 2nd is a heterotypic synonym in italics!)
    #   Wait: even better! In FVG, the accepted species header ALWAYS comes FIRST (right after the previous entry's "Fig. NNN." or distribution sentence ending in "."), and any heterotypic synonyms in italics come RIGHT AFTER the accepted species' citation and BEFORE the morphological description ("Epiphyte", "Terrestrial", "Herb", "Plant", "Cespitose", "Lithophyte", etc.)!
    raw_cands = []
    for k in range(treat_start, len(slice_lines)):
        p, c, s = slice_lines[k]
        if re.match(r"^[—–\-]", s):
            continue
        if re.search(r"\b(auct\.?\s*non|sensu|Fig\.|Key\s+to)\b", s, re.I):
            continue
        if ".." in s:
            continue
        # Check if next line has "auct. non" or "sensu" (wrapped citation!)
        nxt = slice_lines[k + 1][2] if k + 1 < len(slice_lines) else ""
        if re.search(r"^\s*(?:auct\.?\s*non|sensu\b)", nxt, re.I):
            continue
        toks = s.split()
        if len(toks) < 2:
            continue
        w0 = re.sub(r"[^A-Za-z]", "", toks[0])
        if len(w0) < 4:
            continue
        if difflib.SequenceMatcher(None, w0.lower(), gname.lower()).ratio() < 0.78:
            continue
        idx_ep = 1
        is_hyb = False
        if toks[1] in ("x", "×", "X") and len(toks) >= 3:
            is_hyb = True
            idx_ep = 2
        ep_tok = toks[idx_ep]
        if ep_tok.startswith(("×", "x")) and len(ep_tok) > 5 and ep_tok[1:].lower() in G_SET.get(gname, set()):
            is_hyb = True
            ep_tok = ep_tok[1:]
        ep_clean = re.sub(r"[^a-zë\-]", "", ep_tok.lower())
        if len(ep_clean) < 3 or not re.match(r"^[a-zë][a-zë\-]+$", ep_clean):
            continue
        if ep_clean in ("species", "sect", "subgen", "subtribe", "flora", "area", "are", "the", "and", "with", "from", "has", "was", "were", "can", "may", "but", "not", "also", "more", "most", "very", "often", "known", "based", "named", "found", "grows", "occurs"):
            continue
        # Must look like a taxonomic citation line (author uppercase or year or in WCVP + not a prose sentence)
        rest_line = " ".join(toks[idx_ep + 1:])
        next_two = " ".join(slice_lines[j][2] for j in range(k, min(len(slice_lines), k + 3)))
        has_bib = bool(re.search(r"\b1[789]\d\d\b|\b200[0-5]\b|gen\.\s*sp\.|orchid\.|lindl\.|rchb\.|schltr\.|cogn\.|garay|steyerm\.|carnevali|foldats|romero|barb\.\s*rodr\.|repert\.|linnaea|ann\.|bot\.|nov\.|fl\.|mem\.|phytologia|ernstia|selbyana|lindleyana|harvard", next_two, re.I))
        # Reject prose sentences like "Catasetum xdunstervillei is a showy natural hybrid..."
        if re.match(r"^(?:is|are|was|were|has|have|can|may|occurs|grows|differs|resembles|belongs|seems|appears|represents)\b", rest_line, re.I):
            continue
        if not has_bib:
            continue
        # Check if previous non-empty line was a citation (meaning THIS line is a heterotypic synonym in italics!)
        prev_txt = " ".join(slice_lines[j][2] for j in range(max(treat_start, k - 3), k))
        # Look for description or distribution between last accepted cand and here
        is_syn_after_acc = False
        if raw_cands:
            last_k = raw_cands[-1]["k"]
            between = " ".join(slice_lines[j][2] for j in range(last_k + 1, k))
            # If there's NO habitat/altitude/distribution/Fig AND fewer than 8 lines between last header and this one,
            # this is almost certainly a heterotypic synonym of the previous accepted species!
            if (k - last_k) <= 7 and not re.search(r"\b(?:m;|Amazonas|Bol[ií]var|Delta\s+Amacuro|Endemic|Fig\.|Epiphyte|Terrestrial|Herb|Plant|Cespitose|Lithophyte|Rain\s+forest|Cloud\s+forest|Wet\s+forest|Gallery|Savanna|Tepui)\b", between, re.I):
                is_syn_after_acc = True
        if is_syn_after_acc:
            continue
        # Check if infraspecific variety/subsp.
        infra = ""
        m_inf = re.search(r"\b(var\.|subsp\.|ssp\.)\s+([a-zë\-]{3,})\b", rest_line)
        if m_inf:
            rk = "subsp." if m_inf.group(1) in ("subsp.", "ssp.") else "var."
            infra = f"{rk} {m_inf.group(2)}"
        raw_cands.append({
            "k": k, "p": p, "genus": gname, "epithet": ("×" if is_hyb else "") + ep_clean,
            "infra": infra, "line": s, "next2": next_two[:180],
        })

    # Attach body text to each raw_cand
    entries_g = []
    for ci, rc in enumerate(raw_cands):
        k0 = rc["k"]
        k1 = raw_cands[ci + 1]["k"] if ci + 1 < len(raw_cands) else len(slice_lines)
        body = " ".join(slice_lines[j][2] for j in range(k0, k1))
        rc["body"] = body
        rc["end_p"] = slice_lines[k1 - 1][0] if k1 > k0 else rc["p"]
        entries_g.append(rc)

    # Unique species count (ignoring var. autonyms split if base species has varieties)
    uniq_sp = sorted({f"{e['genus']} {e['epithet']}" for e in entries_g})
    results.append({
        "gnum": gnum, "genero": gname, "p_ini": p0, "p_fin": p_end,
        "decl_num": decl_num, "decl_phrase": decl_phrase,
        "key_species": key_species, "n_clave": len(key_species),
        "n_impresas": len(uniq_sp), "entries": entries_g,
    })

    # Print status line
    ok_d = (decl_num is None or decl_num == len(uniq_sp))
    ok_k = (len(key_species) == 0 or len(key_species) == len(uniq_sp))
    flag = "OK" if (ok_d and ok_k) else "DIFF!"
    print(f"  {gnum:2d}. {gname:16s} pp.{p0}-{p_end} | clave={len(key_species):2d} | imp={len(uniq_sp):2d} | libro={str(decl_num or '?'):>3s} | {flag:5s} | {decl_phrase[:55]}")
    if flag == "DIFF!":
        print(f"       impresas: {[e['epithet'] + (' '+e['infra'] if e['infra'] else '') for e in entries_g]}")
        if key_species:
            print(f"       clave:    {[x.split(' ', 1)[1] for x in key_species]}")

tot_imp = sum(r["n_impresas"] for r in results)
tot_diff = sum(1 for r in results if not ((r["decl_num"] is None or r["decl_num"] == r["n_impresas"]) and (r["n_clave"] == 0 or r["n_clave"] == r["n_impresas"])))
print(f"\nTOTAL: {len(results)} géneros | {tot_imp} especies segmentadas | {tot_diff} géneros con diferencia a revisar")
with open(WORK / "lote1_50generos.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=1)
