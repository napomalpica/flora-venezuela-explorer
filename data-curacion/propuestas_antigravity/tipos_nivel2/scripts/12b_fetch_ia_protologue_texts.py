import json
import re
import sys
import time
from pathlib import Path
import requests

OUT = Path(r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\tipos_nivel2")
CACHE = OUT / "ia_txt_cache"
CACHE.mkdir(exist_ok=True)

sess = requests.Session()
sess.headers.update({"User-Agent": "FloraVenezuelaAudit/2.0 (botanical curation; mailto:botanica@example.org)"})

# Each entry: (label, ia_id, list of regex patterns to search in djvu.txt)
TARGETS = [
    ("Nectandra_moritziana_Linnaea21", "mobot31753002428503", [r"moritziana", r"908"]),
    ("Miconia_inconspicua_Linnaea22", "mobot31753002548839", [r"inconspicua"]),
    ("Phyllanthus_jacobinensis_Linnaea32", "linnaea32unse", [r"jacobinensis"]),
    ("Pteris_obscura_Linnaea36", "mobot31753002428644", [r"obscura", r"599"]),
    ("Lycopodium_affine_BotMisc2", "mobot31753002221502", [r"affine", r"Caracas", r"Parker"]),
    ("Diolena_Calophysa_TransLinnSoc28", "mobot31753002271572", [r"Diolena", r"testiculata", r"spicata"]),
    ("Passiflora_pamplonensis_AnnSciNat5_17", "annalesdesscienc517miln", [r"pamplonensis", r"1385"]),
    ("Buchenavia_Flora49", "mobot31753002307137", [r"reticulata", r"tomentosa", r"3453"]),
    ("Palicourea_vagans_JBot55", "journalofbotanyb55trim", [r"vagans", r"1296"]),
    ("Mendoncia_orbicularis_KewBull1919", "mobot31753002257217", [r"orbicularis", r"Mendoncia"]),
    ("Mendoncia_obovata_BullHerbBoiss5", "bulletindelherbi05herb", [r"obovata", r"3285", r"Mendoncia"]),
    ("Polylepis_hypargyrea_BotJahrb45", "mobot31753002221072", [r"hypargyrea", r"1120"]),
    ("Acanthella_conferta_FlBras14_4", "mobot31753002771480", [r"Acanthella", r"conferta", r"testiculata"]),
    ("Acalypha_membranacea_Cuba11", "mobot31753000317229", [r"membranacea"]),
    ("Acalypha_Fendler_Prodr15_2", "mobot31753003013312", [r"membranacea", r"Tovar", r"Biscaina"]),
    ("Phyllanthus_jablonskianus_AnnMO71", "mobot31753003566384", [r"jablonskianus", r"129816"]),
    ("Dioscorea_friesii_Repert21", "repertoriumspecbd21", [r"Friesii", r"friesii", r"3083"]),
    ("Polylepis_ChlorisAndina2_a", "mobot31753002679485", [r"ochreata", r"sericea", r"1120"]),
    ("Polylepis_ChlorisAndina2_b", "mobot31753002679477", [r"ochreata", r"sericea"]),
    ("Buchenavia_corrugata_ArchJardBotRio4", "archivosdojardim34jard", [r"corrugata", r"Buchenavia"]),
]

def get_djvu_txt(ia_id):
    p = CACHE / f"{ia_id}_djvu.txt"
    if p.exists() and p.stat().st_size > 1000:
        return p.read_text(encoding="utf-8", errors="replace")
    # Try direct _djvu.txt first
    url = f"https://archive.org/download/{ia_id}/{ia_id}_djvu.txt"
    r = sess.get(url, timeout=45)
    if r.status_code == 403:
        print(f"HTTP 403 on {ia_id} - sandbox blocked", flush=True)
        sys.exit(43)
    if r.status_code == 200 and len(r.text) > 500:
        p.write_text(r.text, encoding="utf-8", errors="replace")
        return r.text
    # Otherwise inspect metadata to find the actual djvu.txt filename
    m = sess.get(f"https://archive.org/metadata/{ia_id}/files", timeout=25)
    if m.status_code == 200:
        files = m.json().get("result", [])
        for f in files:
            name = f.get("name", "")
            if name.endswith("_djvu.txt"):
                r2 = sess.get(f"https://archive.org/download/{ia_id}/{name}", timeout=45)
                if r2.status_code == 200:
                    p.write_text(r2.text, encoding="utf-8", errors="replace")
                    return r2.text
    return None

excerpts = {}
for label, ia_id, pats in TARGETS:
    time.sleep(0.5)
    try:
        txt = get_djvu_txt(ia_id)
        if not txt:
            print(f"  [NO TXT] {label} ({ia_id})", flush=True)
            excerpts[label] = {"ia_id": ia_id, "error": "no djvu.txt"}
            continue
        hits = {}
        for pat in pats:
            matches = list(re.finditer(pat, txt, re.IGNORECASE))
            snippets = []
            for m in matches[:6]:
                start = max(0, m.start() - 600)
                end = min(len(txt), m.end() + 1200)
                snippets.append(txt[start:end])
            hits[pat] = {"count": len(matches), "snippets": snippets}
        counts = ", ".join(f"{k}:{v['count']}" for k, v in hits.items())
        print(f"  [OK] {label:40s} ({ia_id}, {len(txt)//1000} KB) -> {counts}", flush=True)
        excerpts[label] = {"ia_id": ia_id, "len": len(txt), "hits": hits}
    except Exception as e:
        print(f"  [ERR] {label} ({ia_id}): {e}", flush=True)
        excerpts[label] = {"ia_id": ia_id, "error": str(e)}

(OUT / "ia_protologue_excerpts.json").write_text(json.dumps(excerpts, ensure_ascii=False, indent=2), encoding="utf-8")
print("Saved ia_protologue_excerpts.json", flush=True)
