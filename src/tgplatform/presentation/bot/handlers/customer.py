"""Mijoz oqimi: 'Savol berish' (jonli AI), 'Operator' (handoff), 'Katalog' + owner:setup.

cust:ask -> CustomerChat.waiting; keyingi matn (buyruq emas) AIClient'ga boradi.
"""

from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from tgplatform.modules.ai.domain.guardrails import needs_escalation, strip_escalate
from tgplatform.modules.ai.domain.persona import build_tenant_system_prompt
from tgplatform.modules.ai.infrastructure.client import AIClient
from tgplatform.presentation.bot.routing import resolve_lang
from tgplatform.presentation.bot.states.customer import CustomerChat
from tgplatform.shared.config import get_settings
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.i18n import t
from tgplatform.shared.tenancy import TenantContext, TenantRepo

__all__ = ["router"]

_log = logging.getLogger(__name__)
router = Router(name="customer")

_SYSTEM_FALLBACK = (
    "Sen muloyim, professional mijozlarga xizmat ko'rsatuvchi yordamchisan. "
    "Qisqa, aniq va foydali javob ber. Bilmagan narsangni to'qima."
)


async def _tenant_system(tenant_id: int, lang: str) -> str:
    async with session_scope() as session:
        tenant = await TenantRepo(session).get(tenant_id)
        if tenant is None:
            return _SYSTEM_FALLBACK
        return build_tenant_system_prompt(dict(tenant.settings), lang)


async def _lang(tenant: TenantContext, uid: int, tg_code: str | None) -> str:
    async with session_scope() as session:
        return await resolve_lang(session, tenant.tenant_id, uid, tg_code)


@router.callback_query(F.data == "cust:ask")
async def cust_ask(callback: CallbackQuery, tenant: TenantContext, state: FSMContext) -> None:
    if not isinstance(callback.message, Message) or callback.from_user is None:
        await callback.answer()
        return
    lang = await _lang(tenant, callback.from_user.id, callback.from_user.language_code)
    await state.set_state(CustomerChat.waiting)
    await callback.answer()
    await callback.message.answer(t("customer.ask_prompt", lang))


@router.message(CustomerChat.waiting, F.text & ~F.text.startswith("/"))
async def cust_chat(message: Message, tenant: TenantContext) -> None:
    if message.from_user is None:
        return
    lang = await _lang(tenant, message.from_user.id, message.from_user.language_code)
    settings = get_settings()
    ai = AIClient(settings.anthropic_api_key, settings.ai_model, settings.ai_model_light)
    system = await _tenant_system(tenant.tenant_id, lang)
    user_text = message.text or ""
    history: list[dict[str, object]] = [{"role": "user", "content": user_text}]
    try:
        reply = await ai.generate(system, history)
    except Exception:  # AI/tarmoq xatosini muloyim yutamiz
        _log.warning("AI javob xatosi", exc_info=True)
        await message.answer(t("ai.error", lang))
        return
    if needs_escalation(reply):
        reply = strip_escalate(reply)
    await message.answer(reply)


@router.callback_query(F.data == "cust:operator")
async def cust_operator(callback: CallbackQuery, tenant: TenantContext) -> None:
    if not isinstance(callback.message, Message) or callback.from_user is None:
        await callback.answer()
        return
    lang = await _lang(tenant, callback.from_user.id, callback.from_user.language_code)
    await callback.answer()
    await callback.message.answer(t("customer.operator_done", lang))


@router.callback_query(F.data == "cust:catalog")
async def cust_catalog(callback: CallbackQuery, tenant: TenantContext) -> None:
    if not isinstance(callback.message, Message) or callback.from_user is None:
        await callback.answer()
        return
    lang = await _lang(tenant, callback.from_user.id, callback.from_user.language_code)
    await callback.answer()
    await callback.message.answer(t("customer.catalog_soon", lang))


@router.callback_query(F.data == "owner:setup")
async def owner_setup(callback: CallbackQuery, tenant: TenantContext) -> None:
    if not isinstance(callback.message, Message) or callback.from_user is None:
        await callback.answer()
        return
    lang = await _lang(tenant, callback.from_user.id, callback.from_user.language_code)
    await callback.answer()
    # /onboarding buyrug'i (Telegram'da bosiladigan) bilan sehrgar boshlanadi.
    await callback.message.edit_text(t("owner.setup_prompt", lang) + "\n\n👉 /onboarding")
