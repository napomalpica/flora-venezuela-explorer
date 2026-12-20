import csv
import json
import os
from collections import Counter

BASE = r'C:\proyectos\portal_web_flora_venezuela'
OUT = os.path.join(BASE, 'data-curacion', 'propuestas_antigravity', 'conflictos_2')

with open(os.path.join(OUT, 'dossier_120_clean.json'), encoding='utf-8') as f:
    dossier = json.load(f)
with open(os.path.join(OUT, 'live_gbif_120.json'), encoding='utf-8') as f:
    live = json.load(f)

# Load exact pending rows from data-curacion/conflictos_estado_gbif.csv to guarantee 100% verbatim key match
with open(os.path.join(BASE, 'data-curacion', 'conflictos_estado_gbif.csv'), encoding='utf-8') as f:
    lines = [l for l in f if not l.startswith('#')]
    pending_rows = [r for r in csv.DictReader(lines) if r['decision_aplicada'] == 'pendiente']

assert len(pending_rows) == 120, f"Expected 120 pending rows, got {len(pending_rows)}"
assert len(dossier) == 120, f"Expected 120 dossier entries, got {len(dossier)}"

# Curated decisions for all 120 groups (idx 1..120)
# Tuple: (propuesta, confianza, toponimo_decisivo, fuente_toponimo, motivo)
DECISIONS = {
    1: (
        'coordenada', 'media',
        'Laguna El Sillón y Caño Mariguaca, 78 km NE Puerto Ayacucho',
        'docs/explorador/data/estados.geojson; Mapcarta / literatura botánica (Mun. Cedeño, Bolívar); precedentes US/NY en conflictos_estado_gbif.csv',
        'Aunque las etiquetas imprimen «Dpto. Atures / T.F. Amazonas», Laguna El Sillón y Caño Mariguaca (78 km NE de Puerto Ayacucho, cuenca Parguaza/Serranía de Mariguaca) y su coordenada (5.8167,-66.8333) caen 13,9 km dentro del Municipio Cedeño, Bolívar (coherente con los grupos US y NY en este mismo punto ya resueltos como coordenada).'
    ),
    2: (
        'estado_declarado', 'alta',
        'Cerro San Borja, Río Orinoco',
        'data-curacion/lugares_obras.csv (Cerro San Borja = BO)',
        'Cerro San Borja, Río Orinoco está situado en el Estado Bolívar (lugares_obras.csv: BO); la coordenada de US (6.03,-67.36) cae ligeramente al sur del límite en Amazonas.'
    ),
    3: (
        'pendiente', 'media',
        '',
        '',
        'Registros sin localidad en U; el duplicado NY (1930577727, Wessels Boer 1943) indica «Along road from Puerto Ayacucho to Puerto Páez», carretera que atraviesa tanto Amazonas como Bolívar sin kilometraje ni localidad puntual que decida el estado.'
    ),
    4: (
        'coordenada', 'alta',
        'Isla Caracas del Oeste, Parque Nacional Mochima, Playa La Canoa',
        'INE_2001_parroquias_sucre; docs/explorador/data/estados.geojson; Wikipedia (Isla Caracas del Oeste, Mun. Sucre)',
        'Isla Caracas del Oeste (Parque Nacional Mochima) pertenece administrativamente al Municipio Sucre del Estado Sucre, no a las Dependencias Federales como anotaron los colectores por tratarse de una isla marina.'
    ),
    5: (
        'estado_declarado', 'alta',
        'Río Erebato (county=Cedeño)',
        'data-curacion/lugares_obras.csv y lugares_mapa.csv (Río Erebato = BO); IGVSB (Mun. Cedeño = BO)',
        'Río Erebato y el Municipio Cedeño (presente en county y en duplicados US/NY/CM) pertenecen al Estado Bolívar; la coordenada de US (4.98,-66.03) cae al sur del límite en Amazonas.'
    ),
    6: (
        'estado_declarado', 'alta',
        'Distrito Bruzual, Montaña de María Lionza, Quebrada Quibayo',
        'data-fuentes/gis/parques_nacionales/parques_nacionales/230729_ANP_VEN_WGS84.dbf (Monumento Natural María Lionza = YA); IGVSB (Mun. Bruzual = YA)',
        'Distrito Bruzual y la Montaña de María Lionza / Quebrada Quibayo pertenecen al Estado Yaracuy; la longitud de US (-69.92) tiene un error de ~1° hacia Lara (correcta ~-68.92).'
    ),
    7: (
        'coordenada', 'media',
        'Maigualida (expedición S. Elcoro, mayo 1988, 5.37,-64.93, Mun. Cedeño)',
        'duplicados/serie coetánea GBIF US 1317680687 («Bolívar, Mun. Cedeño.»), US 1456185251 y NY 1931213986 en 5.37,-64.93; docs/explorador/data/estados.geojson',
        'Aunque Sierra de Maigualida abarca AM y BO, los registros US y NY de la misma expedición de Silvino Elcoro (mayo 1988) con la misma coordenada (5.37,-64.93) confirman «Bolívar, Mun. Cedeño»; INBIO asignó sistemáticamente «Amazonas / Manapiare» a varias colectas de Bolívar de Elcoro (incluso Maripa, Caicara y Río Nichare).'
    ),
    8: (
        'coordenada', 'alta',
        'Parque Nacional Henri Pittier, Rancho Grande',
        'data-fuentes/gis/parques_nacionales/parques_nacionales/230729_ANP_VEN_WGS84.dbf (P.N. Henri Pittier); docs/explorador/data/estados.geojson (10.32,-67.45 = AR)',
        'Rancho Grande (Parque Nacional Henri Pittier) está en el Estado Aragua, no en Carabobo; confirma la coordenada en AR.'
    ),
    9: (
        'coordenada', 'alta',
        'Isla Caracas del Oeste, Parque Nacional Mochima, Playa La Canoa',
        'INE_2001_parroquias_sucre; docs/explorador/data/estados.geojson; Wikipedia (Isla Caracas del Oeste, Mun. Sucre)',
        'Isla Caracas del Oeste (Parque Nacional Mochima) pertenece administrativamente al Municipio Sucre del Estado Sucre, no a las Dependencias Federales.'
    ),
    10: (
        'estado_declarado', 'alta',
        'Cerro San Borja, Río Orinoco',
        'data-curacion/lugares_obras.csv (Cerro San Borja = BO); duplicados K 912463281 y NY 1930154173',
        'Cerro San Borja, Río Orinoco está en el Estado Bolívar (lugares_obras.csv: BO); los ejemplares sin localidad (#41424 y #39827) quedan confirmados en Cerro San Borja mediante sus duplicados en K y NY.'
    ),
    11: (
        'coordenada', 'alta',
        'Amazonas: Piedra de Tubari (part of Piedra de Cucuy)',
        'data-curacion/lugares_obras.csv (Piedra del Cocuy = AM); duplicados MO 1260161045, K 4873099470 y JBRJ 1424455418',
        'La localidad dice literalmente «Amazonas» y los duplicados de Maas & Daly #6887 en MO, K y JBRJ precisan «Piedra de Tubari (part of Piedra de Cucuy), Amazonas»; MPEG asignó erróneamente «Estado Cojedes».'
    ),
    12: (
        'coordenada', 'alta',
        '1 km W of Palmito, Hwy. 17 between Maracaibo and Barquisimeto at Km 108',
        'docs/explorador/data/estados.geojson; Parroquia Montaña Verde (Palmarito/El Palmito), Mun. Torres, Lara; precedentes MO/US/VEN en conflictos_estado_gbif.csv',
        'Palmarito / El Palmito (Parroquia Montaña Verde, Municipio Torres) sobre la Troncal 17 (Lara–Zulia) y su coordenada (10.08,-70.33) caen 43,8 km dentro del Estado Lara, coherente con los duplicados MO/US/VEN ya resueltos como coordenada.'
    ),
    13: (
        'estado_declarado', 'alta',
        'Caño Mosquito (Mun. Manapiare, Cuenca del río Parucito)',
        'data-curacion/lugares_obras.csv (Caño Mosquito = AM); duplicado IVIC 4905666803',
        'Caño Mosquito pertenece al Municipio Manapiare, Estado Amazonas (confirmado por lugares_obras.csv y el duplicado IVIC 4905666803 de Zent & Zent #1408); la coordenada de MO cae ligeramente al norte en Bolívar.'
    ),
    14: (
        'pendiente', 'media',
        '',
        '',
        'Contradicción interna sin duplicado que la resuelva: la etiqueta nombra «Municipio Independencia» (Anzoátegui) junto a «Vía Moitaco» (Moitaco está en Municipio Sucre, Bolívar) y la coordenada (7.4667,-64.75) cae 23,3 km dentro de Bolívar.'
    ),
    15: (
        'estado_declarado', 'alta',
        'Distrito Tovar, La Llorona, on road to Amparo',
        'duplicados GBIF US/WIS de van der Werff & Ortiz #5746 y #5752; IGVSB (Mun. Tovar = ME)',
        'Aunque U omite la localidad, los duplicados de van der Werff & Ortiz #5746 y #5752 en US y WIS indican «Mérida, Distrito Tovar, La Llorona, on road to Amparo»; Municipio Tovar pertenece al Estado Mérida.'
    ),
    16: (
        'estado:DA', 'alta',
        'Depto. A. Diaz. medio Rio Grande, 60 km NE de El Palmar',
        'IGVSB Limites_municipales_de_venezuela (Mun. Antonio Díaz = DA); 308 colectas del mismo día en DA',
        'Departamento Antonio Díaz (medio Río Grande, 60 km NE de El Palmar) pertenece a Delta Amacuro (DA), no a Amazonas (declarado por MO) ni a Bolívar (donde cae la coordenada errónea).'
    ),
    17: (
        'estado_declarado', 'alta',
        'Camino Real, La Aguadita - El Batatal (county=Sucre, Portuguesa)',
        'IGVSB (Mun. Sucre, Portuguesa); duplicados US/NY en 9.3217,-70.0708',
        'Municipio Sucre de Portuguesa (Camino Real La Aguadita – El Batatal); los duplicados US/NY están en 9.3217,-70.0708 (PO), probando que MO omitió un cero en la longitud (-70.7083) y desplazó el punto a Trujillo.'
    ),
    18: (
        'estado_declarado', 'alta',
        'Parque Nacional Guaramacal, sector El Alto, Camino Real Paramito - Batatal (county=Sucre, Portuguesa)',
        'IGVSB (Mun. Sucre, Portuguesa); 124 colectas del mismo día de N. Cuello en US a 9.3392,-70.08 (PO)',
        'Aunque menciona «límite con el Estado Trujillo», el sector El Alto / Camino Real Paramito–Batatal (county=Sucre) está en Portuguesa: 124 colectas de Nidia Cuello ese mismo día en US tienen la coordenada correcta 9.3392,-70.08 (PO); MO omitió un cero (-70.8).'
    ),
    19: (
        'coordenada', 'alta',
        'Amazonas (11 km NE of San Carlos de Río Negro)',
        'data-curacion/lugares_obras.csv (San Carlos de Río Negro = AM); duplicados MO/NY de Liesner #3503',
        'La localidad dice «Amazonas» y los duplicados de Liesner #3503 precisan «11 km NE of San Carlos de Río Negro», Amazonas; MPEG asignó erróneamente «Estado Cojedes».'
    ),
    20: (
        'excluir', 'alta',
        'Cultivado en Jardín Botánico, Ciudad Universitaria, Caracas',
        'etiqueta GBIF 1260625609 (MO); precedente excluir para cultivados/jardines botánicos en conflictos_estado_gbif.csv',
        'La etiqueta indica explícitamente ejemplar «Cultivado en Jardín Botánico, Ciudad Universitaria; flores. Caracas», por lo que se propone excluir (geográficamente el Jardín Botánico UCV corresponde a DF, no MI).'
    ),
    21: (
        'coordenada', 'alta',
        '1 km W of Palmito, Hwy. 17 between Maracaibo and Barquisimeto at Km 108',
        'docs/explorador/data/estados.geojson; Parroquia Montaña Verde (Palmarito/El Palmito), Mun. Torres, Lara; precedentes MO/US/VEN en conflictos_estado_gbif.csv',
        'Palmarito / El Palmito (Parroquia Montaña Verde, Municipio Torres) sobre la Troncal 17 y su coordenada (10.08,-70.33) caen 43,8 km dentro del Estado Lara, igual que los duplicados de T. B. Croat #74738A en MO y US.'
    ),
    22: (
        'estado_declarado', 'alta',
        'Bruzual Mun., Montaña de María Lionza, Quebrada Quibayo',
        'data-fuentes/gis/parques_nacionales/parques_nacionales/230729_ANP_VEN_WGS84.dbf (Monumento Natural María Lionza = YA); IGVSB (Mun. Bruzual = YA)',
        'Municipio Bruzual y la Montaña de María Lionza / Quebrada Quibayo están en Yaracuy; la longitud de NY (-69.92) tiene error de ~1° hacia Lara.'
    ),
    23: (
        'coordenada', 'alta',
        'Monumento Natural Alejandro de Humboldt, La Paila',
        'data-fuentes/gis/parques_nacionales/parques_nacionales/230729_ANP_VEN_WGS84.dbf (P.N. El Guácharo / Monumento Natural Alejandro de Humboldt); docs/explorador/data/estados.geojson (10.1667,-63.55 = MO)',
        'El Monumento Natural Alejandro de Humboldt (Cueva del Guácharo) pertenece al Estado Monagas, no a Miranda; confirma la coordenada en MO.'
    ),
    24: (
        'coordenada', 'alta',
        'Laguna La Bodega, just east of Santa Fé',
        '33 colectas del mismo día de J. Steyermark en Estado Sucre; docs/explorador/data/estados.geojson',
        'Santa Fe y Laguna La Bodega están en el Municipio Sucre del Estado Sucre (corroborado por 33 colectas de Steyermark ese mismo día en Sucre), no en Anzoátegui.'
    ),
    25: (
        'coordenada', 'alta',
        'Distrito Zamora [Zaruna], Chuspita',
        'IGVSB (Mun. Zamora = MI); duplicados US de S. Llamozas en Chuspita, Miranda',
        'Chuspita, Municipio Zamora pertenece al Estado Miranda (error de transcripción «Zaruna» y estado «Bolívar» en MO); confirma la coordenada en MI.'
    ),
    26: (
        'estado_declarado', 'alta',
        '22 km E of Santo Domingo (Táchira)',
        'itinerario del mismo día de Gentry & Morillo (#11100–11107 en Santo Domingo, Táchira); docs/explorador/data/estados.geojson',
        'El mismo día (1974-03-31) Gentry & Morillo colectaron a 6–15 km W de Santo Domingo en Táchira (7.577,-72.069); 22 km al E de ese Santo Domingo (~7.57,-71.87, 280 m) sigue dentro de Táchira. USF geocodificó al homónimo de Sucre a 941 km.'
    ),
    27: (
        'coordenada', 'alta',
        'Municipio Sucre, entre Mariche y Trujillo, al Este de Caracas, vía Santa Lucía',
        'IGVSB (Mun. Sucre = MI); Filas de Mariche / vía Santa Lucía en Miranda',
        'El Municipio Sucre al este de Caracas, Filas de Mariche y la vía a Santa Lucía pertenecen al Estado Miranda; el campo stateProvince=«Municipio Sucre» fue interpretado erróneamente como Estado Sucre.'
    ),
    28: (
        'coordenada', 'alta',
        'Los Mariches',
        'IGVSB / docs/explorador/data/estados.geojson (Filas de Mariche / Los Mariches, Mun. Sucre = MI)',
        'Los Mariches está en el Municipio Sucre, Estado Miranda, no en Mérida (confirma la coordenada en MI). Nota: la etiqueta indica «Used for shade in coffee plantation», dato útil si se desea filtrar ejemplares plantados.'
    ),
    29: (
        'coordenada', 'alta',
        'DISTRITO CAPITAL. Municipio Libertador. El Junquito, vía Colonia Tovar, 2 km SW de Tibroncito',
        'etiqueta literal GBIF 4905608277 (IVIC); IGVSB (Mun. Libertador = DF)',
        'La propia etiqueta imprime «DISTRITO CAPITAL. Municipio Libertador», confirmando la coordenada en DF frente a stateProvince=Aragua en IVIC.'
    ),
    30: (
        'estado_declarado', 'alta',
        'Guarapo-Obturo [Guarapoturo]',
        'colecta GBIF de L. Cumana #2625 («Guarapoturo - Cerca de Chacopata», Sucre)',
        'Guarapoturo (cerca de Chacopata, Península de Araya) pertenece al Estado Sucre (corroborado por colecta previa de Cumana #2625); la coordenada de WIS cae erróneamente en Yaracuy.'
    ),
    31: (
        'pendiente', 'media',
        '',
        '',
        'La etiqueta solo dice «Crece espontaneamente enterrenos baldios.» y no incluye ningún topónimo. Aunque todas las demás colectas de M. L. García Scholtz son de Caracas/Miranda y MO reutilizó la coordenada de su #12 en Caurimare (MI), sin topónimo en la etiqueta queda pendiente.'
    ),
    32: (
        'estado_declarado', 'alta',
        '8-9 km from the redoma at Cata Beach, SW towards Cuyagua',
        'duplicado GBIF MO 1261346261 de Holst et al. #2303 (10.4833,-67.7, Aragua)',
        'Aunque GB omite la localidad, el duplicado MO 1261346261 de Holst et al. #2303 precisa «8-9 km from the redoma at Cata Beach, SW towards Cuyagua» en 10.4833,-67.7 (Aragua); GB tecleó longitud -68.7 (Yaracuy) en vez de -67.7.'
    ),
    33: (
        'estado_declarado', 'alta',
        'Forestry Station at Cariaco, ca. 10 mi. N of Caracas (Distrito Federal)',
        'campo occurrenceRemarks del propio registro GBIF 3892735269 (GREE); 30 colectas DEK del mismo día en DF',
        'El propio registro (occurrenceRemarks) y 30 colectas del mismo día en DEK aclaran «Distrito Federal: ... near the Forestry Station at Cariaco, ca. 10 mi. N of Caracas»; GREE geocodificó al homónimo Cariaco de Sucre.'
    ),
    34: (
        'estado_declarado', 'alta',
        'Along Río Lora, between Camp 2 and Boca del Río del Norte (Sierra de Perijá)',
        'campo locationRemarks del propio registro GBIF 1417514039 (UdeM: Sierra de Perijá, 9.382,-72.506); data-fuentes/gis/parques_nacionales/parques_nacionales/230729_ANP_VEN_WGS84.dbf (P.N. Sierra de Perijá = ZU)',
        'Río Lora y Río del Norte (Sierra de Perijá, cuenca del Catatumbo) pertenecen al Estado Zulia, como confirma el propio campo locationRemarks (9.382°N,-72.506°W); la coordenada en Miranda es errónea.'
    ),
    35: (
        'estado_declarado', 'alta',
        '12 km SE of Punta de Leiva',
        'colecta GBIF ASC 3091187628 («10 km SE of Punta Leiva», 10.57,-71.47, Zulia); IGVSB (Mun. Miranda, ZU)',
        'Punta de Leiva (Costa Oriental del Lago de Maracaibo, Municipio Miranda) está en el Estado Zulia; ASC geocodificó erróneamente hacia Sucre.'
    ),
    36: (
        'coordenada', 'alta',
        'Laguna Grande, Brión',
        'IGVSB Limites_municipales_de_venezuela (Mun. Brión = MI)',
        'Laguna Grande en el Municipio Brión (costa de Barlovento) pertenece al Estado Miranda, no a Mérida; confirma la coordenada en MI.'
    ),
    37: (
        'pendiente', 'media',
        '',
        '',
        'Localidad explícitamente limítrofe: FTG dice «DistriLara on ther edge of Portuguesa, at San Isidro, 25 km before the exit to Guarico» y los duplicados MO/US/INBIO dicen «Límites de Portuguesa con Lara, San Isidro a 25 km antes de llegar a Guárico» repartidos entre Lara y Portuguesa.'
    ),
    38: (
        'estado_declarado', 'alta',
        'Sierra San Luis, 1.5 km O from Macuquita',
        'data-fuentes/gis/parques_nacionales/parques_nacionales/230729_ANP_VEN_WGS84.dbf (P.N. Juan Crisóstomo Falcón / Sierra de San Luis = FA)',
        'Sierra de San Luis y Macuquita pertenecen al Estado Falcón; FTG asignó una coordenada errónea en Distrito Capital.'
    ),
    39: (
        'estado_declarado', 'alta',
        'La Victoria (500 m, itinerario Alston 1938-11-29)',
        'itinerario GBIF de A. H. G. Alston (1938-11-29 en Aragua/Miranda/Guárico) y altitud 500 m (La Victoria, Aragua ~550 m)',
        'La Victoria a 500 m s. n. m. en el itinerario de Alston del 29 nov. 1938 corresponde a La Victoria, Municipio José Félix Ribas, Estado Aragua; USF geocodificó a un homónimo en Zulia.'
    ),
    40: (
        'estado_declarado', 'media',
        'Santa Lucía arriba de La Peña [La Pana]',
        'biografía/colecciones CORO de R. Wingfield (Falcón) y sectores Santa Lucía / La Peña en la Sierra de San Luis, Falcón',
        'Robert Wingfield colectó sistemáticamente en Falcón (curador de CORO) y Santa Lucía / La Peña son sectores de la Sierra de San Luis en Falcón; FTG geocodificó «Santa Lucía» a Sucre a 578 km.'
    ),
    41: (
        'coordenada', 'alta',
        'Península de Paria (county=Sucre)',
        'duplicado GBIF MO 1257547891 de Steyermark & Liesner #120625 y 95 colectas del mismo día en Sucre',
        'Aunque MICH no transcribió la localidad, su campo county=Sucre, el duplicado MO 1257547891 y 95 colectas del mismo día de Steyermark & Liesner confirman Península de Paria, Estado Sucre (no Bolívar).'
    ),
    42: (
        'pendiente', 'media',
        '',
        '',
        'La etiqueta «Along road from Ciudad Ojeda to Mene de Mauroa» describe una carretera que cruza Zulia (Ciudad Ojeda) y Falcón (Mene de Mauroa) sin kilometraje ni localidad puntual que decida el estado.'
    ),
    43: (
        'estado_declarado', 'alta',
        'Around La Victoria (Williams & Alston #93, 1938-11-29)',
        'itinerario GBIF de Alston (1938-11-29 en Aragua/Miranda/Guárico) y coincidencia con Alston #5257 (500 m)',
        'Corresponde a La Victoria, Estado Aragua (misma jornada de campo que G039, 1938-11-29); USF geocodificó erróneamente a un homónimo en Falcón.'
    ),
    44: (
        'estado_declarado', 'alta',
        'Road from Caracas to San Antonio (Miranda)',
        'colecta del mismo día de D. F. Austin en FTG («MIRANDA: Road from Caracas to San Antonio»)',
        'Una colecta del mismo día de D. F. Austin en FTG confirma «MIRANDA: Road from Caracas to San Antonio» (San Antonio de los Altos, Miranda); FTG geocodificó «San Antonio» a Falcón.'
    ),
    45: (
        'estado:ZU', 'alta',
        '6 km SW of Casigua (Casigua-El Cubo, Zulia)',
        'itinerario del mismo día 1989-02-22 de C. Johnson (#4541 Encontrados ZU, #4549 «10 km SW of Casigua» 8.68,-72.58 ZU, #4558 San José ZU)',
        'El itinerario completo de C. Johnson el 22 feb. 1989 (#4541 Encontrados, #4549 10 km SW of Casigua en 8.68,-72.58, #4558 San José) prueba que se trata de Casigua-El Cubo en el Estado Zulia, ni Guárico (declarado) ni Casigua de Falcón (coordenada).'
    ),
    46: (
        'coordenada', 'alta',
        'Dto. Bolívar, 6 km SW of La Tabla',
        'docs/explorador/data/estados.geojson; Sierra de San Luis, Mun. Bolívar (antiguo Dto. Bolívar), Falcón',
        'La Tabla en el antiguo Distrito Bolívar (Sierra de San Luis) pertenece al Estado Falcón; MO interpretó «Dto. Bolívar» como Estado Bolívar. Confirma la coordenada en FA.'
    ),
    47: (
        'coordenada', 'alta',
        '6 km SW of La Tabla (Webster & Armbruster #23610)',
        'duplicado MO 1260248882 y docs/explorador/data/estados.geojson (La Tabla, Mun. Bolívar, Falcón)',
        'Misma colecta que G046 (Webster & Armbruster #23610): La Tabla, Distrito Bolívar está en el Estado Falcón, no en Bolívar. Confirma la coordenada en FA.'
    ),
    48: (
        'coordenada', 'alta',
        'Isla Orchila. Cayo Storm',
        'docs/explorador/data/estados.geojson (Isla La Orchila, 11.8,-66.1667 = DE)',
        'Isla La Orchila (Cayo Storm) pertenece a las Dependencias Federales (DE), no al Distrito Capital; confirma la coordenada en DE.'
    ),
    49: (
        'coordenada', 'alta',
        'Selvas pluviales y de rebalse en las orillas Amazonas',
        'etiqueta literal GBIF 1260564997 (MO); docs/explorador/data/estados.geojson',
        'La propia etiqueta nombra explícitamente «Amazonas» y la coordenada cae en el Estado Amazonas; «Portuguesa» en stateProvince es un error de carga en MO.'
    ),
    50: (
        'estado:LA', 'alta',
        '39 km E of El Venado (elev. 457 m)',
        'coordenadas de El Venado, Mun. Baralt, Zulia (10.07°N,-70.92°W; Wikimapia/Dices) + 39 km E (~10.07°N,-70.56°W) en docs/explorador/data/estados.geojson (= LA); itinerario C.D. Johnson 1985-01-29/31',
        'El Venado (Zulia, 10.07°N,-70.92°W) está a solo ~11 km del límite con Lara; 39 km al este por la carretera Lara–Zulia (~10.07°N,-70.56°W, 457 m) cae ~28 km dentro del Estado Lara (Mun. Torres), coherente con el trayecto de Johnson de Altagracia (29 ene) a Churuguara (31 ene). MEL geocodificó «El Venado» a Amazonas.'
    ),
    51: (
        'coordenada', 'alta',
        'Dpto. Atabapo. Río Ocamo, alrededor del raudal Arata',
        'IGVSB (Mun. Atabapo = AM); data-curacion/lugares_obras.csv (Río Ocamo = AM)',
        'Departamento Atabapo y el Río Ocamo pertenecen al Estado Amazonas, no al Distrito Capital; confirma la coordenada en AM.'
    ),
    52: (
        'coordenada', 'alta',
        'Cerro Yapacana (forest at base of tepui, Sytsma et al. #5145, 1987-03-14)',
        '39 colectas del mismo día de Sytsma et al. en Cerro Yapacana, Amazonas; data-curacion/lugares_obras.csv (Cerro Yapacana = AM)',
        'El 14 mar. 1987 Sytsma et al. colectaron 39 números en Cerro Yapacana, Amazonas (lugares_obras.csv: AM), lo que confirma la coordenada en AM frente a Bolívar en MO.'
    ),
    53: (
        'estado_declarado', 'alta',
        'Hoja NB20-5, Serranía Maigualida. Frente 9, HP',
        'duplicados US/NY/K y 48 colectas del mismo día de Stergios & Delgado en 6.155,-65.895 (BO)',
        'Los duplicados US/NY/K y 48 colectas del mismo día sitúan Frente 9, HP 4 (Serranía de Maigualida, Hoja NB20-5) en 6.155,-65.895 en Bolívar; MO tecleó latitud 4.1025 en vez de 6.15 y desplazó el punto a Amazonas.'
    ),
    54: (
        'estado_declarado', 'alta',
        'Hoja NB20-5, Serranía Maigualida. Frente 9, HP',
        'duplicados US/NY/K y 48 colectas del mismo día de Stergios & Delgado en 6.155,-65.895 (BO)',
        'Misma expedición y localidad que G053 (Stergios & Delgado #13802, Hoja NB20-5, Frente 9, HP): los duplicados confirman Bolívar (6.155,-65.895); MO tecleó latitud errónea desplazada a Amazonas.'
    ),
    55: (
        'coordenada', 'alta',
        'Dpto. Atures, Río Guayapo en Sipapo (Foldats & Velazco #9185, 4.3667,-67.1)',
        'colectas correlativas #9181–#9189 de Foldats & Velazco en la misma coordenada exacta 4.3667,-67.1; data-curacion/lugares_mapa.csv (Río Guayapo = AM)',
        'Las colectas correlativas #9181–#9189 de Foldats & Velazco en el mismo punto exacto (4.3667,-67.1) precisan «Dpto. Atures, Río Guayapo en Sipapo», Estado Amazonas; «Apure» en MO es error de transcripción.'
    ),
    56: (
        'estado_declarado', 'alta',
        'vic. Alto Cuara [Alto Caura]',
        'data-curacion/lugares_obras.csv (cuenca:Caura = BO)',
        'El Alto Caura («Alto Cuara») pertenece a la cuenca del Río Caura en el Estado Bolívar (lugares_obras.csv: BO); la coordenada de CR cae fuera en Amazonas.'
    ),
    57: (
        'estado_declarado', 'alta',
        'vic. Alto Cuara [Alto Caura]',
        'data-curacion/lugares_obras.csv (cuenca:Caura = BO)',
        'Misma localidad que G056: Alto Caura pertenece al Estado Bolívar (lugares_obras.csv: BO); la coordenada de VEN cae erróneamente en Amazonas.'
    ),
    58: (
        'coordenada', 'alta',
        '4-5 km above mouth of Rio Guayapo',
        'data-curacion/lugares_mapa.csv (Río Guayapo = AM)',
        'El Río Guayapo (afluente del Sipapo) está en el Estado Amazonas, no en Bolívar; confirma la coordenada en AM.'
    ),
    59: (
        'estado_declarado', 'alta',
        'Distrito Cedeño. Along a small tributary of the Río Erebato',
        'data-curacion/lugares_obras.csv y lugares_mapa.csv (Río Erebato = BO); IGVSB (Mun. Cedeño = BO)',
        'Distrito Cedeño y el Río Erebato pertenecen al Estado Bolívar; la coordenada de NY cae ligeramente al sur del límite en Amazonas.'
    ),
    60: (
        'estado_declarado', 'alta',
        'Cerro Marinarota [Marimarota] (Cerro de la Puerta)',
        'colectas GBIF de Wurdack & Monachino (#41377 y serie en Cerro Marimarota, Mun. Cedeño, Bolívar)',
        'Cerro Marimarota (Cerro de la Puerta) pertenece al Municipio Cedeño, Estado Bolívar; la coordenada de FTG cae en Amazonas.'
    ),
    61: (
        'estado_declarado', 'alta',
        'Cerro Moriche de Medio Ventuari',
        'data-curacion/lugares_obras.csv (Cerro Moriche = AM)',
        'Cerro Moriche (cuenca media del Río Ventuari) pertenece al Estado Amazonas; la coordenada de MO cae al norte en Bolívar.'
    ),
    62: (
        'coordenada', 'alta',
        'AMAZONAS. Municipio Manapiare. Caño Iguana (Zent & Zent #267, 1997-02-13, 5.4631,-65.4833)',
        'colectas del mismo día en IVIC/INBIO con la misma coordenada exacta 5.4631,-65.4833; precedente en conflictos_estado_gbif.csv',
        'Colectas de Zent & Zent del mismo día (1997-02-13) en IVIC e INBIO con la coordenada exacta 5.4631,-65.4833 confirman «AMAZONAS. Municipio Manapiare. Caño Iguana»; confirma la coordenada en AM.'
    ),
    63: (
        'pendiente', 'media',
        '',
        '',
        'La etiqueta declara explícitamente una localidad fronteriza («Cerro Yaví, 60 km NE of; on Bolívar/Amazonas border») sin precisar de qué lado del límite fue colectado el ejemplar.'
    ),
    64: (
        'coordenada', 'alta',
        'Cuenca alta río Nichare',
        'data-curacion/lugares_obras.csv y lugares_mapa.csv (Río Nichare = BO); colectas US/NY de S. Elcoro en Mun. Cedeño, Bolívar',
        'La cuenca alta del Río Nichare pertenece al Estado Bolívar (lugares_obras.csv y lugares_mapa.csv: BO); INBIO asignó erróneamente «Amazonas / Manapiare» a esta serie de S. Elcoro.'
    ),
    65: (
        'coordenada', 'media',
        'Laguna El Sillón y Caño Mariguaca. 78 km NE Puerto Ayacucho',
        'docs/explorador/data/estados.geojson; Mapcarta / literatura botánica (Mun. Cedeño, Bolívar); precedentes US/NY en conflictos_estado_gbif.csv',
        'Duplicado de la misma expedición que G001 (A. Fernández et al. #6492): Laguna El Sillón y Caño Mariguaca (78 km NE de Puerto Ayacucho, 5.8167,-66.8333) caen 13,9 km dentro del Municipio Cedeño, Bolívar, aunque la etiqueta original anotó «Amazonas, Dpto. Atures».'
    ),
    66: (
        'coordenada', 'media',
        'Laguna El Sillón y Cañon Mariguaca. 78 Km NE Puerto Ayacucho',
        'docs/explorador/data/estados.geojson; Mapcarta / literatura botánica (Mun. Cedeño, Bolívar); precedentes US/NY en conflictos_estado_gbif.csv',
        'Duplicado de la misma expedición que G001 (A. Fernández et al. #6475): Laguna El Sillón y Caño Mariguaca (5.8167,-66.8333) caen 13,9 km dentro del Municipio Cedeño, Bolívar. Nota: el registro IVIC con el mismo número #6475 lleva localidad distinta (Cerro Cuao).'
    ),
    67: (
        'estado_declarado', 'alta',
        'Caño Mosquito',
        'data-curacion/lugares_obras.csv (Caño Mosquito = AM); colectas del mismo día IVIC en Mun. Manapiare, Amazonas',
        'Caño Mosquito pertenece al Municipio Manapiare, Estado Amazonas (igual que G013, misma jornada 1998-02-28 de Zent & Zent); la coordenada de MO cae ligeramente al norte en Bolívar.'
    ),
    68: (
        'estado_declarado', 'alta',
        'Cerro Ualipano, río Parucito (afluente del Manapiare y Ventuari)',
        'data-curacion/lugares_obras.csv y lugares_mapa.csv (Cerro Ualipano y Río Parucito = AM)',
        'Cerro Ualipano y el Río Parucito (cuenca Manapiare–Ventuari) están en el Estado Amazonas; MO asignó longitud redondeada errónea (-65.0007 en vez de ~-65.71) que desplaza el punto a Bolívar.'
    ),
    69: (
        'estado_declarado', 'alta',
        'Cerro Ualipano, Río Parucito (F. Cardona #2926)',
        'duplicado GBIF US 1456268696 («Cerro Ualipano, Río Parucito», 6.0,-65.71, Amazonas); data-curacion/lugares_obras.csv (AM)',
        'Aunque este registro omite la localidad, el duplicado US 1456268696 de F. Cardona Puig #2926 confirma «Cerro Ualipano, Río Parucito», Estado Amazonas (6.0,-65.71); la longitud -65.0009 es errónea.'
    ),
    70: (
        'estado_declarado', 'alta',
        'Cumbre Cerro Ualipano, río Parucito',
        'data-curacion/lugares_obras.csv y lugares_mapa.csv (Cerro Ualipano y Río Parucito = AM); duplicado US 1456472204 (6.0,-65.71)',
        'Misma colecta/expedición que G068 y G069 (F. Cardona #2925): Cerro Ualipano, Río Parucito pertenece al Estado Amazonas (duplicado US en 6.0,-65.71); longitud -65.0001 en MO es errónea.'
    ),
    71: (
        'estado_declarado', 'alta',
        'near Chivapure, Rio Blanco near headwaters of Rio Suapure and Rio Parguaza',
        'duplicado GBIF 4060871001 de C. Brewer #31 (6.5,-66.5, Bolívar); data-curacion/lugares_obras.csv y lugares_mapa.csv (Ríos Suapure y Parguaza = BO)',
        'Aunque US omite la localidad, el duplicado 4060871001 de Charles Brewer-Carías #31 precisa Chivapure y cabeceras de los ríos Suapure y Parguaza (6.5,-66.5), en el Estado Bolívar.'
    ),
    72: (
        'coordenada', 'alta',
        'Apure (Distrito San Fernando, near Las Caracaras, 12 mi NW Puerto Páez, Río Meta)',
        'etiqueta literal GBIF 1314871631 («Apure») y duplicados U/MNHN de Davidse #14376',
        'La localidad dice literalmente «Apure» y cuatro duplicados de Davidse #14376 en U y MNHN confirman «Apure: Distrito San Fernando, near Las Caracaras, Río Meta»; MPEG asignó erróneamente «Estado Portuguesa».'
    ),
    73: (
        'coordenada', 'media',
        'San José de Kayama (serie correlativa Zent & Zent #1828/#1830/#1836, 1998-10-02, 6.3135,-65.3577)',
        'colectas correlativas del mismo día en GBIF MO (#1828, #1830, #1836, #1852 en San José de Kayama, Bolívar); docs/explorador/data/estados.geojson',
        'La etiqueta solo conservó el encabezado de proyecto «Edos, Bolivar Amazonas», pero las colectas correlativas del mismo día 1998-10-02 (#1830 y #1836) en el mismo ecotono bosque-sabana confirman el campamento San José de Kayama, 29,8 km dentro de Bolívar.'
    ),
    74: (
        'coordenada', 'alta',
        'Dtto. San Fernando, 4.5 mi ESE of San Carlos del Meta, Río Meta',
        'IGVSB Limites_municipales_de_venezuela (Mun. San Fernando = AP)',
        'Distrito San Fernando y San Carlos del Meta (Río Meta) pertenecen al Estado Apure, no a Amazonas; confirma la coordenada en AP.'
    ),
    75: (
        'pendiente', 'media',
        '',
        '',
        'Error de mezcla de etiquetas en la base de US (Steyermark & Gibson #95695): el campo locality indica «Peninsula de Paria, Cerro Espejo» (Sucre), mientras habitat y el duplicado en NY indican «Rio Nichare, flowing into Rio Caura» (Bolívar); requiere revisar la imagen del pliego para determinar qué etiqueta corresponde al ejemplar.'
    ),
    76: (
        'estado_declarado', 'alta',
        'Municipio Sucre. Boca de Nichare',
        'data-curacion/lugares_mapa.csv (Río Nichare = BO); IGVSB (Mun. Sucre, Bolívar)',
        'Boca de Nichare (desembocadura del Río Nichare en el Caura, Municipio Sucre) pertenece al Estado Bolívar; la coordenada en MO cae erróneamente en Apure.'
    ),
    77: (
        'pendiente', 'media',
        '',
        '',
        'La etiqueta declara explícitamente una localidad fronteriza («Isla de Cuba, entre los estados Apure y Bolivar») sin asignar uno de los dos estados.'
    ),
    78: (
        'estado_declarado', 'alta',
        'Dpto. Atabapo, 27 km SW de Santa Bárbara del Orinoco',
        'IGVSB Limites_municipales_de_venezuela_IGVSB_WGS84 (Mun. Atabapo = AM)',
        'Departamento Atabapo y Santa Bárbara del Orinoco están en el Estado Amazonas; la coordenada de MO cae erróneamente en Apure.'
    ),
    79: (
        'estado_declarado', 'alta',
        'Piedra preflada, Sierra San Luis',
        'data-fuentes/gis/parques_nacionales/parques_nacionales/230729_ANP_VEN_WGS84.dbf (P.N. Juan Crisóstomo Falcón / Sierra de San Luis = FA)',
        'Sierra de San Luis pertenece al Estado Falcón; la coordenada de FTG en Apure es completamente errónea.'
    ),
    80: (
        'estado_declarado', 'alta',
        'dam site on Río Caparo, 31 km WSW [impreso ESE] of Santa Bárbara (7.6833,-71.4667)',
        'duplicado GBIF MO 1258560742 y 81 colectas del mismo día de Liesner (#9222–9298) en 7.6833,-71.4667; docs/explorador/data/estados.geojson (= ME)',
        'El duplicado MO 1258560742 de Liesner #9272 corrige la errata de etiqueta «ESE» a «31 km WSW of Santa Barbara» en 7.6833,-71.4667 (sitio de presa Uribante-Caparo), que cae en Mérida según estados.geojson y 81 colectas del mismo día. UNAL geocodificó «ESE» hacia Barinas.'
    ),
    81: (
        'estado_declarado', 'alta',
        'between San Juan and El Vegón (H. Pittier, 1928-02-03)',
        'Mapcarta (El Vegón, Mun. Aricagua, Mérida) y literatura botánica sobre H. Pittier (1928-02-03, ruta San Juan–El Vegón, Mérida)',
        'La ruta histórica entre San Juan y El Vegón (Municipio Aricagua) recorrida por H. Pittier el 3 feb. 1928 está en el Estado Mérida; ANSP geocodificó erróneamente hacia Táchira (65,5 km).'
    ),
    82: (
        'estado_declarado', 'alta',
        'La Granzonera region (Bailadores-La Grita road)',
        'Mapcarta (La Granzonera, Mun. Rivas Dávila, Mérida, ~8.198,-71.842); docs/explorador/data/estados.geojson (= ME)',
        'La Granzonera es una aldea del Municipio Rivas Dávila, Estado Mérida (8.198,-71.842, ME); WIS geocodificó «28 km S of Bailadores» proyectando 28 km en línea recta al sur hasta Táchira en vez de la distancia vial de montaña.'
    ),
    83: (
        'pendiente', 'media',
        '',
        '',
        'La etiqueta dice explícitamente «Border between Estado Bolivar and Territorio Delta Amacuro. Primary forest near Rio Grande o Toro» (y lugares_obras.csv marca Río Toro como DA BO). Aunque Mérida (declarado) es claramente erróneo, la localidad limítrofe no permite asignar un solo estado entre BO y DA.'
    ),
    84: (
        'estado_declarado', 'alta',
        'Dto. Rivas Dávila, extremo septentrional del páramo de El Batallón',
        'IGVSB Limites_municipales_de_venezuela (Mun. Rivas Dávila = ME)',
        'El Distrito/Municipio Rivas Dávila (y el extremo septentrional del Páramo de El Batallón) pertenece al Estado Mérida; la coordenada de MO cae ligeramente al sur del límite en Táchira.'
    ),
    85: (
        'estado:AN', 'alta',
        '14 km W Aragua [Aataqua] de Barcelona',
        'docs/explorador/data/estados.geojson (Aragua de Barcelona 9.455,-64.829 y 14 km W ~9.455,-64.957 = AN)',
        'Aragua de Barcelona y 14 km al oeste están íntegramente dentro del Estado Anzoátegui (a >60 km de Guárico). FTG confundió «Aragua de Barcelona» con el Estado Aragua y geocodificó erróneamente en Guárico.'
    ),
    86: (
        'estado_declarado', 'alta',
        'Dto. Bolívar, carretera Lara-Zulia y La Mesa',
        'IGVSB / división político-territorial histórica (antiguo Dto. Bolívar y Carretera Lara–Zulia = ZU)',
        'El antiguo Distrito Bolívar (Cabimas/Lagunillas/Santa Rita) sobre la Carretera Lara–Zulia pertenece al Estado Zulia; la coordenada de MO en Barinas es completamente errónea.'
    ),
    87: (
        'estado_declarado', 'alta',
        'Distr. Tovar, Los Giros near El Osa (van der Werff & Ortiz #5718)',
        'duplicado GBIF MO 1258818908 («Mérida, Distr. Tovar, Los Giros near El Osa», 8.4314,-71.7211); IGVSB (Mun. Tovar = ME)',
        'El duplicado MO 1258818908 de van der Werff & Ortiz #5718 confirma «Mérida, Distr. Tovar, Los Giros near El Osa» (8.4314,-71.7211), en el Estado Mérida; la coordenada en U cae en Táchira.'
    ),
    88: (
        'pendiente', 'media',
        '',
        '',
        '«Inmediaciones de El Portachuelo, vía La Grita-Tovar» se ubica exactamente en el límite entre Táchira (Mun. Jáuregui) y Mérida (Mun. Rivas Dávila), con colectas de ambos estados en GBIF, y la coordenada de US (8.3378,-71.2802) es errónea (65 km al este cerca de Ejido).'
    ),
    89: (
        'estado_declarado', 'alta',
        'Camino El Salto hacia Platanal, 4 km del camp. (Sanoja #1658)',
        'serie de colectas GBIF de E. Sanoja (#1585–1596, Campamento forestal El Platanal, Mun. Caroní, Bolívar)',
        'El Campamento forestal El Platanal y Camino El Salto pertenecen al Municipio Caroní, Estado Bolívar (corroborado por la serie coetánea de Sanoja #1585–1596); la coordenada de ASU cae erróneamente en Delta Amacuro.'
    ),
    90: (
        'coordenada', 'alta',
        'Estanques; Arriba de El Paramito, páramo de Quirorá',
        'docs/explorador/data/estados.geojson y IGVSB (Estanques y Páramo de Quirorá, Mun. Sucre = ME)',
        'Estanques y el Páramo de Quirorá pertenecen al Municipio Sucre del Estado Mérida; MO interpretó «Municipio Sucre» como Estado Sucre. Confirma la coordenada en ME.'
    ),
    91: (
        'estado_declarado', 'alta',
        'Caroní Mun., Terrenos de Bauxiven (W. Díaz #3010)',
        'IGVSB (Mun. Caroní = BO); colectas del mismo día de W. Díaz (#2992–3008) en Bolívar',
        'Municipio Caroní y los terrenos de Bauxiven están en el Estado Bolívar (confirmado por county=Caroní Mun. y las colectas del mismo día de W. Díaz); la coordenada de NY cae erróneamente al norte del Orinoco en Anzoátegui.'
    ),
    92: (
        'estado_declarado', 'alta',
        'Mun. Casacoima [Cadacoima], Río Orinoco, Castillos de Guayana',
        'IGVSB Limites_municipales_de_venezuela (Mun. Casacoima = DA)',
        'Municipio Casacoima y Castillos de Guayana (margen derecha del Orinoco) pertenecen a Delta Amacuro; la coordenada de MO cae erróneamente en Anzoátegui.'
    ),
    93: (
        'coordenada', 'alta',
        'municipality=Boca del Pao, río Pao (Dto. Miranda, Anzoátegui)',
        'IGVSB (Mun. Francisco de Miranda / Boca del Pao = AN); serie coetánea A. Castillo (#1761, G095)',
        'Boca del Pao y el Río Pao pertenecen al Municipio Francisco de Miranda (antiguo Dto. Miranda), Estado Anzoátegui; UNICAMP interpretó «Dto. Miranda» como Estado Miranda. Confirma la coordenada en AN.'
    ),
    94: (
        'coordenada', 'alta',
        'Between El Molino and ridge above San Isidro (Steyermark #56513, 2662 m)',
        '7 colectas del mismo día de J. Steyermark en Mérida; docs/explorador/data/estados.geojson (El Molino, Mun. Arzobispo Chacón = ME)',
        'El Molino (2662 m s. n. m.) y 7 colectas del mismo día de Steyermark corresponden al Estado Mérida, no a Miranda; confirma la coordenada en ME.'
    ),
    95: (
        'coordenada', 'alta',
        'Edo. Anzótagui. Dto. Miranda. Sector El Tramojo (municipality=Boca del Pao)',
        'etiqueta literal GBIF 3696045301 (UNICAMP); IGVSB (Mun. Francisco de Miranda / Boca del Pao = AN)',
        'La propia etiqueta imprime literalmente «Edo. Anzótagui. Dto. Miranda» (Boca del Pao); UNICAMP cargó «Miranda» en stateProvince por confusión con el distrito. Confirma la coordenada en AN.'
    ),
    96: (
        'pendiente', 'media',
        '',
        '',
        'Aunque «Anzoátegui, Mun. Independencia» es geográficamente imposible a -62.32°W (45 km al este de Anzoátegui), el tramo del Orinoco «Entre Isla Playa Iguana y Punta Cabrial» limita entre Monagas y Delta Amacuro y las colectas del mismo día de W. Díaz se contradicen (INBIO=Monagas vs. MO #6574=Delta Amacuro, Mun. Casacoima).'
    ),
    97: (
        'estado_declarado', 'alta',
        'Middle Orinoco River; Caruto (habitat: Parmana; llanos)',
        'campo habitat del propio registro GBIF 1802845749 (USF: «Parmana; llanos»); colectas GBIF de Tamayo #4100, Cruxent #137 y C.E. Smith en Parmana, Guárico',
        'El propio campo habitat del registro especifica «Parmana; llanos», localidad de la margen izquierda del Orinoco medio en el Municipio Leonardo Infante, Estado Guárico; USF geocodificó «Caruto» a un homónimo en Monagas a 282 km.'
    ),
    98: (
        'pendiente', 'media',
        '',
        '',
        'La etiqueta dice literalmente «Near the border between Estado Bolivar and Territorio Delta Amacuro», localidad limítrofe sin topónimo específico que permita asignar uno de los dos estados.'
    ),
    99: (
        'estado_declarado', 'alta',
        'Río Yabo, sector Paso Marcano (G. Aymard #12126)',
        'estudios florísticos de G. Aymard sobre bosques de galería-morichales del Río Yabo, sureste del Estado Anzoátegui; docs/explorador/data/estados.geojson',
        'Río Yabo / sector Paso Marcano corresponde al área de estudio de Gerardo Aymard en los Llanos orientales del sureste del Estado Anzoátegui; la coordenada en NY cae erróneamente 191 km al oeste en Guárico.'
    ),
    100: (
        'pendiente', 'media',
        '',
        '',
        'La etiqueta declara explícitamente ambos estados («Bolivar/Delta Amacuro. Río Grande o Toro») y data-curacion/lugares_obras.csv clasifica Río Toro como «DA BO».'
    ),
    101: (
        'pendiente', 'media',
        '',
        '',
        'Duplicado de G100 (Breteler #3817): la etiqueta declara explícitamente ambos estados («Bolivar/Delta Amacuro. Río Grande o Toro») y lugares_obras.csv clasifica Río Toro como «DA BO».'
    ),
    102: (
        'pendiente', 'media',
        '',
        '',
        'La etiqueta dice «dry savanna between Coloradito- Mata-negra Monogas»: Coloradito está en Anzoátegui (8.75,-63.49) y Mata Negra en Monagas (Mun. Libertador), de modo que el tramo entre ambos cruza el límite estatal AN/MO sin kilometraje que decida.'
    ),
    103: (
        'estado_declarado', 'alta',
        '5 km W of Merida-Barinas boundary on road to Barinas',
        'docs/explorador/data/estados.geojson (5 km al oeste del límite Mérida–Barinas sobre la vía a Barinas = ME)',
        'Al estar Mérida al oeste de Barinas en la carretera Santo Domingo–Barinitas, un punto situado 5 km al oeste del límite Mérida–Barinas cae en el Estado Mérida; INPA geocodificó hacia Barinas.'
    ),
    104: (
        'estado_declarado', 'alta',
        'Caño La Pica (Aymard & Schargel #12106)',
        'estudios de Schargel & Aymard sobre Caño La Pica (Apure), OpenDataBio-INPA para Aymard #12106 y 10 colectas GBIF de Davidse & González en Dtto. Pedro Camejo, Apure',
        'Caño La Pica (cuenca Capanaparo–Cinaruco) pertenece al Estado Apure, sitio clásico de estudio de Aymard y Schargel; la coordenada de MO (8.8833,-67.5, cerca de Calabozo, Guárico) es errónea.'
    ),
    105: (
        'estado_declarado', 'alta',
        'county=Uribante; 3 km outside Siberia on road to Pegonero',
        'IGVSB (Mun. Uribante = TA); 109 colectas del mismo día en Táchira',
        'Municipio Uribante y Siberia (vía Pegonero) pertenecen al Estado Táchira (corroborado por county=Uribante y 109 colectas del mismo día); la coordenada de F cae erróneamente en Mérida.'
    ),
    106: (
        'pendiente', 'media',
        '',
        '',
        'Llano Corredor en el Páramo de Guirigay se extiende en la franja limítrofe Trujillo–Mérida: el registro US declara Mérida (county=Rangel) con coordenada en Trujillo y las colectas del mismo viaje de López Figueiras (1972-10-16/22) se reparten entre Trujillo (9) y Mérida (8).'
    ),
    107: (
        'coordenada', 'alta',
        'county=Sucre, Sector Las Cruces (330 m, Niño & Canelón #6062, 2018-06-21)',
        'IGVSB (Mun. Sucre, Portuguesa); colecta del mismo día de Niño & Canelón en Portuguesa (9.3746,-69.9881); sector Las Cruces, Mun. Sucre (Biscucuy), Portuguesa',
        'Las Cruces a 330 m en el Municipio Sucre (coordenada 9.2119,-69.9192 y colecta del mismo día de Niño & Canelón en Portuguesa) corresponde al Municipio Sucre del Estado Portuguesa (Biscucuy), no al Municipio Sucre de Trujillo (llanura lacustre a 100 km al NO).'
    ),
    108: (
        'estado_declarado', 'alta',
        'Sta. Cruz de Bucaral hasta La Taza, 3 km',
        'IGVSB Limites_municipales_de_venezuela (Santa Cruz de Bucaral, capital del Mun. Unión = FA)',
        'Santa Cruz de Bucaral (capital del Municipio Unión) está en el Estado Falcón; FTG asignó una coordenada errónea en Portuguesa.'
    ),
    109: (
        'estado_declarado', 'alta',
        'county=Moran; C. 4 km SW of Guarico',
        'IGVSB (Mun. Morán = LA); duplicado WIS («Dto. Morán; 4 km SW of Guárico», Lara)',
        'Parroquia Guárico, Municipio Morán pertenece al Estado Lara (confirmado por county=Moran y duplicado en WIS); la coordenada de TEX cae ligeramente al sur en Portuguesa.'
    ),
    110: (
        'estado:AR', 'alta',
        'El Limón, Maracay [Yaracay], Aragua (B. Trujillo #2987)',
        'etiqueta literal («Aragua») y colecta del mismo día de B. Trujillo #2980 («El Limón, Maracay, Edo. Aragua»)',
        'La propia etiqueta imprime «Aragua» y la colecta #2980 del mismo día confirma «El Limón, Maracay, Edo. Aragua»; FTG transcribió «Maracay» como «Yaracay» (asignando Yaracuy) y geocodificó erróneamente en Anzoátegui.'
    ),
    111: (
        'coordenada', 'alta',
        'Páramo de Jabón. P.N. Dinira, fila cerca de la cumbre del Pico del Jabón',
        '49 colectas del mismo día de Riina et al. en NY («Estado Trujillo (límite con Lara), P.N. Dinira, Páramo de Jabón»); data-curacion/protologos_ubicacion.csv (TR)',
        'Las 49 colectas originales de esta misma expedición en NY (1999-08-14) declaran Estado Trujillo (límite con Lara) y protologos_ubicacion.csv sitúa P.N. Dinira, Páramo de Jabón en TR; Mérida (declarado por US) queda a 77 km.'
    ),
    112: (
        'coordenada', 'alta',
        '15 km de la Barra de Cocuina hacia La Horqueta',
        'data-curacion/lugares_obras.csv (Barra de Cocuina = DA)',
        'Barra de Cocuina y La Horqueta pertenecen al Estado Delta Amacuro, no a Bolívar; confirma la coordenada en DA.'
    ),
    113: (
        'estado_declarado', 'alta',
        'Parque Nacional Guaramacal, sector El Paramito, Camino Real Paramito - Batatal (county=Sucre, Portuguesa)',
        'IGVSB (Mun. Sucre, Portuguesa); duplicados US/NY en 9.32,-70.07 (PO)',
        'Misma serie que G017 y G018 (county=Sucre, Portuguesa): MO omitió un cero en la longitud (-70.6883 en vez de -70.0688), desplazando la coordenada a Trujillo.'
    ),
    114: (
        'estado_declarado', 'alta',
        'Pedraza Mun., East of Carrizal (La Escaza), south bank of Rio Canagua, trail to Santa Gertrudis',
        'IGVSB (Mun. Pedraza = BA); duplicados de Dorr #5684 en 8.65,-70.77 (Barinas)',
        'Municipio Pedraza y Río Canaguá (Carrizal / La Escaza) están en el Estado Barinas; NY tecleó latitud 9.65 en lugar de 8.65 (presente en duplicados), desplazando el punto a Trujillo.'
    ),
    115: (
        'estado_declarado', 'media',
        'sector El Potrero a ser inundado (A. Fernández #1001.b, 1984-01-15)',
        'itinerario GBIF de A. Fernández en enero de 1984 (#799–836, Embalse de Guri, Bolívar); Mapcarta (El Potrero, Bolívar)',
        'En enero de 1984 Ángel Fernández (#799–836) realizaba el inventario de áreas a inundar del Embalse de Guri en Bolívar, donde existe el sector El Potrero; FTG geocodificó «El Potrero» a Monagas a 160 km.'
    ),
    116: (
        'estado_declarado', 'alta',
        'Parque Nacional Quebrada El Toro [Gumbrada el Toro]',
        'data-fuentes/gis/parques_nacionales/parques_nacionales/230729_ANP_VEN_WGS84.dbf (P.N. Cueva de la Quebrada El Toro = FA)',
        'El Parque Nacional Cueva de la Quebrada El Toro pertenece al Estado Falcón; la coordenada de FTG cae erróneamente en Lara.'
    ),
    117: (
        'estado_declarado', 'alta',
        'Infante; Parque Nacional Aguaro-Guariquito: Morichal San Ramón (Delascio et al. #11438)',
        'duplicado GBIF MO 1260138961 de Delascio et al. #11438; 230729_ANP_VEN_WGS84 (P.N. Aguaro-Guariquito = GU)',
        'El duplicado MO 1260138961 de Delascio et al. #11438 confirma «Guárico, Infante, Parque Nacional Aguaro-Guariquito: Morichal San Ramón»; la coordenada de U cae erróneamente en Cojedes.'
    ),
    118: (
        'estado_declarado', 'alta',
        'E of Rio Grande, directly E of El Palmar',
        'data-curacion/lugares_obras.csv (Este de Río Grande, ENE de El Palmar = DA); duplicado MO de Gentry & Berry #14941 en 8.05,-61.62 (DA)',
        'Al este de Río Grande / El Palmar pertenece a Delta Amacuro (confirmado por lugares_obras.csv y el duplicado MO en 8.05,-61.62); la coordenada de USF cae erróneamente en Guárico.'
    ),
    119: (
        'estado:DF', 'alta',
        'Parque Zoológico de Caricuao [Parque Zoologica de Caricua]',
        'IGVSB / docs/explorador/data/estados.geojson (Parroquia Caricuao, Mun. Libertador, Caracas = DF)',
        'El Parque Zoológico de Caricuao (Parroquia Caricuao, Municipio Libertador, Caracas) pertenece al Distrito Capital (DF), no a Dependencias Federales (declarado por FTG) ni a Lara (coordenada errónea).'
    ),
    120: (
        'estado_declarado', 'alta',
        'Los Caracas [Los Cavacas] (Aristeguieta #3825)',
        'colectas correlativas GBIF de L. Aristeguieta (#3834–#3835, feb. 1959: «Los Caracas, Distrito Federal»); regla del portal (Vargas/La Guaira se integra en DF)',
        'Las colectas correlativas #3834–#3835 de Aristeguieta (feb. 1959) confirman «Los Caracas, Distrito Federal» (errata «Los Cavacas»); en el portal Vargas/La Guaira se agrupa en DF. La coordenada de US en Zulia es errónea.'
    ),
}

