"""Mapa de riesgo (Director y docente) y grupos del docente: permisos y vistas (sin MySQL)."""

import unittest
from unittest.mock import patch

from riskmap import create_app
from riskmap.services import alertas

from riskmap.routes.riesgo import alertas as alertas_routes
from test_alertas import NIVELES, REGLAS, fila

PROGRAMAS = [{"id_programa": 1, "nombre": "Ingeniería de Datos"}, {"id_programa": 2, "nombre": "Ingeniería de Sistemas"}]
PERIODOS = [{"id_periodo": 9, "nombre": "2026-2"}, {"id_periodo": 8, "nombre": "2026-1"}]
FILAS = [
    fila("2001", notas=(2.0, 1.5), inasistencia=25, asignatura=1, semestre=1, nombre="ANA PRUEBA"),      # 90 rojo
    fila("2001", notas=(3.2,), inasistencia=12, asignatura=2, semestre=2, nombre="ANA PRUEBA"),          # 35 amarillo
    fila("1002", notas=(4.5,), inasistencia=0, asignatura=1, semestre=1, nombre="LUIS PRUEBA"),          # 0 verde
    fila("3003", asignatura=2, semestre=2, nombre="SIN DATOS PRUEBA"),
]
RUTAS = ["/riesgo", "/riesgo/semestre/1", "/riesgo/asignatura/1", "/riesgo/estudiante/2001",
         "/riesgo/priorizacion"]


class Base(unittest.TestCase):
    def setUp(self):
        sesion = patch("riskmap.auth.cuenta_actual", side_effect=lambda usuario: usuario)
        sesion.start()
        self.addCleanup(sesion.stop)
        self.app = create_app()
        self.app.config.update(TESTING=True, SECRET_KEY="pruebas")
        self.client = self.app.test_client()

    def login(self, rol, id_programa=None):
        with self.client.session_transaction() as session:
            session.clear()
            session["usuario"] = {"id_usuario": 7, "nombre": "Prueba", "correo": "prueba@usb.test",
                                  "rol": rol, "id_programa": id_programa}

    def flashes(self):
        with self.client.session_transaction() as session:
            return [mensaje for _, mensaje in session.get("_flashes", [])]

    def html(self, ruta, estado=200):
        respuesta = self.client.get(ruta)
        self.assertEqual(respuesta.status_code, estado, ruta)
        return respuesta.get_data(as_text=True)


