import re
from pathlib import Path

CACHE = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2\ia_txt_cache")

def find_near(ia_id, pat, before=200, after=1400, max_hits=3):
    p = CACHE / f"{ia_id}_djvu.txt"
    if not p.exists():
        print(f"MISSING: {ia_id}")
        return
    txt = p.read_text(encoding="utf-8", errors="replace")
    ms = list(re.finditer(pat, txt, re.IGNORECASE))
    print(f"\n=== {ia_id} /{pat}/ ({len(ms)} hits) ===")
    for m in ms[:max_hits]:
        print("  ", re.sub(r"\s+", " ", txt[max(0, m.start()-before):min(len(txt), m.end()+after)]))

# 1. Nectandra moritziana (Linnaea 21, p. 503 - search around 503 or "rigida" / "crassifolia" / "908")
find_near("mobot31753002428503", r"908", before=400, after=800, max_hits=3)
find_near("mobot31753002428503", r"503", before=200, after=1200, max_hits=3)

# 2. Miconia inconspicua (Linnaea 22, p. 542 - search around 542 or "542" / "Miconia")
find_near("mobot31753002548839", r"542", before=200, after=1200, max_hits=3)

# 3. Palicourea vagans (J. Bot. 55, p. 281-282)
find_near("journalofbotanyb55trim", r"Palicourea vagans", before=100, after=2200, max_hits=2)

# 4. Buchenavia tomentosa (Flora 49, p. 166 - search before Buchenavia reticulata)
find_near("mobot31753002307137", r"Buchenavia macrophy", before=2500, after=400, max_hits=1)

# 5. Mendoncia obovata (Bull. Herb. Boissier 5, p. 646, Spruce 3285)
find_near("bulletindelherbi05herb", r"3285", before=600, after=800, max_hits=2)
find_near("bulletindelherbi05herb", r"M\.\s*obovata|Mendoncia\s+obovata", before=100, after=1200, max_hits=2)

# 6. Polylepis hypargyrea (Bot. Jahrb. Syst. 45, p. 600)
find_near("mobot31753002221072", r"hypargyrea", before=200, after=1400, max_hits=3)

# 7. Acanthella conferta (Fl. Bras. 14(4), p. 6)
find_near("mobot31753002771480", r"Acanthella", before=100, after=1400, max_hits=3)
