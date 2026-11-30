# Paso 1 · Poner el proyecto bajo control de versiones (Git) y subirlo a GitHub en privado

Esta guía está pensada para seguirla de principio a fin sin experiencia previa con Git. Cada paso explica **qué** se hace y **por qué**.

**Tiempo estimado:** de 30 a 45 minutos.
**Resultado:** tu proyecto guardado en GitHub como repositorio **privado**, con un historial de cambios que a partir de ahora registrará cada mejora.

---

## 0. Las ideas básicas, en dos minutos

- **Git** es un programa que guarda "fotografías" de tu proyecto. Cada fotografía se llama **commit** y lleva un mensaje que explica qué cambió. Si algo se rompe, puedes volver a cualquier fotografía anterior. Es como el historial de versiones de Google Docs, pero para una carpeta entera de código.
- **GitHub** es una web que guarda una copia de ese historial en la nube. Sirve como respaldo, como escaparate (portafolio) y para publicar la web gratis con **GitHub Pages**.
- **Repositorio (repo)** es la carpeta del proyecto junto con su historial.
- **`.gitignore`** es la lista de archivos que Git **no** debe guardar.

### Qué se sube y qué no

Revisé los 402 archivos de tu carpeta (unos 690 MB en total):

| | Archivos | Tamaño | Qué contiene |
|---|---|---|---|
| ✅ **Se sube** | 200 | ~79 MB | Código Python y JavaScript, la web (`docs/`), la curación manual (`data-curacion/`) y las listas regionales transcritas |
| 🚫 **No se sube** | ~200 | ~602 MB | Descargas de GBIF, WCVP, UICN y PteridoPortal, PDFs con derechos de autor, capas GIS de Provita, archivos `.zip` y copias de seguridad |

El archivo más grande que se sube pesa 12 MB (`docs/data/altura_estados.geojson`). GitHub rechaza archivos de más de 100 MB, así que no habrá problemas.

Los archivos que no se suben **siguen en tu ordenador**. Git simplemente no los incluye.

---

## 1. Sacar el proyecto de OneDrive (importante)

**El problema:** Git guarda su historial en una carpeta oculta llamada `.git`, con miles de archivos pequeños que cambian a la vez. OneDrive intenta sincronizarlos mientras Git los escribe, y eso puede **corromper el historial**. Es un problema conocido y frecuente.

**La solución recomendada:**

1. Crea la carpeta `C:\proyectos`.
2. **Copia** (no muevas) la carpeta completa `portal_web_flora_venezuela` desde OneDrive a `C:\proyectos\`.
3. Desde ahora trabaja **solo** en `C:\proyectos\portal_web_flora_venezuela`.
4. Renombra la carpeta de OneDrive como `portal_web_flora_venezuela_RESPALDO_datos`. Te sirve de copia de seguridad de los datos originales, que no van a GitHub.

> **¿Se rompe algo al cambiar de carpeta?** No. Lo comprobé en el código: los scripts calculan las rutas a partir de su propia ubicación (`Path(__file__)`), no a partir de una ruta fija de OneDrive.

> Los archivos `.gitignore`, `.gitattributes`, `README.md`, `requirements.txt` y esta guía ya están dentro de tu carpeta. Se copiarán junto con todo lo demás.

---

## 2. Instalar Git

1. Descarga **Git for Windows** desde https://git-scm.com/download/win
2. Instálalo con las opciones por defecto. Incluye **Git Credential Manager**, que permite iniciar sesión en GitHub desde el navegador sin escribir contraseñas en la terminal.
3. Abre **PowerShell** (menú Inicio → escribe "PowerShell") y comprueba que Git está instalado:

   ```powershell
   git --version
   ```

   Debe aparecer algo como `git version 2.xx.x`.

---

## 3. Decirle a Git quién eres (una sola vez)

Cada commit lleva el nombre de su autor. Usa el **mismo correo de tu cuenta de GitHub**, así los commits aparecerán en tu perfil y contarán en tu gráfico de actividad.

```powershell
git config --global user.name "Napoleón Hely Malpica Salazar"
git config --global user.email "TU_CORREO_DE_GITHUB@ejemplo.com"
git config --global core.quotepath false
git config --global init.defaultBranch main
```

- `core.quotepath false` muestra bien los nombres de archivo con tildes y "ñ".
- `init.defaultBranch main` llama `main` a la rama principal, que es el estándar actual.

---

## 4. Crear el repositorio local

En PowerShell, entra en la carpeta del proyecto:

```powershell
cd C:\proyectos\portal_web_flora_venezuela
git init
```

`git init` crea la carpeta oculta `.git`. A partir de aquí, Git vigila esta carpeta.

---

## 5. Revisar qué va a entrar antes de guardarlo

```powershell
git add .
git status
```

- `git add .` prepara todos los archivos que **no** están en `.gitignore`.
- `git status` muestra la lista en verde. Revisa que **no** aparezcan `data-wcvp/`, `data-iucn/`, PDFs ni archivos `.zip`.

**Comprobación de seguridad.** Este comando lista cualquier archivo preparado que pese más de 50 MB. Si no imprime nada, todo está en orden:

```powershell
git ls-files | ForEach-Object { Get-Item -LiteralPath $_ } | Where-Object { $_.Length -gt 50MB } | Select-Object FullName, Length
```

Si apareciera algún archivo, **no sigas**. Avísame y lo excluimos.

---

## 6. Primer commit (la primera fotografía)

```powershell
git commit -m "Versión inicial: pipeline de datos en Python y explorador web"
```

---

## 7. Crear el repositorio privado en GitHub

1. Entra en https://github.com (crea una cuenta si no la tienes; el nombre de usuario aparecerá en la URL de tu portafolio).
2. Arriba a la derecha: **+** → **New repository**.
3. Rellena:
   - **Repository name:** `flora-venezuela` (corto, sin espacios ni tildes; será parte de la URL de la demo).
   - **Description:** `Explorador botánico y geoespacial de la flora vascular de Venezuela`
   - **Visibility:** **Private** ← importante en esta etapa.
   - **NO** marques *Add a README*, *.gitignore* ni *license*. Ya los tienes, y si GitHub crea los suyos habrá un conflicto al subir.
4. Pulsa **Create repository**. GitHub mostrará una página con una URL del tipo `https://github.com/TU_USUARIO/flora-venezuela.git`.

