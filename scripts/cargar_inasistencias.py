"""Carga las inasistencias de un corte a uni_alert desde el Excel de pdf_inasistencia.py.

Uso:  python scripts/cargar_inasistencias.py [ruta_semanas.xlsx]
La conexión a MySQL se configura con DB_HOST, DB_PORT, DB_USER, DB_PASS y DB_NAME.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from riskmap.services.inasistencias import importar_inasistencias, leer_inasistencias, listar_grupos  # noqa: E402


def fallar(mensaje):
    print(f"  ✖ {mensaje}")
    sys.exit(1)


def elegir_grupo():
    grupos = listar_grupos()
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


def elegir_corte():
    while True:
        texto = input("Corte a cargar (1, 2 o 3): ").strip()
        if texto in ("1", "2", "3"):
            return int(texto)
        print("  Debe ser 1, 2 o 3.")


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
    corte = elegir_corte()
    print("\n  Se guardará TOTAL menos lo registrado en los cortes anteriores."
          "\n  Si este corte ya estaba cargado, se sobrescribe.")
    if input(f"¿Cargar el corte {corte} en el grupo {id_grupo}? (s/n): ").strip().lower() != "s":
        print("Cancelado, no se cambió nada.")
        return

    try:
        resumen = importar_inasistencias(ruta, id_grupo, corte)
    except ValueError as error:
        fallar(f"{error} No se guardó nada.")
    except Exception as error:
        fallar(f"Error de base de datos: {error}. No se guardó nada.")

    for aviso in resumen["avisos"][len(avisos):]:
        print(f"  ⚠ {aviso}")
    print(f"\n  ✔ Corte {corte}: {resumen['creados']} registros creados, "
          f"{resumen['actualizados']} actualizados, {resumen['omitidos']} omitidos.")


if __name__ == "__main__":
    main()
