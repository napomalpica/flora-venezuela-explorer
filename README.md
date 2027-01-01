# Flora Vascular de Venezuela

**Qué plantas hay en Venezuela, dónde se han registrado y quién lo dice.**

### 🌿 [Abrir el explorador](https://flora-venezuela-explorer.pages.dev)

Versión 1.0 · Español · [English](README.en.md)

![Mapa del explorador: número de especies por estado y resumen de las fuentes](.github/capturas/mapa.webp)

La información sobre las plantas de Venezuela está repartida entre un catálogo impreso, bases de datos internacionales, herbarios y muchos estudios locales. Este proyecto la reúne en un solo sitio, con mapas y fichas, y siempre dice de qué fuente sale cada dato.

Es una web gratuita para botánicos, estudiantes y cualquier persona con curiosidad. No hay que instalar nada ni registrarse.

## Qué puedes hacer

- **Buscar una planta** por su nombre científico o común, y ver en qué estados se ha registrado, a qué altitud, si es endémica y si está amenazada.
- **Explorar un lugar:** un estado, un municipio, un parque nacional, una cuenca o una zona que dibujes tú, y ver qué plantas se han registrado allí.
- **Ver mapas** de vegetación, relieve, áreas protegidas y lugares donde falta explorar.
- **Descargar en Excel** las plantas de un lugar. El archivo dice cuáles están registradas y cuáles solo son posibles, y trae una hoja que explica cada columna.

## En cifras

| | |
|---|---|
| Especies | **19.408** |
| Sinónimos | 4.633 |
| Puntos en el mapa, de ejemplares de herbario | 172.707, de 14.704 especies |
| Estudios de lugares y regiones | 190 |
| Descripciones de especies y revisiones de grupos | 233 |

Solo se incluyen plantas vasculares: helechos, licófitos, coníferas y otras gimnospermas, y plantas con flores. El estudio no incluye la Guayana Esequiba, territorio en reclamación por Venezuela.

<table>
<tr>
<td width="50%"><img src=".github/capturas/analisis_merida.webp" alt="Informe del estado Mérida: ejemplares en el mapa y número de plantas registradas, con sus fuentes"></td>
<td width="50%"><img src=".github/capturas/ficha_espeletia.webp" alt="Ficha de Espeletia trujillensis: nombre aceptado, endemismo, categorías de amenaza y mapa de distribución"></td>
</tr>
<tr>
<td>Las plantas de un lugar: el estado Mérida.</td>
<td>La ficha de una especie: <i>Espeletia trujillensis</i>.</td>
</tr>
</table>

## De dónde salen los datos

- ***Nuevo Catálogo de la Flora Vascular de Venezuela*** (Hokche et al. 2008): la lista nacional de referencia.
- **WCVP / POWO** (Kew): los nombres aceptados y la distribución mundial.
- **GBIF y PteridoPortal:** los ejemplares guardados en herbarios.
- ***Libro Rojo de la Flora Venezolana*** (Huérfano et al. 2020) y **Lista Roja de la UICN:** las especies amenazadas.
- **Estudios publicados:** inventarios, floras locales y descripciones de especies.

Las fuentes nunca se mezclan: que un catálogo cite una planta en un estado no es lo mismo que tener un ejemplar con coordenadas, y la web lo muestra por separado. [Cómo se trabaja y todas las referencias](guias/metodo_y_fuentes.md).

## Lo que debes tener en cuenta

- **Que una planta no aparezca en un lugar no significa que no esté allí.** Puede que nadie la haya buscado.
- Hay 1.042 especies que solo constan por ejemplares de herbario que ninguna otra fuente confirma. Se cuentan, y su ficha lo avisa.
- Otras 134 especies no se cuentan, porque la bibliografía pone en duda que estén en Venezuela. Conservan su ficha, con la explicación.
- Es una recopilación de fuentes. No sustituye la opinión de un especialista.

## Cómo citar

> Malpica, N. 2026. Flora vascular de Venezuela: explorador botánico y geoespacial. Versión 1.0. Software y base de datos. https://doi.org/10.5281/zenodo.25799282

Cada ficha trae su propia cita. Si usas un dato concreto, cita también la obra de la que sale.

## ¿Has visto un error?

Avísalo con el enlace de la propia ficha, [en GitHub](https://github.com/napomalpica/flora-venezuela-explorer/issues) o por correo a [napomalpica@gmail.com](mailto:napomalpica@gmail.com). También ayudan las obras nuevas que falten.

## Para quien quiera usar los datos o el código

- **Tablas de datos:** en [Releases](https://github.com/napomalpica/flora-venezuela-explorer/releases), en CSV.
- **Abrir la web en tu ordenador:** solo hace falta Python. Descarga el proyecto, ejecuta `python actualizar_portal.py servidor` y abre http://localhost:8000/explorador/.
- **Actualizar o corregir datos:** [guías paso a paso](guias/README.md).

| Carpeta | Qué contiene |
|---|---|
| `docs/` | La web publicada y sus datos |
| `data-curacion/` | Las correcciones y decisiones del autor, con su fuente y su página |
| `data-fuentes/` | Las listas de plantas tomadas de los estudios |
| `scripts/` | Los programas que preparan y comprueban los datos |
| `guias/` | Las guías y la explicación del método |

## Licencias

- **Código:** [MIT](LICENSE).
- **Correcciones y textos del autor** (`data-curacion/`): [CC BY 4.0](data-curacion/LICENSE).
- **Datos de otras fuentes:** cada una conserva su licencia. Los que incluyen coordenadas de GBIF **no pueden usarse con fines comerciales**. [Todas las licencias](https://flora-venezuela-explorer.pages.dev/explorador/#/fuentes?sec=licencias).

---

**Napoleon Malpica** · [ORCID 0009-0003-0355-5570](https://orcid.org/0009-0003-0355-5570) · [napomalpica@gmail.com](mailto:napomalpica@gmail.com)
