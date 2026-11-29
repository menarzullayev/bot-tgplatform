"""Future-proof RAW Telegram Bot API escape hatch.

``aiogram`` o'ramagan yoki Telegram tomonidan kelajakda qo'shiladigan
metodlarni to'g'ridan-to'g'ri chaqirish uchun yupqa qatlam. Birorta metod
``aiogram``'da hali mavjud bo'lmasa, uni shu yerdan chaqirish mumkin.

Misol uchun roadmap'dagi ``10.1 sendRichMessage`` metodi rasman Bot API'ga
qo'shilib tasdiqlangach, ``aiogram``'ning typed metodi o'rniga shu modul orqali
vaqtinchalik ulanadi::

    result = await call_raw(token, "sendRichMessage", {"chat_id": 1, "rich": ...})

``aiohttp`` to'liq type-hint'langan, shuning uchun modul-darajada import qilish
xavfsiz. Import paytida hech qanday tarmoq chaqiruvi bo'lmaydi: HTTP client har
bir ``call_raw`` chaqiruvida lazy yaratiladi va yopiladi.
"""

from __future__ import annotations

import json
from typing import Any

import aiohttp

__all__ = ["TelegramRawAPIError", "call_raw"]

_API_BASE = "https://api.telegram.org"
_DEFAULT_TIMEOUT = 30.0


class TelegramRawAPIError(RuntimeError):
    """RAW Bot API ``ok=false`` yoki transport xatosi yuz berganda ko'tariladi."""

    def __init__(
        self,
        message: str,
        *,
        method: str,
        error_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.method = method
        self.error_code = error_code


async def call_raw(
    bot_token: str,
    method: str,
    params: dict[str, Any],
    *,
    request_timeout: float = _DEFAULT_TIMEOUT,
) -> dict[str, Any]:
    """RAW Telegram Bot API metodini chaqiradi va ``result`` ni qaytaradi.

    ``https://api.telegram.org/bot<token>/<method>`` ga JSON ``POST`` yuboradi.
    Telegram javobi ``{"ok": true, "result": ...}`` ko'rinishida bo'ladi.

    Args:
        bot_token: Bot token (``decrypt_secret`` orqali ochilgan toza token).
        method: Bot API metod nomi, masalan ``"sendMessage"``.
        params: Metod parametrlari; JSON tana sifatida yuboriladi.
        request_timeout: So'rov uchun umumiy timeout (sekund).

    Returns:
        Telegram javobidagi ``result`` maydoni. ``result`` odatda ``dict``,
        biroq ba'zi metodlarda boshqa tur bo'lishi mumkin — shu sababli
        ``dict[str, Any]`` ga moslab qaytariladi (skalyar/list bo'lsa
        ``{"result": <value>}`` ko'rinishida o'raladi).

    Raises:
        TelegramRawAPIError: ``ok=false`` bo'lsa yoki tarmoq/parse xatosi bo'lsa.
    """
    url = f"{_API_BASE}/bot{bot_token}/{method}"

    # per-operation limits, not one total deadline: a slow but progressing upload must not be cut
    timeout = aiohttp.ClientTimeout(total=None, connect=request_timeout, sock_read=request_timeout)
    try:
        async with (
            aiohttp.ClientSession(timeout=timeout, trust_env=True) as session,
            session.post(url, json=params, allow_redirects=False) as response,
        ):
            status = response.status
            body = await response.read()
    except (aiohttp.ClientError, TimeoutError, OSError, ValueError) as exc:
        # aiohttp puts the request URL, which holds the bot token, into some error texts
        reason = f"{type(exc).__name__}: {exc}".replace(bot_token, "***")
        raise TelegramRawAPIError(
            f"RAW Bot API '{method}' transport xatosi: {reason}",
            method=method,
        ) from None

    try:
        payload: dict[str, Any] = json.loads(body)
    except ValueError as exc:
        raise TelegramRawAPIError(
            f"RAW Bot API '{method}' javobini JSON sifatida o'qib bo'lmadi "
            f"(HTTP {status}).",
            method=method,
            error_code=status,
        ) from exc

    if not payload.get("ok", False):
        description = str(payload.get("description", "noma'lum xato"))
        error_code = payload.get("error_code")
        raise TelegramRawAPIError(
            f"RAW Bot API '{method}' xatosi: {description}",
            method=method,
            error_code=error_code if isinstance(error_code, int) else None,
        )

    result = payload.get("result")
    if isinstance(result, dict):
        return result
    return {"result": result}
