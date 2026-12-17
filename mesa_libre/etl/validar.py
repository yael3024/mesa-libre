"""Limpieza y validación. Nunca inventa valores: lo inválido queda vacío o se rechaza."""
from __future__ import annotations

import pandas as pd

from .. import config as c

OCUPACION = [f"ocupacion_{m}" for m in c.MOMENTOS]
ABIERTO = [f"abierto_{m}" for m in c.MOMENTOS]
OBLIGATORIAS = ["id", "nombre", "zona", "latitud", "longitud", "calificacion", "resenas",
                "tipo_cocina", "precio_promedio_mxn", *OCUPACION]
OPCIONALES = ["municipio", "direccion", "foto_url", "foto_credito", "fuente", "fecha_actualizacion", *ABIERTO]
RANGOS = {"calificacion": (0, 5), "resenas": (0, None), "precio_promedio_mxn": (1, None),
          **{o: (0, 100) for o in OCUPACION}}
SI_NO = {"si": 1, "sí": 1, "1": 1, "true": 1, "no": 0, "0": 0, "false": 0}


class DatosInvalidos(Exception):
    """Error grave: no se reemplaza la base de datos vigente."""

    def __init__(self, errores: list[str]):
        super().__init__("; ".join(errores))
        self.errores = errores


def extraer(ruta) -> pd.DataFrame:
    try:
        return pd.read_csv(ruta, dtype=str, encoding="utf-8-sig", keep_default_na=False)
    except FileNotFoundError as e:
        raise DatosInvalidos([f"No existe el archivo {ruta}"]) from e
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as e:
        raise DatosInvalidos([f"No se pudo leer el CSV (guárdalo como CSV UTF-8): {e}"]) from e


def validar(crudo: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    avisos: list[str] = []
    df = crudo.rename(columns=lambda x: x.strip().lower())
    faltan = [x for x in OBLIGATORIAS if x not in df]
    if faltan:
        raise DatosInvalidos([f"Faltan columnas: {', '.join(faltan)}"])
    if df.empty:
        raise DatosInvalidos(["El CSV no tiene restaurantes"])

    df = df[[x for x in OBLIGATORIAS + OPCIONALES if x in df]].fillna("").copy()
    for col in df:
        df[col] = df[col].str.strip().str.replace(r"\s+", " ", regex=True)

    ids = pd.to_numeric(df["id"], errors="coerce")
    if ids.isna().any() or (ids % 1 != 0).any():
        raise DatosInvalidos(["Hay identificadores vacíos o que no son enteros"])
    if ids.duplicated().any():
        rep = sorted(ids[ids.duplicated()].astype(int).unique().tolist())
        raise DatosInvalidos([f"Identificadores repetidos: {rep}"])
    df["id"] = ids.astype(int)

    sin_nombre = df["nombre"] == ""
    if sin_nombre.any():
        avisos.append(f"Se omitieron {int(sin_nombre.sum())} filas sin nombre (id {df.loc[sin_nombre, 'id'].tolist()})")
        df = df[~sin_nombre].copy()
        if df.empty:
            raise DatosInvalidos(["Ninguna fila tiene nombre"])

    for col in ["latitud", "longitud", *RANGOS]:
        num = pd.to_numeric(df[col], errors="coerce").astype(float)
        num = num.where(num.abs() != float("inf"))
        lo, hi = RANGOS.get(col, (None, None))
        mal = num.isna() & (df[col] != "")
        if lo is not None:
            mal |= num < lo
        if hi is not None:
            mal |= num > hi
        if mal.any():
            avisos.append(f"{col}: {int(mal.sum())} valores no válidos quedaron vacíos (id {df.loc[mal, 'id'].tolist()})")
        vacios = df[col] == ""
        if vacios.any():
            avisos.append(f"{col}: {int(vacios.sum())} valores faltantes (id {df.loc[vacios, 'id'].tolist()})")
        df[col] = num.mask(mal)

    fuera = ~(df["latitud"].between(c.LAT_MIN, c.LAT_MAX) & df["longitud"].between(c.LON_MIN, c.LON_MAX))
    if fuera.any():
        avisos.append(f"Coordenadas ausentes o fuera de Querétaro; no aparecerán en el mapa (id {df.loc[fuera, 'id'].tolist()})")
        df.loc[fuera, ["latitud", "longitud"]] = float("nan")

    for col in ("zona", "tipo_cocina"):
        vacio = df[col] == ""
        if vacio.any():
            avisos.append(f"{col}: {int(vacio.sum())} valores faltantes")
            df.loc[vacio, col] = "Sin dato"

    dup = df.duplicated(["nombre", "latitud", "longitud"], keep=False) & df["latitud"].notna()
    if dup.any():
        avisos.append(f"Posibles restaurantes duplicados (id {df.loc[dup, 'id'].tolist()})")

    for col in ABIERTO:
        if col in df:
            val = df[col].str.lower()
            mal = ~val.isin(["", *SI_NO])
            if mal.any():
                avisos.append(f"{col}: usa 'si' o 'no' (id {df.loc[mal, 'id'].tolist()})")
            df[col] = val.map(SI_NO).astype(float)
        else:
            df[col] = float("nan")
    for col in OPCIONALES:
        if col not in df:
            df[col] = ""
    mala = (df["foto_url"] != "") & ~df["foto_url"].str.match(r"^(https://|/static/)")
    if mala.any():
        avisos.append(f"foto_url no válida, usa https:// o /static/ (id {df.loc[mala, 'id'].tolist()})")
        df.loc[mala, "foto_url"] = ""
    return df.reset_index(drop=True), avisos
