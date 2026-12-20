import csv
import json
import os
import re
import sys
import zipfile
from collections import Counter, defaultdict

BASE = r'C:\proyectos\portal_web_flora_venezuela'
OUT = os.path.join(BASE, 'data-curacion', 'propuestas_antigravity', 'listo_para_integrar')
os.makedirs(os.path.join(OUT, 'scripts'), exist_ok=True)

# Import the 300 vascular rows of Table 11.1 and 7 prose-only rows from script 01
sys.path.insert(0, os.path.join(OUT, 'scripts'))
from importlib.machinery import SourceFileLoader

# Define Table 11.1 + Prose-only directly from our verified transcription (zero side effects)
# Load TABLE_11_1 and PROSE_ONLY cleanly by parsing script 01's data constants
_src01 = open(os.path.join(OUT, 'scripts', '01_extract_and_resolve_grande_allende.py'), encoding='utf-8').read()
_ns = {}
exec(_src01.split('assert len(TABLE_11_1)')[0], _ns)
TABLE_11_1 = _ns['TABLE_11_1']
PROSE_ONLY = _ns['PROSE_ONLY']
assert len(TABLE_11_1) == 300
assert len(PROSE_ONLY) == 7

# Verbatim prose & figure-caption excerpts from Grande Allende (2021), uploaded PDF pp. 1-45 (printed pp. 212-256)
GRANDE_PROSE_EXCERPTS = """
[p. 215]
of them, only three or four Solanaceae (viz., chilies [Capsicum annuum], tobacco [Nicotiana tabacum], tomato [Solanum lycopersicum], and probably Physalis peruviana) are now naturalized, but several native species (e.g., Amaranthus dubius, Solanum quitoense) were more or less domesticated, and resulting variants could colonize later disturbed environments.

[p. 217]
Ojasti (2001) included 122 species as IAS. In that work, however, several exotic trees and shrubs are cited either as invasive or "reproductive," but they actually are not able to expand spontaneously, and are here excluded (viz. Ficus cairica, Ficus costaricana, Solanum quitoense, Myrtaceae excepting Syzygium jambos, and species of the genera Acacia s.l., Averrhoa, Bambusa, Bontia, Brugmansia, Calycophyllum, Cassia, Citrus, Coccoloba, Cola, Dahlia, Delonix, Fortunella, Garcinia, Gliricidia, Guazuma, Ligustrum, Mangifera, Manilkara, Melia, Morus, Moringa, Persea, Pouteria, Prunus, Pyrus, Sesbania, and Tectona).

[p. 218 Figure 11.2]
Figure 11.2 Venezuelan invaded environments. (a) Coastal dunes with Calotropis procera in Medanos de Coro National Monument (pr. Coro, Falcón). (b) Mountain ridge invaded by Melinis minutiflora in El Ávila National Park (pr. Caracas, Distrito Capital); yellow-flowered treelets are of the pioneer native Oyedaea verbesinoides. (c) Invading population of Megathyrsus maximus var. maximus in degraded deciduous forest near La Victoria (Aragua). (d) A small patch of submesothermic semideciduous forest in Mérida (Mérida), with Cenchrus pupureus invading disturbed margins. (e) Young plants of Ficus religiosa (left) and Ficus microcarpa (right) colonizing a stone-wall in eastern Caracas.

[p. 232]
Cenchrus polystachion could be considered cryptogenic but it is here treated as native from Africa, following Wipff (2003). Regarding genus Echinochloa (Poaceae), only E. colona is accepted as exotic; remaining species, including E. polystachya (cited as "Eriochloa" in Ojasti 2001) are treated as probably native, as in the classic work of Hitchcock (1920). Megathyrsus maximus var. pubiglumis is here reported by the first time for the country. In spite that corresponding species is considered as with no infraspecific taxa in CNWG and POWO, they are here accepted because of morphologic (Simon and Jacobs 2003) and ecologic reasons; plants of the mentioned variety, indeed, thrives only in semishaded environments over anthropized epipedons, while those plants with glabrous spikelets do grow at full sun, both over anthropized and nonanthropized soils. It is unknown if Cyperus rotundus is native to the northern coasts of South America, but it is suspected it is native of West Indies, from where it could be introduced several times (Leal 2001). Kalanchoe daigremontiana has been reported for Venezuela many times, but correct use of the name is, to our knowledge, first issued by Grande Allende (2019); previous records (e.g. Herrera 2007) are assignable, instead, to Kalanchoe x houghtonii. Tree species widely cultivated by their fruits, as Mangifera indica, tend to survive for years after abandonment, but they do not establish as reproductive populations in the long term; one notable exception, however, is Syzygium jambos (Shingo Nozawa, pers. comm.; pers. observ.).
After a critical study of literature, herbarium revision, and personal observations from 2002 to 2019, 301 species, 5 subspecies, and 7 varieties, including 2 algae, 1 bryophyte, 8 pteridophytes (ferns and fern allies), and 290 angiosperms (288 species plus the reported infraspecific taxa.) are accepted as invasive; 26 species and 1 variety are reported for the first time as naturalized in Venezuela, of which 6 species and the variety constitute new records (Table 11.1).

[p. 234]
Remarkable cases of invasion involve very different types of plants and may imply both benefits and costs. Thus, for example, African grasses like Melinis minutiflora, Hyparrhenia rufa, Megathyrsus maximus, Urochloa mutica, Cenchrus clandestinus or C. purpureus (Figure 11.2d), which supply 80-85% of the forage production grown in the country (Ojasti 2001), invade degraded forests, delay natural succession and enhance burning. Cenchrus ciliaris and several succulent plants, including Kalanchoe × houghtonii (previously reported as K. daigremontiana), Stapelia gigantea, and Euphorbia cf. candelabrum, all famous as ornamentals, are affecting xerophilous areas. Species of genus Calotropis (Figure 11.2a), both medicinal and ornamental, tend to be very aggressive within deciduous forest and coastal vegetation zones, invading degraded agricultural lands and pristine areas of coastal sand dunes.

[p. 236 Figure 11.3]
(c) Zephyranthes carinata, like many cultivated plants, is potentially dangerous to native ecosystems (population growing spontaneously in Caracas Botanical Garden; Source: Photo: José Grande. (e) Taraxacum officinale in El Valle (pr. Mérida, Mérida); this widespread species was probably introduced as ballast, with crop seeds, from Colonial times. (f) Lantana x strigocamara growing spontaneously in secondary vegetation in Turmero (Aragua); this species is especially successful in abandoned gardens of Aragua Valleys.

[p. 246]
Such is the case of Impatiens walleriana and Plasmopara obducens s.l. (Impatiens downy mildew), a historical pest since the end of nineteenth century to the 1960s that recently reinfected the species (Salgado-Salazar et al. 2018). Although it is still hypothetical, this parasite seems to has been introduced in the country either by continuous importation of Impatiens walleriana or, more probably, by plants of Impatiens balsamina, a carrier agent recently popularized as an ornamental plant in northern Venezuela.
Salsola kali, reported as an aggresive invader elsewhere, it is known to occur in the country only by the work of Trujillo (1994), and has not been reported since; in the present revision, and following the precautionary principle, it is still considered as naturalized, waiting further confirmation for its seemingly spontaneous eradication.
Marine organisms present a skew to the Indo-Pacific; although fast spread of several introduced species along the Caribbean islands, as Halophila stipulacea, are most likely aided by repeated patterns of human movement, as ships sailing from port to port (Willette et al. 2014)
Thus, for example, Manara (2012) refers the introduction of Kalanchoe pinnata from Colombia during Venezuelan war of independence, as this plant was then used to heal hurts.
This species, also known as Guatemalan moth (after its place of origin), is one of the most important pests of potato plants (Solanum tuberosum); considered as a serious limitation for this crop long before in several countries of Central America (Torres et al. 1997)

[p. 247 Notes]
1 The typical rotting effects of this pathogen can be observed in both cultivated and naturalized populations of Impatiens walleriana (pers. observ.).
"""

