"""Recomendador por reglas: filtra, normaliza, pondera, diversifica y explica.

Las escalas se calculan sobre TODO el catálogo, no sobre lo filtrado, para que
la puntuación de un restaurante no cambie al mover un filtro.
"""
from __future__ import annotations

from math import exp, log

import pandas as pd

from . import config as c
from .filtros import sin_acentos

VARIABLES = ("ocupacion", "calidad", "precio", "cercania")


def _log(s: pd.Series) -> pd.Series:
    return s.map(log, na_action="ignore").astype(float)


def _minmax(s: pd.Series, base: pd.Series) -> pd.Series:
    lo, hi = base.min(), base.max()
    if pd.isna(lo) or hi == lo:
        return s.where(s.isna(), 0.5)
    return ((s - lo) / (hi - lo)).clip(0, 1)


def calidad_ajustada(df: pd.DataFrame, base: pd.DataFrame) -> pd.Series:
    """Promedio bayesiano: con pocas reseñas, la nota se acerca a la media general."""
    media, mediana = base["calificacion"].mean(), base["resenas"].median()
    m = 1.0 if pd.isna(mediana) else max(1.0, mediana)
    v = df["resenas"].fillna(0)
    return (v * df["calificacion"] + m * media) / (v + m)


def cadena(nombre: str) -> str:
    """'Tacos El Pata Centro' y 'Tacos El Pata Zaragoza' comparten las tres primeras palabras."""
    p = sin_acentos(nombre).split()
    return " ".join(p[:3] if len(p) >= 4 else p)


def puntuar(df: pd.DataFrame, catalogo: pd.DataFrame, pesos: dict, cocina_preferida: str | None = None) -> pd.DataFrame:
    v = pd.DataFrame(index=df.index)
    v["ocupacion"] = 1 - df["ocupacion"] / 100
    v["calidad"] = _minmax(calidad_ajustada(df, catalogo), calidad_ajustada(catalogo, catalogo))
    v["precio"] = 1 - _minmax(_log(df["precio_promedio_mxn"]), _log(catalogo["precio_promedio_mxn"]))
    v["cercania"] = df["distancia_km"].map(lambda d: exp(-d / c.ESCALA_DISTANCIA_KM), na_action="ignore").astype(float)
    w = pd.Series(pesos, dtype=float).reindex(v.columns).fillna(0)
    disponible = v.notna().astype(float).mul(w, axis=1).sum(axis=1)   # reparte el peso de lo que falta
    bruto = v.fillna(0).mul(w, axis=1).sum(axis=1)
    puntos = 100 * (bruto / disponible.where(disponible > 0)).fillna(0)
    if cocina_preferida:
        puntos = puntos + c.BONO_COCINA * (df["categoria_cocina"] == cocina_preferida)
    return df.assign(puntos=puntos.clip(0, 100), **{f"v_{k}": v[k] for k in VARIABLES})


def _motivos(f: pd.Series, pesos: dict, cocina: str | None) -> list[str]:
    textos = {"ocupacion": lambda: f"{f['ocupacion']:.0f} % de ocupación",
              "calidad": lambda: f"{f['calificacion']:.1f} de calificación",
              "precio": lambda: f"${f['precio_promedio_mxn']:,.0f} en promedio",
              "cercania": lambda: f"a {f['distancia_km']:.1f} km"}
    aporte = {k: f[f"v_{k}"] * pesos.get(k, 0) for k in VARIABLES if pd.notna(f[f"v_{k}"]) and pesos.get(k, 0) > 0}
    mejores = sorted(aporte, key=aporte.get, reverse=True)[:2]
    return (["tu cocina preferida"] if cocina and f["categoria_cocina"] == cocina else []) + [textos[k]() for k in mejores]


def recomendar(df: pd.DataFrame, catalogo: pd.DataFrame, pesos: dict, cocina_preferida: str | None = None,
               total: int = c.TOTAL_RECOMENDACIONES, diversificar: bool = True) -> dict:
    """df: filas ya filtradas y preparadas. Excluye cerrados, dudosos y sin dato de ocupación."""
    valido = df["ocupacion"].notna() & ~df["apertura"].isin(["cerrado", "dudoso"])
    excluidos = {"cerrado": int((df["apertura"] == "cerrado").sum()),
                 "dudoso": int((df["apertura"] == "dudoso").sum()),
                 "sin_dato": int((df["ocupacion"].isna() & (df["apertura"] != "cerrado")).sum())}
    orden = puntuar(df[valido], catalogo, pesos, cocina_preferida)
    orden = orden.sort_values(["puntos", "ocupacion", "v_calidad", "id"], ascending=[False, True, False, True])
    una_sola = orden["categoria_cocina"].nunique() <= 1
    elegidos, por_cat, por_cad = [], {}, {}
    for _, f in orden.iterrows():
        cat, cad = f["categoria_cocina"], cadena(f["nombre"])
        tope = total if una_sola or cat == cocina_preferida else c.MAX_POR_CATEGORIA
        if diversificar and (por_cat.get(cat, 0) >= tope or por_cad.get(cad, 0) >= c.MAX_POR_CADENA):
            continue
        por_cat[cat], por_cad[cad] = por_cat.get(cat, 0) + 1, por_cad.get(cad, 0) + 1
        elegidos.append({"id": int(f["id"]), "puntos": round(float(f["puntos"]), 1),
                         "motivos": _motivos(f, pesos, cocina_preferida),
                         "componentes": {k: None if pd.isna(f[f"v_{k}"]) else round(float(f[f"v_{k}"]), 3)
                                         for k in VARIABLES}})
        if len(elegidos) == total:
            break
    return {"lista": elegidos, "excluidos": excluidos}


def similares(df: pd.DataFrame, rid: int, n: int = 4) -> pd.DataFrame:
    """Vecinos por precio y calificación; se prefiere la misma categoría de cocina."""
    yo = df.loc[df["id"] == rid].iloc[0]
    otros = df[df["id"] != rid]

    def dif(col: pd.Series) -> pd.Series:
        rango, valor = col.max() - col.min(), col.loc[yo.name]
        if pd.isna(valor) or not rango:
            return pd.Series(0.0, index=otros.index)
        return ((col.loc[otros.index] - valor).abs() / rango).fillna(1)

    d = (dif(_log(df["precio_promedio_mxn"])) + 0.5 * dif(df["calificacion"])
         + (otros["categoria_cocina"] != yo["categoria_cocina"]).astype(float))
    return otros.assign(_d=d).sort_values(["_d", "id"]).head(n)
