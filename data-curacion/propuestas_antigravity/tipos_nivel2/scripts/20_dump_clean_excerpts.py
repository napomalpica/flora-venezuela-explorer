import re
from pathlib import Path

CACHE = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2\ia_txt_cache")

def grab(ia_id, pat, before=50, after=1600):
    txt = (CACHE / f"{ia_id}_djvu.txt").read_text(encoding="utf-8", errors="replace")
    m = re.search(pat, txt, re.IGNORECASE)
    if not m:
        print(f"NO MATCH {ia_id} /{pat}/")
        return
    print(f"\n=== {ia_id} /{pat}/ ===")
    print(re.sub(r"\s+", " ", txt[max(0, m.start()-before):min(len(txt), m.end()+after)]))

# 1. Dioscorea Friesii (Repert 21: 77-78)
grab("repertoriumspecbd21", r"2\.\s*Dioscorea\s+Friesii", before=20, after=2200)

# 2. Phyllanthus jablonskianus (AnnMO 71: 317)
grab("mobot31753003566384", r"Phyllanthus\s+jablonskianus", before=50, after=2200)

# 3. Buchenavia corrugata (Arch Jard Bot Rio 4: 150)
grab("archivosdojardim34jard", r"Buchenavia\s+corrugata", before=100, after=1600)

# 4. Miconia inconspicua in Linnaea 22: 542 (search for "Caldas" near p. 542 or "Plantae Regnellianae" Melastomaceae)
t22 = (CACHE / "mobot31753002548839_djvu.txt").read_text(encoding="utf-8", errors="replace")
# Find where Plantae Regnellianae Melastomaceae text is (after p. 532)
m_r = re.search(r"Melastomaceae,\s*auct\.\s*F\.\s*A|Melastomaceae\.{0,40}Miquel|Plantae\s+Regnellianae.*537", t22, re.IGNORECASE)
# Better: find "542" near "Regnell" or "Miconia"
for m in re.finditer(r"inconspic|Miconia\s+[A-Z]|Cremanium", t22, re.IGNORECASE):
    snip = re.sub(r"\s+", " ", t22[max(0, m.start()-120):min(len(t22), m.end()+400)])
    if any(k in snip.lower() for k in ["regnell", "caldas", "542", "541", "543", "miconia"]):
        print("\n=== Linnaea 22 hit ===")
        print(snip)

# 5. Prodr 15(2) Acalypha: search around pp. 800-885 for "membranacea" AND "Fendler"
t15 = (CACHE / "mobot31753003013312_djvu.txt").read_text(encoding="utf-8", errors="replace")
for m in re.finditer(r"86[0-9]|85[0-9]|84[0-9]|83[0-9]|87[0-9]|88[0-9]", t15):
    pass
# Better: search "ACALYPHA." header in text (around 60% of book)
for m in re.finditer(r"A\.\s*MEMBRANACEA|MEMBRANACEA\s*\(A\.\s*Rich|Acalypha\s+membranacea", t15, re.IGNORECASE):
    print("\n=== Prodr 15(2) A. membranacea ===")
    print(re.sub(r"\s+", " ", t15[max(0, m.start()-100):min(len(t15), m.end()+800)]))
for m in re.finditer(r"Fendler\s+n\.", t15):
    snip = re.sub(r"\s+", " ", t15[max(0, m.start()-400):min(len(t15), m.end()+200)])
    if "acalypha" in snip.lower() or "bracte" in snip.lower() and "spic" in snip.lower() and ("tovar" in snip.lower() or "venezuel" in snip.lower()):
        if "8" in snip or "tovar" in snip.lower():
            print("\n=== Prodr 15(2) Fendler in Acalypha? ===")
            print(snip[:500])
