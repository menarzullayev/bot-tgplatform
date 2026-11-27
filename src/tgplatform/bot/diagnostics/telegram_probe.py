"""`/start` paytida Telegram user haqidagi RAW ma'lumotlarni JSON ga yozadi.

Fayl ``data/telegram_probe/user_on_start.json`` — xabar, from_user, chat, entities.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aiogram.types import Message

__all__ = ["PROBE_DIR", "capture_start_probe"]

_log = logging.getLogger(__name__)

PROBE_DIR = Path("data/telegram_probe")


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _dump_tg(obj: Any) -> Any:
    """Aiogram TelegramObject → JSON-serializable dict (null maydonlar ham qoladi)."""
    if obj is None:
        return None
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json", exclude_none=False, exclude_unset=False)
    return obj


async def capture_start_probe(message: Message, *, command_args: str = "") -> None:
    """`/start` update'idagi user RAW ma'lumotlarini faylga yozadi."""
    try:
        user_payload: dict[str, Any] = {
            "captured_at": datetime.now(UTC).isoformat(),
            "trigger": "/start",
            "command_args": command_args or None,
            "message": _dump_tg(message),
            "from_user": _dump_tg(message.from_user),
            "chat": _dump_tg(message.chat),
            "entities": [_dump_tg(e) for e in (message.entities or [])],
        }
        _write_json(PROBE_DIR / "user_on_start.json", user_payload)
        _log.info("telegram probe saqlandi: %s/user_on_start.json", PROBE_DIR)
    except Exception:
        _log.warning("telegram probe xatosi", exc_info=True)
