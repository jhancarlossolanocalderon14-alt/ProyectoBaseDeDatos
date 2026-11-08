"""Punto de entrada: python app.py

Variables de entorno opcionales:
  PORT          puerto del servidor (5001 por defecto)
  FLASK_DEBUG   "0" para apagar el modo depuración (encendido por defecto en local)
  DB_HOST, DB_PORT, DB_USER, DB_PASS, DB_NAME   conexión a MySQL (ver riskmap/config.py)
"""

import os
import webbrowser
from threading import Timer

from riskmap import create_app

app = create_app()


if __name__ == "__main__":
    puerto = int(os.environ.get("PORT", "5001"))
    depuracion = os.environ.get("FLASK_DEBUG", "1").strip().lower() not in ("0", "false", "no")
    # El recargador ejecuta este archivo dos veces; abrir el navegador solo en el proceso inicial.
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        navegador = Timer(1.5, webbrowser.open, args=[f"http://127.0.0.1:{puerto}/login"])
        navegador.daemon = True
        navegador.start()
    # Solo escucha en 127.0.0.1: la consola de depuración no queda expuesta a la red.
    app.run(host="127.0.0.1", debug=depuracion, port=puerto)
