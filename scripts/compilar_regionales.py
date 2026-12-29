import csv
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_web_data as bwd
import altitud_obras
from autores import equivalentes_catalogo

ALTITUD_CURADA = altitud_obras.cargar()   # data-curacion/altitud_obras.csv
import auditar_obras_regionales
import grafias_obras_regionales
import grupos_plantas
import lugares_obras
REVISION_OBRAS = auditar_obras_regionales.cargar_decisiones()   # data-curacion/revision_obras_regionales.csv

ROOT = Path(__file__).resolve().parent.parent
REG_DIR = ROOT / "data-fuentes" / "regionales"
CSV_DIR = REG_DIR / "csv"
CATALOGO_CSV = REG_DIR / "catalogo_obras.csv"
FLORA_JSON = ROOT / "docs" / "data" / "flora.json"
ZONAS_GEOJSON = ROOT / "docs" / "data" / "zonas_regionales.geojson"
# Listas compiladas de las obras regionales: paso intermedio del pipeline, fuera de docs/ (la web
# no las usa y no se publican; decisión del autor, 2026-12-12).
OUT_DIR = ROOT / "data-fuentes" / "regionales" / "compilado"
OUT_INDEX = OUT_DIR / "regionales_index.json"


# Fila de una planta que la obra da como cultivada (marca que escriben lista_desde_transcripcion.py y
# extraer_listas_regionales.py en la nota). Decisión del autor (2026-12-13): documenta el cultivo en el
# estado, no la presencia silvestre; va aparte (evidencia «regc» de evidencia.json), no da altitud ni
# cuenta en los estados de la especie en la obra (como hgc y proC).
MARCA_CULTIVADA = re.compile(r"\bcultivada según la obra\b", re.I)


def es_fila_cultivada(nota: str) -> bool:
    return bool(MARCA_CULTIVADA.search(nota or ""))


def norm_states(raw_val):
    if not raw_val:
        return []
    txt = str(raw_val).upper()
    txt = re.sub(r"\b(DC|VA|LG)\b", "DF", txt)
    return bwd.clean_states_list(txt)


def parse_int_or_none(v):
    if v is None or str(v).strip() == "":
        return None
    try:
        return int(float(str(v).strip()))
    except ValueError:
        return None


REUBICADOS = []   # (id_obra, nombre impreso, especie de la WCVP, especie del binomio)
HOMONIMOS = []   # (obra, nombre impreso, especie elegida por el autor, especie sin el autor)
# Autores que la obra imprime por error (decisión del autor, con fuentes): data-curacion/autores_impresos_erratas.csv
ERRATAS_AUTOR_CSV = ROOT / "data-curacion" / "autores_impresos_erratas.csv"

# Autor del Nuevo Catálogo para los nombres que una obra imprime sin autor (decisión del autor, 2026-12-15)
AUTORES_CATALOGO_CSV = ROOT / "data-curacion" / "catalogo_2008_autores.csv"


def cargar_erratas_autor() -> dict:
    if not ERRATAS_AUTOR_CSV.exists():
        return {}
    with open(ERRATAS_AUTOR_CSV, encoding="utf-8-sig", newline="") as f:
        return {(r["id_obra"].strip(), r["nombre_impreso"].strip()): r for r in csv.DictReader(f)
                if r.get("autor_correcto", "").strip()}
_INFRA = {"var", "subsp", "ssp", "f", "forma", "subvar"}


