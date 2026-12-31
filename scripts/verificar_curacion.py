# -*- coding: utf-8 -*-
"""
verificar_curacion.py
=====================
Comprobaciones de la curación manual que no necesitan data-fuentes/, data-wcvp/ ni data-iucn/
(datos de terceros que no están en el repositorio). Las ejecuta la integración continua
(.github/workflows/verificar.yml) en cada cambio, junto con:
  - node scripts/verificar_analisis_areas.mjs   (analizador de áreas y sello flora_hash)
  - la regeneración de formaciones_alt.json y catalogo_nombres.json, que debe dar los mismos archivos.

No define reglas propias de los datos: reutiliza los lectores del pipeline, que son la única
definición de cada regla (altitud_obras.cargar, build_explorador_data.load_protologos).

  C1  Estructura de todos los CSV de data-curacion/: cada fila con tantas columnas como la cabecera
      (csv.DictReader descarta en silencio las columnas de más y deja vacías las que faltan).
  C2  altitud_obras.csv: reglas de altitud_obras.cargar() (fuente válida, cita y página, mín ≤ máx).
  C3  protologos_ubicacion.csv: validación de load_protologos() (siglas de estado de estados.geojson,
      altitud completa y no invertida) y coherencia con lo publicado: protologos.json (sin la fecha
      de generación) y las claves pro/proQ de evidencia.json. Si difieren, falta regenerar:
      python scripts/build_explorador_data.py --pasos evidencia
      Las filas que no cruzan (powo_id + nombre aceptado) se listan como aviso, no como error,
      igual que en el pipeline.
  C4  Citas en el estilo botánico del proyecto (scripts/citas.py, revisar): REFS de config.js,
      citas_obras.csv (y que obras.json lleve esas citas) y citas_protologos.csv; cada cita de
      protologos_ubicacion.csv debe estar en citas_protologos.csv (scripts/citas_protologos.py).
      El estilo se comprueba aquí; que los datos sean ciertos se comprobó contra la obra y queda
      escrito en la columna de verificación de cada tabla.
  C5  conflictos_estado_gbif.csv y conflictos_estado_pteridoportal.csv: decisiones del autor válidas
      según el lector de calidad_gbif.py (coordenada, estado_declarado, excluir o vacía) y estados
      declarados con sigla de estados.geojson; altitud_fuera_de_nicho_{gbif,pteridoportal}.csv (mantener
      o vacía) y localidades_fuera_de_venezuela.csv (patrones válidos, con lugar, país y fuente).
  C6  Nombres cuestionados por la bibliografía (scripts/nombres_cuestionados.py): frases de control del
      Catálogo clasificadas como se espera, año en cada cita de revisión que cuestiona un nombre,
      catalogo_2008_nombres_cuestionados.csv coherente (clase válida, powo_id si aplica) y respaldo.json
      coherente con la regla cronológica (nivel 4 ⇔ afirmación sin obra posterior).
  C7  Altitudes publicadas (auditorías E1 y D1, 2026-12-12): ninguna por encima del techo de Venezuela
      (territorio.TECHO_ALTITUD_M) en flora.json ni en fichas_detalle.json, y toda especie con altitud en
      la cabecera de su ficha tiene al menos una fuente de altitud visible en la ficha (Catálogo, respaldo,
      GBIF declarada o estimada con el modelo de elevación, PteridoPortal, obras regionales, protólogos o
      ficha del Libro Rojo).
  C8  Lectura única de GBIF (auditoría E2): todo script que abre data-fuentes/gbif_venezuela.zip lo lee
      con scripts/leer_gbif.py (TSV sin comillas), nunca con un csv.DictReader propio.
  C9  Claves de evidencia que no son presencia por estado: la lista de Python
      (auditar_respaldo_especies.CLAVES_NO_PRESENCIA_ESTADO) = las de config.js marcadas como dudosas,
      de auditoría o cultivadas (auditoría B4): la web y el respaldo cuentan lo mismo.
  C17 ejemplares_etiqueta.csv (scripts/ejemplares_etiqueta.py): validación de su lectura y coherencia con lo
      publicado (ejemplares_etiqueta.json y la clave «het» de evidencia.json).
  C18 grupos_familias.csv (scripts/grupos_plantas.py): grupo de cada familia según APG IV y PPG I, y el de
      cada especie de flora.json.
  C19 nombres_posteriores_wcvp.csv (scripts/nombres_posteriores.py): especies publicadas después de la copia
      de la WCVP; nunca se atribuyen a ella.
  C31 distribucion_powo_posterior.csv (scripts/powo_posterior.py): especies que POWO ya registra en Venezuela y
      la copia de la WCVP no; nivel 1 de respaldo, con la fecha de la consulta.
  C21 descripciones de GBIF: ninguna obra excluida, cada hábitat en español, y enlaces a GBIF por clave; sin
      caracteres ilegibles en los textos publicados.
  C22 rasgos_fvg.csv (scripts/rasgos_fvg.py): solo el vocabulario propio en español, nunca frases de la obra;
      lugares existentes, alturas posibles y todo lo publicado sale del CSV.
  C23 nombres comunes (scripts/extraer_nombres_comunes.py): todo nombre publicado tiene obra y página, o el
      ejemplar de su etiqueta, y sale de su CSV; el índice del buscador los contiene todos.
  C20 endemicas_en_duda.csv (scripts/endemismo_en_duda.py): filas válidas y publicadas, solo en especies que
      siguen siendo endémicas en flora.json (la nota no cambia el estatus).
  C24 Áreas de estudio (scripts/asignar_poligonos_regionales.py): toda área publicada tiene su registro con
      prueba (ubicacion_obras.csv, lugares_obras.csv o MAPEO_MANUAL), uno solo, y lugares_por_especie.csv solo
      usa lugares y nombres que existen en la obra.
  C25 Formaciones de cada especie: solo de la bibliografía, nunca del mapa; ninguna cita marcada como no
      constituyente (formaciones_citas_no_constituyentes.csv) se publica.
  C16 Bloques de las fichas (scripts/fichas_bloques.py): copia exacta de sus archivos de origen.

Uso: python scripts/verificar_curacion.py      (sale con código 1 si alguna comprobación falla)
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
CUR = ROOT / "data-curacion"
EXP = ROOT / "docs" / "explorador" / "data"

fallos: list[str] = []


def check(ok: bool, msg: str) -> None:
    print(f"  {'OK  ' if ok else 'FALLA'} {msg}")
    if not ok:
        fallos.append(msg)


def _lineas_comentario(p: Path) -> list[int]:
    with p.open("r", encoding="utf-8-sig", newline="") as f:
        return [i for i, line in enumerate(f, 1) if line.startswith("#")]


def _linea_real(n: int, comentarios: list[int]) -> int:
    """Línea del archivo de la n-ésima línea sin comentarios (los comentarios van al principio)."""
    for c in comentarios:
        if c <= n:
            n += 1
    return n


def c1_estructura() -> None:
    print("\n== C1 Estructura de los CSV de data-curacion/")
    archivos = sorted(CUR.rglob("*.csv"))
    for p in archivos:
        rel = p.relative_to(ROOT).as_posix()
        with p.open("r", encoding="utf-8-sig", newline="") as f:
            lector = csv.reader(line for line in f if not line.startswith("#"))
            filas = [(lector.line_num, r) for r in lector]   # line_num: líneas sin comentarios
        if not filas:
            check(False, f"{rel}: sin cabecera")
            continue
        cab = filas[0][1]
        dup = sorted({c for c in cab if cab.count(c) > 1})
        com = _lineas_comentario(p)
        malas = [_linea_real(n, com) for n, r in filas[1:] if r and len(r) != len(cab)]
        if dup:
            check(False, f"{rel}: columnas repetidas en la cabecera {dup}")
        if malas:
            check(False, f"{rel}: {len(malas)} filas con un número de columnas distinto de la cabecera "
                         f"({len(cab)}); líneas del archivo: {malas[:5]}")
    if not fallos:
        check(True, f"{len(archivos)} archivos revisados, todas las filas con el número de columnas de su cabecera")


def c2_altitud_obras() -> None:
    print("\n== C2 altitud_obras.csv (reglas de scripts/altitud_obras.py)")
    import altitud_obras
    try:
        n = len(altitud_obras.cargar())
        check(True, f"{n} obras con altitud curada válidas")
    except ValueError as e:
        check(False, str(e))


def _sin_fecha(obj: dict) -> dict:
    obj = dict(obj)
    obj["meta"] = {k: v for k, v in obj.get("meta", {}).items() if k != "generado"}
    return obj


def c3_protologos() -> None:
    print("\n== C3 protologos_ubicacion.csv (validación de build_explorador_data.load_protologos)")
    import build_explorador_data as bed

    flora = json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))
    estados_geo = json.loads((EXP / "estados.geojson").read_text(encoding="utf-8"))
    validos = {ft["properties"]["id"] for ft in estados_geo["features"]}

    avisos: list[str] = []
    bed.log = lambda m: avisos.append(m) if "AVISO" in m else None
    escritos: dict[str, dict] = {}
    def capturar(obj, p):   # mismo sello que dump_json, sin escribir en docs/
        if p.name in bed.CON_IDS_DE_ESPECIE:
            bed.sellar(obj)
        escritos[p.name] = json.loads(json.dumps(obj, ensure_ascii=False))
    bed.dump_json = capturar
    try:
        firmes, dudosos, cultivados = bed.load_protologos(flora, validos)
    except SystemExit as e:
        check(False, str(e))
        return
    nuevo = escritos["protologos.json"]
    for a in avisos:
        print(f"  AVISO{a.split('AVISO', 1)[1]}")

    publicado = json.loads((EXP / "protologos.json").read_text(encoding="utf-8"))
    check(_sin_fecha(nuevo) == _sin_fecha(publicado),
          f"protologos.json = lo que genera el CSV ({nuevo['meta']['especies']} especies, "
          f"{nuevo['meta']['obras']} obras); si falla: build_explorador_data.py --pasos evidencia")

    ev = json.loads((EXP / "evidencia.json").read_text(encoding="utf-8"))["species"]
    for clave, esperado in (("pro", firmes), ("proQ", dudosos), ("proC", cultivados)):
        exp = {str(k): set(v) for k, v in esperado.items() if v}
        got = {k: set(v[clave]) for k, v in ev.items() if v.get(clave)}
        difieren = sorted(set(exp) ^ set(got) | {k for k in set(exp) & set(got) if exp[k] != got[k]})
        check(not difieren, f"evidencia.json «{clave}»: {len(got)} especies = CSV ({len(exp)})"
                            + (f"; difieren ids {difieren[:10]}" if difieren else ""))


def _refs_config() -> dict[str, str]:
    """{clave: cita completa} de REFS en docs/explorador/js/config.js."""
    import re
    t = (ROOT / "docs" / "explorador" / "js" / "config.js").read_text(encoding="utf-8")
    bloque = t.split("export const REFS = {", 1)[1].split("\n};", 1)[0]
    return dict(re.findall(r'\n  (\w+): \{\n(?:    (?!completa).*\n)*?    completa: "([^\n]*)",\n', bloque + "\n"))


def c4_citas() -> None:
    print("\n== C4 Citas (estilo de scripts/citas.py)")
    import citas
    import citas_protologos

    tabla = citas.abreviaturas()
    def revisar(origen: str, cita: str) -> int:
        problemas = citas.revisar(cita, tabla)
        for p in problemas:
            check(False, f"{origen}: {p} · «{cita[:90]}»")
        return len(problemas)

    # Huecos que config.js → rellenarCita llena con flora.json → meta al cargar la web
    # (la integración continua no tiene datos): se revisa el estilo con un valor de la
    # forma que tendrá. Un hueco no declarado aquí es un fallo.
    import re
    ejemplo_huecos = {
        "{iucn_anio}": "2026",
        "{iucn_lista_version}": "2026-1",
        "{iucn_doi}": "10.15468/0qnb58",
        "{iucn_fecha}": "28 de julio de 2026",
        # listas de los países vecinos (meta.listas_vecinas; scripts/listas_paises_vecinos.py)
        "{co_anio}": "2020", "{co_version}": "1.1", "{co_doi}": "10.15472/7avdhn",
        "{co_fecha}": "8 de diciembre de 2026",
        "{br_anio}": "2026", "{br_version}": "1 de diciembre de 2026", "{br_doi}": "10.15468/1mtkaw",
        "{br_fecha}": "8 de diciembre de 2026",
        # GRIIS Venezuela (meta.griis; scripts/griis_venezuela.py)
        "{griis_anio}": "2022", "{griis_version}": "1.2",
        "{griis_url}": "https://cloud.gbif.org/griis/resource?r=griis-venezuela&v=1.2",
        "{griis_fecha}": "8 de diciembre de 2026",
    }
    def rellenar(cita: str) -> str:
        for hueco, valor in ejemplo_huecos.items():
            cita = cita.replace(hueco, valor)
        return cita

    refs = _refs_config()
    sueltos = {k: h for k, c in refs.items() if (h := re.findall(r"\{\w+\}", rellenar(c)))}
    check(not sueltos, "config.js: todos los huecos de REFS están declarados"
                       + (f"; sin declarar: {sueltos}" if sueltos else ""))
    n = sum(revisar(f"config.js REFS.{k}", rellenar(c)) for k, c in refs.items())
    check(n == 0 and len(refs) > 10, f"config.js: {len(refs)} referencias de REFS en estilo botánico")

    with (CUR / "citas_obras.csv").open("r", encoding="utf-8-sig", newline="") as f:
        obras_csv = {r["id_obra"]: r for r in csv.DictReader(f)}
    n = sum(revisar(f"citas_obras.csv {k}", r["cita_completa"]) for k, r in obras_csv.items())
    check(n == 0, f"citas_obras.csv: {len(obras_csv)} obras en estilo botánico")
    # La cita del texto tiene que llevar a una sola referencia de la lista
    mal = [k for k, r in obras_csv.items() if r["cita_corta"].strip() != citas.corta(r["cita_completa"].strip())]
    check(not mal, "citas_obras.csv: cita_corta = la que corresponde a la referencia completa (citas.corta)"
                   + (f"; difieren {mal[:6]}" if mal else ""))
    cortas_refs = dict(re.findall(r'\n  (\w+): \{\n(?:    (?!corta).*\n)*?    corta: "([^\n]*)",\n',
                                  (ROOT / "docs/explorador/js/config.js").read_text(encoding="utf-8").replace("\r\n", "\n")))
    siglas = {"iucn", "arbolesEndemicos", "srtm", "igvsbMunicipios", "gbif", "wcvpDatos", "apg4", "apg5", "ppg1"}   # autor institucional con sigla
    mal = {k: (cortas_refs.get(k), citas.corta(rellenar(c))) for k, c in refs.items()
           if k not in siglas and rellenar(cortas_refs.get(k, "")) != citas.corta(rellenar(c))}
    check(not mal, f"config.js: cita corta de REFS = la de su referencia completa" + (f"; difieren {mal}" if mal else ""))
    publicadas = json.loads((EXP / "obras.json").read_text(encoding="utf-8"))["obras"]
    distintas = [o["id_obra"] for o in publicadas
                 if o.get("id_obra") in obras_csv and o.get("cita_completa") != obras_csv[o["id_obra"]]["cita_completa"].strip()]
    check(not distintas, "obras.json lleva la cita de citas_obras.csv"
                         + (f"; difieren {distintas[:8]} (regenerar: build_explorador_data.py --pasos obras)" if distintas else ""))

    try:
        t = citas_protologos.tabla()
    except SystemExit as e:
        check(False, str(e))
        return
    filas = citas_protologos.cargar()
    n = sum(revisar("citas_protologos.csv", r["cita"]) for r in filas)
    check(n == 0, f"citas_protologos.csv: {len(filas)} citas en estilo botánico "
                  f"({sum(r['estado'] == 'incompleta' for r in filas)} marcadas como incompletas)")
    por_corta: dict[str, set] = {}
    for c in {*(r["cita_completa"].strip() for r in obras_csv.values()), *(r["cita"] for r in filas)}:
        por_corta.setdefault(citas.corta(c), set()).add(c)
    dobles = {k: sorted(v) for k, v in por_corta.items() if len(v) > 1}
    check(not dobles, "ninguna cita del texto lleva a dos obras distintas (2009a, 2009b…)"
                      + (f"; {[(k, [x[:110] for x in v]) for k, v in dobles.items()]}" if dobles else ""))
    with (CUR / "protologos_ubicacion.csv").open("r", encoding="utf-8-sig", newline="") as f:
        usadas = {r["cita"] for r in csv.DictReader(f)}
    nuevas = {r["cita"] for r in filas}
    sin_tabla = sorted(usadas - nuevas)
    check(not sin_tabla, f"protologos_ubicacion.csv: sus {len(usadas)} citas están en citas_protologos.csv"
                         + (f"; faltan o son la cita anterior: {[c[:60] for c in sin_tabla[:5]]} "
                            "(añadirlas a la tabla y ejecutar scripts/citas_protologos.py)" if sin_tabla else ""))


def c5_conflictos_gbif() -> None:
    print("\n== C5 conflictos de estado de GBIF y PteridoPortal (decisiones leídas por scripts/calidad_gbif.py)")
    import calidad_gbif
    siglas = {f["properties"]["id"] for f in json.loads((EXP / "estados.geojson").read_text(encoding="utf-8"))["features"]}
    for rutas in calidad_gbif.FUENTES.values():
        nom, nom_n = Path(rutas["auditoria"]).name, Path(rutas["nicho"]).name
        if not Path(rutas["auditoria"]).exists():
            check(True, f"{nom} no existe todavía (lo escribe el pipeline)")
            continue
        try:
            dec = calidad_gbif._leer_decisiones(rutas["auditoria"])
        except ValueError as e:
            check(False, f"{nom}: {e}")
            continue
        malas = sorted(({k.split("|")[3] for k in dec}
                        | {calidad_gbif.estado_localidad(d["decision"]) for d in dec.values()} - {None}) - siglas)
        check(not malas, f"{nom}: {len(dec)} grupos, "
                         f"{sum(1 for d in dec.values() if d['decision'])} decididos a mano"
                         + (f"; siglas no válidas: {malas}" if malas else ""))
        try:
            dn = calidad_gbif._leer_decisiones_nicho(rutas["nicho"])
            check(True, f"{nom_n}: {len(dn)} puntos, "
                        f"{sum(1 for d in dn.values() if d['decision'])} mantenidos a mano")
        except (ValueError, KeyError) as e:
            check(False, f"{nom_n}: {e}")
    import re
    filas = calidad_gbif._leer_csv_curacion(calidad_gbif.RUTA_EXTRANJERAS)
    malas = []
    for r in filas:
        try:
            re.compile(r["patron"])
        except re.error as e:
            malas.append(f"{r['patron']}: {e}")
        if not (r.get("lugar") and r.get("pais") and r.get("fuente")):
            malas.append(f"{r['patron']}: falta lugar, país o fuente")
    check(bool(filas) and not malas, f"localidades_fuera_de_venezuela.csv: {len(filas)} topónimos"
                                     + (f"; {malas}" if malas else ""))


def c5_relleno_y_cumbres() -> None:
    """Lo publicado: ningún punto en un centro del país y ninguna altitud de herbario por encima de toda cumbre."""
    import calidad_gbif
    import coordenadas_relleno as cr
    pts = json.loads((ROOT / "docs" / "data" / "ocurrencias_gps.json").read_text(encoding="utf-8"))["points"]
    malos = [p[:3] for p in pts if cr.centro_del_pais(p[1], p[2])]
    check(not malos, f"{len(pts)} puntos: ninguno a menos de {cr.RADIO_CENTRO_KM} km de los {len(cr.CENTROS_PAIS)} centros del país"
                     + (f"; {len(malos)}: {malos[:3]}" if malos else ""))
    # Ningún punto en mar abierto, en el Lago de Maracaibo o en un país vecino (auditoría C-006, 2026-12-29)
    import shapely
    from shapely.geometry import shape
    est = shapely.STRtree([shape(f["geometry"]) for f in json.loads((EXP / "estados.geojson").read_text(encoding="utf-8"))["features"]])
    cult = json.loads((EXP / "ocurrencias_cultivadas.json").read_text(encoding="utf-8"))["points"]
    P = shapely.points([(p[2], p[1]) for p in pts + cult])
    cerca = set(est.query(P, predicate="dwithin", distance=calidad_gbif.DISTANCIA_CONFLICTO_KM / calidad_gbif.KM_POR_GRADO)[0].tolist())
    lejos = [(pts + cult)[i][:3] for i in range(len(P)) if i not in cerca]
    check(not lejos, f"{len(P)} puntos, cultivados incluidos: ninguno a más de {calidad_gbif.DISTANCIA_CONFLICTO_KM:g} km de todo estado"
                     + (f"; {len(lejos)}: {lejos[:3]}" if lejos else ""))
    corr = json.loads((EXP / "correcciones_gbif.json").read_text(encoding="utf-8"))
    entradas = [e for l in corr["species"].values() for e in l if e["t"] == "alt_cumbre"]
    mal = [e for e in entradas if e["alt"] <= e["max"] + calidad_gbif.MARGEN_CUMBRE_M]
    cumbres = corr["meta"]["parametros"]["cumbres_estado_m"]
    techo = max(cumbres.values()) + calidad_gbif.MARGEN_CUMBRE_M
    ev = json.loads((EXP / "evidencia.json").read_text(encoding="utf-8"))["species"]
    fichas = json.loads((ROOT / "docs" / "data" / "fichas_detalle.json").read_text(encoding="utf-8"))["species"]
    altas = []
    for k, v in fichas.items():
        # Solo GBIF: muchas etiquetas de PteridoPortal no dan el estado, y su altitud no se puede contrastar
        f = (v.get("fuentes") or {}).get("gbif") or {}
        est = {s for s in [*(f.get("states") or []), *(s for c in ("hg", "gg") for s in (ev.get(k) or {}).get(c, []))] if s in cumbres}
        if f.get("alt_max") and est and f["alt_max"] > max(cumbres[s] for s in est) + calidad_gbif.MARGEN_CUMBRE_M:
            altas.append((k, f["alt_max"], sorted(est)))
    check(bool(entradas) and not mal and not altas,
          f"{len(entradas)} altitudes de etiqueta por encima de toda cumbre de su estado, retiradas; ninguna publicada (techo {techo:.0f} m)"
          + (f"; quedan {len(altas)}: {altas[:8]}" if altas else ""))


def c6_nombres_cuestionados() -> None:
    print("\n== C6 nombres cuestionados por la bibliografía (scripts/nombres_cuestionados.py)")
    import nombres_cuestionados as nq
    control = {
        "Asplenium barbaense Hieron., especie mesoamericana": "excluida",
        "Tetrapterys ovalifolia Griseb., registro dudoso (Pittier et al. 1945–1947), no presente en Venezuela": "excluida",
        "Gomphrena celosoides Mart., registro dudoso (VEN)": "dudosa",
        "Dryopteris subfusca Kuntze, posible error de identificación (Pittier et al. 1945–1947)": "dudosa",
        "Luziola spruceana auct. non Benth. ex Döll = Luziola subintegra": "excluida",
        "Ilex psammophila Reissek, probablemente error de identificación (Edwin 1965), no presente en Venezuela": "excluida",
        "Philodendron modestum Schott, registro dudoso (TROPICOS), especie excluida, no presente en el país (Bunting 1979)": "excluida",
        "Subpilocereus russelianus (Otto) Backeb., no existe silvestre en Venezuela. Está pendiente la aclaración": "dudosa",
        "Averrhoa bilimbi L., introducida y cultivada": "otra",
        "Asplenium aethiopicum (Burm.f.) Bech., aquí tratados como Asplenium praemorsum": "otra",
        "Abarema acreana (J.F.Macbr.) L.Rico = Hydrochorea acreana": "otra",
    }
    malas = [f"«{t}» → {nq.clase_texto(t)} (esperado {c})" for t, c in control.items() if nq.clase_texto(t) != c]
    check(not malas, f"clase_texto: {len(control)} frases de control" + (f"; {malas}" if malas else ""))
    try:
        af = nq.afirmaciones()
        check(True, f"afirmaciones: {sum(len(v) for v in af.values())} en {len(af)} especies, todas con año")
    except SystemExit as e:
        check(False, str(e))
    if nq.SALIDA_CSV.exists():
        with nq.SALIDA_CSV.open(encoding="utf-8-sig", newline="") as fh:
            filas = list(csv.DictReader(line for line in fh if not line.startswith("#")))
        malas = [r["nombre_catalogo"] for r in filas
                 if r["clase"] not in nq.CLASES or r["aplica"] not in ("si", "no") or (r["aplica"] == "si" and not r["powo_id"])]
        check(not malas, f"{nq.SALIDA_CSV.name}: {len(filas)} nombres, {sum(r['aplica'] == 'si' for r in filas)} aplicados"
                         + (f"; filas inválidas: {malas[:5]}" if malas else ""))
    rj = EXP / "respaldo.json"
    if rj.exists():
        sp = json.loads(rj.read_text(encoding="utf-8"))["species"]
        firme = lambda v: any(a[0] in nq.CLASES_FIRMES for a in v.get("q") or [])
        malas = [k for k, v in sp.items() if v["n"] != 1 and (v["n"] == 4) != (firme(v) and not v.get("qp"))]
        n4 = sum(1 for v in sp.values() if v["n"] == 4)
        R = json.loads(rj.read_text(encoding="utf-8"))["meta"]
        total = len(json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))["species"])
        check(R.get("niveles_sin_contar") == [4] and R.get("especies_contadas") == total - n4,
              f"total del portal: {R.get('especies_contadas')} especies = {total} de flora.json − {n4} cuestionadas")
        check(not malas, f"respaldo.json: {n4} especies de nivel 4, todas con afirmación firme y sin obra posterior"
                         + (f"; incoherentes: {malas[:5]}" if malas else ""))


def c7_altitudes() -> None:
    print("\n== C7 altitudes publicadas: techo de Venezuela y fuente visible en la ficha")
    from territorio import TECHO_ALTITUD_M
    data = ROOT / "docs" / "data"
    fl = json.loads((data / "flora.json").read_text(encoding="utf-8"))["species"]
    fd = json.loads((data / "fichas_detalle.json").read_text(encoding="utf-8"))["species"]
    altas = [(r[3], r[13], r[14]) for r in fl if any(v is not None and not 0 <= v <= TECHO_ALTITUD_M for v in (r[13], r[14]))]
    check(not altas, f"flora.json: ninguna altitud fuera de 0–{TECHO_ALTITUD_M} m" + (f"; fuera: {altas[:5]}" if altas else ""))
    altas = []
    for sid, d in fd.items():
        for fuente, v in (d.get("fuentes") or {}).items():
            vals = [v.get("alt_min"), v.get("alt_max")] + list((v.get("alt_dem") or [None, None])[:2])
            if any(x is not None and not 0 <= x <= TECHO_ALTITUD_M for x in vals):
                altas.append((fl[int(sid)][3], fuente, vals))
        for r in d.get("regionales") or []:
            if any(x is not None and not 0 <= x <= TECHO_ALTITUD_M for x in (r.get("alt_min"), r.get("alt_max"))):
                altas.append((fl[int(sid)][3], r.get("id"), r.get("alt_min"), r.get("alt_max")))
    check(not altas, f"fichas_detalle.json: ninguna altitud fuera de 0–{TECHO_ALTITUD_M} m" + (f"; fuera: {altas[:5]}" if altas else ""))
    # Un registro puede traer la mínima y la máxima invertidas (3500-3100 m; auditoría C-003, 2026-12-29)
    inv = [r[3] for r in fl if r[13] is not None and r[14] is not None and r[13] > r[14]]
    for sid, d in fd.items():
        for v in [*(d.get("fuentes") or {}).values(), *(d.get("regionales") or [])]:
            if isinstance(v, dict) and v.get("alt_min") is not None and v.get("alt_max") is not None and v["alt_min"] > v["alt_max"]:
                inv.append(fl[int(sid)][3])
    check(not inv, "ninguna altitud mínima mayor que la máxima" + (f"; invertidas: {inv[:5]}" if inv else ""))

    ev = json.loads((EXP / "evidencia.json").read_text(encoding="utf-8"))["species"]
    pro = json.loads((EXP / "protologos.json").read_text(encoding="utf-8"))["species"]
    cons = json.loads((EXP / "conservacion.json").read_text(encoding="utf-8"))["species"]
    sin_fuente = []
    for r in fl:
        if r[13] is None and r[14] is None:
            continue
        s = str(r[0])
        e, d = ev.get(s) or {}, (fd.get(s) or {})
        fs = d.get("fuentes") or {}
        visible = (e.get("catAlt") or e.get("altRef")
                   or any(fs.get(k, {}).get("alt_min") is not None or fs.get(k, {}).get("alt_max") is not None for k in ("gbif", "pterido"))
                   or (fs.get("gbif") or {}).get("alt_dem")
                   or any(x.get("alt_min") is not None or x.get("alt_max") is not None for x in d.get("regionales") or [])
                   or any(x.get("alt") for x in pro.get(s) or [])
                   or ((cons.get(s) or {}).get("lrf") or {}).get("alt"))
        if not visible:
            sin_fuente.append((r[3], r[13], r[14]))
    check(not sin_fuente, "toda especie con altitud en la cabecera tiene una fuente de altitud visible en la ficha"
                          + (f"; sin fuente ({len(sin_fuente)}): {sin_fuente[:10]}" if sin_fuente else ""))


def c8_lectura_gbif() -> None:
    print("\n== C8 lectura única de GBIF (scripts/leer_gbif.py)")
    import re
    malos, n = [], 0
    for p in sorted((ROOT / "scripts").glob("*.py")):
        t = p.read_text(encoding="utf-8")
        if p.name in ("leer_gbif.py", "verificar_curacion.py") or not re.search(r"gbif_venezuela\.zip|GBIF_ZIP\b|classify_zip|calidad_gbif\.cargar", t):
            continue
        n += 1
        if "leer_gbif" not in t:
            malos.append(p.name)
    check(not malos, f"{n} scripts leen la descarga de GBIF, todos con leer_gbif" + (f"; sin leer_gbif: {malos}" if malos else ""))


def c9_claves_presencia() -> None:
    print("\n== C9 claves que no son presencia por estado: Python = config.js")
    import re
    t = (ROOT / "docs" / "explorador" / "js" / "config.js").read_text(encoding="utf-8")
    from territorio import TECHO_ALTITUD_M
    m = re.search(r"export const TECHO_ALTITUD_M = (\d+);", t)
    check(bool(m) and int(m.group(1)) == TECHO_ALTITUD_M, f"techo de altitud: config.js = territorio.py ({TECHO_ALTITUD_M} m)")
    bloque = t.split("export const EVIDENCE = [", 1)[1].split("\n];", 1)[0]
    cfg = set()
    for m in re.finditer(r'key: "(\w+)"(.*?)(?=\n  \},|\Z)', bloque, re.S):
        clave, resto = m.group(1), m.group(2)
        if '"estado"' in resto and re.search(r"\b(doubtful|audit|cultivated): true", resto):
            cfg.add(clave)
    from auditar_respaldo_especies import CLAVES_NO_PRESENCIA_ESTADO as py
    check(bool(cfg) and cfg == set(py), f"config.js {sorted(cfg)} = auditar_respaldo_especies.py {sorted(py)}")


def c10_municipios() -> None:
    print("\n== C10 municipios (scripts/municipios.py, scripts/municipios_especies.py)")
    import json
    datos = ROOT / "docs" / "explorador" / "data"
    capa = {f["properties"]["id"]: f["properties"]
            for f in json.loads((datos / "municipios.geojson").read_text(encoding="utf-8"))["features"]}
    with (ROOT / "data-curacion" / "municipios_nombres.csv").open(encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    malas = [r["nombre_impreso"] for r in filas
             if (capa.get(r["municipio_id"]) or {}).get("name") != r["municipio"] or capa[r["municipio_id"]]["estado"] != r["estado"]]
    check(bool(filas) and not malas, f"municipios_nombres.csv: {len(filas)} nombres, todos de un municipio de la capa" + (f"; mal: {malas}" if malas else ""))
    with (ROOT / "data-curacion" / "distritos_municipios.csv").open(encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    malas = [r["distrito"] for r in filas
             if (capa.get(r["municipio_id"]) or {}).get("name") != r["municipio"] or capa[r["municipio_id"]]["estado"] != r["estado"]]
    ids = [r["municipio_id"] for r in filas]
    check(bool(filas) and not malas and len(ids) == len(set(ids)) and all(r["division_1961"] for r in filas),
          f"distritos_municipios.csv: {len(filas)} distritos, cada uno con un municipio de la capa y su división de 1961" + (f"; mal: {malas}" if malas else ""))
    d = json.loads((datos / "municipios_especies.json").read_text(encoding="utf-8"))
    usados = {m for x in d["species"].values() for m in x}
    check(usados <= set(capa) and all(d["municipios"][i][:2] == [capa[i]["name"], capa[i]["estado"]] for i in capa),
          f"municipios_especies.json: {len(d['species'])} especies en {len(usados)} municipios de los {len(capa)} de la capa")
    # La Guayana Esequiba se dibuja vacía: ningún punto publicado cae en ella (territorio.en_esequiba)
    from territorio import en_esequiba
    pts = [(p[1], p[2]) for n in ("docs/data/ocurrencias_gps.json", "docs/explorador/data/ocurrencias_cultivadas.json")
           for p in json.loads((ROOT / n).read_text(encoding="utf-8"))["points"]]
    dentro = sum(en_esequiba(pts))
    check(len(pts) > 0 and dentro == 0, f"Guayana Esequiba sin datos: 0 de {len(pts)} puntos publicados dentro" + (f"; hay {dentro}" if dentro else ""))


def c11_publicado() -> None:
    print("\n== C11 nada publicado nombra un archivo PDF local (decisión del autor, 2026-12-12)")
    import re
    from concurrent.futures import ThreadPoolExecutor
    interno = re.compile(r"Antigravity|Claude Code|[Ee]xcel base|base del proyecto|[Dd]ecisión del autor")
    enlace, pdf, nombre = re.compile(r"https?://[^\s\"'<>]+"), re.compile(r"\.pdf\b", re.I), re.compile(r"[\w\-.]+$")

    def revisar(p: Path) -> tuple[list[str], list[str]]:
        """Un archivo se lee una sola vez. Se busca «.pdf» y después el nombre que lleva delante."""
        t, rel, nombres = p.read_text(encoding="utf-8", errors="replace"), p.relative_to(ROOT), []
        if "vendor" not in p.parts and pdf.search(t):
            u = enlace.sub("", t)
            for m in pdf.finditer(u):
                antes = nombre.search(u[max(0, m.start() - 200):m.start()])
                if antes:
                    nombres.append(f"{rel}: {antes.group()}{m.group()}")
        return nombres, [f"{rel}: {m}" for m in interno.findall(t)] if p.suffix == ".json" else []

    archivos = sorted(p for p in (ROOT / "docs").rglob("*") if p.suffix in (".json", ".geojson", ".csv", ".js", ".html"))
    with ThreadPoolExecutor(8) as ex:
        filas = list(ex.map(revisar, archivos))
    malos = [x for a, _ in filas for x in a]
    con_interno = [x for _, b in filas for x in b]
    check(not con_interno, "docs/: ninguna nota interna del trabajo en los datos publicados (citas.nota_publica)"
                           + (f"; {len(con_interno)}: {sorted(set(con_interno))}" if con_interno else ""))
    check(not malos, "docs/: ningún nombre de archivo .pdf fuera de un enlace" + (f"; {len(malos)}: {malos[:5]}" if malos else ""))


def c12_coordenadas_y_redeterminaciones() -> None:
    print("\n== C12 coordenadas erróneas y redeterminaciones (auditoría del 2026-12-19)")
    import calidad_gbif
    siglas = {f["properties"]["id"] for f in json.loads((EXP / "estados.geojson").read_text(encoding="utf-8"))["features"]}
    for ruta, campos in ((calidad_gbif.RUTA_ERRONEAS, ("gbif_id", "lat", "lon", "estado", "localidad", "motivo")),
                         (calidad_gbif.RUTA_REDETERMINACIONES, ("gbif_id", "especie", "tipo", "nombre_determinado"))):
        with open(ruta, encoding="utf-8-sig", newline="") as f:
            filas = list(csv.DictReader(f))
        ids = [r["gbif_id"] for r in filas]
        malas = [r["gbif_id"] for r in filas if any(not r[c] for c in campos) or r["decision"] not in ("", "mantener")
                 or ("estado" in r and r["estado"] not in siglas)
                 or r.get("tipo") == "duplicado" and not r["determinador"]]
        check(bool(filas) and not malas and len(ids) == len(set(ids)),
              f"{Path(ruta).name}: {len(filas)} filas completas y sin repetir" + (f"; mal: {malas}" if malas else ""))
    # Fechas imposibles e identificaciones no creíbles (2026-12-28)
    import re
    import leer_gbif
    # Ejemplares de otro país que GBIF da en Venezuela (2026-12-28)
    with open(leer_gbif.RUTA_FUERA, encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    malas = [r["gbif_id"] for r in filas if any(not r[c] for c in ("gbif_id", "institucion", "especie", "localidad", "lugar_real", "pais", "motivo"))
             or r["decision"] not in ("", "mantener") or r["pais"] == "Venezuela"]
    check(bool(filas) and not malas and len({r["gbif_id"] for r in filas}) == len(filas),
          f"ejemplares_fuera_de_venezuela_gbif.csv: {len(filas)} filas completas y sin repetir" + (f"; mal: {malas}" if malas else ""))
    re_fecha = re.compile(r"^\d{4}(-\d{2}){0,2}$")
    for ruta, campos in ((leer_gbif.RUTA_FECHAS, ("gbif_id", "especie", "fecha_gbif", "fecha_corregida", "motivo")),
                         (calidad_gbif.RUTA_DUDOSAS, ("gbif_id", "especie", "lat", "lon", "estado_etiqueta", "motivo"))):
        with open(ruta, encoding="utf-8-sig", newline="") as f:
            filas = list(csv.DictReader(f))
        malas = [r["gbif_id"] for r in filas if any(not r[c] for c in campos) or r["decision"] not in ("", "mantener")
                 or ("estado_etiqueta" in r and r["estado_etiqueta"] not in siglas)
                 or ("fecha_corregida" in r and not re_fecha.match(r["fecha_corregida"]))]
        check(bool(filas) and not malas and len({r["gbif_id"] for r in filas}) == len(filas),
              f"{Path(ruta).name}: {len(filas)} filas completas y sin repetir" + (f"; mal: {malas}" if malas else ""))


def c13_invasoras() -> None:
    print("\n== C13 plantas invasoras (scripts/invasoras.py)")
    import invasoras
    import citas
    try:
        filas, obras = invasoras.leer()
    except SystemExit as e:
        check(False, str(e))
        return
    check(True, f"invasoras_venezuela.csv: {len(filas)} filas válidas de {len(obras)} obras")
    largas = [r["especie"] for r in filas if len(r["frase_textual"].split()) > 30]
    check(not largas, "citas textuales breves (máximo 30 palabras)" + (f"; largas: {largas}" if largas else ""))
    mal = {k: citas.revisar(o["cita"]) for k, o in obras.items() if citas.revisar(o["cita"])}
    check(not mal, "citas en el estilo del proyecto" + (f": {mal}" if mal else ""))
    flora = json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))
    try:
        esperado = invasoras.generar(flora)
    except SystemExit as e:
        check(False, str(e))
        return
    real = json.loads(invasoras.SALIDA.read_text(encoding="utf-8"))
    check(real == esperado, f"invasoras.json = lo que genera el CSV ({len(esperado['species'])} especies); si falla: python scripts/invasoras.py")
    bio = {s[19]: s[23] for s in flora["species"]}
    # La web muestra cada grupo como subcategoría de un estatus (config.js → INVASORAS[c].bio)
    por_id = {str(s[0]): s[23] for s in flora["species"]}
    mal = [k for k, e in real["species"].items() if por_id.get(k) != (1 if e["c"] == "nativa" else 2)]
    check(not mal, "cada grupo de invasoras cae en un solo estatus (nativa → Nativa; las demás → Introducida)" + (f"; no: {mal[:5]}" if mal else ""))
    n_est = len(flora["meta"]["bio_statuses"])
    check(n_est == 4 and all(0 <= b < n_est for b in por_id.values()), f"flora.json: {n_est} estatus biogeográficos y ninguna especie fuera de ellos")
    with open(ROOT / "data-curacion" / "cultivadas_naturalizadas.csv", encoding="utf-8", newline="") as f:
        nat = list(csv.DictReader(l for l in f if not l.startswith("#")))
    mal = [r["especie"] for r in nat if bio.get(r["powo_id"]) != 2]
    check(not mal, f"cultivadas_naturalizadas.csv: {len(nat)} especies figuran como introducidas" + (f"; no: {mal}" if mal else ""))


def c15_especies_gbif() -> None:
    print("\n== C15 especie de los ejemplares de GBIF según la WCVP (data-curacion/especies_gbif_vs_wcvp.csv)")
    sys.path.insert(0, str(ROOT / "scripts"))
    import leer_gbif
    with open(ROOT / "data-curacion" / "especies_gbif_vs_wcvp.csv", encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    malas = [r["nombre_ejemplar"] for r in filas
             if r["estado"] != ("aplicada" if r["familia_gbif"] == r["familia_wcvp"] else "familia_distinta")
             or r["decision"] not in ("", "aceptar", "rechazar") or r["especie_gbif"] == r["especie_wcvp"]]
    nombres = {s[3] for s in json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))["species"]}
    ausentes = [r for r in filas if r["motivo"] in ("especie_no_wcvp", "grafia")]
    mal = [r["especie_gbif"] for r in ausentes if r["especie_gbif"] in nombres]
    check(bool(ausentes) and not mal and {r["motivo"] for r in filas} <= {"nombre_del_ejemplar", "especie_no_wcvp", "grafia", "homonimo_mismo_autor"},
          f"{len({r['especie_gbif'] for r in ausentes})} especies de GBIF que no están en la WCVP, unidas a la suya"
          + (f"; estas sí son nombres aceptados: {mal[:5]}" if mal else ""))
    claves = {(r["nombre_ejemplar"], r["especie_gbif"]) for r in filas}
    check(not malas and len(claves) == len(filas), f"{len(filas)} nombres, {len(leer_gbif.especies_wcvp())} aplicados, "
          "sin cambios de familia ni nombres repetidos" + (f"; mal: {malas[:5]}" if malas else ""))


def c14_nombres_cuencas() -> None:
    print("\n== C14 nombres de las cuencas (data-curacion/nombres_cuencas.csv)")
    gj = json.loads((ROOT / "docs" / "data" / "cuencas_hidrograficas.geojson").read_text(encoding="utf-8"))
    nombres = [f["properties"]["Nombre"] for f in gj["features"]]
    with open(ROOT / "data-curacion" / "nombres_cuencas.csv", encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(l for l in f if not l.startswith("#")))
    mal = [r["nombre_capa"] for r in filas if r["nombre_capa"] in nombres or nombres.count(r["nombre"]) != 1 or not r["motivo"]]
    check(not mal, f"{len(filas)} nombres corregidos en la web, cada uno con su motivo" + (f"; no: {mal}; python scripts/convertir_gis_web.py --nombres" if mal else ""))


def c16_fichas() -> None:
    print("\n== C16 bloques de las fichas (docs/explorador/data/ficha/) = sus archivos de origen")
    import fichas_bloques
    try:
        mal = fichas_bloques.diferencias()
    except fichas_bloques.Desfase as e:
        mal = [str(e)]
    check(not mal, "cada bloque es copia exacta de sus fuentes" if not mal
          else f"{len(mal)} archivos no coinciden ({', '.join(mal[:4])}): ejecuta python scripts/fichas_bloques.py")


def c18_grupos() -> None:
    print("\n== C18 grupos de plantas (scripts/grupos_plantas.py: APG IV y PPG I)")
    import grupos_plantas as gp
    try:
        tabla = gp.cargar()
    except SystemExit as e:
        check(False, str(e))
        return
    flora = json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))
    m = flora["meta"]
    check(m["clados"] == gp.GRUPOS, "flora.json → meta.clados = grupos de grupos_plantas.py")
    malas = sorted({m["familias"][s[1]] for s in flora["species"] if tabla.get(m["familias"][s[1]].upper()) != s[17]})
    check(not malas, f"cada especie tiene el grupo de su familia ({len(tabla)} familias en la tabla)" + (f": {', '.join(malas[:8])}" if malas else ""))


def c17_ejemplares_etiqueta() -> None:
    print("\n== C17 ejemplares sin coordenadas (scripts/ejemplares_etiqueta.py)")
    from shapely.geometry import Point, shape
    import ejemplares_etiqueta as ee
    from territorio import TOLERANCIA_FRONTERA_KM
    flora = json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))
    capa = {f["properties"]["id"]: shape(f["geometry"])
            for f in json.loads((EXP / "estados.geojson").read_text(encoding="utf-8"))["features"]}
    en_estado = lambda lon, lat: {k for k, g in capa.items() if g.distance(Point(lon, lat)) * 111 <= TOLERANCIA_FRONTERA_KM}  # noqa: E731
    try:
        estados, datos = ee.cargar(flora, en_estado)
    except SystemExit as e:
        check(False, str(e))
        return
    publicado = json.loads((EXP / "ejemplares_etiqueta.json").read_text(encoding="utf-8"))
    publicado["meta"].pop("flora_hash", None)
    m = datos["meta"]
    check(publicado == datos, f"ejemplares_etiqueta.json = lo que genera el CSV ({m['ejemplares']} ejemplares, {m['especies']} "
                              f"especies, {m['con_punto']} con punto); si falla: build_explorador_data.py --pasos evidencia")
    ev = json.loads((EXP / "evidencia.json").read_text(encoding="utf-8"))["species"]
    check({int(k): set(e["het"]) for k, e in ev.items() if e.get("het")} == dict(estados) and set().union(*estados.values()) <= set(capa),
          f"evidencia.json «het» = CSV ({sum(map(len, estados.values()))} pares especie-estado)")


def c19_nombres_posteriores() -> None:
    print("\n== C19 especies publicadas después de la copia de la WCVP (scripts/nombres_posteriores.py)")
    import nombres_posteriores as np_
    try:
        filas = {r["ipni_id"]: r for r in np_.leer()}
    except SystemExit as e:
        check(False, str(e))
        return
    flora = json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))
    pub = flora["meta"]["nombres_posteriores"]
    esp = {s[19]: s for s in flora["species"]}
    check(set(pub["especies"]) <= set(filas) and all(pub["especies"][k] == np_.para_web(filas[k]) for k in pub["especies"]),
          f"flora.json → meta.nombres_posteriores = CSV ({len(pub['especies'])} especies; copia de la WCVP del {pub['wcvp_fecha']})")
    iw = next(i for i, f in enumerate(flora["meta"]["fuentes"]) if "WCVP" in f)
    malas = [k for k in pub["especies"] if k not in esp or esp[k][3] != filas[k]["nombre"] or iw in esp[k][20] or esp[k][21]
             or esp[k][23] != (0 if filas[k]["solo_venezuela"] else 1)]
    check(not malas, "ninguna se atribuye a la WCVP y su estatus es el de la obra" + (f": {malas}" if malas else ""))


def c31_powo_posterior() -> None:
    print("\n== C31 lo que POWO ya registra en Venezuela y la copia de la WCVP no (scripts/powo_posterior.py)")
    import powo_posterior as pp
    try:
        filas = pp.leer()
    except SystemExit as e:
        check(False, str(e))
        return
    flora = json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))
    wcvp = json.loads((EXP / "wcvp.json").read_text(encoding="utf-8"))["taxa"]
    resp = json.loads((EXP / "respaldo.json").read_text(encoding="utf-8"))
    esp = {str(s[19]): s for s in flora["species"]}
    sobran = [r["nombre"] for p, r in filas.items() if p in esp and (wcvp.get(str(esp[p][0])) or {}).get("ven")]
    check(not sobran, "ninguna fila sobra: la copia de la WCVP aún no las da en Venezuela" + (f": {sobran}" if sobran else ""))
    malas = [r["nombre"] for p, r in filas.items() if p not in esp or esp[p][3] != r["nombre"]
             or resp["species"].get(str(esp[p][0]), {}).get("n", 1) != 1
             or resp["meta"].get("powo_posterior", {}).get(p) != pp.para_web(r)]
    check(not malas, f"{len(filas)} publicadas con su fecha y en el nivel 1 de respaldo" + (f": {malas}" if malas else ""))


def c20_endemismo_en_duda() -> None:
    print("\n== C20 endémicas según POWO que otras obras citan fuera del país (scripts/endemismo_en_duda.py)")
    import endemismo_en_duda as ed
    from flora_hash import flora_hash
    try:
        obras = {o["id_obra"]: o["cita_completa"] for o in json.loads(ed.OBRAS.read_text(encoding="utf-8"))["obras"]}
        filas = ed.leer_curado(obras)
    except SystemExit as e:
        check(False, str(e))
        return
    check(True, f"{ed.CSV_CURADO.name}: {len(filas)} filas válidas")
    flora = json.loads(ed.FLORA.read_text(encoding="utf-8"))
    d = json.loads(ed.SALIDA.read_text(encoding="utf-8"))
    por_id = {str(s[0]): s for s in flora["species"]}
    check(d["meta"]["flora_hash"] == flora_hash(flora), "endemismo_en_duda.json corresponde al flora.json actual")
    malas = [k for k in d["species"] if por_id[k][23] != ed.ENDEMICA]
    check(not malas, f"{len(d['species'])} especies con la nota, todas endémicas en flora.json" + (f"; mal: {malas[:5]}" if malas else ""))
    pub = {(por_id[k][19], e.get("r"), e.get("p")) for k, l in d["species"].items() for e in l}
    endem = {s[19] for s in flora["species"] if s[23] == ed.ENDEMICA}
    faltan = [r["nombre_aceptado"] for r in filas if r["powo_id"] in endem and (r["powo_id"], r["cita"], r["pagina"]) not in pub]
    check(not faltan, "cada fila del CSV está publicada" + (f"; faltan: {faltan[:5]}" if faltan else ""))


def c21_descripciones() -> None:
    print("\n== C21 descripciones y enlaces de GBIF (scripts/descargar_descripciones_gbif.py)")
    import descargar_descripciones_gbif as dg
    exc = {f["fuente"] for f in dg.leer_csv(dg.EXCLUIDAS_CSV)}
    tra = {f["huella"]: f["texto_es"] for f in dg.leer_csv(dg.TRADUCIDAS_CSV)}
    items = [i for p in sorted(dg.OUT.glob("b*.json")) for v in json.loads(p.read_text(encoding="utf-8")).values() for i in v["d"]]
    check(not [i for i in items if i["fuente"] in exc], f"{len(items)} textos, ninguno de las {len(exc)} obras excluidas")
    check(not [i for i in items if "es" in i and tra.get(dg.huella(i["texto"])) != i["es"]], "cada traducción publicada es la de su original en el CSV")
    sin = [i["texto"][:60] for i in items if i["tipo"] == "habitat" and i["idioma"] != "spa" and "es" not in i]
    check(not sin, "todos los hábitats están en español" + (f"; sin traducir {len(sin)}: {sin[:3]}" if sin else ""))
    claves = json.loads((dg.OUT.parent / "gbif_claves.json").read_text(encoding="utf-8"))["species"]
    ids = {str(s[0]) for s in json.loads(dg.FLORA.read_text(encoding="utf-8"))["species"]}
    malas = [k for k, c in claves.items() if k not in ids or not isinstance(c if isinstance(c, int) else c[0], int)]
    check(not malas and len(claves) > 0.95 * len(ids), f"{len(claves)} de {len(ids)} especies enlazan a su página de GBIF por clave")
    ilegibles = [p.name for p in (dg.ROOT / "docs").rglob("*.json") if "\ufffd" in p.read_text(encoding="utf-8")]
    check(not ilegibles, "sin caracteres ilegibles en los datos publicados" + (f": {ilegibles[:5]}" if ilegibles else ""))


def c22_rasgos_fvg() -> None:
    print("\n== C22 cómo es la planta según la Flora of the Venezuelan Guayana (scripts/rasgos_fvg.py)")
    import rasgos_fvg as rf
    with open(rf.SALIDA, encoding="utf-8") as fh:
        filas = list(csv.DictReader(l for l in fh if not l.startswith("#")))
    voc = {"porte": {n for n, _ in rf.PORTE}, "modo": {n for n, _ in rf.MODO}, "ambientes": {n for n, _ in rf.AMB}}
    colores = {rf.genero(c, g) for c in rf.COL.values() for g in "fm"} | {"o", "y"}
    malas = [(r["taxon"], c) for r in filas for c, v in voc.items() if set(filter(None, r[c].split("; "))) - v]
    malas += [(r["taxon"], c) for r in filas for c in ("flor", "fruto") if set(re.findall(r"\w+", r[c])) - colores]
    check(not malas, f"{len(filas)} filas, solo con el vocabulario propio" + (f"; fuera: {malas[:5]}" if malas else ""))
    with open(ROOT / "data-curacion" / "lugares_obras.csv", encoding="utf-8") as fh:
        lugares = {(r["id_obra"], r["lugar"]) for r in csv.DictReader(l for l in fh if not l.startswith("#"))}
    sit = [(r["taxon"], x) for r in filas for x in filter(None, r["sitios"].split("; "))
           if (r["id_obra"], x.split("=")[0]) not in lugares or x.split("=")[1] not in rf.SITIO]
    check(not sit, "cima, laderas y base: solo en lugares de la obra" + (f"; mal: {sit[:5]}" if sit else ""))
    alt = [r["taxon"] for r in filas if r["altura_max"] and not (float(r["altura_min"] or 0) < float(r["altura_max"]) <= {"m": 60, "cm": 400}[r["unidad"]])]
    alt += [r["taxon"] for r in filas if r["altura_de"] not in ("", *rf.PARTE) or (r["altura_de"] and not r["altura_max"])]
    check(not alt, "alturas posibles" + (f"; mal: {alt[:5]}" if alt else ""))
    csv_ok = {(r["id_obra"], r["pagina"], r["taxon"]) for r in filas if not r["decision"]}
    pub = json.loads((ROOT / "docs" / "explorador" / "data" / "rasgos_fvg.json").read_text(encoding="utf-8"))["species"]
    extra = [e["n"] for l in pub.values() for e in l if (e["o"], str(e["p"]), e["n"]) not in csv_ok]
    check(not extra, f"{len(pub)} especies publicadas, todas desde el CSV" + (f"; de más: {extra[:5]}" if extra else ""))


def c23_nombres_comunes() -> None:
    print("\n== C23 nombres comunes de las obras y de las etiquetas (scripts/extraer_nombres_comunes.py)")
    from build_explorador_data import clave_nombre
    from flora_hash import flora_hash_actual
    exp = ROOT / "docs" / "explorador" / "data"
    leer = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
    J, B = leer(exp / "nombres_comunes.json"), leer(exp / "nombres_buscador.json")
    check(B["meta"]["flora_hash"] == J["meta"]["flora_hash"] == flora_hash_actual(), "sello de flora.json al día")
    def filas(n):
        with open(ROOT / "data-curacion" / n, encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    obras, etq = filas("nombres_comunes_obras.csv"), filas("nombres_comunes_etiquetas.csv")
    sin = [r["taxon"] for r in obras if not r["pagina"] or not r["powo_id"]] + [r["especie"] for r in etq if not r["ejemplares"] or not r["powo_id"]]
    check(not sin, f"{len(obras)} filas de obras con su página y {len(etq)} nombres de etiquetas con su ejemplar" + (f"; sin fuente: {sin[:5]}" if sin else ""))
    csv_ok = {(r["id_obra"], n) for r in obras if not r["decision"] for n in (r["nombres_corregidos"] or r["nombres"]).split("; ")}
    csv_ok |= {("etiquetas", r["nombre"]) for r in etq if not r["decision"]}
    etno = filas("nombres_comunes_etnobotanica.csv")
    csv_ok |= {(r["id_fuente"], n) for r in etno for n in r["nombres"].split("; ")}
    propias = {o for o, _ in csv_ok}
    extra = [(f[0], n) for l in J["species"].values() for f in l if f[0] in propias for n in f[3] if (f[0], n) not in csv_ok]
    en_linea = {r["id_fuente"] for r in etno if not r["pagina"] and r["nota"]}     # nota en línea, sin páginas: lo explica su fila
    sin_ref = [f[0] for l in J["species"].values() for f in l if f[0] not in J["meta"]["fuentes"] or not (f[1] or f[0] in en_linea or (f[0] == "etiquetas" and len(f[4]) == len(f[3])))]
    check(not extra and not sin_ref, f"{len(J['species'])} especies con nombres, todos desde su fuente" + (f"; mal: {extra[:5]} {sin_ref[:5]}" if extra or sin_ref else ""))
    rev = {(r["id_obra"], r["taxon"], n) for r in filas("nombres_comunes_revisados.csv") for n in r["nombres"].split("; ")}
    en_obras = {(r["id_obra"], r["taxon"], n) for r in obras for n in r["nombres"].split("; ")}
    cambia = [x for x in en_obras if x[0] in {r[0] for r in rev} and x not in rev]
    check(not cambia, f"{len(rev)} nombres transcritos de su página, sin cambios al publicarlos" + (f"; distintos: {cambia[:5]}" if cambia else ""))
    lenguas = {r["lengua"] for r in filas("lenguas_indigenas.csv")}
    ajenas = set(J["meta"]["lenguas"].values()) - lenguas
    check(not ajenas, f"{len(set(J['meta']['lenguas'].values()))} lenguas indígenas, todas en lenguas_indigenas.csv" + (f"; sin declarar: {ajenas}" if ajenas else ""))
    raros = [n for l in J["species"].values() for f in l for n in f[3] if n.count("(") != n.count(")") or re.search(r"[\d:=\[\]?\"]", re.sub(r"\([^)]*\)", "", n)) or not n.strip()]
    check(not raros, "ningún nombre con cifras, dos puntos o paréntesis sueltos" + (f": {raros[:8]}" if raros else ""))
    idx = {clave_nombre(n): set(v[::2]) for n, v in B["nombres"]}
    faltan = [n for s, l in J["species"].items() for f in l for n in f[3] if len(clave_nombre(n)) > 1 and int(s) not in idx.get(clave_nombre(n), ())]
    check(not faltan, f"{len(idx)} nombres distintos en el índice del buscador" + (f"; faltan: {faltan[:5]}" if faltan else ""))


def c24_areas_estudio() -> None:
    print("\n== C24 áreas de estudio (scripts/asignar_poligonos_regionales.py, scripts/lugares_obras.py)")
    import lugares_obras
    from asignar_poligonos_regionales import MAPEO_MANUAL
    with (CUR / "ubicacion_obras.csv").open(encoding="utf-8-sig", newline="") as f:
        ubic = [r for r in csv.DictReader(x for x in f if not x.startswith("#"))]
    sin_prueba = [r["id_obra"] for r in ubic if not (r["texto_impreso"].strip() and r["pagina"].strip())]
    check(bool(ubic) and not sin_prueba, f"ubicacion_obras.csv: {len(ubic)} obras con el texto impreso y su página" + (f"; sin prueba: {sin_prueba}" if sin_prueba else ""))
    grupos = [{r["id_obra"] for r in ubic}, set(lugares_obras.cargar()), set(MAPEO_MANUAL)]
    dobles = (grupos[0] & grupos[1]) | (grupos[0] & grupos[2]) | (grupos[1] & grupos[2])
    zonas = json.loads((ROOT / "docs" / "data" / "zonas_regionales.geojson").read_text(encoding="utf-8"))["features"]
    en_mapa = {f["properties"]["id_obra"] for f in zonas}
    huerfanas = en_mapa - set.union(*grupos)
    check(bool(zonas) and not huerfanas and not dobles,
          f"zonas_regionales.geojson: {len(zonas)} áreas de {len(en_mapa)} obras, cada obra con un único registro"
          + (f"; sin registro: {sorted(huerfanas)}; en dos sitios: {sorted(dobles)}" if huerfanas or dobles else ""))
    import zonas_web
    check(zonas_web.leer() == [{"type": "Feature", "properties": f["properties"], "geometry": f["geometry"]} for f in zonas],
          "zonas_web.json (la copia que descarga la web) = zonas_regionales.geojson; si falla: python scripts/zonas_web.py")
    pares = lugares_obras.por_especie()   # se detiene si un lugar no existe o una fila se repite
    comp = {o: json.loads((ROOT / "data-fuentes" / "regionales" / "compilado" / f"{o}.json").read_text(encoding="utf-8")) for o in {k[0] for k in pares}}
    texto = {o: json.dumps(d, ensure_ascii=False) for o, d in comp.items()}
    faltan = [k for k in pares if json.dumps(k[1], ensure_ascii=False)[1:-1] not in texto[k[0]]]
    check(bool(pares) and not faltan, f"lugares_por_especie.csv: {len(pares)} especies de {len(comp)} obras con su lugar" + (f"; nombres que la obra no tiene: {faltan[:5]}" if faltan else ""))
    # El estado de cada lugar: uno de los de su obra, y su área toca ese estado (tolerancia: el dibujo de la capa)
    from shapely.geometry import shape
    with (ROOT / "data-fuentes" / "regionales" / "catalogo_obras.csv").open(encoding="utf-8-sig", newline="") as f:
        de_obra = {r["id_obra"]: set(r["estados"].split()) for r in csv.DictReader(f)}
    with (CUR / "lugares_obras.csv").open(encoding="utf-8-sig", newline="") as f:
        lugares = [(r["id_obra"], r["lugar"], set(r["estados"].replace("?", "").split()))
                   for r in csv.DictReader(x for x in f if not x.startswith("#"))]
    ajenos = [f"{o}#{l}" for o, l, st in lugares if not st or not st <= de_obra.get(o, set())]
    capa = json.loads((EXP / "estados.geojson").read_text(encoding="utf-8"))["features"]
    estados = {f["properties"]["id"]: shape(f["geometry"]).buffer(0) for f in capa}
    areas = {(f["properties"]["id_obra"], f["properties"].get("lugar")): shape(f["geometry"]) for f in zonas}
    lejos = [f"{o}#{l}" for o, l, st in lugares if (o, l) in areas
             and min((estados[s].distance(areas[o, l]) for s in st if s in estados), default=0) > 0.05]   # ~5 km
    check(not ajenos and not lejos, f"lugares_obras.csv: {len(lugares)} lugares, cada uno en un estado de su obra y sobre él en el mapa"
                                    + (f"; estado ajeno a la obra: {ajenos[:5]}; lejos de su estado: {lejos[:5]}" if ajenos or lejos else ""))


def c25_formaciones() -> None:
    print("\n== C25 formaciones vegetales de cada especie (scripts/procesar_ecosistemas.py)")
    D = ROOT / "docs" / "data"
    eco = json.loads((D / "ecosistemas_flora.json").read_text(encoding="utf-8"))
    fichas = json.loads((D / "fichas_detalle.json").read_text(encoding="utf-8"))["species"]
    flora = json.loads((D / "flora.json").read_text(encoding="utf-8"))
    del_mapa = [k for k, v in fichas.items() if "ecos_gps" in v or "ecos_est" in v]
    check(not del_mapa, f"ninguna ficha deduce la formación del mapa ({len(del_mapa)})")
    nombres = [e["name"] for e in eco["ecosistemas"]]
    bib = {}
    for n in nombres:
        for sid in {*eco["libroRojo"].get(n, []), *(i for ids in eco["inventarios"].get(n, {}).values() for i in ids)}:
            bib.setdefault(sid, set()).add(n)
    check({s: {nombres[i] for i in f} for s, f in eco["speciesEco"]} == bib, f"speciesEco = Libro Rojo de los Ecosistemas + inventarios ({len(bib)} especies)")
    ids = {s[3]: s[0] for s in flora["species"]} | {s[0]: s[1] for s in flora["synonyms"]}
    with (CUR / "formaciones_citas_no_constituyentes.csv").open(encoding="utf-8-sig", newline="") as f:
        filas = [r for r in csv.DictReader(f) if (r["decision"] or "").strip() != "mantener"]
    malas = [r["nombre_impreso"] for r in filas if not (r["pagina"].strip() and r["motivo"].strip()) or r["nombre_impreso"] not in ids
             or ids[r["nombre_impreso"]] in eco["libroRojo"].get(r["formacion"], [])]
    check(bool(filas) and not malas, f"{len(filas)} citas del libro que no son plantas de la formación, con página y sin publicar" + (f"; mal: {malas}" if malas else ""))
    ara = {nombres[i] for i in dict(map(tuple, ((s, tuple(f)) for s, f in eco["speciesEco"])))[ids["Handroanthus chrysanthus"]]}
    check(ara == {"Bosques deciduos", "Arbustales espinosos"}, f"araguaney: {', '.join(sorted(ara))}")


def c26_conservacion() -> None:
    print("\n== C26 categorías de conservación en la especie correcta (scripts/infraespecificos_lista_roja.py, build_web_data.py)")
    import lista_roja_2020 as lr
    F = json.loads((ROOT / "docs" / "data" / "flora.json").read_text(encoding="utf-8"))
    por_powo = {s[19]: s for s in F["species"]}
    lista = {lr._k(r["nombre"]): r for r in lr.leer_lista()}
    filas = lr.leer_infra()
    mal = [k for k, r in filas.items() if k not in lista or lista[k]["categoria"] != r["categoria"]]
    for k, r in filas.items():
        s = por_powo.get(r["powo_id"])
        if s and (s[3] != r["especie"] or lr.PRIORIDAD[s[7] or "NE"] > lr.PRIORIDAD[r["categoria"]]):
            mal.append(f"{r['nombre_libro']} → {s[3]} ({s[7]})")
    check(bool(filas) and not mal, f"{len(filas)} variedades del Libro Rojo que POWO lleva a otra especie, con su categoría en esa especie"
                                   + (f"; fallan {mal[:5]}" if mal else ""))
    otras = F["meta"].get("iucn_otras")
    mal = [p for p, l in (otras or {}).items() if p not in por_powo or any(c == por_powo[p][9] for _, c, _ in l)]
    # con evaluación propia manda la del nombre aceptado: ninguna especie publica la de un sinónimo teniéndola
    check(otras is not None and not mal, f"{len(otras or {})} especies con otra evaluación de la UICN bajo un sinónimo, citada aparte"
                                         + (f"; fallan {mal[:5]}" if mal else ""))
    from autores import equivalentes_catalogo
    with (CUR / "catalogo_2008_autores.csv").open(encoding="utf-8-sig", newline="") as f:
        impresos = {(r["nombre"].strip().lower(), r["autor"].strip()) for r in csv.DictReader(l for l in f if not l.startswith("#"))}
    eq = equivalentes_catalogo()
    check(set(eq) <= impresos, f"{len(eq)} autores del Catálogo equiparados a los de la WCVP: todos impresos así en el libro")


def c27_catalogo_impreso() -> None:
    """Las entradas del libro que el Excel omitió llegan a la web, y ninguna altitud «0 m» sale de una celda vacía."""
    print("\n== C27 Nuevo Catálogo impreso: entradas omitidas por el Excel y altitudes (correcciones_catalogo.csv)")
    ev = json.loads((EXP / "evidencia.json").read_text(encoding="utf-8"))["species"]
    nom = json.loads((EXP / "catalogo_nombres.json").read_text(encoding="utf-8"))["species"]
    ids: dict[str, list[str]] = {}
    for sid, entradas in nom.items():
        for e in entradas:
            ids.setdefault(e[0], []).append(sid)
    with (CUR / "catalogo_2008_omitidas_excel.csv").open(encoding="utf-8", newline="") as fh:
        filas = list(csv.DictReader(l for l in fh if not l.startswith("#")))
    mal, sin = [], []
    for r in filas:
        sids = ids.get(r["nombre"]) or ids.get(" ".join(r["nombre"].split()[:2])) or []
        if not sids:
            sin.append(r["nombre"])
        elif not any(set(r["estados"].split()) <= set(ev.get(i, {}).get("cat", [])) for i in sids):
            # una variedad que la WCVP lleva a otra especie da sus estados a esa especie
            mal.append(r["nombre"])
    with (CUR / "catalogo_2008_escaneo_reubicados.csv").open(encoding="utf-8", newline="") as fh:
        reub = {r["nombre_catalogo"] for r in csv.DictReader(l for l in fh if not l.startswith("#"))}
    mal, sin = [x for x in mal if x not in reub], [x for x in sin if x not in reub]
    check(not mal and not sin, f"{len(filas)} entradas del Catálogo que faltaban en el Excel, con sus estados en la web"
                               + (f"; sin estados {mal[:5]}; sin especie {sin[:5]}" if mal or sin else ""))
    with (CUR / "correcciones_catalogo.csv").open(encoding="utf-8-sig", newline="") as fh:
        corr = [r for r in csv.DictReader(fh) if r["aplicar"] == "si"]
    # Extremos entre paréntesis («870–980 (1400) m»): dentro del rango publicado y con el texto del libro en la ficha
    con = [(i, e) for i, l in nom.items() for e in l if len(e) > 4]
    fuera = [e[0] for i, e in con if (r := (ev.get(i) or {}).get("catAlt")) is None
             or any(not r[0] <= int(n) <= r[1] for n in re.findall(r"\d+", e[4]))]
    check(len(con) > 400 and not fuera, f"{len(con)} altitudes del Catálogo con extremos entre paréntesis, completas en la web"
                                        + (f"; fuera de rango {fuera[:8]}" if fuera else ""))
    dobles = [f for f in {r["fila_excel"] for r in corr} if f and sum(r["fila_excel"] == f for r in corr) > 1]
    check(not dobles, "una sola corrección aplicada por fila del Excel" + (f"; repetidas {dobles[:5]}" if dobles else ""))


def c28_paginas_obras() -> None:
    """Ninguna obra pierde las páginas de sus especies: pasaba sin aviso si faltaba su PDF al regenerar (2026-12-30)."""
    print("\n== C28 Páginas de las obras regionales (pdf_citas.json)")
    resumen = json.loads((EXP / "pdf_citas.json").read_text(encoding="utf-8"))["meta"]["resumen"]
    citadas = {str(x[0]) for sp in json.loads((EXP / "evidencia.json").read_text(encoding="utf-8"))["species"].values()
               for x in sp.get("reg", [])}
    with (ROOT / "data-fuentes" / "regionales" / "catalogo_obras.csv").open(encoding="utf-8-sig", newline="") as fh:
        con_pdf = {r["id_obra"] for r in csv.DictReader(fh) if r["archivo_pdf"].strip()}
    faltan = sorted((con_pdf & citadas) - set(resumen))
    check(not faltan, f"{len(con_pdf & citadas)} obras con PDF declarado, todas indexadas por páginas"
                      + (f"; faltan {faltan[:5]}" if faltan else ""))


def c29_readme() -> None:
    """Las cifras de los README y de la guía del método son las de los datos publicados."""
    print("\n== C29 Cifras del README")
    lee = lambda p: json.loads(p.read_text(encoding="utf-8"))
    flora, resp = lee(ROOT / "docs" / "data" / "flora.json")["meta"], lee(EXP / "respaldo.json")["meta"]
    gps, pro = lee(ROOT / "docs" / "data" / "ocurrencias_gps.json")["meta"], lee(EXP / "protologos.json")["meta"]
    obras, n = len(lee(EXP / "obras.json")["obras"]), resp["conteos"]
    en, es = (lambda v: f"{v:,}"), (lambda v: f"{v:,}".replace(",", "."))
    esp, sin, pts, spp = resp["especies_contadas"], flora["total_synonyms"], gps["total_points"], gps["unique_species"]
    esperado = {
        "README.md": [f"| Especies | **{es(esp)}** |", f"| Sinónimos | {es(sin)} |", f"{es(pts)}, de {es(spp)} especies", f"| Estudios de lugares y regiones | {obras} |",
                      f"revisiones de grupos | {pro['obras']} |", f"Hay {es(n['3'])} especies que solo", f"Otras {n['4']} especies"],
        "README.en.md": [f"| Species | **{en(esp)}** |", f"| Synonyms | {en(sin)} |", f"{en(pts)}, of {en(spp)} species", f"| Studies of places and regions | {obras} |",
                         f"revisions of plant groups | {pro['obras']} |", f"{en(n['3'])} species are known only", f"Another {n['4']} species"],
        "guias/metodo_y_fuentes.md": [f"{es(gps['gbif_rows'])} filas; {es(gps['gbif_matched'])} registros", f"{es(gps['pterido_rows'])} filas; {es(gps['pterido_matched'])} registros",
                                      f"{obras} obras regionales", f"{pro['obras']} protólogos y revisiones que citan {pro['especies']} especies ({pro['con_estado']} con estado)"]}
    txt = {f: (ROOT / f).read_text(encoding="utf-8") for f in esperado}
    faltan = [f"{f}: {t}" for f, l in esperado.items() for t in l if t not in txt[f]]
    faltan += [f"metodo_y_fuentes.md, nivel {k}: {es(n[k])}" for k in "1234" if not re.search(rf"^\| {k} \|.*\| {re.escape(es(n[k]))} \|\r?$", txt["guias/metodo_y_fuentes.md"], re.M)]
    check(not faltan, "los README y la guía del método dan las mismas cifras que los datos" + (f"; debería decir: {faltan}" if faltan else ""))


def c30_version() -> None:
    """La versión, el título y la dirección de la cita son los mismos en la web, CITATION.cff y los README."""
    print("\n== C30 Versión y cita")
    js = (ROOT / "docs" / "explorador" / "js" / "config.js").read_text(encoding="utf-8")
    js = js[js.index("export const PROYECTO"):]
    js = js[:js.index("};")]
    p = dict(re.findall(r'^  (autores|nombre|orcid|anio|version|doi|titulo|sitio): "([^"]*)"', js, re.M))
    cita = f"{p['autores']} {p['anio']}. {p['titulo']}. Versión {p['version']}. Software y base de datos. " + (f"https://doi.org/{p['doi']}" if p["doi"] else p["sitio"])
    cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    faltan = [f for f in ("README.md", "README.en.md") if any(t not in (ROOT / f).read_text(encoding="utf-8") for t in (cita, f"**{p['nombre']}**", p["orcid"]))]
    faltan += [f"CITATION.cff: {t}" for t in (f'version: "{p["version"]}"', f'title: "{p["titulo"]}"', f'url: "{p["sitio"]}"', f'orcid: "https://orcid.org/{p["orcid"]}"') + ((f'doi: {p["doi"]}',) if p["doi"] else ()) if t not in cff]
    check(not faltan, f"versión {p['version']}, igual en la web, CITATION.cff y los README" + (f"; no coincide: {faltan}" if faltan else ""))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")   # la consola de Windows (cp1252) no tiene «−»
    c1_estructura()
    c2_altitud_obras()
    c3_protologos()
    c4_citas()
    c5_conflictos_gbif()
    c5_relleno_y_cumbres()
    c6_nombres_cuestionados()
    c7_altitudes()
    c8_lectura_gbif()
    c9_claves_presencia()
    c10_municipios()
    c11_publicado()
    c12_coordenadas_y_redeterminaciones()
    c13_invasoras()
    c14_nombres_cuencas()
    c15_especies_gbif()
    c16_fichas()
    c17_ejemplares_etiqueta()
    c18_grupos()
    c19_nombres_posteriores()
    c20_endemismo_en_duda()
    c21_descripciones()
    c22_rasgos_fvg()
    c23_nombres_comunes()
    c24_areas_estudio()
    c25_formaciones()
    c26_conservacion()
    c27_catalogo_impreso()
    c28_paginas_obras()
    c29_readme()
    c30_version()
    c31_powo_posterior()
    print()
    if fallos:
        print(f"{len(fallos)} comprobaciones fallidas.")
        return 1
    print("Todas las comprobaciones correctas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
