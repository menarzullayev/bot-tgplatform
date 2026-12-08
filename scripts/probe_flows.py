"""E2E probe #2 — /post FSM boshlanishi va Analitika callback (grafik-rasm)."""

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
        "probe2", api_id=s.api_id, api_hash=s.api_hash, session_string=ss, in_memory=True
    )
    await app.start()

    # 1) /post FSM boshlanishi
    await app.send_message(BOT, "/post")
    await asyncio.sleep(4)
    m = await _last(app)
    print(">>> /post")
    print(f"[BOT] {(m.text or m.caption or '<media>')[:200] if m else '<javob yo`q>'}")

    # bekor qilish (FSM'dan chiqish) — keyingi test toza bo'lsin
    await app.send_message(BOT, "/cancel")
    await asyncio.sleep(2)

    # 2) /menu → Analitika tugmasini bosish (callback nav:analytics → grafik-rasm)
    await app.send_message(BOT, "/menu")
    await asyncio.sleep(3)
    menu_msg = await _last(app)
    print("\n>>> Analitika tugmasi bosildi (nav:analytics)")
    if menu_msg and menu_msg.reply_markup:
        try:
            await app.request_callback_answer(BOT, menu_msg.id, "nav:analytics", timeout=20)
        except Exception as exc:
            print(f"   (callback answer: {exc})")
        await asyncio.sleep(5)
        m = await _last(app)
        if m and m.photo:
            print(f"[BOT] ✅ GRAFIK-RASM keldi (photo). Caption: {(m.caption or '')[:120]}")
        else:
            print(f"[BOT] {(m.text or '<media yo`q>')[:160] if m else '<javob yo`q>'}")
    else:
        print("   menyu xabari topilmadi")

    await app.stop()


if __name__ == "__main__":
    asyncio.run(main())
