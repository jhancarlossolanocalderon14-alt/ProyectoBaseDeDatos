"""PDF "Detalle Calificaciones" (página del portal académico impresa) → tabla de notas.

La tabla del PDF no tiene líneas, así que no sirve `extract_tables()`: se leen las
palabras con sus coordenadas y se ubican en columnas a partir de la fila de
encabezados (#, Código, Estudiante, Correo, P1, P2, Exa).
"""

import re

import pandas as pd
import pdfplumber

RE_NUM = re.compile(r"^\d{1,3}$")
RE_CODIGO = re.compile(r"^\d{9,12}$")
RE_CORREO = re.compile(r"^\S+@\S+\.\S+$")
RE_NOTA = re.compile(r"^\d*\.\d+$")
NOTAS = ("P1", "P2", "Exa")
COLUMNAS = ("#", "Código", "Estudiante", "Correo", *NOTAS)
ENCABEZADOS_OBLIGATORIOS = {"Código", "Estudiante", "Correo", "P1"}
MARGEN_PAGINA = 30    # puntos que ocupan el encabezado y el pie que agrega el navegador al imprimir
HOLGURA_X = 2         # puntos a la izquierda del encabezado donde ya empieza su columna
TOLERANCIA_LINEA = 3  # diferencia vertical máxima entre palabras de la misma línea


def columnas_desde_encabezado(palabras):
    """Ubica las columnas a partir de la fila de encabezados, o None si no está en la página."""
    encabezados = {}
    for palabra in palabras:
        if palabra["text"] in COLUMNAS or palabra["text"] == "Remision":
            encabezados.setdefault(palabra["text"], palabra)
    if ENCABEZADOS_OBLIGATORIOS - encabezados.keys():
        return None
    return {
        "x_estudiante": encabezados["Estudiante"]["x0"] - HOLGURA_X,
        "x_correo": encabezados["Correo"]["x0"] - HOLGURA_X,
        "y_encabezado": encabezados["Estudiante"]["bottom"],
        # centro horizontal de cada columna de nota, para ubicar cada valor en su columna
        "x_notas": {c: (encabezados[c]["x0"] + encabezados[c]["x1"]) / 2 for c in NOTAS if c in encabezados},
    }


def columna_nota(palabra, columnas):
    """Columna (P1, P2 o Exa) cuyo encabezado queda más cerca de la palabra."""
    centro = (palabra["x0"] + palabra["x1"]) / 2
    return min(columnas["x_notas"], key=lambda c: abs(columnas["x_notas"][c] - centro))


def _es_icono(texto):
    # Los iconos del portal son caracteres del área de uso privado de Unicode.
    return any("" <= c <= "" for c in texto)


def _inicios_de_fila(palabras, columnas):
    """Filas nuevas de la página: cada código de estudiante, con el # que tiene a su izquierda."""
    nuevas = []
    for palabra in palabras:
        if RE_CODIGO.match(palabra["text"]) and palabra["x0"] < columnas["x_estudiante"]:
            numero = next((otra for otra in palabras
                           if RE_NUM.match(otra["text"]) and abs(otra["top"] - palabra["top"]) < TOLERANCIA_LINEA
                           and otra["x1"] <= palabra["x0"]), None)
            nuevas.append({"#": int(numero["text"]) if numero else None, "Código": palabra["text"],
                           "nombre": [], "Correo": "", "notas": {}, "top": palabra["top"]})
    return nuevas


def _asignar_palabra(palabra, fila, columnas):
    """Pone la palabra en el nombre, el correo o la nota de la fila, según su posición y forma."""
    texto, x = palabra["text"], palabra["x0"]
    if columnas["x_estudiante"] <= x < columnas["x_correo"] and not RE_CODIGO.match(texto):
        fila["nombre"].append(texto)
    elif RE_CORREO.match(texto):
        fila["Correo"] = texto
    elif RE_NOTA.match(texto) and x > columnas["x_correo"]:
        fila["notas"][columna_nota(palabra, columnas)] = float(texto)


def extraer(pdf_path):
    """Devuelve un DataFrame con las columnas #, Código, Estudiante, Correo, P1, P2 y Exa.

    Lanza ValueError si el PDF no contiene la tabla de calificaciones.
    """
    filas = []
    columnas = None
    with pdfplumber.open(pdf_path) as pdf:
        for pagina in pdf.pages:
            palabras = pagina.extract_words(keep_blank_chars=False, use_text_flow=False)
            if columnas is None:
                columnas = columnas_desde_encabezado(palabras)
                if columnas is None:
                    continue
                y_min = columnas["y_encabezado"]
            else:
                y_min = MARGEN_PAGINA

            y_max = pagina.height - MARGEN_PAGINA
            # el botón "Volver" marca el final de la tabla
            volver = next((palabra for palabra in palabras if palabra["text"] == "Volver"), None)
            if volver:
                y_max = min(y_max, volver["top"] - HOLGURA_X)
            palabras = [p for p in palabras if y_min < p["top"] < y_max and not _es_icono(p["text"])]
            palabras.sort(key=lambda p: (round(p["top"]), p["x0"]))

            # 1) inicio de cada fila: "# código" en la misma línea
            nuevas = _inicios_de_fila(palabras, columnas)
            if not nuevas and not filas:
                continue

            # 2) cada palabra va a la última fila que empieza por encima de ella; las que quedan
            #    antes de la primera fila de la página continúan la última fila de la anterior.
            for palabra in palabras:
                destino = None
                for fila in nuevas:
                    if fila["top"] - TOLERANCIA_LINEA <= palabra["top"]:
                        destino = fila
                if destino is None:
                    destino = filas[-1] if filas else None
                if destino is not None:
                    _asignar_palabra(palabra, destino, columnas)

            filas.extend(nuevas)
            if volver:
                break  # fin de la tabla; el resto del PDF es el menú del portal

    if columnas is None:
        raise ValueError("No encontré la tabla de calificaciones (encabezados Código, Estudiante, "
                         "Correo y P1). ¿Es el PDF «Detalle Calificaciones» del portal?")
    if not filas:
        raise ValueError("Encontré los encabezados, pero ninguna fila de estudiante.")

    registros = [{
        "#": fila["#"],
        "Código": fila["Código"],
        "Estudiante": " ".join(fila["nombre"]),
        "Correo": fila["Correo"],
        **{nota: fila["notas"].get(nota) for nota in NOTAS},
    } for fila in filas]
    return pd.DataFrame(registros, columns=list(COLUMNAS))


def guardar_excel(df, salida):
    """Escribe el DataFrame en un Excel con anchos fijos, notas con dos decimales y encabezado congelado."""
    with pd.ExcelWriter(salida, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Calificaciones")
        hoja = writer.sheets["Calificaciones"]
        for columna, ancho in {"A": 5, "B": 14, "C": 42, "D": 34, "E": 7, "F": 7, "G": 7}.items():
            hoja.column_dimensions[columna].width = ancho
        for fila in hoja.iter_rows(min_row=2, min_col=5, max_col=7):
            for celda in fila:
                celda.number_format = "0.00"
        hoja.freeze_panes = "A2"
