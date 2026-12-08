"""Telegram Bot API webhook — FastAPI POST endpoint."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Request, status

from tgplatform.presentation.bot.application import get_bot_application
from tgplatform.shared.config import get_settings

_log = logging.getLogger(__name__)

router = APIRouter(prefix="/telegram", tags=["telegram"])


def _check_secret(header: str | None) -> None:
    secret = get_settings().webhook_secret.strip()
    if secret and header != secret:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="invalid webhook secret")


@router.post("/webhook/{bot_id}")
async def telegram_webhook(
    bot_id: int,
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(None),
) -> dict[str, str]:
    """Telegram update — ``setWebhook`` URL: ``{WEBHOOK_BASE}/telegram/webhook/{bot_id}``."""
    _check_secret(x_telegram_bot_api_secret_token)
    try:
        payload: dict[str, Any] = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="invalid json") from exc

    try:
        app = await get_bot_application()
        await app.feed_update(bot_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception:
        _log.exception("webhook feed_update xato bot_id=%s", bot_id)
        raise HTTPException(status_code=500, detail="handler error") from None

    return {"status": "ok"}
