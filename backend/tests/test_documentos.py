"""Tests de la firma HMAC de enlaces de descarga (M19). No requieren base
de datos."""

import time

from app.modules.documentos.service import firmar_descarga, verificar_firma


def test_firma_valida_se_acepta() -> None:
    token = firmar_descarga("reportes/membresia_123.xlsx")
    assert verificar_firma("reportes/membresia_123.xlsx", token)


def test_firma_con_archivo_distinto_se_rechaza() -> None:
    token = firmar_descarga("reportes/membresia_123.xlsx")
    assert not verificar_firma("reportes/otro_archivo.xlsx", token)


def test_token_expirado_se_rechaza() -> None:
    token_expirado = f"{int(time.time()) - 10}.firma_invalida"
    assert not verificar_firma("reportes/membresia_123.xlsx", token_expirado)


def test_token_malformado_se_rechaza() -> None:
    assert not verificar_firma("reportes/membresia_123.xlsx", "no-es-un-token-valido")
