import re
from pathlib import Path

CACHE = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2\ia_txt_cache")
print("ALL cached IA files:", sorted(p.name for p in CACHE.glob("*_djvu.txt")))

def show_slice(ia_id, pat, before=200, after=2200, nth=0):
    p = CACHE / f"{ia_id}_djvu.txt"
    if not p.exists():
        print(f"MISSING: {ia_id}")
        return
    txt = p.read_text(encoding="utf-8", errors="replace")
    ms = list(re.finditer(pat, txt, re.IGNORECASE))
    print(f"\n=== {ia_id} /{pat}/ ({len(ms)} hits) ===")
    if len(ms) > nth:
        m = ms[nth]
        print(re.sub(r"\s+", " ", txt[max(0, m.start()-before):min(len(txt), m.end()+after)]))

# 1. Acalypha membranacea in Hist. Fis. Cuba 11 (p. 204)
show_slice("mobot31753000317229", r"ACALYPHA\s+MEMBRANACEA", before=100, after=1200)
# Also check Fendler under Acalypha in Prodr 15(2) (around pp. 800-890)
p_pr = CACHE / "mobot31753003013312_djvu.txt"
if p_pr.exists():
    txt = p_pr.read_text(encoding="utf-8", errors="replace")
    # Find Acalypha section
    m_ac = re.search(r"208\.\s*ACALYPHA|ACALYPHA\s+L\.", txt)
    if m_ac:
        ac_txt = txt[m_ac.start():m_ac.start()+250000]
        print("\n=== Prodr. 15(2) Acalypha mentions of 'membranacea' or 'Tovar' or 'Fendler' ===")
        for m in re.finditer(r"membranacea|Tovar|Fendler", ac_txt, re.IGNORECASE):
            if "membranacea" in m.group(0).lower() or "tovar" in m.group(0).lower():
                snip = re.sub(r"\s+", " ", ac_txt[max(0, m.start()-250):min(len(ac_txt), m.end()+350)])
                if any(k in snip.lower() for k in ["rich", "fendler", "tovar", "cuba", "venezuel"]):
                    print("  *", snip)

# 2. Polylepis hypargyrea locality on p. 601-602 of Bot. Jahrb. Syst. 45
show_slice("mobot31753002221072", r"Revision der Gattung Polylepis\.\s*601", before=100, after=2500)

# 3. Miconia inconspicua in Linnaea 22 (Plantae Regnellianae Melastomaceae starts p. 537)
show_slice("mobot31753002548839", r"Melastomaceae.*Regnell|Miconia.*Regnell|Clidemia.*542|Cremantum|Cremanium", before=200, after=2200)

# 4. Phyllanthus jablonskianus (Ann. Missouri Bot. Gard. 71: 317)
show_slice("mobot31753003566384", r"jablonskianus", before=200, after=2000)

# 5. Dioscorea friesii (Repert. Spec. Nov. 21: 77)
show_slice("repertoriumspecbd21", r"Friesii|3083|Dioscorea", before=150, after=1800)

# 6. Chloris Andina 2 (Acaena ochreata p. 240, Polylepis sericea p. 238)
for cid in ["mobot31753002679485", "mobot31753002679477"]:
    if (CACHE / f"{cid}_djvu.txt").exists():
        show_slice(cid, r"ochreata", before=150, after=1200)
        show_slice(cid, r"sericea", before=150, after=1200)

# 7. Buchenavia corrugata (Arch. Jard. Bot. Rio de Janeiro 4: 150)
show_slice("archivosdojardim34jard", r"Buchenavia\s+corrugata|corrugata", before=200, after=1500)
