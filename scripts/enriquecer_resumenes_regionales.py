# -*- coding: utf-8 -*-
"""
Re-audita los 55 catálogos/obras regionales con emparejamiento estricto por
apellido de primer autor + palabras clave del título/topónimo, y detecta
posibles incoherencias geográficas entre el resumen extraído y los estados de la obra.
"""

import json
import re
import sys
import unicodedata
from pathlib import Path
import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from indexar_pdfs_regionales import obra_files, REG  # única definición de los PDF de cada obra

ROOT = Path(__file__).resolve().parent.parent
REG_INDEX = ROOT / "data-fuentes" / "regionales" / "compilado" / "regionales_index.json"
PDF_DIRS = [
    ROOT / "data-fuentes" / "regionales" / "pdfs",
    ROOT / "data-fuentes" / "regionales" / "pdfs_flora_venezuela",
]

STOPWORDS = {
    "de", "del", "la", "las", "el", "los", "en", "y", "e", "o", "a", "un", "una",
    "para", "por", "con", "su", "sus", "estado", "venezuela", "venezolana", "flora",
    "vegetacion", "composicion", "floristica", "estructura", "estudio", "catalogo",
    "inventario", "revision", "taxonomica", "genero", "especies", "bosque", "bosques",
    "the", "of", "in", "and", "from", "on", "to", "for", "new", "notes", "family",
    "asociadas", "asociados", "al", "del", "las", "los", "plantas", "vasculares", "anotado", "ilustrado",
}

STATE_KEYWORDS = {
    "AM": ["amazonas", "puerto ayacucho", "sipapo", "cuao"],
    "AN": ["anzoategui"],
    "AP": ["apure"],
    "AR": ["aragua", "henri pittier", "la trilla"],
    "BA": ["barinas", "caparo"],
    "BO": ["bolivar", "guayana", "cucurital", "canaima", "puerto ordaz", "cerro quemado", "imataca", "caura", "orinoco"],
    "CA": ["carabobo"],
    "CO": ["cojedes"],
    "DA": ["delta amacuro", "delta del orinoco"],
    "DF": ["distrito federal", "caracas"],
    "FA": ["falcon", "paraguana"],
    "GU": ["guarico"],
    "LA": ["lara", "baragua"],
    "ME": ["merida", "chama", "guaramacal", "paramo", "paramos", "ejido", "lagunillas"],
    "MI": ["miranda"],
    "MO": ["monagas", "rio aragua"],
    "NE": ["nueva esparta", "margarita", "copey"],
    "PO": ["portuguesa"],
    "SU": ["sucre", "paria", "araya"],
    "TA": ["tachira"],
    "TR": ["trujillo", "guaramacal"],
    "VA": ["vargas", "la guaira"],
    "YA": ["yaracuy", "aroa", "yaracuy"],
    "ZU": ["zulia", "maracaibo", "palmita", "perija"],
}


