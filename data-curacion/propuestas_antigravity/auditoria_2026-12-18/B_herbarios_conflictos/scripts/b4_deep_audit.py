import csv
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "auditoria_2026-12-18" / "B_herbarios_conflictos"
data = json.load(open(OUT / "b0_local_matched.json", encoding="utf-8"))
loc_an = json.load(open(OUT / "b2_local_analysis.json", encoding="utf-8"))

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).lower().strip()

# Strict homonym-safe foreign detector (removed Spanish 'para' and Venezuelan 'roraima'!)
RE_FOREIGN_STRICT = re.compile(
    r"\b(colombia|antioquia|cundinamarca|boyaca|santander|norte de santander|vichada|guainia|vaupes|casanare|meta,\s*colombia|caqueta|putumayo|magdalena,\s*colombia|"
    r"british guiana|essequibo|demerara|berbice|potaro|mazaruni|rupununi|georgetown|kaieteur|"
    r"suriname|surinam|french guiana|cayenne|"
    r"brazil|brasil|humaita|manicore|manaus|belem|sao paulo|rio de janeiro|minas gerais|bahia|pernambuco|goias|mato grosso|rodovia br|transamazonica|estado do amazonas|roraima,\s*brasil|amapa|rondonia|acre|"
    r"trinidad|tobago|port of spain|curacao|aruba|bonaire|grenada|barbados|jamaica|cuba|puerto rico|hispaniola|haiti|dominican republic|"
    r"panama|costa rica|nicaragua|honduras|guatemala|mexico|ecuador|zamora\s*-\s*chinchipe|peru|bolivia|paraguay|argentina|chile|uruguay|"
    r"florida|miami|coral gables|fairchild|montgomery botanical|hawaii|california|kew gardens)\b",
    re.I
)

RE_CULT_STRICT = re.compile(
    r"\b(cultiv|jardin botanico|botanical garden|botanic garden|arboretum|vivero|nursery|greenhouse|invernadero|ornamental|planted|sembrad[oa]|en maceta|campus universitario|parque del este|finca experimental|huerto)\b",
    re.I
)

# Inspect ALL 380 pendientes by institution & locality patterns
print("=== 380 PENDIENTES: FOREIGN / CULTIVATED / VARGAS-DF / SPECIAL PATTERNS ===")
f_hits = []
c_hits = []
empty_locs = 0
for i, (it, an) in enumerate(zip(data["pendientes"], loc_an["pendientes"])):
    g = it["group"]
    sps = it["specimens"]
    locs = [s.get("locality") or s.get("verbatimLocality") or "" for s in sps]
    rems = [s.get("occurrenceRemarks") or "" for s in sps]
    full = " | ".join(locs + rems) + " | " + (g.get("localidades") or "")
    nfull = norm(full)
    if not any(l.strip() for l in locs) and "(vacía)" in (g.get("localidades") or ""):
        empty_locs += 1
    mf = list(set(m.group(0).lower() for m in RE_FOREIGN_STRICT.finditer(nfull)))
    mc = list(set(m.group(0).lower() for m in RE_CULT_STRICT.finditer(nfull)))
    if mf:
        f_hits.append((i, g["institucion"], g["estado_declarado"], g["estado_coordenada"], g["distancia_km"], mf, locs[0][:110] if locs else ""))
    if mc:
        c_hits.append((i, g["institucion"], g["estado_declarado"], g["estado_coordenada"], g["distancia_km"], mc, locs[0][:110] if locs else ""))

print(f"Empty locality groups in pendientes: {empty_locs}/380")
print(f"Strict foreign hits in pendientes: {len(f_hits)}")
for x in f_hits:
    print("  FOREIGN:", x)
print(f"Strict cultivated hits in pendientes: {len(c_hits)}")
for x in c_hits:
    print("  CULT:", x)

# Check FTG 30 pendientes specifically!
print("\n=== FTG PENDIENTES (30) SAMPLE ===")
ftg_p = [(i, it["group"], it["specimens"][0] if it["specimens"] else {}) for i, it in enumerate(data["pendientes"]) if it["group"]["institucion"] == "FTG"]
for i, g, s in ftg_p[:15]:
    print(f"  #{i:3d} decl={g['estado_declarado']} coord={g['estado_coordenada']} ({g['distancia_km']}km) n={g['registros']} | {s.get('recordedBy','')} #{s.get('recordNumber','')} | loc={(s.get('locality') or '')[:95]}")

# Check empty-institution pendientes (18)
print("\n=== EMPTY-INSTITUTION PENDIENTES (18) SAMPLE ===")
emp_p = [(i, it["group"], it["specimens"][0] if it["specimens"] else {}) for i, it in enumerate(data["pendientes"]) if not it["group"]["institucion"]]
for i, g, s in emp_p[:10]:
    print(f"  #{i:3d} decl={g['estado_declarado']} coord={g['estado_coordenada']} ({g['distancia_km']}km) n={g['registros']} | {s.get('recordedBy','')} #{s.get('recordNumber','')} | loc={(s.get('locality') or '')[:95]}")

# Analyze all 178 nicho points into clean diagnostic buckets
print("\n=== 178 NICHO POINTS BREAKDOWN ===")
buckets = Counter()
for i, (it, an) in enumerate(zip(data["nicho"], loc_an["nicho"])):
    pt = it["point"]
    franja = an["franja"]
    lbl = an["lbl_elev"]
    nfull = norm(an["loc"])
    mf = bool(RE_FOREIGN_STRICT.search(nfull))
    mc = bool(RE_CULT_STRICT.search(nfull))
    # check if label elev contradicts franja
    if mf:
        b = "foreign"
    elif mc:
        b = "cultivated"
    elif lbl is not None and franja is not None and abs(lbl - franja) >= 500:
        b = "coord_elev_mismatch_>=500m"
    elif lbl is not None and franja is not None and abs(lbl - franja) < 500:
        # label elevation agrees with coordinate elevation!
        # Check if franja is extreme vs catalogo_alt
        b = "elev_agrees_with_coord"
    else:
        b = "no_label_elev"
    buckets[b] += 1

print("Nicho buckets:", dict(buckets))

print("\n--- NICHO: elev_agrees_with_coord (sample 25) ---")
cnt = 0
for i, (it, an) in enumerate(zip(data["nicho"], loc_an["nicho"])):
    franja, lbl = an["franja"], an["lbl_elev"]
    if lbl is not None and franja is not None and abs(lbl - franja) < 500:
        cnt += 1
        if cnt <= 25:
            print(f"  #{i:3d} {an['especie']:30s} franja={franja:4d} lbl={lbl:4d} otros={an['otros']:9s} cat={an['cat_alt']:9s} {an['inst']:5s} {an['st_coord']} | {an['loc'][:70]}")

print("\n--- NICHO: no_label_elev (sample 25) ---")
cnt = 0
for i, (it, an) in enumerate(zip(data["nicho"], loc_an["nicho"])):
    if an["lbl_elev"] is None:
        cnt += 1
        if cnt <= 25:
            print(f"  #{i:3d} {an['especie']:30s} franja={str(an['franja']):4s} otros={an['otros']:9s} cat={an['cat_alt']:9s} {an['inst']:5s} {an['st_coord']} decl={an['st_decl']} | {an['loc'][:70]}")
