"""Endémicas de Venezuela sin ubicación subnacional: lista de trabajo para buscar su protólogo.

Selección (misma regla que el filtro «Sin ubicación precisa» del explorador, store.js → DB.locatedIds):
especie endémica (flora.json, índice 23 = 0) sin ninguna evidencia de presencia en evidencia.json
salvo las que no ubican: «?» (catQ), «Sin desglose» (res), altitudes (catAlt, altRef) y potenciales.

Para cada especie da la publicación del nombre y, si lo hay, del basiónimo (WCVP local), y como
PISTAS (no evidencia) los datos del tipo que IPNI transcribe del protólogo y los ejemplares de
GBIF con país Venezuela. Las pistas sirven para encontrar el protólogo; la ubicación solo se
acepta leída en la obra, con página (data-curacion/protologos_ubicacion.csv).

El acceso de cada revista es una estimación (ACCESO): se confirma al buscar la obra.

Uso:
    python scripts/endemicas_sin_ubicacion.py            # usa la caché si existe
    python scripts/endemicas_sin_ubicacion.py --red      # consulta IPNI y GBIF y rehace la caché
"""
import argparse
import csv
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CACHE = RAIZ / "data-fuentes" / "protologos_cache"
SALIDA = RAIZ / "data-curacion" / "ubicacion_endemicas_pendientes.csv"
PILOTO = RAIZ / "data-curacion" / "protologos_ubicacion.csv"
# «pro» no cuenta aquí: la lista es la de trabajo (especies sin ubicación en las demás fuentes)
NO_UBICAN = {"catQ", "res", "catAlt", "altRef", "pot", "regp", "revp", "pro", "proQ"}
UA = {"User-Agent": "curl/8.5.0"}

# Estimación de acceso por publicación (prefijo de la referencia IPNI/WCVP).
# abierto = BHL / Internet Archive, revista de acceso abierto o Plazi; pago = suscripción;
# impreso = libro o revista sin edición en línea conocida. Lo demás: «por confirmar».
ACCESO = {
    "abierto": [
        "Phytologia", "PhytoKeys", "Anales Jard. Bot. Madrid", "Candollea", "Lankesteriana", "Pittieria",
        "Acta Bot. Mex.", "Revista Peru. Biol.", "Phytoneuron", "Proc. Biol. Soc. Washington",
        "Proc. Amer. Acad. Arts", "J. Bromeliad Soc.", "Selbyana", "Blumea", "PalmArbor",
        "Monogr. Syst. Bot. Missouri Bot. Gard.", "Linnaea", "Syst. Veg.", "Nov. Gen. Sp.", "J. Bot.",
        "Repert. Spec. Nov. Regni Veg.", "Orchid. Linden.", "Bot. Mag.", "Xenia Orchid.", "Gartenflora",
        "Gard. Chron.", "Abh. Königl. Akad. Wiss. Berlin", "Revis. Gen. Pl.", "Prodr.", "Pl. Columb.",
        "Lindenia", "Edwards's Bot. Reg.", "Loudon's Hort. Brit.", "Fl. Serres", "Trudy Imp.",
        "Syn. Aroid.", "Proc. Soc. Amer. Florists", "Mem. New York Bot. Gard.",
    ],
    "pago": [
        "Phytotaxa", "Harvard Pap. Bot.", "Syst. Bot.", "Kew Bull.", "Brittonia", "Bot. J. Linn. Soc.",
        "Syst. Bot. Monogr.", "Fl. Neotrop. Monogr.", "Orchid Rev.", "Orchid Digest", "Orchidee",
        "OrchideenJ.", "J. Orchideenfr.", "Schlechteriana", "Novon",
    ],
    "impreso": [
        "Orchids Venezuela", "Venez. Orchid. Ill.", "Fl. Venez.", "Ernstia", "Bol. Soc. Venez. Ci. Nat.",
        "Mem. Fund. La Salle", "Mem. Soc. Cienc. Nat. La Salle", "Orquideophilo", "Nuevo Cat. Fl. Vasc. Venezuela",
    ],
}
# Excepciones por año: volúmenes antiguos digitalizados en BHL / Internet Archive.
ABIERTO_HASTA = {"Novon": 2010, "Ann. Missouri Bot. Gard.": 2014, "J. Bot. Res. Inst. Texas": 2015,
                 "Acta Bot. Venez.": 9999, "Rodriguésia": 9999}


def acceso(ref, anio):
    for pub, hasta in ABIERTO_HASTA.items():
        if ref.startswith(pub):
            return "abierto" if anio and anio <= hasta else "pago" if pub in ("Novon", "Ann. Missouri Bot. Gard.", "J. Bot. Res. Inst. Texas") else "por confirmar"
    for clase, pubs in ACCESO.items():
        if any(ref.startswith(p) for p in pubs):
            return clase
    return "por confirmar"


def leer_json(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))


