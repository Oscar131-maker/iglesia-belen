"""Tests de logica pura del modulo Asistencia (M10). No requieren base de
datos: cubren el nombre de dia automatico y los campos del comprobante."""

from datetime import date

from app.core.pdf import generar_pdf
from app.modules.asistencia.service import comprobante_campos, nombre_dia_semana


def test_nombre_dia_semana_domingo() -> None:
    assert nombre_dia_semana(date(2026, 8, 2)) == "Domingo"


def test_nombre_dia_semana_martes() -> None:
    assert nombre_dia_semana(date(2026, 8, 4)) == "Martes"


def test_comprobante_campos_incluye_datos() -> None:
    comprobante = {
        "numero_comprobante": 42,
        "nombres": "Juan",
        "apellidos": "Perez",
        "tipo_culto_nombre": "Culto de Oracion",
        "fecha": date(2026, 8, 4),
        "observaciones": "Visito por primera vez",
    }
    campos = dict(comprobante_campos(comprobante))
    assert campos["Hermano"] == "Juan Perez"
    assert campos["Observaciones"] == "Visito por primera vez"


def test_generar_pdf_produce_pdf_valido() -> None:
    pdf = generar_pdf("Comprobante Nº 42", campos=[("Hermano", "Juan Pérez")])
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 500
