"""
Integrador del Lote Descargado (BiblioFEP Llanos + Redalyc + Saber UCV + OpenAlex)
=================================================================================
1. Reintenta descargar el capítulo 09 de Flora de los Llanos (Magnoliopsida A) si faltó.
2. Extrae y valida contra WCVP los 17 nuevos inventarios regionales descargados.
3. Compila los capítulos sistemáticos (07..19) de "Flora vascular de los llanos de
   Venezuela" (Duno, Aymard & Huber, 2007) en una obra unificada con estados llaneros.
4. Actualiza `catalogo_obras.csv` y `zonas_regionales.geojson`.
"""

import csv
import json
import math
import re
import ssl
import sys
import urllib.request
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extraer_pdf_regional as ext

ROOT = Path(__file__).resolve().parent.parent
REG_DIR = ROOT / "data-fuentes" / "regionales"
PDF_DIR = REG_DIR / "pdfs"
CSV_DIR = REG_DIR / "csv"
CATALOGO_CSV = REG_DIR / "catalogo_obras.csv"
GEOJSON_PATH = ROOT / "docs" / "data" / "zonas_regionales.geojson"


def circle_polygon(lon, lat, radius_km=4.5, steps=24):
    coords = []
    dlat = radius_km / 111.0
    dlon = radius_km / (111.0 * math.cos(math.radians(lat)))
    for i in range(steps):
        ang = 2 * math.pi * i / steps
        coords.append([round(lon + dlon * math.cos(ang), 5), round(lat + dlat * math.sin(ang), 5)])
    coords.append(coords[0])
    return [coords]


def bbox_polygon(lon_min, lat_min, lon_max, lat_max):
    return [[
        [lon_min, lat_min], [lon_max, lat_min],
        [lon_max, lat_max], [lon_min, lat_max], [lon_min, lat_min],
    ]]


def retry_llanos_cap09():
    dest = PDF_DIR / "Flora_Llanos_VE_09_9catllanos_parte_02_catalogo_sis_magnoliopsida_a.pdf"
    if dest.exists() and dest.stat().st_size > 50_000:
        return
    url = "https://bibliofep.fundacionempresaspolar.org/media/16927/9catllanos_parte_02_catalogo_sis_magnoliopsida_a.pdf"
    print("Reintentando descarga de capítulo 09 (Magnoliopsida A) de Flora de los Llanos...")
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=60, context=ctx) as resp:
            data = resp.read()
            if data[:5] == b"%PDF-":
                dest.write_bytes(data)
                print(f"  [OK - {len(data)//1024:,} KB] {dest.name}")
    except Exception as e:
        print(f"  [Aviso] No se pudo bajar cap. 09 aún ({e}); se compilarán los demás capítulos.")


def decode_caesar_minus3(text):
    """Decodifica texto con desplazamiento de fuente +3 (presente en cap. 07 Pteridophyta de Llanos)."""
    out = []
    for ch in text:
        o = ord(ch)
        if 68 <= o <= 93:
            out.append(chr(o - 3))
        elif 100 <= o <= 125:
            out.append(chr(o - 3))
        else:
            out.append(ch)
    return "".join(out)


LLANOS_STATE_PATTERNS = [
    ("AN", re.compile(r"\bAnzo[aá]tegui\b", re.I)),
    ("AP", re.compile(r"\bApure\b", re.I)),
    ("BA", re.compile(r"\bBarinas\b", re.I)),
    ("CO", re.compile(r"\bCojedes\b", re.I)),
    ("GU", re.compile(r"\bGu[aá]rico\b", re.I)),
    ("MO", re.compile(r"\bMonagas\b", re.I)),
    ("PO", re.compile(r"\bPortuguesa\b", re.I)),
]


