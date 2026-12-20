import re
from pathlib import Path

CACHE = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2\ia_txt_cache")

# Check exact start & end page of each article
# 1. BotMisc 2: Enumeratio Filicum
t = (CACHE / "mobot31753002221502_djvu.txt").read_text(encoding="utf-8", errors="replace")
i = t.find("ENUMERATIO FILICUM")
print("BotMisc2 start ctx:", re.sub(r"\s+", " ", t[i-400:i+120]))
# Find where Part I ends (around p. 416?)
i2 = t.find("364", i)
tail = t[i2:]
m_end = re.search(r"(4[012]\d)\s+(?!.*Lycopod)", tail)
for m in re.finditer(r"40[0-9]|41[0-9]|42[0-9]", tail[:90000]):
    s = re.sub(r"\s+", " ", tail[max(0, m.start()-40):m.end()+80])
    if "Lycopod" in s or "End of" in s or "BOTANICAL" in s or "INDEX" in s or "To be" in s or "PSILOTUM" in s.upper() or "ISOETES" in s.upper():
        print("  BotMisc2 end cand:", s)

# 2. JBot 55: Wernham 1917 Tropical American Rubiaceae - VIII (or IX?)
t = (CACHE / "journalofbotanyb55trim_djvu.txt").read_text(encoding="utf-8", errors="replace")
i = t.find("Palicourea acetosoides")
print("\nJBot55 before acetosoides:", re.sub(r"\s+", " ", t[i-1500:i+80]))
print("\nJBot55 after vagans:", re.sub(r"\s+", " ", t[t.find("vagans, sp. nov"):t.find("vagans, sp. nov")+5500])[-800:])

# 3. Linnaea 36: Kuhn Reliquiae Mettenianae start/end
t = (CACHE / "mobot31753002428644_djvu.txt").read_text(encoding="utf-8", errors="replace")
i = t.find("Pteris obscura")
# search backwards for "Reliquiae" or "Kuhn" or page 41
for m in re.finditer(r"Reliquiae|Mettenianae|Kuhn", t[:i], re.IGNORECASE):
    print("  L36 before:", re.sub(r"\s+", " ", t[max(0, m.start()-80):m.end()+150]))
i_syn = t.find("Synopsis der Lychnideen vun")
print("  L36 end:", re.sub(r"\s+", " ", t[i_syn-400:i_syn+80]))

# 4. Flora 49: Eichler start/end
t = (CACHE / "mobot31753002307137_djvu.txt").read_text(encoding="utf-8", errors="replace")
i1 = t.find("1. Tihiloa.")
print("\nFlora49 start:", re.sub(r"\s+", " ", t[i1-350:i1+120]))
i2 = t.find("Erklärung. der Figuren von Tafel")
print("Flora49 end:", re.sub(r"\s+", " ", t[i2-150:i2+300]))

# 5. AnnMO 71: Steyermark 1984 start/end
t = (CACHE / "mobot31753003566384_djvu.txt").read_text(encoding="utf-8", errors="replace")
i1 = t.find("STEYERMARK — VENEZUELAN GUAYANA 299")
print("\nAnnMO71 start:", re.sub(r"\s+", " ", t[i1-4500:i1-3000]))
ms = list(re.finditer(r"STEYERMARK.{0,10}VENEZUELAN GUAYANA\s+(\d+)", t))
if ms:
    print("AnnMO71 last running head:", ms[-1].group(0))
