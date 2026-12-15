"""Punto de entrada: python app.py"""
import os

from mesa_libre import clave_configurada, codigo_enlace, create_app, es_publico

app = create_app()

if __name__ == "__main__":
    puerto = int(os.environ.get("PORT", 5000))
    anfitrion = os.environ.get("HOST", "127.0.0.1")
    if os.environ.get("MESA_LIBRE_DEBUG") == "1":
        app.run(host="127.0.0.1", port=puerto, debug=True)
    else:
        if anfitrion not in ("127.0.0.1", "localhost") and not (es_publico() or clave_configurada()):
            raise SystemExit("Define MESA_LIBRE_PUBLICO=1 (abierto) o MESA_LIBRE_CLAVE (enlace secreto).")
        from waitress import serve

        print(f"Mesa Libre lista en http://localhost:{puerto}  (Ctrl+C para detener)", flush=True)
        if clave_configurada():
            base = os.environ.get("RENDER_EXTERNAL_URL", f"http://localhost:{puerto}")
            print(f"ENLACE PARA COMPARTIR: {base}/entrar/{codigo_enlace(clave_configurada())}", flush=True)
        serve(app, host=anfitrion, port=puerto)
