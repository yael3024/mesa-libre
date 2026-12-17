# Publicar en internet

## Antes de publicar

- Verifica o retira los datos: son negocios reales con cifras sin fuente confirmada.
- Con tráfico alto, cambia el mapa base en `static/js/mapa.js` por un proveedor con servicio garantizado. Los servidores públicos de OpenStreetMap no lo ofrecen.
- La ubicación del usuario solo funciona con HTTPS (o en `localhost`).

## Render

El archivo `render.yaml` ya trae la configuración.

1. Sube el proyecto a un repositorio de GitHub.
2. En [render.com](https://render.com), entra con GitHub y autoriza solo este repositorio.
3. Elige *New > Blueprint*, selecciona el repositorio y confirma el plan gratuito.
4. Cuando esté *Live*, comparte la dirección que termina en `.onrender.com`.
5. Las siguientes publicaciones son automáticas, solo si pasan las pruebas de GitHub.

## Quién puede entrar

| Modo | Variables en *Environment* |
|---|---|
| Público (actual) | `MESA_LIBRE_PUBLICO=1` |
| Enlace secreto | `MESA_LIBRE_PUBLICO=0` y `MESA_LIBRE_CLAVE` con un texto largo al azar |

Con enlace secreto, la dirección completa aparece en *Logs* como `ENLACE PARA COMPARTIR`. Cambiar la clave anula el enlace anterior. Si usas ese modo, cambia también `render.yaml`, porque Render vuelve a aplicar sus valores.

Sin ninguna de las dos variables, la aplicación se niega a arrancar fuera de tu computadora.

## Render: límites

El plan gratuito se duerme tras 15 minutos sin visitas y tarda cerca de un minuto en despertar. Sus archivos no se conservan, pero la base se reconstruye desde el CSV en cada arranque. Para actualizar los datos, sube el CSV nuevo al repositorio.

## Otro servidor

Cualquier equipo con Python 3.12 puede ejecutar `MESA_LIBRE_PUBLICO=1 HOST=0.0.0.0 PORT=8000 python app.py` detrás de un proxy con HTTPS. No uses `MESA_LIBRE_DEBUG=1` en público.
