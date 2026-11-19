"""Conexión a MySQL, errores de la base que la aplicación interpreta y tabla de cuentas."""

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

MENSAJE_ESQUEMA_ANTERIOR = (
    "La base de datos tiene la estructura anterior (no tiene la tabla matricula o la tabla "
    "regla_alerta). Importa en phpMyAdmin, sobre la base uni_alert, las migraciones que falten de "
    "database/migraciones/ (005_matricula_y_semanas.sql y luego 006_reglas_y_ajustes.sql) "
    "y vuelve a intentarlo.")
MENSAJE_SIN_CONEXION = "No se pudo consultar la base de datos. Verifica la conexión e inténtalo de nuevo."


def es_esquema_anterior(error):
    """True si el error de MySQL se debe a una tabla o columna que no existe todavía."""
    return getattr(error, "errno", None) in (TABLA_INEXISTENTE, COLUMNA_INEXISTENTE)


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
def falta_migracion(cursor):
    """True si a la base le falta la tabla matricula (migración 005) o regla_alerta (006)."""
    cursor.execute("""SELECT COUNT(*) AS n FROM information_schema.tables
                      WHERE table_schema = DATABASE() AND table_name IN ('matricula', 'regla_alerta')""")
    fila = cursor.fetchone()
    return fila is not None and fila["n"] < 2  # falta alguna de las dos tablas


def asegurar_tabla_usuarios():
    """Crea la tabla usuario si todavía no existe (bases anteriores a la migración 000)."""
    with transaccion() as cursor:
        cursor.execute("""CREATE TABLE IF NOT EXISTS usuario (
            id_usuario INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
            nombre VARCHAR(100) NOT NULL,
            correo VARCHAR(150) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            rol ENUM('docente','director_programa','administrador') NOT NULL,
            id_programa INT NULL,
            CONSTRAINT fk_usuario_programa FOREIGN KEY (id_programa)
              REFERENCES programa(id_programa) ON DELETE RESTRICT ON UPDATE RESTRICT,
            CONSTRAINT chk_usuario_director
              CHECK (rol <> 'director_programa' OR id_programa IS NOT NULL)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")
