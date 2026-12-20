# Tarea 9 (`conflictos_2`): Auditoría de los 120 grupos pendientes de `conflictos_estado_gbif.csv`

Fecha: 2026-12-19  
Entregable principal: [`propuestas_conflictos.csv`](propuestas_conflictos.csv)  
Fuente auditada: `data-curacion/conflictos_estado_gbif.csv` (120 grupos con `decision_aplicada = pendiente`, 245 registros en total).

---

## 1. Resumen de resultados

Se revisaron los **120 grupos pendientes** (245 registros) cruzando:
- Las filas originales de `data-fuentes/gbif_venezuela.zip` (165 `gbifID` de muestra + búsqueda de duplicados exactos por colector/número e itinerarios del mismo día).
- La API en vivo de GBIF (`https://api.gbif.org/v1/occurrence/<id>`) para los 120 grupos (`live_gbif_120.json`: `county`, `municipality`, `habitat`, `occurrenceRemarks`, `locationRemarks`, `references` y `media`).
- Las fuentes geográficas oficiales del proyecto (`docs/explorador/data/estados.geojson`, `data-curacion/lugares_obras.csv`, `data-curacion/lugares_mapa.csv`, `data-curacion/protologos_ubicacion.csv`, `data-fuentes/gis/municipios/Limites_municipales_de_venezuela_IGVSB_WGS84`, `data-fuentes/gis/parques_nacionales/parques_nacionales/230729_ANP_VEN_WGS84.dbf`, `INE_2001_parroquias_sucre`) y verificación toponímica externa puntual para localidades rurales no listadas localmente.

| Propuesta | Grupos | % grupos | Registros | % registros | Confianza `alta` | Confianza `media` |
|---|---:|---:|---:|---:|---:|---:|
| `estado_declarado` | 58 | 48,3 % | 97 | 39,6 % | 56 | 2 |
| `coordenada` | 39 | 32,5 % | 110 | 44,9 % | 34 | 5 |
| `estado:XX` (tercer estado) | 6 | 5,0 % | 7 | 2,9 % | 6 | 0 |
| `excluir` | 1 | 0,8 % | 1 | 0,4 % | 1 | 0 |
| **Subtotal resueltos** | **104** | **86,7 %** | **215** | **87,8 %** | **97** | **7** |
| `pendiente` (sin topónimo decisivo o limítrofe) | 16 | 13,3 % | 30 | 12,2 % | 0 | 16 |
| **Total** | **120** | **100,0 %** | **245** | **100,0 %** | **97** | **23** |

- Formato de [`propuestas_conflictos.csv`](propuestas_conflictos.csv): mismas 11 columnas exactas de la Fase B (`lat,lon,institucion,estado_declarado,gbif_ids_revisados,etiqueta_transcrita,url_museo,url_imagen,propuesta,confianza,motivo`), con las 4 columnas clave idénticas carácter a carácter a `data-curacion/conflictos_estado_gbif.csv`, más dos columnas explícitas `toponimo_decisivo,fuente_toponimo` (además de incluirse en `motivo`).
- Nunca se usó el código `VA` (Vargas/La Guaira se integra en `DF`).
- Ninguna localidad limítrofe ni ambigua se forzó a un estado: las 16 quedan en `pendiente`.

---

## 2. Casos de tercer estado (`estado:XX`, 6 grupos / 7 registros)

