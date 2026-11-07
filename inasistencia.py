import re
import unicodedata
from pathlib import Path

import pdfplumber
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

TITULO_POR_DEFECTO = "Inasistencia - Algoritmia y Programación II - Grupo 2 T01D"
NOMBRE_HOJA = "Datos"

DIAS = {
    "lu": "Lu", "lunes": "Lu",
    "ma": "Ma", "martes": "Ma",
    "mi": "Mi", "miercoles": "Mi",
    "ju": "Ju", "jueves": "Ju",
    "vi": "Vi", "viernes": "Vi",
    "sa": "Sa", "sabado": "Sa",
}
ORDEN_DIA = {"Lu": 0, "Ma": 1, "Mi": 2, "Ju": 3, "Vi": 4, "Sa": 5}


# ---------- Utilidades ----------
def limpiar(valor):
    if valor is None:
        return ""
    return re.sub(r"\s+", " ", str(valor)).strip()


def normalizar(texto):
    texto = unicodedata.normalize("NFD", str(texto))
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return texto.strip().casefold()


def identificar_dia(valor):
    return DIAS.get(normalizar(limpiar(valor)).rstrip("."), "")


def salida_disponible(ruta: Path) -> Path:
    if not ruta.exists():
        return ruta
    n = 1
    while ruta.with_name(f"{ruta.stem}_{n}{ruta.suffix}").exists():
        n += 1
    return ruta.with_name(f"{ruta.stem}_{n}{ruta.suffix}")


def a_numero(valor):
    """'' -> None, '2' -> 2, '1,5' -> 1.5; si no es número lo deja como texto."""
    v = limpiar(valor)
    if v == "":
        return None
    try:
        n = float(v.replace(",", "."))
        return int(n) if n.is_integer() else n
    except ValueError:
        return v


def a_porcentaje(valor):
    """'6%' -> 0.06 (para mostrarlo como porcentaje real en Excel)."""
    v = limpiar(valor)
    if v == "":
        return None
    try:
        return float(v.replace("%", "").replace(",", ".")) / 100
    except ValueError:
        return v


# ---------- Lectura del PDF ----------
def extraer_filas(pdf_path):
    """Todas las filas de todas las tablas del PDF, limpias y del mismo ancho."""
    filas = []
    with pdfplumber.open(pdf_path) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    f = [limpiar(v) for v in (fila or [])]
                    if any(f):
                        filas.append(f)
    if not filas:
        return []
    ancho = max(len(f) for f in filas)
    return [f + [""] * (ancho - len(f)) for f in filas]


def es_fila_dias(fila):
    """La fila con Lu, Mi, Ju... (una por clase), no la de 'LUNES' del horario."""
    return sum(1 for v in fila if identificar_dia(v)) >= 3


def agrupar_semanas(dias):
    """Agrupa los días en semanas: una semana nueva empieza cuando el día
    no avanza respecto al anterior (Lu Mi Ju | Mi | Lu Mi ...)."""
    semanas, previo = [], None
    for pos, d in enumerate(dias):
        orden = ORDEN_DIA[d]
        if previo is None or orden <= previo:
            semanas.append([])
        semanas[-1].append(pos)
        previo = orden
    return semanas


def procesar(filas):
    """Devuelve dict con horario, estudiantes, días y semanas."""
    fila_dias = next((f for f in filas if es_fila_dias(f)), None)
    if fila_dias is None:
        raise ValueError("No encontré la fila con los días (Lu, Mi, Ju...). ¿El PDF es escaneado?")

    cols_sesion = [i for i, v in enumerate(fila_dias) if identificar_dia(v)]
    dias = [identificar_dia(fila_dias[i]) for i in cols_sesion]
    semanas = agrupar_semanas(dias)

    # Columnas de código y nombre
    norm_dias = [normalizar(v) for v in fila_dias]
    i_cod = norm_dias.index("codigo") if "codigo" in norm_dias else 3
    i_nom = norm_dias.index("nombre") if "nombre" in norm_dias else i_cod + 1

    # Columnas de Total y %
    i_total = i_pct = None
    for f in filas:
        for i, v in enumerate(f):
            n = normalizar(v)
            if n == "total" and i_total is None:
                i_total = i
            elif n in {"%", "porcentaje"} and i_pct is None:
                i_pct = i
    ancho = len(fila_dias)
    if i_total is None:
        i_total = ancho - 2
    if i_pct is None:
        i_pct = ancho - 1

    horario, estudiantes = [], []
    for f in filas:
        if es_fila_dias(f):
            continue
        if re.fullmatch(r"\d{5,}", f[i_cod]):
            estudiantes.append({
                "codigo": int(f[i_cod]),
                "nombre": f[i_nom],
                "valores": [a_numero(f[i]) for i in cols_sesion],
                "total": a_numero(f[i_total]),
                "pct": a_porcentaje(f[i_pct]),
            })
        elif identificar_dia(f[0]) and not f[i_cod]:
            horario.append((f[0], f[1], f[2]))  # Día, Hora, Salón

    if not estudiantes:
        raise ValueError("No encontré filas de estudiantes (código numérico).")
    return {"horario": horario, "estudiantes": estudiantes, "dias": dias, "semanas": semanas}


