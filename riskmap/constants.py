TABLAS = (
    "asignatura", "calificacion", "corte", "docente", "estudiante", "grupo", "importacion",
    "inasistencia", "indicador", "matricula", "nivel_riesgo", "periodo", "programa",
    "regla_alerta", "rol", "usuario",
)

# Cómo se presenta cada tabla a la persona: (nombre, icono de _ui.html, qué guarda en una línea).
INFO_TABLAS = {
    "programa": ("Programas académicos", "programa", "Carreras con su código y número de semestres."),
    "periodo": ("Periodos", "periodo", "Año y número de cada periodo académico."),
    "asignatura": ("Asignaturas", "asignatura", "Materias de cada programa y su semestre."),
    "grupo": ("Grupos", "grupos", "Cada asignatura en un periodo, con su docente."),
    "corte": ("Cortes de nota", "corte", "Peso de P1, P2 y Exa en la nota final."),
    "usuario": ("Usuarios", "cuentas", "Cuentas de acceso y su rol."),
    "docente": ("Docentes", "docente", "Se crean solos con cada cuenta de rol Docente."),
    "rol": ("Roles", "rol", "Docente, Director de Programa y Administrador."),
    "regla_alerta": ("Reglas de alerta", "reglas", "Puntos de cada indicador según su valor."),
    "indicador": ("Indicadores", "indicador", "Calificación, inasistencia y tendencia."),
    "nivel_riesgo": ("Niveles de riesgo", "nivel", "Puntaje mínimo de verde, amarillo y rojo."),
    "estudiante": ("Estudiantes", "estudiante", "Se crean al importar los reportes."),
    "matricula": ("Matrículas", "matricula", "Cada estudiante inscrito en un grupo."),
    "calificacion": ("Calificaciones", "calificacion", "Nota de cada corte por matrícula."),
    "inasistencia": ("Inasistencias", "inasistencia", "Faltas por semana de cada matrícula."),
    "importacion": ("Bitácora de importaciones", "bitacora", "Quién importó qué reportes y cuándo."),
}

# Las mismas tablas, por dominio, para el inicio del módulo de administración:
# (título, icono, subtítulo de una línea, explicación completa para la ayuda «?», tablas).
GRUPOS_TABLAS = (
    ("Catálogo académico", "programa", "Lo que se dicta y cuándo.",
     "Se registra en este orden: programa, periodo, asignatura y grupo. El docente del grupo se elige entre "
     "las cuentas con rol Docente. Los cortes fijan el peso de P1, P2 y Exa en la nota final.",
     ("programa", "periodo", "asignatura", "grupo", "corte")),
    ("Cuentas", "cuentas", "Quién entra y con qué rol.",
     "Quién entra a la aplicación y con qué rol. Cada cuenta de rol Docente crea sola su registro en Docentes.",
     ("usuario", "docente", "rol")),
    ("Reglas de alerta", "reglas", "Cómo se calcula el riesgo.",
     "Puntos de cada indicador por rango (cada regla vale hasta el valor mínimo de la siguiente) y puntaje "
     "mínimo de los niveles verde, amarillo y rojo.", ("regla_alerta", "indicador", "nivel_riesgo")),
    ("Datos importados", "importar", "Lo que llega de los reportes.",
     "Se llenan al importar los reportes PDF; aquí se pueden corregir a mano. La bitácora registra quién "
     "importó qué y cuándo.", ("estudiante", "matricula", "calificacion", "inasistencia", "importacion")),
)

# Nombre de cada columna para la persona (formularios y listados del administrador). Las que no estén
# aquí se muestran con la primera letra en mayúscula y espacios en lugar de «_».
ETIQUETAS_COLUMNAS = {
    "id_programa": "Programa académico", "id_periodo": "Periodo", "id_asignatura": "Asignatura",
    "id_grupo": "Grupo", "id_docente": "Docente", "id_usuario": "Usuario", "id_estudiante": "Estudiante",
    "id_matricula": "Matrícula", "id_corte": "Corte",
    "cod_programa": "Código", "cod_asignatura": "Código", "cod_grupo": "Código", "cod_docente": "Código",
    "cod_estudiante": "Código", "codigo": "Código",
    "cantidad_semestres": "Semestres", "anio": "Año", "numero": "Número", "clave": "Contraseña",
    "cantidad": "Faltas", "descripcion": "Descripción", "valor_minimo": "Valor mínimo",
    "puntaje_minimo": "Puntaje mínimo", "porcentaje_inasistencia": "Inasistencia (%)",
    "actualizado_en": "Actualizado", "importado_en": "Fecha", "archivo_notas": "Archivo de notas",
    "archivo_inasistencia": "Archivo de inasistencia", "estudiantes_nuevos": "Estudiantes nuevos",
    "estudiantes_vinculados": "Estudiantes vinculados", "notas_guardadas": "Notas guardadas",
    "semanas_guardadas": "Semanas guardadas",
}

ROLES = ("docente", "director_programa", "administrador")

ETIQUETAS_ROL = {
    "docente": "Docente",
    "director_programa": "Director de Programa",
    "administrador": "Administrador",
}


# Escala de notas (0,0 a 5,0). Se usa al validar las cargas; la base lo exige con CHECK.
NOTA_MINIMA = 0
NOTA_MAXIMA = 5
