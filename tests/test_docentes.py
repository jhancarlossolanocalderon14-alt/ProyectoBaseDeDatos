"""El registro de docente es la parte «docente» de una cuenta con ese rol, sin MySQL."""

import unittest
from unittest.mock import MagicMock, patch

import mysql.connector

from riskmap import create_app
from riskmap.services.docentes import asegurar_docente, eliminar_docente, quitar_docente, sincronizar_todos


def sentencias(cursor):
    """Primera palabra y parámetros de cada sentencia ejecutada después de la consulta inicial."""
    return [(llamada.args[0].split()[0], llamada.args[1:]) for llamada in cursor.execute.call_args_list[1:]]


class RegistroDocenteTests(unittest.TestCase):
    def test_teacher_account_without_record_gets_one(self):
        cursor = MagicMock()
        cursor.fetchone.return_value = {"rol": "docente", "id_docente": None}
        asegurar_docente(cursor, 11)
        self.assertEqual(sentencias(cursor), [("INSERT", (("DOC-0011", 11),))])

    def test_nothing_to_do_if_it_already_has_one_or_is_not_a_teacher(self):
        for cuenta in ({"rol": "docente", "id_docente": 4}, {"rol": "administrador", "id_docente": None}, None):
            with self.subTest(cuenta=cuenta):
                cursor = MagicMock()
                cursor.fetchone.return_value = cuenta
                asegurar_docente(cursor, 11)
                self.assertEqual(sentencias(cursor), [])

    def test_removing_the_teacher_role_deletes_the_record_first(self):
        cursor = MagicMock()
        cursor.fetchone.return_value = {"id_docente": 4, "nombre": "Ana"}
        quitar_docente(cursor, 11)
        self.assertEqual(sentencias(cursor), [("DELETE", ((4,),))])
        cursor = MagicMock()
        cursor.fetchone.return_value = None  # la cuenta no era docente
        quitar_docente(cursor, 11)
        self.assertEqual(sentencias(cursor), [])

    def test_account_with_groups_cannot_stop_being_a_teacher(self):
        cursor = MagicMock()
        cursor.fetchone.return_value = {"id_docente": 4, "nombre": "Ana"}
        cursor.execute.side_effect = [None, mysql.connector.IntegrityError(msg="foreign key", errno=1451)]
        with self.assertRaisesRegex(ValueError, "Ana tiene grupos asignados"):
            quitar_docente(cursor, 11)

    def test_other_database_errors_are_not_hidden(self):
        cursor = MagicMock()
        cursor.execute.side_effect = mysql.connector.IntegrityError(msg="otro", errno=1062)
        with self.assertRaises(mysql.connector.IntegrityError):
            eliminar_docente(cursor, 4)

    def test_sync_all_creates_only_the_missing_records(self):
        cursor = MagicMock()
        cursor.fetchall.return_value = [{"id_usuario": 11}]
        cursor.fetchone.return_value = {"rol": "docente", "id_docente": None}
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

    CAMPOS = ([{"name": "nombre", "auto": False, "required": True, "input_type": None, "options": None},
               {"name": "rol", "auto": False, "required": True, "input_type": None, "options": None}], "id_usuario")

    @patch("riskmap.routes.admin.quitar_docente")
    @patch("riskmap.routes.admin.asegurar_docente")
    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_role_changes_follow_the_composite_key_order(self, conectar, campos, asegurar, quitar):
        campos.return_value = self.CAMPOS
        cursor = conectar.return_value.cursor.return_value
        cursor.lastrowid = 11
        orden = []
        quitar.side_effect = lambda *a: orden.append("quitar")
        cursor.execute.side_effect = lambda sql, *a: orden.append(sql.split()[0])
        asegurar.side_effect = lambda *a: orden.append("asegurar")

        self.client.post("/admin/usuario/guardar", data={"accion": "crear", "nombre": "Ana", "rol": "docente",
                                                         "clave": "x"})
        asegurar.assert_called_once_with(cursor, 11)
        self.assertEqual(orden, ["INSERT", "asegurar"])  # el registro de docente, después de la cuenta
        orden.clear()
        # Deja de ser docente: el registro se borra ANTES de cambiar el rol (la llave lo exige).
        self.client.post("/admin/usuario/guardar", data={"accion": "actualizar", "pk_value": "11",
                                                         "nombre": "Ana", "rol": "administrador"})
        self.assertEqual(orden, ["quitar", "UPDATE", "asegurar"])
        quitar.assert_called_once_with(cursor, "11")
        # Sigue siendo docente: no se toca su registro.
        quitar.reset_mock()
        self.client.post("/admin/usuario/guardar", data={"accion": "actualizar", "pk_value": "11",
                                                         "nombre": "Ana B", "rol": "docente"})
        quitar.assert_not_called()

    @patch("riskmap.routes.admin.quitar_docente", side_effect=ValueError("Ana tiene grupos asignados."))
    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_a_teacher_with_groups_keeps_the_role(self, conectar, campos, quitar):
        campos.return_value = self.CAMPOS
        conexion = conectar.return_value
        self.client.post("/admin/usuario/guardar", data={"accion": "actualizar", "pk_value": "11",
                                                         "nombre": "Ana", "rol": "administrador"})
        conexion.rollback.assert_called_once()
        conexion.commit.assert_not_called()
        with self.client.session_transaction() as session:
            self.assertIn("tiene grupos asignados", session["_flashes"][-1][1])

    @patch("riskmap.routes.admin.quitar_docente")
    @patch("riskmap.routes.admin.obtener_campos")
    @patch("riskmap.database.conectar")
    def test_deleting_an_account_removes_its_teacher_record_first(self, conectar, campos, quitar):
        campos.return_value = ([], "id_usuario")
        self.client.post("/admin/usuario/guardar", data={"accion": "eliminar", "pk_value": "11"})
        quitar.assert_called_once_with(conectar.return_value.cursor.return_value, "11")
        conectar.return_value.commit.assert_called_once()

    def test_group_form_lists_teachers_by_name_and_email_from_their_account(self):
        from riskmap.services.schema import ETIQUETAS_FK
        origen, expresion = ETIQUETAS_FK["docente"]
        self.assertEqual(origen, "v_docente")
        self.assertIn("correo", expresion)


if __name__ == "__main__":
    unittest.main()
