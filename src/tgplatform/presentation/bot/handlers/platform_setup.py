"""Platform birinchi o'rnatish — ROOT /start wizard + /setup qayta sozlash."""

from __future__ import annotations

import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart, Filter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from tgplatform.modules.linked_accounts.domain.root import is_root_admin
from tgplatform.modules.platform_setup.application.setup_mode import (
    DEFAULT_PLATFORM_NAME,
    DEFAULT_PLATFORM_SLUG,
    SETUP_PLACEHOLDER_TENANT_ID,
    bootstrap_platform,
    needs_platform_setup,
)
from tgplatform.presentation.bot.handlers.onboarding import enter_persona_step, start_owner_wizard
from tgplatform.presentation.bot.keyboards.industry import (
    build_industry_confirm_kb,
    build_setup_industry_kb,
)
from tgplatform.presentation.bot.keyboards.platform_setup import (
    SETUP_NAME_DEFAULT,
    SETUP_OWNER_ASK,
    SETUP_OWNER_ME,
    SETUP_PREFIX,
    SETUP_SLUG_DEFAULT,
    build_name_kb,
    build_owner_kb,
    build_slug_kb,
)
from tgplatform.presentation.bot.language_picker import deliver_language_picker
from tgplatform.presentation.bot.platform_setup_rich import (
    SETUP_MSG_ID_KEY,
    industry_confirm_preview,
    setup_name_preview,
    show_setup_step,
    workspace_url_preview,
)
from tgplatform.presentation.bot.routing import get_user_role, resolve_lang
from tgplatform.presentation.bot.states.platform_setup import PlatformSetup
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.i18n import CORE_LANGS, DEFAULT_LANG, get_user_lang, set_user_lang, t
from tgplatform.shared.templates import IndustryCode
from tgplatform.shared.tenancy import TenantContext

__all__ = ["begin_platform_setup", "router", "show_setup_language_picker"]

_log = logging.getLogger(__name__)
router = Router(name="platform_setup")

SETUP_INDUSTRY_PREFIX = f"{SETUP_PREFIX}ind:"
SETUP_INDUSTRY_MORE = f"{SETUP_PREFIX}ind:__more__"
SETUP_INDUSTRY_BACK = f"{SETUP_PREFIX}ind:__back__"
SETUP_INDUSTRY_CONFIRM = f"{SETUP_PREFIX}ind:__confirm__"
PENDING_INDUSTRY_KEY = "pending_industry"
INDUSTRY_EXPANDED_KEY = "industry_expanded"


class SetupModeActive(Filter):
    async def __call__(self, _event: Message, tenant: TenantContext) -> bool:
        return tenant.tenant_id == SETUP_PLACEHOLDER_TENANT_ID


def _picker_ui_lang(user_code: str | None) -> str:
    """Til tanlash UI matni (Telegram taxmini; tanlangan til emas)."""
    return user_code if user_code in CORE_LANGS else DEFAULT_LANG


async def show_setup_language_picker(message: Message) -> None:
    tg_lang = message.from_user.language_code if message.from_user else None
    await deliver_language_picker(message, telegram_lang=tg_lang)


async def begin_platform_setup(
    *,
    bot: Bot,
    chat_id: int,
    state: FSMContext,
    lang: str,
    edit_message_id: int | None = None,
) -> None:
    """Til tanlangach platform setup wizardni boshlaydi (picker xabarni edit qiladi)."""
    await _begin_setup(
        bot,
        chat_id,
        state,
        lang=lang,
        edit_message_id=edit_message_id,
    )


async def _setup_lang(state: FSMContext) -> str:
    data = await state.get_data()
    lang = data.get("setup_lang")
    if lang in CORE_LANGS:
        return str(lang)
    return DEFAULT_LANG


async def _require_setup_lang(message: Message, state: FSMContext) -> str | None:
    data = await state.get_data()
    lang = data.get("setup_lang")
    if lang in CORE_LANGS:
        return str(lang)
    await show_setup_language_picker(message)
    return None


def _require_root(message: Message | CallbackQuery) -> int | None:
    user = message.from_user
    if user is None or not is_root_admin(user.id):
        return None
    return user.id


async def _deny_non_root(message: Message, lang: str) -> None:
    await message.answer(t("platform_setup.wait_for_root", lang))


async def _begin_setup(
    bot: Bot,
    chat_id: int,
    state: FSMContext,
    *,
    lang: str,
    edit_message_id: int | None = None,
) -> None:
    await state.clear()
    await state.update_data(setup_lang=lang)
    await state.set_state(PlatformSetup.owner)
    if edit_message_id is not None:
        await state.update_data({SETUP_MSG_ID_KEY: edit_message_id})
    await show_setup_step(
        bot,
        chat_id,
        state,
        lang=lang,
        step=1,
        body_key="platform_setup.begin",
        reply_markup=build_owner_kb(lang),
        force_message_id=edit_message_id,
    )


