"""Importación de los reportes PDF (notas e inasistencia) de un grupo.

Es función del docente, y solo en los grupos que tiene asignados. Los PDF se convierten a
Excel (descargable desde la vista previa) y, al confirmar, se guardan en la base de datos.
"""

from flask import (Blueprint, abort, current_app, flash, redirect, render_template, request, send_file,
                   session, url_for)

from ..auth import requiere_rol
from ..database import MENSAJE_ESQUEMA_ANTERIOR, conectar, falta_migracion, mensaje_error_bd
from ..services import importacion_reportes as reportes
from ..services.calificaciones import obtener_grupo_docente

bp = Blueprint("importacion", __name__)
puede_importar = requiere_rol("docente")

GRUPOS = """SELECT g.id_grupo, g.cod_grupo, g.nombre, a.nombre AS asignatura, a.semestre,
                   a.id_programa, p.nombre AS periodo
            FROM grupo g
            JOIN asignatura a ON a.id_asignatura = g.id_asignatura
            JOIN periodo p ON p.id_periodo = g.id_periodo"""


def grupos_disponibles(cursor):
    """Grupos donde el docente puede importar: los que tiene asignados."""
    cursor.execute(GRUPOS + """ JOIN docente d ON d.id_docente = g.id_docente
                                WHERE d.id_usuario = %s ORDER BY p.nombre DESC, g.cod_grupo""",
                   (session["usuario"].get("id_usuario"),))
    return cursor.fetchall()


def verificar_grupo(id_grupo):
    """PermissionError si el docente intenta importar en un grupo que no tiene asignado.

    Los errores de conexión se propagan para que cada vista muestre su propio mensaje."""
    conexion = conectar()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True)
        obtener_grupo_docente(cursor, session["usuario"].get("id_usuario"), id_grupo)
    finally:
        if cursor is not None:
            cursor.close()
        conexion.close()


@bp.get("/importar-reportes")
@puede_importar
def formulario():
    grupos, programas = [], []
    esquema_anterior = False
    conexion = None
    cursor = None
    estado = 200
    try:
        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)
        esquema_anterior = falta_migracion(cursor)
        grupos = grupos_disponibles(cursor)
        cursor.execute("SELECT id_programa, nombre FROM programa ORDER BY nombre")
        programas = cursor.fetchall()
    except Exception:
        current_app.logger.exception("No se pudieron consultar los grupos y programas")
        flash("No se pudieron consultar los grupos y programas. Verifica la conexión a la base de datos.", "error")
        estado = 503
    finally:
        if cursor is not None:
            cursor.close()
        if conexion is not None:
            conexion.close()
    contexto = dict(session.get("importacion_contexto", {}))
    if request.args.get("id_grupo", "").isdigit():  # llega preseleccionado desde "Mis grupos"
        contexto["id_grupo"] = int(request.args["id_grupo"])
    return render_template("importacion/formulario.html", titulo="Importar reportes del grupo",
                           grupos=grupos, programas=programas, esquema_anterior=esquema_anterior,
                           mensaje_esquema=MENSAJE_ESQUEMA_ANTERIOR, contexto=contexto), estado


def contexto_importacion(formulario):
    """Grupo y programa (de los estudiantes nuevos) elegidos en el formulario."""
    try:
        return {"id_grupo": int(formulario.get("id_grupo", "")),
                "id_programa": int(formulario.get("id_programa", ""))}
    except ValueError:
        raise ValueError("Selecciona un grupo y un programa válidos.") from None


def descartar_importacion():
    pendiente = session.pop("importacion", None)
    if pendiente:
        reportes.borrar_temporal(current_app.instance_path, pendiente.get("token"))


@bp.post("/importar-reportes/previsualizar")
@puede_importar
def previsualizar():
    try:
        contexto = contexto_importacion(request.form)
    except ValueError as error:
        flash(f"No se pudieron leer los reportes: {error}", "error")
        return redirect(url_for("importacion.formulario"))
    try:
        verificar_grupo(contexto["id_grupo"])
    except PermissionError:
        abort(403)
    except Exception as error:
        current_app.logger.exception("No se pudo verificar el grupo de la importación")
        flash(mensaje_error_bd(error), "error")
        return redirect(url_for("importacion.formulario"))
    try:
        session["importacion_contexto"] = contexto
        archivos = [(archivo.filename, archivo.stream) for archivo in request.files.getlist("reportes")
                    if archivo and archivo.filename]
        extraido = reportes.extraer_reportes(archivos)
        descartar_importacion()
        token = reportes.guardar_temporal(current_app.instance_path, extraido)
        session["importacion"] = {"token": token, **contexto}
        return redirect(url_for("importacion.previa"))
    except ValueError as error:
        flash(f"No se pudieron leer los reportes: {error}", "error")
    except Exception:
        current_app.logger.exception("No se pudieron procesar los reportes PDF")
        flash("No se pudieron procesar los archivos. Comprueba que sean los PDF del portal académico.", "error")
    return redirect(url_for("importacion.formulario"))


