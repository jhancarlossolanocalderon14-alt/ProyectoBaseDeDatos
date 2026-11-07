"""Excel de inasistencia → MySQL (base uni_alert).

Atajo a riskMapUSB/carga_inasistencias.py, que tiene la lógica real. Antes este
script creaba sus propias tablas (estudiante, matricula, inasistencia por clase),
incompatibles con uni_alert; ahora escribe en la tabla `inasistencia` de uni_alert
(totales por corte), la misma que usa la aplicación web.

Uso:  python "Cambios a BD.py" [ruta.xlsx]
La conexión se configura con DB_HOST, DB_PORT, DB_USER, DB_PASS y DB_NAME.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "riskMapUSB"))

from carga_inasistencias import main  # noqa: E402

if __name__ == "__main__":
    main()
