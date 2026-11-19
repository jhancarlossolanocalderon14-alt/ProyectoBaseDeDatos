"""Mapa de riesgo académico: Programa → Semestre → Asignatura → Estudiante y priorización.

Lo consultan el Director de Programa (todo su programa) y el docente (solo lo que sale de
sus propios grupos, en los programas donde dicta). Son vistas de solo lectura: el puntaje
se calcula con services/alertas.py.
"""

from functools import wraps

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.exceptions import HTTPException

from ..auth import requiere_rol
from ..database import MENSAJE_ESQUEMA_ANTERIOR, conectar, es_esquema_anterior
from ..services import alertas

bp = Blueprint("riesgo", __name__)


def _entero(nombre):
    """Parámetro entero de la URL, None si no viene y 404 si no es un número."""
    valor = request.args.get(nombre, "").strip()
    if not valor:
        return None
    if not valor.isdigit():
        abort(404)
    return int(valor)


def _elegir(opciones, clave, solicitado):
    """La opción solicitada (404 si no existe) o la primera de la lista (None si está vacía)."""
    if solicitado is None:
        return opciones[0] if opciones else None
    for opcion in opciones:
        if opcion[clave] == solicitado:
            return opcion
    abort(404)


def cargar_contexto():
    """Programa y periodo que se consultan y sus matrículas ya evaluadas."""
    usuario = session["usuario"]
    es_director = usuario.get("rol") == "director_programa"
    # El docente solo ve los datos de sus grupos; el Director, los de todo su programa.
    id_docente = None if es_director else usuario.get("id_usuario")
    conexion = conectar()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True)
        programas = alertas.listar_programas(cursor, id_docente)
        periodos = alertas.listar_periodos(cursor)
        solicitado = _entero("programa")
        if es_director:
            # El Director solo ve su programa, aunque escriba otro en la URL.
            if solicitado is not None and solicitado != usuario.get("id_programa"):
                abort(404)
            programas = [p for p in programas if p["id_programa"] == usuario.get("id_programa")]
            solicitado = None
        programa = _elegir(programas, "id_programa", solicitado)
        periodo = _elegir(periodos, "id_periodo", _entero("periodo"))
        evaluadas, niveles = [], []
        if programa and periodo:
            reglas, niveles = alertas.cargar_reglas(cursor)
            filas = alertas.consultar_resumen(cursor, periodo["id_periodo"], programa["id_programa"],
                                              id_usuario_docente=id_docente)
            evaluadas = alertas.evaluar(filas, reglas, niveles)
    finally:
        if cursor is not None:
            cursor.close()
        conexion.close()
    filtros = {}
    if programa:
        filtros["programa"] = programa["id_programa"]
    if periodo:
        filtros["periodo"] = periodo["id_periodo"]
    return {"programa": programa, "periodo": periodo, "programas": programas, "periodos": periodos,
            "evaluadas": evaluadas, "niveles": niveles, "filtros": filtros, "es_director": es_director}


def vista_riesgo(funcion):
    """Exige el rol, carga el contexto y lo pasa a la vista como primer argumento."""
    @wraps(funcion)
    @requiere_rol("director_programa", "docente")
    def envoltura(*args, **kwargs):
        try:
            contexto = cargar_contexto()
        except HTTPException:
            raise
        except Exception as error:
            current_app.logger.exception("No se pudo consultar el mapa de riesgo")
            flash(MENSAJE_ESQUEMA_ANTERIOR if es_esquema_anterior(error) else
                  "No se pudo consultar el mapa de riesgo. Verifica la conexión a la base de datos.", "error")
            return render_template("riesgo/sin_conexion.html", titulo="Mapa de riesgo"), 503
        return funcion(contexto, *args, **kwargs)
    return envoltura


@bp.get("/riesgo")
@vista_riesgo
def programa(ctx):
    estudiantes = alertas.resumen_estudiantes(ctx["evaluadas"], ctx["niveles"])
    return render_template("riesgo/programa.html", titulo="Mapa de riesgo", ctx=ctx,
                           distribucion=alertas.contar_niveles(estudiantes),
                           matriculas=alertas.contar_niveles(ctx["evaluadas"]),
                           semestres=alertas.indicadores_por_semestre(ctx["evaluadas"]),
                           prioritarios=alertas.ordenar_por_prioridad(estudiantes)[:5])


@bp.get("/riesgo/semestre/<int:numero>")
@vista_riesgo
def semestre(ctx, numero):
    del_semestre = [m for m in ctx["evaluadas"] if m["semestre"] == numero]
    return render_template("riesgo/semestre.html", titulo=f"Semestre {numero}", ctx=ctx, numero=numero,
                           distribucion=alertas.contar_niveles(del_semestre),
                           asignaturas=alertas.indicadores_por_asignatura(del_semestre))


@bp.get("/riesgo/asignatura/<int:id_asignatura>")
@vista_riesgo
def asignatura(ctx, id_asignatura):
    matriculas = [m for m in ctx["evaluadas"] if m["id_asignatura"] == id_asignatura]
    if not matriculas:
        abort(404)
    return render_template("riesgo/asignatura.html", titulo=matriculas[0]["asignatura"], ctx=ctx,
                           asignatura=matriculas[0], distribucion=alertas.contar_niveles(matriculas),
                           matriculas=alertas.ordenar_por_prioridad(matriculas))


@bp.get("/riesgo/estudiante/<codigo>")
@vista_riesgo
def estudiante(ctx, codigo):
    ordenados = alertas.ordenar_por_codigo(alertas.resumen_estudiantes(ctx["evaluadas"], ctx["niveles"]))
    encontrado = alertas.buscar_por_codigo(ordenados, codigo)
    if encontrado is None:
        abort(404)
    return render_template("riesgo/estudiante.html", titulo=encontrado["estudiante"], ctx=ctx,
                           estudiante=encontrado, puntos_roja=alertas.PUNTOS_POR_ROJA,
                           puntos_amarilla=alertas.PUNTOS_POR_AMARILLA)


@bp.get("/riesgo/priorizacion")
@vista_riesgo
def priorizacion(ctx):
    estudiantes = alertas.ordenar_por_prioridad(alertas.resumen_estudiantes(ctx["evaluadas"], ctx["niveles"]))
    return render_template("riesgo/priorizacion.html", titulo="Cola de priorización", ctx=ctx,
                           estudiantes=estudiantes)


@bp.get("/riesgo/buscar")
@vista_riesgo
def buscar(ctx):
    codigo = request.args.get("codigo", "").strip()
    ordenados = alertas.ordenar_por_codigo(alertas.resumen_estudiantes(ctx["evaluadas"], ctx["niveles"]))
    if codigo and alertas.buscar_por_codigo(ordenados, codigo):
        return redirect(url_for("riesgo.estudiante", codigo=codigo, **ctx["filtros"]))
    flash(f"No hay ningún estudiante con el código «{codigo}» en este programa y periodo."
          if codigo else "Escribe el código del estudiante que quieres buscar.", "error")
    return redirect(url_for("riesgo.programa", **ctx["filtros"]))