| Fila CSV | Grupo | Clave (`lat,lon,inst,decl`) | Coord. | Regs. | Propuesta | Topónimo decisivo y prueba |
|---:|---|---|---|---:|---|---|
| 17 | G016 | `7.75,-62.45,MO,AM` | `BO` | 2 | `estado:DA` | `Depto. A. Diaz. medio Rio Grande, 60 km NE de El Palmar` (IGVSB: Mun. Antonio Díaz = `DA` + 308 colectas del mismo día en `DA`). |
| 46 | G045 | `10.9809,-71.0528,ASC,GU` | `FA` | 1 | `estado:ZU` | `6 km SW of Casigua` (C. Johnson `#4546`, `1989-02-22`; itinerario del mismo día: `#4541` Encontrados ZU, `#4549` `10 km SW of Casigua` `8.68,-72.58` ZU, `#4558` San José ZU = Casigua-El Cubo, `ZU`). |
| 51 | G050 | `3.0167,-65.6167,MEL,ZU` | `AM` | 1 | `estado:LA` | `39 km E of El Venado` (C.D. Johnson `#3853-85`, `457 m`, `1985-01-30`): El Venado (`10.07°N,-70.92°W`, `ZU`) dista solo ~11 km del límite con Lara; 39 km al E sobre la carretera Lara–Zulia (`~10.07°N,-70.56°W`) cae ~28 km dentro de `LA` (`estados.geojson`), coherente con el trayecto Altagracia [29 ene] → Churuguara [31 ene]. |
| 86 | G085 | `8.0598,-66.5881,FTG,AR` | `GU` | 1 | `estado:AN` | `14 km W Aataqua [Aragua] de Barcelona`: Aragua de Barcelona (`9.455,-64.829`) y 14 km al O (`~9.455,-64.957`) caen íntegramente dentro de `AN` (`estados.geojson`). FTG confundió Aragua de Barcelona con el Estado Aragua. |
| 111 | G110 | `9.2998,-64.6143,FTG,YA` | `AN` | 1 | `estado:AR` | `El Limonm. Yaracay [Maracay], Aragua` (B. Trujillo `#2987`; `#2980` del mismo día confirma `El Limón, Maracay, Edo. Aragua`). Errata OCR `Maracay` → `Yaracay`. |
| 120 | G119 | `9.7748,-69.248,FTG,DE` | `LA` | 1 | `estado:DF` | `Parque Zoologica de Caricua` [Parque Zoológico de Caricuao]: Parroquia Caricuao, Municipio Libertador, Caracas = `DF` (`IGVSB` / `estados.geojson`). |

---

## 3. Caso `excluir` (1 grupo / 1 registro)

- **Fila 21 (`G020`, `10.4833,-66.85,MO,DF`, 1 registro, GBIF `1260625609`):** etiqueta dice literalmente *«Cultivado en Jardín Botánico, Ciudad Universitaria; flores. Caracas.»* Siguiendo el precedente de `conflictos_estado_gbif.csv` para ejemplares cultivados en jardines botánicos (`excluir`), se propone `excluir` (`alta`), anotando en `motivo` que geográficamente corresponde a `DF`.
- **Nota adicional (`G028`, fila 29, `10.4167,-66.8,MO,ME` → `coordenada` `MI`):** la etiqueta dice *«Used for shade in coffee plantation, Los Mariches»*. Geográficamente es inequívocamente Miranda (`coordenada`, `alta`), pero se deja constancia en `motivo` de su condición de planta sembrada como sombra en cafetal por si el curador prefiere excluirla junto a los cultivados.

---

## 4. Casos que permanecen `pendiente` (16 grupos / 30 registros)

Todos se dejan en `pendiente` en cumplimiento estricto de la regla (*«Si no hay topónimo que decida, déjalo pendiente»*):

1. **Localidades expresamente limítrofes (8 grupos / 8 registros):**
   - `G037` (`FTG`, `PO/LA`, *Aymard 2193*): *«DistriLara on ther edge of Portuguesa, at San Isidro, 25 km before the exit to Guarico»*; duplicados MO/US/INBIO dicen *«Límites de Portuguesa con Lara»*, repartidos entre `LA` y `PO`.
   - `G063` (`US`, `BO/AM`, *Brewer-Carías 45*): *«Cerro Yaví, 60 km NE of; on Bolívar/Amazonas border»*.
   - `G077` (`US`, `BO/AP`, *Fariñas 45*): *«Isla de Cuba, entre los estados Apure y Bolivar»*.
   - `G083` (`MO`, `ME/fuera`), `G098` (`INPA`, `BO/DA`), `G100` (`MO`, `BO/DA`) y `G101` (`VEN`, `BO/DA`): los cuatro declaran explícitamente límite Bolívar / Delta Amacuro (*«Border between Estado Bolivar and Territorio Delta Amacuro»* / *«Bolivar/Delta Amacuro. Río Grande o Toro»*; `lugares_obras.csv` asigna `Río Toro = DA BO`).
   - `G088` (`US`, `TA/ME`, *López Figueiras 9147*): *«Inmediaciones de El Portachuelo, vía La Grita-Tovar»* — paso montañoso exactamente en el límite Táchira/Mérida (con colectas de ambos estados en GBIF y coordenada de US errónea a 65 km cerca de Ejido).
   - `G106` (`US`, `ME/TR`, *López Figueiras 8868*): *«Páramo de Guirigay. Llano Corredor»* — altiplanicie limítrofe Trujillo–Mérida (`county=Rangel` en US frente a coordenada en Trujillo; mismo viaje con 9 colectas en Trujillo y 8 en Mérida).
