"""Consulta e importación de calificaciones de los grupos asignados al docente."""

from decimal import Decimal, InvalidOperation

import pandas as pd

from ..constants import NOTA_MAXIMA, NOTA_MINIMA
from ..database import conectar
from .matriculas import buscar_matricula

# Columna del reporte → número de corte en la tabla calificacion.
CORTES = {"P1": 1, "P2": 2, "Exa": 3}
MINIMA, MAXIMA = Decimal(NOTA_MINIMA), Decimal(NOTA_MAXIMA)


def leer_calificaciones(archivo):
    """Lee el Excel de calificaciones. Devuelve (registros, omitidos, ignoradas)."""
    datos = pd.read_excel(archivo, header=None, dtype=str, keep_default_na=False)
    return interpretar_calificaciones([list(fila) for fila in datos.itertuples(index=False, name=None)])


def interpretar_calificaciones(filas, permitir_vacio=False):
    """Valida una tabla de calificaciones dada como lista de filas de texto.

    La usan el Excel del docente y el PDF importado desde la web. Devuelve
    (registros, omitidos, ignoradas), donde registros = [(fila, codigo, {corte: Decimal})].
    Con permitir_vacio=True, un reporte sin ninguna nota devuelve registros vacíos en vez de error.
    """
    tabla = [["" if valor is None else str(valor) for valor in fila] for fila in filas]
    # Admite encabezados en la primera fila y reportes con dos filas de título.
    encabezado = None
    for indice in range(min(3, len(tabla))):
        nombres = [valor.strip() for valor in tabla[indice]]
        if "Código" in nombres and any(corte in nombres for corte in CORTES):
            encabezado = indice
            break
    if encabezado is None:
        raise ValueError("El Excel debe incluir Código y al menos una columna P1, P2 o Exa "
                         "en la fila 1, 2 o 3.")
    relevantes = ["Código"] + [corte for corte in CORTES if corte in nombres]
    if any(nombres.count(columna) != 1 for columna in relevantes):
        raise ValueError("Los encabezados Código, P1, P2 y Exa no deben repetirse.")
    posiciones = {columna: nombres.index(columna) for columna in relevantes}

    # 1) Valida cada nota y guarda todas las filas, con o sin notas.
    filas = []
    for numero, fila in enumerate(tabla[encabezado + 1:], start=encabezado + 2):
        fila = fila + [""] * (len(nombres) - len(fila))
        notas = {}
        for corte in relevantes[1:]:
            valor = fila[posiciones[corte]].strip()
            if not valor:
                continue
            try:
                nota = Decimal(valor.replace(",", "."))
            except InvalidOperation:
                raise ValueError(f"Nota inválida en la fila {numero}, columna {corte}.") from None
            if not nota.is_finite() or not MINIMA <= nota <= MAXIMA:
                raise ValueError(f"La nota de {corte} en la fila {numero} debe estar entre "
                                 f"{NOTA_MINIMA} y {NOTA_MAXIMA},0.")
            if nota != nota.quantize(Decimal("0.01")):
                raise ValueError(f"La nota de {corte} en la fila {numero} debe tener como máximo dos decimales.")
            notas[corte] = nota
        filas.append((numero, fila[posiciones["Código"]].strip(), notas))

    # 2) El portal muestra 0.0 en los cortes que aún no se han calificado. Si TODOS los
    #    estudiantes del archivo tienen exactamente 0 en una columna (sin celdas vacías),
    #    esa columna se toma como "sin calificar" y no se guarda. Un 0 real suelto se conserva.
    con_codigo = [notas for _, codigo, notas in filas if codigo]
    ignoradas = [corte for corte in relevantes[1:]
                 if len(con_codigo) >= 2 and all(notas.get(corte) == 0 for notas in con_codigo)]

    # 3) Arma los registros a guardar.
    registros, codigos = [], set()
    omitidos = 0
    for numero, codigo, notas in filas:
        notas = {CORTES[c]: nota for c, nota in notas.items() if c not in ignoradas}
        if not notas:
            omitidos += 1
            continue
        if not codigo:
            raise ValueError(f"Falta el código del estudiante en la fila {numero}.")
        if codigo.casefold() in codigos:
            raise ValueError(f"El código {codigo} está repetido en el archivo (fila {numero}).")
        codigos.add(codigo.casefold())
        registros.append((numero, codigo, notas))
    if not registros and not permitir_vacio:
        if ignoradas:
            raise ValueError(f"El archivo no contiene calificaciones para cargar: {', '.join(ignoradas)} "
                             "viene(n) en 0 para todos los estudiantes (sin calificar).")
        raise ValueError("El archivo no contiene calificaciones para cargar.")
    return registros, omitidos, ignoradas


