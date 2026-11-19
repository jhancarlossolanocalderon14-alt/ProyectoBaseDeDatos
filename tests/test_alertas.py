"""Motor de alertas: reglas, riesgo global, acumuladores, ordenamiento y búsqueda (sin MySQL)."""

from decimal import Decimal
import unittest

from riskmap.services import alertas

D = Decimal

# Las mismas reglas y niveles que crea database/uni_alert.sql.
REGLAS = {
    "calificacion": [
        {"descripcion": "Nota menor que 3,0", "valor_minimo": D("0"), "valor_maximo": D("3"), "puntos": 40},
        {"descripcion": "Nota entre 3,0 y 3,49", "valor_minimo": D("3"), "valor_maximo": D("3.5"), "puntos": 20},
        {"descripcion": "Nota entre 3,5 y 3,99", "valor_minimo": D("3.5"), "valor_maximo": D("4"), "puntos": 10},
        {"descripcion": "Nota de 4,0 o más", "valor_minimo": D("4"), "valor_maximo": None, "puntos": 0},
    ],
    "inasistencia": [
        {"descripcion": "Inasistencia baja", "valor_minimo": D("0"), "valor_maximo": D("10"), "puntos": 0},
        {"descripcion": "Inasistencia media", "valor_minimo": D("10"), "valor_maximo": D("20"), "puntos": 15},
        {"descripcion": "Inasistencia alta", "valor_minimo": D("20"), "valor_maximo": None, "puntos": 30},
    ],
    "tendencia": [{"descripcion": "Notas descendentes", "valor_minimo": D("0"), "valor_maximo": None, "puntos": 20}],
}
NIVELES = [
    {"nombre": "Bajo / Normal", "color": "verde", "puntaje_minimo": 0, "puntaje_maximo": 29},
    {"nombre": "Requiere atención", "color": "amarillo", "puntaje_minimo": 30, "puntaje_maximo": 59},
    {"nombre": "Atención prioritaria", "color": "rojo", "puntaje_minimo": 60, "puntaje_maximo": 100},
]


def fila(codigo="1", notas=(), inasistencia=None, asignatura=1, semestre=1, grupo=1, nombre=None):
    """Fila como las de v_resumen_matricula. notas = (P1, P2, Exa), con None en los cortes sin calificar."""
    notas = [None if n is None else D(str(n)) for n in notas] + [None] * (3 - len(notas))
    calificadas = [n for n in notas if n is not None]
    return {"cod_estudiante": codigo, "estudiante": nombre or f"Estudiante {codigo}",
            "id_asignatura": asignatura, "cod_asignatura": f"A{asignatura}", "asignatura": f"Asignatura {asignatura}",
            "semestre": semestre, "id_grupo": grupo, "cod_grupo": f"G{grupo}",
            "corte_1": notas[0], "corte_2": notas[1], "corte_3": notas[2],
            "promedio_disponible": (sum(calificadas) / len(calificadas)).quantize(D("0.01")) if calificadas else None,
            "porcentaje_inasistencia": None if inasistencia is None else D(str(inasistencia)),
            "total_faltas": 0, "semanas_registradas": 0}


def evaluar(**datos):
    return alertas.evaluar_matricula(fila(**datos), REGLAS, NIVELES)


