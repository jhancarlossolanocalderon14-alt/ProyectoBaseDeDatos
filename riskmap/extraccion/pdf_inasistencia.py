"""PDF "Reporte de inasistencia" del portal académico → datos por clase y por semana.

El reporte trae una tabla con una columna por clase (encabezada por el día: Lu, Mi,
Ju...), el TOTAL de faltas y el % de inasistencia de cada estudiante. Las clases se
agrupan en semanas: una semana nueva empieza cuando el día no avanza respecto al anterior.
"""

import re
from pathlib import Path

import pdfplumber
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from ..texto import limpiar, normalizar

NOMBRE_HOJA = "Datos"  # services/inasistencias.py busca esta hoja al cargar el Excel

DIAS = {
    "lu": "Lu", "lunes": "Lu",
    "ma": "Ma", "martes": "Ma",
    "mi": "Mi", "miercoles": "Mi",
    "ju": "Ju", "jueves": "Ju",
    "vi": "Vi", "viernes": "Vi",
    "sa": "Sa", "sabado": "Sa",
}
ORDEN_DIA = {"Lu": 0, "Ma": 1, "Mi": 2, "Ju": 3, "Vi": 4, "Sa": 5}
MINIMO_DIAS_FILA_CLASES = 3  # la fila de clases tiene al menos 3 días; la del horario, menos
RE_CODIGO = re.compile(r"\d{5,}")

# Posición de las columnas cuando el PDF no trae su encabezado: Día, Hora, Salón, CÓDIGO, NOMBRE,
# las clases y, al final, TOTAL y %.
COLUMNA_CODIGO_POR_DEFECTO = 3
DESDE_EL_FINAL_TOTAL = 2
DESDE_EL_FINAL_PORCENTAJE = 1

# Excel: las columnas A-E son DIA, HORA, SALON, CODIGO y NOMBRE; las clases empiezan en la F.
PRIMERA_COLUMNA_CLASE = 6
FILAS_ENCABEZADO = 3  # título (fila 1) y encabezado en dos filas (SEMANA N / día)


# ---------- Utilidades ----------
def identificar_dia(valor):
    """'Lu', 'lunes', 'Miércoles.' → 'Lu' / 'Mi'; cualquier otra cosa → ''."""
    return DIAS.get(normalizar(valor).rstrip("."), "")


def a_numero(valor):
    """'' → None, '2' → 2, '1,5' → 1.5; si no es número lo deja como texto."""
    texto = limpiar(valor)
    if texto == "":
        return None
    try:
        numero = float(texto.replace(",", "."))
        return int(numero) if numero.is_integer() else numero
    except ValueError:
        return texto


def a_porcentaje(valor):
    """'6%' → 0.06 (para mostrarlo como porcentaje real en Excel)."""
    texto = limpiar(valor)
    if texto == "":
        return None
    try:
        return float(texto.replace("%", "").replace(",", ".")) / 100
    except ValueError:
        return texto


def titulo_desde_archivo(pdf_path):
    """Título por defecto del Excel: el nombre del PDF sin extensión."""
    return f"Inasistencia - {Path(pdf_path).stem}"


# ---------- Lectura del PDF ----------
def extraer_filas(pdf_path):
    """Todas las filas de todas las tablas del PDF, limpias y del mismo ancho."""
    filas = []
    with pdfplumber.open(pdf_path) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    celdas = [limpiar(valor) for valor in (fila or [])]
                    if any(celdas):
                        filas.append(celdas)
    if not filas:
        return []
    ancho = max(len(fila) for fila in filas)
    return [fila + [""] * (ancho - len(fila)) for fila in filas]


def es_fila_dias(fila):
    """La fila con Lu, Mi, Ju... (una por clase), no la de 'LUNES' del horario."""
    return sum(1 for valor in fila if identificar_dia(valor)) >= MINIMO_DIAS_FILA_CLASES


