"""
01_auditar_generos_vol7.py
Lee FVG_vol7_p200_333_texto_limpio.md (solo tratamientos, desde p. 230 hasta p. 333)
y FVG_vol7_p200_333_fichas.jsonl para listar TODOS los géneros numerados del Lote 1
con:
  - número de género y nombre
  - páginas que abarca
  - total declarado por el libro (en la flora area / en Venezuela)
  - especies listadas en la clave del género (Key to the Species of ...)
  - especies segmentadas actualmente en fichas.jsonl
  - especies que faltan o sobran en cada género (para no perder ni una sola especie!)
"""
import collections
import json
import pathlib
import re

BASE = pathlib.Path(r"C:\proyectos\portal_web_flora_venezuela")
PREP = BASE / "data-fuentes" / "biblioteca_referencia" / "flora_venezuelan_guayana" / "preparado_claude"
OUT_S = BASE / "data-curacion" / "propuestas_antigravity" / "fvg_volumenes" / "vol7_orchidaceae_p200_333"
OUT_S.mkdir(parents=True, exist_ok=True)

md_txt = (PREP / "FVG_vol7_p200_333_texto_limpio.md").read_text(encoding="utf-8")
fichas = [json.loads(l) for l in (PREP / "FVG_vol7_p200_333_fichas.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

# Split texto_limpio.md by pages: "## [p. 200 | img 0000 | ...]"
page_blocks = re.split(r"^##\s+\[p\.\s+(\d+|\?)\b[^\]]*\]\s*$", md_txt, flags=re.M)
pages = []  # list of (pnum_int, text)
for i in range(1, len(page_blocks), 2):
    ps = page_blocks[i]
    txt = page_blocks[i + 1]
    pnum = int(ps) if ps.isdigit() else 0
    pages.append((pnum, txt))

print(f"Páginas en texto_limpio.md: {len(pages)} (rango {min(p for p,_ in pages if p)}-{max(p for p,_ in pages if p)})")

# Find all numbered genus headers from p. 229 onwards: e.g. "1. ACACALLIS", "5. ASPASIA", "46. EPIDENDRUM"
gen_headers = []
for pnum, txt in pages:
    if pnum < 228:
        continue
    for m in re.finditer(r"(?:^|\n)\s*(\d{1,2})\.\s+([A-Z][A-Z\-]{2,})\b([^\n]{0,120})", txt):
        gnum = int(m.group(1))
        gname = m.group(2).capitalize()
        rest = m.group(3)
        # Filter out key lines (key lines have lowercase words or ".." or aren't all-caps genus headers)
        if m.group(2) in ("KEY", "THE", "FIG", "AND", "FOR", "NOT", "BUT", "ALL", "ONE", "TWO", "BOL", "AMA", "DEL"):
            continue
        if ".." in rest or "..." in rest:
            continue
        # Must look like a genus author/subtribe line or followed by "by ..."
        if re.search(r"[A-Z][a-z]+\.|\[Subtribe|Gen\.|Sp\.|Orchid\.|Lindl|Rchb|Sw\.|Schltr|Garay|Cogn|Kunth|Hook|Rich|L\.|Aubl|Poepp|Barb|Carnevali|Romero|Benth|Klotzsch|Ruiz|Vell|Bradea|Fl\.|Icon\.|Ann\.|Bot\.", rest) or gnum <= 60:
            # Verify monotonic genus number roughly (1..60)
            if 1 <= gnum <= 60 and not re.search(r"\b(?:cm|mm|long|wide|petals|sepals|flowers|leaves|lip)\b", rest, re.I):
                gen_headers.append((pnum, gnum, gname, rest.strip()[:80]))

# Deduplicate by (gnum, gname)
seen_g = set()
genera = []
for pnum, gnum, gname, rest in gen_headers:
    if (gnum, gname) not in seen_g:
        seen_g.add((gnum, gname))
        genera.append({"pnum": pnum, "gnum": gnum, "genero": gname, "hdr": rest})

genera.sort(key=lambda x: (x["pnum"], x["gnum"]))
print(f"\nGéneros numerados detectados ({len(genera)}):")

# Full text from p. 228 onwards with page markers
full_treat = "\n".join(f"\n<<<PAGE {p}>>>\n{t}" for p, t in pages if p >= 228)

# Locate each genus slice in full_treat to extract declared count + key species
fichas_by_gen = collections.defaultdict(list)
for fi, f in enumerate(fichas):
    if (f.get("page") or 0) >= 229:
        fichas_by_gen[f["genus"]].append((fi, f["page"], f"{f['genus']} {f['epithet']} {f['infra']}".strip(), f["flags"]))

for idx, g in enumerate(genera):
    pat = rf"{g['gnum']}\.\s+{g['genero'].upper()}\b"
    m0 = re.search(pat, full_treat)
    start = m0.start() if m0 else 0
    if idx + 1 < len(genera):
        gn = genera[idx + 1]
        m1 = re.search(rf"{gn['gnum']}\.\s+{gn['genero'].upper()}\b", full_treat[start + 10:])
        end = (start + 10 + m1.start()) if m1 else len(full_treat)
    else:
        end = len(full_treat)
    chunk = full_treat[start:end]

    # Extract declared species count in flora area / Venezuela
    decl = ""
    # Common FVG patterns: "X in the flora area", "X of these in the flora area", "X in Venezuela", "A monotypic genus", "1 species"
    m_d = re.search(r"([^\n.]{0,90}(?:in the flora area|in Venezuela|monotypic|only\s+\d+\s+species)[^\n.]{0,50}\.)", chunk[:3500], re.I)
    if m_d:
        decl = re.sub(r"\s+", " ", m_d.group(1)).strip()

    # Extract species from "Key to the Species of <Genus>"
    key_spp = []
    m_k = re.search(r"Key\s+to\s+the\s+Species\s+of\s+" + re.escape(g["genero"]), chunk, re.I)
    if m_k:
        # Key ends where the first bold species description starts (usually genus full name + author + publication/year)
        k_chunk = chunk[m_k.start():]
        # Find dotted lines ending in "G. epithet" or "Genus epithet"
        # Stop at first line matching "^<Genus> <epithet> <Author>" without dots
        k_lines = k_chunk.splitlines()
        in_key = True
        for ln in k_lines[1:]:
            if not in_key:
                break
            if re.match(rf"^\s*{re.escape(g['genero'])}\s+[a-zë\-]+\s+[\(\[A-Z]", ln) and ".." not in ln and "..." not in ln:
                in_key = False
                break
            # Match "... G. epithet" or "... G. xepithet"
            m_ke = re.search(rf"\.\s*({g['genero'][0]}\.|{re.escape(g['genero'])})\s+([×x]?\s*[a-zë\-]+(?:\s+(?:var\.|subsp\.)\s+[a-zë\-]+)?)\s*$", ln)
            if m_ke:
                sp_k = f"{g['genero']} {m_ke.group(2).strip()}"
                if sp_k not in key_spp:
                    key_spp.append(sp_k)

    flist = fichas_by_gen.get(g["genero"], [])
    f_uniq = sorted({x[2] for x in flist})
    print(f"  {g['gnum']:2d}. {g['genero']:18s} p.{g['pnum']} | clave={len(key_spp):2d} | fichas={len(f_uniq):2d} | decl={decl[:78]}")
    if key_spp and len(key_spp) != len(f_uniq):
        # Show diff
        k_set = {x.lower() for x in key_spp}
        f_set = {x.lower() for x in f_uniq}
        miss = sorted(k_set - f_set)
        extra = sorted(f_set - k_set)
        if miss: print(f"      FALTAN respecto a clave: {miss}")
        if extra: print(f"      EXTRAS respecto a clave: {extra}")
