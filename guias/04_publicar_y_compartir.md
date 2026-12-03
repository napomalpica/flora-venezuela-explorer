# 4 · Publicar y compartir la web

**Dirección:** https://flora-venezuela-explorer.pages.dev (versión de prueba, con contraseña).
**Dónde se administra:** en el panel de Cloudflare (https://dash.cloudflare.com) → *Workers & Pages* → **flora-venezuela-explorer**.

## Cómo funciona la publicación

- Cloudflare Pages está conectado al repositorio de GitHub. **Cada vez que la rama `main` cambia, publica la carpeta `docs/` sola**, en uno o dos minutos. No hay que subir nada a mano.
- Las demás ramas y cada pull request generan una **versión de prueba** con otra dirección (`<algo>.flora-venezuela-explorer.pages.dev`). Esas versiones salen cerradas («Acceso no configurado») porque la contraseña solo está guardada para la publicación principal.
- Configuración del proyecto (*Settings*): comando de compilación vacío, carpeta de salida `docs`, rama de producción `main`.

## Publicar un cambio

1. Haz el cambio y guárdalo en una rama (guía 5).
2. Abre el pull request y fusiónalo en `main`.
3. Espera uno o dos minutos. En *Deployments* aparece el despliegue nuevo con una marca verde.
4. Abre la dirección y recarga con **Ctrl + Shift + R**.

Si el despliegue sale en rojo, pulsa *View details* para ver el registro. La web que había sigue publicada hasta que un despliegue nuevo salga bien.

## La contraseña

La pide el archivo [`functions/_middleware.js`](../functions/_middleware.js) antes de mostrar cualquier página o dato. El navegador muestra su ventana de «usuario y contraseña»: **el usuario puede ser cualquiera**, solo cuenta la contraseña.

### Cambiar la contraseña

1. Panel de Cloudflare → *flora-venezuela-explorer* → **Settings** → **Variables and secrets** (entorno *Production*).
2. En la fila `CLAVE_SITIO`, haz clic en el valor (dice *Value encrypted*), escribe la contraseña nueva y guarda. Si no deja editarla, bórrala con la papelera y créala de nuevo con **+ Add** (tipo *Secret*, nombre `CLAVE_SITIO`).
3. **El cambio se aplica en el siguiente despliegue.** Para no esperar: *Deployments* → en el último despliegue, **⋯ → Retry deployment**.
4. Avisa a tus colegas de la contraseña nueva. La anterior deja de servir.

Cloudflare no vuelve a mostrar la contraseña después de guardarla. Si la olvidas, pon una nueva.

### Dar acceso a alguien

Mándale la dirección y la contraseña, mejor por canales distintos (por ejemplo, la dirección por correo y la contraseña por mensaje).

### Quitar el acceso a alguien

Con una contraseña única no se puede quitar a una sola persona: cambia la contraseña y dásela de nuevo solo a quien deba seguir entrando.

## Cuidados

- **Fail closed:** en *Settings → Runtime → Fail open/closed* debe decir **Fail closed**. El plan gratuito permite 100.000 usos de la función al día; si alguna vez se agotaran, con «Fail closed» el sitio deja de mostrarse hasta el día siguiente, en vez de mostrarse sin contraseña.
- **Despliegues antiguos:** cada despliegue conserva su propia dirección. Todos los posteriores a la contraseña (2026-12-03) la piden. Si algún día se desactiva la contraseña y se vuelve a activar, borra los despliegues hechos sin ella (*Deployments* → ⋯ → *Delete deployment*).
- **Hacer la web pública (sin contraseña):** borra la carpeta `functions/` en una rama, fusiónala y borra la variable `CLAVE_SITIO`. **Antes, comprueba que las licencias lo permiten**: el repositorio es privado hasta que la UICN responda la solicitud de permiso académico (ver `CLAUDE.md`).
- **Probar en tu ordenador:** la guía 1. En local no hay contraseña.
