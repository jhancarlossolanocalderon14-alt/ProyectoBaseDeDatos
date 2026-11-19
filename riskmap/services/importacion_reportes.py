"""Importación web de los reportes PDF del portal: extraer → integrar → validar → guardar.

1. extraer_reportes: identifica cada PDF (notas o inasistencia) y lo pasa a listas y dicts.
2. guardar_temporal: deja lo extraído en instance/importaciones/<token>.json mientras el
   administrador revisa la vista previa (la sesión solo guarda el token).
3. procesar: une ambos reportes en un diccionario por código de estudiante y ejecuta toda la
   carga en una transacción. Con guardar=False la deshace (vista previa); con guardar=True la
   confirma. Así la vista previa muestra exactamente lo que se guardará.
"""

import json
import re
import secrets
import time
import unicodedata
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

from ..database import conectar
from ..extraccion.reportes import CALIFICACIONES, INASISTENCIA, leer_reporte
from .calificaciones import CORTES, guardar_calificaciones, interpretar_calificaciones
from .matriculas import validar_estudiantes, vincular_estudiantes
from .inasistencias import guardar_inasistencias, registros_desde_pdf

MAX_REPORTES = 2
VIGENCIA_SEGUNDOS = 60 * 60
RE_TOKEN = re.compile(r"[A-Za-z0-9_-]{20,64}")


# ---------- 1. Extracción ----------
def _celda(valor):
    """Celda del DataFrame del PDF de notas → texto (NaN y None quedan vacíos)."""
    if valor is None or (isinstance(valor, float) and valor != valor):
        return ""
    return str(valor).strip()


def extraer_reportes(archivos):
    """archivos: [(nombre, flujo)] con uno o dos PDF. Devuelve un dict serializable a JSON:

    {"calificaciones": {"archivo", "filas"} | None,
     "inasistencia": {"archivo", "estudiantes", "clases", "semanas": [[posiciones], ...]} | None}
    """
    if not archivos:
        raise ValueError("Arrastra o selecciona al menos un PDF (notas o inasistencia).")
    if len(archivos) > MAX_REPORTES:
        raise ValueError("Sube como máximo dos PDF: uno de notas y uno de inasistencia.")
    extraido = {CALIFICACIONES: None, INASISTENCIA: None}
    for nombre, flujo in archivos:
        if not nombre.lower().endswith(".pdf"):
            raise ValueError(f"«{nombre}» no es un PDF.")
        try:
            tipo, datos = leer_reporte(flujo)
        except ValueError as error:
            raise ValueError(f"«{nombre}»: {error}") from None
        if extraido[tipo] is not None:
            raise ValueError(f"Los dos archivos son reportes de {tipo} («{extraido[tipo]['archivo']}» y "
                             f"«{nombre}»). Sube uno de notas y uno de inasistencia.")
        if tipo == CALIFICACIONES:
            filas = [list(datos.columns)] + [[_celda(v) for v in fila]
                                             for fila in datos.itertuples(index=False, name=None)]
            extraido[tipo] = {"archivo": nombre, "filas": filas}
        else:
            extraido[tipo] = {
                "archivo": nombre,
                "estudiantes": [{clave: e[clave] for clave in ("codigo", "nombre", "valores", "total", "pct")}
                                for e in datos["estudiantes"]],
                "clases": len(datos["dias"]),
                "semanas": datos["semanas"],  # posiciones de las clases de cada semana
            }
    return extraido


# ---------- 2. Almacenamiento temporal de la vista previa ----------
def _carpeta(instance_path):
    return Path(instance_path) / "importaciones"


def _ruta(instance_path, token):
    if not isinstance(token, str) or not RE_TOKEN.fullmatch(token):
        raise ValueError("La importación pendiente no es válida. Vuelve a subir los reportes.")
    return _carpeta(instance_path) / f"{token}.json"


def limpiar_vencidos(instance_path):
    """Borra las vistas previas abandonadas hace más de una hora."""
    limite = time.time() - VIGENCIA_SEGUNDOS
    for archivo in _carpeta(instance_path).glob("*.json"):
        try:
            if archivo.stat().st_mtime < limite:
                archivo.unlink()
        except OSError:
            pass


def guardar_temporal(instance_path, extraido):
    _carpeta(instance_path).mkdir(parents=True, exist_ok=True)
    limpiar_vencidos(instance_path)
    token = secrets.token_urlsafe(24)
    _ruta(instance_path, token).write_text(json.dumps(extraido, ensure_ascii=False), encoding="utf-8")
    return token


def leer_temporal(instance_path, token):
    ruta = _ruta(instance_path, token)
    try:
        vencido = ruta.stat().st_mtime < time.time() - VIGENCIA_SEGUNDOS
        if not vencido:
            return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    borrar_temporal(instance_path, token)
    raise ValueError("La vista previa venció o ya se usó. Vuelve a subir los reportes.")


def borrar_temporal(instance_path, token):
    try:
        _ruta(instance_path, token).unlink(missing_ok=True)
    except (OSError, ValueError):
        pass


