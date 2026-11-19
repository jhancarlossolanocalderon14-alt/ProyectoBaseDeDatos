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
    "charset": "utf8mb4",
    # Modo estricto en cada conexión: un dato inválido o demasiado largo es un error y no se
    # recorta en silencio (XAMPP trae por defecto un sql_mode sin STRICT).
    "sql_mode": "STRICT_ALL_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
}
