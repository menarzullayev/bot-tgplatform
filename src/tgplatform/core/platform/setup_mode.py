"""Platform birinchi o'rnatish — setup mode (DB bo'sh, .env token fallback)."""

from __future__ import annotations

import logging

import sqlalchemy as sa
from aiogram import Bot
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.core.config import get_settings
from tgplatform.core.db.session import session_scope
from tgplatform.core.tenancy import BotKind, TenantBotRepo, TenantRepo
from tgplatform.core.tenancy.context import UserRole
from tgplatform.core.tenancy.models import Tenant, TenantBot, TenantUser

_log = logging.getLogger(__name__)

# TenantMiddleware placeholder — haqiqiy tenant yaratilguncha.
SETUP_PLACEHOLDER_TENANT_ID = 0
SETUP_PLACEHOLDER_SLUG = "__setup__"

# Setup wizard defaultlari (ROOT har safar o'zgartirishi mumkin).
DEFAULT_PLATFORM_SLUG = "bugvector"
DEFAULT_PLATFORM_NAME = "BugVector"

_master_bot_user_id: int | None = None


async def has_registered_bots() -> bool:
    stmt = (
        sa.select(sa.func.count())
        .select_from(TenantBot)
        .where(TenantBot.kind == BotKind.BOT, TenantBot.is_active.is_(True))
    )
    async with session_scope() as session:
        count = int((await session.execute(stmt)).scalar_one() or 0)
    return count > 0


async def needs_platform_setup() -> bool:
    """DB da faol bot token yo'q — .env fallback va /start wizard kerak."""
    return not await has_registered_bots()


async def ensure_setup_placeholder_tenant(session: AsyncSession) -> None:
    """``user_locales.tenant_id=0`` FK uchun setup placeholder tenant (bir marta)."""
    if await session.get(Tenant, SETUP_PLACEHOLDER_TENANT_ID) is not None:
        return
    session.add(
        Tenant(
            id=SETUP_PLACEHOLDER_TENANT_ID,
            slug=SETUP_PLACEHOLDER_SLUG,
            name="Platform setup",
        )
    )
    await session.flush()


async def get_master_bot_user_id(*, refresh: bool = False) -> int | None:
    """``.env`` MASTER_BOT_TOKEN → Telegram bot user id (getMe, keshlangan)."""
    global _master_bot_user_id
    if not refresh and _master_bot_user_id is not None:
        return _master_bot_user_id
    token = get_settings().master_bot_token.strip()
    if not token:
        return None
    bot = Bot(token=token)
    try:
        me = await bot.get_me()
        _master_bot_user_id = int(me.id)
        return _master_bot_user_id
    except Exception:
        _log.warning("MASTER_BOT_TOKEN getMe xato", exc_info=True)
        return None
    finally:
        await bot.session.close()


async def resolve_setup_tenant(bot_id: int) -> tuple[int, int] | None:
    """Setup mode: env master bot → placeholder tenant context."""
    if not await needs_platform_setup():
        return None
    master_id = await get_master_bot_user_id()
    if master_id is None or master_id != bot_id:
        return None
    return SETUP_PLACEHOLDER_TENANT_ID, 0


async def get_platform_tenant_id() -> int | None:
    async with session_scope() as session:
        repo = TenantRepo(session)
        for slug in (DEFAULT_PLATFORM_SLUG, "platform"):
            tenant = await repo.get_by_slug(slug)
            if tenant is not None:
                return int(tenant.id)
        stmt = sa.select(Tenant.id).order_by(Tenant.id).limit(1)
        tid = (await session.execute(stmt)).scalar_one_or_none()
        return int(tid) if tid is not None else None


async def _tenant_owner_id(session: AsyncSession, tenant_id: int) -> int | None:
    stmt = (
        sa.select(TenantUser.telegram_id)
        .where(
            TenantUser.tenant_id == tenant_id,
            TenantUser.role == UserRole.OWNER,
        )
        .limit(1)
    )
    row = (await session.execute(stmt)).scalar_one_or_none()
    return int(row) if row is not None else None


async def bootstrap_platform(
    *,
    owner_telegram_id: int,
    owner_username: str | None,
    slug: str,
    name: str,
    industry: str,
) -> int:
    """Tenant + env token DB ga (shifrlangan). Setup wizard oxirida chaqiriladi."""
    settings = get_settings()
    token = settings.master_bot_token.strip()
    if not token:
        raise RuntimeError("MASTER_BOT_TOKEN .env'da yo'q")

    bot = Bot(token=token)
    try:
        me = await bot.get_me()
    finally:
        await bot.session.close()

    async with session_scope() as session:
        repo = TenantRepo(session)
        existing = await repo.get_by_slug(slug)
        if existing is not None:
            owner_id = await _tenant_owner_id(session, int(existing.id))
            if owner_id != owner_telegram_id:
                raise ValueError(f"Slug band: {slug}")
            existing.name = name
            existing.settings = {
                **existing.settings,
                "industry": industry,
                "preset_source": "platform_setup",
            }
            bot_repo = TenantBotRepo(session, tenant_id=existing.id)
            bots = await bot_repo.find(
                TenantBot.kind == BotKind.BOT, TenantBot.is_active.is_(True)
            )
            if not bots:
                await bot_repo.add_bot(
                    kind=BotKind.BOT, bot_token=token, bot_user_id=me.id
                )
            await session.flush()
            return int(existing.id)

        tenant = await repo.create_tenant(
            slug=slug,
            name=name,
            owner_telegram_id=owner_telegram_id,
            owner_username=owner_username,
        )
        tenant.settings = {
            **tenant.settings,
            "industry": industry,
            "preset_source": "platform_setup",
        }
        bot_repo = TenantBotRepo(session, tenant_id=tenant.id)
        await bot_repo.add_bot(kind=BotKind.BOT, bot_token=token, bot_user_id=me.id)
        await session.flush()
        tenant_id = int(tenant.id)
    return tenant_id