@router.message(Command("setup"))
async def cmd_setup(message: Message, state: FSMContext, tenant: TenantContext) -> None:
    if message.from_user is None:
        return
    uid = _require_root(message)
    ui_lang = _picker_ui_lang(message.from_user.language_code)
    if uid is None:
        await message.answer(t("platform_setup.root_only_setup", ui_lang))
        return
    if await needs_platform_setup():
        await state.clear()
        await show_setup_language_picker(message)
        return
    async with session_scope() as session:
        role = await get_user_role(session, tenant.tenant_id, uid)
        resolved = (
            await resolve_lang(session, tenant.tenant_id, uid, message.from_user.language_code)
        ) or ui_lang
    if role is None and not is_root_admin(uid):
        await message.answer(t("platform_setup.not_workspace_owner", resolved))
        return
    await state.clear()
    await start_owner_wizard(message, state, resolved, tenant)


@router.message(CommandStart(), SetupModeActive())
async def handle_start_setup_mode(
    message: Message, state: FSMContext, tenant: TenantContext
) -> None:
    """Setup mode: ROOT /start → til tanlangan bo'lsa wizard, aks holda picker."""
    if tenant.tenant_id != SETUP_PLACEHOLDER_TENANT_ID:
        return
    if message.from_user is None or message.bot is None:
        return
    ui_lang = _picker_ui_lang(message.from_user.language_code)
    if not is_root_admin(message.from_user.id):
        await _deny_non_root(message, ui_lang)
        return
    async with session_scope() as session:
        saved = await get_user_lang(session, SETUP_PLACEHOLDER_TENANT_ID, message.from_user.id)
    if saved in CORE_LANGS:
        await _begin_setup(
            message.bot,
            message.chat.id,
            state,
            lang=saved,
        )
        return
    await state.clear()
    await show_setup_language_picker(message)


