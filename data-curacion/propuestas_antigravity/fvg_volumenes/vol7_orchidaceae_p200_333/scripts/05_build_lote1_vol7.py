"""
05_build_lote1_vol7.py
Genera todos los archivos curados del Lote 1 de la Tarea 13 (fvg_volumenes):
  - flora_guayana_vol7_2003.csv
  - lugares_nuevos.csv
  - dudas.csv
  - control_generos.csv
  - flora_guayana_vol7_2003_ficha.md

Reglas estrictas aplicadas:
  - Solo estados AM, BO y DA (una fila por especie, estado y lugar).
  - Reutiliza códigos de data-curacion/lugares_obras.csv (flora_guayana_vol*)
    SOLO si coinciden nombre Y estado.
  - Los lugares nuevos van a lugares_nuevos.csv (sin centroides; solo se propone
    punto si varias etiquetas de GBIF confirman ese sitio concreto; de lo contrario
    queda 'sin situar').
  - Autor añadido SOLO a los 3 homónimos confirmados en WCVP (>1 accepted_plant_name_id).
  - Ninguna especie de la introducción histórica (pp. 200-229), ningún 'auct. non',
    'sensu', sinónimo, 'expected', 'sp.', 'aff.', 'cf.' ni especie solo fuera de Venezuela.
"""
import collections
import csv
import pathlib
import re
import sys
import unicodedata

BASE = pathlib.Path(r"C:\proyectos\portal_web_flora_venezuela")
LOTE_DIR = BASE / "data-curacion" / "propuestas_antigravity" / "fvg_volumenes" / "vol7_orchidaceae_p200_333"
sys.path.insert(0, str(LOTE_DIR / "scripts"))
import datos_lote1_vol7 as D

# Exact WCVP homonyms (>1 accepted_plant_name_id in data-wcvp/wcvp (3).zip)
WCVP_HOMONYMS = {
    "Cattleya violacea",
    "Coryanthes macrantha",
    "Cyclopogon cranichoides",
}

# Load curated FVG place codes by state from data-curacion/lugares_obras.csv
cur_by_state = collections.defaultdict(dict)  # st -> {code: row}
with open(BASE / "data-curacion" / "lugares_obras.csv", encoding="utf-8-sig") as f:
    for r in csv.DictReader(l for l in f if not l.lstrip().startswith("#") and l.strip()):
        if r["id_obra"].startswith("flora_guayana_vol"):
            cod = r["lugar"].strip()
            for st in re.findall(r"\b(AM|BO|DA)\b", r["estados"]):
                cur_by_state[st][cod] = r