def agrupar_semanas(dias):
    """Agrupa las posiciones de las clases en semanas: una semana nueva empieza cuando
    el día no avanza respecto al anterior (Lu Mi Ju | Mi | Lu Mi ...)."""
    semanas, orden_anterior = [], None
    for posicion, dia in enumerate(dias):
        orden = ORDEN_DIA[dia]
        if orden_anterior is None or orden <= orden_anterior:
            semanas.append([])
        semanas[-1].append(posicion)
        orden_anterior = orden
    return semanas


def _columnas_total_y_porcentaje(filas, ancho):
    """Posición de las columnas TOTAL y % (la primera vez que aparecen en cualquier fila)."""
    i_total = i_pct = None
    for fila in filas:
        for indice, valor in enumerate(fila):
            encabezado = normalizar(valor)
            if encabezado == "total" and i_total is None:
                i_total = indice
            elif encabezado in {"%", "porcentaje"} and i_pct is None:
                i_pct = indice
    if i_total is None:
        i_total = ancho - DESDE_EL_FINAL_TOTAL
    if i_pct is None:
        i_pct = ancho - DESDE_EL_FINAL_PORCENTAJE
    return i_total, i_pct


def procesar(filas):
    """Devuelve {'horario', 'estudiantes', 'dias', 'semanas'} a partir de las filas del PDF."""
    fila_dias = next((fila for fila in filas if es_fila_dias(fila)), None)
    if fila_dias is None:
        raise ValueError("No encontré la fila con los días (Lu, Mi, Ju...). ¿El PDF es escaneado?")

    columnas_clase = [i for i, valor in enumerate(fila_dias) if identificar_dia(valor)]
    dias = [identificar_dia(fila_dias[i]) for i in columnas_clase]
    semanas = agrupar_semanas(dias)

    encabezados = [normalizar(valor) for valor in fila_dias]
    i_cod = encabezados.index("codigo") if "codigo" in encabezados else COLUMNA_CODIGO_POR_DEFECTO
    i_nom = encabezados.index("nombre") if "nombre" in encabezados else i_cod + 1
    i_total, i_pct = _columnas_total_y_porcentaje(filas, len(fila_dias))

    horario, estudiantes = [], []
    for fila in filas:
        if es_fila_dias(fila):
            continue
        if RE_CODIGO.fullmatch(fila[i_cod]):
            estudiantes.append({
                # Texto, no int: así se conservan los ceros a la izquierda del código.
                "codigo": fila[i_cod],
                "nombre": fila[i_nom],
                "valores": [a_numero(fila[i]) for i in columnas_clase],
                "total": a_numero(fila[i_total]),
                "pct": a_porcentaje(fila[i_pct]),
            })
        elif len(fila) >= 3 and identificar_dia(fila[0]) and not fila[i_cod]:
            dia, hora, salon = fila[:3]
            horario.append((dia, hora, salon))

    if not estudiantes:
        raise ValueError("No encontré filas de estudiantes (código numérico).")
    return {"horario": horario, "estudiantes": estudiantes, "dias": dias, "semanas": semanas}


def leer_pdf(pdf_path):
    """Atajo: extrae y procesa el PDF. Lanza ValueError si no tiene tablas legibles."""
    filas = extraer_filas(pdf_path)
    if not filas:
        raise ValueError("No se encontraron tablas. ¿Es un PDF escaneado? Necesitaría OCR.")
    return procesar(filas)


