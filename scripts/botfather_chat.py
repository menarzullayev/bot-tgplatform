#!/usr/bin/env python3
"""BotFather boshqaruvi WebView'siz: /mybots va inline tugmalar (MTProto)."""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import sqlalchemy as sa
from pyrogram import Client, raw

from tgplatform.core.config import get_settings
from tgplatform.core.db.session import init_engine, session_scope
from tgplatform.core.tenancy import decrypt_secret
from tgplatform.core.tenancy.models import BotKind, TenantBot

OUT = Path("data/telegram_probe/botfather_chat_raw.json")
BOTFATHER = "BotFather"


async def _session() -> Client:
    settings = get_settings()
    init_engine(settings.database_url)
    with session_scope() as db:
        row = db.scalar(
            sa.select(TenantBot).where(TenantBot.kind == BotKind.USERBOT).limit(1)
        )
        if not row:
            raise SystemExit("USERBOT topilmadi (TenantBot kind=USERBOT)")
        api_id = settings.telegram_api_id
        api_hash = settings.telegram_api_hash
        session_string = decrypt_secret(row.session_encrypted)
    return Client(
        "botfather_chat",
        api_id=api_id,
        api_hash=api_hash,
        session_string=session_string,
        in_memory=True,
    )


async def cmd_mybots(app: Client, bot_username: str | None) -> dict[str, Any]:
    """/mybots → bot ro'yxati yoki ma'lum bot tugmasi."""
    await app.send_message(BOTFATHER, "/mybots")
    await asyncio.sleep(2)
    bots: list[dict[str, str]] = []
    target = None
    msg_id = 0
    async for m in app.get_chat_history(BOTFATHER, limit=5):
        if not m.reply_markup:
            continue
        msg_id = m.id
        for row in m.reply_markup.inline_keyboard:
            for b in row:
                entry = {"text": b.text or "", "callback_data": b.callback_data or ""}
                bots.append(entry)
                if bot_username and bot_username.lower() in (b.text or "").lower():
                    target = entry
    result: dict[str, Any] = {
        "command": "/mybots",
        "bots_found": len(bots),
        "bots": bots[:30],
        "target": target,
    }
    if target and target.get("callback_data") and msg_id:
        peer = await app.resolve_peer(BOTFATHER)
        cb = target["callback_data"]
        data = cb.encode() if isinstance(cb, str) else cb
        try:
            r = await app.invoke(
                raw.functions.messages.GetBotCallbackAnswer(
                    peer=peer,
                    msg_id=msg_id,
                    data=data,
                )
            )
            result["callback_answer"] = {
                "message": getattr(r, "message", None),
                "url": getattr(r, "url", None),
                "alert": getattr(r, "alert", None),
            }
        except Exception as exc:
            result["callback_error"] = str(exc)
    return result


async def main() -> None:
    bot = sys.argv[1] if len(sys.argv) > 1 else None
    async with await _session() as app:
        await app.start()
        data = {
            "at": datetime.now(UTC).isoformat(),
            "note": "WebView'siz BotFather — Desktop'da /mybots yozing, inline tugmalar",
            "mybots": await cmd_mybots(app, bot),
        }
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(data, indent=2, ensure_ascii=False))
        print(f"\nSaqlangan: {OUT}")
        print("\nDesktop: BotFather chat → /mybots → bot nomi (WebView kerak emas)")
        await app.stop()


if __name__ == "__main__":
    asyncio.run(main())
