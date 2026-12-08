"""Owner onboarding sehrgari — 5 qadamli wizard."""

from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from tgplatform.presentation.bot.keyboards.menu import build_main_menu
from tgplatform.presentation.bot.keyboards.wizard import (
    ONB_CHANGE_SETUP,
    ONB_GREETING_DEFAULT,
    ONB_NEXT,
    ONB_PERSONA_PAGE_PREFIX,
    ONB_PERSONA_PREFIX,
    ONB_SKIP,
    build_greeting_kb,
    build_persona_kb,
    build_skip_only_kb,
    build_template_kb,
)
from tgplatform.presentation.bot.onboarding_rich import (
    ONB_MSG_ID_KEY,
    build_persona_step_html,
    show_onboarding_rich,
)
from tgplatform.presentation.bot.routing import get_user_role, resolve_lang
from tgplatform.presentation.bot.states.onboarding import Onboarding
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.i18n import DEFAULT_LANG, t
from tgplatform.shared.i18n.module_labels import format_module_labels_plain
from tgplatform.shared.models.content import ChannelRepo
from tgplatform.shared.templates import IndustryCode, PersonaTone, get_template
from tgplatform.shared.tenancy import TenantContext, TenantRepo

__all__ = ["enter_persona_step", "router", "start_owner_wizard"]

_log = logging.getLogger(__name__)
router = Router(name="onboarding")


async def _settings_update(tenant_id: int, **patch: object) -> None:
    async with session_scope() as session:
        repo = TenantRepo(session)
        tenant = await repo.get(tenant_id)
        if tenant is None:
            return
        tenant.settings = {**tenant.settings, **patch}


async def _tenant_settings(tenant_id: int) -> dict[str, object]:
    async with session_scope() as session:
        tenant = await TenantRepo(session).get(tenant_id)
        return dict(tenant.settings) if tenant is not None else {}


def _wizard_step_intro(num: int, total: int, lang: str) -> str:
    return t("wizard.step_header", lang, num=num, total=total)


async def _tenant_name(tenant_id: int) -> str | None:
    async with session_scope() as session:
        tenant = await TenantRepo(session).get(tenant_id)
        return tenant.name if tenant else None


async def _tenant_slug(tenant_id: int) -> str | None:
    async with session_scope() as session:
        tenant = await TenantRepo(session).get(tenant_id)
        return tenant.slug if tenant else None


async def enter_persona_step(
    message: Message,
    state: FSMContext,
    lang: str,
    tenant: TenantContext,
    *,
    from_platform_setup: bool = False,
    ready_name: str | None = None,
    ready_slug: str | None = None,
    edit_message_id: int | None = None,
) -> None:
    """2/5 — AI ohini (Rich Message + tavsiya + namunalar)."""
    if message.bot is None:
        return
    settings = await _tenant_settings(tenant.tenant_id)
    industry = str(settings.get("industry") or IndustryCode.OTHER.value)
    tenant_name = (await _tenant_name(tenant.tenant_id)) or ready_name or ""
    slug = ready_slug or (await _tenant_slug(tenant.tenant_id)) or ""

    await _settings_update(tenant.tenant_id, onboarding_step="persona")
    await state.set_state(Onboarding.persona)
    if edit_message_id is not None:
        await state.update_data({ONB_MSG_ID_KEY: edit_message_id})

    html = build_persona_step_html(
        lang,
        industry=industry,
        tenant_name=tenant_name,
        from_platform_setup=from_platform_setup,
        ready_name=ready_name or tenant_name,
        ready_slug=slug,
    )
    kb = build_persona_kb(lang, industry=industry)
    await show_onboarding_rich(
        message.bot,
        message.chat.id,
        state,
        html,
        reply_markup=kb,
        force_message_id=edit_message_id,
    )


async def start_owner_wizard(
    message: Message, state: FSMContext, lang: str, tenant: TenantContext
) -> None:
    settings = await _tenant_settings(tenant.tenant_id)
    if settings.get("preset_source") == "platform_setup":
        await enter_persona_step(message, state, lang, tenant, from_platform_setup=True)
        return

    industry = str(settings.get("industry") or IndustryCode.OTHER.value)
    tmpl = get_template(industry)
    industry_label = t(f"industry.{industry}", lang)
    modules = format_module_labels_plain(tmpl.modules, lang)
    header = _wizard_step_intro(1, 5, lang)
    body = "\n".join(
        [
            header,
            "",
            t("wizard.template_title", lang),
            "",
            f"{tmpl.icon} <b>{industry_label}</b>",
            t("wizard.template_modules", lang, modules=modules),
            "",
            t("wizard.template_confirm_hint", lang),
        ]
    )
    await state.set_state(Onboarding.template)
    await message.answer(body, reply_markup=build_template_kb(lang))


