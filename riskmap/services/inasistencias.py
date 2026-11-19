"""Carga de inasistencias por semana (desde el PDF del portal o desde el Excel por semanas).

El reporte del portal trae todas las clases del semestre agrupadas por semana, el TOTAL
de faltas y el % de inasistencia. Se guarda una fila por semana en `inasistencia`
(matrícula, semana, cantidad) y el % en `matricula.porcentaje_inasistencia`.
Volver a importar un reporte más reciente reemplaza las semanas: no importa el orden
de carga ni hay que indicar el corte.
"""

import re
import unicodedata

import openpyxl

from ..database import conectar
from .matriculas import buscar_matricula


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


def _porcentaje(valor, descripcion):
    """% de inasistencia del reporte → número de 0 a 100 con dos decimales (None si falta).

    El PDF y el Excel generado lo traen como fracción (0.06 = 6 %); un texto como
    '6 %' o '6,5%' también se acepta.
    """
    texto = _texto(valor)
    if texto == "":
        return None
    try:
        if isinstance(valor, (int, float)):
            numero = float(valor) * 100
        elif "%" in texto:
            numero = float(texto.replace("%", "").replace(",", ".").strip())
        else:
            numero = float(texto.replace(",", ".")) * 100
    except ValueError:
        raise ValueError(f"{descripcion}: '{texto}' no es un porcentaje.") from None
    if not 0 <= numero <= 100:
        raise ValueError(f"{descripcion}: el porcentaje '{texto}' debe estar entre 0 y 100.")
    return round(numero, 2)


def _registro(numero, codigo, clases_por_semana, total, porcentaje, donde, vistos, avisos, origen):
    """Arma (fila, codigo, {semana: faltas}, total, porcentaje) y valida contra el TOTAL."""
    if codigo in vistos:
        raise ValueError(f"El código {codigo} está repetido ({donde}).")
    vistos.add(codigo)
    semanas = {semana: sum(_entero(v, f"Clase de la semana {semana} en {donde}") or 0 for v in valores)
               for semana, valores in clases_por_semana}
    suma = sum(semanas.values())
    total = _entero(total, f"TOTAL en {donde}")
    if total is None:
        total = suma
    elif semanas and total != suma:
        avisos.append(f"{codigo}: el TOTAL del {origen} ({total}) no coincide con la suma de las "
                      f"semanas ({suma}); se guardan las semanas.")
    return (numero, codigo, semanas, total, _porcentaje(porcentaje, f"% en {donde}"))


def leer_inasistencias(archivo):
    """Lee el Excel por semanas (scripts/pdf_inasistencia.py). Devuelve (registros, avisos),
    con registros = [(fila, codigo, {semana: faltas}, total, porcentaje), ...]."""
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
    i_pct = next((i for i, v in enumerate(encabezados) if v in ("%", "porcentaje")), None)

    # Cada columna de clase pertenece a la última "SEMANA N" que aparece a su izquierda
    # (el encabezado está combinado sobre las clases de esa semana).
    fin = min(i for i in (i_total, i_pct, len(encabezados)) if i is not None)
    columnas_semana, semana = {}, None
    for i in range(fin):
        marca = re.fullmatch(r"semana (\d+)", encabezados[i])
        if marca:
            semana = int(marca.group(1))
        if semana is not None:
            columnas_semana.setdefault(semana, []).append(i)
    if i_total is None and not columnas_semana:
        raise ValueError("No encontré la columna TOTAL ni las columnas de semanas.")

    registros, avisos, vistos = [], [], set()
    for numero, fila in enumerate(filas[i_enc + 1:], start=i_enc + 2):
        fila = fila + [None] * (len(encabezados) - len(fila))
        codigo = _texto(fila[i_cod])
        codigo = codigo[:-2] if codigo.endswith(".0") else codigo
        if not re.fullmatch(r"\d{5,}", codigo):
            continue  # fila de días, de horario o vacía
        registros.append(_registro(
            numero, codigo,
            [(s, [fila[c] for c in columnas]) for s, columnas in sorted(columnas_semana.items())],
            fila[i_total] if i_total is not None else None,
            fila[i_pct] if i_pct is not None else None,
            f"la fila {numero}", vistos, avisos, "Excel"))

    if not registros:
        raise ValueError("El archivo no contiene estudiantes (códigos numéricos).")
    return registros, avisos