@router.callback_query(F.data == SETUP_OWNER_ME)
async def cb_owner_me(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.from_user is None or not isinstance(callback.message, Message):
        await callback.answer()
        return
    if _require_root(callback) is None:
        ui_lang = _picker_ui_lang(callback.from_user.language_code)
        await callback.answer(t("platform_setup.root_only_alert", ui_lang), show_alert=True)
        return
    lang = await _require_setup_lang(callback.message, state)
    if lang is None:
        await callback.answer()
        return
    await state.update_data(
        owner_id=callback.from_user.id, owner_username=callback.from_user.username
    )
    await callback.answer()
    await _go_slug_step(callback.message, state)


@router.callback_query(F.data == SETUP_OWNER_ASK)
async def cb_owner_ask(callback: CallbackQuery, state: FSMContext) -> None:
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    if _require_root(callback) is None:
        await callback.answer()
        return
    lang = await _require_setup_lang(callback.message, state)
    if lang is None:
        await callback.answer()
        return
    await state.set_state(PlatformSetup.owner_id)
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(t("platform_setup.owner_ask_prompt", lang))


@router.message(PlatformSetup.owner_id, F.text.regexp(r"^\d{5,15}$"))
async def msg_owner_id(message: Message, state: FSMContext) -> None:
    if _require_root(message) is None:
        return
    if await _require_setup_lang(message, state) is None:
        return
    owner_id = int((message.text or "").strip())
    await state.update_data(owner_id=owner_id, owner_username=None)
    await _go_slug_step(message, state)


async def _go_slug_step(message: Message, state: FSMContext) -> None:
    lang = await _setup_lang(state)
    await state.set_state(PlatformSetup.slug)
    if message.bot is None:
        return
    await show_setup_step(
        message.bot,
        message.chat.id,
        state,
        lang=lang,
        step=2,
        body_key="platform_setup.step_slug",
        reply_markup=build_slug_kb(lang),
        example=DEFAULT_PLATFORM_SLUG,
        url_preview=workspace_url_preview(DEFAULT_PLATFORM_SLUG),
        hint=t("platform_setup.step_slug_hint", lang),
    )


@router.callback_query(PlatformSetup.slug, F.data == SETUP_SLUG_DEFAULT)
async def cb_slug_default(callback: CallbackQuery, state: FSMContext) -> None:
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    await state.update_data(tenant_slug=DEFAULT_PLATFORM_SLUG)
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await _go_name_step(callback.message, state)


@router.message(PlatformSetup.slug, F.text.regexp(r"^[a-z0-9][a-z0-9-]{1,30}[a-z0-9]$"))
async def msg_slug(message: Message, state: FSMContext) -> None:
    if _require_root(message) is None:
        return
    if await _require_setup_lang(message, state) is None:
        return
    await state.update_data(tenant_slug=(message.text or "").strip().lower())
    await _go_name_step(message, state)


@router.message(PlatformSetup.slug, F.text)
async def msg_slug_invalid(message: Message, state: FSMContext) -> None:
    if _require_root(message) is None:
        return
    lang = await _require_setup_lang(message, state)
    if lang is None:
        return
    await message.answer(t("platform_setup.slug_invalid", lang))


async def _go_name_step(message: Message, state: FSMContext) -> None:
    lang = await _setup_lang(state)
    await state.set_state(PlatformSetup.name)
    if message.bot is None:
        return
    data = await state.get_data()
    slug = str(data.get("tenant_slug") or DEFAULT_PLATFORM_SLUG)
    await show_setup_step(
        message.bot,
        message.chat.id,
        state,
        lang=lang,
        step=3,
        body_key="platform_setup.step_name",
        reply_markup=build_name_kb(lang),
        slug=slug,
        name_preview=setup_name_preview(DEFAULT_PLATFORM_NAME, lang),
        hint=t("platform_setup.step_name_hint", lang),
    )


@router.callback_query(PlatformSetup.name, F.data == SETUP_NAME_DEFAULT)
async def cb_name_default(callback: CallbackQuery, state: FSMContext) -> None:
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    await state.update_data(tenant_name=DEFAULT_PLATFORM_NAME)
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await _go_industry_step(callback.message, state)


@router.message(PlatformSetup.name, F.text, F.text.len() <= 64)
async def msg_name(message: Message, state: FSMContext) -> None:
    if _require_root(message) is None:
        return
    lang = await _require_setup_lang(message, state)
    if lang is None:
        return
    name = (message.text or "").strip()
    if not name or name.startswith("/"):
        await message.answer(t("platform_setup.name_invalid", lang))
        return
    await state.update_data(tenant_name=name)
    await _go_industry_step(message, state)


@router.message(PlatformSetup.name, F.text)
async def msg_name_invalid(message: Message, state: FSMContext) -> None:
    if _require_root(message) is None:
        return
    lang = await _require_setup_lang(message, state)
    if lang is None:
        return
    await message.answer(t("platform_setup.name_invalid", lang))


async def _go_industry_step(message: Message, state: FSMContext) -> None:
    lang = await _setup_lang(state)
    data = await state.get_data()
    expanded = bool(data.get(INDUSTRY_EXPANDED_KEY))
    tenant_name = str(data.get("tenant_name") or DEFAULT_PLATFORM_NAME)
    await state.set_state(PlatformSetup.industry)
    if message.bot is None:
        return
    await show_setup_step(
        message.bot,
        message.chat.id,
        state,
        lang=lang,
        step=4,
        body_key="platform_setup.step_industry",
        reply_markup=_setup_industry_kb(lang, expanded=expanded),
        tenant_name=tenant_name,
    )


def _setup_industry_kb(lang: str, *, expanded: bool) -> InlineKeyboardMarkup:
    return build_setup_industry_kb(
        lang,
        callback_prefix=SETUP_INDUSTRY_PREFIX,
        expanded=expanded,
        more_callback=None if expanded else SETUP_INDUSTRY_MORE,
        back_callback=SETUP_INDUSTRY_BACK if expanded else None,
    )


async def _go_industry_confirm(message: Message, state: FSMContext, industry: str) -> None:
    lang = await _setup_lang(state)
    data = await state.get_data()
    tenant_name = str(data.get("tenant_name") or DEFAULT_PLATFORM_NAME)
    slug = str(data.get("tenant_slug") or DEFAULT_PLATFORM_SLUG)
    owner_id = int(data.get("owner_id") or (message.from_user.id if message.from_user else 0))
    await state.update_data({PENDING_INDUSTRY_KEY: industry})
    await state.set_state(PlatformSetup.industry_confirm)
    if message.bot is None:
        return
    preview = industry_confirm_preview(
        industry,
        lang,
        tenant_name=tenant_name,
        slug=slug,
        url_preview=workspace_url_preview(slug),
        owner_id=owner_id,
    )
    await show_setup_step(
        message.bot,
        message.chat.id,
        state,
        lang=lang,
        step=5,
        body_key="platform_setup.step_industry_confirm",
        reply_markup=build_industry_confirm_kb(
            lang,
            confirm_callback=SETUP_INDUSTRY_CONFIRM,
            back_callback=SETUP_INDUSTRY_BACK,
        ),
        preview=preview,
    )


@router.callback_query(PlatformSetup.industry, F.data == SETUP_INDUSTRY_MORE)
async def cb_industry_more(callback: CallbackQuery, state: FSMContext) -> None:
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    if _require_root(callback) is None:
        await callback.answer()
        return
    if await _require_setup_lang(callback.message, state) is None:
        await callback.answer()
        return
    await state.update_data({INDUSTRY_EXPANDED_KEY: True})
    await callback.answer()
    await _go_industry_step(callback.message, state)


@router.callback_query(
    PlatformSetup.industry,
    F.data.startswith(SETUP_INDUSTRY_PREFIX),
    ~F.data.isin({SETUP_INDUSTRY_MORE, SETUP_INDUSTRY_BACK, SETUP_INDUSTRY_CONFIRM}),
)
async def cb_industry_pick(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.from_user is None or not isinstance(callback.message, Message):
        await callback.answer()
        return
    if _require_root(callback) is None:
        ui_lang = _picker_ui_lang(callback.from_user.language_code)
        await callback.answer(t("platform_setup.root_only_alert", ui_lang), show_alert=True)
        return
    if await _require_setup_lang(callback.message, state) is None:
        await callback.answer()
        return
    industry = (callback.data or "").removeprefix(SETUP_INDUSTRY_PREFIX)[
        :32
    ] or IndustryCode.OTHER.value
    await callback.answer()
    await _go_industry_confirm(callback.message, state, industry)


@router.callback_query(
    PlatformSetup.industry_confirm,
    F.data == SETUP_INDUSTRY_BACK,
)
async def cb_industry_confirm_back(callback: CallbackQuery, state: FSMContext) -> None:
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    if _require_root(callback) is None:
        await callback.answer()
        return
    if await _require_setup_lang(callback.message, state) is None:
        await callback.answer()
        return
    await callback.answer()
    await _go_industry_step(callback.message, state)


@router.callback_query(PlatformSetup.industry, F.data == SETUP_INDUSTRY_BACK)
async def cb_industry_list_back(callback: CallbackQuery, state: FSMContext) -> None:
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    if _require_root(callback) is None:
        await callback.answer()
        return
    if await _require_setup_lang(callback.message, state) is None:
        await callback.answer()
        return
    await state.update_data({INDUSTRY_EXPANDED_KEY: False})
    await callback.answer()
    await _go_industry_step(callback.message, state)


@router.callback_query(PlatformSetup.industry_confirm, F.data == SETUP_INDUSTRY_CONFIRM)
async def cb_industry_bootstrap(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.from_user is None or not isinstance(callback.message, Message):
        await callback.answer()
        return
    if _require_root(callback) is None:
        ui_lang = _picker_ui_lang(callback.from_user.language_code)
        await callback.answer(t("platform_setup.root_only_alert", ui_lang), show_alert=True)
        return
    lang = await _require_setup_lang(callback.message, state)
    if lang is None:
        await callback.answer()
        return
    data = await state.get_data()
    industry = str(data.get(PENDING_INDUSTRY_KEY) or IndustryCode.OTHER.value)
    owner_id = int(data.get("owner_id") or callback.from_user.id)
    slug = str(data.get("tenant_slug") or DEFAULT_PLATFORM_SLUG)
    name = str(data.get("tenant_name") or DEFAULT_PLATFORM_NAME)
    await callback.answer(t("platform_setup.creating", lang))
    try:
        tenant_id = await bootstrap_platform(
            owner_telegram_id=owner_id,
            owner_username=data.get("owner_username"),
            slug=slug,
            name=name,
            industry=industry,
        )
    except Exception as exc:
        _log.exception("platform bootstrap xato")
        await callback.message.answer(t("platform_setup.error", lang, error=str(exc)))
        return
    async with session_scope() as session:
        await set_user_lang(session, tenant_id, callback.from_user.id, lang)
    tenant_ctx = TenantContext(tenant_id=tenant_id)
    setup_msg_id = (await state.get_data()).get(SETUP_MSG_ID_KEY)
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
        await state.clear()
        await enter_persona_step(
            callback.message,
            state,
            lang,
            tenant_ctx,
            from_platform_setup=True,
            ready_name=name,
            ready_slug=slug,
            edit_message_id=int(setup_msg_id) if setup_msg_id else None,
        )
    except Exception:
        _log.exception("platform setup post-bootstrap xato")
        await callback.message.answer(t("platform_setup.resume_onboarding_hint", lang))
        try:
            await state.clear()
            await enter_persona_step(
                callback.message,
                state,
                lang,
                tenant_ctx,
                from_platform_setup=True,
                ready_name=name,
                ready_slug=slug,
            )
        except Exception:
            _log.exception("onboarding qayta ishga tushmadi")


@router.message(PlatformSetup.owner)
@router.message(PlatformSetup.industry)
@router.message(PlatformSetup.industry_confirm)
async def msg_setup_use_buttons(message: Message, state: FSMContext) -> None:
    if _require_root(message) is None:
        return
    lang = await _require_setup_lang(message, state)
    if lang is None:
        return
    await message.answer(t("platform_setup.use_buttons_hint", lang))
