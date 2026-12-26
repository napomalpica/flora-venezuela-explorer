# 4 · Publicar y compartir la web

**Dirección:** https://flora-venezuela-explorer.pages.dev (pública, sin contraseña desde el 2026-12-12).
**Dónde se administra:** en el panel de Cloudflare (https://dash.cloudflare.com) → *Workers & Pages* → **flora-venezuela-explorer**.

## Cómo funciona la publicación

- Cloudflare Pages está conectado al repositorio de GitHub. **Cada vez que la rama `main` cambia, publica la carpeta `docs/` sola**, en uno o dos minutos. No hay que subir nada a mano.
- Las demás ramas y cada pull request generan una **versión de prueba** con otra dirección (`<algo>.flora-venezuela-explorer.pages.dev`), también pública.
- Configuración del proyecto (*Settings*): comando de compilación vacío, carpeta de salida `docs`, rama de producción `main`.

## Publicar un cambio

1. Haz el cambio y guárdalo en una rama (guía 5).
2. Abre el pull request y fusiónalo en `main`.
3. Espera uno o dos minutos. En *Deployments* aparece el despliegue nuevo con una marca verde.
4. Abre la dirección y recarga con **Ctrl + Shift + R**.

Si el despliegue sale en rojo, pulsa *View details* para ver el registro. La web que había sigue publicada hasta que un despliegue nuevo salga bien.

## Compartir

Basta con mandar la dirección. Todo lo que hay en `docs/` es público: antes de añadir un archivo ahí, comprueba que su licencia permite publicarlo (en la Lista Roja de la UICN, solo la categoría y el nombre común, sin logotipos ni insignias; ver `CLAUDE.md`).

## Que Google encuentre las plantas

`docs/plantas/` tiene una página por género y otra por cada especie endémica o amenazada, y `docs/sitemap.xml` las enumera todas. Se generan con `node scripts/paginas_buscadores.mjs`, último paso de los flujos de la guía 2.

Para que Google las lea antes, una sola vez: entra en https://search.google.com/search-console, añade la dirección de la web como propiedad de tipo «Prefijo de la URL», verifícala y envía `sitemap.xml` en *Sitemaps*.

**Límite de archivos:** Cloudflare Pages admite 20.000 en el plan gratuito. El script dice cuántos hay y falla si se pasa.

## Cuidados

- **Variable sobrante:** desde que se quitó la contraseña (2026-12-12), la variable `CLAVE_SITIO` de *Settings → Variables and secrets* ya no se usa y se puede borrar.
- **Volver a poner contraseña:** el mecanismo anterior (autenticación HTTP Basic con la variable secreta `CLAVE_SITIO`) está en el historial de Git, en `functions/_middleware.js` (commit anterior al que la quitó). Restaurar esa carpeta y crear la variable lo reactiva.
- **Probar en tu ordenador:** la guía 1.
