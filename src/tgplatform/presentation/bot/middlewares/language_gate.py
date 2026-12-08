"""Til-gate middleware — til tanlanmaguncha HECH NIMA ishlamaydi (global majburlash).

Tili (UserLocale) yo'q foydalanuvchining istalgan update'i (faqat `lang:set:` callback,
inline til qidiruv va ruxsat etilgan buyruqlar dan tashqari) bloklanadi
va majburiy til picker ko'rsatiladi.
TenantMiddleware + ProfileCapture'dan KEYIN ro'yxatdan o'tadi (tenant kerak; profil
baribir saqlanadi).
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update, User

from tgplatform.modules.platform_setup.application.setup_mode import SETUP_PLACEHOLDER_TENANT_ID
from tgplatform.presentation.bot.language_picker import send_language_picker
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.i18n import get_user_lang
from tgplatform.shared.tenancy import TenantContext

__all__ = ["LanguageGateMiddleware"]

_log = logging.getLogger(__name__)

_USER_SOURCES = ("message", "edited_message", "callback_query", "my_chat_member", "chat_member")


def _user_from_update(update: Update) -> User | None:
    for attr in _USER_SOURCES:
        user = getattr(getattr(update, attr, None), "from_user", None)
        if isinstance(user, User):
            return user
    return None


def _chat_id_from_update(update: Update) -> int | None:
    if update.message is not None:
        return update.message.chat.id
    if update.callback_query is not None and update.callback_query.message is not None:
        return update.callback_query.message.chat.id
    if update.my_chat_member is not None:
        return update.my_chat_member.chat.id
    return None


class LanguageGateMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tenant = data.get("tenant")
        if not isinstance(event, Update) or not isinstance(tenant, TenantContext):
            return await handler(event, data)

        # Setup mode — til tanlanmaguncha faqat /start, /setup va lang:set.
        if tenant.tenant_id == SETUP_PLACEHOLDER_TENANT_ID:
            cb = event.callback_query
            msg = event.message
            if (
                cb is not None
                and cb.data
                and (cb.data.startswith("lang:set:") or cb.data.startswith("setup:"))
            ):
                return await handler(event, data)
            if event.inline_query is not None or event.chosen_inline_result is not None:
                return await handler(event, data)
            if (
                msg is not None
                and msg.text
                and (
                    msg.text == "/start"
                    or msg.text.startswith("/start ")
                    or msg.text == "/setup"
                    or msg.text.startswith("/setup ")
                )
            ):
                return await handler(event, data)
            if msg is not None and msg.text and not msg.text.startswith("/"):
                return await handler(event, data)
            if cb is not None:
                await cb.answer()
            return None

        # Til tanlash callback'lariga doim yo'l beramiz (aks holda hech qachon tanlay olmaydi).
        cb = event.callback_query
        if cb is not None and cb.data and cb.data.startswith("lang:set:"):
            return await handler(event, data)

        if event.inline_query is not None or event.chosen_inline_result is not None:
            return await handler(event, data)

        msg = event.message
        if msg is not None and msg.via_bot:
            return await handler(event, data)

        if (
            msg is not None
            and msg.text
            and (msg.text == "/language" or msg.text.startswith("/language "))
        ):
            return await handler(event, data)

        if (
            msg is not None
            and msg.text
            and (msg.text == "/start" or msg.text.startswith("/start "))
        ):
            return await handler(event, data)

        user = _user_from_update(event)
        if user is None or user.is_bot:
            return await handler(event, data)

        async with session_scope() as session:
            lang = await get_user_lang(session, tenant.tenant_id, user.id)
        if lang is not None:
            return await handler(event, data)  # til bor — davom etadi

        # Til YO'Q — majburiy picker + boshqa hamma narsa bloklanadi.
        if cb is not None:
            await cb.answer()
        bot = data.get("bot")
        chat_id = _chat_id_from_update(event)
        if bot is not None and chat_id is not None:
            try:
                await send_language_picker(
                    bot.token,
                    chat_id,
                    subject_id=user.id,
                    telegram_lang=user.language_code,
                )
            except Exception:  # yuborish xatosi oqimni buzmaydi
                _log.warning("til-gate picker yuborilmadi", exc_info=True)
        return None  # handler chaqirilmaydi — til tanlanmaguncha hech nima
