# -*- coding: utf-8 -*-
"""
listas_paises_vecinos.py
========================
Listas nacionales de flora de los países vecinos, usadas SOLO como cita de apoyo en la nota de
endemismo (scripts/notas_endemismo.py): cuando una obra venezolana da una especie como endémica y
POWO/WCVP la registra fuera del país, la nota dice además si la lista nacional de Colombia o de
Brasil la registra como nativa, y dónde.

Lo que NO hacen estas listas (POWO manda; CLAUDE.md, regla taxonómica y «Endemismo: POWO manda»):
  - no cambian el endemismo, el estatus ni la distribución de ninguna especie;
  - no son evidencia de presencia en Venezuela (un registro en Colombia no dice nada de Venezuela);
  - no añaden especies.

Fuentes (datos en data-fuentes/adicionales/, Darwin Core Archive; la cita sale del eml.xml):
  CO  Bernal, Gradstein & Celis (eds.), Catálogo de Plantas y Líquenes de Colombia (copia de
      ChecklistBank, dataset 21341). Nativa = establishmentMeans con «Nativa» o «Endémica».
  BR  Flora e Funga do Brasil, Lista Oficial (IPT del JBRJ). Nativa = establishmentMeans «Nativa».

Cruce (POWO manda): el binomio de un taxón ACEPTADO en la lista nacional se une a una especie de
flora.json solo si es (1) su nombre aceptado o (2) un sinónimo WCVP que lleva a esa única especie.
Si el nombre lleva a varias especies, no se une. Si la lista y la WCVP dan autores sin ningún
apellido en común (autores.py → «autor_distinto»), es un posible homónimo y no se une (queda en la
auditoría). Un taxón infraespecífico aceptado cuenta para su especie.

Auditoría: data-curacion/endemismo_paises_vecinos.csv (una fila por especie y país, usada o no).
"""
from __future__ import annotations

import csv
import io
import os
import re
import zipfile
from collections import defaultdict
from datetime import date

import autores

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ADIC = os.path.join(BASE_DIR, "data-fuentes", "adicionales")
CUR = os.path.join(BASE_DIR, "data-curacion")
AUDIT_CSV = os.path.join(CUR, "endemismo_paises_vecinos.csv")
ESTADOS_BR = os.path.join(CUR, "estados_brasil.csv")

# Única declaración de las fuentes. «unidad» = nombre de la división administrativa en la nota.
FUENTES = {
    "CO": {"pais": "Colombia", "unidad": ("departamento", "departamentos"),
           "zip": os.path.join(ADIC, "Catalogo_Plantas_Liquenes_Colombia_2023_checklistbank_21341.zip")},
    "BR": {"pais": "Brasil", "unidad": ("estado", "estados"),
           "zip": os.path.join(ADIC, "Flora_Funga_Brasil_lista_oficial_dwca.zip")},
}
MAX_AREAS = 6
I_ID, I_NAME, I_POWO, I_AUTOR = 0, 3, 19, 25
S_NAME, S_ID, S_AUTOR = 0, 1, 5

csv.field_size_limit(2**31 - 1)


def _k(t):
    return re.sub(r"\s+", " ", str(t or "")).strip().lower()


def _filas(z, nombre):
    with z.open(nombre) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)


