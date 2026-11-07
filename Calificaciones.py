"""
Convierte el PDF "Detalle Calificaciones" (pagina web impresa del portal
academico de Unisimon) a un archivo Excel.

Uso:
    python Calificaciones.py                               # usa "Detalle Calificaciones.pdf"
    python Calificaciones.py entrada.pdf salida.xlsx

Requiere: pip install pdfplumber pandas openpyxl
"""
import re
import sys

import pdfplumber
import pandas as pd

RE_NUM = re.compile(r"^\d{1,3}$")
RE_CODIGO = re.compile(r"^\d{9,12}$")
RE_CORREO = re.compile(r"^\S+@\S+\.\S+$")
RE_NOTA = re.compile(r"^\d*\.\d+$")
NOTAS = ("P1", "P2", "Exa")


def columnas_desde_encabezado(words):
    """Ubica las columnas a partir de la fila de encabezados de la tabla."""
    enc = {}
    for w in words:
        t = w["text"]
        if t in ("#", "Código", "Estudiante", "Correo", "Remision", "P1", "P2", "Exa"):
            enc.setdefault(t, w)
    faltan = {"Código", "Estudiante", "Correo", "P1"} - enc.keys()
    if faltan:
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


def extraer(pdf_path):
    filas = []          # lista de dicts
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
                y_min = 30  # saltar el encabezado de la pagina impresa

            y_max = page.height - 30  # saltar el pie de pagina (URL / Pagina x de y)
            # el boton "Volver" marca el final de la tabla
            volver = next((w for w in words if w["text"] == "Volver"), None)
            if volver:
                y_max = min(y_max, volver["top"] - 2)
            # quitar iconos (caracteres de uso privado de la fuente de iconos)
            words = [w for w in words if y_min < w["top"] < y_max
                     and not any("" <= c <= "" for c in w["text"])]
            words.sort(key=lambda w: (round(w["top"]), w["x0"]))

            # 1) detectar el inicio de cada fila: "# codigo" en la misma linea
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

            # 2) asignar palabras a la fila correspondiente
            nuevas = [{"#": i["num"], "Código": i["codigo"], "nombre": [],
                       "Correo": "", "notas": {}, "top": i["top"]} for i in inicios]

            for w in words:
                t, x = w["text"], w["x0"]
                # fila a la que pertenece: la ultima que empieza por encima de la palabra
                destino = None
                for f in nuevas:
                    if f["top"] - 3 <= w["top"]:
                        destino = f
                if destino is None:
                    # palabra antes de la primera fila de esta pagina -> continua la fila anterior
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
                break  # fin de la tabla; el resto del PDF es el menu del portal

    registros = []
    for f in filas:
        registros.append({
            "#": f["#"],
            "Código": f["Código"],
            "Estudiante": " ".join(f["nombre"]),
            "Correo": f["Correo"],
            **{c: f["notas"].get(c) for c in NOTAS},
        })
    return pd.DataFrame(registros)


def guardar_excel(df, salida):
    with pd.ExcelWriter(salida, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Calificaciones")
        ws = writer.sheets["Calificaciones"]
        anchos = {"A": 5, "B": 14, "C": 42, "D": 34, "E": 7, "F": 7, "G": 7}
        for col, ancho in anchos.items():
            ws.column_dimensions[col].width = ancho
        for fila in ws.iter_rows(min_row=2, min_col=5, max_col=7):
            for celda in fila:
                celda.number_format = "0.00"
        ws.freeze_panes = "A2"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # evita errores con tildes/Ñ en la consola de Windows
    entrada = sys.argv[1] if len(sys.argv) > 1 else "Detalle Calificaciones.pdf"
    salida = sys.argv[2] if len(sys.argv) > 2 else "Detalle Calificaciones.xlsx"

    df = extraer(entrada)
    guardar_excel(df, salida)
    print(df.to_string(index=False))
    print(f"\n{len(df)} estudiantes exportados a '{salida}'")