# ---------- Excel ----------
def guardar_excel(datos, xlsx_path, titulo):
    dias, semanas = datos["dias"], datos["semanas"]
    n_ses = len(dias)
    COL0 = 6                                  # primera columna de sesiones (F)
    col_total, col_pct = COL0 + n_ses, COL0 + n_ses + 1
    ultima = col_pct

    relleno = PatternFill("solid", fgColor="D9EAF7")
    fino = Side(style="thin", color="808080")
    grueso = Side(style="medium", color="808080")
    centro = Alignment(horizontal="center", vertical="center", wrap_text=True)
    izq = Alignment(horizontal="left", vertical="center")

    wb = Workbook()
    ws = wb.active
    ws.title = NOMBRE_HOJA

    # Título
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ultima)
    ws.cell(1, 1, titulo).font = Font(bold=True, size=12)
    ws.cell(1, 1).fill = relleno
    ws.cell(1, 1).alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 22

    # Encabezados fijos (combinados en filas 2-3)
    fijos = ["DIA", "HORA", "SALON", "CODIGO", "NOMBRE"]
    for c, texto in enumerate(fijos, start=1):
        ws.cell(2, c, texto)
        ws.merge_cells(start_row=2, start_column=c, end_row=3, end_column=c)
    ws.cell(2, col_total, "TOTAL")
    ws.merge_cells(start_row=2, start_column=col_total, end_row=3, end_column=col_total)
    ws.cell(2, col_pct, "%")
    ws.merge_cells(start_row=2, start_column=col_pct, end_row=3, end_column=col_pct)

    # Encabezado por semanas: SEMANA N combinada sobre sus días
    inicios_semana = set()
    for n, posiciones in enumerate(semanas, start=1):
        c1, c2 = COL0 + posiciones[0], COL0 + posiciones[-1]
        inicios_semana.add(c1)
        ws.cell(2, c1, f"SEMANA {n}")
        if c2 > c1:
            ws.merge_cells(start_row=2, start_column=c1, end_row=2, end_column=c2)
        for p in posiciones:
            ws.cell(3, COL0 + p, dias[p])

    # Filas: primero el horario (Día/Hora/Salón), luego los estudiantes
    fila = 4
    for d, h, s in datos["horario"]:
        ws.cell(fila, 1, d); ws.cell(fila, 2, h); ws.cell(fila, 3, s)
        fila += 1
    for e in datos["estudiantes"]:
        ws.cell(fila, 4, e["codigo"])
        ws.cell(fila, 5, e["nombre"])
        for p, v in enumerate(e["valores"]):
            if v is not None:
                ws.cell(fila, COL0 + p, v)
        if e["total"] is not None:
            ws.cell(fila, col_total, e["total"])
        if e["pct"] is not None:
            ws.cell(fila, col_pct, e["pct"])
            ws.cell(fila, col_pct).number_format = "0%"
        fila += 1
    ultima_fila = fila - 1

    # Formato
    for r in range(2, ultima_fila + 1):
        for c in range(1, ultima + 1):
            celda = ws.cell(r, c)
            celda.border = Border(
                left=grueso if c in inicios_semana else fino,
                right=fino, top=fino, bottom=fino,
            )
            celda.alignment = izq if (c == 5 and r > 3) else centro
            if r <= 3:
                celda.font = Font(bold=True)
                celda.fill = relleno

    anchos = {1: 12, 2: 15, 3: 10, 4: 14, 5: 32, col_total: 8, col_pct: 8}
    for c in range(1, ultima + 1):
        ws.column_dimensions[get_column_letter(c)].width = anchos.get(c, 5)

    ws.freeze_panes = "F4"
    wb.save(xlsx_path)


# ---------- Proceso principal ----------
def convertir(pdf_path: Path, titulo: str):
    filas = extraer_filas(pdf_path)
    if not filas:
        print("  ⚠ No se encontraron tablas. ¿Es un PDF escaneado? Necesitaría OCR.")
        return
    datos = procesar(filas)

    print(f"  {len(datos['estudiantes'])} estudiantes, {len(datos['dias'])} clases, {len(datos['semanas'])} semanas:")
    for n, pos in enumerate(datos["semanas"], start=1):
        print(f"    Semana {n}: {' '.join(datos['dias'][p] for p in pos)}")

    xlsx_path = salida_disponible(pdf_path.with_name(f"{pdf_path.stem}_semanas.xlsx"))
    guardar_excel(datos, xlsx_path, titulo)
    print(f"\n  ✔ Guardado: {xlsx_path}")


def main():
    print("=== Reporte de inasistencia: PDF → Excel ===")
    while True:
        entrada = input("\nPega la ruta del PDF (Enter para salir): ").strip().strip('"').strip("'")
        if not entrada:
            break
        ruta = Path(entrada).expanduser()
        if not (ruta.is_file() and ruta.suffix.lower() == ".pdf"):
            print("  Ruta no válida o no es un PDF.")
            continue
        titulo = input(f"Título (Enter = '{TITULO_POR_DEFECTO}'): ").strip() or TITULO_POR_DEFECTO
        try:
            convertir(ruta, titulo)
        except PermissionError:
            print("  ✖ No se pudo escribir el Excel. Ciérralo si lo tienes abierto.")
        except Exception as e:
            print(f"  ✖ Error: {e}")


if __name__ == "__main__":
    main()