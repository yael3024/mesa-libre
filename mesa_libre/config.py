"""Parámetros del proyecto. Todo lo ajustable vive aquí."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"
CSV = DATOS / "restaurantes.csv"
DB = DATOS / "mesa_libre.db"
REPORTE = DATOS / "reporte_calidad.json"
COCINAS = DATOS / "catalogos" / "cocinas.csv"
MUNICIPIOS = DATOS / "catalogos" / "municipios.geojson"

MOMENTOS = {
    "desayuno": "Desayuno",
    "comida": "Comida",
    "tarde": "Tarde",
    "cena": "Cena",
    "noche": "Noche",
}

# Semáforo: verde <= 40, amarillo <= 70, rojo <= 100
LIMITE_BAJA = 40
LIMITE_MEDIA = 70
NIVELES = {"baja": "Poco concurrido", "media": "Ocupación media", "alta": "Alta ocupación"}

# Sin horarios verificados, una ocupación tan baja puede significar "cerrado".
UMBRAL_POSIBLE_CIERRE = 15

# Caja que contiene al estado de Querétaro (validación de coordenadas)
LAT_MIN, LAT_MAX = 20.0, 21.7
LON_MIN, LON_MAX = -100.65, -99.0

# Recomendador
PERFILES = {
    "equilibrado": {"nombre": "Equilibrado", "pesos": {"ocupacion": 30, "calidad": 25, "precio": 20, "cercania": 25}},
    "tranquilo": {"nombre": "Menos concurrido", "pesos": {"ocupacion": 55, "calidad": 15, "precio": 15, "cercania": 15}},
    "economico": {"nombre": "Económico", "pesos": {"ocupacion": 15, "calidad": 15, "precio": 55, "cercania": 15}},
    "calidad": {"nombre": "Mejor calificado", "pesos": {"ocupacion": 15, "calidad": 55, "precio": 15, "cercania": 15}},
    "cercano": {"nombre": "Cercano", "pesos": {"ocupacion": 15, "calidad": 15, "precio": 15, "cercania": 55}},
}
ESCALA_DISTANCIA_KM = 3.0      # a esta distancia la cercanía vale 1/e = 0.37
BONO_COCINA = 10               # puntos extra por cocina preferida
MAX_POR_CATEGORIA = 2          # diversidad dentro de las recomendaciones
MAX_POR_CADENA = 1
TOTAL_RECOMENDACIONES = 5

ORIGEN_DATOS = "Datos de demostración: estimaciones de procedencia no verificada."
