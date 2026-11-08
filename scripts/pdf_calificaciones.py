"""PDF "Detalle Calificaciones" del portal académico → Excel listo para cargar en la app.

Uso:
    python scripts/pdf_calificaciones.py "datos/Detalle Calificaciones.pdf"
    python scripts/pdf_calificaciones.py entrada.pdf -o salida.xlsx

Si no se indica la salida, el Excel se guarda junto al PDF con el mismo nombre.
El Excel resultante (columnas #, Código, Estudiante, Correo, P1, P2, Exa) es el que
el profesor sube en Calificaciones dentro de la aplicación.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from riskmap.extraccion.pdf_calificaciones import extraer, guardar_excel  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # tildes y Ñ en la consola de Windows
    parser = argparse.ArgumentParser(description="Convierte el PDF de calificaciones a Excel.")
    parser.add_argument("pdf", type=Path, help="ruta del PDF 'Detalle Calificaciones'")
    parser.add_argument("-o", "--salida", type=Path, help="ruta del Excel (por defecto, junto al PDF)")
    args = parser.parse_args()

    if not (args.pdf.is_file() and args.pdf.suffix.lower() == ".pdf"):
        parser.error(f"no existe el PDF: {args.pdf}")
    salida = args.salida or args.pdf.with_suffix(".xlsx")

    try:
        df = extraer(args.pdf)
        guardar_excel(df, salida)
    except ValueError as error:
        sys.exit(f"  ✖ {error}")
    except PermissionError:
        sys.exit(f"  ✖ No se pudo escribir '{salida}'. Ciérralo si lo tienes abierto en Excel.")

    print(df.to_string(index=False))
    print(f"\n✔ {len(df)} estudiantes exportados a '{salida}'")


if __name__ == "__main__":
    main()