class MapaRiesgoTests(Base):
    def setUp(self):
        super().setUp()
        self.consultas, self.docentes = [], []

        def consultar(cursor, id_periodo=None, id_programa=None, id_usuario_docente=None, **otros):
            self.consultas.append((id_periodo, id_programa))
            self.docentes.append(id_usuario_docente)  # None = todo el programa; un id = solo sus grupos
            return FILAS if id_programa == 1 else []

        for nombre, valor in [("listar_programas", lambda cursor, id_usuario_docente=None, id_programa=None:
                               [p for p in PROGRAMAS if id_programa in (None, p["id_programa"])]), ("listar_periodos", lambda cursor: PERIODOS),
                              ("cargar_reglas", lambda cursor: (REGLAS, NIVELES)), ("consultar_resumen", consultar)]:
            parche = patch(f"riskmap.routes.riesgo.alertas.{nombre}", side_effect=valor)
            parche.start()
            self.addCleanup(parche.stop)
        parche = patch("riskmap.database.conectar")
        parche.start()
        self.addCleanup(parche.stop)

    def test_only_director_and_teacher_can_open_the_map(self):
        for ruta in RUTAS + ["/riesgo/buscar?codigo=2001"]:
            self.assertEqual(self.client.get(ruta).status_code, 302, ruta)  # sin sesión: al login
        self.login("administrador")  # el administrador no ve el mapa
        for ruta in RUTAS + ["/riesgo/buscar?codigo=2001"]:
            self.assertEqual(self.client.get(ruta).status_code, 403, ruta)
        for rol in ("director_programa", "docente"):
            self.login(rol, id_programa=1)
            for ruta in RUTAS:
                with self.subTest(rol=rol, ruta=ruta):
                    self.html(ruta)

    def test_director_is_limited_to_own_program(self):
        self.login("director_programa", id_programa=1)
        html = self.html("/riesgo")
        self.assertEqual(self.consultas[-1], (9, 1))  # su programa y el periodo más reciente
        self.assertIsNone(self.docentes[-1])  # el Director ve todo su programa, no solo unos grupos
        self.assertNotIn("Ingeniería de Sistemas", html)  # no puede elegir otro programa
        # Se consulta solo su programa, en vez de traerlos todos y filtrar en Python.
        self.assertEqual(alertas_routes.listar_programas.call_args.kwargs, {"id_programa": 1})
        self.assertEqual(self.client.get("/riesgo?programa=2").status_code, 404)
        self.assertEqual(self.client.get("/riesgo/priorizacion?programa=2").status_code, 404)
        self.html("/riesgo?programa=1&periodo=8")
        self.assertEqual(self.consultas[-1], (8, 1))
        # El Director solo consulta: no importa ni administra.
        for ruta in ("/importar-reportes", "/admin", "/docente/grupos"):
            self.assertEqual(self.client.get(ruta).status_code, 403, ruta)

    def test_teacher_map_is_limited_to_own_groups(self):
        self.login("docente")
        html = self.html("/riesgo")
        self.assertEqual(self.consultas[-1], (9, 1))
        self.assertEqual(self.docentes[-1], 7)  # solo los grupos de su cuenta
        for texto in ("Ingeniería de Sistemas", 'name="programa"', 'name="periodo"'):
            self.assertIn(texto, html)
        html = self.html("/riesgo?programa=2")
        self.assertEqual(self.consultas[-1], (9, 2))
        self.assertIn("no tiene matrículas en el periodo", html)
        for ruta in ("/riesgo?programa=99", "/riesgo?periodo=99", "/riesgo?programa=x"):
            self.assertEqual(self.client.get(ruta).status_code, 404, ruta)

    def test_program_view_shows_distribution_and_semester_map(self):
        self.login("director_programa", id_programa=1)
        html = self.html("/riesgo")
        for texto in ("Mapa de riesgo académico", "Ingeniería de Datos · periodo 2026-2", "estudiantes analizados",
                      "Mapa por semestre", 'href="/riesgo/semestre/1?programa=1&amp;periodo=9"',
                      'href="/riesgo/semestre/2?programa=1&amp;periodo=9"', "Casos para revisar primero",
                      'href="/riesgo/estudiante/2001?programa=1&amp;periodo=9"', 'action="/riesgo/buscar"',
                      "No son diagnósticos"):
            self.assertIn(texto, html)
        # 3 estudiantes: Ana (global rojo), Luis (verde) y uno sin datos.
        self.assertRegex(html, r'aria-label="1 atención prioritaria, 0 requiere atención, 1 bajo / normal, 1 sin datos"')
        self.assertLess(html.index("ANA PRUEBA"), html.index("LUIS PRUEBA"))  # por prioridad

    def test_semester_and_subject_views(self):
        self.login("docente")
        html = self.html("/riesgo/semestre/1")
        for texto in ("Semestre 1", "Asignatura 1", 'href="/riesgo/asignatura/1?programa=1&amp;periodo=9"'):
            self.assertIn(texto, html)
        self.assertNotIn("Asignatura 2", html)
        self.assertIn("no tiene matrículas", self.html("/riesgo/semestre/7"))

        html = self.html("/riesgo/asignatura/1")
        for texto in ("Estudiantes por prioridad", "ANA PRUEBA", "LUIS PRUEBA", "Atención prioritaria",
                      '<span class="motivo">Calificación</span>', '<span class="motivo">Inasistencia</span>',
                      '<span class="motivo">Tendencia</span>', "25 %"):
            self.assertIn(texto, html)
        for texto in ("Puntaje", "+40", "+30", "+20"):  # el mapa no muestra puntajes (observación de la revisión)
            self.assertNotIn(texto, html)
        self.assertLess(html.index("ANA PRUEBA"), html.index("LUIS PRUEBA"))
        self.assertEqual(self.client.get("/riesgo/asignatura/99").status_code, 404)

    def test_student_file_search_and_queue(self):
        self.login("director_programa", id_programa=1)
        html = self.html("/riesgo/estudiante/2001")
        for texto in ("ANA PRUEBA", "Código 2001", "Asignatura 1", "Asignatura 2",
                      "Por qué tiene ese nivel", "Nota menor que 3,0", "Notas descendentes", "1 en rojo"):
            self.assertIn(texto, html)
        for texto in ("puntaje", "Puntaje", "puntos"):
            self.assertNotIn(texto, html)
        self.assertEqual(self.client.get("/riesgo/estudiante/9999").status_code, 404)

        encontrado = self.client.get("/riesgo/buscar?codigo= 1002 ")
        self.assertEqual(encontrado.location, "/riesgo/estudiante/1002?programa=1&periodo=9")
        ausente = self.client.get("/riesgo/buscar?codigo=555")
        self.assertEqual(ausente.location, "/riesgo?programa=1&periodo=9")
        self.assertIn("No hay ningún estudiante con el código «555»", self.flashes()[-1])

        html = self.html("/riesgo/priorizacion")
        self.assertIn("Cola de priorización", html)
        self.assertNotIn("Puntaje", html)
        posiciones = [html.index(nombre) for nombre in ("ANA PRUEBA", "LUIS PRUEBA", "SIN DATOS PRUEBA")]
        self.assertEqual(posiciones, sorted(posiciones))  # mayor puntaje primero, sin datos al final

    def test_empty_catalog_and_database_errors(self):
        self.login("docente")
        with patch("riskmap.routes.riesgo.alertas.listar_programas", return_value=[]):
            self.assertIn("Todavía no hay grupos tuyos registrados", self.html("/riesgo"))
            self.html("/riesgo/priorizacion")
        with patch("riskmap.database.conectar", side_effect=RuntimeError("sin conexión")):
            html = self.html("/riesgo", 503)
        self.assertIn("No se pudo consultar el mapa de riesgo", html)
        self.assertNotIn("sin conexión", html)


