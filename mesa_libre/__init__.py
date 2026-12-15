"""Mesa Libre: dashboard de restaurantes de Querétaro."""
from __future__ import annotations

import hmac
import logging
import mimetypes
import os

from flask import Flask, Response, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from .api import ParametroInvalido, bp
from .etl import DatosInvalidos
from .repositorio import Repositorio

# En Windows el registro puede declarar .js como text/plain y romper los módulos.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("font/woff2", ".woff2")


def create_app(repositorio: Repositorio | None = None, clave: str | None = None) -> Flask:
    """Con `clave` (o MESA_LIBRE_CLAVE), todo el sitio pide contraseña."""
    clave = clave or os.environ.get("MESA_LIBRE_CLAVE")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    app = Flask(__name__)
    app.json.sort_keys = False
    app.json.ensure_ascii = False
    app.extensions["repositorio"] = repositorio or Repositorio()
    app.register_blueprint(bp)

    @app.before_request
    def acceso():
        # El hosting consulta /api/salud sin credenciales; solo informa el estado.
        if not clave or request.path == "/api/salud":
            return None
        dada = (request.authorization.password or "") if request.authorization else ""
        if hmac.compare_digest(dada.encode(), clave.encode()):
            return None
        return Response("Escribe la contraseña de Mesa Libre para entrar.", 401,
                        {"WWW-Authenticate": 'Basic realm="Mesa Libre", charset="UTF-8"'})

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
        r.headers["X-Content-Type-Options"] = "nosniff"
        # OpenStreetMap exige recibir el origen en Referer.
        r.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return r

    return app
