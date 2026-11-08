TABLAS = (
    "asignatura", "calificacion", "docente", "estudiante", "grupo",
    "grupo_estudiante", "inasistencia", "periodo", "programa", "usuario",
)

ROLES = ("profesor", "director_programa", "administrador")

ETIQUETAS_ROL = {
    "profesor": "Profesor",
    "director_programa": "Director de Programa",
    "administrador": "Administrador",
}


# Escala de notas (0,0 a 5,0). Se usa al validar las cargas; la base lo exige con CHECK.
NOTA_MINIMA = 0
NOTA_MAXIMA = 5
