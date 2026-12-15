"""Acceso a los datos. Recarga sola cuando cambia el CSV y conserva la última versión válida."""
from __future__ import annotations

import json
import logging
import sqlite3
import threading
from contextlib import closing
from pathlib import Path

import pandas as pd

from . import config as c
from .etl import DatosInvalidos, actualizar
from .etl.flujo import huella

log = logging.getLogger("mesa_libre")


class Repositorio:
    def __init__(self, csv: Path | None = None, db: Path | None = None, reporte: Path | None = None):
        self.csv, self.db, self.reporte = Path(csv or c.CSV), Path(db or c.DB), Path(reporte or c.REPORTE)
        self._candado = threading.Lock()
        self._firma = None
        self._df: pd.DataFrame | None = None
        self.info: dict = {}
        self.error: str | None = None

    def _firma_actual(self):
        return tuple((r.stat().st_mtime_ns, r.stat().st_size) if r.exists() else None for r in (self.csv, c.COCINAS))

    def datos(self) -> pd.DataFrame:
        with self._candado:
            firma = self._firma_actual()
            if self._df is None or firma != self._firma:
                self._sincronizar()
                self._firma = firma
            return self._df

    def _sincronizar(self) -> None:
        self.error = None
        try:
            if not self.csv.exists():
                raise DatosInvalidos([f"No existe {self.csv.name}"])
            if self._huella_guardada() != huella(self.csv, c.COCINAS):
                actualizar(self.csv, self.db, self.reporte)
        except (DatosInvalidos, OSError) as e:
            self.error = str(e)
            log.error("CSV rechazado, se conserva la versión anterior: %s", e)
            if self._huella_guardada() is None:
                raise
        self._leer()

    def _huella_guardada(self) -> str | None:
        if not self.db.exists():
            return None
        try:
            with closing(sqlite3.connect(self.db)) as con:
                fila = con.execute("SELECT huella FROM cargas").fetchone()
            return fila[0] if fila else None
        except sqlite3.DatabaseError:
            return None

    def _leer(self) -> None:
        with closing(sqlite3.connect(self.db)) as con:
            df = pd.read_sql("SELECT * FROM restaurantes ORDER BY id", con)
            oc = pd.read_sql("SELECT * FROM ocupacion", con)
            fecha, _, filas, avisos = con.execute("SELECT * FROM cargas").fetchone()
        for campo, prefijo in (("porcentaje", "ocupacion_"), ("abierto", "abierto_")):
            ancho = oc.pivot(index="restaurante_id", columns="momento", values=campo)
            for m in c.MOMENTOS:
                df[prefijo + m] = pd.to_numeric(df["id"].map(ancho[m])).astype(float)
        for col in ("latitud", "longitud", "calificacion", "resenas", "precio_promedio_mxn"):
            df[col] = pd.to_numeric(df[col]).astype(float)
        self._df = df
        self.info = {"fecha_carga": fecha, "filas": filas, "avisos": json.loads(avisos)}
