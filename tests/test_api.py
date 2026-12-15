import pytest


def test_panel_completo(cliente):
    j = cliente.get("/api/panel?momento=comida").get_json()
    assert j["kpis"] == {"total": 40, "cumplen": 40, "ocupacion": 74.4, "precio": 363, "calificacion": 4.49,
                         "niveles": {"baja": 1, "media": 12, "alta": 27}, "sin_dato": 0}
    assert len(j["recomendaciones"]["lista"]) == 5


def test_kpis_coinciden_con_lo_filtrado(cliente):
    j = cliente.get("/api/panel?momento=noche&zona=Centro&nivel=baja").get_json()
    assert j["kpis"]["cumplen"] == len(j["restaurantes"]) == j["kpis"]["niveles"]["baja"]
    assert all(r["zona"] == "Centro" and r["ocupacion"] <= 40 for r in j["restaurantes"])


def test_sin_resultados_no_falla(cliente):
    j = cliente.get("/api/panel?q=noexiste").get_json()
    assert j["kpis"]["cumplen"] == 0 and j["kpis"]["ocupacion"] is None and j["recomendaciones"]["lista"] == []


@pytest.mark.parametrize("q", ["momento=x", "precio_max=abc", "lat=20", "nivel=z", "bbox=1,2", "ids=a", "perfil=x", "calif_min=nan",
                               "perfil=propio&peso_calidad=0", "lat=500&lon=0"])
def test_parametros_invalidos_dan_400(cliente, q):
    r = cliente.get("/api/panel?" + q)
    assert r.status_code == 400 and r.get_json()["error"]


def test_detalle(cliente):
    j = cliente.get("/api/restaurantes/6?momento=comida").get_json()
    # Desayuno tiene 10 %, pero sin horario verificado no se ofrece como mejor hora.
    assert j["menor_ocupacion"] == {"momento": "tarde", "pct": 35}
    assert len(j["similares"]) == 4


def test_detalle_inexistente(cliente):
    assert cliente.get("/api/restaurantes/999").status_code == 404


def test_javascript_con_mime_correcto(cliente):
    assert cliente.get("/static/js/app.js").mimetype == "text/javascript"


def test_portada_y_municipios(cliente):
    assert cliente.get("/").status_code == 200
    assert len(cliente.get("/api/municipios.geojson").get_json(force=True)["features"]) == 18


def test_datos_incompletos_responden(cliente, editar):
    def fn(df):
        for col in ["latitud", "calificacion", "resenas", "precio_promedio_mxn", "ocupacion_comida"]:
            df.loc[0, col] = ""
        return df
    editar(fn)
    assert cliente.get("/api/panel?lat=20.59&lon=-100.39").get_json()["kpis"]["sin_dato"] == 1
    assert cliente.get("/api/restaurantes/1").get_json()["latitud"] is None


def test_horario_confirmado_vuelve_a_recomendarse(cliente, editar):
    def fn(df):
        df["abierto_desayuno"] = ""
        df.loc[df["id"] == "33", "abierto_desayuno"] = "si"
        df.loc[df["id"] == "12", "abierto_desayuno"] = "si"
        df.loc[df["id"] == "9", "abierto_desayuno"] = "no"
        return df
    editar(fn)
    j = cliente.get("/api/panel?momento=desayuno").get_json()
    assert j["recomendaciones"]["excluidos"] == {"cerrado": 1, "dudoso": 20, "sin_dato": 0}
