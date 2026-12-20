import re
from pathlib import Path

CACHE = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2\ia_txt_cache")
print("Cached IA files:", sorted(p.name for p in CACHE.glob("*_djvu.txt")))

def find_near(ia_id, pat, before=150, after=1600, max_hits=3):
    p = CACHE / f"{ia_id}_djvu.txt"
    if not p.exists():
        print(f"MISSING: {ia_id}")
        return
    txt = p.read_text(encoding="utf-8", errors="replace")
    ms = list(re.finditer(pat, txt, re.IGNORECASE))
    print(f"\n=== {ia_id} /{pat}/ ({len(ms)} hits) ===")
    for m in ms[:max_hits]:
        print("  ", re.sub(r"\s+", " ", txt[max(0, m.start()-before):min(len(txt), m.end()+after)]))

# Palicourea vagans (J. Bot. 55: 281-282) - note OCR might have "Palicourea\nvagans" or spaces
find_near("journalofbotanyb55trim", r"vagans,\s*sp\.\s*nov", before=100, after=2500, max_hits=1)

# Acanthella conferta (Fl. Bras. 14(4): 6-8) - right after "XXX. AQGANTHEELA"
find_near("mobot31753002771480", r"ACANTHELLA\s+Hook|AQGANTHEELA", before=50, after=4500, max_hits=1)

# Polylepis hypargyrea (Bot. Jahrb. Syst. 45: 600) - search "Polylepis" in mobot31753002221072
find_near("mobot31753002221072", r"P\.\s*hypargyrea|Polylepis\s+hypargyrea", before=200, after=1800, max_hits=3)

# Acalypha membranacea (Hist. Fis. Cuba 11: 204)
find_near("mobot31753000317229", r"membranacea|Acalypha", before=100, after=1200, max_hits=3)

# Acalypha in Prodr. 15(2) (Fendler / Colonia Tovar / membranacea)
find_near("mobot31753003013312", r"A\.\s*membranacea|membranacea\s+Rich", before=200, after=1200, max_hits=2)
find_near("mobot31753003013312", r"Biscaina|Colonia\s+Tovar|Coloniam\s+Tovar", before=400, after=800, max_hits=4)

# Phyllanthus jablonskianus (Ann. Missouri Bot. Gard. 71: 317)
find_near("mobot31753003566384", r"jablonskianus", before=200, after=1600, max_hits=2)

# Dioscorea friesii (Repert. Spec. Nov. 21: 77)
find_near("repertoriumspecbd21", r"Friesii|3083", before=200, after=1400, max_hits=3)

# Chloris Andina 2 (Acaena ochreata p. 240, Polylepis sericea p. 238)
for cid in ["mobot31753002679485", "mobot31753002679477"]:
    if (CACHE / f"{cid}_djvu.txt").exists():
        find_near(cid, r"ochreata", before=200, after=1200, max_hits=2)
        find_near(cid, r"P\.\s*sericea|Polylepis\s+sericea", before=200, after=1200, max_hits=2)

# Buchenavia corrugata (Arch. Jard. Bot. Rio de Janeiro 4: 150)
find_near("archivosdojardim34jard", r"Buchenavia\s+corrugata|corrugata", before=200, after=1200, max_hits=2)
