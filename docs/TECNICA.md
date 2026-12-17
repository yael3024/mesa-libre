# Documentación técnica

## Arquitectura

```mermaid
flowchart LR
  CSV[restaurantes.csv] --> ETL[etl: validar y transformar]
  CAT[Catálogo de cocinas] --> ETL
  INEGI[Límites municipales] --> ETL
  ETL --> DB[(SQLite)]
  ETL --> REP[reporte_calidad.json]
  DB --> REPO[repositorio]
  REPO --> F[filtros y saturación]
  F --> E[estadística]
  F --> R[recomendador]
  E --> API[API Flask]
  R --> API
  API --> UI[Interfaz: Leaflet y Plotly.js]
  OSM[OpenStreetMap] --> UI
  UI -->|Cómo llegar| GM[Google Maps]
```

| Decisión | Motivo |
|---|---|
| Flask con interfaz propia | Control visual completo en un solo proyecto, sin compilación |
| Leaflet | Ligero; marcadores, ventanas y grupos suficientes para cientos de puntos |
| Plotly.js | Gráficas interactivas que se sincronizan con los filtros |
| SQLite | Restricciones de integridad sin servidor; se reconstruye desde el CSV |
| Librerías guardadas en `static/vendor` | No depende de servidores externos |
| Plotly se descarga al acercarse a Análisis | Es el archivo más pesado y el mapa no lo necesita |

**Cuándo migrar a PostgreSQL con PostGIS:** varios editores a la vez, cuentas de usuario o historial de ocupación. Cambian `etl/flujo.py` y `repositorio.py`.

## Flujo de datos

```mermaid
flowchart TD
  A[Cambia el CSV] --> B[Extraer como texto]
  B --> C{¿Error grave?}
  C -->|Sí| D[Conservar la base anterior y avisar]
  C -->|No| E[Limpiar y vaciar valores inválidos]
  E --> F[Municipio por coordenadas y categoría de cocina]
  F --> G[Cargar en una transacción]
  G --> H[Petición del usuario]
  H --> I[Clasificar ocupación y calcular distancia]
  I --> J[Filtrar]
  J --> K[Indicadores, estadísticas y recomendaciones]
  K --> L[Mapa, tarjetas y gráficas]
```

- **Al cambiar el CSV:** A a G, una sola vez.
- **Con cada filtro u horario:** H a L.
- **Errores graves:** archivo ilegible, columnas faltantes, `id` vacío o repetido, o cocinas repetidas en el catálogo.
- **Base dañada:** se guarda como `mesa_libre.db.corrupt` (solo la última), se anota en el registro y se reconstruye desde el CSV. Si solo está bloqueada, no se toca.
- **Errores por celda:** el valor queda vacío, se avisa y no entra en los promedios. Nunca se inventa.

## Saturación

| Nivel | Regla |
|---|---|
| Poco concurrido | 0 a 40 % |
| Ocupación media | más de 40 a 70 % |
| Alta ocupación | más de 70 a 100 % |

**Posible cierre:** sin la columna `abierto_*`, una ocupación de 15 % o menos se marca como dudosa. El lugar sigue visible, con aviso, pero no se recomienda ni se propone como mejor horario. Es provisional y puede excluir lugares abiertos. Se ajusta en `config.py`.

## Algoritmo de recomendación

1. Aplica los filtros del usuario.
2. Excluye cerrados, dudosos y sin dato de ocupación.
3. Lleva cada variable a una escala de 0 a 1, donde 1 es mejor:

| Variable | Fórmula |
|---|---|
| Ocupación | `1 − ocupación / 100` |
| Calidad | `(v·R + m·C) / (v + m)`, luego mín-máx. `R` calificación, `v` reseñas, `C` media general, `m` mediana de reseñas |
| Precio | `1 − mín-máx(ln precio)` |
| Cercanía | `e^(−km / 3)`, con distancia Haversine en línea recta |

4. Calcula `100 × Σ(peso × valor) / Σ(pesos con dato)`. Si falta la ubicación u otro dato, su peso se reparte.
5. Suma 10 puntos a la cocina preferida, con tope de 100.
6. Ordena por puntos; desempata por menor ocupación y luego por calidad.
7. Muestra hasta 5, con máximo 2 por tipo de cocina y 1 por cadena.

**Sesgos que se controlan:** pocas reseñas no inflan la nota; la popularidad no suma puntos por sí sola; las escalas usan todo el catálogo, así que filtrar no cambia la puntuación; cada resultado explica sus motivos.

**Limitaciones:** la cadena se deduce por las tres primeras palabras del nombre. Las calificaciones van de 4.1 a 4.7, así que pequeñas diferencias pesan mucho al normalizar.

**Evaluación:** `scripts/evaluar_recomendador.py` mueve cada peso 10 puntos en 70 escenarios y mide cuánto cambia la lista. Mide estabilidad, no satisfacción: falta probarlo con usuarios.

**Machine learning:** no se usa. Hay 40 filas y ningún historial. Para personalizar harían falta clics, favoritos y visitas con consentimiento, de cientos de usuarios.

## Datos para predecir ocupación

Mediciones repetidas por restaurante durante al menos 8 a 12 semanas: fecha y hora, personas o mesas ocupadas, capacidad, si estaba abierto, día festivo, clima, eventos cercanos y método de medición.

## API

| Ruta | Devuelve |
|---|---|
| `GET /api/opciones` | Opciones de filtros, perfiles y estado de los datos |
| `GET /api/panel` | Restaurantes, conteos, indicadores, análisis y recomendaciones |
| `GET /api/restaurantes/<id>` | Detalle, mejor horario y similares |
| `GET /api/municipios.geojson` | Límites de los 18 municipios |
| `GET /api/salud` | Estado del servicio |

**Parámetros de `/api/panel`:** `momento`, `q`, `municipio`, `zona`, `cocina`, `nivel` (estos cuatro se pueden repetir), `precio_min`, `precio_max`, `calif_min`, `lat`, `lon`, `dist_max`, `bbox`, `ids`, `perfil`, `peso_ocupacion`, `peso_calidad`, `peso_precio`, `peso_cercania`, `cocina_preferida`. Un valor inválido responde 400 con la explicación.

## Gráficas

| Pregunta | Gráfica | Motivo |
|---|---|---|
| ¿Cuándo hay más gente? | Línea | Los momentos tienen orden |
| ¿Cuántos hay en cada nivel? | Barras apiladas | Partes de un total |
| ¿Qué zonas, cocinas y precios destacan? | Barras horizontales | Nombres largos, comparación directa |
| ¿Precio o reseñas se relacionan con la nota? | Dispersión | Dos variables numéricas |
| ¿Cómo está cada lugar a cada hora? | Mapa de calor | 200 valores en una vista |

Todas las gráficas de Plotly incluyen sus datos en tabla.

## Caché y seguridad

- **Librerías:** se guardan 30 días en el navegador, solo si su enlace lleva `?v=`. Al actualizar una, cambia su versión en `index.html`, `estilos.css` o `graficas.js`; las pruebas avisan si falta.
- **JS y CSS propios:** el navegador comprueba en cada visita si cambiaron.
- **Cabeceras** (`mesa_libre/__init__.py`): solo se ejecutan scripts propios y la página no se puede incrustar en otro sitio. Para usar un servicio externo, añádelo a `CSP`.

## Licencias

Leaflet (BSD-2), Leaflet.markercluster (MIT), Plotly.js (MIT), Figtree (SIL OFL). Mapa © colaboradores de OpenStreetMap (ODbL). Límites: INEGI, Marco Geoestadístico, diciembre de 2025.
