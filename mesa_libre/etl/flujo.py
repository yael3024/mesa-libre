"""Orquesta el flujo y reemplaza la base solo si todo salió bien."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime
from pathlib import Path

from .. import config as c
from .transformar import transformar
from .validar import DatosInvalidos, extraer, validar

ESQUEMA = """
DROP TABLE IF EXISTS ocupacion;
DROP TABLE IF EXISTS restaurantes;
DROP TABLE IF EXISTS cargas;
CREATE TABLE restaurantes (
  id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, zona TEXT NOT NULL, municipio TEXT NOT NULL,
  municipio_origen TEXT NOT NULL, latitud REAL, longitud REAL,
  calificacion REAL CHECK (calificacion BETWEEN 0 AND 5), resenas INTEGER CHECK (resenas >= 0),
  tipo_cocina TEXT NOT NULL, categoria_cocina TEXT NOT NULL, precio_promedio_mxn REAL CHECK (precio_promedio_mxn > 0),
  direccion TEXT, foto_url TEXT, foto_credito TEXT, fuente TEXT, fecha_actualizacion TEXT);
CREATE TABLE ocupacion (
  restaurante_id INTEGER NOT NULL REFERENCES restaurantes(id), momento TEXT NOT NULL,
  porcentaje REAL CHECK (porcentaje BETWEEN 0 AND 100), abierto INTEGER CHECK (abierto IN (0, 1)),
  PRIMARY KEY (restaurante_id, momento));
CREATE TABLE cargas (fecha TEXT NOT NULL, huella TEXT NOT NULL, filas INTEGER NOT NULL, avisos TEXT NOT NULL);
"""
COLUMNAS = ["id", "nombre", "zona", "municipio", "municipio_origen", "latitud", "longitud", "calificacion", "resenas",
            "tipo_cocina", "categoria_cocina", "precio_promedio_mxn", "direccion", "foto_url", "foto_credito",
            "fuente", "fecha_actualizacion"]


def huella(*rutas: Path) -> str:
    h = hashlib.sha256()
    for r in rutas:
        h.update(Path(r).read_bytes())
    return h.hexdigest()


def _nulo(v):
    return None if v != v or v == "" else v


def cargar(df, avisos: list[str], marca: str, db: Path) -> None:
    filas = [tuple(map(_nulo, f)) for f in df[COLUMNAS].itertuples(index=False, name=None)]
    ocup = [(int(f["id"]), m, _nulo(f[f"ocupacion_{m}"]), _nulo(f[f"abierto_{m}"]))
            for f in df.to_dict("records") for m in c.MOMENTOS]
    con = sqlite3.connect(db, isolation_level=None)
    try:
        con.execute("BEGIN IMMEDIATE")
        for sentencia in ESQUEMA.split(";"):
            if sentencia.strip():
                con.execute(sentencia)
        con.executemany(f"INSERT INTO restaurantes VALUES ({','.join('?' * len(COLUMNAS))})", filas)
        con.executemany("INSERT INTO ocupacion VALUES (?,?,?,?)", ocup)
        con.execute("INSERT INTO cargas VALUES (?,?,?,?)",
                    (datetime.now().isoformat(timespec="seconds"), marca, len(df), json.dumps(avisos, ensure_ascii=False)))
        con.execute("COMMIT")
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def actualizar(csv: Path | None = None, db: Path | None = None, reporte: Path | None = None) -> dict:
    """Ejecuta el flujo completo y devuelve el reporte de calidad."""
    csv, db, reporte = csv or c.CSV, db or c.DB, reporte or c.REPORTE
    res = {"fecha": datetime.now().isoformat(timespec="seconds"), "archivo": Path(csv).name}
    try:
        limpio, a1 = validar(extraer(csv))
        final, a2 = transformar(limpio)
        cargar(final, a1 + a2, huella(csv, c.COCINAS), db)
        res |= {"estado": "ok", "filas": len(final), "avisos": a1 + a2, "errores": []}
    except DatosInvalidos as e:
        res |= {"estado": "rechazado", "filas": 0, "avisos": [], "errores": e.errores}
        raise
    finally:
        if "estado" in res:
            Path(reporte).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    return res
