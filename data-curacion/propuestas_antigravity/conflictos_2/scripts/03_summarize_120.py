import csv
import json
from pathlib import Path

ROOT = Path(r"C:\proyectos\portal_web_flora_venezuela")
OUT = ROOT / "data-curacion" / "propuestas_antigravity" / "conflictos_2"

print("GIS files:", [p.name for p in (ROOT / "data-fuentes" / "gis").glob("*")] if (ROOT / "data-fuentes" / "gis").exists() else "NONE")
print("Gazetteers:", [p.name for p in (ROOT / "data-curacion").glob("lugares*.csv")])

d = json.loads((OUT / "pending_120_raw_gbif.json").read_text(encoding="utf-8"))
pending = d["pending"]
by_group = d["by_group_idx"]

# Dump all 120 groups cleanly with full localities, collectors, dates, elevations
summary_lines = []
for i, r in enumerate(pending, 1):
    recs = by_group.get(str(i - 1), [])
    # Filter to matching estado_declarado or all recs in group
    locs = sorted({(x.get("locality") or "").strip() for x in recs if (x.get("locality") or "").strip()})
    cols = sorted({f"{x.get('recordedBy','')} #{x.get('recordNumber','')} ({x.get('eventDate','')})" for x in recs})[:3]
    elevs = sorted({x.get("elevation", "") for x in recs if x.get("elevation")})[:3]
    sp_states = sorted({(x.get("stateProvince") or "").strip() for x in recs})
    line = (
        f"G{i:03d} | ({r['lat']},{r['lon']}) | {r['institucion'] or '(sin_inst)'} | "
        f"decl={r['estado_declarado']} ({'/'.join(sp_states[:3])}) vs coord={r['estado_coordenada']} ({r['distancia_km']} km) | "
        f"n={r['registros']} | elev={elevs} | pistas={r['pistas']}\n"
        f"      ids={r['gbif_ids']}\n"
        f"      cols={cols}\n"
        f"      locs={locs[:4]}"
    )
    summary_lines.append(line)

(OUT / "pending_120_summary.txt").write_text("\n".join(summary_lines), encoding="utf-8")
print(f"Wrote pending_120_summary.txt ({len(summary_lines)} groups)")
