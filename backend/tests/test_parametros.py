"""Tests de validacion de parametros (M02). No requieren base de datos."""

import pytest
from pydantic import ValidationError

from app.modules.parametros.schemas import validar_valor


def test_validar_valor_con_esquema_registrado() -> None:
    resultado = validar_valor("membresia.inasistencias_maximas", {"cantidad": 12})
    assert resultado == {"cantidad": 12}


def test_validar_valor_rechaza_tipo_incorrecto() -> None:
    with pytest.raises(ValidationError):
        validar_valor("membresia.inasistencias_maximas", {"cantidad": "doce"})


def test_validar_valor_sin_esquema_registrado_pasa_libre() -> None:
    valor = {"cualquier": "cosa"}
    assert validar_valor("clave.sin.esquema", valor) == valor
