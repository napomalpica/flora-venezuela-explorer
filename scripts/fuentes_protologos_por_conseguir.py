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
Salida: data-curacion/fuentes_protologos_por_conseguir.md y .csv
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
    "Metastelma suaveolens": "Linnaea 26: 667 (IA): localidad ilegible en el OCR («ad Gmareyma»); hace falta ver la imagen",
    "Thelypteris praetervisa": "Linnaea 36: 111 (IA): «Venezuela (Fendler n. 371)», sin estado",
}
# Discrepancia entre IPNI y la WCVP sobre el país del tipo: se revisan antes de buscar la obra.
DUDOSAS = {
    "Bomarea lopezii": "IPNI: tipo de Trujillo, Perú (Lomas de Virú); ¿error de la WCVP al darla como endémica de Venezuela?",
    "Stemona hirtella": "IPNI: tipo de Vietnam (Ninh Binh)",
    "Catasetum charlesworthii": "IPNI: tipo de Perú",
    "Asplenium caripense": "IPNI: tipo de Colombia",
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

    orden_acceso = {"pago": 0, "impreso": 1, "por confirmar": 2, "abierto": 3}
    claves = sorted(grupos, key=lambda k: (orden_acceso.get(grupos[k][0]["acceso_estimado"], 9), -len(grupos[k]), k))
    with open(SAL_CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["publicacion", "acceso_estimado", "motivo_no_leida", "especie", "nombre_del_protologo", "referencia", "anio", "doi"])
        for k in claves:
            for r in grupos[k]:
                motivo = next((v for p, v in BLOQUEO.items() if r["referencia"].startswith(p)), "")
                w.writerow([k, r["acceso_estimado"], motivo, r["nombre_aceptado"], r["protologo"], r["referencia"], r["anio"],
                            ("https://doi.org/" + r["doi"]) if r["doi"] else ""])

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
        L.append(f"### {k} ({grupos[k][0]['anio']})" + (f" — {motivo}" if motivo and acc != "pago" else ""))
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
    print("->", SAL_MD.relative_to(RAIZ), "y", SAL_CSV.relative_to(RAIZ))


if __name__ == "__main__":
    main()
