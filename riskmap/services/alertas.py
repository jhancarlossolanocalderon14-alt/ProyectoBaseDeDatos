"""Motor de alertas: puntaje y nivel de riesgo por asignatura y global por estudiante.

Flujo: consultar_resumen (lista de diccionarios, una fila por matrícula) → evaluar_matricula
(puntaje, nivel y detalle de cada fila) → agrupar, acumular, ordenar y buscar.

Reglas (tabla regla_alerta, editable por el administrador). Cada regla vale desde su
valor_minimo hasta el mínimo de la siguiente regla del mismo indicador:
  * calificación: la regla del rango donde cae el promedio de los cortes ya calificados;
  * inasistencia: la regla del rango donde cae el % de inasistencia del reporte;
  * tendencia: aplica si hay dos o más cortes y cada nota es menor que la anterior.
El puntaje de la asignatura es la suma, con tope de 100. El nivel sale de nivel_riesgo (cada
nivel va desde su puntaje_minimo hasta el mínimo del siguiente).

Riesgo global del estudiante en el periodo:
  promedio de los puntajes de sus asignaturas + 15 por cada asignatura roja
  + 5 por cada amarilla, con tope de 100.

Nada de esto se guarda: se calcula en cada consulta con las reglas vigentes, y cada
resultado lleva su `detalle` para poder explicarlo.
"""

PUNTAJE_MAXIMO = 100
PUNTOS_POR_ROJA = 15
PUNTOS_POR_AMARILLA = 5
COLORES = ("verde", "amarillo", "rojo")
SIN_DATOS = "sin_datos"
# Columnas de v_resumen_matricula con la nota de cada corte, y su nombre en el reporte.
COLUMNAS_CORTE = (("corte_1", "P1"), ("corte_2", "P2"), ("corte_3", "Exa"))


# ---------- Consultas ----------
def cargar_reglas(cursor):
    """Devuelve (reglas, niveles): reglas = {indicador: [regla, ...]} ordenadas por valor_minimo y
    niveles ordenados de menor a mayor puntaje. `cursor` debe ser un cursor con dictionary=True."""
    cursor.execute("""SELECT indicador, descripcion, valor_minimo, puntos
                      FROM regla_alerta ORDER BY indicador, valor_minimo""")
    reglas = {}
    for regla in cursor.fetchall():
        reglas.setdefault(regla["indicador"], []).append(regla)
    cursor.execute("SELECT codigo AS color, nombre, puntaje_minimo FROM nivel_riesgo ORDER BY puntaje_minimo")
    return reglas, cursor.fetchall()


def consultar_resumen(cursor, id_periodo=None, id_programa=None, id_usuario_docente=None, id_grupo=None):
    """Lista de diccionarios de la vista v_resumen_matricula (una fila por matrícula),
    ordenada por nombre del estudiante. Los filtros que se dejan en None no se aplican;
    id_usuario_docente limita a los grupos del docente ligado a esa cuenta."""
    sql = "SELECT r.* FROM v_resumen_matricula r"
    condiciones, parametros = [], []
    if id_usuario_docente is not None:
        sql += " JOIN grupo g ON g.id_grupo = r.id_grupo JOIN docente d ON d.id_docente = g.id_docente"
        condiciones.append("d.id_usuario = %s")
        parametros.append(id_usuario_docente)
    for columna, valor in (("id_periodo", id_periodo), ("id_programa", id_programa), ("id_grupo", id_grupo)):
        if valor is not None:
            condiciones.append(f"r.{columna} = %s")
            parametros.append(valor)
    if condiciones:
        sql += " WHERE " + " AND ".join(condiciones)
    cursor.execute(sql + " ORDER BY r.estudiante, r.cod_estudiante, r.asignatura", tuple(parametros))
    return cursor.fetchall()


def listar_periodos(cursor):
    cursor.execute("SELECT id_periodo, nombre FROM periodo ORDER BY anio DESC, numero DESC")
    return cursor.fetchall()


def listar_programas(cursor, id_usuario_docente=None, id_programa=None):
    """Programas registrados; con id_usuario_docente, solo aquellos en los que el docente tiene
    grupos; con id_programa, solo ese (el del Director)."""
    if id_programa is not None:
        cursor.execute("SELECT id_programa, nombre FROM programa WHERE id_programa = %s", (id_programa,))
    elif id_usuario_docente is None:
        cursor.execute("SELECT id_programa, nombre FROM programa ORDER BY nombre")
    else:
        cursor.execute("""SELECT DISTINCT p.id_programa, p.nombre FROM programa p
                          JOIN asignatura a ON a.id_programa = p.id_programa
                          JOIN grupo g ON g.id_asignatura = a.id_asignatura
                          JOIN docente d ON d.id_docente = g.id_docente
                          WHERE d.id_usuario = %s ORDER BY p.nombre""", (id_usuario_docente,))
    return cursor.fetchall()