class PuntajeTests(unittest.TestCase):
    def test_grade_ranges_use_the_average_of_graded_cuts(self):
        casos = [((4.0,), 0), ((4.5, 5.0), 0), ((3.99,), 10), ((3.5,), 10), ((3.49,), 20), ((3.0,), 20),
                 ((2.99,), 40), ((0,), 40), ((5.0,), 0)]
        for notas, puntos in casos:
            with self.subTest(notas=notas):
                self.assertEqual(evaluar(notas=notas)["puntaje"], puntos)

    def test_attendance_ranges(self):
        for porcentaje, puntos in [(0, 0), (9.99, 0), (10, 15), (19.99, 15), (20, 30), (100, 30)]:
            with self.subTest(porcentaje=porcentaje):
                self.assertEqual(evaluar(inasistencia=porcentaje)["puntaje"], puntos)

    def test_trend_needs_two_strictly_descending_grades(self):
        self.assertTrue(alertas.notas_descendentes([4, 3, 2]))
        self.assertTrue(alertas.notas_descendentes([4, 3.9]))
        for notas in ([4], [], [3, 3], [3, 4, 2], [4, 3, 3]):
            self.assertFalse(alertas.notas_descendentes(notas), notas)
        # El corte sin calificar se salta: P1 = 4,5 y Exa = 4,0 siguen siendo una caída.
        resultado = evaluar(notas=(4.5, None, 4.0))
        self.assertEqual(resultado["puntaje"], 20)
        self.assertEqual([parte["indicador"] for parte in resultado["detalle"]], ["Calificación", "Tendencia"])

    def test_score_adds_indicators_and_explains_itself(self):
        resultado = evaluar(notas=(3.8, 3.0, 2.0), inasistencia=25)  # promedio 2,93
        self.assertEqual(resultado["puntaje"], 90)
        self.assertEqual((resultado["nivel"], resultado["color"]), ("Atención prioritaria", "rojo"))
        self.assertEqual([(p["indicador"], p["puntos"]) for p in resultado["detalle"]],
                         [("Calificación", 40), ("Inasistencia", 30), ("Tendencia", 20)])
        self.assertEqual(sum(p["puntos"] for p in resultado["detalle"]), resultado["puntaje"])
        self.assertFalse(resultado["sin_datos"])
        self.assertEqual(resultado["cod_estudiante"], "1")  # conserva los datos de la fila

    def test_score_is_capped_at_100(self):
        reglas = {**REGLAS, "tendencia": [{**REGLAS["tendencia"][0], "puntos": 80}]}
        resultado = alertas.evaluar_matricula(fila(notas=(2, 1), inasistencia=50), reglas, NIVELES)
        self.assertEqual(resultado["puntaje"], 100)

    def test_levels_follow_the_configured_thresholds(self):
        for puntaje, color in [(0, "verde"), (29, "verde"), (30, "amarillo"), (59, "amarillo"), (60, "rojo"), (100, "rojo")]:
            self.assertEqual(alertas.nivel_de(puntaje, NIVELES)[1], color, puntaje)
        self.assertEqual(alertas.nivel_de(50, []), ("Sin clasificar", "sin_datos"))

    def test_without_grades_or_attendance_there_is_no_data(self):
        resultado = evaluar()
        self.assertTrue(resultado["sin_datos"])
        self.assertEqual((resultado["puntaje"], resultado["nivel"], resultado["color"], resultado["detalle"]),
                         (0, "Sin datos", "sin_datos", []))
        # Con solo inasistencia sí se evalúa: un corte sin calificar no cuenta como nota perdida.
        solo_faltas = evaluar(inasistencia=5)
        self.assertFalse(solo_faltas["sin_datos"])
        self.assertEqual((solo_faltas["puntaje"], solo_faltas["color"]), (0, "verde"))

    def test_missing_rules_do_not_break_the_evaluation(self):
        resultado = alertas.evaluar_matricula(fila(notas=(2, 1), inasistencia=50), {}, NIVELES)
        self.assertEqual((resultado["puntaje"], resultado["detalle"]), (0, []))


    def test_each_rule_lasts_until_the_next_minimum(self):
        # Sin valor_maximo: la regla vale desde su mínimo hasta el mínimo de la siguiente.
        reglas = [{"descripcion": "baja", "valor_minimo": D("1"), "puntos": 0},
                  {"descripcion": "media", "valor_minimo": D("10"), "puntos": 15},
                  {"descripcion": "alta", "valor_minimo": D("20"), "puntos": 30}]
        for valor, esperado in [(D("0.5"), None), (D("1"), "baja"), (D("9.99"), "baja"), (D("10"), "media"),
                                (D("19.99"), "media"), (D("20"), "alta"), (D("100"), "alta")]:
            with self.subTest(valor=valor):
                regla = alertas.regla_para(reglas, valor)
                self.assertEqual(regla and regla["descripcion"], esperado)
        niveles = [{"nombre": "Bajo", "color": "verde", "puntaje_minimo": 0},
                   {"nombre": "Medio", "color": "amarillo", "puntaje_minimo": 30}]
        self.assertEqual(alertas.nivel_de(29, niveles), ("Bajo", "verde"))
        self.assertEqual(alertas.nivel_de(100, niveles), ("Medio", "amarillo"))


