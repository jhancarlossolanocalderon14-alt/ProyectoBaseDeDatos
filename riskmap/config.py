"""Configuración de conexión a MySQL compartida por los servicios.

Se toma de variables de entorno; si no existen se usan los valores por defecto.
Ejemplo (PowerShell):  $env:DB_PORT = "3307";  $env:DB_PASS = "mi_clave"
"""

import os

BASE_DATOS = {
    "host": os.environ.get("DB_HOST", "127.0.0.1"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASS", ""),
    "database": os.environ.get("DB_NAME", "uni_alert"),
}
