"""Profil-capture middleware — har kontaktda Telegram from_user'ni Contact (CRM)'ga saqlaydi.

Telegram beradigan TO'LIQ profil (id, username, first/last name, language_code, is_premium)
ilk kontaktda avtomatik yoziladi/yangilanadi. Tenant TenantMiddleware'dan keyin keladi,
shuning uchun bu middleware undan KEYIN ro'yxatdan o'tadi.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update, User

from tgplatform.modules.platform_setup.application.setup_mode import SETUP_PLACEHOLDER_TENANT_ID
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.models.crm import ContactRepo
from tgplatform.shared.tenancy import TenantContext

__all__ = ["ProfileCaptureMiddleware"]

_log = logging.getLogger(__name__)

_USER_SOURCES = ("message", "edited_message", "callback_query", "my_chat_member", "chat_member")


def _user_from_update(update: Update) -> User | None:
    for attr in _USER_SOURCES:
        obj = getattr(update, attr, None)
        user = getattr(obj, "from_user", None)
        if isinstance(user, User):
            return user
    return None


class ProfileCaptureMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tenant = data.get("tenant")
        if isinstance(event, Update) and isinstance(tenant, TenantContext):
            if tenant.tenant_id == SETUP_PLACEHOLDER_TENANT_ID:
                return await handler(event, data)
            user = _user_from_update(event)
            if user is not None and not user.is_bot:
                try:
                    await self._capture(user, tenant)
                except Exception:  # capture asosiy oqimni hech qachon buzmaydi
                    _log.warning("profil capture xatosi", exc_info=True)
        return await handler(event, data)

    @staticmethod
    async def _capture(user: User, tenant: TenantContext) -> None:
        display = " ".join(p for p in (user.first_name, user.last_name) if p) or None
        meta: dict[str, Any] = {
            "first_name": user.first_name,
            "last_name": user.last_name,
            "language_code": user.language_code,
            "is_premium": bool(user.is_premium),
        }
        async with session_scope() as session:
            repo = ContactRepo(session, tenant_id=tenant.tenant_id)
            await repo.upsert(
                {
                    "telegram_id": user.id,
                    "username": user.username,
                    "display_name": display,
                    "meta": meta,
                },
                index_elements=["telegram_id"],
                update_cols=["username", "display_name", "meta"],
            )
