"""Conexión a MySQL, versión de la estructura y errores de la base que la aplicación interpreta."""

import re
from contextlib import contextmanager

import mysql.connector
from flask import g, has_app_context
from mysql.connector import errorcode

from .config import BASE_DATOS

# ---------- Errores de MySQL ----------
# Falta una tabla o una columna: la base se creó con una versión anterior de uni_alert.sql y le
# falta aplicar las migraciones.
TABLA_INEXISTENTE = errorcode.ER_NO_SUCH_TABLE        # 1146
COLUMNA_INEXISTENTE = errorcode.ER_BAD_FIELD_ERROR    # 1054
# Se intenta borrar una fila que otras tablas todavía referencian (ON DELETE RESTRICT).
REGISTRO_EN_USO = {errorcode.ER_ROW_IS_REFERENCED_2, errorcode.ER_ROW_IS_REFERENCED}  # 1451, 1217
# Se repite un valor de una columna UNIQUE.
VALOR_DUPLICADO = errorcode.ER_DUP_ENTRY              # 1062
# Un trigger rechazó el cambio (SIGNAL): el mensaje ya está escrito para la persona.
RECHAZO_DE_TRIGGER = errorcode.ER_SIGNAL_EXCEPTION    # 1644
# Una restricción CHECK no se cumple: 4025 en MariaDB, 3819 en MySQL 8.
CHECK_INCUMPLIDO = {4025, 3819}

# Versión de database/uni_alert.sql que necesita esta aplicación (tabla version_esquema).
VERSION_ESQUEMA = 7

MENSAJE_ESQUEMA_ANTERIOR = (
    "La base de datos tiene la estructura anterior. Desde la carpeta del proyecto ejecuta "
    "«python scripts/migrar_esquema.py» (prueba, no cambia nada) y luego "
    "«python scripts/migrar_esquema.py --aplicar», y vuelve a intentarlo.")
MENSAJE_SIN_CONEXION = "No se pudo consultar la base de datos. Verifica la conexión e inténtalo de nuevo."


def es_esquema_anterior(error):
    """True si el error de MySQL se debe a una tabla o columna que no existe todavía."""
    return getattr(error, "errno", None) in (TABLA_INEXISTENTE, COLUMNA_INEXISTENTE)


# Qué significa para la persona cada restricción CHECK de database/uni_alert.sql.
MENSAJES_CHECK = {
    "chk_programa_semestres": "La cantidad de semestres del programa debe estar entre 1 y 12.",
    "chk_asignatura_semestre": "El semestre de la asignatura debe estar entre 1 y 12.",
    "chk_periodo_anio": "El año del periodo debe estar entre 2000 y 2100.",
    "chk_periodo_numero": "El número del periodo debe ser 1, 2 o 3 (intersemestral).",
    "chk_usuario_director": "Una cuenta de Director de Programa debe tener un programa asignado.",
    "chk_docente_rol": "Un registro de docente solo puede pertenecer a una cuenta con rol Docente.",
    "chk_matricula_porcentaje": "El porcentaje de inasistencia debe estar entre 0 y 100.",
    "chk_calificacion_nota": "La nota debe estar entre 0 y 5.",
    "chk_inasistencia_semana": "La semana debe estar entre 1 y 30.",
    "chk_corte_peso": "El peso del corte debe ser mayor que 0 y como máximo 1 (por ejemplo 0,30).",
    "chk_regla_puntos": "Los puntos de una regla no pueden pasar de 100.",
    "chk_regla_minimo": "El valor mínimo de una regla no puede ser negativo.",
    "chk_nivel_minimo": "El puntaje mínimo de un nivel no puede pasar de 100.",
    "chk_importacion_archivo": "Una importación debe tener al menos un archivo.",
}


def mensaje_restriccion(error):
    """Mensaje para la persona si un trigger o un CHECK rechazó el cambio; None si es otro error."""
    errno = getattr(error, "errno", None)
    if errno == RECHAZO_DE_TRIGGER:
        return error.msg  # lo escribió el trigger en español
    if errno in CHECK_INCUMPLIDO:
        nombre = re.search(r"[`'](chk_\w+)[`']", error.msg or "")
        return MENSAJES_CHECK.get(nombre.group(1) if nombre else "",
                                  "El dato no cumple una de las reglas de la base de datos.")
    return None


class EsquemaDesactualizado(Exception):
    """La base no tiene la versión de la estructura que necesita la aplicación."""


def mensaje_error_bd(error, alternativo=MENSAJE_SIN_CONEXION):
    """Texto para la persona cuando falla la base: qué migración falta, o `alternativo`.

    El detalle técnico del error no se muestra; va al registro del servidor."""
    return MENSAJE_ESQUEMA_ANTERIOR if es_esquema_anterior(error) else alternativo


# ---------- Conexión ----------
def conectar():
    """Conexión nueva a MySQL con los datos de config.BASE_DATOS."""
    return mysql.connector.connect(**BASE_DATOS)


def _obtener_conexion():
    """(conexión, propia). Dentro de una petición web se reutiliza una sola conexión, que se
    cierra al terminar la petición (cerrar_conexion); fuera de Flask (scripts) se abre una
    propia que el llamador debe cerrar."""
    if not has_app_context():
        return conectar(), True
    if "conexion_bd" not in g:
        g.conexion_bd = conectar()
    return g.conexion_bd, False


def cerrar_conexion(_error=None):
    """Cierra la conexión de la petición, si se abrió alguna."""
    conexion = g.pop("conexion_bd", None)
    if conexion is not None:
        conexion.close()


def iniciar(app):
    app.teardown_appcontext(cerrar_conexion)


@contextmanager
def consulta():
    """Cursor de solo lectura (filas como diccionarios) que se cierra al salir del bloque.

        with consulta() as cursor:
            cursor.execute("SELECT ...")
    """
    conexion, propia = _obtener_conexion()
    try:
        cursor = conexion.cursor(dictionary=True)
        try:
            yield cursor
        finally:
            cursor.close()
        if not propia:
            # Termina la lectura para que el siguiente bloque de la petición vea datos actuales.
            conexion.rollback()
    finally:
        if propia:
            conexion.close()


@contextmanager
def transaccion(confirmar=True):
    """Cursor de una transacción: commit al terminar el bloque y rollback si lanza una excepción.

    Con confirmar=False siempre se deshace (sirve para simular una carga, como la vista previa)."""
    conexion, propia = _obtener_conexion()
    try:
        cursor = conexion.cursor(dictionary=True)
        try:
            yield cursor
        except BaseException:
            conexion.rollback()
            raise
        else:
            if confirmar:
                conexion.commit()
            else:
                conexion.rollback()
        finally:
            cursor.close()
    finally:
        if propia:
            conexion.close()


# ---------- Estructura de la base ----------
def version_esquema(cursor):
    """Versión de la estructura de la base, o 0 si es anterior a la tabla version_esquema."""
    try:
        cursor.execute("SELECT MAX(version) AS version FROM version_esquema")
    except mysql.connector.Error as error:
        if error.errno == TABLA_INEXISTENTE:
            return 0
        raise
    fila = cursor.fetchone()
    return (fila["version"] if fila else None) or 0


def esquema_desactualizado(cursor):
    """True si la base tiene una estructura anterior a la que necesita la aplicación."""
    return version_esquema(cursor) < VERSION_ESQUEMA


def comprobar_esquema():
    """EsquemaDesactualizado si la base no tiene la estructura que necesita la aplicación."""
    with consulta() as cursor:
        if esquema_desactualizado(cursor):
            raise EsquemaDesactualizado(MENSAJE_ESQUEMA_ANTERIOR)
