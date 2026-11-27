"""Tenant sirlarini (bot_token, session_string) at-rest shifrlash (Fernet)."""

from __future__ import annotations

import base64
import hashlib
from functools import lru_cache

from cryptography.fernet import Fernet

from tgplatform.core.config import get_settings


@lru_cache
def _cipher() -> Fernet:
    s = get_settings()
    key = s.secret_encryption_key
    if not key:
        if s.env == "prod":
            raise RuntimeError("SECRET_ENCRYPTION_KEY prod'da majburiy")
        # dev fallback — DETERMINISTIK, faqat development uchun (prod'da ishlatilmaydi)
        key = base64.urlsafe_b64encode(
            hashlib.sha256(b"tgplatform-dev-fallback").digest()
        ).decode()
    return Fernet(key.encode())


def encrypt_secret(plaintext: str) -> str:
    return _cipher().encrypt(plaintext.encode()).decode()


def decrypt_secret(token: str) -> str:
    return _cipher().decrypt(token.encode()).decode()
