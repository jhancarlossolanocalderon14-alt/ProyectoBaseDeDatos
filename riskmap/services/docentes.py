"""El registro de docente es la parte «docente» de una cuenta con ese rol.

La tabla docente solo guarda lo propio del docente (su código) y la cuenta a la que pertenece;
el nombre y el correo están en usuario (la vista v_docente los une). La base garantiza con una
llave foránea compuesta que solo una cuenta con rol 'docente' tenga registro de docente, así que
la aplicación debe borrarlo ANTES de quitarle ese rol a la cuenta, y crearlo DESPUÉS de dárselo.
"""

import mysql.connector

from ..database import REGISTRO_EN_USO


def codigo_docente(id_usuario):
    """Código del registro de docente que se crea con la cuenta: DOC-0011."""
    return f"DOC-{id_usuario:04d}"


def asegurar_docente(cursor, id_usuario):
    """Crea el registro de docente de la cuenta si tiene rol 'docente' y aún no lo tiene.

    Se ejecuta dentro de la transacción que guarda la cuenta, después de guardarla."""
    cursor.execute("""SELECT u.rol, d.id_docente FROM usuario u
                      LEFT JOIN docente d ON d.id_usuario = u.id_usuario
                      WHERE u.id_usuario = %s""", (id_usuario,))
    cuenta = cursor.fetchone()
    if cuenta and cuenta["rol"] == "docente" and cuenta["id_docente"] is None:
        cursor.execute("INSERT INTO docente (cod_docente, id_usuario) VALUES (%s, %s)",
                       (codigo_docente(id_usuario), id_usuario))


def quitar_docente(cursor, id_usuario):
    """Borra el registro de docente de la cuenta, si tiene. ValueError si todavía dicta grupos.

    Se ejecuta antes de quitarle el rol docente a la cuenta o de eliminarla."""
    cursor.execute("""SELECT d.id_docente, u.nombre FROM docente d
                      JOIN usuario u ON u.id_usuario = d.id_usuario
                      WHERE d.id_usuario = %s""", (id_usuario,))
    docente = cursor.fetchone()
    if docente:
        eliminar_docente(cursor, docente["id_docente"], docente["nombre"])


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
        asegurar_docente(cursor, id_usuario)
    return len(pendientes)