def cargar_autores_catalogo() -> dict:
    """{binomio: autor} del Nuevo Catálogo, si el libro imprime uno solo para ese nombre."""
    aut = {}
    with open(AUTORES_CATALOGO_CSV, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(l for l in f if not l.startswith("#")):
            if len(r["nombre"].split()) == 2 and r["autor"].strip():
                aut.setdefault(r["nombre"].strip().lower(), set()).add(r["autor"].strip())
    equiv = equivalentes_catalogo()
    return {n: equiv.get((n, a), a) for n, (a, *otros) in ((n, list(v)) for n, v in aut.items()) if not otros}


def autor_impreso(raw: str, binom: str) -> str:
    """Autor que la obra imprime tras el nombre de la especie («Najas microcarpa K. Schum.!» →
    «K. Schum.»), sin la cita de la publicación (corta en la primera coma o « in »). Vacío si la fila
    no trae autor o si nombra un infraespecífico (su autor no es el de la especie)."""
    pal = raw.replace("×", " ").split()
    gen, ep = binom.split()[:2] if " " in binom else (binom, "")
    i = next((k for k in range(len(pal) - 1) if pal[k].strip("(),.;:!*").lower() == gen.lower()
              and pal[k + 1].strip("(),.;:!*").lower() == ep.lower()), None)
    if i is None:
        return ""
    resto = pal[i + 2:]
    if any(w.rstrip(".").lower() in _INFRA for w in resto):
        return ""      # con variedad o subespecie, el autor impreso es el del infraespecífico, no el de la especie
    a = " ".join(resto)
    a = re.split(r",| in | —|\s[!*]|;", " " + a, maxsplit=1)[0].strip().rstrip("!*").strip()
    return a if a[:1].isupper() or a.startswith("(") else ""


def nombre_infraespecifico(raw: str, binom: str) -> str:
    """Variedad o subespecie que imprime la obra, como la escribe la WCVP («Lindsaea lancea var. remota»), sin
    autores; vacío si no es un infraespecífico o si es el autónimo (var. lancea es la propia especie)."""
    partes = binom.split()
    m = re.search(r"\s(subsp|ssp|var)\.?\s+([a-zë][a-zë\-]+)", raw)
    if len(partes) < 2 or not m or m.group(2) == partes[1]:
        return ""
    return f"{partes[0]} {partes[1]} {'subsp.' if m.group(1) != 'var' else 'var.'} {m.group(2)}"


def main():
    if not FLORA_JSON.exists():
        raise FileNotFoundError(f"No se encontró {FLORA_JSON}")
    if not CATALOGO_CSV.exists():
        raise FileNotFoundError(f"No se encontró {CATALOGO_CSV}")

    # 1. Leer catálogo base (solo lectura) para detectar especies nuevas y estados nuevos
    with open(FLORA_JSON, "r", encoding="utf-8") as f:
        flora = json.load(f)
    meta = flora["meta"]
    base_by_powo = {}
    base_by_name = {}
    for arr in flora["species"]:
        sp_info = {
            "id": arr[0],
            "name": arr[3],
            "powo_id": arr[19] or "",
            "states": set(arr[15] or []),
            "alt_min": arr[13],
            "alt_max": arr[14],
        }
        if sp_info["powo_id"]:
            base_by_powo[sp_info["powo_id"]] = sp_info
        base_by_name[sp_info["name"].lower()] = sp_info

    # 2. Polígonos existentes en zonas_regionales.geojson
    zonas_ids = set()
    if ZONAS_GEOJSON.exists():
        with open(ZONAS_GEOJSON, "r", encoding="utf-8") as f:
            gj = json.load(f)
        for ft in gj.get("features", []):
            oid = (ft.get("properties") or {}).get("id_obra")
            if oid:
                zonas_ids.add(oid)

    # 3. Leer catálogo maestro y recolectar nombres de todas las obras activas con CSV
    with open(CATALOGO_CSV, "r", encoding="utf-8") as f:
        obras = list(csv.DictReader(f))

    activas = []
    nombres_obj = set()
    generos_obj = set()

    for o in obras:
        if (o.get("activo") or "SI").strip().upper() != "SI":
            continue
        csv_path = CSV_DIR / o["archivo_csv"]
        if not csv_path.exists():
            print(f"  [OMITIDA - sin CSV] {o['id_obra']}")
            continue
        with open(csv_path, "r", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        if not rows:
            print(f"  [OMITIDA - CSV vacío] {o['id_obra']}")
            continue
        for r in rows:
            bn = bwd.extraer_binomio_limpio(r.get("nombre_original", ""))
            if bn:
                nombres_obj.add(bn.lower())
                inf = nombre_infraespecifico(r.get("nombre_original", ""), bn)
                if inf:
                    nombres_obj.add(inf.lower())
                if " " in bn:
                    generos_obj.add(bn.split()[0].lower())
        activas.append((o, rows))

    if not activas:
        raise SystemExit("No hay CSVs regionales activos con datos para compilar.")

    overrides = bwd.cargar_overrides_manuales()
    nombres_obj.update(v.lower() for v in overrides.values())

    ruta_wcvp = next((p for p in bwd.CANDIDATOS_WCVP if os.path.exists(p)), None)
    if not ruta_wcvp:
        raise FileNotFoundError("No se encontró wcvp.zip / wcvp (3).zip")

    GRAFIAS = grafias_obras_regionales.cargar_usables()
    ERRATAS_AUTOR = cargar_erratas_autor()
    LUGARES_ESPECIE = lugares_obras.por_especie()   # data-curacion/lugares_por_especie.csv
    LUGARES = lugares_obras.cargar()   # obras que nombran las especies de varios lugares
    AUTORES_CATALOGO = cargar_autores_catalogo()
    erratas_usadas = set()
    lugares_usados = set()
    nombres_obj.update(g["nombre_powo"].lower() for g in GRAFIAS.values())
    generos_obj.update(g["nombre_powo"].split()[0].lower() for g in GRAFIAS.values())
    backbone = bwd.WCVPBackbone(ruta_wcvp)
    backbone.cargar(nombres_obj, generos_obj, set())

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    index_items = []

    for o, rows in activas:
        id_obra = o["id_obra"]
        default_states = norm_states(o.get("estados", ""))
        default_amin = parse_int_or_none(o.get("alt_min"))
        default_amax = parse_int_or_none(o.get("alt_max"))
        # Rango que extraer_pdf_regional.py copiaba a toda fila sin altitud propia: una fila con
        # exactamente este rango es esa copia, no un dato de la especie (decisión del autor, 2026-12-03)
        rango_copiado = (o.get("alt_min", "").strip(), o.get("alt_max", "").strip())
        if ALTITUD_CURADA.get(id_obra, {}).get("filas_propias"):   # verificadas en la obra
            rango_copiado = ("", "")
        n_alt_copiada = 0
        # Lista del extractor genérico sin revisar contra el PDF: sus altitudes por fila no se usan
        # (data-curacion/revision_obras_regionales.csv, altitud_filas)
        sin_altitud_filas = REVISION_OBRAS.get(id_obra, {}).get("altitud_filas_efectiva") == "descartar"
        alt_fuente = "catalogo_obras"
        alt_cita = alt_pagina = ""
        # Rango curado (data-curacion/altitud_obras.csv) para obras cuyo artículo no da altitud
        if id_obra in ALTITUD_CURADA:
            default_amin, default_amax = ALTITUD_CURADA[id_obra]["alt_min"], ALTITUD_CURADA[id_obra]["alt_max"]
            alt_fuente = ALTITUD_CURADA[id_obra]["fuente"]
            alt_cita, alt_pagina = ALTITUD_CURADA[id_obra].get("cita", ""), ALTITUD_CURADA[id_obra].get("pagina", "")

        agrupadas = {}
        unmatched = []
        grafias, homonimos = set(), set()   # nombres, no filas: una obra con lugares repite el nombre en cada lugar
        n_cultivadas = 0   # filas «cultivada según la obra»

        for r in rows:
            raw_name = (r.get("nombre_original") or "").strip()
            binom = bwd.extraer_binomio_limpio(raw_name)
            if not binom:
                continue

            # «-»: la obra da el estado de cada especie y esta no tiene ninguno (p. ej. *Flora de los
            # Llanos*, especie sembrada o cuyos estados van en sus variedades): sin estado
            if (r.get("estados") or "").strip() == "-":
                ests = []
            else:
                ests = norm_states(r.get("estados", "")) or default_states
            # Lugares de la especie leídos aparte (data-curacion/lugares_por_especie.csv): el estado es el de esos
            # lugares, no todos los de la obra
            de_especie = LUGARES_ESPECIE.get((id_obra, raw_name), [])
            if de_especie and ests:
                lugares_usados.add((id_obra, raw_name))
                ests = sorted({x for lu in de_especie for x in LUGARES[id_obra][lu]["estados"]})
            # Altitud por especie: solo la que trae la fila de la obra. El rango de la obra
            # (área de estudio) NO se copia a sus especies (decisión del autor, 2026-12-03):
            # un checklist sin altitudes (p. ej. Funk et al. 2007) no da altitud a ninguna especie.
            amin = parse_int_or_none(r.get("alt_min"))
            amax = parse_int_or_none(r.get("alt_max"))
            fila_rango = ((r.get("alt_min") or "").strip(), (r.get("alt_max") or "").strip())
            if (amin is not None or amax is not None) and (
                    sin_altitud_filas or (any(rango_copiado) and fila_rango == rango_copiado)):
                amin = amax = None
                n_alt_copiada += 1
            if amin is not None and amax is not None and amin > amax:
                amin, amax = amax, amin
            nota = (r.get("notas") or "").strip()

            # Grafía de la obra que no está en la WCVP y que se une a un nombre POWO a <= 2 letras de
            # la misma familia impresa (data-curacion/grafias_obras_regionales.csv; regla de CLAUDE.md)
            graf = GRAFIAS.get((id_obra, " ".join(grafias_obras_regionales.binomio_impreso(binom))))
            if graf:
                resto = [x for x in binom.split() if x not in ("cf.", "aff.", "x", "×")][2:]
                res = backbone.resolver(" ".join([graf["nombre_powo"]] + resto), "", overrides=overrides,
                                        allow_fuzzy=False)
                if graf["estado"] == "asumida" and (graf.get("decision") or "").strip() != "aceptar":
                    nota_graf = (f"Grafía de la obra: «{raw_name}» ({graf['familia_obra']}); se une a "
                                 f"«{graf['nombre_powo']}» de la WCVP, a {graf['letras']} letra(s) de diferencia "
                                 f"y de la misma familia")
                else:   # decisión del autor: su nota dice qué se comprobó (la familia leída sola no vale)
                    nota_graf = (f"Grafía de la obra: «{raw_name}»; se une a «{graf['nombre_powo']}» de la WCVP "
                                 f"por decisión del autor. {(graf.get('nota') or '').strip()}").strip()
                nota = f"{nota}. {nota_graf}" if nota else nota_graf
                grafias.add(raw_name)
            else:
                # Regla 8 (homónimos): el autor que imprime la obra decide el registro de la WCVP
                # cuando el nombre lleva a varias especies aceptadas (p. ej. «Najas microcarpa K. Schum.»,
                # ilegítimo → N. affinis, frente al sinónimo de N. major).
                autor = autor_impreso(raw_name, binom)
                errata = ERRATAS_AUTOR.get((id_obra, raw_name.strip()))
                if errata:
                    erratas_usadas.add((id_obra, raw_name.strip()))
                    nota_err = (f"Autor impreso corregido: la obra imprime «{raw_name.strip()}»; se usa el autor "
                                f"«{errata['autor_correcto']}». {errata['motivo']} ({errata['fuentes']})")
                    nota = f"{nota}. {nota_err}" if nota else nota_err
                    autor = errata["autor_correcto"].strip()
                # La obra no imprime el autor: si el nombre es ambiguo, decide el que imprime el Catálogo
                del_catalogo = not autor and AUTORES_CATALOGO.get(binom.lower(), "")
                autor = autor or del_catalogo or ""
                res = backbone.resolver(binom, "", overrides=overrides, allow_fuzzy=True, autor=autor)
                d = res.get("desempate")
                if res["matched"] and d:
                    impreso = (f"la obra imprime «{binom}» sin autor; se usa el del Nuevo Catálogo de la Flora Vascular de Venezuela (Hokche et al. 2008), "
                               f"«{autor}»" if del_catalogo else f"la obra imprime «{binom} {autor}»")
                    nota_hom = (f"Homónimo: {impreso}, que en la WCVP es "
                                f"{'el nombre aceptado' if d['estatus_wcvp_elegido'] == 'Accepted' else 'un nombre'} "
                                f"de {d['autor_wcvp_elegido']} ({d['estatus_wcvp_elegido']}); sin el autor se habría "
                                f"unido a «{d['especie_sin_desempate']}»")
                    nota = f"{nota}. {nota_hom}" if nota else nota_hom
                    homonimos.add(raw_name)
                    HOMONIMOS.append((id_obra, raw_name, res["acc"]["name"], d["especie_sin_desempate"],
                                      "Catálogo 2008" if del_catalogo else "obra"))
                # Variedad o subespecie que la WCVP, por su nombre exacto, lleva a otra especie aceptada: se une a
                # esa especie (POWO manda; la misma regla que el Catálogo, calcular_reubicados_escaneo)
                inf = nombre_infraespecifico(raw_name, binom)
                res_i = backbone.resolver(inf, "", overrides=overrides, allow_fuzzy=False) if inf else {"matched": False}
                if res_i["matched"] and res_i["acc"] and not (res["matched"] and res["acc_id"] == res_i["acc_id"]):
                    nota_inf = (f"La obra la trata como «{inf}»; la WCVP la lleva a «{res_i['acc']['name']}»"
                                + (f", no a «{res['acc']['name']}»" if res["matched"] and res["acc"] else ""))
                    nota = f"{nota}. {nota_inf}" if nota else nota_inf
                    REUBICADOS.append((id_obra, inf, res_i["acc"]["name"], res["acc"]["name"] if res["matched"] and res["acc"] else ""))
                    res = res_i
            if not res["matched"] or not res["acc"]:
                unmatched.append({
                    "nombre_original": raw_name,
                    "estados": ests,
                    "alt_min": amin,
                    "alt_max": amax,
                    "notas": nota,
                    "motivo": res["wcvp_status"],
                })
                continue

            acc_id = res["acc_id"]
            acc = res["acc"]
            if acc_id not in agrupadas:
                agrupadas[acc_id] = {
                    "acc_id": acc_id,
                    "name": acc["name"],
                    "family": acc["family"],
                    "genus": acc["genus"],
                    "powo_id": acc["powo_id"],
                    "habit": bwd.classify_functional_habit(acc.get("lifeform", ""), acc["family"]),
                    "clado_id": grupos_plantas.grupo_id(acc["family"], 0),
                    "end_powo": 1 if acc_id in backbone.ven_endemic_ids else 0,
                    "bio_status": (
                        0 if acc_id in backbone.ven_endemic_ids
                        else (1 if acc_id in backbone.ven_native_ids
                              else (2 if acc_id in backbone.ven_introduced_ids else 1))
                    ),
                    "orig_names": [],
                    "states": set(),
                    "states_cult": set(),
                    "silvestre": False,
                    "lugares": [],
                    "alts": [],
                    "notas": [],
                }
            e = agrupadas[acc_id]
            if raw_name and raw_name not in e["orig_names"]:
                e["orig_names"].append(raw_name)
            if es_fila_cultivada(nota):
                e["states_cult"].update(ests)
                n_cultivadas += 1
            else:
                e["silvestre"] = True
                e["states"].update(ests)
                if amin is not None or amax is not None:
                    e["alts"].append((amin, amax))
            lugares_fila = [x for x in [(r.get("lugares") or "").strip()] if x] or de_especie
            # Una obra con un único lugar en lugares_obras.csv: ese lugar es toda su área y vale para cada fila
            # (p. ej. el municipio de un estudio que no imprime coordenadas; decisión del autor, 2026-12-20)
            if not lugares_fila and len(LUGARES.get(id_obra, {})) == 1:
                lugares_fila = [next(iter(LUGARES[id_obra]))]
            for lugar in lugares_fila:   # obra con lugares (scripts/lugares_obras.py)
                if lugar not in LUGARES.get(id_obra, {}):
                    raise SystemExit(f"{id_obra}: el lugar «{lugar}» no está en lugares_obras.csv")
                if lugar not in e["lugares"]:
                    e["lugares"].append(lugar)
            if nota and nota not in e["notas"]:
                e["notas"].append(nota)

        species_list = []
        n_en_base = 0
        n_nuevas = 0
        n_aportan_est = 0
        all_obra_states = set(default_states)

        for e in sorted(agrupadas.values(), key=lambda x: (x["family"], x["name"])):
            ests_sorted = sorted(e["states"])
            all_obra_states.update(ests_sorted)
            amn, amx = bwd.conjugar_rango_altitud(e["alts"])

            base_sp = base_by_powo.get(e["powo_id"]) or base_by_name.get(e["name"].lower())
            if base_sp:
                n_en_base += 1
                nuevos_est = [s for s in ests_sorted if s not in base_sp["states"]]
                if nuevos_est:
                    n_aportan_est += 1
                base_id = base_sp["id"]
            else:
                n_nuevas += 1
                nuevos_est = ests_sorted
                base_id = None

            species_list.append({
                "name": e["name"],
                "family": e["family"],
                "genus": e["genus"],
                "powoId": e["powo_id"],
                "habit": e["habit"],
                "cladoId": e["clado_id"],
                "endPowo": e["end_powo"],
                "bioStatus": e["bio_status"],
                "origNames": e["orig_names"],
                "states": ests_sorted,
                "altMin": amn,
                "altMax": amx,
                "notas": " · ".join(e["notas"]),
                "baseId": base_id,
                "nuevosEstados": nuevos_est,
            })
            if e["lugares"]:
                species_list[-1]["lugares"] = e["lugares"]
            if not e["silvestre"]:
                species_list[-1]["cultivada"] = True
            cult = sorted(e["states_cult"] - e["states"])
            if cult:
                species_list[-1]["statesCult"] = cult

        obra_meta = {
            "id_obra": id_obra,
            "titulo": o["titulo"],
            "autores": o["autores"],
            "anio": o["anio"],
            "categoria": o["categoria"],
            "estados": sorted(all_obra_states),
            "area_geografica": o["area_geografica"],
            "alt_min": default_amin,
            "alt_max": default_amax,
            "alt_fuente": alt_fuente,
            **({"alt_cita": alt_cita, "alt_pagina": alt_pagina} if alt_cita else {}),
            # La obra da los estados y la altitud de cada especie en todo el país, no solo en su área de estudio
            # («estados» son entonces los de sus especies; «estados_estudio», los de la región que estudia).
            **({"distribucion_pais": True, "estados_estudio": sorted((o.get("estados") or "").split())}
               if (o.get("distribucion_pais") or "").strip() == "SI" else {}),
            "especies_reportadas": parse_int_or_none(o.get("especies_reportadas")),
            "cita_completa": o["cita_completa"],
            "url": o.get("url", ""),
            "tiene_poligono": id_obra in zonas_ids,
            "n_especies_powo": len(species_list),
            "n_en_base": n_en_base,
            "n_nuevas_para_portal": n_nuevas,
            "n_aportan_estados": n_aportan_est,
            "n_sin_match": len({u["nombre_original"] for u in unmatched}),
            "n_grafias_unidas": len(grafias),
            "n_filas_cultivadas": n_cultivadas,
        }

        with open(OUT_DIR / f"{id_obra}.json", "w", encoding="utf-8") as f:
            json.dump(
                {"meta": obra_meta, "species": species_list, "unmatched": unmatched},
                f,
                ensure_ascii=False,
                separators=(",", ":"),
            )

        index_items.append(obra_meta)
        print(
            f"  [OK] {id_obra:36s}: {len(species_list):4d} spp. POWO "
            f"(+{n_nuevas:2d} nuevas | {n_aportan_est:3d} aportan estado | {len(unmatched):2d} sin match"
            + (f" | {len(grafias)} grafías unidas" if grafias else "")
            + (f" | {n_cultivadas} filas cultivadas" if n_cultivadas else "")
            + (f" | {len(homonimos)} homónimos por autor" if homonimos else "")
            + ((f" | {n_alt_copiada} altitudes por fila descartadas: "
                + ("extractor genérico sin revisar" if sin_altitud_filas else "= rango de la obra")) if n_alt_copiada else "") + ")"
        )

    index_items.sort(key=lambda x: (x["categoria"], -int(x["anio"] or 0), x["titulo"]))
    with open(OUT_INDEX, "w", encoding="utf-8") as f:
        json.dump(
            {"total_obras": len(index_items), "obras": index_items},
            f,
            ensure_ascii=False,
            indent=2,
        )
    sin_lugar = {k for k in LUGARES_ESPECIE if k[0] in {o["id_obra"] for o, _ in activas}} - lugares_usados
    if sin_lugar:
        raise SystemExit(f"lugares_por_especie.csv: filas que no corresponden a ningún nombre de la obra: {sorted(sin_lugar)[:10]}")
    sin_usar = set(ERRATAS_AUTOR) - erratas_usadas
    if sin_usar:
        raise SystemExit(f"autores_impresos_erratas.csv: filas que no corresponden a ningún nombre de las obras: {sorted(sin_usar)}")
    ruta_hom = ROOT / "data-curacion" / "homonimos_obras_regionales.csv"
    with open(ruta_hom, "w", encoding="utf-8", newline="") as fh:
        fh.write("# Homónimos de la WCVP en las obras regionales resueltos con el autor que imprime la obra "
                 "(regla 8 de build_web_data.py). Generado por scripts/compilar_regionales.py.\n")
        w = csv.writer(fh)
        w.writerow(["id_obra", "nombre_impreso", "especie_con_autor", "especie_sin_autor", "autor_de"])
        w.writerows(sorted(set(HOMONIMOS)))   # una obra con lugares repite el nombre en cada lugar
    if HOMONIMOS:
        print(f"\nHomónimos resueltos con el autor que imprime la obra (regla 8): {len(HOMONIMOS)}")
        for o, n, con, sin, _ in HOMONIMOS:
            print(f"    {o}: «{n}» -> {con} (sin el autor: {sin or 'sin unir'})")
    ruta_inf = ROOT / "data-curacion" / "infraespecificos_obras_regionales.csv"
    with open(ruta_inf, "w", encoding="utf-8", newline="") as fh:
        fh.write("# Variedades y subespecies de las obras regionales que la WCVP, por su nombre exacto, lleva a una "
                 "especie aceptada distinta de la de su binomio (POWO manda). Generado por scripts/compilar_regionales.py.\n")
        w = csv.writer(fh)
        w.writerow(["id_obra", "nombre_impreso", "especie_wcvp", "especie_del_binomio"])
        w.writerows(sorted(set(REUBICADOS)))
    print(f"Variedades o subespecies que la WCVP lleva a otra especie: {len(set(REUBICADOS))}")
    print(f"\nÍndice regional generado: {OUT_INDEX} ({len(index_items)} obras compiladas)")


if __name__ == "__main__":
    main()