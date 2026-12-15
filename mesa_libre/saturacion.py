"""Semáforo de ocupación y regla de posible cierre."""
from __future__ import annotations

import pandas as pd

from . import config as c


def clasificar(pct) -> str | None:
    if pct is None or pd.isna(pct):
        return None
    if pct <= c.LIMITE_BAJA:
        return "baja"
    return "media" if pct <= c.LIMITE_MEDIA else "alta"


def estado_apertura(pct, abierto) -> str:
    """'abierto', 'cerrado', 'dudoso' (ocupación muy baja sin horario) o 'sin_verificar'."""
    if abierto is not None and not pd.isna(abierto):
        return "abierto" if int(abierto) else "cerrado"
    if pct is None or pd.isna(pct):
        return "sin_verificar"
    return "dudoso" if pct <= c.UMBRAL_POSIBLE_CIERRE else "sin_verificar"
