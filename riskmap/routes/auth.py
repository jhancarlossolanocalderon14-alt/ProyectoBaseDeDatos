"""Inicio y cierre de sesión."""

import mysql.connector
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from ..auth import CAMPOS_SESION
from ..database import MENSAJE_ESQUEMA_ANTERIOR, EsquemaDesactualizado, comprobar_esquema, consulta

bp = Blueprint("auth", __name__)


def destino_seguro(siguiente):
    """Ruta interna a la que volver tras iniciar sesión; nunca un sitio externo."""
    if siguiente and siguiente.startswith("/") and not siguiente.startswith(("//", "/\\")):
        return siguiente
    return url_for("main.inicio")


def verificar_esquema_una_vez():
    """Comprueba la versión de la estructura de la base la primera vez, no en cada visita a /login."""
    if not current_app.config.get("ESQUEMA_VERIFICADO"):
        comprobar_esquema()
        current_app.config["ESQUEMA_VERIFICADO"] = True


def buscar_cuenta(correo):
    """Datos de la sesión y hash de la contraseña de la cuenta con ese correo, o None."""
    with consulta() as cursor:
        cursor.execute("SELECT " + ",".join(CAMPOS_SESION) + ",password_hash FROM usuario WHERE correo=%s",
                       (correo,))
        return cursor.fetchone()


@bp.route("/login", methods=["GET", "POST"])
def login():
    try:
        verificar_esquema_una_vez()
        cuenta = None
        if request.method == "POST":
            cuenta = buscar_cuenta(request.form.get("correo", "").strip().lower())
    except EsquemaDesactualizado:
        flash(MENSAJE_ESQUEMA_ANTERIOR, "error")
        return render_template("auth/login.html", titulo="Iniciar sesión"), 503
    except mysql.connector.Error as error:
        # El detalle técnico va al registro del servidor; la persona ve qué pasó y qué hacer.
        current_app.logger.error("Sin conexión con MySQL en el inicio de sesión: %s", error)
        flash("No se pudo conectar con la base de datos. Verifica que el servidor MySQL esté encendido "
              "e inténtalo de nuevo.", "error")
        return render_template("auth/login.html", titulo="Iniciar sesión"), 503
    if request.method == "POST":
        if cuenta and check_password_hash(cuenta["password_hash"], request.form.get("clave", "")):
            session.clear()
            session["usuario"] = {k: cuenta[k] for k in CAMPOS_SESION}
            return redirect(destino_seguro(request.args.get("siguiente")))
        flash("Correo o contraseña incorrectos.", "error")
    return render_template("auth/login.html", titulo="Iniciar sesión")


@bp.post("/logout")
def cerrar_sesion():
    # Solo POST (con token CSRF): un enlace o imagen de otra página no puede cerrar la sesión.
    session.clear()
    return redirect(url_for("auth.login"))
