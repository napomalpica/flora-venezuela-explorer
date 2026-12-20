#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validar.py — Control de calidad de solo lectura para listo_para_integrar/ (Tarea 10).
Comprueba:
  1. Cada powo_id existe en la WCVP local y corresponde exactamente al nombre aceptado.
  2. Todas las siglas de estados pertenecen al conjunto válido del portal (nunca VA).
  3. Cero filas repetidas y claves 100 % coincidentes con los archivos del portal.
  4. Toda frase_textual tiene < 25 palabras y aparece literalmente en su PDF (o texto extraído de Grande Allende 2021 si el PDF aún no se copió a data-fuentes/).
  5. Toda obra_id existe en obras_invasoras.csv (sin obras sin usar) y toda cita cumple scripts/citas.py.
  6. Reglas específicas de conflictos_decisiones.csv y protologos_nuevos.csv.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent

VALID_STATES = {
    'AM','AN','AP','AR','BA','BO','CA','CO','DA','DE','DF','FA',
    'GU','LA','ME','MI','MO','NE','PO','SU','TA','TR','YA','ZU',
}
ALLOWED_EXTRA_INV = {'60441904-2'}  # Kalanchoe × houghtonii

errors: list[str] = []
warnings: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def warn(msg: str) -> None:
    warnings.append(msg)


def norm_pdf_text(s: str) -> str:
    s = s.replace('\xad', '')
    s = s.replace('ﬁ', 'fi').replace('ﬂ', 'fl')
    s = s.replace('“', '"').replace('”', '"').replace('’', "'").replace('‘', "'")
    s = s.replace('–', '-').replace('—', '-')
    s = re.sub(r'-\s+', '', s)  # join line-break hyphens
    s = re.sub(r'\s+', ' ', s).strip().lower()
    return s


def norm_quote(s: str) -> str:
    s = s.replace('\xad', '')
    s = s.replace('“', '"').replace('”', '"').replace('’', "'").replace('‘', "'")
    s = s.replace('–', '-').replace('—', '-')
    s = re.sub(r'-\s+', '', s)
    s = re.sub(r'\s+', ' ', s).strip().lower()
    return s


def check_states(val: str, ctx: str, allow_q: bool = False) -> None:
    if not val.strip():
        return
    for tok in val.strip().split():
        base = tok[:-1] if (allow_q and tok.endswith('?')) else tok
        if base == 'VA':
            err(f"[ESTADOS] {ctx}: sigla prohibida 'VA'")
        elif base not in VALID_STATES:
            err(f"[ESTADOS] {ctx}: sigla inválida '{tok}'")


