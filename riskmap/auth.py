"""Protección de vistas según la sesión y el rol."""

from functools import wraps
from flask import abort, current_app, flash, redirect, request, session, url_for

from .database import conectar

CAMPOS_SESION = ("id_usuario", "nombre", "correo", "rol", "id_programa")


def cuenta_actual(usuario):
    """Datos vigentes de la cuenta en la base, o None si ya no existe.

    Así un cambio de rol o el borrado de la cuenta se aplica en la siguiente
    petición, sin esperar a que la persona cierre sesión.
    """
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("SELECT " + ",".join(CAMPOS_SESION) + " FROM usuario WHERE id_usuario=%s",
                       (usuario.get("id_usuario"),))
        cuenta = cursor.fetchone()
        cursor.close()
    finally:
        conexion.close()
    return {k: cuenta[k] for k in CAMPOS_SESION} if cuenta else None


def requiere_login(funcion):
    @wraps(funcion)
    def envoltura(*args, **kwargs):
        if "usuario" not in session:
            return redirect(url_for("auth.login", siguiente=request.path))
        try:
            cuenta = cuenta_actual(session["usuario"])
        except Exception:
            current_app.logger.exception("No se pudo verificar la sesión")
            abort(503)
        if cuenta is None:
            session.clear()
            flash("Tu cuenta ya no está disponible. Inicia sesión de nuevo.", "error")
            return redirect(url_for("auth.login"))
        if cuenta != session["usuario"]:
            session["usuario"] = cuenta
        return funcion(*args, **kwargs)
    return envoltura


def requiere_rol(*roles):
    """Decorador: la vista solo responde a cuentas con alguno de esos roles (403 al resto).

    Qué hace cada rol:
      administrador      catálogo, cuentas y reglas de alerta;
      docente            importa los PDF de sus grupos (y los descarga en Excel) y ve el mapa de
                         riesgo de esos grupos;
      director_programa  mapa de riesgo de su programa (solo consulta).
    """
    def decorador(funcion):
        @wraps(funcion)
        @requiere_login
        def envoltura(*args, **kwargs):
            if session["usuario"].get("rol") not in roles:
                abort(403)
            return funcion(*args, **kwargs)
        return envoltura
    return decorador


requiere_admin = requiere_rol("administrador")
requiere_docente = requiere_rol("docente")
