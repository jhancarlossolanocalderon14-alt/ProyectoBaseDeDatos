"""Validación de estudiantes y vínculo con el grupo sobre una base temporal, sin tocar MySQL."""

from decimal import Decimal
import sqlite3
import unittest

from riskmap.services.matriculas import validar_estudiantes, vincular_estudiantes


class Cursor:
    """Cursor de SQLite que se comporta como uno de mysql-connector con dictionary=True."""

    def __init__(self, cursor):
        self.cursor = cursor

    def execute(self, sql, parametros=()):
        self.cursor.execute(sql.replace("%s", "?").replace(" FOR UPDATE", ""),
                            tuple(str(p) if isinstance(p, Decimal) else p for p in parametros))

    def executemany(self, sql, filas):
        for parametros in filas:
            self.execute(sql, parametros)

    def fetchone(self):
        fila = self.cursor.fetchone()
        return dict(fila) if fila is not None else None

    def fetchall(self):
        return [dict(fila) for fila in self.cursor.fetchall()]

    @property
    def lastrowid(self):
        return self.cursor.lastrowid

    def close(self):
        self.cursor.close()


def resumen_vacio():
    return {"nuevos": 0, "sin_correo": 0, "correos_completados": 0, "vinculados": 0, "ya_en_grupo": 0}


class VincularEstudiantesTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE estudiante (id_estudiante INTEGER PRIMARY KEY,
                cod_estudiante TEXT UNIQUE, id_programa INTEGER, nombre TEXT, correo TEXT);
            CREATE TABLE matricula (id_matricula INTEGER PRIMARY KEY,
                id_grupo INTEGER, id_estudiante INTEGER);
            INSERT INTO estudiante VALUES (10, '001', 3, 'Existente', 'original@test.co');
            INSERT INTO estudiante VALUES (11, '002', 3, 'Miembro', 'miembro@test.co');
            INSERT INTO matricula VALUES (1, 1, 11);
        """)
        self.addCleanup(self.db.close)
        self.cursor = Cursor(self.db.cursor())

    def test_creates_links_and_skips_existing_and_repeated_members(self):
        filas = [("001", "Otro nombre", "otro@test.co"), ("002", "Miembro", "m@test.co"),
                 ("003", "Nuevo", "nuevo@test.co"), ("003", "Nuevo", "nuevo@test.co")]
        resumen = resumen_vacio()
        estados = vincular_estudiantes(self.cursor, 1, 2, filas, resumen)
        self.assertEqual(resumen, {**resumen_vacio(), "nuevos": 1, "vinculados": 2, "ya_en_grupo": 1})
        self.assertEqual(estados, {"001": "vinculado", "002": "en_grupo", "003": "nuevo"})
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM matricula").fetchone()[0], 3)
        # Los datos de un estudiante existente no se modifican.
        self.assertEqual([tuple(f) for f in self.db.execute(
            "SELECT cod_estudiante, id_programa, nombre FROM estudiante ORDER BY id_estudiante")],
            [("001", 3, "Existente"), ("002", 3, "Miembro"), ("003", 2, "Nuevo")])
        resumen = resumen_vacio()
        vincular_estudiantes(self.cursor, 1, 2, filas, resumen)
        self.assertEqual(resumen, {**resumen_vacio(), "ya_en_grupo": 3})

    def test_students_without_email_are_created_and_completed_later(self):
        # Reporte de inasistencia: sin correos. El existente se vincula y el nuevo se crea sin correo.
        resumen = resumen_vacio()
        estados = vincular_estudiantes(self.cursor, 1, 2, [("001", "Existente", None), ("009", "Sin correo", None)],
                                       resumen)
        self.assertEqual(estados, {"001": "vinculado", "009": "nuevo_sin_correo"})
        self.assertEqual(resumen, {**resumen_vacio(), "nuevos": 1, "sin_correo": 1, "vinculados": 2})
        correo = "SELECT correo FROM estudiante WHERE cod_estudiante = ?"
        self.assertIsNone(self.db.execute(correo, ("009",)).fetchone()[0])
        # Luego llega el reporte de notas: completa el correo que faltaba, pero no cambia uno existente.
        resumen = resumen_vacio()
        vincular_estudiantes(self.cursor, 1, 2, [("009", "Sin correo", "nueve@test.co"),
                                                 ("001", "Existente", "otro@test.co")], resumen)
        self.assertEqual(resumen, {**resumen_vacio(), "correos_completados": 1, "ya_en_grupo": 2})
        self.assertEqual(self.db.execute(correo, ("009",)).fetchone()[0], "nueve@test.co")
        self.assertEqual(self.db.execute(correo, ("001",)).fetchone()[0], "original@test.co")

    def test_validation_keeps_leading_zeros_trims_and_checks_lengths(self):
        self.assertEqual(validar_estudiantes([("0042", " Cero ", " c@test.co "), (" 0043", "Sin", None)]),
                         [("0042", "Cero", "c@test.co"), ("0043", "Sin", None)])
        for fila in (("0" * 51, "Largo", "l@test.co"), ("005", "X" * 101, "x@test.co"),
                     ("006", "Correo", "c" * 101)):
            with self.subTest(fila=fila[0][:5]), self.assertRaisesRegex(ValueError, "longitud"):
                validar_estudiantes([fila])
        for fila in (("", "Nombre", "a@test.co"), ("007", "", "a@test.co"), ("008", "Nombre", "")):
            with self.subTest(fila=fila), self.assertRaisesRegex(ValueError, "incompletos en la fila 1"):
                validar_estudiantes([fila])


if __name__ == "__main__":
    unittest.main()
