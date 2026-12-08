"""Setup oqimi probe: /onboarding (owner) -> kanal (@telegram) -> preset -> yakun."""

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
    return f"{(m.text or m.caption or '<media>')[:240]}{kb}"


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
        "probe_setup", api_id=s.api_id, api_hash=s.api_hash, session_string=ss, in_memory=True
    )
    await app.start()

    await app.send_message(BOT, "/onboarding")
    await asyncio.sleep(4)
    print(">>> /onboarding (owner):")
    print(f"[BOT] {_show(await _last(app))}")

    await app.send_message(BOT, "@telegram")
    await asyncio.sleep(5)
    print("\n>>> Kanal '@telegram' yuborildi:")
    after = await _last(app)
    print(f"[BOT] {_show(after)}")

    if after and after.reply_markup:
        await app.request_callback_answer(BOT, after.id, "onb:preset:creator", timeout=20)
        await asyncio.sleep(4)
        print("\n>>> 'Creator' preset tanlandi:")
        print(f"[BOT] {_show(await _last(app))}")

    await app.stop()


if __name__ == "__main__":
    asyncio.run(main())
