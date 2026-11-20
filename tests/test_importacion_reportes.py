"""Importación web de los reportes PDF: detección, integración, transacción y rutas (sin MySQL)."""

from io import BytesIO
import os
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import MagicMock, patch

import mysql.connector
import openpyxl
import pandas as pd

from riskmap import create_app
from riskmap.extraccion import reportes as extraccion
from riskmap.services import importacion_reportes as reportes
from riskmap.services.calificaciones import interpretar_calificaciones
from riskmap.services.inasistencias import registros_desde_pdf

from test_matriculas import Cursor

DATOS = Path(__file__).resolve().parents[1] / "datos"
ENCABEZADO = ["#", "Código", "Estudiante", "Correo", "P1", "P2", "Exa"]


def notas(*filas):
    """Reporte de notas ya extraído: filas (codigo, nombre, correo, P1, P2, Exa)."""
    return {"archivo": "notas.pdf",
            "filas": [ENCABEZADO] + [[str(i), *fila] for i, fila in enumerate(filas, start=1)]}


def inasistencia(*estudiantes):
    """Reporte de inasistencia ya extraído: estudiantes (codigo, nombre, [faltas por clase], total)."""
    return {"archivo": "inasistencia.pdf", "clases": 3, "semanas": [[0, 1], [2]],
            "estudiantes": [{"codigo": c, "nombre": n, "valores": v, "total": t, "pct": t / 50}
                            for c, n, v, t in estudiantes]}


# Reportes de ejemplo (datos ficticios).
NOTAS = notas(("20260000001", "ANA PEREZ", "ana@test.co", "4.5", "0.0", ""),
              ("20260000002", "LUIS GOMEZ", "luis@test.co", "3.0", "0.0", ""),
              ("20260000003", "MARIA ROJAS", "maria@test.co", "", "0.0", ""),
              ("20260000004", "PEDRO DIAZ", "pedro@test.co", "", "0.0", ""))
INASISTENCIA = inasistencia(("20260000001", "Perez Ana", [1, None, 2], 3),
                            ("20260000002", "LUIS GÓMEZ", [None, None, None], 0),
                            ("20260000003", "MARIA RUIZ", [1, None, None], 1),
                            ("20260000099", "SOLO INASISTENCIA", [1, None, None], 1))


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


class IntegrarTests(unittest.TestCase):
    def test_merges_by_code_and_reports_inconsistencies(self):
        por_codigo, avisos = reportes.integrar({"calificaciones": NOTAS, "inasistencia": INASISTENCIA})
        self.assertEqual(sorted(por_codigo), ["20260000001", "20260000002", "20260000003",
                                              "20260000004", "20260000099"])
        ana = por_codigo["20260000001"]
        self.assertEqual((ana["nombre"], ana["correo"], ana["total_faltas"], ana["en_notas"], ana["en_inasistencia"]),
                         ("ANA PEREZ", "ana@test.co", 3, True, True))
        self.assertIsNone(por_codigo["20260000099"]["correo"])
        texto = "\n".join(avisos)
        self.assertIn("20260000003: el nombre no coincide", texto)        # ROJAS frente a RUIZ
        self.assertIn("20260000004: aparece en el reporte de notas pero no en el de inasistencia", texto)
        self.assertIn("20260000099: aparece en el reporte de inasistencia pero no en el de notas", texto)
        # El orden de las palabras, las tildes y las mayúsculas no cuentan como diferencia.
        self.assertNotIn("20260000001:", texto)
        self.assertNotIn("20260000002:", texto)
        self.assertEqual(len(avisos), 3)

    def test_single_report_and_repeated_codes(self):
        por_codigo, avisos = reportes.integrar({"calificaciones": None, "inasistencia": INASISTENCIA})
        self.assertEqual(len(por_codigo), 4)
        self.assertEqual(avisos, [])
        repetido = notas(("1", "A", "a@test.co", "", "", ""), ("1", "A", "a@test.co", "", "", ""))
        with self.assertRaisesRegex(ValueError, "repetido en el reporte de notas"):
            reportes.integrar({"calificaciones": repetido, "inasistencia": None})
        with self.assertRaisesRegex(ValueError, "repetido en el reporte de inasistencia"):
            reportes.integrar({"calificaciones": None,
                               "inasistencia": inasistencia(("1", "A", [], 0), ("1", "A", [], 0))})


