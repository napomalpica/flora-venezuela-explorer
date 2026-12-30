# Guías del proyecto

Procedimientos paso a paso, escritos para que los pueda seguir cualquier persona, aunque no sea programadora. Cada guía dice **cuándo** usarla, **qué** hacer y **cómo comprobar** que salió bien.

| Guía | Úsala cuando… |
|---|---|
| [1 · Ver la web en tu ordenador](01_ver_la_web_en_tu_ordenador.md) | Quieres abrir el explorador sin internet o probar un cambio antes de publicarlo. |
| [2 · Actualizar los datos](02_actualizar_los_datos.md) | Hay una descarga nueva (GBIF, PteridoPortal, WCVP, UICN), una obra regional nueva o una capa nueva. |
| [3 · Corregir un dato](03_corregir_un_dato.md) | Encuentras un error (un estado, una altitud, un nombre, una familia) y quieres corregirlo con su fuente. |
| [4 · Publicar y compartir la web](04_publicar_y_compartir.md) | Quieres que tus cambios salgan en la web, o compartir la dirección. |
| [5 · Guardar los cambios con Git y GitHub](05_guardar_cambios_con_git.md) | Terminaste un cambio y quieres guardarlo en el historial y subirlo a GitHub. |
| [6 · Verificación automática en GitHub](06_verificacion_automatica.md) | GitHub marca un commit con una cruz roja, o quieres saber qué se comprueba solo en cada cambio. |
| [Método y fuentes](metodo_y_fuentes.md) | Quieres saber de dónde sale cada dato, qué reglas se aplican y las referencias completas. |
| [Referencia técnica del explorador](explorador_tecnico.md) | Quieres saber qué archivo de datos genera cada script y qué lee cada módulo de la web. |

## Mapa del repositorio

| Carpeta o archivo | Qué contiene | ¿Se edita a mano? |
|---|---|---|
| [`README.md`](../README.md), [`README.en.md`](../README.en.md) | Presentación del proyecto, en español y en inglés. Las cifras deben coincidir con los datos (control C29). | Sí |
| [`CITATION.cff`](../CITATION.cff) | Cómo citar el proyecto (GitHub lo muestra en *Cite this repository*). | Al publicar una versión, junto con `config.js → PROYECTO.version` |
| `.github/capturas/` | Capturas de la web que muestra el README. | Al rehacer las capturas |
| `guias/` | Estas guías. | Sí |
| [`scripts/`](../scripts/README.md) | Programas en Python que generan los datos de la web. Su README explica qué hace cada uno. | Solo para cambiar el método |
| [`data-curacion/`](../data-curacion/README.md) | Correcciones, equivalencias y decisiones del autor, más los informes de auditoría. Su README dice cuáles se editan y cuáles se generan solos. | Algunos archivos |
| `data-fuentes/` | Fuentes originales de terceros (descargas, PDF, capas GIS). En GitHub solo están las listas regionales transcritas a mano. | No (salvo las transcripciones) |
| `data-wcvp/`, `data-iucn/` | Descargas de WCVP (Kew) y de la Lista Roja de la UICN. No se suben a GitHub. | No |
| `docs/` | La web publicada: el explorador (`docs/explorador/`) y sus datos (`docs/data/`, `docs/explorador/data/`). | El código de la web, sí; los datos, nunca: los generan los scripts |
| `actualizar_portal.py` | Atajo que ejecuta los scripts en el orden correcto. | No |
| `requirements.txt` | Librerías de Python necesarias. | Solo al añadir una librería |
| `CLAUDE.md` | Instrucciones y decisiones del autor para el asistente de programación (Claude Code). Es también el registro más completo de las decisiones de método. | Sí |
| `LICENSE`, `data-curacion/LICENSE` | Licencias: MIT para el código y CC BY 4.0 para la curación. | No |

## Tres reglas que no cambian

1. **Nunca se modifican los datos originales** (`data-fuentes/`, `data-wcvp/`, `data-iucn/`). Cualquier corrección va en `data-curacion/`, con su fuente y su página.
2. **Nunca se editan a mano los archivos de `docs/data/` ni de `docs/explorador/data/`.** Los generan los scripts; un cambio a mano se pierde en la siguiente regeneración.
3. **Después de regenerar datos, se ejecuta el verificador** (guía 2, último paso). Si no dice «Todas las comprobaciones correctas», no se publica.