# Explicit verified mappings to EXISTING codes in lugares_obras.csv (same state verified!)
EXPLICIT_EXISTING = {
    # AM
    ("AM", "Caño Piedra on Cerro Sipapo massif"): ("cano_piedra", "impreso Caño Piedra on Cerro Sipapo massif"),
    ("AM", "Caño Temi"): ("rio_temi", "impreso Caño Temi"),
    ("AM", "Caño Ucata southeast of Síquita"): ("cano_ucata", "impreso Caño Ucata southeast of Síquita"),
    ("AM", "Río Autana and its tributaries"): ("rio_autana", "impreso Río Autana and its tributaries"),
    ("AM", "road between Yavita and Maroa"): ("carretera_maroa_yavita", "impreso road between Yavita and Maroa"),
    ("AM", "basin of Brazo Casiquiare"): ("brazo_casiquiare", ""),
    ("AM", "Río Casiquiare"): ("rio_casiquiare", ""),
    ("AM", "basin of Río Casiquiare"): ("rio_casiquiare", ""),
    ("AM", "Río Casiquiare basin"): ("rio_casiquiare", ""),
    ("AM", "upper Río Orinoco"): ("rio_orinoco_amazonas", "impreso upper Río Orinoco"),
    ("AM", "upper Río Orinoco basin"): ("rio_orinoco_amazonas", "impreso upper Río Orinoco basin"),
    ("AM", "middle Río Orinoco"): ("rio_orinoco_amazonas", "impreso middle Río Orinoco"),
    ("AM", "Río Orinoco basin"): ("rio_orinoco_amazonas", ""),
    ("AM", "northwest of Yutajé"): ("yutaje", "impreso northwest of Yutajé"),
    # BO
    ("BO", "Cerro Marutaní"): ("serrania_marutani", "impreso Cerro Marutaní"),
    ("BO", "Macizo del Chimantá [Acopán-tepui]"): ("acopan_tepui", "impreso Macizo del Chimantá [Acopán-tepui]"),
    ("BO", "Macizo del Chimantá [Apacará-tepui]"): ("apacara_tepui", "impreso Macizo del Chimantá [Apacará-tepui]"),
    ("BO", "Macizo del Chimantá [Chimantá-tepui]"): ("chimanta_tepui", "impreso Macizo del Chimantá [Chimantá-tepui]"),
    ("BO", "Macizo del Chimantá [Toronó-tepui]"): ("torono_tepui", "impreso Macizo del Chimantá [Toronó-tepui]"),
    ("BO", "Represa Guri"): ("guri", "impreso Represa Guri"),
    ("BO", "Río El Toro"): ("rio_toro_bolivar", "impreso Río El Toro (BO)"),
    ("BO", "Serranía de Maigualida"): ("sierra_de_maigualida", "impreso Serranía de Maigualida"),
    ("BO", "basin of upper Río Caroní"): ("rio_caroni", "impreso basin of upper Río Caroní"),
    ("BO", "Serranía de Imataca"): ("serrania_de_imataca_bolivar", ""),
    ("BO", "base of Salto Ángel"): ("salto_angel", "impreso base of Salto Ángel"),
    ("BO", "southern Gran Sabana"): ("gran_sabana", "impreso southern Gran Sabana"),
    ("BO", "summit of Roraima-tepui"): ("roraima_tepui", ""),
    # DA
    ("DA", "Caño Atoiba north of Caño Araguao"): ("cano_atoiba", "impreso Caño Atoiba north of Caño Araguao"),
    ("DA", "Ibaruma near Río Cuyubini"): ("rio_ibaruma", "impreso Ibaruma near Río Cuyubini"),
    ("DA", "Río Araguao"): ("cano_araguao", "impreso Río Araguao"),
    ("DA", "Serranía de Imataca"): ("serrania_de_imataca_delta_amacuro", ""),
    ("DA", "Río Toro"): ("rio_toro", ""),
}