def main() -> int:
    print(f"Validando entregables en {HERE} (solo lectura)...")

    # ------------------------------------------------------------------
    # 0. Cargar WCVP local y flora.json
    # ------------------------------------------------------------------
    wcvp_zip = ROOT / 'data-wcvp' / 'wcvp (3).zip'
    wcvp_by_powo: dict[str, tuple[str, str, str]] = {}
    with zipfile.ZipFile(wcvp_zip) as zf:
        with zf.open('wcvp_names.csv') as f:
            for r in csv.DictReader((l.decode('utf-8') for l in f), delimiter='|'):
                pid = r['powo_id']
                if pid:
                    # Prefer Accepted / Artificial Hybrid if duplicate powo_id
                    prev = wcvp_by_powo.get(pid)
                    if not prev or r['taxon_status'] in ('Accepted', 'Artificial Hybrid'):
                        wcvp_by_powo[pid] = (r['taxon_name'], r['taxon_status'], r['taxon_rank'])

    fl = json.loads((ROOT / 'docs' / 'data' / 'flora.json').read_text(encoding='utf-8'))
    flora_by_powo = {sp[19]: sp[3] for sp in fl['species'] if sp[19]}
    print(f"  Cargados {len(wcvp_by_powo)} powo_id de WCVP y {len(flora_by_powo)} de flora.json.")

    # Cargar tablas de listo_para_integrar/
    ga_rows = list(csv.DictReader((HERE / 'grande_allende_2021.csv').open(encoding='utf-8')))
    inv_rows = list(csv.DictReader((HERE / 'invasoras_venezuela.csv').open(encoding='utf-8')))
    cand_rows = list(csv.DictReader((HERE / 'candidatas_nuevas.csv').open(encoding='utf-8')))
    obras_rows = list(csv.DictReader((HERE / 'obras_invasoras.csv').open(encoding='utf-8')))
    conf_rows = list(csv.DictReader((HERE / 'conflictos_decisiones.csv').open(encoding='utf-8')))
    prot_rows = list(csv.DictReader((HERE / 'protologos_nuevos.csv').open(encoding='utf-8')))

    # ------------------------------------------------------------------
    # 1. Validar powo_id ↔ especie, estados y duplicados
    # ------------------------------------------------------------------
    def check_powo(pid: str, name: str, ctx: str) -> None:
        if pid not in wcvp_by_powo:
            err(f"[WCVP] {ctx}: powo_id '{pid}' no existe en WCVP")
            return
        w_name, w_status, w_rank = wcvp_by_powo[pid]
        if w_name != name:
            err(f"[WCVP] {ctx}: nombre '{name}' != WCVP '{w_name}' para {pid}")
        if w_status not in ('Accepted', 'Artificial Hybrid'):
            err(f"[WCVP] {ctx}: estatus WCVP no aceptado '{w_status}' para {pid}")
        if pid in flora_by_powo and flora_by_powo[pid] != name:
            err(f"[FLORA] {ctx}: nombre '{name}' != flora.json '{flora_by_powo[pid]}' para {pid}")

    # grande_allende_2021.csv
    seen_ga = set()
    for i, r in enumerate(ga_rows, 2):
        ctx = f"grande_allende_2021.csv:{i} ({r['especie']})"
        if r['powo_id'] in seen_ga:
            err(f"[DUP] {ctx}: powo_id repetido '{r['powo_id']}'")
        seen_ga.add(r['powo_id'])
        check_powo(r['powo_id'], r['especie'], ctx)
        check_states(r['estados'], ctx)
        exp_fl = 'si' if r['powo_id'] in flora_by_powo else 'no'
        if r['en_flora_json'] != exp_fl:
            err(f"[FLORA] {ctx}: en_flora_json='{r['en_flora_json']}', esperado '{exp_fl}'")
        if r['categoria'] not in {'invasora', 'riesgo', 'naturalizada', 'exotica', 'cultivada'}:
            err(f"[CAT] {ctx}: categoría inválida '{r['categoria']}'")

    # obras_invasoras.csv
    obras_ids = set()
    for i, r in enumerate(obras_rows, 2):
        oid = r['obra_id']
        if oid in obras_ids:
            err(f"[DUP] obras_invasoras.csv:{i}: obra_id repetido '{oid}'")
        obras_ids.add(oid)

    # invasoras_venezuela.csv & candidatas_nuevas.csv
    used_obras = set()
    inv_pids = set()
    cand_pids = set()
    for fname, rows, is_final in [
        ('invasoras_venezuela.csv', inv_rows, True),
        ('candidatas_nuevas.csv', cand_rows, False),
    ]:
        seen_pair = set()
        for i, r in enumerate(rows, 2):
            ctx = f"{fname}:{i} ({r['especie']}, {r['obra_id']})"
            pair = (r['powo_id'], r['obra_id'])
            if pair in seen_pair:
                err(f"[DUP] {ctx}: par (powo_id, obra_id) repetido")
            seen_pair.add(pair)
            check_powo(r['powo_id'], r['especie'], ctx)
            check_states(r['estados'], ctx)
            if r['obra_id'] not in obras_ids:
                err(f"[OBRA] {ctx}: obra_id '{r['obra_id']}' no está en obras_invasoras.csv")
            used_obras.add(r['obra_id'])
            if r['categoria'] not in {'invasora', 'riesgo', 'naturalizada'}:
                err(f"[CAT] {ctx}: categoría inválida '{r['categoria']}'")
            if r['obra_id'] == 'duno_de_stefano_2007' and r['powo_id'] != '310928-2':
                err(f"[REGLA] {ctx}: duno_de_stefano_2007 solo debe conservar Pontederia crassipes")
            if r['obra_id'] == 'griis' and r['frase_textual'].strip():
                err(f"[REGLA] {ctx}: griis debe ir sin frase_textual")
            in_allowed = (r['powo_id'] in flora_by_powo) or (r['powo_id'] in ALLOWED_EXTRA_INV)
            if is_final:
                inv_pids.add(r['powo_id'])
                if not in_allowed:
                    err(f"[FLORA] {ctx}: especie no está en flora.json ni es Kalanchoe × houghtonii")
            else:
                cand_pids.add(r['powo_id'])
                if in_allowed:
                    err(f"[FLORA] {ctx}: especie debería estar en invasoras_venezuela.csv")

    if inv_pids & cand_pids:
        err(f"[SPLIT] Especies presentes a la vez en invasoras_venezuela.csv y candidatas_nuevas.csv: {inv_pids & cand_pids}")
    unused_obras = obras_ids - used_obras
    if unused_obras:
        err(f"[OBRA] obras_invasoras.csv contiene obras sin usar: {unused_obras}")

    # ------------------------------------------------------------------
    # 2. Validar toda frase_textual (< 25 palabras y presente en su PDF)
    # ------------------------------------------------------------------
    import pymupdf

    pdf_dir_v2 = ROOT / 'data-curacion' / 'propuestas_antigravity' / 'invasoras_v2' / 'pdfs_abiertos'
    pdf_map: dict[str, Path] = {
        'meier_2006': pdf_dir_v2 / 'Meier_2006_Persicaria_Avila.pdf',
        'delascio_nozawa_2010': pdf_dir_v2 / 'DelascioChitty_2010_Poa_annua_Polypogon_elongatus.pdf',
        'grande_nozawa_2010': ROOT / 'data-fuentes' / 'regionales' / 'pdfs_flora_venezuela' / 'OA_2010_Notas sobre la naturalización de Scaevola taccada (Gaertn.) Roxb. (Goodeniaceae) en l.pdf',
        'nozawa_grande_2010': ROOT / 'data-fuentes' / 'regionales' / 'pdfs_flora_venezuela' / 'OA_2010_First Report of eragrostis paniciformis (A. Braun) Steud. (Poaceae chloridoideae) in .pdf',
        'lujan_2011': pdf_dir_v2 / 'Lujan_2011_Asystasia_gangetica_Venezuela.pdf',
        'rodriguez_guia_2018': pdf_dir_v2 / 'RodriguezGuia_2018_Halophila_stipulacea_Yapascua.pdf',
        'finol_2019': pdf_dir_v2 / 'Finol_2019_Azadirachta_indica_LUZ.pdf',
        'herrando_moraira_2020': pdf_dir_v2 / 'HerrandoMoraira_2020_Kalanchoe_houghtonii.pdf',
        'figueroa_brante_2020': pdf_dir_v2 / 'Gayana_2020_bioinvasiones_marinas_Venezuela.pdf',
        'bello_pulido_2022': pdf_dir_v2 / 'BelloPulido_2022_Crotalaria_lanceolata_Sucre.pdf',
        'vera_2022': ROOT / 'data-fuentes' / 'biblioteca_referencia' / 'literatura_cientifica_ve' / 'Vera_2022_Comunidades_vegetales_bajo_sombreado_Prosopis_juliflora_Sw.pdf',
        'barrios_montilla_2026': pdf_dir_v2 / 'BarriosMontilla_2026_Halophila_stipulacea_Cata.pdf',
        'rodriguez_guia_2026': pdf_dir_v2 / 'Macrofauna_Yapascua_Halophila_2026.pdf',
        'duno_de_stefano_2007': ROOT / 'data-fuentes' / 'regionales' / 'pdfs' / 'Flora_Llanos_VE_08_8catllanos_parte_02_catalogo_sis_liliopsida.pdf',
    }
    ga_pdf = ROOT / 'data-fuentes' / 'biblioteca_referencia' / 'literatura_cientifica_ve' / 'Grande_Allende_2021_Invasive_Alien_Biota_Venezuela.pdf'
    ga_txt = HERE / 'grande_allende_2021_fuente.txt'

    pdf_texts: dict[str, str] = {}
    for oid, pth in pdf_map.items():
        if not pth.exists():
            err(f"[PDF] Falta PDF para {oid}: {pth}")
            continue
        doc = pymupdf.open(str(pth))
        pdf_texts[oid] = norm_pdf_text(' '.join(pg.get_text() for pg in doc))

    if ga_pdf.exists():
        doc = pymupdf.open(str(ga_pdf))
        pdf_texts['grande_allende_2021'] = norm_pdf_text(' '.join(pg.get_text() for pg in doc))
        ga_source_mode = f"PDF en disco ({ga_pdf.name})"
    elif ga_txt.exists():
        pdf_texts['grande_allende_2021'] = norm_pdf_text(ga_txt.read_text(encoding='utf-8'))
        ga_source_mode = f"texto extraído del PDF subido ({ga_txt.name})"
    else:
        err("[PDF] Falta PDF o texto extraído de grande_allende_2021")
        ga_source_mode = "AUSENTE"

    phrases_checked = 0
    for fname, rows, fixed_oid in [
        ('grande_allende_2021.csv', ga_rows, 'grande_allende_2021'),
        ('invasoras_venezuela.csv', inv_rows, None),
        ('candidatas_nuevas.csv', cand_rows, None),
    ]:
        for i, r in enumerate(rows, 2):
            oid = fixed_oid or r['obra_id']
            frase = (r.get('frase_textual') or '').strip()
            if oid == 'griis':
                continue
            ctx = f"{fname}:{i} ({r['especie']}, {oid})"
            if not frase:
                err(f"[FRASE] {ctx}: frase_textual vacía")
                continue
            wc = len(frase.split())
            if wc >= 25:
                err(f"[FRASE] {ctx}: {wc} palabras (>= 25)")
            txt = pdf_texts.get(oid, '')
            if norm_quote(frase) not in txt:
                err(f"[PDF_MATCH] {ctx}: frase no encontrada literalmente en {oid}: «{frase}»")
            phrases_checked += 1

    # ------------------------------------------------------------------
    # 3. Validar conflictos_decisiones.csv
    # ------------------------------------------------------------------
    with (ROOT / 'data-curacion' / 'conflictos_estado_gbif.csv').open(encoding='utf-8') as f:
        pending_gbif = {
            (r['lat'], r['lon'], r['institucion'], r['estado_declarado'])
            for r in csv.DictReader(l for l in f if not l.startswith('#'))
            if r['decision_aplicada'] == 'pendiente'
        }
    excluded_req = {
        ('3.0167', '-65.6167', 'MEL', 'ZU'),
        ('8.6667', '-67.1167', 'NY', 'AN'),
        ('8.8833', '-67.5', 'MO', 'AP'),
    }
    seen_conf = set()
    brownea_ok = False
    for i, r in enumerate(conf_rows, 2):
        key = (r['lat'], r['lon'], r['institucion'], r['estado_declarado'])
        ctx = f"conflictos_decisiones.csv:{i} ({key})"
        if key in seen_conf:
            err(f"[DUP] {ctx}: clave repetida")
        seen_conf.add(key)
        if key not in pending_gbif:
            err(f"[CONF] {ctx}: clave no coincide con un grupo pendiente de conflictos_estado_gbif.csv")
        if key in excluded_req:
            err(f"[CONF] {ctx}: debe quedar pendiente y NO incluirse")
        dec = r['decision']
        if dec.startswith('estado:'):
            check_states(dec.split(':', 1)[1], ctx)
        elif dec not in {'coordenada', 'estado_declarado', 'excluir'}:
            err(f"[CONF] {ctx}: decisión inválida '{dec}'")
        if key == ('10.0667', '-66.1333', 'MO', 'DF'):
            brownea_ok = (dec == 'estado_declarado')
            if not brownea_ok:
                err(f"[CONF] {ctx}: Brownea grandiceps debe ser estado_declarado, no '{dec}'")
        if not r['nota_revision'].strip():
            err(f"[CONF] {ctx}: nota_revision vacía")
    if not brownea_ok:
        err("[CONF] Falta la fila de Brownea grandiceps (10.0667,-66.1333,MO,DF)")

    # ------------------------------------------------------------------
    # 4. Validar protologos_nuevos.csv
    # ------------------------------------------------------------------
    with (ROOT / 'data-curacion' / 'protologos_ubicacion.csv').open(encoding='utf-8-sig') as f:
        prot_expected_cols = next(csv.reader(f))
    with (HERE / 'protologos_nuevos.csv').open(encoding='utf-8') as f:
        prot_actual_cols = next(csv.reader(f))
    if prot_actual_cols != prot_expected_cols:
        err(f"[PROT] Columnas difieren de protologos_ubicacion.csv: {prot_actual_cols}")
    seen_prot = set()
    for i, r in enumerate(prot_rows, 2):
        ctx = f"protologos_nuevos.csv:{i} ({r['nombre_aceptado']})"
        if r['powo_id'] in seen_prot:
            err(f"[DUP] {ctx}: powo_id repetido")
        seen_prot.add(r['powo_id'])
        check_powo(r['powo_id'], r['nombre_aceptado'], ctx)
        check_states(r['estados'], ctx, allow_q=True)
        if 'nivel 2' in r['nota'].lower():
            err(f"[PROT] {ctx}: nota menciona 'nivel 2'")

    # ------------------------------------------------------------------
    # 5. Validar estilo de citas con scripts/citas.py
    # ------------------------------------------------------------------
    sys.path.insert(0, str(ROOT / 'scripts'))
    import citas  # type: ignore

    citas_avisos = 0
    for r in obras_rows:
        av = citas.revisar(r['cita'])
        if av:
            citas_avisos += len(av)
            warn(f"[CITA] obras_invasoras {r['obra_id']}: {av}")
    for r in prot_rows:
        av = citas.revisar(r['cita'])
        if av:
            citas_avisos += len(av)
            warn(f"[CITA] protologos_nuevos {r['nombre_aceptado']}: {av}")

    # ------------------------------------------------------------------
    # Resumen
    # ------------------------------------------------------------------
    print("\n=== RESULTADO DE VALIDACIÓN ===")
    print(f"  grande_allende_2021.csv : {len(ga_rows)} especies")
    print(f"  invasoras_venezuela.csv : {len(inv_rows)} filas ({len(inv_pids)} especies)")
    print(f"  candidatas_nuevas.csv   : {len(cand_rows)} filas ({len(cand_pids)} especies)")
    print(f"  obras_invasoras.csv     : {len(obras_rows)} obras (100% usadas)")
    print(f"  conflictos_decisiones   : {len(conf_rows)} decisiones")
    print(f"  protologos_nuevos.csv   : {len(prot_rows)} filas")
    print(f"  Frases verificadas PDF  : {phrases_checked} (Grande Allende vía {ga_source_mode})")
    print(f"  Avisos scripts/citas.py : {citas_avisos}")
    print(f"  ERRORES                 : {len(errors)}")
    if warnings:
        print("\nAvisos:")
        for w in warnings:
            print("  WARN:", w)
    if errors:
        print("\nErrores:")
        for e in errors[:40]:
            print("  ERR:", e)
        return 1
    print("\nVALIDACIÓN OK (0 errores).")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
