import re
from pathlib import Path

CACHE = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2\ia_txt_cache")

# 1. BotMisc 2: Enumeratio Filicum end page
t = (CACHE / "mobot31753002221502_djvu.txt").read_text(encoding="utf-8", errors="replace")
i = t.find("ENUMERATIO FILICUM")
# Look at end of volume around 400-420
chunk = t[i:]
for pg in range(360, 425):
    pass
# Find "INDEX" or "Psilotum" or "Tmesipteris" or "Isoetes"
for kw in ["PSILOTUM", "TMESIPTERIS", "ISOETES", "OPHIOGLOSS", "MARATTIA"]:
    m = re.search(kw, chunk, re.IGNORECASE)
    if m:
        print(f"BotMisc2 {kw} at +{m.start()}:", re.sub(r"\s+", " ", chunk[max(0, m.start()-100):m.end()+250]))
        break
# Also check last 3000 chars of BotMisc2
print("BotMisc2 tail:", re.sub(r"\s+", " ", t[-1500:]))

# 2. JBot 55: Wernham 1917 Tropical American Rubiaceae exact title + start/end page
t = (CACHE / "journalofbotanyb55trim_djvu.txt").read_text(encoding="utf-8", errors="replace")
for m in re.finditer(r"279|280|284|285|286", t):
    s = re.sub(r"\s+", " ", t[max(0, m.start()-120):m.end()+200])
    if "WERNHAM" in s.upper() or "RUBIACE" in s.upper() or "PALICOUREA" in s.upper() or "PSYCHOTRIA" in s.upper():
        print("JBot55:", s[:260])

# 3. Linnaea 36: Kuhn Reliquiae Mettenianae start page (around p. 41) & end page (before p. 170)
t = (CACHE / "mobot31753002428644_djvu.txt").read_text(encoding="utf-8", errors="replace")
i = t.find("Reliquiae Meitenianae")
print("\nL36 start:", re.sub(r"\s+", " ", t[i-250:i+250]))
i2 = t.find("Synopsis der Lychnideen vun")
print("L36 before Rohrbach:", re.sub(r"\s+", " ", t[i2-600:i2+100]))

# 4. Flora 49: Eichler start/end pages
t = (CACHE / "mobot31753002307137_djvu.txt").read_text(encoding="utf-8", errors="replace")
i1 = t.find("1. Tihiloa.")
print("\nFlora49 p1:", re.sub(r"\s+", " ", t[i1-600:i1-200]))
i2 = t.find("1. Tihiloa.")
for m in re.finditer(r"14[0-9]|15[0-9]|16[0-9]", t[i2-600:i2+25000]):
    s = re.sub(r"\s+", " ", t[i2-600+m.start()-30:i2-600+m.end()+50])
    if "FLORA" in s.upper() or "Eichler" in s or "Thiloa" in s or "Buchenavia" in s or "Tafel" in s:
        print("  F49 pg:", s)
