"""Intent chooser — roli yo'q foydalanuvchi: workspace ochish (prospekt) yoki mijoz.

Tanlov bir marta so'raladi va Contact.intent'ga saqlanadi; keyingi /start'da
:func:`resolve_start_view` to'g'ridan mos oqimga yo'naltiradi (qayta so'ralmaydi).
"""

from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from tgplatform.presentation.bot.handlers.signup import begin_signup
from tgplatform.presentation.bot.keyboards.intent import INTENT_CUSTOMER, INTENT_OWNER
from tgplatform.presentation.bot.routing import resolve_lang, resolve_start_view
from tgplatform.presentation.bot.start_dispatch import deliver_start_view
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.models.crm import ContactRepo
from tgplatform.shared.tenancy import TenantContext

__all__ = ["router"]

router = Router(name="intent")


@router.callback_query(F.data == INTENT_CUSTOMER)
async def intent_customer(
    callback: CallbackQuery, state: FSMContext, tenant: TenantContext
) -> None:
    """Mijoz: niyatni saqlab AI-birinchi salomga o'tadi (matn yozsa AI'ga oqadi)."""
    if not isinstance(callback.message, Message) or callback.from_user is None:
        await callback.answer()
        return
    name = callback.from_user.first_name or ""
    async with session_scope() as session:
        await ContactRepo(session, tenant_id=tenant.tenant_id).set_intent(
            callback.from_user.id, "customer"
        )
        lang = await resolve_lang(
            session, tenant.tenant_id, callback.from_user.id, callback.from_user.language_code
        )
        view = await resolve_start_view(
            session, tenant.tenant_id, callback.from_user.id, lang, name
        )
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)  # chooser tugmalarini olib tashlash
    await deliver_start_view(callback.message, state, view, tenant.tenant_id)


@router.callback_query(F.data == INTENT_OWNER)
async def intent_owner(callback: CallbackQuery, state: FSMContext, tenant: TenantContext) -> None:
    """Prospekt: niyatni saqlab workspace signup (biznes nomi) so'roviga o'tadi."""
    if not isinstance(callback.message, Message) or callback.from_user is None:
        await callback.answer()
        return
    async with session_scope() as session:
        await ContactRepo(session, tenant_id=tenant.tenant_id).set_intent(
            callback.from_user.id, "owner"
        )
        lang = await resolve_lang(
            session, tenant.tenant_id, callback.from_user.id, callback.from_user.language_code
        )
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await begin_signup(callback.message, state, lang)