@bp.get("/importar-reportes/previa")
@puede_importar
def previa():
    pendiente = session.get("importacion")
    if not pendiente:
        flash("No hay una importación pendiente. Sube los reportes primero.", "error")
        return redirect(url_for("importacion.formulario"))
    try:
        verificar_grupo(pendiente["id_grupo"])
        extraido = reportes.leer_temporal(current_app.instance_path, pendiente["token"])
        resultado = reportes.procesar(extraido, pendiente["id_grupo"], pendiente["id_programa"], guardar=False)
    except PermissionError:
        abort(403)
    except ValueError as error:
        descartar_importacion()
        flash(f"No se pueden importar los reportes: {error} No se guardó nada.", "error")
        return redirect(url_for("importacion.formulario"))
    except Exception as error:
        current_app.logger.exception("No se pudo preparar la vista previa de la importación")
        flash(mensaje_error_bd(error, "No se pudo consultar la base de datos para preparar la vista previa. "
                                      "Verifica la conexión e inténtalo de nuevo."), "error")
        return redirect(url_for("importacion.formulario"))
    return render_template("importacion/previa.html", titulo="Vista previa de la importación",
                           resultado=resultado)


@bp.get("/importar-reportes/excel")
@puede_importar
def descargar_excel():
    """Los PDF de la importación pendiente, convertidos a un libro de Excel."""
    pendiente = session.get("importacion")
    if not pendiente:
        flash("No hay una importación pendiente. Sube los reportes primero.", "error")
        return redirect(url_for("importacion.formulario"))
    try:
        verificar_grupo(pendiente["id_grupo"])
        extraido = reportes.leer_temporal(current_app.instance_path, pendiente["token"])
        libro = reportes.generar_excel(extraido)
    except PermissionError:
        abort(403)
    except ValueError as error:
        descartar_importacion()
        flash(str(error), "error")
        return redirect(url_for("importacion.formulario"))
    except Exception as error:
        current_app.logger.exception("No se pudo generar el Excel de la importación")
        flash(mensaje_error_bd(error), "error")
        return redirect(url_for("importacion.formulario"))
    return send_file(libro, as_attachment=True, download_name="reportes_convertidos.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def mensaje_resumen(resultado):
    resumen = resultado["resumen"]
    partes = [f"{resumen['estudiantes']['nuevos']} estudiantes nuevos",
              f"{resumen['estudiantes']['vinculados']} vinculados al grupo"]
    if "calificaciones" in resultado["archivos"]:
        partes.append(f"{resumen['calificaciones']['notas']} notas guardadas")
    if "inasistencia" in resultado["archivos"]:
        ina = resumen["inasistencia"]
        partes.append(f"inasistencia de {ina['estudiantes']} estudiantes ({ina['semanas']} semanas)")
    return f"Importación guardada en el grupo {resultado['grupo']['cod_grupo']}: " + ", ".join(partes) + "."


@bp.post("/importar-reportes/confirmar")
@puede_importar
def confirmar():
    pendiente = session.get("importacion")
    if not pendiente:
        flash("No hay una importación pendiente o ya se guardó.", "error")
        return redirect(url_for("importacion.formulario"))
    try:
        verificar_grupo(pendiente["id_grupo"])
        extraido = reportes.leer_temporal(current_app.instance_path, pendiente["token"])
        resultado = reportes.procesar(extraido, pendiente["id_grupo"], pendiente["id_programa"], guardar=True)
    except PermissionError:
        descartar_importacion()
        abort(403)
    except ValueError as error:
        descartar_importacion()
        flash(f"No se guardó nada: {error}", "error")
        return redirect(url_for("importacion.formulario"))
    except Exception as error:
        # Fallo de la base (quizá pasajero): la vista previa se conserva para reintentar.
        current_app.logger.exception("No se pudo guardar la importación")
        flash("No se guardó nada: " + mensaje_error_bd(
            error, "ocurrió un error con la base de datos. Revisa la conexión y vuelve a pulsar Guardar."), "error")
        return redirect(url_for("importacion.previa"))
    descartar_importacion()
    flash(mensaje_resumen(resultado))
    if resultado["avisos"]:
        cantidad = len(resultado["avisos"])
        flash(f"La importación tuvo {cantidad} aviso{'s' if cantidad != 1 else ''} "
              "(los mismos de la vista previa).", "aviso")
    return redirect(url_for("importacion.formulario"))


@bp.post("/importar-reportes/cancelar")
@puede_importar
def cancelar():
    descartar_importacion()
    flash("Importación cancelada. No se guardó nada.")
    return redirect(url_for("importacion.formulario"))
