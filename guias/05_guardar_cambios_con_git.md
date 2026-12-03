# 5 · Guardar los cambios con Git y GitHub

**Repositorio:** https://github.com/napomalpica/flora-venezuela-explorer (privado).

## Las ideas básicas

- **Git** guarda «fotografías» de la carpeta del proyecto. Cada fotografía es un **commit**, con un mensaje que explica qué cambió. Se puede volver a cualquier fotografía anterior.
- **GitHub** guarda una copia de ese historial en internet: respaldo, revisión de cambios y origen de la web publicada.
- **`main`** es la rama principal: lo que hay en `main` es lo que se publica (guía 4).
- Una **rama** es una copia de trabajo aparte. Los cambios se hacen en una rama y se pasan a `main` con un **pull request (PR)**, que muestra todo lo cambiado antes de aceptarlo.
- **`.gitignore`** dice qué no se guarda: las fuentes de terceros (GBIF, WCVP, UICN, PDF, capas GIS), que pesan mucho y tienen sus propias licencias. Siguen en tu ordenador; Git simplemente no las sube.

## La rutina de cada cambio

En PowerShell, dentro de la carpeta del proyecto:

1. **Partir de `main` actualizado:**

   ```powershell
   git checkout main
   git pull
   ```

2. **Crear una rama** con un nombre corto que diga qué vas a hacer:

   ```powershell
   git checkout -b corregir-altitud-digomphia
   ```

3. **Hacer el cambio** (editar, regenerar datos, ejecutar el verificador: guías 2 y 3).
4. **Ver qué cambió:**

   ```powershell
   git status
   git diff --stat
   ```

   Comprueba que no aparecen archivos que no deberían (fuentes originales, `.zip`, PDF).
5. **Guardar la fotografía:**

   ```powershell
   git add -A
   git commit -m "Digomphia densicoma: altitud 560–2100 m (Catálogo, p. 272)"
   ```

6. **Subirla a GitHub:**

   ```powershell
   git push -u origin corregir-altitud-digomphia
   ```

7. **Abrir el pull request:** GitHub muestra un enlace al subir la rama, o en la web del repositorio aparece el botón **Compare & pull request**. Describe qué cambiaste, por qué y cómo lo comprobaste (por ejemplo, «verificador: Todas las comprobaciones correctas»).
8. **Fusionar:** en el PR, **Squash and merge**. Queda un único commit en `main` y la web se actualiza sola.
9. **Volver a `main`:**

   ```powershell
   git checkout main
   git pull
   ```

## Buenos mensajes de commit

Un commit es un cambio que se puede explicar en una frase. Escríbelos en español y di **qué** cambió y, si es un dato, **con qué fuente**.

| Bien | Mal |
|---|---|
| `Conyza bonariensis: «DC» del Catálogo = DF (p. 232)` | `cambios` |
| `Pipeline: excluir sp., cf. y aff. del catálogo` | `arreglos varios` |
| `Mapa: capa de cuencas hidrográficas` | `update` |

## Problemas frecuentes

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| `warning: LF will be replaced by CRLF` | Aviso sobre finales de línea de Windows | Nada; lo gestiona `.gitattributes` |
| `File ... exceeds GitHub's file size limit of 100 MB` | Se coló un archivo demasiado grande | No lo fuerces. Quítalo del commit (`git reset HEAD~1`, añádelo a `.gitignore`) y repite |
| `rejected ... (fetch first)` | GitHub tiene cambios que tú no | `git pull` y repite `git push` |
| `CONFLICT (content)` al hacer `pull` o fusionar | Dos cambios tocaron las mismas líneas | Abre el archivo, elige qué texto queda entre las marcas `<<<<<<<` y `>>>>>>>`, bórralas, y `git add` + `git commit` |
| `'git' no se reconoce como un comando` | Git no está instalado o PowerShell se abrió antes de instalarlo | Instala Git for Windows (https://git-scm.com/download/win) y abre PowerShell de nuevo |

## Instalar Git en un ordenador nuevo (una sola vez)

1. Instala **Git for Windows** con las opciones por defecto. Incluye *Git Credential Manager*, que inicia sesión en GitHub desde el navegador.
2. Dile a Git quién eres. Usa el correo privado que da GitHub (*Settings → Emails*, del tipo `…@users.noreply.github.com`) para que tu correo personal no quede en el historial:

   ```powershell
   git config --global user.name "Tu nombre"
   git config --global user.email "ID+usuario@users.noreply.github.com"
   ```

3. Descarga el proyecto. **Fuera de OneDrive o Dropbox**: la sincronización puede corromper la carpeta `.git`.

   ```powershell
   git clone https://github.com/napomalpica/flora-venezuela-explorer.git C:\proyectos\portal_web_flora_venezuela
   ```

4. Copia las fuentes originales en sus carpetas (guía 2, paso 1): no vienen con el repositorio.
