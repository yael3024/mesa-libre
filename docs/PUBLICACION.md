# Publicar en internet

## Antes de publicar

- Verifica o retira los datos: son negocios reales con cifras sin fuente confirmada.
- Con tráfico alto, cambia el mapa base en `static/js/mapa.js` por un proveedor con servicio garantizado. Los servidores públicos de OpenStreetMap no lo ofrecen.
- La ubicación del usuario solo funciona con HTTPS (o en `localhost`).

## Render

El archivo `render.yaml` ya trae la configuración.

1. Sube el proyecto a un repositorio privado de GitHub.
2. En [render.com](https://render.com), entra con GitHub y autoriza solo este repositorio.
3. Elige *New > Blueprint*, selecciona el repositorio y confirma el plan gratuito.
4. Al terminar, abre el servicio y copia `MESA_LIBRE_CLAVE` en *Environment*. Render la genera; no está en el código.

## Acceso privado

El enlace de Render es accesible desde cualquier lugar, pero el sitio pide contraseña. Comparte el enlace y la contraseña; el nombre de usuario puede ser cualquiera. Para retirar el acceso, cambia `MESA_LIBRE_CLAVE`: afecta a todos a la vez.

Solo `/api/salud` responde sin contraseña, porque Render lo necesita. Sin `MESA_LIBRE_CLAVE`, la aplicación se niega a arrancar fuera de tu computadora.

## Render: límites

El plan gratuito se duerme tras 15 minutos sin visitas y tarda cerca de un minuto en despertar. Sus archivos no se conservan, pero la base se reconstruye desde el CSV en cada arranque. Para actualizar los datos, sube el CSV nuevo al repositorio.

## Otro servidor

Cualquier equipo con Python 3.12 puede ejecutar `MESA_LIBRE_CLAVE=... HOST=0.0.0.0 PORT=8000 python app.py` detrás de un proxy con HTTPS. No uses `MESA_LIBRE_DEBUG=1` en público.
