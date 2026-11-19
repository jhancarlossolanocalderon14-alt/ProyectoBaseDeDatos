"""Metadatos y opciones de campos para los formularios CRUD."""

import re

from ..constants import ETIQUETAS_ROL, TABLAS

# Cómo se muestra una fila referenciada en las listas desplegables, cuando «nombre» no basta
# (dos docentes pueden llamarse igual; el correo los distingue).
ETIQUETAS_FK = {"docente": "CONCAT(nombre, ' · ', correo)"}
COLUMNA_ETIQUETA = "nombre"  # columna que identifica una fila referenciada, si la tabla la tiene
RE_NUMERICO = re.compile(r"(tinyint|smallint|mediumint|int|bigint|decimal|float|double)")


def _opciones_fk(cursor, tabla):
    """{columna FK: [(valor, etiqueta), ...]} con las filas que se pueden elegir en cada clave foránea."""
    cursor.execute("""SELECT COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
        FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s
        AND REFERENCED_TABLE_NAME IS NOT NULL""", (tabla,))
    claves = [fk for fk in cursor.fetchall() if fk["REFERENCED_TABLE_NAME"] in TABLAS]
    if not claves:
        return {}
    # Una consulta para saber cuáles de las tablas referenciadas tienen columna «nombre».
    referenciadas = sorted({fk["REFERENCED_TABLE_NAME"] for fk in claves})
    cursor.execute("SELECT TABLE_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() "
                   f"AND COLUMN_NAME=%s AND TABLE_NAME IN ({', '.join(['%s'] * len(referenciadas))})",
                   (COLUMNA_ETIQUETA, *referenciadas))
    con_nombre = {fila["TABLE_NAME"] for fila in cursor.fetchall()}

    opciones = {}
    for fk in claves:
        ref_tabla, ref_columna = fk["REFERENCED_TABLE_NAME"], fk["REFERENCED_COLUMN_NAME"]
        columna_etiqueta = COLUMNA_ETIQUETA if ref_tabla in con_nombre else ref_columna
        expresion = ETIQUETAS_FK.get(ref_tabla, f"`{columna_etiqueta}`")
        cursor.execute(f"SELECT `{ref_columna}` AS valor, {expresion} AS etiqueta FROM `{ref_tabla}` "
                       "ORDER BY etiqueta")
        opciones[fk["COLUMN_NAME"]] = [(fila["valor"], fila["etiqueta"]) for fila in cursor.fetchall()]
    return opciones


def obtener_campos(cursor, tabla, opciones_fk=True):
    """(campos, pk) de la tabla para armar el formulario y el listado del administrador.

    `cursor` debe ser un cursor con dictionary=True; `tabla` debe estar en constants.TABLAS.
    Con opciones_fk=False no se cargan las filas de las tablas referenciadas (al guardar
    solo hacen falta los nombres de las columnas)."""
    cursor.execute(f"SHOW COLUMNS FROM `{tabla}`")
    columnas = cursor.fetchall()
    opciones = _opciones_fk(cursor, tabla) if opciones_fk else {}

    resultado = []
    pk = None
    for columna in columnas:
        nombre, tipo = columna["Field"], columna["Type"]
        if columna["Key"] == "PRI":
            pk = nombre
        if tabla == "usuario" and nombre == "password_hash":
            continue  # nunca se muestra; se reemplaza por el campo "clave" de abajo
        es_auto = "auto_increment" in (columna["Extra"] or "").lower()
        entrada = {
            "name": nombre,
            "auto": es_auto,
            "required": columna["Null"] == "NO" and not es_auto,
            "input_type": "number" if RE_NUMERICO.match(tipo) else None,
            "options": opciones.get(nombre),
            # Para mostrar «Nombre» en vez del número en las listas de registros.
            "etiquetas": dict(opciones[nombre]) if nombre in opciones else None,
        }
        enum = re.fullmatch(r"enum\((.*)\)", tipo, re.I)
        if enum:
            entrada["options"] = [(v, ETIQUETAS_ROL.get(v, v)) for v in re.findall(r"'((?:\\'|[^'])*)'", enum.group(1))]
        resultado.append(entrada)
    if tabla == "usuario":
        # Sustituye el campo oculto del hash por un campo de contraseña.
        resultado.append({"name": "clave", "auto": False, "required": False, "input_type": "password", "options": None,
                          "etiquetas": None})
    return resultado, pk
