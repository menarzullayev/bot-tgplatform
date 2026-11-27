"""Telegram WebApp initData server-side validatsiya + JWT issue/verify.

Bu modul TOZA KRIPTO — tarmoq/DB/Telegram chaqiruvi YO'Q (import paytida ham, runtime'da
ham). Mini App'dan kelgan `initData` HMAC-SHA256 bilan tekshiriladi va muvaffaqiyatda
qisqa muddatli JWT beriladi.

initData validatsiya (Telegram spec):
    secret_key   = HMAC_SHA256(key="WebAppData", msg=bot_token)
    check_string = "\\n".join(sorted("k=v"))   # `hash` dan tashqari barcha maydonlar
    expected     = hex(HMAC_SHA256(key=secret_key, msg=check_string))
    valid        = hmac.compare_digest(expected, hash)

Eski client-only teshigi (osint_bot `user_id` query param'ga ishonardi) shu yerda
yopiladi: server endi initData'ni kriptografik tasdiqlaydi.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from typing import Any
from urllib.parse import parse_qsl

import jwt

from tgplatform.core.config import get_settings

#: initData eskirgan deb hisoblanadigan standart yosh (sekund). Telegram `auth_date`
#: epoch sekundda keladi; bundan eski so'rovlar replay xavfi sifatida rad etiladi.
DEFAULT_MAX_AGE_SEC = 86_400

#: JWT amal qilish muddati (sekund) — qisqa, Mini App seansi davomida yangilanadi.
JWT_TTL_SEC = 3_600

_JWT_ALG = "HS256"


class InitDataError(ValueError):
    """initData yaroqsiz: hash mos kelmadi, maydon yo'q yoki eskirgan."""


def _build_secret_key(bot_token: str) -> bytes:
    """secret_key = HMAC_SHA256(key="WebAppData", msg=bot_token)."""
    return hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()


def validate_init_data(
    init_data: str,
    bot_token: str,
    *,
    max_age_sec: int = DEFAULT_MAX_AGE_SEC,
) -> dict[str, Any]:
    """`initData` query-string'ni tasdiqlaydi va parse qilingan maydonlarni qaytaradi.

    Args:
        init_data: Mini App `window.Telegram.WebApp.initData` (URL-encoded query string).
        bot_token: Mini App'ni xizmat qiluvchi bot tokeni (tenant bot'idan ochiladi).
        max_age_sec: `auth_date` shundan eski bo'lsa rad etiladi (replay himoyasi).

    Returns:
        Parse qilingan maydonlar dict'i. `user` mavjud bo'lsa, JSON'dan dict'ga aylantiriladi.

    Raises:
        InitDataError: hash yo'q/mos emas, `auth_date` yo'q/yaroqsiz yoki eskirgan.
    """
    if not init_data:
        raise InitDataError("initData bo'sh")

    # parse_qsl tartibni saqlaydi va URL-decode qiladi; takror kalitlar bo'lmaydi.
    pairs = parse_qsl(init_data, keep_blank_values=True)
    fields: dict[str, str] = dict(pairs)

    received_hash = fields.pop("hash", None)
    if not received_hash:
        raise InitDataError("initData'da `hash` yo'q")

    # data_check_string: `hash` dan tashqari barcha maydonlar, kalit bo'yicha sort.
    check_string = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))

    secret_key = _build_secret_key(bot_token)
    expected_hash = hmac.new(
        secret_key, check_string.encode(), hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected_hash, received_hash):
        raise InitDataError("initData hash mos kelmadi")

    auth_date_raw = fields.get("auth_date")
    if not auth_date_raw:
        raise InitDataError("initData'da `auth_date` yo'q")
    try:
        auth_date = int(auth_date_raw)
    except ValueError as exc:
        raise InitDataError("`auth_date` butun son emas") from exc

    if max_age_sec > 0 and (time.time() - auth_date) > max_age_sec:
        raise InitDataError("initData eskirgan")

    result: dict[str, Any] = dict(fields)
    # `user` maydoni JSON-encoded obyekt — qulaylik uchun parse qilamiz.
    if "user" in result:
        try:
            result["user"] = json.loads(result["user"])
        except json.JSONDecodeError as exc:
            raise InitDataError("`user` maydoni yaroqsiz JSON") from exc
    return result


def issue_jwt(tenant_id: int, user_id: int, role: str) -> str:
    """Tenant/user/role uchun qisqa muddatli HS256 JWT beradi (settings.jwt_secret)."""
    now = int(time.time())
    payload: dict[str, Any] = {
        "tenant_id": tenant_id,
        "user_id": user_id,
        "role": role,
        "scope": "tenant",
        "iat": now,
        "exp": now + JWT_TTL_SEC,
    }
    token = jwt.encode(payload, get_settings().jwt_secret, algorithm=_JWT_ALG)
    # PyJWT>=2 str qaytaradi; ba'zi versiyalar bytes — normallashtiramiz.
    return token.decode() if isinstance(token, bytes) else token


def issue_platform_jwt(user_id: int) -> str:
    """Platform-scope JWT — linked accounts (tenant'siz)."""
    now = int(time.time())
    payload: dict[str, Any] = {
        "user_id": user_id,
        "scope": "platform",
        "iat": now,
        "exp": now + JWT_TTL_SEC,
    }
    token = jwt.encode(payload, get_settings().jwt_secret, algorithm=_JWT_ALG)
    return token.decode() if isinstance(token, bytes) else token


def verify_jwt(token: str) -> dict[str, Any]:
    """JWT'ni tekshiradi va payload'ni qaytaradi.

    Raises:
        jwt.InvalidTokenError: imzo yaroqsiz yoki muddati o'tgan (subklasslar bilan).
    """
    decoded: dict[str, Any] = jwt.decode(
        token, get_settings().jwt_secret, algorithms=[_JWT_ALG]
    )
    return decoded


__all__ = [
    "DEFAULT_MAX_AGE_SEC",
    "JWT_TTL_SEC",
    "InitDataError",
    "issue_jwt",
    "issue_platform_jwt",
    "validate_init_data",
    "verify_jwt",
]
