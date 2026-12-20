import os, re, pymupdf

BASE = r'C:\proyectos\portal_web_flora_venezuela'

# Find the 4 local PDFs
targets = {'scaevola': None, 'paniciformis': None, 'sombreado': None, 'llanos': []}
for root, dirs, files in os.walk(os.path.join(BASE, 'data-fuentes')):
    for fn in files:
        fl = fn.lower()
        if not fl.endswith('.pdf'):
            continue
        fp = os.path.join(root, fn)
        if 'scaevola' in fl:
            targets['scaevola'] = fp
        if 'eragrostis' in fl or 'paniciformis' in fl:
            targets['paniciformis'] = fp
        if 'prosopis' in fl or 'sombreado' in fl or 'vera' in fl and '2022' in fl:
            targets['sombreado'] = fp
        if 'llanos' in fl and ('monocot' in fl or 'pontederi' in fl or '301' in fl or '323' in fl or '2007' in fl or 'catalogo' in fl):
            targets['llanos'].append(fp)

print("FOUND LOCAL PDFs:", targets)

pdf_dir = os.path.join(BASE, 'data-curacion', 'propuestas_antigravity', 'invasoras_v2', 'pdfs_abiertos')
checks = [
    ('delascio_nozawa_2010', os.path.join(pdf_dir, 'DelascioChitty_2010_Poa_annua_Polypogon_elongatus.pdf'), 'amenaza'),
    ('finol_2019', os.path.join(pdf_dir, 'Finol_2019_Azadirachta_indica_LUZ.pdf'), 'desplazar'),
    ('barrios_montilla_2026', os.path.join(pdf_dir, 'BarriosMontilla_2026_Halophila_stipulacea_Cata.pdf'), 'invasora'),
]
if targets['scaevola']:
    checks.append(('grande_nozawa_2010', targets['scaevola'], 'naturalización'))
if targets['paniciformis']:
    checks.append(('nozawa_grande_2010', targets['paniciformis'], 'arvense'))
if targets['sombreado']:
    checks.append(('vera_2022', targets['sombreado'], 'invasora'))

for name, fp, kw in checks:
    doc = pymupdf.open(fp)
    print(f"\n=== {name} ({os.path.basename(fp)}) ===")
    for i, pg in enumerate(doc):
        t = re.sub(r'\s+', ' ', pg.get_text())
        if kw.lower() in t.lower():
            idx = t.lower().find(kw.lower())
            print(f"  p_pdf={i+1}: {t[max(0,idx-120):idx+160]}")
            break

# Also locate Pontederia/Eichhornia in Llanos PDFs
for root, dirs, files in os.walk(os.path.join(BASE, 'data-fuentes', 'regionales')):
    for fn in files:
        if fn.lower().endswith('.pdf') and ('llano' in fn.lower() or 'monocot' in fn.lower() or 'pontederi' in fn.lower() or 'duno' in fn.lower()):
            fp = os.path.join(root, fn)
            doc = pymupdf.open(fp)
            for i, pg in enumerate(doc):
                t = pg.get_text()
                if 'crassipes' in t.lower() and 'invasora' in t.lower():
                    t1 = re.sub(r'\s+', ' ', t)
                    idx = t1.lower().find('crassipes')
                    print(f"\n=== LLANOS ({fn} p_pdf={i+1}) ===")
                    print(" ", t1[max(0,idx-40):idx+240])
                    break
