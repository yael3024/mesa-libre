"""Punto de entrada: python app.py"""
import os

from mesa_libre import create_app

app = create_app()

if __name__ == "__main__":
    puerto = int(os.environ.get("PORT", 5000))
    anfitrion = os.environ.get("HOST", "127.0.0.1")
    if os.environ.get("MESA_LIBRE_DEBUG") == "1":
        app.run(host="127.0.0.1", port=puerto, debug=True)
    else:
        if anfitrion not in ("127.0.0.1", "localhost") and not os.environ.get("MESA_LIBRE_CLAVE"):
            raise SystemExit("Falta MESA_LIBRE_CLAVE: no se publica el sitio sin contraseña.")
        from waitress import serve

        print(f"Mesa Libre lista en http://localhost:{puerto}  (Ctrl+C para detener)", flush=True)
        serve(app, host=anfitrion, port=puerto)
