"""Filtros del panel. Cada faceta cuenta sus opciones aplicando los demás filtros."""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field

import pandas as pd

from . import config as c
from .geo import haversine
from .saturacion import clasificar, estado_apertura

FACETAS = {"municipios": "municipio", "zonas": "zona", "cocinas": "categoria_cocina", "niveles": "nivel"}


def sin_acentos(texto: str) -> str:
    return "".join(x for x in unicodedata.normalize("NFD", str(texto).lower()) if unicodedata.category(x) != "Mn")


@dataclass
class Filtros:
    momento: str = "comida"
    q: str = ""
    municipios: list[str] = field(default_factory=list)
    zonas: list[str] = field(default_factory=list)
    cocinas: list[str] = field(default_factory=list)
    niveles: list[str] = field(default_factory=list)
    precio_min: float | None = None
    precio_max: float | None = None
    calif_min: float | None = None
    origen: tuple[float, float] | None = None
    dist_max: float | None = None
    bbox: tuple[float, float, float, float] | None = None  # sur, oeste, norte, este
    ids: list[int] | None = None


def preparar(df: pd.DataFrame, f: Filtros) -> pd.DataFrame:
    """Añade las columnas que dependen del horario y del origen elegidos."""
    df = df.copy()
    df["ocupacion"] = df[f"ocupacion_{f.momento}"]
    df["nivel"] = [clasificar(x) for x in df["ocupacion"]]
    df["apertura"] = [estado_apertura(o, a) for o, a in zip(df["ocupacion"], df[f"abierto_{f.momento}"])]
    df["distancia_km"] = [haversine(*f.origen, a, b) if f.origen and pd.notna(a) else float("nan")
                          for a, b in zip(df["latitud"], df["longitud"])]
    return df


def _mascaras(df: pd.DataFrame, f: Filtros) -> dict[str, pd.Series]:
    m: dict[str, pd.Series] = {}
    if f.q.strip():
        texto = (df["nombre"] + " " + df["zona"] + " " + df["tipo_cocina"] + " " + df["municipio"]).map(sin_acentos)
        m["q"] = pd.Series(True, index=df.index)
        for palabra in sin_acentos(f.q).split():
            m["q"] &= texto.str.contains(palabra, regex=False)
    for clave, col in FACETAS.items():
        if getattr(f, clave):
            m[clave] = df[col].isin(getattr(f, clave))
    if f.precio_min is not None:
        m["precio_min"] = df["precio_promedio_mxn"] >= f.precio_min
    if f.precio_max is not None:
        m["precio_max"] = df["precio_promedio_mxn"] <= f.precio_max
    if f.calif_min is not None:
        m["calif_min"] = df["calificacion"] >= f.calif_min
    if f.origen and f.dist_max is not None:
        m["dist_max"] = df["distancia_km"] <= f.dist_max
    if f.bbox:
        s, o, n, e = f.bbox
        m["bbox"] = df["latitud"].between(s, n) & df["longitud"].between(o, e)
    if f.ids is not None:
        m["ids"] = df["id"].isin(f.ids)
    return m


def aplicar(df: pd.DataFrame, f: Filtros) -> tuple[pd.DataFrame, dict]:
    """Devuelve las filas que cumplen y los conteos por opción."""
    mascaras = _mascaras(df, f)

    def unir(excepto: str | None = None) -> pd.Series:
        total = pd.Series(True, index=df.index)
        for clave, mask in mascaras.items():
            if clave != excepto:
                total &= mask
        return total

    facetas = {}
    for clave, col in FACETAS.items():
        conteo = df.loc[unir(clave), col].value_counts()
        opciones = list(c.NIVELES) if clave == "niveles" else sorted(df[col].unique(), key=sin_acentos)
        facetas[clave] = [{"valor": v, "n": int(conteo.get(v, 0))} for v in opciones]
    return df[unir()], facetas
