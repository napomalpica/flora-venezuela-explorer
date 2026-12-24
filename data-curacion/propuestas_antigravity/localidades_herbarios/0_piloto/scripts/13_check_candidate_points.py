"""13_check_candidate_points.py — Comprueba los puntos candidatos del piloto: estado, municipio,
centroides (< 2 km), SRTM (radio 1 km y en el punto) y si la especie ya tiene un punto a < 1 km."""
import json, os, sys, statistics
BASE = r"C:\proyectos\portal_web_flora_venezuela"
D = os.path.join(BASE, "data-curacion", "propuestas_antigravity", "localidades_herbarios", "0_piloto")
sys.path.insert(0, os.path.join(D, "scripts"))
from geo_utils import GeoValidator, haversine_km

top = json.load(open(os.path.join(D, "cache", "local_toponyms.json"), encoding="utf-8"))["gbif_toponym_hits"]
def cluster(kw, st):
    pts = [(r["lat"], r["lon"]) for r in top.get(kw, []) if st.lower() in (r["st"] or "").lower()]
    return round(statistics.median(p[0] for p in pts), 5), round(statistics.median(p[1] for p in pts), 5), len(pts)

bl = cluster("el blanquito", "lara")
print("El Blanquito cluster (Lara):", bl)
lg, ec = (8.136023, -71.985827), (8.032518, -72.058852)
mid = ((lg[0] + ec[0]) / 2, (lg[1] + ec[1]) / 2)
print("La Grita-El Cobre: dist km", round(haversine_km(*lg, *ec), 2), "mid", mid)

cands = [
    ("Besleria ardens", "378080-1", "Galipan (Nominatim)", 10.560469, -66.875796),
    ("Chamaecrista cultrifolia", "54434-2", "EB Llanos (lugares_obras)", 8.933333, -67.416667),
    ("Callitriche hegelmaieriana", "77219264-1", "El Blanquito (GBIF)", bl[0], bl[1]),
    ("Pitcairnia olivaestevae", "60445574-2", "GPS etiqueta 99-03415", 9.328833, -70.1475),
    ("Pitcairnia olivaestevae", "60445574-2", "GPS etiqueta 99-03411", 9.391467, -70.027567),
    ("Pitcairnia olivaestevae", "60445574-2", "Biscucuy (Nominatim)", 9.356334, -69.985611),
    ("Steiractinia tachirensis", "243700-2", "La Grita-El Cobre medio", mid[0], mid[1]),
    ("Zanthoxylum magnifasciculatum", "77175399-1", "Pico Guacamaya (ubicacion_obras)", 10.365, -67.66694),
    ("Zanthoxylum magnifasciculatum", "77175399-1", "8,5 km N de Salom", 10.177021 + 8.5 / 111.32, -68.486545),
    ("Croton lagunillae", "77221317-1", "MICH museo", 10.147222, -67.149167),
    ("Cypholoron convexum", "899668-1", "Santa Ana del Tachira (Nominatim)", 7.63878, -72.282149),
    ("Cyathea axillaris", "17535880-1", "Colonia Tovar (Nominatim)", 10.408657, -67.283695),
    ("Elleanthus galipanensis", "630742-1", "Los Venados (Nominatim)", 10.534057, -66.885298),
    ("Laguncularia racemosa", "170672-1", "Patao etiqueta", 10.641667, -62.075),
    ("P16 Solanum velutinum", "821435-1", "actual", 10.0, -66.0),
    ("P17 Brocchinia acuminata", "36673-2", "actual", 8.0, -66.0),
    ("P01 Acalypha", "1362-2", "actual", 7.1225, -66.16944),
    ("P15 Syngonanthus", "248272-2", "actual", 5.0, -63.0),
    ("P19 Ruehssia", "100911-1", "actual", 10.997072, -63.91133),
    ("P18 Diplazium expansum", "17086820-1", "actual", 10.384666, -67.616901),
]
gv = GeoValidator()
out = []
for sp, powo, lbl, la, lo in cands:
    st = gv.estado_de_punto(la, lo); mu = gv.municipio_de_punto(la, lo)
    cc = gv.centroide_cercano(la, lo, 2.0)
    e1 = gv.elevacion_dem(la, lo, 1000); e0 = gv.elevacion_dem(la, lo, 50)
    near = gv.existe_punto_especie_cerca(powo, la, lo, 1.0)
    r = dict(especie=sp, lugar=lbl, lat=round(la, 6), lon=round(lo, 6), estado=st[0], municipio=mu[1],
             centroides=[(c["tipo"], c["nombre"], c["dist_km"]) for c in cc], dem_1km=e1, dem_punto=e0, punto_especie_1km=near)
    out.append(r)
    print(r)
gv.close()
json.dump(out, open(os.path.join(D, "cache", "candidate_points_check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