2. **Carreteras o tramos interestatales sin kilometraje ni localidad puntual (3 grupos / 16 registros):**
   - `G003` (`U`, `BO/AM`, 14 regs., *Wessels Boer 1943–1946*): sin localidad en U; duplicado NY indica *«Along road from Puerto Ayacucho to Puerto Páez»*, vía que cruza Amazonas y Bolívar sin punto intermedio.
   - `G042` (`USF`, `ZU/FA`): *«Along road from Ciudad Ojeda to Mene de Mauroa»* (cruza Zulia y Falcón).
   - `G102` (`FTG`, `MO/AN`, *Tamayo 3533*): *«dry savanna between Coloradito- Mata-negra Monogas»* (`Coloradito` está en Anzoátegui y `Mata Negra` en Monagas; aunque añade «Monogas», el transecto cruza ambos estados).
3. **Contradicción interna o mezcla de etiquetas en el museo (3 grupos / 4 registros):**
   - `G014` (`MO`, `AN/BO`, 2 regs., *L. Chacón 659–660*): combina `Municipio Independencia` (`AN`) con `Vía Moitaco` (`BO`, donde además cae la coordenada), sin duplicado que aclare la discrepancia.
   - `G075` (`US`, `SU/BO`, *Steyermark & Gibson 95695*): error de mezcla en la base de datos de US (`locality` dice Península de Paria, Sucre, mientras `habitat` y el duplicado en NY dicen Río Nichare, Bolívar).
   - `G096` (`IVIC`, `AN/MO`, *W. Díaz 6572*): `Anzoátegui, Mun. Independencia` es imposible a `-62.32°W`, pero el tramo fluvial del Orinoco (*«Entre Isla Playa Iguana y Punta Cabrial»*) limita entre Monagas y Delta Amacuro y las colectas del mismo día de *W. Díaz* se contradicen (`INBIO = Monagas` vs. `MO #6574 = Delta Amacuro, Mun. Casacoima`).
4. **Etiqueta sin ningún topónimo (1 grupo / 1 registro):**
   - `G031` (`MO`, `AM/MI`, *M. L. García Scholtz 20*): *«Crece espontaneamente enterrenos baldios.»* (sin topónimo; aunque la colectora solo colectó en Caracas/Miranda y MO reutilizó la coordenada de su `#12` en Caurimare, sin topónimo en la etiqueta queda pendiente).

---

## 5. Notas sobre los 7 grupos resueltos con `confianza = media`

