"""Carga de inasistencias por corte desde el Excel que genera scripts/pdf_inasistencia.py.

El Excel trae el acumulado del semestre (columna TOTAL). Al cargar el corte N se
guarda TOTAL menos lo ya registrado en los cortes anteriores, de modo que cada
columna corte_1/2/3 de la tabla `inasistencia` tiene solo las faltas de ese corte.
"""

import re
import unicodedata

import openpyxl

from ..database import conectar

COLUMNAS_CORTE = {1: "corte_1", 2: "corte_2", 3: "corte_3"}


def _texto(valor):
    return "" if valor is None else re.sub(r"\s+", " ", str(valor)).strip()


def _normalizar(valor):
    texto = unicodedata.normalize("NFD", _texto(valor))
    return "".join(c for c in texto if unicodedata.category(c) != "Mn").casefold()


def _entero(valor, descripcion):
    """'' -> None; 3 / '3' / 3.0 -> 3; cualquier otra cosa -> ValueError."""
    texto = _texto(valor).replace(",", ".")
    if texto == "":
        return None
    try:
        numero = float(texto)
    except ValueError:
        raise ValueError(f"{descripcion}: '{texto}' no es un número.") from None
    if not numero.is_integer() or numero < 0:
        raise ValueError(f"{descripcion}: '{texto}' debe ser un entero mayor o igual a 0.")
    return int(numero)


def leer_inasistencias(archivo):
    """Lee el Excel de inasistencia. Devuelve ([(fila, codigo, total), ...], avisos)."""
    libro = openpyxl.load_workbook(archivo, data_only=True)
    hoja = libro["Datos"] if "Datos" in libro.sheetnames else libro.worksheets[0]
    filas = [list(fila) for fila in hoja.iter_rows(values_only=True)]

    # Fila de encabezados: la que tiene CODIGO y NOMBRE (en el Excel generado es la 2).
    i_enc = next((i for i, fila in enumerate(filas[:10])
                  if {"codigo", "nombre"} <= {_normalizar(v) for v in fila}), None)
    if i_enc is None:
        raise ValueError("No encontré los encabezados CODIGO y NOMBRE. "
                         "Usa el Excel generado por scripts/pdf_inasistencia.py.")
    encabezados = [_normalizar(v) for v in filas[i_enc]]
    i_cod = encabezados.index("codigo")
    i_total = encabezados.index("total") if "total" in encabezados else None
    # Columnas de clases: desde la primera "SEMANA N" hasta antes de TOTAL.
    i_sem = next((i for i, v in enumerate(encabezados) if re.fullmatch(r"semana \d+", v)), None)
    clases = list(range(i_sem, i_total if i_total is not None else len(encabezados))) if i_sem is not None else []
    if i_total is None and not clases:
        raise ValueError("No encontré la columna TOTAL ni las columnas de semanas.")

    registros, avisos, vistos = [], [], set()
    for numero, fila in enumerate(filas[i_enc + 1:], start=i_enc + 2):
        fila = fila + [None] * (len(encabezados) - len(fila))
        codigo = _texto(fila[i_cod])
        codigo = codigo[:-2] if codigo.endswith(".0") else codigo
        if not re.fullmatch(r"\d{5,}", codigo):
            continue  # fila de días, de horario o vacía
        if codigo in vistos:
            raise ValueError(f"El código {codigo} está repetido (fila {numero}).")
        vistos.add(codigo)
        suma = sum(_entero(fila[c], f"Fila {numero}") or 0 for c in clases)
        total = _entero(fila[i_total], f"TOTAL en la fila {numero}") if i_total is not None else None
        if total is None:
            total = suma
        elif clases and total != suma:
            avisos.append(f"{codigo}: el TOTAL del Excel ({total}) no coincide con la suma de las "
                          f"clases ({suma}); se usa el TOTAL.")
        registros.append((numero, codigo, total))

    if not registros:
        raise ValueError("El archivo no contiene estudiantes (códigos numéricos).")
    return registros, avisos