class GlobalTests(unittest.TestCase):
    def evaluadas(self):
        return alertas.evaluar([
            fila("20", notas=(2.0,), inasistencia=25, asignatura=1, semestre=1),    # 70 rojo
            fila("20", notas=(3.2,), inasistencia=12, asignatura=2, semestre=1),    # 35 amarillo
            fila("20", notas=(4.5,), inasistencia=0, asignatura=3, semestre=2),     # 0 verde
            fila("10", notas=(4.8,), inasistencia=2, asignatura=1, semestre=1),     # 0 verde
            fila("10", asignatura=3, semestre=2),                                   # sin datos
            fila("30", asignatura=3, semestre=2),                                   # sin datos
        ], REGLAS, NIVELES)

    def test_global_risk_formula(self):
        por_codigo = {e["cod_estudiante"]: e for e in alertas.resumen_estudiantes(self.evaluadas(), NIVELES)}
        veinte = por_codigo["20"]
        # promedio (70 + 35 + 0) / 3 = 35; + 15 por la roja + 5 por la amarilla = 55
        self.assertEqual((veinte["base"], veinte["puntaje"], veinte["color"]), (35.0, 55, "amarillo"))
        self.assertEqual((veinte["rojas"], veinte["amarillas"], veinte["verdes"], veinte["asignaturas"]), (1, 1, 1, 3))
        self.assertEqual((veinte["promedio"], veinte["inasistencia"]), (3.23, 12.33))
        diez = por_codigo["10"]
        self.assertEqual((diez["puntaje"], diez["color"], diez["asignaturas"]), (0, "verde", 2))  # la sin datos no promedia
        treinta = por_codigo["30"]
        self.assertTrue(treinta["sin_datos"])
        self.assertEqual((treinta["color"], treinta["promedio"]), ("sin_datos", None))

    def test_global_risk_is_capped(self):
        rojas = alertas.evaluar([fila("1", notas=(1, 0.5), inasistencia=40, asignatura=n) for n in range(1, 4)],
                                REGLAS, NIVELES)
        self.assertEqual(alertas.riesgo_global(rojas, NIVELES)["puntaje"], 100)

    def test_grouping_and_counters(self):
        evaluadas = self.evaluadas()
        por_codigo = alertas.agrupar_por_estudiante(evaluadas)
        self.assertEqual({codigo: len(e["matriculas"]) for codigo, e in por_codigo.items()}, {"20": 3, "10": 2, "30": 1})
        self.assertEqual(alertas.contar_niveles(evaluadas),
                         {"verde": 2, "amarillo": 1, "rojo": 1, "sin_datos": 2, "total": 6})
        semestres = alertas.indicadores_por_semestre(evaluadas)
        self.assertEqual([(s["semestre"], s["asignaturas"], s["total"], s["rojo"], s["amarillo"], s["verde"],
                           s["sin_datos"]) for s in semestres], [(1, 2, 3, 1, 1, 1, 0), (2, 1, 3, 0, 0, 1, 2)])
        asignaturas = alertas.indicadores_por_asignatura(evaluadas)
        self.assertEqual([(a["id_asignatura"], a["asignatura"], a["total"], a["promedio"]) for a in asignaturas],
                         [(1, "Asignatura 1", 2, 3.4), (2, "Asignatura 2", 1, 3.2), (3, "Asignatura 3", 3, 4.5)])
        self.assertEqual(alertas.indicadores_por_semestre([]), [])