class DeteccionTests(unittest.TestCase):
    def pdf_con_texto(self, texto):
        pdf = MagicMock()
        pdf.__enter__.return_value.pages = [MagicMock(**{"extract_text.return_value": texto})]
        return patch("riskmap.extraccion.reportes.pdfplumber.open", return_value=pdf)

    def test_detects_report_type_from_first_page(self):
        self.assertEqual(extraccion.tipo_de_reporte("# Código Estudiante Correo P1 P2 Exa"), "calificaciones")
        self.assertEqual(extraccion.tipo_de_reporte("Día Hora Salón Código Nombre Lu Mi Total %"), "inasistencia")
        with self.pdf_con_texto("Código Estudiante Correo P1"), \
                patch("riskmap.extraccion.reportes.pdf_calificaciones.extraer", return_value="tabla") as extraer:
            self.assertEqual(extraccion.leer_reporte(BytesIO(b"%PDF-1.4 ...")), ("calificaciones", "tabla"))
        extraer.assert_called_once()
        with self.pdf_con_texto("Lu Mi Ju"), \
                patch("riskmap.extraccion.reportes.pdf_inasistencia.leer_pdf", return_value={"x": 1}):
            self.assertEqual(extraccion.leer_reporte(BytesIO(b"%PDF-1.4 ...")), ("inasistencia", {"x": 1}))

    def test_rejects_non_pdf_and_unknown_reports(self):
        with self.assertRaisesRegex(ValueError, "no es un archivo PDF"):
            extraccion.leer_reporte(BytesIO(b"PK\x03\x04 excel"))
        with self.pdf_con_texto("Otro documento"), \
                patch("riskmap.extraccion.reportes.pdf_inasistencia.leer_pdf", side_effect=ValueError("x")), \
                patch("riskmap.extraccion.reportes.pdf_calificaciones.extraer", side_effect=ValueError("y")), \
                self.assertRaisesRegex(ValueError, "no lo reconozco"):
            extraccion.leer_reporte(BytesIO(b"%PDF-1.4 ..."))

    @patch("riskmap.services.importacion_reportes.leer_reporte")
    def test_extraer_reportes_limits_and_serializes(self, leer):
        tabla = pd.DataFrame([[1, "0001", "ANA", "a@test.co", 4.5, float("nan"), 0.0]], columns=ENCABEZADO)
        leer.side_effect = [("calificaciones", tabla),
                            ("inasistencia", {"estudiantes": [{"codigo": "0001", "nombre": "ANA", "valores": [1],
                                                               "total": 1, "pct": 0.02, "otro": "x"}],
                                              "dias": ["Lu"], "semanas": [[0]], "horario": []})]
        extraido = reportes.extraer_reportes([("notas.PDF", BytesIO()), ("ina.pdf", BytesIO())])
        self.assertEqual(extraido["calificaciones"]["filas"],
                         [ENCABEZADO, ["1", "0001", "ANA", "a@test.co", "4.5", "", "0.0"]])
        self.assertEqual(extraido["inasistencia"]["estudiantes"],
                         [{"codigo": "0001", "nombre": "ANA", "valores": [1], "total": 1, "pct": 0.02}])
        self.assertEqual((extraido["inasistencia"]["clases"], extraido["inasistencia"]["semanas"]), (1, [[0]]))

        for archivos, mensaje in [([], "al menos un PDF"), ([("a.pdf", None)] * 3, "como máximo dos"),
                                  ([("lista.xlsx", None)], "no es un PDF")]:
            with self.subTest(mensaje=mensaje), self.assertRaisesRegex(ValueError, mensaje):
                reportes.extraer_reportes(archivos)
        leer.side_effect = [("calificaciones", tabla), ("calificaciones", tabla)]
        with self.assertRaisesRegex(ValueError, "dos archivos son reportes de calificaciones"):
            reportes.extraer_reportes([("a.pdf", BytesIO()), ("b.pdf", BytesIO())])
        leer.side_effect = ValueError("No encontré la tabla")
        with self.assertRaisesRegex(ValueError, "«a.pdf»: No encontré la tabla"):
            reportes.extraer_reportes([("a.pdf", BytesIO())])

    def test_real_attendance_report_if_available(self):
        pdfs = sorted(DATOS.glob("reporteInasistencia*.pdf")) if DATOS.is_dir() else []
        if not pdfs:
            self.skipTest("No hay reportes reales en datos/ (están fuera de git por privacidad).")
        with open(pdfs[0], "rb") as archivo:
            tipo, datos = extraccion.leer_reporte(archivo)
        self.assertEqual(tipo, "inasistencia")
        registros, avisos = registros_desde_pdf(datos["estudiantes"], datos["semanas"])
        self.assertEqual(len(registros), len(datos["estudiantes"]))
        for _, _, semanas, total, porcentaje in registros:
            self.assertEqual(len(semanas), len(datos["semanas"]))
            self.assertEqual(sum(semanas.values()), total)  # las semanas cuadran con el TOTAL
            self.assertTrue(porcentaje is None or 0 <= porcentaje <= 100)
        self.assertEqual(avisos, [])


class ProcesarTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE programa (id_programa INTEGER PRIMARY KEY, nombre TEXT);
            CREATE TABLE periodo (id_periodo INTEGER PRIMARY KEY, anio INTEGER, numero INTEGER, nombre TEXT);
            CREATE TABLE asignatura (id_asignatura INTEGER PRIMARY KEY, nombre TEXT, semestre INTEGER,
                id_programa INTEGER);
            CREATE TABLE grupo (id_grupo INTEGER PRIMARY KEY, cod_grupo TEXT, nombre TEXT,
                id_periodo INTEGER, id_asignatura INTEGER);
            CREATE TABLE estudiante (id_estudiante INTEGER PRIMARY KEY, cod_estudiante TEXT UNIQUE,
                id_programa INTEGER, nombre TEXT, correo TEXT);
            CREATE TABLE matricula (id_matricula INTEGER PRIMARY KEY, id_grupo INTEGER, id_estudiante INTEGER,
                porcentaje_inasistencia NUMERIC, UNIQUE (id_grupo, id_estudiante));
            CREATE TABLE calificacion (id_calificacion INTEGER PRIMARY KEY, id_matricula INTEGER,
                id_corte INTEGER, nota NUMERIC, UNIQUE (id_matricula, id_corte));
            CREATE TABLE inasistencia (id_inasistencia INTEGER PRIMARY KEY, id_matricula INTEGER,
                semana INTEGER, cantidad INTEGER, UNIQUE (id_matricula, semana));
            INSERT INTO programa VALUES (2, 'Ingeniería de Datos');
            INSERT INTO periodo VALUES (1, 2026, 2, '2026-2');
            INSERT INTO asignatura VALUES (1, 'Estructura de Datos', 3, 2);
            INSERT INTO grupo VALUES (1, 'G01', 'Grupo A', 1, 1);
            INSERT INTO estudiante VALUES (10, '20260000001', 2, 'Ana Pérez', 'ana@test.co');
        """)
        self.addCleanup(self.db.close)
        parche = patch("riskmap.database.conectar", return_value=Conexion(self.db))
        parche.start()
        self.addCleanup(parche.stop)

    def contar(self, tabla):
        return self.db.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]

    def extraido(self):
        return {"calificaciones": NOTAS, "inasistencia": INASISTENCIA}

    def test_preview_runs_everything_and_saves_nothing(self):
        resultado = reportes.procesar(self.extraido(), 1, 2, guardar=False)
        self.assertEqual(resultado["resumen"]["estudiantes"],
                         {"nuevos": 4, "sin_correo": 1, "correos_completados": 0, "vinculados": 5, "ya_en_grupo": 0})
        self.assertEqual(resultado["resumen"]["calificaciones"], {"creados": 2, "actualizados": 0, "notas": 2})
        self.assertEqual(resultado["resumen"]["inasistencia"], {"estudiantes": 4, "semanas": 8, "omitidos": 0})
        self.assertEqual((resultado["grupo"]["cod_grupo"], resultado["grupo"]["semestre"], resultado["programa"]),
                         ("G01", 3, "Ingeniería de Datos"))
        for tabla, filas in [("estudiante", 1), ("matricula", 0), ("calificacion", 0), ("inasistencia", 0)]:
            self.assertEqual(self.contar(tabla), filas, tabla)

        por_codigo = {e["codigo"]: e for e in resultado["estudiantes"]}
        self.assertEqual(por_codigo["20260000001"]["estado"], "vinculado")
        self.assertEqual(por_codigo["20260000001"]["notas"], {"P1": "4.5"})  # P2 en 0 para todos: sin calificar
        self.assertEqual((por_codigo["20260000001"]["semanas_guardadas"], por_codigo["20260000001"]["porcentaje"]),
                         (2, 6.0))
        self.assertEqual(por_codigo["20260000002"]["estado"], "nuevo")
        # Solo viene en inasistencia: se crea sin correo y sus faltas sí se guardan.
        self.assertEqual(por_codigo["20260000099"]["estado"], "nuevo_sin_correo")
        self.assertEqual(por_codigo["20260000099"]["semanas_guardadas"], 2)
        self.assertEqual(resultado["semanas"], 2)
        texto = "\n".join(resultado["avisos"])
        self.assertIn("P2: viene en 0 para todos", texto)
        self.assertIn("1 estudiante(s) nuevo(s) se crean sin correo", texto)
        self.assertTrue(resultado["hay_cambios"])
        self.assertNotIn("no está vinculado al grupo", texto)  # el estudiante sin correo no se avisa dos veces

    def test_confirm_saves_students_links_grades_and_absences(self):
        reportes.procesar(self.extraido(), 1, 2, guardar=True)
        self.assertEqual([tuple(f) for f in self.db.execute(
            "SELECT cod_estudiante, id_programa, nombre, correo FROM estudiante ORDER BY cod_estudiante")],
            [("20260000001", 2, "Ana Pérez", "ana@test.co"), ("20260000002", 2, "LUIS GOMEZ", "luis@test.co"),
             ("20260000003", 2, "MARIA ROJAS", "maria@test.co"), ("20260000004", 2, "PEDRO DIAZ", "pedro@test.co"),
             ("20260000099", 2, "SOLO INASISTENCIA", None)])
        self.assertEqual(self.contar("matricula"), 5)
        self.assertEqual([tuple(f) for f in self.db.execute("""
            SELECT e.cod_estudiante, c.id_corte, c.nota FROM calificacion c
            JOIN matricula m ON m.id_matricula = c.id_matricula
            JOIN estudiante e ON e.id_estudiante = m.id_estudiante ORDER BY 1, 2""")],
            [("20260000001", 1, 4.5), ("20260000002", 1, 3)])  # P2 en 0 para todos: sin fila
        semanas = """SELECT e.cod_estudiante, i.semana, i.cantidad FROM inasistencia i
                     JOIN matricula m ON m.id_matricula = i.id_matricula
                     JOIN estudiante e ON e.id_estudiante = m.id_estudiante ORDER BY 1, 2"""
        self.assertEqual([tuple(f) for f in self.db.execute(semanas)],
                         [("20260000001", 1, 1), ("20260000001", 2, 2), ("20260000002", 1, 0),
                          ("20260000002", 2, 0), ("20260000003", 1, 1), ("20260000003", 2, 0),
                          ("20260000099", 1, 1), ("20260000099", 2, 0)])
        self.assertEqual(self.db.execute("SELECT porcentaje_inasistencia FROM matricula m JOIN estudiante e "
                                         "ON e.id_estudiante = m.id_estudiante WHERE e.cod_estudiante = '20260000001'")
                         .fetchone()[0], 6)

        # Un reporte más reciente (acumulado) reemplaza las semanas y ya no crea estudiantes.
        segundo = inasistencia(("20260000001", "ANA PEREZ", [1, 1, 3], 5))
        resultado = reportes.procesar({"calificaciones": None, "inasistencia": segundo}, 1, 2, guardar=True)
        self.assertEqual(resultado["resumen"]["estudiantes"],
                         {"nuevos": 0, "sin_correo": 0, "correos_completados": 0, "vinculados": 0, "ya_en_grupo": 1})
        self.assertEqual([tuple(f) for f in self.db.execute(semanas)][:2],
                         [("20260000001", 1, 2), ("20260000001", 2, 3)])

        # Solo inasistencia de estudiantes sin registrar: se crean sin correo, con un aviso agrupado.
        nadie = inasistencia(("20260000097", "A", [], 0), ("20260000098", "B", [], 0))
        resultado = reportes.procesar({"calificaciones": None, "inasistencia": nadie}, 1, 2)
        self.assertEqual(len(resultado["avisos"]), 1)
        self.assertIn("2 estudiante(s) nuevo(s) se crean sin correo", resultado["avisos"][0])
        self.assertTrue(resultado["hay_cambios"])

    def test_invalid_context_or_data_saves_nothing(self):
        casos = [((self.extraido(), 99, 2), "grupo"),
                 ((self.extraido(), 1, 99), "programa"),
                 (({"calificaciones": None, "inasistencia": None}, 1, 2), "No hay reportes"),
                 (({"calificaciones": notas(("20260000005", "X", "", "4.0", "", "")), "inasistencia": None},
                   1, 2), "incompletos"),
                 (({"calificaciones": notas(("20260000005", "X", "x@test.co", "7.0", "", "")),
                    "inasistencia": None}, 1, 2), "entre")]
        for argumentos, mensaje in casos:
            with self.subTest(mensaje=mensaje), self.assertRaisesRegex(ValueError, mensaje):
                reportes.procesar(*argumentos, guardar=True)
        self.assertEqual((self.contar("estudiante"), self.contar("matricula")), (1, 0))

    def test_confirmed_import_is_logged_with_its_account(self):
        self.db.executescript("""CREATE TABLE importacion (id_importacion INTEGER PRIMARY KEY, id_grupo INTEGER,
            id_usuario INTEGER, archivo_notas TEXT, archivo_inasistencia TEXT, estudiantes_nuevos INTEGER,
            estudiantes_vinculados INTEGER, notas_guardadas INTEGER, semanas_guardadas INTEGER);""")
        reportes.procesar(self.extraido(), 1, 2, guardar=False, id_usuario=7)  # la vista previa no se anota
        self.assertEqual(self.contar("importacion"), 0)
        resultado = reportes.procesar(self.extraido(), 1, 2, guardar=True, id_usuario=7)
        fila = self.db.execute("SELECT * FROM importacion").fetchone()
        resumen = resultado["resumen"]
        self.assertEqual((fila["id_grupo"], fila["id_usuario"], fila["archivo_notas"], fila["archivo_inasistencia"]),
                         (1, 7, NOTAS["archivo"], INASISTENCIA["archivo"]))
        self.assertEqual((fila["estudiantes_nuevos"], fila["notas_guardadas"], fila["semanas_guardadas"]),
                         (resumen["estudiantes"]["nuevos"], resumen["calificaciones"]["notas"],
                          resumen["inasistencia"]["semanas"]))

    def test_database_error_rolls_back_everything(self):
        self.db.executescript("""CREATE TRIGGER fallar BEFORE INSERT ON inasistencia
            WHEN NEW.semana = 2 BEGIN SELECT RAISE(ABORT, 'Error de prueba'); END;""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "Error de prueba"):
            reportes.procesar(self.extraido(), 1, 2, guardar=True)
        for tabla, filas in [("estudiante", 1), ("matricula", 0), ("calificacion", 0), ("inasistencia", 0)]:
            self.assertEqual(self.contar(tabla), filas, tabla)


