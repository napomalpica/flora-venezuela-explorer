# -*- coding: utf-8 -*-
"""
Asigna polígonos oficiales de Áreas Naturales Protegidas (Parques Nacionales, Monumentos
Naturales, etc.) y Cuencas Hidrográficas a las obras de catalogo_obras.csv dentro de
docs/data/zonas_regionales.geojson.

Solo se escriben los enlaces revisados de MAPEO_MANUAL. La coincidencia por nombre
(título / área geográfica contra los nombres de las capas) solo PROPONE candidatos, que se
listan para revisarlos: en la auditoría de 2026-12-02 los 7 enlaces automáticos existentes
eran erróneos (p. ej. «Delta Amacuro» → Cuenca Amacuro para el Guiana Shield; «Sierra de
Perijá» → PN Perijá para los páramos de toda la cordillera; río Aragua de Monagas → cuenca
Aragua de Anzoátegui). Una obra sin polígono se analiza por estado y altitud, que es lo
honesto cuando no se conoce su área de estudio.
Las obras con activo = NO en catalogo_obras.csv se omiten.
"""

import csv
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "docs" / "data"
CATALOGO_CSV = ROOT / "data-fuentes" / "regionales" / "catalogo_obras.csv"
ZONAS_GJ = DATA_DIR / "zonas_regionales.geojson"
ANP_GJ = DATA_DIR / "parques_nacionales.geojson"
CUENCAS_GJ = DATA_DIR / "cuencas_hidrograficas.geojson"

# Diccionario opcional para forzar enlaces manuales: "id_obra": ("anp"|"cuenca", "Nombre exacto")
MAPEO_MANUAL = {
    # Dorr (2014) estudia el PN «General Cruz Carrillo en Guaramacal» (215 km², pág. iii del
    # libro); el título de la obra no repite el nombre oficial de la capa ANP.
    "guaramacal_monocot_dorr_2014": ("anp", "General Cruz Carrillo en Guaramacal"),
    # Rodríguez et al. (2008) reúnen los ejemplares de VEN de «la cuenca del río Caura»
    # (3°37'-7°47' N, 63°23'-65°35' O, unas 4.533.600 ha; Materiales y métodos, PDF p. 4,
    # impresa 110). La cuenca «Caura» de la capa oficial mide 52.807 km² y llega a 65°54' O:
    # misma cuenca con otra delimitación. No el PN Caura (2017), que no es el área de la obra.
    "caura_ven_rodriguez_2008": ("cuenca", "Caura"),
    # Sin polígono, revisado (2026-12-05): paramos_dicot_briceno_2002 (páramos de varios estados,
    # no el PN Perijá), mucubaji_vivas_2011 (un valle morrénico, no todo el PN Sierra Nevada),
    # ciudad_bolivar_diaz_2007, hato_pinero_delascio_2001, passiflora_hato_pinero_delascio_2006 y
    # ruderales_san_antonio_tachira_nozawa_2008 (ninguna capa delimita su área): se analizan por
    # estado y altitud.
}


