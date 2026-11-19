"""Módulo del administrador: listado, alta, edición y borrado de las tablas de la base."""

import mysql.connector
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash

from ..auth import requiere_admin
from ..constants import GRUPOS_TABLAS, TABLAS
from ..database import REGISTRO_EN_USO, VALOR_DUPLICADO, consulta, transaccion
from ..services.docentes import eliminar_docente, sincronizar_docente
from ..services.schema import obtener_campos

bp = Blueprint("admin", __name__)

# Tablas que no se crean ni se editan a mano: se mantienen solas a partir de otra. El registro de
# docente lo crea y actualiza la cuenta (usuario con rol docente); solo se puede eliminar.
SOLO_LECTURA = {"docente": "Los docentes se crean desde la tabla usuario: al crear una cuenta con rol "
                           "Docente, su registro aparece aquí solo."}

ACCIONES = ("crear", "actualizar", "eliminar")

# Qué datos pueden impedir el borrado de cada tabla.
DEPENDENCIAS = {
    "programa": "asignaturas, estudiantes o cuentas de usuario",
    "periodo": "grupos",
    "asignatura": "grupos",
    "docente": "grupos",
    "estudiante": "matrículas con calificaciones o inasistencias",
    "grupo": "matrículas con calificaciones o inasistencias",
    "matricula": "calificaciones o inasistencias",
}


@bp.route("/admin")
@requiere_admin
def admin_inicio():
    return render_template("admin/index.html", titulo="Administrador", grupos_tablas=GRUPOS_TABLAS)


@bp.route("/admin/<tabla>")
@requiere_admin
def admin_tabla(tabla):
    if tabla not in TABLAS:
        abort(404)
    registro = None
    with consulta() as cursor:
        campos, pk = obtener_campos(cursor, tabla)
        cursor.execute(f"SELECT * FROM `{tabla}` ORDER BY `{pk}` DESC LIMIT 500")
        filas = cursor.fetchall()
        if request.args.get("editar"):
            cursor.execute(f"SELECT * FROM `{tabla}` WHERE `{pk}`=%s", (request.args["editar"],))
            registro = cursor.fetchone()
    return render_template("admin/tabla.html", titulo=tabla, tabla=tabla, campos=campos, pk=pk, filas=filas,
                           registro=registro, solo_lectura=SOLO_LECTURA.get(tabla))


def bloqueo_propia_cuenta(tabla, accion, formulario):
    """Mensaje de error si el administrador intenta eliminar su propia cuenta o quitarse
    el rol de administrador (quedaría sin acceso al módulo); None si la operación es válida."""
    if tabla != "usuario" or formulario.get("pk_value", "").strip() != str(session["usuario"]["id_usuario"]):
        return None
    if accion == "eliminar":
        return "No puedes eliminar tu propia cuenta mientras la usas."
    if accion == "actualizar" and formulario.get("rol", "administrador") != "administrador":
        return "No puedes quitarte el rol de administrador a ti mismo. Pide a otro administrador que lo haga."
    return None


# ---------- Escritura de un registro (dentro de una transacción abierta) ----------
def _valores_formulario(campos, tabla, accion, formulario):
    """{columna: valor} del formulario: un campo vacío se guarda como NULL y la contraseña de
    una cuenta se guarda como hash (vacía al editar = no se cambia)."""
    valores = {}
    for campo in campos:
        nombre = campo["name"]
        if campo["auto"]:
            continue
        valor = formulario.get(nombre, "").strip()
        if tabla == "usuario" and nombre == "clave":
            if valor:
                valores["password_hash"] = generate_password_hash(valor)
            elif accion == "crear":
                raise ValueError("La contraseña es obligatoria para crear una cuenta.")
            continue
        valores[nombre] = valor if valor != "" else None
    return valores


def _crear(cursor, tabla, valores):
    columnas = ", ".join(f"`{columna}`" for columna in valores)
    marcadores = ", ".join(["%s"] * len(valores))
    cursor.execute(f"INSERT INTO `{tabla}` ({columnas}) VALUES ({marcadores})", tuple(valores.values()))
    if tabla == "usuario":
        sincronizar_docente(cursor, cursor.lastrowid)


