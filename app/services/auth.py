"""Хеширование паролей и выдача токенов."""

import hashlib
import secrets
import time

from app.models import AuthSession
from app.schemas.auth import Tokens

ACCESS_SECONDS = 3600
REFRESH_SECONDS = 30 * 86400


def hash_password(password: str, salt: bytes | None = None) -> str:
    if salt is None:
        salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode(), salt=salt, n=2**15, r=8, p=3, maxmem=64 * 1024**2
    )
    return f"{salt.hex()}.{digest.hex()}"


def matches(password: str, stored: str) -> bool:
    salt = bytes.fromhex(stored.split(".")[0])
    return secrets.compare_digest(hash_password(password, salt), stored)


def fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def issue(session, user_id: int) -> Tokens:
    tokens = Tokens(
        access_token=secrets.token_urlsafe(32),
        refresh_token=secrets.token_urlsafe(32),
    )
    session.add(AuthSession(
        access_hash=fingerprint(tokens.access_token),
        refresh_hash=fingerprint(tokens.refresh_token),
        user_id=user_id,
        issued_at=int(time.time()),
    ))
    return tokens