def importar_inasistencias(archivo, id_grupo, corte):
    """Guarda las inasistencias del corte (1, 2 o 3) para el grupo, en una sola transacción.

    Devuelve un resumen con creados, actualizados, omitidos y avisos.
    """
    if corte not in COLUMNAS_CORTE:
        raise ValueError("El corte debe ser 1, 2 o 3.")
    columna = COLUMNAS_CORTE[corte]
    anteriores = [COLUMNAS_CORTE[c] for c in range(1, corte)]
    registros, avisos = leer_inasistencias(archivo)
    resumen = {"creados": 0, "actualizados": 0, "omitidos": 0, "avisos": avisos}

    conexion = conectar()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True)
        # Serializa las cargas al mismo grupo.
        cursor.execute("SELECT id_grupo FROM grupo WHERE id_grupo = %s FOR UPDATE", (id_grupo,))
        if cursor.fetchone() is None:
            raise ValueError("El grupo seleccionado no existe.")

        for numero, codigo, total in registros:
            cursor.execute("""SELECT e.id_estudiante FROM estudiante e
                              WHERE e.cod_estudiante = %s AND EXISTS (
                                  SELECT 1 FROM grupo_estudiante ge
                                  WHERE ge.id_estudiante = e.id_estudiante AND ge.id_grupo = %s)""",
                           (codigo, id_grupo))
            estudiante = cursor.fetchone()
            if estudiante is None:
                avisos.append(f"{codigo} (fila {numero}): no está vinculado al grupo; se omitió.")
                resumen["omitidos"] += 1
                continue

            cursor.execute("SELECT id_inasistencia, corte_1, corte_2, corte_3 FROM inasistencia "
                           "WHERE id_estudiante = %s AND id_grupo = %s",
                           (estudiante["id_estudiante"], id_grupo))
            existentes = cursor.fetchall()
            if len(existentes) > 1:
                raise ValueError(f"El estudiante {codigo} tiene registros de inasistencia duplicados; "
                                 "revísalos antes de cargar.")
            actual = existentes[0] if existentes else None

            faltan = [c for c in anteriores if actual is None or actual[c] is None]
            if faltan:
                avisos.append(f"{codigo}: falta cargar {', '.join(faltan)} antes del corte {corte}; se omitió.")
                resumen["omitidos"] += 1
                continue
            previas = sum(int(actual[c]) for c in anteriores)
            faltas = total - previas
            if faltas < 0:
                avisos.append(f"{codigo}: el TOTAL ({total}) es menor que lo ya registrado en cortes "
                              f"anteriores ({previas}); se omitió.")
                resumen["omitidos"] += 1
                continue

            if actual:
                cursor.execute(f"UPDATE inasistencia SET {columna} = %s WHERE id_inasistencia = %s",
                               (faltas, actual["id_inasistencia"]))
                resumen["actualizados"] += 1
            else:
                cursor.execute(f"INSERT INTO inasistencia (id_estudiante, id_grupo, {columna}) "
                               "VALUES (%s, %s, %s)", (estudiante["id_estudiante"], id_grupo, faltas))
                resumen["creados"] += 1
        conexion.commit()
        return resumen
    except Exception:
        conexion.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        conexion.close()


def listar_grupos():
    """Grupos con su asignatura y periodo, para elegir dónde cargar."""
    conexion = conectar()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("""SELECT g.id_grupo, g.cod_grupo, g.nombre, a.nombre AS asignatura, p.nombre AS periodo
                          FROM grupo g
                          JOIN asignatura a ON a.id_asignatura = g.id_asignatura
                          JOIN periodo p ON p.id_periodo = g.id_periodo
                          ORDER BY p.nombre DESC, g.cod_grupo""")
        grupos = cursor.fetchall()
        cursor.close()
        return grupos
    finally:
        conexion.close()
