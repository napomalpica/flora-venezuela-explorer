import re
from pathlib import Path

CACHE = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2\ia_txt_cache")

def find_header(ia_id, pat, before=100, after=800):
    txt = (CACHE / f"{ia_id}_djvu.txt").read_text(encoding="utf-8", errors="replace")
    ms = list(re.finditer(pat, txt, re.IGNORECASE))
    print(f"\n=== {ia_id} /{pat}/ ({len(ms)} hits) ===")
    for m in ms[:3]:
        print("  *", re.sub(r"\s+", " ", txt[max(0, m.start()-before):min(len(txt), m.end()+after)]))

# 1. Nees 1848 Linnaea 21 (Nectandra moritziana p. 503-504)
find_header("mobot31753002428503", r"Laurinae|Nees\s+ab\s+Esenbeck|Beiträge\s+zu\s+einer\s+Flora", before=100, after=700)
# 2. Mettenius / Kuhn 1869 Linnaea 36 (Pteris obscura p. 90-91)
find_header("mobot31753002428644", r"Reliquiae\s+Mettenianae|Pteris\s+consanguinea|Filices\s+africanae", before=100, after=700)
# 3. Hooker & Greville 1831 Bot. Misc. 2 (Lycopodium affine p. 364)
find_header("mobot31753002221502", r"Enumeratio\s+Filicum|Lycopodineae|Hook\.\s*et\s*Grev\.", before=150, after=600)
# 4. Wernham 1917 J. Bot. 55 (Palicourea vagans p. 281-282)
find_header("journalofbotanyb55trim", r"Wernham|Tropical\s+American\s+Rubiaceae", before=150, after=700)
# 5. Triana 1871/1872 Trans. Linn. Soc. 28 (Diolena spicata p. 81, Calophysa testiculata p. 140)
find_header("mobot31753002271572", r"Les\s+Mélastomacées", before=150, after=600)
# 6. Eichler 1866 Flora 49 (Buchenavia p. 166)
find_header("mobot31753002307137", r"Thiloa\s+und\s+Buchenavia", before=80, after=500)
# 7. Lindau 1897 Bull. Herb. Boissier 5 (Mendoncia obovata p. 646-647)
find_header("bulletindelherbi05herb", r"Acanthaceae\s+americanae", before=100, after=500)
# 8. Bitter 1911 Bot. Jahrb. Syst. 45 (Polylepis hypargyrea p. 600-601)
find_header("mobot31753002221072", r"Revision\s+der\s+Gattung\s+Polylepis", before=150, after=500)
# 9. Knuth 1925 Repert. Spec. Nov. 21 (Dioscorea friesii p. 77)
find_header("repertoriumspecbd21", r"Dioscoreaceae\s+novae", before=100, after=400)
# 10. Steyermark 1984 AnnMO 71 (Phyllanthus jablonskianus p. 317)
find_header("mobot31753003566384", r"FLORA\s+OF\s+THE\s+VENEZUELAN\s+GUAYANA|NEW\s+SPECIES\s+FROM\s+CERRO", before=150, after=600)
# 11. Ducke 1925 Arch. Jard. Bot. Rio de Janeiro 4 (Buchenavia corrugata p. 150)
find_header("archivosdojardim34jard", r"Plantes\s+nouvelles\s+ou\s+peu\s+connues", before=150, after=500)
# 12. Miquel 1849 Linnaea 22 (Miconia inconspicua p. 542)
find_header("mobot31753002548839", r"Plantae\s+Regnellianae", before=100, after=500)
# 13. Müller Arg. 1863 Linnaea 32 (Phyllanthus jacobinensis p. 6)
find_header("linnaea32unse", r"Euphorbiaceae\.\s*Vorläufige|Vorläufige\s+Mittheilungen", before=100, after=500)
