import pytest

from mesa_libre import create_app


@pytest.fixture
def privado(repo):
    return create_app(repo, clave="clave-de-prueba-ñ").test_client()


@pytest.mark.parametrize("ruta", ["/", "/api/panel", "/api/opciones", "/static/js/app.js", "/no-existe"])
def test_sin_clave_no_se_ve_nada(privado, ruta):
    r = privado.get(ruta)
    assert r.status_code == 401 and "Basic" in r.headers["WWW-Authenticate"]


def test_clave_incorrecta(privado):
    assert privado.get("/", auth=("x", "otra")).status_code == 401


def test_clave_correcta(privado):
    assert privado.get("/api/panel", auth=("cualquiera", "clave-de-prueba-ñ")).status_code == 200


def test_salud_no_pide_clave(privado):
    assert privado.get("/api/salud").status_code == 200
