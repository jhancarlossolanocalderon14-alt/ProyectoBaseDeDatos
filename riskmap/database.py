"""Conexión e inicialización de la tabla de cuentas."""

import mysql.connector
from .config import BASE_DATOS


def conectar():
    return mysql.connector.connect(**BASE_DATOS)


# Errores de MySQL cuando falta una tabla o una columna: la base se creó con una versión
# anterior de uni_alert.sql y le falta aplicar las migraciones.
TABLA_INEXISTENTE = 1146
COLUMNA_INEXISTENTE = 1054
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


def falta_migracion(cursor):
    """True si a la base le falta la tabla matricula (migración 005) o regla_alerta (006).

    `cursor` debe ser un cursor con dictionary=True."""
    cursor.execute("""SELECT COUNT(*) AS n FROM information_schema.tables
                      WHERE table_schema = DATABASE() AND table_name IN ('matricula', 'regla_alerta')""")
    fila = cursor.fetchone()
    return fila is not None and fila["n"] in (0, 1)


def asegurar_tabla_usuarios():
    conexion = conectar()
    try:
        cursor = conexion.cursor()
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
        conexion.commit()
        cursor.close()
    finally:
        conexion.close()


