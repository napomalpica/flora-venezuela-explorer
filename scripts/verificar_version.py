# =============================================================================
# verificar_version.py
# -----------------------------------------------------------------------------
# Comprueba las tablas de scripts/exportar_version.mjs contra los datos de la web, sin usar
# el código que las genera: totales, distribución par a par, claves entre tablas, páginas
# publicadas y ausencia de coordenadas, rutas locales y valores rotos. Sale con código 1 si algo falla.
#
# Uso:  python scripts/verificar_version.py 1.0
# =============================================================================
import csv
import hashlib
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
D = RAIZ / "publicacion" / f"version_{sys.argv[1] if len(sys.argv) > 1 else '1.0'}"
csv.field_size_limit(10**9)
fallos = 0


def prueba(nombre, ok, detalle=""):
    global fallos
    fallos += not ok
    print(f"  {'OK   ' if ok else 'FALLA'} {nombre}{f': {detalle}' if detalle != '' else ''}")


def leer(ruta):
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        filas = list(csv.reader(f))
    return filas[0], filas[1:]


def tabla(n):
    cab, filas = leer(next(D.glob(f"{n:02d}_*.csv")))
    return [dict(zip(cab, f)) for f in filas]


J = lambda r: json.loads((RAIZ / "docs" / r).read_text(encoding="utf-8"))
flora, resp, ev = J("data/flora.json"), J("explorador/data/respaldo.json"), J("explorador/data/evidencia.json")
fichas, obras, pro = J("data/fichas_detalle.json"), J("explorador/data/obras.json"), J("explorador/data/protologos.json")
powo = {str(s[0]): s[19] for s in flora["species"]}
T = {n: tabla(n) for n in range(14)}

# V1 · Especies y totales
esp = {r["powo_id"]: r for r in T[1]}
prueba("V1 especies = flora.json, sin repetir", len(T[1]) == len(esp) == len(flora["species"]) and set(esp) == set(powo.values()), len(esp))
prueba("V1 especies que cuentan", sum(r["cuenta_en_el_total"] == "si" for r in T[1]) == resp["meta"]["especies_contadas"], resp["meta"]["especies_contadas"])
prueba("V1 niveles de respaldo", all(sum(r["nivel_respaldo"] == n for r in T[1]) == c for n, c in resp["meta"]["conteos"].items()))
malas = [s[3] for s in flora["species"] for r in [esp[s[19]]] if (r["nombre_aceptado"], r["autor"], r["libro_rojo_2020"], r["uicn"], r["estatus"],
         r["altitud_min_m"], r["altitud_max_m"]) != (s[3], s[25] or "", s[7] or "NE", s[9] or "NE", flora["meta"]["bio_statuses"][s[23]],
         "" if s[13] is None else str(s[13]), "" if s[14] is None else str(s[14]))]
prueba("V1 nombre, autor, categorías, estatus y altitud", not malas, malas[:3] or "")
prueba("V1 sinónimos", len(T[2]) == len(flora["synonyms"]), len(T[2]))

# V2 · Distribución par a par contra evidencia.json
esperado = set()
for i, e in ev["species"].items():
    for k, v in e.items():
        if k in ("catAlt", "altRef", "regcO"):
            continue
        for x in v:
            for st in (x[1] if k == "reg" else [x]):
                esperado.add((powo[i], st, k))
hay = {(r["powo_id"], r["estado_sigla"], r["evidencia"]) for r in T[3]}
prueba("V2 especie-estado-fuente = evidencia.json", hay == esperado, f"{len(hay)} (faltan {len(esperado - hay)}, sobran {len(hay - esperado)})")
filas = Counter(tuple(r.values()) for r in T[3])
prueba("V2 sin filas repetidas", max(filas.values()) == 1, len(filas))
n_gps = sum(int(r["n_registros"]) for r in T[3] if r["n_registros"])
prueba("V2 registros con coordenadas", n_gps == sum(sum(e[k].values()) for e in ev["species"].values() for k in ("gg", "gp") if k in e), n_gps)
pres, cult = {}, {}
for r in T[3]:
    (pres if r["tipo"] == "presencia" and r["obra_situa_en_el_estado"] != "no" else cult if r["tipo"] == "cultivada" else {}).setdefault(r["powo_id"], set()).add(r["estado_sigla"])
prueba("V2 tipos esperados", {r["evidencia"]: r["tipo"] for r in T[3] if r["tipo"] != "presencia"} ==
       {"catQ": "dudosa", "proQ": "dudosa", "hgc": "cultivada", "hpc": "cultivada", "proC": "cultivada", "regc": "cultivada", "res": "auditoria"})
prueba("V2 estados resumidos en la tabla 1", all(set(r["estados_presencia"].split()) == pres.get(p, set()) and
       set(r["estados_solo_cultivada"].split()) == cult.get(p, set()) - pres.get(p, set()) for p, r in esp.items()))

posibles = {}
for r in T[3]:
    if r["obra_situa_en_el_estado"] == "no" and r["estado_sigla"] not in pres.get(r["powo_id"], set()):
        posibles.setdefault(r["powo_id"], set()).add(r["estado_sigla"])
prueba("V2 estados posibles, aparte de la presencia", all(set(r["estados_posibles"].split()) == posibles.get(p, set()) for p, r in esp.items()), f"{len(posibles)} especies")