def registros_desde_pdf(estudiantes, semanas):
    """Lo mismo que leer_inasistencias, con lo que extrae riskmap/extraccion/pdf_inasistencia.py:
    estudiantes (dicts con codigo, valores, total y pct) y semanas (posiciones de las clases)."""
    registros, avisos, vistos = [], [], set()
    for numero, estudiante in enumerate(estudiantes, start=1):
        valores = estudiante["valores"]
        clases = [(n, [valores[p] for p in posiciones if p < len(valores)])
                  for n, posiciones in enumerate(semanas, start=1)]
        registros.append(_registro(numero, _texto(estudiante["codigo"]), clases, estudiante["total"],
                                   estudiante.get("pct"), f"el estudiante {numero} del PDF",
                                   vistos, avisos, "PDF"))
    if not registros:
        raise ValueError("El reporte no contiene estudiantes (códigos numéricos).")
    return registros, avisos


def guardar_inasistencias(cursor, id_grupo, registros, resumen):
    """Guarda las faltas por semana con el cursor de una transacción abierta (sin commit).

    Cada semana del reporte se escribe o se reemplaza, y el % se guarda en la matrícula.
    Actualiza en `resumen` los contadores estudiantes, semanas y omitidos, agrega avisos y
    deja en resumen["guardados"] {codigo: semanas guardadas}. El llamador bloquea el grupo.
    """
    avisos = resumen["avisos"]
    guardados = resumen.setdefault("guardados", {})
    for numero, codigo, semanas, _total, porcentaje in registros:
        id_matricula = buscar_matricula(cursor, codigo, id_grupo)
        if id_matricula is None:
            avisos.append(f"{codigo} (fila {numero}): no está vinculado al grupo; se omitió.")
            resumen["omitidos"] += 1
            continue
        for semana, cantidad in semanas.items():
            cursor.execute("SELECT id_inasistencia FROM inasistencia WHERE id_matricula = %s AND semana = %s",
                           (id_matricula, semana))
            existente = cursor.fetchone()
            if existente:
                cursor.execute("UPDATE inasistencia SET cantidad = %s WHERE id_inasistencia = %s",
                               (cantidad, existente["id_inasistencia"]))
            else:
                cursor.execute("INSERT INTO inasistencia (id_matricula, semana, cantidad) VALUES (%s, %s, %s)",
                               (id_matricula, semana, cantidad))
        if porcentaje is not None:
            cursor.execute("UPDATE matricula SET porcentaje_inasistencia = %s WHERE id_matricula = %s",
                           (porcentaje, id_matricula))
        resumen["estudiantes"] += 1
        resumen["semanas"] += len(semanas)
        guardados[codigo] = len(semanas)


def importar_inasistencias(archivo, id_grupo):
    """Guarda las inasistencias del Excel por semanas para el grupo, en una sola transacción.

    Devuelve un resumen con estudiantes, semanas, omitidos y avisos.
    """
    registros, avisos = leer_inasistencias(archivo)
    resumen = {"estudiantes": 0, "semanas": 0, "omitidos": 0, "avisos": avisos}

    conexion = conectar()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True)
        # Serializa las cargas al mismo grupo.
        cursor.execute("SELECT id_grupo FROM grupo WHERE id_grupo = %s FOR UPDATE", (id_grupo,))
        if cursor.fetchone() is None:
            raise ValueError("El grupo seleccionado no existe.")
        guardar_inasistencias(cursor, id_grupo, registros, resumen)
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
