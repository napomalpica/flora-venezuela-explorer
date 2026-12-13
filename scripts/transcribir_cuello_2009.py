# -*- coding: utf-8 -*-
"""
transcribir_cuello_2009.py
==========================
Transcripción del Appendix 1 de Cuello & Cleef (2009, Phytocoenologia 39(1): 109-156), lista de
los bosques montanos del Ramal de Guaramacal, desde la capa de texto del PDF (pp. 149-152, PDF 41-44)
→ data-curacion/transcripciones/bosques_guaramacal_cuello_2009.csv, que lee lista_desde_transcripcion.py.

El apéndice es texto corrido: «FAMILIA: Género especie Autor [*] NC 123, 456; G. especie …».
Reglas: encabezados de familia en mayúsculas (con o sin «:»; «Araceae:» en minúsculas); entradas
separadas por «;»; los ejemplares (NC, AL o número suelto) no se toman; «*» = anotada o colectada para
describir el bosque, fuera de las parcelas (nota); «vel aff.» → «Género aff. especie» (no se cruza);
letra suelta delante del nombre («E Heliconia hirsuta», p. 152), anotada; palabras partidas entre
líneas o páginas, unidas; el texto acaba en «INDETS.».

Uso:  python scripts/transcribir_cuello_2009.py
"""
import fitz, sys, re, csv
sys.stdout.reconfigure(encoding='utf-8')
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
d=fitz.open(ROOT/'data-fuentes/biblioteca_referencia/protologos/cuelloa2009.pdf')
out=ROOT/'data-curacion/transcripciones/bosques_guaramacal_cuello_2009.csv'
txt=[]
for pn in range(40,44):
    t=d[pn].get_text()
    if pn==40: t=t[t.find('Appendix 1\nLYCOPODIOPSIDA'):].replace('Appendix 1\n','',1)
    if pn==43: t=t[:t.find('Appendix 2')]
    t=re.sub(r'^\s*(\d{3}|N\. L\. Cuello A & A\. M\. Cleef|The forest vegetation of Ramal de Guaramacal in the Venezuelan Andes|eschweizerbartxxx ingenta)\s*$','',t,flags=re.M)
    if pn==43: t=t[:t.find('INDETS.')]
    t=t.strip()
    if txt and txt[-1][1].endswith('-'):   # palabra partida entre páginas («THELYPTERIDACE-»/«AE», «Pit-»/«tier»)
        w,_,t=t.partition(' ')
        txt[-1]=(txt[-1][0],txt[-1][1][:-1]+w)
    txt.append((pn+1,t))
# un solo texto, con marca de página
s=''.join(f'\u0001{p}\u0001'+t for p,t in txt)
s=re.sub(r'([A-Za-zÀ-ÿ])-\n(?=[A-Za-zÀ-ÿ])',r'\1',s)   # palabra partida
s=s.replace('ﬂ ','fl').replace('ﬁ ','fi').replace('ﬂ','fl').replace('ﬁ','fi')
s=re.sub(r'\s*\n\s*',' ',s)
# encabezados de familia impresos sin dos puntos (VITTARIACEAE, CAMPANULACEAE, CLUSIACEAE, MYRSINACEAE, RANUNCULACEAE)
s=re.sub(r'\b([A-Z]{4,}ACEAE)(?!\s?:)',r'\1:',s)
s=re.sub(r'\b([A-Z][a-z]+aceae)\s?:',lambda m:m.group(1).upper()+':',s)
pag=None; fam=None; filas=[]
# tokens: marca de página, encabezado de clase/familia «XXXX:», o texto
for m in re.finditer(r'\u0001(\d+)\u0001|([A-Z]{4,}(?:[ -][A-Z]+)*)\s?:|([^\u0001]+?)(?=\u0001|[A-Z]{4,}(?:[ -][A-Z]+)*\s?:|$)',s):
    if m.group(1): pag=int(m.group(1)); continue
    if m.group(2):
        if not m.group(2).endswith('OPSIDA') and not m.group(2).endswith('PSIDA'): fam=m.group(2)
        continue
    for e in m.group(3).split(';'):
        e=e.strip().rstrip('.').strip()
        if not e: continue
        star='*' in e
        nm=re.split(r'\s(?:NC|AL)\s?\d',' '+e)[0].replace('*','').strip().rstrip(',').strip()
        nm=re.sub(r'\s\d{3,4}$','',nm)   # número de colector sin sigla («G. erecta Vent. 2827»)
        if re.fullmatch(r'[\d, ]*',nm) or re.match(r'Indet\b|\w+aceae\s',nm): continue
        suelta=re.match(r'^([A-Z]) (?=[A-Z][a-z])',nm)
        if suelta: nm=nm[2:]   # «E Heliconia hirsuta»: letra suelta impresa delante del nombre (p. 152)
        if 'vel aff' in nm:
            nm=nm.split(',')[0].split(' vel aff')[0].strip(); vel=True
            g,ep,*resto=nm.split(' ',2)+['']
            nm=' '.join(x for x in [g,'aff.',ep]+resto if x)
        else: vel=False
        if nm: filas.append((pag,nm,fam,'; '.join(x for x in ['anotada o colectada para describir el bosque, fuera de las parcelas (Appendix 1, «*»)' if star else '','determinada «vel aff.» en la obra' if vel else '','la obra imprime una letra «'+suelta.group(1)+'» suelta delante del nombre' if suelta else ''] if x)))
with open(out,'w',encoding='utf-8',newline='') as f:
    f.write('# Cuello & Cleef 2009, Appendix 1 (PDF pp. 41-44, impresas 149-152): capa de texto del PDF, una fila por entrada.\n'
            '# nota: entradas con «*», que la obra anotó o colectó para describir el bosque sin registrarlas en las parcelas (Appendix 1). Generado con el lector del Appendix 1 (encabezados de familia, entradas separadas por «;», ejemplares NC/AL fuera).\n')
    w=csv.writer(f,lineterminator='\n'); w.writerow(['pagina_pdf','taxon_impreso','familia','nota'])
    for r in filas: w.writerow(r)
print(len(filas))
