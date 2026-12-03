# 1 · Ver la web en tu ordenador

**Cuándo:** para usar el explorador sin internet o para probar un cambio antes de publicarlo.
**Necesitas:** Python instalado (no hace falta ninguna librería para esto).

## Pasos

1. Abre **PowerShell** en la carpeta del proyecto (`C:\proyectos\portal_web_flora_venezuela`).
2. Escribe:

   ```powershell
   python actualizar_portal.py servidor
   ```

   Es lo mismo que `cd docs` seguido de `python -m http.server 8000`.
3. Abre en el navegador **http://localhost:8000/explorador/**
4. Para apagarlo, vuelve a PowerShell y pulsa **Ctrl + C**.

En tu ordenador la web **no pide contraseña**: la contraseña solo existe en la versión publicada (guía 4).

## Si algo no funciona

| Síntoma | Causa | Solución |
|---|---|---|
| La página sale en blanco al abrir `index.html` con doble clic | Los navegadores no cargan datos desde `file://` | Usa siempre el servidor del paso 2 |
| `OSError: [Errno 98]` o «address already in use» | Ya hay otro servidor en el puerto 8000 | Ciérralo, o usa otro puerto: `cd docs` y `python -m http.server 8001` |
| Cambié un archivo `.js` y no veo el cambio | El navegador guardó la versión anterior | Recarga forzando: **Ctrl + Shift + R** |
| Cambié datos y no veo el cambio | Faltó regenerar o el navegador guardó la versión anterior | Sigue la guía 2 y recarga con **Ctrl + Shift + R** |
