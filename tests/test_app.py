"""Regresiones de navegación, sesiones, recursos y CRUD sin tocar MySQL."""

import unittest
from unittest.mock import MagicMock, patch

import mysql.connector
from werkzeug.security import check_password_hash, generate_password_hash

from riskmap import create_app
from riskmap.constants import TABLAS


class PortalTests(unittest.TestCase):
    def setUp(self):
        # La sesión de prueba no está en MySQL: se acepta tal como está.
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
        self.client = self.app.test_client()

    def login_as(self, role):
        with self.client.session_transaction() as session:
            session["usuario"] = {
                "id_usuario": 1, "nombre": "Prueba", "correo": "prueba@usb.test",
                "rol": role, "id_programa": None,
            }

    @patch("riskmap.routes.auth.comprobar_esquema")
    def test_login_logo_and_static_files(self, ensure):
        response = self.client.get("/login")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('rel="icon"', html)
        self.assertIn("Universidad Simón Bolívar", html)
        for path in ("/static/images/logo-universidad.png", "/static/css/tokens.css", "/static/css/componentes.css"):
            with self.client.get(path) as asset:
                self.assertEqual(asset.status_code, 200)
                self.assertGreater(len(asset.data), 100)

    @patch("riskmap.routes.auth.comprobar_esquema", side_effect=mysql.connector.Error("Sin conexión"))
    def test_database_error_keeps_login_visible(self, ensure):
        response = self.client.get("/login")
        self.assertEqual(response.status_code, 503)
        html = response.get_data(as_text=True)
        self.assertIn("Iniciar sesión", html)
        self.assertIn("No se pudo conectar con la base de datos", html)
        # El detalle técnico del controlador va al registro, no a la pantalla.
        self.assertNotIn("Sin conexión", html)

    @patch("riskmap.routes.auth.comprobar_esquema")
    @patch("riskmap.database.conectar")
    def test_login_with_hashed_password_and_logout(self, connect, ensure):
        account = {
            "id_usuario": 1, "nombre": "Admin", "correo": "admin@usb.test",
            "rol": "administrador", "id_programa": None,
            "password_hash": generate_password_hash("clave-prueba"),
        }
        connect.return_value.cursor.return_value.fetchone.return_value = account
        invalid = self.client.post("/login", data={"correo": account["correo"], "clave": "incorrecta"})
        self.assertIn("Correo o contraseña incorrectos", invalid.get_data(as_text=True))
        response = self.client.post("/login", data={"correo": " ADMIN@USB.TEST ", "clave": "clave-prueba"})
        self.assertEqual(response.location, "/")
        with self.client.session_transaction() as session:
            self.assertEqual(session["usuario"]["rol"], "administrador")
            self.assertNotIn("password_hash", session["usuario"])
        # Cerrar sesión solo por POST: un enlace o una imagen de otra página no puede hacerlo.
        self.assertEqual(self.client.get("/logout").status_code, 405)
        with self.client.session_transaction() as session:
            self.assertIn("usuario", session)
        self.assertEqual(self.client.post("/logout").location, "/login")
        self.assertEqual(self.client.get("/admin").status_code, 302)

    @patch("riskmap.routes.auth.comprobar_esquema")
    def test_logout_requires_csrf_token(self, ensure):
        self.app.config["CSRF_ENABLED"] = True
        self.login_as("docente")
        html = self.client.get("/").get_data(as_text=True)
        self.assertIn('action="/logout"', html)
        self.assertEqual(self.client.post("/logout").status_code, 400)
        with self.client.session_transaction() as session:
            token = session["csrf_token"]
        self.assertEqual(self.client.post("/logout", data={"csrf_token": token}).location, "/login")
        with self.client.session_transaction() as session:
            self.assertNotIn("usuario", session)

    @patch("riskmap.routes.auth.comprobar_esquema")
    @patch("riskmap.database.conectar")
    def test_login_returns_to_internal_page_only(self, connect, ensure):
        connect.return_value.cursor.return_value.fetchone.return_value = {
            "id_usuario": 1, "nombre": "Admin", "correo": "admin@usb.test",
            "rol": "administrador", "id_programa": None,
            "password_hash": generate_password_hash("clave-prueba"),
        }
        datos = {"correo": "admin@usb.test", "clave": "clave-prueba"}
        for siguiente, esperado in [("/admin/programa", "/admin/programa"), ("//malo.com", "/"),
                                    ("https://malo.com", "/"), ("/\\malo.com", "/")]:
            with self.subTest(siguiente=siguiente):
                respuesta = self.client.post("/login", query_string={"siguiente": siguiente}, data=datos)
                self.assertEqual(respuesta.location, esperado)

    def test_roles_and_admin_links(self):
        self.assertEqual(self.client.get("/").status_code, 302)
        for role in ("docente", "director_programa", "administrador"):
            self.login_as(role)
            if role == "administrador":
                response = self.client.get("/admin")
                self.assertEqual(response.status_code, 200)
                for table in TABLAS:
                    self.assertIn("/admin/" + table, response.get_data(as_text=True))
            else:
                self.assertEqual(self.client.get("/admin").status_code, 403)
                self.assertEqual(self.client.get("/admin/usuario").status_code, 403)
                self.assertEqual(self.client.post("/admin/usuario/guardar").status_code, 403)

    def test_home_for_all_roles(self):
        # Cada rol ve en el inicio y en el menú solo los accesos de sus funciones. Las notas desde Excel
        # se cargan dentro de cada grupo, así que no tienen acceso propio en el menú.
        accesos = {"/admin": {"administrador"}, "/importar-reportes": {"docente"},
                   "/riesgo": {"docente", "director_programa"},
                   "/riesgo/priorizacion": {"docente", "director_programa"},
                   "/docente/grupos": {"docente"}, "/docente/calificaciones": set()}
        titulos = {"docente": "Espacio del Docente", "director_programa": "Espacio del Director de Programa",
                   "administrador": "Espacio del Administrador"}
        for role, titulo in titulos.items():
            with self.subTest(role=role):
                self.login_as(role)
                response = self.client.get("/")
                self.assertEqual(response.status_code, 200)
                html = response.get_data(as_text=True)
                self.assertIn("Bienvenido", html)
                self.assertIn(titulo, html)
                for ruta, roles in accesos.items():
                    (self.assertIn if role in roles else self.assertNotIn)(f'href="{ruta}"', html, ruta)

    @patch("riskmap.database.conectar")
    def test_admin_cannot_delete_or_demote_own_account(self, connect):
        self.login_as("administrador")  # id_usuario = 1
        intentos = [
            ({"accion": "eliminar", "pk_value": "1"}, "eliminar tu propia cuenta"),
            ({"accion": "actualizar", "pk_value": "1", "rol": "docente"}, "quitarte el rol"),
        ]
        for datos, mensaje in intentos:
            with self.subTest(accion=datos["accion"]):
                respuesta = self.client.post("/admin/usuario/guardar", data=datos)
                self.assertEqual(respuesta.location, "/admin/usuario")
                with self.client.session_transaction() as session:
                    categoria, texto = session["_flashes"][-1]
                self.assertEqual(categoria, "error")
                self.assertIn(mensaje, texto)
        connect.assert_not_called()

    def test_home_shows_period_figures_and_shortcuts_for_each_role(self):
        cifras = {"periodo": {"id_periodo": 1, "nombre": "2026-2"}, "grupos": 3, "docentes": 2,
                  "niveles": {"total": 30, "rojo": 4, "amarillo": 4, "verde": 22, "sin_datos": 0},
                  "ultima": None}
        esperados = {
            "administrador": ("Estudiantes monitoreados", "Docentes activos", "Configurar reglas de alerta",
                              "Gestionar usuarios", "Consultar la bitácora", 'href="/admin/importacion"'),
            "docente": ("Mis grupos", "13 % de tus estudiantes", "Importar reportes", "Revisar la priorización"),
            "director_programa": ("Estudiantes analizados", "Requieren atención", "Abrir el mapa de riesgo",
                                  "Buscar un estudiante"),
        }
        with patch("riskmap.routes.main.cifras_de_la_cuenta", return_value=cifras):
            for rol, textos in esperados.items():
                with self.subTest(rol=rol):
                    self.login_as(rol)
                    html = self.client.get("/").get_data(as_text=True)
                    self.assertIn("Periodo 2026-2", html)
                    self.assertIn("Aún no se ha importado ningún reporte.", html)
                    self.assertIn("banda-bienvenida", html)
                    for texto in textos:
                        self.assertIn(texto, html)
        # Sin base, el inicio se muestra igual con un aviso y los accesos rápidos.
        self.login_as("docente")
        html = self.client.get("/").get_data(as_text=True)
        self.assertIn("No se pudieron calcular las cifras del periodo", html)
        self.assertIn("Importar reportes", html)

    def test_home_figures_are_scoped_to_each_role(self):
        from riskmap.services import panel
        cursor = MagicMock()
        cursor.fetchone.return_value = {"n": 3}
        periodo = {"id_periodo": 7, "nombre": "2026-2"}
        with patch.object(panel.alertas, "listar_periodos", return_value=[periodo]), \
                patch.object(panel, "_niveles", return_value={"total": 5, "rojo": 1}) as niveles, \
                patch.object(panel, "_ultima", return_value=None):
            docente = panel.cifras_inicio(cursor, {"rol": "docente", "id_usuario": 9})
            niveles.assert_called_with(cursor, 7, id_usuario_docente=9)
            director = panel.cifras_inicio(cursor, {"rol": "director_programa", "id_usuario": 2, "id_programa": 4})
            niveles.assert_called_with(cursor, 7, id_programa=4)
            admin = panel.cifras_inicio(cursor, {"rol": "administrador", "id_usuario": 1})
            niveles.assert_called_with(cursor, 7)
        self.assertEqual(docente["grupos"], 3)
        self.assertNotIn("grupos", director)
        self.assertEqual(admin["docentes"], 3)

    def test_admin_home_groups_tables_by_domain_with_counts(self):
        self.login_as("administrador")
        with patch("riskmap.routes.admin.contar_registros", return_value={"usuario": 4, "importacion": 0}):
            html = self.client.get("/admin").get_data(as_text=True)
        for texto in ("Catálogo académico", "Cuentas", "Reglas de alerta", "Datos importados",
                      "Usuarios", "Bitácora de importaciones", "Programas académicos", 'role="tooltip"'):
            self.assertIn(texto, html)
        self.assertIn('<span class="conteo">4<span class="sr-only"> registros</span></span>', html)

    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_admin_tables_use_human_names_and_side_panel(self, connect, fields):
        self.login_as("administrador")
        cursor = connect.return_value.cursor.return_value
        fields.return_value = ([
            {"name": "id_regla", "auto": True, "required": False, "input_type": "number", "options": None},
            {"name": "indicador", "auto": False, "required": True, "input_type": None,
             "options": [("inasistencia", "Inasistencia")], "etiquetas": {"inasistencia": "Inasistencia"}},
            {"name": "valor_minimo", "auto": False, "required": True, "input_type": "number", "options": None},
            {"name": "puntos", "auto": False, "required": True, "input_type": "number", "options": None},
        ], "id_regla")
        cursor.fetchall.return_value = [{"id_regla": 1, "indicador": "inasistencia", "valor_minimo": 20, "puntos": 30}]
        html = self.client.get("/admin/regla_alerta").get_data(as_text=True)
        for texto in ("<h1>Reglas de alerta</h1>", "Valor mínimo", "Nuevo registro", 'class="panel-lateral"',
                      'class="puntos nivel-rojo">30 pts', "etiqueta-indicador indicador-inasistencia", "js/panel.js"):
            self.assertIn(texto, html)
        self.assertNotIn("valor_minimo</th>", html)
        self.assertNotIn(" open data-abrir", html)
        self.assertIn(" open data-abrir", self.client.get("/admin/regla_alerta?nuevo=1").get_data(as_text=True))
        # Usuarios: avatar, insignia de rol y sin la columna de la contraseña.
        fields.return_value = ([
            {"name": "id_usuario", "auto": True, "required": False, "input_type": "number", "options": None},
            {"name": "nombre", "auto": False, "required": True, "input_type": None, "options": None},
            {"name": "correo", "auto": False, "required": True, "input_type": None, "options": None},
            {"name": "rol", "auto": False, "required": True, "input_type": None, "options": None},
            {"name": "clave", "auto": False, "required": False, "input_type": "password", "options": None},
        ], "id_usuario")
        cursor.fetchall.return_value = [{"id_usuario": 2, "nombre": "Ana Pérez", "correo": "ana@usb.test",
                                         "rol": "director_programa", "password_hash": "x"}]
        html = self.client.get("/admin/usuario").get_data(as_text=True)
        for texto in ('class="avatar" aria-hidden="true">AP<', "insignia-rol rol-director_programa",
                      "Director de Programa", "ana@usb.test", "Contraseña inicial"):
            self.assertIn(texto, html)
        self.assertNotIn("••••••", html)
        # Bitácora vacía: estado vacío que explica cuándo se llena.
        fields.return_value = ([{"name": "id_importacion", "auto": True, "required": False, "input_type": "number",
                                 "options": None}], "id_importacion")
        cursor.fetchall.return_value = []
        html = self.client.get("/admin/importacion").get_data(as_text=True)
        self.assertIn("Aún no hay importaciones registradas", html)
        self.assertNotIn("Nuevo registro", html)

    @patch("riskmap.routes.admin.quitar_docente")
    @patch("riskmap.routes.admin.asegurar_docente")
    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_admin_can_edit_own_name_and_manage_other_accounts(self, connect, fields, sincronizar, eliminar):
        self.login_as("administrador")  # id_usuario = 1
        fields.return_value = ([{"name": "nombre", "auto": False, "required": True,
                                 "input_type": None, "options": None}], "id_usuario")
        for datos in ({"accion": "actualizar", "pk_value": "1", "rol": "administrador", "nombre": "Nuevo"},
                      {"accion": "eliminar", "pk_value": "2"},
                      {"accion": "actualizar", "pk_value": "2", "rol": "docente", "nombre": "Otro"}):
            with self.subTest(datos=datos):
                connect.reset_mock()
                self.client.post("/admin/usuario/guardar", data=datos)
                connect.return_value.commit.assert_called_once()

    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_crud_form_and_parameterized_writes(self, connect, fields):
        self.login_as("administrador")
        connection = connect.return_value
        cursor = connection.cursor.return_value
        fields.return_value = ([
            {"name": "id_programa", "auto": True, "required": False, "input_type": "number", "options": None},
            {"name": "nombre", "auto": False, "required": True, "input_type": None, "options": None},
        ], "id_programa")
        cursor.fetchall.return_value = [{"id_programa": 1, "nombre": "Ingeniería"}]
        cursor.fetchone.return_value = cursor.fetchall.return_value[0]
        for path in ("/admin/programa", "/admin/programa?editar=1"):
            self.assertEqual(self.client.get(path).status_code, 200)
        for action in ("crear", "actualizar", "eliminar"):
            cursor.reset_mock()
            response = self.client.post("/admin/programa/guardar", data={
                "accion": action, "pk_value": "1", "nombre": "Programa de prueba",
            })
            self.assertEqual(response.location, "/admin/programa")
            sql, params = cursor.execute.call_args.args
            self.assertIn("%s", sql)
            self.assertNotIn("Programa de prueba", sql)
            self.assertTrue(params)
        self.assertEqual(self.client.get("/admin/no_permitida").status_code, 404)
        connection.commit.assert_called()

    @patch("riskmap.routes.admin.asegurar_docente")
    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_user_password_is_hashed(self, connect, fields, sincronizar):
        self.login_as("administrador")
        fields.return_value = ([
            {"name": "clave", "auto": False, "required": False, "input_type": "password", "options": None},
        ], "id_usuario")
        self.client.post("/admin/usuario/guardar", data={"accion": "crear", "clave": "clave-prueba"})
        sql, params = connect.return_value.cursor.return_value.execute.call_args.args
        self.assertIn("password_hash", sql)
        self.assertNotEqual(params[0], "clave-prueba")
        self.assertTrue(check_password_hash(params[0], "clave-prueba"))

    @patch("riskmap.routes.auth.comprobar_esquema")
    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_csrf_blocks_posts_without_valid_token(self, connect, fields, ensure):
        self.app.config["CSRF_ENABLED"] = True
        fields.return_value = ([], "id_programa")
        html = self.client.get("/login").get_data(as_text=True)
        self.assertIn('name="csrf_token"', html)
        self.login_as("administrador")
        datos = {"accion": "eliminar", "pk_value": "1"}
        self.assertEqual(self.client.post("/admin/programa/guardar", data=datos).status_code, 400)
        self.assertEqual(self.client.post("/admin/programa/guardar",
                                          data={**datos, "csrf_token": "falso"}).status_code, 400)
        connect.assert_not_called()
        with self.client.session_transaction() as session:
            token = session["csrf_token"]
        respuesta = self.client.post("/admin/programa/guardar", data={**datos, "csrf_token": token})
        self.assertEqual(respuesta.status_code, 302)
        connect.assert_called()

    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_delete_blocked_by_related_data_shows_clear_message(self, connect, fields):
        self.login_as("administrador")
        fields.return_value = ([], "id_docente")
        connection = connect.return_value
        connection.cursor.return_value.execute.side_effect = mysql.connector.IntegrityError(
            msg="Cannot delete or update a parent row: a foreign key constraint fails", errno=1451)
        self.client.post("/admin/docente/guardar", data={"accion": "eliminar", "pk_value": "1"})
        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()
        with self.client.session_transaction() as session:
            categoria, mensaje = session["_flashes"][-1]
        self.assertEqual(categoria, "error")
        self.assertIn("No se puede eliminar", mensaje)
        self.assertIn("grupos", mensaje)
        self.assertNotIn("foreign key", mensaje)

    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_teacher_table_cannot_be_created_or_edited_by_hand(self, connect, fields):
        # El registro de docente sale de la cuenta (usuario con rol docente); a mano solo se elimina.
        self.login_as("administrador")
        for accion in ("crear", "actualizar"):
            self.client.post("/admin/docente/guardar", data={"accion": accion, "pk_value": "1", "nombre": "X"})
            with self.client.session_transaction() as session:
                self.assertIn("se crean desde la tabla usuario", session["_flashes"][-1][1])
        connect.assert_not_called()

    @patch("riskmap.database.conectar")
    def test_unknown_action_or_missing_key_is_a_bad_request(self, connect):
        # Antes, el abort(400) quedaba atrapado por el except y se mostraba como aviso.
        self.login_as("administrador")
        for datos in ({"accion": "borrar_todo", "pk_value": "1"}, {"accion": "eliminar"},
                      {"accion": "actualizar", "pk_value": "  ", "nombre": "X"}):
            with self.subTest(datos=datos):
                self.assertEqual(self.client.post("/admin/programa/guardar", data=datos).status_code, 400)
        connect.assert_not_called()

    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_database_details_are_logged_not_shown(self, connect, fields):
        self.login_as("administrador")
        fields.return_value = ([], "id_programa")
        connect.return_value.cursor.return_value.execute.side_effect = mysql.connector.DatabaseError(
            msg="Table 'uni_alert.programa' is marked as crashed", errno=1194)
        with self.assertLogs(self.app.logger, "ERROR"):
            self.client.post("/admin/programa/guardar", data={"accion": "eliminar", "pk_value": "1"})
        with self.client.session_transaction() as session:
            categoria, mensaje = session["_flashes"][-1]
        self.assertEqual(categoria, "error")
        self.assertNotIn("crashed", mensaje)
        connect.return_value.rollback.assert_called_once()

    @patch("riskmap.routes.auth.comprobar_esquema")
    def test_users_table_is_checked_once_not_on_every_visit(self, ensure):
        for _ in range(3):
            self.assertEqual(self.client.get("/login").status_code, 200)
        ensure.assert_called_once()

    @patch("riskmap.database.conectar")
    def test_database_down_on_login_post_shows_message(self, connect):
        self.app.config["ESQUEMA_VERIFICADO"] = True  # la tabla ya se comprobó antes
        connect.side_effect = mysql.connector.InterfaceError(msg="Can't connect", errno=2003)
        respuesta = self.client.post("/login", data={"correo": "a@usb.test", "clave": "x"})
        self.assertEqual(respuesta.status_code, 503)
        self.assertIn("No se pudo conectar con la base de datos", respuesta.get_data(as_text=True))

    @patch("riskmap.database.conectar")
    def test_one_database_connection_per_request(self, connect):
        # docente/grupos hace tres consultas (grupos, reglas y resumen): antes abría tres conexiones.
        self.login_as("docente")
        connect.return_value.cursor.return_value.fetchall.return_value = []
        self.assertEqual(self.client.get("/docente/grupos").status_code, 200)
        connect.assert_called_once()
        connect.return_value.close.assert_called_once()  # se cierra al terminar la petición

    @patch("riskmap.routes.auth.comprobar_esquema")
    def test_outdated_schema_explains_how_to_migrate(self, comprobar):
        from riskmap.database import EsquemaDesactualizado
        comprobar.side_effect = EsquemaDesactualizado("anterior")
        respuesta = self.client.get("/login")
        self.assertEqual(respuesta.status_code, 503)
        self.assertIn("migrar_esquema.py", respuesta.get_data(as_text=True))

    def test_schema_version_is_read_from_the_database(self):
        from riskmap.database import VERSION_ESQUEMA, esquema_desactualizado, version_esquema
        cursor = MagicMock()
        cursor.fetchone.return_value = {"version": VERSION_ESQUEMA}
        self.assertFalse(esquema_desactualizado(cursor))
        cursor.execute.side_effect = mysql.connector.ProgrammingError(msg="Table doesn't exist", errno=1146)
        self.assertEqual(version_esquema(cursor), 0)  # base anterior a la tabla version_esquema

    @patch("riskmap.database.conectar")
    def test_lookup_and_log_tables_are_read_only(self, connect):
        self.login_as("administrador")
        for tabla, accion in [("rol", "crear"), ("rol", "eliminar"), ("indicador", "actualizar"),
                              ("importacion", "eliminar"), ("corte", "crear"), ("corte", "eliminar"),
                              ("docente", "actualizar")]:
            with self.subTest(tabla=tabla, accion=accion):
                respuesta = self.client.post(f"/admin/{tabla}/guardar", data={"accion": accion, "pk_value": "1"})
                self.assertEqual(respuesta.location, f"/admin/{tabla}")
                with self.client.session_transaction() as session:
                    self.assertEqual(session["_flashes"][-1][0], "error")
        connect.assert_not_called()

    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_cut_only_changes_name_and_weight(self, connect, fields):
        self.login_as("administrador")
        fields.return_value = ([{"name": n, "auto": False, "required": True, "input_type": None, "options": None}
                                for n in ("id_corte", "codigo", "nombre", "peso")], "id_corte")
        self.client.post("/admin/corte/guardar", data={"accion": "actualizar", "pk_value": "1", "id_corte": "9",
                                                       "codigo": "Z", "nombre": "Parcial 1", "peso": "0.25"})
        sql, params = connect.return_value.cursor.return_value.execute.call_args.args
        self.assertEqual(sql, "UPDATE `corte` SET `nombre`=%s, `peso`=%s WHERE `id_corte`=%s")
        self.assertEqual(params, ("Parcial 1", "0.25", "1"))

    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_check_and_trigger_rejections_are_explained(self, connect, fields):
        self.login_as("administrador")
        fields.return_value = ([{"name": "nota", "auto": False, "required": True, "input_type": None,
                                 "options": None}], "id_calificacion")
        cursor = connect.return_value.cursor.return_value
        casos = [
            (mysql.connector.IntegrityError(
                msg="CONSTRAINT `chk_calificacion_nota` failed for `uni_alert`.`calificacion`", errno=4025),
             "La nota debe estar entre 0 y 5."),
            (mysql.connector.DatabaseError(msg="Check constraint 'chk_calificacion_nota' is violated.", errno=3819),
             "La nota debe estar entre 0 y 5."),
            (mysql.connector.DatabaseError(
                msg="El semestre de la asignatura supera la cantidad de semestres del programa.", errno=1644),
             "supera la cantidad de semestres")]
        for error, mensaje in casos:
            with self.subTest(errno=error.errno):
                cursor.execute.side_effect = error
                self.client.post("/admin/calificacion/guardar", data={"accion": "actualizar", "pk_value": "1",
                                                                      "nota": "9"})
                with self.client.session_transaction() as session:
                    categoria, texto = session["_flashes"][-1]
                self.assertEqual(categoria, "error")
                self.assertIn(mensaje, texto)

    def test_generated_and_timestamp_columns_are_filled_by_the_database(self):
        from riskmap.services.schema import obtener_campos
        cursor = MagicMock()
        cursor.fetchall.return_value = [
            {"Field": "id_periodo", "Type": "int(10) unsigned", "Null": "NO", "Key": "PRI", "Default": None,
             "Extra": "auto_increment"},
            {"Field": "anio", "Type": "smallint(5) unsigned", "Null": "NO", "Key": "MUL", "Default": None,
             "Extra": ""},
            {"Field": "nombre", "Type": "varchar(7)", "Null": "YES", "Key": "", "Default": None,
             "Extra": "VIRTUAL GENERATED"},
            {"Field": "actualizado_en", "Type": "datetime", "Null": "NO", "Key": "", "Default": "current_timestamp()",
             "Extra": "on update current_timestamp()"}]
        campos, pk = obtener_campos(cursor, "periodo", opciones_fk=False)
        self.assertEqual(pk, "id_periodo")
        self.assertEqual({c["name"]: c["auto"] for c in campos},
                         {"id_periodo": True, "anio": False, "nombre": True, "actualizado_en": True})

    def test_session_follows_role_changes_and_deleted_accounts(self):
        self.login_as("administrador")
        degradado = {"id_usuario": 1, "nombre": "Prueba", "correo": "prueba@usb.test",
                     "rol": "docente", "id_programa": None}
        with patch("riskmap.auth.cuenta_actual", return_value=degradado):
            self.assertEqual(self.client.get("/admin").status_code, 403)
        with self.client.session_transaction() as session:
            self.assertEqual(session["usuario"]["rol"], "docente")
        with patch("riskmap.auth.cuenta_actual", return_value=None):
            respuesta = self.client.get("/admin")
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("/login", respuesta.headers["Location"])
        with self.client.session_transaction() as session:
            self.assertNotIn("usuario", session)

    def test_admin_cli_remains_registered(self):
        result = self.app.test_cli_runner().invoke(args=["crear-admin", "--help"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("administradora", result.output)


if __name__ == "__main__":
    unittest.main()
