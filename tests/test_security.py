from uuid import uuid4

import pytest

from apps.backend.nexora.security.auth import (
    InvalidToken,
    create_access_token,
    password_hash,
    read_access_token,
    verify_password,
)


def test_password_hash_and_token_verification(monkeypatch) -> None:
    monkeypatch.setenv("NEXORA_AUTH_SECRET", "x" * 40)
    hashed = password_hash("correct horse battery staple")
    assert verify_password("correct horse battery staple", hashed)
    assert not verify_password("wrong password", hashed)
    user_id = uuid4()
    token = create_access_token(user_id, now=100)
    assert read_access_token(token, now=101) == user_id
    with pytest.raises(InvalidToken):
        read_access_token(token, now=100 + 30 * 60)
    with pytest.raises(InvalidToken):
        read_access_token(token + "x", now=101)


def test_auth_secret_must_be_configured(monkeypatch) -> None:
    monkeypatch.delenv("NEXORA_AUTH_SECRET", raising=False)
    with pytest.raises(RuntimeError):
        create_access_token(uuid4())