def parse_flora_llanos_chapters(wcvp_genera, wcvp_binomials, wcvp_infras):
    """Extrae especies y estados llaneros de todos los capítulos sistemáticos de Flora de los Llanos (2007)."""
    caps = sorted(PDF_DIR.glob("Flora_Llanos_VE_*catalogo_sis_*.pdf"))
    caps = [c for c in caps if "notas" not in c.name.lower()]
    print(f"\nProcesando {len(caps)} capítulos sistemáticos de Flora Vascular de los Llanos (2007)...")

    pattern = re.compile(
        r"\b(?P<gen>[A-Z][a-z]{2,})\s+(?P<sp>[a-z][a-z\-]{2,})"
        r"(?:\s+(?:[A-Z][^,\n;]{0,45}?)\s+(?P<rank>subsp\.|var\.)\s+(?P<inf>[a-z][a-z\-]{2,}))?"
    )

    found = {}
    for pdf_path in caps:
        doc = pymupdf.open(pdf_path)
        is_pterido = "pteridophyta" in pdf_path.name.lower()
        chunks = []
        for page in doc:
            t = ext.extract_page_text(page, columnas=2)
            if is_pterido:
                t = decode_caesar_minus3(t)
            t = re.sub(r"-\s*\n\s*", "", t)
            chunks.append(t)
        doc.close()

        joined = "\n".join(chunks)
        for m in pattern.finditer(joined):
            gen = m.group("gen")
            sp = m.group("sp").lower().strip("-")
            if sp in ext.STOP_WORDS_EPITHET:
                continue
            if gen not in wcvp_genera or (gen, sp) not in wcvp_binomials:
                continue

            rank = (m.group("rank") or "").strip().lower()
            inf = (m.group("inf") or "").strip().lower()
            full_name = f"{gen} {sp}"
            if rank and inf and (gen, sp, rank.rstrip("."), inf) in wcvp_infras:
                full_name = f"{gen} {sp} {rank} {inf}"

            ctx = joined[m.end(): m.end() + 420]
            cut = re.search(r"\b(Ampliamente distribuida|En Venezuela s[oó]lo|Guayana \(|Andes \(|Cordillera de la Costa)\b", ctx)
            llanos_ctx = ctx[:cut.start()] if cut else ctx[:240]

            ests = {sig for sig, rx in LLANOS_STATE_PATTERNS if rx.search(llanos_ctx)}
            if not ests:
                ests = {sig for sig, rx in LLANOS_STATE_PATTERNS if rx.search(ctx[:320])}

            key = full_name.lower()
            if key not in found:
                found[key] = {
                    "nombre_original": full_name,
                    "estados": set(ests),
                    "alt_min": "0",
                    "alt_max": "500",
                    "notas": "Flora Vascular de los Llanos de Venezuela (2007)",
                }
            else:
                found[key]["estados"].update(ests)

    out_rows = []
    for k in sorted(found.keys()):
        item = found[k]
        ests_str = " ".join(sorted(item["estados"])) if item["estados"] else "AN AP BA CO GU MO PO"
        out_rows.append({
            "nombre_original": item["nombre_original"],
            "estados": ests_str,
            "alt_min": item["alt_min"],
            "alt_max": item["alt_max"],
            "notas": item["notas"],
        })

    out_csv = CSV_DIR / "flora_llanos_duno_2007.csv"
    with open(out_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["nombre_original", "estados", "alt_min", "alt_max", "notas"])
        w.writeheader()
        w.writerows(out_rows)
    print(f"  [OK] flora_llanos_duno_2007: {len(out_rows)} taxones extraídos de los Llanos")
    return len(out_rows)


