"""Indicadores y estadísticas descriptivas sobre los restaurantes filtrados."""
from __future__ import annotations

import pandas as pd

from . import config as c
from .saturacion import clasificar


def _media(s: pd.Series, dec: int = 1):
    return None if s.dropna().empty else round(float(s.mean()), dec)


def indicadores(df: pd.DataFrame, total: int) -> dict:
    n = df["nivel"].value_counts()
    return {"total": total, "cumplen": len(df), "ocupacion": _media(df["ocupacion"]),
            "precio": _media(df["precio_promedio_mxn"], 0), "calificacion": _media(df["calificacion"], 2),
            "niveles": {k: int(n.get(k, 0)) for k in c.NIVELES}, "sin_dato": int(df["nivel"].isna().sum())}


def _grupo(df: pd.DataFrame, por: str, col: str, dec: int) -> list[dict]:
    g = df.groupby(por)[col].agg(["mean", "count"])
    g = g[g["count"] > 0].sort_values("mean", ascending=False)
    return [{"nombre": k, "valor": round(float(f["mean"]), dec), "n": int(f["count"])} for k, f in g.iterrows()]


def _correlacion(df: pd.DataFrame, x: str, y: str) -> dict:
    par = df[[x, y]].dropna()
    # Con menos de 10 puntos, o sin variación, la r no es interpretable.
    util = len(par) >= 10 and par[x].nunique() > 1 and par[y].nunique() > 1
    return {"n": len(par), "r": round(float(par[x].corr(par[y])), 2) if util else None}


def analisis(df: pd.DataFrame) -> dict:
    horario = []
    for m, nombre in c.MOMENTOS.items():
        serie = df[f"ocupacion_{m}"]
        niveles = [clasificar(x) for x in serie]
        horario.append({"momento": m, "nombre": nombre, "media": _media(serie), "n": int(serie.count()),
                        "niveles": {k: niveles.count(k) for k in c.NIVELES}})
    cocinas = df["categoria_cocina"].value_counts()
    return {"horario": horario,
            "zonas": _grupo(df, "zona", "ocupacion", 1),
            "cocinas": [{"nombre": k, "valor": int(v), "n": int(v)} for k, v in cocinas.items()],
            "precios": _grupo(df, "categoria_cocina", "precio_promedio_mxn", 0),
            "correlaciones": {"precio": _correlacion(df, "precio_promedio_mxn", "calificacion"),
                              "resenas": _correlacion(df, "resenas", "calificacion")}}
