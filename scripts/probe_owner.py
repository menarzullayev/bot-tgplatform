"""Owner oqimi probe: /start -> owner ko'rinishi (setup tugamagan -> onboarding taklifi)."""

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
        "probe_owner", api_id=s.api_id, api_hash=s.api_hash, session_string=ss, in_memory=True
    )
    await app.start()
    await app.send_message(BOT, "/start")
    await asyncio.sleep(4)
    print(">>> /start (owner roli kutilyapti):")
    async for m in app.get_chat_history(BOT, limit=1):
        kb = ""
        if m.reply_markup and getattr(m.reply_markup, "inline_keyboard", None):
            btns = [b.text for row in m.reply_markup.inline_keyboard for b in row]
            kb = f"  [tugmalar: {', '.join(btns)}]"
        print(f"[BOT] {(m.text or '<media>')[:200]}{kb}")
        break
    await app.stop()


if __name__ == "__main__":
    asyncio.run(main())
