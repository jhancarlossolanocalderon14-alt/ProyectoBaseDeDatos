"""El registro de docente nace de la cuenta: una cuenta con rol «docente» tiene siempre su fila
en la tabla docente (la que se asigna a los grupos), con el mismo nombre y correo.

Así el administrador crea al docente una sola vez, en «usuario», y en «grupo» lo encuentra con el
nombre que le puso a la cuenta; no hay que crear ni ligar un segundo registro a mano.
"""

import mysql.connector

from ..database import REGISTRO_EN_USO

LARGO_CORREO_DOCENTE = 100  # la columna docente.correo es más corta que usuario.correo


def sincronizar_docente(cursor, id_usuario, rol_anterior=None):
    """Crea, actualiza o elimina el registro de docente de una cuenta, según su rol actual.

    Se ejecuta dentro de la transacción que guarda la cuenta. `rol_anterior` es el rol que tenía
    antes de guardar (None si la cuenta es nueva): el registro solo se elimina si la cuenta dejó
    de ser docente. Lanza ValueError si todavía tiene grupos asignados.
    """
    cursor.execute("SELECT nombre, correo, rol FROM usuario WHERE id_usuario = %s", (id_usuario,))
    cuenta = cursor.fetchone() or {"nombre": None, "correo": None, "rol": None}
    cursor.execute("SELECT id_docente FROM docente WHERE id_usuario = %s", (id_usuario,))
    docente = cursor.fetchone()
    nombre, correo, rol = cuenta["nombre"], cuenta["correo"], cuenta["rol"]

    if rol == "docente":
        if len(correo) > LARGO_CORREO_DOCENTE:
            raise ValueError(f"El correo de un docente admite hasta {LARGO_CORREO_DOCENTE} caracteres.")
        if docente:
            cursor.execute("UPDATE docente SET nombre = %s, correo = %s WHERE id_docente = %s",
                           (nombre, correo, docente["id_docente"]))
        else:
            cursor.execute("INSERT INTO docente (cod_docente, nombre, correo, id_usuario) VALUES (%s, %s, %s, %s)",
                           (f"DOC-{id_usuario:04d}", nombre, correo, id_usuario))
    elif docente and rol_anterior == "docente":
        eliminar_docente(cursor, docente["id_docente"], nombre)


def eliminar_docente(cursor, id_docente, nombre=None):
    """Elimina el registro de docente; ValueError si todavía dicta grupos."""
    try:
        cursor.execute("DELETE FROM docente WHERE id_docente = %s", (id_docente,))
    except mysql.connector.IntegrityError as error:
        if error.errno not in REGISTRO_EN_USO:  # solo se explica el caso «tiene grupos»
            raise
        quien = f"{nombre} " if nombre else "El docente "
        raise ValueError(f"{quien}tiene grupos asignados. Reasígnalos a otro docente o elimínalos primero "
                         "(tabla grupo).") from None


def sincronizar_todos(cursor):
    """Crea el registro de docente de toda cuenta con rol docente que todavía no lo tenga.
    Devuelve cuántos creó."""
    cursor.execute("""SELECT u.id_usuario FROM usuario u
                      LEFT JOIN docente d ON d.id_usuario = u.id_usuario
                      WHERE u.rol = 'docente' AND d.id_docente IS NULL""")
    pendientes = [fila["id_usuario"] for fila in cursor.fetchall()]
    for id_usuario in pendientes:
        sincronizar_docente(cursor, id_usuario)
    return len(pendientes)