# ---------- 2b. Conversión a Excel ----------
def _numero(texto):
    """Nota del PDF como número si lo es (para que Excel la trate como tal); si no, el texto."""
    try:
        return float(str(texto).replace(",", "."))
    except ValueError:
        return texto


def generar_excel(extraido):
    """Libro de Excel (BytesIO) con los PDF ya extraídos: una hoja por reporte.

    «Calificaciones» conserva las columnas del PDF (#, Código, Estudiante, Correo, P1, P2, Exa), así que
    es el mismo archivo que el docente puede volver a cargar desde «Cargar notas desde Excel».
    «Inasistencia» trae las faltas de cada clase, el total y el porcentaje.
    """
    notas = extraido.get(CALIFICACIONES)
    inasistencia = extraido.get(INASISTENCIA)
    if not notas and not inasistencia:
        raise ValueError("No hay reportes para convertir.")
    libro = Workbook()
    libro.remove(libro.active)
    negrita = Font(bold=True)
    if notas:
        hoja = libro.create_sheet("Calificaciones")
        encabezado, *filas = notas["filas"]
        hoja.append(encabezado)
        numericas = [i for i, nombre in enumerate(encabezado) if nombre in CORTES.keys()]
        for fila in filas:
            hoja.append([_numero(v) if i in numericas and v != "" else v for i, v in enumerate(fila)])
        for celda in hoja[1]:
            celda.font = negrita
        hoja.freeze_panes = "A2"
    if inasistencia:
        hoja = libro.create_sheet("Inasistencia")
        clases = inasistencia["clases"]
        hoja.append(["Código", "Estudiante", *[f"Clase {n}" for n in range(1, clases + 1)],
                     "Total faltas", "% inasistencia"])
        for e in inasistencia["estudiantes"]:
            valores = list(e["valores"])[:clases]
            valores += [None] * (clases - len(valores))
            hoja.append([e["codigo"], e["nombre"], *valores, e["total"], e["pct"]])
            if e["pct"] is not None:
                hoja.cell(hoja.max_row, clases + 4).number_format = "0.0%"
        for celda in hoja[1]:
            celda.font = negrita
        hoja.freeze_panes = "C2"
    for hoja in libro.worksheets:
        hoja.column_dimensions["B"].width = 34
    salida = BytesIO()
    libro.save(salida)
    salida.seek(0)
    return salida


# ---------- 3. Integración por código de estudiante ----------
def _palabras(nombre):
    """Nombre sin tildes ni mayúsculas, como conjunto ordenado de palabras: así
    'PÉREZ ANA' y 'Ana Perez' cuentan como el mismo nombre."""
    texto = unicodedata.normalize("NFD", str(nombre or ""))
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn").casefold()
    return sorted(texto.split())


def integrar(extraido):
    """Une los reportes en un diccionario {codigo: estudiante} (homologación por código).

    Cada estudiante: codigo, nombre, correo (None si solo viene en inasistencia),
    en_notas, en_inasistencia, total_faltas y pct (los del reporte). Devuelve
    (por_codigo, avisos), con avisos sobre datos que no cuadran entre los reportes.
    """
    por_codigo, avisos = {}, []
    notas = extraido.get(CALIFICACIONES)
    inasistencia = extraido.get(INASISTENCIA)

    if notas:
        encabezado = notas["filas"][0]
        i_cod, i_nom, i_correo = (encabezado.index(c) for c in ("Código", "Estudiante", "Correo"))
        for fila in notas["filas"][1:]:
            codigo = fila[i_cod].strip()
            if not codigo:
                continue
            if codigo in por_codigo:
                raise ValueError(f"El código {codigo} está repetido en el reporte de notas.")
            por_codigo[codigo] = {"codigo": codigo, "nombre": fila[i_nom].strip(), "correo": fila[i_correo].strip(),
                                  "en_notas": True, "en_inasistencia": False, "total_faltas": None, "pct": None}

    if inasistencia:
        for estudiante in inasistencia["estudiantes"]:
            codigo = str(estudiante["codigo"]).strip()
            nombre = str(estudiante["nombre"] or "").strip()
            registro = por_codigo.get(codigo)
            if registro is None:
                registro = por_codigo[codigo] = {"codigo": codigo, "nombre": nombre, "correo": None,
                                                 "en_notas": False, "en_inasistencia": False}
                if notas:
                    avisos.append(f"{codigo}: aparece en el reporte de inasistencia pero no en el de notas.")
            elif registro["en_inasistencia"]:
                raise ValueError(f"El código {codigo} está repetido en el reporte de inasistencia.")
            elif _palabras(registro["nombre"]) != _palabras(nombre):
                avisos.append(f"{codigo}: el nombre no coincide entre los reportes («{registro['nombre']}» "
                              f"en notas y «{nombre}» en inasistencia); se usa el de notas.")
            registro.update(en_inasistencia=True, total_faltas=estudiante["total"], pct=estudiante["pct"])
        if notas:
            for registro in por_codigo.values():
                if not registro["en_inasistencia"]:
                    avisos.append(f"{registro['codigo']}: aparece en el reporte de notas pero no en el de inasistencia.")
    return por_codigo, avisos


