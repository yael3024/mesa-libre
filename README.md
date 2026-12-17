# Mesa Libre

Proyecto hecho por un equipo sin fines de lucro.

Dashboard interactivo para comparar restaurantes de Querétaro por ocupación estimada, precio, calificación y cercanía.

> Los datos actuales son **de demostración**: no se conoce su fuente ni su fecha. No representan ocupación en tiempo real.

## Iniciar

**Con doble clic:** abre `iniciar.bat`. La primera vez crea el entorno e instala lo necesario.

**Desde Visual Studio Code**

1. Instala [Python 3.12](https://www.python.org/downloads/) y la extensión **Python** de Microsoft.
2. Abre esta carpeta con *Archivo > Abrir carpeta*.
3. Abre una terminal (*Terminal > Nueva terminal*) y ejecuta, solo la primera vez:
   ```powershell
   py -3.12 -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```
4. Presiona **F5**, o ejecuta `.venv\Scripts\python app.py`.
5. Abre <http://localhost:5000>. Para detenerlo, presiona `Ctrl+C` en la terminal.

Si el puerto 5000 está ocupado: `$env:PORT=5050; .venv\Scripts\python app.py`

El mapa de fondo necesita internet. Todo lo demás funciona sin conexión.

## Actualizar los datos

Edita **`datos/restaurantes.csv`** y guárdalo como *CSV UTF-8*. El dashboard lo detecta al recargar la página. Si ese archivo o `datos/catalogos/cocinas.csv` tiene un error grave, se conserva la versión anterior y aparece un aviso.

Para revisar el archivo antes: `.venv\Scripts\python scripts/actualizar_datos.py`

**Lo más útil que puedes agregar** son las columnas `abierto_desayuno`, `abierto_comida`, `abierto_tarde`, `abierto_cena` y `abierto_noche`, con `si` o `no`. Con ellas, el recomendador deja de adivinar qué lugares están cerrados. Las demás columnas están en el [diccionario de datos](docs/DICCIONARIO.md).

## Comprobar que funciona

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt   # solo la primera vez
.venv\Scripts\python -m pytest
.venv\Scripts\python scripts/evaluar_recomendador.py
```

GitHub ejecuta estas pruebas en cada cambio que subes.

## Carpetas

```
app.py                  Arranque
iniciar.bat             Arranque con doble clic
datos/
  restaurantes.csv      Fuente de datos: edita este
  catalogos/            Categorías de cocina y límites municipales (INEGI)
  referencia/           Imagen y logo originales
  mesa_libre.db         SQLite; se genera sola
mesa_libre/
  config.py             Umbrales, pesos y textos ajustables
  etl/                  Extraer, validar, transformar y cargar
  repositorio.py        Lectura y recarga automática
  filtros.py            Filtros y conteos conectados
  saturacion.py         Semáforo y posible cierre
  geo.py                Distancias y municipios
  estadistica.py        Indicadores y análisis
  recomendador.py       Puntuación y similares
  api.py                Servicios JSON
  templates/, static/   Interfaz
scripts/                Actualizar datos y evaluar el recomendador
tests/                  Pruebas automáticas
docs/                   Documentación
```

## Documentación

- [Documentación técnica](docs/TECNICA.md): arquitectura, flujo de datos, algoritmo y API
- [Diccionario de datos](docs/DICCIONARIO.md)
- [Publicación en internet](docs/PUBLICACION.md)
