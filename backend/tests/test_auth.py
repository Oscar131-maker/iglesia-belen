"""Test de ejemplo del flujo de login (M01).

TODO: reemplazar con fixtures reales (factory_boy + testcontainers
PostgreSQL) segun lo descrito en la arquitectura.
"""

from app.core.security import create_access_token, decode_token, hash_password, verify_password


def test_hash_and_verify_password() -> None:
    hashed = hash_password("super-secreto")
    assert verify_password("super-secreto", hashed)
    assert not verify_password("otra-cosa", hashed)


def test_access_token_roundtrip() -> None:
    token = create_access_token("usuario-123", {"permisos": ["personas.ver"]})
    payload = decode_token(token)
    assert payload["sub"] == "usuario-123"
    assert payload["permisos"] == ["personas.ver"]
    assert payload["type"] == "access"