# Genuinely NEW places not in lugares_obras.csv for that state -> lugares_nuevos.csv
# key: (st, raw_place) -> (codigo, nombre_impreso, propuesta, fuente, nota)
NEW_PLACES_SPEC = {
    ("AM", "Caño Cabeza de Manteco"): (
        "cano_cabeza_de_manteco", "Caño Cabeza de Manteco",
        "punto 4.86, -67.49",
        "GBIF (F. J. Guánchez, Á. Fernández; 11 registros con coord. en afluente del Río Autana)",
        "Afluente del Río Autana; se descarta 5.87 (errata de 1° en un registro)."
    ),
    ("AM", "Caño Guachapana"): (
        "cano_guachapana", "Caño Guachapana",
        "punto 3.87, -67.08",
        "GBIF (O. Huber & S. Tillett, F. Guánchez, H. Rodríguez; 4 registros en Laja/caserío Guachapana)",
        "Atabapo, ~20 km río arriba de confluencia Orinoco-Ventuari."
    ),
    ("AM", "Caño Pasa"): (
        "cano_pasa", "Caño Pasa",
        "punto 5.06, -67.78",
        "GBIF (L. M. Campbell & G. A. Romero; 2 registros en Caño Pasa, vía Puerto Ayacucho-Samariapo)",
        "Atures, al este de la carretera Puerto Ayacucho-Samariapo hacia Cerro Sipapo."
    ),
    ("AM", "Raudal Rabipelado"): (
        "raudal_rabipelado", "Raudal Rabipelado",
        "punto 6.42, -67.42",
        "GBIF (A. Castillo S.; 12 registros en Río Cataniapo / Raudal Rabipelado)",
        "Río Cataniapo, Dpto. Atures."
    ),
    ("AM", "Raudal Remo on Río Siapa"): (
        "raudal_remo_rio_siapa", "Raudal Remo on Río Siapa",
        "sin situar",
        "sin pruebas en GBIF para Río Siapa",
        "No confundir con Raudal Remo en Atures/Autana (4.57, -67.30)."
    ),
    ("AM", "Río Cuntinamo"): (
        "rio_cuntinamo", "Río Cuntinamo",
        "sin situar",
        "GBIF (6 registros sin coordenadas)",
        "Río afluente del Padamo; requiere trazado de cuenca/río."
    ),
    ("AM", "Río Padamo at Raudal Caballete"): (
        "raudal_caballete_rio_padamo", "Río Padamo at Raudal Caballete",
        "sin situar",
        "sin registros con coordenadas en GBIF",
        "Raudal puntual sobre el Río Padamo sin coordenadas verificadas."
    ),
    ("AM", "upper Río Orinoco opposite Caño Pato"): (
        "cano_pato_alto_orinoco", "upper Río Orinoco opposite Caño Pato",
        "sin situar",
        "sin registros con coordenadas en GBIF",
        "Tramo del alto Orinoco frente a Caño Pato sin coordenadas verificadas."
    ),
    ("AM", "upper Río Yameduaka near Cerro Duida"): (
        "rio_yameduaka_cerro_duida", "upper Río Yameduaka near Cerro Duida",
        "punto 3.63, -65.47",
        "GBIF (R. L. Liesner; 12 registros en Río Yameduaka arriba, ladera Cerro Marahuaka/Duida)",
        "Atabapo, quebrada/río en el complejo Duida-Marahuaka."
    ),
    ("AM", "between Samariapo and San Fernando de Atabapo"): (
        "entre_samariapo_y_san_fernando_de_atabapo", "between Samariapo and San Fernando de Atabapo",
        "sin situar",
        "tramo extenso entre dos localidades",
        "Tramo fluvial/terrestre extenso (>100 km); no asignar centroide."
    ),
    ("AM", "between Solano and San Carlos de Río Negro"): (
        "entre_solano_y_san_carlos_de_rio_negro", "between Solano and San Carlos de Río Negro",
        "sin situar",
        "tramo entre dos localidades",
        "Tramo de carretera/bosque entre Solano y San Carlos de Río Negro; sin polígono."
    ),
    ("BO", "93 km south of El Dorado"): (
        "km_93_al_sur_de_el_dorado", "93 km south of El Dorado",
        "sin situar",
        "sin registros con coordenadas verificadas en GBIF para km 93 El Dorado",
        "Punto kilométrico carretera El Dorado-Santa Elena; sin coordenadas comprobadas."
    ),
    ("BO", "Campamento La Reforma-CVG"): (
        "campamento_la_reforma_cvg", "Campamento La Reforma-CVG",
        "sin situar",
        "GBIF (12 registros en Bolívar sin coordenadas)",
        "No confundir con la_reforma en Amazonas (AM). Campamento histórico CVG en Río Toro/Imataca (BO)."
    ),
    ("BO", "Caripo"): (
        "caripo", "Caripo",
        "sin situar",
        "sin registros con coordenadas en Bolívar",
        "No confundir con Caño Caripo en Amazonas (Alto Casiquiare, 3.08, -65.86)."
    ),
    ("BO", "Cerro Arimagua southeast of Báquiro"): (
        "cerro_arimagua", "Cerro Arimagua southeast of Báquiro",
        "punto 7.68, -62.98",
        "GBIF (E. Briceño, L. Tovar, A. Fernández; 3 registros en Cerro Arimagua, Mun. Raúl Leoni/Guri)",
        "Reserva de hierro cercana al embalse de Guri."
    ),
    ("BO", "Cerro Muribata"): (
        "cerro_muribata", "Cerro Muribata",
        "sin situar",
        "sin registros en GBIF",
        "Localidad sin coordenadas comprobadas."
    ),
    ("BO", "Cerro Murú near Aravinquén"): (
        "cerro_muru_aravinquen", "Cerro Murú near Aravinquén",
        "punto 5.26, -61.96",
        "GBIF (F. Cardona Puig; 6 registros en Cerro Murú, Gran Sabana)",
        "Cerro en la Gran Sabana."
    ),
    ("BO", "Chalimana rapids on upper Río Paragua"): (
        "rapidos_chalimana_rio_paragua", "Chalimana rapids on upper Río Paragua",
        "sin situar",
        "sin coordenadas verificadas sobre el Río Paragua",
        "Separado de Salto Chalimano en Río Paramichi para no confundir dos cuencas."
    ),
    ("BO", "Salto Chalimano on Río Paramichi"): (
        "salto_chalimano", "Salto Chalimano on Río Paramichi",
        "punto 4.03, -62.97",
        "GBIF (J. A. Steyermark; 12 registros en Salto de Chalimano, Río Paramichi)",
        "18 km al norte de la frontera venezolano-brasileña sobre Río Paramichi."
    ),
    ("BO", "Distrito Cedeño"): (
        "distrito_cedeno", "Distrito Cedeño",
        "sin situar",
        "división administrativa extensa",
        "División político-administrativa amplia (Municipio Cedeño); nunca usar centroide."
    ),
    ("BO", "Jaua-Sarisariñama massif"): (
        "jaua_sarisarinama", "Jaua-Sarisariñama massif",
        "sin situar",
        "macizo compuesto por Cerro Jaua y Cerro Sarisariñama (ya en lugares_obras.csv)",
        "Propuesta: unión de polígonos cerro_jaua + cerro_sarisarinama; sin centroide."
    ),
    ("BO", "La Escalera to Cerro Venamo region"): (
        "la_escalera_cerro_venamo", "La Escalera to Cerro Venamo region",
        "sin situar",
        "región entre la_escalera y cerro_venamo (ambos en lugares_obras.csv)",
        "Corredor Sierra de Lema / La Escalera–Cerro Venamo citado en 19 especies; sin centroide."
    ),
    ("BO", "Río Aonda on Auyán-tepui"): (
        "rio_aonda_auyan_tepui", "Río Aonda on Auyán-tepui",
        "punto 5.97, -62.65",
        "GBIF (F. A. Michelangeli; 7 registros en Valle/Río Aonda, sector NW de Auyán-tepui)",
        "Sector noroccidental del Auyán-tepui."
    ),
    ("BO", "Río Churún near Guarimba"): (
        "rio_churun_guarimba", "Río Churún near Guarimba",
        "sin situar",
        "registros GBIF de Río Churún corresponden a la cumbre de Auyán-tepui (>1600 m), no a Guarimba (500-600 m)",
        "Sin coordenadas verificadas para el tramo bajo cerca de Guarimba."
    ),
    ("BO", "Río Maurak headwaters near El Paují"): (
        "rio_maurak_el_pauji", "Río Maurak headwaters near El Paují",
        "sin situar",
        "GBIF muestra coordenadas contradictorias (5.43, -61.58 vs 4.58, -61.18)",
        "Discrepancia de ~100 km entre etiquetas GBIF; en la duda, sin situar."
    ),
    ("BO", "Río Uiri-yuk in Río Cuyuní basin"): (
        "rio_uiri_yuk", "Río Uiri-yuk in Río Cuyuní basin",
        "sin situar",
        "GBIF (12 registros sin coordenadas en cuenca del Río Cuyuní)",
        "Afluente de la cuenca alta del Río Cuyuní; sin coordenadas comprobadas."
    ),
    ("BO", "between El Dorado and Santa Elena de Uairén"): (
        "entre_el_dorado_y_santa_elena_de_uairen", "between El Dorado and Santa Elena de Uairén",
        "sin situar",
        "tramo de carretera extenso (~300 km)",
        "Tramo extenso; nunca usar centroide."
    ),
    ("BO", "between El Pao and San Félix"): (
        "entre_el_pao_y_san_felix", "between El Pao and San Félix",
        "sin situar",
        "tramo de carretera entre El Pao y San Félix",
        "Tramo entre dos localidades; sin polígono."
    ),
    ("BO", "between Río Icabarú and Uaiparú"): (
        "entre_rio_icabaru_y_uaiparu", "between Río Icabarú and Uaiparú",
        "sin situar",
        "tramo entre dos localidades",
        "Zona entre Río Icabarú y Uaiparú; sin centroide."
    ),
    ("DA", "Agua Muerta"): (
        "agua_muerta", "Agua Muerta",
        "sin situar",
        "GBIF (1 registro en Delta Amacuro sin coordenadas)",
        "Localidad de Delta Amacuro sin coordenadas verificadas."
    ),
}

