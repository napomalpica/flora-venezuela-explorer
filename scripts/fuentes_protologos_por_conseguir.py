"""Fuentes por conseguir para ubicar las endémicas sin ubicación: lista agrupada por publicación, con DOI.

Lee data-curacion/ubicacion_endemicas_pendientes.csv (scripts/endemicas_sin_ubicacion.py) y, para cada
especie cuyo protólogo aún no se ha leído, agrupa por publicación (revista + volumen o libro).

DOI: se busca en Crossref y solo se acepta si el registro coincide en VOLUMEN y la PÁGINA citada cae
dentro de su rango de páginas (o, si Crossref no da páginas, si el título del artículo contiene el
epíteto). Si no, se deja vacío: nunca se pone un DOI sin esa comprobación. Caché en
data-fuentes/protologos_cache/crossref.json.

Las especies ya leídas sin resultado (la obra no da estado o el lugar es ambiguo) y las que tienen una
discrepancia de tipo con la WCVP van aparte, con el motivo: no hace falta conseguir otra copia de esas obras.

Uso:
    python scripts/fuentes_protologos_por_conseguir.py          # solo caché
    python scripts/fuentes_protologos_por_conseguir.py --red    # consulta Crossref
Salida: data-curacion/fuentes_protologos_por_conseguir.md, .csv y .xlsx (Excel, para descargar).

PDF recibidos: los que el autor deja en data-fuentes/biblioteca_referencia/protologos/ (carpeta ignorada
por Git: no se redistribuyen). Una publicación cuenta como recibida si el DOI de sus especies aparece en
las dos primeras páginas de algún PDF de esa carpeta; las que no tienen DOI se marcan a mano en
RECIBIDOS_SIN_DOI (publicación → archivo).
"""
import argparse
import csv
import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PEND = RAIZ / "data-curacion" / "ubicacion_endemicas_pendientes.csv"
CACHE = RAIZ / "data-fuentes" / "protologos_cache" / "crossref.json"
SAL_MD = RAIZ / "data-curacion" / "fuentes_protologos_por_conseguir.md"
SAL_CSV = RAIZ / "data-curacion" / "fuentes_protologos_por_conseguir.csv"
SAL_XLSX = RAIZ / "data-curacion" / "fuentes_protologos_por_conseguir.xlsx"
CARPETA_PDF = RAIZ / "data-fuentes" / "biblioteca_referencia" / "protologos"
# Publicaciones sin DOI cuyo PDF ya está en CARPETA_PDF (clave = «publicacion» del CSV → nombre del archivo).
RECIBIDOS_SIN_DOI = {}
UA = {"User-Agent": "curl/8.5.0"}

