"""Lista para consultar en la biblioteca la Flora of the Venezuelan Guayana (vols. 2-9).

Especies que el portal sitúa en Amazonas, Bolívar o Delta Amacuro solo por
ejemplares de herbario (evidencia `hg` / `hp`), sin Catálogo, obra regional ni
protólogo que las cite en ninguno de los tres estados. Marca las de nivel 3 de
respaldo (registro de herbario sin corroborar).

El volumen se deduce del orden alfabético de familias de la obra. Se usa la
familia del género en el Nuevo Catálogo (2008), más próxima a la del libro que
la actual; si el género no figura allí, la del género de un sinónimo homotípico
(WCVP) y, en último caso, la familia actual (marcada con «*»).

Salida: data-curacion/consulta_flora_guayana.csv (con columnas para rellenar) y
consulta_flora_guayana.html (para imprimir). No lee ni cambia datos publicados.
"""
import csv
import glob
import html
import io
import json
import os
import zipfile
from collections import defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUR = os.path.join(BASE, "data-curacion")
ESTADOS = ("AM", "BO", "DA")
# Primera familia de cada volumen (títulos de la obra); helechos y gimnospermas, vol. 2
VOLUMENES = [
    (2, "ACANTHACEAE", "Pteridophytes, Spermatophytes: Acanthaceae-Araceae"),
    (3, "ARALIACEAE", "Araliaceae-Cactaceae"),
    (4, "CAESALPINIACEAE", "Caesalpiniaceae-Ericaceae"),
    (5, "ERIOCAULACEAE", "Eriocaulaceae-Lentibulariaceae"),
    (6, "LILIACEAE", "Liliaceae-Myrsinaceae"),
    (7, "MYRTACEAE", "Myrtaceae-Plumbaginaceae"),
    (8, "POACEAE", "Poaceae-Rubiaceae"),
    (9, "RUTACEAE", "Rutaceae-Zygophyllaceae"),
]
GRUPOS = {2: "Helechos y licófitos", 6: "Helechos y licófitos", 3: "Gimnospermas"}
MAX_NOMBRES = 4
# Año de cada volumen: una especie descrita después no puede estar en él
ANIO = {2: 1995, 3: 1997, 4: 1998, 5: 1999, 6: 2001, 7: 2003, 8: 2004, 9: 2005}


def cargar(ruta):
    with open(os.path.join(BASE, ruta), encoding="utf-8") as f:
        return json.load(f)


def homotipicos(powo_ids):
    """powo_id → nombres homotípicos de rango especie (WCVP)."""
    zips = glob.glob(os.path.join(BASE, "data-wcvp", "wcvp*.zip"))
    if not zips:
        raise FileNotFoundError("No está el zip de la WCVP en data-wcvp/")
    with zipfile.ZipFile(zips[0]) as z, z.open("wcvp_names.csv") as raw:
        filas = [
            (r["plant_name_id"], r["powo_id"], r["accepted_plant_name_id"], r["taxon_status"],
             r["homotypic_synonym"], r["taxon_name"])
            for r in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8"), delimiter="|",
                                    quoting=csv.QUOTE_NONE)
            if r["taxon_rank"] == "Species"
        ]
    acept = {f[0]: f[1] for f in filas if f[1] in powo_ids and f[3] == "Accepted"}
    sal = defaultdict(list)
    for pid, _, ac, estado, homo, nombre in filas:
        if ac in acept and pid != ac and estado == "Synonym" and homo == "T":
            if nombre not in sal[acept[ac]]:
                sal[acept[ac]].append(nombre)
    return sal


def volumen(familia, clado):
    if clado in GRUPOS:
        return 2
    return max(v for v, primera, _ in VOLUMENES if familia >= primera)


