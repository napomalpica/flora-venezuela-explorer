import re
from pathlib import Path
import pymupdf

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-fuentes\regionales\pdfs")
OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\invasoras_v2\flora_llanos_invasoras_raw.txt")

chunks = []
for p in sorted(ROOT.glob("Flora_Llanos_VE_*catalogo_sis*")):
    doc = pymupdf.open(p)
    for i, pg in enumerate(doc):
        t = pg.get_text()
        if re.search(r"\binvasor[ae]s?\b", t, re.I):
            lines = t.splitlines()
            hdr = lines[0] if lines else ""
            ftr = lines[-1] if lines else ""
            chunks.append(f"=== {p.name} | pdf_p={i+1} | hdr={hdr!r} | ftr={ftr!r} ===")
            for idx, ln in enumerate(lines):
                if re.search(r"\binvasor[ae]s?\b", ln, re.I):
                    ctx = "\n".join(lines[max(0, idx - 12):min(len(lines), idx + 3)])
                    chunks.append(f"--- line {idx} ---\n{ctx}\n")
    doc.close()

OUT.write_text("\n".join(chunks), encoding="utf-8")
print(f"Wrote {len(chunks)} chunks to {OUT.name}")
