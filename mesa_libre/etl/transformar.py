"""Variables derivadas: municipio por coordenadas y categoría de cocina."""
from __future__ import annotations

import pandas as pd

from .. import config as c
from ..geo import municipio_de
from .validar import DatosInvalidos, extraer


def _catalogo() -> pd.Series:
    cat = extraer(c.COCINAS)
    if not {"tipo_cocina", "categoria_cocina"} <= set(cat):
        raise DatosInvalidos(["catalogos/cocinas.csv debe tener las columnas tipo_cocina y categoria_cocina"])
    repetidas = sorted(cat.loc[cat["tipo_cocina"].duplicated(), "tipo_cocina"].unique())
    if repetidas:
        raise DatosInvalidos([f"Cocinas repetidas en catalogos/cocinas.csv: {', '.join(repetidas)}"])
    return cat.set_index("tipo_cocina")["categoria_cocina"]


def transformar(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    df, avisos = df.copy(), []
    df["categoria_cocina"] = df["tipo_cocina"].map(_catalogo())
    nuevas = sorted(df.loc[df["categoria_cocina"].isna(), "tipo_cocina"].unique())
    if nuevas:
        avisos.append(f"Cocinas sin categoría, agrégalas a catalogos/cocinas.csv: {', '.join(nuevas)}")
        df["categoria_cocina"] = df["categoria_cocina"].fillna("Otras")

    calculado = [municipio_de(a, b, c.MUNICIPIOS) if pd.notna(a) else None
                 for a, b in zip(df["latitud"], df["longitud"])]
    df["municipio_origen"] = ["csv" if m else "coordenadas" if k else "sin_dato"
                              for m, k in zip(df["municipio"], calculado)]
    difieren = [int(i) for i, m, k in zip(df["id"], df["municipio"], calculado) if m and k and m != k]
    if difieren:
        avisos.append(f"El municipio del CSV no coincide con las coordenadas (id {difieren})")
    df["municipio"] = [m or k or "Sin dato" for m, k in zip(df["municipio"], calculado)]

    porzona = df.groupby("zona")["municipio"].nunique()
    partidas = sorted(porzona[porzona > 1].index)
    if partidas:
        avisos.append("Zonas repartidas entre dos municipios según las coordenadas; conviene verificarlas: "
                      + ", ".join(partidas))
    return df, avisos
