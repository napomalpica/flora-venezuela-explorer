"""
Descargador Automático de Bibliografía Botánica de Acceso Abierto -> data-fuentes/regionales/pdfs/
==================================================================================================
1. Descarga directamente los PDFs curados prioritarios (Redalyc, Saber UCV, etc.).
2. Rastrea y descarga automáticamente todos los capítulos PDF de la obra:
   "Flora vascular de los llanos de Venezuela" (BiblioFEP - Fundación Empresas Polar).
3. Opcionalmente (--buscar-openalex), consulta la API abierta de OpenAlex para localizar
   y descargar más inventarios florísticos de Venezuela en acceso abierto (PDF).
"""

import argparse
import json
import re
import ssl
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "data-fuentes" / "regionales" / "pdfs"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "application/pdf,text/html,application/xhtml+xml,*/*;q=0.9",
}

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE

# Lista curada de enlaces directos en acceso abierto (Redalyc, Saber UCV, etc.)
URLS_DIRECTAS = [
    (
        "Catalogo_Paramos_Venezuela_Monocotiledoneas_Briceno_Morillo_2006.pdf",
        "https://www.redalyc.org/pdf/862/86229106.pdf",
    ),
    (
        "Cerro_Platillon_Guarico_Meier_2005.pdf",
        "https://www.redalyc.org/pdf/862/86228103.pdf",
    ),
    (
        "La_Trilla_Henri_Pittier_Aragua_Leython_2006.pdf",
        "https://www.redalyc.org/pdf/862/86229208.pdf",
    ),
    (
        "Pico_Periquito_Fila_Paraiso_Henri_Pittier_Aragua.pdf",
        "https://saber.ucv.ve/jspui/bitstream/10872/11277/1/Inventario%20flor%C3%ADstico%20de%20la%20cumbre%20del%20Pico%20Periquito%20y%20Fila%20Para%C3%ADso.pdf",
    ),
    (
        "Espermatofitas_Franja_Costera_Paraguana_Falcon.pdf",
        "https://www.redalyc.org/pdf/904/90444727002.pdf",
    ),
    (
        "Cienaga_La_Palmita_Zulia_Vera_2010_COMPLETO.pdf",
        "https://www.redalyc.org/pdf/862/86215605002.pdf",
    ),
]

BIBLIOFEP_LLANOS_URL = "https://bibliofep.fundacionempresaspolar.org/publicaciones/libros/flora-vascular-de-los-llanos-de-venezuela/"


def sanitize_filename(name):
    name = urllib.parse.unquote(name)
    name = re.sub(r'[\\/*?:"<>|]+', "_", name).strip()
    if not name.lower().endswith(".pdf"):
        name += ".pdf"
    return name[:140]


def fetch_bytes(url, timeout=45):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        final_url = resp.geturl()
        ctype = (resp.headers.get("Content-Type") or "").lower()
        data = resp.read()
        return data, ctype, final_url


