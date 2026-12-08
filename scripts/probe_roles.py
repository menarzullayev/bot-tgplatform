"""Rol-aware + mijoz AI probe: /start (mijoz) -> Savol berish -> jonli AI javob."""

from __future__ import annotations

import asyncio
from typing import Any

import sqlalchemy as sa
from pyrogram import Client

from tgplatform.shared.config import get_settings
from tgplatform.shared.db.session import init_engine, session_scope
from tgplatform.shared.tenancy import decrypt_secret
from tgplatform.shared.tenancy.models import BotKind, TenantBot

BOT = "BugVectorBot"


async def _last(app: Any) -> Any:
    async for m in app.get_chat_history(BOT, limit=1):
        return m
    return None


def _show(m: Any) -> str:
    if m is None:
        return "<javob yo'q>"
    kb = ""
    if m.reply_markup and getattr(m.reply_markup, "inline_keyboard", None):
        btns = [b.text for row in m.reply_markup.inline_keyboard for b in row]
        kb = f"  [tugmalar: {', '.join(btns)}]"
    return f"{(m.text or m.caption or '<media>')[:300]}{kb}"


async def main() -> None:
    s = get_settings()
    init_engine(s.database_url)
    async with session_scope() as session:
        stmt = sa.select(TenantBot).where(
            TenantBot.kind == BotKind.USERBOT, TenantBot.is_active.is_(True)
        )
        row = (await session.execute(stmt)).scalars().first()
        assert row is not None and row.session_string_enc
        ss = decrypt_secret(row.session_string_enc)

    app: Any = Client(
        "probe_roles", api_id=s.api_id, api_hash=s.api_hash, session_string=ss, in_memory=True
    )
    await app.start()

    await app.send_message(BOT, "/start")
    await asyncio.sleep(4)
    welcome = await _last(app)
    print(">>> /start (mijoz roli kutilyapti):")
    print(f"[BOT] {_show(welcome)}")

    if welcome and welcome.reply_markup:
        await app.request_callback_answer(BOT, welcome.id, "cust:ask", timeout=20)
        await asyncio.sleep(3)
        print("\n>>> 'Savol berish' bosildi:")
        print(f"[BOT] {_show(await _last(app))}")

        await app.send_message(BOT, "Assalomu alaykum! Ish vaqtlaringiz qanday?")
        print("\n>>> Savol yuborildi -> jonli AI javob (Claude)...")
        await asyncio.sleep(12)
        print(f"[BOT-AI] {_show(await _last(app))}")

    await app.stop()


if __name__ == "__main__":
    asyncio.run(main())