class GruposDocenteTests(Base):
    GRUPOS = [{"id_grupo": 1, "cod_grupo": "G1", "nombre": "Grupo A", "asignatura": "Asignatura 1", "periodo": "2026-2"},
              {"id_grupo": 2, "cod_grupo": "G2", "nombre": "Grupo B", "asignatura": "Asignatura 2", "periodo": "2026-2"}]

    def setUp(self):
        super().setUp()
        self.evaluadas = alertas.evaluar([f for f in FILAS if f["id_asignatura"] == 1], REGLAS, NIVELES)

    def test_only_teachers_see_their_groups(self):
        self.assertEqual(self.client.get("/docente/grupos").status_code, 302)
        for rol in ("administrador", "director_programa"):
            self.login(rol, id_programa=1)
            for ruta in ("/docente/grupos", "/docente/grupos/1"):
                self.assertEqual(self.client.get(ruta).status_code, 403, (rol, ruta))

    @patch("riskmap.routes.docente._riesgo_docente")
    @patch("riskmap.routes.docente.listar_grupos_docente")
    def test_group_list_shows_risk_counts(self, listar, riesgo):
        self.login("docente")
        listar.return_value = [dict(grupo) for grupo in self.GRUPOS]
        riesgo.return_value = (None, self.evaluadas)
        html = self.html("/docente/grupos")
        listar.assert_called_once_with(7)
        for texto in ("Mis grupos", 'href="/docente/grupos/1"', 'href="/importar-reportes?id_grupo=2"',
                      "1 atención prioritaria, 0 requiere atención, 1 bajo / normal, 0 sin datos", "Sin matrículas"):
            self.assertIn(texto, html)
        listar.return_value = []
        self.assertIn("Aún no tienes grupos asignados", self.html("/docente/grupos"))

    @patch("riskmap.routes.docente._riesgo_docente")
    def test_group_detail_orders_students_and_hides_the_full_file(self, riesgo):
        self.login("docente")
        riesgo.return_value = (self.GRUPOS[0], self.evaluadas)
        html = self.html("/docente/grupos/1")
        riesgo.assert_called_once_with(1)
        for texto in ("Asignatura 1 · grupo G1", "Estudiantes por prioridad", "ANA PRUEBA",
                      '<span class="motivo">Calificación</span>',
                      'href="/importar-reportes?id_grupo=1"', 'href="/docente/calificaciones?id_grupo=1"'):
            self.assertIn(texto, html)
        self.assertLess(html.index("ANA PRUEBA"), html.index("LUIS PRUEBA"))
        self.assertNotIn("/riesgo/estudiante", html)  # la ficha integral es del Director
        riesgo.side_effect = PermissionError("no asignado")
        self.assertEqual(self.client.get("/docente/grupos/5").status_code, 403)

    @patch("riskmap.database.conectar")
    @patch("riskmap.routes.docente.obtener_grupo_docente", side_effect=PermissionError("no asignado"))
    def test_assignment_is_checked_before_reading_the_group(self, obtener, conectar):
        self.login("docente")
        self.assertEqual(self.client.get("/docente/grupos/5").status_code, 403)
        self.assertEqual(obtener.call_args.args[1:], (7, 5))


if __name__ == "__main__":
    unittest.main()