def download_pdf(url, dest_path, overwrite=False):
    if dest_path.exists() and dest_path.stat().st_size > 10_000 and not overwrite:
        print(f"  [YA EXISTE] {dest_path.name}")
        return True
    try:
        data, ctype, final_url = fetch_bytes(url)
        if data[:5] == b"%PDF-" or "application/pdf" in ctype:
            dest_path.write_bytes(data)
            kb = len(data) / 1024.0
            print(f"  [OK - {kb:,.0f} KB] {dest_path.name}")
            return True

        # Si devolvió HTML (visor de Redalyc/SciELO/Saber), buscar enlace .pdf interno
        html = data.decode("utf-8", errors="ignore")
        pdf_links = re.findall(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', html, flags=re.I)
        for rel in pdf_links:
            cand = urllib.parse.urljoin(final_url, rel)
            data2, ctype2, _ = fetch_bytes(cand)
            if data2[:5] == b"%PDF-":
                dest_path.write_bytes(data2)
                kb = len(data2) / 1024.0
                print(f"  [OK (vía enlace) - {kb:,.0f} KB] {dest_path.name}")
                return True

        print(f"  [OMITIDO - No es PDF directo] {dest_path.name} ({url})")
        return False
    except Exception as e:
        print(f"  [ERROR] {dest_path.name}: {e}")
        return False


def download_bibliofep_llanos(out_dir):
    print("\nBuscando capítulos PDF de 'Flora vascular de los llanos de Venezuela' en BiblioFEP...")
    try:
        html_bytes, _, final_url = fetch_bytes(BIBLIOFEP_LLANOS_URL)
        html = html_bytes.decode("utf-8", errors="ignore")
        links = sorted(set(re.findall(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', html, flags=re.I)))
        if not links:
            print("  No se detectaron enlaces .pdf directos en la página de BiblioFEP (puede usar visor dinámico).")
            return
        print(f"  Capítulos/archivos PDF detectados: {len(links)}")
        for idx, rel in enumerate(links, 1):
            full_url = urllib.parse.urljoin(final_url, rel)
            raw_name = Path(urllib.parse.urlparse(full_url).path).name or f"capitulo_{idx:02d}.pdf"
            fname = sanitize_filename(f"Flora_Llanos_VE_{idx:02d}_{raw_name}")
            download_pdf(full_url, out_dir / fname)
            time.sleep(0.6)
    except Exception as e:
        print(f"  [ERROR BiblioFEP]: {e}")


def search_and_download_openalex(out_dir, max_results=20):
    queries = [
        "inventario floristico Venezuela",
        "composicion floristica Venezuela",
        "flora vascular Venezuela catalogo",
    ]
    print("\nConsultando API abierta de OpenAlex para inventarios florísticos de Venezuela en acceso abierto...")
    seen_urls = set()
    downloaded = 0

    for q in queries:
        api_url = (
            "https://api.openalex.org/works?"
            + urllib.parse.urlencode({
                "search": q,
                "filter": "open_access.is_oa:true,type:article",
                "per-page": 25,
                "mailto": "flora.venezuela.portal@example.org",
            })
        )
        try:
            raw, _, _ = fetch_bytes(api_url)
            payload = json.loads(raw.decode("utf-8"))
            for w in payload.get("results", []):
                if downloaded >= max_results:
                    break
                title = (w.get("title") or "").strip()
                yr = w.get("publication_year") or ""
                oa = w.get("open_access") or {}
                pdf_url = oa.get("oa_url") or ""
                if not pdf_url or pdf_url in seen_urls:
                    continue
                low_t = title.lower()
                if not any(k in low_t for k in ("flor", "vegetaci", "plantas", "vascular", "bosque", "sabana", "páramo", "paramo")):
                    continue
                if "venezuela" not in low_t and "guayana" not in low_t and "orinoco" not in low_t and "andes" not in low_t:
                    continue
                seen_urls.add(pdf_url)
                fname = sanitize_filename(f"OA_{yr}_{title[:75]}.pdf")
                if download_pdf(pdf_url, out_dir / fname):
                    downloaded += 1
                    time.sleep(0.6)
        except Exception as e:
            print(f"  [Aviso OpenAlex '{q}']: {e}")

    print(f"  Total descargados desde OpenAlex: {downloaded}")


def main():
    ap = argparse.ArgumentParser(description="Descarga automática de bibliografía botánica abierta.")
    ap.add_argument("--sin-llanos", action="store_true", help="Omite los capítulos de Flora de los Llanos (BiblioFEP)")
    ap.add_argument("--buscar-openalex", action="store_true", help="Busca y descarga artículos OA adicionales en OpenAlex")
    ap.add_argument("--max-oa", type=int, default=20, help="Máximo de artículos OA a descargar de OpenAlex")
    args = ap.parse_args()

    PDF_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Carpeta destino: {PDF_DIR}\n")

    print("1. Descargando artículos prioritarios en acceso abierto...")
    for fname, url in URLS_DIRECTAS:
        download_pdf(url, PDF_DIR / fname)
        time.sleep(0.5)

    if not args.sin_llanos:
        download_bibliofep_llanos(PDF_DIR)

    if args.buscar_openalex:
        search_and_download_openalex(PDF_DIR, max_results=args.max_oa)

    print("\nListo. Ejecuta ahora:")
    print("  python scripts/extraer_pdf_regional.py --inspeccionar-nuevos")


if __name__ == "__main__":
    main()