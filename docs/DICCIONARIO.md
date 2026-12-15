# Diccionario de datos

Archivo: `datos/restaurantes.csv`, en formato CSV UTF-8.

## Columnas obligatorias

| Columna | Tipo | Regla |
|---|---|---|
| `id` | Entero | Único y sin vacíos |
| `nombre` | Texto | Sin nombre, la fila se omite |
| `zona` | Texto | Colonia o zona comercial |
| `latitud`, `longitud` | Decimal | WGS84, dentro de Querétaro |
| `calificacion` | Decimal | 0 a 5 |
| `resenas` | Entero | 0 o más |
| `tipo_cocina` | Texto | Se agrupa con `catalogos/cocinas.csv` |
| `precio_promedio_mxn` | Número | 1 o más, pesos mexicanos |
| `ocupacion_desayuno`, `_comida`, `_tarde`, `_cena`, `_noche` | Número | 0 a 100, en porcentaje |

La columna debe existir, pero una celda puede quedar vacía si no tienes el dato, salvo `id` y `nombre`.

## Columnas opcionales

| Columna | Uso |
|---|---|
| `abierto_desayuno`, `_comida`, `_tarde`, `_cena`, `_noche` | `si` o `no`. Vacío significa sin verificar |
| `municipio` | Si falta, se calcula con las coordenadas y los límites del INEGI |
| `direccion` | Aparece en el detalle |
| `foto_url`, `foto_credito` | Dirección `https://` o `/static/...`. Usa solo fotos con permiso |
| `fuente`, `fecha_actualizacion` | Se guardan en la base para trazabilidad; aún no se muestran. Fecha en formato `AAAA-MM-DD` |

## Variables calculadas

| Variable | Origen |
|---|---|
| `categoria_cocina` | Catálogo; las cocinas nuevas van a "Otras" con un aviso |
| `municipio_origen` | `csv`, `coordenadas` o `sin_dato` |
| `nivel` | `baja`, `media` o `alta` en el horario elegido |
| `apertura` | `abierto`, `cerrado`, `dudoso` o `sin_verificar` |
| `distancia_km` | Haversine desde el punto de partida |

## Estado de los datos actuales

- 40 restaurantes, sin nulos ni duplicados.
- Por coordenadas, 35 están en Querétaro y 5 en El Marqués. **El Refugio** y **Milenio III** quedan partidos por el límite: conviene verificar sus ubicaciones.
- Faltan 16 de los 18 municipios.
- Los valores redondeados sugieren estimaciones: todas las reseñas son múltiplos de 10 y todos los precios, de 5.
- 21 restaurantes tienen 15 % o menos en desayuno; varios podrían estar cerrados a esa hora.