# V3 · Citas de obras y publicaciones
prueba("V3 citas de obras regionales", len(T[4]) == sum(len(s.get("regionales") or []) for s in fichas["species"].values()), len(T[4]))
prueba("V3 citas de protólogos y revisiones", len(T[5]) == sum(map(len, pro["species"].values())), len(T[5]))
refs = {r["id_referencia"] for r in T[11]}
prueba("V3 obras regionales en la bibliografía", sum(r["tipo"] == "Obra regional" for r in T[11]) == obras["total_obras"], obras["total_obras"])
prueba("V3 toda referencia existe y es única", len(refs) == len(T[11]) and all(r["id_referencia"] in refs for n in (4, 5, 6) for r in T[n])
       and all(r["id_referencia"] in refs for r in T[3] if r["id_referencia"]))
prueba("V3 toda referencia tiene cita", all(r["cita_corta"] and r["cita_completa"] for r in T[11]))
prueba("V3 toda especie citada existe, con su nombre", all(esp.get(r["powo_id"], {}).get("nombre_aceptado") == r["nombre_aceptado"] for n in (2, 3, 4, 5, 7, 8, 9, 10) for r in T[n]))
lug = {(r["id_referencia"], r["lugar"]) for r in T[6]}
prueba("V3 todo lugar existe", all((r["id_referencia"], x) in lug for r in T[4] for x in r["lugares"].split()))
prueba("V3 siglas y fuentes en sus tablas", {r["estado_sigla"] for r in T[3]} <= {r["estado_sigla"] for r in T[12]} and {r["evidencia"] for r in T[3]} == {r["evidencia"] for r in T[13]})

# V4 · Igual que las páginas publicadas de las especies
nombres = {r["estado_sigla"]: r["estado"] for r in T[12]}
dif, n = [], 0
por_url = {}
for r in T[1]:
    por_url[r["powo_id"]] = r
for f in (RAIZ / "docs" / "plantas" / "especie").glob("*.html"):
    t = f.read_text(encoding="utf-8")
    m, e = re.search(r"#/taxon/powo:([^\"]+)", t), re.search(r"<dt>Estados con registro</dt><dd>(.*?)</dd>", t)
    r = por_url[m[1]]
    quiere = {nombres[s] for s in r["estados_presencia"].split()}
    texto = html.unescape(e[1])
    n += 1
    if (quiere and set(texto.split(", ")) != quiere) or (not quiere and not texto.startswith("Ninguna fuente")):
        dif.append(r["nombre_aceptado"])
prueba("V4 estados = páginas publicadas", n > 4000 and not dif, f"{n} especies {dif[:3] or ''}")

# V5 · Nada que no deba publicarse, y archivos enteros
raros, coord, locales = [], [], []
for f in sorted(D.rglob("*")):
    if f.suffix not in (".csv", ".md", ".txt"):
        continue
    t = f.read_text(encoding="utf-8-sig")
    if re.search(r"\b(undefined|NaN|\[object)|\{[a-z]+_[a-z_]+\}|�", t):
        raros.append(f.name)
    if re.search(r"[A-Z]:[\\/](?!/)|data-fuentes/|@(gmail|hotmail|ucv)", t):
        locales.append(f.name)
    if f.suffix == ".csv" and f.parent == D:
        cab, fs = leer(f)
        if any(len(x) != len(cab) for x in fs):
            raros.append(f"{f.name} (columnas)")
        if {c.lower() for c in cab} & {"lat", "lon", "latitud", "longitud", "decimallatitude"}:
            coord.append(f.name)
prueba("V5 sin valores rotos", not raros, raros or "")
prueba("V5 sin coordenadas de ejemplares", not coord, coord or "")
prueba("V5 sin rutas locales ni correos", not locales, locales or "")
cols = {(r["archivo"], r["columna"]) for r in T[0]}
prueba("V5 toda columna está en el diccionario", all((f.name, c) in cols for f in D.glob("*.csv") if not f.name.startswith("00_") for c in leer(f)[0]))

# V6 · Tablas que se abren sin preparar nada y textos sin restos internos
mal_cab, internos, espacios = [], [], []
for f in sorted(D.rglob("*.csv")):
    cab, fs = leer(f)
    if cab[0].startswith("#") or len(set(cab)) != len(cab) or any(x and len(x) != len(cab) for x in fs):
        mal_cab.append(f.name)
    if f.parent == D and not f.name.startswith("00_"):
        internos += [f.name for x in fs for v in x if re.search(r"puede anularla|dudas\.csv|Claude|Antigravity|[Dd]ecisión del autor", v)][:1]
        espacios += [f.name for x in fs for v in x if v != v.strip() or "  " in v][:1]
    origen = RAIZ / "data-curacion" / f.name
    if f.parent.name == "correcciones":
        crudo = [x for x in csv.reader(origen.read_text(encoding="utf-8-sig").splitlines(keepends=True))]
        while crudo[0] and crudo[0][0].startswith("#"):
            crudo.pop(0)
        if [x for x in crudo if x] != [x for x in [cab, *fs] if x]:
            mal_cab.append(f"{f.name} (distinta de la original)")
prueba("V6 cabeceras y columnas", not mal_cab, mal_cab or "")
prueba("V6 sin notas internas", not internos, internos or "")
prueba("V6 sin espacios sobrantes", not espacios, espacios or "")
prueba("V6 enlace a la UICN en toda especie evaluada", all((r["uicn"] != "NE") == r["uicn_enlace"].startswith("https://www.iucnredlist.org/species/") for r in T[1]))
sumas = [x.split("  ", 1) for x in (D / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()]
prueba("V5 sumas SHA-256", all(hashlib.sha256((D / r).read_bytes()).hexdigest() == h for h, r in sumas), len(sumas))
print("Todo correcto." if not fallos else f"{fallos} pruebas fallan.")
sys.exit(bool(fallos))
