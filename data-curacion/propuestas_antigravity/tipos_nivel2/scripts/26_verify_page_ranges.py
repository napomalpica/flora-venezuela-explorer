import re
from pathlib import Path

CACHE = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2\ia_txt_cache")

# 1. Hooker & Greville 1831 Bot. Misc. 2: Enumeratio Filicum exact title & start/end pages
t = (CACHE / "mobot31753002221502_djvu.txt").read_text(encoding="utf-8", errors="replace")
m = re.search(r"ENUMERATIO\s+FILICUM", t, re.IGNORECASE)
if m:
    print("BotMisc2 Enumeratio Filicum:", re.sub(r"\s+", " ", t[max(0, m.start()-150):m.end()+600]))
# Find page after 364 where Enumeratio Filicum ends
m2 = re.search(r"364\s+2,\s*L\.\s*affine", t)
if m2:
    # find next major article heading after m2
    tail = t[m2.start():m2.start()+120000]
    for hm in re.finditer(r"(3[6789]\d|4[012]\d)\s+[A-Z]{5,}", tail):
        print("  BotMisc2 heading:", re.sub(r"\s+", " ", tail[max(0, hm.start()-40):hm.end()+120]))
        break

# 2. Wernham 1917 J. Bot. 55: Tropical American Rubiaceae exact title & start/end pages
t = (CACHE / "journalofbotanyb55trim_djvu.txt").read_text(encoding="utf-8", errors="replace")
for m in re.finditer(r"TROPICAL\s+AMERICAN\s+RUBIACEAE", t, re.IGNORECASE):
    print("JBot55:", re.sub(r"\s+", " ", t[max(0, m.start()-150):m.end()+400]))

# 3. Nees 1848 Linnaea 21: Laurineae start/end pages (we saw 487 to 526 in TOC!)
t = (CACHE / "mobot31753002428503_djvu.txt").read_text(encoding="utf-8", errors="replace")
m = re.search(r"Laurineae,\s*auct", t, re.IGNORECASE)
if m:
    print("Linnaea21:", re.sub(r"\s+", " ", t[max(0, m.start()-100):m.end()+300]))
# Check exact page 487 header
for m in re.finditer(r"487\s+Beitr|Laurineae\s+exposuit|Laurineae\.\s*Auctore", t, re.IGNORECASE):
    print("Linnaea21 p487:", re.sub(r"\s+", " ", t[max(0, m.start()-100):m.end()+400]))

# 4. Kuhn 1869 Linnaea 36: Reliquiae Mettenianae start/end pages
t = (CACHE / "mobot31753002428644_djvu.txt").read_text(encoding="utf-8", errors="replace")
for m in re.finditer(r"Reliquiae\s+Mettenianae", t, re.IGNORECASE):
    print("Linnaea36:", re.sub(r"\s+", " ", t[max(0, m.start()-100):m.end()+350]))

# 5. Eichler 1866 Flora 49: Thiloa und Buchenavia exact pages
t = (CACHE / "mobot31753002307137_djvu.txt").read_text(encoding="utf-8", errors="replace")
for m in re.finditer(r"Thiloa\s+und\s+Buchenavia", t, re.IGNORECASE):
    print("Flora49:", re.sub(r"\s+", " ", t[max(0, m.start()-120):m.end()+250]))

# 6. Lindau 1897 Bull. Herb. Boissier 5: Acanthaceae americanae exact title & pages
t = (CACHE / "bulletindelherbi05herb_djvu.txt").read_text(encoding="utf-8", errors="replace")
for m in re.finditer(r"ACANTHACE.*AMERIC|LINDAU.*ACANTH", t, re.IGNORECASE):
    print("BullHerbBoiss5:", re.sub(r"\s+", " ", t[max(0, m.start()-120):m.end()+350]))
    break
for m in re.finditer(r"64[0-9]\s+.*LINDAU|ACANTHACEÆ\s+AMERICANA", t, re.IGNORECASE):
    print("BullHerbBoiss5 b:", re.sub(r"\s+", " ", t[max(0, m.start()-120):m.end()+250]))
    break

# 7. Steyermark 1984 AnnMO 71: Flora of the Venezuelan Guayana I exact pages
t = (CACHE / "mobot31753003566384_djvu.txt").read_text(encoding="utf-8", errors="replace")
m = re.search(r"FLORA OF THE VENEZUELAN GUAYANA.{0,20}I\b", t)
if m:
    print("AnnMO71:", re.sub(r"\s+", " ", t[max(0, m.start()-100):m.end()+400]))