# Leídas en la obra original (o en una copia completa) sin poder asignar estado: no hace falta otra copia.
LEIDAS_SIN_ESTADO = {
    "Microchilus brachyrrhynchus": "Xenia Orchid. 2: 184 (IA mobot31753002072210): «Fendler in Venezuela», sin estado",
    "Microchilus hyphaematicus": "Xenia Orchid. 2: 184 (IA mobot31753002072210): «Fendler in Venezuela», sin estado",
    "Fimbristylis leucostachya": "Kunth, Nov. Gen. Sp. 1 (IA novageneraetspe1bonp): entre Maypures y la isla Tomo; Maypures puede ser la orilla colombiana",
    "Palicourea laevigata": "Syst. Veg. 5: 190 (IA mobot31753002065792): «In America merid.»",
    "Lisianthius spathulatus": "Kunth, Nov. Gen. Sp. 3 (IA novageneraetspe3bonp): isla de Pararuma, en el Orinoco; ¿Bolívar o Amazonas?",
    "Anthurium angustatum": "Kunth, Nov. Gen. Sp. 1: 77 (IA novageneraetspe1bonp): entre el río Mataveni y la roca de Aricagua; el Mataveni está en Colombia",
    "Myrcia gollmeriana": "Linnaea 29: 221 (IA mobot31753002428578): «ad Galipán prope Caracas»; ¿Distrito Capital o Miranda?",
    "Vallesia hypoglauca": "J. Bot. 8: 375 (IA journalofbotanyb08trim): el artículo trata plantas de Caracas, pero la entrada no nombra la localidad",
    "Oncidium heterosepalum": "Linnaea 22: 850 (IA): la variedad no tiene localidad propia",
    "Thelypteris praetervisa": "Linnaea 36: 111 (IA): «Venezuela (Fendler n. 371)», sin estado",
    "Masdevallia cracens": "Harvard Pap. Bot. 16(2): 317 (PDF del autor): tipo «without collection data», comprado a un colector cerca de Caracas y florecido en cultivo",
    "Scaphosepalum rinkei": "Harvard Pap. Bot. 16(2): 348 (PDF del autor): tipo de Venezuela «without collection data», de cultivo",
    "Lepanthes uncinata": "Harvard Pap. Bot. 17(2): 352 (PDF del autor): tipo «without collection data», comprado a un vivero de Alemania",
    "Amalophyllon roezlii": "Gartenflora 26: 67, t. 896 (IA gartenflorazeit261877berl): planta de cultivo de semillas que Roezl envió «aus den Gebirgen Venezuela's», sin localidad",
    "Catasetum decipiens": "Lindenia 3, t. 144 (IA LindeniaIIILind): «Patria: Venezuela», planta en flor en L'Horticulture Internationale (Bruselas), sin localidad",
    "Asplundia hookeri": "Revis. Gen. Pl. 2: 738 (PDF del autor): Kuntze solo cita el ejemplar «im herb. Kew, angeblich type zu Bot. Mag. t. 2950», sin localidad",
}
# Discrepancia entre IPNI y la WCVP sobre el país del tipo: se revisan antes de buscar la obra.
DUDOSAS = {
    "Bomarea lopezii": "IPNI: tipo de Trujillo, Perú (Lomas de Virú); ¿error de la WCVP al darla como endémica de Venezuela?",
    "Stemona hirtella": "IPNI: tipo de Vietnam (Ninh Binh)",
    "Catasetum charlesworthii": "IPNI: tipo de Perú",
    "Asplenium caripense": "IPNI: tipo de Colombia",
    "Boehmeria spicigera": "Syst. Veg. 3: 845 (IA mobot31753000802865, imagen): «Ad fl. Magdalen. Bertero»; el tipo es del río Magdalena (Colombia)",
    "Cynanchum acuminatum": "El tratamiento de Plazi hallado era un homónimo (Italia); falta el protólogo correcto",
}
# Fuentes abiertas en principio que no se pudieron leer de forma automática (motivo comprobado).
BLOQUEO = {
    "PalmArbor": "ucanr.edu devuelve 403 a la descarga automática",
    "Turkish J. Bot.": "journals.tubitak.gov.tr devuelve una página de comprobación en lugar del PDF",
    "J. Bromeliad Soc.": "sin copia en abierto localizada (ni Internet Archive ni BHL)",
    "Selbyana": "journals.flvc.org deniega el acceso tras la primera descarga",
    "J. Bot. Res. Inst. Texas": "copia de BHL/Internet Archive con OCR ilegible en el artículo",
    "Pittieria": "no localizado en línea (saber.ula.ve)",
    "Acta Bot. Venez.": "los números de 1966–1968 no están en línea en abierto",
    "Mem. New York Bot. Gard.": "volúmenes recientes sin copia en abierto",
    "Syn. Aroid.": "no está en Internet Archive; el Prodromus de Schott (1860) solo dice «Venezuela»",
    "Orchid. Linden.": "la p. 22 falta en el escaneo de Internet Archive",
    "Monogr. Syst. Bot. Missouri Bot. Gard.": "volumen no escaneado en Internet Archive o lámina sin OCR",
    "Repert. Spec. Nov. Regni Veg.": "volumen no localizado en Internet Archive",
    "Novon": "los números de 2008–2010 están incompletos en Internet Archive",
}