---

## 8. Conectar tu carpeta con GitHub y subir

```powershell
git remote add origin https://github.com/TU_USUARIO/flora-venezuela.git
git push -u origin main
```

- `remote add origin` le dice a tu carpeta dónde está su copia en GitHub. `origin` es el nombre convencional.
- `push` sube los commits. La primera vez se abrirá el navegador para iniciar sesión en GitHub. Autoriza y vuelve a la terminal.
- La subida de unos 79 MB puede tardar unos minutos según tu conexión.

**Comprueba** recargando la página del repositorio en GitHub: deberías ver tus carpetas y el README con el diagrama de arquitectura.

---

## 9. Tu rutina a partir de hoy

Cada vez que termines una mejora con sentido propio (por ejemplo, "la columna Evidencia ya muestra todas las fuentes"):

```powershell
git status                                   # ¿qué cambió?
git add .                                    # preparar los cambios
git commit -m "Evidencia: mostrar todas las fuentes sin exclusiones"
git push                                     # subir a GitHub
```

**Cómo escribir buenos mensajes de commit** (los reclutadores los leen):

| ✅ Bien | ❌ Mal |
|---|---|
| `Evidencia: contadores de filtros calculados por fuente` | `cambios` |
| `Pipeline: excluir sp., cf. y aff. del catálogo` | `arreglos varios` |
| `Mapa: añadir capa de cuencas hidrográficas` | `update` |

Regla práctica: **un commit = un cambio que se puede explicar en una frase.**

> **Nota:** las carpetas `docs/_backup_pre_eco/` y `docs/_backup_pre_rev/` y los archivos `.bak` ya no hacen falta. Git guarda todas las versiones anteriores. Por ahora quedan excluidos con `.gitignore`, así que no molestan.

---

## Problemas frecuentes

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| `warning: LF will be replaced by CRLF` | Aviso sobre finales de línea Windows/Linux | Nada; es normal y `.gitattributes` lo gestiona |
| `remote: error: File ... is 1xx MB; this exceeds GitHub's file size limit` | Se coló un archivo demasiado grande | No lo fuerces; avísame y lo sacamos del historial |
| `rejected ... (fetch first)` | Marcaste *Add a README* al crear el repo en GitHub | `git pull origin main --allow-unrelated-histories`, y luego `git push` |
| `'git' no se reconoce como un comando` | Git no está instalado o PowerShell estaba abierto desde antes de instalarlo | Cierra y vuelve a abrir PowerShell |

---

## Qué viene después (todavía no)

- **Paso 2:** trabajar con commits pequeños mientras terminamos la refactorización de la columna *Evidencia*.
- **Paso 3 · antes de hacer el repositorio público:**
  - Elegir la licencia del código y añadir `CITATION.cff`.
  - Revisar fuente por fuente las condiciones de redistribución de los datos derivados que sí están en `docs/` y `data-curacion/` (en particular UICN, Libro Rojo y las descripciones de POWO).
  - Activar GitHub Pages para la demo en vivo y añadir capturas al README.
  - Fijar el repositorio en tu perfil de GitHub.