# ---------- Puntaje por asignatura ----------
def regla_para(reglas, valor):
    """La regla del rango donde cae el valor: la de mayor valor_minimo <= valor, o None.

    Cada regla vale hasta el mínimo de la siguiente, así que no hay huecos ni solapes.
    `reglas` va ordenada de menor a mayor valor_minimo (como la devuelve cargar_reglas)."""
    elegida = None
    for regla in reglas:
        if regla["valor_minimo"] <= valor:
            elegida = regla
    return elegida


def nivel_de(puntaje, niveles):
    """(nombre, color) del nivel al que pertenece el puntaje. `niveles` va de menor a mayor."""
    elegido = None
    for nivel in niveles:
        if puntaje >= nivel["puntaje_minimo"]:
            elegido = nivel
    if elegido is None:
        return "Sin clasificar", SIN_DATOS
    return elegido["nombre"], elegido["color"]


def notas_descendentes(notas):
    """True si hay dos o más notas y cada una es menor que la anterior."""
    return len(notas) >= 2 and all(anterior > siguiente for anterior, siguiente in zip(notas, notas[1:]))


def evaluar_matricula(fila, reglas, niveles):
    """Copia de la fila con puntaje, nivel, color, detalle y sin_datos.

    detalle = [{"indicador", "descripcion", "valor", "puntos"}, ...]: cada regla aplicada,
    también las de 0 puntos, para que el resultado se pueda explicar.
    """
    detalle = []
    promedio = fila.get("promedio_disponible")
    porcentaje = fila.get("porcentaje_inasistencia")
    notas = [fila[columna] for columna, _ in COLUMNAS_CORTE if fila.get(columna) is not None]

    if promedio is not None:
        regla = regla_para(reglas.get("calificacion", []), promedio)
        if regla:
            detalle.append({"indicador": "Calificación", "descripcion": regla["descripcion"],
                            "valor": f"promedio {promedio}", "puntos": int(regla["puntos"])})
    if porcentaje is not None:
        regla = regla_para(reglas.get("inasistencia", []), porcentaje)
        if regla:
            detalle.append({"indicador": "Inasistencia", "descripcion": regla["descripcion"],
                            "valor": f"{porcentaje} %", "puntos": int(regla["puntos"])})
    if notas_descendentes(notas) and reglas.get("tendencia"):
        regla = reglas["tendencia"][0]
        detalle.append({"indicador": "Tendencia", "descripcion": regla["descripcion"],
                        "valor": " → ".join(str(nota) for nota in notas), "puntos": int(regla["puntos"])})

    sin_datos = promedio is None and porcentaje is None
    puntaje = min(PUNTAJE_MAXIMO, sum(parte["puntos"] for parte in detalle))
    nombre, color = ("Sin datos", SIN_DATOS) if sin_datos else nivel_de(puntaje, niveles)
    return {**fila, "puntaje": puntaje, "nivel": nombre, "color": color,
            "detalle": detalle, "sin_datos": sin_datos}


def evaluar(filas, reglas, niveles):
    return [evaluar_matricula(fila, reglas, niveles) for fila in filas]


# ---------- Riesgo global por estudiante ----------
def _promedio(valores):
    valores = [float(valor) for valor in valores if valor is not None]
    return round(sum(valores) / len(valores), 2) if valores else None


def riesgo_global(matriculas, niveles):
    """Estado global de un estudiante a partir de sus matrículas ya evaluadas."""
    con_datos = [m for m in matriculas if not m["sin_datos"]]
    conteo = contar_niveles(matriculas)
    resultado = {"asignaturas": len(matriculas), "rojas": conteo["rojo"], "amarillas": conteo["amarillo"],
                 "verdes": conteo["verde"],
                 "promedio": _promedio(m.get("promedio_disponible") for m in matriculas),
                 "inasistencia": _promedio(m.get("porcentaje_inasistencia") for m in matriculas)}
    if not con_datos:
        return {**resultado, "puntaje": 0, "base": 0, "nivel": "Sin datos", "color": SIN_DATOS, "sin_datos": True}
    base = sum(m["puntaje"] for m in con_datos) / len(con_datos)
    puntaje = min(PUNTAJE_MAXIMO, round(base + PUNTOS_POR_ROJA * conteo["rojo"]
                                        + PUNTOS_POR_AMARILLA * conteo["amarillo"]))
    nombre, color = nivel_de(puntaje, niveles)
    return {**resultado, "puntaje": puntaje, "base": round(base, 1), "nivel": nombre, "color": color,
            "sin_datos": False}