NUEVAS_OBRAS_LOTE2 = [
    {
        "id_obra": "paramos_monocot_briceno_2006",
        "titulo": "Catálogo de las plantas con flores de los páramos de Venezuela. Parte II: Monocotiledóneas",
        "autores": "B. Briceño & G. Morillo",
        "anio": "2006",
        "categoria": "Inventario regional",
        "estados": "AP LA ME TA TR ZU",
        "area_geografica": "Páramos de Venezuela (Cordillera de Mérida y Sierra de Perijá)",
        "alt_min": "2800",
        "alt_max": "4800",
        "especies_reportadas": "520",
        "archivo_pdf": "Catalogo_Paramos_Venezuela_Monocotiledoneas_Briceno_Morillo_2006.pdf",
        "archivo_csv": "paramos_monocot_briceno_2006.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Briceño, B. & G. Morillo. 2006. Catálogo de las plantas con flores de los páramos de Venezuela. Parte II. Monocotiledóneas (Liliopsida). Acta Bot. Venez. 29(1): 89-134.",
        "url": "https://www.redalyc.org/articulo.oa?id=86229106",
        "activo": "SI",
    },
    {
        "id_obra": "cerro_platillon_meier_2005",
        "titulo": "Aspectos de la flora y vegetación del Monumento Natural Cerro Platillón (Guárico)",
        "autores": "W. Meier",
        "anio": "2005",
        "categoria": "Inventario regional",
        "estados": "GU",
        "area_geografica": "Monumento Natural Cerro Platillón (Juan Germán Roscio, estado Guárico)",
        "alt_min": "600",
        "alt_max": "1930",
        "especies_reportadas": "",
        "archivo_pdf": "Cerro_Platillon_Guarico_Meier_2005.pdf",
        "archivo_csv": "cerro_platillon_meier_2005.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Meier, W. 2005. Aspectos de la flora y vegetación del Monumento Natural Cerro Platillón (Juan Germán Roscio), estado Guárico, Venezuela. Acta Bot. Venez. 28(1): 39-62.",
        "url": "https://www.redalyc.org/articulo.oa?id=86228103",
        "activo": "SI",
    },
    {
        "id_obra": "la_trilla_pittier_leython_2006",
        "titulo": "Caracterización florística y estructural de un bosque estacional en el sector La Trilla, P.N. Henri Pittier",
        "autores": "S. Leython & T. Ruiz Zapata",
        "anio": "2006",
        "categoria": "Inventario regional",
        "estados": "AR",
        "area_geografica": "Sector La Trilla, Parque Nacional Henri Pittier, estado Aragua",
        "alt_min": "150",
        "alt_max": "400",
        "especies_reportadas": "91",
        "archivo_pdf": "La_Trilla_Henri_Pittier_Aragua_Leython_2006.pdf",
        "archivo_csv": "la_trilla_pittier_leython_2006.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Leython, S. & T. Ruiz Zapata. 2006. Caracterización florística y estructural de un bosque estacional en el sector La Trilla, Parque Nacional Henri Pittier, estado Aragua, Venezuela. Acta Bot. Venez. 29(2): 303-314.",
        "url": "https://www.redalyc.org/articulo.oa?id=86229208",
        "activo": "SI",
    },
    {
        "id_obra": "paraguana_costera_varela_2015",
        "titulo": "Espermatofitas de la franja costera de la península de Paraguaná y adiciones a Falcón",
        "autores": "C. Varela",
        "anio": "2015",
        "categoria": "Inventario regional",
        "estados": "FA",
        "area_geografica": "Franja costera de la Península de Paraguaná, estado Falcón",
        "alt_min": "0",
        "alt_max": "50",
        "especies_reportadas": "",
        "archivo_pdf": "Espermatofitas_Franja_Costera_Paraguana_Falcon.pdf",
        "archivo_csv": "paraguana_costera_varela_2015.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "2",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Varela, C. 2015. Espermatofitas de la franja costera de la península de Paraguaná y nuevas adiciones a la flora vascular del estado Falcón, Venezuela. Multiciencias 15(3): 249-255.",
        "url": "https://www.redalyc.org/articulo.oa?id=90444727002",
        "activo": "SI",
    },
    {
        "id_obra": "cienaga_la_palmita_vera_2010",
        "titulo": "Composición florística de cuatro ambientes en la ciénaga de La Palmita, estado Zulia",
        "autores": "A. Vera, Á. Villarreal & M. Martínez",
        "anio": "2010",
        "categoria": "Inventario regional",
        "estados": "ZU",
        "area_geografica": "Ciénaga de La Palmita, Costa Oriental del Lago de Maracaibo, estado Zulia",
        "alt_min": "0",
        "alt_max": "20",
        "especies_reportadas": "",
        "archivo_pdf": "Cienaga_La_Palmita_Zulia_Vera_2010_COMPLETO.pdf",
        "archivo_csv": "cienaga_la_palmita_vera_2010.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Vera, A., Á. Villarreal & M. Martínez. 2010. Composición florística de cuatro ambientes en la ciénaga de La Palmita, estado Zulia, Venezuela. Acta Bot. Venez. 33(1): 23-32.",
        "url": "https://www.redalyc.org/articulo.oa?id=86215605002",
        "activo": "SI",
    },
    {
        "id_obra": "bambusoideae_yaracuy_marquez_2013",
        "titulo": "Inventario florístico de Bambusoideae en cinco municipios del estado Yaracuy",
        "autores": "L. Márquez, D. Marín, O. Rojas & C. Ruíz",
        "anio": "2013",
        "categoria": "Temático / Ecosistema",
        "estados": "YA",
        "area_geografica": "Cinco municipios del estado Yaracuy",
        "alt_min": "50",
        "alt_max": "1600",
        "especies_reportadas": "",
        "archivo_pdf": "OA_2013_INVENTARIO FLORÍSTICO DE BAMBUSOIDEAS QUE CRECEN NATURALMENTE O SON CULTIVA.pdf",
        "archivo_csv": "bambusoideae_yaracuy_marquez_2013.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Márquez, L., D. Marín, O. Rojas & C. Ruíz. 2013. Inventario florístico de Bambusoideae que crecen naturalmente o son cultivadas en cinco municipios del estado Yaracuy (Venezuela). Acta Bot. Venez. 36(2): 101-116.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "rio_el_tacal_sucre_bello_2021",
        "titulo": "Registro florístico actualizado del río El Tacal-Barbacoas, estado Sucre",
        "autores": "J. A. Bello Pulido, L. J. Cumana Campos et al.",
        "anio": "2021",
        "categoria": "Inventario regional",
        "estados": "SU",
        "area_geografica": "Cuenca del río El Tacal-Barbacoas, Cumaná, estado Sucre",
        "alt_min": "0",
        "alt_max": "300",
        "especies_reportadas": "",
        "archivo_pdf": "OA_2021_Registro florístico actualizado del río El Tacal-Barbacoas, Estado Sucre, V.pdf",
        "archivo_csv": "rio_el_tacal_sucre_bello_2021.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Bello Pulido, J. A., L. J. Cumana Campos, M. E. Quijada, Y. Guevara, L. R. Maza & J. B. Rondón. 2021. Registro florístico actualizado del río El Tacal-Barbacoas, Estado Sucre, Venezuela. Mem. Fund. La Salle Ci. Nat. 79(188): 43-73.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "arboreas_maracaibo_soto_2014",
        "titulo": "Diagnóstico florístico de especies arbóreas en la parroquia Francisco Eugenio Bustamante, Maracaibo",
        "autores": "J. Soto, J. Díaz & M. Ramírez",
        "anio": "2014",
        "categoria": "Temático / Ecosistema",
        "estados": "ZU",
        "area_geografica": "Parroquia Francisco Eugenio Bustamante, Maracaibo, estado Zulia",
        "alt_min": "10",
        "alt_max": "80",
        "especies_reportadas": "",
        "archivo_pdf": "OA_2014_Diagnostico florístico y fitosanitario de las especies arbóreas presentes e.pdf",
        "archivo_csv": "arboreas_maracaibo_soto_2014.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Soto, J., J. Díaz & M. Ramírez. 2014. Diagnóstico florístico y fitosanitario de las especies arbóreas presentes en la parroquia Francisco Eugenio Bustamante, Maracaibo, estado Zulia, Venezuela. Rev. Fac. Agron. (LUZ) 31: 341-361.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "varzeas_bajo_orinoco_diaz_2006",
        "titulo": "Análisis florístico y vegetación inundable de várzeas orinoquenses en el bajo río Orinoco",
        "autores": "W. Díaz & J. Rosales",
        "anio": "2006",
        "categoria": "Inventario regional",
        "estados": "AN BO DA MO",
        "area_geografica": "Planicies de inundación (várzeas) del bajo río Orinoco",
        "alt_min": "5",
        "alt_max": "50",
        "especies_reportadas": "",
        "archivo_pdf": "OA_2006_Análisis florístico y descripción de la vegetación inundable de Várzeas Ori.pdf",
        "archivo_csv": "varzeas_bajo_orinoco_diaz_2006.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Díaz, W. & J. Rosales. 2006. Análisis florístico y descripción de la vegetación inundable de várzeas orinoquenses en el bajo río Orinoco, Venezuela. Acta Bot. Venez. 29(1): 39-68.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "bosques_riberenos_aroa_alvarado_2008",
        "titulo": "Aspectos estructurales y florísticos de cuatro bosques ribereños de la cuenca del río Aroa, Yaracuy",
        "autores": "H. Alvarado",
        "anio": "2008",
        "categoria": "Inventario regional",
        "estados": "YA",
        "area_geografica": "Cuenca del río Aroa, estado Yaracuy",
        "alt_min": "50",
        "alt_max": "450",
        "especies_reportadas": "",
        "archivo_pdf": "OA_2008_ASPECTOS ESTRUCTURALES Y FLORÍSTICOS DE CUATRO BOSQUES RIBEREÑOS DE LA CUEN.pdf",
        "archivo_csv": "bosques_riberenos_aroa_alvarado_2008.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Alvarado, H. 2008. Aspectos estructurales y florísticos de cuatro bosques ribereños de la cuenca del Río Aroa, estado Yaracuy, Venezuela. Acta Bot. Venez. 31(1): 273-290.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "las_delicias_bolivar_diaz_2007",
        "titulo": "Composición florística y estructura de bosques en Las Delicias, El Guamo y Lechozal, Bolívar",
        "autores": "W. A. Díaz P.",
        "anio": "2007",
        "categoria": "Inventario regional",
        "estados": "BO",
        "area_geografica": "Asentamientos campesinos Las Delicias, El Guamo y Lechozal, Serranía de Imataca, Bolívar",
        "alt_min": "150",
        "alt_max": "400",
        "especies_reportadas": "",
        "archivo_pdf": "OA_2007_Composición florística y estructura de bosques en los asentamientos campesi.pdf",
        "archivo_csv": "las_delicias_bolivar_diaz_2007.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Díaz P., W. A. 2007. Composición florística y estructura de bosques en los asentamientos campesinos Las Delicias, El Guamo y Lechozal, estado Bolívar, Venezuela. Ernstia 17(1): 1-25.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "rio_kakada_caura_diaz_2012",
        "titulo": "Composición florística, estructura y diversidad del bosque ribereño del río Kakada, cuenca del Caura",
        "autores": "W. A. Díaz Pérez, F. Daza & W. Sarmiento",
        "anio": "2012",
        "categoria": "Inventario regional",
        "estados": "BO",
        "area_geografica": "Bosque ribereño del río Kakada, cuenca del río Caura, estado Bolívar",
        "alt_min": "100",
        "alt_max": "300",
        "especies_reportadas": "",
        "archivo_pdf": "OA_2012_Composición florística, estructura y diversidad del bosque ribereño del Río.pdf",
        "archivo_csv": "rio_kakada_caura_diaz_2012.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "2",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Díaz Pérez, W. A., F. Daza & W. Sarmiento. 2012. Composición florística, estructura y diversidad del bosque ribereño del Río Kakada, Cuenca del Río Caura, estado Bolívar, Venezuela. Rev. Cient. UDO Agrícola 12(2): 275-289.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "cano_kani_caura_diaz_2012",
        "titulo": "Composición florística y estructura del bosque ribereño del Caño Kani, cuenca del río Caura",
        "autores": "W. Díaz & F. Daza",
        "anio": "2012",
        "categoria": "Inventario regional",
        "estados": "BO",
        "area_geografica": "Bosque ribereño del Caño Kani, afluente del río Caura, estado Bolívar",
        "alt_min": "100",
        "alt_max": "300",
        "especies_reportadas": "",
        "archivo_pdf": "OA_2012_Estudio de la composición florística y estructura del bosque ribereño del C.pdf",
        "archivo_csv": "cano_kani_caura_diaz_2012.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Díaz, W. & F. Daza. 2012. Estudio de la composición florística y estructura del bosque ribereño del Caño Kani, afluente del Río Caura, estado Bolívar, Venezuela. Acta Bot. Venez. 35(1): 111-129.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "chaguaramales_aroa_colonnello_2015",
        "titulo": "Distribución, estructura y composición florística de los bosques de palmas (chaguaramales) del río Aroa",
        "autores": "G. Colonnello, J. R. Grande A. & M. A. Oliveira-Miranda",
        "anio": "2015",
        "categoria": "Inventario regional",
        "estados": "FA YA",
        "area_geografica": "Cuenca baja del río Aroa (estados Yaracuy y Falcón)",
        "alt_min": "0",
        "alt_max": "100",
        "especies_reportadas": "",
        "archivo_pdf": "OA_2015_DISTRIBUCIÓN, ESTRUCTURA Y COMPOSICIÓN FLORÍSTICA DE LOS BOSQUES DE PALMAS .pdf",
        "archivo_csv": "chaguaramales_aroa_colonnello_2015.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Colonnello, G., J. R. Grande A. & M. A. Oliveira-Miranda. 2014 [2015]. Distribución, estructura y composición florística de los bosques de palmas (chaguaramales) de la cuenca del Río Aroa, Venezuela. Acta Biol. Venez. 34(1): 35-60.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "cuyagua_pittier_alvarado_2017",
        "titulo": "Composición florística preliminar de una selva estacional de los alrededores de Cuyagua, P.N. Henri Pittier",
        "autores": "H. Alvarado & M. Ponce",
        "anio": "2017",
        "categoria": "Inventario regional",
        "estados": "AR",
        "area_geografica": "Alrededores de Cuyagua, Parque Nacional Henri Pittier, estado Aragua",
        "alt_min": "50",
        "alt_max": "500",
        "especies_reportadas": "",
        "archivo_pdf": "OA_2017_COMPOSICIÓN FLORÍSTICA PRELIMINAR DE UNA SELVA ESTACIONAL DE LOS ALREDEDORE.pdf",
        "archivo_csv": "cuyagua_pittier_alvarado_2017.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Alvarado, H. & M. Ponce. 2017. Composición florística preliminar de una selva estacional de los alrededores de Cuyagua, Parque Nacional Henri Pittier, estado Aragua, Venezuela.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "cerro_quemado_puerto_ordaz_2023",
        "titulo": "Florística de comunidades vegetales en Cerro Quemado, Puerto Ordaz, estado Bolívar",
        "autores": "Boletín del Centro de Investigaciones Biológicas (LUZ)",
        "anio": "2023",
        "categoria": "Inventario regional",
        "estados": "BO",
        "area_geografica": "Cerro Quemado, Puerto Ordaz, estado Bolívar",
        "alt_min": "40",
        "alt_max": "200",
        "especies_reportadas": "",
        "archivo_pdf": "OA_2023_Florística de comunidades vegetales en Cerro Quemado, Puerto Ordaz, estado .pdf",
        "archivo_csv": "cerro_quemado_puerto_ordaz_2023.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Florística de comunidades vegetales en Cerro Quemado, Puerto Ordaz, estado Bolívar. 2023. Bol. Centro Invest. Biol.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "las_claritas_sifontes_diaz_2014",
        "titulo": "Caracterización florística y estructural del bosque remanente en Bizcaitarra y Albino, Las Claritas",
        "autores": "W. Díaz",
        "anio": "2014",
        "categoria": "Inventario regional",
        "estados": "BO",
        "area_geografica": "Áreas mineras Bizcaitarra y Albino, Las Claritas, Mun. Sifontes, estado Bolívar",
        "alt_min": "150",
        "alt_max": "350",
        "especies_reportadas": "",
        "archivo_pdf": "OA_2014_CARACTERIZACIÓN FLORÍSTICA Y ESTRUCTURAL DEL BOSQUE REMANENTE EN LAS ÁREAS .pdf",
        "archivo_csv": "las_claritas_sifontes_diaz_2014.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "1",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Díaz, W. 2014. Caracterización florística y estructural del bosque remanente en las áreas mineras Bizcaitarra y Albino, Las Claritas, Municipio Sifontes, estado Bolívar, Venezuela. Acta Bot. Venez. 37(1): 69-83.",
        "url": "",
        "activo": "SI",
    },
    {
        "id_obra": "flora_llanos_duno_2007",
        "titulo": "Catálogo anotado e ilustrado de la Flora Vascular de los Llanos de Venezuela",
        "autores": "R. Duno de Stefano, G. Aymard & O. Huber (eds.)",
        "anio": "2007",
        "categoria": "Flora / Catálogo biorregional",
        "estados": "AN AP BA CO GU MO PO",
        "area_geografica": "Ecorregión de los Llanos de Venezuela (7 estados llaneros)",
        "alt_min": "0",
        "alt_max": "500",
        "especies_reportadas": "3200",
        "archivo_pdf": "Flora_Llanos_VE_08_8catllanos_parte_02_catalogo_sis_liliopsida.pdf",
        "archivo_csv": "flora_llanos_duno_2007.csv",
        "pag_inicio": "1",
        "pag_fin": "",
        "columnas": "2",
        "filtrar_ve_guiana": "NO",
        "cita_completa": "Duno de Stefano, R., G. Aymard & O. Huber (eds.). 2007. Catálogo anotado e ilustrado de la Flora Vascular de los Llanos de Venezuela. FUDENA - Fundación Empresas Polar - FIBV, Caracas. 738 pp.",
        "url": "https://bibliofep.fundacionempresaspolar.org/publicaciones/libros/flora-vascular-de-los-llanos-de-venezuela/",
        "activo": "SI",
    },
]

