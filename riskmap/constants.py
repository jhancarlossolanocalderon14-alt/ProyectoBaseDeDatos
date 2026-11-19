TABLAS = (
    "asignatura", "calificacion", "corte", "docente", "estudiante", "grupo", "importacion",
    "inasistencia", "indicador", "matricula", "nivel_riesgo", "periodo", "programa",
    "regla_alerta", "rol", "usuario",
)

# Las mismas tablas, agrupadas para el inicio del módulo de administración.
GRUPOS_TABLAS = (
    ("Catálogo académico", "Se registra en este orden: programa, periodo, asignatura y grupo. El docente del grupo "
     "se elige entre las cuentas con rol Docente. Los cortes fijan el peso de P1, P2 y Exa en la nota final.",
     ("programa", "periodo", "asignatura", "grupo", "corte")),
    ("Cuentas", "Quién entra a la aplicación y con qué rol. Cada cuenta Docente crea sola su registro en «docente».",
     ("usuario", "docente", "rol")),
    ("Reglas de alerta", "Puntos de cada indicador por rango (cada regla vale hasta el mínimo de la siguiente) "
     "y puntaje mínimo de los niveles verde, amarillo y rojo.", ("regla_alerta", "indicador", "nivel_riesgo")),
    ("Datos importados", "Se llenan al importar los reportes; aquí se pueden corregir a mano. La bitácora registra "
     "quién importó qué y cuándo.", ("estudiante", "matricula", "calificacion", "inasistencia", "importacion")),
)

ROLES = ("docente", "director_programa", "administrador")

ETIQUETAS_ROL = {
    "docente": "Docente",
    "director_programa": "Director de Programa",
    "administrador": "Administrador",
}


# Escala de notas (0,0 a 5,0). Se usa al validar las cargas; la base lo exige con CHECK.
NOTA_MINIMA = 0
NOTA_MAXIMA = 5