assert set(DECISIONS.keys()) == set(range(1, 121)), "Missing or extra decision keys!"

VALID_PROPUESTAS_SIMPLE = {'coordenada', 'estado_declarado', 'excluir', 'pendiente'}
VALID_STATES = {'AM','AN','AP','AR','BA','BO','CA','CO','DA','DE','DF','FA','GU','LA','ME','MI','MO','NE','PO','SU','TA','TR','YA','ZU'}

out_rows = []
for idx in range(1, 121):
    p_row = pending_rows[idx - 1]
    d_entry = dossier[idx - 1]
    grp = d_entry['group']
    # Verify exact row alignment
    for k in ('lat', 'lon', 'institucion', 'estado_declarado'):
        assert p_row[k] == grp[k], f"Mismatch at G{idx:03d} col {k}: {p_row[k]} vs {grp[k]}"

    gids = [x.strip() for x in grp['gbif_ids'].split() if x.strip()]
    rep_rec = d_entry['sample_recs'][0] if d_entry['sample_recs'] else {}
    lv = None
    rep_gid = gids[0]
    for x in gids:
        if x in live and 'error' not in live[x]:
            lv = live[x]
            rep_gid = x
            break

    # Build etiqueta_transcrita faithfully from raw record + live GBIF fields
    parts = []
    col_str = (rep_rec.get('recordedBy') or '').strip()
    num_str = (rep_rec.get('recordNumber') or '').strip()
    dt_str = (rep_rec.get('eventDate') or '').strip()
    if col_str or num_str:
        head = f"{col_str} {num_str}".strip()
        if dt_str:
            head += f" ({dt_str})"
        parts.append(head)
    st_val = (lv.get('stateProvince') if lv else rep_rec.get('stateProvince')) or ''
    if st_val:
        parts.append(f"stateProvince={st_val}")
    if lv and lv.get('county'):
        parts.append(f"county={lv['county']}")
    if lv and lv.get('municipality'):
        parts.append(f"municipality={lv['municipality']}")
    loc_val = (lv.get('locality') if lv and lv.get('locality') else rep_rec.get('locality')) or ''
    if loc_val:
        parts.append(loc_val.replace('\r', ' ').replace('\n', ' ').strip())
    else:
        parts.append('(sin localidad)')
    if lv and lv.get('habitat'):
        parts.append(f"habitat={lv['habitat'].replace(chr(10), ' ').strip()}")
    if lv and lv.get('occurrenceRemarks') and idx in (33, 96):
        parts.append(f"remarks={lv['occurrenceRemarks'].replace(chr(10), ' ').strip()}")
    if lv and lv.get('locationRemarks') and idx == 34:
        parts.append(f"locationRemarks={lv['locationRemarks'].replace(chr(10), ' ').strip()}")
    elev = (rep_rec.get('elevation') or '').strip()
    if elev:
        parts.append(f"alt={elev} m")
    cat = (lv.get('catalogNumber') if lv and lv.get('catalogNumber') else rep_rec.get('catalogNumber')) or ''
    if cat:
        parts.append(f"cat={grp['institucion']}:{cat}")

    etiqueta = ' | '.join(parts)

    url_museo = (lv.get('references') or '').strip() if lv else ''
    if not url_museo:
        url_museo = f"https://www.gbif.org/occurrence/{rep_gid}"
    url_imagen = ''
    if lv and lv.get('media'):
        m = lv['media']
        url_imagen = m[0] if isinstance(m, list) and m else (m if isinstance(m, str) else '')

    prop, conf, topo, fuente, motivo = DECISIONS[idx]

    # Strict validation
    if prop.startswith('estado:'):
        st_code = prop.split(':', 1)[1]
        assert st_code in VALID_STATES and st_code != 'VA', f"Invalid third state {st_code} at G{idx:03d}"
        assert st_code != p_row['estado_declarado'] and st_code != p_row['estado_coordenada'], f"estado:{st_code} is not a third state at G{idx:03d}"
    else:
        assert prop in VALID_PROPUESTAS_SIMPLE, f"Invalid propuesta {prop} at G{idx:03d}"
    assert conf in ('alta', 'media'), f"Invalid confianza {conf} at G{idx:03d}"
    if prop != 'pendiente':
        assert topo.strip() and fuente.strip(), f"Missing toponimo_decisivo/fuente_toponimo at G{idx:03d}"
    else:
        assert topo == '' and fuente == '', f"Pending row G{idx:03d} should have empty topo/fuente"

    out_rows.append({
        'lat': p_row['lat'],
        'lon': p_row['lon'],
        'institucion': p_row['institucion'],
        'estado_declarado': p_row['estado_declarado'],
        'gbif_ids_revisados': ' '.join(gids),
        'etiqueta_transcrita': etiqueta,
        'url_museo': url_museo,
        'url_imagen': url_imagen,
        'propuesta': prop,
        'confianza': conf,
        'motivo': motivo,
        'toponimo_decisivo': topo,
        'fuente_toponimo': fuente,
    })