def _actualizar(cursor, tabla, pk, pk_valor, valores):
    if not valores:
        raise ValueError("No hay campos para actualizar.")
    rol_anterior = None
    if tabla == "usuario":
        cursor.execute("SELECT rol FROM usuario WHERE id_usuario=%s", (pk_valor,))
        anterior = cursor.fetchone()
        rol_anterior = anterior["rol"] if anterior else None
    asignaciones = ", ".join(f"`{columna}`=%s" for columna in valores)
    cursor.execute(f"UPDATE `{tabla}` SET {asignaciones} WHERE `{pk}`=%s", (*valores.values(), pk_valor))
    if tabla == "usuario":
        sincronizar_docente(cursor, int(pk_valor), rol_anterior)


def _eliminar(cursor, tabla, pk, pk_valor):
    if tabla == "usuario":
        # El registro de docente de la cuenta se va con ella (si ya no dicta grupos).
        cursor.execute("SELECT id_docente, nombre FROM docente WHERE id_usuario=%s", (pk_valor,))
        docente = cursor.fetchone()
        if docente:
            eliminar_docente(cursor, docente["id_docente"], docente["nombre"])
    cursor.execute(f"DELETE FROM `{tabla}` WHERE `{pk}`=%s", (pk_valor,))


def _mensaje_integridad(tabla, error):
    """Explicación para la persona de por qué la base rechazó el cambio."""
    if error.errno in REGISTRO_EN_USO:
        return (f"No se puede eliminar: este registro de {tabla} tiene datos asociados "
                f"({DEPENDENCIAS.get(tabla, 'otros registros')}). Elimina o reasigna primero esos datos.")
    if error.errno == VALOR_DUPLICADO:
        return "Ya existe un registro con ese valor (código, correo o nombre repetido)."
    current_app.logger.exception("Restricción de la base al guardar en %s", tabla)
    return ("No se pudo guardar: el registro no cumple las reglas de la base de datos "
            "(revisa los campos obligatorios y las referencias a otras tablas).")


@bp.post("/admin/<tabla>/guardar")
@requiere_admin
def guardar_registro(tabla):
    if tabla not in TABLAS:
        abort(404)
    accion = request.form.get("accion")
    pk_valor = request.form.get("pk_value", "").strip()
    if accion not in ACCIONES or (accion != "crear" and not pk_valor):
        abort(400)
    volver = redirect(url_for("admin.admin_tabla", tabla=tabla))
    if tabla in SOLO_LECTURA and accion != "eliminar":
        flash(SOLO_LECTURA[tabla], "error")
        return volver
    bloqueo = bloqueo_propia_cuenta(tabla, accion, request.form)
    if bloqueo:
        flash(bloqueo, "error")
        return volver

    try:
        with transaccion() as cursor:
            campos, pk = obtener_campos(cursor, tabla, opciones_fk=False)
            if accion == "eliminar":
                _eliminar(cursor, tabla, pk, pk_valor)
            elif accion == "crear":
                _crear(cursor, tabla, _valores_formulario(campos, tabla, accion, request.form))
            else:
                _actualizar(cursor, tabla, pk, pk_valor, _valores_formulario(campos, tabla, accion, request.form))
        flash("Registro eliminado." if accion == "eliminar" else "Registro guardado correctamente.")
    except mysql.connector.IntegrityError as error:
        flash(_mensaje_integridad(tabla, error), "error")
    except ValueError as error:
        # Mensajes propios de la aplicación, pensados para la persona.
        flash(f"No se pudo guardar el registro: {error}", "error")
    except mysql.connector.DataError:
        current_app.logger.exception("Dato inválido al guardar en %s", tabla)
        flash("No se pudo guardar: algún dato no tiene el formato o la longitud permitida.", "error")
    except Exception:
        current_app.logger.exception("No se pudo guardar el registro en %s", tabla)
        flash("No se pudo guardar el registro por un error de la base de datos. Inténtalo de nuevo.", "error")
    return volver
