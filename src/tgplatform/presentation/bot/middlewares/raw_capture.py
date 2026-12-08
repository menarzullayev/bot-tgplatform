"""Diagnostika middleware — har Telegram update'ining XOM JSON'ini faylga yozadi.

Faqat `DEBUG_CAPTURE=1` bo'lganda ulanadi (build_dispatcher). Bu Telegram bizga
aynan nima yuborayotganini (from_user maydonlari va h.k.) ko'rsatadi.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

__all__ = ["RawCaptureMiddleware"]

_log = logging.getLogger(__name__)


class RawCaptureMiddleware(BaseMiddleware):
    def __init__(self, out_path: str) -> None:
        self._out = Path(out_path)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        try:
            payload = event.model_dump(mode="json", exclude_none=True)
            self._out.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except Exception:  # diagnostika — asosiy oqimni hech qachon buzmaydi
            _log.warning("raw capture xatosi", exc_info=True)
        return await handler(event, data)