csv_path = os.path.join(OUT, 'propuestas_conflictos.csv')
fieldnames = [
    'lat', 'lon', 'institucion', 'estado_declarado',
    'gbif_ids_revisados', 'etiqueta_transcrita', 'url_museo', 'url_imagen',
    'propuesta', 'confianza', 'motivo', 'toponimo_decisivo', 'fuente_toponimo'
]
with open(csv_path, 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    w.writerows(out_rows)

# Print full summary statistics
c_prop = Counter(r['propuesta'] for r in out_rows)
c_conf = Counter((r['propuesta'], r['confianza']) for r in out_rows)
recs_by_prop = Counter()
for r, p_row in zip(out_rows, pending_rows):
    recs_by_prop[r['propuesta']] += int(p_row['registros'])

print(f"Wrote {csv_path} ({len(out_rows)} rows, {sum(int(p['registros']) for p in pending_rows)} total records)")
print("\n=== BREAKDOWN BY PROPUESTA ===")
for k, v in sorted(c_prop.items(), key=lambda x: -x[1]):
    print(f"  {k:18s}: {v:3d} groups ({recs_by_prop[k]:3d} records)")
print("\n=== BREAKDOWN BY (PROPUESTA, CONFIANZA) ===")
for (p, c), v in sorted(c_conf.items()):
    print(f"  {p:18s} | {c:5s} : {v:3d}")
print("\n=== THIRD-STATE (estado:XX) CASES ===")
for i, r in enumerate(out_rows, 1):
    if r['propuesta'].startswith('estado:'):
        p = pending_rows[i-1]
        print(f"  G{i:03d} ({p['registros']} recs): {p['institucion']} decl={p['estado_declarado']} coord={p['estado_coordenada']} -> {r['propuesta']} | {r['toponimo_decisivo']}")
print("\n=== PENDIENTE CASES ===")
for i, r in enumerate(out_rows, 1):
    if r['propuesta'] == 'pendiente':
        p = pending_rows[i-1]
        print(f"  G{i:03d} ({p['registros']} recs): {p['institucion'] or '-'} decl={p['estado_declarado']} coord={p['estado_coordenada']} | {r['motivo'][:100]}")
print("\n=== EXCLUIR CASES ===")
for i, r in enumerate(out_rows, 1):
    if r['propuesta'] == 'excluir':
        p = pending_rows[i-1]
        print(f"  G{i:03d} ({p['registros']} recs): {p['institucion']} decl={p['estado_declarado']} coord={p['estado_coordenada']} | {r['toponimo_decisivo']}")
