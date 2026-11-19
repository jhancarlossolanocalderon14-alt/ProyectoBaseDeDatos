"""Consultas de grupos: la descripción de cada grupo, los asignados a un docente y el bloqueo
que serializa las cargas de datos sobre un mismo grupo."""

from ..database import consulta

# Datos de un grupo para mostrarlo: asignatura, semestre, programa y periodo.
SELECT_GRUPO = """SELECT g.id_grupo, g.cod_grupo, g.nombre, a.nombre AS asignatura, a.semestre,
                         a.id_programa, p.nombre AS periodo
                  FROM grupo g
                  JOIN asignatura a ON a.id_asignatura = g.id_asignatura
                  JOIN periodo p ON p.id_periodo = g.id_periodo"""

# La cuenta se liga al docente con docente.id_usuario (no por correo, que puede cambiar). La base
# ya impide que una cuenta sin rol docente tenga registro de docente (llave compuesta); el filtro
# por rol se deja como segunda defensa.
DEL_DOCENTE = """ JOIN docente d ON d.id_docente = g.id_docente
                  JOIN usuario u ON u.id_usuario = d.id_usuario
                  WHERE d.id_usuario = %s AND u.rol = 'docente'"""

ORDEN = " ORDER BY p.anio DESC, p.numero DESC, g.cod_grupo"


def listar_grupos(cursor):
    """Todos los grupos, del periodo más reciente al más antiguo."""
    cursor.execute(SELECT_GRUPO + ORDEN)
    return cursor.fetchall()


def grupos_del_docente(cursor, id_usuario):
    """Grupos asignados a la cuenta docente."""
    cursor.execute(SELECT_GRUPO + DEL_DOCENTE + ORDEN, (id_usuario,))
    return cursor.fetchall()


def listar_grupos_docente(id_usuario):
    """grupos_del_docente con una conexión propia."""
    with consulta() as cursor:
        return grupos_del_docente(cursor, id_usuario)


def obtener_grupo_docente(cursor, id_usuario, id_grupo):
    """El grupo, si está asignado a la cuenta docente; si no, PermissionError."""
    cursor.execute(SELECT_GRUPO + DEL_DOCENTE + " AND g.id_grupo = %s", (id_usuario, id_grupo))
    grupo = cursor.fetchone()
    if grupo is None:
        raise PermissionError("El grupo no está asignado a tu cuenta docente.")
    return grupo


def obtener_grupo(cursor, id_grupo):
    """El grupo con su descripción, o ValueError si no existe."""
    cursor.execute(SELECT_GRUPO + " WHERE g.id_grupo = %s", (id_grupo,))
    grupo = cursor.fetchone()
    if grupo is None:
        raise ValueError("El grupo seleccionado no existe.")
    return grupo


def bloquear_grupo(cursor, id_grupo):
    """Bloquea la fila del grupo hasta el fin de la transacción, para que dos cargas al mismo
    grupo no se mezclen. Solo bloquea `grupo` (no las tablas que se unen para describirlo).
    ValueError si el grupo no existe."""
    cursor.execute("SELECT id_grupo FROM grupo WHERE id_grupo = %s FOR UPDATE", (id_grupo,))
    if cursor.fetchone() is None:
        raise ValueError("El grupo seleccionado no existe.")