- **`G001` (`MO`, 48 regs.), `G065` (`CAS`, 1 reg.), `G066` (`WIS`, 1 reg.) — `Laguna El Sillón y Caño Mariguaca. 78 km NE Puerto Ayacucho` (`decl=AM`, `coord=BO`) → `coordenada` (`media`):** el sitio geográfico (78 km NE de Puerto Ayacucho, cuenca Parguaza/Serranía de Mariguaca) y sus coordenadas (`5.8167,-66.8333`) caen 13,9 km dentro del Municipio Cedeño, Estado Bolívar, y los grupos de `US` y `NY` en este mismo punto ya están resueltos como `coordenada` en `conflictos_estado_gbif.csv`. Se marca `media` porque las etiquetas originales anotan `T.F. Amazonas, Dpto. Atures` (y el ejemplar de `IVIC` con `#6475` incluso tiene una localidad distinta: Cerro Cuao).
- **`G007` (`INBIO`, 5 regs., `Maigualida.`, *S. Elcoro*, `1988-05`) → `coordenada` (`media`):** aunque Sierra de Maigualida abarca `AM BO`, los ejemplares de *S. Elcoro* de mayo de 1988 en `US` (`1317680687`, `1456185251`) y `NY` (`1931213986`) en la misma coordenada exacta (`5.37,-64.93`) indican `Bolívar, Mun. Cedeño`, mientras INBIO asignó erróneamente `Amazonas / Manapiare` a varias colectas de Bolívar de Elcoro (incluso Río Nichare `G064`, Maripa y Caicara).
- **`G073` (`MO`, 1 reg., *Zent & Zent 1831*, `1998-10-02`) → `coordenada` (`media`):** la etiqueta conservó el encabezado genérico `Edos, Bolivar Amazonas`, pero las colectas correlativas del mismo día (`#1830` y `#1836`) confirman `San José de Kayama`, 29,8 km dentro de Bolívar.
- **`G040` (`FTG`, *R. Wingfield 5209*, `Santa Lucia arriba La Pana`) → `estado_declarado` (`FA`, `media`):** Wingfield (curador de CORO) colectaba en Falcón y Santa Lucía / La Peña son sectores de la Sierra de San Luis, Falcón; FTG geocodificó a Sucre (578 km).
- **`G115` (`FTG`, *A. Fernández 1001.b*, `1984-01-15`, `sector el Potrero a ser inundado`) → `estado_declarado` (`BO`, `media`):** corresponde al inventario de enero de 1984 de *Á. Fernández* (`#799–836`) en las zonas a inundar del Embalse de Guri, Bolívar; FTG geocodificó «El Potrero» a Monagas (160 km).

---

## 6. Control de calidad obligatorio: auditoría de 20 filas al azar

### Primera pasada (`seed=20261219`, 20 filas)
Al reabrir las fuentes originales de 20 filas al azar (`G021, G023, G027, G041, G045, G048, G059, G061, G064, G066, G068, G070, G072, G076, G077, G080, G088, G091, G111, G114`), todas las decisiones (`propuesta`) y transcripciones de etiqueta coincidieron (20/20), pero se detectaron **2 fallos en la columna `fuente_toponimo`**: `G023` (*Monumento Natural Alejandro de Humboldt*) y `G048` (*Isla La Orchila*) citaban `data-curacion/lugares_obras.csv` cuando esos dos topónimos no figuran en `lugares_obras.csv` sino en `230729_ANP_VEN_WGS84.dbf` y `docs/explorador/data/estados.geojson`, respectivamente.

Conforme a la regla (*«Si falla más de una, revisa la tabla entera»*), se ejecutó una comprobación automática sobre **las 120 filas completas** contra `lugares_obras.csv`, `lugares_mapa.csv`, `230729_ANP_VEN_WGS84.dbf`, `IGVSB` y `protologos_ubicacion.csv`, corrigiendo las 10 citas de `fuente_toponimo` afectadas (`G006, G008, G022, G023, G034, G038, G048, G078, G079, G116`).

### Verificación final tras corregir la tabla entera (`seed=20261220`, 20 filas al azar)

Se reabrieron `data-fuentes/gbif_venezuela.zip`, `live_gbif_120.json`, los duplicados citados y las capas/tablas del proyecto para una nueva muestra aleatoria de 20 filas (`scripts/13_verify_all_sources_and_reaudit.py`). Resultado: **20/20 coinciden (0 fallos)**.

