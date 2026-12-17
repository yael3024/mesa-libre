"""Caché, cabeceras y coherencia entre el servidor y la interfaz."""
import re

import pytest

from mesa_libre import config

ESTATICOS = config.RAIZ / "mesa_libre" / "static"
PROPIOS = [config.RAIZ / "mesa_libre" / "templates" / "index.html", ESTATICOS / "css" / "estilos.css", *(ESTATICOS / "js").glob("*.js")]
VENDOR = re.compile(r"""vendor/([^"')\s?]+)(\?v=[\w.]+)?""")


def enlaces():
    return [(a.name, *m.groups()) for a in PROPIOS for m in VENDOR.finditer(a.read_text(encoding="utf-8"))]


def test_toda_libreria_lleva_version_y_existe():
    assert len(enlaces()) >= 7
    for archivo, ruta, version in enlaces():
        assert version, f"{archivo}: falta ?v= en vendor/{ruta}"
        assert (ESTATICOS / "vendor" / ruta).is_file()


def test_la_fuente_se_pide_con_una_sola_direccion():
    assert len({v for _, ruta, v in enlaces() if ruta.endswith(".woff2")}) == 1


@pytest.mark.parametrize("libreria,ruta", [("Leaflet", "leaflet/leaflet.js"), ("plotly", "plotly-cartesian.min.js")])
def test_la_version_del_enlace_es_la_del_archivo(libreria, ruta):
    version = next(v for _, r, v in enlaces() if r == ruta).removeprefix("?v=")
    texto = (ESTATICOS / "vendor" / ruta).read_text(encoding="utf-8")
    assert f'version="{version}"' in texto


@pytest.mark.parametrize("ruta,larga", [
    ("/static/vendor/leaflet/leaflet.js?v=1.9.4", True), ("/static/vendor/leaflet/leaflet.js", False),
    ("/static/js/app.js", False), ("/static/js/app.js?v=1", False), ("/static/vendor/no-existe.js?v=1", False)])
def test_cache_larga_solo_para_librerias_con_version(cliente, ruta, larga):
    cc = cliente.get(ruta).headers.get("Cache-Control", "")
    assert ("max-age=2592000" in cc and "public" in cc and "no-cache" not in cc) is larga


def test_cache_larga_no_se_comparte_en_modo_privado(repo):
    from mesa_libre import codigo_enlace, create_app
    c = create_app(repo, clave="x").test_client()
    c.get("/entrar/" + codigo_enlace("x"))
    cc = c.get("/static/vendor/leaflet/leaflet.js?v=1.9.4").headers["Cache-Control"]
    assert "private" in cc and "public" not in cc


@pytest.mark.parametrize("ruta", ["/", "/api/panel", "/static/js/app.js", "/no-existe"])
def test_cabeceras_de_seguridad(cliente, ruta):
    h = cliente.get(ruta).headers
    csp = dict(d.strip().split(" ", 1) for d in h["Content-Security-Policy"].split(";"))
    assert csp["script-src"] == "'self'" and csp["frame-ancestors"] == "'none'" and csp["object-src"] == "'none'"
    assert h["Permissions-Policy"] == "geolocation=(self)"


def test_umbrales_llegan_desde_config(cliente, monkeypatch):
    monkeypatch.setattr(config, "LIMITE_BAJA", 35)
    assert cliente.get("/api/opciones").get_json()["limites"] == {"baja": 35, "media": config.LIMITE_MEDIA}
