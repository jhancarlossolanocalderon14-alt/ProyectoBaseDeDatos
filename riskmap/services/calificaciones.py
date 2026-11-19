"""Consulta e importación de calificaciones de los grupos asignados al docente."""

from decimal import Decimal, InvalidOperation
from typing import NamedTuple

import pandas as pd

from ..constants import NOTA_MAXIMA, NOTA_MINIMA
from ..database import consulta, transaccion
from .grupos import bloquear_grupo, obtener_grupo_docente
from .matriculas import matriculas_por_codigo

# Columna del reporte → id_corte (tabla corte, donde está también su peso en la nota final).
CORTES = {"P1": 1, "P2": 2, "Exa": 3}
MINIMA, MAXIMA = Decimal(NOTA_MINIMA), Decimal(NOTA_MAXIMA)
FILAS_DE_TITULO = 3  # el encabezado puede estar en la fila 1, 2 o 3


class RegistroNotas(NamedTuple):
    """Notas de un estudiante listas para guardar."""
    fila: int    # número de fila en el archivo, para los mensajes de error
    codigo: str
    notas: dict  # {número de corte: Decimal}


def leer_calificaciones(archivo):
    """Lee el Excel de calificaciones. Devuelve (registros, omitidos, ignoradas)."""
    datos = pd.read_excel(archivo, header=None, dtype=str, keep_default_na=False)
    return interpretar_calificaciones([list(fila) for fila in datos.itertuples(index=False, name=None)])


def _buscar_encabezado(tabla):
    """(índice, nombres de columna) de la fila con Código y al menos un corte; ValueError si no está."""
    for indice, fila in enumerate(tabla[:FILAS_DE_TITULO]):
        nombres = [valor.strip() for valor in fila]
        if "Código" in nombres and any(corte in nombres for corte in CORTES):
            return indice, nombres
    raise ValueError("El Excel debe incluir Código y al menos una columna P1, P2 o Exa "
                     "en la fila 1, 2 o 3.")


def _leer_nota(texto, corte, numero):
    """Nota de una celda como Decimal entre la mínima y la máxima, con hasta dos decimales."""
    try:
        nota = Decimal(texto.replace(",", "."))
    except InvalidOperation:
        raise ValueError(f"Nota inválida en la fila {numero}, columna {corte}.") from None
    if not nota.is_finite() or not MINIMA <= nota <= MAXIMA:
        raise ValueError(f"La nota de {corte} en la fila {numero} debe estar entre "
                         f"{NOTA_MINIMA} y {NOTA_MAXIMA},0.")
    if nota != nota.quantize(Decimal("0.01")):
        raise ValueError(f"La nota de {corte} en la fila {numero} debe tener como máximo dos decimales.")
    return nota


def interpretar_calificaciones(filas, permitir_vacio=False):
    """Valida una tabla de calificaciones dada como lista de filas de texto.

    La usan el Excel del docente y el PDF importado desde la web. Devuelve
    (registros, omitidos, ignoradas), con registros = [RegistroNotas(fila, codigo, {corte: Decimal})].
    Con permitir_vacio=True, un reporte sin ninguna nota devuelve registros vacíos en vez de error.
    """
    tabla = [["" if valor is None else str(valor) for valor in fila] for fila in filas]
    encabezado, nombres = _buscar_encabezado(tabla)
    relevantes = ["Código"] + [corte for corte in CORTES if corte in nombres]
    if any(nombres.count(columna) != 1 for columna in relevantes):
        raise ValueError("Los encabezados Código, P1, P2 y Exa no deben repetirse.")
    posiciones = {columna: nombres.index(columna) for columna in relevantes}

    # 1) Valida cada nota y guarda todas las filas, con o sin notas.
    filas = []
    for numero, fila in enumerate(tabla[encabezado + 1:], start=encabezado + 2):
        fila = fila + [""] * (len(nombres) - len(fila))
        notas = {corte: _leer_nota(fila[posiciones[corte]].strip(), corte, numero)
                 for corte in relevantes[1:] if fila[posiciones[corte]].strip()}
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
        registros.append(RegistroNotas(numero, codigo, notas))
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
    if not registros:
        return
    # Dos lecturas para todo el grupo y escrituras en lote, en vez de 2 o 3 consultas por nota.
    matriculas = matriculas_por_codigo(cursor, id_grupo)
    cursor.execute("""SELECT c.id_calificacion, c.id_matricula, c.id_corte FROM calificacion c
                      JOIN matricula m ON m.id_matricula = c.id_matricula
                      WHERE m.id_grupo = %s""", (id_grupo,))
    existentes = {(fila["id_matricula"], fila["id_corte"]): fila["id_calificacion"] for fila in cursor.fetchall()}

    nuevas, reemplazos = [], []
    for registro in registros:
        id_matricula = matriculas.get(registro.codigo.casefold())
        if id_matricula is None:
            raise ValueError(f"El estudiante {registro.codigo} de la fila {registro.fila} no está vinculado al grupo.")
        for corte, nota in registro.notas.items():
            id_calificacion = existentes.get((id_matricula, corte))
            if id_calificacion:
                reemplazos.append((nota, id_calificacion))
            else:
                nuevas.append((id_matricula, corte, nota))
        resumen["notas"] += len(registro.notas)
    if reemplazos:
        cursor.executemany("UPDATE calificacion SET nota = %s WHERE id_calificacion = %s", reemplazos)
    if nuevas:
        cursor.executemany("INSERT INTO calificacion (id_matricula, id_corte, nota) VALUES (%s, %s, %s)", nuevas)
    resumen["creados"] += len(nuevas)
    resumen["actualizados"] += len(reemplazos)


def importar_calificaciones(archivo, id_usuario, id_grupo):
    """Guarda las notas del Excel en un grupo del docente, todo o nada. Devuelve el resumen."""
    registros, omitidos, ignoradas = leer_calificaciones(archivo)
    resumen = {"creados": 0, "actualizados": 0, "notas": 0, "omitidos": omitidos, "ignoradas": ignoradas}
    with transaccion() as cursor:
        bloquear_grupo(cursor, id_grupo)
        obtener_grupo_docente(cursor, id_usuario, id_grupo)  # tras el bloqueo: asignación vigente
        guardar_calificaciones(cursor, id_grupo, registros, resumen)
    return resumen


def consultar_calificaciones(id_usuario, id_grupo):
    """(grupo, estudiantes con sus notas por corte) de un grupo del docente."""
    with consulta() as cursor:
        grupo = obtener_grupo_docente(cursor, id_usuario, id_grupo)
        # Una fila por estudiante matriculado, con las notas por corte pasadas a columnas.
        cursor.execute("""SELECT e.cod_estudiante, e.nombre,
                                 MAX(CASE WHEN c.id_corte = 1 THEN c.nota END) AS corte_1,
                                 MAX(CASE WHEN c.id_corte = 2 THEN c.nota END) AS corte_2,
                                 MAX(CASE WHEN c.id_corte = 3 THEN c.nota END) AS corte_3
                          FROM matricula m
                          JOIN estudiante e ON e.id_estudiante = m.id_estudiante
                          LEFT JOIN calificacion c ON c.id_matricula = m.id_matricula
                          WHERE m.id_grupo = %s
                          GROUP BY m.id_matricula, e.cod_estudiante, e.nombre
                          ORDER BY e.nombre, e.cod_estudiante""", (id_grupo,))
        return grupo, cursor.fetchall()
