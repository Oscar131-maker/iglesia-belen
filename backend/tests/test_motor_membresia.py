"""Tests de tabla del motor de membresia (M13).

TODO: reemplazar los casos de ejemplo con los de los anexos de
agosto/febrero 2026 del documento original.
"""

from datetime import date

import pytest

from app.modules.membresia.motor import (
    EstadoMembresia,
    InsumoCalculoEstado,
    calcular_nuevo_estado,
)


@pytest.mark.parametrize(
    ("inasistencias", "en_disciplina", "en_restauracion", "esperado"),
    [
        (0, False, False, EstadoMembresia.ACTIVO),
        (12, False, False, EstadoMembresia.INACTIVO),
        (0, True, False, EstadoMembresia.DISCIPLINA),
        (0, False, True, EstadoMembresia.RESTAURACION),
    ],
)
def test_calcular_nuevo_estado(
    inasistencias: int, en_disciplina: bool, en_restauracion: bool, esperado: EstadoMembresia
) -> None:
    insumo = InsumoCalculoEstado(
        miembro_id="m-1",
        estado_actual=EstadoMembresia.ACTIVO,
        inasistencias_consecutivas=inasistencias,
        en_proceso_disciplinario=en_disciplina,
        en_restauracion=en_restauracion,
        fecha_referencia=date(2026, 2, 1),
    )
    assert calcular_nuevo_estado(insumo) == esperado