def slug_norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"^(near|around|summit of|base of|headwaters of|basin of|upper|lower|middle|southern|northern|eastern|western|southwest of|northwest of)\s+", "", s.strip())
    s = re.sub(r"\s+basin$", "", s)
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s

def resolve_place(st, raw_place):
    if not raw_place:
        return "", ""
    if (st, raw_place) in EXPLICIT_EXISTING:
        cod, extra = EXPLICIT_EXISTING[(st, raw_place)]
        assert cod in cur_by_state[st], f"ERROR: {cod} no esta en lugares_obras.csv para {st}!"
        return cod, extra
    if (st, raw_place) in NEW_PLACES_SPEC:
        cod = NEW_PLACES_SPEC[(st, raw_place)][0]
        return cod, ""
    sn = slug_norm(raw_place)
    if sn in cur_by_state[st]:
        return sn, ""
    st_suf = {"AM": "amazonas", "BO": "bolivar", "DA": "delta_amacuro"}[st]
    if f"{sn}_{st_suf}" in cur_by_state[st]:
        return f"{sn}_{st_suf}", ""
    raise ValueError(f"Lugar NO resuelto: ({st!r}, {raw_place!r}) slug={sn!r}")

# Build CSV rows + collect new place metadata + genus counts
csv_rows = []
seen_keys = set()
filas_by_gen = collections.Counter()
new_place_usage = collections.defaultdict(lambda: {"pages": set(), "taxa": []})
mapped_log = {}