@router.message(Command("onboarding"))
async def cmd_onboarding(message: Message, state: FSMContext, tenant: TenantContext) -> None:
    if message.from_user is None:
        return
    uid = message.from_user.id
    async with session_scope() as session:
        role = await get_user_role(session, tenant.tenant_id, uid)
        lang = (
            await resolve_lang(session, tenant.tenant_id, uid, message.from_user.language_code)
        ) or DEFAULT_LANG
    if role is None:
        await message.answer(t("onboarding.only_owner", lang))
        return
    await state.clear()
    await start_owner_wizard(message, state, lang, tenant)


async def _start_wizard(
    message: Message, state: FSMContext, lang: str, tenant: TenantContext
) -> None:
    await start_owner_wizard(message, state, lang, tenant)


@router.callback_query(F.data == "onb:start")
async def cb_start_wizard(
    callback: CallbackQuery, state: FSMContext, tenant: TenantContext
) -> None:
    if not isinstance(callback.message, Message) or callback.from_user is None:
        await callback.answer()
        return
    uid = callback.from_user.id
    async with session_scope() as session:
        role = await get_user_role(session, tenant.tenant_id, uid)
        lang = (
            await resolve_lang(session, tenant.tenant_id, uid, callback.from_user.language_code)
        ) or DEFAULT_LANG
    if role is None:
        await callback.answer(t("onboarding.only_owner", lang), show_alert=True)
        return
    await callback.answer()
    await state.clear()
    await _start_wizard(callback.message, state, lang, tenant)


@router.callback_query(Onboarding.template, F.data == ONB_NEXT)
async def cb_template_confirm(
    callback: CallbackQuery, state: FSMContext, tenant: TenantContext
) -> None:
    if not isinstance(callback.message, Message) or callback.from_user is None:
        await callback.answer()
        return
    lang = await _lang(callback, tenant)
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await enter_persona_step(callback.message, state, lang, tenant)


@router.callback_query(Onboarding.persona, F.data == ONB_CHANGE_SETUP)
async def cb_persona_change_setup(
    callback: CallbackQuery, state: FSMContext, tenant: TenantContext
) -> None:
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    lang = await _lang(callback, tenant)
    await callback.answer()
    await callback.message.answer(t("wizard.persona_change_setup_hint", lang))


@router.message(Onboarding.persona)
async def msg_persona_use_buttons(
    message: Message, state: FSMContext, tenant: TenantContext
) -> None:
    if message.text and message.text.strip().startswith("/"):
        return
    lang = await _lang_msg(message, tenant)
    await message.answer(t("wizard.use_buttons_hint", lang))


@router.callback_query(Onboarding.persona, F.data.startswith(ONB_PERSONA_PAGE_PREFIX))
async def cb_persona_page(
    callback: CallbackQuery, state: FSMContext, tenant: TenantContext
) -> None:
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    lang = await _lang(callback, tenant)
    raw = (callback.data or "").removeprefix(ONB_PERSONA_PAGE_PREFIX)
    try:
        page = int(raw)
    except ValueError:
        await callback.answer()
        return
    settings = await _tenant_settings(tenant.tenant_id)
    industry = str(settings.get("industry") or IndustryCode.OTHER.value)
    kb = build_persona_kb(lang, industry=industry, page=page)
    await callback.message.edit_reply_markup(reply_markup=kb)
    await callback.answer()


@router.callback_query(
    Onboarding.persona,
    F.data.startswith(ONB_PERSONA_PREFIX),
    ~F.data.startswith(ONB_PERSONA_PAGE_PREFIX),
)
async def cb_persona(callback: CallbackQuery, state: FSMContext, tenant: TenantContext) -> None:
    if not isinstance(callback.message, Message) or callback.from_user is None:
        await callback.answer()
        return
    raw = (callback.data or "").removeprefix(ONB_PERSONA_PREFIX)
    try:
        tone = PersonaTone(raw)
    except ValueError:
        tone = PersonaTone.FRIENDLY
    lang = await _lang(callback, tenant)
    await _settings_update(tenant.tenant_id, ai_persona_tone=tone.value, onboarding_step="greeting")
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    settings = await _tenant_settings(tenant.tenant_id)
    industry = str(settings.get("industry") or IndustryCode.OTHER.value)
    tmpl = get_template(industry)
    business = (await _tenant_name(tenant.tenant_id)) or ""
    default_greeting = t(tmpl.greeting_key, lang, business=business)
    body = "\n".join(
        [
            _wizard_step_intro(3, 5, lang),
            "",
            t("wizard.greeting_title", lang),
            "",
            f"<i>{default_greeting}</i>",
            "",
            t("wizard.greeting_hint", lang),
        ]
    )
    await state.set_state(Onboarding.greeting)
    await state.update_data(default_greeting=default_greeting)
    await callback.message.answer(body, reply_markup=build_greeting_kb(lang))


