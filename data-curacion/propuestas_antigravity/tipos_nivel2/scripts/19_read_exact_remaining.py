import re
from pathlib import Path

CACHE = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2\ia_txt_cache")

def show_all(ia_id, pat, before=200, after=1200, max_hits=5):
    p = CACHE / f"{ia_id}_djvu.txt"
    if not p.exists():
        print(f"MISSING: {ia_id}")
        return
    txt = p.read_text(encoding="utf-8", errors="replace")
    ms = list(re.finditer(pat, txt, re.IGNORECASE))
    print(f"\n=== {ia_id} /{pat}/ ({len(ms)} hits) ===")
    for m in ms[:max_hits]:
        print("  *", re.sub(r"\s+", " ", txt[max(0, m.start()-before):min(len(txt), m.end()+after)]))

# 1. Dioscorea friesii in Repert. Spec. Nov. 21: 77-81
show_all("repertoriumspecbd21", r"Dioscoreaceae novae|D\.\s*Friesii|Friesii\s+R\.|3083", before=150, after=1600, max_hits=6)

# 2. Phyllanthus jablonskianus in AnnMO 71: 317
show_all("mobot31753003566384", r"jablonskianus", before=200, after=1800, max_hits=2)

# 3. Miconia inconspicua in Linnaea 22: 542 (search near "Plantae Regnellianae" or "Melastomaceae" or "542" or "Caldas")
p22 = CACHE / "mobot31753002548839_djvu.txt"
t22 = p22.read_text(encoding="utf-8", errors="replace")
m_mel = re.search(r"537.{0,300}Melastom|Melastomaceae.{0,200}Miquel", t22, re.IGNORECASE | re.DOTALL)
if m_mel:
    chunk = t22[m_mel.start():m_mel.start()+20000]
    print("\n=== Linnaea 22 Melastomaceae (Plantae Regnellianae) ===")
    for m in re.finditer(r"Miconia|542|inconsp|Cremanium", chunk, re.IGNORECASE):
        print("  *", re.sub(r"\s+", " ", chunk[max(0, m.start()-150):min(len(chunk), m.end()+700)]))
else:
    show_all("mobot31753002548839", r"Regnell", before=100, after=600, max_hits=5)

# 4. Buchenavia corrugata in Arch. Jard. Bot. Rio de Janeiro 4: 150
show_all("archivosdojardim34jard", r"Buchenavia|corrugata", before=150, after=1200, max_hits=4)

# 5. Acalypha + Fendler in Prodr. 15(2) (around pp. 799-889)
p15 = CACHE / "mobot31753003013312_djvu.txt"
t15 = p15.read_text(encoding="utf-8", errors="replace")
m_ac = re.search(r"208\.\s*ACALYPHA|ACALYPHA\s+Linn|CXCVII\.\s*ACALYPHA|ACALYPHA\s+L\.", t15)
if not m_ac:
    m_ac = re.search(r"A\.\s*membranacea|Acalypha\s+membranacea", t15, re.IGNORECASE)
print("\n=== Prodr 15(2) Acalypha membranacea / Fendler ===")
for m in re.finditer(r"membranacea\s+A\.|membranacea\s+Rich|A\.\s*membranacea", t15, re.IGNORECASE):
    print("  [membr]", re.sub(r"\s+", " ", t15[max(0, m.start()-200):min(len(t15), m.end()+600)]))
for m in re.finditer(r"Tovar", t15, re.IGNORECASE):
    snip = re.sub(r"\s+", " ", t15[max(0, m.start()-300):min(len(t15), m.end()+300)])
    if any(w in snip.lower() for w in ["fendler", "acalypha", "spic", "bract"]):
        print("  [Tovar]", snip)
