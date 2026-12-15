"""Procesamiento geoespacial: distancias y asignación de municipio."""
from __future__ import annotations

import json
from functools import lru_cache
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

RADIO_TIERRA_KM = 6371.0088


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distancia en línea recta sobre la esfera, en kilómetros."""
    lat1, lon1, lat2, lon2 = map(radians, (lat1, lon1, lat2, lon2))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * RADIO_TIERRA_KM * asin(min(1.0, sqrt(h)))


def _en_anillo(lon: float, lat: float, anillo: list) -> bool:
    dentro = False
    for (x1, y1), (x2, y2) in zip(anillo, anillo[1:]):
        if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
            dentro = not dentro
    return dentro


@lru_cache(maxsize=4)
def cargar_municipios(ruta: Path) -> dict:
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def municipio_de(lat: float, lon: float, ruta: Path) -> str | None:
    """Municipio cuyo polígono (INEGI) contiene el punto, o None."""
    for f in cargar_municipios(ruta)["features"]:
        for exterior, *huecos in f["geometry"]["coordinates"]:
            if _en_anillo(lon, lat, exterior) and not any(_en_anillo(lon, lat, h) for h in huecos):
                return f["properties"]["nombre"]
    return None
