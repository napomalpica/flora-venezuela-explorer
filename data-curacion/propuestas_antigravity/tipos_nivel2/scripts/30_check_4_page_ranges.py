import re
from pathlib import Path

CACHE = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2\ia_txt_cache")

# 1. BotMisc 2 Enumeratio Filicum exact end page
t = (CACHE / "mobot31753002221502_djvu.txt").read_text(encoding="utf-8", errors="replace")
i = t.find("ENUMERATIO FILICUM")
# find "To be continued" or "403" or "404" or "405" after i
chunk = t[i:i+110000]
for m in re.finditer(r"40[0-8]", chunk):
    print("BotMisc2:", re.sub(r"\s+", " ", chunk[max(0, m.start()-60):m.end()+120]))

# 2. Linnaea 36 Kuhn Reliquiae Mettenianae exact start and end page
t = (CACHE / "mobot31753002428644_djvu.txt").read_text(encoding="utf-8", errors="replace")
i = t.find("Reliquiae Meitenianae")
print("\nLinnaea36 start:", re.sub(r"\s+", " ", t[i-120:i+150]))
# Find p. 41 or 42 nearby
for m in re.finditer(r"\b4[0-5]\b", t[i-300:i+2000]):
    print("  L36 pg:", re.sub(r"\s+", " ", t[i-300+m.start()-30:i-300+m.end()+60]))
i_r = t.find("In Anschluss an meine im vorigen Jahre")
print("Linnaea36 before Rohrbach:", re.sub(r"\s+", " ", t[i_r-400:i_r+50]))

# 3. Arch Jard Bot Rio 4 Ducke IIIe Partie start & end
t = (CACHE / "archivosdojardim34jard_djvu.txt").read_text(encoding="utf-8", errors="replace")
i = t.find("Buchenavia corrugata")
# Look backwards for "III" or "VOL. IV" or "Tome IV"
for m in re.finditer(r"PLANTES\s+NOUVELLES|IIIe\s+Partie|Tome\s+IV|Vol\.\s*IV|208|209|210", t[max(0, i-350000):i+200000], re.IGNORECASE):
    s = re.sub(r"\s+", " ", t[max(0, i-350000)+m.start()-60:max(0, i-350000)+m.end()+120])
    if "Ducke" in s or "Plantes" in s or "Partie" in s or "Vol" in s or "SUMMARIO" in s:
        print("ArchRio4:", s[:200])
        if "III" in s:
            break

# 4. Hist Fis Cuba 11 last page
t = (CACHE / "mobot31753000317229_djvu.txt").read_text(encoding="utf-8", errors="replace")
print("\nCuba11 tail:", re.sub(r"\s+", " ", t[-1200:]))

# 5. AnnMO 71 Steyermark 1984 exact start page (check text right before p. 299)
t = (CACHE / "mobot31753003566384_djvu.txt").read_text(encoding="utf-8", errors="replace")
i = t.find("STEYERMARK — VENEZUELAN GUAYANA 299")
print("\nAnnMO71 start:", re.sub(r"\s+", " ", t[i-9000:i-6000]))
