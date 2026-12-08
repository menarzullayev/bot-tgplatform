"""Tenant-resolver aiogram middleware.

Kelgan har bir update'da **qaysi bot** uchun kelganini (``bot.id``) aniqlaydi va
shu bot'ga biriktirilgan tenant'ni topib, handler ``data`` lug'atiga
:class:`~tgplatform.shared.tenancy.context.TenantContext` ni inject qiladi.

Resolg'i bo'yicha eslatma
-------------------------
``TenantBotRepo`` tenant-scoped (cross-tenant query yoza olmaydi), shuning uchun
"``bot_user_id`` -> tenant" qidiruvi platforma darajasidagi (scoped EMAS)
``select(TenantBot)`` orqali bajariladi — bu yagona joy bo'lib, tenant hali
noma'lum bo'lgan paytda kerak bo'ladi. Topilgach, qolgan barcha repolar
``TenantContext.tenant_id`` bilan scoped ishlaydi.

Natija handler ``data`` ga quyidagi kalitlar bilan qo'shiladi:
    * ``tenant`` — :class:`TenantContext` (topilmasa update tashlab yuboriladi).
    * ``tenant_bot_id`` — topilgan ``TenantBot.id`` (DB satr ID'si).

Import paytida hech qanday DB/tarmoq chaqiruvi YO'Q — barcha I/O ``__call__``
ichida, ``session_scope()`` doirasida sodir bo'ladi.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

import sqlalchemy as sa
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from tgplatform.modules.platform_setup.application.setup_mode import resolve_setup_tenant
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.tenancy import TenantContext
from tgplatform.shared.tenancy.models import TenantBot

__all__ = ["TenantMiddleware"]

# Handler data kalitlari (string magic'ni bitta joyda saqlash uchun).
DATA_TENANT: str = "tenant"
DATA_TENANT_BOT_ID: str = "tenant_bot_id"


class TenantMiddleware(BaseMiddleware):
    """``bot.id`` -> :class:`TenantContext` ni handler ``data`` ga inject qiladi.

    Tenant topilmasa (bot ro'yxatdan o'tmagan yoki ``is_active=False``) handler
    CHAQIRILMAYDI — update jimgina tashlab yuboriladi (``None`` qaytadi). Bu
    noma'lum/begona botlardan kelgan update'lar uchun xavfsiz default.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        bot = data.get("bot")
        bot_id: int | None = getattr(bot, "id", None)
        if bot_id is None:
            return None

        resolved = await self._resolve(bot_id)
        if resolved is None:
            # Ro'yxatdan o'tmagan bot — update'ni qabul qilmaymiz.
            return None

        tenant_id, tenant_bot_id = resolved
        data[DATA_TENANT] = TenantContext(tenant_id=tenant_id)
        data[DATA_TENANT_BOT_ID] = tenant_bot_id
        return await handler(event, data)

    @staticmethod
    async def _resolve(bot_id: int) -> tuple[int, int] | None:
        """``bot_user_id`` bo'yicha faol ``TenantBot`` ni topadi (platforma-darajada).

        Returns:
            ``(tenant_id, tenant_bot_id)`` yoki topilmasa ``None``.
        """
        stmt = (
            sa.select(TenantBot.tenant_id, TenantBot.id)
            .where(
                TenantBot.bot_user_id == bot_id,
                TenantBot.is_active.is_(True),
            )
            .limit(1)
        )
        async with session_scope() as session:
            row = (await session.execute(stmt)).first()
        if row is not None:
            return int(row[0]), int(row[1])
        return await resolve_setup_tenant(bot_id)
