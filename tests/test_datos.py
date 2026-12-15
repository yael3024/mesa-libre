import pytest

from mesa_libre.etl import DatosInvalidos, actualizar
from mesa_libre.geo import haversine, municipio_de
from mesa_libre import config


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
