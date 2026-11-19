"""Estudiantes de los reportes: validación y matrícula en el grupo."""

LONGITUDES = {"Código": 20, "Estudiante": 100, "Correo": 150}  # las de la tabla estudiante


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
            raise ValueError(f"Los datos de la fila {numero} exceden la longitud permitida: " +
                             ", ".join(f"{campo} ({largo})" for campo, largo in LONGITUDES.items()) + ".")
        estudiantes.append((codigo, nombre, correo))
    return estudiantes


def _estudiantes_existentes(cursor, codigos):
    """{codigo: fila con id_estudiante y correo} de los códigos que ya están en la base."""
    if not codigos:
        return {}
    marcadores = ", ".join(["%s"] * len(codigos))
    cursor.execute(f"SELECT id_estudiante, cod_estudiante, correo FROM estudiante "
                   f"WHERE cod_estudiante IN ({marcadores})", tuple(codigos))
    return {fila["cod_estudiante"].casefold(): fila for fila in cursor.fetchall()}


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
    # Dos consultas para todo el reporte, en vez de dos o tres por estudiante.
    existentes = _estudiantes_existentes(cursor, list(dict.fromkeys(codigo for codigo, _, _ in estudiantes)))
    cursor.execute("SELECT id_estudiante FROM matricula WHERE id_grupo = %s", (id_grupo,))
    en_grupo = {fila["id_estudiante"] for fila in cursor.fetchall()}

    estados = {}
    for codigo, nombre, correo in estudiantes:
        if codigo in estados:
            continue  # repetido dentro del mismo reporte
        estudiante = existentes.get(codigo.casefold())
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
        if id_estudiante in en_grupo:
            resumen["ya_en_grupo"] += 1
            estados[codigo] = "en_grupo"
            continue
        cursor.execute("INSERT INTO matricula (id_grupo, id_estudiante) VALUES (%s, %s)",
                       (id_grupo, id_estudiante))
        resumen["vinculados"] += 1
        estados[codigo] = estado
    return estados


def matriculas_por_codigo(cursor, id_grupo):
    """{código del estudiante: id_matricula} de todas las matrículas del grupo, en una consulta.

    Las claves van en casefold, como compara MySQL (intercalación sin distinción de mayúsculas)."""
    cursor.execute("""SELECT e.cod_estudiante, m.id_matricula FROM matricula m
                      JOIN estudiante e ON e.id_estudiante = m.id_estudiante
                      WHERE m.id_grupo = %s""", (id_grupo,))
    return {fila["cod_estudiante"].casefold(): fila["id_matricula"] for fila in cursor.fetchall()}