@router.callback_query(Onboarding.greeting, F.data == ONB_GREETING_DEFAULT)
async def cb_greeting_default(
    callback: CallbackQuery, state: FSMContext, tenant: TenantContext
) -> None:
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    data = await state.get_data()
    default_g = str(data.get("default_greeting") or "")
    await _settings_update(tenant.tenant_id, greeting=default_g, onboarding_step="kanal")
    lang = await _lang(callback, tenant)
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await _go_to_channel_step(callback.message, state, lang)


@router.callback_query(Onboarding.greeting, F.data == ONB_SKIP)
async def cb_greeting_skip(
    callback: CallbackQuery, state: FSMContext, tenant: TenantContext
) -> None:
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    await _settings_update(tenant.tenant_id, onboarding_step="kanal")
    lang = await _lang(callback, tenant)
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await _go_to_channel_step(callback.message, state, lang)


@router.message(Onboarding.greeting, F.text & ~F.text.startswith("/"))
async def msg_greeting_custom(message: Message, state: FSMContext, tenant: TenantContext) -> None:
    custom = (message.text or "").strip()[:1024]
    if not custom:
        return
    await _settings_update(tenant.tenant_id, greeting=custom, onboarding_step="kanal")
    lang = await _lang_msg(message, tenant)
    await _go_to_channel_step(message, state, lang)


async def _go_to_channel_step(message: Message, state: FSMContext, lang: str) -> None:
    await state.set_state(Onboarding.kanal)
    body = "\n".join(
        [
            _wizard_step_intro(4, 5, lang),
            "",
            t("wizard.channel_title", lang),
            "",
            t("wizard.channel_hint", lang),
        ]
    )
    await message.answer(body, reply_markup=build_skip_only_kb(lang))


@router.message(Onboarding.kanal, F.text & ~F.text.startswith("/"))
async def msg_channel(message: Message, state: FSMContext, tenant: TenantContext) -> None:
    if message.bot is None:
        return
    lang = await _lang_msg(message, tenant)
    ref = (message.text or "").strip()
    target: str | int = int(ref) if ref.lstrip("-").isdigit() else ref
    try:
        chat = await message.bot.get_chat(target)
    except Exception:
        await message.answer(t("wizard.channel_failed", lang))
        return
    async with session_scope() as session:
        await ChannelRepo(session, tenant_id=tenant.tenant_id).add(
            chat_id=chat.id,
            title=chat.title or ref,
            username=chat.username,
            kind="channel",
            is_active=True,
        )
    await _settings_update(tenant.tenant_id, onboarding_step="invite")
    await message.answer(t("wizard.channel_ok", lang, title=chat.title or ref))
    await _go_to_invite_step(message, state, lang)


@router.callback_query(Onboarding.kanal, F.data == ONB_SKIP)
async def cb_channel_skip(
    callback: CallbackQuery, state: FSMContext, tenant: TenantContext
) -> None:
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    await _settings_update(tenant.tenant_id, onboarding_step="invite")
    lang = await _lang(callback, tenant)
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await _go_to_invite_step(callback.message, state, lang)


async def _go_to_invite_step(message: Message, state: FSMContext, lang: str) -> None:
    await state.set_state(Onboarding.invite)
    body = "\n".join(
        [
            _wizard_step_intro(5, 5, lang),
            "",
            t("wizard.invite_title", lang),
            "",
            t("wizard.invite_hint", lang),
        ]
    )
    await message.answer(body, reply_markup=build_skip_only_kb(lang))


@router.callback_query(Onboarding.invite, F.data == ONB_SKIP)
async def cb_invite_skip(callback: CallbackQuery, state: FSMContext, tenant: TenantContext) -> None:
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    await _finish_wizard(callback.message, state, tenant)
    await callback.answer()


@router.message(Onboarding.invite)
async def msg_invite_done(message: Message, state: FSMContext, tenant: TenantContext) -> None:
    if (message.text or "").strip().startswith("/invite"):
        return
    await _finish_wizard(message, state, tenant)


async def _finish_wizard(message: Message, state: FSMContext, tenant: TenantContext) -> None:
    await _settings_update(tenant.tenant_id, onboarding_step="done")
    await state.clear()
    lang = await _lang_msg(message, tenant)
    await message.answer(t("wizard.finished", lang), reply_markup=build_main_menu())


async def _lang(callback: CallbackQuery, tenant: TenantContext) -> str:
    if callback.from_user is None:
        return DEFAULT_LANG
    async with session_scope() as session:
        return (
            await resolve_lang(
                session, tenant.tenant_id, callback.from_user.id, callback.from_user.language_code
            )
        ) or DEFAULT_LANG


async def _lang_msg(message: Message, tenant: TenantContext) -> str:
    if message.from_user is None:
        return DEFAULT_LANG
    async with session_scope() as session:
        return (
            await resolve_lang(
                session, tenant.tenant_id, message.from_user.id, message.from_user.language_code
            )
        ) or DEFAULT_LANG