# ---------- 4. Validación y guardado ----------
def procesar(extraido, id_grupo, id_programa, guardar=False):
    """Integra los reportes y los carga al grupo en una sola transacción.

    Con guardar=False todo se deshace al final (vista previa); con guardar=True se confirma.
    Lanza ValueError si los datos no se pueden cargar; en ese caso no se guarda nada.
    """
    notas = extraido.get(CALIFICACIONES)
    inasistencia = extraido.get(INASISTENCIA)
    if not notas and not inasistencia:
        raise ValueError("No hay reportes para importar.")

    por_codigo, avisos = integrar(extraido)
    registros_notas = []
    if notas:
        registros_notas, _, ignoradas = interpretar_calificaciones(notas["filas"], permitir_vacio=True)
        if ignoradas:
            avisos.append(f"{', '.join(ignoradas)}: viene en 0 para todos los estudiantes; se toma como corte "
                          "aún sin calificar y no se guarda.")
        if not registros_notas:
            avisos.append("El reporte de notas no trae calificaciones para guardar; solo se vinculan los estudiantes.")
    registros_faltas = []
    if inasistencia:
        registros_faltas, avisos_faltas = registros_desde_pdf(inasistencia["estudiantes"], inasistencia["semanas"])
        avisos.extend(avisos_faltas)
    estudiantes = validar_estudiantes([(r["codigo"], r["nombre"], r["correo"]) for r in por_codigo.values()])

    resumen = {"estudiantes": {"nuevos": 0, "sin_correo": 0, "correos_completados": 0,
                               "vinculados": 0, "ya_en_grupo": 0},
               "calificaciones": {"creados": 0, "actualizados": 0, "notas": 0},
               "inasistencia": {"estudiantes": 0, "semanas": 0, "omitidos": 0, "avisos": avisos}}
    conexion = conectar()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True)
        # Serializa las cargas al mismo grupo.
        cursor.execute("SELECT id_grupo FROM grupo WHERE id_grupo = %s FOR UPDATE", (id_grupo,))
        if cursor.fetchone() is None:
            raise ValueError("El grupo seleccionado no existe.")
        cursor.execute("""SELECT g.cod_grupo, g.nombre, a.nombre AS asignatura, a.semestre, p.nombre AS periodo
                          FROM grupo g
                          JOIN asignatura a ON a.id_asignatura = g.id_asignatura
                          JOIN periodo p ON p.id_periodo = g.id_periodo
                          WHERE g.id_grupo = %s""", (id_grupo,))
        grupo = cursor.fetchone()
        cursor.execute("SELECT nombre FROM programa WHERE id_programa = %s", (id_programa,))
        programa = cursor.fetchone()
        if programa is None:
            raise ValueError("El programa seleccionado no existe.")

        estados = vincular_estudiantes(cursor, id_grupo, id_programa, estudiantes, resumen["estudiantes"])
        sin_correo = resumen["estudiantes"]["sin_correo"]
        if sin_correo:
            avisos.append(f"{sin_correo} estudiante(s) nuevo(s) se crean sin correo porque el reporte de "
                          "inasistencia no lo trae; se completará al importar el PDF de notas del grupo.")
        guardar_calificaciones(cursor, id_grupo, registros_notas, resumen["calificaciones"])
        if inasistencia:
            guardar_inasistencias(cursor, id_grupo, registros_faltas, resumen["inasistencia"])
        if guardar:
            conexion.commit()
        else:
            conexion.rollback()
    except Exception:
        conexion.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        conexion.close()

    semanas_guardadas = resumen["inasistencia"].pop("guardados", {})
    del resumen["inasistencia"]["avisos"]  # ya están en `avisos`
    notas_por_codigo = {codigo: notas_guardadas for _, codigo, notas_guardadas in registros_notas}
    porcentajes = {codigo: porcentaje for _, codigo, _, _, porcentaje in registros_faltas}
    filas = []
    for registro in sorted(por_codigo.values(), key=lambda r: (_palabras(r["nombre"]), r["codigo"])):
        codigo = registro["codigo"]
        guardadas = notas_por_codigo.get(codigo, {})
        filas.append({**registro,
                      "estado": estados.get(codigo),
                      "notas": {columna: str(guardadas[corte]) for columna, corte in CORTES.items()
                                if corte in guardadas},
                      "porcentaje": porcentajes.get(codigo),
                      "semanas_guardadas": semanas_guardadas.get(codigo)})
    cambios = (resumen["estudiantes"]["nuevos"] + resumen["estudiantes"]["vinculados"]
               + resumen["calificaciones"]["notas"] + resumen["inasistencia"]["estudiantes"])
    return {"grupo": grupo, "programa": programa["nombre"],
            "semanas": len(inasistencia["semanas"]) if inasistencia else None,
            "archivos": {tipo: datos["archivo"] for tipo, datos in extraido.items() if datos},
            "resumen": resumen, "avisos": avisos, "estudiantes": filas, "hay_cambios": cambios > 0}
