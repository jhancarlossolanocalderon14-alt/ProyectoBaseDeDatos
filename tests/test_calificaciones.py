"""Permisos, carga de Excel y persistencia de notas sin modificar MySQL."""

from decimal import Decimal
from io import BytesIO
import sqlite3
import unittest
from unittest.mock import patch

import pandas as pd

from riskmap import create_app
from riskmap.services.calificaciones import consultar_calificaciones, importar_calificaciones, leer_calificaciones
from riskmap.services.grupos import listar_grupos_docente


def excel(filas, columnas=("Código", "P1", "P2", "Exa"), fila_encabezado=0):
    archivo = BytesIO()
    pd.DataFrame(filas, columns=columnas).to_excel(archivo, index=False, startrow=fila_encabezado)
    archivo.seek(0)
    return archivo


class CursorTemporal:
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

    def close(self):
        self.cursor.close()


class ConexionTemporal:
    def __init__(self, db):
        self.db = db

    def cursor(self, dictionary=False):
        return CursorTemporal(self.db.cursor())

    def commit(self):
        self.db.commit()

    def rollback(self):
        self.db.rollback()

    def close(self):
        pass


class CalificacionesTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE usuario (id_usuario INTEGER PRIMARY KEY, correo TEXT, rol TEXT);
            CREATE TABLE docente (id_docente INTEGER PRIMARY KEY, correo TEXT, id_usuario INTEGER);
            CREATE TABLE asignatura (id_asignatura INTEGER PRIMARY KEY, nombre TEXT, semestre INTEGER,
                                     id_programa INTEGER);
            CREATE TABLE periodo (id_periodo INTEGER PRIMARY KEY, anio INTEGER, numero INTEGER, nombre TEXT);
            CREATE TABLE grupo (id_grupo INTEGER PRIMARY KEY, cod_grupo TEXT, nombre TEXT,
                                id_docente INTEGER, id_asignatura INTEGER, id_periodo INTEGER);
            CREATE TABLE estudiante (id_estudiante INTEGER PRIMARY KEY, cod_estudiante TEXT, nombre TEXT);
            CREATE TABLE matricula (id_matricula INTEGER PRIMARY KEY, id_grupo INTEGER, id_estudiante INTEGER,
                                    UNIQUE (id_grupo, id_estudiante));
            CREATE TABLE calificacion (id_calificacion INTEGER PRIMARY KEY, id_matricula INTEGER,
                                      id_corte INTEGER, nota NUMERIC, UNIQUE (id_matricula, id_corte));
            INSERT INTO usuario VALUES (1, ' docente@test.co ', 'docente'), (2, 'otro@test.co', 'docente');
            INSERT INTO docente VALUES (1, 'DOCENTE@test.co', 1), (2, 'otro@test.co', 2);
            INSERT INTO asignatura VALUES (1, 'Matemáticas', 1, 1);
            INSERT INTO periodo VALUES (1, 2026, 2, '2026-2');
            INSERT INTO grupo VALUES (1, 'G01', 'Grupo A', 1, 1, 1), (2, 'G02', 'Grupo B', 2, 1, 1);
            INSERT INTO estudiante VALUES (10, '001', 'Ana'), (11, '002', 'Luis'), (12, '003', 'Pedro');
            INSERT INTO matricula VALUES (1, 1, 10), (2, 1, 11), (3, 2, 12);
            INSERT INTO calificacion VALUES (1, 1, 1, 3.5), (2, 1, 2, 4);
        """)
        self.addCleanup(self.db.close)
        parche = patch("riskmap.database.conectar", return_value=ConexionTemporal(self.db))
        parche.start()
        self.addCleanup(parche.stop)
        # La sesión de prueba no está en MySQL: se acepta tal como está.
        sesion = patch("riskmap.auth.cuenta_actual", side_effect=lambda usuario: usuario)
        sesion.start()
        self.addCleanup(sesion.stop)
        self.app = create_app()
        self.app.config.update(TESTING=True, SECRET_KEY="pruebas")
        self.client = self.app.test_client()

    def login(self, rol="docente"):
        with self.client.session_transaction() as session:
            session["usuario"] = {"id_usuario": 1, "rol": rol, "nombre": "Docente", "correo": "no-confiar@test.co"}

    def notas(self):
        """Notas guardadas como (estudiante, grupo, corte_1, corte_2, corte_3), una fila por matrícula con notas."""
        return [tuple(fila) for fila in self.db.execute("""
            SELECT m.id_estudiante, m.id_grupo,
                   MAX(CASE WHEN c.id_corte = 1 THEN c.nota END), MAX(CASE WHEN c.id_corte = 2 THEN c.nota END),
                   MAX(CASE WHEN c.id_corte = 3 THEN c.nota END)
            FROM calificacion c JOIN matricula m ON m.id_matricula = c.id_matricula
            GROUP BY m.id_matricula ORDER BY m.id_estudiante""")]

    def test_only_assigned_groups_and_students_are_visible(self):
        self.assertEqual([g["id_grupo"] for g in listar_grupos_docente(1)], [1])
        grupo, estudiantes = consultar_calificaciones(1, 1)
        self.assertEqual(grupo["asignatura"], "Matemáticas")
        self.assertEqual([e["cod_estudiante"] for e in estudiantes], ["001", "002"])
        with self.assertRaises(PermissionError):
            consultar_calificaciones(1, 2)

    def test_inserts_updates_preserves_blanks_and_zero_and_is_repeatable(self):
        filas = [["001", "", "4,25", 0], ["002", 3.8, "", ""]]
        resumen = importar_calificaciones(excel(filas, fila_encabezado=2), 1, 1)
        # Ana: P2 reemplaza el 4 que tenía y Exa es nueva; Luis: P1 nueva.
        self.assertEqual(resumen, {"creados": 2, "actualizados": 1, "notas": 3, "omitidos": 0, "ignoradas": []})
        self.assertEqual(self.notas(), [(10, 1, 3.5, 4.25, 0), (11, 1, 3.8, None, None)])
        resumen = importar_calificaciones(excel(filas), 1, 1)
        self.assertEqual((resumen["creados"], resumen["actualizados"]), (0, 3))
        self.assertEqual(len(self.notas()), 2)

    def test_rejects_nonmembers_and_rolls_back_previous_rows(self):
        anteriores = self.notas()
        for codigo in ("003", "999"):
            with self.subTest(codigo=codigo), self.assertRaisesRegex(ValueError, "no está vinculado"):
                importar_calificaciones(excel([["001", 5, "", ""], [codigo, 4, "", ""]]), 1, 1)
            self.assertEqual(self.notas(), anteriores)

    def test_denies_upload_after_assignment_or_role_changes(self):
        with self.assertRaises(PermissionError):
            importar_calificaciones(excel([["003", 5, "", ""]]), 1, 2)
        self.db.execute("UPDATE usuario SET rol = 'administrador' WHERE id_usuario = 1")
        self.db.commit()
        with self.assertRaises(PermissionError):
            importar_calificaciones(excel([["001", 5, "", ""]]), 1, 1)

    def test_one_row_per_graded_cut_and_none_for_pending_cuts(self):
        importar_calificaciones(excel([["002", 3, "", ""]]), 1, 1)
        importar_calificaciones(excel([["002", 3.5, "", ""]]), 1, 1)  # reemplaza, no duplica
        self.assertEqual([tuple(f) for f in self.db.execute(
            "SELECT id_matricula, id_corte, nota FROM calificacion ORDER BY id_matricula, id_corte")],
            [(1, 1, 3.5), (1, 2, 4), (2, 1, 3.5)])

    def test_database_error_rolls_back_created_and_updated_records(self):
        self.db.executescript("""CREATE TRIGGER rechazar BEFORE INSERT ON calificacion
                                BEGIN SELECT RAISE(ABORT, 'Error de prueba'); END;""")
        with self.assertRaises(sqlite3.IntegrityError):
            importar_calificaciones(excel([["001", 5, "", ""], ["002", 4, "", ""]]), 1, 1)
        self.assertEqual(self.notas(), [(10, 1, 3.5, 4, None)])

    def test_bad_headers_empty_duplicates_and_invalid_numbers(self):
        casos = [excel([], ("Código", "P1")), excel([["001", 4]], ("Código", "Nota")),
                 excel([["001", 4, 5]], ("Código", "P1", "P1")),
                 excel([["001", 4], ["001", 5]], ("Código", "P1")),
                 excel([["", 4]], ("Código", "P1"))]
        casos += [excel([["001", valor]], ("Código", "P1"))
                  for valor in ("texto", "NaN", "Infinity", "-1", "10", "4.123", "5.01", "9.99")]
        for archivo in casos:
            with self.subTest(archivo=archivo), self.assertRaises(ValueError):
                leer_calificaciones(archivo)
        registros, omitidos, ignoradas = leer_calificaciones(excel([["001", ""], ["002", "0"]], ("Código", "P1")))
        self.assertEqual((omitidos, ignoradas), (1, []))
        self.assertEqual(registros[0][1:], ("002", {1: Decimal("0")}))
        registros, _, _ = leer_calificaciones(excel([["001", "5"], ["002", "5,0"]], ("Código", "P1")))
        self.assertEqual([r[2][1] for r in registros], [Decimal("5"), Decimal("5.0")])

    def test_upload_page_explains_ignored_columns(self):
        self.login()
        respuesta = self.client.post("/docente/grupos/1/calificaciones", data={
            "archivo": (excel([["001", 4, 0, ""], ["002", 3, 0, ""]]), "notas.xlsx")}, follow_redirects=True)
        html = respuesta.get_data(as_text=True)
        self.assertIn("Carga completada", html)
        self.assertIn("No se guardó P2", html)
        self.assertIn("Notas entre 0,0 y 5,0", html)

    def test_columns_all_zero_are_treated_as_not_graded(self):
        # Como el PDF del portal: P1 calificado, P2 y Exa en 0.0 para todos.
        filas = [["001", "4,8", "0.0", "0.0"], ["002", "2.7", "0.0", "0.0"]]
        registros, omitidos, ignoradas = leer_calificaciones(excel(filas))
        self.assertEqual(ignoradas, ["P2", "Exa"])
        self.assertEqual([r[2] for r in registros], [{1: Decimal("4.8")}, {1: Decimal("2.7")}])
        resumen = importar_calificaciones(excel(filas), 1, 1)
        self.assertEqual(resumen["ignoradas"], ["P2", "Exa"])
        # La nota P2 = 4 que Ana ya tenía no se pisa con el 0 falso.
        self.assertEqual(self.notas(), [(10, 1, 4.8, 4, None), (11, 1, 2.7, None, None)])

        # Un 0 real se conserva si otro estudiante tiene nota o la celda vacía.
        for filas in ([["001", "0", ""], ["002", "3", ""]], [["001", "0", ""], ["002", "", ""]]):
            with self.subTest(filas=filas):
                registros, _, ignoradas = leer_calificaciones(excel(filas, ("Código", "P1", "P2")))
                self.assertEqual(ignoradas, [])
                self.assertEqual(registros[0][2], {1: Decimal("0")})
        # Un solo estudiante con 0 no basta para suponer que el corte no se calificó.
        self.assertEqual(leer_calificaciones(excel([["001", "0"]], ("Código", "P1")))[2], [])
        # Si todo viene en 0, no hay nada que guardar y se explica por qué.
        with self.assertRaisesRegex(ValueError, "sin calificar"):
            leer_calificaciones(excel([["001", "0", "0"], ["002", "0", "0"]], ("Código", "P1", "P2")))

    def test_pages_and_successful_upload_show_saved_detail(self):
        self.login()
        html = self.client.get("/docente/calificaciones?id_grupo=1").get_data(as_text=True)
        for texto in ("G01", "Matemáticas", "2026-2", "Ana", "Pendiente", "multipart/form-data"):
            self.assertIn(texto, html)
        self.assertNotIn("G02", html)
        respuesta = self.client.post("/docente/grupos/1/calificaciones", data={
            "archivo": (excel([[1, "001", "Nombre informativo", "otro@test.co", "", "4,25", 0],
                               [2, "002", "Luis", "luis@test.co", 4.75, "", ""]],
                              ("#", "Código", "Estudiante", "Correo", "P1", "P2", "Exa"),
                              fila_encabezado=2), "notas.xlsx")}, follow_redirects=True)
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("Carga completada", respuesta.get_data(as_text=True))
        self.assertIn("4.75", respuesta.get_data(as_text=True))
        self.assertEqual(self.notas(), [(10, 1, 3.5, 4.25, 0), (11, 1, 4.75, None, None)])
        self.assertEqual(self.db.execute("SELECT nombre FROM estudiante WHERE id_estudiante = 10").fetchone()[0], "Ana")

    def test_routes_deny_other_groups_and_roles(self):
        for rol, estado in [(None, 302), ("administrador", 403), ("director_programa", 403)]:
            if rol:
                self.login(rol)
            self.assertEqual(self.client.get("/docente/calificaciones").status_code, estado)
            self.assertEqual(self.client.post("/docente/grupos/1/calificaciones").status_code, estado)
        self.login()
        self.assertEqual(self.client.get("/docente/calificaciones?id_grupo=2").status_code, 403)
        self.assertEqual(self.client.post("/docente/grupos/2/calificaciones").status_code, 403)
        self.assertEqual(self.client.get("/docente/calificaciones?id_grupo=mal").status_code, 400)

    def test_empty_assignment_and_bad_uploads(self):
        self.login()
        for datos in ({}, {"archivo": (BytesIO(b"x"), "notas.csv")},
                      {"archivo": (BytesIO(b"archivo corrupto"), "notas.xlsx")}):
            with self.subTest(datos=datos):
                respuesta = self.client.post("/docente/grupos/1/calificaciones", data=datos, follow_redirects=True)
            self.assertIn("No se pudo", respuesta.get_data(as_text=True))
            self.assertEqual(self.notas(), [(10, 1, 3.5, 4, None)])
        # El enlace es docente.id_usuario: cambiar el correo no quita ni da acceso.
        self.db.execute("UPDATE docente SET correo = 'cambiado@test.co' WHERE id_docente = 1")
        self.db.execute("UPDATE usuario SET correo = 'otro@test.co' WHERE id_usuario = 1")
        self.db.commit()
        self.assertEqual([g["id_grupo"] for g in listar_grupos_docente(1)], [1])
        self.db.execute("UPDATE docente SET id_usuario = NULL WHERE id_docente = 1")
        self.db.commit()
        self.assertIn("No tienes grupos asignados", self.client.get("/docente/calificaciones").get_data(as_text=True))
