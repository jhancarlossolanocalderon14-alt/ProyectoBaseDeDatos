"""Cifras del inicio de cada rol: estudiantes, niveles de riesgo y última importación del periodo actual."""

from . import alertas

# Última importación con su grupo y quién la hizo; las condiciones se agregan por rol.
_SQL_ULTIMA = ("SELECT i.importado_en, g.nombre AS grupo, u.nombre AS usuario FROM importacion i "
               "JOIN grupo g ON g.id_grupo = i.id_grupo JOIN usuario u ON u.id_usuario = i.id_usuario ")


def _niveles(cursor, id_periodo, **filtros):
    """Conteo de estudiantes por nivel global ({"rojo", "amarillo", "verde", "sin_datos", "total"})."""
    reglas, niveles = alertas.cargar_reglas(cursor)
    filas = alertas.consultar_resumen(cursor, id_periodo, **filtros)
    estudiantes = alertas.resumen_estudiantes(alertas.evaluar(filas, reglas, niveles), niveles)
    return alertas.contar_niveles(estudiantes)


def _ultima(cursor, condicion="", parametros=()):
    cursor.execute(_SQL_ULTIMA + condicion + " ORDER BY i.importado_en DESC LIMIT 1", parametros)
    return cursor.fetchone()


def cifras_inicio(cursor, usuario):
    """{"periodo", "niveles", "grupos", "docentes", "ultima"} para el rol de la cuenta. Sin periodos
    registrados devuelve solo la última importación (los conteos no tienen a qué referirse)."""
    periodos = alertas.listar_periodos(cursor)
    periodo = periodos[0] if periodos else None
    rol, id_usuario = usuario["rol"], usuario["id_usuario"]
    cifras = {"periodo": periodo}

    if rol == "docente":
        de_mis_grupos = " JOIN docente d ON d.id_docente = g.id_docente WHERE d.id_usuario = %s"
        cifras["ultima"] = _ultima(cursor, de_mis_grupos, (id_usuario,))
        if periodo:
            cifras["niveles"] = _niveles(cursor, periodo["id_periodo"], id_usuario_docente=id_usuario)
            cursor.execute("SELECT COUNT(*) AS n FROM grupo g JOIN docente d ON d.id_docente = g.id_docente "
                           "WHERE d.id_usuario = %s AND g.id_periodo = %s", (id_usuario, periodo["id_periodo"]))
            cifras["grupos"] = cursor.fetchone()["n"]
    elif rol == "director_programa":
        id_programa = usuario.get("id_programa")
        cifras["ultima"] = _ultima(cursor, " JOIN asignatura a ON a.id_asignatura = g.id_asignatura "
                                           "WHERE a.id_programa = %s", (id_programa,))
        if periodo and id_programa is not None:
            cifras["niveles"] = _niveles(cursor, periodo["id_periodo"], id_programa=id_programa)
    else:
        cifras["ultima"] = _ultima(cursor)
        if periodo:
            cifras["niveles"] = _niveles(cursor, periodo["id_periodo"])
            cursor.execute("SELECT COUNT(DISTINCT id_docente) AS n FROM grupo WHERE id_periodo = %s",
                           (periodo["id_periodo"],))
            cifras["docentes"] = cursor.fetchone()["n"]
    return cifras
