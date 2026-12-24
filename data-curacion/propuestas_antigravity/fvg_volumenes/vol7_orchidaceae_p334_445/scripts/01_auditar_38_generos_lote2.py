"""
01_auditar_38_generos_lote2.py
Segmenta y audita exhaustivamente los 38 géneros exactos del Lote 2 de FVG Vol. 7
(50. Epidendrum [continuación pp. 333-345] hasta 87. Maxillaria [pp. 426-445]).
Compara clave vs especies impresas vs total declarado por el libro para cada género,
incluyendo el cruce completo de Epidendrum con la clave de pp. 326-333 del Lote 1.
Guarda la auditoría estructurada en work_ocr/vol7_p334_445/lote2_38generos.json
y un volcado legible en work_ocr/vol7_p334_445/todas_especies_lote2_dump.txt.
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
WORK = FVG / "work_ocr" / "vol7_p334_445"

with open(FVG / "herramientas_fvg" / "gen_wcvp.pkl", "rb") as f:
    wdata = pickle.load(f)
G_SET = {g: set(v) for g, v in wdata["G"].items()}

GENERA_38 = [
    (50, "Epidendrum"), (51, "Epistephium"), (52, "Eriopsis"), (53, "Erycina"), (54, "Erythrodes"),
    (55, "Eulophia"), (56, "Eurystyles"), (57, "Galeandra"), (58, "Galeottia"), (59, "Gomphichis"),
    (60, "Gongora"), (61, "Guanchezia"), (62, "Habenaria"), (63, "Helonoma"), (64, "Hexisea"),
    (65, "Houlletia"), (66, "Huntleya"), (67, "Hylaeorchis"), (68, "Ionopsis"), (69, "Isochilus"),
    (70, "Jacquiniella"), (71, "Kegeliella"), (72, "Koellensteinia"), (73, "Leochilus"), (74, "Lepanthes"),
    (75, "Lepanthopsis"), (76, "Leucohyle"), (77, "Ligeophila"), (78, "Liparis"), (79, "Lockhartia"),
    (80, "Lueddemannia"), (81, "Lycaste"), (82, "Lyroglossa"), (83, "Macradenia"), (84, "Macroclinium"),
    (85, "Malaxis"), (86, "Masdevallia"), (87, "Maxillaria"),
]

md_txt = (PREP / "FVG_vol7_p334_445_texto_limpio.md").read_text(encoding="utf-8")
page_blocks = re.split(r"^##\s+\[p\.\s+(\d+|\?)\b[^\]]*\]\s*$", md_txt, flags=re.M)

stream = []
for i in range(1, len(page_blocks), 2):
    ps = page_blocks[i]
    pnum = int(ps) if ps.isdigit() else 0
    cur_col = "F"
    for ln in page_blocks[i + 1].splitlines():
        s = ln.strip()
        if not s or s == "---":
            continue
        m_c = re.match(r"^<!--\s*col:([A-Z])\s*-->$", s)
        if m_c:
            cur_col = m_c.group(1)
            continue
        if re.match(r"^\d{3}\s+[A-Z]", s) and len(s) < 35:
            continue
        if re.match(r"^[A-Z][a-zA-Zë]+\s+\d{3}$", s) and len(s) < 35:
            continue
        stream.append((pnum, cur_col, s))

# Locate start index for each of 50..87 (50 starts at index 0!)
gen_starts = [(50, "Epidendrum", 0, stream[0][0], "[continuation from p. 333]")]
search_from = 1
for gnum, gname in GENERA_38[1:]:
    found = None
    for idx in range(search_from, len(stream)):
        pnum, col, s = stream[idx]
        m = re.match(r"^(\d{2})[.,]\s+([A-Z][A-Za-z\-]{2,})\b", s)
        if m and int(m.group(1)) == gnum:
            cand = m.group(2).capitalize()
            if difflib.SequenceMatcher(None, cand.lower(), gname.lower()).ratio() >= 0.65:
                found = idx
                break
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
        print(f"WARNING: Genus NOT found: {gnum}. {gname}")

print(f"Generos ubicados: {len(gen_starts)}/38")

results = []
dump_lines = []
for i, (gnum, gname, idx0, p0, hdr_s) in enumerate(gen_starts):
    idx1 = gen_starts[i + 1][2] if i + 1 < len(gen_starts) else len(stream)
    slice_lines = stream[idx0:idx1]
    p_end = slice_lines[-1][0] if slice_lines else p0

    # Declared count
    intro_lines = []
    key_idx = None
    for k, (p, c, s) in enumerate(slice_lines):
        if gnum != 50 and k > 0 and re.search(r"Key\s+to\s+the\s+Species", s, re.I):
            key_idx = k
            break
        intro_lines.append(s)
        if len(intro_lines) > 85:
            break
    intro_txt = " ".join(intro_lines)
    decl_phrase, decl_num = "", None
    if gnum == 50:
        decl_num, decl_phrase = 66, "65 species + 1 hybrid in the flora area (p. 326, Lote 1)"
    else:
        nw = {"one": 1, "two": 2, "three": 3, "both": 2, "i": 1}
        m_hyb = re.search(r"(\d+)\s+of\s+these\s+plus\s+(\d+|I|1)\s+hybrids?\s+in\s+the\s+flora\s+area", intro_txt, re.I)
        m_fa = re.search(r"(\d+|one|two|three|both|all)\s+(?:of\s+(?:these|them)\s+)?in\s+the\s+flora\s+area", intro_txt, re.I)
        m_ve = re.search(r"(\d+|one|two|three|both|I)\s+in\s+Venezuela", intro_txt, re.I)
        m_mono = re.search(r"\b(monotypic|1\s+species|single\s+species)\b", intro_txt, re.I)
        if m_hyb:
            h2 = 1 if m_hyb.group(2).lower() == "i" else int(m_hyb.group(2))
            decl_num = int(m_hyb.group(1)) + h2
            decl_phrase = m_hyb.group(0)
        elif m_fa:
            tok = m_fa.group(1).lower()
            if tok == "all" and m_ve:
                t2 = m_ve.group(1).lower()
                decl_num = int(t2) if t2.isdigit() else nw.get(t2)
            elif tok.isdigit():
                decl_num = int(tok)
            else:
                decl_num = nw.get(tok)
            decl_phrase = intro_txt[max(0, m_fa.start() - 30):min(len(intro_txt), m_fa.end() + 15)]
        elif m_ve:
            tok = m_ve.group(1).lower()
            decl_num = int(tok) if tok.isdigit() else nw.get(tok)
            decl_phrase = intro_txt[max(0, m_ve.start() - 30):min(len(intro_txt), m_ve.end() + 15)]
        elif m_mono:
            decl_num = 1
            decl_phrase = intro_txt[max(0, m_mono.start() - 15):min(len(intro_txt), m_mono.end() + 35)]

    # Find treat_start after key (if key_idx found)
    treat_start = 0 if gnum == 50 else 1
    if key_idx is not None:
        treat_start = key_idx + 1
        for k in range(key_idx + 1, len(slice_lines)):
            p, c, s = slice_lines[k]
            if ".." not in s and "..." not in s and not re.match(r"^\d+[a-z]?[\.\(]", s):
                toks = s.split()
                if len(toks) >= 2:
                    w0 = re.sub(r"[^A-Za-z]", "", toks[0])
                    if len(w0) >= 4 and difflib.SequenceMatcher(None, w0.lower(), gname.lower()).ratio() >= 0.72:
                        ep_c = toks[1] if toks[1] not in ("x", "×") else (toks[2] if len(toks) > 2 else "")
                        if re.match(r"^[×x]?[a-zë\-]{3,}", ep_c):
                            treat_start = k
                            break

    # Scan treatments for ALL species headers of THIS genus
    raw_cands = []
    # For Epidendrum, p. 334 starts with continuation of E. althausenii!
    if gnum == 50:
        raw_cands.append({"k": 0, "p": 334, "genus": "Epidendrum", "epithet": "althausenii", "infra": "", "line": "[cont. from p.333]", "next2": ""})

    for k in range(treat_start, len(slice_lines)):
        p, c, s = slice_lines[k]
        if re.match(r"^[—–\-]", s):
            continue
        if re.search(r"\b(auct\.?\s*non|sensu|Fig\.|Key\s+to)\b", s, re.I):
            continue
        if ".." in s:
            continue
        nxt = slice_lines[k + 1][2] if k + 1 < len(slice_lines) else ""
        if re.search(r"^\s*(?:auct\.?\s*non|sensu\b)", nxt, re.I):
            continue
        toks = s.split()
        if len(toks) < 2:
            continue
        w0 = re.sub(r"[^A-Za-z]", "", toks[0])
        if len(w0) < 4:
            continue
        if difflib.SequenceMatcher(None, w0.lower(), gname.lower()).ratio() < 0.72:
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
        # Handle "sp. A"
        if ep_tok.lower() == "sp." and len(toks) > idx_ep + 1:
            raw_cands.append({"k": k, "p": p, "genus": gname, "epithet": f"sp. {toks[idx_ep+1]}", "infra": "", "line": s, "next2": s})
            continue
        ep_clean = re.sub(r"[^a-zë\-]", "", ep_tok.lower())
        if len(ep_clean) < 3 or not re.match(r"^[a-zë][a-zë\-]+$", ep_clean):
            continue
        if ep_clean in ("species", "sect", "subgen", "subtribe", "flora", "area", "are", "the", "and", "with", "from", "has", "was", "were", "can", "may", "but", "not", "also", "more", "most", "very", "often", "known", "based", "named", "found", "grows", "occurs", "complex"):
            continue
        rest_line = " ".join(toks[idx_ep + 1:])
        next_two = " ".join(slice_lines[j][2] for j in range(k, min(len(slice_lines), k + 3)))
        has_bib = bool(re.search(r"\b1[789]\d\d\b|\b200[0-5]\b|gen\.\s*sp\.|orchid\.|lindl\.|rchb\.|schltr\.|cogn\.|garay|steyerm\.|carnevali|foldats|romero|barb\.\s*rodr\.|repert\.|linnaea|ann\.|bot\.|nov\.|fl\.|mem\.|phytologia|ernstia|selbyana|lindleyana|harvard|luer|renz|sw\.|hook\.|poepp\.|hoehne|pabst|ames|kraenzl\.|dodson|schweinf\.|rolfe|dunst\.|l\.,|sp\.\s*pl\.|prodr\.|bot\.\s*reg\.", next_two, re.I))
        if re.match(r"^(?:is|are|was|were|has|have|can|may|occurs|grows|differs|resembles|belongs|seems|appears|represents|was|could|would|should|has)\b", rest_line, re.I):
            continue
        if not has_bib:
            continue
        is_syn_after_acc = False
        if raw_cands:
            last_k = raw_cands[-1]["k"]
            between = " ".join(slice_lines[j][2] for j in range(last_k + 1, k))
            if (k - last_k) <= 7 and not re.search(r"\b(?:m;|Amazonas|Bol[ií]var|Delta\s+Amacuro|Endemic|Fig\.|Epiphyte|Terrestrial|Herb|Plant|Cespitose|Lithophyte|Rain\s+forest|Cloud\s+forest|Wet\s+forest|Gallery|Savanna|Tepui|Expected)\b", between, re.I):
                is_syn_after_acc = True
        if is_syn_after_acc:
            continue
        infra = ""
        m_inf = re.search(r"\b(var\.|subsp\.|ssp\.)\s+([a-zë\-]{3,})\b", rest_line)
        if m_inf:
            rk = "subsp." if m_inf.group(1) in ("subsp.", "ssp.") else "var."
            infra = f"{rk} {m_inf.group(2)}"
        raw_cands.append({
            "k": k, "p": p, "genus": gname, "epithet": ("×" if is_hyb else "") + ep_clean,
            "infra": infra, "line": s, "next2": next_two[:180],
        })

    entries_g = []
    for ci, rc in enumerate(raw_cands):
        k0 = rc["k"]
        k1 = raw_cands[ci + 1]["k"] if ci + 1 < len(raw_cands) else len(slice_lines)
        body = " ".join(slice_lines[j][2] for j in range(k0, k1))
        rc["body"] = body
        rc["end_p"] = slice_lines[k1 - 1][0] if k1 > k0 else rc["p"]
        entries_g.append(rc)

    uniq_sp = [f"{e['genus']} {e['epithet']}" + (f" {e['infra']}" if e['infra'] else "") for e in entries_g]
    results.append({
        "gnum": gnum, "genero": gname, "p_ini": p0, "p_fin": p_end,
        "decl_num": decl_num, "decl_phrase": decl_phrase,
        "n_impresas": len(entries_g), "entries": entries_g,
    })

    ok_d = (decl_num is not None and ((gnum == 50 and len(entries_g) + 2 == decl_num) or (gnum != 50 and len(entries_g) == decl_num)))
    flag = "OK" if ok_d else "CHECK"
    print(f"  {gnum:2d}. {gname:16s} pp.{p0}-{p_end} | imp={len(entries_g):2d} | libro={str(decl_num or '?'):>3s} | {flag:5s} | {decl_phrase[:55]}")
    if flag == "CHECK":
        print(f"       imp: {[e['epithet'] + (' '+e['infra'] if e['infra'] else '') for e in entries_g]}")

    dump_lines.append(f"\n=== {gnum}. {gname} (pp. {p0}-{p_end}, decl={decl_num}, imp={len(entries_g)}) ===")
    for e in entries_g:
        sp = f"{e['genus']} {e['epithet']}" + (f" {e['infra']}" if e['infra'] else "")
        body = e["body"]
        m = re.search(r"([^.;]*(?:\d+\s*m\b|near\s+sea\s+level|Amazonas|Bol[ií]var|Delta\s+Amacuro|flora\s+area|Known\s+only|expected|cultiv|elevation)[^♦]*)", body, re.I)
        dist = m.group(1)[:420] if m else body[-350:]
        dump_lines.append(f"  [p.{e['p']}] {sp} || {dist}")

tot_imp = sum(r["n_impresas"] for r in results)
print(f"\nTOTAL: {len(results)} generos | {tot_imp} entradas segmentadas")
(WORK / "lote2_38generos.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
(WORK / "todas_especies_lote2_dump.txt").write_text("\n".join(dump_lines), encoding="utf-8")