# ---------- Excel ----------
def guardar_excel(datos, xlsx_path, titulo):
    """Excel con una columna por clase agrupada bajo 'SEMANA N', más TOTAL y %."""
    dias, semanas = datos["dias"], datos["semanas"]
    col_total = PRIMERA_COLUMNA_CLASE + len(dias)
    col_pct = col_total + 1
    ultima_columna = col_pct

    relleno = PatternFill("solid", fgColor="D9EAF7")
    borde_fino = Side(style="thin", color="808080")
    borde_grueso = Side(style="medium", color="808080")
    centrado = Alignment(horizontal="center", vertical="center", wrap_text=True)
    a_la_izquierda = Alignment(horizontal="left", vertical="center")

    libro = Workbook()
    hoja = libro.active
    hoja.title = NOMBRE_HOJA

    # Título
    hoja.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ultima_columna)
    hoja.cell(1, 1, titulo).font = Font(bold=True, size=12)
    hoja.cell(1, 1).fill = relleno
    hoja.cell(1, 1).alignment = Alignment(vertical="center")
    hoja.row_dimensions[1].height = 22

    # Encabezados fijos (combinados en filas 2-3)
    for columna, texto in enumerate(["DIA", "HORA", "SALON", "CODIGO", "NOMBRE"], start=1):
        hoja.cell(2, columna, texto)
        hoja.merge_cells(start_row=2, start_column=columna, end_row=3, end_column=columna)
    for columna, texto in ((col_total, "TOTAL"), (col_pct, "%")):
        hoja.cell(2, columna, texto)
        hoja.merge_cells(start_row=2, start_column=columna, end_row=3, end_column=columna)

    # Encabezado por semanas: SEMANA N combinada sobre sus días
    inicios_semana = set()
    for numero, posiciones in enumerate(semanas, start=1):
        primera = PRIMERA_COLUMNA_CLASE + posiciones[0]
        ultima = PRIMERA_COLUMNA_CLASE + posiciones[-1]
        inicios_semana.add(primera)
        hoja.cell(2, primera, f"SEMANA {numero}")
        if ultima > primera:
            hoja.merge_cells(start_row=2, start_column=primera, end_row=2, end_column=ultima)
        for posicion in posiciones:
            hoja.cell(3, PRIMERA_COLUMNA_CLASE + posicion, dias[posicion])

    # Filas: primero el horario (Día/Hora/Salón), luego los estudiantes
    fila = FILAS_ENCABEZADO + 1
    for dia, hora, salon in datos["horario"]:
        hoja.cell(fila, 1, dia)
        hoja.cell(fila, 2, hora)
        hoja.cell(fila, 3, salon)
        fila += 1
    for estudiante in datos["estudiantes"]:
        hoja.cell(fila, 4, estudiante["codigo"]).number_format = "@"  # texto: conserva ceros iniciales
        hoja.cell(fila, 5, estudiante["nombre"])
        for posicion, valor in enumerate(estudiante["valores"]):
            if valor is not None:
                hoja.cell(fila, PRIMERA_COLUMNA_CLASE + posicion, valor)
        if estudiante["total"] is not None:
            hoja.cell(fila, col_total, estudiante["total"])
        if estudiante["pct"] is not None:
            hoja.cell(fila, col_pct, estudiante["pct"]).number_format = "0%"
        fila += 1
    ultima_fila = fila - 1

    # Formato
    for numero_fila in range(2, ultima_fila + 1):
        for columna in range(1, ultima_columna + 1):
            celda = hoja.cell(numero_fila, columna)
            celda.border = Border(left=borde_grueso if columna in inicios_semana else borde_fino,
                                  right=borde_fino, top=borde_fino, bottom=borde_fino)
            es_nombre = columna == 5 and numero_fila > FILAS_ENCABEZADO
            celda.alignment = a_la_izquierda if es_nombre else centrado
            if numero_fila <= FILAS_ENCABEZADO:
                celda.font = Font(bold=True)
                celda.fill = relleno

    anchos = {1: 12, 2: 15, 3: 10, 4: 14, 5: 32, col_total: 8, col_pct: 8}
    for columna in range(1, ultima_columna + 1):
        hoja.column_dimensions[get_column_letter(columna)].width = anchos.get(columna, 5)

    hoja.freeze_panes = f"{get_column_letter(PRIMERA_COLUMNA_CLASE)}{FILAS_ENCABEZADO + 1}"  # F4
    libro.save(xlsx_path)