NUEVAS_ZONAS_LOTE2 = [
    {
        "type": "Feature",
        "properties": {"id_obra": "cerro_platillon_meier_2005", "nombre": "Monumento Natural Cerro Platillón (Meier 2005)", "estados": "GU", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-67.51, 9.89, radius_km=5.0)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "la_trilla_pittier_leython_2006", "nombre": "Sector La Trilla, P.N. Henri Pittier (Leython & Ruiz 2006)", "estados": "AR", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-67.74, 10.40, radius_km=3.5)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "paraguana_costera_varela_2015", "nombre": "Franja costera Península de Paraguaná (Varela 2015)", "estados": "FA", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": bbox_polygon(-70.25, 11.65, -69.75, 12.20)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "cienaga_la_palmita_vera_2010", "nombre": "Ciénaga de La Palmita, Zulia (Vera et al. 2010)", "estados": "ZU", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-71.48, 10.60, radius_km=4.5)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "rio_el_tacal_sucre_bello_2021", "nombre": "Río El Tacal-Barbacoas, Sucre (Bello Pulido et al. 2021)", "estados": "SU", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-64.23, 10.40, radius_km=4.0)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "arboreas_maracaibo_soto_2014", "nombre": "Parroquia F.E. Bustamante, Maracaibo (Soto et al. 2014)", "estados": "ZU", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-71.68, 10.62, radius_km=4.0)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "varzeas_bajo_orinoco_diaz_2006", "nombre": "Várzeas del Bajo Río Orinoco (Díaz & Rosales 2006)", "estados": "AN BO DA MO", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": bbox_polygon(-63.65, 8.05, -62.10, 8.65)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "bosques_riberenos_aroa_alvarado_2008", "nombre": "Cuenca del Río Aroa, Yaracuy (Alvarado 2008)", "estados": "YA", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": bbox_polygon(-68.95, 10.35, -68.55, 10.65)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "las_delicias_bolivar_diaz_2007", "nombre": "Las Delicias, El Guamo y Lechozal, Bolívar (Díaz 2007)", "estados": "BO", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-62.25, 8.05, radius_km=6.0)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "rio_kakada_caura_diaz_2012", "nombre": "Río Kakada, Cuenca del Caura (Díaz et al. 2012)", "estados": "BO", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-64.95, 6.95, radius_km=6.0)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "cano_kani_caura_diaz_2012", "nombre": "Caño Kani, Cuenca del Caura (Díaz & Daza 2012)", "estados": "BO", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-64.88, 7.10, radius_km=5.0)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "chaguaramales_aroa_colonnello_2015", "nombre": "Chaguaramales cuenca baja Río Aroa (Colonnello et al. 2015)", "estados": "FA YA", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": bbox_polygon(-68.55, 10.55, -68.28, 10.75)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "cuyagua_pittier_alvarado_2017", "nombre": "Alrededores de Cuyagua, P.N. Henri Pittier (Alvarado & Ponce 2017)", "estados": "AR", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-67.70, 10.48, radius_km=3.5)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "cerro_quemado_puerto_ordaz_2023", "nombre": "Cerro Quemado, Puerto Ordaz (2023)", "estados": "BO", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-62.73, 8.28, radius_km=3.5)},
    },
    {
        "type": "Feature",
        "properties": {"id_obra": "las_claritas_sifontes_diaz_2014", "nombre": "Bizcaitarra y Albino, Las Claritas (Díaz 2014)", "estados": "BO", "precision": "aproximado"},
        "geometry": {"type": "Polygon", "coordinates": circle_polygon(-61.43, 6.18, radius_km=5.0)},
    },
]


