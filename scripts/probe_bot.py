"""E2E probe — ulangan userbot orqali @BugVectorBot ga buyruq yuborib, javobini o'qiydi."""

from __future__ import annotations

import asyncio
from typing import Any

import sqlalchemy as sa
from pyrogram import Client

from tgplatform.shared.config import get_settings
from tgplatform.shared.db.session import init_engine, session_scope
from tgplatform.shared.tenancy import decrypt_secret
from tgplatform.shared.tenancy.models import BotKind, TenantBot

BOT_USERNAME = "BugVectorBot"
COMMANDS = ["/start", "/menu", "/balance"]


async def main() -> None:
    s = get_settings()
    init_engine(s.database_url)
    async with session_scope() as session:
        stmt = sa.select(TenantBot).where(
            TenantBot.kind == BotKind.USERBOT, TenantBot.is_active.is_(True)
        )
        row = (await session.execute(stmt)).scalars().first()
        assert row is not None and row.session_string_enc
        session_string = decrypt_secret(row.session_string_enc)

    app: Any = Client(
        "probe", api_id=s.api_id, api_hash=s.api_hash, session_string=session_string, in_memory=True
    )
    await app.start()
    for cmd in COMMANDS:
        await app.send_message(BOT_USERNAME, cmd)
        await asyncio.sleep(4)
        print(f"\n>>> {cmd}")
        async for m in app.get_chat_history(BOT_USERNAME, limit=1):
            who = "BOT" if (m.from_user and m.from_user.is_bot) else "ME"
            kb = ""
            if m.reply_markup and getattr(m.reply_markup, "inline_keyboard", None):
                btns = [b.text for row_ in m.reply_markup.inline_keyboard for b in row_]
                kb = f"\n   [tugmalar: {', '.join(btns[:12])}]"
            text = m.text or m.caption or "<media>"
            print(f"[{who}] {text[:300]}{kb}")
    await app.stop()


if __name__ == "__main__":
    asyncio.run(main())
