"""Carga de inasistencias por semana (desde el PDF del portal o desde el Excel por semanas).

El reporte del portal trae todas las clases del semestre agrupadas por semana, el TOTAL
de faltas y el % de inasistencia. Se guarda una fila por semana en `inasistencia`
(matrícula, semana, cantidad) y el % en `matricula.porcentaje_inasistencia`.
Volver a importar un reporte más reciente reemplaza las semanas: no importa el orden
de carga ni hay que indicar el corte.
"""

import re
from typing import NamedTuple

import openpyxl

from ..database import transaccion
from ..texto import limpiar, normalizar
from .grupos import bloquear_grupo
from .matriculas import matriculas_por_codigo


class RegistroInasistencia(NamedTuple):
    """Faltas de un estudiante listas para guardar."""
    fila: int          # número de fila (o de estudiante en el PDF), para los mensajes
    codigo: str
    semanas: dict      # {número de semana: faltas}
    total: int         # TOTAL del reporte (o la suma de las semanas si no viene)
    porcentaje: float  # % de inasistencia de 0 a 100, o None si el reporte no lo trae


def _entero(valor, descripcion):
    """'' -> None; 3 / '3' / 3.0 -> 3; cualquier otra cosa -> ValueError."""
    texto = limpiar(valor).replace(",", ".")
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
    texto = limpiar(valor)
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
    """Arma el RegistroInasistencia de un estudiante y valida las semanas contra el TOTAL."""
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
    return RegistroInasistencia(numero, codigo, semanas, total, _porcentaje(porcentaje, f"% en {donde}"))


def leer_inasistencias(archivo):
    """Lee el Excel por semanas (scripts/pdf_inasistencia.py). Devuelve (registros, avisos),
    con registros = [RegistroInasistencia, ...]."""
    libro = openpyxl.load_workbook(archivo, data_only=True)
    hoja = libro["Datos"] if "Datos" in libro.sheetnames else libro.worksheets[0]
    filas = [list(fila) for fila in hoja.iter_rows(values_only=True)]

    # Fila de encabezados: la que tiene CODIGO y NOMBRE (en el Excel generado es la 2).
    i_enc = next((i for i, fila in enumerate(filas[:10])
                  if {"codigo", "nombre"} <= {normalizar(v) for v in fila}), None)
    if i_enc is None:
        raise ValueError("No encontré los encabezados CODIGO y NOMBRE. "
                         "Usa el Excel generado por scripts/pdf_inasistencia.py.")
    encabezados = [normalizar(v) for v in filas[i_enc]]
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
        codigo = limpiar(fila[i_cod])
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
        registros.append(_registro(numero, limpiar(estudiante["codigo"]), clases, estudiante["total"],
                                   estudiante.get("pct"), f"el estudiante {numero} del PDF",
                                   vistos, avisos, "PDF"))
    if not registros:
        raise ValueError("El reporte no contiene estudiantes (códigos numéricos).")
    return registros, avisos


def guardar_inasistencias(cursor, id_grupo, registros, resumen):
    """Guarda las faltas por semana con el cursor de una transacción abierta (sin commit).

    Cada semana del reporte se escribe o se reemplaza, y el % se guarda en la matrícula.
    Suma en `resumen` los contadores estudiantes, semanas y omitidos. Devuelve
    (guardados, avisos): {codigo: semanas guardadas} y los estudiantes que se omitieron.
    El llamador bloquea el grupo.
    """
    guardados, avisos = {}, []
    if not registros:
        return guardados, avisos
    # Dos lecturas para todo el grupo y escrituras en lote, en vez de 2 consultas por semana.
    matriculas = matriculas_por_codigo(cursor, id_grupo)
    cursor.execute("""SELECT i.id_inasistencia, i.id_matricula, i.semana FROM inasistencia i
                      JOIN matricula m ON m.id_matricula = i.id_matricula
                      WHERE m.id_grupo = %s""", (id_grupo,))
    existentes = {(fila["id_matricula"], fila["semana"]): fila["id_inasistencia"] for fila in cursor.fetchall()}

    nuevas, reemplazos, porcentajes = [], [], []
    for registro in registros:
        id_matricula = matriculas.get(registro.codigo.casefold())
        if id_matricula is None:
            avisos.append(f"{registro.codigo} (fila {registro.fila}): no está vinculado al grupo; se omitió.")
            resumen["omitidos"] += 1
            continue
        for semana, cantidad in registro.semanas.items():
            id_inasistencia = existentes.get((id_matricula, semana))
            if id_inasistencia:
                reemplazos.append((cantidad, id_inasistencia))
            else:
                nuevas.append((id_matricula, semana, cantidad))
        if registro.porcentaje is not None:
            porcentajes.append((registro.porcentaje, id_matricula))
        resumen["estudiantes"] += 1
        resumen["semanas"] += len(registro.semanas)
        guardados[registro.codigo] = len(registro.semanas)
    if reemplazos:
        cursor.executemany("UPDATE inasistencia SET cantidad = %s WHERE id_inasistencia = %s", reemplazos)
    if nuevas:
        cursor.executemany("INSERT INTO inasistencia (id_matricula, semana, cantidad) VALUES (%s, %s, %s)", nuevas)
    if porcentajes:
        cursor.executemany("UPDATE matricula SET porcentaje_inasistencia = %s WHERE id_matricula = %s",
                           porcentajes)
    return guardados, avisos


def importar_inasistencias(archivo, id_grupo):
    """Guarda las inasistencias del Excel por semanas para el grupo, en una sola transacción.

    Devuelve un resumen con estudiantes, semanas, omitidos y avisos.
    """
    registros, avisos = leer_inasistencias(archivo)
    resumen = {"estudiantes": 0, "semanas": 0, "omitidos": 0}
    with transaccion() as cursor:
        bloquear_grupo(cursor, id_grupo)
        _, avisos_guardado = guardar_inasistencias(cursor, id_grupo, registros, resumen)
    return {**resumen, "avisos": avisos + avisos_guardado}