class OrdenYBusquedaTests(unittest.TestCase):
    def test_merge_sort_is_correct_and_stable(self):
        datos = [(3, "a"), (1, "b"), (2, "c"), (1, "d"), (3, "e"), (0, "f")]
        self.assertEqual(alertas.ordenar(datos, lambda par: par[0]),
                         [(0, "f"), (1, "b"), (1, "d"), (2, "c"), (3, "a"), (3, "e")])
        self.assertEqual(alertas.ordenar([], len), [])
        numeros = [(n * 37) % 101 for n in range(200)]
        self.assertEqual(alertas.ordenar(numeros, lambda n: n), sorted(numeros))
        self.assertEqual(datos[0], (3, "a"))  # no modifica la lista original

    def test_priority_puts_highest_score_first_and_no_data_last(self):
        elementos = [{"id": "a", "puntaje": 10, "sin_datos": False}, {"id": "b", "puntaje": 0, "sin_datos": True},
                     {"id": "c", "puntaje": 90, "sin_datos": False}, {"id": "d", "puntaje": 10, "sin_datos": False},
                     {"id": "e", "puntaje": 0, "sin_datos": False}]
        self.assertEqual([e["id"] for e in alertas.ordenar_por_prioridad(elementos)], ["c", "a", "d", "e", "b"])

    def test_binary_search_by_code(self):
        estudiantes = [{"cod_estudiante": codigo} for codigo in ("2025218215", "0042", "2014201573", "20252181110", "7")]
        ordenados = alertas.ordenar_por_codigo(estudiantes)
        self.assertEqual([e["cod_estudiante"] for e in ordenados],
                         sorted(e["cod_estudiante"] for e in estudiantes))
        for estudiante in estudiantes:
            self.assertIs(alertas.buscar_por_codigo(ordenados, estudiante["cod_estudiante"]), estudiante)
        for ausente in ("", "42", "9", "2025218216"):
            self.assertIsNone(alertas.buscar_por_codigo(ordenados, ausente), ausente)
        self.assertIsNone(alertas.buscar_por_codigo([], "1"))


class ConsultaTests(unittest.TestCase):
    class Cursor:
        def __init__(self, resultados):
            self.resultados, self.consultas = list(resultados), []

        def execute(self, sql, parametros=()):
            self.consultas.append((" ".join(sql.split()), parametros))

        def fetchall(self):
            return self.resultados.pop(0)

    def test_rules_are_grouped_by_indicator(self):
        cursor = self.Cursor([[{"indicador": "calificacion", "puntos": 40}, {"indicador": "calificacion", "puntos": 20},
                               {"indicador": "tendencia", "puntos": 20}], NIVELES])
        reglas, niveles = alertas.cargar_reglas(cursor)
        self.assertEqual({indicador: len(lista) for indicador, lista in reglas.items()},
                         {"calificacion": 2, "tendencia": 1})
        self.assertIs(niveles, NIVELES)

    def test_summary_query_applies_only_the_given_filters(self):
        cursor = self.Cursor([[], [], []])
        alertas.consultar_resumen(cursor)
        alertas.consultar_resumen(cursor, id_periodo=1, id_programa=2)
        alertas.consultar_resumen(cursor, id_usuario_docente=7, id_grupo=3)
        todas, por_programa, por_docente = cursor.consultas
        self.assertNotIn("WHERE", todas[0])
        self.assertIn("WHERE r.id_periodo = %s AND r.id_programa = %s ORDER BY", por_programa[0])
        self.assertEqual(por_programa[1], (1, 2))
        self.assertIn("JOIN docente d ON d.id_docente = g.id_docente WHERE d.id_usuario = %s AND r.id_grupo = %s",
                      por_docente[0])
        self.assertEqual(por_docente[1], (7, 3))


if __name__ == "__main__":
    unittest.main()