def seleccion():
    flora = json.load(open(RAIZ / "docs/data/flora.json", encoding="utf-8"))
    ev = json.load(open(RAIZ / "docs/explorador/data/evidencia.json", encoding="utf-8"))["species"]
    sel = {}
    for a in flora["species"]:
        if int(a[23] if a[23] is not None else 1) != 0:
            continue
        e = ev.get(str(a[0]), {})
        if any(k not in NO_UBICAN and v for k, v in e.items()):
            continue
        sel[a[19]] = a
    return flora["meta"]["flora_hash"], sel


def wcvp(sel):
    z = zipfile.ZipFile(RAIZ / "data-wcvp" / "wcvp (3).zip")
    acept, porid = {}, {}
    with z.open("wcvp_names.csv") as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8"), delimiter="|"):
            porid[r["plant_name_id"]] = r
            if r["powo_id"] in sel and r["taxon_status"] == "Accepted":
                acept[r["powo_id"]] = r
    return acept, porid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--red", action="store_true", help="consultar IPNI y GBIF (si no, solo caché)")
    args = ap.parse_args()
    fhash, sel = seleccion()
    acept, porid = wcvp(sel)
    CACHE.mkdir(parents=True, exist_ok=True)
    f_ipni, f_gbif = CACHE / "ipni.json", CACHE / "gbif_ve.json"
    ipni = json.load(open(f_ipni, encoding="utf-8")) if f_ipni.exists() else {}
    gbif = json.load(open(f_gbif, encoding="utf-8")) if f_gbif.exists() else {}
    hechos = set()
    if PILOTO.exists():
        hechos = {r["powo_id"] for r in csv.DictReader(open(PILOTO, encoding="utf-8"))}

    filas = []
    for pid, a in sorted(sel.items(), key=lambda x: x[1][3]):
        w = acept.get(pid, {})
        bas = porid.get(w.get("basionym_plant_name_id", ""), {})
        proto_ipni = bas.get("ipni_id") or w.get("ipni_id", "")
        if args.red and proto_ipni and proto_ipni not in ipni:
            try:
                ipni[proto_ipni] = leer_json("https://www.ipni.org/api/1/n/urn:lsid:ipni.org:names:" + proto_ipni)
            except Exception as ex:  # se anota y se sigue: la pista es opcional
                print("IPNI", proto_ipni, ex, file=sys.stderr)
            time.sleep(0.3)
        if args.red and a[3] not in gbif:
            q = urllib.parse.urlencode({"scientificName": a[3], "country": "VE", "limit": 300})
            try:
                d = leer_json("https://api.gbif.org/v1/occurrence/search?" + q)
                gbif[a[3]] = {"count": d["count"], "estados": sorted({o.get("stateProvince") for o in d["results"] if o.get("stateProvince")}),
                              "tipos": sum(1 for o in d["results"] if o.get("typeStatus"))}
            except Exception as ex:
                print("GBIF", a[3], ex, file=sys.stderr)
            time.sleep(0.2)
        v = ipni.get(proto_ipni, {})
        ref = (v.get("reference") or f"{w.get('place_of_publication', '')} {w.get('volume_and_page', '')}".strip()).strip()
        anio = v.get("publicationYear") or (int(m.group(1)) if (m := re.search(r"(\d{4})", w.get("first_published", ""))) else None)
        g = gbif.get(a[3], {})
        pista = "; ".join(x for x in [html_txt(v.get("distribution")), html_txt(v.get("locality")),
                                      (html_txt(v.get("collectorTeam")) + " " + (v.get("collectionNumber") or "")).strip()] if x)
        filas.append({
            "nombre_aceptado": a[3], "autor": a[25], "familia": w.get("family", ""), "powo_id": pid,
            "protologo": (bas.get("taxon_name", "") + " " + bas.get("taxon_authors", "")).strip() or a[3],
            "referencia": ref, "anio": anio or "", "acceso_estimado": acceso(ref, anio),
            "pista_ipni_tipo": pista, "gbif_ve_ejemplares": g.get("count", ""),
            "gbif_ve_estados_declarados": " | ".join(g.get("estados", [])), "gbif_ve_tipos": g.get("tipos", ""),
            "leida": "sí" if pid in hechos else "",
        })
    if args.red:
        json.dump(ipni, open(f_ipni, "w", encoding="utf-8"), ensure_ascii=False)
        json.dump(gbif, open(f_gbif, "w", encoding="utf-8"), ensure_ascii=False)
    with open(SALIDA, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    n = len(filas)
    hechas = sum(1 for f in filas if f["leida"])
    print(f"{n} endémicas sin ubicación (flora_hash {fhash}); con protólogo ya leído: {hechas}; -> {SALIDA.relative_to(RAIZ)}")
    for clase in ("abierto", "pago", "impreso", "por confirmar"):
        print(f"  {clase}: {sum(1 for f in filas if f['acceso_estimado'] == clase and not f['leida'])} pendientes")


def html_txt(s):
    return re.sub(r"\s+", " ", (s or "").replace("&amp;", "&")).strip()


if __name__ == "__main__":
    main()
