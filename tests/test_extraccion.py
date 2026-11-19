"""Extracción de los reportes PDF (riskmap/extraccion) sin necesidad de PDF reales."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from riskmap.extraccion import pdf_calificaciones, pdf_inasistencia as ina
from riskmap.services.inasistencias import leer_inasistencias, registros_desde_pdf

DATOS = Path(__file__).resolve().parents[1] / "datos"


def palabra(texto, x0, top, ancho=None):
    ancho = ancho if ancho is not None else 6 * len(texto)
    return {"text": texto, "x0": x0, "x1": x0 + ancho, "top": top, "bottom": top + 10}


def pdf_falso(paginas):
    """Sustituye pdfplumber.open por páginas con las palabras indicadas."""
    pdf = MagicMock()
    pdf.__enter__.return_value.pages = [
        MagicMock(height=800, **{"extract_words.return_value": palabras}) for palabras in paginas]
    return patch("riskmap.extraccion.pdf_calificaciones.pdfplumber.open", return_value=pdf)


ENCABEZADO = [palabra("#", 40, 100), palabra("Código", 60, 100), palabra("Estudiante", 150, 100),
              palabra("Correo", 300, 100), palabra("P1", 450, 100, 12), palabra("P2", 490, 100, 12),
              palabra("Exa", 530, 100, 18)]


class CalificacionesPdfTests(unittest.TestCase):
    def test_reads_rows_by_column_position(self):
        filas = [palabra("1", 40, 120, 5), palabra("000123456789", 60, 120), palabra("ANA", 150, 120),
                 palabra("PEREZ", 180, 120), palabra("ana@test.co", 300, 120),
                 palabra("4.5", 452, 120, 10), palabra("3.0", 532, 120, 13),
                 palabra("2", 40, 140, 5), palabra("000987654321", 60, 140), palabra("LUIS", 150, 140),
                 palabra("luis@test.co", 300, 140), palabra("0.0", 492, 140, 10),
                 palabra("", 600, 140), palabra("Volver", 40, 200)]
        with pdf_falso([ENCABEZADO + filas]):
            df = pdf_calificaciones.extraer("reporte.pdf")
        self.assertEqual(list(df.columns), ["#", "Código", "Estudiante", "Correo", "P1", "P2", "Exa"])
        ana, luis = df.to_dict("records")
        self.assertEqual((ana["#"], ana["Código"], ana["Estudiante"], ana["Correo"]),
                         (1, "000123456789", "ANA PEREZ", "ana@test.co"))
        self.assertEqual((ana["P1"], ana["Exa"]), (4.5, 3.0))
        self.assertTrue(ana["P2"] != ana["P2"])  # NaN: sin nota en P2
        self.assertEqual(luis["P2"], 0.0)

    def test_without_table_raises_clear_error(self):
        with pdf_falso([[palabra("Bienvenido", 40, 100)]]), self.assertRaisesRegex(ValueError, "tabla de calificaciones"):
            pdf_calificaciones.extraer("otro.pdf")
        with pdf_falso([ENCABEZADO + [palabra("Volver", 40, 200)]]), \
                self.assertRaisesRegex(ValueError, "ninguna fila"):
            pdf_calificaciones.extraer("vacio.pdf")


class InasistenciaPdfTests(unittest.TestCase):
    def test_helpers(self):
        self.assertEqual([ina.identificar_dia(v) for v in ("Lu", "Miércoles.", "JUEVES", "Hora")],
                         ["Lu", "Mi", "Ju", ""])
        self.assertEqual([ina.a_numero(v) for v in ("", "2", "1,5", "x")], [None, 2, 1.5, "x"])
        self.assertEqual([ina.a_porcentaje(v) for v in ("", "6%", "12,5 %")], [None, 0.06, 0.125])
        self.assertEqual(ina.agrupar_semanas(["Lu", "Mi", "Ju", "Mi", "Lu", "Mi", "Mi"]),
                         [[0, 1, 2], [3], [4, 5], [6]])
        self.assertEqual(ina.titulo_desde_archivo(Path("x/reporte123.pdf")), "Inasistencia - reporte123")

    def filas(self):
        return [
            ["Día", "Hora", "Salón", "Código", "Nombre", "Lu", "Mi", "Ju", "Mi", "Total", "%"],
            ["LUNES", "7:00-9:00", "A101", "", "", "", "", "", "", "", ""],
            ["", "", "", "000123", "ANA PEREZ", "1", "", "2", "", "3", "6%"],
            ["", "", "", "456789", "LUIS GOMEZ", "", "", "", "1", "1", "2%"],
        ]

    def test_procesar_groups_weeks_and_keeps_code_as_text(self):
        datos = ina.procesar(self.filas())
        self.assertEqual(datos["dias"], ["Lu", "Mi", "Ju", "Mi"])
        self.assertEqual(datos["semanas"], [[0, 1, 2], [3]])
        self.assertEqual(datos["horario"], [("LUNES", "7:00-9:00", "A101")])
        ana = datos["estudiantes"][0]
        self.assertEqual(ana["codigo"], "000123")  # conserva el cero inicial
        self.assertEqual((ana["valores"], ana["total"], ana["pct"]), ([1, None, 2, None], 3, 0.06))

    def test_procesar_rejects_reports_without_days_or_students(self):
        with self.assertRaisesRegex(ValueError, "días"):
            ina.procesar([["Código", "Nombre", "Total"]])
        with self.assertRaisesRegex(ValueError, "estudiantes"):
            ina.procesar(self.filas()[:2])

    def test_excel_round_trip_with_attendance_loader(self):
        """El Excel que genera la extracción es el que carga services/inasistencias.py."""
        datos = ina.procesar(self.filas())
        with tempfile.TemporaryDirectory() as carpeta:
            salida = Path(carpeta) / "semanas.xlsx"
            ina.guardar_excel(datos, salida, "Prueba")
            registros, avisos = leer_inasistencias(salida)
        # Semanas del Excel: SEMANA 1 = Lu Mi Ju, SEMANA 2 = Mi (igual que agrupar_semanas).
        self.assertEqual([r[1:] for r in registros],
                         [("000123", {1: 3, 2: 0}, 3, 6.0), ("456789", {1: 0, 2: 1}, 1, 2.0)])
        self.assertEqual(avisos, [])
        # El PDF y su Excel dan exactamente los mismos registros.
        self.assertEqual(registros_desde_pdf(datos["estudiantes"], datos["semanas"])[0][0][1:], registros[0][1:])

    def test_real_report_if_available(self):
        reportes = sorted(DATOS.glob("reporteInasistencia*.pdf")) if DATOS.is_dir() else []
        if not reportes:
            self.skipTest("No hay reportes reales en datos/ (están fuera de git por privacidad).")
        datos = ina.leer_pdf(reportes[0])
        self.assertTrue(datos["estudiantes"])
        self.assertEqual(sum(len(s) for s in datos["semanas"]), len(datos["dias"]))
        for estudiante in datos["estudiantes"]:
            self.assertEqual(len(estudiante["valores"]), len(datos["dias"]))


if __name__ == "__main__":
    unittest.main()
