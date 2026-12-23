import pytest

from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_roundtrip():
    h = hash_password("secret1")
    assert h != "secret1"
    assert h.startswith("$2b$")
    assert verify_password("secret1", h) is True
    assert verify_password("wrong", h) is False


def test_token_roundtrip_and_garbage():
    tok = create_access_token(42)
    assert decode_access_token(tok) == 42
    assert decode_access_token("not-a-jwt") is None
