from flask import Blueprint, render_template

from ..auth import requiere_login

bp = Blueprint("main", __name__)


@bp.route("/")
@requiere_login
def inicio():
    return render_template("main/inicio.html", titulo="Inicio")
