"""Interfaz del docente para los grupos que tiene asignados."""

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.exceptions import HTTPException

from ..auth import requiere_docente
from ..database import MENSAJE_ESQUEMA_ANTERIOR, es_esquema_anterior
from ..database import conectar
from ..services import alertas
from ..services.calificaciones import (consultar_calificaciones, importar_calificaciones, listar_grupos_docente,
                                       obtener_grupo_docente)

bp = Blueprint("docente", __name__)


def _riesgo_docente(id_grupo=None):
    """(grupo, matrículas evaluadas) de los grupos del docente; con id_grupo, solo de ese grupo.
    Lanza PermissionError si el grupo no está asignado a la cuenta."""
    id_usuario = session["usuario"]["id_usuario"]
    conexion = conectar()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True)
        grupo = obtener_grupo_docente(cursor, id_usuario, id_grupo) if id_grupo is not None else None
        reglas, niveles = alertas.cargar_reglas(cursor)
        filas = alertas.consultar_resumen(cursor, id_usuario_docente=id_usuario, id_grupo=id_grupo)
        return grupo, alertas.evaluar(filas, reglas, niveles)
    finally:
        if cursor is not None:
            cursor.close()
        conexion.close()


@bp.get("/docente/grupos")
@requiere_docente
def grupos():
    """Grupos asignados al docente con la cantidad de estudiantes en cada nivel de riesgo."""
    try:
        lista = listar_grupos_docente(session["usuario"]["id_usuario"])
        _, evaluadas = _riesgo_docente()
    except Exception as error:
        current_app.logger.exception("No se pudieron consultar los grupos del docente")
        flash(MENSAJE_ESQUEMA_ANTERIOR if es_esquema_anterior(error) else
              "No se pudieron consultar tus grupos. Verifica la conexión a la base de datos.", "error")
        return render_template("docente/grupos.html", titulo="Mis grupos", grupos=[]), 503
    conteos = {c["id_grupo"]: c for c in alertas.indicadores_por_grupo(evaluadas)}
    vacio = alertas.contar_niveles([])
    for grupo in lista:
        grupo["conteo"] = conteos.get(grupo["id_grupo"], vacio)
    return render_template("docente/grupos.html", titulo="Mis grupos", grupos=lista)


@bp.get("/docente/grupos/<int:id_grupo>")
@requiere_docente
def grupo(id_grupo):
    """Estudiantes de un grupo del docente con notas, inasistencia, puntaje y nivel, por prioridad."""
    try:
        datos, evaluadas = _riesgo_docente(id_grupo)
    except PermissionError:
        abort(403)
    except Exception as error:
        current_app.logger.exception("No se pudo consultar el grupo del docente")
        flash(MENSAJE_ESQUEMA_ANTERIOR if es_esquema_anterior(error) else
              "No se pudo consultar el grupo. Verifica la conexión a la base de datos.", "error")
        return redirect(url_for("docente.grupos"))
    return render_template("docente/grupo.html", titulo=f"Grupo {datos['cod_grupo']}", grupo=datos,
                           distribucion=alertas.contar_niveles(evaluadas),
                           matriculas=alertas.ordenar_por_prioridad(evaluadas))


@bp.get("/docente/calificaciones")
@requiere_docente
def calificaciones():
    grupos, grupo, estudiantes = [], None, []
    try:
        grupos = listar_grupos_docente(session["usuario"]["id_usuario"])
        if request.args.get("id_grupo"):
            try:
                id_grupo = int(request.args["id_grupo"])
            except ValueError:
                abort(400)
            try:
                grupo, estudiantes = consultar_calificaciones(session["usuario"]["id_usuario"], id_grupo)
            except PermissionError:
                abort(403)
    except HTTPException:
        raise
    except Exception as error:
        current_app.logger.exception("No se pudieron consultar las calificaciones")
        flash(MENSAJE_ESQUEMA_ANTERIOR if es_esquema_anterior(error) else
              "No se pudieron consultar las calificaciones. Verifica la conexión a la base de datos.", "error")
        return render_template("docente/calificaciones.html", titulo="Calificaciones", grupos=[],
                               grupo=None, estudiantes=[]), 503
    return render_template("docente/calificaciones.html", titulo="Calificaciones", grupos=grupos,
                           grupo=grupo, estudiantes=estudiantes)


@bp.post("/docente/grupos/<int:id_grupo>/calificaciones")
@requiere_docente
def cargar_calificaciones(id_grupo):
    try:
        # Comprueba la asignación antes de aceptar el archivo; se verifica de nuevo al guardar.
        consultar_calificaciones(session["usuario"]["id_usuario"], id_grupo)
        archivo = request.files.get("archivo")
        if not archivo or not archivo.filename.lower().endswith(".xlsx"):
            raise ValueError("Selecciona un archivo .xlsx.")
        resumen = importar_calificaciones(archivo, session["usuario"]["id_usuario"], id_grupo)
        flash(f"Carga completada: {resumen['notas']} notas guardadas ({resumen['creados']} nuevas y "
              f"{resumen['actualizados']} reemplazadas) y {resumen['omitidos']} filas sin notas omitidas.")
        if resumen["ignoradas"]:
            flash(f"No se guardó {', '.join(resumen['ignoradas'])}: viene en 0 para todos los estudiantes, "
                  "así que se tomó como corte aún sin calificar.", "aviso")
    except PermissionError:
        abort(403)
    except ValueError as error:
        flash(f"No se pudo completar la carga: {error} No se guardaron cambios.", "error")
    except Exception as error:
        current_app.logger.exception("No se pudo cargar el archivo de calificaciones")
        flash(f"{MENSAJE_ESQUEMA_ANTERIOR} No se guardaron cambios." if es_esquema_anterior(error) else
              "No se pudo procesar el archivo. Comprueba que sea un Excel válido y que la base de datos "
              "esté disponible. No se guardaron cambios.", "error")
    return redirect(url_for("docente.calificaciones", id_grupo=id_grupo))
