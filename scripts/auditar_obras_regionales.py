# -*- coding: utf-8 -*-
"""
auditar_obras_regionales.py
===========================
Estado de revisión de la lista de especies de cada obra regional
(data-fuentes/regionales/csv/<id_obra>.csv) frente a la propia obra.

Por qué: el extractor genérico (scripts/extraer_pdf_regional.py) recorría el texto del PDF y
guardaba todo binomio que existiera en la WCVP, y la cifra «N m snm» de los 260 caracteres
siguientes. Así entraron sinónimos, nombres mal aplicados («auct., non») y especies solo
mencionadas (Guaramacal: 690 nombres frente a 316 taxones del libro), y altitudes de la especie
vecina o mal leídas («50-1.800 m snm» → 50–200). Hasta que cada obra se revise contra su PDF,
sus altitudes por fila no se usan.

Columnas calculadas (se rehacen en cada ejecución):
  origen               extractor_propio (script de la obra) | transcripcion (todas las filas con
                       nota propia) | extractor_generico (parámetros de página/columnas en
                       catalogo_obras.csv y ninguna nota propia) | desconocido
  filas, con_altitud, altitud_igual_obra   tamaño de la lista y filas con altitud
  especies_segun_obra  «N especies» de catalogo_obras.csv (especies_reportadas), si consta
  pdf_local            si el PDF de la obra está en data-fuentes/regionales/pdfs*

Columnas de decisión (del autor; se conservan al regenerar, clave id_obra):
  altitud_filas        usar | descartar  (vacío = según origen: descartar si extractor_generico)
  lista                verificada | pendiente | (vacío)
  nota_revision        qué se comprobó y dónde (página)

Salida: data-curacion/revision_obras_regionales.csv. La lee scripts/compilar_regionales.py.

Uso:
  python scripts/auditar_obras_regionales.py
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / "data-fuentes" / "regionales"
SALIDA = ROOT / "data-curacion" / "revision_obras_regionales.csv"
PDF_DIRS = [REG / "pdfs", REG / "pdfs_flora_venezuela",
            ROOT / "data-fuentes" / "biblioteca_referencia" / "literatura_cientifica_ve",
            REG]   # archivo_pdf relativo a data-fuentes/regionales/ («../biblioteca_referencia/…»)

# Obras con extractor propio (script que lee la estructura de la obra)
EXTRACTOR_PROPIO = {
    "cerro_copey_xena_1998": "extraer_listas_regionales.py",
    "guiana_shield_venezuela_funk_2007": "extraer_guiana_shield.py",
    "guaramacal_monocot_dorr_2014": "extraer_guaramacal_dorr.py",
    "gran_sabana_ramirez_2012": "extraer_anexos_bolivar.py",
    "rio_san_jose_imataca_diaz_2010": "extraer_anexos_bolivar.py",
    "cuyagua_pittier_alvarado_2017": "extraer_cuyagua_ocr.py",
    # extraer_listas_regionales.py (entradas del catálogo o filas de la tabla de especies)
    "puerto_ayacucho_nozawa_2019": "extraer_listas_regionales.py",
    "arbustivas_cuao_sipapo_avendano_2006": "extraer_listas_regionales.py",
    "sipapo_camaripano_2003": "extraer_listas_regionales.py",
    "paramos_monocot_briceno_2006": "extraer_listas_regionales.py",
    "rio_kakada_caura_diaz_2012": "extraer_listas_regionales.py",
    "las_delicias_bolivar_diaz_2007": "extraer_listas_regionales.py",
    "araya_suroccidental_jimenez_2017": "extraer_listas_regionales.py",
    "caparo_lenosas_leon_2014": "extraer_listas_regionales.py",
    "fosas_petroleras_hernandez_2017": "extraer_listas_regionales.py",
    "cerro_quemado_puerto_ordaz_2023": "extraer_listas_regionales.py",
    "la_trilla_pittier_leython_2006": "extraer_listas_regionales.py",
    "chaguaramal_paria_colonnello_2012": "extraer_listas_regionales.py",
    "coromoto_cuao_guevara_2009": "extraer_listas_regionales.py",
    "cano_kani_caura_diaz_2012": "extraer_listas_regionales.py",
    "rio_el_tacal_sucre_bello_2021": "extraer_listas_regionales.py",
    "araya_bello_2021": "extraer_listas_regionales.py",
    "laguna_el_morro_valerio_2013": "extraer_listas_regionales.py",
    "sierra_baragua_mondragon_2015": "extraer_listas_regionales.py",
    "la_cumaca_varela_2015": "extraer_listas_regionales.py",
    "cienaga_la_palmita_vera_2010": "extraer_listas_regionales.py",
    "arboreas_maracaibo_soto_2014": "extraer_listas_regionales.py",
    "cerro_platillon_meier_2005": "extraer_listas_regionales.py",
    "chama_seco_aranguren_2015": "extraer_listas_regionales.py",
    "paraguana_costera_varela_2015": "extraer_listas_regionales.py",
    "delta_monagas_larez_2011": "extraer_listas_regionales.py",
    "cucurital_rodriguez_2018": "extraer_listas_regionales.py",
    "flora_llanos_duno_2007": "extraer_listas_regionales.py",
    "adiciones_llanos_aymard_2017": "extraer_adiciones_llanos_aymard.py",
    "avila_meier_2004": "extraer_suplemento_avila_meier.py",
    "bosque_deciduo_lopez_ramirez_2004": "extraer_listas_regionales.py",
    "cuenca_alta_rio_aragua_calzadilla_2008": "extraer_listas_regionales.py",
    "turbera_sphagnum_merida_acero_2016": "extraer_listas_regionales.py",
    "la_increible_el_callao_diaz_2017": "extraer_listas_regionales.py",
    "villa_universitaria_trujillo_angel_2018": "extraer_listas_regionales.py",
    "cerro_el_cafe_hernandez_2017": "extraer_listas_regionales.py",
    "paramos_dicot_briceno_2002": "extraer_listas_regionales.py",
    "mucubaji_vivas_2011": "extraer_listas_regionales.py",
    "ciudad_bolivar_diaz_2007": "extraer_listas_regionales.py",
    "caura_ven_rodriguez_2008": "extraer_listas_regionales.py",
    "hato_pinero_delascio_2001": "extraer_listas_regionales.py",
    "ruderales_san_antonio_tachira_nozawa_2008": "extraer_listas_regionales.py",
    "trepadoras_cuao_sipapo_fedon_2005": "extraer_listas_regionales.py",
    "planicie_orinoco_monagas_larez_2017": "extraer_listas_regionales.py",
    # lista_desde_transcripcion.py (tabla escaneada, transcrita en data-curacion/transcripciones/)
    "passiflora_hato_pinero_delascio_2006": "lista_desde_transcripcion.py",
    "varzeas_bajo_orinoco_diaz_2006": "lista_desde_transcripcion.py",
    "las_claritas_sifontes_diaz_2014": "lista_desde_transcripcion.py",
    "bambusoideae_yaracuy_marquez_2013": "lista_desde_transcripcion.py",
    "desembocadura_rio_yaracuy_2025": "lista_desde_transcripcion.py",
    "yuca_zulia_pacheco_2007": "lista_desde_transcripcion.py",
    "polylepis_merida_delgado_2025": "lista_desde_transcripcion.py",
    "cerro_la_gruta_noguera_2004": "lista_desde_transcripcion.py",
}
COLS = ["id_obra", "origen", "filas", "con_altitud", "altitud_igual_obra", "especies_segun_obra",
        "pdf_local", "altitud_filas", "lista", "nota_revision"]


def cargar_decisiones(path: Path = SALIDA) -> dict:
    """{id_obra: {"altitud_filas": "usar"|"descartar", "lista": ..., ...}} con el valor efectivo."""
    if not path.exists():
        return {}
    out = {}
    with path.open(encoding="utf-8") as fh:
        for r in csv.DictReader(l for l in fh if not l.startswith("#")):
            dec = (r.get("altitud_filas") or "").strip()
            if dec not in ("", "usar", "descartar"):
                raise ValueError(f"revision_obras_regionales.csv: altitud_filas no válido «{dec}» en {r['id_obra']}")
            if not dec:
                dec = "descartar" if r.get("origen") == "extractor_generico" else "usar"
            out[r["id_obra"]] = {**r, "altitud_filas_efectiva": dec}
    return out


def main():
    with (REG / "catalogo_obras.csv").open(encoding="utf-8-sig") as fh:
        obras = [o for o in csv.DictReader(fh) if (o.get("activo") or "").strip().upper() != "NO"]
    previas = {}
    if SALIDA.exists():
        with SALIDA.open(encoding="utf-8") as fh:
            for r in csv.DictReader(l for l in fh if not l.startswith("#")):
                previas[r["id_obra"]] = r
    filas_out = []
    for o in obras:
        oid = o["id_obra"]
        p = REG / "csv" / f"{oid}.csv"
        if not p.exists():
            continue
        with p.open(encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))
        rango = ((o.get("alt_min") or "").strip(), (o.get("alt_max") or "").strip())
        alts = [((r.get("alt_min") or "").strip(), (r.get("alt_max") or "").strip()) for r in rows]
        con_alt = sum(1 for a in alts if any(a))
        notas = sum(1 for r in rows if (r.get("notas") or "").strip() and not r["notas"].startswith("Citada como"))
        if oid in EXTRACTOR_PROPIO:
            origen = "extractor_propio"
        elif rows and notas == len(rows):
            origen = "transcripcion"
        elif (o.get("columnas") or "").strip() and notas == 0:
            origen = "extractor_generico"
        else:
            origen = "desconocido"
        pdf = (o.get("archivo_pdf") or "").strip()
        prev = previas.get(oid, {})
        filas_out.append({
            "id_obra": oid, "origen": origen, "filas": len(rows), "con_altitud": con_alt,
            "altitud_igual_obra": sum(1 for a in alts if any(a) and a == rango),
            "especies_segun_obra": (o.get("especies_reportadas") or "").strip(),
            "pdf_local": "sí" if pdf and any((d / pdf).exists() for d in PDF_DIRS) else "no",
            "altitud_filas": prev.get("altitud_filas", ""), "lista": prev.get("lista", ""),
            "nota_revision": prev.get("nota_revision", ""),
        })
    filas_out.sort(key=lambda r: (r["origen"], r["id_obra"]))
    with SALIDA.open("w", encoding="utf-8", newline="") as fh:
        fh.write("# Revisión de las listas regionales frente a su obra. Generado por scripts/auditar_obras_regionales.py; "
                 "altitud_filas / lista / nota_revision son decisiones del autor y se conservan. "
                 "altitud_filas vacío = descartar si origen es extractor_generico, usar en otro caso.\n")
        w = csv.DictWriter(fh, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(filas_out)
    from collections import Counter
    print(Counter(r["origen"] for r in filas_out))
    print(f"Escrito {SALIDA.relative_to(ROOT)} ({len(filas_out)} obras)")


if __name__ == "__main__":
    main()
