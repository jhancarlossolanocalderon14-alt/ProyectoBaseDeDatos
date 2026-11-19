"""El registro de docente nace de la cuenta (usuario con rol docente), sin MySQL."""

import unittest
from unittest.mock import MagicMock, patch

import mysql.connector

from riskmap import create_app
from riskmap.services.docentes import eliminar_docente, sincronizar_docente, sincronizar_todos


def cursor_con(cuenta, docente):
    """Cursor falso: primero devuelve la cuenta (nombre, correo, rol) y luego su docente (o None)."""
    cursor = MagicMock()
    cuenta = dict(zip(("nombre", "correo", "rol"), cuenta))
    docente = {"id_docente": docente[0]} if docente else None
    cursor.fetchone.side_effect = [cuenta, docente]
    return cursor


def sentencias(cursor):
    return [(llamada.args[0].split()[0], llamada.args[1:]) for llamada in cursor.execute.call_args_list[2:]]


class SincronizarDocenteTests(unittest.TestCase):
    def test_new_teacher_account_creates_its_teacher_record(self):
        cursor = cursor_con(("Ana Prueba", "ana@usb.test", "docente"), None)
        sincronizar_docente(cursor, 11)
        consulta, parametros = cursor.execute.call_args.args
        self.assertTrue(consulta.startswith("INSERT INTO docente"))
        self.assertEqual(parametros, ("DOC-0011", "Ana Prueba", "ana@usb.test", 11))

    def test_editing_the_account_updates_name_and_email(self):
        cursor = cursor_con(("Ana Nueva", "nueva@usb.test", "docente"), (4,))
        sincronizar_docente(cursor, 11)
        consulta, parametros = cursor.execute.call_args.args
        self.assertTrue(consulta.startswith("UPDATE docente"))
        self.assertEqual(parametros, ("Ana Nueva", "nueva@usb.test", 4))

    def test_leaving_the_teacher_role_removes_the_record_only_if_it_had_that_role(self):
        cursor = cursor_con(("Ana", "ana@usb.test", "director_programa"), (4,))
        sincronizar_docente(cursor, 11, rol_anterior="docente")
        self.assertEqual(sentencias(cursor), [("DELETE", ((4,),))])
        # Un registro suelto de otra cuenta (datos antiguos) no se toca al editarla.
        cursor = cursor_con(("Admin", "admin@usb.test", "administrador"), (1,))
        sincronizar_docente(cursor, 6, rol_anterior="administrador")
        self.assertEqual(sentencias(cursor), [])

    def test_account_with_groups_cannot_stop_being_a_teacher(self):
        cursor = cursor_con(("Ana", "ana@usb.test", "administrador"), (4,))
        original = mysql.connector.IntegrityError(msg="foreign key", errno=1451)
        cursor.execute.side_effect = [None, None, original]
        with self.assertRaisesRegex(ValueError, "Ana tiene grupos asignados"):
            sincronizar_docente(cursor, 11, rol_anterior="docente")

    def test_long_email_is_rejected_instead_of_truncated(self):
        cursor = cursor_con(("Ana", "a" * 120 + "@usb.test", "docente"), None)
        with self.assertRaisesRegex(ValueError, "100 caracteres"):
            sincronizar_docente(cursor, 11)

    def test_other_database_errors_are_not_hidden(self):
        cursor = MagicMock()
        cursor.execute.side_effect = mysql.connector.IntegrityError(msg="otro", errno=1062)
        with self.assertRaises(mysql.connector.IntegrityError):
            eliminar_docente(cursor, 4)

    def test_sync_all_creates_only_the_missing_records(self):
        cursor = MagicMock()
        cursor.fetchall.return_value = [{"id_usuario": 11}]
        cursor.fetchone.side_effect = [{"nombre": "Ana", "correo": "ana@usb.test", "rol": "docente"}, None]
        self.assertEqual(sincronizar_todos(cursor), 1)
        self.assertTrue(cursor.execute.call_args.args[0].startswith("INSERT INTO docente"))


class AdminDocentesTests(unittest.TestCase):
    def setUp(self):
        sesion = patch("riskmap.auth.cuenta_actual", side_effect=lambda usuario: usuario)
        sesion.start()
        self.addCleanup(sesion.stop)
        self.app = create_app()
        self.app.config.update(TESTING=True, SECRET_KEY="pruebas")
        self.client = self.app.test_client()
        with self.client.session_transaction() as session:
            session["usuario"] = {"id_usuario": 1, "nombre": "Admin", "correo": "a@usb.test",
                                  "rol": "administrador", "id_programa": None}

    @patch("riskmap.routes.admin.sincronizar_docente")
    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_creating_and_editing_an_account_syncs_the_teacher(self, conectar, campos, sincronizar):
        campos.return_value = ([{"name": "nombre", "auto": False, "required": True,
                                 "input_type": None, "options": None}], "id_usuario")
        cursor = conectar.return_value.cursor.return_value
        cursor.lastrowid = 11
        cursor.fetchone.return_value = {"rol": "administrador"}  # rol que tenía antes de editar
        self.client.post("/admin/usuario/guardar", data={"accion": "crear", "nombre": "Ana", "clave": "x"})
        sincronizar.assert_called_once_with(cursor, 11)
        sincronizar.reset_mock()
        self.client.post("/admin/usuario/guardar", data={"accion": "actualizar", "pk_value": "11", "nombre": "Ana"})
        sincronizar.assert_called_once_with(cursor, 11, "administrador")

    @patch("riskmap.routes.admin.sincronizar_docente", side_effect=ValueError("Ana tiene grupos asignados."))
    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_a_failed_sync_undoes_the_account_change(self, conectar, campos, sincronizar):
        campos.return_value = ([{"name": "nombre", "auto": False, "required": True,
                                 "input_type": None, "options": None}], "id_usuario")
        conexion = conectar.return_value
        self.client.post("/admin/usuario/guardar", data={"accion": "crear", "nombre": "Ana", "clave": "x"})
        conexion.rollback.assert_called_once()
        conexion.commit.assert_not_called()
        with self.client.session_transaction() as session:
            self.assertIn("tiene grupos asignados", session["_flashes"][-1][1])

    @patch("riskmap.routes.admin.eliminar_docente")
    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_deleting_an_account_removes_its_teacher_record_first(self, conectar, campos, eliminar):
        campos.return_value = ([], "id_usuario")
        cursor = conectar.return_value.cursor.return_value
        cursor.fetchone.return_value = {"id_docente": 4, "nombre": "Ana"}
        self.client.post("/admin/usuario/guardar", data={"accion": "eliminar", "pk_value": "11"})
        eliminar.assert_called_once_with(cursor, 4, "Ana")
        conectar.return_value.commit.assert_called_once()

    def test_group_form_lists_teachers_by_name_and_email(self):
        from riskmap.services.schema import ETIQUETAS_FK
        self.assertIn("correo", ETIQUETAS_FK["docente"])


if __name__ == "__main__":
    unittest.main()
