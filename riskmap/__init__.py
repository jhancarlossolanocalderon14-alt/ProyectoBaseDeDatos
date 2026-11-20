"""Creación y configuración del portal riskMapUSB."""

import os
import secrets
from flask import Flask, session
from .constants import ETIQUETAS_ROL, NOTA_MAXIMA, NOTA_MINIMA

MESES = ("ene.", "feb.", "mar.", "abr.", "may.", "jun.", "jul.", "ago.", "sep.", "oct.", "nov.", "dic.")


def clave_secreta(app):
    """FLASK_SECRET_KEY si existe; si no, una clave generada una vez y guardada en instance/.

    Así las sesiones no se pierden cada vez que el servidor se reinicia.
    """
    if os.environ.get("FLASK_SECRET_KEY"):
        return os.environ["FLASK_SECRET_KEY"]
    ruta = os.path.join(app.instance_path, "secret_key")
    try:
        with open(ruta, encoding="utf-8") as archivo:
            clave = archivo.read().strip()
        if clave:
            return clave
    except FileNotFoundError:
        pass
    clave = secrets.token_hex(32)
    try:
        os.makedirs(app.instance_path, exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as archivo:
            archivo.write(clave)
    except OSError:
        app.logger.warning("No se pudo guardar la clave secreta; las sesiones se perderán al reiniciar.")
    return clave


def create_app():
    app = Flask(__name__)
    app.secret_key = clave_secreta(app)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

    from .routes.auth import bp as auth_bp
    from .routes.main import bp as main_bp
    from .routes.admin import bp as admin_bp
    from .routes.docente import bp as docente_bp
    from .routes.importacion import bp as importacion_bp
    from .routes.riesgo import bp as riesgo_bp
    from .cli import crear_admin, sincronizar_docentes
    from . import csrf, database

    csrf.iniciar(app)
    database.iniciar(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(docente_bp)
    app.register_blueprint(importacion_bp)
    app.register_blueprint(riesgo_bp)
    app.cli.add_command(crear_admin)
    app.cli.add_command(sincronizar_docentes)

    @app.template_filter("fecha")
    def fecha(valor, con_hora=True):
        """«19 nov. 2026, 14:03» (o sin la hora); el valor tal cual si no es una fecha."""
        if not hasattr(valor, "strftime"):
            return valor
        texto = f"{valor.day} {MESES[valor.month - 1]} {valor.year}"
        return f"{texto}, {valor:%H:%M}" if con_hora and hasattr(valor, "hour") else texto

    @app.context_processor
    def contexto_plantillas():
        return {"usuario": session.get("usuario"), "roles": ETIQUETAS_ROL,
                "nota_minima": NOTA_MINIMA, "nota_maxima": NOTA_MAXIMA}

    return app