def norm(txt: str) -> str:
    s = unicodedata.normalize("NFD", str(txt or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^a-zA-Z0-9\s]", " ", s).lower()
    return re.sub(r"\s+", " ", s).strip()


def load_geojson(path: Path):
    if not path.exists():
        return {"type": "FeatureCollection", "features": []}
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def build_reference_index():
    refs = []
    if ANP_GJ.exists():
        for ft in load_geojson(ANP_GJ).get("features", []):
            p = ft.get("properties") or {}
            nombre = str(p.get("nombre") or "").strip()
            cat = str(p.get("categoria") or p.get("acronimo") or "ANP").strip()
            if len(norm(nombre)) >= 4:
                refs.append({
                    "tipo": "anp",
                    "nombre": nombre,
                    "label": f"{cat} {nombre}",
                    "norm": norm(nombre),
                    "geometry": ft.get("geometry"),
                })

    if CUENCAS_GJ.exists():
        for ft in load_geojson(CUENCAS_GJ).get("features", []):
            p = ft.get("properties") or {}
            nombre = str(p.get("Nombre") or p.get("nombre") or "").strip()
            if len(norm(nombre)) >= 4:
                refs.append({
                    "tipo": "cuenca",
                    "nombre": nombre,
                    "label": f"Cuenca {nombre}",
                    "norm": norm(nombre),
                    "geometry": ft.get("geometry"),
                })
    # Priorizar nombres más largos/específicos primero
    refs.sort(key=lambda r: (0 if r["tipo"] == "anp" else 1, -len(r["norm"])))
    return refs


def main():
    if not CATALOGO_CSV.exists():
        raise FileNotFoundError(f"No se encontró {CATALOGO_CSV}")

    refs = build_reference_index()
    zonas = load_geojson(ZONAS_GJ)
    features = zonas.get("features", [])

    # Detectar qué obras ya tienen polígono real (no solo Point)
    has_polygon = set()
    point_idx_by_id = {}
    for i, ft in enumerate(features):
        oid = (ft.get("properties") or {}).get("id_obra")
        gtype = (ft.get("geometry") or {}).get("type", "")
        if not oid:
            continue
        if gtype in ("Polygon", "MultiPolygon"):
            has_polygon.add(oid)
        elif gtype == "Point":
            point_idx_by_id[oid] = i

    with CATALOGO_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        obras = list(csv.DictReader(f))

    added = 0
    replaced_pts = 0
    to_remove_indices = set()

    propuestas = []
    for o in obras:
        oid = (o.get("id_obra") or "").strip()
        if not oid or oid in has_polygon:
            continue
        if (o.get("activo") or "SI").strip().upper() != "SI":
            continue

        chosen = None
        if oid in MAPEO_MANUAL:
            m_tipo, m_nom = MAPEO_MANUAL[oid]
            m_norm = norm(m_nom)
            chosen = next((r for r in refs if r["tipo"] == m_tipo and m_norm in r["norm"]), None)
        else:
            hay = norm(f"{o.get('titulo', '')} {o.get('area_geografica', '')}")
            for r in refs:
                if re.search(rf"\b{re.escape(r['norm'])}\b", hay):
                    # Para cuencas, exigir contexto de cuenca/río para evitar falsos positivos
                    if r["tipo"] == "cuenca" and not re.search(r"\b(cuenca|rio|cano|delta)\b", hay):
                        continue
                    chosen = r
                    break

        if not chosen or not chosen["geometry"]:
            continue
        if oid not in MAPEO_MANUAL:
            propuestas.append(f"  [PROPUESTA] {oid:40s} -> {chosen['label']} (revisar; añadir a MAPEO_MANUAL si es correcta)")
            continue

        new_feat = {
            "type": "Feature",
            "properties": {
                "id_obra": oid,
                "titulo": o.get("titulo", ""),
                "fuente_poligono": chosen["label"],
            },
            "geometry": chosen["geometry"],
        }
        features.append(new_feat)
        has_polygon.add(oid)
        added += 1

        if oid in point_idx_by_id:
            to_remove_indices.add(point_idx_by_id[oid])
            replaced_pts += 1

        print(f"  [OK] {oid:40s} -> {chosen['label']}")

    if propuestas:
        print("\nCoincidencias por nombre NO aplicadas (verificar con la obra antes de usarlas):")
        print("\n".join(propuestas))

    if to_remove_indices:
        features = [ft for i, ft in enumerate(features) if i not in to_remove_indices]

    if added > 0:
        zonas["features"] = features
        with ZONAS_GJ.open("w", encoding="utf-8") as f:
            json.dump(zonas, f, separators=(",", ":"), ensure_ascii=False)
        print(f"\nActualizado {ZONAS_GJ.name}: +{added} polígonos oficiales ({replaced_pts} puntos reemplazados).")
    else:
        print("\nNo hubo polígonos nuevos que asignar automáticamente.")


if __name__ == "__main__":
    main()