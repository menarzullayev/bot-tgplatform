"""Tenant izolyatsiya gate — cross-tenant sizish bo'lmasligini isbotlaydi."""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.shared.db.repository import TenantLeakError
from tgplatform.shared.tenancy import BotKind, TenantBotRepo, TenantRepo


async def test_cross_tenant_isolation(session: AsyncSession) -> None:
    root = TenantRepo(session)
    a = await root.create_tenant(slug="acme", name="Acme", owner_telegram_id=111)
    b = await root.create_tenant(slug="globex", name="Globex", owner_telegram_id=222)

    bot_a = await TenantBotRepo(session, tenant_id=a.id).add_bot(
        kind=BotKind.BOT, bot_token="AAA:secret"
    )
    bot_b = await TenantBotRepo(session, tenant_id=b.id).add_bot(
        kind=BotKind.BOT, bot_token="BBB:secret"
    )
    await session.flush()

    repo_b = TenantBotRepo(session, tenant_id=b.id)
    # B-scoped repo A botini KO'RMAYDI
    assert await repo_b.get(bot_a.id) is None
    assert await repo_b.get(bot_b.id) is not None
    listed = await repo_b.find()
    assert [x.id for x in listed] == [bot_b.id]


async def test_tenant_leak_guard(session: AsyncSession) -> None:
    # tenant-scoped repo tenant_id'siz yaratilmaydi
    with pytest.raises(TenantLeakError):
        TenantBotRepo(session)


async def test_secret_encrypted_at_rest(session: AsyncSession) -> None:
    a = await TenantRepo(session).create_tenant(slug="enc", name="Enc", owner_telegram_id=1)
    repo = TenantBotRepo(session, tenant_id=a.id)
    bot = await repo.add_bot(kind=BotKind.BOT, bot_token="123:supersecret")
    await session.flush()
    # at-rest shifrlangan (plaintext emas), lekin teskari ochiladi
    assert bot.bot_token_enc is not None
    assert bot.bot_token_enc != "123:supersecret"
    assert repo.reveal_token(bot) == "123:supersecret"
