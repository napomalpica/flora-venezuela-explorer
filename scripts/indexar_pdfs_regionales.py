# -*- coding: utf-8 -*-
"""
indexar_pdfs_regionales.py
==========================
Localiza, para cada obra regional, en qué página(s) del PDF aparece cada especie
tal como la obra la cita (campo `nombre_obra` de fichas_detalle.json → regionales).

No extrae ni republica texto de los PDF: solo guarda referencias de página
(trazabilidad bibliográfica). Las páginas son las del archivo PDF (1 = primera
página del archivo), que pueden no coincidir con la paginación impresa.

Entradas
  data-fuentes/regionales/catalogo_obras.csv     (archivo_pdf, pag_inicio, pag_fin)
  data-curacion/obras_complemento.csv            (archivos_pdf adicionales o corregidos)
  docs/data/fichas_detalle.json                  (nombres citados por obra)
Salida
  docs/explorador/data/pdf_citas.json

Uso:  python scripts/indexar_pdfs_regionales.py      (requiere: pip install pymupdf)
"""
from __future__ import annotations

import csv
import json
import re
import time
import unicodedata
from collections import defaultdict
from pathlib import Path
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flora_hash import sellar  # noqa: E402  (sello de coherencia de ids)

try:
    import pymupdf as fitz
except ImportError:  # versiones antiguas
    import fitz  # type: ignore

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / "data-fuentes" / "regionales"
OUT = ROOT / "docs" / "explorador" / "data"
OUT.mkdir(parents=True, exist_ok=True)
MAX_PAGES_PER_SPECIES = 6


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("­", "")
    s = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", s)   # palabras cortadas por guion al final de línea
    s = re.sub(r"\s+", " ", s)
    return s.lower()


def read_csv(p: Path):
    if not p.exists():
        return []
    with p.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def to_int(v):
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return None


def obra_files():
    """id_obra -> {"files": [ruta relativa a data-fuentes/regionales], "p0", "p1"}"""
    out = {}
    for r in read_csv(REG / "catalogo_obras.csv"):
        if r.get("archivo_pdf"):
            # archivo_pdf es el nombre (en pdfs/, pdfs_flora_venezuela/ o la biblioteca) o una ruta ya relativa
            # a data-fuentes/regionales/ («../biblioteca_referencia/literatura_cientifica_ve/…»)
            if "/" in r["archivo_pdf"] and (REG / r["archivo_pdf"]).exists():
                rel = r["archivo_pdf"]
            else:
                carpeta = next((c for c in ("pdfs", "pdfs_flora_venezuela", "../biblioteca_referencia/literatura_cientifica_ve") if (REG / c / r["archivo_pdf"]).exists()), "pdfs")
                rel = carpeta + "/" + r["archivo_pdf"]
            out[r["id_obra"]] = {"files": [rel], "p0": to_int(r.get("pag_inicio")), "p1": to_int(r.get("pag_fin"))}
    for r in read_csv(ROOT / "data-curacion" / "obras_complemento.csv"):
        if r.get("archivos_pdf"):
            out[r["id_obra"]] = {"files": [x.strip() for x in r["archivos_pdf"].split("|") if x.strip()],
                                 "p0": to_int(r.get("pag_inicio")), "p1": to_int(r.get("pag_fin"))}
    return out


def exigir_pdfs():
    """Se detiene si falta en esta copia el PDF declarado de alguna obra: sin él, sus especies perderían la
    página en la ficha y sus grafías quedarían sin unir, sin que nada lo avisara (2026-12-30)."""
    faltan = [f"{obra}: {rel}" for obra, info in sorted(obra_files().items()) for rel in info["files"]
              if not (REG / rel).exists()]
    if faltan:
        raise SystemExit("[ERROR] Faltan PDF declarados en catalogo_obras.csv u obras_complemento.csv:\n  " + "\n  ".join(faltan))


def main():
    t0 = time.time()
    fichas = json.loads((ROOT / "docs" / "data" / "fichas_detalle.json").read_text(encoding="utf-8"))
    cited = defaultdict(lambda: defaultdict(set))        # obra -> sp -> {nombres citados}
    for sid, d in fichas["species"].items():
        for r in d.get("regionales", []) or []:
            for n in re.split(r"\s*;\s*", r.get("nombre_obra") or ""):
                n = n.strip()
                if len(n.split()) >= 2:
                    cited[r["id"]][int(sid)].add(n)

    exigir_pdfs()
    files_by_obra = obra_files()
    archivos, sp_out, resumen = [], defaultdict(list), {}
    for obra, info in sorted(files_by_obra.items()):
        if obra not in cited:
            continue
        pages = []                                          # [(file_idx, page_no, texto_normalizado)]
        ok_files = []
        for rel in info["files"]:
            p = REG / rel
            fi = len(archivos)
            # Solo la obra: el nombre y la ruta de los PDF del autor no se publican (decisión del autor,
            # 2026-12-12: la web cita las obras, nunca da acceso a sus archivos)
            archivos.append({"obra": obra})
            ok_files.append(fi)
            doc = fitz.open(p)
            single = len(info["files"]) == 1
            p0 = (info["p0"] or 1) if single else 1
            p1 = (info["p1"] or doc.page_count) if single else doc.page_count
            for i in range(max(0, p0 - 1), min(doc.page_count, p1)):
                pages.append((fi, i + 1, norm(doc[i].get_text())))
        if not pages:
            continue
        found = 0
        for sp, names in cited[obra].items():
            hits = []
            # «in» descarta antes las páginas sin el texto: mismo resultado que la expresión sola, mucho más rápido
            pats = [(norm(n), re.compile(r"\b" + re.escape(norm(n)).replace(r"\ ", r"\s+") + r"\b")) for n in names]
            for fi, pno, txt in pages:
                if any(t in txt and pt.search(txt) for t, pt in pats):
                    hits.append([fi, pno])
                    if len(hits) >= MAX_PAGES_PER_SPECIES:
                        break
            if not hits:
                # Respaldo: catálogos que abrevian el género bajo su encabezado
                # («H. hylobius», Briceño & Morillo 2002 y 2006). Solo en páginas
                # donde también figura el género completo.
                abrev = []
                for n in names:
                    g, ep = norm(n).split()[:2]
                    abrev.append((g, ep, re.compile(r"\b" + re.escape(g) + r"\b"),
                                  re.compile(r"\b" + re.escape(g[0]) + r"\.\s*" + re.escape(ep) + r"\b")))
                for fi, pno, txt in pages:
                    if any(ep in txt and g in txt and pa.search(txt) and pg.search(txt) for g, ep, pg, pa in abrev):
                        hits.append([fi, pno])
                        if len(hits) >= MAX_PAGES_PER_SPECIES:
                            break
            if hits:
                found += 1
                sp_out[str(sp)].append([obra, hits])
        resumen[obra] = {"especies_citadas": len(cited[obra]), "localizadas_en_pdf": found, "paginas_indexadas": len(pages)}
        print(f"  {obra:45s} {found:5d}/{len(cited[obra]):5d} especies localizadas")

    data = {
        "meta": {"generado": time.strftime("%Y-%m-%d %H:%M"), "nota": "Páginas del archivo PDF (1 = primera página del archivo).", "resumen": resumen},
        "archivos": archivos,
        "species": sp_out,
    }
    dst = OUT / "pdf_citas.json"
    sellar(data)   # flora_hash del flora.json usado (scripts/flora_hash.py)
    dst.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"-> {dst.relative_to(ROOT)} ({dst.stat().st_size/1e6:.2f} MB) en {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
