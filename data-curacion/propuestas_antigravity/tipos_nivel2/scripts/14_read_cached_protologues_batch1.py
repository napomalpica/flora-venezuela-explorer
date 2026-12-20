import re
from pathlib import Path
import fitz

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2")
CACHE = OUT / "ia_txt_cache"
PDFS = OUT / "pdfs_abiertos"

def show_ia(ia_id, pats, ctx_before=300, ctx_after=900):
    p = CACHE / f"{ia_id}_djvu.txt"
    if not p.exists():
        print(f"=== {ia_id} NOT CACHED YET ===")
        return
    txt = p.read_text(encoding="utf-8", errors="replace")
    print(f"\n================ {ia_id} ({len(txt)//1000} KB) ================")
    for pat in pats:
        ms = list(re.finditer(pat, txt, re.IGNORECASE))
        print(f"--- pattern /{pat}/: {len(ms)} hits ---")
        for m in ms[:3]:
            s = max(0, m.start() - ctx_before)
            e = min(len(txt), m.end() + ctx_after)
            snip = re.sub(r"\s+", " ", txt[s:e])
            print("  ", snip)

show_ia("mobot31753002428503", [r"moritziana"])
show_ia("mobot31753002548839", [r"inconspicua"])
show_ia("linnaea32unse", [r"jacobinensis"])
show_ia("mobot31753002428644", [r"obscura", r"599"])
show_ia("mobot31753002221502", [r"affine"])
show_ia("mobot31753002271572", [r"Diolena", r"testiculata"])
show_ia("mobot31753002307137", [r"reticulata", r"Buchenavia"])
show_ia("journalofbotanyb55trim", [r"vagans"])

print("\n================ BLUMEA 2005 PDFs ================")
for name in ["Pirie_2005_Blumea_50_33_40_venezuelanum.pdf", "Pirie_2005_Blumea_50_41_60_stenophyllum.pdf"]:
    fp = PDFS / name
    if fp.exists():
        doc = fitz.open(fp)
        print(f"\n--- {name} ({len(doc)} pp) ---")
        for i, pg in enumerate(doc):
            t = pg.get_text()
            if any(k in t for k in ["venezuelanum", "stenophyllum", "Type", "Carabobo", "Pichincha"]):
                print(f"[pdf p.{i+1}]", re.sub(r"\s+", " ", t)[:1200])