def _lista(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " y " + xs[-1]


# ---------------------------------------------------------------- cita (del eml.xml, nunca a mano)
def _eml(z):
    return z.read("eml.xml").decode("utf-8")


def _tag(eml, tag):
    m = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", eml, re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


def leer_cita(code, z):
    """{anio, version, doi, fecha}: año, versión y DOI de la cita del eml.xml; fecha = descarga del zip.
    Si falta el año o el DOI, se detiene (como la UICN): una cita incompleta no se publica."""
    eml = _eml(z)
    cita = _tag(eml, "citation")
    fecha = date.fromtimestamp(os.path.getmtime(FUENTES[code]["zip"])).isoformat()
    if code == "CO":
        anio = (re.search(r"\.\s(\d{4})\.", cita) or [None, ""])[1]
        version = (re.search(r"\bv(\d+(?:\.\d+)*)\b", cita) or [None, ""])[1]
        doi = next((d for d in re.findall(r"<alternateIdentifier>(10\.[^<]+)</alternateIdentifier>", eml)), "")
    else:   # BR: lista de actualización continua: la versión es la fecha de publicación del recurso
        pub = _tag(eml, "pubDate")
        anio, version = pub[:4], pub
        doi = (re.search(r"doi:(10\.\S+)", cita) or [None, ""])[1].rstrip(".")
    if not (anio and doi):
        raise SystemExit(f"listas_paises_vecinos: la cita del eml.xml de {code} no trae año o DOI: {cita!r}")
    return {"anio": anio, "version": version, "doi": doi, "fecha": fecha}


def corta(code, meta_cita):
    """Forma en el texto, igual que config.js → REFS (paisCO / paisBR) con sus huecos rellenos."""
    return {"CO": "Bernal et al.", "BR": "Flora e Funga do Brasil"}[code] + f" {meta_cita['anio']}"


# ---------------------------------------------------------------- lectura de cada lista
def _nativos_co(z, objetivo):
    """binomio -> lista de (nombre impreso, autor, rango, áreas, estatus, endémica del país) de los
    taxones aceptados nativos."""
    tax = {}
    for r in _filas(z, "taxon.txt"):
        if r["kingdom"] != "Plantae" or r["taxonomicStatus"] != "Aceptado":
            continue
        if r["taxonRank"] not in ("Especie", "Variedad", "Subespecie", "Forma"):
            continue
        b = _k(f"{r['genus']} {r['specificEpithet']}")
        if b in objetivo:
            tax[r["id"]] = (b, r["scientificName"], r["scientificNameAuthorship"] if r["taxonRank"] == "Especie" else "",
                            r["taxonRank"])
    out = defaultdict(list)
    for r in _filas(z, "distribution.txt"):
        t = tax.get(r["id"])
        em = r["establishmentMeans"]
        if not t or not ("Nativa" in em or "Endémica" in em):
            continue
        areas = [a.strip() for a in r["locality"].split(",") if a.strip() and a.strip() != "Desconocido"]
        out[t[0]].append((t[1], t[2], t[3], areas, em, "Endémica" in em))
    return out


def _nativos_br(z, objetivo):
    with open(ESTADOS_BR, encoding="utf-8", newline="") as f:
        uf = {r["sigla"]: r["nombre"] for r in csv.DictReader(l for l in f if not l.startswith("#"))}
    tax = {}
    for r in _filas(z, "taxon.txt"):
        if r["kingdom"] != "Plantae" or r["taxonomicStatus"] != "NOME_ACEITO":
            continue
        if r["taxonRank"] not in ("ESPECIE", "VARIEDADE", "SUB_ESPECIE", "FORMA"):
            continue
        b = _k(f"{r['genus']} {r['specificEpithet']}")
        if b in objetivo:
            nombre = " ".join(filter(None, [r["genus"], r["specificEpithet"], r["infraspecificEpithet"]]))
            tax[r["id"]] = (b, nombre, r["scientificNameAuthorship"] if r["taxonRank"] == "ESPECIE" else "", r["taxonRank"])
    por, endem = defaultdict(list), set()
    for r in _filas(z, "distribution.txt"):
        if r["id"] in tax and r["establishmentMeans"] == "Nativa":
            por[r["id"]].append(r["locationID"])
            if re.search(r'"endemism"\s*:\s*"Endemica"', r.get("occurrenceRemarks") or ""):
                endem.add(r["id"])
    out = defaultdict(list)
    for tid, locs in por.items():
        areas = []
        for loc in sorted(set(filter(None, locs))):
            sig = loc.removeprefix("BR-")
            if sig not in uf:
                raise SystemExit(f"listas_paises_vecinos: sigla de Brasil sin nombre: {loc} (añadir a {ESTADOS_BR})")
            areas.append(uf[sig])
        b, nombre, autor, rango = tax[tid]
        out[b].append((nombre, autor, rango, areas, "Nativa", tid in endem))
    return out


LECTORES = {"CO": _nativos_co, "BR": _nativos_br}


# ---------------------------------------------------------------- cruce con flora.json
def cruzar(payload, ids):
    """Para las especies `ids` de flora.json: ({id: {code: registro}}, {code: cita}, filas de auditoría).
    registro = {nombre, como (nombre de la lista si no es el aceptado), areas, autor_clase}."""
    esp = {a[I_ID]: a for a in payload["species"] if a[I_ID] in ids}
    acc = defaultdict(set)
    for a in payload["species"]:
        acc[_k(a[I_NAME])].add(a[I_ID])
    syn = defaultdict(set)
    syn_autor = {}
    for s in payload.get("synonyms") or []:
        syn[_k(s[S_NAME])].add(s[S_ID])
        syn_autor[(_k(s[S_NAME]), s[S_ID])] = s[S_AUTOR] if len(s) > S_AUTOR else ""
    # nombres que pueden llevar a las especies buscadas: su nombre aceptado y sus sinónimos
    objetivo = {_k(a[I_NAME]) for a in esp.values()}
    objetivo |= {k for k, v in syn.items() if v & ids}

    res, citas, audit = defaultdict(dict), {}, []
    for code, fu in FUENTES.items():
        if not os.path.exists(fu["zip"]):
            print(f"  listas_paises_vecinos: falta {os.path.relpath(fu['zip'], BASE_DIR)}; se omite {fu['pais']}")
            continue
        with zipfile.ZipFile(fu["zip"]) as z:
            citas[code] = leer_cita(code, z)
            nativos = LECTORES[code](z, objetivo)
        for b, regs in nativos.items():
            # ¿a qué especie lleva el binomio? nombre aceptado primero; si no, sinónimo único
            if b in acc:
                destinos, via = acc[b], "nombre_aceptado"
            else:
                destinos, via = syn.get(b, set()), "sinonimo_wcvp"
            if len(destinos) != 1:
                continue
            sid = next(iter(destinos))
            if sid not in esp:
                continue
            a = esp[sid]
            autor_wcvp = a[I_AUTOR] if via == "nombre_aceptado" else syn_autor.get((b, sid), "")
            autor_lista = next((r[1] for r in regs if r[1]), "")
            clase = autores.comparar(autor_lista, autor_wcvp) if (autor_lista and autor_wcvp) else "sin_autor"
            usado = clase != "autor_distinto"
            areas = sorted({x for r in regs for x in r[3]})
            nombre_lista = next((r[0] for r in regs if r[2] in ("Especie", "ESPECIE")), regs[0][0])
            audit.append({
                "powo_id": a[I_POWO], "nombre_aceptado": a[I_NAME], "pais": fu["pais"],
                "nombre_en_lista": nombre_lista, "autor_en_lista": autor_lista, "autor_wcvp": autor_wcvp,
                "cruce": via, "autor_clase": clase, "usado": "si" if usado else "no",
                "estatus_en_lista": " / ".join(sorted({r[4] for r in regs})),
                "endemica_del_pais": "si" if any(r[5] for r in regs) else "no", "areas": "; ".join(areas),
            })
            if usado:
                prev = res[sid].get(code)
                if prev:   # aceptado y sinónimo a la vez: se juntan las áreas
                    prev["areas"] = sorted(set(prev["areas"]) | set(areas))
                    prev["endemica"] = prev["endemica"] or any(r[5] for r in regs)
                else:
                    res[sid][code] = {"como": "" if via == "nombre_aceptado" else _cap(b), "areas": areas,
                                      "endemica": any(r[5] for r in regs)}
    audit.sort(key=lambda r: (r["nombre_aceptado"], r["pais"]))
    return res, citas, audit


def _cap(b):
    return b[:1].upper() + b[1:]


def nativas_en_vecinos(payload, ids):
    """Especies de `ids` que la lista nacional de un país vecino registra como nativas en la parte vecina
    de Venezuela: Colombia entera (TDWG CLM) y, de Brasil, solo los estados de la región TDWG Brasil
    Norte (BZN), igual que territorio.PAISES_VECINOS para la WCVP. Mismo cruce que la nota de endemismo
    (nombre aceptado o sinónimo WCVP único; se descarta un autor distinto).
    Devuelve ({id: {code: [áreas vecinas]}}, {code: cita}); [] = nativa sin departamento indicado."""
    from territorio import PAISES_VECINOS
    with open(ESTADOS_BR, encoding="utf-8", newline="") as f:
        tdwg_br = {r["nombre"]: r["tdwg"] for r in csv.DictReader(l for l in f if not l.startswith("#"))}
    res, citas, _ = cruzar(payload, set(ids))
    out = {}
    for sid, regs in res.items():
        v = {}
        if "CO" in regs and "CLM" in PAISES_VECINOS:
            v["CO"] = regs["CO"]["areas"]
        if "BR" in regs:
            norte = [a for a in regs["BR"]["areas"] if tdwg_br.get(a) in PAISES_VECINOS]
            if norte:
                v["BR"] = norte
        if v:
            out[sid] = v
    return out, citas


def frase(regs, citas):
    """«Las listas nacionales de los países vecinos también la registran como nativa: Colombia
    (Bernal et al. 2020: Antioquia y Cauca) y Brasil (Flora e Funga do Brasil 2026: Amazonas).»
    Sin «|»: la nota entera la reconoce y la sustituye notas_endemismo.NOTAS_VIEJAS."""
    partes = []
    for code in FUENTES:
        r = regs.get(code)
        if not r:
            continue
        uno, varios = FUENTES[code]["unidad"]
        ar = r["areas"]
        if not ar:
            donde = f"sin {uno} indicado"
        elif len(ar) > MAX_AREAS:
            donde = f"{', '.join(ar[:MAX_AREAS])} y {len(ar) - MAX_AREAS} {varios} más"
        else:
            donde = _lista(ar)
        como = f", como «{r['como']}»" if r["como"] else ""
        endem = f", que la da como endémica de {FUENTES[code]['pais']}" if r["endemica"] else ""
        partes.append(f"{FUENTES[code]['pais']} ({corta(code, citas[code])}{como}{endem}: {donde})")
    if not partes:
        return ""
    if len(partes) > 1:
        return f"Las listas nacionales de dos países vecinos también la registran como nativa: {_lista(partes)}."
    return f"La lista nacional de un país vecino también la registra como nativa: {partes[0]}."


def escribir_auditoria(audit, path=AUDIT_CSV):
    campos = ["powo_id", "nombre_aceptado", "pais", "nombre_en_lista", "autor_en_lista", "autor_wcvp",
              "cruce", "autor_clase", "usado", "estatus_en_lista", "endemica_del_pais", "areas"]
    try:
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=campos)
            w.writeheader()
            w.writerows(audit)
    except PermissionError:
        print(f"  AVISO: {os.path.relpath(path, BASE_DIR)} está abierto (¿Excel?); no se reescribe la auditoría")
