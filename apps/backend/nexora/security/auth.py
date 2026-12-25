"""Hash de senha e token de sessão assinado com a biblioteca padrão."""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from uuid import UUID

PBKDF2_ITERATIONS = 600_000
TOKEN_TTL_SECONDS = 30 * 60


class InvalidToken(ValueError):
    """Token inválido ou expirado."""


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def password_hash(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS, dklen=32
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${_b64encode(salt)}${_b64encode(digest)}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, rounds, salt_text, digest_text = encoded.split("$", maxsplit=3)
        rounds = int(rounds)
        if algorithm != "pbkdf2_sha256" or not 100_000 <= rounds <= 2_000_000:
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), _b64decode(salt_text), rounds, dklen=32
        )
        return hmac.compare_digest(digest, _b64decode(digest_text))
    except (ValueError, TypeError):
        return False


def _secret() -> bytes:
    value = os.getenv("NEXORA_AUTH_SECRET", "")
    secret = value.encode("utf-8")
    if len(secret) < 32:
        raise RuntimeError("NEXORA_AUTH_SECRET precisa ter ao menos 32 bytes")
    return secret


def ensure_auth_secret() -> None:
    _secret()


def create_access_token(user_id: UUID, *, now: int | None = None) -> str:
    issued = int(time.time()) if now is None else now
    payload = {
        "sub": str(user_id),
        "iat": issued,
        "exp": issued + TOKEN_TTL_SECONDS,
        "jti": secrets.token_urlsafe(12),
    }
    body = _b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signature = _b64encode(hmac.digest(_secret(), body.encode("ascii"), "sha256"))
    return f"{body}.{signature}"


def read_access_token(token: str, *, now: int | None = None) -> UUID:
    try:
        body, supplied_signature = token.split(".", maxsplit=1)
        expected_signature = _b64encode(hmac.digest(_secret(), body.encode("ascii"), "sha256"))
        if not hmac.compare_digest(supplied_signature, expected_signature):
            raise InvalidToken("Invalid token")
        payload = json.loads(_b64decode(body))
        current_time = int(time.time()) if now is None else now
        issued = payload.get("iat")
        expires = payload.get("exp")
        if (
            not isinstance(issued, int)
            or not isinstance(expires, int)
            or issued > current_time + 30
            or expires <= current_time
            or expires - issued > TOKEN_TTL_SECONDS
        ):
            raise InvalidToken("Invalid token")
        return UUID(payload["sub"])
    except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        raise InvalidToken("Invalid token") from exc