for pag, tn, auth, amin, amax, dists, nota_sp in D.TAXA:
    taxon_out = f"{tn} {auth}".strip() if tn in WCVP_HOMONYMS else tn
    gen = tn.split()[0]
    for st, raw_pl, nota_pl in dists:
        cod, nota_map = resolve_place(st, raw_pl)
        if raw_pl:
            mapped_log[(st, raw_pl)] = cod
        if (st, raw_pl) in NEW_PLACES_SPEC:
            new_place_usage[(st, raw_pl)]["pages"].add(pag)
            if taxon_out not in new_place_usage[(st, raw_pl)]["taxa"]:
                new_place_usage[(st, raw_pl)]["taxa"].append(taxon_out)
        notes = [x for x in (nota_sp, nota_pl, nota_map) if x]
        nota_final = "; ".join(dict.fromkeys(notes))
        key = (taxon_out, st, cod)
        if key in seen_keys:
            # Merge note if same taxon+state+code occurred via two raw strings
            for r in csv_rows:
                if (r["taxon_impreso"], r["estados"], r["lugar"]) == key:
                    if nota_final and nota_final not in r["nota"]:
                        r["nota"] = (r["nota"] + "; " + nota_final).strip("; ")
            continue
        seen_keys.add(key)
        filas_by_gen[gen] += 1
        csv_rows.append({
            "pagina_pdf": str(pag),
            "taxon_impreso": taxon_out,
            "estados": st,
            "lugar": cod,
            "alt_min": "" if amin is None else str(amin),
            "alt_max": "" if amax is None else str(amax),
            "familia": "Orchidaceae",
            "nota": nota_final,
        })