def sin_acentos(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").lower()


def publicacion(ref):
    """Clave de agrupación: la referencia sin la página final («Phytotaxa 529(1): 86» → «Phytotaxa 529(1)»)."""
    r = re.sub(r"\s*\[.*?\]", "", ref).strip()
    m = re.match(r"(.*?)[:,]\s*(sub\s+t\.\s*)?\d+.*$", r)
    return (m.group(1) if m else r).strip(" .,")


def vol_pag(ref):
    m = re.search(r"\b(\d+)\s*(?:\(([^)]*)\))?\s*:\s*(\d+)", ref)
    return (m.group(1), m.group(3)) if m else (None, None)


def misma_revista(abrev, contenedor):
    """Cada palabra de la abreviatura (≥ 3 letras, sin paréntesis) es prefijo de una palabra del título de la revista."""
    pal = re.findall(r"[a-z]+", sin_acentos(contenedor))
    claves = [t for t in re.findall(r"[a-z]+", sin_acentos(re.sub(r"\(.*?\)", "", abrev))) if len(t) >= 3]
    return bool(claves) and all(any(p.startswith(t) for p in pal) for t in claves)


def elegir_doi(r, items):
    ref = r["referencia"]
    revista = re.split(r"\s+\d", publicacion(ref))[0]
    vol, pag = vol_pag(ref)
    genero, epiteto = (r["protologo"].split() + ["", ""])[:2]
    candidatos = [it for it in items if misma_revista(revista, " ".join(it.get("container-title") or []))]
    for it in candidatos:  # 1) volumen y página
        p = re.findall(r"\d+", it.get("page") or "")
        if vol and pag and it.get("volume") == vol and p and int(p[0]) <= int(pag) <= int(p[-1]):
            return it["DOI"]
    for it in candidatos:  # 2) género y epíteto en el título, sin contradecir el volumen
        titulo = sin_acentos(" ".join(it.get("title") or []))
        if genero and epiteto and sin_acentos(genero) in titulo and sin_acentos(epiteto) in titulo \
                and (not vol or it.get("volume") in (None, vol)):
            return it["DOI"]
    return ""


def crossref(r, cache, red):
    ref, anio = r["referencia"], int(r["anio"] or 0)
    if anio < 1950:
        return ""
    clave = r["nombre_aceptado"] + "|" + ref
    if not isinstance(cache.get(clave), list):  # la caché guarda los registros de Crossref, no la decisión
        if not red:
            return ""
        genero, epiteto = (r["protologo"].split() + ["", ""])[:2]
        q = {"query.bibliographic": f"{genero} {epiteto} {publicacion(ref)} {anio}", "rows": 15,
             "filter": f"from-pub-date:{anio - 1},until-pub-date:{anio + 1}"}
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(
                "https://api.crossref.org/works?" + urllib.parse.urlencode(q), headers=UA), timeout=60))
        except Exception as ex:  # sin conexión o error: no se guarda en caché, se reintenta otra vez
            print("Crossref", r["nombre_aceptado"], ex)
            return ""
        cache[clave] = [{k: it.get(k) for k in ("DOI", "title", "container-title", "volume", "page")}
                        for it in d["message"]["items"]]
        time.sleep(0.4)
    return elegir_doi(r, cache[clave])


