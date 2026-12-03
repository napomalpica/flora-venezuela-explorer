# scripts/_archivo/ · Scripts retirados

Scripts de migraciones y arreglos puntuales que ya se aplicaron, o que dejaron de funcionar. Se conservan como historial del método. **No se ejecutan:** varios modifican archivos que ya no existen (por ejemplo, el portal antiguo `docs/js/`, retirado el 2026-12-03), y al estar un nivel más abajo sus rutas relativas ya no apuntan a la raíz del proyecto.

| Script | Por qué está aquí |
|---|---|
| `descargar_descripciones_powo.py` | POWO bloquea las descargas automáticas (Cloudflare, HTTP 403). Lo sustituye `scripts/descargar_descripciones_gbif.py`. |
| `ingestar_lote_regionales.py` | Integró una sola vez un lote de obras regionales; ya aplicado. |
| `_restaurar_catalogo_ana.py` | Arreglo del texto del analizador del portal antiguo (`docs/js/analizador.js`, ya retirado). |
| Los demás | Migraciones de la estructura del portal y de la bibliografía regional, ya aplicadas. |
