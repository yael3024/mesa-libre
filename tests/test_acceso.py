import pytest

from mesa_libre import codigo_enlace, create_app

CLAVE = "clave-de-prueba-ñ/+="


@pytest.fixture
def privado(repo):
    return create_app(repo, clave=CLAVE).test_client()


@pytest.mark.parametrize("ruta", ["/", "/api/panel", "/api/opciones", "/static/js/app.js", "/no-existe", "/entrar/ñ", "/entrar/malo"])
def test_sin_enlace_no_se_ve_nada(privado, ruta):
    r = privado.get(ruta)
    assert r.status_code == 403 and "Set-Cookie" not in r.headers
    assert "WWW-Authenticate" not in r.headers


def test_enlace_secreto_entra_sin_contrasena(privado):
    r = privado.get("/entrar/" + codigo_enlace(CLAVE), headers={"X-Forwarded-Proto": "https"}, base_url="https://localhost")
    assert r.status_code == 302 and r.headers["Location"] == "/"
    assert all(x in r.headers["Set-Cookie"] for x in ("HttpOnly", "Secure", "SameSite=Lax"))
    assert privado.get("/api/panel", base_url="https://localhost").status_code == 200


def test_cambiar_la_clave_anula_el_acceso(repo, privado):
    privado.get("/entrar/" + codigo_enlace(CLAVE))
    cookie = privado.get_cookie("mesa_libre_acceso").value
    otro = create_app(repo, clave="otra").test_client()
    otro.set_cookie("mesa_libre_acceso", cookie)
    assert otro.get("/").status_code == 403


def test_salud_responde_sin_enlace(privado):
    assert privado.get("/api/salud").status_code == 200


def test_en_local_no_hay_candado(cliente):
    assert cliente.get("/").status_code == 200


@pytest.mark.parametrize("publico,estado", [("1", 200), ("0", 403), (None, 403)])
def test_modo_publico(repo, monkeypatch, publico, estado):
    monkeypatch.setenv("MESA_LIBRE_CLAVE", CLAVE)
    monkeypatch.delenv("MESA_LIBRE_PUBLICO", raising=False)
    if publico is not None:
        monkeypatch.setenv("MESA_LIBRE_PUBLICO", publico)
    assert create_app(repo).test_client().get("/").status_code == estado
