"""
02_build_lote2_vol7.py
Genera todos los archivos curados del Lote 2 de la Tarea 13 (fvg_volumenes):
  - flora_guayana_vol7_2003.csv (pp. 334-445, Orchidaceae: 50. Epidendrum .. 87. Maxillaria)
  - lugares_nuevos.csv (solo lugares nuevos del Lote 2; reutiliza códigos de lugares_obras.csv
    y de vol7_orchidaceae_p200_333/lugares_nuevos.csv sin repetirlos)
  - dudas.csv
  - control_generos.csv
  - flora_guayana_vol7_2003_ficha.md

Aplica los 5 puntos de la «Revisión del lote 1»:
  1. Controla Epidendrum contra la clave de pp. 326-333 e incluye E. althausenii (pp. 333-334).
  2. Reutiliza los códigos de lugares_nuevos.csv del lote 1 sin repetirlos.
  3. Documenta la unión de Salto de Chalimano / rápidos Chalimana (en puntos_lote1.csv e INFORME.md).
  4. Declara composición de macizos compuestos (jaua_sarisarinama = cerro_jaua + cerro_sarisarinama).
  5. En cada punto propuesto incluye gbifID de >=2 etiquetas, distancia entre ellas (km) y altitud (m).
"""
import collections
import csv
import pathlib
import re
import sys
import unicodedata

BASE = pathlib.Path(r"C:\proyectos\portal_web_flora_venezuela")
L1_DIR = BASE / "data-curacion" / "propuestas_antigravity" / "fvg_volumenes" / "vol7_orchidaceae_p200_333"
L2_DIR = BASE / "data-curacion" / "propuestas_antigravity" / "fvg_volumenes" / "vol7_orchidaceae_p334_445"
sys.path.insert(0, str(L2_DIR / "scripts"))
import datos_lote2_vol7 as D

# Exact WCVP homonyms (>1 accepted_plant_name_id in data-wcvp/wcvp (3).zip)
WCVP_HOMONYMS = {
    "Epidendrum anceps",
    "Epidendrum leucochilum",
    "Epidendrum prostratum",
    "Epidendrum ramosum",
    "Epidendrum rigidum",
    "Epidendrum schlimii",
    "Maxillaria acutifolia",
    "Maxillaria stenophylla",
}

# Load curated FVG place codes by state from data-curacion/lugares_obras.csv
cur_by_state = collections.defaultdict(set)
with open(BASE / "data-curacion" / "lugares_obras.csv", encoding="utf-8-sig") as f:
    for r in csv.DictReader(l for l in f if not l.lstrip().startswith("#") and l.strip()):
        if r["id_obra"].startswith("flora_guayana_vol"):
            cod = r["lugar"].strip()
            for st in re.findall(r"\b(AM|BO|DA)\b", r["estados"]):
                cur_by_state[st].add(cod)