# 1. Write flora_guayana_vol7_2003.csv
csv_path = LOTE_DIR / "flora_guayana_vol7_2003.csv"
with open(csv_path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["pagina_pdf", "taxon_impreso", "estados", "lugar", "alt_min", "alt_max", "familia", "nota"])
    w.writeheader()
    w.writerows(csv_rows)

# 2. Write lugares_nuevos.csv
lug_rows = []
for (st, raw_pl), (cod, nom_imp, prop, fuente, nota) in sorted(NEW_PLACES_SPEC.items(), key=lambda x: (x[1][0], x[0][0])):
    u = new_place_usage[(st, raw_pl)]
    if not u["taxa"]:
        continue
    pags = ",".join(str(p) for p in sorted(u["pages"]))
    lug_rows.append({
        "codigo": cod,
        "nombre_impreso": nom_imp,
        "estado": st,
        "pagina": pags,
        "especies": str(len(u["taxa"])),
        "propuesta": prop,
        "fuente": fuente,
        "nota": nota,
    })

with open(LOTE_DIR / "lugares_nuevos.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["codigo", "nombre_impreso", "estado", "pagina", "especies", "propuesta", "fuente", "nota"])
    w.writeheader()
    w.writerows(lug_rows)

# 3. Write control_generos.csv
ctrl_rows = []
for gnum, gen, en_clave, numeradas, total_imp, diff_txt in D.GENEROS_CONTROL:
    ctrl_rows.append({
        "familia": "Orchidaceae",
        "genero": gen,
        "en_clave": str(en_clave),
        "numeradas": str(numeradas),
        "total_impreso": str(total_imp),
        "filas": str(filas_by_gen[gen]),
        "diferencia": diff_txt,
    })

with open(LOTE_DIR / "control_generos.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["familia", "genero", "en_clave", "numeradas", "total_impreso", "filas", "diferencia"])
    w.writeheader()
    w.writerows(ctrl_rows)

# 4. Write dudas.csv (all genuine taxonomic/editorial/geographical/WCVP notes & exclusions)
DUDAS_ROWS = [
    ("232", "Aganisia pulchella",
     "La nota del libro menciona una planta con inflorescencia vieja en Caño Ucata (AM) que encaja con la descripción, sin confirmación plena.",
     "Se incluyen solo las 4 localidades confirmadas de Bolívar y se anota la mención de Caño Ucata en 'nota'."),
    ("237", "Baskervilla colombiana",
     "El libro advierte que el material venezolano podría representar una especie aún no descrita.",
     "Se mantiene la fila de BO (macizo_del_chimanta) con la advertencia en 'nota'."),
    ("244", "Brachionidium julianii",
     "Ortografía impresa con doble 'i' final; en WCVP aparece como Brachionidium juliani.",
     "Se conserva la ortografía literal del libro sin corregirla."),
    ("244", "Brachionidium renzii",
     "El libro la menciona en la introducción de Brachionidium como casi segura en el área (conocida del lado guyanés de Roraima-tepui).",
     "Excluida del CSV por especie esperada y documentada en control_generos.csv."),
    ("253", "Bulbophyllum kegelii; B. aristatum; B. bracteolatum",
     "El libro las cita en la introducción de Bulbophyllum como especies esperadas en el área de la flora.",
     "Excluidas del CSV por regla de especies 'expected' y documentadas en control_generos.csv."),
    ("254", "Bulbophyllum geraense",
     "El libro indica que se conoce en el área de un único ejemplar posiblemente mal determinado.",
     "Se incluye la fila de BO (roraima_tepui) dejando constancia de la reserva en 'nota'."),
    ("258", "Campylocentrum nataliae",
     "Nombre no encontrado literalmente en WCVP (wcvp_names.csv).",
     "Se conserva la ortografía literal impresa en el libro (p. 258) sin corregirla."),
    ("262", "Catasetum bicallosum",
     "El libro no imprime rango altitudinal; conocida solo del tipo del alto Río Orinoco.",
     "Se deja alt_min y alt_max vacíos y se registra AM (rio_orinoco_amazonas) con 'nota'."),
    ("264", "Catasetum ×roseo-album",
     "Ortografía impresa con guion y sin espacio tras ×; en WCVP aparece como Catasetum × roseoalbum.",
     "Se conserva la ortografía literal del libro sin corregirla."),
    ("270", "Cattleya eldorado",
     "El libro la menciona como probable/esperada cerca de la frontera con Brasil.",
     "Excluida del CSV por ser especie esperada y documentada en control_generos.csv."),
    ("279", "Cleistes lepida",
     "El libro advierte que las colecciones venezolanas podrían representar una especie diferente.",
     "Se mantiene la fila de BO (torono_tepui) con la advertencia en 'nota'."),
    ("281", "Clowesia warczewiczii",
     "Ortografía impresa con 'c' (warczewiczii); en WCVP figura como Clowesia warczewitzii.",
     "Se conserva la ortografía literal del libro sin corregirla."),
    ("291", "Cryptocentrum peruvianum subsp. peruvianum",
     "WCVP registra la especie sin el autónimo subespecífico; el libro trata solo esta subespecie en Venezuela.",
     "Se mantiene el nombre subespecífico literal del libro y no se crea fila redundante para la especie."),
    ("291", "Cyclopogon (3.ª especie estéril)",
     "Los autores mencionan material vivo estéril no identificado cerca de la base del Cerro Marahuaka.",
     "Excluido del CSV por no estar determinado a especie y documentado en control_generos.csv."),
    ("294", "Cycnoches chlorochilon",
     "El libro menciona polinarios atribuibles a esta especie en abejas Eulaema cingulata en Río Cataniapo (AM), sin ejemplar vegetal.",
     "Se incluye solo BO (rio_cuchivero) y se anota la observación de polinarios en 'nota'."),
    ("295", "Cycnoches lusiae",
     "El libro no imprime altitud y solo cita 'Bolívar (Distrito Cedeño)'.",
     "Se deja alt_min y alt_max vacíos y se asigna lugar 'distrito_cedeno' (sin situar en lugares_nuevos.csv; sin centroide)."),
    ("295", "Cycnoches thurstonorum",
     "Ortografía impresa 'thurstonorum' (en WCVP: Cycnoches thurstonii) y determinación tentativa según el libro.",
     "Se conserva la ortografía literal del libro y se anota la reserva en 'nota'."),
    ("304", "Dichaea tachirensis",
     "Incluida por el libro con base en Dunsterville & Garay (1979); los autores indican que no vieron material del área.",
     "Se incluye la fila de AM (cerro_marahuaka) dejando constancia en 'nota'."),
    ("313", "Elleanthus gracilis",
     "El libro incluye el material de San Carlos de Río Negro (ca. 100 m) con reserva por estar en mal estado y fuera de bosque nublado.",
     "Se incluye la fila de AM (san_carlos_de_rio_negro) con la reserva explícita en 'nota'."),
    ("315", "Elleanthus malpighiiflorus",
     "El libro indica 'Known only from the Brazilian side of Sierra de la Neblina' (2300-2400 m).",
     "Excluida del CSV de Venezuela y documentada en control_generos.csv."),
    ("320", "Encyclia diurna",
     "El libro señala que el material del área casi con certeza pertenece a otra especie distinta a la Cordillera de la Costa.",
     "Se incluye la fila de BO (serrania_de_imataca_bolivar) con la advertencia en 'nota'."),
    ("321", "Encyclia ivonae",
     "Ortografía impresa 'ivonae' (en WCVP figura como Encyclia ivoniae).",
     "Se conserva la ortografía literal del libro sin corregirla."),
    ("333", "Epidendrum althausenii",
     "El tratamiento comienza al final de la p. 333 (última página del PDF parte 1) y su distribución continúa en la p. 334 (parte 2).",
     "Excluida del Lote 1 para procesarse completa en el Lote 2; documentada en control_generos.csv e INFORME.md."),
]

with open(LOTE_DIR / "dudas.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["pagina", "taxon", "que_pasa", "que_se_hizo"])
    w.writeheader()
    for p, t, qp, qh in DUDAS_ROWS:
        w.writerow({"pagina": p, "taxon": t, "que_pasa": qp, "que_se_hizo": qh})

# 5. Write flora_guayana_vol7_2003_ficha.md
ficha_md = """# Ficha de obra — Flora of the Venezuelan Guayana, Vol. 7 (Lote 1: Orchidaceae pp. 200–333)

- **id_obra:** `flora_guayana_vol7_2003` (tramo Lote 1: Orchidaceae, géneros 1–50)
- **Cita completa:** Berry, P. E., Yatskievych, K. & Holst, B. K. (eds.). 2003. *Flora of the Venezuelan Guayana*, Vol. 7: Myrtaceae–Plumbaginaceae. Missouri Botanical Garden Press, St. Louis. (Familia Orchidaceae, pp. 200–619; autores principales G. Carnevali, I. M. Ramírez-Morillo, G. A. Romero-González, C. A. Vargas y E. Foldats).
- **Archivo fuente procesado:** `data-fuentes/biblioteca_referencia/flora_venezuelan_guayana/FVG_t7_parte01_p333.pdf` (126 imágenes, páginas impresas 200–333).
- **Cobertura geográfica:** Guayana venezolana exclusivamente — estados Amazonas (`AM`), Bolívar (`BO`) y Delta Amacuro (`DA`). Se ignoran los estados venezolanos fuera del área de la flora y los demás países.
- **Páginas no presentes en el PDF (5 saltos internos, todos láminas de figuras sin texto):** p. 252, pp. 266–268, p. 286, p. 314 y pp. 322–323.
- **Secciones excluidas:** Introducción histórica de Orchidaceae, morfología y clave de géneros (pp. 200–229); sinónimos heterotípicos, citas `auct. non` / `sensu`; especies esperadas (`expected`) o solo de fuera de Venezuela (*Elleanthus malpighiiflorus*, p. 315, lado brasileño de Sierra de la Neblina); tratamiento cortado de *Epidendrum althausenii* (inicia en p. 333, distribución en p. 334 del Lote 2).
- **Criterios de transcripción:**
  - `pagina_pdf` almacena el número de página impresa del volumen (230–333), siguiendo `flora_guayana_vol5_1999.csv`.
  - Una fila por especie, estado y lugar; cuando el libro indica «widespread» o un cuadrante amplio del estado sin localidad concreta, `lugar` queda vacío.
  - Los códigos de `lugar` reutilizan `data-curacion/lugares_obras.csv` (`flora_guayana_vol*`) únicamente cuando coinciden nombre y estado; los lugares no existentes se declaran en `lugares_nuevos.csv` sin centroides y sin afinar localidades de orquídeas más allá de lo impreso.
  - Se conserva la ortografía literal impresa en la obra; solo se añade autor a los 3 homónimos confirmados en WCVP (*Cattleya violacea*, *Coryanthes macrantha*, *Cyclopogon cranichoides*).
"""
(LOTE_DIR / "flora_guayana_vol7_2003_ficha.md").write_text(ficha_md, encoding="utf-8")

print(f"Generado: {len(csv_rows)} filas | {len(D.TAXA)} taxones | {len(D.GENEROS_CONTROL)} generos | {len(lug_rows)} lugares nuevos | {len(DUDAS_ROWS)} dudas")
print("Desglose estados:", dict(collections.Counter(r["estados"] for r in csv_rows)))
print(f"Lugares existentes reutilizados: {len({c for (_, _), c in mapped_log.items() if c not in {x['codigo'] for x in lug_rows}})}")
print(f"Lugares nuevos en lugares_nuevos.csv: {len(lug_rows)} (con punto propuesto: {sum(1 for x in lug_rows if x['propuesta'].startswith('punto'))}, sin situar: {sum(1 for x in lug_rows if x['propuesta']=='sin situar')})")