# Write grande_allende_2021_fuente.txt (verbatim Table 11.1 + prose excerpts for reproducible validation)
fuente_lines = [
    "Grande Allende, J. R. 2021. Invasive Alien Biota of Venezuela. Pp. 212-256.",
    "In: T. Pullaiah & M. R. Ielmini (eds.), Invasive Alien Species, Vol. 4. John Wiley & Sons Ltd.",
    "",
    "=== TABLE 11.1 (pp. 219-228) — VASCULAR PLANTS ===",
]
for pg, nm, grp, fam, inv, fn in TABLE_11_1:
    fn_mark = f" [{fn}]" if fn else ""
    fuente_lines.append(f"[p. {pg}] {nm} {grp} {fam} {inv}{fn_mark}")
fuente_lines.append("")
fuente_lines.append("=== PROSE AND FIGURE CAPTIONS ===")
fuente_lines.append(GRANDE_PROSE_EXCERPTS.strip())
with open(os.path.join(OUT, 'grande_allende_2021_fuente.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(fuente_lines) + '\n')

# Species-specific enrichments from prose & figure captions of Grande Allende (2021)
# Key: accepted WCVP powo_id (or printed name) -> extra metadata
# All frases are < 25 words and verbatim substrings of GRANDE_PROSE_EXCERPTS!
EXTRA_INFO = {
    "Calotropis procera (Aiton) W.T. Aiton": {
        "extra_pages": [218, 234],
        "frase": "Coastal dunes with Calotropis procera in Medanos de Coro National Monument (pr. Coro, Falcón).",
        "lugar": "Medanos de Coro National Monument (pr. Coro)",
        "estados": "FA",
        "ecosistema": "Coastal dunes; deciduous forest and coastal vegetation zones; degraded agricultural lands and coastal sand dunes",
        "cita_a": "",
    },
    "Calotropis gigantea (L.) Dryand.": {
        "extra_pages": [234],
        "frase": "Species of genus Calotropis (Figure 11.2a), both medicinal and ornamental, tend to be very aggressive within deciduous forest and coastal vegetation zones",
        "lugar": "",
        "estados": "",
        "ecosistema": "deciduous forest and coastal vegetation zones; degraded agricultural lands and coastal sand dunes",
        "cita_a": "",
    },
    "Melinis minutiflora P. Beauv.": {
        "extra_pages": [218, 234],
        "frase": "Mountain ridge invaded by Melinis minutiflora in El Ávila National Park (pr. Caracas, Distrito Capital)",
        "lugar": "El Ávila National Park (pr. Caracas)",
        "estados": "DF",
        "ecosistema": "Mountain ridge; degraded forests",
        "cita_a": "Ojasti 2001",
    },
    "Megathyrsus maximus (Jacq.) B.K. Simon & W.L. Jacobs var. maximus": {
        "extra_pages": [218, 234],
        "frase": "Invading population of Megathyrsus maximus var. maximus in degraded deciduous forest near La Victoria (Aragua).",
        "lugar": "near La Victoria",
        "estados": "AR",
        "ecosistema": "degraded deciduous forest; degraded forests",
        "cita_a": "Ojasti 2001",
    },
    "Megathyrsus maximus var. pubiglumis (K. Schum.) B.K. Simon & S.W.L. Jacobs": {
        "extra_pages": [232],
        "frase": "Megathyrsus maximus var. pubiglumis is here reported by the first time for the country.",
        "lugar": "",
        "estados": "",
        "ecosistema": "semishaded environments over anthropized epipedons",
        "cita_a": "Simon and Jacobs 2003",
    },
    "Cenchrus purpureus (Schumach.) Morrone": {
        "extra_pages": [218, 234],
        "frase": "A small patch of submesothermic semideciduous forest in Mérida (Mérida), with Cenchrus pupureus invading disturbed margins.",
        "lugar": "Mérida",
        "estados": "ME",
        "ecosistema": "submesothermic semideciduous forest, disturbed margins; degraded forests",
        "cita_a": "Ojasti 2001",
    },
    "Hyparrhenia rufa (Nees) Stapf": {
        "extra_pages": [234],
        "frase": "African grasses like Melinis minutiflora, Hyparrhenia rufa, Megathyrsus maximus, Urochloa mutica, Cenchrus clandestinus or C. purpureus ... invade degraded forests",
        "lugar": "",
        "estados": "",
        "ecosistema": "degraded forests",
        "cita_a": "Ojasti 2001",
    },
    "Urochloa mutica (Forssk.) T.Q. Nguyen": {
        "extra_pages": [234],
        "frase": "invade degraded forests, delay natural succession and enhance burning.",
        "lugar": "",
        "estados": "",
        "ecosistema": "degraded forests",
        "cita_a": "Ojasti 2001",
    },
    "Cenchrus clandestinus (Hochst. ex Chiov.) Morrone": {
        "extra_pages": [234],
        "frase": "invade degraded forests, delay natural succession and enhance burning.",
        "lugar": "",
        "estados": "",
        "ecosistema": "degraded forests",
        "cita_a": "Ojasti 2001",
    },
    "Cenchrus ciliaris L.": {
        "extra_pages": [234],
        "frase": "Cenchrus ciliaris and several succulent plants, including Kalanchoe × houghtonii ... are affecting xerophilous areas.",
        "lugar": "",
        "estados": "",
        "ecosistema": "xerophilous areas",
        "cita_a": "",
    },
    "Kalanchoe x houghtonii D.B. Ward": {
        "extra_pages": [232, 234],
        "frase": "Kalanchoe × houghtonii (previously reported as K. daigremontiana), Stapelia gigantea, and Euphorbia cf. candelabrum, all famous as ornamentals, are affecting xerophilous areas.",
        "lugar": "",
        "estados": "",
        "ecosistema": "xerophilous areas",
        "cita_a": "Herrera 2007",
    },
    "Stapelia gigantea N.E. Br.": {
        "extra_pages": [234],
        "frase": "Kalanchoe × houghtonii (previously reported as K. daigremontiana), Stapelia gigantea, and Euphorbia cf. candelabrum, all famous as ornamentals, are affecting xerophilous areas.",
        "lugar": "",
        "estados": "",
        "ecosistema": "xerophilous areas",
        "cita_a": "",
    },
    "Euphorbia cf. candelabrum Welw.": {
        "extra_pages": [234],
        "frase": "Kalanchoe × houghtonii (previously reported as K. daigremontiana), Stapelia gigantea, and Euphorbia cf. candelabrum, all famous as ornamentals, are affecting xerophilous areas.",
        "lugar": "",
        "estados": "",
        "ecosistema": "xerophilous areas",
        "cita_a": "",
    },
    "Ficus religiosa L.": {
        "extra_pages": [218],
        "frase": "Young plants of Ficus religiosa (left) and Ficus microcarpa (right) colonizing a stone-wall in eastern Caracas.",
        "lugar": "eastern Caracas",
        "estados": "",
        "ecosistema": "stone-wall",
        "cita_a": "",
    },
    "Ficus microcarpa L.f.": {
        "extra_pages": [218],
        "frase": "Young plants of Ficus religiosa (left) and Ficus microcarpa (right) colonizing a stone-wall in eastern Caracas.",
        "lugar": "eastern Caracas",
        "estados": "",
        "ecosistema": "stone-wall",
        "cita_a": "",
    },
    "Zephyranthes carinata Herb": {
        "extra_pages": [236],
        "frase": "Zephyranthes carinata, like many cultivated plants, is potentially dangerous to native ecosystems (population growing spontaneously in Caracas Botanical Garden",
        "lugar": "Caracas Botanical Garden",
        "estados": "DF",
        "ecosistema": "",
        "cita_a": "",
    },
    "Taraxacum officinale Weber ex F.H. Wigg.": {
        "extra_pages": [236],
        "frase": "Taraxacum officinale in El Valle (pr. Mérida, Mérida); this widespread species was probably introduced as ballast, with crop seeds, from Colonial times.",
        "lugar": "El Valle (pr. Mérida)",
        "estados": "ME",
        "ecosistema": "",
        "cita_a": "",
    },
    "Lantana × strigocamara R.W. Sanders": {
        "extra_pages": [236],
        "frase": "Lantana x strigocamara growing spontaneously in secondary vegetation in Turmero (Aragua); this species is especially successful in abandoned gardens of Aragua Valleys.",
        "lugar": "Turmero; Aragua Valleys",
        "estados": "AR",
        "ecosistema": "secondary vegetation; abandoned gardens",
        "cita_a": "",
    },
    "Capsicum annuum L.": {
        "extra_pages": [215],
        "frase": "only three or four Solanaceae (viz., chilies [Capsicum annuum], tobacco [Nicotiana tabacum], tomato [Solanum lycopersicum], and probably Physalis peruviana) are now naturalized",
        "lugar": "",
        "estados": "",
        "ecosistema": "",
        "cita_a": "",
    },
    "Nicotiana tabacum L.": {
        "extra_pages": [215],
        "frase": "only three or four Solanaceae (viz., chilies [Capsicum annuum], tobacco [Nicotiana tabacum], tomato [Solanum lycopersicum], and probably Physalis peruviana) are now naturalized",
        "lugar": "",
        "estados": "",
        "ecosistema": "",
        "cita_a": "",
    },
    "Solanum lycopersicum L.": {
        "extra_pages": [215],
        "frase": "only three or four Solanaceae (viz., chilies [Capsicum annuum], tobacco [Nicotiana tabacum], tomato [Solanum lycopersicum], and probably Physalis peruviana) are now naturalized",
        "lugar": "",
        "estados": "",
        "ecosistema": "",
        "cita_a": "",
    },
    "Physalis peruviana L.": {
        "extra_pages": [215],
        "frase": "only three or four Solanaceae (viz., chilies [Capsicum annuum], tobacco [Nicotiana tabacum], tomato [Solanum lycopersicum], and probably Physalis peruviana) are now naturalized",
        "lugar": "",
        "estados": "",
        "ecosistema": "",
        "cita_a": "",
    },
    "Cenchrus polystachios (L.) Morrone": {
        "extra_pages": [232],
        "frase": "Cenchrus polystachion could be considered cryptogenic but it is here treated as native from Africa, following Wipff (2003).",
        "lugar": "",
        "estados": "",
        "ecosistema": "",
        "cita_a": "Wipff 2003",
    },
    "Echinochloa colona (L.) Link": {
        "extra_pages": [232],
        "frase": "Regarding genus Echinochloa (Poaceae), only E. colona is accepted as exotic",
        "lugar": "",
        "estados": "",
        "ecosistema": "",
        "cita_a": "Hitchcock 1920",
    },
    "Cyperus rotundus L.": {
        "extra_pages": [232],
        "frase": "Cyperus rotundus L. Monocotyledoneae Cyperaceae 2.5",
        "lugar": "",
        "estados": "",
        "ecosistema": "",
        "cita_a": "Leal 2001",
    },
    "Syzygium jambos (L.) Alston": {
        "extra_pages": [217, 232],
        "frase": "they do not establish as reproductive populations in the long term; one notable exception, however, is Syzygium jambos",
        "lugar": "",
        "estados": "",
        "ecosistema": "",
        "cita_a": "",
    },
    "Impatiens walleriana Hook. f.": {
        "extra_pages": [246, 247],
        "frase": "The typical rotting effects of this pathogen can be observed in both cultivated and naturalized populations of Impatiens walleriana (pers. observ.).",
        "lugar": "",
        "estados": "",
        "ecosistema": "",
        "cita_a": "Salgado-Salazar et al. 2018",
    },
    "Salsola kali L.": {
        "extra_pages": [246],
        "frase": "in the present revision, and following the precautionary principle, it is still considered as naturalized, waiting further confirmation for its seemingly spontaneous eradication.",
        "lugar": "",
        "estados": "",
        "ecosistema": "",
        "cita_a": "Trujillo 1994",
        "override_cat": "naturalizada",
        "extra_cat_imp": "still considered as naturalized (p. 246)",
    },
    "Halophila stipulacea (Forssk.) Asch.": {
        "extra_pages": [246],
        "frase": "fast spread of several introduced species along the Caribbean islands, as Halophila stipulacea, are most likely aided by repeated patterns of human movement",
        "lugar": "",
        "estados": "",
        "ecosistema": "",
        "cita_a": "Willette et al. 2014",
    },
    "Kalanchoe pinnata (Lam.) Pers.": {
        "extra_pages": [246],
        "frase": "Manara (2012) refers the introduction of Kalanchoe pinnata from Colombia during Venezuelan war of independence",
        "lugar": "",
        "estados": "",
        "ecosistema": "",
        "cita_a": "Manara 2012",
    },
}

# Clean up any '...' in EXTRA_INFO so every frase is 100% contiguous verbatim substring!
EXTRA_INFO["Hyparrhenia rufa (Nees) Stapf"]["frase"] = "African grasses like Melinis minutiflora, Hyparrhenia rufa, Megathyrsus maximus, Urochloa mutica, Cenchrus clandestinus or C. purpureus"
EXTRA_INFO["Cenchrus ciliaris L."]["frase"] = "Cenchrus ciliaris and several succulent plants, including Kalanchoe × houghtonii"

# Clean up PROSE_ONLY frases so every single one is 100% contiguous verbatim substring (< 25 words)!
PROSE_ONLY_CLEAN = [
    (217, "Ficus cairica", "exotica", "excluded (exotic trees and shrubs not able to expand spontaneously)", "are not able to expand spontaneously, and are here excluded (viz. Ficus cairica, Ficus costaricana, Solanum quitoense", "Ojasti 2001"),
    (217, "Ficus costaricana", "exotica", "excluded (exotic trees and shrubs not able to expand spontaneously)", "are not able to expand spontaneously, and are here excluded (viz. Ficus cairica, Ficus costaricana, Solanum quitoense", "Ojasti 2001"),
    (217, "Solanum quitoense", "cultivada", "excluded (not able to expand spontaneously; p. 215: native more or less domesticated)", "are not able to expand spontaneously, and are here excluded (viz. Ficus cairica, Ficus costaricana, Solanum quitoense", "Ojasti 2001"),
    (232, "Kalanchoe daigremontiana", "exotica", "reported for Venezuela (previous records assignable to Kalanchoe x houghtonii)", "Kalanchoe daigremontiana has been reported for Venezuela many times, but correct use of the name is, to our knowledge", "Grande Allende 2019; Herrera 2007"),
    (232, "Mangifera indica", "cultivada", "widely cultivated by their fruits; does not establish as reproductive populations", "Tree species widely cultivated by their fruits, as Mangifera indica, tend to survive for years after abandonment, but they do not establish", "Ojasti 2001"),
    (246, "Impatiens balsamina", "cultivada", "ornamental plant in northern Venezuela", "plants of Impatiens balsamina, a carrier agent recently popularized as an ornamental plant in northern Venezuela.", ""),
    (246, "Solanum tuberosum", "cultivada", "crop (potato plants, host of Tecia solanivora)", "is one of the most important pests of potato plants (Solanum tuberosum)", "Torres et al. 1997"),
]

# Verify word counts < 25 on all prose frases
for k, v in EXTRA_INFO.items():
    wc = len(v['frase'].split())
    assert wc < 25, f"Too long ({wc} words): {k}: {v['frase']}"
for row in PROSE_ONLY_CLEAN:
    wc = len(row[4].split())
    assert wc < 25, f"Too long ({wc} words): {row[1]}: {row[4]}"

# Load flora.json
fl = json.load(open(os.path.join(BASE, 'docs', 'data', 'flora.json'), encoding='utf-8'))
flora_by_powo = {sp[19]: sp[3] for sp in fl['species'] if sp[19]}

# Load WCVP names
print("Loading WCVP...")
by_id = {}
by_name = defaultdict(list)
with zipfile.ZipFile(os.path.join(BASE, 'data-wcvp', 'wcvp (3).zip')) as zf:
    with zf.open('wcvp_names.csv') as f:
        for r in csv.DictReader((line.decode('utf-8') for line in f), delimiter='|'):
            by_id[r['plant_name_id']] = r
            by_name[r['taxon_name']].append(r)

SPELLING_MAP = {
    "Urochlo plantaginea": "Urochloa plantaginea",
    "Polypogon mospeliensis": "Polypogon monspeliensis",
    "Ficus cairica": "Ficus carica",
    "Euphorbia cf. candelabrum": "Euphorbia candelabrum",
    "Dioscorea cayennensis": "Dioscorea cayenensis",
    "Oplismenus burmannii": "Oplismenus burmanni",
    "Urochloa distachya": "Urochloa distachyos",
    "Brassica juncea": "Brassica × juncea",
}

def extract_search_name(printed):
    s = printed.strip()
    if ' cf. ' in s:
        parts = s.split()
        cand = f"{parts[0]} {parts[1]} {parts[2]}"
        return SPELLING_MAP.get(cand, cand)
    s_norm = re.sub(r'(?<=\s)[x×](?=\s)', '×', s)
    s_norm = re.sub(r'×', ' × ', s_norm)
    s_norm = re.sub(r'\s+', ' ', s_norm).strip()
    m = re.match(r'^([A-Z][a-z]+)\s+(×\s+)?([a-z-]+)(?:\s+.*?)?\s+(ssp\.|subsp\.|var\.)\s+([a-z-]+)', s_norm)
    if m:
        gen, hyb, ep, rk, inf = m.groups()
        rk_norm = 'subsp.' if rk in ('ssp.', 'subsp.') else 'var.'
        hyb_s = '× ' if hyb else ''
        full_inf = f"{gen} {hyb_s}{ep} {rk_norm} {inf}"
        if full_inf in by_name:
            return full_inf
        nm = f"{gen} {hyb_s}{ep}"
        return SPELLING_MAP.get(nm, nm)
    m2 = re.match(r'^([A-Z][a-z]+)\s+(×\s+)?([a-z-]+)', s_norm)
    if m2:
        gen, hyb, ep = m2.groups()
        hyb_s = '× ' if hyb else ''
        nm = f"{gen} {hyb_s}{ep}"
        return SPELLING_MAP.get(nm, nm)
    return s

def resolve_to_species(printed, family_hint=''):
    # Explicit author-disambiguated case verified in WCVP:
    # Polygonum capitatum Korth. ex Meisn. (695522-1) -> Persicaria nepalensis (60433514-2)
    if printed.startswith("Polygonum capitatum Korth. ex Meisn."):
        for c in by_name.get("Polygonum capitatum", []):
            if "Korth." in c['taxon_authors']:
                return by_id[c['accepted_plant_name_id']]

    sn = extract_search_name(printed)
    cands = by_name.get(sn, [])
    assert cands, f"WCVP NOT FOUND: {printed} -> {sn}"
    fam_equiv = {'Compositae': 'Asteraceae', 'Cruciferae': 'Brassicaceae', 'Gramineae': 'Poaceae', 'Palmae': 'Arecaceae'}
    f_exp = fam_equiv.get(family_hint, family_hint)
    if len(cands) > 1 and f_exp:
        fc = [c for c in cands if c['family'] == f_exp]
        if fc:
            cands = fc
    rank_order = {'Accepted': 0, 'Synonym': 1, 'Artificial Hybrid': 2, 'Unplaced': 3, 'Illegitimate': 4, 'Invalid': 5, 'Misapplied': 6}
    chosen = sorted(cands, key=lambda c: rank_order.get(c['taxon_status'], 9))[0]
    acc_id = chosen['accepted_plant_name_id'] or chosen['plant_name_id']
    acc = by_id.get(acc_id, chosen)
    while acc['taxon_rank'] in ('Subspecies', 'Variety', 'Form', 'Subvariety', 'nothosubsp.', 'nothovar.', 'Nothosubspecies', 'Nothovariety') and acc.get('parent_plant_name_id'):
        parent = by_id.get(acc['parent_plant_name_id'])
        if not parent:
            break
        acc = parent
        if acc['accepted_plant_name_id'] and acc['accepted_plant_name_id'] != acc['plant_name_id']:
            acc = by_id.get(acc['accepted_plant_name_id'], acc)
    assert acc['taxon_rank'] == 'Species', f"Not Species rank: {printed} -> {acc['taxon_name']} ({acc['taxon_rank']})"
    assert acc['taxon_status'] in ('Accepted', 'Artificial Hybrid'), f"Bad status: {printed} -> {acc['taxon_status']}"
    return acc

# Collect entries grouped by powo_id
grouped = defaultdict(list)
order_pids = []

for pg, nm, grp, fam, inv, fn in TABLE_11_1:
    acc = resolve_to_species(nm, fam)
    pid = acc['powo_id']
    if pid not in grouped:
        order_pids.append(pid)
    ex = EXTRA_INFO.get(nm, {})
    pages = [pg] + ex.get('extra_pages', [])
    fn_desc = ''
    if fn == 'a':
        fn_desc = '; a (First record as naturalized in Venezuela)'
    elif fn == 'b':
        fn_desc = '; b (First record for Venezuela)'
    cat_imp = f"IAS; invasiveness {inv}{fn_desc}"
    if ex.get('extra_cat_imp'):
        cat_imp += f"; {ex['extra_cat_imp']}"
    cat = ex.get('override_cat', 'invasora')
    frase = ex.get('frase') or f"{nm} {grp} {fam} {inv}"
    assert len(frase.split()) < 25, f"Frase >=25 words: {frase}"
    grouped[pid].append({
        'powo_id': pid,
        'especie': acc['taxon_name'],
        'nombre_impreso': nm,
        'categoria_impresa': cat_imp,
        'categoria': cat,
        'inv_num': float(inv),
        'pages': pages,
        'frase_textual': frase,
        'lugar': ex.get('lugar', ''),
        'estados': ex.get('estados', ''),
        'ecosistema_impreso': ex.get('ecosistema', ''),
        'en_flora_json': 'si' if pid in flora_by_powo else 'no',
        'cita_a': ex.get('cita_a', ''),
        'src': 'table',
    })

for pg, nm, cat, cat_imp, frase, cita_a in PROSE_ONLY_CLEAN:
    acc = resolve_to_species(nm, '')
    pid = acc['powo_id']
    if pid not in grouped:
        order_pids.append(pid)
    grouped[pid].append({
        'powo_id': pid,
        'especie': acc['taxon_name'],
        'nombre_impreso': nm,
        'categoria_impresa': cat_imp,
        'categoria': cat,
        'inv_num': 0.0,
        'pages': [pg],
        'frase_textual': frase,
        'lugar': '',
        'estados': '',
        'ecosistema_impreso': '',
        'en_flora_json': 'si' if pid in flora_by_powo else 'no',
        'cita_a': cita_a,
        'src': 'prose',
    })

def join_uniq(vals, sep='; '):
    out = []
    for v in vals:
        for part in [x.strip() for x in v.split(';') if x.strip()]:
            if part not in out:
                out.append(part)
    return sep.join(out)

# Merge multiple entries mapping to the same WCVP species into 1 row per species
ga_rows = []
merged_log = []
for pid in order_pids:
    lst = grouped[pid]
    if len(lst) == 1:
        x = lst[0]
        pages_str = ', '.join(str(p) for p in sorted(set(x['pages'])))
        ga_rows.append({
            'powo_id': x['powo_id'],
            'especie': x['especie'],
            'nombre_impreso': x['nombre_impreso'],
            'categoria_impresa': x['categoria_impresa'],
            'categoria': x['categoria'],
            'pagina': pages_str,
            'frase_textual': x['frase_textual'],
            'lugar': x['lugar'],
            'estados': x['estados'],
            'ecosistema_impreso': x['ecosistema_impreso'],
            'en_flora_json': x['en_flora_json'],
            'cita_a': x['cita_a'],
        })
    else:
        # Sort by highest invasiveness first so primary frase/categoria comes from strongest entry
        lst_sorted = sorted(lst, key=lambda z: (-z['inv_num'], z['pages'][0]))
        top = lst_sorted[0]
        all_pages = sorted(set(p for z in lst for p in z['pages']))
        all_names = ' ; '.join(dict.fromkeys(z['nombre_impreso'] for z in lst))
        all_cat_imp = ' | '.join(dict.fromkeys(f"{z['nombre_impreso']}: {z['categoria_impresa']}" for z in lst))
        # Prefer prose/figure frase if any entry has one, else top's frase
        best_frase = top['frase_textual']
        for z in lst_sorted:
            if z['nombre_impreso'] in EXTRA_INFO:
                best_frase = z['frase_textual']
                break
        merged_log.append(f"  {pid} ({top['especie']}): {all_names}")
        ga_rows.append({
            'powo_id': pid,
            'especie': top['especie'],
            'nombre_impreso': all_names,
            'categoria_impresa': all_cat_imp,
            'categoria': top['categoria'],
            'pagina': ', '.join(str(p) for p in all_pages),
            'frase_textual': best_frase,
            'lugar': join_uniq([z['lugar'] for z in lst]),
            'estados': ' '.join(sorted(set(st for z in lst for st in z['estados'].split() if st))),
            'ecosistema_impreso': join_uniq([z['ecosistema_impreso'] for z in lst]),
            'en_flora_json': top['en_flora_json'],
            'cita_a': join_uniq([z['cita_a'] for z in lst]),
        })

# Write grande_allende_2021.csv
ga_fields = ['powo_id','especie','nombre_impreso','categoria_impresa','categoria','pagina','frase_textual','lugar','estados','ecosistema_impreso','en_flora_json','cita_a']
with open(os.path.join(OUT, 'grande_allende_2021.csv'), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=ga_fields)
    w.writeheader()
    w.writerows(ga_rows)

print(f"\nWrote grande_allende_2021.csv: {len(ga_rows)} unique species rows")
print("Merged duplicate WCVP species in Grande Allende (2021):")
for m in merged_log:
    print(m)
print("Grande Allende by categoria:", Counter(r['categoria'] for r in ga_rows))
print("Grande Allende by en_flora_json:", Counter(r['en_flora_json'] for r in ga_rows))

# ============================================================================
# 2. Build invasoras_venezuela.csv and candidatas_nuevas.csv
# ============================================================================
# Load invasoras_v2/invasoras.csv with exact adjustments:
# - Remove all duno_de_stefano_2007 except Pontederia crassipes (310928-2)
# - Fix 3 ellipsis phrases to contiguous verbatim substrings of their PDFs
# - Resolve lujan_2011 (Asystasia gangetica subsp. micrantha) to WCVP 45747-1 Asystasia intrusa (not in flora.json -> candidatas_nuevas.csv!)
v2_rows = list(csv.DictReader(open(os.path.join(BASE, 'data-curacion', 'propuestas_antigravity', 'invasoras_v2', 'invasoras.csv'), encoding='utf-8')))

COMBINED = []

# A) From grande_allende_2021.csv: only categoria in ('invasora', 'riesgo', 'naturalizada')
for r in ga_rows:
    if r['categoria'] not in ('invasora', 'riesgo', 'naturalizada'):
        continue
    COMBINED.append({
        'powo_id': r['powo_id'],
        'especie': r['especie'],
        'nombre_impreso': r['nombre_impreso'],
        'categoria': r['categoria'],
        'obra_id': 'grande_allende_2021',
        'pagina': r['pagina'],
        'frase_textual': r['frase_textual'],
        'lugar': r['lugar'],
        'estados': r['estados'],
        'ecosistema_impreso': r['ecosistema_impreso'],
        'cita_a': r['cita_a'],
    })

# B) From invasoras_v2/invasoras.csv
VERBATIM_FIXES = {
    ('finol_2019', '1213180-2'): (
        '153',
        'su alto grado de diseminación ha empezado a desplazar la vegetación autóctona de la localidad'
    ),
    ('vera_2022', '1213180-2'): (
        '276',
        'lo cual se relaciona con su capacidad invasora y de especies naturalizadas en la zona.'
    ),
    ('vera_2022', '395214-1'): (
        '276',
        'lo cual se relaciona con su capacidad invasora y de especies naturalizadas en la zona.'
    ),
    ('barrios_montilla_2026', '431764-1'): (
        '22',
        'Esta especie invasora se caracteriza por su alta resiliencia, tolerancia a variaciones en la salinidad, amplio rango batimétrico'
    ),
}

for r in v2_rows:
    oid = r['obra_id']
    pid = r['powo_id']
    esp = r['especie']
    if oid == 'duno_de_stefano_2007' and pid != '310928-2':
        continue
    # Fix lujan_2011 subsp. micrantha -> WCVP 45747-1 Asystasia intrusa
    if oid == 'lujan_2011' and 'micrantha' in r['nombre_impreso']:
        pid = '45747-1'
        esp = 'Asystasia intrusa'
    pag = r['pagina']
    frase = r['frase_textual']
    if (oid, pid) in VERBATIM_FIXES:
        pag, frase = VERBATIM_FIXES[(oid, pid)]
    assert len(frase.split()) < 25, f"Too long in v2: {oid} {esp}: {frase}"
    COMBINED.append({
        'powo_id': pid,
        'especie': esp,
        'nombre_impreso': r['nombre_impreso'],
        'categoria': r['categoria'],
        'obra_id': oid,
        'pagina': pag,
        'frase_textual': frase,
        'lugar': r['lugar'],
        'estados': r['estados'],
        'ecosistema_impreso': r['ecosistema_impreso'],
        'cita_a': '',
    })

# C) From data-curacion/auditoria_griis_venezuela.csv (invasora_griis == 'sí')
griis_rows = list(csv.DictReader(open(os.path.join(BASE, 'data-curacion', 'auditoria_griis_venezuela.csv'), encoding='utf-8-sig')))
for r in griis_rows:
    if (r.get('invasora_griis') or '').strip().lower() not in ('sí', 'si'):
        continue
    pid = (r.get('powo_id') or '').strip()
    esp = (r.get('nombre_flora') or '').strip()
    nm_imp = (r.get('nombre_griis') or '').strip()
    if not pid:
        # Resolve the 2 non-flora GRIIS species against WCVP
        acc = resolve_to_species(nm_imp, r.get('familia_griis', ''))
        pid = acc['powo_id']
        esp = acc['taxon_name']
    COMBINED.append({
        'powo_id': pid,
        'especie': esp,
        'nombre_impreso': nm_imp,
        'categoria': 'invasora',
        'obra_id': 'griis',
        'pagina': '',
        'frase_textual': '',
        'lugar': '',
        'estados': '',
        'ecosistema_impreso': '',
        'cita_a': '',
    })

# Split into invasoras_venezuela.csv (in flora.json OR 60441904-2 Kalanchoe x houghtonii) vs candidatas_nuevas.csv
ALLOWED_EXTRA = {'60441904-2'}
inv_ve = []
cand_new = []
seen_keys = set()
for r in COMBINED:
    key = (r['powo_id'], r['obra_id'])
    assert key not in seen_keys, f"Duplicate (powo_id, obra_id): {key}"
    seen_keys.add(key)
    if r['powo_id'] in flora_by_powo or r['powo_id'] in ALLOWED_EXTRA:
        inv_ve.append(r)
    else:
        cand_new.append(r)

# Sort cleanly by especie, obra_id
inv_ve.sort(key=lambda x: (x['especie'], x['obra_id']))
cand_new.sort(key=lambda x: (x['especie'], x['obra_id']))

inv_fields = ['powo_id','especie','nombre_impreso','categoria','obra_id','pagina','frase_textual','lugar','estados','ecosistema_impreso','cita_a']
with open(os.path.join(OUT, 'invasoras_venezuela.csv'), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=inv_fields)
    w.writeheader()
    w.writerows(inv_ve)

with open(os.path.join(OUT, 'candidatas_nuevas.csv'), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=inv_fields)
    w.writeheader()
    w.writerows(cand_new)

print(f"\nWrote invasoras_venezuela.csv: {len(inv_ve)} rows ({len(set(r['powo_id'] for r in inv_ve))} unique species)")
print("  By obra_id:", Counter(r['obra_id'] for r in inv_ve))
print("  By categoria:", Counter(r['categoria'] for r in inv_ve))
print(f"\nWrote candidatas_nuevas.csv: {len(cand_new)} rows ({len(set(r['powo_id'] for r in cand_new))} unique species)")
print("  By obra_id:", Counter(r['obra_id'] for r in cand_new))
print("  By categoria:", Counter(r['categoria'] for r in cand_new))

# Detect contradictions (same powo_id with >1 distinct categoria across works)
by_sp_cats = defaultdict(list)
for r in inv_ve + cand_new:
    by_sp_cats[r['powo_id']].append((r['especie'], r['obra_id'], r['categoria'], r['powo_id'] in flora_by_powo or r['powo_id'] in ALLOWED_EXTRA))
print("\n=== CONTRADICTIONS BETWEEN WORKS ===")
for pid, lst in sorted(by_sp_cats.items()):
    cats = set(x[2] for x in lst)
    if len(cats) > 1:
        print(f"  {pid} ({lst[0][0]}, en_final={lst[0][3]}): " + ", ".join(f"{x[1]}={x[2]}" for x in lst))

# ============================================================================
# 3. Build obras_invasoras.csv (ONLY works actually used!)
# ============================================================================
used_obras = set(r['obra_id'] for r in inv_ve + cand_new)
v2_obras = {r['obra_id']: r for r in csv.DictReader(open(os.path.join(BASE, 'data-curacion', 'propuestas_antigravity', 'invasoras_v2', 'obras.csv'), encoding='utf-8'))}

obras_out = []
for oid in sorted(used_obras):
    if oid == 'grande_allende_2021':
        obras_out.append({
            'obra_id': 'grande_allende_2021',
            'cita': 'Grande Allende, J. R. 2021. Invasive Alien Biota of Venezuela. Pp. 212-256. En: T. Pullaiah & M. R. Ielmini (eds.), Invasive Alien Species: Observations and Issues from Around the World, Vol. 4. John Wiley & Sons, Hoboken. https://doi.org/10.1002/9781119607045.ch44',
            'doi': '10.1002/9781119607045.ch44',
            'fuente_de_la_cita': 'Cabecera del PDF aportado por el autor (p. 212) + Crossref (DOI 10.1002/9781119607045.ch44)',
            'url_abierta': '',
        })
    elif oid == 'griis':
        obras_out.append({
            'obra_id': 'griis',
            'cita': 'Pagad, S. 2022. Global Register of Introduced and Invasive Species – Venezuela. Versión 1.2. Invasive Species Specialist Group (ISSG). https://cloud.gbif.org/griis/resource?r=griis-venezuela&v=1.2 (consultado: 2026-12-08).',
            'doi': '',
            'fuente_de_la_cita': 'docs/data/flora.json (meta.griis) y docs/explorador/js/config.js (REFS.griis)',
            'url_abierta': 'https://cloud.gbif.org/griis/resource?r=griis-venezuela&v=1.2',
        })
    else:
        src = v2_obras[oid]
        obras_out.append({
            'obra_id': oid,
            'cita': src['cita'],
            'doi': src['doi'],
            'fuente_de_la_cita': src['fuente_de_la_cita'],
            'url_abierta': src['url_abierta'],
        })

with open(os.path.join(OUT, 'obras_invasoras.csv'), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['obra_id','cita','doi','fuente_de_la_cita','url_abierta'])
    w.writeheader()
    w.writerows(obras_out)

print(f"\nWrote obras_invasoras.csv: {len(obras_out)} works (all used): {[o['obra_id'] for o in obras_out]}")