def pdfs_recibidos():
    """DOI (en minúsculas) → archivo, leídos en las dos primeras páginas de cada PDF de CARPETA_PDF."""
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz  # type: ignore
    dois = {}
    for f in sorted(CARPETA_PDF.glob("*")):
        if f.suffix.lower() != ".pdf":
            continue
        with fitz.open(f) as doc:
            texto = " ".join(doc[i].get_text() for i in range(min(2, doc.page_count)))
        for d in re.findall(r"10\.\d{4,9}/[^\s\"<>]+", texto):
            dois.setdefault(d.rstrip(".,;)").lower(), f.name)
    return dois


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--red", action="store_true")
    args = ap.parse_args()
    cache = json.load(open(CACHE, encoding="utf-8")) if CACHE.exists() else {}
    filas = [r for r in csv.DictReader(open(PEND, encoding="utf-8")) if not r["leida"]]
    grupos = defaultdict(list)
    aparte = []
    try:
        for r in filas:
            n = r["nombre_aceptado"]
            if n in LEIDAS_SIN_ESTADO or n in DUDOSAS:
                aparte.append(r)
                continue
            r["doi"] = crossref(r, cache, args.red)
            grupos[publicacion(r["referencia"])].append(r)
    finally:
        if args.red:
            json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=0)

    dois_pdf = pdfs_recibidos() if CARPETA_PDF.exists() else {}
    recibido = {}
    for k, v in grupos.items():
        archivo = RECIBIDOS_SIN_DOI.get(k) or next((dois_pdf[r["doi"].lower()] for r in v if r["doi"] and r["doi"].lower() in dois_pdf), "")
        if archivo:
            recibido[k] = archivo
    orden_acceso = {"pago": 0, "impreso": 1, "por confirmar": 2, "abierto": 3}
    claves = sorted(grupos, key=lambda k: (orden_acceso.get(grupos[k][0]["acceso_estimado"], 9), -len(grupos[k]), k))
    with open(SAL_CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["publicacion", "acceso_estimado", "motivo_no_leida", "especie", "nombre_del_protologo", "referencia", "anio", "doi",
                    "pdf_recibido"])
        for k in claves:
            for r in grupos[k]:
                motivo = next((v for p, v in BLOQUEO.items() if r["referencia"].startswith(p)), "")
                w.writerow([k, r["acceso_estimado"], motivo, r["nombre_aceptado"], r["protologo"], r["referencia"], r["anio"],
                            ("https://doi.org/" + r["doi"]) if r["doi"] else "", recibido.get(k, "")])
    excel(grupos, claves, recibido, aparte)

    titulos = {"pago": "De pago (suscripción)", "impreso": "Solo impreso (libro o revista sin edición en línea conocida)",
               "por confirmar": "Acceso por confirmar", "abierto": "En abierto en principio, pero no se pudieron leer"}
    L = ["# Fuentes por conseguir: protólogos de las endémicas sin ubicación", "",
         f"Generado por `scripts/fuentes_protologos_por_conseguir.py` desde `{PEND.relative_to(RAIZ).as_posix()}`.",
         f"{sum(len(v) for v in grupos.values())} especies en {len(grupos)} publicaciones. El DOI solo figura si Crossref "
         "coincide en volumen y página (o el título nombra la especie); si no hay DOI, se da la referencia completa de IPNI/WCVP.",
         "La misma lista, en tabla: `data-curacion/fuentes_protologos_por_conseguir.csv`.", ""]
    actual = None
    for k in claves:
        acc = grupos[k][0]["acceso_estimado"]
        if acc != actual:
            actual = acc
            L += [f"## {titulos.get(acc, acc)}", ""]
        motivo = next((v for p, v in BLOQUEO.items() if k.startswith(p)), "")
        L.append(f"### {k} ({grupos[k][0]['anio']})" + (f" — {motivo}" if motivo and acc != "pago" else "")
                 + (f" — **PDF recibido** ({recibido[k]})" if k in recibido else ""))
        for r in grupos[k]:
            doi = f" — DOI: https://doi.org/{r['doi']}" if r["doi"] else ""
            prot = f" (publicada como *{r['protologo']}*)" if r["protologo"] and r["protologo"].split()[:2] != r["nombre_aceptado"].split()[:2] else ""
            L.append(f"- *{r['nombre_aceptado']}*{prot}: {r['referencia']}{doi}")
        L.append("")
    L += ["## No hace falta conseguirlas: ya leídas sin estado o con discrepancia", ""]
    for r in aparte:
        n = r["nombre_aceptado"]
        L.append(f"- *{n}*: {LEIDAS_SIN_ESTADO.get(n) or DUDOSAS.get(n)}")
    SAL_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    con_doi = sum(1 for v in grupos.values() for r in v if r["doi"])
    print(f"{sum(len(v) for v in grupos.values())} especies, {len(grupos)} publicaciones, {con_doi} con DOI; aparte: {len(aparte)}")
    falta = [k for k in claves if k not in recibido]
    print(f"PDF recibidos: {len(recibido)} publicaciones ({sum(len(grupos[k]) for k in recibido)} especies); "
          f"faltan {len(falta)} publicaciones ({sum(len(grupos[k]) for k in falta)} especies)")
    print("->", SAL_MD.relative_to(RAIZ), ",", SAL_CSV.relative_to(RAIZ), "y", SAL_XLSX.relative_to(RAIZ))


