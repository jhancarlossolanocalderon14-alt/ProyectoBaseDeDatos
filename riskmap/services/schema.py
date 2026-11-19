"""Metadatos y opciones de campos para los formularios CRUD."""

import re

from ..constants import ETIQUETAS_ROL, TABLAS


# Cómo se muestra una fila referenciada en las listas desplegables, cuando «nombre» no basta
# (dos docentes pueden llamarse igual; el correo los distingue).
ETIQUETAS_FK = {"docente": "CONCAT(nombre, ' · ', correo)"}


def obtener_campos(cursor, tabla):
    """(campos, pk) de la tabla para armar el formulario y el listado del administrador.

    `cursor` debe ser un cursor con dictionary=True; `tabla` debe estar en constants.TABLAS."""
    cursor.execute(f"SHOW COLUMNS FROM `{tabla}`")
    campos = cursor.fetchall()
    cursor.execute("""SELECT COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
        FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s
        AND REFERENCED_TABLE_NAME IS NOT NULL""", (tabla,))
    for fk in cursor.fetchall():
        ref_tabla = fk["REFERENCED_TABLE_NAME"]
        ref_col = fk["REFERENCED_COLUMN_NAME"]
        if ref_tabla not in TABLAS:
            continue
        label_col = "nombre"
        cursor.execute(f"SHOW COLUMNS FROM `{ref_tabla}`")
        nombres = [x["Field"] for x in cursor.fetchall()]
        if label_col not in nombres:
            label_col = ref_col
        expresion = ETIQUETAS_FK.get(ref_tabla, f"`{label_col}`")
        cursor.execute(f"SELECT `{ref_col}` AS valor, {expresion} AS etiqueta FROM `{ref_tabla}` ORDER BY etiqueta")
        opciones = cursor.fetchall()
        for campo in campos:
            if campo["Field"] == fk["COLUMN_NAME"]:
                campo["options"] = [(o["valor"], o["etiqueta"]) for o in opciones]
                campo["es_fk"] = True

    resultado = []
    pk = None
    for campo in campos:
        nombre, tipo = campo["Field"], campo["Type"]
        if campo["Key"] == "PRI":
            pk = nombre
        extra = (campo["Extra"] or "").lower()
        if tabla == "usuario" and nombre == "password_hash":
            continue  # nunca se muestra; se reemplaza por el campo "clave" de abajo
        es_auto = "auto_increment" in extra
        entrada = {
            "name": nombre,
            "auto": es_auto,
            "required": campo["Null"] == "NO" and not es_auto,
            "input_type": "number" if re.match(r"(tinyint|smallint|mediumint|int|bigint|decimal|float|double)", tipo) else None,
            "options": campo.get("options"),
            # Para mostrar «Nombre» en vez del número en las listas de registros.
            "etiquetas": dict(campo["options"]) if campo.get("es_fk") else None,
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
