"""PDF "Reporte de inasistencia" del portal académico → Excel agrupado por semanas.

Uso:
    python scripts/pdf_inasistencia.py datos/reporteInasistencia123.pdf
    python scripts/pdf_inasistencia.py reporte.pdf --titulo "Bases de Datos - Grupo 1"
    python scripts/pdf_inasistencia.py            # modo interactivo: pide las rutas

El Excel se guarda junto al PDF como <nombre>_semanas.xlsx (sin sobrescribir uno
existente) y es el que se carga a la base con scripts/cargar_inasistencias.py.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from riskmap.extraccion.pdf_inasistencia import guardar_excel, leer_pdf, titulo_desde_archivo  # noqa: E402


def salida_disponible(ruta: Path) -> Path:
    """La ruta si está libre; si no, ruta_1, ruta_2..."""
    if not ruta.exists():
        return ruta
    n = 1
    while ruta.with_name(f"{ruta.stem}_{n}{ruta.suffix}").exists():
        n += 1
    return ruta.with_name(f"{ruta.stem}_{n}{ruta.suffix}")


def convertir(pdf_path: Path, titulo: str | None = None) -> Path:
    datos = leer_pdf(pdf_path)
    print(f"  {len(datos['estudiantes'])} estudiantes, {len(datos['dias'])} clases, "
          f"{len(datos['semanas'])} semanas:")
    for n, pos in enumerate(datos["semanas"], start=1):
        print(f"    Semana {n}: {' '.join(datos['dias'][p] for p in pos)}")

    xlsx_path = salida_disponible(pdf_path.with_name(f"{pdf_path.stem}_semanas.xlsx"))
    guardar_excel(datos, xlsx_path, titulo or titulo_desde_archivo(pdf_path))
    print(f"\n  ✔ Guardado: {xlsx_path}")
    return xlsx_path


def convertir_con_mensajes(ruta: Path, titulo: str | None) -> bool:
    try:
        convertir(ruta, titulo)
        return True
    except PermissionError:
        print("  ✖ No se pudo escribir el Excel. Ciérralo si lo tienes abierto.")
    except ValueError as error:
        print(f"  ✖ {error}")
    return False


def interactivo():
    print("=== Reporte de inasistencia: PDF → Excel ===")
    while True:
        entrada = input("\nPega la ruta del PDF (Enter para salir): ").strip().strip('"').strip("'")
        if not entrada:
            break
        ruta = Path(entrada).expanduser()
        if not (ruta.is_file() and ruta.suffix.lower() == ".pdf"):
            print("  Ruta no válida o no es un PDF.")
            continue
        por_defecto = titulo_desde_archivo(ruta)
        titulo = input(f"Título (Enter = '{por_defecto}'): ").strip() or None
        convertir_con_mensajes(ruta, titulo)


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # tildes y Ñ en la consola de Windows
    parser = argparse.ArgumentParser(description="Convierte el PDF de inasistencia a Excel por semanas.")
    parser.add_argument("pdf", type=Path, nargs="?", help="ruta del PDF (sin ella, modo interactivo)")
    parser.add_argument("-t", "--titulo", help="título de la primera fila del Excel")
    args = parser.parse_args()

    if args.pdf is None:
        interactivo()
        return
    if not (args.pdf.is_file() and args.pdf.suffix.lower() == ".pdf"):
        parser.error(f"no existe el PDF: {args.pdf}")
    if not convertir_con_mensajes(args.pdf, args.titulo):
        sys.exit(1)


if __name__ == "__main__":
    main()
