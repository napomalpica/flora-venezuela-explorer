import re
from pathlib import Path

xml_path = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2\ia_txt_cache\phytokeys_112_24897.xml")
txt = xml_path.read_text(encoding="utf-8", errors="replace")
clean = re.sub(r"<[^>]+>", " ", txt)
clean = re.sub(r"\s+", " ", clean)

for term in ["Cremastosperma stenophyllum", "Cremastosperma venezuelanum", "46232", "Morón", "Díaz"]:
    ms = list(re.finditer(re.escape(term), clean, re.IGNORECASE))
    print(f"=== {term} ({len(ms)} hits) ===")
    for m in ms[:4]:
        s = max(0, m.start() - 200)
        e = min(len(clean), m.end() + 700)
        print("  ", clean[s:e])
        print("  ---")
