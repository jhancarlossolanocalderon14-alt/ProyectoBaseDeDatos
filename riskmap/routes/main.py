from flask import Blueprint, current_app, render_template, session

from ..auth import requiere_login
from ..database import consulta
from ..services.panel import cifras_inicio

bp = Blueprint("main", __name__)


def cifras_de_la_cuenta():
    """Cifras del inicio para la cuenta en sesión; None si la base no responde (el inicio se muestra igual)."""
    try:
        with consulta() as cursor:
            return cifras_inicio(cursor, session["usuario"])
    except Exception:
        current_app.logger.exception("No se pudieron calcular las cifras del inicio")
        return None


@bp.route("/")
@requiere_login
def inicio():
    return render_template("main/inicio.html", titulo="Inicio", cifras=cifras_de_la_cuenta())
