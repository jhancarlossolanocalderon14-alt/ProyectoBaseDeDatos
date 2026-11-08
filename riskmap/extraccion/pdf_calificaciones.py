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
MARGEN_PAGINA = 30  # puntos que ocupan el encabezado y el pie que agrega el navegador al imprimir


def columnas_desde_encabezado(words):
    """Ubica las columnas a partir de la fila de encabezados, o None si no está en la página."""
    enc = {}
    for w in words:
        if w["text"] in COLUMNAS or w["text"] == "Remision":
            enc.setdefault(w["text"], w)
    if ENCABEZADOS_OBLIGATORIOS - enc.keys():
        return None
    return {
        "x_estudiante": enc["Estudiante"]["x0"] - 2,
        "x_correo": enc["Correo"]["x0"] - 2,
        "y_encabezado": enc["Estudiante"]["bottom"],
        # centro horizontal de cada columna de nota, para ubicar cada valor en su columna
        "x_notas": {c: (enc[c]["x0"] + enc[c]["x1"]) / 2 for c in NOTAS if c in enc},
    }


def columna_nota(w, cols):
    """Columna (P1, P2 o Exa) cuyo encabezado queda más cerca de la palabra."""
    centro = (w["x0"] + w["x1"]) / 2
    return min(cols["x_notas"], key=lambda c: abs(cols["x_notas"][c] - centro))


def _es_icono(texto):
    # Los iconos del portal son caracteres del área de uso privado de Unicode.
    return any("" <= c <= "" for c in texto)


def extraer(pdf_path):
    """Devuelve un DataFrame con las columnas #, Código, Estudiante, Correo, P1, P2 y Exa.

    Lanza ValueError si el PDF no contiene la tabla de calificaciones.
    """
    filas = []
    cols = None
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            words = page.extract_words(keep_blank_chars=False, use_text_flow=False)
            if cols is None:
                cols = columnas_desde_encabezado(words)
                if cols is None:
                    continue
                y_min = cols["y_encabezado"]
            else:
                y_min = MARGEN_PAGINA

            y_max = page.height - MARGEN_PAGINA
            # el botón "Volver" marca el final de la tabla
            volver = next((w for w in words if w["text"] == "Volver"), None)
            if volver:
                y_max = min(y_max, volver["top"] - 2)
            words = [w for w in words if y_min < w["top"] < y_max and not _es_icono(w["text"])]
            words.sort(key=lambda w: (round(w["top"]), w["x0"]))

            # 1) inicio de cada fila: "# código" en la misma línea
            inicios = []
            for w in words:
                if RE_CODIGO.match(w["text"]) and w["x0"] < cols["x_estudiante"]:
                    num = next((n for n in words
                                if RE_NUM.match(n["text"]) and abs(n["top"] - w["top"]) < 3
                                and n["x1"] <= w["x0"]), None)
                    inicios.append({"top": w["top"], "num": int(num["text"]) if num else None,
                                    "codigo": w["text"]})

            if not inicios and not filas:
                continue

            # 2) asignar cada palabra a su fila
            nuevas = [{"#": i["num"], "Código": i["codigo"], "nombre": [],
                       "Correo": "", "notas": {}, "top": i["top"]} for i in inicios]
            for w in words:
                t, x = w["text"], w["x0"]
                # la última fila que empieza por encima de la palabra
                destino = None
                for f in nuevas:
                    if f["top"] - 3 <= w["top"]:
                        destino = f
                if destino is None:
                    # palabra antes de la primera fila de la página → continúa la fila anterior
                    destino = filas[-1] if filas else None
                if destino is None:
                    continue

                if cols["x_estudiante"] <= x < cols["x_correo"] and not RE_CODIGO.match(t):
                    destino["nombre"].append(t)
                elif RE_CORREO.match(t):
                    destino["Correo"] = t
                elif RE_NOTA.match(t) and x > cols["x_correo"]:
                    destino["notas"][columna_nota(w, cols)] = float(t)

            filas.extend(nuevas)
            if volver:
                break  # fin de la tabla; el resto del PDF es el menú del portal

    if cols is None:
        raise ValueError("No encontré la tabla de calificaciones (encabezados Código, Estudiante, "
                         "Correo y P1). ¿Es el PDF «Detalle Calificaciones» del portal?")
    if not filas:
        raise ValueError("Encontré los encabezados, pero ninguna fila de estudiante.")

    registros = [{
        "#": f["#"],
        "Código": f["Código"],
        "Estudiante": " ".join(f["nombre"]),
        "Correo": f["Correo"],
        **{c: f["notas"].get(c) for c in NOTAS},
    } for f in filas]
    return pd.DataFrame(registros, columns=list(COLUMNAS))


def guardar_excel(df, salida):
    """Escribe el DataFrame en un Excel con anchos fijos, notas con dos decimales y encabezado congelado."""
    with pd.ExcelWriter(salida, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Calificaciones")
        ws = writer.sheets["Calificaciones"]
        for col, ancho in {"A": 5, "B": 14, "C": 42, "D": 34, "E": 7, "F": 7, "G": 7}.items():
            ws.column_dimensions[col].width = ancho
        for fila in ws.iter_rows(min_row=2, min_col=5, max_col=7):
            for celda in fila:
                celda.number_format = "0.00"
        ws.freeze_panes = "A2"
