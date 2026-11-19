"""Comandos de mantenimiento de cuentas."""

import click
import mysql.connector
from werkzeug.security import generate_password_hash

from .database import asegurar_tabla_usuarios, transaccion
from .services.docentes import sincronizar_todos


@click.command("crear-admin")
def crear_admin():
    """Crea la primera cuenta administradora desde la terminal."""
    try:
        asegurar_tabla_usuarios()
        nombre = click.prompt("Nombre")
        correo = click.prompt("Correo")
        clave = click.prompt("Contraseña", hide_input=True, confirmation_prompt=True)
        with transaccion() as cursor:
            cursor.execute("INSERT INTO usuario (nombre,correo,password_hash,rol) VALUES (%s,%s,%s,'administrador')",
                           (nombre, correo.strip().lower(), generate_password_hash(clave)))
        click.echo("Cuenta de administrador creada.")
    except mysql.connector.Error as error:
        raise click.ClickException(str(error)) from error


@click.command("sincronizar-docentes")
def sincronizar_docentes():
    """Crea el registro de docente de las cuentas con rol Docente que no lo tengan.

    Sirve para bases que traen cuentas creadas antes de que el registro naciera de la cuenta
    (ver la consulta de revisión de database/migraciones/003_docente_usuario.sql)."""
    try:
        with transaccion() as cursor:
            creados = sincronizar_todos(cursor)
    except (mysql.connector.Error, ValueError) as error:
        raise click.ClickException(str(error)) from error
    click.echo(f"Registros de docente creados: {creados}.")