def norm(txt: str) -> str:
    s = unicodedata.normalize("NFD", str(txt or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^a-zA-Z0-9\s]", " ", s).lower()
    return re.sub(r"\s+", " ", s).strip()


def title_tokens(txt: str) -> set:
    return {w for w in norm(txt).split() if len(w) >= 4 and w not in STOPWORDS}


def first_author_surname(autores: str) -> str:
    if not autores:
        return ""
    first = re.split(r"[,&;]", str(autores))[0].strip()
    words = [w for w in norm(first).split() if len(w) >= 3]
    if "," in str(autores):
        return words[0] if words else ""
    return words[-1] if words else ""


def clean_sentence_cut(text: str, max_len: int = 480) -> str:
    txt = re.sub(r"-\s+", "", text)
    txt = re.sub(r"\s+", " ", txt).strip()
    if len(txt) <= max_len:
        return txt
    cut = txt[:max_len]
    last_dot = max(cut.rfind(". "), cut.rfind(".\n"))
    if last_dot > 180:
        return cut[: last_dot + 1].strip()
    return cut.rsplit(" ", 1)[0].strip() + "…"


def read_pdf_head(pdf_path: Path, max_pages: int = 3) -> tuple[str, str]:
    try:
        doc = pymupdf.open(pdf_path)
        p0 = doc[0].get_text("text") if len(doc) > 0 else ""
        pages = [doc[i].get_text("text") for i in range(min(max_pages, len(doc)))]
        doc.close()
        return p0, "\n".join(pages)
    except Exception:
        return "", ""


def extract_abstract(full_text: str) -> str:
    full = re.sub(r"-\s*\n\s*", "", full_text)
    flat = re.sub(r"\s+", " ", full)
    m = re.search(
        r"\bRESUMEN\b[:\s\-]*([\s\S]{80,1800}?)(?=\b(?:PALABRAS\s+CLAVE|KEY\s*WORDS|ABSTRACT|SUMMARY|INTRODUCCI[OÓ]N)\b)",
        flat,
        re.IGNORECASE,
    )
    if not m:
        m = re.search(
            r"\bABSTRACT\b[:\s\-]*([\s\S]{80,1800}?)(?=\b(?:KEY\s*WORDS|PALABRAS\s+CLAVE|INTRODUCTION|INTRODUCCI[OÓ]N|METHODS|MATERIAL)\b)",
            flat,
            re.IGNORECASE,
        )
    if m:
        cand = m.group(1).strip(" :-–—")
        if len(cand) >= 80:
            return clean_sentence_cut(cand, 480)
    return ""


def build_factual_fallback(obra: dict) -> str:
    area = obra.get("area_geografica") or ", ".join(obra.get("estados") or []) or "Venezuela"
    cat = obra.get("categoria") or "Obra florística regional"
    n_spp = obra.get("n_especies") or obra.get("total_especies") or obra.get("especies_powo") or 0
    a_min, a_max = obra.get("alt_min"), obra.get("alt_max")
    alt_str = ""
    if a_min not in (None, "") and a_max not in (None, ""):
        alt_str = f", abarcando un gradiente altitudinal de {a_min}–{a_max} m s.n.m."
    spp_str = (
        f" Incluye {int(n_spp):,} especies vasculares con nombres estandarizados bajo WCVP/POWO (Govaerts 2026)."
        if n_spp
        else ""
    )
    return f"{cat} correspondiente a {area}{alt_str}.{spp_str}".replace("..", ".")


def check_geo_mismatch(obra: dict, resumen: str) -> list[str]:
    estados = set(obra.get("estados") or [])
    if not estados or len(estados) >= 6:
        return []
    r_norm = " " + norm(resumen) + " "
    foreign_hits = []
    for sig, kws in STATE_KEYWORDS.items():
        if sig in estados:
            continue
        if any(f" {kw} " in r_norm for kw in kws):
            foreign_hits.append(sig)
    return foreign_hits


def main():
    if not REG_INDEX.exists():
        raise FileNotFoundError(f"No se encontró {REG_INDEX}")

    pdf_files = []
    for d in PDF_DIRS:
        if d.exists():
            pdf_files.extend(sorted(d.rglob("*.pdf")))

    # PDF declarado por la obra (catalogo_obras.csv → archivo_pdf, obras_complemento.csv →
    # archivos_pdf): manda sobre el emparejamiento por título. Una obra con PDF declarado
    # nunca recibe el resumen de otro archivo, y ese archivo no se ofrece a otras obras.
    declarados = {}
    for oid, info in obra_files().items():
        rutas = [(REG / rel).resolve() for rel in info["files"]]
        rutas = [r for r in rutas if r.exists()]
        if rutas:
            declarados[oid] = rutas[0]
    reservados = set(declarados.values())

    pdf_cache = []
    for p in pdf_files:
        if p.resolve() in reservados:
            continue
        p0, full = read_pdf_head(p, max_pages=3)
        p0_norm = norm(p0)
        name_norm = norm(p.stem)
        pdf_cache.append({
            "path": p,
            "name_norm": name_norm,
            "p0_norm": p0_norm,
            "all_tokens": title_tokens(p0) | title_tokens(p.stem),
            "full": full,
        })

    raw = json.loads(REG_INDEX.read_text(encoding="utf-8"))
    obras = raw if isinstance(raw, list) else (raw.get("obras") or raw.get("catalogos") or [])

    used_pdfs = set()
    verified_pdf = 0
    fallback_meta = 0
    fixed_previous = 0
    warnings = []

    print("\n=== RE-AUDITORÍA ESTRICTA DE BIBLIOGRAFÍA REGIONAL ===")
    for o in obras:
        oid = o.get("id_obra", "")
        tit = o.get("titulo", "")
        aut = o.get("autores", "")
        anio = str(o.get("anio") or "")
        prev_res = o.get("resumen_obra", "")

        t_toks = title_tokens(tit + " " + str(o.get("cita_completa") or ""))
        surname = first_author_surname(aut)
        inst_or_journal = bool(
            re.search(
                r"\b(boletin|revista|acta|universidad|instituto|centro de investigaciones|luz|ucv|ula|fundacion|anales|biollania)\b",
                norm(aut),
            )
        )

        best = None
        best_score = 0
        if oid in declarados:
            ruta = declarados[oid]
            p0, full = read_pdf_head(ruta, max_pages=3)
            best = {"path": ruta, "full": full}

        for item in ([] if oid in declarados else pdf_cache):
            if item["path"] in used_pdfs:
                continue

            author_ok = (not inst_or_journal) and bool(surname) and (
                surname in item["p0_norm"][:900] or surname in item["name_norm"]
            )
            overlap = len(t_toks & item["all_tokens"])
            min_needed = 3 if inst_or_journal else (1 if len(t_toks) <= 2 else 2)

            if author_ok and overlap >= min_needed:
                score = overlap * 4 + (3 if anio and (anio in item["p0_norm"] or anio in item["name_norm"]) else 0)
            elif inst_or_journal and overlap >= 3:
                score = overlap * 3 + (2 if anio and (anio in item["p0_norm"] or anio in item["name_norm"]) else 0)
            else:
                continue

            if score > best_score:
                best_score = score
                best = item

        new_res = ""
        new_orig = "metadatos"
        pdf_matched_name = ""

        if best:
            abs_txt = extract_abstract(best["full"])
            if abs_txt:
                new_res = abs_txt
                new_orig = "pdf_verificado"
                used_pdfs.add(best["path"])
                pdf_matched_name = best["path"].name
                verified_pdf += 1

        if not new_res:
            new_res = build_factual_fallback(o)
            new_orig = "metadatos"
            fallback_meta += 1

        if prev_res and prev_res != new_res:
            fixed_previous += 1
            tag = "CORREGIDO"
        else:
            tag = "OK"

        o["resumen_obra"] = new_res
        o["resumen_origen"] = new_orig

        geo_bad = check_geo_mismatch(o, new_res) if new_orig == "pdf_verificado" else []
        if geo_bad:
            warnings.append((oid, o.get("estados"), geo_bad, pdf_matched_name))

        if pdf_matched_name:
            o["pdf_verificado"] = pdf_matched_name
            warn_str = f"  [ALERTA GEO: estados {o.get('estados')} vs texto {geo_bad}]" if geo_bad else ""
            print(f"  [{tag:9s} | PDF]  {oid:42s} <- {pdf_matched_name}{warn_str}")
        else:
            o.pop("pdf_verificado", None)
            print(f"  [{tag:9s} | META] {oid:42s} (sin PDF verificado con resumen)")

    REG_INDEX.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== RESUMEN FINAL ===")
    print(f"  Obras revisadas:         {len(obras)}")
    print(f"  Con PDF 100% verificado: {verified_pdf}")
    print(f"  Con ficha de metadatos:  {fallback_meta}")
    print(f"  Resúmenes corregidos:    {fixed_previous}")
    print(f"  Alertas geográficas:     {len(warnings)}")


if __name__ == "__main__":
    main()
