"""Identifica un PDF del portal (calificaciones o inasistencia) y lo extrae.

Lo usa la importación web: el archivo subido se lee en memoria, sin crear un Excel.
"""

from io import BytesIO

import pdfplumber

from . import pdf_calificaciones, pdf_inasistencia

CALIFICACIONES = "calificaciones"
INASISTENCIA = "inasistencia"
NOMBRES = {CALIFICACIONES: "calificaciones", INASISTENCIA: "inasistencia"}


def _texto_primera_pagina(pdf):
    with pdfplumber.open(pdf) as documento:
        if not documento.pages:
            raise ValueError("El PDF no tiene páginas.")
        return documento.pages[0].extract_text() or ""


def tipo_de_reporte(texto):
    """'calificaciones' si el texto trae las columnas Correo y P1; si no, 'inasistencia'."""
    palabras = set(texto.replace("\n", " ").split())
    return CALIFICACIONES if {"Correo", "P1"} <= palabras else INASISTENCIA


def leer_reporte(archivo):
    """Lee un PDF subido (cualquier objeto con .read()) y devuelve (tipo, datos).

    - calificaciones: datos es un DataFrame con #, Código, Estudiante, Correo, P1, P2 y Exa.
    - inasistencia: datos es el dict de pdf_inasistencia.procesar (estudiantes, días, semanas...).
    Lanza ValueError con un mensaje claro si no es un PDF legible del portal.
    """
    contenido = archivo.read()
    if not contenido.startswith(b"%PDF"):
        raise ValueError("no es un archivo PDF.")
    try:
        tipo = tipo_de_reporte(_texto_primera_pagina(BytesIO(contenido)))
    except ValueError:
        raise
    except Exception:
        raise ValueError("no se pudo abrir el PDF; puede estar dañado o protegido.") from None
    if tipo == CALIFICACIONES:
        return tipo, pdf_calificaciones.extraer(BytesIO(contenido))
    try:
        return tipo, pdf_inasistencia.leer_pdf(BytesIO(contenido))
    except ValueError:
        pass
    # Por si el texto de la primera página no dejó ver los encabezados de notas.
    try:
        return CALIFICACIONES, pdf_calificaciones.extraer(BytesIO(contenido))
    except ValueError:
        raise ValueError("no lo reconozco como reporte del portal: no encontré la tabla de "
                         "calificaciones (Código, Estudiante, Correo, P1) ni la de inasistencia "
                         "(días Lu, Mi, Ju... y códigos de estudiante).") from None
