import mysql.connector
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash
from ..auth import CAMPOS_SESION
from ..database import conectar, asegurar_tabla_usuarios

bp = Blueprint("auth", __name__)


def destino_seguro(siguiente):
    """Ruta interna a la que volver tras iniciar sesión; nunca un sitio externo."""
    if siguiente and siguiente.startswith("/") and not siguiente.startswith(("//", "/\\")):
        return siguiente
    return url_for("main.inicio")


@bp.route("/login", methods=["GET", "POST"])
def login():
    try:
        asegurar_tabla_usuarios()
    except mysql.connector.Error as error:
        # El detalle técnico va al registro del servidor; la persona ve qué pasó y qué hacer.
        current_app.logger.error("Sin conexión con MySQL en el inicio de sesión: %s", error)
        flash("No se pudo conectar con la base de datos. Verifica que el servidor MySQL esté encendido "
              "e inténtalo de nuevo.", "error")
        return render_template("auth/login.html", titulo="Iniciar sesión"), 503
    if request.method == "POST":
        correo = request.form.get("correo", "").strip().lower()
        clave = request.form.get("clave", "")
        conexion = conectar()
        try:
            cursor = conexion.cursor(dictionary=True)
            cursor.execute("SELECT id_usuario,nombre,correo,password_hash,rol,id_programa FROM usuario WHERE correo=%s", (correo,))
            cuenta = cursor.fetchone()
            cursor.close()
        finally:
            conexion.close()
        if cuenta and check_password_hash(cuenta["password_hash"], clave):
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


