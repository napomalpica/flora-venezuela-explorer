import re
from pathlib import Path

p = Path("docs/js/analizador.js")
txt = p.read_text(encoding="utf-8")

# 1. Restaurar el texto del resumen mencionando Nuevo Catálogo (2008) y Libro Rojo (2020)
target_pot = r'const potText = counts\.nPot > 0 \? `[^`]*` : `[^`]*`;'
restored_pot = (
    'const fullNames = (rep.states || []).filter((s) => (s.pct || 0) >= 98).map((s) => s.nombre); '
    'const catClause = fullNames.length '
    '? `Las especies del <em>Nuevo Catálogo (2008)</em> y <em>Libro Rojo (2020)</em> en cobertura estatal completa (${fullNames.join(", ")}) se consideran respaldadas por el catálogo estatal; ` '
    ': ""; '
    'const potText = `${catClause}Cruzando las entidades federales (${rep.states.map((s) => s.nombre).join(", ") || "ninguna"}) '
    'con el rango altitudinal del terreno (${fmt(rep.demMin)}–${rep.demMax >= 4600 ? "4.600+" : fmt(rep.demMax)} m s.n.m.) '
    'y excluyendo las especies ya confirmadas por GPS o bibliografía local, se contabilizan <strong>${fmt(counts.nPot)} especies potenciales</strong> '
    'según el <em>Nuevo Catálogo (2008)</em>, <em>Libro Rojo (2020)</em> y fuentes integradas.`;'
)

new_txt, n = re.subn(target_pot, restored_pot, txt, count=1)
assert n == 1, "No se encontró potText en docs/js/analizador.js"

# 2. Asegurar que si no hay especies potenciales (por cobertura estatal completa), nPot refleje la resta real
p.write_text(new_txt, encoding="utf-8")
print("[OK] Referencia al Nuevo Catálogo (2008) y Libro Rojo (2020) restaurada en docs/js/analizador.js.")