| # | Fila CSV (Grupo) | Qué dice la fuente original reabierta | ¿Coincide? |
|---:|---|---|---|
| 1 | Fila 3 (`G002`) | `gbif_venezuela.zip` (`1456278791`, US): `Bolívar`, `Cerro San Borja, Río Orinoco` (*Wurdack & Monachino 39816*, `1955-12-12`). `lugares_obras.csv` sitúa `Cerro San Borja` en `BO`. Propuesta: `estado_declarado` (`alta`). | Sí |
| 2 | Fila 5 (`G004`) | `gbif_venezuela.zip` (`4905625422`, IVIC): `Dependencias Federales`, `Parque Nacional Mochima. Playa La Canoa, Isla Caracas del Oeste` (*Á. Fernández et al. 11638*). `INE_2001_parroquias_sucre` y `estados.geojson` sitúan Isla Caracas del Oeste en `SU`. Propuesta: `coordenada` (`alta`). | Sí |
| 3 | Fila 13 (`G012`) | `gbif_venezuela.zip` (`1929039467`, NY): `Zulia`, `Along hwy. 17 between Maracaibo and Barquisimeto at Km 108, 1km W of Palmito, 128km E of E end of bridge over Lago Maraca` (*T.B. Croat 74742*). `estados.geojson` sitúa `10.08,-70.33` (Palmarito/El Palmito, Mun. Torres) en `LA`. Propuesta: `coordenada` (`alta`). | Sí |
| 4 | Fila 14 (`G013`) | `gbif_venezuela.zip` (`1260547208`, MO): `Amazonas`, `High Forest. Caño Mosquito.` (*Zent & Zent zhmo-1414*). Duplicado `IVIC 4905666803` (`5.8393,-65.4498`): `AMAZONAS. Municipio Manapiare. Caño Mosquito. Cuenca del río Parucito`; `lugares_obras.csv` = `AM`. Propuesta: `estado_declarado` (`alta`). | Sí |
| 5 | Fila 22 (`G021`) | `gbif_venezuela.zip` (`2284220526`, US): `Zulia`, `Along Hwy. 17 between Maracaibo and Barquisimeto and Km 10/8, 1 km W of Palmito...` (*T.B. Croat 74738A*). `estados.geojson` (`10.08,-70.33`) = `LA`. Propuesta: `coordenada` (`alta`). | Sí |
| 6 | Fila 24 (`G023`) | `gbif_venezuela.zip` (`1258091397`, MO): `Miranda`, `Monumento Natural Alejandro de Humboldt, La Paila` (*W. Meier 3588*). `230729_ANP_VEN_WGS84.dbf` (P.N. El Guácharo) y `estados.geojson` (`10.1667,-63.55`) = `MO`. Propuesta: `coordenada` (`alta`). | Sí |
| 7 | Fila 30 (`G029`) | `gbif_venezuela.zip` + API GBIF (`4905608277`, IVIC): `stateProvince=Aragua`, `county=Libertador`, `DISTRITO CApITAL. Municipio Libertador. Alrededores de El Junquito, en la vía hacia la Colonia Tovar. 2 km al SW de Tibroncito`. `IGVSB` Mun. Libertador = `DF`. Propuesta: `coordenada` (`alta`). | Sí |
| 8 | Fila 32 (`G031`) | `gbif_venezuela.zip` (`1260562112`, MO): `Amazonas`, `Crece espontaneamente enterrenos baldios.` (*M.L. García Scholtz 20*). Sin ningún topónimo en la etiqueta. Propuesta: `pendiente` (`media`). | Sí |
| 9 | Fila 39 (`G038`) | `gbif_venezuela.zip` (`233370768`, FTG): `Falcon`, `Sierra San Luis, 1.5 km 0 from Macuquita` (*van der Werff & Wingfield 3258*). `230729_ANP_VEN_WGS84.dbf` (P.N. Juan Crisóstomo Falcón / Sierra de San Luis) = `FA`. Propuesta: `estado_declarado` (`alta`). | Sí |
| 10 | Fila 41 (`G040`) | `gbif_venezuela.zip` (`122947019`, FTG): `Falcon`, `Santa Lucia arriba La Pana` (*R. Wingfield 5209*, `1978-04-15`). Sectores Santa Lucía / La Peña en Sierra de San Luis, Falcón (Wingfield, curador de CORO). Propuesta: `estado_declarado` (`media`). | Sí |
| 11 | Fila 47 (`G046`) | `gbif_venezuela.zip` (`1260248882`, MO): `Bolívar`, `Savanna with gallery forest in ravines, 6 km SW of La Tabla` (*Webster & Armbruster 23610*). La Tabla, Mun. Bolívar (Sierra de San Luis), Falcón; `estados.geojson` (`11.0167,-69.65`) = `FA`. Propuesta: `coordenada` (`alta`). | Sí |
| 12 | Fila 51 (`G050`) | `gbif_venezuela.zip` (`2595935027`, MEL): `Zulia`, `39 km E of El Venado.` (*C.D. Johnson 3853-85*, `1985-01-30`, `457 m`). El Venado (`10.07,-70.92`, `ZU`) + 39 km E (`~10.07,-70.56`) cae en `LA` (`estados.geojson`). Propuesta: `estado:LA` (`alta`). | Sí |
| 13 | Fila 70 (`G069`) | `gbif_venezuela.zip` (`4061570047`): `Amazonas`, sin localidad (*F. Cardona P. 2926*). Duplicado `US 1456268696` (`6.0,-65.71`, `Amazonas`): `Cerro Ualipano, Río Parucito`; `lugares_obras.csv` = `AM`. Propuesta: `estado_declarado` (`alta`). | Sí |
| 14 | Fila 71 (`G070`) | `gbif_venezuela.zip` (`1260627103`, MO): `Amazonas`, `Cumbre Cerro Ualipano, situado a orillas del rio Parucite afluente del Manapiare y este del Ventuari` (*F. Cardona P. 2925*). Duplicado `US 1456472204` (`6.0,-65.71`, `Amazonas`); `lugares_obras.csv` y `lugares_mapa.csv` = `AM`. Propuesta: `estado_declarado` (`alta`). | Sí |
| 15 | Fila 73 (`G072`) | `gbif_venezuela.zip` (`1314871631`, MPEG): `stateProvince=Estado Portuguesa`, `locality=Apure` (*G. Davidse 14376*, `1978-02-20`). Etiqueta literal `Apure` + duplicados U/MNHN (`6.2667,-67.5167`, Dto. San Fernando, Apure). Propuesta: `coordenada` (`alta`). | Sí |
| 16 | Fila 74 (`G073`) | `gbif_venezuela.zip` (`1260533239`, MO): `Amazonas`, `Edos, Bolivar Amazonas, Venezual. High forest-savanna ectone` (*Zent & Zent 1831*, `1998-10-02`). Serie correlativa del mismo día (`#1830`, `#1836`) en `San José de Kayama`, Bolívar (`6.3135,-65.3577`, `estados.geojson` = `BO`). Propuesta: `coordenada` (`media`). | Sí |
| 17 | Fila 79 (`G078`) | `gbif_venezuela.zip` (`1260544656`, MO): `Amazonas`, `Dpto. Atabaop, 27 km al S-W de la Población de Santa Bárbara del Orinoco` (*Euler Marín 1205*). `IGVSB` Mun. Atabapo = `AM`. Propuesta: `estado_declarado` (`alta`). | Sí |
| 18 | Fila 95 (`G094`) | `gbif_venezuela.zip` (`4061072400`): `Miranda`, `Between El Molino and ridge above San Isidro. Drawf cool forest.` (*J. Steyermark 56513*, `1944-05-14`). 7 colectas del mismo día de Steyermark en Mérida; `estados.geojson` = `ME`. Propuesta: `coordenada` (`alta`). | Sí |
| 19 | Fila 96 (`G095`) | `gbif_venezuela.zip` + API GBIF (`3696045301`, UNICAMP): `stateProvince=Miranda`, `municipality=Boca del Pao`, `Edo. Anzótagui. Dto. Miranda.Sector El Tramojo.` (*A. Castillo 1761*). Etiqueta imprime literalmente `Edo. Anzótagui` + `IGVSB` Mun. Francisco de Miranda = `AN`. Propuesta: `coordenada` (`alta`). | Sí |
| 20 | Fila 116 (`G115`) | `gbif_venezuela.zip` + API GBIF (`122947025`, FTG): `Bolivar`, `county=El Potrero`, `sector el Potrero a ser inundado` (*A. Fernández 1001.b*, `1984-01-15`). Itinerario de *Á. Fernández* en ene. 1984 (`#799–836`, Embalse de Guri, Bolívar). Propuesta: `estado_declarado` (`media`). | Sí |
