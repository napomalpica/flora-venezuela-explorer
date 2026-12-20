import csv
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
keywords = [
    "Linnaea", "Chlor", "Trans. Linn", "Ann. Sci. Nat", "Flora ", "J. Bot",
    "Bull. Misc. Inform", "Bull. Herb. Boissier", "Fl. Bras", "Fil. Lechl",
    "Bot. Jahrb", "Cuba", "Repert. Spec. Nov", "Bull. Torrey", "Arch. Jard. Bot",
    "Prodr.", "Bot. Misc", "Blumea", "Ann. Missouri", "Webbia", "Brittonia"
]
seen = set()
with open(ROOT / "data-curacion" / "protologos_ubicacion.csv", encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        cita = r.get("cita", "")
        url = r.get("url", "")
        leido = r.get("leido_en", "")
        for kw in keywords:
            if kw.lower() in cita.lower():
                key = (kw, url, leido)
                if key not in seen:
                    seen.add(key)
                    print(f"[{kw:18s}] {cita[:90]} | {url} | {leido}")
                break
