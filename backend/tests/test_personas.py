"""Tests de la normalizacion de nombres del modulo Personas (M05). No
requieren base de datos."""

from app.modules.personas.service import normalizar_nombre_completo


def test_normaliza_tildes_y_mayusculas() -> None:
    assert normalizar_nombre_completo("José", "Pérez") == "jose perez"


def test_normaliza_espacios_extra() -> None:
    assert normalizar_nombre_completo("  Ana  ", "  Lopez  ") == "ana lopez"


def test_nombres_distintos_no_colisionan() -> None:
    assert normalizar_nombre_completo("Juan", "Perez") != normalizar_nombre_completo("Juana", "Perez")
