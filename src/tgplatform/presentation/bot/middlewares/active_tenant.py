"""Active tenant resolver — multi-tenant routing bitta bot orqali.

Bitta bot (masalan @BugVectorBot) bir nechta tenant'ga xizmat qiladi. Bu
middleware har bir update'da foydalanuvchining JORIY tenant'ini aniqlaydi:

1. ``/start ref_<token>`` keldi → :func:`resolve_ref_token` orqali tenant
   topiladi, :class:`TenantContext` SHU TENANT'ga almashtiriladi,
   :func:`record_ref_hit` yoziladi, ``user_active_tenant`` yangilanadi.
2. Aks holda — ``user_active_tenant`` jadvalidan o'qiladi; topilsa, kontekst
   shu tenant'ga almashtiriladi.
3. Topilmasa — :class:`TenantMiddleware` qo'ygan bot's primary tenant qoladi.

``inv_<token>`` (staff invite) bu yerda tegilmaydi —
:mod:`bot.handlers.language` ``consume_token`` chaqirib o'zi bajaradi (va
o'sha yerda ``set_active_tenant`` ham yangilanadi).

Bu middleware ``ProfileCapture`` va ``LanguageGate`` dan OLDIN ishlashi shart —
ular allaqachon yangilangan tenant kontekstida ishlasin.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update

from tgplatform.modules.platform_setup.application.setup_mode import SETUP_PLACEHOLDER_TENANT_ID
from tgplatform.presentation.bot.middlewares.tenant import DATA_TENANT
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.models.crm import ContactRepo
from tgplatform.shared.models.refs import (
    REF_PREFIX,
    ResolvedRef,
    ResolveError,
    UserActiveTenant,
    UserActiveTenantRepo,
    record_ref_hit,
    resolve_ref_token,
    set_active_tenant,
)
from tgplatform.shared.tenancy import TenantContext

__all__ = ["ActiveTenantMiddleware"]

_log = logging.getLogger(__name__)


def _extract_start_arg(event: Update) -> str | None:
    """``/start <arg>`` matnidan argument oladi (bo'lmasa None)."""
    msg = event.message
    if msg is None or not msg.text:
        return None
    txt = msg.text.strip()
    if not txt.startswith("/start"):
        return None
    parts = txt.split(maxsplit=1)
    return parts[1].strip() if len(parts) > 1 else None


def _user_id_from_update(event: Update) -> int | None:
    for attr in ("message", "edited_message", "callback_query", "my_chat_member", "chat_member"):
        obj = getattr(event, attr, None)
        user = getattr(obj, "from_user", None)
        if user is not None and getattr(user, "is_bot", False) is False:
            return int(user.id)
    return None


class ActiveTenantMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        primary = data.get(DATA_TENANT)
        if not isinstance(event, Update) or not isinstance(primary, TenantContext):
            return await handler(event, data)

        if primary.tenant_id == SETUP_PLACEHOLDER_TENANT_ID:
            return await handler(event, data)

        user_id = _user_id_from_update(event)
        if user_id is None:
            return await handler(event, data)

        # 1) /start ref_<token> — eng yuqori ustunlik.
        arg = _extract_start_arg(event)
        if arg and arg.startswith(REF_PREFIX):
            switched = await self._apply_ref(arg.removeprefix(REF_PREFIX), user_id)
            if switched is not None:
                data[DATA_TENANT] = TenantContext(tenant_id=switched)
                return await handler(event, data)

        # 2) user_active_tenant'dan tiklash (bare /start va boshqa update'lar).
        cached = await self._lookup_active(user_id)
        if cached is not None and cached != primary.tenant_id:
            data[DATA_TENANT] = TenantContext(tenant_id=cached)

        return await handler(event, data)

    @staticmethod
    async def _apply_ref(token: str, user_id: int) -> int | None:
        """Tokenni resolg' qiladi, hit yozadi, active_tenant'ni yangilaydi.

        Returns: yangi tenant_id (muvaffaq), yoki None (noto'g'ri/nofaol token).
        """
        async with session_scope() as session:
            result = await resolve_ref_token(session, token)
            if isinstance(result, ResolveError):
                _log.info("ref token resolg' qilinmadi: %s (%s)", token, result.value)
                return None
            if not (isinstance(result, ResolvedRef)):
                raise RuntimeError("internal invariant violated")
            existing = await ContactRepo(session, tenant_id=result.tenant_id).get_by_telegram_id(
                user_id
            )
            await record_ref_hit(
                session,
                tenant_id=result.tenant_id,
                ref_id=result.ref_id,
                telegram_id=user_id,
                existing_contact=existing is not None,
            )
            await set_active_tenant(session, telegram_id=user_id, tenant_id=result.tenant_id)
        return result.tenant_id

    @staticmethod
    async def _lookup_active(user_id: int) -> int | None:
        async with session_scope() as session:
            repo = UserActiveTenantRepo(session)
            rows = await repo.find(UserActiveTenant.telegram_id == user_id, limit=1)
        return int(rows[0].tenant_id) if rows else None