def main():
    flora = cargar("docs/data/flora.json")
    ev = cargar("docs/explorador/data/evidencia.json")
    rs = cargar("docs/explorador/data/respaldo.json")
    sellos = {flora["meta"]["flora_hash"], ev["meta"]["flora_hash"], rs["meta"]["flora_hash"]}
    if len(sellos) != 1:
        raise SystemExit("Los sellos flora_hash no coinciden: regenerar los datos")
    ev, rs, fams = ev["species"], rs["species"], flora["meta"]["familias"]
    with open(os.path.join(CUR, "catalogo_2008_generos.csv"), encoding="utf-8-sig") as f:
        gen = {r["genero"]: r["familia"]
               for r in csv.DictReader(l for l in f if not l.startswith("#"))}
    sin_fuente = defaultdict(list)
    for s in flora["synonyms"]:
        sin_fuente[s[1]].append(s[0])

    elegidas = []
    for s in flora["species"]:
        e = ev.get(str(s[0]), {})
        herb = (set(e.get("hg", [])) | set(e.get("hp", []))) & set(ESTADOS)
        bib = set(e.get("cat", [])) | set(e.get("pro", []))
        for obra in e.get("reg", []):
            bib |= set(obra[1])
        if herb and not bib & set(ESTADOS):
            elegidas.append((s, herb))
    wcvp = cargar("docs/explorador/data/wcvp.json")
    if wcvp["meta"]["flora_hash"] not in sellos:
        raise SystemExit("wcvp.json no lleva el mismo flora_hash")
    homo = homotipicos({s[19] for s, _ in elegidas})

    filas = []
    for s, herb in elegidas:
        otros = [n for n in homo.get(s[19], []) if n != s[3]]
        otros += [n for n in sin_fuente[s[0]] if n not in otros and n != s[3] and len(n.split()) == 2]
        fam, duda = gen.get(s[2]), ""
        if not fam:
            fam = next((gen[n.split()[0]] for n in otros if n.split()[0] in gen), None)
        if not fam:
            fam, duda = fams[s[1]], "*"
        # primero los nombres de géneros que aceptaba el Catálogo de 2008
        otros.sort(key=lambda n: n.split()[0] not in gen)
        r = rs.get(str(s[0]), {})
        vol = volumen(fam, s[17])
        anio = str(wcvp["taxa"].get(str(s[0]), {}).get("yr", ""))[:4]
        # sin nombre anterior (ni sinónimos ni autor entre paréntesis) y publicada después del volumen
        posterior = (anio.isdigit() and int(anio) > ANIO[vol] and not otros and "(" not in s[25])
        filas.append({
            "volumen": vol, "grupo": GRUPOS.get(s[17], "Angiospermas"),
            "familia": fam + duda, "nombre_aceptado": s[3], "autor": s[25],
            "otros_nombres": "; ".join(otros[:MAX_NOMBRES]),
            "estados_herbario": " ".join(x for x in ESTADOS if x in herb),
            "nivel_respaldo": r.get("n", 1),
            "descrita_despues_del_volumen": anio if posterior else "", "powo_id": s[19],
            "pagina": "", "estados_obra": "", "localidades": "", "altitud": "", "notas": "",
        })
    orden = {"Helechos y licófitos": 0, "Gimnospermas": 1, "Angiospermas": 2}
    filas.sort(key=lambda r: (r["volumen"], orden[r["grupo"]], r["familia"], r["nombre_aceptado"]))
    with open(os.path.join(CUR, "consulta_flora_guayana.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)

    nuevas = [r for r in filas if r["descrita_despues_del_volumen"]]
    todas, filas = filas, [r for r in filas if not r["descrita_despues_del_volumen"]]
    n3 = lambda l: sum(r["nivel_respaldo"] == 3 for r in l)
    p = ["""<!doctype html><html lang="es"><meta charset="utf-8"><title>Consulta: Flora of the Venezuelan Guayana</title>
<style>@page{size:A4;margin:12mm 11mm 14mm;@bottom-center{content:counter(page) " / " counter(pages);font:8pt Arial}}
body{font:8.2pt/1.25 Arial,sans-serif;color:#000;margin:0}h1{font-size:15pt;margin:0 0 4pt}
h2{font-size:12pt;margin:0 0 5pt;border-bottom:1.5pt solid #000;padding-bottom:2pt}
.vol{break-before:page}.cols{columns:2;column-gap:7mm;column-rule:.4pt solid #999}
h3{font-size:8.8pt;margin:6pt 0 2pt;background:#e4e4e4;padding:1pt 3pt;break-after:avoid}
.s{break-inside:avoid;padding:1.2pt 0 1.2pt 13pt;border-bottom:.3pt solid #bbb;position:relative}
.s:before{content:"";position:absolute;left:1pt;top:2.5pt;width:7pt;height:7pt;border:.7pt solid #000;box-sizing:border-box}
.n3 .n{font-weight:bold}.n3 .n:after{content:" \\25CF";font-style:normal}.e{float:right;font-size:7.4pt;margin-left:4pt}
.o{font-size:7.2pt;color:#333}table{border-collapse:collapse;margin:6pt 0}td,th{border:.4pt solid #888;padding:2pt 7pt;text-align:right}
td:first-child,th:first-child{text-align:left}p,li{font-size:9.5pt;margin:3pt 0}</style>
<h1>Flora of the Venezuelan Guayana: especies por buscar</h1>"""]
    p.append(f"<p>{len(filas)} especies que el portal sitúa en Amazonas (AM), Bolívar (BO) o Delta Amacuro (DA) "
             f"solo por ejemplares de herbario, sin obra que las cite allí. En <b>negrita y con ●</b>, las "
             f"{n3(filas)} de nivel 3 (herbario sin corroborar): son las prioritarias.</p>"
             "<table><tr><th>Volumen</th><th>Especies</th><th>Nivel 3 ●</th></tr>")
    por_vol = {v: [r for r in filas if r["volumen"] == v] for v, _, _ in VOLUMENES}
    for v, _, titulo in VOLUMENES:
        p.append(f"<tr><td>{v}. {titulo}</td><td>{len(por_vol[v])}</td><td>{n3(por_vol[v])}</td></tr>")
    p.append(f"<tr><th>Total</th><th>{len(filas)}</th><th>{n3(filas)}</th></tr></table>"
             "<p><b>Cómo usarla</b></p><ul>"
             "<li>Busca primero el nombre aceptado y luego los de la línea «=», que son nombres más antiguos: "
             "el libro puede usar cualquiera de ellos.</li>"
             "<li>La familia es la del Nuevo Catálogo (2008); el libro puede usar otra. Si una especie no aparece, "
             "consulta el índice del volumen. Un asterisco (*) indica que solo se conoce la familia actual.</li>"
             "<li>Leguminosas: Caesalpiniaceae (vol. 4), Fabaceae (vol. 5) y Mimosaceae (vol. 6).</li>"
             "<li>Los estados a la derecha son los del herbario, no los del libro.</li>"
             "<li>Si está: marca la casilla y fotografía la entrada completa con su número de página. "
             "Si no está, o el libro dice que el nombre está mal aplicado, anótalo también: es igual de útil.</li>"
             "<li>Fotografía la portada de cada volumen.</li>"
             f"<li>Aparte, en la última página, hay {len(nuevas)} especies más, descritas después de publicarse su "
             "volumen: no las busques.</li></ul>")
    for v, _, titulo in VOLUMENES:
        p.append(f'<section class="vol"><h2>Volumen {v}. {titulo} · {len(por_vol[v])} especies, '
                 f'{n3(por_vol[v])} ●</h2><div class="cols">')
        ant = None
        for r in por_vol[v]:
            clave = (r["grupo"], r["familia"])
            if clave != ant:
                pre = "" if r["grupo"] == "Angiospermas" else r["grupo"] + " · "
                p.append(f"<h3>{pre}{r['familia'].capitalize()}</h3>")
                ant = clave
            esc = html.escape
            o = f'<div class="o">= <i>{esc(r["otros_nombres"])}</i></div>' if r["otros_nombres"] else ""
            c = " n3" if r["nivel_respaldo"] == 3 else ""
            p.append(f'<div class="s{c}"><span class="e">{r["estados_herbario"]}</span>'
                     f'<i class="n">{esc(r["nombre_aceptado"])}</i> {esc(r["autor"])}{o}</div>')
        p.append("</div></section>")
    p.append(f'<section class="vol"><h2>No buscar: {len(nuevas)} especies descritas después de su volumen</h2>'
             '<p>Sus ejemplares pueden figurar en el libro con el nombre de otra especie.</p><div class="cols">')
    p += [f'<div class="o"><i>{html.escape(r["nombre_aceptado"])}</i> {html.escape(r["autor"])} '
          f'({r["descrita_despues_del_volumen"]}; vol. {r["volumen"]}, {ANIO[r["volumen"]]})</div>' for r in nuevas]
    p.append("</div></section>")
    with open(os.path.join(CUR, "consulta_flora_guayana.html"), "w", encoding="utf-8") as f:
        f.write("\n".join(p))
    print(len(todas), n3(todas), "| no buscar", len(nuevas), n3(nuevas), "| buscar", len(filas), n3(filas), {v: (len(x), n3(x)) for v, x in por_vol.items()})
    print("solo familia actual:", [(r["nombre_aceptado"], r["familia"]) for r in filas if r["familia"].endswith("*")])


if __name__ == "__main__":
    main()
