"""Estudiantes de los reportes: validación y matrícula en el grupo."""

LONGITUDES = {"Código": 50, "Estudiante": 100, "Correo": 100}


def validar_estudiantes(filas):
    """Valida [(codigo, nombre, correo), ...] y devuelve los valores sin espacios sobrantes.

    El correo puede ser None cuando el reporte no lo trae (inasistencia): ese estudiante
    solo se podrá vincular si ya existe en la base. Los códigos son texto, para no perder
    los ceros a la izquierda.
    """
    estudiantes = []
    for numero, (codigo, nombre, correo) in enumerate(filas, start=1):
        codigo, nombre = str(codigo or "").strip(), str(nombre or "").strip()
        correo = None if correo is None else str(correo).strip()
        if not codigo or not nombre or correo == "":
            raise ValueError(f"Hay datos incompletos en la fila {numero} (código, nombre o correo).")
        if (len(codigo) > LONGITUDES["Código"] or len(nombre) > LONGITUDES["Estudiante"]
                or len(correo or "") > LONGITUDES["Correo"]):
            raise ValueError(f"Los datos de la fila {numero} exceden la longitud permitida: "
                             "Código (50), Estudiante (100), Correo (100).")
        estudiantes.append((codigo, nombre, correo))
    return estudiantes


def vincular_estudiantes(cursor, id_grupo, id_programa, estudiantes, resumen):
    """Crea los estudiantes que no existen y los matricula en el grupo (sin commit).

    `cursor` es un cursor con dictionary=True de una transacción abierta; el llamador
    bloquea el grupo y comprueba el programa. Devuelve {codigo: estado}, con estado
    "nuevo", "nuevo_sin_correo", "vinculado" o "en_grupo", y actualiza en `resumen` los
    contadores nuevos, sin_correo, correos_completados, vinculados y ya_en_grupo.

    El reporte de inasistencia no trae correos: esos estudiantes se crean sin correo
    (NULL) y el correo se completa cuando llega el reporte de notas. Fuera de eso, los
    datos de un estudiante que ya existe no se modifican.
    """
    estados = {}
    for codigo, nombre, correo in estudiantes:
        if codigo in estados:
            continue  # repetido dentro del mismo reporte
        cursor.execute("SELECT id_estudiante, correo FROM estudiante WHERE cod_estudiante = %s", (codigo,))
        estudiante = cursor.fetchone()
        if estudiante:
            id_estudiante = estudiante["id_estudiante"]
            estado = "vinculado"
            if correo and not estudiante["correo"]:
                cursor.execute("UPDATE estudiante SET correo = %s WHERE id_estudiante = %s", (correo, id_estudiante))
                resumen["correos_completados"] += 1
        else:
            cursor.execute(
                "INSERT INTO estudiante (cod_estudiante, id_programa, nombre, correo) VALUES (%s, %s, %s, %s)",
                (codigo, id_programa, nombre, correo),
            )
            id_estudiante = cursor.lastrowid
            resumen["nuevos"] += 1
            if correo is None:
                resumen["sin_correo"] += 1
                estado = "nuevo_sin_correo"
            else:
                estado = "nuevo"
        cursor.execute(
            "SELECT id_matricula FROM matricula WHERE id_grupo = %s AND id_estudiante = %s",
            (id_grupo, id_estudiante),
        )
        if cursor.fetchone():
            resumen["ya_en_grupo"] += 1
            estados[codigo] = "en_grupo"
            continue
        cursor.execute("INSERT INTO matricula (id_grupo, id_estudiante) VALUES (%s, %s)",
                       (id_grupo, id_estudiante))
        resumen["vinculados"] += 1
        estados[codigo] = estado
    return estados


def buscar_matricula(cursor, codigo, id_grupo):
    """id_matricula del estudiante (por código) en el grupo, o None si no está matriculado."""
    cursor.execute("""SELECT m.id_matricula FROM matricula m
                      JOIN estudiante e ON e.id_estudiante = m.id_estudiante
                      WHERE e.cod_estudiante = %s AND m.id_grupo = %s""", (codigo, id_grupo))
    fila = cursor.fetchone()
    return fila["id_matricula"] if fila else None
