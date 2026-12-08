"""Fallback + menyu sinovi: reja-buyruq 'tez orada', tayyor buyruq ishlaydi."""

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
CMDS = ["/menu", "/drafts", "/version"]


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
        "probe3", api_id=s.api_id, api_hash=s.api_hash, session_string=ss, in_memory=True
    )
    await app.start()
    for cmd in CMDS:
        await app.send_message(BOT, cmd)
        await asyncio.sleep(3)
        print(f"\n>>> {cmd}")
        async for m in app.get_chat_history(BOT, limit=1):
            print(f"[BOT] {(m.text or m.caption or '<media>')[:160]}")
            break
    await app.stop()


if __name__ == "__main__":
    asyncio.run(main())
