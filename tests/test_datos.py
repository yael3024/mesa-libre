import shutil
import sqlite3
from contextlib import closing

import pandas as pd
import pytest

from mesa_libre import config, create_app
from mesa_libre.etl import DatosInvalidos, actualizar
from mesa_libre.geo import haversine, municipio_de
from mesa_libre.repositorio import Repositorio


def poner(col, fila, valor):
    def fn(df):
        df.loc[fila, col] = valor
        return df
    return fn


def test_carga_los_40_restaurantes(rutas):
    r = actualizar(**rutas)
    assert r["estado"] == "ok" and r["filas"] == 40


def test_conserva_los_valores_del_csv(repo):
    r = repo.datos().set_index("id").loc[1]
    assert (r["nombre"], r["precio_promedio_mxn"], r["ocupacion_desayuno"], r["ocupacion_noche"]) == ("La Mariposa", 160, 88, 10)


def test_columna_faltante_se_rechaza(rutas, editar):
    editar(lambda df: df.drop(columns="zona"))
    with pytest.raises(DatosInvalidos, match="zona"):
        actualizar(**rutas)


def test_id_repetido_se_rechaza(rutas, editar):
    editar(poner("id", 1, "1"))
    with pytest.raises(DatosInvalidos, match="repetidos"):
        actualizar(**rutas)


@pytest.mark.parametrize("col,valor", [("ocupacion_comida", "140"), ("ocupacion_comida", ""), ("calificacion", "abc"), ("precio_promedio_mxn", "-5")])
def test_valor_invalido_queda_vacio_y_avisa(rutas, editar, repo, col, valor):
    editar(poner(col, 0, valor))
    assert repo.datos()[col].isna().sum() == 1
    assert any(a.startswith(col) for a in repo.info["avisos"])


def test_coordenada_fuera_del_estado_no_va_al_mapa(editar, repo):
    editar(poner("latitud", 0, "19.43"))
    assert repo.datos().loc[0, ["latitud", "longitud"]].isna().all()


def test_cocina_nueva_va_a_otras(editar, repo):
    editar(poner("tipo_cocina", 0, "Peruana"))
    assert repo.datos().loc[0, "categoria_cocina"] == "Otras"


def test_recarga_al_cambiar_el_csv(editar, repo):
    assert len(repo.datos()) == 40
    editar(lambda df: df.iloc[:-3])
    assert len(repo.datos()) == 37


def test_csv_roto_conserva_la_version_anterior(rutas, repo):
    repo.datos()
    rutas["csv"].write_text("esto,no\nes,valido\n", encoding="utf-8")
    assert len(repo.datos()) == 40
    assert "Faltan columnas" in repo.error


def test_haversine():
    assert haversine(20.59, -100.39, 20.59, -100.39) == 0
    assert haversine(0, 0, 1, 0) == pytest.approx(111.195, abs=0.01)


@pytest.mark.parametrize("lat,lon,esperado", [(20.5931, -100.3934, "Querétaro"), (20.6735, -100.3268, "El Marqués"), (20.3889, -99.9961, "San Juan del Río"), (19.43, -99.13, None)])
def test_municipio_por_coordenadas(lat, lon, esperado):
    assert municipio_de(lat, lon, config.MUNICIPIOS) == esperado


def test_foto_solo_https_o_local(editar, repo):
    def fn(df):
        df["foto_url"] = ""
        df.loc[0, "foto_url"] = "http://ejemplo.com/a.jpg"
        df.loc[1, "foto_url"] = "https://ejemplo.com/a.jpg"
        df.loc[2, "foto_url"] = "/static/img/pin.png"
        return df
    editar(fn)
    fotos = repo.datos()["foto_url"]
    assert pd.isna(fotos[0]) and fotos[1].startswith("https://") and fotos[2].startswith("/static/")
    assert any("foto_url" in a for a in repo.info["avisos"])


# ---------- Archivos dañados ----------
@pytest.fixture
def catalogo(tmp_path, monkeypatch):
    """Copia del catálogo de cocinas: el real no se toca."""
    copia = tmp_path / "cocinas.csv"
    shutil.copy(config.COCINAS, copia)
    monkeypatch.setattr(config, "COCINAS", copia)
    return copia


def repetir_cocina(catalogo):
    catalogo.write_text(catalogo.read_text(encoding="utf-8").rstrip("\n") + "\nMexicana,Otra\n", encoding="utf-8")


def test_cocina_repetida_conserva_la_version_anterior(catalogo, repo):
    repo.datos()
    repetir_cocina(catalogo)
    assert len(repo.datos()) == 40
    assert "Mexicana" in repo.error


def test_cocina_repetida_sin_version_anterior_explica_el_error(catalogo, repo):
    repetir_cocina(catalogo)
    r = create_app(repo).test_client().get("/api/panel")
    assert r.status_code == 503 and "Mexicana" in r.get_json()["detalle"][0]


def danar(db):
    db.write_bytes(b"esto no es una base de datos" * 100)
    for sufijo in ("-wal", "-shm"):
        db.with_name(db.name + sufijo).write_bytes(b"sobrante")


def test_base_danada_se_respalda_y_se_reconstruye(rutas, caplog):
    Repositorio(**rutas).datos()
    danar(rutas["db"])
    danado = rutas["db"].read_bytes()
    repo = Repositorio(**rutas)
    assert len(repo.datos()) == 40 and repo.error is None
    assert rutas["db"].with_name("prueba.db.corrupt").read_bytes() == danado
    assert not any(rutas["db"].with_name("prueba.db" + s).exists() for s in ("-wal", "-shm"))
    assert "dañada" in caplog.text


def test_base_con_paginas_rotas_se_reconstruye(rutas):
    """La cabecera y la tabla cargas se leen bien, pero el resto no."""
    Repositorio(**rutas).datos()
    datos = rutas["db"].read_bytes()
    with closing(sqlite3.connect(rutas["db"])) as con:
        tam = con.execute("PRAGMA page_size").fetchone()[0]
        raiz = con.execute("SELECT rootpage FROM sqlite_master WHERE name = 'restaurantes'").fetchone()[0]
    i = (raiz - 1) * tam
    rutas["db"].write_bytes(datos[:i] + b"\xff" * tam + datos[i + tam:])
    assert len(Repositorio(**rutas).datos()) == 40
    assert rutas["db"].with_name("prueba.db.corrupt").exists()


def test_base_danada_y_csv_invalido_responde_503(rutas):
    danar(rutas["db"])
    rutas["csv"].write_text("esto,no\nes,valido\n", encoding="utf-8")
    r = create_app(Repositorio(**rutas)).test_client().get("/api/panel")
    assert r.status_code == 503 and "Faltan columnas" in r.get_json()["detalle"][0]


def test_base_bloqueada_no_se_borra(rutas, monkeypatch):
    Repositorio(**rutas).datos()
    antes = rutas["db"].read_bytes()
    conectar = sqlite3.connect
    monkeypatch.setattr(sqlite3, "connect", lambda *a, **k: conectar(*a, **{**k, "timeout": 0}))
    with closing(conectar(rutas["db"], isolation_level=None)) as otro:
        otro.execute("BEGIN EXCLUSIVE")
        with pytest.raises(sqlite3.OperationalError):
            Repositorio(**rutas).datos()
        otro.execute("ROLLBACK")
    assert rutas["db"].read_bytes() == antes
    assert not rutas["db"].with_name("prueba.db.corrupt").exists()
    assert len(Repositorio(**rutas).datos()) == 40
