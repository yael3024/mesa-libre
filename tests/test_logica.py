import pandas as pd
import pytest

from mesa_libre import config as c
from mesa_libre.filtros import Filtros, aplicar, preparar
from mesa_libre.recomendador import calidad_ajustada, cadena, puntuar, recomendar, similares
from mesa_libre.saturacion import clasificar, estado_apertura

CENTRO = (20.5925, -100.392)


def base(repo, **f):
    return preparar(repo.datos(), Filtros(**f))


@pytest.mark.parametrize("pct,nivel", [(0, "baja"), (40, "baja"), (40.1, "media"), (70, "media"), (70.1, "alta"), (100, "alta"), (None, None)])
def test_semaforo(pct, nivel):
    assert clasificar(pct) == nivel


@pytest.mark.parametrize("pct,abierto,estado", [(10, None, "dudoso"), (15, None, "dudoso"), (16, None, "sin_verificar"), (10, 1, "abierto"), (80, 0, "cerrado")])
def test_apertura(pct, abierto, estado):
    assert estado_apertura(pct, abierto) == estado


def test_busqueda_sin_acentos(repo):
    df = base(repo)
    assert len(aplicar(df, Filtros(q="alamos"))[0]) == 4


def test_filtros_combinados(repo):
    r, _ = aplicar(base(repo), Filtros(cocinas=["Taquería"], precio_max=140))
    assert set(r["nombre"]) == {"Tacos El Pata Centro", "Tacos Don Chucho", "Tacos Don Luis El Refugio"}


def test_faceta_ignora_su_propio_filtro(repo):
    _, fac = aplicar(base(repo), Filtros(zonas=["Centro"]))
    zonas = {x["valor"]: x["n"] for x in fac["zonas"]}
    assert zonas["Juriquilla"] == 6
    assert sum(x["n"] for x in fac["cocinas"]) == 9


def test_puntos_entre_0_y_100(repo):
    df = base(repo, origen=CENTRO)
    for p in c.PERFILES.values():
        assert puntuar(df, df, p["pesos"], "Mexicana")["puntos"].between(0, 100).all()


def test_puntuacion_no_depende_del_filtro(repo):
    df = base(repo, origen=CENTRO)
    pesos = c.PERFILES["equilibrado"]["pesos"]
    todo = puntuar(df, df, pesos).set_index("id")["puntos"]
    parte = puntuar(df[df["zona"] == "Centro"], df, pesos).set_index("id")["puntos"]
    pd.testing.assert_series_equal(todo.loc[parte.index], parte)


@pytest.mark.parametrize("perfil,col,mejor_bajo", [("tranquilo", "ocupacion", True), ("economico", "precio_promedio_mxn", True), ("calidad", "calificacion", False), ("cercano", "distancia_km", True)])
def test_cada_prioridad_mejora_su_variable(repo, perfil, col, mejor_bajo):
    df = base(repo, origen=CENTRO)

    def media(p):
        ids = [x["id"] for x in recomendar(df, df, c.PERFILES[p]["pesos"], diversificar=False)["lista"]]
        return df[df["id"].isin(ids)][col].mean()

    assert media(perfil) <= media("equilibrado") if mejor_bajo else media(perfil) >= media("equilibrado")


def test_sin_ubicacion_se_reparte_el_peso(repo):
    df = base(repo)
    r = puntuar(df, df, {"ocupacion": 50, "cercania": 50})
    pd.testing.assert_series_equal(r["puntos"], 100 - df["ocupacion"], check_names=False)


def test_no_recomienda_posibles_cerrados(repo):
    df = base(repo, momento="desayuno")
    r = recomendar(df, df, c.PERFILES["tranquilo"]["pesos"])
    assert r["excluidos"]["dudoso"] == 21
    assert df[df["id"].isin([x["id"] for x in r["lista"]])]["ocupacion"].min() > c.UMBRAL_POSIBLE_CIERRE


def test_diversidad(repo):
    df = base(repo, origen=CENTRO)
    for p in c.PERFILES.values():
        r = df[df["id"].isin([x["id"] for x in recomendar(df, df, p["pesos"])["lista"]])]
        assert r["categoria_cocina"].value_counts().max() <= c.MAX_POR_CATEGORIA
        assert r["nombre"].map(cadena).is_unique


def test_calidad_desconfia_de_pocas_resenas():
    b = pd.DataFrame({"calificacion": [5.0, 4.6, 4.0], "resenas": [2.0, 3000.0, 3000.0]})
    a = calidad_ajustada(b, b)
    assert a[0] < a[1]


def test_similares_prefieren_la_misma_cocina(repo):
    s = similares(base(repo), 6)
    assert len(s) == 4 and 6 not in set(s["id"]) and set(s["categoria_cocina"]) == {"Taquería"}