def main():
    retry_llanos_cap09()

    with open(CATALOGO_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        obras = list(reader)

    ids = {o["id_obra"] for o in obras}
    added = 0
    for o in NUEVAS_OBRAS_LOTE2:
        if o["id_obra"] not in ids:
            obras.append(o)
            added += 1

    with open(CATALOGO_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(obras)
    print(f"\nCatálogo maestro actualizado: +{added} obras nuevas (total: {len(obras)})")

    with open(GEOJSON_PATH, "r", encoding="utf-8") as f:
        gj = json.load(f)
    z_ids = {ft["properties"]["id_obra"] for ft in gj["features"]}
    z_add = 0
    for ft in NUEVAS_ZONAS_LOTE2:
        if ft["properties"]["id_obra"] not in z_ids:
            gj["features"].append(ft)
            z_add += 1
    with open(GEOJSON_PATH, "w", encoding="utf-8") as f:
        json.dump(gj, f, ensure_ascii=False, indent=2)
    print(f"GeoJSON actualizado: +{z_add} zonas nuevas (total: {len(gj['features'])})")

    wcvp_data = ext.load_wcvp_index()
    parse_flora_llanos_chapters(*wcvp_data)

    print("\nExtrayendo los 17 inventarios regionales nuevos...")
    for o in NUEVAS_OBRAS_LOTE2:
        if o["id_obra"] == "flora_llanos_duno_2007":
            continue
        ext.run_obra(o, wcvp_data, forzar=False)

    print("\nLote 2 integrado. Ejecuta ahora:")
    print("  python scripts/compilar_regionales.py")


if __name__ == "__main__":
    main()