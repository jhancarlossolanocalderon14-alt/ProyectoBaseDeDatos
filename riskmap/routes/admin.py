"""Módulo del administrador: listado, alta, edición y borrado de las tablas de la base."""

import mysql.connector
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash

from ..auth import requiere_admin
from ..constants import ETIQUETAS_COLUMNAS, GRUPOS_TABLAS, INFO_TABLAS, TABLAS
from ..database import REGISTRO_EN_USO, VALOR_DUPLICADO, consulta, mensaje_restriccion, transaccion
from ..services.docentes import asegurar_docente, quitar_docente
from ..services.schema import obtener_campos

bp = Blueprint("admin", __name__)

ACCIONES = ("crear", "actualizar", "eliminar")

# Tablas que no se administran libremente: (acciones permitidas, explicación para la persona).
# Las demás admiten crear, actualizar y eliminar.
PERMISOS = {
    "docente": ({"eliminar"}, "Los docentes se crean desde la tabla usuario: al crear una cuenta con rol "
                              "Docente, su registro aparece aquí solo. Su nombre y su correo son los de la cuenta."),
    "rol": (set(), "Los roles los usa la aplicación para decidir los permisos; no se crean ni se cambian aquí."),
    "indicador": (set(), "Los indicadores los calcula el motor de alertas; sus reglas se ajustan en regla_alerta."),
    "corte": ({"actualizar"}, "Los cortes corresponden a las columnas P1, P2 y Exa del reporte de notas: aquí "
                              "solo se ajustan su nombre y su peso en la nota final."),
    "importacion": (set(), "La bitácora la escribe la aplicación al confirmar cada importación; no se modifica."),
}
# Columnas que se pueden editar cuando la tabla solo permite algunas.
EDITABLES = {"corte": {"nombre", "peso"}}

# Qué datos pueden impedir el borrado de cada tabla.
DEPENDENCIAS = {
    "programa": "asignaturas, estudiantes o cuentas de usuario",
    "periodo": "grupos",
    "asignatura": "grupos",
    "docente": "grupos",
    "estudiante": "matrículas",
    "grupo": "matrículas o importaciones registradas",
    "usuario": "importaciones registradas a su nombre",
    "rol": "cuentas de usuario",
    "indicador": "reglas de alerta",
    "corte": "calificaciones",
}


def permitidas(tabla):
    return PERMISOS.get(tabla, (set(ACCIONES), None))[0]


def contar_registros():
    """{tabla: número de registros} de todas las tablas administrables; {} si la base no responde
    (el inicio del módulo se muestra igual, sin los conteos)."""
    try:
        with consulta() as cursor:
            # Los nombres salen de TABLAS (lista fija), nunca de la petición.
            cursor.execute(" UNION ALL ".join(f"SELECT '{tabla}' AS tabla, COUNT(*) AS filas FROM `{tabla}`"
                                              for tabla in TABLAS))
            return {fila["tabla"]: fila["filas"] for fila in cursor.fetchall()}
    except Exception:
        current_app.logger.exception("No se pudieron contar los registros de las tablas")
        return {}


@bp.route("/admin")
@requiere_admin
def admin_inicio():
    return render_template("admin/inicio.html", titulo="Administración", grupos_tablas=GRUPOS_TABLAS,
                           info_tablas=INFO_TABLAS, conteos=contar_registros())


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
        if request.args.get("editar") and "actualizar" in permitidas(tabla):
            cursor.execute(f"SELECT * FROM `{tabla}` WHERE `{pk}`=%s", (request.args["editar"],))
            registro = cursor.fetchone()
    nombre, icono, descripcion = INFO_TABLAS[tabla]
    # El panel del formulario se abre solo al editar o con ?nuevo (sin JavaScript también funciona).
    return render_template("admin/tabla.html", titulo=nombre, tabla=tabla, nombre_tabla=nombre, icono_tabla=icono,
                           descripcion=descripcion, campos=campos, pk=pk, filas=filas, registro=registro,
                           abrir_panel=registro is not None or "nuevo" in request.args,
                           permisos=permitidas(tabla), aviso=PERMISOS.get(tabla, (None, None))[1],
                           editables=EDITABLES.get(tabla), etiquetas_columnas=ETIQUETAS_COLUMNAS)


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
    editables = EDITABLES.get(tabla)
    valores = {}
    for campo in campos:
        nombre = campo["name"]
        if campo["auto"] or (editables is not None and nombre not in editables):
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
        asegurar_docente(cursor, cursor.lastrowid)


def _actualizar(cursor, tabla, pk, pk_valor, valores):
    if not valores:
        raise ValueError("No hay campos para actualizar.")
    if tabla == "usuario" and "rol" in valores and valores["rol"] != "docente":
        # La llave compuesta docente → usuario no deja quitar el rol con el registro de docente
        # puesto: primero se borra (ValueError si todavía dicta grupos).
        quitar_docente(cursor, pk_valor)
    asignaciones = ", ".join(f"`{columna}`=%s" for columna in valores)
    cursor.execute(f"UPDATE `{tabla}` SET {asignaciones} WHERE `{pk}`=%s", (*valores.values(), pk_valor))
    if tabla == "usuario":
        asegurar_docente(cursor, int(pk_valor))


def _eliminar(cursor, tabla, pk, pk_valor):
    if tabla == "usuario":
        quitar_docente(cursor, pk_valor)  # el registro de docente se va con la cuenta
    cursor.execute(f"DELETE FROM `{tabla}` WHERE `{pk}`=%s", (pk_valor,))


def _mensaje_integridad(tabla, error):
    """Explicación para la persona de por qué la base rechazó el cambio."""
    if error.errno in REGISTRO_EN_USO:
        return (f"No se puede eliminar ni cambiar: este registro de {tabla} tiene datos asociados "
                f"({DEPENDENCIAS.get(tabla, 'otros registros')}). Elimina o reasigna primero esos datos.")
    if error.errno == VALOR_DUPLICADO:
        return "Ya existe un registro con ese valor (código, correo o nombre repetido)."
    restriccion = mensaje_restriccion(error)
    if restriccion:
        return f"No se pudo guardar: {restriccion}"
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
    if accion not in permitidas(tabla):
        flash(PERMISOS[tabla][1], "error")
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
    except mysql.connector.DatabaseError as error:
        restriccion = mensaje_restriccion(error)  # trigger (1644) o CHECK de MySQL 8 (3819)
        if restriccion is None:
            current_app.logger.exception("No se pudo guardar el registro en %s", tabla)
        flash(f"No se pudo guardar: {restriccion}" if restriccion else
              "No se pudo guardar el registro por un error de la base de datos. Inténtalo de nuevo.", "error")
    except Exception:
        current_app.logger.exception("No se pudo guardar el registro en %s", tabla)
        flash("No se pudo guardar el registro por un error de la base de datos. Inténtalo de nuevo.", "error")
    return volver
