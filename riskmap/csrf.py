"""Protección CSRF: cada formulario POST debe enviar el token guardado en la sesión."""

import hmac
import secrets

from flask import abort, current_app, request, session

CAMPO = "csrf_token"


def obtener_token():
    """Token de la sesión actual (se crea la primera vez)."""
    if CAMPO not in session:
        session[CAMPO] = secrets.token_urlsafe(32)
    return session[CAMPO]


def verificar_token():
    """Rechaza con 400 los POST sin token válido. Desactivado en pruebas salvo CSRF_ENABLED=True."""
    if request.method != "POST":
        return
    if not current_app.config.get("CSRF_ENABLED", not current_app.testing):
        return
    esperado = session.get(CAMPO)
    recibido = request.form.get(CAMPO) or request.headers.get("X-CSRF-Token")
    if not esperado or not recibido or not hmac.compare_digest(esperado, recibido):
        abort(400, description="El formulario expiró o no es válido. Recarga la página e inténtalo de nuevo.")


def iniciar(app):
    app.before_request(verificar_token)
    app.jinja_env.globals["csrf_token"] = obtener_token