def agrupar_por_estudiante(evaluadas):
    """Diccionario {codigo: {"cod_estudiante", "estudiante", "matriculas": [...]}}.

    El código del estudiante es la clave que homologa sus matrículas de todas las asignaturas."""
    por_codigo = {}
    for matricula in evaluadas:
        codigo = matricula["cod_estudiante"]
        if codigo not in por_codigo:
            por_codigo[codigo] = {"cod_estudiante": codigo, "estudiante": matricula["estudiante"], "matriculas": []}
        por_codigo[codigo]["matriculas"].append(matricula)
    return por_codigo


def resumen_estudiantes(evaluadas, niveles):
    """Lista con un diccionario por estudiante: sus matrículas y su riesgo global."""
    return [{**estudiante, **riesgo_global(estudiante["matriculas"], niveles)}
            for estudiante in agrupar_por_estudiante(evaluadas).values()]


# ---------- Acumuladores ----------
def contar_niveles(elementos):
    """Cuántos elementos hay en cada nivel: {"verde", "amarillo", "rojo", "sin_datos", "total"}."""
    conteo = {color: 0 for color in COLORES}
    conteo[SIN_DATOS] = 0
    for elemento in elementos:
        conteo[elemento["color"] if elemento["color"] in conteo else SIN_DATOS] += 1
    conteo["total"] = len(elementos)
    return conteo


def indicadores_por(evaluadas, clave, campos):
    """Recorre las matrículas acumulando por `clave`. Devuelve una lista de diccionarios con
    los `campos` de la primera fila de cada grupo, el conteo por nivel, el promedio de notas
    y la inasistencia promedio, ordenada por la clave."""
    grupos = {}
    for matricula in evaluadas:
        valor = matricula[clave]
        if valor not in grupos:
            grupos[valor] = {**{campo: matricula[campo] for campo in campos}, "matriculas": []}
        grupos[valor]["matriculas"].append(matricula)
    resultado = []
    for valor in sorted(grupos):
        grupo = grupos[valor]
        matriculas = grupo.pop("matriculas")
        resultado.append({**grupo, **contar_niveles(matriculas),
                          "promedio": _promedio(m.get("promedio_disponible") for m in matriculas),
                          "inasistencia": _promedio(m.get("porcentaje_inasistencia") for m in matriculas),
                          "asignaturas": len({m["id_asignatura"] for m in matriculas})})
    return resultado


def indicadores_por_semestre(evaluadas):
    return indicadores_por(evaluadas, "semestre", ("semestre",))


def indicadores_por_asignatura(evaluadas):
    return indicadores_por(evaluadas, "id_asignatura", ("id_asignatura", "cod_asignatura", "asignatura", "semestre"))


def indicadores_por_grupo(evaluadas):
    return indicadores_por(evaluadas, "id_grupo", ("id_grupo",))


# ---------- Ordenamiento y búsqueda ----------
def ordenar(elementos, clave):
    """Ordenamiento por mezcla (merge sort), de menor a mayor según clave(elemento).

    Es estable: los elementos con la misma clave conservan su orden original. O(n log n).
    La clave de cada elemento se calcula una sola vez (no en cada comparación)."""
    con_clave = [(clave(elemento), elemento) for elemento in elementos]
    return [elemento for _, elemento in _ordenar_por_mezcla(con_clave)]


def _ordenar_por_mezcla(pares):
    """Merge sort de pares (clave, elemento); compara solo la clave."""
    if len(pares) <= 1:
        return list(pares)
    mitad = len(pares) // 2
    izquierda, derecha = _ordenar_por_mezcla(pares[:mitad]), _ordenar_por_mezcla(pares[mitad:])
    mezcla, i, j = [], 0, 0
    while i < len(izquierda) and j < len(derecha):
        if derecha[j][0] < izquierda[i][0]:
            mezcla.append(derecha[j])
            j += 1
        else:
            mezcla.append(izquierda[i])
            i += 1
    mezcla.extend(izquierda[i:])
    mezcla.extend(derecha[j:])
    return mezcla


def ordenar_por_prioridad(elementos):
    """De mayor a menor puntaje; los que no tienen datos van al final."""
    return ordenar(elementos, lambda e: (1, 0) if e["sin_datos"] else (0, -e["puntaje"]))


def ordenar_por_codigo(elementos):
    return ordenar(elementos, lambda e: e["cod_estudiante"])


def buscar_por_codigo(ordenados, codigo):
    """Búsqueda binaria del estudiante en una lista ordenada por cod_estudiante. O(log n).
    Devuelve el elemento o None."""
    inicio, fin = 0, len(ordenados) - 1
    while inicio <= fin:
        medio = (inicio + fin) // 2
        actual = ordenados[medio]["cod_estudiante"]
        if actual == codigo:
            return ordenados[medio]
        if actual < codigo:
            inicio = medio + 1
        else:
            fin = medio - 1
    return None
