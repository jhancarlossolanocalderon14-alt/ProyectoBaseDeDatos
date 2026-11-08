"""Carga de inasistencias por corte sobre una base temporal, sin tocar MySQL."""

from io import BytesIO
import sqlite3
import unittest
from unittest.mock import patch

from openpyxl import Workbook

from riskmap.services.inasistencias import importar_inasistencias, leer_inasistencias


def excel(estudiantes, dias=("Lu", "Mi", "Lu", "Mi")):
    """Excel con el formato de scripts/pdf_inasistencia.py: título, encabezados (fila 2), días (fila 3), datos.

    estudiantes: [(codigo, [faltas por clase], total)]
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
    for fila, (codigo, faltas, total) in enumerate(estudiantes, start=5):
        hoja.cell(fila, 4, codigo)
        hoja.cell(fila, 5, f"Estudiante {codigo}")
        for i, valor in enumerate(faltas):
            if valor:
                hoja.cell(fila, 6 + i, valor)
        hoja.cell(fila, col_total, total)
    archivo = BytesIO()
    libro.save(archivo)
    archivo.seek(0)
    return archivo


class Cursor:
    def __init__(self, cursor):
        self.cursor = cursor

    def execute(self, sql, parametros=()):
        self.cursor.execute(sql.replace("%s", "?").replace(" FOR UPDATE", ""), parametros)

    def fetchone(self):
        fila = self.cursor.fetchone()
        return dict(fila) if fila is not None else None

    def fetchall(self):
        return [dict(fila) for fila in self.cursor.fetchall()]

    def close(self):
        self.cursor.close()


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


class InasistenciasTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE grupo (id_grupo INTEGER PRIMARY KEY);
            CREATE TABLE estudiante (id_estudiante INTEGER PRIMARY KEY, cod_estudiante TEXT);
            CREATE TABLE grupo_estudiante (id_grupo INTEGER, id_estudiante INTEGER);
            CREATE TABLE inasistencia (id_inasistencia INTEGER PRIMARY KEY, id_estudiante INTEGER,
                id_grupo INTEGER, corte_1 NUMERIC, corte_2 NUMERIC, corte_3 NUMERIC);
            INSERT INTO grupo VALUES (1), (2);
            INSERT INTO estudiante VALUES (10, '20260000001'), (11, '20260000002'), (12, '20260000003');
            INSERT INTO grupo_estudiante VALUES (1, 10), (1, 11), (2, 12);
        """)
        self.addCleanup(self.db.close)
        parche = patch("riskmap.services.inasistencias.conectar", return_value=Conexion(self.db))
        parche.start()
        self.addCleanup(parche.stop)

    def filas(self):
        return [tuple(f) for f in self.db.execute(
            "SELECT id_estudiante, corte_1, corte_2, corte_3 FROM inasistencia ORDER BY id_estudiante")]

    def test_reads_codes_totals_and_warns_on_mismatch(self):
        registros, avisos = leer_inasistencias(excel([
            (20260000001, [1, 0, 2, 0], 3), (20260000002, [0, 0, 0, 0], 0), (20260000003, [1, 1, 0, 0], 5)]))
        self.assertEqual([r[1:] for r in registros],
                         [("20260000001", 3), ("20260000002", 0), ("20260000003", 5)])
        self.assertEqual(len(avisos), 1)
        self.assertIn("20260000003", avisos[0])

    def test_cortes_store_only_new_absences_and_reload_overwrites(self):
        primero = excel([(20260000001, [1, 0, 1, 0], 2), (20260000002, [0, 0, 0, 0], 0)])
        resumen = importar_inasistencias(primero, 1, 1)
        self.assertEqual((resumen["creados"], resumen["actualizados"]), (2, 0))
        self.assertEqual(self.filas(), [(10, 2, None, None), (11, 0, None, None)])

        segundo = excel([(20260000001, [1, 0, 1, 2], 4), (20260000002, [0, 1, 0, 0], 1)])
        importar_inasistencias(segundo, 1, 2)
        self.assertEqual(self.filas(), [(10, 2, 2, None), (11, 0, 1, None)])
        segundo.seek(0)
        resumen = importar_inasistencias(segundo, 1, 2)  # repetir no duplica ni acumula
        self.assertEqual(resumen["actualizados"], 2)
        self.assertEqual(self.filas(), [(10, 2, 2, None), (11, 0, 1, None)])

    def test_skips_students_outside_group_missing_previous_or_lower_total(self):
        importar_inasistencias(excel([(20260000001, [2, 0, 0, 0], 2)]), 1, 1)
        resumen = importar_inasistencias(excel([
            (20260000001, [1, 0, 0, 0], 1),   # total menor que el corte 1 ya guardado
            (20260000002, [1, 0, 0, 0], 1),   # sin corte 1 cargado
            (20260000003, [1, 0, 0, 0], 1),   # pertenece a otro grupo
        ]), 1, 2)
        self.assertEqual(resumen["omitidos"], 3)
        self.assertEqual(len(resumen["avisos"]), 3)
        self.assertEqual(self.filas(), [(10, 2, None, None)])

    def test_invalid_input_saves_nothing(self):
        casos = [
            (lambda: importar_inasistencias(excel([(20260000001, [0, 0, 0, 0], 0)]), 99, 1), "grupo"),
            (lambda: importar_inasistencias(excel([(20260000001, [0, 0, 0, 0], 0)]), 1, 4), "corte"),
            (lambda: importar_inasistencias(excel([(20260000001, [0, 0, 0, 0], "dos")]), 1, 1), "número"),
            (lambda: importar_inasistencias(excel([(20260000001, [0, 0, 0, 0], 0),
                                                   (20260000001, [0, 0, 0, 0], 0)]), 1, 1), "repetido"),
            (lambda: importar_inasistencias(excel([]), 1, 1), "no contiene"),
        ]
        for llamada, mensaje in casos:
            with self.subTest(mensaje=mensaje), self.assertRaisesRegex(ValueError, mensaje):
                llamada()
        self.assertEqual(self.filas(), [])

    def test_database_error_rolls_back_whole_load(self):
        self.db.executescript("""CREATE TRIGGER fallar BEFORE INSERT ON inasistencia
            WHEN NEW.id_estudiante = 11 BEGIN SELECT RAISE(ABORT, 'Error de prueba'); END;""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "Error de prueba"):
            importar_inasistencias(excel([(20260000001, [1, 0, 0, 0], 1),
                                          (20260000002, [1, 0, 0, 0], 1)]), 1, 1)
        self.assertEqual(self.filas(), [])


if __name__ == "__main__":
    unittest.main()
