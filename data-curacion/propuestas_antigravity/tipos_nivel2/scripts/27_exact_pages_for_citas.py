import re
from pathlib import Path

CACHE = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2\ia_txt_cache")

def show(ia_id, pat, before=80, after=300, max_h=3):
    t = (CACHE / f"{ia_id}_djvu.txt").read_text(encoding="utf-8", errors="replace")
    print(f"\n--- {ia_id} /{pat}/ ---")
    for m in list(re.finditer(pat, t, re.IGNORECASE))[:max_h]:
        print(" ", re.sub(r"\s+", " ", t[max(0, m.start()-before):m.end()+after]))

# 1. BotMisc2 start/end of Enumeratio Filicum
show("mobot31753002221502", r"ENUMERATIO\s+FILICUM", before=200, after=200, max_h=2)
show("mobot31753002221502", r"41[56789]|42[012]", before=80, after=250, max_h=2)

# 2. JBot55 Wernham 1917 Tropical American Rubiaceae (around p. 279-285)
show("journalofbotanyb55trim", r"WERNHAM|Tropical\s+American\s+Rubi", before=120, after=300, max_h=4)
t_jb = (CACHE / "journalofbotanyb55trim_djvu.txt").read_text(encoding="utf-8", errors="replace")
m_v = re.search(r"vagans,\s*sp\.\s*nov", t_jb)
if m_v:
    # search backwards 12000 chars for the title of Wernham's article
    chunk = t_jb[max(0, m_v.start()-12000):m_v.start()+5000]
    for m in re.finditer(r"(27[5-9]|28[0-6])\s+[A-Z]|RUBIACEAE|WERNHAM", chunk, re.IGNORECASE):
        print("  JBot55 near vagans:", re.sub(r"\s+", " ", chunk[max(0, m.start()-80):m.end()+200]))

# 3. Linnaea 36 Kuhn Reliquiae Mettenianae start page (after p. 40) & end page (before Rohrbach p. 190 -> 169?)
t_l36 = (CACHE / "mobot31753002428644_djvu.txt").read_text(encoding="utf-8", errors="replace")
for m in re.finditer(r"Reliquiae\s+Mettenianae", t_l36, re.IGNORECASE):
    print("  L36 Reliq:", re.sub(r"\s+", " ", t_l36[max(0, m.start()-120):m.end()+250]))
show("mobot31753002428644", r"Synopsis\s+der\s+Lychnideen", before=250, after=150, max_h=2)

# 4. Flora 49 Eichler Thiloa und Buchenavia exact page range
t_f49 = (CACHE / "mobot31753002307137_djvu.txt").read_text(encoding="utf-8", errors="replace")
for m in re.finditer(r"Thiloa\s+und\s+Buchenavia", t_f49):
    print("  F49:", re.sub(r"\s+", " ", t_f49[max(0, m.start()-200):m.end()+150]))

# 5. Bull Herb Boissier 5 Lindau 1897 exact end page
t_bhb = (CACHE / "bulletindelherbi05herb_djvu.txt").read_text(encoding="utf-8", errors="replace")
for m in re.finditer(r"ACANTHACEÆ\s+AMERICANÆ|ACANTHACEE\s+AMERICANE", t_bhb):
    pass
# find last occurrence of "G. LINDAU. ACANTHACE"
ms = list(re.finditer(r"LINDAU\.\s*ACANTH", t_bhb))
if ms:
    print("  BHB5 first:", re.sub(r"\s+", " ", t_bhb[ms[0].start()-100:ms[0].end()+120]))
    print("  BHB5 last:", re.sub(r"\s+", " ", t_bhb[ms[-1].start()-100:ms[-1].end()+400]))

# 6. AnnMO 71 Steyermark 1984 start & end page
t_mo = (CACHE / "mobot31753003566384_djvu.txt").read_text(encoding="utf-8", errors="replace")
m_st = re.search(r"Flora of the Venezuelan Guayana.{0,15}I", t_mo, re.IGNORECASE)
if m_st:
    print("  AnnMO71 TOC:", re.sub(r"\s+", " ", t_mo[m_st.start()-100:m_st.end()+300]))
for m in re.finditer(r"297\s+STEYERMARK|340\s+STEYERMARK|STEYERMARK.{0,30}GUAYANA\s+29[0-9]|STEYERMARK.{0,30}GUAYANA\s+34[0-9]", t_mo):
    print("  AnnMO71 pg:", re.sub(r"\s+", " ", t_mo[m.start()-60:m.end()+100]))