class TemporalTests(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.instancia = carpeta.name

    def test_save_read_delete_and_expire(self):
        token = reportes.guardar_temporal(self.instancia, {"calificaciones": NOTAS, "inasistencia": None})
        self.assertEqual(reportes.leer_temporal(self.instancia, token)["calificaciones"], NOTAS)
        reportes.borrar_temporal(self.instancia, token)
        with self.assertRaisesRegex(ValueError, "venció o ya se usó"):
            reportes.leer_temporal(self.instancia, token)

        token = reportes.guardar_temporal(self.instancia, {})
        ruta = Path(self.instancia) / "importaciones" / f"{token}.json"
        viejo = time.time() - reportes.VIGENCIA_SEGUNDOS - 10
        os.utime(ruta, (viejo, viejo))
        with self.assertRaisesRegex(ValueError, "venció"):
            reportes.leer_temporal(self.instancia, token)
        self.assertFalse(ruta.exists())

    def test_rejects_tokens_that_are_not_safe_file_names(self):
        for token in ("../secret_key", "", None, "a" * 10):
            with self.subTest(token=token), self.assertRaisesRegex(ValueError, "no es válida"):
                reportes.leer_temporal(self.instancia, token)


RESULTADO = {"grupo": {"cod_grupo": "G01", "nombre": "Grupo A", "asignatura": "Estructura de Datos",
                       "semestre": 3, "periodo": "2026-2"},
             "programa": "Ingeniería de Datos", "semanas": 2,
             "archivos": {"calificaciones": "notas.pdf", "inasistencia": "inasistencia.pdf"},
             "resumen": {"estudiantes": {"nuevos": 1, "vinculados": 2, "ya_en_grupo": 0},
                         "calificaciones": {"creados": 1, "actualizados": 0, "notas": 2},
                         "inasistencia": {"estudiantes": 2, "semanas": 4, "omitidos": 0}},
             "avisos": ["20260000099: aviso de prueba"], "hay_cambios": True,
             "estudiantes": [{"codigo": "20260000001", "nombre": "ANA PEREZ", "estado": "nuevo",
                              "notas": {"P1": "4.5"}, "total_faltas": 3, "pct": 0.06,
                              "porcentaje": 6.0, "semanas_guardadas": 2}]}


class RutasImportacionTests(unittest.TestCase):
    def setUp(self):
        sesion = patch("riskmap.auth.cuenta_actual", side_effect=lambda usuario: usuario)
        sesion.start()
        self.addCleanup(sesion.stop)
        # El inicio y el módulo de administración consultan cifras a la base: aquí se aíslan.
        for objetivo, valor in (("riskmap.routes.main.cifras_de_la_cuenta", None),
                                ("riskmap.routes.admin.contar_registros", {})):
            parche = patch(objetivo, return_value=valor)
            parche.start()
            self.addCleanup(parche.stop)
        self.app = create_app()
        self.app.config.update(TESTING=True, SECRET_KEY="pruebas")
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.app.instance_path = carpeta.name
        self.client = self.app.test_client()
        # El docente solo importa en sus grupos: por omisión, el grupo del formulario es suyo.
        for objetivo in ("riskmap.database.conectar", "riskmap.routes.importacion.obtener_grupo_docente"):
            parche = patch(objetivo)
            parche.start()
            self.addCleanup(parche.stop)

    def login(self, rol="docente"):
        with self.client.session_transaction() as session:
            session["usuario"] = {"id_usuario": 7, "rol": rol, "nombre": "Prueba"}

    def flashes(self):
        with self.client.session_transaction() as session:
            return [mensaje for _, mensaje in session.get("_flashes", [])]

    def pendiente(self):
        with self.client.session_transaction() as session:
            return session.get("importacion")

    def subir(self, **datos):
        formulario = {"id_grupo": "1", "id_programa": "2",
                      "reportes": [(BytesIO(b"%PDF-1.4"), "notas.pdf")]}
        formulario.update(datos)
        return self.client.post("/importar-reportes/previsualizar", data=formulario)

    def test_all_endpoints_are_for_teachers_only(self):
        rutas = [("get", "/importar-reportes"), ("post", "/importar-reportes/previsualizar"),
                 ("get", "/importar-reportes/previa"), ("get", "/importar-reportes/excel"),
                 ("post", "/importar-reportes/confirmar"), ("post", "/importar-reportes/cancelar")]
        for rol, estado in [(None, 302), ("director_programa", 403), ("administrador", 403)]:
            if rol:
                self.login(rol)
            for metodo, ruta in rutas:
                with self.subTest(rol=rol, ruta=ruta):
                    self.assertEqual(getattr(self.client, metodo)(ruta).status_code, estado)

    @patch("riskmap.database.conectar")
    def test_form_shows_context_and_drop_zone(self, conectar):
        self.login()
        conectar.return_value.cursor.return_value.fetchone.return_value = {"version": 7}  # estructura vigente
        conectar.return_value.cursor.return_value.fetchall.side_effect = [
            [{"id_grupo": 1, "cod_grupo": "G01", "nombre": "Grupo A", "asignatura": "Estructura de Datos",
              "semestre": 3, "id_programa": 2, "periodo": "2026-2"}],
            [{"id_programa": 2, "nombre": "Ingeniería de Datos"}]]
        html = self.client.get("/importar-reportes").get_data(as_text=True)
        for texto in ('multipart/form-data', 'name="reportes"', 'multiple', 'zona-arrastre', 'js/importar.js',
                      'G01 · Estructura de Datos · semestre 3 · 2026-2', 'data-programa="2"',
                      'Ingeniería de Datos', '/importar-reportes/previsualizar'):
            self.assertIn(texto, html)
        self.assertIn('href="/docente/grupos"', html)
        self.assertIn("/importar-reportes", self.client.get("/").get_data(as_text=True))
        self.assertEqual(self.client.get("/static/js/importar.js").status_code, 200)
        self.assertNotIn("Todavía no puedes importar", html)

    @patch("riskmap.database.conectar")
    def test_empty_database_tells_the_teacher_what_to_ask_for(self, conectar):
        self.login()
        conectar.return_value.cursor.return_value.fetchone.return_value = {"version": 7}  # estructura vigente
        conectar.return_value.cursor.return_value.fetchall.side_effect = [[], []]
        html = self.client.get("/importar-reportes").get_data(as_text=True)
        for texto in ("no hay grupos ni programas registrados", "No hay grupos registrados",
                      "Pide al administrador que cree tus grupos"):
            self.assertIn(texto, html)
        self.assertNotIn('href="/admin/', html)
        self.assertRegex(html, r'<button type="submit" id="boton-importar"\s+disabled')

    @patch("riskmap.routes.importacion.reportes.extraer_reportes")
    def test_upload_stores_preview_and_redirects(self, extraer):
        self.login()
        recibidos = []

        def extraer_falso(archivos):
            recibidos.extend((nombre, flujo.read()) for nombre, flujo in archivos)
            return {"calificaciones": NOTAS, "inasistencia": None}

        extraer.side_effect = extraer_falso
        respuesta = self.subir()
        self.assertEqual(respuesta.location, "/importar-reportes/previa")
        self.assertEqual(recibidos, [("notas.pdf", b"%PDF-1.4")])
        pendiente = self.pendiente()
        self.assertEqual({k: pendiente[k] for k in ("id_grupo", "id_programa")}, {"id_grupo": 1, "id_programa": 2})
        self.assertNotIn("corte", pendiente)
        self.assertEqual(reportes.leer_temporal(self.app.instance_path, pendiente["token"])["calificaciones"], NOTAS)

        # Una nueva subida reemplaza la vista previa anterior.
        self.subir()
        self.assertFalse((Path(self.app.instance_path) / "importaciones" / f"{pendiente['token']}.json").exists())

    @patch("riskmap.routes.importacion.reportes.extraer_reportes")
    def test_upload_errors_keep_user_on_form(self, extraer):
        self.login()
        extraer.return_value = {"calificaciones": None, "inasistencia": INASISTENCIA}
        casos = [({"id_grupo": "x"}, "grupo y un programa válidos"),
                 ({"id_programa": ""}, "grupo y un programa válidos")]
        for datos, mensaje in casos:
            with self.subTest(mensaje=mensaje):
                respuesta = self.subir(**datos)
                self.assertEqual(respuesta.location, "/importar-reportes")
                self.assertIn(mensaje, self.flashes()[-1])
                self.assertIsNone(self.pendiente())
        extraer.side_effect = ValueError("«x.pdf»: no es un archivo PDF.")
        self.subir()
        self.assertIn("no es un archivo PDF", self.flashes()[-1])

    @patch("riskmap.routes.importacion.reportes.procesar")
    @patch("riskmap.routes.importacion.reportes.extraer_reportes")
    def test_preview_confirm_and_cancel(self, extraer, procesar):
        self.login()
        extraer.return_value = {"calificaciones": NOTAS, "inasistencia": INASISTENCIA}
        procesar.return_value = RESULTADO
        self.subir()
        token = self.pendiente()["token"]
        html = self.client.get("/importar-reportes/previa").get_data(as_text=True)
        self.assertEqual(procesar.call_args.args[1:], (1, 2))
        self.assertFalse(procesar.call_args.kwargs["guardar"])
        for texto in ("Todavía no se ha guardado nada", "20260000001", "ANA PEREZ", "4.5", "6 %",
                      "20260000099: aviso de prueba", "Guardar en la base de datos",
                      "/importar-reportes/confirmar", "/importar-reportes/cancelar", "Nuevo"):
            self.assertIn(texto, html)

        respuesta = self.client.post("/importar-reportes/confirmar")
        self.assertEqual(respuesta.location, "/importar-reportes")
        self.assertTrue(procesar.call_args.kwargs["guardar"])
        self.assertIn("Importación guardada en el grupo G01: 1 estudiantes nuevos, 2 vinculados al grupo, "
                      "2 notas guardadas, inasistencia de 2 estudiantes (4 semanas).", self.flashes())
        self.assertIsNone(self.pendiente())
        self.assertFalse((Path(self.app.instance_path) / "importaciones" / f"{token}.json").exists())
        # Confirmar dos veces no vuelve a guardar.
        procesar.reset_mock()
        self.client.post("/importar-reportes/confirmar")
        procesar.assert_not_called()
        self.assertIn("ya se guardó", self.flashes()[-1])

        self.subir()
        token = self.pendiente()["token"]
        self.client.post("/importar-reportes/cancelar")
        self.assertIsNone(self.pendiente())
        self.assertFalse((Path(self.app.instance_path) / "importaciones" / f"{token}.json").exists())
        self.assertEqual(self.client.get("/importar-reportes/previa").location, "/importar-reportes")

    @patch("riskmap.routes.importacion.reportes.procesar")
    @patch("riskmap.routes.importacion.reportes.extraer_reportes")
    def test_preview_offers_the_pdfs_converted_to_excel(self, extraer, procesar):
        self.login()
        extraer.return_value = {"calificaciones": NOTAS, "inasistencia": INASISTENCIA}
        procesar.return_value = RESULTADO
        self.assertEqual(self.client.get("/importar-reportes/excel").location, "/importar-reportes")  # sin subir nada
        self.subir()
        self.assertIn("/importar-reportes/excel", self.client.get("/importar-reportes/previa").get_data(as_text=True))
        respuesta = self.client.get("/importar-reportes/excel")
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("spreadsheetml", respuesta.mimetype)
        self.assertIn("attachment", respuesta.headers["Content-Disposition"])
        libro = openpyxl.load_workbook(BytesIO(respuesta.data))
        self.assertEqual(libro.sheetnames, ["Calificaciones", "Inasistencia"])
        self.assertIsNotNone(self.pendiente())  # descargar no consume la vista previa

    def test_excel_keeps_the_pdf_columns_so_it_can_be_loaded_again(self):
        libro = openpyxl.load_workbook(reportes.generar_excel({"calificaciones": NOTAS, "inasistencia": INASISTENCIA}))
        hoja = libro["Calificaciones"]
        filas = [list(fila) for fila in hoja.iter_rows(values_only=True)]
        self.assertEqual(filas[0], ENCABEZADO)
        self.assertEqual(filas[1][1:3], ["20260000001", "ANA PEREZ"])
        self.assertEqual(filas[1][4], 4.5)  # las notas quedan como números
        # El Excel generado lo acepta tal cual la carga de calificaciones del docente.
        registros, _, _ = interpretar_calificaciones(filas, permitir_vacio=True)
        self.assertEqual(registros, interpretar_calificaciones(NOTAS["filas"], permitir_vacio=True)[0])
        inas = [list(fila) for fila in libro["Inasistencia"].iter_rows(values_only=True)]
        self.assertEqual(inas[0][:2], ["Código", "Estudiante"])
        self.assertEqual(inas[0][-2:], ["Total faltas", "% inasistencia"])
        self.assertEqual(len(inas) - 1, len(INASISTENCIA["estudiantes"]))
        with self.assertRaises(ValueError):
            reportes.generar_excel({"calificaciones": None, "inasistencia": None})

    @patch("riskmap.routes.importacion.reportes.procesar")
    @patch("riskmap.routes.importacion.reportes.extraer_reportes")
    def test_preview_with_invalid_data_is_discarded(self, extraer, procesar):
        self.login()
        extraer.return_value = {"calificaciones": NOTAS, "inasistencia": None}
        procesar.side_effect = ValueError("El grupo seleccionado no existe.")
        self.subir()
        respuesta = self.client.get("/importar-reportes/previa")
        self.assertEqual(respuesta.location, "/importar-reportes")
        self.assertIn("El grupo seleccionado no existe.", self.flashes()[-1])
        self.assertIsNone(self.pendiente())

    @patch("riskmap.database.conectar")
    def test_teacher_sees_only_own_groups(self, conectar):
        self.login("docente")
        conectar.return_value.cursor.return_value.fetchone.return_value = {"version": 7}  # estructura vigente
        cursor = conectar.return_value.cursor.return_value
        cursor.fetchall.side_effect = [
            [{"id_grupo": 1, "cod_grupo": "G01", "nombre": "Grupo A", "asignatura": "Estructura de Datos",
              "semestre": 3, "id_programa": 2, "periodo": "2026-2"}],
            [{"id_programa": 2, "nombre": "Ingeniería de Datos"}]]
        html = self.client.get("/importar-reportes?id_grupo=1").get_data(as_text=True)
        consulta, parametros = cursor.execute.call_args_list[1].args
        self.assertIn("d.id_usuario = %s", consulta)  # el selector solo trae los grupos del docente
        self.assertEqual(parametros, (7,))
        self.assertRegex(html, r'<option value="1" data-programa="2"\s+selected>')
        self.assertIn('href="/docente/grupos"', html)
        self.assertNotIn('href="/admin"', html)

    @patch("riskmap.routes.importacion.reportes.procesar")
    @patch("riskmap.routes.importacion.reportes.extraer_reportes")
    @patch("riskmap.routes.importacion.obtener_grupo_docente")
    @patch("riskmap.database.conectar")
    def test_teacher_cannot_import_into_other_groups(self, conectar, obtener, extraer, procesar):
        self.login("docente")
        extraer.return_value = {"calificaciones": NOTAS, "inasistencia": None}
        procesar.return_value = RESULTADO
        # Grupo propio: se comprueba la asignación y la importación sigue.
        self.assertEqual(self.subir().location, "/importar-reportes/previa")
        self.assertEqual(obtener.call_args.args[1:], (7, 1))
        self.assertEqual(self.client.get("/importar-reportes/previa").status_code, 200)
        # Si deja de tener el grupo (o manipula el formulario), todo responde 403 y no se guarda nada.
        obtener.side_effect = PermissionError("no asignado")
        procesar.reset_mock()
        self.assertEqual(self.subir(id_grupo="5").status_code, 403)
        self.assertEqual(self.client.get("/importar-reportes/previa").status_code, 403)
        self.assertEqual(self.client.post("/importar-reportes/confirmar").status_code, 403)
        procesar.assert_not_called()

    @patch("riskmap.routes.importacion.reportes.procesar")
    @patch("riskmap.routes.importacion.reportes.extraer_reportes")
    @patch("riskmap.routes.importacion.obtener_grupo_docente")
    def test_database_down_shows_a_message_and_keeps_the_preview(self, obtener, extraer, procesar):
        self.login()
        extraer.return_value = {"calificaciones": NOTAS, "inasistencia": None}
        self.subir()
        token = self.pendiente()["token"]
        # Antes, la verificación del grupo quedaba fuera del try y respondía 500.
        obtener.side_effect = mysql.connector.InterfaceError(msg="Can't connect to MySQL server", errno=2003)
        for metodo, ruta in [("get", "/importar-reportes/previa"), ("get", "/importar-reportes/excel"),
                             ("post", "/importar-reportes/confirmar")]:
            with self.subTest(ruta=ruta):
                respuesta = getattr(self.client, metodo)(ruta)
                self.assertEqual(respuesta.status_code, 302)
                self.assertNotIn("Can't connect", self.flashes()[-1])
                self.assertEqual(self.pendiente()["token"], token)  # se puede reintentar
        # Si el fallo de la base ocurre al guardar, también se conserva y se vuelve a la vista previa.
        obtener.side_effect = None
        procesar.side_effect = mysql.connector.OperationalError(msg="Lost connection", errno=2013)
        respuesta = self.client.post("/importar-reportes/confirmar")
        self.assertEqual(respuesta.location, "/importar-reportes/previa")
        self.assertIn("No se guardó nada", self.flashes()[-1])
        self.assertNotIn("Lost connection", self.flashes()[-1])
        self.assertEqual(self.pendiente()["token"], token)

    @patch("riskmap.routes.importacion.reportes.procesar")
    def test_confirm_requires_csrf_token(self, procesar):
        self.app.config["CSRF_ENABLED"] = True
        self.login()
        self.assertEqual(self.client.post("/importar-reportes/confirmar").status_code, 400)
        self.assertEqual(self.client.post("/importar-reportes/cancelar").status_code, 400)
        procesar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
