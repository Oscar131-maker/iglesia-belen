"""Eventos del modulo Membresia.

RestauracionIniciada (definido en service.py) lo emite este modulo y lo
escucha M07 Cargos (suspende cargos vigentes). AsistenciaRegistrada
(encolado en la outbox por M10 Asistencia y M05 Personas) dispara
tasks.recalcular_estado via el worker de la outbox.
"""