# Load Lot 1 lugares_nuevos.csv codes by state (to REUSE without duplicating!)
l1_by_state = collections.defaultdict(set)
with open(L1_DIR / "lugares_nuevos.csv", encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        l1_by_state[r["estado"].strip()].add(r["codigo"].strip())

# Explicit verified mappings to EXISTING codes in lugares_obras.csv or Lot 1 lugares_nuevos.csv (same state!)
EXPLICIT_REUSE = {
    # AM — lugares_obras.csv
    ("AM", "Caño Majagua tributary of Río Parucito"): ("cano_majagua", "impreso Caño Majagua tributary of Río Parucito"),
    ("AM", "Caño Ucata southeast of Síquita"): ("cano_ucata", "impreso Caño Ucata southeast of Síquita"),
    ("AM", "Río Iguapo"): ("cano_iguapo", "impreso Río Iguapo"),
    ("AM", "San Carlos"): ("san_carlos_de_rio_negro", "impreso San Carlos"),
    ("AM", "San Juan de Ucata south of Río Guayapo"): ("san_juan_de_ucata", "impreso San Juan de Ucata south of Río Guayapo"),
    ("AM", "Santa Bárbara del Orinoco"): ("santa_barbara", "impreso Santa Bárbara del Orinoco"),
    ("AM", "near Santa Bárbara del Orinoco"): ("santa_barbara", "impreso near Santa Bárbara del Orinoco"),
    ("AM", "Serranía de la Neblina"): ("sierra_de_la_neblina", "impreso Serranía de la Neblina"),
    ("AM", "Yavita to Maroa road"): ("carretera_maroa_yavita", "impreso Yavita to Maroa road"),
    ("AM", "Yavita-Maroa road"): ("carretera_maroa_yavita", "impreso Yavita-Maroa road"),
    ("AM", "road between Yavita and Maroa"): ("carretera_maroa_yavita", "impreso road between Yavita and Maroa"),
    ("AM", "upper Río Orinoco"): ("rio_orinoco_amazonas", "impreso upper Río Orinoco"),
    # AM — Lot 1 lugares_nuevos.csv
    ("AM", "Río Cuntinamo"): ("rio_cuntinamo", ""),
    # BO — lugares_obras.csv
    ("BO", "Cerro Guacamaya"): ("cerro_la_guacamaya", "impreso Cerro Guacamaya"),
    ("BO", "Cerro Kukenán"): ("kukenan_tepui", "impreso Cerro Kukenán"),
    ("BO", "Cerro Uaipán"): ("uaipan_tepui", "impreso Cerro Uaipán"),
    ("BO", "Macizo del Chimantá [Abacapá-tepui]"): ("abacapa_tepui", "impreso Macizo del Chimantá [Abacapá-tepui]"),
    ("BO", "Macizo del Chimantá [Acopán-tepui]"): ("acopan_tepui", "impreso Macizo del Chimantá [Acopán-tepui]"),
    ("BO", "Macizo del Chimantá [Amurí-tepui]"): ("amuri_tepui", "impreso Macizo del Chimantá [Amurí-tepui]"),
    ("BO", "Macizo del Chimantá [Apacará-tepui]"): ("apacara_tepui", "impreso Macizo del Chimantá [Apacará-tepui]"),
    ("BO", "Macizo del Chimantá [Toronó-tepui]"): ("torono_tepui", "impreso Macizo del Chimantá [Toronó-tepui]"),
    ("BO", "near Caicara del Orinoco"): ("caicara", "impreso near Caicara del Orinoco"),
    ("BO", "near Santa Teresita de Kavanayén"): ("kavanayen", "impreso near Santa Teresita de Kavanayén"),
    ("BO", "tributary of Río Carrao"): ("rio_carrao", "impreso tributary of Río Carrao"),
    ("BO", "tributary of Río Kukenán"): ("rio_kukenan", "impreso tributary of Río Kukenán"),
    ("BO", "Río Toro"): ("rio_toro_bolivar", "impreso Río Toro (BO)"),
    ("BO", "Serranía de Imataca"): ("serrania_de_imataca_bolivar", ""),
    # BO — Lot 1 lugares_nuevos.csv (reutilizados sin repetirlos!)
    ("BO", "Jaua-Sarisariñama massif"): ("jaua_sarisarinama", ""),
    ("BO", "La Escalera to Cerro Venamo region"): ("la_escalera_cerro_venamo", ""),
    ("BO", "La Escalera-Cerro Venamo general zone"): ("la_escalera_cerro_venamo", "impreso La Escalera-Cerro Venamo general zone"),
    ("BO", "Río Aonda on Auyán-tepui"): ("rio_aonda_auyan_tepui", ""),
    ("BO", "Río Churún near Guarimba"): ("rio_churun_guarimba", ""),
    # DA — lugares_obras.csv
    ("DA", "Caño Acoimo near Río Orocoima"): ("cano_acoima", "impreso Caño Acoimo near Río Orocoima"),
    ("DA", "Caño Simoina west of Isla Cocuina"): ("cano_simoina", "impreso Caño Simoina west of Isla Cocuina"),
    ("DA", "Cuyubini"): ("rio_cuyubini_delta_amacuro", "impreso Cuyubini"),
    ("DA", "Güiniquina"): ("cano_guiniquina", "impreso Güiniquina"),
    ("DA", "Serranía de Imataca"): ("serrania_de_imataca_delta_amacuro", ""),
}

# Genuinely NEW places in Lot 2 (NOT in lugares_obras.csv and NOT in Lot 1 lugares_nuevos.csv!)
# Every proposed point includes gbifID of >=2 labels, distance (km), and altitude (m).
NEW_PLACES_L2 = {
    # AM
    ("AM", "30 km north of Puerto Ayacucho"): (
        "30_km_al_norte_de_puerto_ayacucho", "30 km north of Puerto Ayacucho",
        "sin situar",
        "GBIF: gbifID=1931336977 (5.80,-67.33, 80 m) vs gbifID=1928759680 (5.83,-67.50, 80 m); dist 19.1 km",
        "Referencia de distancia vial con dos sectores separados 19 km (Rincones de Chacorro vs Caño Galípero); sin situar."
    ),
    ("AM", "Caño Manapiare"): (
        "cano_manapiare", "Caño Manapiare",
        "sin situar",
        "sin registros con coordenadas en GBIF para Caño Manapiare",
        "No confundir con Río Manapiare (AM), Río Maniapure (BO) ni Manapire (GU)."
    ),
    ("AM", "Laja Budare on Río Temi"): (
        "laja_budare_rio_temi", "Laja Budare on Río Temi",
        "punto 2.87, -67.31",
        "GBIF: gbifID=1928837198 (P. E. Berry #6196, 2.87083,-67.31667, 115 m) y gbifID=1042480940 (M. Hopkins #5681, 2.88194,-67.31000, GPS); dist 1.44 km; alt 100-115 m",
        "Margen sur del alto Río Temi, Budare; compatible con Epidendrum apuahuense (100-200 m)."
    ),
    ("AM", "Mawishiña on upper Río Cunucunuma"): (
        "mawishina_rio_cunucunuma", "Mawishiña on upper Río Cunucunuma",
        "sin situar",
        "sin registros en GBIF",
        "Localidad sobre el alto Río Cunucunuma sin coordenadas comprobadas."
    ),
    ("AM", "Misión Río Mavaca"): (
        "mision_rio_mavaca", "Misión Río Mavaca",
        "punto 2.43, -65.12",
        "GBIF: gbifID=2382932950 (B. G. Stergios #14862, 2.43,-65.12, 185 m) y gbifID=1927978943 (B. G. Stergios #14981, 2.43333,-65.11667, 185 m); dist 0.52 km; alt 185 m",
        "Bajo Mavaca; compatible con Maxillaria pauciflora (200-300 m). (Otras picas de Stergios a 1.97,-65.10 están 51 km al S a 215 m)."
    ),
    ("AM", "Paso de Ganado"): (
        "paso_de_ganado", "Paso de Ganado",
        "sin situar",
        "sin registros en GBIF",
        "Localidad de Amazonas sin coordenadas verificadas."
    ),
    ("AM", "Río Culebra"): (
        "rio_culebra", "Río Culebra",
        "sin situar",
        "GBIF muestra homónimos separados 361 km: Balneario Culebra en Cataniapo (6.42,-67.42, 37 m) vs Caño Culebra en Cerro Duida (3.60,-65.80, 1550 m)",
        "Homónimo ambiguo; en la duda, sin situar."
    ),
    ("AM", "Río Orinoco at Munduapo"): (
        "munduapo_rio_orinoco", "Río Orinoco at Munduapo",
        "punto 4.88, -67.78",
        "GBIF: gbifID=2447358880 (O. Huber #3146, 4.88,-67.78, 90 m) y gbifID=4061920305 (O. Huber #3160, 4.88333,-67.78333, 90 m); dist 0.52 km; alt 90 m",
        "Caserío Munduapo, ~20 km al S de boca del Río Sipapo; compatible con Epidendrum sertorum (100-200 m)."
    ),
    ("AM", "Río Orinoco at Raudal Monserrat"): (
        "raudal_monserrat_rio_orinoco", "Río Orinoco at Raudal Monserrat",
        "sin situar",
        "sin registros en GBIF",
        "Raudal sobre el Río Orinoco sin coordenadas verificadas."
    ),
    ("AM", "Río Pavones"): (
        "rio_pavones", "Río Pavones",
        "sin situar",
        "sin registros en GBIF",
        "Río de Amazonas sin coordenadas verificadas."
    ),
    ("AM", "Río Yutajé"): (
        "rio_yutaje", "Río Yutajé",
        "punto 5.62, -66.13",
        "GBIF: gbifID=2452832878 (J. A. Steyermark #123660, 5.61667,-66.13333, 150 m) y gbifID=4603424659 (B. Milano #17, 5.61417,-66.11611, 110 m); dist 1.93 km; alt 110-150 m",
        "Base del Cerro Yutajé a lo largo del Río Yutajé; compatible con Epidendrum norae (50-200 m)."
    ),
    ("AM", "San Felipe"): (
        "san_felipe_amazonas", "San Felipe",
        "sin situar",
        "GBIF: gbifID=1929975447 y gbifID=4061596155 (G. Carnevali, 4.50,-67.50, 95 m) redondeadas al medio grado",
        "Coordenada redondeada al medio grado (4.50,-67.50); descartada como punto por regla anti-redondeo (no confundir con San Felipe, Yaracuy)."
    ),
    ("AM", "between La Esmeralda and Ocamo"): (
        "entre_la_esmeralda_y_ocamo", "between La Esmeralda and Ocamo",
        "sin situar",
        "tramo fluvial extenso entre dos localidades",
        "Tramo del alto Orinoco entre La Esmeralda y Ocamo; nunca asignar centroide."
    ),
    # BO
    ("BO", "Cabruta in Río Parguaza area"): (
        "cabruta_rio_parguaza", "Cabruta in Río Parguaza area",
        "sin situar",
        "registros GBIF de Cabruta pertenecen al estado Guárico (margen norte del Orinoco)",
        "Sin coordenadas verificadas en la margen de Bolívar (área del Río Parguaza)."
    ),
    ("BO", "Cerro Tonoro"): (
        "cerro_tonoro", "Cerro Tonoro",
        "punto 6.02, -63.54",
        "GBIF: gbifID=1456309559 (F. Cardona Puig #858, 6.01,-63.56, 700 m) y gbifID=1322811664 (F. Cardona #847, 6.02677,-63.52700, 700 m); dist 4.10 km; alt 700 m",
        "Alto Río Paragua, Cerro Tonoro; compatible con Hexisea imbricata (200-1300 m)."
    ),
    ("BO", "El Dorado to Cerro Venamo"): (
        "entre_el_dorado_y_cerro_venamo", "El Dorado to Cerro Venamo",
        "sin situar",
        "tramo extenso entre el_dorado y cerro_venamo",
        "Tramo vial/boscoso extenso (>90 km); sin centroide."
    ),
    ("BO", "Las Pavas falls at Río Caura"): (
        "salto_las_pavas_rio_caura", "Las Pavas falls at Río Caura",
        "punto 6.23, -64.42",
        "GBIF: gbifID=1928842405 (G. Morillo #9156, 6.27,-64.45, 230 m) y gbifID=2012811926 (R. L. Liesner #13932, 6.23,-64.40, 240 m); dist 7.09 km; alt 230-240 m",
        "Sector Las Pavas / Salto Pará en Río Caura; compatible con Epidendrum caurense (ca. 300 m)."
    ),
    ("BO", "Luepa to Cerro Venamo"): (
        "entre_luepa_y_cerro_venamo", "Luepa to Cerro Venamo",
        "sin situar",
        "tramo extenso entre luepa y cerro_venamo",
        "Tramo de la Gran Sabana/Sierra de Lema; sin centroide."
    ),
    ("BO", "Río Cachimi"): (
        "rio_cachimi", "Río Cachimi",
        "sin situar",
        "sin registros en GBIF",
        "Río de Bolívar sin coordenadas verificadas."
    ),
    ("BO", "Río Carapo"): (
        "rio_carapo", "Río Carapo",
        "sin situar",
        "GBIF (gbifID=1929800163, 5.7344,-63.6856) corresponde a la cumbre de Cerro Guaiquinima (750-900 m), incompatible con Epidendrum flexuosum (0-500 m)",
        "Altitud incompatible con el tramo bajo citado para E. flexuosum; sin situar."
    ),
    ("BO", "Río Chibau in Río Chicanán basin"): (
        "rio_chibau", "Río Chibau in Río Chicanán basin",
        "punto 6.31, -61.81",
        "GBIF: gbifID=1456201811 (B. Maguire & J. Steyermark #53549, 6.31,-61.81, 100 m) y gbifID=1456204354 (B. Maguire & J. Steyermark #53527, 6.31,-61.81, 100 m); dist 0.00 km; alt 100 m",
        "Alto Río Cuyuní / cuenca Chicanán; compatible con Epistephium parviflorum (100-1400 m)."
    ),
    ("BO", "Río Tarotá"): (
        "rio_tarota", "Río Tarotá",
        "punto 5.83, -61.42",
        "GBIF: gbifID=2423981433 (W. A. Díaz #4330, 5.8311,-61.4250, 1200-1300 m) y gbifID=1258007134 (H. Ferrer-Pereira #598, 5.81972,-61.41889, 1350 m); dist 1.43 km; alt 1200-1350 m",
        "Gran Sabana, Puente/Cascada Tarotá (Luepa); compatible con Epidendrum ibaguense × E. secundum (1200-1500 m). Se descarta 5.67,-61.50 (20 km al S)."
    ),
    ("BO", "Sabana de Arecuna"): (
        "sabana_de_arecuna", "Sabana de Arecuna",
        "punto 6.35, -62.97",
        "GBIF: gbifID=1929353776 (W. A. Díaz #3294, 6.35,-62.9667, 450 m) y gbifID=1928559112 (W. A. Díaz #3287, 6.35,-62.97, 450 m); dist 0.36 km; alt 450 m",
        "Orillas del Río Caroní, Campamento Arecuna; compatible con Habenaria obtusa (100-2500 m)."
    ),
    ("BO", "Serranía Caráruban near Guarimba"): (
        "serrania_cararuban", "Serranía Caráruban near Guarimba",
        "punto 6.25, -62.78",
        "GBIF: gbifID=4060875983 (G. Agostini #395, 6.25,-62.78333, 450 m) y gbifID=1455944001 (G. Agostini #390, 6.25,-62.78, 450 m); dist 0.37 km; alt 450 m",
        "Al SE de Canaima, norte de Serranía Caráruban; compatible con Epistephium parviflorum (100-1400 m)."
    ),
    ("BO", "between El Dorado and Kilómetro 88"): (
        "entre_el_dorado_y_km_88", "between El Dorado and Kilómetro 88",
        "sin situar",
        "tramo de carretera entre el_dorado y kilometro_88",
        "Tramo vial extenso (~88 km); sin centroide."
    ),
    ("BO", "near El Soldado Pionero"): (
        "el_soldado_pionero", "near El Soldado Pionero",
        "punto 5.88, -61.42",
        "GBIF: gbifID=4603424138 (R. Riina & O. Huber #339, 5.87778,-61.40722, 1420 m) y gbifID=6000230372 (G. Carnevali #3693, 5.88666,-61.42555, 1400 m); dist 2.25 km; alt 1400-1420 m",
        "Monumento al Soldado Pionero, Gran Sabana (km 142 al S de El Dorado); compatible con Epidendrum ibaguense × E. secundum (1200-1500 m)."
    ),
    ("BO", "road between Ciudad Bolívar and Ciudad Piar"): (
        "carretera_ciudad_bolivar_ciudad_piar", "road between Ciudad Bolívar and Ciudad Piar",
        "sin situar",
        "tramo de carretera extenso (~100 km) entre ciudad_bolivar y ciudad_piar",
        "Tramo vial extenso; sin centroide."
    ),
    # DA
    ("DA", "Caño Grande"): (
        "cano_grande_delta_amacuro", "Caño Grande",
        "sin situar",
        "sin registros en GBIF para Delta Amacuro (los 2 registros GBIF de Caño Grande son de Cerro de la Neblina, AM, a 900 m)",
        "No confundir con Caño Grande en Amazonas (Neblina); sin situar."
    ),
    ("DA", "San Víctor"): (
        "san_victor", "San Víctor",
        "sin situar",
        "GBIF presenta coordenadas contradictorias separadas 65-175 km (gbifID=1929358335 en 8.46,-62.43 vs gbifID=4061874764 en 8.05,-62.00 vs gbifID=1259660299 en 7.75,-61.00)",
        "Fuerte discrepancia geográfica en etiquetas de Steyermark (Río Amacuro); en la duda, sin situar."
    ),
}

def slug_norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"^(near|around|summit of|base of|headwaters of|basin of|upper|lower|middle|southern|northern|eastern|western|southwest of|northwest of|east of)\s+", "", s.strip())
    s = re.sub(r"\s+(basin|area)$", "", s)
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s

