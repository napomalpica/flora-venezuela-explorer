"""
03_inspeccionar_discrepancias.py
Imprime las cabeceras y especies de texto_limpio.md para los 15 géneros que necesitan verificación
(Acacallis, Batemannia, Bollea, Bulbophyllum, Catasetum, Cattleya, Caularthron, Chaubardiella,
Chelyorchis, Cleistes, Comparettia, Cranichis, Cryptarrhena, Cryptocentrum, Cycnoches,
Cyrtopodium, Dichaea, Elleanthus) para que los 50 géneros cuadren al 100 %.
"""
import pathlib, re

PREP = pathlib.Path(r"C:\proyectos\portal_web_flora_venezuela\data-fuentes\biblioteca_referencia\flora_venezuelan_guayana\preparado_claude")
md = (PREP / "FVG_vol7_p200_333_texto_limpio.md").read_text(encoding="utf-8")
blocks = re.split(r"^##\s+\[p\.\s+(\d+|\?)\b[^\]]*\]\s*$", md, flags=re.M)
pmap = {}
for i in range(1, len(blocks), 2):
    if blocks[i].isdigit():
        pmap[int(blocks[i])] = blocks[i + 1]

RANGES = [
    ("1. Acacallis", 229, 231),
    ("9. Batemannia", 237, 239),
    ("12. Bollea", 241, 243),
    ("18. Bulbophyllum", 253, 256),
    ("20. Catasetum", 260, 265),
    ("21. Cattleya", 269, 271),
    ("22. Caularthron", 271, 273),
    ("24. Chaubardiella", 274, 275),
    ("26. Chelyorchis", 276, 277),
    ("27. Cleistes", 278, 280),
    ("30. Comparettia", 282, 284),
    ("32. Cranichis", 287, 288),
    ("33. Cryptarrhena", 288, 289),
    ("34. Cryptocentrum", 289, 291),
    ("36. Cycnoches", 294, 296),
    ("37. Cyrtopodium", 296, 298),
    ("39. Dichaea", 299, 305),
    ("46. Elleanthus", 311, 315),
]

out_lines = []
for label, p0, p1 in RANGES:
    out_lines.append(f"\n==================== {label} (pp. {p0}-{p1}) ====================")
    for p in range(p0, p1 + 1):
        txt = pmap.get(p, "")
        if not txt:
            out_lines.append(f"[p. {p}: AUSENTE / LÁMINA]")
            continue
        # Print lines with species/genus/total/key info cleanly
        clean = [l.strip() for l in txt.splitlines() if l.strip() and not l.strip().startswith("<!--") and l.strip() != "---"]
        out_lines.append(f"--- p. {p} ---")
        for ln in clean:
            out_lines.append("  " + ln)

out_p = pathlib.Path(r"C:\proyectos\portal_web_flora_venezuela\data-fuentes\biblioteca_referencia\flora_venezuelan_guayana\work_ocr\vol7_p200_333\discrepancias_texto.txt")
out_p.write_text("\n".join(out_lines), encoding="utf-8")
print(f"Wrote {out_p} ({len(out_lines)} lines)")
