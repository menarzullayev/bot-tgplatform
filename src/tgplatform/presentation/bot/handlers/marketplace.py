"""Marketplace handler — discoverable tenant'ni tanlash → kontekst almashish + customer flow.

`mkt:enter:<tid>` callback: foydalanuvchi marketplace'dan tenant tanlasa:

1. ``user_active_tenant`` shu tenant'ga yangilanadi → keyingi har bir update
   :class:`ActiveTenantMiddleware` orqali shu yerga oqadi.
2. Contact (mijoz) shu tenant'da yaratiladi (intent=customer).
3. Customer welcome + AI suhbat holatiga tushiriladi.
"""

from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from tgplatform.presentation.bot.keyboards.marketplace import MKT_ENTER_PREFIX
from tgplatform.presentation.bot.routing import resolve_lang, resolve_start_view
from tgplatform.presentation.bot.start_dispatch import deliver_start_view
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.models.crm import ContactRepo
from tgplatform.shared.models.refs import set_active_tenant
from tgplatform.shared.tenancy import TenantContext

__all__ = ["router"]

router = Router(name="marketplace")


@router.callback_query(F.data.startswith(MKT_ENTER_PREFIX))
async def mkt_enter(callback: CallbackQuery, state: FSMContext, tenant: TenantContext) -> None:
    if not isinstance(callback.message, Message) or callback.from_user is None:
        await callback.answer()
        return
    raw = (callback.data or "").removeprefix(MKT_ENTER_PREFIX)
    if not raw.isdigit():
        await callback.answer()
        return
    target_id = int(raw)
    uid = callback.from_user.id
    uname = callback.from_user.username
    name = callback.from_user.first_name or ""

    async with session_scope() as session:
        # 1) Kontekstni shu tenant'ga ko'chiramiz.
        await set_active_tenant(session, telegram_id=uid, tenant_id=target_id)
        # 2) Target tenant'da Contact yarat/yangilash (intent=customer).
        repo = ContactRepo(session, tenant_id=target_id)
        existing = await repo.get_by_telegram_id(uid)
        if existing is not None:
            existing.intent = "customer"
        else:
            await repo.add(telegram_id=uid, username=uname, intent="customer")
        lang = await resolve_lang(session, target_id, uid, callback.from_user.language_code)
        view = await resolve_start_view(session, target_id, uid, lang, name)

    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await deliver_start_view(callback.message, state, view, target_id)
