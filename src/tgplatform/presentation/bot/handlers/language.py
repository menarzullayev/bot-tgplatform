"""Til oqimi — ilk /start majburiy til tanlash, /language o'zgartirish, tanlash callback."""

from __future__ import annotations

import contextlib
from datetime import UTC, datetime

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Chat, Message, User

from tgplatform.modules.linked_accounts.domain.root import is_root_admin
from tgplatform.modules.platform_setup.application.setup_mode import (
    SETUP_PLACEHOLDER_TENANT_ID,
    ensure_setup_placeholder_tenant,
    needs_platform_setup,
)
from tgplatform.presentation.bot.diagnostics.telegram_probe import capture_start_probe
from tgplatform.presentation.bot.keyboards.language import LANG_SET_PREFIX
from tgplatform.presentation.bot.language_picker import (
    deliver_language_picker,
    pop_picker_message_id,
    selected_message_effect_id,
)
from tgplatform.presentation.bot.routing import resolve_start_view
from tgplatform.presentation.bot.start_dispatch import deliver_start_view
from tgplatform.shared.config import get_settings
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.i18n import CORE_LANGS, DEFAULT_LANG, get_user_lang, set_user_lang, t
from tgplatform.shared.models.invite import TOKEN_PREFIX, ConsumeOutcome, consume_token
from tgplatform.shared.tenancy import TenantContext

__all__ = ["_apply_language_choice_from_user", "router"]

router = Router(name="language")


def _ui_guess(tg_code: str | None) -> str:
    return tg_code if tg_code in CORE_LANGS else DEFAULT_LANG


def _proxy_message(
    *,
    bot: Bot,
    chat_id: int,
    user_id: int,
    first_name: str,
) -> Message:
    """Inline/chosen natijasi uchun minimal Message (deliver_start_view)."""
    return Message(
        message_id=0,
        date=datetime.fromtimestamp(0, tz=UTC),
        chat=Chat(id=chat_id, type="private"),
        from_user=User(id=user_id, is_bot=False, first_name=first_name),
        bot=bot,
    )


async def _apply_language_choice_from_user(
    *,
    bot: Bot,
    chat_id: int,
    user_id: int,
    first_name: str,
    lang: str,
    state: FSMContext,
    tenant: TenantContext,
    picker_message_id: int | None,
) -> None:
    edit_id = picker_message_id or pop_picker_message_id(user_id)

    if (
        tenant.tenant_id == SETUP_PLACEHOLDER_TENANT_ID
        and await needs_platform_setup()
        and is_root_admin(user_id)
    ):
        from tgplatform.presentation.bot.handlers.platform_setup import begin_platform_setup

        async with session_scope() as session:
            await ensure_setup_placeholder_tenant(session)
            await set_user_lang(session, SETUP_PLACEHOLDER_TENANT_ID, user_id, lang)
        await begin_platform_setup(
            bot=bot,
            chat_id=chat_id,
            state=state,
            lang=lang,
            edit_message_id=edit_id,
        )
        return

    async with session_scope() as session:
        await set_user_lang(session, tenant.tenant_id, user_id, lang)
        view = await resolve_start_view(session, tenant.tenant_id, user_id, lang, first_name)

    msg = _proxy_message(bot=bot, chat_id=chat_id, user_id=user_id, first_name=first_name)
    await deliver_start_view(
        msg,
        state,
        view,
        tenant.tenant_id,
        edit_message_id=None,
        message_effect_id=selected_message_effect_id(),
    )
    if edit_id:
        with contextlib.suppress(Exception):
            await bot.delete_message(chat_id=chat_id, message_id=edit_id)


@router.message(CommandStart())
async def handle_start(
    message: Message,
    state: FSMContext,
    tenant: TenantContext,
    command: CommandObject,
) -> None:
    if message.from_user is None:
        return
    name = message.from_user.first_name or ""
    user = message.from_user
    guess = _ui_guess(user.language_code)

    arg = (command.args or "").strip()

    if get_settings().debug_capture:
        await capture_start_probe(message, command_args=arg)
    if arg.startswith(TOKEN_PREFIX):
        await _handle_invite_arg(message, tenant, user, arg, guess)

    async with session_scope() as session:
        lang = await get_user_lang(session, tenant.tenant_id, user.id)
        if lang is None:
            await deliver_language_picker(message, telegram_lang=user.language_code)
            return
        view = await resolve_start_view(session, tenant.tenant_id, user.id, lang, name)
    await deliver_start_view(message, state, view, tenant.tenant_id)


async def _handle_invite_arg(
    message: Message,
    tenant: TenantContext,
    user: object,
    arg: str,
    fallback_lang: str,
) -> None:
    uid: int = getattr(user, "id")  # noqa: B009
    uname: str | None = getattr(user, "username", None)
    raw = arg.removeprefix(TOKEN_PREFIX)
    async with session_scope() as session:
        lang = (await get_user_lang(session, tenant.tenant_id, uid)) or fallback_lang
        result = await consume_token(
            session,
            tenant_id=tenant.tenant_id,
            token=raw,
            user_telegram_id=uid,
            user_username=uname,
        )
    if result.outcome == ConsumeOutcome.OK:
        await message.answer(
            t(
                "invite.consumed",
                lang,
                tenant=result.tenant_name or "",
                role=result.role.value if result.role else "",
            )
        )
        return
    if result.outcome == ConsumeOutcome.ALREADY_MEMBER:
        await message.answer(t("invite.already_member", lang))
        return
    await message.answer(t(f"invite.{result.outcome}", lang))


@router.message(Command("language"))
async def handle_change_language(message: Message, tenant: TenantContext) -> None:
    if message.from_user is None:
        return
    async with session_scope() as session:
        await get_user_lang(session, tenant.tenant_id, message.from_user.id)
    await deliver_language_picker(message, telegram_lang=message.from_user.language_code)


@router.callback_query(F.data.startswith(LANG_SET_PREFIX))
async def handle_lang_set(
    callback: CallbackQuery, state: FSMContext, tenant: TenantContext
) -> None:
    if not isinstance(callback.message, Message) or callback.from_user is None:
        await callback.answer()
        return
    code = (callback.data or "").removeprefix(LANG_SET_PREFIX)
    if code not in CORE_LANGS:
        await callback.answer()
        return
    await callback.answer()
    if not (callback.message.bot is not None):
        raise RuntimeError("internal invariant violated")
    await _apply_language_choice_from_user(
        bot=callback.message.bot,
        chat_id=callback.message.chat.id,
        user_id=callback.from_user.id,
        first_name=callback.from_user.first_name or "",
        lang=code,
        state=state,
        tenant=tenant,
        picker_message_id=callback.message.message_id,
    )
