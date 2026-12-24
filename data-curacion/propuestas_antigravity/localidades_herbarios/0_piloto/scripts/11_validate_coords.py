"""11_validate_coords.py — Valida coordenadas candidatas contra estados, municipios, centroides y SRTM DEM."""
import sys
sys.path.insert(0, r"C:\proyectos\portal_web_flora_venezuela\data-curacion\propuestas_antigravity\localidades_herbarios\0_piloto\scripts")
from geo_utils import GeoValidator

gv = GeoValidator()
tests = [
    ("Pitcairnia olivaestevae holotype 09d19.730N 70d08.850W", 9.328833, -70.147500),
    ("Croton lagunillae FI Estanques", 8.462138, -71.530309),
    ("Croton lagunillae MICH Loma de Hierro", 10.147222, -67.149167),
    ("MA Rhipsalis Caucagua", 10.23925, -66.374978),
    ("IVIC Ruellia Lidice", 10.523611, -66.93),
    ("IVIC Distimake El Tirano", 11.108333, -63.866667),
    ("MO Laguncularia Ens Patao (MO)", 10.63472, -62.23472),
    ("MO Laguncularia Ens Patao (etiqueta 10d38.5N 62d4.5W)", 10.641667, -62.075),
    ("US Bredemeyera Yurubi", 10.25, -68.75),
    ("US Galphimia Mariara", 10.2953, -67.7177),
    ("US Neltuma Maracaibo", 10.6833, -71.6896),
    ("MPEG Stachys Costa de Maya", 10.416667, -67.333333),
    ("Naturalis Attalea Wessels Boer", 9.83333, -68.41667),
    ("USF Salvia cartroad", 10.476, -66.983),
    ("MO Gnetum Rio Sipapo", 4.9, -67.566667),
    ("Pico Guacamaya (ubicacion_obras)", 10.36500, -67.66694),
    ("Cano Negro Duida (lugares_obras)", 3.34, -65.49),
    ("Estac Biol Llanos Calabozo (lugares_obras)", 8.933333, -67.416667),
    ("Galipan GBIF cluster", 10.543, -66.883),
    ("El Blanquito Yacambu GBIF cluster", 9.71, -69.60),
    ("Laguna de Caparu GBIF cluster", 8.485, -71.333),
    ("Colonia Tovar GBIF cluster", 10.408, -67.291),
    ("Santa Ana Tachira GBIF cluster", 7.645, -72.275),
    ("Salto La Nevera Trujillo GBIF", 9.02, -70.72),
    ("Hato de Nuria Bolivar GBIF", 7.65, -61.73),
    ("Hotel Parador Sierra San Luis GBIF", 11.17, -69.58),
]
for label, la, lo in tests:
    st = gv.estado_de_punto(la, lo)
    mu = gv.municipio_de_punto(la, lo)
    cc = gv.centroide_cercano(la, lo, max_km=2.0)
    el = gv.elevacion_dem(la, lo, radio_m=1000)
    cstr = [(c["tipo"], c["nombre"], c["dist_km"]) for c in cc]
    print(f"{label:55s} | st={st[0]} mu={mu[1]} | dem={el} | cent={cstr}")
gv.close()