def guardar_calificaciones(cursor, id_grupo, registros, resumen):
    """Guarda las notas con el cursor de una transacción abierta (sin commit).

    Cada nota es una fila (matrícula, corte, nota): si ya existe ese corte se reemplaza.
    Un corte que no viene en el archivo no se toca. Actualiza en `resumen` los contadores
    creados y actualizados (filas de nota) y notas. El llamador comprueba los permisos
    sobre el grupo y lo bloquea antes de llamar.
    """
    for numero, codigo, notas in registros:
        id_matricula = buscar_matricula(cursor, codigo, id_grupo)
        if id_matricula is None:
            raise ValueError(f"El estudiante {codigo} de la fila {numero} no está vinculado al grupo.")
        for corte, nota in notas.items():
            cursor.execute("SELECT id_calificacion FROM calificacion WHERE id_matricula = %s AND corte = %s",
                           (id_matricula, corte))
            existente = cursor.fetchone()
            if existente:
                cursor.execute("UPDATE calificacion SET nota = %s WHERE id_calificacion = %s",
                               (nota, existente["id_calificacion"]))
                resumen["actualizados"] += 1
            else:
                cursor.execute("INSERT INTO calificacion (id_matricula, corte, nota) VALUES (%s, %s, %s)",
                               (id_matricula, corte, nota))
                resumen["creados"] += 1
        resumen["notas"] += len(notas)


def importar_calificaciones(archivo, id_usuario, id_grupo):
    registros, omitidos, ignoradas = leer_calificaciones(archivo)
    conexion = conectar()
    cursor = None
    resumen = {"creados": 0, "actualizados": 0, "notas": 0, "omitidos": omitidos, "ignoradas": ignoradas}
    try:
        cursor = conexion.cursor(dictionary=True)
        obtener_grupo_docente(cursor, id_usuario, id_grupo, bloquear=True)
        guardar_calificaciones(cursor, id_grupo, registros, resumen)
        conexion.commit()
        return resumen
    except Exception:
        conexion.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        conexion.close()


# La cuenta se liga al docente con docente.id_usuario (no por correo, que puede cambiar).
GRUPOS_DOCENTE = """
    FROM grupo g
    JOIN docente d ON d.id_docente = g.id_docente
    JOIN usuario u ON u.id_usuario = d.id_usuario
    JOIN asignatura a ON a.id_asignatura = g.id_asignatura
    JOIN periodo p ON p.id_periodo = g.id_periodo
    WHERE u.id_usuario = %s AND u.rol = 'docente'
"""


def listar_grupos_docente(id_usuario):
    conexion = conectar()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("SELECT g.id_grupo, g.cod_grupo, g.nombre, "
                       "a.nombre AS asignatura, p.nombre AS periodo "
                       + GRUPOS_DOCENTE + " ORDER BY p.nombre DESC, g.cod_grupo", (id_usuario,))
        return cursor.fetchall()
    finally:
        if cursor is not None:
            cursor.close()
        conexion.close()


def obtener_grupo_docente(cursor, id_usuario, id_grupo, bloquear=False):
    cursor.execute("SELECT g.id_grupo, g.cod_grupo, g.nombre, "
                   "a.nombre AS asignatura, p.nombre AS periodo "
                   + GRUPOS_DOCENTE + " AND g.id_grupo = %s"
                   + (" FOR UPDATE" if bloquear else ""), (id_usuario, id_grupo))
    grupo = cursor.fetchone()
    if grupo is None:
        raise PermissionError("El grupo no está asignado a tu cuenta docente.")
    return grupo


def consultar_calificaciones(id_usuario, id_grupo):
    conexion = conectar()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True)
        grupo = obtener_grupo_docente(cursor, id_usuario, id_grupo)
        # Una fila por estudiante matriculado, con las notas por corte pasadas a columnas.
        cursor.execute("""SELECT e.cod_estudiante, e.nombre,
                                 MAX(CASE WHEN c.corte = 1 THEN c.nota END) AS corte_1,
                                 MAX(CASE WHEN c.corte = 2 THEN c.nota END) AS corte_2,
                                 MAX(CASE WHEN c.corte = 3 THEN c.nota END) AS corte_3
                          FROM matricula m
                          JOIN estudiante e ON e.id_estudiante = m.id_estudiante
                          LEFT JOIN calificacion c ON c.id_matricula = m.id_matricula
                          WHERE m.id_grupo = %s
                          GROUP BY m.id_matricula, e.cod_estudiante, e.nombre
                          ORDER BY e.nombre, e.cod_estudiante""", (id_grupo,))
        return grupo, cursor.fetchall()
    finally:
        if cursor is not None:
            cursor.close()
        conexion.close()