def resolve_place(st, raw_place):
    if not raw_place:
        return "", ""
    if (st, raw_place) in EXPLICIT_REUSE:
        cod, extra = EXPLICIT_REUSE[(st, raw_place)]
        assert cod in cur_by_state[st] or cod in l1_by_state[st], f"ERROR: {cod} no existe para {st}!"
        return cod, extra
    if (st, raw_place) in NEW_PLACES_L2:
        cod = NEW_PLACES_L2[(st, raw_place)][0]
        assert cod not in l1_by_state[st], f"ERROR: {cod} duplica Lote 1!"
        return cod, ""
    sn = slug_norm(raw_place)
    if sn in cur_by_state[st]:
        return sn, ""
    st_suf = {"AM": "amazonas", "BO": "bolivar", "DA": "delta_amacuro"}[st]
    if f"{sn}_{st_suf}" in cur_by_state[st]:
        return f"{sn}_{st_suf}", ""
    if sn in l1_by_state[st]:
        return sn, ""
    raise ValueError(f"Lugar NO resuelto: ({st!r}, {raw_place!r}) slug={sn!r}")

csv_rows = []
seen_keys = set()
filas_by_gen = collections.Counter()
new_place_usage = collections.defaultdict(lambda: {"pages": set(), "taxa": []})
reused_obras = set()
reused_l1 = set()