def excel(grupos, claves, recibido, aparte):
    """Libro de Excel: «Faltan» (una fila por publicación), «Por especie», «Recibidos» y «No hace falta»."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    acceso_txt = {"pago": "De pago", "impreso": "Solo impreso", "por confirmar": "Por confirmar",
                  "abierto": "Abierto, pero no se pudo leer"}
    wb = Workbook()

    def hoja(ws, cab, filas, anchos):
        ws.append(cab)
        for f in filas:
            ws.append(f)
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="2F5D50")
        for i, a in enumerate(anchos, start=1):
            ws.column_dimensions[ws.cell(1, i).column_letter].width = a
        for fila in ws.iter_rows(min_row=2):
            for c in fila:
                c.alignment = Alignment(wrap_text=True, vertical="top")
                if isinstance(c.value, str) and c.value.startswith("https://doi.org/") and "\n" not in c.value:
                    c.hyperlink = c.value
                    c.font = Font(color="0563C1", underline="single")
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

    def doi_de(v):  # varios artículos en el mismo número → todos sus DOI, uno por línea
        return "\n".join(dict.fromkeys("https://doi.org/" + r["doi"] for r in v if r["doi"]))

    ws = wb.active
    ws.title = "Faltan"
    hoja(ws, ["Acceso", "Publicación", "Año", "DOI", "Nº especies", "Especies (nombre aceptado)", "Referencia (IPNI/WCVP)",
              "Motivo por el que no se leyó"],
         [[acceso_txt.get(grupos[k][0]["acceso_estimado"], grupos[k][0]["acceso_estimado"]), k, grupos[k][0]["anio"],
           doi_de(grupos[k]), len(grupos[k]), "; ".join(r["nombre_aceptado"] for r in grupos[k]),
           grupos[k][0]["referencia"], next((v for p, v in BLOQUEO.items() if k.startswith(p)), "")]
          for k in claves if k not in recibido], [16, 34, 7, 38, 9, 45, 50, 40])
    hoja(wb.create_sheet("Por especie"), ["Especie", "Publicada como", "Familia", "Acceso", "Referencia", "Año", "DOI"],
         [[r["nombre_aceptado"], r["protologo"], r["familia"], acceso_txt.get(r["acceso_estimado"], r["acceso_estimado"]),
           r["referencia"], r["anio"], ("https://doi.org/" + r["doi"]) if r["doi"] else ""]
          for k in claves if k not in recibido for r in grupos[k]], [30, 34, 18, 16, 55, 7, 38])
    hoja(wb.create_sheet("Recibidos"), ["Publicación", "Archivo", "DOI", "Especies"],
         [[k, recibido[k], doi_de(grupos[k]), "; ".join(r["nombre_aceptado"] for r in grupos[k])] for k in claves if k in recibido],
         [34, 28, 38, 60])
    hoja(wb.create_sheet("No hace falta"), ["Especie", "Motivo"],
         [[r["nombre_aceptado"], LEIDAS_SIN_ESTADO.get(r["nombre_aceptado"]) or DUDOSAS.get(r["nombre_aceptado"])] for r in aparte],
         [30, 100])
    wb.save(SAL_XLSX)


if __name__ == "__main__":
    main()
