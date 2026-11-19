"""Carga a uni_alert las inasistencias por semana desde el Excel de pdf_inasistencia.py.

Uso:  python scripts/cargar_inasistencias.py [ruta_semanas.xlsx]
La conexión a MySQL se configura con DB_HOST, DB_PORT, DB_USER, DB_PASS y DB_NAME.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from riskmap.database import consulta  # noqa: E402
from riskmap.services.grupos import listar_grupos  # noqa: E402
from riskmap.services.inasistencias import importar_inasistencias, leer_inasistencias  # noqa: E402


def fallar(mensaje):
    print(f"  ✖ {mensaje}")
    sys.exit(1)


def elegir_grupo():
    with consulta() as cursor:
        grupos = listar_grupos(cursor)
    if not grupos:
        fallar("No hay grupos registrados en la base.")
    print("\nGrupos:")
    for g in grupos:
        print(f"  [{g['id_grupo']}] {g['cod_grupo']} - {g['nombre']} | {g['asignatura']} | {g['periodo']}")
    ids = {g["id_grupo"] for g in grupos}
    while True:
        texto = input("Número del grupo: ").strip()
        if texto.isdigit() and int(texto) in ids:
            return int(texto)
        print("  Escribe uno de los números entre corchetes.")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    print("=== Inasistencias (Excel) → uni_alert ===")
    entrada = sys.argv[1] if len(sys.argv) > 1 else input("\nRuta del Excel: ")
    ruta = Path(entrada.strip().strip('"').strip("'")).expanduser()
    if not (ruta.is_file() and ruta.suffix.lower() == ".xlsx"):
        fallar("Ruta no válida o no es un .xlsx")

    try:
        registros, avisos = leer_inasistencias(ruta)
    except ValueError as error:
        fallar(str(error))
    print(f"\n  {len(registros)} estudiantes en el archivo.")
    for aviso in avisos:
        print(f"  ⚠ {aviso}")

    try:
        id_grupo = elegir_grupo()
    except Exception as error:
        fallar(f"No se pudo consultar la base de datos: {error}")
    print("\n  Se guarda una fila por semana y el % de cada estudiante."
          "\n  Las semanas que ya estaban cargadas se reemplazan con las del archivo.")
    if input(f"¿Cargar las inasistencias en el grupo {id_grupo}? (s/n): ").strip().lower() != "s":
        print("Cancelado, no se cambió nada.")
        return

    try:
        resumen = importar_inasistencias(ruta, id_grupo)
    except ValueError as error:
        fallar(f"{error} No se guardó nada.")
    except Exception as error:
        fallar(f"Error de base de datos: {error}. No se guardó nada.")

    for aviso in resumen["avisos"][len(avisos):]:
        print(f"  ⚠ {aviso}")
    print(f"\n  ✔ {resumen['estudiantes']} estudiantes actualizados ({resumen['semanas']} semanas guardadas), "
          f"{resumen['omitidos']} omitidos.")


if __name__ == "__main__":
    main()