for pag, tn, auth, amin, amax, dists, nota_sp in D.TAXA:
    taxon_out = f"{tn} {auth}".strip() if tn in WCVP_HOMONYMS else tn
    gen = tn.split()[0]
    for st, raw_pl, nota_pl in dists:
        cod, nota_map = resolve_place(st, raw_pl)
        if cod:
            if cod in cur_by_state[st]:
                reused_obras.add((st, cod))
            elif cod in l1_by_state[st]:
                reused_l1.add((st, cod))
        if (st, raw_pl) in NEW_PLACES_L2:
            new_place_usage[(st, raw_pl)]["pages"].add(pag)
            if taxon_out not in new_place_usage[(st, raw_pl)]["taxa"]:
                new_place_usage[(st, raw_pl)]["taxa"].append(taxon_out)
        notes = [x for x in (nota_sp, nota_pl, nota_map) if x]
        nota_final = "; ".join(dict.fromkeys(notes))
        key = (taxon_out, st, cod)
        if key in seen_keys:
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
with open(L2_DIR / "flora_guayana_vol7_2003.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["pagina_pdf", "taxon_impreso", "estados", "lugar", "alt_min", "alt_max", "familia", "nota"])
    w.writeheader()
    w.writerows(csv_rows)

# 2. Write lugares_nuevos.csv (ONLY new places of Lot 2!)
lug_rows = []
for (st, raw_pl), (cod, nom_imp, prop, fuente, nota) in sorted(NEW_PLACES_L2.items(), key=lambda x: (x[1][0], x[0][0])):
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

with open(L2_DIR / "lugares_nuevos.csv", "w", encoding="utf-8", newline="") as f:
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

with open(L2_DIR / "control_generos.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["familia", "genero", "en_clave", "numeradas", "total_impreso", "filas", "diferencia"])
    w.writeheader()
    w.writerows(ctrl_rows)

# 4. Write dudas.csv
DUDAS_ROWS = [
    ("336", "Epidendrum commelinispathum",
     "El libro indica 'Amazonas (expected on Sierra de la Neblina). Brazil (known only from the Brazilian side of the summit of Serra da Neblina)'.",
     "Excluida del CSV de Venezuela (esperada / conocida solo de Brasil) y documentada en control_generos.csv."),
    ("338", "Epidendrum ibaguense × Epidendrum secundum",
     "Fórmula híbrida interspecífica no listada como nombre binomial en WCVP.",
     "Se conserva la fórmula impresa en el libro y se incluye en el CSV (híbrido natural declarado en p. 326)."),
    ("339", "Epidendrum leucochilum Klotzsch",
     "Conocida en el área solo por un ejemplar cultivado en México presuntamente colectado en Río Carrao; el libro señala que su presencia sigue siendo dudosa.",
     "Se mantiene la fila BO (rio_carrao, 400-700 m) con la advertencia explícita en 'nota'."),
    ("339", "Epidendrum microphyllum",
     "El libro no imprime rango altitudinal en la p. 340.",
     "Se dejan alt_min y alt_max vacíos y se anota 'sin altitud impresa'."),
    ("341", "Epidendrum purpurascens",
     "El libro no imprime rango altitudinal en la p. 341.",
     "Se dejan alt_min y alt_max vacíos y se anota 'sin altitud impresa'."),
    ("345", "Epidendrum sp. A",
     "Entidad innominada ('sp. A') en p. 345.",
     "Excluida del CSV por regla de 'sp. A' y documentada en control_generos.csv."),
    ("354", "Epistephium elatum",
     "El libro asigna el material de la Guayana a E. elatum con reserva por incertidumbre respecto a poblaciones andinas.",
     "Se mantienen las filas de BO con la reserva en 'nota'."),
    ("367", "Galeandra stylomisantha",
     "Ortografía impresa con una 'l' (stylomisantha); en WCVP figura como Galeandra styllomisantha.",
     "Se conserva la ortografía literal del libro sin corregirla."),
    ("371", "Gongora pleiochroma",
     "El libro indica que pertenece a un grupo difícil y la determinación es tentativa.",
     "Se mantienen las filas con la reserva en 'nota'."),
    ("376", "Habenaria amambayensis",
     "El libro indica 'Expected to occur in the savannas of Bolívar and Amazonas'.",
     "Excluida del CSV por especie esperada y documentada en control_generos.csv."),
    ("377", "Habenaria ayangannensis",
     "El libro indica 'Expected to occur in the savannas of Bolívar'.",
     "Excluida del CSV por especie esperada y documentada en control_generos.csv."),
    ("378", "Habenaria ernestii",
     "El libro imprime 'Sierra Parima' dentro del paréntesis de Bolívar (errata geográfica: Sierra Parima pertenece a Amazonas).",
     "Se omite Sierra Parima en BO para no asignar un código de AM a BO; se mantienen las demás localidades de BO y AM."),
    ("379", "Habenaria leprieuri",
     "Ortografía impresa con una 'i' final (leprieuri); en WCVP figura como Habenaria leprieurii.",
     "Se conserva la ortografía literal del libro sin corregirla."),
    ("381", "Habenaria pratensis var. parviflora",
     "Sin altitud impresa; el libro cita 'Bolívar (cited by J. Renz 1992)' e indica que los autores no vieron material auténtico de Venezuela.",
     "Se incluye fila BO sin lugar ni altitud, con advertencia explícita en 'nota'."),
    ("381", "Habenaria quinqueseta",
     "Los autores indican que no vieron material auténtico del área de la flora.",
     "Se incluye BO (rio_caroni, ca. 100 m) con la advertencia en 'nota'."),
    ("382", "Habenaria setacea var. setacea",
     "Autónimo varietal no listado por separado en WCVP; es la única variedad presente en el área de la flora.",
     "Se conserva el nombre varietal literal del libro sin fila redundante de especie."),
    ("382", "Habenaria sp. A; Habenaria sp. B",
     "Dos entidades innominadas ('sp. A' p. 382, 'sp. B' p. 383).",
     "Excluidas del CSV por regla de 'sp. A/B' y documentadas en control_generos.csv."),
    ("388", "Hexisea imbricata",
     "El libro imprime 'upper Río Caura basin near Santa Elena de Uairén' sin coma entre ambas localidades (Santa Elena pertenece a la cuenca Caroní/Uairén, no Caura).",
     "Se registran rio_caura y santa_elena_de_uairen en BO dejando constancia de la frase literal en 'nota'."),
    ("401", "Koellensteinia roraimae",
     "El libro indica 'Habitat and elevation not indicated' (conocida solo del tipo destruido en Berlín en 1943).",
     "Se dejan alt_min y alt_max vacíos y se incluye BO (roraima_tepui) con 'nota'."),
    ("410", "Ligeophila juruensis",
     "Ortografía impresa 'juruensis'; en WCVP figura como Ligeophila juruenensis.",
     "Se conserva la ortografía literal del libro sin corregirla."),
    ("413", "Liparis nervosa subsp. A",
     "Subespecie innominada ('subsp. A') en p. 413.",
     "Excluida del CSV por innominada; solo se incluye Liparis nervosa subsp. nervosa y se documenta en control_generos.csv."),
    ("414", "Lockhartia acuta",
     "Citada para Delta Amacuro sin localidad por Foldats (1970) con anotación 'Woolley' de origen incierto.",
     "Se incluye DA sin lugar (0-50 m) con la advertencia en 'nota'."),
    ("418", "Lyroglossa grisebachii",
     "El libro indica 'elevation not known; Bolívar (locality not given)' citando a Schlechter (1919).",
     "Se incluye BO sin lugar ni altitud con la referencia en 'nota'."),
    ("422", "Malaxis maguirei",
     "El libro advierte que el material venezolano podría representar una especie no descrita.",
     "Se mantienen las filas con la reserva en 'nota'."),
    ("424", "Masdevallia guayanensis",
     "El libro no imprime rango altitudinal en p. 424.",
     "Se dejan alt_min y alt_max vacíos y se anota 'sin altitud impresa'."),
    ("437", "Maxillaria eburnea",
     "El libro indica 'elevation uncertain but probably high' y no ha sido recolectada de nuevo.",
     "Se dejan alt_min y alt_max vacíos y se incluye AM (cerro_marahuaka) con 'nota'."),
    ("438", "Maxillaria guadalupensis",
     "El libro imprime 'Sierra Parima' dentro del paréntesis de Bolívar (errata geográfica: Sierra Parima pertenece a Amazonas).",
     "Se omite Sierra Parima en BO para no asignar código de AM a BO; se mantienen La Escalera-Venamo, Ptari-tepui (BO) y Cerro Marahuaka (AM)."),
    ("440", "Maxillaria meridensis; Maxillaria quelchii",
     "El libro indica 'highlands of the whole flora area' (1300-2500 m) y 'tepui tops in the flora area' (1600-2000 m) sin nombrar estados.",
     "Se asignan a BO y AM (únicos estados con tierras altas/tepuyes >1300 m; se excluye DA cuya cota máxima es ~700 m)."),
    ("442", "Maxillaria pterocarpa",
     "Conocida de una sola colecta; el libro señala que podría representar otro taxón posiblemente no descrito.",
     "Se incluye BO (cerro_guaiquinima, ca. 700 m) con la reserva en 'nota'."),
    ("443", "Maxillaria schlechteri",
     "No recolectada desde el siglo pasado; el libro advierte que podría ser M. meridensis mal determinada.",
     "Se incluye BO (roraima_tepui, ca. 2000 m) con la reserva en 'nota'."),
    ("443", "Maxillaria scorpioidea",
     "Registro basado en planta cultivada ('probably from Bolívar state'), sin altitud ni localidad silvestre.",
     "Excluida del CSV por planta cultivada + estado incierto ('probably Bolívar') y documentada en control_generos.csv."),
]

with open(L2_DIR / "dudas.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["pagina", "taxon", "que_pasa", "que_se_hizo"])
    w.writeheader()
    for p, t, qp, qh in DUDAS_ROWS:
        w.writerow({"pagina": p, "taxon": t, "que_pasa": qp, "que_se_hizo": qh})

# 5. Write flora_guayana_vol7_2003_ficha.md
ficha_md = """# Ficha de obra — Flora of the Venezuelan Guayana, Vol. 7 (Lote 2: Orchidaceae pp. 334–445)

- **id_obra:** `flora_guayana_vol7_2003` (tramo Lote 2: Orchidaceae, géneros 50–87)
- **Cita completa:** Berry, P. E., Yatskievych, K. & Holst, B. K. (eds.). 2003. *Flora of the Venezuelan Guayana*, Vol. 7: Myrtaceae–Plumbaginaceae. Missouri Botanical Garden Press, St. Louis. (Familia Orchidaceae, pp. 200–619; portada no incluida en los escaneos).
- **Archivo fuente procesado:** `data-fuentes/biblioteca_referencia/flora_venezuelan_guayana/FVG_t7_parte02_p454.pdf` (101 imágenes, páginas impresas **334–445**; el nombre «p454» es errata del archivo).
- **Continuidad entre lotes:**
  - *Epidendrum* (50) continúa desde la p. 333 del Lote 1, controlado con la clave completa de pp. 326–333 e incluyendo *E. althausenii* (pp. 333–334).
  - *Maxillaria* (87) termina **completo** al final de la p. 445 (*M. xylobiiflora*, 60/60 especies+híbrido); no queda cortado (solo faltan sus láminas posteriores y los géneros 88+ de Orchidaceae en pp. 446+).
- **Saltos internos del PDF (5 huecos, todos láminas de ilustraciones sin texto):** pp. 346–352 (7 láminas de *Epidendrum*, tras *Epidendrum sp. A* en p. 345 y antes de `51. Epistephium` en p. 353), p. 356, p. 366, p. 384 y p. 391 (**0 especies perdidas**).
- **Criterios de lugares y revisión del Lote 1:**
  - Reutiliza códigos de `data-curacion/lugares_obras.csv` (`flora_guayana_vol*`) y de `vol7_orchidaceae_p200_333/lugares_nuevos.csv` (sin repetirlos en el Lote 2), exigiendo coincidencia de nombre y estado.
  - Los lugares nuevos del Lote 2 se listan en `lugares_nuevos.csv` con `gbifID` de ≥2 etiquetas, distancia (km) y altitud (m) en cada punto propuesto; **0 centroides**.
  - Los 9 puntos del Lote 1 se auditan con ese mismo criterio en `puntos_lote1.csv` (incluyendo la prueba de unión de *Salto de Chalimano* y *rápidos Chalimana*, y la composición del macizo `jaua_sarisarinama` = `cerro_jaua` + `cerro_sarisarinama`).
"""
(L2_DIR / "flora_guayana_vol7_2003_ficha.md").write_text(ficha_md, encoding="utf-8")

print(f"Generado Lote 2: {len(csv_rows)} filas | {len(D.TAXA)} taxones | {len(D.GENEROS_CONTROL)} generos | {len(lug_rows)} lugares nuevos | {len(DUDAS_ROWS)} dudas")
print("Desglose estados:", dict(collections.Counter(r["estados"] for r in csv_rows)))
print(f"Codigos reutilizados de lugares_obras.csv: {len(reused_obras)} | reutilizados de Lote 1 lugares_nuevos.csv: {len(reused_l1)} ({sorted(reused_l1)})")
print(f"Lugares nuevos en Lote 2 lugares_nuevos.csv: {len(lug_rows)} (con punto propuesto: {sum(1 for x in lug_rows if x['propuesta'].startswith('punto'))}, sin situar: {sum(1 for x in lug_rows if x['propuesta']=='sin situar')})")
