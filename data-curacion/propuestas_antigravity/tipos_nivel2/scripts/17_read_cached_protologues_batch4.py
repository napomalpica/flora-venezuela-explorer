import re
from pathlib import Path

CACHE = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2\ia_txt_cache")

def find_near(ia_id, pat, before=300, after=1200, max_hits=5):
    p = CACHE / f"{ia_id}_djvu.txt"
    if not p.exists():
        print(f"MISSING: {ia_id}")
        return
    txt = p.read_text(encoding="utf-8", errors="replace")
    ms = list(re.finditer(pat, txt, re.IGNORECASE))
    print(f"\n=== {ia_id} /{pat}/ ({len(ms)} hits) ===")
    for m in ms[:max_hits]:
        print("  ", re.sub(r"\s+", " ", txt[max(0, m.start()-before):min(len(txt), m.end()+after)]))

# 1. Biscaina in Prodr. 15(2) (Acalypha Fendler!)
find_near("mobot31753003013312", r"Biscaina", before=600, after=900, max_hits=2)
find_near("mobot31753003013312", r"membranacea\s+Rich", before=300, after=900, max_hits=2)

# 2. Acalypha membranacea in Hist. Fis. Cuba 11 (p. 204)
find_near("mobot31753000317229", r"ACALYPHA", before=100, after=2200, max_hits=2)

# 3. Polylepis hypargyrea protologue on p. 600 of Bot. Jahrb. Syst. 45
find_near("mobot31753002221072", r"600\s+G\.\s*Bitter|hypargyrea\s+Bitt\.\s*n\.|7\.\s*P\.\s*hypargyrea", before=200, after=2000, max_hits=3)

# 4. Miconia inconspicua in Linnaea 22 (p. 542) - search "541" or "543" or "Miconia" near "Melastom"
find_near("mobot31753002548839", r"Miconia\s+inconsp|542\s+[A-Z]|M\.\s*inconspicua|inconspicua\s+Miq", before=300, after=1200, max_hits=3)
find_near("mobot31753002548839", r"541|543", before=200, after=1000, max_hits=3)
