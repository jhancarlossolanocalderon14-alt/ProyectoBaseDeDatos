"""Inasistencias por semana (Excel y PDF) sobre una base temporal, sin tocar MySQL."""

from io import BytesIO
import sqlite3
import unittest
from unittest.mock import patch

from openpyxl import Workbook

from riskmap.services.inasistencias import importar_inasistencias, leer_inasistencias, registros_desde_pdf

from test_matriculas import Cursor


def excel(estudiantes, dias=("Lu", "Mi", "Lu", "Mi")):
    """Excel con el formato de scripts/pdf_inasistencia.py: título, encabezados (fila 2), días (fila 3), datos.

    Las clases se agrupan de a dos por semana (SEMANA 1 = clases 1-2, SEMANA 2 = clases 3-4...).
    estudiantes: [(codigo, [faltas por clase], total, porcentaje como fracción)]
    """
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Datos"
    hoja.cell(1, 1, "Inasistencia - Prueba")
    for c, texto in enumerate(["DIA", "HORA", "SALON", "CODIGO", "NOMBRE"], start=1):
        hoja.cell(2, c, texto)
    for i, dia in enumerate(dias):
        if i % 2 == 0:
            hoja.cell(2, 6 + i, f"SEMANA {i // 2 + 1}")
        hoja.cell(3, 6 + i, dia)
    col_total = 6 + len(dias)
    hoja.cell(2, col_total, "TOTAL")
    hoja.cell(2, col_total + 1, "%")
    hoja.append(["LUNES", "7:00-9:00", "A101"])  # fila de horario: se ignora
    for fila, (codigo, faltas, total, pct) in enumerate(estudiantes, start=5):
        hoja.cell(fila, 4, codigo)
        hoja.cell(fila, 5, f"Estudiante {codigo}")
        for i, valor in enumerate(faltas):
            if valor:
                hoja.cell(fila, 6 + i, valor)
        hoja.cell(fila, col_total, total)
        if pct is not None:
            hoja.cell(fila, col_total + 1, pct)
    archivo = BytesIO()
    libro.save(archivo)
    archivo.seek(0)
    return archivo


class Conexion:
    def __init__(self, db):
        self.db = db

    def cursor(self, dictionary=False):
        return Cursor(self.db.cursor())

    def commit(self):
        self.db.commit()

    def rollback(self):
        self.db.rollback()

    def close(self):
        pass


class LecturaTests(unittest.TestCase):
    def test_excel_groups_classes_by_week_and_reads_percentage(self):
        registros, avisos = leer_inasistencias(excel([
            (20260000001, [1, 0, 2, 0], 3, 0.06), (20260000002, [0, 0, 0, 0], 0, 0),
            (20260000003, [1, 1, 0, 0], 5, None)]))
        self.assertEqual([r[1:] for r in registros],
                         [("20260000001", {1: 1, 2: 2}, 3, 6.0), ("20260000002", {1: 0, 2: 0}, 0, 0.0),
                          ("20260000003", {1: 2, 2: 0}, 5, None)])
        self.assertEqual(len(avisos), 1)
        self.assertIn("20260000003: el TOTAL del Excel (5) no coincide con la suma de las semanas (2)", avisos[0])

    def test_pdf_uses_week_positions_from_the_report(self):
        estudiantes = [{"codigo": "20260000001", "valores": [1, None, 2, None, 1], "total": 4, "pct": 0.04},
                       {"codigo": "20260000002", "valores": [None] * 5, "total": None, "pct": "3 %"}]
        registros, avisos = registros_desde_pdf(estudiantes, [[0, 1, 2], [3], [4]])
        self.assertEqual([r[1:] for r in registros],
                         [("20260000001", {1: 3, 2: 0, 3: 1}, 4, 4.0), ("20260000002", {1: 0, 2: 0, 3: 0}, 0, 3.0)])
        self.assertEqual(avisos, [])

    def test_invalid_values_are_rejected(self):
        casos = [(excel([(20260000001, [0, 0, 0, 0], "dos", None)]), "número"),
                 (excel([(20260000001, [0, 0, 0, 0], 0, None), (20260000001, [0, 0, 0, 0], 0, None)]), "repetido"),
                 (excel([(20260000001, [0, 0, 0, 0], 0, "mucho")]), "porcentaje"),
                 (excel([(20260000001, [0, 0, 0, 0], 0, 1.5)]), "entre 0 y 100"),
                 (excel([]), "no contiene")]
        for archivo, mensaje in casos:
            with self.subTest(mensaje=mensaje), self.assertRaisesRegex(ValueError, mensaje):
                leer_inasistencias(archivo)


class GuardadoTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE grupo (id_grupo INTEGER PRIMARY KEY);
            CREATE TABLE estudiante (id_estudiante INTEGER PRIMARY KEY, cod_estudiante TEXT);
            CREATE TABLE matricula (id_matricula INTEGER PRIMARY KEY, id_grupo INTEGER, id_estudiante INTEGER,
                porcentaje_inasistencia NUMERIC);
            CREATE TABLE inasistencia (id_inasistencia INTEGER PRIMARY KEY, id_matricula INTEGER,
                semana INTEGER, cantidad INTEGER, UNIQUE (id_matricula, semana));
            INSERT INTO grupo VALUES (1), (2);
            INSERT INTO estudiante VALUES (10, '20260000001'), (11, '20260000002'), (12, '20260000003');
            INSERT INTO matricula (id_matricula, id_grupo, id_estudiante) VALUES (1, 1, 10), (2, 1, 11), (3, 2, 12);
        """)
        self.addCleanup(self.db.close)
        parche = patch("riskmap.services.inasistencias.conectar", return_value=Conexion(self.db))
        parche.start()
        self.addCleanup(parche.stop)

    def semanas(self):
        return [tuple(f) for f in self.db.execute(
            "SELECT id_matricula, semana, cantidad FROM inasistencia ORDER BY id_matricula, semana")]

    def porcentajes(self):
        return [tuple(f) for f in self.db.execute(
            "SELECT id_matricula, porcentaje_inasistencia FROM matricula ORDER BY id_matricula")]

    def test_saves_one_row_per_week_and_percentage(self):
        resumen = importar_inasistencias(excel([(20260000001, [1, 0, 1, 0], 2, 0.02),
                                                (20260000002, [0, 0, 0, 0], 0, 0)]), 1)
        self.assertEqual((resumen["estudiantes"], resumen["semanas"], resumen["omitidos"]), (2, 4, 0))
        self.assertEqual(self.semanas(), [(1, 1, 1), (1, 2, 1), (2, 1, 0), (2, 2, 0)])
        self.assertEqual(self.porcentajes(), [(1, 2), (2, 0), (3, None)])

    def test_newer_report_replaces_weeks_without_duplicates(self):
        importar_inasistencias(excel([(20260000001, [1, 0, 1, 0], 2, 0.02)]), 1)
        mas_reciente = excel([(20260000001, [1, 0, 1, 1, 2, 0], 5, 0.05)], dias=("Lu", "Mi") * 3)
        importar_inasistencias(mas_reciente, 1)
        self.assertEqual(self.semanas(), [(1, 1, 1), (1, 2, 2), (1, 3, 2)])
        self.assertEqual(self.porcentajes()[0], (1, 5))
        mas_reciente.seek(0)
        importar_inasistencias(mas_reciente, 1)  # repetir no duplica ni acumula
        self.assertEqual(len(self.semanas()), 3)

    def test_skips_students_outside_the_group(self):
        resumen = importar_inasistencias(excel([(20260000001, [1, 0, 0, 0], 1, None),
                                                (20260000003, [1, 0, 0, 0], 1, None),   # de otro grupo
                                                (20260000099, [1, 0, 0, 0], 1, None)]), 1)  # no existe
        self.assertEqual((resumen["estudiantes"], resumen["omitidos"]), (1, 2))
        self.assertEqual(len([a for a in resumen["avisos"] if "no está vinculado" in a]), 2)
        self.assertEqual(self.semanas(), [(1, 1, 1), (1, 2, 0)])

    def test_missing_group_and_database_error_save_nothing(self):
        with self.assertRaisesRegex(ValueError, "grupo"):
            importar_inasistencias(excel([(20260000001, [0, 0, 0, 0], 0, None)]), 99)
        self.db.executescript("""CREATE TRIGGER fallar BEFORE INSERT ON inasistencia
            WHEN NEW.id_matricula = 2 BEGIN SELECT RAISE(ABORT, 'Error de prueba'); END;""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "Error de prueba"):
            importar_inasistencias(excel([(20260000001, [1, 0, 0, 0], 1, 0.01),
                                          (20260000002, [1, 0, 0, 0], 1, 0.01)]), 1)
        self.assertEqual(self.semanas(), [])
        self.assertEqual(self.porcentajes()[0], (1, None))


if __name__ == "__main__":
    unittest.main()
