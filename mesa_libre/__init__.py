"""Mesa Libre: dashboard de restaurantes de Querétaro."""
from __future__ import annotations

import hashlib
import hmac
import logging
import mimetypes
import os

from flask import Flask, Response, jsonify, redirect, render_template, request
from werkzeug.exceptions import HTTPException

from .api import ParametroInvalido, bp
from .etl import DatosInvalidos
from .repositorio import Repositorio

# En Windows el registro puede declarar .js como text/plain y romper los módulos.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("font/woff2", ".woff2")


COOKIE = "mesa_libre_acceso"
CACHE_LIBRERIAS = 30 * 24 * 3600
# Los estilos en línea son necesarios: los usan Leaflet, Plotly y la propia interfaz.
CSP = "; ".join(("default-src 'self'", "script-src 'self'", "style-src 'self' 'unsafe-inline'",
                 "img-src 'self' data: https:", "object-src 'none'", "base-uri 'self'", "form-action 'self'",
                 "frame-ancestors 'none'"))
SIN_ACCESO = """<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>Mesa Libre</title>
<body style="font:18px system-ui;max-width:32rem;margin:15vh auto;padding:0 20px;color:#021637">
<h1>Mesa Libre</h1><p>Esta página es privada. Ábrela con el enlace completo que te compartieron.</p>"""


def _derivar(clave: str, uso: str) -> str:
    return hmac.new(clave.encode(), uso.encode(), hashlib.sha256).hexdigest()


def _igual(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode(), b.encode())


def es_publico() -> bool:
    return os.environ.get("MESA_LIBRE_PUBLICO") == "1"


def clave_configurada() -> str | None:
    """MESA_LIBRE_PUBLICO=1 abre el sitio aunque exista una clave."""
    return None if es_publico() else os.environ.get("MESA_LIBRE_CLAVE")


def codigo_enlace(clave: str) -> str:
    """Código del enlace secreto. Cambiar la clave invalida enlaces y accesos anteriores."""
    return _derivar(clave, "enlace")[:32]


def create_app(repositorio: Repositorio | None = None, clave: str | None = None) -> Flask:
    """Con `clave` (o MESA_LIBRE_CLAVE), solo se entra con el enlace secreto."""
    clave = clave or clave_configurada()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    app = Flask(__name__)
    app.json.sort_keys = False
    app.json.ensure_ascii = False
    app.extensions["repositorio"] = repositorio or Repositorio()
    app.register_blueprint(bp)

    @app.before_request
    def acceso():
        # El hosting consulta /api/salud sin credenciales; solo informa el estado.
        if not clave or request.path == "/api/salud" or request.path.startswith("/entrar/"):
            return None
        if _igual(request.cookies.get(COOKIE, ""), _derivar(clave, "cookie")):
            return None
        return Response(SIN_ACCESO, 403, {"Cache-Control": "no-store"}, mimetype="text/html")

    @app.get("/entrar/<codigo>")
    def entrar(codigo):
        if clave and not _igual(codigo, codigo_enlace(clave)):
            return Response(SIN_ACCESO, 403, {"Cache-Control": "no-store"}, mimetype="text/html")
        r = redirect("/")
        r.headers["Cache-Control"] = "no-store"
        if clave:
            https = request.is_secure or request.headers.get("X-Forwarded-Proto", "").startswith("https")
            r.set_cookie(COOKIE, _derivar(clave, "cookie"), max_age=180 * 24 * 3600,
                         httponly=True, secure=https, samesite="Lax")
        return r

    @app.get("/")
    def inicio():
        return render_template("index.html")

    @app.errorhandler(ParametroInvalido)
    def parametro(e):
        return jsonify({"error": str(e)}), 400

    @app.errorhandler(DatosInvalidos)
    def datos(e):
        return jsonify({"error": "No se pudo cargar la base de datos", "detalle": e.errores}), 503

    @app.errorhandler(HTTPException)
    def http(e):
        return (jsonify({"error": e.description}), e.code) if request.path.startswith("/api/") else e

    @app.after_request
    def cabeceras(r):
        # Solo con ?v=: al actualizar una librería cambia la dirección y nadie usa la copia vieja.
        if request.path.startswith("/static/vendor/") and request.args.get("v") and r.status_code in (200, 304):
            r.cache_control.no_cache = None
            setattr(r.cache_control, "private" if clave else "public", True)
            r.cache_control.max_age = CACHE_LIBRERIAS
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["Content-Security-Policy"] = CSP
        r.headers["Permissions-Policy"] = "geolocation=(self)"
        if clave:
            r.headers["X-Robots-Tag"] = "noindex, nofollow"
        # OpenStreetMap exige recibir el origen en Referer.
        r.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return r

    return app
