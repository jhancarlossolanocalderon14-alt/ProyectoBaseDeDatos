TABLAS = (
    "asignatura", "calificacion", "docente", "estudiante", "grupo",
    "inasistencia", "matricula", "nivel_riesgo", "periodo", "programa",
    "regla_alerta", "usuario",
)

# Las mismas tablas, agrupadas para el inicio del módulo de administración.
GRUPOS_TABLAS = (
    ("Catálogo académico", "Se registra en este orden: programa, periodo, asignatura y grupo. El docente del grupo "
     "se elige entre las cuentas con rol Docente.", ("programa", "periodo", "asignatura", "grupo")),
    ("Cuentas", "Quién entra a la aplicación y con qué rol. Cada cuenta Docente crea sola su registro en «docente».",
     ("usuario", "docente")),
    ("Reglas de alerta", "Puntos de cada indicador y rangos de los niveles verde, amarillo y rojo.",
     ("regla_alerta", "nivel_riesgo")),
    ("Datos importados", "Se llenan al importar los reportes; aquí se pueden corregir a mano.",
     ("estudiante", "matricula", "calificacion", "inasistencia")),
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
