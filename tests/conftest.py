import shutil

import pandas as pd
import pytest

from mesa_libre import config, create_app
from mesa_libre.repositorio import Repositorio


@pytest.fixture
def rutas(tmp_path):
    """Copia aislada: las pruebas nunca tocan los datos reales."""
    csv = tmp_path / "restaurantes.csv"
    shutil.copy(config.DATOS / "restaurantes.csv", csv)
    return {"csv": csv, "db": tmp_path / "prueba.db", "reporte": tmp_path / "reporte.json"}


@pytest.fixture
def repo(rutas):
    return Repositorio(**rutas)


@pytest.fixture
def cliente(repo):
    return create_app(repo).test_client()


@pytest.fixture
def editar(rutas):
    """editar(funcion) modifica el CSV de prueba como lo haría una persona."""
    def _editar(fn):
        df = pd.read_csv(rutas["csv"], dtype=str, keep_default_na=False)
        df = fn(df)
        df.to_csv(rutas["csv"], index=False, encoding="utf-8")
    return _editar
